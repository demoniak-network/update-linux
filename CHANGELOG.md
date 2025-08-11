## [2.44.2] - 2025-08-11
### Fixed
- LXC: mise à jour du bloc de détection noyau. Le script ne lit plus `/boot` dans les conteneurs et ne signale plus de faux positifs.

# 📝 Changelog – update-linux

Toutes les modifications notables du script sont listées ici.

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