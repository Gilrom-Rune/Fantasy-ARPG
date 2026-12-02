"""
Builds the Soul Chain heroes and exports each as a .glb (model + skeleton +
animations) into soulchain/assets/heroes/.

Run (Blender as a Python module):
    python soulchain/art_src/heroes.py            # all heroes
    python soulchain/art_src/heroes.py warrior    # just one
"""
import math
import os
import sys

import bpy  # noqa: F401  (must load before mathutils)
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from kit import box, mat, sphere, tube, torus, lathe  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "heroes")

SKIN = (0.87, 0.65, 0.52)


# ---------------------------------------------------------------------------
# Shared body
# ---------------------------------------------------------------------------

def make_body(P, suit, build=1.0):
    """The base body (an undersuit in the hero's colour) grown around the skeleton."""
    pts, edges, radii = [], [], []

    def add(p, r, link_to=None):
        pts.append(tuple(p))
        radii.append(r if isinstance(r, tuple) else (r, r))
        i = len(pts) - 1
        if link_to is not None:
            edges.append((link_to, i))
        return i

    w = build
    pelvis = add(P["pelvis"], (0.15 * w, 0.10))
    waist = add(Vector((0, 0, 1.10)), (0.13 * w, 0.09), pelvis)
    chest = add(Vector((0, 0, 1.27)), (0.165 * w, 0.11), waist)
    upper = add(Vector((0, 0, 1.39)), (0.15 * w, 0.10), chest)
    neck = add(Vector((0, 0, 1.49)), 0.05, upper)
    add(Vector((0, -0.005, 1.56)), 0.047, neck)
    for s in ("L", "R"):
        sx = 1 if s == "L" else -1
        clav = add(Vector((sx * 0.11 * w, 0, 1.42)), 0.065, upper)
        sh = add(P["shoulder." + s], 0.062, clav)
        mid = add(P["shoulder." + s].lerp(P["elbow." + s], 0.5), 0.055, sh)
        el = add(P["elbow." + s], 0.045, mid)
        fa = add(P["elbow." + s].lerp(P["wrist." + s], 0.4), 0.046, el)
        add(P["wrist." + s], 0.034, fa)
        hip = add(P["hip." + s], 0.085 * w, pelvis)
        th = add(P["hip." + s].lerp(P["knee." + s], 0.45), 0.078 * w, hip)
        kn = add(P["knee." + s], 0.055, th)
        calf = add(P["knee." + s].lerp(P["ankle." + s], 0.3) + Vector((0, 0.01, 0)), 0.058, kn)
        an = add(P["ankle." + s], 0.040, calf)
        ball = add(P["ball." + s], (0.045, 0.035), an)
        add(P["toe." + s] + Vector((0, 0, -0.005)), (0.038, 0.028), ball)
    return kit.skin_body("Body", pts, edges, radii, suit, subdiv=2)


def make_head(P, skin_mat, eye_mat, brow_mat=None):
    """Head, jaw, nose, ears and eyes. Returns the pieces (all follow the Head bone)."""
    c = Vector((0, -0.01, 1.655))
    parts = [
        sphere("Head", c, (0.092, 0.102, 0.118), skin_mat, segs=20, rings=14),
        sphere("Jaw", c + Vector((0, -0.025, -0.06)), (0.072, 0.072, 0.055), skin_mat),
        sphere("Nose", c + Vector((0, -0.102, -0.01)), (0.014, 0.022, 0.024), skin_mat, segs=10, rings=6),
    ]
    for sx in (1, -1):
        parts.append(sphere("Ear", c + Vector((sx * 0.093, 0.005, -0.005)), (0.014, 0.022, 0.03), skin_mat, segs=10, rings=6))
        parts.append(sphere("Eye", c + Vector((sx * 0.035, -0.088, 0.012)), (0.014, 0.01, 0.011), eye_mat, segs=10, rings=6))
        if brow_mat:
            parts.append(kit.box("Brow", c + Vector((sx * 0.036, -0.094, 0.034)), (0.034, 0.012, 0.009), brow_mat,
                                 bevel=0.003, rot=(0, sx * -8, 0)))
    return parts


def make_hands(P, material):
    """Mitten-style hands with a thumb; each follows its Hand bone."""
    out = []
    for s in ("L", "R"):
        w, t = P["wrist." + s], P["hand_tip." + s]
        palm = tube("Hand." + s, w + (t - w) * 0.05, w + (t - w) * 0.85, 0.036, 0.032, material,
                    squash=(1.0, 0.62), segs=10)
        thumb = tube("Thumb." + s, w + (t - w) * 0.25 + Vector((0, -0.03, 0)), w + (t - w) * 0.6 + Vector((0, -0.045, 0)),
                     0.014, 0.011, material, segs=8)
        out.append((palm, "Hand." + s))
        out.append((thumb, "Hand." + s))
    return out


def grip_point(P, side="R"):
    w, t = P["wrist." + side], P["hand_tip." + side]
    return w + (t - w) * 0.5


# ---------------------------------------------------------------------------
# Heroes
# ---------------------------------------------------------------------------

