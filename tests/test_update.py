"""Run the Bash script in a private directory with simulated system commands."""
import fcntl
import os
import pty
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "update").read_text()


class Update(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        for name in ('grep awk sort wc cut cat tr sed date readlink mktemp mkdir rm stat mv '
                     'head tail flock tee dirname install bash env timeout touch base64 openssl').split():
            (self.bin / name).symlink_to(shutil.which(name))
        self.stub('id', 'echo 0')
        self.stub('uname', 'if [[ $1 == -r ]]; then echo 6.8.0-52-generic; else echo test; fi')
        self.stub('dpkg', 'echo amd64')
        self.stub('dpkg-query', r'''
if [[ -f changed ]]; then
    [[ $FAULT != snapshot ]] || exit 1
    [[ $FAULT != empty ]] || exit 0
fi
printf 'ii \tbase:amd64\t1.0\n'
''')
        self.stub('apt', '''
echo "apt $*" >>calls
if [[ -t 0 ]]; then echo APT_TTY >>calls; fi
[[ $FAULT != aptfail ]] || exit 100
[[ $FAULT != timeout ]] || exec /usr/bin/sleep 20
if [[ "$*" == *full-upgrade* ]]; then touch changed; fi
''')
        self.stub('systemd-detect-virt', 'exit 1')
        self.stub('flatpak', '[[ $1 != update || $FAULT != apps ]]')
        self.stub('sleep', 'echo "sleep $1" >>calls')
        self.stub('python3', 'cat >/dev/null; echo "guard $3" >>calls; [[ $FAULT != unhealthy ]]')
        self.stub('reboot', 'echo REBOOT_MOCK >>calls; [[ $FAULT != refused ]]')
        self.stub('curl', '''
case "$*" in *update.sig*) cat replacement.sig > "${!#}" ;; *) cat replacement > "${!#}" ;; esac
''')
        self.script = self.root / 'update'
        self.config = self.root / 'update-linux.conf'
        self.request = self.root / 'reboot-required'
        self.os = self.root / 'os-release'
        self.os.write_text('ID=debian\nPRETTY_NAME=Test\n')
        self.boot = self.root / 'boot'
        self.boot.mkdir()
        data = SOURCE
        for path in ('/etc/os-release', '/etc/update-linux.conf', '/run/update-linux',
                     '/var/run/reboot-required', '/etc/pve', '/etc/corosync/corosync.conf',
                     '/var/lib/pve-cluster/config.db', '/var/log/update-linux.log', '/etc/dnf/dnf.conf',
                     '/.dockerenv', '/run/.containerenv', '/proc/1/cgroup', '/proc/1/environ',
                     '/boot/vmlinuz-', '/usr/lib/modules'):
            data = data.replace(path, str(self.root / Path(path).name) if path != '/boot/vmlinuz-'
                                else str(self.boot / 'vmlinuz-'))
        self.script.write_text(data)
        self.script.chmod(0o700)

    def stub(self, cmd, body):
        path = self.bin / cmd
        path.write_text('#!/bin/bash\n' + body + '\n')
        path.chmod(0o700)

    def execute(self, fault='', code=0, args=('--no-self-update',), stdin=subprocess.DEVNULL):
        r = subprocess.run(['/bin/bash', self.script, *args], cwd=self.root,
                           env=dict(PATH=str(self.bin), HOME=str(self.root), TMPDIR=str(self.root),
                                    FAULT=fault, LC_ALL='C.UTF-8'), stdin=stdin,
                           timeout=8, capture_output=True, text=True)
        self.assertEqual(r.returncode, code, r.stdout[-650:] + r.stderr)
        for name, attr in [('calls', 'calls'), ('update-linux.log', 'log')]:
            path = self.root / name
            setattr(self, attr, path.read_text() if path.exists() else '')
        return r.stdout

    def test_normal(self):
        self.execute()
        self.assertIn('APT::Update::Error-Mode=any update', self.calls)
        self.assertIn('full-upgrade', self.calls)
        self.assertNotIn('REBOOT_MOCK', self.calls)

    def test_apt_terminal(self):
        # APT ne doit pas modifier le terminal que le script utilise ensuite.
        self.config.write_text('AUTO_REBOOT=false\n')
        self.request.touch()
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        os.write(master, b'o\n')
        self.execute(stdin=slave)
        self.assertEqual(self.calls.count('apt '), 4)
        self.assertNotIn('APT_TTY', self.calls)
        self.assertIn('REBOOT_MOCK', self.calls)

    def test_apps(self):
        self.execute('apps', 4)
        self.assertIn('Échec de la mise à jour des Flatpak', self.log)
        self.assertIn('Bilan partiel', self.log)

    def test_snapshot_failure(self):
        self.execute('snapshot', 4)
        self.assertIn('Bilan pkg indisponible', self.log)
        self.assertNotIn('Supprimés', self.log)

    def test_empty_snapshot(self):
        self.execute('empty', 4)
        self.assertNotIn('Supprimés', self.log)

    def test_apt_failure(self):
        self.execute('aptfail', 100)
        self.assertNotIn('full-upgrade', self.calls)
        self.assertIn('code 100', self.log)

    def test_apt_timeout(self):
        self.config.write_text('PACKAGE_TIMEOUT=1\n')
        self.execute('timeout', 124)
        self.assertNotIn('full-upgrade', self.calls)
        self.assertIn('code 124', self.log)

    def test_older_and_other_kernels(self):
        for k in ('6.8.0-51-generic', '7.0.0-11-pve', '7.0.0-11-rt-generic', '9-rescue-generic'):
            (self.boot / ('vmlinuz-' + k)).touch()
        self.execute()
        self.assertNotIn('REBOOT_MOCK', self.calls)

    def test_newer_kernel(self):
        (self.boot / 'vmlinuz-6.8.0-101-generic').touch()
        self.execute()
        self.assertIn('nouveau noyau', self.log)
        self.assertIn('REBOOT_MOCK', self.calls)

    def test_proxmox_no_delay(self):
        (self.root / 'pve').mkdir()
        self.request.touch()
        self.execute()
        self.assertTrue(self.calls.endswith('guard reserve\nREBOOT_MOCK\n'))
        self.assertNotIn('sleep', self.calls)

    def test_proxmox_blocked(self):
        (self.root / 'pve').mkdir()
        self.request.touch()
        self.execute('unhealthy', 3)
        self.assertNotIn('REBOOT_MOCK', self.calls)
        self.assertIn('annulé', self.log)

    def test_reboot_failure(self):
        (self.root / 'pve').mkdir()
        self.request.touch()
        self.execute('refused', 1)
        self.assertIn('guard cancel', self.calls)
        self.assertIn('Échec de la commande', self.log)
        self.assertNotIn('avec succès', self.log)

    def test_lock(self):
        lock = self.root / 'update-linux/run.lock'
        lock.parent.mkdir()
        with lock.open('w') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            self.execute(code=1)
            self.assertFalse(self.calls)

    def test_config(self):
        self.config.write_text('AUTO_REBOOT=$(touch unsafe)\n')
        self.execute(code=1)
        self.assertFalse((self.root / 'unsafe').exists())
        self.assertFalse(self.calls)

    def test_cli(self):
        self.execute(args=('--no-self-update', '--no-reboot', '--force-reboot'))
        self.assertNotIn('REBOOT_MOCK', self.calls)

    def test_help_alignment(self):
        # La copie de test remplace le chemin de configuration par un chemin plus long.
        lines = subprocess.check_output(
            ['/bin/bash', ROOT / 'update', '--help'], text=True, timeout=5
        ).splitlines()
        self.assertEqual(len(lines[0]), 78)
        for line in lines:
            self.assertEqual(len(line), len(lines[0]), line)

    def test_version(self):
        self.assertEqual(self.execute(args=('--version',)).strip(), SOURCE.splitlines()[1].split()[-1])
        self.assertFalse(self.calls)

    def test_invalid_signature(self):
        (self.root / 'replacement').write_text('#!/bin/bash\n# Version: 99.0.0\ntouch unsafe\n')
        (self.root / 'replacement.sig').write_text('invalid')
        self.execute(code=4, args=())
        self.assertFalse((self.root / 'unsafe').exists())
        self.assertIn('refusée', self.log)

    def test_signed_update(self):
        import base64
        def openssl(*args):
            return subprocess.check_output(['openssl', *args], stderr=subprocess.DEVNULL, cwd=self.root)
        openssl('genrsa', '-out', 'test.key', '2048')
        public = openssl('rsa', '-in', 'test.key', '-pubout').decode()
        data = self.script.read_text().replace((ROOT / 'update-release.pem').read_text(), public)
        self.script.write_text(data)
        candidate = data.replace(SOURCE.splitlines()[1], '# Version: 99.0.0', 1)
        (self.root / 'replacement').write_text(candidate)
        sig = openssl('dgst', '-sha256', '-sign', 'test.key', 'replacement')
        (self.root / 'replacement.sig').write_bytes(base64.b64encode(sig))
        self.config.write_text('AUTO_REBOOT=false\n')
        self.request.touch()
        self.execute(args=())
        self.assertEqual(self.script.read_text(), candidate)
        self.assertIn('update 99.0.0', self.log)
        self.assertEqual(self.calls.count('full-upgrade'), 1)
        self.assertNotIn('REBOOT_MOCK', self.calls)

    def test_other_managers(self):
        self.stub('rpm', r"printf 'base\ttest\t1.0\n'")
        for distro, manager in [('fedora', 'dnf'), ('centos', 'yum'), ('sles', 'zypper'), ('arch', 'pacman')]:
            with self.subTest(distro=distro):
                self.os.write_text('ID=' + distro + '\n')
                self.stub(manager, 'echo "$0 $*" >>calls; if [[ $1 == -Q ]]; then echo base 1; fi')
                self.execute(args=('--no-self-update', '--no-reboot'))
                self.assertIn('/' + manager + ' ', self.calls)
                (self.bin / manager).unlink()


if __name__ == '__main__':
    unittest.main()
