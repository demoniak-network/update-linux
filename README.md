# 🔧 update-linux

**Script intelligent de mise à jour pour distributions Linux APT/DNF/YUM/Zypper/Pacman avec reboot automatique, détection de noyau, protection des clusters Proxmox et mise à jour auto depuis GitHub.**

---

## ✨ Fonctionnalités

- Détection automatique de la distribution et du gestionnaire de paquets (`apt`, `dnf`, `yum`, `zypper`, `pacman`)
- Mise à jour complète du système
- Nettoyage (`autoremove`, paquets orphelins, cache)
- Mise à jour des Flatpak et des Snap s’ils sont installés (désactivable avec `--no-apps`)
- Mises à jour APT sans question (les fichiers de config locaux sont conservés)
- Utilisable en non interactif (cron, Ansible, ssh sans terminal) : aucune question n’est posée
- Détection si un redémarrage est requis (notamment si un noyau plus récent de la même famille est installé)
- Résumé final : paquets mis à jour (version avant → après), installés et supprimés
- Fichier de log `/var/log/update-linux.log` avec le résumé et l’issue de chaque exécution
- Redémarrage automatique contrôlé
- **Cluster Proxmox VE : pas de redémarrage tant que le cluster n’est pas sain**
- Options pour forcer ou ignorer le redémarrage
- Mise à jour automatique du script depuis GitHub (désactivable avec `--no-self-update`)
- Verrou : une seule exécution à la fois (cron + lancement manuel)
- Affichage d’une aide avec `--help` ou `-h`
- Compatible avec `sudo` ou exécution root
- Interface propre avec icônes pour les logs

---

## ✅ Distributions compatibles

La famille est détectée avec `ID` puis `ID_LIKE` de `/etc/os-release` : les dérivées sont donc prises en charge automatiquement.

| OS / Distro                                              | Gestionnaire | Support |
|----------------------------------------------------------|--------------|---------|
| Ubuntu (20.04+), Debian (9+), Linux Mint, Zorin OS       | APT          | ✅      |
| Dérivées : Pop!_OS, elementary OS, Kali, Raspberry Pi OS, Proxmox VE… | APT | ✅ |
| Fedora, RHEL / CentOS (8+), CentOS Stream, Rocky, AlmaLinux | DNF       | ✅      |
| Dérivées : Oracle Linux, Amazon Linux 2023…              | DNF          | ✅      |
| RHEL / CentOS 7, Amazon Linux 2                          | YUM          | ✅      |
| openSUSE Leap, SLES (`zypper update`)                    | Zypper       | ✅      |
| openSUSE Tumbleweed, Slowroll (`zypper dup`)             | Zypper       | ✅      |
| Arch Linux, Manjaro, EndeavourOS…                        | Pacman       | ✅      |
| Alpine, Gentoo, NixOS, openSUSE MicroOS…                 | —            | ❌      |

Dans un conteneur (LXC, Docker, Podman, WSL), la vérification du noyau est ignorée : c’est celui de l’hôte.

---

## 📋 Résumé final

À la fin, avant le redémarrage éventuel, le script affiche ce qui a changé, version par version :

```
┌────────────────────────────────────────────────────────────────────────────┐
│ 📋 Résumé de la mise à jour                                                │
└────────────────────────────────────────────────────────────────────────────┘
🖥️  pve1 — Debian GNU/Linux 12 (bookworm) — APT — durée : 3 min 42 s

⬆️  Mis à jour (3)
   Paquet              Avant                 Après
   ──────────────────  ────────────────────  ────────────────────
   curl                7.88.1-10+deb12u7     7.88.1-10+deb12u8
   openssl             3.0.14-1~deb12u2      3.0.15-1~deb12u1
   pve-manager         8.2.7                 8.2.8

➕ Installés (1)
   proxmox-kernel-6.8.12-5-pve-signed  6.8.12-5

➖ Supprimés (1)
   proxmox-kernel-6.8.12-2-pve-signed  6.8.12-2

📦 Flatpak (1)
   Application          Avant    Après
   ───────────────────  ───────  ───────
   org.mozilla.firefox  132.0.2  133.0

📦 Snap : rien à mettre à jour

🐧 Noyau : actif 6.8.12-4-pve → installé 6.8.12-5-pve
🔁 Redémarrage : nécessaire (nouveau noyau)
```

