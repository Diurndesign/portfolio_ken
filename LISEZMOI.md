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

- Après un nouveau rendu : `python blender/post.py …` (post-traitement), puis `python blender/make_frames.py` qui produit `fd/` et `fm/` (une image par fichier ; l'hébergement Claude limite à 512 fichiers, le site en utilise environ 500).
- La salle serveur existe en deux passes : `A` (toutes les LEDs allumées, images 1 à 72) et `Aoff` (toutes éteintes, images 1 à 64), rendues depuis `A_leds_on.blend` et `A_leds_off.blend` en 2240×1260 (desktop) et 1080×1920 (mobile), puis réduites. Chaîne : `FMT=png BLOOM=0.35 python blender/post.py rendus pp/d/A 86 1920`, puis `python blender/leds_pass.py pp/d/A pp/d/Aoff_raw pp/d/Aoff` (la passe éteinte ne garde que les LEDs, le reste est copié de la passe allumée), puis `python blender/make_frames.py`. Sur ordinateur, quand la page est immobile, le navigateur mélange les deux à travers un masque aléatoire animé : chaque LED clignote. Les barres lumineuses restent fixes, comme sur du vrai matériel.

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

## Images et fluidité (ordinateur et mobile)
- Une image par fichier, plus aucun paquet : `fd/<chapitre>/NNNN.webp` (ordinateur, 1920 px) et `fm/<chapitre>/NNNN.jpg` (mobile, 720 px, JPEG pour le décodage matériel de l'iPhone). Regénérés par `blender/make_frames.py` à partir des rendus post-traités.
- Chaque fichier n'est téléchargé qu'une fois ; seules les images proches de la position de lecture sont décodées (environ 20, en avance dans le sens du défilement), les autres sont libérées.
- L'image affichée est un élément `<img>` déjà décodé, échangé au défilement, et deux images voisines sont fondues l'une dans l'autre : aucun dessin dans un canvas pendant le défilement. Le canvas ne sert qu'au clignotement des LED, quand la page est immobile (ordinateur uniquement ; sur mobile, les LED restent allumées).
- Sur écran tactile, aucun script ne touche aux textes pendant le défilement : ils défilent de façon native et passent sous le bandeau du haut.
- Compteur de fluidité : toucher 4 fois de suite le bandeau du haut.

## Section fibre du panneau de brassage (salle serveur)
- `blender/a_fibre_section.py` transforme les ports 8 à 11 du panneau en coupleurs LC duplex aqua (code couleur OM3/OM4) : jarretières aqua branchées sur 8, 9 et 10 ; port 11 = port de plongée (gauche ouvert, droit fermé par un bouchon noir).
- À lancer dans Blender sur les fichiers d'origine (`blend/backup_rj45/`) : il réécrit `A_leds_on.blend`, `A_leds_off.blend` et `A_datacenter.blend`.

## Fibre en temps réel (WebGL) et défilement Lenis
- À partir de l'image 26 du chapitre B (on est dans le cœur), la fibre n'est plus une suite d'images : elle est calculée en direct par la carte graphique (WebGL2, sans bibliothèque), avec la même géométrie que `blender/scene_fiber.py` : paroi du cœur en verre strié, 24 rayons hélicoïdaux de période 30, impulsions qui avancent en continu même sans défiler, 900 points de diffusion, face de sortie qui s'illumine, reflets flous dans la paroi, bloom et rendu filmique. Le code est dans `index.src.html`, bloc `FIB`.
- Réglages rapides en haut du bloc : `FIB_EXP` (exposition), `FIB_BL` (halo/bloom), `FIB_RF` (force des reflets).
- Les images 1 à 25 (manchon et face d'entrée) restent des images pour garder le raccord avec la salle serveur. Si le navigateur n'a pas WebGL2, le site reprend automatiquement les 84 images de `fd/B` et `fm/B` : ne les supprime pas.
- Sur souris et pavé tactile, le défilement est lissé par Lenis 1.3.28 (licence MIT, intégré dans la page) ; la 3D suit la page image par image. Sur téléphone, le défilement reste natif.

## Salle serveur en temps réel (three.js)
- Le chapitre A (salle serveur, de l'image 1 à 63) est maintenant calculé en direct avec three.js 0.187 (licence MIT), embarqué dans `rt/room.js`. La scène vient de Blender : `rt/A_room.glb` (géométrie et matériaux), `rt/A_meta.json` (trajet de la caméra, lumières), `rt/A_env_s.hdr` (reflets et lumière ambiante, rendus dans Cycles au milieu de l'allée), `rt/lm_*.png` (lumière précalculée dans Cycles sur le sol, le plafond et le mur du fond, avec les ombres des baies).
- Les tubes du plafond et les deux lumières d'appoint sont de vraies lumières de surface en direct. Les LEDs clignotent en continu, sur ordinateur comme sur téléphone.
- Les dernières images du chapitre A (gros plan sur le coupleur, 63 à 72) restent des images pour garder le raccord exact avec la fibre.
- Le site affiche d'abord les images, puis passe en douceur à la 3D dès qu'elle est chargée. Si l'appareil est trop lent (plus de 34 ms par image), il revient tout seul aux images.
- Pour refaire l'export : `blender/a_export_rt.py` dans Blender, puis reconstruire `rt/room.js` depuis `blender/room.src.js` (voir l'en-tête du script). Réglages rapides dans `room.src.js` : `Q.exp` (exposition), `Q.strip` (tubes), `Q.env` (ambiance), `Q.bloom`.
