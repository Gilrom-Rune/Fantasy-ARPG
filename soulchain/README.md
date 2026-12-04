# Soul Chain

A fresh start for the action RPG, built around the **Soul Chain** system
(linking gem slots so skills share their passive gems).

The earlier prototype is still in the folder above this one, untouched.

## Step 1: the heroes

Four heroes, modelled, rigged and animated **from code** (Blender scripts),
so every detail can be changed by editing text:

| Hero | Look | Weapon |
|---|---|---|
| Warrior | Plate armour, knight's helm with a red plume, folded cape, tabard with a gold cross | Greatsword |
| Ranger | Draped hood and cowl, ragged woodland cloak, leather jerkin, quiver on the back | Recurve longbow |
| Mage | Robe with gold trim, tall collar, pointed hat, full white beard | Staff with a glowing crystal and floating shards |
| Rogue | Dark leathers, draped hood and mask with scarf tails, half-cape, thigh knives | Twin daggers |

Bodies are sculpted with muscle definition (pecs, abs, shoulders, arms,
legs) and armour/clothing is shaped to the body. All four share **one skeleton**, so every animation works on every hero.
Animations: Idle, Run, Attack, Attack2, Cast, Hit, Death.

### Art style: chunky low-poly
`chainwarden_lp` is the chosen style: bold faceted shapes, flat dark colours,
one glowing accent; the soul chains stay detailed. (The detailed
`chainwarden` is kept for reference.)

### Concept: The Chainwarden (dark world)
`chainwarden` is a weathered wandering ranger for a survivors-style game in
a world where evil has taken over: long hooded travel cloak, shoulder-length
hair and a rugged beard, leather jerkin over a long split coat, bracers,
tall boots and a straight longsword. One glowing soul chain wrapped round
his left forearm is the only light on him.
`tools/game_view.gd` shows a hero on dark ground from a survivors-style
camera (or `--close` for a hero shot).

### Check a design
`tools/turnaround.gd` renders a hero from the front, three-quarter, side and
back, plus a face close-up (see `CLAUDE.md` for the command).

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