def build_warrior():
    """Plate-armoured knight with a red tabard and cape and a greatsword."""
    kit.reset_scene()
    P = kit.body_points(build=1.08)
    arm, segs = kit.build_armature(P)

    chain = mat("Chainmail", (0.30, 0.31, 0.33), rough=0.5, metal=0.6)
    steel = mat("Steel", (0.70, 0.72, 0.76), rough=0.3, metal=0.9)
    dark_steel = mat("DarkSteel", (0.22, 0.23, 0.26), rough=0.4, metal=0.85)
    gold = mat("Gold", (0.86, 0.64, 0.24), rough=0.3, metal=0.95)
    red = mat("RedCloth", (0.52, 0.06, 0.06), rough=0.8)
    leather = mat("Leather", (0.32, 0.19, 0.10), rough=0.75)
    skin_m = mat("Skin", SKIN, rough=0.6)
    eye = mat("Eye", (0.05, 0.05, 0.06), rough=0.3)

    soft = []   # pieces that bend with the body
    rigid = []  # (piece, bone) pieces that move with one bone

    soft.append(make_body(P, chain, build=1.08))
    # Breastplate, abdomen plates, back
    rigid.append((sphere("Breastplate", (0, -0.015, 1.30), (0.205, 0.15, 0.19), steel, segs=20, rings=12), "Chest"))
    rigid.append((torus("ChestTrim", (0, -0.01, 1.215), 0.165, 0.012, gold, scale=(1.08, 0.82, 1)), "Spine"))
    soft.append(sphere("Abdomen", (0, -0.005, 1.12), (0.165, 0.125, 0.10), steel, segs=18, rings=10))
    # Belt and tabard
    rigid.append((torus("Belt", (0, 0, 1.02), 0.158, 0.022, leather, scale=(1.0, 0.78, 1)), "Hips"))
    rigid.append((box("Buckle", (0, -0.128, 1.02), (0.06, 0.02, 0.05), gold, bevel=0.008), "Hips"))
    soft.append(box("TabardFront", (0, -0.12, 0.80), (0.20, 0.02, 0.40), red, bevel=0.01))
    soft.append(box("TabardBack", (0, 0.12, 0.80), (0.20, 0.02, 0.40), red, bevel=0.01))
    # Cape
    cape = lathe("Cape", [(0.20, 0.0), (0.26, -0.45), (0.30, -0.88)], red, segs=24, center=(0, 0.03, 1.44))
    _keep_back_half(cape, y_min=0.05)
    soft.append(cape)
    for s in ("L", "R"):
        sx = 1 if s == "L" else -1
        sh = P["shoulder." + s]
        # Pauldron + gold rim
        rigid.append((sphere("Pauldron." + s, sh + Vector((sx * 0.015, 0, 0.035)), (0.115, 0.115, 0.085), steel), "UpperArm." + s))
        rigid.append((torus("PauldronRim." + s, sh + Vector((sx * 0.015, 0, 0.0)), 0.1, 0.011, gold, rot=(0, sx * 30, 0)), "UpperArm." + s))
        # Vambrace (forearm) and gauntlet cuff
        rigid.append((tube("Vambrace." + s, P["elbow." + s].lerp(P["wrist." + s], 0.12), P["wrist." + s], 0.054, 0.046, steel), "LowerArm." + s))
        rigid.append((sphere("Elbow." + s, P["elbow." + s], 0.048, steel), "LowerArm." + s))
        # Thigh plates, knee, greave, boot
        rigid.append((tube("Cuisse." + s, P["hip." + s].lerp(P["knee." + s], 0.25) + Vector((0, -0.01, 0)), P["knee." + s] + Vector((0, -0.01, 0.06)), 0.092, 0.07, steel), "UpperLeg." + s))
        rigid.append((sphere("Knee." + s, P["knee." + s] + Vector((0, -0.03, 0)), (0.062, 0.05, 0.065), steel), "LowerLeg." + s))
        rigid.append((tube("Greave." + s, P["knee." + s] + Vector((0, 0, -0.04)), P["ankle." + s] + Vector((0, 0, 0.04)), 0.066, 0.054, steel), "LowerLeg." + s))
        foot_c = P["ankle." + s].lerp(P["ball." + s], 0.55) + Vector((0, 0, -0.015))
        rigid.append((box("Sabaton." + s, foot_c, (0.105, 0.20, 0.085), dark_steel, bevel=0.03), "Foot." + s))
        rigid.append((box("Toe." + s, P["ball." + s].lerp(P["toe." + s], 0.5) + Vector((0, 0, -0.01)), (0.1, 0.1, 0.06), dark_steel, bevel=0.025), "Toes." + s))
    for piece, bone in make_hands(P, dark_steel):
        rigid.append((piece, bone))
    # Head: face visible under an open helm
    for piece in make_head(P, skin_m, eye, mat("Brow", (0.25, 0.15, 0.08))):
        rigid.append((piece, "Head"))
    rigid.append((sphere("Helm", (0, 0.005, 1.685), (0.112, 0.122, 0.118), steel, segs=20, rings=12), "Head"))
    rigid.append((box("Nasal", (0, -0.118, 1.665), (0.018, 0.016, 0.075), steel, bevel=0.005), "Head"))
    for sx in (1, -1):
        rigid.append((box("Cheek", (sx * 0.085, -0.06, 1.615), (0.03, 0.08, 0.09), steel, bevel=0.012), "Head"))
    rigid.append((torus("HelmBand", (0, 0.005, 1.665), 0.112, 0.012, gold, scale=(1, 1.08, 1)), "Head"))
    rigid.append((box("Crest", (0, 0.02, 1.81), (0.022, 0.2, 0.06), red, bevel=0.015), "Head"))
    # Greatsword in the right hand, blade pointing forward
    g = grip_point(P, "R")
    rigid.append((tube("Grip", g + Vector((0, 0.09, 0)), g + Vector((0, -0.12, 0)), 0.017, 0.017, leather, segs=8), "Hand.R"))
    rigid.append((sphere("Pommel", g + Vector((0, 0.10, 0)), 0.028, gold), "Hand.R"))
    rigid.append((box("Guard", g + Vector((0, -0.125, 0)), (0.24, 0.035, 0.035), gold, bevel=0.012), "Hand.R"))
    rigid.append((box("Blade", g + Vector((0, -0.62, 0)), (0.075, 0.95, 0.016), steel, bevel=0.006), "Hand.R"))
    rigid.append((box("Fuller", g + Vector((0, -0.55, 0)), (0.018, 0.7, 0.02), dark_steel, bevel=0.0), "Hand.R"))
    rigid.append((tube("Tip", g + Vector((0, -1.09, 0)), g + Vector((0, -1.17, 0)), 0.038, 0.002, steel, segs=4, squash=(1, 0.22)), "Hand.R"))

    _bind(arm, segs, soft, rigid)
    build_warrior_animations(arm)
    _export(arm, "warrior")


def _hood(name, material, open_front=True, size=1.0):
    """A hood around the head, open at the front so the face shows."""
    h = sphere(name, (0, 0.012, 1.672), (0.125 * size, 0.135 * size, 0.14 * size), material, segs=20, rings=12)
    if open_front:
        _cut(h, lambda co: co.y < -0.035 and co.z < 1.76 and co.z > 1.55)
    return h


