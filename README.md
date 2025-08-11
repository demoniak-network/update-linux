# 🔧 update-linux

**Script intelligent de mise à jour pour distributions Linux APT/DNF avec reboot automatique, détection de noyau, et mise à jour auto depuis GitLab.**

---

## ✨ Fonctionnalités

- Détection automatique de la distribution (`apt` ou `dnf`)
- Mise à jour complète du système
- Nettoyage (`autoremove`, `autoclean`)
- Détection si un redémarrage est requis (y compris noyau installé ≠ noyau actif)
- Redémarrage automatique (avec barre de progression)
- Options pour forcer ou ignorer le redémarrage
- Mise à jour automatique du script depuis GitLab
- Affichage d’une aide avec `--help` ou `-h`
- Compatible avec `sudo` ou exécution root
- Interface propre avec icônes pour les logs

---

## ✅ Distributions compatibles

| OS / Distro         | Support |
|---------------------|---------|
| Ubuntu (20.04+)     | ✅      |
| Debian (9+)         | ✅      |
| Linux Mint          | ✅      |
| Zorin OS            | ✅      |
| RHEL / CentOS       | ✅      |
| Rocky / AlmaLinux   | ✅      |
| Fedora              | ✅      |

---

## ⚙️ Options de ligne de commande

| Option             | Description                                                  |
|--------------------|--------------------------------------------------------------|
| `--no-reboot`      | Ne pas redémarrer automatiquement après mise à jour          |
| `--force-reboot`   | Forcer un redémarrage même si non détecté comme nécessaire   |
| `--dnf-optimize`   | Optimise DNF (miroirs rapides, téléchargements parallèles…)  |
| `--help`, `-h`     | Affiche l’aide sans exécuter la mise à jour                  |
---

## 🛠️ Variables configurables

Les variables suivantes peuvent être modifiées en haut du script :

| Variable         | Valeur par défaut | Description                                                      |
|------------------|-------------------|------------------------------------------------------------------|
| `AUTO_REBOOT`    | `true`            | Active le redémarrage automatique si requis                      |
| `FORCE_REBOOT`   | `false`           | Forcer le redémarrage même si le système ne le demande pas       |
| `DNF_OPTIMIZE`   | `false`           | Active l’optimisation de DNF (utile si l’option n’est pas passée)|

---

## 🚀 Installation

Exécute cette commande sur n’importe quelle machine :

```bash
curl -fsSL https://gitlab.com/demoniak/update-linux/-/raw/main/update -o /tmp/update
sudo install -Dm755 /tmp/update /usr/local/bin/update


## Nouveauté (2025-08-11)
- Compatibilité conteneurs LXC : correction de la détection de noyau et ignorance du reboot côté conteneur.