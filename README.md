# 🔧 update-linux

**Script intelligent de mise à jour pour distributions Linux APT/DNF avec reboot automatique, détection de version, et mise à jour auto depuis GitLab.**

---

## ✨ Fonctionnalités

- Détection automatique de la distribution (`apt` ou `dnf`)
- Mise à jour complète du système
- Nettoyage (`autoremove`, `autoclean`)
- Détection si un redémarrage est requis
- Redémarrage automatique (avec barre de progression)
- Options pour forcer ou ignorer le redémarrage
- Mise à jour automatique du script depuis GitLab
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

| Option           | Description                                |
|------------------|--------------------------------------------|
| `--no-reboot`    | Ne pas redémarrer automatiquement          |
| `--force-reboot` | Forcer un redémarrage même si pas requis   |

---

## 🚀 Installation

Exécute cette commande sur n’importe quelle machine :

```bash
curl -fsSL https://gitlab.com/demoniak/update-linux/-/raw/main/update -o /tmp/update
sudo install -Dm755 /tmp/update /usr/local/bin/update
```