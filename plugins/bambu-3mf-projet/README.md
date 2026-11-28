# bambu-3mf-projet

Compétence (skill) pour Claude : livrer une pièce à imprimer en 3D sous forme de **projet Bambu Studio (.3mf) déjà paramétré**, au lieu d'un simple STL.

Bambu Studio n'accepte les réglages d'un 3MF que s'il contient la configuration complète du projet (imprimante, filaments, profil, ~580 paramètres) au format de sa version. Sinon, il ne charge que la géométrie. La compétence part donc d'un vrai projet Bambu Studio (fourni, sans la pièce ni données personnelles) et n'y remplace que la pièce, l'emplacement AMS et les réglages voulus.

## Contenu
- `skills/bambu-3mf-projet/SKILL.md` : la méthode suivie par Claude.
- `skills/bambu-3mf-projet/modele_A1.3mf` : le projet modèle par défaut.
- `skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py` : le script qui construit le projet (Python 3, sans dépendance). Il vérifie aussi que le maillage est fermé, que la pièce tient dans le volume d'impression, et vide les données personnelles d'un projet modèle fourni par l'utilisateur.

## Projet modèle par défaut
Bambu Studio 02.08.02.61 · Bambu Lab A1, buse 0.4 · plateau PEI texturé · 4 × Bambu PLA Basic @BBL A1 · profil 0.16mm Optimal @BBL A1 (6 parois, 6/6 couches pleines, remplissage 40 % gyroïde, lissage du dessus).

Pour une autre imprimante, une autre version de Bambu Studio ou d'autres filaments, joignez un projet .3mf enregistré par votre Bambu Studio : la compétence l'utilisera comme modèle.

## Installation
**Claude Code**
```
/plugin marketplace add cowenberg/claude-skills
/plugin install bambu-3mf-projet@claude-skills
```
Mise à jour : `/plugin marketplace update claude-skills`.

**claude.ai / application Claude** : compressez le dossier `plugins/bambu-3mf-projet/skills/bambu-3mf-projet` en .zip et ajoutez-le dans Paramètres → Capacités → Compétences.

## Utilisation directe du script
Depuis `plugins/bambu-3mf-projet/` :
```
python3 skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py piece.stl piece.3mf --name piece --extruder 1 --set wall_loops=4
python3 skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py --audit mon_projet.3mf
```

## Limites
- Une seule pièce par projet.
- Non affilié à Bambu Lab. Vérifiez toujours le tranchage avant d'imprimer.

## Licence
MIT, voir [LICENSE](../../LICENSE).
