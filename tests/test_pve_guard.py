"""Offline checks for the guard embedded in update, including its Perl critical section."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest.mock import Mock

SOURCE = (Path(__file__).resolve().parents[1] / "update").read_text()
CODE = SOURCE.split("<<'PVE_GUARD'\n", 1)[1].split("\nPVE_GUARD\n", 1)[0]
OLD = '11111111-2222-3333-4444-555555555555'
NEW = '11111111-2222-3333-4444-666666666666'


class Guard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        g = self.g = types.ModuleType("guard")
        exec(compile(CODE, "pve_guard.py", "exec"), vars(g))
        g.STATE = self.root / 'marker'
        g.MEMBERS = self.root / 'members'
        self.members = {'pve-01': {'online': 1, 'ip': '192.0.2.1'}, 'pve-02': {'online': 1}}
        g.MEMBERS.write_text(json.dumps(dict(nodename='pve-02', cluster={}, nodelist=self.members)))
        g.os = Mock()
        g.os.path.lexists.side_effect = lambda path: path == '/etc/pve/ceph.conf'
        g.Path = lambda name: self.root / Path(name).name
        (self.root / 'boot_id').write_text(NEW)
        self.answers = dict(systemctl='active\n' * 5, ceph='HEALTH_OK', ssh=NEW,
                            pvecm='Quorate: Yes\nExpected votes: 2\nTotal votes: 2', perl='')
        g.run = Mock(side_effect=lambda cmd, *args, **kwargs: self.answers[cmd])
        self.now = 0
        g.time = Mock()
        g.time.monotonic.side_effect = lambda: self.now
        g.time.sleep.side_effect = self.advance

    def advance(self, seconds):
        self.now += seconds

    def wait(self, action='reserve', limit=10):
        with contextlib.redirect_stderr(io.StringIO()):
            return self.g.wait(action, limit, 5)

    def blocked(self):
        self.assertEqual(self.wait(), 3)
        self.assertNotIn('perl', [call.args[0] for call in self.g.run.call_args_list])

    def test_ready_without_pause(self):
        self.g.STATE.write_text('pve-01 ' + OLD)
        self.assertEqual(self.wait(), 0)
        self.g.time.sleep.assert_not_called()
        self.assertEqual([call.args[0] for call in self.g.run.call_args_list],
                         ['systemctl', 'pvecm', 'ssh', 'ceph', 'perl'])

    def test_ssh_still_old_boot(self):
        self.g.STATE.write_text('pve-01 ' + OLD)
        self.answers['ssh'] = OLD
        self.blocked()

    def test_offline(self):
        self.members['pve-01']['online'] = 0
        with self.assertRaises(ValueError):
            self.g.check_cluster(self.members)

    def test_no_quorum(self):
        self.answers['pvecm'] = self.answers['pvecm'].replace('Yes', 'No')
        self.blocked()

    def test_votes(self):
        self.answers['pvecm'] = self.answers['pvecm'].replace('Total votes: 2', 'Total votes: 1')
        self.blocked()

    def test_service_missing(self):
        self.answers['systemctl'] = 'active\n' * 4 + 'inactive'
        self.blocked()

    def test_cli_missing(self):
        for missing in ['ceph', 'pvecm']:
            with self.subTest(missing=missing):
                def respond(cmd, *args, **kwargs):
                    if cmd == missing:
                        raise FileNotFoundError(cmd)
                    return self.answers[cmd]
                self.g.run.side_effect = respond
                self.blocked()

    def test_ceph_recovery(self):
        self.answers['ceph'] = 'HEALTH_WARN'
        def recover(seconds):
            self.advance(seconds)
            self.answers['ceph'] = 'HEALTH_OK'
        self.g.time.sleep.side_effect = recover
        self.assertEqual(self.wait(), 0)
        self.assertEqual(self.now, 5)

    def test_ceph_error(self):
        self.answers['ceph'] = 'HEALTH_ERR'
        self.blocked()

    def test_deadline_includes_checks(self):
        def slow(*args, **kwargs):
            self.advance(8)
            raise ValueError('slow')
        self.g.run.side_effect = slow
        self.blocked()
        self.assertEqual(self.now, 10)
        self.g.time.sleep.assert_called_once_with(2)

    def test_finish_changed_boot(self):
        self.g.STATE.write_text('pve-02 ' + OLD)
        self.assertEqual(self.wait('finish'), 0)
        self.assertEqual(self.g.run.call_args.args[-2:], ('pve-02 ' + OLD, ''))

    def test_cancel_foreign(self):
        self.g.STATE.write_text('pve-01 ' + OLD)
        self.assertEqual(self.wait('cancel'), 3)
        self.g.run.assert_not_called()

    def test_solo(self):
        self.g.MEMBERS.write_text('{"nodename":"pve-02"}')
        self.answers['systemctl'] = 'active\n' * 4
        self.assertEqual(self.wait(), 0)
        self.assertEqual([call.args[0] for call in self.g.run.call_args_list], ['systemctl', 'ceph'])

    def test_concurrent_reservations(self):
        # Replace pmxcfs with flock in a disposable directory. Run the actual CAS.
        modules = self.root / 'PVE'
        modules.mkdir()
        (modules / 'Cluster.pm').write_text(r'''
package PVE::Cluster;
sub cfs_lock_domain {
    open(my $fh, '>>', 'lock') or die;
    flock($fh, 2) or die;
    eval { $_[2]->() };
}
1;
''')
        (modules / 'Tools.pm').write_text(r'''
package PVE::Tools;
sub file_set_contents {
    open(my $fh, '>', $_[0]) or die;
    print {$fh} $_[1] or die;
    close $fh or die;
}
1;
''')
        def reserve(node):
            return subprocess.Popen(['perl', '-e', self.g.CAS, str(self.g.STATE), '', node + ' ' + NEW],
                                    env=dict(os.environ, PERL5LIB=str(self.root)), cwd=self.root,
                                    stderr=subprocess.PIPE, text=True)
        processes = [reserve(node) for node in self.members]
        errors = [p.communicate(timeout=5)[1] for p in processes]
        self.assertEqual(sum(p.returncode == 0 for p in processes), 1, errors)
        self.assertIn('changed', ''.join(errors))
        self.assertIn(self.g.STATE.read_text().split()[0], self.members)


if __name__ == '__main__':
    unittest.main()
