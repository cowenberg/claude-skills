# Dépôt « claude-skills »

Marketplace de plugins Claude Code regroupant mes compétences (skills). Chaque plugin a son propre `CLAUDE.md` avec ses règles : le lire avant de modifier ce plugin.

## Structure
- `.claude-plugin/marketplace.json` : le marketplace `claude-skills` ; liste chaque plugin avec `source: "./plugins/<nom>"`.
- `plugins/<nom>/` : un plugin (`.claude-plugin/plugin.json`, `skills/<skill>/SKILL.md`, `README.md`, `CLAUDE.md`).
- `README.md` : liste des plugins et installation.
- `LICENSE` : licence MIT, valable pour tout le dépôt.

Plugins actuels : `bambu-3mf-projet`, `liens-achat-europe`.

## Règles
- Ne jamais committer de données personnelles (nom, e-mail, identifiants de compte, adresses IP, clés, numéros de série).
- Commits avec l'identité GitHub `cowenberg` et son adresse noreply, jamais l'e-mail personnel.

## Ajouter un plugin
1. Créer `plugins/<nom>/` avec `.claude-plugin/plugin.json` (name, version 1.0.0, description, author, repository, license) et `skills/<nom>/SKILL.md`.
2. L'ajouter dans `plugins` de `.claude-plugin/marketplace.json` avec `"source": "./plugins/<nom>"`.
3. L'ajouter au tableau du `README.md`.

## Publier une mise à jour
1. Suivre la procédure du `CLAUDE.md` du plugin concerné (contenu, vérifications, `version` dans son `plugin.json`).
2. `git add`, commit avec un message clair, puis `git push`.
3. Les utilisateurs récupèrent la mise à jour avec `/plugin marketplace update claude-skills`.