def _cut(obj, test):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if test(v.co)], context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()


def _boots(P, rigid, material, cuff=None, height=0.16):
    for s in ("L", "R"):
        foot_c = P["ankle." + s].lerp(P["ball." + s], 0.55) + Vector((0, 0, -0.02))
        rigid.append((box("Boot." + s, foot_c, (0.095, 0.19, 0.08), material, bevel=0.03), "Foot." + s))
        rigid.append((box("BootToe." + s, P["ball." + s].lerp(P["toe." + s], 0.5) + Vector((0, 0, -0.012)), (0.09, 0.09, 0.055), material, bevel=0.022), "Toes." + s))
        rigid.append((tube("BootShaft." + s, P["ankle." + s] + Vector((0, 0, -0.03)), P["ankle." + s] + Vector((0, 0, height)), 0.058, 0.062, material), "LowerLeg." + s))
        if cuff:
            rigid.append((torus("BootCuff." + s, P["ankle." + s] + Vector((0, 0, height)), 0.062, 0.014, cuff), "LowerLeg." + s))


def build_ranger():
    """Hooded woodland archer with a longbow and a quiver."""
    kit.reset_scene()
    P = kit.body_points(build=0.98)
    arm, segs = kit.build_armature(P)
    green = mat("ForestGreen", (0.16, 0.36, 0.18), rough=0.85)
    dark_green = mat("DarkGreen", (0.09, 0.2, 0.1), rough=0.9)
    leather = mat("Leather", (0.42, 0.26, 0.13), rough=0.7)
    dark_leather = mat("DarkLeather", (0.22, 0.13, 0.07), rough=0.75)
    linen = mat("Linen", (0.68, 0.62, 0.48), rough=0.9)
    wood = mat("Wood", (0.45, 0.28, 0.12), rough=0.6)
    metal = mat("Iron", (0.55, 0.56, 0.58), rough=0.35, metal=0.85)
    feather = mat("Feather", (0.9, 0.88, 0.82), rough=0.8)
    skin_m = mat("Skin", SKIN)
    eye = mat("Eye", (0.08, 0.06, 0.05), rough=0.3)
    hair = mat("Hair", (0.36, 0.22, 0.1), rough=0.8)

    soft, rigid = [], []
    soft.append(make_body(P, dark_green, build=0.98))
    # Leather jerkin over a linen shirt
    soft.append(sphere("Jerkin", (0, -0.01, 1.28), (0.18, 0.13, 0.19), leather, segs=20, rings=12))
    soft.append(sphere("JerkinLow", (0, -0.005, 1.12), (0.155, 0.118, 0.11), leather, segs=18, rings=10))
    rigid.append((torus("Belt", (0, 0, 1.03), 0.15, 0.02, dark_leather, scale=(1.0, 0.8, 1)), "Hips"))
    rigid.append((box("Buckle", (0, -0.122, 1.03), (0.045, 0.018, 0.04), metal, bevel=0.006), "Hips"))
    rigid.append((box("Pouch", (0.12, -0.08, 0.98), (0.07, 0.05, 0.08), dark_leather, bevel=0.015), "Hips"))
    # Diagonal quiver strap and quiver with arrows
    rigid.append((tube("Strap", (0.16, -0.12, 1.42), (-0.13, -0.135, 1.08), 0.016, 0.016, dark_leather, squash=(1.0, 0.4)), "Chest"))
    q_a, q_b = Vector((0.12, 0.16, 1.05)), Vector((-0.06, 0.17, 1.55))
    rigid.append((tube("Quiver", q_a, q_b, 0.055, 0.06, dark_leather), "Chest"))
    for k, off in enumerate((-0.02, 0.0, 0.025)):
        tip = q_b + (q_b - q_a).normalized() * 0.12 + Vector((off, 0.01 * k, 0))
        rigid.append((tube("Arrow", q_b, tip, 0.006, 0.006, wood, segs=6), "Chest"))
        rigid.append((box("Fletch", tip, (0.03, 0.006, 0.05), feather, bevel=0.0, rot=(0, 20, 0)), "Chest"))
    # Hooded cloak
    cloak = lathe("Cloak", [(0.17, 0.0), (0.24, -0.4), (0.29, -0.84)], green, segs=24, center=(0, 0.03, 1.46))
    _keep_back_half(cloak, y_min=0.0)
    soft.append(cloak)
    rigid.append((sphere("Mantle", (0, 0.0, 1.43), (0.21, 0.15, 0.07), green, segs=20, rings=8), "Chest"))
    for s in ("L", "R"):
        sx = 1 if s == "L" else -1
        rigid.append((tube("Bracer." + s, P["elbow." + s].lerp(P["wrist." + s], 0.3), P["wrist." + s], 0.048, 0.043, leather), "LowerArm." + s))
        rigid.append((tube("Pants." + s, P["hip." + s].lerp(P["knee." + s], 0.1), P["knee." + s], 0.088, 0.064, linen), "UpperLeg." + s))
    _boots(P, rigid, dark_leather, cuff=leather, height=0.22)
    for piece, bone in make_hands(P, skin_m):
        rigid.append((piece, bone))
    for piece in make_head(P, skin_m, eye, hair):
        rigid.append((piece, "Head"))
    rigid.append((sphere("HairBack", (0, 0.03, 1.69), (0.098, 0.1, 0.11), hair), "Head"))
    rigid.append((_hood("Hood", green), "Head"))
    rigid.append((tube("HoodTip", (0, 0.1, 1.75), (0, 0.2, 1.62), 0.05, 0.005, green, segs=10), "Head"))
    # Longbow in the left hand. Built with its limbs along Y (the "weapon
    # axis"); Point() aims that axis, so Point(0, 0, 1) holds the bow upright.
    g = grip_point(P, "L")
    pts = []
    for k in range(13):
        t = -1 + 2 * k / 12
        pts.append(g + Vector((0, t * 0.68, -0.13 * (1 - t * t))))
    for k in range(12):
        a, b = pts[k], pts[k + 1]
        r = 0.016 if abs(k - 5.5) < 2 else 0.011
        rigid.append((tube("Bow", a, b, r, r, wood, segs=8), "Hand.L"))
    rigid.append((tube("BowGrip", g + Vector((0, 0.07, -0.13)), g + Vector((0, -0.07, -0.13)), 0.02, 0.02, dark_leather, segs=8), "Hand.L"))
    rigid.append((tube("String", pts[0], pts[-1], 0.003, 0.003, linen, segs=4), "Hand.L"))

    _bind(arm, segs, soft, rigid)
    hold = _merge(FREE_ARM["R"], {
        "UpperArm.L": Aim(0.25, -0.15, -1), "LowerArm.L": Aim(0.15, -0.9, -0.55), "Hand.L": Point(0.05, -0.35, 1),
    })
    run_hold = {"UpperArm.L": Aim(0.25, -0.2, -1), "LowerArm.L": Aim(0.15, -1, -0.2), "Hand.L": Point(0.1, -0.5, 1)}
    ready = common_animations(arm, hold, run_hold)
    # Draw, aim, loose: bow arm straight out front, right hand pulls the string to the cheek.
    draw = _merge(ready, {
        "Spine": (2, 0, 30), "Chest": (0, 0, 28), "Neck": (0, 0, -30), "Head": (0, 0, -26),
        "UpperArm.L": Aim(0.35, -1, 0.08), "LowerArm.L": Aim(0.3, -1, 0.1), "Hand.L": Point(0.15, -0.1, 1),
        "UpperArm.R": Aim(-0.3, -0.85, 0.15), "LowerArm.R": Aim(0.8, -0.6, 0.1),
        "UpperLeg.L": (-12, 0, 0), "UpperLeg.R": (12, 0, 0),
    })
    full = _merge(draw, {"UpperArm.R": Aim(-0.75, 0.35, 0.2), "LowerArm.R": Aim(0.75, -0.55, 0.25)})
    loose = _merge(full, {"UpperArm.R": Aim(-0.8, 0.55, 0.15), "LowerArm.R": Aim(-0.4, 0.7, 0.3), "Chest": (-4, 0, 30)})
    kit.animate(arm, "Attack", [(1, ready), (8, draw), (15, full), (19, full), (21, loose), (34, ready)], 34)
    # Quick shot from the hip while stepping back.
    hip = _merge(ready, {
        "Spine": (-4, 0, 18), "Chest": (0, 0, 16), "Head": (0, 0, -16),
        "UpperArm.L": Aim(0.45, -1, -0.25), "LowerArm.L": Aim(0.35, -1, -0.15), "Hand.L": Point(0.9, 0.0, 0.45),
        "UpperArm.R": Aim(-0.4, -0.6, -0.4), "LowerArm.R": Aim(0.7, -0.6, 0.0),
        "UpperLeg.R": (25, 0, 0), "LowerLeg.R": (20, 0, 0), "_hips": (0, 0.06, -0.04),
    })
    kit.animate(arm, "Attack2", [(1, ready), (7, hip), (13, hip), (24, ready)], 24)
    _export(arm, "ranger")


