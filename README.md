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
- Détection si un redémarrage est requis (y compris noyau installé ≠ noyau actif)
- Résumé final : paquets mis à jour (version avant → après), installés et supprimés
- Fichier de log `/var/log/update-linux.log` avec le résumé et l’issue de chaque exécution
- Redémarrage automatique (avec barre de progression)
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
📋 Résumé : le système était déjà à jour, aucun paquet modifié (APT, 12 s).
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

📋 Résumé : le système était déjà à jour, aucun paquet modifié (APT, 14 s).

══════ 2026-12-06 04:00:09 — pve1 — update 2.47.0 ══════

┌────────────────────────────────────────────────────────────────────────────┐
│ 📋 Résumé de la mise à jour                                                │
└────────────────────────────────────────────────────────────────────────────┘
🖥️  pve1 — Debian GNU/Linux 12 (bookworm) — APT — durée : 3 min 42 s
...
🔁 Redémarrage : nécessaire (nouveau noyau)
🔁 Redémarrage lancé (04:16:31).
```

- La dernière ligne du bloc indique l’issue : redémarrage lancé, annulé (cluster Proxmox pas sain), reporté, non effectué (`--no-reboot`), interruption (Ctrl+C) ou échec de la mise à jour avec son code de sortie.
- Au-delà de `LOG_MAX_SIZE` (1 Mio par défaut), le log est renommé en `update-linux.log.1` et un nouveau fichier commence. Une seule archive est gardée.
- Un problème d’écriture affiche un avertissement mais n’arrête jamais le script.
- Pour désactiver le log : option `--no-log`, ou `LOG_FILE=""` en haut du script.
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
- Pour désactiver cette étape : option `--no-apps`, ou `UPDATE_APPS=false` en haut du script.

---

## 🖧 Cluster Proxmox VE

Sur un nœud membre d’un cluster (présence de `/etc/pve/corosync.conf`), avant un redémarrage automatique, le script attend d’abord un délai aléatoire entre 0 et `PVE_REBOOT_MAX_DELAY` secondes (15 minutes par défaut). Ainsi, des nœuds planifiés à la même heure ne redémarrent pas ensemble. Ce délai ne s’applique pas quand tu réponds « o » à la question de redémarrage.

Il vérifie ensuite que le cluster est sain :

- quorum atteint (`pvecm status` → `Quorate: Yes`) ;
- tous les nœuds présents (`Total votes` = `Expected votes`) ;
- Ceph en `HEALTH_OK`, s’il est utilisé sur le cluster.

Tant que ce n’est pas le cas, il attend et revérifie toutes les `PVE_HEALTH_INTERVAL` secondes (30 par défaut). Au bout de `PVE_HEALTH_TIMEOUT` secondes (30 minutes par défaut), il abandonne **sans redémarrer** et se termine avec le code 3.

💡 Le délai aléatoire réduit fortement le risque, sans l’annuler : un nœud qui commence à redémarrer reste compté dans le cluster tant qu’il n’est pas arrêté (arrêt des VM compris). Pour être tranquille, décale aussi les horaires de cron entre les nœuds (par exemple 30 minutes d’écart).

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
| `--help`, `-h`     | Affiche l’aide sans exécuter la mise à jour                  |

---

## 🛠️ Variables configurables

Les variables suivantes peuvent être modifiées en haut du script :

| Variable              | Valeur par défaut | Description                                                      |
|-----------------------|-------------------|------------------------------------------------------------------|
| `AUTO_REBOOT`         | `true`            | Active le redémarrage automatique si requis                      |
| `FORCE_REBOOT`        | `false`           | Forcer le redémarrage même si le système ne le demande pas       |
| `DNF_OPTIMIZE`        | `false`           | Active l’optimisation de DNF (utile si l’option n’est pas passée)|
| `SELF_UPDATE`         | `true`            | Auto-mise à jour du script depuis GitHub                         |
| `UPDATE_APPS`         | `true`            | Mise à jour des Flatpak et des Snap                              |
| `PVE_HEALTH_TIMEOUT`  | `1800`            | Cluster Proxmox : attente maximale (s) d’un cluster sain         |
| `PVE_HEALTH_INTERVAL` | `30`              | Cluster Proxmox : intervalle (s) entre deux vérifications        |
| `PVE_REBOOT_MAX_DELAY`| `900`             | Cluster Proxmox : délai aléatoire max (s) avant redémarrage auto (`0` = aucun) |
| `SUMMARY_MAX_LINES`   | `20`              | Résumé final : nombre maximal de lignes par section              |
| `LOG_FILE`            | `/var/log/update-linux.log` | Fichier de log du résumé (`""` = pas de log)           |
| `LOG_MAX_SIZE`        | `1048576`         | Taille (octets) au-delà de laquelle le log est archivé en `.1`   |

---

## 🔚 Codes de sortie

| Code | Signification                                                  |
|------|----------------------------------------------------------------|
| `0`  | Succès                                                         |
| `1`  | Erreur (option inconnue, pas de sudo, autre exécution en cours…) |
| `2`  | Distribution ou gestionnaire de paquets non pris en charge     |
| `3`  | Redémarrage annulé : cluster Proxmox pas sain                  |

---

## 🚀 Installation

Exécute cette commande sur n’importe quelle machine :

```bash
curl -fsSL https://raw.githubusercontent.com/pamart/update-linux/main/update -o /tmp/update
sudo install -Dm755 /tmp/update /usr/local/bin/update
```

Exemple en tâche planifiée (sans question, sans redémarrage automatique). Le résumé va dans `/var/log/update-linux.log` ; la sortie complète (détail d’`apt`, `dnf`…) peut être gardée dans un autre fichier :

```bash
0 4 * * 0 /usr/local/bin/update --no-reboot >> /var/log/update-linux-sortie.log 2>&1
```

---

## Nouveautés

- **2.47.0** : fichier de log `/var/log/update-linux.log` avec le résumé et l’issue de chaque exécution (option `--no-log`).
- **2.46.0** : résumé final de ce qui a été mis à jour (paquets, Flatpak, Snap), avec les versions avant et après.
- **2.45.1** : délai aléatoire (15 minutes max) avant le redémarrage automatique d’un nœud de cluster Proxmox.
- **2.45.0** : openSUSE (Zypper) et Arch (Pacman), Flatpak et Snap, protection des clusters Proxmox avant redémarrage, verrou d’exécution, option `--no-self-update`, prise en charge des dérivées (via `ID_LIKE`) et de `yum`, meilleure détection des conteneurs, corrections pour les exécutions non interactives et l’auto-mise à jour. Voir le [CHANGELOG](CHANGELOG.md).
- **2025-08-11** : compatibilité conteneurs LXC : correction de la détection de noyau et ignorance du reboot côté conteneur.
