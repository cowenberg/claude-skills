# bambu-3mf-projet

Compétence (skill) pour Claude : livrer une pièce à imprimer en 3D sous forme de **projet Bambu Studio (.3mf) déjà paramétré**, au lieu d'un simple STL.

Bambu Studio n'accepte les réglages d'un 3MF que s'il contient la configuration complète du projet (imprimante, filaments, profil, ~580 paramètres) au format de sa version. Sinon, il ne charge que la géométrie. La compétence part donc d'un vrai projet Bambu Studio (intégré, sans la pièce ni données personnelles) et n'y remplace que la pièce, l'emplacement AMS et les réglages voulus.

## Contenu
- `skills/bambu-3mf-projet/SKILL.md` : la méthode, le script `bambu_3mf_from_template.py` et le projet modèle intégré (encodé en base64, vérifié par SHA-256).

## Projet modèle intégré
Bambu Studio 02.08.02.61 · Bambu Lab A1, buse 0.4 · plateau PEI texturé · 4 × Bambu PLA Basic @BBL A1 · profil 0.16mm Optimal @BBL A1 (6 parois, 6/6 couches pleines, remplissage 40 % gyroïde, lissage du dessus).

Pour une autre imprimante, une autre version de Bambu Studio ou d'autres filaments, joignez un projet .3mf enregistré par votre Bambu Studio : la compétence l'utilisera comme modèle.

## Installation (Claude Code)
```
/plugin marketplace add cowenberg/bambu-3mf-projet
/plugin install bambu-3mf-projet@bambu-3mf-projet
```
Ou copiez le dossier `skills/bambu-3mf-projet` dans vos compétences.

## Limites
- Une seule pièce par projet.
- Non affilié à Bambu Lab. Vérifiez toujours le tranchage avant d'imprimer.