def build_mage():
    """Robed wizard with a pointed hat, long beard and a crystal staff."""
    kit.reset_scene()
    P = kit.body_points(build=0.96)
    arm, segs = kit.build_armature(P)
    robe = mat("Robe", (0.2, 0.17, 0.38), rough=0.85)
    robe_dark = mat("RobeDark", (0.11, 0.09, 0.2), rough=0.9)
    gold = mat("Gold", (0.86, 0.66, 0.26), rough=0.3, metal=0.95)
    wood = mat("StaffWood", (0.36, 0.22, 0.12), rough=0.6)
    crystal = mat("Crystal", (0.45, 0.85, 1.0), rough=0.1, emit=4.0)
    beard_m = mat("Beard", (0.88, 0.88, 0.86), rough=0.9)
    leather = mat("Leather", (0.3, 0.2, 0.12), rough=0.75)
    skin_m = mat("Skin", SKIN)
    eye = mat("Eye", (0.07, 0.08, 0.12), rough=0.3)

    soft, rigid = [], []
    soft.append(make_body(P, robe_dark, build=0.96))
    # Robe: fitted on the chest, flaring out to the ankles
    soft.append(sphere("RobeTop", (0, -0.005, 1.28), (0.175, 0.128, 0.19), robe, segs=20, rings=12))
    skirt = lathe("RobeSkirt", [(0.15, 1.10), (0.17, 0.92), (0.22, 0.55), (0.27, 0.12), (0.28, 0.07)], robe, segs=26)
    hem = torus("Hem", (0, 0, 0.08), 0.278, 0.014, gold, segs=32)
    # The skirt only follows the hips and thighs (following the shins too
    # would stretch it into a balloon while running).
    skirt_bones = ["Hips", "Spine", "UpperLeg.L", "UpperLeg.R"]
    kit.skin(skirt, arm, segs, only=skirt_bones, sharp=2.0)
    kit.skin(hem, arm, segs, only=skirt_bones, sharp=2.0)
    rigid.append((torus("Sash", (0, 0, 1.06), 0.155, 0.025, gold, scale=(1.0, 0.82, 1)), "Hips"))
    rigid.append((box("SashTail", (0.05, -0.13, 0.9), (0.05, 0.015, 0.26), gold, bevel=0.006), "Hips"))
    rigid.append((sphere("Mantle", (0, 0.0, 1.42), (0.215, 0.16, 0.075), robe_dark, segs=20, rings=8), "Chest"))
    rigid.append((torus("Collar", (0, 0, 1.47), 0.085, 0.018, gold), "Chest"))
    for s in ("L", "R"):
        # Wide sleeves
        rigid.append((tube("Sleeve." + s, P["elbow." + s].lerp(P["wrist." + s], 0.15), P["wrist." + s].lerp(P["hand_tip." + s], 0.0), 0.055, 0.085, robe), "LowerArm." + s))
        rigid.append((torus("Cuff." + s, P["wrist." + s], 0.08, 0.01, gold, rot=(0, 45 if s == "L" else -45, 0)), "LowerArm." + s))
    _boots(P, rigid, leather, height=0.1)
    for piece, bone in make_hands(P, skin_m):
        rigid.append((piece, bone))
    for piece in make_head(P, skin_m, eye, beard_m):
        rigid.append((piece, "Head"))
    # Long white beard and moustache
    rigid.append((tube("Beard", (0, -0.075, 1.6), (0, -0.1, 1.38), 0.06, 0.012, beard_m, segs=12, squash=(1, 0.6)), "Head"))
    rigid.append((sphere("Moustache", (0, -0.1, 1.615), (0.05, 0.02, 0.014), beard_m), "Head"))
    rigid.append((sphere("HairBack", (0, 0.04, 1.64), (0.1, 0.09, 0.1), beard_m), "Head"))
    # Pointed hat with a wide brim and a band
    rigid.append((lathe("HatBrim", [(0.0, 0.0), (0.24, 0.0), (0.25, 0.01), (0.12, 0.03), (0.0, 0.03)], robe, segs=28, center=(0, 0.005, 1.735)), "Head"))
    rigid.append((lathe("HatCone", [(0.12, 0.0), (0.095, 0.1), (0.06, 0.2), (0.03, 0.3), (0.002, 0.37)], robe, segs=24, center=(0, 0.02, 1.75)), "Head"))
    rigid.append((torus("HatBand", (0, 0.008, 1.765), 0.112, 0.013, gold), "Head"))
    # Staff in the right hand: weapon axis along Y; the crystal end is -Y so
    # Point(0, 0, 1) stands the staff upright with the crystal on top.
    g = grip_point(P, "R")
    rigid.append((tube("Staff", g + Vector((0, 0.95, 0)), g + Vector((0, -0.62, 0)), 0.02, 0.024, wood, segs=8), "Hand.R"))
    for k in range(3):
        a = k * 2 * math.pi / 3
        off = Vector((math.cos(a) * 0.045, 0, math.sin(a) * 0.045))
        rigid.append((tube("Prong", g + Vector((0, -0.6, 0)), g + Vector((0, -0.78, 0)) + off, 0.012, 0.006, gold, segs=6), "Hand.R"))
    rigid.append((sphere("Crystal", g + Vector((0, -0.72, 0)), (0.045, 0.07, 0.045), crystal, segs=8, rings=4), "Hand.R"))
    rigid.append((torus("StaffRing", g + Vector((0, -0.58, 0)), 0.028, 0.009, gold, rot=(90, 0, 0)), "Hand.R"))

    _bind(arm, segs, soft, rigid)
    hold = _merge(FREE_ARM["L"], {
        "UpperArm.R": Aim(-0.3, -0.2, -1), "LowerArm.R": Aim(-0.1, -1, 0.15), "Hand.R": Point(0, -0.05, 1),
    })
    run_hold = {"UpperArm.R": Aim(-0.3, -0.25, -1), "LowerArm.R": Aim(-0.1, -1, 0.0), "Hand.R": Point(0, -0.45, 1)}
    ready = common_animations(arm, hold, run_hold)
    # Staff blast: raise the staff high, then point the crystal at the enemy.
    raise_ = _merge(ready, {
        "Spine": (-8, 0, 0), "Chest": (-6, 0, 0), "Head": (-8, 0, 0),
        "UpperArm.R": Aim(-0.3, -0.25, 0.9), "LowerArm.R": Aim(-0.1, -0.1, 1), "Hand.R": Point(0, 0.2, 1),
        "UpperArm.L": Aim(0.5, -0.4, 0.4), "LowerArm.L": Aim(0.1, -0.6, 0.8),
    })
    blast = _merge(ready, {
        "Spine": (12, 0, 0), "Chest": (6, 0, 0),
        "UpperArm.R": Aim(-0.15, -1, 0.1), "LowerArm.R": Aim(0.05, -1, 0.1), "Hand.R": Point(0, -1, 0.15),
        "UpperArm.L": Aim(0.3, -0.9, -0.2), "LowerArm.L": Aim(0.0, -1, 0.1),
        "UpperLeg.L": (-20, 0, 0), "LowerLeg.L": (15, 0, 0), "UpperLeg.R": (12, 0, 0), "_hips": (0, -0.04, -0.04),
    })
    kit.animate(arm, "Attack", [(1, ready), (10, raise_), (16, blast), (24, blast), (36, ready)], 36)
    # Slam the staff into the ground (area spell).
    lift = _merge(ready, {"UpperArm.R": Aim(-0.3, -0.5, 0.6), "LowerArm.R": Aim(-0.2, -0.5, 0.9), "Hand.R": Point(0, -0.1, 1),
                          "UpperArm.L": Aim(0.35, -0.5, 0.6), "LowerArm.L": Aim(0.1, -0.6, 0.8), "_hips": (0, 0, 0.03)})
    slam = _merge(ready, {"Spine": (18, 0, 0), "UpperArm.R": Aim(-0.2, -0.9, -0.5), "LowerArm.R": Aim(-0.05, -0.9, -0.3),
                          "Hand.R": Point(0, -0.25, 1), "UpperArm.L": Aim(0.6, -0.3, 0.2), "LowerArm.L": Aim(0.9, -0.3, 0.2),
                          "UpperLeg.L": (-25, 0, 0), "LowerLeg.L": (30, 0, 0), "UpperLeg.R": (10, 0, 0), "LowerLeg.R": (25, 0, 0),
                          "_hips": (0, -0.02, -0.12)})
    kit.animate(arm, "Attack2", [(1, ready), (10, lift), (15, slam), (24, slam), (36, ready)], 36)
    _export(arm, "mage")


