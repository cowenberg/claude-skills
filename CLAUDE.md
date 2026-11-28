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

## Publier une mise à jour
1. Mettre à jour le contenu (`SKILL.md`, `README.md`…).
2. Si le projet modèle intégré change : vérifier qu'il ne contient aucune donnée personnelle (`DesignerUserId` vide, aucun numéro de série, adresse IP ou code d'accès), puis recalculer son SHA-256 et sa taille et les reporter dans `SKILL.md`.
3. Incrémenter `version` dans `.claude-plugin/plugin.json` (1.0.0 → 1.0.1 pour une correction, 1.1.0 pour une nouveauté).
4. `git add`, commit avec un message clair, puis `git push`.
5. Les utilisateurs récupèrent la mise à jour avec `/plugin marketplace update bambu-3mf-projet`.