Si rien n’a changé, le résumé tient en une ligne :

```
📋 Résumé : aucun changement observé (APT, 12 s).
```

- Le script compare la liste des paquets installés avant et après la mise à jour (`dpkg-query`, `rpm -qa`, `pacman -Q`, `flatpak list`, `snap list`). Ça fonctionne de la même façon sur toutes les distributions et inclut les dépendances installées et les paquets retirés par `autoremove`.
- Chaque section affiche au plus `SUMMARY_MAX_LINES` lignes (20 par défaut), puis « ... et N autre(s) ».
- Les sections vides ne sont pas affichées.

---

## 📝 Fichier de log

Le résumé est aussi ajouté à la fin de `/var/log/update-linux.log` (variable `LOG_FILE`), avec un bloc par exécution :

```
══════ 2026-11-29 04:00:12 — pve1 — update 2.47.0 ══════
Options : --no-reboot

📋 Résumé : aucun changement observé (APT, 14 s).

══════ 2026-12-06 04:00:09 — pve1 — update 2.47.0 ══════

┌────────────────────────────────────────────────────────────────────────────┐
│ 📋 Résumé de la mise à jour                                                │
└────────────────────────────────────────────────────────────────────────────┘
🖥️  pve1 — Debian GNU/Linux 12 (bookworm) — APT — durée : 3 min 42 s
...
🔁 Redémarrage : nécessaire (nouveau noyau)
🔁 Redémarrage demandé avec succès (04:16:31).
```

- La dernière ligne du bloc indique l’issue : redémarrage demandé, annulé (cluster Proxmox pas sain), reporté, non effectué (`--no-reboot`), interruption (Ctrl+C) ou échec de la mise à jour avec son code de sortie.
- Au-delà de `LOG_MAX_SIZE` (1 Mio par défaut), le log est renommé en `update-linux.log.1` et un nouveau fichier commence. Une seule archive est gardée.
- Un problème d’écriture affiche un avertissement mais n’arrête jamais le script.
- Pour désactiver le log : option `--no-log`, ou `LOG_FILE=` dans `/etc/update-linux.conf`.
- Pour lire les derniers résumés : `tail -n 60 /var/log/update-linux.log`

---

## 📦 Flatpak et Snap

Après la mise à jour des paquets du système, le script met aussi à jour les applications Flatpak et Snap, seulement si `flatpak` ou `snap` est installé sur la machine :

| Outil   | Commandes lancées                                                                 |
|---------|-----------------------------------------------------------------------------------|
| Flatpak | `flatpak update --system -y --noninteractive` (applications installées pour tout le système) |
|         | `flatpak uninstall --system --unused -y --noninteractive` (runtimes devenus inutiles) |
|         | `flatpak update --user -y --noninteractive` (applications de l’utilisateur, si le script n’est pas lancé en root) |
| Snap    | `snap refresh`                                                                     |

- Un échec (par exemple `snapd` qui ne tourne pas dans un conteneur) affiche un avertissement ⚠️ mais **n’arrête pas** le script : le redémarrage éventuel se fait quand même.
- Lancé directement en root (cron de root par exemple), le script ne met à jour que les Flatpak système : les Flatpak installés par un utilisateur avec `--user` ne sont pas touchés.
- Pour désactiver cette étape : option `--no-apps`, ou `UPDATE_APPS=false` dans `/etc/update-linux.conf`.

---

## 🖧 Cluster Proxmox VE

Le playbook Ansible `update_proxmox.yml` traite un seul hôte à la fois dans l’ordre de l’inventaire. Il contrôle l’état du nœud avant les mises à jour, juste avant le redémarrage et dès le retour de l’hôte. Dès que les contrôles réussissent, il passe au suivant. Une erreur arrête la séquence.

- Les services `pve-cluster`, `pvedaemon`, `pveproxy` et `pvestatd` doivent être actifs.
- Dans un cluster, Corosync doit être actif, le quorum atteint, tous les votes présents et chaque membre en ligne.
- Si Ceph est configuré, la commande `ceph health` doit renvoyer `HEALTH_OK`. Un outil requis absent ou un état inconnu bloque le redémarrage.