def build_rogue():
    """Masked, hooded rogue in dark leathers with twin daggers."""
    kit.reset_scene()
    P = kit.body_points(build=0.95)
    arm, segs = kit.build_armature(P)
    cloth = mat("Shadow", (0.17, 0.15, 0.2), rough=0.85)
    leather = mat("DarkLeather", (0.2, 0.13, 0.1), rough=0.7)
    crimson = mat("Crimson", (0.45, 0.07, 0.1), rough=0.8)
    steel = mat("Steel", (0.72, 0.74, 0.78), rough=0.25, metal=0.9)
    brass = mat("Brass", (0.7, 0.55, 0.25), rough=0.35, metal=0.9)
    skin_m = mat("Skin", SKIN)
    eye = mat("Eye", (0.05, 0.05, 0.06), rough=0.3)
    brow = mat("Brow", (0.12, 0.08, 0.06))

    soft, rigid = [], []
    soft.append(make_body(P, cloth, build=0.95))
    soft.append(sphere("Vest", (0, -0.01, 1.27), (0.172, 0.125, 0.19), leather, segs=20, rings=12))
    soft.append(sphere("VestLow", (0, -0.005, 1.12), (0.15, 0.115, 0.1), leather, segs=18, rings=10))
    # Crossed belts with buckles, waist sash with hanging tails
    rigid.append((tube("BeltA", (0.16, -0.12, 1.42), (-0.12, -0.13, 1.1), 0.014, 0.014, cloth, squash=(1, 0.4)), "Chest"))
    rigid.append((tube("BeltB", (-0.16, -0.12, 1.42), (0.12, -0.13, 1.1), 0.014, 0.014, cloth, squash=(1, 0.4)), "Chest"))
    rigid.append((box("Clasp", (0, -0.14, 1.26), (0.04, 0.02, 0.04), brass, bevel=0.006, rot=(0, 45, 0)), "Chest"))
    rigid.append((torus("Sash", (0, 0, 1.02), 0.148, 0.026, crimson, scale=(1.0, 0.8, 1)), "Hips"))
    soft.append(box("SashTail", (-0.07, -0.12, 0.86), (0.06, 0.015, 0.28), crimson, bevel=0.006))
    for x in (0.12, -0.13):
        rigid.append((box("Pouch", (x, -0.07, 0.97), (0.06, 0.05, 0.07), leather, bevel=0.015), "Hips"))
    # Short cape and hood
    cape = lathe("Cape", [(0.17, 0.0), (0.22, -0.3), (0.25, -0.55)], cloth, segs=24, center=(0, 0.04, 1.46))
    _keep_back_half(cape, y_min=0.02)
    soft.append(cape)
    for s in ("L", "R"):
        rigid.append((tube("Bracer." + s, P["elbow." + s].lerp(P["wrist." + s], 0.25), P["wrist." + s], 0.046, 0.041, leather), "LowerArm." + s))
        rigid.append((tube("Wrap." + s, P["knee." + s] + Vector((0, 0, -0.05)), P["ankle." + s] + Vector((0, 0, 0.12)), 0.058, 0.05, leather), "LowerLeg." + s))
        rigid.append((sphere("Shoulder." + s, P["shoulder." + s] + Vector((0, 0, 0.03)), (0.08, 0.08, 0.05), leather), "UpperArm." + s))
    _boots(P, rigid, leather, height=0.12)
    for piece, bone in make_hands(P, leather):
        rigid.append((piece, bone))
    for piece in make_head(P, skin_m, eye, brow):
        rigid.append((piece, "Head"))
    rigid.append((_hood("Hood", cloth, size=0.98), "Head"))
    # Mask over the lower face
    mask = sphere("Mask", (0, -0.012, 1.615), (0.098, 0.106, 0.07), crimson, segs=20, rings=10)
    _cut(mask, lambda co: co.z > 1.645)
    rigid.append((mask, "Head"))
    # Twin daggers, blades forward
    for s in ("L", "R"):
        g = grip_point(P, s)
        rigid.append((tube("DGrip." + s, g + Vector((0, 0.06, 0)), g + Vector((0, -0.07, 0)), 0.014, 0.014, leather, segs=8), "Hand." + s))
        rigid.append((sphere("DPommel." + s, g + Vector((0, 0.07, 0)), 0.018, brass), "Hand." + s))
        rigid.append((box("DGuard." + s, g + Vector((0, -0.075, 0)), (0.1, 0.02, 0.022), brass, bevel=0.006), "Hand." + s))
        rigid.append((box("DBlade." + s, g + Vector((0, -0.19, 0)), (0.04, 0.22, 0.01), steel, bevel=0.003), "Hand." + s))
        rigid.append((tube("DTip." + s, g + Vector((0, -0.3, 0)), g + Vector((0, -0.35, 0)), 0.02, 0.001, steel, segs=4, squash=(1, 0.25)), "Hand." + s))

    _bind(arm, segs, soft, rigid)
    hold = {
        "UpperArm.L": Aim(0.3, -0.25, -1), "LowerArm.L": Aim(0.15, -1, -0.3), "Hand.L": Point(0.25, -0.6, -0.75),
        "UpperArm.R": Aim(-0.3, -0.25, -1), "LowerArm.R": Aim(-0.15, -1, -0.3), "Hand.R": Point(-0.25, -0.6, -0.75),
        "Spine": (6, 0, 0), "UpperLeg.L": (-6, 0, 0), "LowerLeg.L": (8, 0, 0), "UpperLeg.R": (-6, 0, 0), "LowerLeg.R": (8, 0, 0),
        "_hips": (0, 0, -0.02),
    }
    run_hold = {"Hand.L": Point(0.1, 0.6, -0.8), "Hand.R": Point(-0.1, 0.6, -0.8)}
    ready = common_animations(arm, hold, run_hold)
    # Two quick stabs, right then left.
    stab_r = _merge(ready, {
        "Spine": (12, 0, 18), "Chest": (4, 0, 14),
        "UpperArm.R": Aim(-0.15, -1, -0.05), "LowerArm.R": Aim(-0.05, -1, 0.0), "Hand.R": Point(0, -1, 0.0),
        "UpperArm.L": Aim(0.3, 0.2, -1), "LowerArm.L": Aim(0.2, -0.6, -0.6),
        "UpperLeg.R": (-28, 0, 0), "LowerLeg.R": (25, 0, 0), "UpperLeg.L": (15, 0, 0), "_hips": (0, -0.08, -0.05),
    })
    stab_l = _merge(ready, {
        "Spine": (12, 0, -18), "Chest": (4, 0, -14),
        "UpperArm.L": Aim(0.15, -1, -0.05), "LowerArm.L": Aim(0.05, -1, 0.0), "Hand.L": Point(0, -1, 0.0),
        "UpperArm.R": Aim(-0.3, 0.2, -1), "LowerArm.R": Aim(-0.2, -0.6, -0.6),
        "UpperLeg.L": (-28, 0, 0), "LowerLeg.L": (25, 0, 0), "UpperLeg.R": (15, 0, 0), "_hips": (0, -0.1, -0.05),
    })
    kit.animate(arm, "Attack", [(1, ready), (6, stab_r), (10, ready), (14, stab_l), (24, ready)], 24)
    # Spinning slash with both blades out.
    spin = []
    def turned(a, x, y, z, kind=Aim):
        """A direction turned `a` degrees around the vertical axis."""
        r = math.radians(a)
        return kind(x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r), z)
    for k in range(5):
        a = k * 90
        spin.append(_merge(ready, {
            "Root": (0, 0, a),
            "UpperArm.L": turned(a, 1, -0.2, -0.05), "LowerArm.L": turned(a, 1, -0.4, 0), "Hand.L": turned(a, 0.4, -1, 0, Point),
            "UpperArm.R": turned(a, -1, 0.2, -0.05), "LowerArm.R": turned(a, -1, 0.4, 0), "Hand.R": turned(a, -0.4, 1, 0, Point),
            "_hips": (0, 0, -0.06),
        }))
    kit.animate(arm, "Attack2", [(1, ready), (5, spin[0]), (9, spin[1]), (13, spin[2]), (17, spin[3]), (21, spin[4]), (28, ready)], 28)
    _export(arm, "rogue")


