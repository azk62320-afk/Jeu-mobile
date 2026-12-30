# Malik, Gaspard et Inès

![Malik, Gaspard et Inès](groupe.png)

Trois personnages humains stylisés, prêts pour un moteur de jeu. Le `.blend` s'ouvre dans Blender 5.x, le `.glb` dans Unity, Unreal, Godot ou Three.js.

| | Fichiers | Tenue |
|---|---|---|
| **Malik** | `malik/malik.blend`, `malik/malik.glb` | doudoune sans manches, jogging, baskets basses |
| **Gaspard** | `gaspard/gaspard.blend`, `gaspard/gaspard.glb` | pull torsadé, salopette, bottines de travail |
| **Inès** | `ines/ines.blend`, `ines/ines.glb` | blouson court, marinière, pantalon cargo, baskets montantes |

## Ce que contient chaque fichier

- Deux maillages (`_Visage`, `_Corps`), une texture couleur 2048 × 2048, quatre matières.
- Un squelette de 54 os aux noms courants (`Hips`, `Spine`, `LeftArm`, `RightHandIndex1`…), doigts et yeux compris.
- 21 formes du visage : clignement gauche/droit, sourcils, sourire, rire, colère, surprise, tristesse, et 9 formes de bouche pour parler (`dit_A`, `dit_E`, `dit_MBP`…).
- 6 animations à 30 images par seconde : `Attente`, `Marche`, `Course`, `Salut`, `Parler`, `Emotions`. Marche et course se font sur place : c'est le jeu qui fait avancer le personnage.

Chaque personnage compte entre 56 000 et 68 000 triangles : c'est une version « héros », pour gros plans et présentation. Pour en afficher plusieurs en même temps sur téléphone, il faudra une version allégée.

## Refaire ou modifier

```
python fabrique.py malik 2048
python photo.py groupe groupe.png 1080 28
```

Il faut `bpy` 5.x, `numpy` et `scipy`. Les tenues sont dans `tenues.py`, les chaussures dans `chaussures.py`, les visages dans `visages.py`, les expressions dans `mimiques.py`, les mouvements et la phrase prononcée dans `animations.py`.

## Provenance

Le corps nu de départ (anatomie, poids d'os, muscles du visage) vient des données du projet MakeHuman, placées dans le domaine public sous licence **CC0** : usage commercial permis, sans obligation de crédit. Elles sont réunies dans `base.npz` par `base.py`. Les visages, coiffures, tenues, chaussures, textures et animations sont originaux. Les images RocketArts n'ont servi que de référence de style : rien n'en a été copié.
