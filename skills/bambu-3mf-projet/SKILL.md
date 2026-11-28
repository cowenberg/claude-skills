---
name: "bambu-3mf-projet"
description: "Livrer une pièce à imprimer en 3D sous forme de projet Bambu Studio (.3mf) déjà paramétré (imprimante, filament, profil, parois, remplissage), au lieu d'un STL seul. À utiliser dès qu'il faut concevoir, modéliser (OpenSCAD…) ou convertir une pièce à imprimer sur une imprimante Bambu Lab (A1 par défaut), ou quand l'utilisateur demande un .3mf, un fichier pour Bambu Studio ou une pièce « prête à imprimer »."
---

# Projet Bambu Studio (.3mf) prêt à imprimer

Pour toute pièce à imprimer, livrer un **projet .3mf Bambu Studio contenant directement les bons réglages**, pas un STL seul : l'utilisateur n'a plus qu'à ouvrir, trancher et imprimer.

## Règle clé
Bambu Studio refuse les réglages d'un 3MF qui ne contient pas un `Metadata/project_settings.config` complet (~580 paramètres) au format de sa version : il affiche « configuration invalide / chargement de la géométrie seule ». Ne jamais fabriquer ce fichier de zéro. **Toujours partir d'un projet .3mf enregistré par Bambu Studio** et ne remplacer que la pièce et les réglages voulus.

## Fichiers de la compétence
Dans le répertoire de cette compétence (celui qui contient ce `SKILL.md`) :
- `modele_A1.3mf` : projet modèle par défaut (voir « Projet modèle par défaut »).
- `scripts/bambu_3mf_from_template.py` : construit le projet. Python 3 seul, sans dépendance.

Si l'utilisateur joint un projet .3mf enregistré par son Bambu Studio, l'utiliser à la place du modèle par défaut avec `--template`. Le lui demander s'il utilise une autre imprimante, une autre version de Bambu Studio ou d'autres filaments que le modèle par défaut.

## Étapes
1. Modéliser la pièce et l'exporter en STL **dans son orientation d'impression** (face la plus large et plate sur le plateau, pas de surplomb : par ex. lamages ouverts vers le haut, jamais au plafond d'un lamage). Préférer des facettes exactes (OpenSCAD, CadQuery…) à un marching cubes : maillage fermé et léger.
2. Demander à l'utilisateur dans quel emplacement AMS se trouve le filament voulu, sauf s'il l'a déjà indiqué.
3. Construire le projet (copier le script dans le répertoire de travail si le répertoire de la compétence est en lecture seule) :
   `python3 <répertoire de la compétence>/scripts/bambu_3mf_from_template.py PIECE.stl SORTIE.3mf --name NOM --extruder 3 --set wall_loops=6 ...`
   - `--extruder` : emplacement AMS (1 à 4 avec le modèle par défaut).
   - `--set` : uniquement des clés existant déjà dans le project_settings du modèle (le script refuse les clés inconnues). Valeurs utiles : `layer_height`, `wall_loops`, `top_shell_layers`, `bottom_shell_layers`, `sparse_infill_density` (ex. `40%`), `sparse_infill_pattern` (ex. `gyroid`), `ironing_type` (`no ironing` / `top` / `topmost` / `solid`), `enable_support` (`0`/`1`).
   - `--template AUTRE.3mf` : projet modèle fourni par l'utilisateur.
4. Lire la sortie du script :
   - « ATTENTION maillage non ferme » : corriger la pièce et recommencer, ne pas livrer.
   - « piece trop grande » : la pièce dépasse le volume d'impression du modèle. La réorienter ou la découper.
   - « donnees personnelles videes » : normal avec un projet fourni par l'utilisateur, le script a vidé ces champs.
   - Vérifier dimensions, nombre de triangles, emplacement AMS et réglages modifiés.
5. Envoyer le .3mf à l'utilisateur (avec SendUserFile s'il est disponible, sinon en indiquant son chemin) et, si utile, la source OpenSCAD. Rappeler de vérifier le tranchage avant d'imprimer.

Pour vérifier un projet sans rien construire : `python3 .../bambu_3mf_from_template.py --audit PROJET.3mf` liste les données personnelles trouvées (identifiant de compte, adresse d'imprimante, clé d'API, IP, e-mail).

## Réglages de référence (pièce fonctionnelle en PLA)
6 parois ; 6 couches pleines dessus et dessous ; remplissage 40 % gyroïde ; lissage de la surface du dessus ; sans supports. Ce sont les réglages du modèle par défaut. Trou taraudé directement dans le plastique : avant-trou de 5,4 mm pour une vis 1/4"-20.

## Limites
- Une seule pièce par projet : le modèle ne contient qu'un objet. Pour plusieurs pièces sur un plateau, demander un modèle contenant le même nombre d'objets ou adapter le script.
- Le script conserve imprimante, filaments et plateau du modèle.

## Projet modèle par défaut
`modele_A1.3mf` : Bambu Studio 02.08.02.61, Bambu Lab A1 buse 0.4, plateau PEI texturé, 4 × Bambu PLA Basic @BBL A1, profil 0.16mm Optimal @BBL A1 (6 parois, 6/6 couches pleines, 40 % gyroïde, lissage du dessus). Pièce retirée (maillage vide), aucune donnée personnelle. 14 879 octets, SHA-256 `e4c6995def922cdec40f6937d40133c291ffbed003aedbbbe005b23454a5f84a`.
