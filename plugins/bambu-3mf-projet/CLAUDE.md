# Plugin « bambu-3mf-projet »

Plugin Claude Code qui livre des pièces à imprimer en 3D sous forme de projets Bambu Studio (.3mf) déjà paramétrés. Il fait partie du marketplace `claude-skills` (voir le `CLAUDE.md` à la racine du dépôt). Les chemins ci-dessous sont relatifs à `plugins/bambu-3mf-projet/`.

## Structure
- `.claude-plugin/plugin.json` : manifeste du plugin (version).
- `skills/bambu-3mf-projet/SKILL.md` : la compétence (méthode ; taille et SHA-256 du projet modèle).
- `skills/bambu-3mf-projet/modele_A1.3mf` : le projet modèle intégré.
- `skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py` : le script (Python 3 seul ; `--audit` cherche les données personnelles d'un .3mf).
- `README.md` : présentation et installation du plugin.

## Règles
- Ne jamais committer de données personnelles : avant tout commit, vérifier qu'aucun `DesignerUserId` non vide, numéro de série, adresse IP ou code d'accès d'imprimante n'apparaît dans le projet modèle.
- Après modification du projet modèle intégré, recalculer et mettre à jour son SHA-256 et sa taille dans `SKILL.md`.

## Publier une mise à jour
1. Mettre à jour le contenu (`SKILL.md`, `README.md`…).
2. Si le projet modèle intégré change : vérifier qu'il ne contient aucune donnée personnelle (`DesignerUserId` vide, aucun numéro de série, adresse IP ou code d'accès ; `python3 skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py --audit skills/bambu-3mf-projet/modele_A1.3mf` aide à le vérifier), puis recalculer son SHA-256 et sa taille et les reporter dans `SKILL.md`.
3. Incrémenter `version` dans `.claude-plugin/plugin.json` (1.0.0 → 1.0.1 pour une correction, 1.1.0 pour une nouveauté).
4. `git add`, commit avec un message clair, puis `git push`.
5. Les utilisateurs récupèrent la mise à jour avec `/plugin marketplace update claude-skills`.