Le premier contrôle est immédiat. Après un échec, nouvel essai toutes les 5 secondes pendant au plus 30 minutes par contrôle, temps des sondes inclus. Le module de redémarrage Ansible conserve son propre délai de reconnexion. Un hôte Proxmox autonome vérifie ses services et Ceph si nécessaire.

### Coordination avec les exécutions locales

Le script et le rôle Ansible réservent le redémarrage sous verrou Proxmox. Le fichier partagé `/etc/pve/priv/update-linux-reboot` conserve le nom du nœud et son identifiant de démarrage. Pour avancer, il faut confirmer un nouvel identifiant et des services actifs, localement ou par SSH avec la clé d’hôte connue de Proxmox. Un serveur encore joignable durant son arrêt garde ainsi la réservation. Le playbook libère le témoin après le retour du nœud. En exécution locale, le prochain candidat le remplace après vérification.

Installer la version 2.48.5 ou ultérieure sur tous les nœuds avant de coordonner des lancements locaux. En cas de demandes indépendantes, le premier à obtenir le verrou passe en premier. Pour imposer l’ordre, utiliser le playbook. Une commande de redémarrage extérieure à ces deux chemins ne participe pas au verrou.

Si un redémarrage est interrompu, vérifier le témoin, l’identifiant actuel dans `/proc/sys/kernel/random/boot_id` sur le nœud concerné, ses services, le quorum et Ceph. Le témoin n’expire jamais automatiquement. Ne le retirer manuellement qu’après avoir confirmé qu’aucun arrêt ni traitement concurrent n’est en cours et que le cluster est sain.

---

## ⚙️ Options de ligne de commande

| Option             | Description                                                  |
|--------------------|--------------------------------------------------------------|
| `--no-reboot`      | Ne pas redémarrer automatiquement après mise à jour          |
| `--force-reboot`   | Forcer un redémarrage même si non détecté comme nécessaire   |
| `--dnf-optimize`   | Optimise DNF (miroirs rapides, téléchargements parallèles…)  |
| `--no-apps`        | Ne pas mettre à jour les Flatpak et les Snap                 |
| `--no-self-update` | Ne pas vérifier ni installer de nouvelle version du script   |
| `--no-log`         | Ne pas écrire le résumé dans le fichier de log               |
| `--version`        | Affiche la version sans connexion réseau                     |
| `--help`, `-h`     | Affiche l’aide sans exécuter la mise à jour                  |

---

## 🛠️ Variables configurables

Conserver les réglages dans `/etc/update-linux.conf`, fichier administré par root. Avant de remplacer une ancienne version personnalisée, reporter les réglages à conserver dans ce fichier. Une ligne par valeur, sans espaces autour du signe égal, guillemets ni commentaire en fin de ligne. Les lignes vides et celles commençant par `#` sont ignorées. Une clé inconnue ou une valeur invalide interrompt le lancement. Les options explicites ont priorité et `--no-reboot` empêche aussi un redémarrage forcé.

```ini
AUTO_REBOOT=false
PACKAGE_TIMEOUT=3600
```

Les durées sont exprimées en secondes. Chaque commande de gestion des paquets a son propre délai. Après un dépassement, vérifier l’état du gestionnaire de paquets avant une nouvelle tentative.

