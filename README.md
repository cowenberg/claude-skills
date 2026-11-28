# claude-skills

Mes compétences (skills) pour Claude, publiées sous forme de marketplace de plugins Claude Code.

## Plugins
| Plugin | Description |
|---|---|
| [bambu-3mf-projet](plugins/bambu-3mf-projet) | Livre une pièce à imprimer en 3D sous forme de projet Bambu Studio (.3mf) déjà paramétré pour une Bambu Lab A1, au lieu d'un simple STL. |
| [liens-achat-europe](plugins/liens-achat-europe) | Quand Claude conseille un article, 5 liens vérifiés vers des boutiques européennes fiables (sites Amazon européens compris) qui livrent dans votre pays, avec un comparatif prix + frais de port. |

## Installation (Claude Code)
```
/plugin marketplace add cowenberg/claude-skills
/plugin install bambu-3mf-projet@claude-skills
/plugin install liens-achat-europe@claude-skills
```
Mise à jour : `/plugin marketplace update claude-skills`.

**claude.ai / application Claude** : compressez le dossier `plugins/<plugin>/skills/<skill>` en .zip et ajoutez-le dans Paramètres → Capacités → Compétences.

## Licence
MIT, voir [LICENSE](LICENSE).
