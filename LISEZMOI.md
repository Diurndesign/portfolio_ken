# Lipatech — site scroll 3D (Ken Lipari)

## Contenu du dossier

- `index.html` : le site (HTML/CSS/JS vanilla, aucune dépendance à part Google Fonts).
- `frames/d/` : images rendues pour écran large (1920×1080, WebP). `frames/m/` : images pour mobile (900×1600).
  - `A/` salle serveur → plongée dans le port RJ45 (72 images)
  - `B/` fibre optique OM4 (84 images) : connecteur LC duplex aqua, plongée dans la férule puis dans le cœur de 50 µm (speckle en face d'entrée), trajet rectiligne dans un cœur à gradient d'indice : rayons hélicoïdaux de même période, impulsions lumineuses, points de diffusion ; fin sur la face de sortie qui s'illumine (scène `B_fibre.blend`, générée par `blender/scene_fiber.py`, 1 unité = 25 µm). La lumière est rendue en cyan (en réalité 850 nm, infrarouge).
  - `C/` poste de travail → vue de face du moniteur (60 images)
- `blender/` : les 3 fichiers `.blend` et les scripts Python qui les génèrent.

## Mettre à jour le contenu (textes et couleurs)

Tout le contenu est dans `contenu.json` : accueil, parcours, formations, connaissances, à propos, intérêts, contact, liens et couleurs.

Méthode simple pour Ken :
1. Ouvrir le site avec `#edition` à la fin de l'adresse (ex. `https://lipatech.fr/#edition`).
2. Modifier les champs dans le panneau de droite : l'aperçu change en direct. On peut ajouter, supprimer et réordonner les postes, diplômes, groupes de compétences et intérêts. Les couleurs se changent avec les sélecteurs.
3. Cliquer sur « Télécharger contenu.json » (ou « Copier le JSON »), puis remplacer le fichier `contenu.json` sur l'hébergement (FTP, Vercel, etc.).

Le brouillon est gardé dans le navigateur tant que le fichier n'est pas remplacé. « Revenir au contenu publié » efface ce brouillon.
Les couleurs changent l'interface (accent, fond, textes), pas les images 3D, qui sont des rendus fixes.

Pour les développeurs : modifier `index.src.html`, puis lancer `python build.py` pour régénérer `index.html` (le contenu par défaut y est intégré en secours si `contenu.json` ne se charge pas).

## Images et LEDs animées

- Les rendus post-traités sont dans `frames/` (une image par fichier). Le site, lui, charge `atlas/` : les mêmes images regroupées par 4 (moins de requêtes, et l'hébergement Claude limite à 512 fichiers). Après un nouveau rendu : `python blender/post.py …` puis `python blender/atlas.py frames atlas`.
- La salle serveur existe en deux passes : `A` (toutes les LEDs allumées, images 1 à 72) et `Aoff` (toutes éteintes, images 1 à 64), rendues depuis `A_leds_on.blend` et `A_leds_off.blend` en 2240×1260 (desktop) et 1080×1920 (mobile), puis réduites. Chaîne : `FMT=png BLOOM=0.35 python blender/post.py rendus pp/d/A 86 1920`, puis `python blender/leds_pass.py pp/d/A pp/d/Aoff_raw pp/d/Aoff` (la passe éteinte ne garde que les LEDs, le reste est copié de la passe allumée), puis `python blender/atlas.py pp atlas`. Le navigateur mélange les deux à travers un masque aléatoire animé : chaque LED clignote en continu, même sans scroll. Les barres lumineuses restent fixes, comme sur du vrai matériel.

## Comment le site fonctionne

1. Un `<canvas>` fixe affiche l'image qui correspond à la position du scroll (avec un fondu entre deux images voisines pour lisser).
2. Chaque `<section class="ch">` indique quel plan (`data-ch`) et quelle plage d'images (`data-f`) elle pilote. Changer la hauteur d'une section change la vitesse de la caméra.
3. Les textes `.px` ont une profondeur `data-d` : plus elle est grande, plus ils glissent vite par rapport au décor (parallaxe), plus un léger suivi de la souris sur desktop.
4. Un flash blanc masque les deux coupes (port → fibre, fibre → poste).
5. À la fin, le contenu « À propos » est placé exactement sur la dalle du moniteur grâce aux coordonnées de l'écran calculées dans Blender (`RECT` dans le script). Sur mobile, l'écran affiche une version courte et le texte complet arrive en dessous.

## Refaire ou modifier les rendus

Les rendus livrés ont été calculés sur ta RTX 5070 (Cycles OptiX, 64 échantillons, débruitage OIDN), avec les fichiers .blend de `Documents\Lipatech-3D\blend`.

1. Ouvre `A_datacenter.blend`, `B_cable.blend` ou `C_desk.blend` (Blender 5.3).
2. Desktop : 1920×1080. Mobile : 900×1600. Pour `C_desk.blend`, caméra `CAM_D` (desktop) ou `CAM_M` (mobile).
3. Rends l'animation en JPEG ou PNG (A : 1 à 72, B : 1 à 84, C : 1 à 60).
4. Passe les images dans `blender/post.py` (bloom, léger grain, vignettage, export WebP) :
   `python post.py dossier_rendus frames/d/A 70` (ajoute `900` en 4e argument pour le mobile).

Les scripts `scene_a.py`, `scene_b.py` et `scene_c.py` régénèrent les scènes de zéro (modélisation procédurale). Si tu bouges la caméra finale de `C_desk.blend`, lance `screen_rect.py` dans Blender et reporte les valeurs dans `RECT` (index.html).

## Textes

Tous les textes viennent du site actuel lipatech.fr (parcours, formations, compétences, intérêts). À faire valider par Ken : missions détaillées par poste, moyen de contact direct (e-mail ou téléphone), photo éventuelle.

## Mobile (performances)
- Sur téléphone, chaque image est un petit fichier à part : `fm/<chapitre>/NNNN.jpg` (JPEG : décodage matériel sur iPhone), 540 px de large, regénérés par `blender/mob_frames.py`. Sur ordinateur, on garde les paquets de 4 images dans `atlas/d/`.
- Chaque fichier n'est téléchargé qu'une fois. Seules les images proches de la position de lecture sont décodées (environ 20, en avance dans le sens du défilement), les autres sont libérées.
- Sur téléphone, l'image affichée est un simple élément `<img>` déjà décodé, échangé au défilement, sans aucun dessin dans le canvas. Le canvas ne sert que pour le clignotement des LED, à l'arrêt.
- Sur écran tactile, l'inertie de la caméra est réduite et le clignotement se met en pause pendant le défilement.
- Les images décodées restent dans la page (cachées), pour que le téléphone ne les re-décode pas au moment de les afficher ; deux images voisines sont fondues l'une dans l'autre pendant le défilement.
- Compteur de fluidité : toucher 4 fois de suite le bandeau du haut affiche la durée des images (médiane, pire, nombre d'images lentes).
- Sur écran tactile, aucun script ne touche aux textes pendant le défilement : ils défilent de façon native et passent sous le bandeau du haut (dégradé plus opaque sur mobile). Seules les images de fond sont mises à jour, et uniquement quand l'image change.

## Section fibre du panneau de brassage (salle serveur)
- `blender/a_fibre_section.py` transforme les ports 8 à 11 du panneau en coupleurs LC duplex aqua (code couleur OM3/OM4) : jarretières aqua branchées sur 8, 9 et 10 ; port 11 = port de plongée (gauche ouvert, droit fermé par un bouchon noir).
- À lancer dans Blender sur les fichiers d'origine (`blend/backup_rj45/`) : il réécrit `A_leds_on.blend`, `A_leds_off.blend` et `A_datacenter.blend`.