def _keep_back_half(obj, y_min):
    """Deletes the front part of a lathed shape (used to turn a cone into a cape)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < y_min], context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()


def _bind(arm, segs, soft, rigid):
    for piece in soft:
        kit.skin(piece, arm, segs)
    for piece, bone in rigid:
        kit.skin(piece, arm, segs, rigid=bone)


def _export(arm, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.abspath(os.path.join(OUT, name + ".glb"))
    kit.export_glb(path)
    print("exported", path)


# ---------------------------------------------------------------------------
# Animations shared by every hero (30 fps)
# Arm poses use Aim(x, y, z): the direction the bone points.
#   +x = character's left, -y = forward, +z = up.
# ---------------------------------------------------------------------------
Aim = kit.Aim
Point = kit.Point

# Relaxed arms hanging by the sides (used when a hand is free).
FREE_ARM = {
    "L": {"UpperArm.L": Aim(0.22, 0.04, -1), "LowerArm.L": Aim(0.12, -0.28, -1)},
    "R": {"UpperArm.R": Aim(-0.22, 0.04, -1), "LowerArm.R": Aim(-0.12, -0.28, -1)},
}


def _merge(*poses):
    """Combines poses. Angle tuples add up; an Aim (or "_hips") replaces."""
    out = {}
    for p in poses:
        for k, v in p.items():
            if k in out and isinstance(v, tuple) and isinstance(out[k], tuple) and not k.startswith("_"):
                out[k] = tuple(a + b for a, b in zip(out[k], v))
            else:
                out[k] = v
    return out


def common_animations(arm, hold, run_hold=None):
    """hold: arm pose while standing (weapon grip). run_hold: weapon arm while running."""
    def idle_pose(breath):
        return _merge(hold, {
            "Spine": (2 + breath, 0, 0), "Chest": (breath, 0, 0), "Neck": (-1, 0, 0),
            "UpperLeg.L": (0, 0, -4), "UpperLeg.R": (0, 0, 4),
            "_hips": (0, 0, -0.01 - breath * 0.004),
        })
    kit.animate(arm, "Idle", [(1, idle_pose(0)), (31, idle_pose(2.5)), (61, idle_pose(0))], 61, cyclic=True)

    def run_pose(phase):
        s = 1 if phase in (0, 1) else -1
        contact = phase in (0, 2)
        lead, trail = (".L", ".R") if s == 1 else (".R", ".L")
        p = {"Spine": (12, 0, -7 * s), "Chest": (2, 0, 9 * s), "Neck": (-8, 0, -2 * s), "Head": (-4, 0, 0), "Hips": (0, 0, -6 * s)}
        if contact:
            p.update({
                "UpperLeg" + lead: (-38, 0, 0), "LowerLeg" + lead: (14, 0, 0), "Foot" + lead: (-8, 0, 0),
                "UpperLeg" + trail: (26, 0, 0), "LowerLeg" + trail: (58, 0, 0), "Foot" + trail: (22, 0, 0),
                "_hips": (0, 0, -0.035),
            })
        else:
            p.update({
                "UpperLeg" + lead: (8, 0, 0), "LowerLeg" + lead: (16, 0, 0), "Foot" + lead: (6, 0, 0),
                "UpperLeg" + trail: (-22, 0, 0), "LowerLeg" + trail: (92, 0, 0), "Foot" + trail: (12, 0, 0),
                "_hips": (0, 0, 0.025),
            })
        # Arms swing opposite to the legs, elbows bent.
        sw = 1.0 if contact else 0.25
        for side, sgn in ((lead, 1), (trail, -1)):
            x = 0.18 if side == ".L" else -0.18
            fwd = -sgn * sw  # lead leg forward -> its arm goes back
            p["UpperArm" + side] = Aim(x, 0.75 * -fwd, -1)
            p["LowerArm" + side] = Aim(x * 0.4, -0.9 if fwd < 0 else -1.0, 0.35 if fwd < 0 else -0.25)
        if run_hold:
            p.update(run_hold)
        return p
    kit.animate(arm, "Run", [(1, run_pose(0)), (7, run_pose(1)), (13, run_pose(2)), (19, run_pose(3)), (25, run_pose(0))], 25, cyclic=True)

    rest = idle_pose(0)
    hit = _merge(rest, {"Spine": (-14, 0, 6), "Chest": (-8, 0, 0), "Head": (-12, 0, 0), "_hips": (0, 0.04, -0.02)})
    kit.animate(arm, "Hit", [(1, rest), (5, hit), (14, rest)], 14)

    # Death: knees buckle, then fall backwards (Root tips over).
    kneel = _merge(rest, {"UpperLeg.L": (-60, 0, -6), "LowerLeg.L": (110, 0, 0), "UpperLeg.R": (-40, 0, 6), "LowerLeg.R": (100, 0, 0),
                          "Spine": (25, 0, 0), "Head": (20, 0, 0), "_hips": (0, 0.0, -0.42)})
    down = {"Root": (-88, 0, 0), "UpperLeg.L": (-20, 0, -8), "LowerLeg.L": (30, 0, 0), "UpperLeg.R": (-8, 0, 8),
            "LowerLeg.R": (12, 0, 0), "UpperArm.L": (0, -10, 0), "UpperArm.R": (0, 10, 0), "LowerArm.L": (-20, 0, 0),
            "LowerArm.R": (-20, 0, 0), "Head": (-10, 0, 20), "_hips": (0, -0.12, 0),
            "Hand.R": Point(-0.8, -0.6, 0.0), "Hand.L": Point(0.8, -0.6, 0.0)}
    kit.animate(arm, "Death", [(1, rest), (10, kneel), (24, down), (40, down)], 40)

    # Spell cast with the left hand: pull back to the shoulder, then thrust forward.
    wind = _merge(rest, {"UpperArm.L": Aim(0.7, 0.35, -0.25), "LowerArm.L": Aim(-0.1, -0.7, 0.7), "Chest": (0, 0, 18), "Spine": (4, 0, 8)})
    out = _merge(rest, {"UpperArm.L": Aim(0.22, -1, 0.12), "LowerArm.L": Aim(0.1, -1, 0.15), "Hand.L": (35, 0, 0),
                        "Chest": (0, 0, -14), "Spine": (8, 0, -6)})
    kit.animate(arm, "Cast", [(1, rest), (9, wind), (15, out), (22, out), (33, rest)], 33)
    return rest


def build_warrior_animations(arm):
    hold = _merge(FREE_ARM["L"], {
        "UpperArm.R": Aim(-0.18, -0.22, -1), "LowerArm.R": Aim(-0.1, -1, -0.35), "Hand.R": Point(-0.12, -0.45, -0.88),
    })
    run_hold = {"UpperArm.R": Aim(-0.2, -0.35, -1), "LowerArm.R": Aim(-0.15, -1, -0.15), "Hand.R": Point(-0.2, 0.55, -0.8)}
    ready = common_animations(arm, hold, run_hold)

    # Horizontal sweep: wind up to the right, swing across to the left.
    wind = _merge(ready, {
        "Spine": (4, 0, -26), "Chest": (0, 0, -28), "Head": (0, 0, 30),
        "UpperArm.R": Aim(-0.8, 0.45, 0.35), "LowerArm.R": Aim(-0.45, 0.55, 0.7), "Hand.R": Point(-0.55, 0.8, 0.15),
        "UpperArm.L": Aim(-0.25, -0.6, -0.45), "LowerArm.L": Aim(-0.9, -0.35, 0.05),
        "UpperLeg.R": (14, 0, 0), "UpperLeg.L": (-14, 0, 0), "_hips": (0, 0, -0.04),
    })
    swing = _merge(ready, {
        "Spine": (10, 0, 24), "Chest": (6, 0, 30), "Head": (0, 0, -28),
        "UpperArm.R": Aim(-0.1, -1, -0.05), "LowerArm.R": Aim(0.35, -1, 0.0), "Hand.R": Point(0.35, -1, 0.05),
        "UpperArm.L": Aim(0.35, -0.8, -0.45), "LowerArm.L": Aim(0.6, -0.8, 0.0),
        "UpperLeg.R": (-16, 0, 0), "UpperLeg.L": (12, 0, 0), "LowerLeg.L": (20, 0, 0), "_hips": (0, -0.04, -0.07),
    })
    follow = _merge(swing, {
        "Chest": (0, 0, 12), "UpperArm.R": Aim(0.75, -0.6, 0.05), "LowerArm.R": Aim(1, 0.15, 0.1), "Hand.R": Point(0.8, 0.6, 0.0),
        "UpperArm.L": Aim(0.55, -0.25, -0.75), "LowerArm.L": Aim(0.6, -0.6, -0.4),
    })
    kit.animate(arm, "Attack", [(1, ready), (9, wind), (14, swing), (19, follow), (32, ready)], 32)

    # Overhead chop with both hands.
    up = _merge(ready, {
        "Spine": (-10, 0, 0), "Chest": (-8, 0, 0), "Head": (-6, 0, 0),
        "UpperArm.R": Aim(-0.15, 0.15, 1), "LowerArm.R": Aim(0.1, 0.5, 1), "Hand.R": Point(0.05, 0.85, 0.5),
        "UpperArm.L": Aim(0.15, 0.15, 1), "LowerArm.L": Aim(-0.1, 0.5, 1), "_hips": (0, 0.03, 0),
    })
    chop = _merge(ready, {
        "Spine": (26, 0, 0), "Chest": (12, 0, 0), "Head": (-12, 0, 0),
        "UpperArm.R": Aim(-0.1, -1, -0.55), "LowerArm.R": Aim(0.05, -1, -0.45), "Hand.R": Point(0.05, -0.75, -0.65),
        "UpperArm.L": Aim(0.1, -1, -0.55), "LowerArm.L": Aim(-0.05, -1, -0.45),
        "UpperLeg.L": (-30, 0, 0), "LowerLeg.L": (40, 0, 0), "UpperLeg.R": (20, 0, 0), "LowerLeg.R": (20, 0, 0),
        "_hips": (0, -0.06, -0.1),
    })
    kit.animate(arm, "Attack2", [(1, ready), (10, up), (16, chop), (22, chop), (34, ready)], 34)


HEROES = {"warrior": build_warrior, "ranger": build_ranger, "mage": build_mage, "rogue": build_rogue}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in HEROES] or list(HEROES)
    for n in names:
        HEROES[n]()
