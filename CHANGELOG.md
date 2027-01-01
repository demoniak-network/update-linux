# 📝 Changelog – update-linux

Toutes les modifications notables du script sont listées ici.

---

## [2.48.6] – 2027-01-01
- Correction du blocage en fin de mise à jour APT dans un terminal local ou SSH. Les commandes APT reçoivent une entrée vide et le script conserve le clavier pour la question de redémarrage.
- Alignement de la bordure droite sur la ligne « Dépôt » du cadre d’aide.
- Tests de non-régression avec un pseudo-terminal et contrôle de la largeur des lignes de l’aide.

---

## [2.48.5] – 2026-12-30
- Redémarrage Proxmox dès validation des services et de Ceph. En cluster, vérification du quorum, des membres, des votes et du nouveau démarrage du nœud précédent sous coordination avec Ansible.
- Suppression du délai aléatoire. Contrôle immédiat puis nouvel essai toutes les cinq secondes en cas de besoin.
- Configuration persistante dans `/etc/update-linux.conf`, option `--version` et priorité de `--no-reboot`.
- Vérification de la signature des futures versions, installation atomique et verrou stable pendant la relance.
- Délais configurables, traitement strict des erreurs de dépôts APT, comparaison des noyaux de même famille et journalisation des échecs de redémarrage.
- Code 4 pour les bilans partiels. Un inventaire en échec ne génère plus de suppressions fictives.
- Tests locaux des gestionnaires de paquets, des contrôles Proxmox, des réservations concurrentes et des mises à jour signées.

---

## [2.48.4] – 2026-12-26
### 🐛 Correction
- Sur Fedora, `dnf needs-restarting` ignore les dépôts sans cache local et poursuit la vérification avec les paquets installés et les avis disponibles en cache.

---

## [2.48.3] – 2026-12-26
### 🐛 Correction
- La vérification télécharge le script depuis l’API GitHub, car le téléchargement direct peut rester en cache même avec un paramètre variable. Si l’API est indisponible, le script avertit l’utilisateur et tente le téléchargement direct.

---

## [2.48.2] – 2026-12-26
### 🐛 Correction
- La vérification de version ajoute un paramètre variable à l’URL GitHub et demande la revalidation du cache pour éviter d’afficher une ancienne version après publication.

---

## [2.48.1] – 2026-12-26
### 🐛 Correction
- Sur Fedora, la vérification du redémarrage utilise le cache DNF avant son nettoyage pour éviter une demande invisible de confirmation de clé GPG. Le contrôle `needs-restarting` est limité à 30 secondes.

---

## [2.48.0] – 2026-12-06
### 🔄 Changement
- Le dépôt du script passe de GitLab à GitHub : https://github.com/pamart/update-linux.
- L’auto-mise à jour télécharge désormais le script depuis `https://raw.githubusercontent.com/pamart/update-linux/main/update`. Les copies installées en 2.47.0 ou avant récupèrent cette version depuis GitLab, puis se mettent à jour depuis GitHub.
- Commande d’installation du README mise à jour.

---

## [2.47.0] – 2026-11-29
### ✨ Ajout
- Fichier de log (`LOG_FILE`, `/var/log/update-linux.log` par défaut) : un bloc par exécution avec date, machine, version du script, options, résumé et issue (redémarrage lancé, annulé, reporté, non effectué, interruption ou échec avec son code).
- Archivage du log en `.1` au-delà de `LOG_MAX_SIZE` (1 Mio par défaut).
- Option `--no-log` pour ne pas écrire dans le log.
- Un problème d’écriture du log affiche un avertissement sans bloquer le script.

---

## [2.46.0] – 2026-11-29
### ✨ Ajout
- Résumé final avant le redémarrage : paquets mis à jour (version avant → après), installés et supprimés, Flatpak et Snap, noyau et raison du redémarrage. Calculé en comparant la liste des paquets installés avant et après (`dpkg-query`, `rpm -qa`, `pacman -Q`, `flatpak list`, `snap list`).
- Une seule ligne de résumé quand rien n’a changé.
- Variable `SUMMARY_MAX_LINES` (20 par défaut) : nombre maximal de lignes par section.

---

## [2.45.1] – 2026-11-29
### ✨ Ajout
- Cluster Proxmox VE : délai aléatoire entre 0 et `PVE_REBOOT_MAX_DELAY` secondes (900 par défaut, `0` pour désactiver) avant le redémarrage automatique, puis vérification de l’état du cluster. Les nœuds planifiés à la même heure ne redémarrent plus ensemble. Pas de délai quand on répond « o » à la question de redémarrage.

