# Portfolio de Ken Lipari — Lipatech

Site portfolio en défilement 3D (rendus Blender + scroll), pour Ken Lipari, technicien systèmes et réseaux.

Parcours au scroll : salle serveur → plongée dans un coupleur fibre LC → intérieur d'une fibre optique OM4 (parcours, formation, connaissances) → poste de travail avec l'à-propos à l'écran.

- `index.html` : le site (fichier généré, à mettre en ligne tel quel avec `atlas/`, `fm/` et `contenu.json`)
- `index.src.html` + `contenu.json` → `python3 build.py` regénère `index.html`
- `contenu.json` : tous les textes et couleurs (modifiables aussi depuis le site avec `#edition` dans l'URL)
- `atlas/d/` : images ordinateur (paquets de 4) · `fm/` : images mobile (une par fichier)
- `blender/` : scripts des scènes Blender et du post-traitement

Documentation complète : [LISEZMOI.md](LISEZMOI.md).
