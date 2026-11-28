# Projet : plugin Claude Code « liens-achat-europe »

Compétence générique : liens d'achat vérifiés vers des boutiques européennes fiables qui livrent dans le pays de l'utilisateur (pays déduit du contexte, sinon demandé).

## Structure
- `.claude-plugin/plugin.json` : manifeste du plugin.
- `.claude-plugin/marketplace.json` : permet `/plugin marketplace add cowenberg/liens-achat-europe`.
- `skills/liens-achat-europe/SKILL.md` : la compétence (rédigée en anglais pour être utilisable par tous ; Claude répond dans la langue de l'utilisateur).
- `skills/liens-achat-europe/references/retailers.md` : boutiques connues par pays et par domaine (point de départ, à confirmer par recherche).
- `README.md` : présentation et installation (EN + FR).
- `LICENSE` : licence MIT.

## Règles
- Ne jamais committer de données personnelles (adresse, e-mail, numéros de commande…).
- Garder la compétence générique : aucun pays ou utilisateur codé en dur.
- À chaque changement de la compétence, augmenter `version` dans `plugin.json`, commit, `git push`. Les utilisateurs mettent à jour avec `/plugin marketplace update liens-achat-europe`.
