# 🏝️ Îles Célestes

Un jeu de stratégie et de construction pour mobile, vu de dessus en 3D isométrique.
Tu es le gardien d'une île qui flotte dans les nuages : construis ton village, récolte
des ressources, entraîne une armée et pille les îles voisines.

## Jouer

Le jeu est en HTML/JavaScript, en vraie 3D grâce à [Three.js](https://threejs.org) (inclus dans `lib/`).
Il se joue dans le navigateur du téléphone.

- **En local** : `python3 -m http.server 8000` dans ce dossier, puis ouvre `http://localhost:8000`
  (ou l'adresse IP de l'ordinateur depuis le téléphone, sur le même Wi-Fi).
- **En ligne** : active GitHub Pages sur la branche, puis ouvre le lien sur ton téléphone et
  choisis « Ajouter à l'écran d'accueil » : le jeu s'ouvre alors en plein écran comme une appli.

La partie est sauvegardée automatiquement sur l'appareil, et les ressources continuent d'être
produites quand le jeu est fermé.

## Ce qu'il y a dans le jeu

- **Ressources** : 💎 cristaux et ☁️ brume, produits par les mines et les puits, gardés dans les coffres et réservoirs.
- **11 bâtiments** sur 5 niveaux, débloqués en améliorant le 🔮 Cœur de l'île, avec 2 bâtisseurs.
- **5 troupes** : 🐦 Plumeur, 🏹 Archère des vents, 💣 Sapeur-nuage (casse les murs), 🗿 Golem de roc (vise les défenses), 🎈 Aéronef (vole au-dessus des murs).
- **3 défenses** : 🎯 Baliste (sol, longue portée), ⚡ Tour à éclairs (rebondit entre les ennemis), 🌀 Canon à vent (repousse les troupes), plus les murs.
- **Attaques** sur des îles générées au hasard, avec 3 étoiles, du butin et des trophées 🏆.
- **Le vent** 🌬️ (la particularité du jeu) : à chaque attaque il souffle dans une direction différente.
  Les troupes qui l'ont dans le dos vont plus vite, celles qui vont contre lui sont ralenties.

## Contrôles

- Glisser : déplacer la vue · Pincer / molette : zoomer
- Toucher un bâtiment : le sélectionner (puis le faire glisser pour le déplacer)
- En attaque : choisir une troupe en bas, toucher la carte pour la déposer, garder le doigt appuyé pour en déposer plusieurs

## Ligues

Les trophées 🏆 gagnés en attaque font monter de ligue : Brise, Rafale, Bourrasque, Tempête,
Cyclone, Ouragan et enfin Céleste.

## Fichiers

- `index.html`, `style.css` : l'interface (police Lilita One)
- `game.js` : les règles du jeu (économie, combat, ligues, interface, contrôles)
- `render3d.js` : le moteur 3D (caméra, île flottante, nuages, lumière et ombres, effets, étiquettes)
- `models.js` : les modèles 3D des bâtiments, des guerriers et du décor
- `personnages/` : personnages 3D low-poly partageant la même direction artistique (pas encore utilisés par le jeu)
  - `timbre/` (robot facteur) et `gros_sel/` (morse docker) : `.blend` éditable dans Blender 5, `.glb` avec squelette pour le jeu, images dans `rendus/`
  - `palette.py` : les couleurs communes à tous les personnages ; `outils.py` : modélisation, peinture, squelette et pose
  - `python personnages/export.py <personnage>` régénère les fichiers 3D (nécessite `pip install bpy`)
  - `humains/` : Malik, Gaspard et Inès, personnages humains stylisés avec squelette, expressions et animations (voir `personnages/humains/README.md`)
- `lib/three.min.js` : Three.js r149 (licence MIT)
- `fonts/` : police Lilita One (licence SIL Open Font License)
- `manifest.json`, `sw.js`, `icon.svg` : installation sur l'écran d'accueil et jeu hors connexion
