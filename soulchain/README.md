# Soul Chain

A fresh start for the action RPG, built around the **Soul Chain** system
(linking gem slots so skills share their passive gems).

The earlier prototype is still in the folder above this one, untouched.

## Step 1: the heroes

Four heroes, modelled, rigged and animated **from code** (Blender scripts),
so every detail can be changed by editing text:

| Hero | Look | Weapon |
|---|---|---|
| Warrior | Plate armour, red tabard and cape, crested helm | Greatsword |
| Ranger | Green hooded cloak, leather jerkin, quiver | Longbow |
| Mage | Flowing robe with gold trim, pointed hat, long beard | Crystal staff |
| Rogue | Dark leathers, hood and mask, crossed belts | Twin daggers |

All four share **one skeleton**, so every animation works on every hero.
Animations: Idle, Run, Attack, Attack2, Cast, Hit, Death.

### See them
Open this folder (`soulchain/project.godot`) in Godot 4.7 and press **F5**.
Use the buttons to play animations, drag to turn the heroes, scroll to zoom.

### Change them
The heroes are built by `art_src/heroes.py` (shapes, colours, poses) using
helpers in `art_src/kit.py`. After editing, rebuild with Blender's Python
module (`pip install bpy`):

```bash
python art_src/heroes.py            # all heroes
python art_src/heroes.py mage       # just one
```

This writes `assets/heroes/<hero>.glb`, which Godot picks up automatically.