---

## [2.45.0] – 2026-11-29
### ✨ Ajout
- Détection de la famille de distribution avec `ID_LIKE` : les dérivées de Debian/Ubuntu (Pop!_OS, elementary, Kali, Raspbian…) et de RHEL/Fedora (Oracle Linux, Amazon Linux…) sont prises en charge.
- `yum` est utilisé quand `dnf` n’existe pas (RHEL/CentOS 7, Amazon Linux 2).
- Détection des conteneurs avec `systemd-detect-virt` (LXC, Docker, Podman, WSL), fiable même sans root.
- openSUSE / SLES avec Zypper (`update`, ou `dup` pour Tumbleweed et Slowroll). Redémarrage détecté avec `zypper needs-rebooting`.
- Arch / Manjaro / EndeavourOS avec Pacman, suppression des paquets orphelins et nettoyage du cache. Redémarrage détecté par l’absence des modules du noyau actif.
- Mise à jour des Flatpak et des Snap s’ils sont installés (option `--no-apps` pour la désactiver).
- Cluster Proxmox VE : avant de redémarrer, le script attend que le cluster soit sain (quorum, tous les nœuds présents, Ceph `HEALTH_OK`). Au bout de 30 minutes, il abandonne sans redémarrer (code de sortie 3).
- Verrou avec `flock` : une seule exécution à la fois.
- Option `--no-self-update` (variable `SELF_UPDATE`) pour désactiver l’auto-mise à jour.

### 🛠 Correction
- Passage depuis les versions ≤ 2.44.4 : les options collées en un seul argument par l’ancienne auto-mise à jour sont séparées.
- APT : `DEBIAN_FRONTEND` et `NEEDRESTART_SUSPEND` sont maintenant transmis à `apt` (sudo les effaçait). Les fichiers de config modifiés localement sont conservés sans question (`--force-confdef`, `--force-confold`).
- Auto-mise à jour : les options sont conservées à la relance (plusieurs options arrivaient collées en un seul argument).
- Auto-mise à jour : le fichier téléchargé doit être un script bash valide, sinon la mise à jour est annulée. Le propriétaire du script installé est conservé.
- Exécution non interactive (cron, Ansible, ssh sans terminal) : plus aucune question n’est posée, le script ne s’arrête plus avant la mise à jour sur RHEL/Fedora.
- Redémarrage : détection avec `dnf needs-restarting` (DNF 5). Seul le code de retour 1 signale un redémarrage nécessaire.
- `--dnf-optimize` ne repose plus la question de l’optimisation DNF.

### ✅ Amélioration
- `--help` s’affiche sans vérifier les mises à jour sur GitLab.
- Les fichiers temporaires sont supprimés.
- `clear` seulement si la sortie est un terminal.

---

## [2.44.2] – 2025-08-11
### 🛠 Correction
- LXC : mise à jour du bloc de détection noyau. Le script ne lit plus `/boot` dans les conteneurs et ne signale plus de faux positifs.

---

## [2.44.0] – 2025-07-31
### ✨ Ajout
- Détection automatique si `/etc/dnf/dnf.conf` n’est pas optimisé.
- Si des options manquent, le script propose à l'utilisateur de les appliquer.
- Activation dynamique de `--dnf-optimize` si accepté.

---

## [2.43.0] – 2025-07-31
### ✅ Amélioration
- L’option `--dnf-optimize` modifie désormais proprement le fichier `dnf.conf` :
  - Remplace ou ajoute uniquement les options nécessaires
  - Fait une sauvegarde horodatée
  - Ne supprime pas les personnalisations existantes

---

## [2.42.0] – 2025-07-31
### ✨ Ajout
- Option `--dnf-optimize` pour accélérer les mises à jour DNF
- Création d’un `dnf.conf` optimisé si l’option est spécifiée

---

## [2.41.0] – 2025-07-30
### ✅ Amélioration
- Variables `AUTO_REBOOT` et `FORCE_REBOOT` déplacées en haut pour modification facile
- Option `--help` / `-h` ajoutée pour afficher le cartouche et quitter
- Aide détaillée incluse dans le cartouche au lancement

---

## [2.40.2] – 2025-07-30
### 🛠 Correction
- Détection fiable d’un redémarrage nécessaire en comparant noyau actif vs. installé
- Mise à jour du cartouche avec les options disponibles

---

## [2.40.1] – 2025-06-01
### 📦 Initialisation
- Version publique du script avec mise à jour automatique depuis GitLab
- Support APT et DNF avec nettoyage, redémarrage et détection système
