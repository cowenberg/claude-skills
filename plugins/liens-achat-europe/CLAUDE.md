# Plugin « liens-achat-europe »

Compétence générique : liens d'achat vérifiés vers des boutiques européennes fiables, y compris les sites Amazon européens, qui livrent dans le pays de l'utilisateur (pays déduit du contexte, sinon demandé).

## Structure
- `.claude-plugin/plugin.json` : manifeste du plugin (listé dans le marketplace `claude-skills` à la racine du dépôt).
- `skills/liens-achat-europe/SKILL.md` : la compétence (rédigée en anglais pour être utilisable par tous ; Claude répond dans la langue de l'utilisateur). La section 4 couvre les sites Amazon européens.
- `skills/liens-achat-europe/references/retailers.md` : boutiques connues par pays et par domaine (point de départ, à confirmer par recherche).
- `README.md` : présentation et installation (EN + FR).

## Règles
- Ne jamais committer de données personnelles (adresse, e-mail, numéros de commande…).
- Garder la compétence générique : aucun pays ou utilisateur codé en dur.
- À chaque changement de la compétence, augmenter `version` dans `plugin.json`, commit, `git push`. Les utilisateurs mettent à jour avec `/plugin marketplace update claude-skills`.