| Variable              | Valeur par défaut | Description                                                      |
|-----------------------|-------------------|------------------------------------------------------------------|
| `AUTO_REBOOT`         | `true`            | Active le redémarrage automatique si requis                      |
| `FORCE_REBOOT`        | `false`           | Forcer le redémarrage même si le système ne le demande pas       |
| `DNF_OPTIMIZE`        | `false`           | Active l’optimisation de DNF (utile si l’option n’est pas passée)|
| `SELF_UPDATE`         | `true`            | Auto-mise à jour du script depuis GitHub                         |
| `UPDATE_APPS`         | `true`            | Mise à jour des Flatpak et des Snap                              |
| `PVE_HEALTH_TIMEOUT`  | `1800`            | Cluster Proxmox : attente maximale (s) d’un cluster sain         |
| `PVE_HEALTH_INTERVAL` | `5`               | Cluster Proxmox : intervalle (s) entre deux vérifications        |
| `PACKAGE_TIMEOUT`     | `3600`            | Commande de mise à jour ou de nettoyage des paquets |
| `APP_TIMEOUT`         | `1200`            | Commande Flatpak ou Snap |
| `SNAPSHOT_TIMEOUT`    | `60`              | Lecture des inventaires |
| `PROBE_TIMEOUT`       | `30`              | Contrôles du système et commande de redémarrage |
| `SUMMARY_MAX_LINES`   | `20`              | Résumé final : nombre maximal de lignes par section              |
| `LOG_FILE`            | `/var/log/update-linux.log` | Fichier de log du résumé (`LOG_FILE=` désactive le log)           |
| `LOG_MAX_SIZE`        | `1048576`         | Taille (octets) au-delà de laquelle le log est archivé en `.1`   |

---

## 🔚 Codes de sortie

| Code | Signification                                                  |
|------|----------------------------------------------------------------|
| `0`  | Succès                                                         |
| `1`  | Erreur (option inconnue, pas de sudo, autre exécution en cours…) |
| `2`  | Distribution ou gestionnaire de paquets non pris en charge     |
| `3`  | Redémarrage bloqué par le contrôle Proxmox |
| `4`  | Bilan partiel, consulter les avertissements du journal |
| `124`, `137` | Délai dépassé ou arrêt forcé d’une commande bloquante |

Une transaction ou une commande de redémarrage en échec peut aussi transmettre directement son propre code. Un inventaire défaillant désactive la comparaison correspondante. Le script poursuit les autres phases si la mise à jour des applications ou du script échoue.

---

## 🚀 Installation

Prérequis principaux pour l’installation et les mises à jour signées — Bash, GNU coreutils, `flock`, curl et OpenSSL. Proxmox nécessite également Python 3 et ses modules Perl Proxmox habituels. Un verrou local dans `/run/update-linux/run.lock` couvre aussi la relance après remplacement du script.

Obtenir d’abord la clé publique `update-release.pem` par un canal de confiance, puis lancer ces commandes depuis le dossier qui la contient. Le rôle Ansible `scripts` fournit sa propre copie de la clé.

```bash
(
    set -e
    dossier=$(mktemp -d)
    trap 'rm -rf -- "$dossier"' EXIT
    url=https://raw.githubusercontent.com/demoniak-network/update-linux/main/update
    curl -q -fsSL --proto '=https' --max-time 30 "$url" -o "$dossier/update"
    curl -q -fsSL --proto '=https' --max-time 30 "$url.sig" -o "$dossier/update.sig"
    base64 -d "$dossier/update.sig" > "$dossier/signature"
    openssl dgst -sha256 -verify update-release.pem -signature "$dossier/signature" "$dossier/update"
    bash -n "$dossier/update"
    sudo install -Dm755 "$dossier/update" /usr/local/bin/update
)
```

La version 2.48.5 vérifie les versions ultérieures avec la clé publique intégrée avant le remplacement atomique. Les anciens scripts ne vérifient pas leur première migration. Pour les futures publications, signer le fichier définitif avec la clé privée conservée hors du dépôt, puis publier `update` et `update.sig` ensemble.

```bash
set -o pipefail
openssl dgst -sha256 -sign "$CLE_PRIVEE" update | base64 > update.sig
openssl dgst -sha256 -verify update-release.pem -signature <(base64 -d update.sig) update
bash -n update
shellcheck update
python3 -m unittest discover -s tests
```

Exemple en tâche planifiée (sans question, sans redémarrage automatique). Le résumé va dans `/var/log/update-linux.log` ; la sortie complète (détail d’`apt`, `dnf`…) peut être gardée dans un autre fichier :

```bash
0 4 * * 0 /usr/local/bin/update --no-reboot >> /var/log/update-linux-sortie.log 2>&1
```

---

## Nouveautés

La [version 2.48.6](CHANGELOG.md) corrige le blocage d’APT en fin de mise à jour dans un terminal local ou SSH. Les commandes APT gardent leur affichage et leur délai de sécurité. Le cadre d’aide est de nouveau aligné sur 78 colonnes.
