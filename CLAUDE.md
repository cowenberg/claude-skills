# Projet : plugin Claude Code « bambu-3mf-projet »

Ce dépôt contient un plugin Claude Code qui livre des pièces à imprimer en 3D sous forme de projets Bambu Studio (.3mf) déjà paramétrés.

## Structure
- `.claude-plugin/plugin.json` : manifeste du plugin.
- `.claude-plugin/marketplace.json` : permet `/plugin marketplace add <utilisateur>/bambu-3mf-projet`.
- `skills/bambu-3mf-projet/SKILL.md` : la compétence (méthode, script, projet modèle intégré en base64 + SHA-256).
- `README.md` : présentation et installation.

## Règles
- Ne jamais committer de données personnelles : avant tout commit, vérifier qu'aucun `DesignerUserId` non vide, numéro de série, adresse IP ou code d'accès d'imprimante n'apparaît dans le projet modèle.
- Après modification du projet modèle intégré, recalculer et mettre à jour son SHA-256 et sa taille dans `SKILL.md`.

## Publication sur GitHub (première fois)
1. Remplacer `OWNER` dans `.claude-plugin/marketplace.json` et `<utilisateur>` dans `README.md` par le nom d'utilisateur GitHub.
2. `git init && git add . && git commit -m "bambu-3mf-projet 1.0.0"`
3. `gh repo create bambu-3mf-projet --public --source . --push`
