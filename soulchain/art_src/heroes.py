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

def make_body(P, suit, build=1.0, muscle=1.0):
    """The base body (an undersuit in the hero's colour) grown around the
    skeleton, then sculpted with muscles. muscle: 0 = smooth, 1 = athletic,
    1.4 = heavily muscled."""
    pts, edges, radii = [], [], []

    def add(p, r, link_to=None):
        pts.append(tuple(p))
        radii.append(r if isinstance(r, tuple) else (r, r))
        i = len(pts) - 1
        if link_to is not None:
            edges.append((link_to, i))
        return i

    w = build
    # V-shaped torso: broad chest and shoulders, narrow waist.
    pelvis = add(P["pelvis"], (0.145 * w, 0.10))
    waist = add(Vector((0, 0, 1.10)), (0.122 * w, 0.088), pelvis)
    chest = add(Vector((0, 0, 1.27)), (0.172 * w, 0.112), waist)
    upper = add(Vector((0, 0, 1.39)), (0.162 * w, 0.104), chest)
    neck = add(Vector((0, 0, 1.49)), 0.052, upper)
    add(Vector((0, -0.005, 1.56)), 0.047, neck)
    for s in ("L", "R"):
        sx = 1 if s == "L" else -1
        clav = add(Vector((sx * 0.115 * w, 0, 1.425)), 0.066, upper)
        sh = add(P["shoulder." + s], 0.068 * w, clav)
        mid = add(P["shoulder." + s].lerp(P["elbow." + s], 0.5), 0.059 * w, sh)
        el = add(P["elbow." + s], 0.044, mid)
        fa = add(P["elbow." + s].lerp(P["wrist." + s], 0.3), 0.051 * w, el)
        add(P["wrist." + s], 0.034, fa)
        hip = add(P["hip." + s], 0.088 * w, pelvis)
        th = add(P["hip." + s].lerp(P["knee." + s], 0.4), 0.086 * w, hip)
        kn = add(P["knee." + s], 0.054, th)
        calf = add(P["knee." + s].lerp(P["ankle." + s], 0.3) + Vector((0, 0.01, 0)), 0.062 * w, kn)
        an = add(P["ankle." + s], 0.038, calf)
        ball = add(P["ball." + s], (0.045, 0.035), an)
        add(P["toe." + s] + Vector((0, 0, -0.005)), (0.038, 0.028), ball)
    body = kit.skin_body("Body", pts, edges, radii, suit, subdiv=3)
    if muscle > 0:
        kit.sculpt(body, body_muscles(P, w, muscle))
    return body


def body_muscles(P, w=1.0, m=1.0):
    """Where the muscles (and the grooves between them) go. Each Bump is
    mirrored to the other side of the body automatically."""
    B = kit.Bump
    m *= 2.0  # overall strength of the definition
    S, E, W = P["shoulder.L"], P["elbow.L"], P["wrist.L"]
    H, K, A = P["hip.L"], P["knee.L"], P["ankle.L"]
    fwd, back, up = Vector((0, -1, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    out = [
        # Chest and shoulders
        B((0.078 * w, -0.1, 1.335), (0.07, 0.04, 0.048), 0.02 * m),       # pecs
        B((0.07 * w, -0.11, 1.29), (0.06, 0.03, 0.012), -0.008 * m),      # under-pec line
        B(S + Vector((0.012, 0, 0.012)), (0.058, 0.058, 0.055), 0.022 * m),  # deltoids
        B((0.085 * w, 0.03, 1.47), (0.06, 0.05, 0.035), 0.016 * m),       # trapezius
        B((0.145 * w, 0.05, 1.25), (0.045, 0.06, 0.09), 0.014 * m),       # lats
        B((0.0, -0.118, 1.335), (0.009, 0.04, 0.06), -0.011 * m, False),  # breastbone groove
        # Stomach: three rows of abs, the line down the middle, obliques
        B((0.0, -0.105, 1.15), (0.008, 0.04, 0.11), -0.009 * m, False),
        B((0.12 * w, -0.045, 1.09), (0.035, 0.05, 0.06), 0.008 * m),
        # Back: spine groove and shoulder blades
        B((0.0, 0.112, 1.24), (0.01, 0.04, 0.18), -0.009 * m, False),
        B((0.075 * w, 0.1, 1.36), (0.045, 0.03, 0.05), 0.01 * m),
        B((0.072, 0.095, 0.9), (0.065, 0.05, 0.065), 0.02 * m),            # glutes
        # Arms
        B(S.lerp(E, 0.52) + fwd * 0.03, (0.042, 0.03, 0.042), 0.017 * m),  # biceps
        B(S.lerp(E, 0.45) + back * 0.032, (0.042, 0.03, 0.045), 0.015 * m),  # triceps
        B(E.lerp(W, 0.22) + fwd * 0.012 + up * 0.01, (0.035, 0.035, 0.035), 0.014 * m),  # forearm
        # Legs
        B(H.lerp(K, 0.45) + fwd * 0.045, (0.05, 0.035, 0.09), 0.02 * m),   # quads
        B(H.lerp(K, 0.82) + fwd * 0.03 + Vector((-0.028, 0, 0)), (0.032, 0.03, 0.035), 0.013 * m),  # inner knee muscle
        B(H.lerp(K, 0.5) + back * 0.045, (0.045, 0.03, 0.09), 0.013 * m),  # hamstrings
        B(K.lerp(A, 0.25) + back * 0.035, (0.04, 0.03, 0.07), 0.022 * m),  # calves
        B(K + fwd * 0.045, (0.03, 0.02, 0.03), 0.006 * m),                 # kneecap
    ]
    for z in (1.21, 1.15, 1.09):  # six-pack
        out.append(B((0.034, -0.1, z), (0.028, 0.03, 0.022), 0.008 * m))
    return out


HEAD_C = Vector((0, -0.01, 1.655))  # centre of the head (all face positions are relative to it)


def make_head(P, skin_mat, eye_mat, brow_mat=None, jaw=1.0, iris=(0.3, 0.36, 0.4)):
    """One sculpted head: skull, jaw and chin, nose (bridge, tip, nostril
    wings), lips and mouth line, brow ridge, eye sockets, cheekbones, ears;
    real eyes (white, iris, pupil, eyelids) and strand eyebrows.
    Returns the pieces (all follow the Head bone). jaw > 1 = heavier jaw.
    eye_mat is kept for older callers; iris sets the eye colour."""
    c = HEAD_C
    B = kit.Bump
    V = Vector
    head = sphere("Skull", c, (0.086, 0.1, 0.118), skin_mat, segs=72, rings=56)
    # Shape the skull: lower face narrows toward the chin, the back is fuller,
    # the chin comes a little forward.
    for v in head.data.vertices:
        rel = v.co - c
        if rel.z < 0.0:
            k = min(1.0, -rel.z / 0.118)
            v.co.x = c.x + rel.x * (1.0 - 0.3 * k ** 1.6)
            if rel.y < 0:
                v.co.y += -0.012 * k ** 2
        if rel.y > 0.0:
            v.co.y = c.y + rel.y * 1.05
    Lx = 1.0  # mirrored automatically by Bump
    kit.sculpt(head, [
        # Brow and forehead
        B(c + V((0.031, -0.097, 0.03)), (0.03, 0.014, 0.01), 0.009),           # brow ridge
        B(c + V((0, -0.1, 0.028)), (0.012, 0.012, 0.012), 0.004, False),        # between the brows
        B(c + V((0.08, -0.04, 0.035)), (0.02, 0.03, 0.03), -0.006),             # temples
        # Eyes
        B(c + V((0.032, -0.092, 0.012)), (0.022, 0.018, 0.015), -0.014),        # eye sockets
        B(c + V((0.034, -0.092, -0.008)), (0.018, 0.012, 0.006), 0.003),        # lower lid / under-eye
        # Cheeks
        B(c + V((0.054, -0.072, -0.006)), (0.024, 0.022, 0.014), 0.0035),       # cheekbones (subtle)
        B(c + V((0.05, -0.07, -0.042)), (0.02, 0.022, 0.018), -0.003),          # slight cheek hollow
        B(c + V((0.024, -0.1, -0.05)), (0.006, 0.01, 0.014), -0.003),           # nose-to-mouth lines
        # Mouth
        B(c + V((0, -0.106, -0.049)), (0.006, 0.01, 0.006), -0.003, False),     # groove under the nose
        B(c + V((0, -0.104, -0.057)), (0.019, 0.01, 0.005), 0.005, False),      # upper lip
        B(c + V((0, -0.103, -0.0625)), (0.022, 0.01, 0.0022), -0.005, False),   # mouth line
        B(c + V((0, -0.1, -0.068)), (0.016, 0.01, 0.006), 0.006, False),        # lower lip
        B(c + V((0.022, -0.094, -0.064)), (0.005, 0.008, 0.006), -0.003),       # mouth corners (turned down)
        B(c + V((0, -0.098, -0.079)), (0.014, 0.01, 0.004), -0.003, False),     # groove under the lip
        # Chin and jaw
        B(c + V((0, -0.094, -0.094)), (0.02, 0.016, 0.016), 0.012 * jaw, False),  # chin
        B(c + V((0.06, -0.02, -0.078)), (0.02, 0.03, 0.02), 0.01 * jaw),           # jaw angles
        B(c + V((0.07, 0.0, -0.01)), (0.025, 0.04, 0.03), -0.004),                 # flatter sides
    ])
    # Nose: a smooth shape grown along its bridge, with nostril wings
    nose_pts = [c + V((0, -0.094, 0.02)), c + V((0, -0.101, 0.004)), c + V((0, -0.107, -0.013)),
                c + V((0, -0.113, -0.027)), c + V((0, -0.105, -0.036)),
                c + V((0.012, -0.097, -0.031)), c + V((-0.012, -0.097, -0.031))]
    nose = kit.skin_body("Nose", [tuple(q) for q in nose_pts], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (4, 6)],
                         [(0.005, 0.0045), (0.0058, 0.0055), (0.0072, 0.007), (0.0095, 0.009), (0.0075, 0.0065),
                          (0.0068, 0.0062), (0.0068, 0.0062)], skin_mat, subdiv=2)
    kit.sculpt(nose, [B(c + V((0.006, -0.107, -0.039)), (0.0035, 0.005, 0.003), -0.0025)])  # nostrils
    parts = [head, nose]
    # Lips: a slightly darker, ruddier upper and lower lip
    lip_m = mat("Lips", (0.66, 0.45, 0.4), rough=0.6)
    for lip_name, z, half, r, y in (("UpperLip", -0.0585, 0.018, 0.0034, -0.0945), ("LowerLip", -0.0662, 0.015, 0.0042, -0.0925)):
        pts = [c + V((x * half, y + 0.007 * abs(x) ** 2, z + (0.0015 if lip_name == "UpperLip" else -0.001) * (1 - x * x)))
               for x in (-1.0, -0.5, 0.0, 0.5, 1.0)]
        lip = kit.skin_body(lip_name, [tuple(q) for q in pts], [(0, 1), (1, 2), (2, 3), (3, 4)],
                            [(r * 0.45, r * 0.4), (r * 0.9, r * 0.8), (r, r * 0.85), (r * 0.9, r * 0.8), (r * 0.45, r * 0.4)],
                            lip_m, subdiv=2)
        parts.append(lip)
    parts.append(tube("MouthLine", c + V((-0.016, -0.0955, -0.0625)), c + V((0.016, -0.0955, -0.0625)), 0.0011, 0.0011,
                      mat("MouthDark", (0.25, 0.13, 0.12), rough=0.8), segs=6))
    sclera = mat("EyeWhite", (0.74, 0.71, 0.67), rough=0.3)
    iris_m = mat("Iris", iris, rough=0.2)
    pupil = mat("Pupil", (0.02, 0.02, 0.02), rough=0.1)
    for sx in (1, -1):
        e = c + V((sx * 0.032, -0.0753, 0.012))  # eyeball centre, set into the socket
        parts.append(sphere("Eyeball", e, 0.0113, sclera, segs=16, rings=12))
        parts.append(sphere("Iris", e + V((0, -0.0101, 0)), (0.0057, 0.0023, 0.0057), iris_m, segs=14, rings=8))
        parts.append(sphere("Pupil", e + V((0, -0.0118, 0)), (0.0025, 0.0012, 0.0025), pupil, segs=10, rings=6))
        # Eyelids: the upper lid covers the top of the iris and the lower lid
        # rises to its bottom edge - a calm, steady gaze (no white above/below)
        lid = sphere("UpperLid", e, 0.0124, skin_mat, segs=18, rings=12)
        kit._delete_verts(lid, lambda co, e=e: co.z < e.z + 0.0014 + 0.0019 * abs(co.x - e.x) / 0.012 or co.y > e.y + 0.0048)
        parts.append(lid)
        crease = tube("LidCrease", e + V((-0.011, -0.009, 0.0062)), e + V((0.011, -0.009, 0.0062)), 0.0018, 0.0018, skin_mat, segs=6)
        parts.append(crease)
        low = sphere("LowerLid", e, 0.0122, skin_mat, segs=18, rings=12)
        kit._delete_verts(low, lambda co, e=e: co.z > e.z - 0.005 or co.y > e.y + 0.0048)
        parts.append(low)
        # Ear: flattened shell with a hollow inside
        ear = sphere("Ear", c + V((sx * 0.083, 0.018, -0.01)), (0.008, 0.019, 0.026), skin_mat, segs=16, rings=12, rot=(0, 0, sx * -12))
        kit.sculpt(ear, [B(c + V((sx * 0.092, 0.016, -0.008)), (0.005, 0.011, 0.015), -0.004, False)])
        parts.append(ear)
        # Eyebrows: short tapered strands following the brow ridge
        if brow_mat:
            for k in range(14):
                t = k / 13
                a = c + V((sx * (0.012 + 0.036 * t), -0.107 + 0.013 * t * t, 0.025 + 0.004 * t - 0.002 * t * t + 0.0013 * (k % 2)))
                b = a + V((sx * 0.009, 0.0025, 0.001 - 0.002 * t))
                parts.append(tube("BrowHair", a, b, 0.0019, 0.0006, brow_mat, segs=5, squash=(1.0, 0.6)))
    return parts


def make_beard(name, materials, base_mat, skull, seed=5, chin_length=0.04, moustache=True):
    """A realistic short beard and moustache grown from the face itself:
    ~3000 fine hairs lying along the skin, combed down; short on the cheeks,
    longer on the jaw, longest at the chin; thinning out toward the cheek
    line; a moustache that sweeps out and down over the mouth corners; and a
    stubble shadow underneath. `skull` is the head mesh from make_head()."""
    c = HEAD_C
    V = Vector

    def smooth(a, b, x):
        t = max(0.0, min(1.0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)

    def lips(q, pad=0.0):
        r = q - c
        return abs(r.x) < 0.022 + pad and r.y < -0.085 and -0.0715 - pad < r.z < -0.053 + pad

    def beard_density(q):
        r = q - c
        if r.y > 0.04 or lips(q):
            return 0.0
        # cheek line: a soft, sloping edge from in front of the ear down to the mouth corner
        top = -0.018 - 0.04 * smooth(0.02, -0.095, r.y)
        edge = smooth(top + 0.006, top - 0.028, r.z)
        sideburn = smooth(0.035, 0.0, r.y) if r.y > 0 else 1.0
        return edge * sideburn

    def beard_length(q):
        r = q - c
        chin = smooth(0.045, 0.0, abs(r.x)) * smooth(-0.07, -0.1, r.z)
        jaw = smooth(-0.04, -0.08, r.z)
        return 0.009 + 0.011 * jaw + (chin_length - 0.02) * chin

    def beard_dir(q):
        r = q - c
        return V((r.x * 0.6, -0.35, -1.0))  # down, a little forward and outward

    pieces = []
    # Stubble shadow: a thin dark film on the skin under the beard
    shadow = kit.shell(skull, name + "Shadow", base_mat, lambda q: beard_density(q) > 0.85 and not lips(q, 0.003),
                       offset=0.0006, thickness=0.0)
    pieces.append(shadow)
    pieces += kit.surface_hair(name, materials, skull, 6500, beard_density, beard_length, beard_dir, seed=seed,
                               width=(0.0011, 0.00035), lift=(0.0006, 0.003), curl=0.0018,
                               keep_clear=lambda q: lips(q, -0.003))
    if moustache:
        def m_density(q):
            r = q - c
            return 1.0 if (abs(r.x) < 0.03 and r.y < -0.09 and -0.054 < r.z < -0.04) else 0.0

        def m_dir(q):
            r = q - c
            sx = 1.0 if r.x >= 0 else -1.0
            return V((sx * (0.6 + 12 * abs(r.x)), -0.1, -1.0))  # out and down toward the mouth corners
        pieces += kit.surface_hair(name + "Moustache", materials, skull, 700, m_density, lambda q: 0.016, m_dir,
                                   seed=seed + 1, width=(0.0014, 0.0003), lift=(0.0008, 0.0055), curl=0.0015)
    return pieces


def make_hands(P, material, glove=None):
    """Hands with a palm, a thumb and four 3-jointed fingers. Hands listed in
    P["grips"] are closed around a weapon handle, the others relaxed.
    glove: material for fingerless gloves."""
    return kit.make_hand_meshes(P, material, glove)


def torso(lo, hi, half_width=0.175):
    """keep() test for body shells: the torso between two heights, without the
    arms. Above the armpits the edge curves in toward the neck, making a clean
    armhole (like a vest) instead of a ragged edge on the shoulder."""
    def keep(co):
        if not (lo < co.z < hi):
            return False
        limit = half_width
        if co.z > 1.37:
            limit -= (co.z - 1.37) * 0.9
        return abs(co.x) < limit
    return keep


def grip_point(P, side="R"):
    """Centre of the handle held in this hand (weapons are built along -Y from here)."""
    return kit.grip_center(P, side)


# ---------------------------------------------------------------------------
# Heroes
# ---------------------------------------------------------------------------

def build_warrior():
    """Plate-armoured knight with a red tabard and cape and a greatsword."""
    kit.reset_scene()
    P = kit.body_points(build=1.08)
    P["grips"] = ("R",)
    arm, segs = kit.build_armature(P)

    chain = mat("Chainmail", (0.30, 0.31, 0.33), rough=0.5, metal=0.6)
    steel = mat("Steel", (0.66, 0.68, 0.72), rough=0.42, metal=0.85)
    dark_steel = mat("DarkSteel", (0.24, 0.25, 0.28), rough=0.5, metal=0.8)
    gold = mat("Gold", (0.84, 0.63, 0.25), rough=0.38, metal=0.9)
    red = mat("RedCloth", (0.52, 0.06, 0.06), rough=0.8)
    leather = mat("Leather", (0.32, 0.19, 0.10), rough=0.75)
    skin_m = mat("Skin", SKIN, rough=0.6)
    eye = mat("Eye", (0.05, 0.05, 0.06), rough=0.3)

    soft = []   # pieces that bend with the body
    rigid = []  # (piece, bone) pieces that move with one bone

    body = make_body(P, chain, build=1.08, muscle=1.3)
    soft.append(body)
    # Sculpted breastplate that follows the muscles, with a ridge down the front
    soft.append(kit.shell(body, "Breastplate", steel, torso(1.06, 1.46), offset=0.028, thickness=0.012,
                          bumps=[kit.Bump((0, -0.15, 1.27), (0.012, 0.06, 0.16), 0.012, False)]))
    rigid.append((torus("Gorget", (0, 0.0, 1.475), 0.085, 0.026, steel, scale=(1.0, 0.95, 1.0)), "Chest"))
    rigid.append((torus("GorgetTrim", (0, 0.0, 1.455), 0.1, 0.009, gold), "Chest"))
    # Belt and tabard
    rigid.append((torus("Belt", (0, 0, 1.02), 0.158, 0.022, leather, scale=(1.0, 0.78, 1)), "Hips"))
    rigid.append((box("Buckle", (0, -0.128, 1.02), (0.06, 0.02, 0.05), gold, bevel=0.008), "Hips"))
    # Tabard panels (front and back) with a gold cross on the front
    front = kit.cloak("TabardFront", red, top=1.0, length=0.4, top_w=0.1, bottom_w=0.12, y0=0.125, curve=0.015,
                      folds=2, fold_depth=0.008, tilt=0.0, thickness=0.008)
    _flip_front(front)
    soft.append(front)
    soft.append(kit.cloak("TabardBack", red, top=1.0, length=0.4, top_w=0.1, bottom_w=0.12, y0=0.125, curve=0.015,
                          folds=2, fold_depth=0.008, tilt=0.0, thickness=0.008))
    soft.append(box("CrossV", (0, -0.142, 0.83), (0.034, 0.01, 0.2), gold, bevel=0.003))
    soft.append(box("CrossH", (0, -0.142, 0.875), (0.13, 0.01, 0.034), gold, bevel=0.003))
    # Hip plates (tassets)
    for sx in (1, -1):
        soft.append(box("Tasset", (sx * 0.115, -0.07, 0.93), (0.1, 0.05, 0.13), steel, bevel=0.02, rot=(-8, 0, sx * -15)))
    # Cape: hangs from under the shoulder plates and folds as it falls
    cape = kit.cloak("Cape", red, top=1.45, length=1.0, top_w=0.16, bottom_w=0.3, y0=0.12, curve=0.06,
                     folds=5, fold_depth=0.03, tilt=0.07)
    kit.skin(cape, arm, segs, only=["Chest", "Spine", "Hips"], sharp=2.0)
    for s in ("L", "R"):
        sx = 1 if s == "L" else -1
        sh = P["shoulder." + s]
        # Layered plate pauldron with gold-trimmed edges
        for piece in kit.pauldron("Pauldron." + s, sh, s, steel, trim=gold, plates=3, size=1.05):
            rigid.append((piece, "UpperArm." + s))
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
    # Knight's helm with a T-shaped face opening and a horsehair plume
    helm = sphere("Helm", (0, 0.005, 1.665), (0.118, 0.13, 0.148), steel, segs=24, rings=16)
    kit._delete_verts(helm, lambda co: co.y < -0.04 and (
        (abs(co.x) < 0.07 and 1.648 < co.z < 1.698) or (abs(co.x) < 0.03 and 1.555 < co.z < 1.698)))
    sol = helm.modifiers.new("thick", 'SOLIDIFY')
    sol.thickness = 0.008
    rigid.append((kit.bake_modifiers(helm, steel), "Head"))
    rigid.append((torus("HelmBrow", (0, 0.005, 1.705), 0.113, 0.008, gold, scale=(1, 1.1, 1)), "Head"))
    plume_pts = [Vector((0, -0.07 + 0.25 * k / 6, 1.80 + 0.045 * math.sin(math.pi * k / 6) - 0.13 * (k / 6) ** 2)) for k in range(7)]
    for k in range(6):
        r = 0.022 + 0.018 * math.sin(math.pi * (k + 0.5) / 6)
        rigid.append((tube("Plume", plume_pts[k], plume_pts[k + 1], r, r * 0.9, red, segs=10, squash=(0.6, 1.0)), "Head"))
    rigid.append((tube("PlumeTail", plume_pts[6], plume_pts[6] + Vector((0, 0.05, -0.12)), 0.03, 0.006, red, segs=10, squash=(0.6, 1.0)), "Head"))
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


def _flip_front(obj):
    """Turns a cape-shaped panel built behind the body into one in front of it."""
    from mathutils import Matrix
    obj.data.transform(Matrix.Diagonal((1, -1, 1, 1)))
    obj.data.flip_normals()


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
    P["grips"] = ("L",)
    arm, segs = kit.build_armature(P)
    green = mat("ForestGreen", (0.16, 0.36, 0.18), rough=0.85)
    dark_green = mat("DarkGreen", (0.09, 0.2, 0.1), rough=0.9)
    leather = mat("Leather", (0.42, 0.26, 0.13), rough=0.7)
    dark_leather = mat("DarkLeather", (0.22, 0.13, 0.07), rough=0.75)
    linen = mat("Linen", (0.68, 0.62, 0.48), rough=0.9)
    breeches = mat("Breeches", (0.42, 0.33, 0.22), rough=0.9)
    wood = mat("Wood", (0.45, 0.28, 0.12), rough=0.6)
    metal = mat("Iron", (0.55, 0.56, 0.58), rough=0.35, metal=0.85)
    feather = mat("Feather", (0.9, 0.88, 0.82), rough=0.8)
    feather_red = mat("FeatherRed", (0.7, 0.15, 0.1), rough=0.8)
    skin_m = mat("Skin", SKIN)
    eye = mat("Eye", (0.08, 0.06, 0.05), rough=0.3)
    hair = mat("Hair", (0.36, 0.22, 0.1), rough=0.8)

    soft, rigid = [], []
    body = make_body(P, dark_green, build=0.98, muscle=1.0)
    soft.append(body)
    # Leather jerkin and breeches that follow the body
    soft.append(kit.shell(body, "Jerkin", leather, torso(0.98, 1.45), offset=0.02, thickness=0.01))
    soft.append(kit.shell(body, "Breeches", breeches, lambda co: 0.55 < co.z < 0.99, offset=0.01, thickness=0.006))
    rigid.append((torus("Belt", (0, 0, 1.03), 0.15, 0.02, dark_leather, scale=(1.0, 0.8, 1)), "Hips"))
    rigid.append((box("Buckle", (0, -0.122, 1.03), (0.045, 0.018, 0.04), metal, bevel=0.006), "Hips"))
    rigid.append((box("Pouch", (0.12, -0.08, 0.98), (0.07, 0.05, 0.08), dark_leather, bevel=0.015), "Hips"))
    # Diagonal quiver strap and quiver with arrows
    rigid.append((tube("Strap", (0.16, -0.12, 1.42), (-0.13, -0.135, 1.08), 0.016, 0.016, dark_leather, squash=(1.0, 0.4)), "Chest"))
    # Quiver on the back, over the right shoulder, sitting on top of the cloak
    q_a, q_b = Vector((0.1, 0.235, 1.03)), Vector((-0.07, 0.23, 1.5))
    rigid.append((tube("Quiver", q_a, q_b, 0.05, 0.056, dark_leather), "Chest"))
    rigid.append((torus("QuiverRim", q_b, 0.056, 0.008, leather, rot=(0, -20, 0)), "Chest"))
    up = (q_b - q_a).normalized()
    for k, off in enumerate((-0.02, 0.0, 0.022)):
        base = q_b + Vector((off, 0.004 * k - 0.004, 0))
        tip = base + up * (0.1 + 0.015 * k)
        rigid.append((tube("Arrow", base, tip, 0.005, 0.005, wood, segs=6), "Chest"))
        for f, fm in ((0, feather_red), (1, feather)):
            fv = Vector((0.012 * (1 if f else -1), 0, 0))
            rigid.append((box("Fletch", tip - up * 0.025 + fv, (0.014, 0.004, 0.04), fm, bevel=0.0, rot=(0, -20, 0)), "Chest"))
    # Ragged woodland cloak
    cloak = kit.cloak("Cloak", green, top=1.46, length=0.95, top_w=0.17, bottom_w=0.29, y0=0.12, curve=0.06,
                      folds=6, fold_depth=0.025, ragged=0.09, tilt=0.06, seed=3)
    kit.skin(cloak, arm, segs, only=["Chest", "Spine", "Hips"], sharp=2.0)
    for s in ("L", "R"):
        sx = 1 if s == "L" else -1
        rigid.append((tube("Bracer." + s, P["elbow." + s].lerp(P["wrist." + s], 0.3), P["wrist." + s], 0.048, 0.043, leather), "LowerArm." + s))
    _boots(P, rigid, dark_leather, cuff=leather, height=0.22)
    for piece, bone in make_hands(P, skin_m):
        rigid.append((piece, bone))
    for piece in make_head(P, skin_m, eye, hair):
        rigid.append((piece, "Head"))
    rigid.append((sphere("HairBack", (0, 0.03, 1.69), (0.098, 0.1, 0.11), hair), "Head"))
    hood_m, cowl = kit.hood("Hood", green)
    rigid.append((hood_m, "Head"))
    rigid.append((cowl, "Chest"))
    # Longbow in the left hand. Built with its limbs along Y (the "weapon
    # axis"); Point() aims that axis, so Point(0, 0, 1) holds the bow upright.
    g = grip_point(P, "L")
    pts = []
    n = 24
    for k in range(n + 1):
        t = -1 + 2 * k / n
        # Recurve: the tips flick back toward the archer.
        pts.append(g + Vector((0, t * 0.68, -0.13 * (1 - t * t) + 0.05 * abs(t) ** 6)))
    for k in range(n):
        t = abs(-1 + 2 * (k + 0.5) / n)
        r = 0.016 - 0.008 * t
        a, b = pts[k], pts[k + 1]
        ext = (b - a) * 0.15  # overlap the pieces so no seams show
        rigid.append((tube("Bow", a - ext, b + ext, r, r, wood, segs=8), "Hand.L"))
    for tip in (pts[0], pts[-1]):
        rigid.append((sphere("BowNock", tip, 0.012, dark_leather), "Hand.L"))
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
    P["grips"] = ("R",)
    arm, segs = kit.build_armature(P)
    robe = mat("Robe", (0.2, 0.17, 0.38), rough=0.85)
    robe_dark = mat("RobeDark", (0.11, 0.09, 0.2), rough=0.9)
    gold = mat("Gold", (0.86, 0.66, 0.26), rough=0.3, metal=0.95)
    wood = mat("StaffWood", (0.36, 0.22, 0.12), rough=0.6)
    crystal = mat("Crystal", (0.15, 0.55, 1.0), rough=0.05, emit=0.7)
    beard_m = mat("Beard", (0.88, 0.88, 0.86), rough=0.9)
    leather = mat("Leather", (0.3, 0.2, 0.12), rough=0.75)
    skin_m = mat("Skin", SKIN)
    eye = mat("Eye", (0.07, 0.08, 0.12), rough=0.3)

    soft, rigid = [], []
    body = make_body(P, robe_dark, build=0.96, muscle=0.5)
    soft.append(body)
    # Robe: fitted on the chest, flaring out to the ankles
    soft.append(kit.shell(body, "RobeTop", robe, torso(1.04, 1.47), offset=0.022, thickness=0.01))
    skirt = lathe("RobeSkirt", [(0.15, 1.10), (0.17, 0.92), (0.22, 0.55), (0.27, 0.12), (0.28, 0.07)], robe, segs=26)
    hem = torus("Hem", (0, 0, 0.08), 0.278, 0.014, gold, segs=32)
    # The skirt only follows the hips and thighs (following the shins too
    # would stretch it into a balloon while running).
    skirt_bones = ["Hips", "Spine", "UpperLeg.L", "UpperLeg.R"]
    kit.skin(skirt, arm, segs, only=skirt_bones, sharp=2.0)
    kit.skin(hem, arm, segs, only=skirt_bones, sharp=2.0)
    # Gold trim down the front of the robe
    trim = tube("RobeTrim", (0, -0.152, 1.06), (0, -0.282, 0.09), 0.032, 0.04, gold, segs=8, squash=(1, 0.22))
    kit.skin(trim, arm, segs, only=skirt_bones, sharp=2.0)
    rigid.append((torus("Sash", (0, 0, 1.075), 0.158, 0.024, gold), "Hips"))
    rigid.append((box("SashTail", (0.05, -0.13, 0.9), (0.05, 0.015, 0.26), gold, bevel=0.006), "Hips"))
    # Shoulder cape and a tall wizard's collar that stands up behind the head
    rigid.append((lathe("ShoulderCape", [(0.07, 0.06), (0.12, 0.0), (0.2, -0.06), (0.23, -0.12)], robe_dark, segs=28,
                        center=(0, 0.005, 1.47)), "Chest"))
    collar = lathe("Collar", [(0.08, 0.0), (0.1, 0.08), (0.14, 0.17)], robe_dark, segs=28, center=(0, 0.02, 1.48))
    _keep_back_half(collar, y_min=-0.02)
    sol = collar.modifiers.new("thick", 'SOLIDIFY')
    sol.thickness = 0.012
    rigid.append((kit.bake_modifiers(collar, robe_dark), "Chest"))
    rigid.append((torus("CollarTrim", (0, 0, 1.475), 0.085, 0.014, gold), "Chest"))
    for s in ("L", "R"):
        # Wide sleeves
        rigid.append((tube("Sleeve." + s, P["elbow." + s].lerp(P["wrist." + s], 0.15), P["wrist." + s].lerp(P["hand_tip." + s], 0.0), 0.055, 0.085, robe), "LowerArm." + s))
        rigid.append((torus("Cuff." + s, P["wrist." + s], 0.08, 0.01, gold, rot=(0, 45 if s == "L" else -45, 0)), "LowerArm." + s))
    _boots(P, rigid, leather, height=0.1)
    for piece, bone in make_hands(P, skin_m):
        rigid.append((piece, bone))
    for piece in make_head(P, skin_m, eye, beard_m):
        rigid.append((piece, "Head"))
    # Full white beard: covers the cheeks and jaw, then flows to a point
    rigid.append((sphere("BeardJaw", (0, -0.045, 1.6), (0.09, 0.07, 0.075), beard_m, segs=20, rings=12), "Head"))
    rigid.append((tube("Beard", (0, -0.085, 1.58), (0, -0.125, 1.33), 0.075, 0.008, beard_m, segs=14, squash=(1, 0.55)), "Head"))
    for sx in (1, -1):
        # Drooping moustache and bushy eyebrows
        rigid.append((tube("Moustache", (sx * 0.008, -0.106, 1.625), (sx * 0.06, -0.09, 1.585), 0.016, 0.005, beard_m, segs=8), "Head"))
        rigid.append((sphere("BushyBrow", (sx * 0.038, -0.093, 1.692), (0.03, 0.016, 0.013), beard_m, rot=(0, sx * -12, 0)), "Head"))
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
    rigid.append((sphere("Crystal", g + Vector((0, -0.72, 0)), (0.05, 0.085, 0.05), crystal, segs=6, rings=3), "Hand.R"))
    # Small shards floating around the crystal
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        c = g + Vector((math.cos(a) * 0.085, -0.73 + 0.03 * k, math.sin(a) * 0.085))
        rigid.append((sphere("Shard", c, (0.012, 0.024, 0.012), crystal, segs=4, rings=2, rot=(20 * k, 0, 30)), "Hand.R"))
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
    P["grips"] = ("L", "R")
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
    body = make_body(P, cloth, build=0.95, muscle=1.1)
    soft.append(body)
    soft.append(kit.shell(body, "Vest", leather, torso(1.0, 1.44), offset=0.014, thickness=0.008))
    # Crossed belts with buckles, waist sash with hanging tails
    rigid.append((tube("BeltA", (0.16, -0.12, 1.42), (-0.12, -0.13, 1.1), 0.014, 0.014, cloth, squash=(1, 0.4)), "Chest"))
    rigid.append((tube("BeltB", (-0.16, -0.12, 1.42), (0.12, -0.13, 1.1), 0.014, 0.014, cloth, squash=(1, 0.4)), "Chest"))
    rigid.append((box("Clasp", (0, -0.14, 1.26), (0.04, 0.02, 0.04), brass, bevel=0.006, rot=(0, 45, 0)), "Chest"))
    rigid.append((torus("Sash", (0, 0, 1.02), 0.148, 0.026, crimson, scale=(1.0, 0.8, 1)), "Hips"))
    soft.append(box("SashTail", (-0.07, -0.12, 0.86), (0.06, 0.015, 0.28), crimson, bevel=0.006))
    for x in (0.12, -0.13):
        rigid.append((box("Pouch", (x, -0.07, 0.97), (0.06, 0.05, 0.07), leather, bevel=0.015), "Hips"))
    # Ragged half-cape slung over the left shoulder
    cape = kit.cloak("Cape", cloth, top=1.46, length=0.72, top_w=0.13, bottom_w=0.19, y0=0.12, curve=0.05,
                     folds=4, fold_depth=0.022, ragged=0.07, tilt=0.05, x_shift=0.07, seed=7)
    kit.skin(cape, arm, segs, only=["Chest", "Spine", "Hips"], sharp=2.0)
    for s in ("L", "R"):
        rigid.append((tube("Bracer." + s, P["elbow." + s].lerp(P["wrist." + s], 0.25), P["wrist." + s], 0.046, 0.041, leather), "LowerArm." + s))
        rigid.append((tube("Wrap." + s, P["knee." + s] + Vector((0, 0, -0.05)), P["ankle." + s] + Vector((0, 0, 0.12)), 0.058, 0.05, leather), "LowerLeg." + s))
    # One studded shoulder guard (on the side without the cape)
    sh = P["shoulder.R"]
    rigid.append((sphere("ShoulderGuard", sh + Vector((-0.01, 0, 0.035)), (0.095, 0.095, 0.06), leather), "UpperArm.R"))
    for k in range(3):
        rigid.append((sphere("Stud", sh + Vector((-0.03 - 0.03 * k, -0.02, 0.085 - 0.02 * k)), 0.011, brass), "UpperArm.R"))
    # Throwing knives strapped to the right thigh
    th_a, th_b = P["hip.R"], P["knee.R"]
    strap_c = th_a.lerp(th_b, 0.45)
    rigid.append((torus("ThighStrap", strap_c, 0.082, 0.012, leather, rot=(0, 0, 0)), "UpperLeg.R"))
    for k in range(3):
        base = strap_c + Vector((-0.06 + 0.012 * k, -0.06 + 0.035 * k, -0.06))
        rigid.append((box("Knife", base + Vector((0, 0, 0.08)), (0.006, 0.022, 0.1), steel, bevel=0.002, rot=(0, -12, 0)), "UpperLeg.R"))
        rigid.append((box("KnifeHilt", base, (0.012, 0.018, 0.045), leather, bevel=0.003, rot=(0, -12, 0)), "UpperLeg.R"))
    _boots(P, rigid, leather, height=0.12)
    for piece, bone in make_hands(P, leather):
        rigid.append((piece, bone))
    for piece in make_head(P, skin_m, eye, brow):
        rigid.append((piece, "Head"))
    hood_m, cowl = kit.hood("Hood", cloth, open_w=0.066, open_top=1.725, open_bottom=1.57)
    rigid.append((hood_m, "Head"))
    rigid.append((cowl, "Chest"))
    # Scarf tails from the mask, trailing down the back of the neck
    for k, sx in enumerate((0.02, -0.03)):
        rigid.append((tube("ScarfTail", (sx, 0.09, 1.6), (sx * 2.5, 0.16 + 0.02 * k, 1.42 - 0.05 * k), 0.022, 0.012, crimson, segs=8, squash=(1, 0.35)), "Head"))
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
    # A mesh with the same name as a bone makes Godot rename the BONE
    # (e.g. "Head" -> "Head_2"), which breaks physics and tools. Rename meshes.
    bone_names = {b.name for b in arm.data.bones}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name in bone_names:
            o.name = o.name + "_mesh"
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


def build_chainwarden():
    """THE CHAINWARDEN - a weathered wandering ranger in a dark world.
    Long hooded travel cloak (hood down), shoulder-length hair and a rugged
    beard, leather jerkin over a long split coat, bracers, tall boots and a
    straight longsword. One glowing soul chain wrapped round his left forearm
    is the only light on him."""
    kit.reset_scene()
    P = kit.body_points(build=1.02)
    P["grips"] = ("R",)
    c = head_c = Vector((0, -0.01, 1.655))  # head centre

    # Cloth and hair bone chains (spring physics in Godot makes them flow)
    CLOAK = dict(top=1.47, length=1.2, top_w=0.19, bottom_w=0.36, y0=0.13, curve=0.08, tilt=0.1)
    COAT_F = {sx: dict(top=1.04, length=0.56, top_w=0.075, bottom_w=0.1, y0=0.13, curve=0.03, tilt=0.0, x_shift=sx * 0.085) for sx in (1, -1)}
    COAT_B = dict(top=1.04, length=0.56, top_w=0.16, bottom_w=0.2, y0=0.13, curve=0.03, tilt=0.02)
    cloak_bones = kit.cloak_chains("Cloak", CLOAK, columns=4, links=4, parent="Chest")
    coat_l = kit.cloak_chains("CoatFL", COAT_F[1], columns=1, links=3, parent="UpperLeg.L", front=True)
    coat_r = kit.cloak_chains("CoatFR", COAT_F[-1], columns=1, links=3, parent="UpperLeg.R", front=True)
    coat_b = kit.cloak_chains("CoatB", COAT_B, columns=2, links=3, parent="Hips")
    # Six hair chains around the sides and back of the head (front = -Y)
    hair_chains = []
    for k, ang in enumerate((72, 112, 152, 208, 248, 288)):
        dx, dy = math.sin(math.radians(ang)), -math.cos(math.radians(ang))
        pts = [c + Vector((dx * 0.1, dy * 0.11, 0.02)), c + Vector((dx * 0.115, dy * 0.13, -0.09)),
               c + Vector((dx * 0.125, dy * 0.15, -0.2))]
        hair_chains += kit.chain_bones("Hair%d" % k, pts, "Head")
    w = P["wrist.L"]
    hang = [w + Vector((0.02, -0.01, 0)), w + Vector((0.04, 0.02, -0.1)), w + Vector((0.03, 0.04, -0.2))]
    soul_bones = kit.chain_bones("SoulChain", hang, "LowerArm.L")
    arm, segs = kit.build_armature(P, extra=cloak_bones + coat_l + coat_r + coat_b + hair_chains + soul_bones)
    names = kit.bone_names

    cloak_m = mat("TravelCloak", (0.17, 0.17, 0.15), rough=0.95)
    coat = mat("Coat", (0.19, 0.15, 0.12), rough=0.9)
    leather = mat("Jerkin", (0.27, 0.18, 0.12), rough=0.8)
    dark_leather = mat("DarkLeather", (0.13, 0.09, 0.07), rough=0.8)
    trousers = mat("Trousers", (0.16, 0.15, 0.14), rough=0.95)
    shirt = mat("Shirt", (0.2, 0.22, 0.18), rough=0.95)
    iron = mat("WornIron", (0.42, 0.42, 0.43), rough=0.45, metal=0.85)
    steel = mat("BladeSteel", (0.6, 0.62, 0.65), rough=0.3, metal=0.9)
    hair = mat("Hair", (0.14, 0.1, 0.075), rough=0.85)
    hair_dark = mat("HairDark", (0.07, 0.05, 0.04), rough=0.9)
    hair_shades = [mat("HairA", (0.17, 0.12, 0.085), rough=0.72), mat("HairB", (0.13, 0.095, 0.07), rough=0.75),
                   mat("HairC", (0.22, 0.16, 0.11), rough=0.7), mat("HairD", (0.1, 0.075, 0.055), rough=0.78)]
    beard_m = mat("Stubble", (0.2, 0.15, 0.11), rough=0.9)
    skin_m = mat("Skin", (0.78, 0.6, 0.48), rough=0.6)
    eye = mat("Eye", (0.08, 0.1, 0.12), rough=0.3)
    soul = mat("SoulGlow", (0.15, 0.55, 1.0), rough=0.3, emit=1.6)
    soul_chain = mat("SoulChain", (0.12, 0.45, 0.9), rough=0.25, metal=0.4, emit=0.9)

    soft, rigid = [], []
    body = make_body(P, shirt, build=1.02, muscle=0.6)
    soft.append(body)
    # Trousers and a fitted leather jerkin over the shirt
    soft.append(kit.shell(body, "Trousers", trousers, lambda co: 0.2 < co.z < 1.02, offset=0.008, thickness=0.005))
    # Leather jerkin: thick leather (smooths over the muscles), split down
    # the front into a V-neck, laced through iron eyelets, stitched seams
    def slit(z):
        """Half-width of the front opening at height z (a laced slit, opening into a V)."""
        return 0.008 + max(0.0, z - 1.31) * 0.42

    def jerkin_keep(co):
        if not torso(0.98, 1.4)(co):
            return False
        return not (co.y < 0 and abs(co.x) < slit(co.z))
    jerkin, jerkin_hem = kit.shell(body, "Jerkin", leather, jerkin_keep, offset=0.024, thickness=0.011,
                                   smooth_edge=4, soften=10, detail=2, trim=dark_leather, trim_radius=0.0055)
    soft.append(jerkin)
    soft.append(jerkin_hem)
    bpy.context.view_layer.update()
    lace = mat("JerkinLace", (0.42, 0.3, 0.19), rough=0.8)
    eyelets = {1: [], -1: []}
    for k in range(8):
        z = 1.03 + 0.036 * k
        for sx in (1, -1):
            sp = kit.surface_point(jerkin, sx * (slit(z) + 0.009), z, lift=0.001)
            if sp:
                eyelets[sx].append(sp)
                soft.append(torus("Eyelet", sp, 0.0045, 0.0016, iron, rot=(90, 0, 0), segs=10, rings=5))
    pairs = list(zip(eyelets[1], eyelets[-1]))
    for k in range(len(pairs) - 1):  # criss-cross: left eyelet to the right one above, and back
        for a, b in ((pairs[k][0], pairs[k + 1][1]), (pairs[k][1], pairs[k + 1][0])):
            mid = (a + b) / 2 + Vector((0, -0.004, 0))
            soft.append(tube("Lace", a, mid, 0.0021, 0.0021, lace, segs=6))
            soft.append(tube("Lace", mid, b, 0.0021, 0.0021, lace, segs=6))
    if pairs:  # loose lace ends hanging from the top pair
        for top in pairs[-1]:
            soft.append(tube("LaceEnd", top, top + Vector((0.004, -0.006, -0.07)), 0.002, 0.0015, lace, segs=6))
    # Stitched seams down the front panels
    stitch = mat("Stitch", (0.52, 0.42, 0.3), rough=0.8)
    for sx in (1, -1):
        for k in range(14):
            z = 1.0 + 0.026 * k
            sp = kit.surface_point(jerkin, sx * 0.085, z, lift=0.0008)
            if sp:
                soft.append(box("Stitch", sp, (0.0025, 0.002, 0.011), stitch, bevel=0.0, rot=(0, sx * 8, 0)))
    # Sword strap (baldric) across the chest, right shoulder to left hip, iron buckle in the middle
    raw = []
    for k in range(19):
        t = k / 18
        x, z = -0.13 + 0.27 * t, 1.43 - 0.44 * t
        sp = kit.surface_point(jerkin, x, z, lift=0.006)
        raw.append(sp if (sp is not None and sp.y < -0.07) else None)  # hits through the opening don't count
    # Bridge any gaps (where the strap crosses the laced opening) between neighbours
    strap_pts = []
    known = [i for i, q in enumerate(raw) if q is not None]
    for i, q in enumerate(raw):
        if q is None and known:
            lo = max([k for k in known if k < i], default=None)
            hi = min([k for k in known if k > i], default=None)
            if lo is not None and hi is not None:
                q = raw[lo].lerp(raw[hi], (i - lo) / (hi - lo)) + Vector((0, -0.006, 0))
        if q is not None:
            strap_pts.append(q)
    if len(strap_pts) > 1:
        soft.append(kit.strap("Baldric", strap_pts, 0.042, 0.006, dark_leather))
    if len(strap_pts) > 4:
        mid = strap_pts[len(strap_pts) // 2]
        soft.append(box("BaldricBuckle", mid + Vector((0, -0.006, 0)), (0.05, 0.008, 0.042), iron, bevel=0.006, rot=(0, -30, 0)))
        soft.append(box("BuckleHole", mid + Vector((0, -0.011, 0)), (0.03, 0.006, 0.022), dark_leather, bevel=0.002, rot=(0, -30, 0)))
    # Loose shirt sleeves with folds, bunching above the bracers
    for s in ("L", "R"):
        soft.append(kit.sleeve(body, "Sleeve." + s, shirt, P["shoulder." + s], P["elbow." + s], P["wrist." + s],
                               seed=3 if s == "L" else 4, bunch_at=0.32))
    # Lacing down the jerkin front
    # Long coat skirts: two front panels split down the middle, and a back panel
    for sx in (1, -1):
        panel = kit.cloak("CoatFront", coat, folds=2, fold_depth=0.012, ragged=0.03, thickness=0.008, seed=20 + sx, **COAT_F[sx])
        _flip_front(panel)
        kit.skin(panel, arm, segs, only=names(coat_l if sx > 0 else coat_r), sharp=3.0)
    back = kit.cloak("CoatBack", coat, folds=3, fold_depth=0.012, ragged=0.03, thickness=0.008, seed=23, **COAT_B)
    kit.skin(back, arm, segs, only=names(coat_b), sharp=3.0)
    # Belts: a wide one at the waist, with a knife and a pouch
    rigid.append((torus("Belt", (0, 0, 1.03), 0.152, 0.024, dark_leather, scale=(1.0, 0.8, 1)), "Hips"))
    rigid.append((box("Buckle", (0, -0.125, 1.03), (0.05, 0.018, 0.045), iron, bevel=0.006), "Hips"))
    rigid.append((box("Pouch", (-0.12, -0.08, 0.97), (0.07, 0.05, 0.08), dark_leather, bevel=0.015), "Hips"))
    rigid.append((box("KnifeSheath", (0.13, -0.05, 0.93), (0.03, 0.025, 0.17), dark_leather, bevel=0.008, rot=(0, -10, 0)), "Hips"))
    rigid.append((tube("KnifeHilt", (0.135, -0.05, 1.01), (0.14, -0.05, 1.09), 0.012, 0.012, dark_leather, segs=8), "Hips"))
    # Long travel cloak with a cowl and the hood pushed back
    cloak = kit.cloak("Cloak", cloak_m, folds=7, fold_depth=0.035, ragged=0.1, seed=9, **CLOAK)
    kit.skin(cloak, arm, segs, only=names(cloak_bones), sharp=3.0)
    # Cowl: drapes over the shoulders instead of sticking out
    cowl = lathe("Cowl", [(0.075, 0.06), (0.1, 0.02), (0.15, -0.025), (0.195, -0.075), (0.215, -0.115), (0.218, -0.13)],
                 cloak_m, segs=56, center=(0, 0.015, 1.5), scale_xy=(1.0, 0.84))
    # open at the front in a V that widens downward, where the cloak is pinned
    kit._delete_verts(cowl, lambda co: co.y < -0.06 and abs(co.x) < 0.012 + max(0.0, 1.47 - co.z) * 0.75)
    cowl_c = Vector((0, 0.015, 1.43))
    folds = []
    for k in range(14):  # soft vertical folds all round
        ang = 2 * math.pi * k / 14
        d = Vector((math.cos(ang) * 0.2, math.sin(ang) * 0.17, -0.03))
        folds.append(kit.Bump(cowl_c + d, (0.03, 0.03, 0.06), 0.008 if k % 2 else -0.005, mirror=False))
    kit.sculpt(cowl, folds)
    sol = cowl.modifiers.new("thick", 'SOLIDIFY')
    sol.thickness = 0.01
    cowl = kit.bake_modifiers(cowl, cloak_m)
    rigid.append((cowl, "Chest"))
    # Round iron brooch pinning the cloak at the left collarbone
    br = Vector((0.03, -0.145, 1.452))
    rigid.append((torus("Brooch", br, 0.019, 0.0045, iron, rot=(90, 0, 0), segs=20, rings=6), "Chest"))
    rigid.append((tube("BroochFace", br + Vector((0, 0.003, 0)), br + Vector((0, -0.003, 0)), 0.015, 0.015,
                       mat("BroochDark", (0.2, 0.19, 0.2), rough=0.4, metal=0.8), segs=16), "Chest"))
    rigid.append((tube("BroochPin", br + Vector((-0.03, -0.005, -0.004)), br + Vector((0.03, -0.005, 0.004)), 0.0025, 0.0018, iron, segs=6), "Chest"))
    hood_back = sphere("HoodDown", (0, 0.12, 1.5), (0.13, 0.08, 0.09), cloak_m, segs=20, rings=12)
    rigid.append((hood_back, "Chest"))

    for s in ("L", "R"):
        el, wr = P["elbow." + s], P["wrist." + s]
        b0, b1 = el.lerp(wr, 0.32), wr + (wr - el).normalized() * 0.005
        rigid.append((tube("Bracer." + s, b0, b1, 0.051, 0.045, dark_leather), "LowerArm." + s))
        axis = (b1 - b0).normalized()
        tilt = (0, 45 if s == "L" else -45, 0)
        # Stitched rolled rims at both ends
        for end, r in ((b0, 0.052), (b1, 0.046)):
            rigid.append((torus("BracerRim." + s, end, r, 0.0045, leather, rot=tilt, segs=24, rings=6), "LowerArm." + s))
        # Criss-cross lacing along the outside of the forearm
        perp = axis.cross(Vector((0, 1, 0))).normalized()
        out_dir = -perp if s == "L" else perp
        out_dir = axis.cross(out_dir).cross(axis).normalized()
        if out_dir.z < 0:
            out_dir = -out_dir
        side_dir = axis.cross(out_dir).normalized()
        lace = mat("Lace", (0.5, 0.38, 0.24), rough=0.8)
        n = 5
        for k in range(n):
            t0, t1 = 0.12 + 0.76 * k / n, 0.12 + 0.76 * (k + 1) / n
            for sgn in (1, -1):
                p0 = b0.lerp(b1, t0) + out_dir * 0.05 + side_dir * 0.012 * sgn
                p1 = b0.lerp(b1, t1) + out_dir * 0.047 - side_dir * 0.012 * sgn
                rigid.append((tube("BracerLace." + s, p0, p1, 0.0022, 0.0022, lace, segs=5), "LowerArm." + s))
        # Buckled strap round the upper arm
        ua = P["shoulder." + s].lerp(el, 0.55)
        rigid.append((torus("ArmStrap." + s, ua, 0.066, 0.006, dark_leather, rot=tilt, segs=24, rings=6), "UpperArm." + s))
    # Layered leather shoulder guard on the left shoulder, strapped on
    # (flattened and tilted down the arm so it reads as stiff leather plates, not a dome)
    from mathutils import Matrix
    sh = P["shoulder.L"]
    squash = Matrix.Translation(sh) @ Matrix.Rotation(math.radians(-12), 4, 'Y') @ Matrix.Diagonal((1.0, 0.9, 0.55, 1.0)) @ Matrix.Translation(-sh)
    for piece in kit.pauldron("ShoulderGuard", sh, "L", leather, trim=dark_leather, plates=3, size=0.78):
        piece.data.transform(squash)
        rigid.append((piece, "UpperArm.L"))
    _boots(P, rigid, dark_leather, cuff=leather, height=0.3)
    for piece, bone in make_hands(P, skin_m, glove=dark_leather):
        rigid.append((piece, bone))

    # Head: weathered face, shoulder-length hair, rugged short beard
    head_parts = make_head(P, skin_m, eye, hair, jaw=1.15)
    for piece in head_parts:
        rigid.append((piece, "Head"))
    c = head_c
    # Hair: a dark under-layer on the scalp, then ~450 fine strands grown in
    # locks - swept back from the hairline, lying along the head, falling past
    # the ears to the shoulders. Several shades are mixed for a natural look.
    def hairline(p, margin=0.0):
        """Where hair grows: not on the forehead, not on the temples beside
        the eyes, and on the sides only from behind the ears down."""
        rel = p - c
        if rel.y < -0.035 + margin and rel.z < 0.05 + margin:   # forehead and face
            return False
        if rel.y < 0.025 + margin and rel.z < 0.03 + margin:    # temples, beside the eyes
            return False
        return rel.z > -0.07                                    # down to the nape
    hb = sphere("HairBase", c + Vector((0, 0.006, 0.0)), (0.094, 0.106, 0.124), hair_dark, segs=32, rings=24)
    kit._delete_verts(hb, lambda co: not hairline(co, margin=0.012))  # just inside the hairline
    rigid.append((hb, "Head"))

    strands = kit.hair_strands(
        "Hair", hair_shades, c, (0.09, 0.102, 0.12),
        obstacles=[((0, 0.12, 1.5), (0.14, 0.09, 0.1)),        # hood resting on the back
                   ((0, 0.02, 1.44), (0.16, 0.14, 0.05))],      # top of the shoulders / cowl
        clumps=190, per_clump=6, length=(0.31, 0.39), hairline=hairline, seed=31,
        width=(0.0085, 0.0018), wave=0.003, gravity=0.9,
        # nothing in front of the face: eyes, cheeks, nose, mouth
        keep_clear=lambda q: (q - c).y < -0.045 and (q - c).z < 0.045)
    for strand_mesh in strands:
        kit.skin(strand_mesh, arm, segs, only=names(hair_chains), sharp=3.0)
        # On the scalp hair is fixed to the head; only the hanging lengths swing.
        kit.pin_above(strand_mesh, "Head", z_full=c.z - 0.01, z_free=c.z - 0.11)

    # Short rugged beard and moustache grown from the skin
    for piece in make_beard("Beard", hair_shades, beard_m, head_parts[0], chin_length=0.04):
        rigid.append((piece, "Head"))

    # One soul chain wound round the left forearm, its broken end hanging free
    wrap = kit.spiral(P["elbow.L"].lerp(P["wrist.L"], 0.2), P["wrist.L"], 0.058, 2.0, phase=1.0)
    rigid.append((kit.chain("ArmChain", wrap, soul_chain, link=0.028, wire=0.0055), "LowerArm.L"))
    hanging = kit.chain("HangingChain", hang, soul_chain, link=0.028, wire=0.0055)
    kit.skin(hanging, arm, segs, only=names(soul_bones), sharp=3.0)

    # Straight hand-and-a-half longsword
    g = grip_point(P, "R")
    rigid.append((tube("Grip", g + Vector((0, 0.1, 0)), g + Vector((0, -0.09, 0)), 0.016, 0.016, dark_leather, segs=8), "Hand.R"))
    for k in range(4):
        rigid.append((torus("Wrap", g + Vector((0, 0.07 - 0.045 * k, 0)), 0.017, 0.004, leather, rot=(90, 0, 0), segs=12, rings=4), "Hand.R"))
    rigid.append((sphere("Pommel", g + Vector((0, 0.12, 0)), (0.026, 0.024, 0.026), iron, segs=10, rings=6), "Hand.R"))
    rigid.append((box("Guard", g + Vector((0, -0.105, 0)), (0.22, 0.028, 0.028), iron, bevel=0.008), "Hand.R"))
    for sx in (1, -1):
        rigid.append((sphere("GuardEnd", g + Vector((sx * 0.112, -0.105, 0)), 0.018, iron, segs=8, rings=6), "Hand.R"))
    rigid.append((kit.blade("Blade", g + Vector((0, -0.12, 0)), 0.92, 0.058, 0.016, steel, tip=0.12, taper=0.8), "Hand.R"))
    rigid.append((box("Fuller", g + Vector((0, -0.42, 0)), (0.012, 0.52, 0.018), mat("FullerDark", (0.2, 0.2, 0.22), rough=0.4, metal=0.8), bevel=0.0), "Hand.R"))

    _bind(arm, segs, soft, rigid)
    build_warrior_animations(arm)
    _export(arm, "chainwarden")


def build_chainwarden_lp():
    """THE CHAINWARDEN - chunky low-poly version. Same character (wandering
    ranger, travel cloak, longsword) in a simple, bold, flat-shaded style
    that reads well from the game camera and is light to render. The glowing
    soul chains keep their full detail - they are his signature."""
    kit.reset_scene()
    P = kit.body_points(build=1.12)
    P["grips"] = ("R",)
    c = Vector((0, -0.01, 1.66))  # head centre
    V = Vector

    CLOAK = dict(top=1.47, length=1.18, top_w=0.2, bottom_w=0.38, y0=0.14, curve=0.08, tilt=0.12)
    cloak_bones = kit.cloak_chains("Cloak", CLOAK, columns=3, links=3, parent="Chest")
    COAT_F = {sx: dict(top=1.04, length=0.5, top_w=0.085, bottom_w=0.11, y0=0.14, curve=0.03, tilt=0.0, x_shift=sx * 0.09) for sx in (1, -1)}
    coat_l = kit.cloak_chains("CoatFL", COAT_F[1], columns=1, links=2, parent="UpperLeg.L", front=True)
    coat_r = kit.cloak_chains("CoatFR", COAT_F[-1], columns=1, links=2, parent="UpperLeg.R", front=True)
    hair_chains = []
    for k, ang in enumerate((90, 180, 270)):
        dx, dy = math.sin(math.radians(ang)), -math.cos(math.radians(ang))
        hair_chains += kit.chain_bones("Hair%d" % k, [c + V((dx * 0.1, dy * 0.1, 0.0)), c + V((dx * 0.12, dy * 0.13, -0.1)),
                                                     c + V((dx * 0.13, dy * 0.14, -0.2))], "Head")
    w = P["wrist.L"]
    hang = [w + V((0.02, -0.01, 0)), w + V((0.045, 0.02, -0.11)), w + V((0.035, 0.045, -0.22))]
    soul_bones = kit.chain_bones("SoulChain", hang, "LowerArm.L")
    arm, segs = kit.build_armature(P, extra=cloak_bones + coat_l + coat_r + hair_chains + soul_bones)
    names = kit.bone_names

    # Palette: dark and earthy, one glow
    skin_m = mat("LP_Skin", (0.8, 0.6, 0.48), rough=0.8)
    hair_m = mat("LP_Hair", (0.2, 0.14, 0.1), rough=0.9)
    shirt = mat("LP_Shirt", (0.22, 0.25, 0.2), rough=0.95)
    leather = mat("LP_Leather", (0.36, 0.23, 0.14), rough=0.85)
    dark = mat("LP_DarkLeather", (0.16, 0.11, 0.08), rough=0.85)
    cloth = mat("LP_Cloak", (0.18, 0.2, 0.18), rough=0.95)
    trousers = mat("LP_Trousers", (0.17, 0.16, 0.15), rough=0.95)
    iron = mat("LP_Iron", (0.45, 0.45, 0.47), rough=0.5, metal=0.8)
    steel = mat("LP_Steel", (0.68, 0.7, 0.73), rough=0.35, metal=0.85)
    eye_m = mat("LP_Eye", (0.08, 0.08, 0.1), rough=0.4)
    soul_chain = mat("SoulChain", (0.12, 0.45, 0.9), rough=0.25, metal=0.4, emit=0.9)

    soft, rigid, keep_smooth = [], [], []

    # Body: blocky skin-modifier body with chunky proportions (broad shoulders, big hands)
    pts, edges, radii = [], [], []

    def add(p, r, parent=None):
        pts.append(tuple(p))
        radii.append(r if isinstance(r, tuple) else (r, r))
        if parent is not None:
            edges.append((parent, len(pts) - 1))
        return len(pts) - 1
    pel = add(P["pelvis"], (0.16, 0.11))
    wst = add(V((0, 0, 1.12)), (0.15, 0.1), pel)
    chs = add(V((0, 0, 1.3)), (0.19, 0.12), wst)
    nck = add(V((0, 0, 1.47)), 0.06, chs)
    for s in ("L", "R"):
        sx = 1 if s == "L" else -1
        sh = add(P["shoulder." + s] + V((sx * 0.01, 0, 0.0)), 0.075, chs)
        el = add(P["elbow." + s], 0.058, sh)
        add(P["wrist." + s], 0.048, el)
        hp = add(P["hip." + s], 0.09, pel)
        kn = add(P["knee." + s], 0.068, hp)
        an = add(P["ankle." + s], 0.06, kn)
        add(P["toe." + s], (0.06, 0.05), an)
    body = kit.skin_body("LP_Body", pts, edges, radii, shirt, subdiv=1)
    soft.append(body)

    # Trousers, jerkin (simple vest with a V), belt
    soft.append(kit.shell(body, "LP_Trousers", trousers, lambda q: 0.25 < q.z < 1.02, offset=0.006, thickness=0.0))
    jerkin = kit.shell(body, "LP_Jerkin", leather,
                       lambda q: 0.98 < q.z < 1.42 and abs(q.x) < 0.17 - max(0.0, q.z - 1.36) * 1.2
                       and not (q.y < 0 and abs(q.x) < 0.006 + max(0.0, q.z - 1.33) * 0.55),
                       offset=0.022, thickness=0.014, smooth_edge=2, detail=3)
    soft.append(jerkin)
    rigid.append((tube("LP_Belt", (0, 0, 0.99), (0, 0, 1.05), 0.175, 0.175, dark, segs=8, squash=(1.0, 0.75)), "Hips"))
    rigid.append((box("LP_Buckle", (0, -0.135, 1.02), (0.06, 0.02, 0.05), iron, bevel=0.0), "Hips"))
    rigid.append((box("LP_Pouch", (-0.13, -0.09, 0.95), (0.08, 0.06, 0.09), dark, bevel=0.0), "Hips"))
    # Baldric: one chunky strap with a buckle
    bpy.context.view_layer.update()
    strap_pts = []
    for k in range(11):
        t = k / 10
        x, z = -0.15 + 0.3 * t, 1.44 - 0.44 * t
        sp = kit.surface_point(jerkin, x, z, lift=0.007)
        if sp is not None and sp.y < -0.07:
            strap_pts.append(sp)
    if len(strap_pts) > 1:
        soft.append(kit.strap("LP_Baldric", strap_pts, 0.055, 0.01, dark))
        mid = strap_pts[len(strap_pts) // 2]
        soft.append(box("LP_BaldricBuckle", mid + V((0, -0.008, 0)), (0.06, 0.01, 0.05), iron, bevel=0.0, rot=(0, -32, 0)))

    # Coat skirts (front panels swing with the legs)
    for sx in (1, -1):
        panel = kit.cloak("LP_CoatFront", leather, folds=1, fold_depth=0.01, ragged=0.04, thickness=0.012, seed=30 + sx,
                          cols=4, rows=3, **COAT_F[sx])
        _flip_front(panel)
        kit.skin(panel, arm, segs, only=names(coat_l if sx > 0 else coat_r), sharp=3.0)

    # Travel cloak: few big folds, ragged hem; chunky collar
    cloak = kit.cloak("LP_Cloak", cloth, folds=3, fold_depth=0.04, ragged=0.12, seed=9, cols=10, rows=5, thickness=0.016, **CLOAK)
    kit.skin(cloak, arm, segs, only=names(cloak_bones), sharp=3.0)
    collar = lathe("LP_Collar", [(0.09, 0.05), (0.15, -0.01), (0.22, -0.08), (0.235, -0.12)], cloth, segs=10,
                   center=(0, 0.02, 1.5), scale_xy=(1.0, 0.85), smooth=False)
    kit._delete_verts(collar, lambda q: q.y < -0.09 and abs(q.x) < 0.03)
    rigid.append((collar, "Chest"))
    rigid.append((sphere("LP_Brooch", (0.05, -0.155, 1.45), (0.024, 0.012, 0.024), iron, segs=6, rings=3), "Chest"))

    # Arms: chunky bracers and mitten-like gloved fists (fingers still have bones for the grip)
    for s in ("L", "R"):
        el, wr = P["elbow." + s], P["wrist." + s]
        rigid.append((tube("LP_Bracer." + s, el.lerp(wr, 0.3), wr + (wr - el).normalized() * 0.01, 0.062, 0.056, dark, segs=6), "LowerArm." + s))
        wh, u, vv, pp = kit.hand_frame(P, s)
        if s in P["grips"]:
            gc = kit.grip_center(P, s)
            fist = kit.oriented_box("LP_Fist." + s, gc + pp * 0.005 - u * 0.005, (u, vv, pp), (0.075, 0.1, 0.075), dark, bevel=0.012)
        else:
            fist = kit.oriented_box("LP_Fist." + s, wh + u * 0.06 + pp * 0.01, (u, vv, pp), (0.11, 0.085, 0.05), dark, bevel=0.012)
        rigid.append((fist, "Hand." + s))
        rigid.append((kit.oriented_box("LP_Thumb." + s, wh + u * 0.045 - vv * 0.045 + pp * 0.02, (u, vv, pp), (0.045, 0.025, 0.028), dark, bevel=0.006), "Hand." + s))

    # Boots: big chunky boots with a cuff
    for s in ("L", "R"):
        an, ball, toe = P["ankle." + s], P["ball." + s], P["toe." + s]
        rigid.append((box("LP_Boot." + s, an.lerp(ball, 0.5) + V((0, -0.01, -0.03)), (0.12, 0.24, 0.1), dark, bevel=0.0), "Foot." + s))
        rigid.append((tube("LP_BootShaft." + s, an + V((0, 0, -0.04)), an + V((0, 0, 0.3)), 0.075, 0.082, dark, segs=6), "LowerLeg." + s))
        rigid.append((tube("LP_BootCuff." + s, an + V((0, 0, 0.27)), an + V((0, 0, 0.33)), 0.092, 0.095, leather, segs=6), "LowerLeg." + s))

    # Head: a chunky faceted head - square jaw, wedge nose, dark eyes under a heavy brow
    head = sphere("LP_Head", c, (0.095, 0.105, 0.12), skin_m, segs=8, rings=6, smooth=False)
    for vtx in head.data.vertices:
        rel = vtx.co - c
        if rel.z < -0.02:
            vtx.co.x = c.x + rel.x * 1.05      # square jaw
    rigid.append((head, "Head"))
    rigid.append((tube("LP_Nose", c + V((0, -0.1, 0.02)), c + V((0, -0.125, -0.03)), 0.012, 0.022, skin_m, segs=3, squash=(1.0, 0.8)), "Head"))
    for sx in (1, -1):
        rigid.append((box("LP_Eye", c + V((sx * 0.036, -0.1, 0.012)), (0.024, 0.01, 0.014), eye_m, bevel=0.0), "Head"))
        rigid.append((box("LP_Brow", c + V((sx * 0.037, -0.106, 0.034)), (0.044, 0.018, 0.014), hair_m, bevel=0.0, rot=(0, sx * 8, 0)), "Head"))
        rigid.append((box("LP_Ear", c + V((sx * 0.095, 0.01, -0.005)), (0.02, 0.035, 0.045), skin_m, bevel=0.0), "Head"))
    # Beard: a chunky faceted block around the jaw, with a moustache wedge
    beard = sphere("LP_Beard", c + V((0, -0.035, -0.07)), (0.088, 0.085, 0.07), hair_m, segs=8, rings=6, smooth=False)
    kit._delete_verts(beard, lambda q: q.z > c.z - 0.03)
    rigid.append((beard, "Head"))
    rigid.append((box("LP_Moustache", c + V((0, -0.118, -0.045)), (0.07, 0.022, 0.018), hair_m, bevel=0.0), "Head"))
    rigid.append((box("LP_Mouth", c + V((0, -0.118, -0.064)), (0.034, 0.012, 0.008), eye_m, bevel=0.0), "Head"))
    # Hair: a faceted cap plus a few big locks that swing on hair chains
    cap = sphere("LP_HairCap", c + V((0, 0.012, 0.03)), (0.103, 0.113, 0.11), hair_m, segs=8, rings=6, smooth=False)
    kit._delete_verts(cap, lambda q: q.y < c.y - 0.05 and q.z < c.z + 0.04)
    rigid.append((cap, "Head"))
    for k, ang in enumerate((95, 125, 155, 180, 205, 235, 265)):  # behind the ears and down the back only
        dx, dy = math.sin(math.radians(ang)), -math.cos(math.radians(ang))
        a = c + V((dx * 0.085, dy * 0.095, 0.02))
        lock = tube("LP_HairLock", a, a + V((dx * 0.035, dy * 0.04, -0.23)), 0.04, 0.012, hair_m, segs=4, smooth=False)
        kit.skin(lock, arm, segs, only=names(hair_chains), sharp=3.0)
        kit.pin_above(lock, "Head", z_full=c.z - 0.01, z_free=c.z - 0.11)

    # Longsword: simple and bold
    g = grip_point(P, "R")
    rigid.append((tube("LP_Grip", g + V((0, 0.11, 0)), g + V((0, -0.1, 0)), 0.018, 0.018, dark, segs=6), "Hand.R"))
    rigid.append((sphere("LP_Pommel", g + V((0, 0.13, 0)), 0.032, iron, segs=6, rings=4, smooth=False), "Hand.R"))
    rigid.append((box("LP_Guard", g + V((0, -0.115, 0)), (0.26, 0.035, 0.04), iron, bevel=0.0), "Hand.R"))
    rigid.append((kit.blade("LP_Blade", g + V((0, -0.13, 0)), 0.95, 0.075, 0.022, steel, tip=0.14, segs=4), "Hand.R"))

    # SOUL CHAINS - kept fully detailed: wrapped round the left forearm, broken end hanging
    wrap = kit.spiral(P["elbow.L"].lerp(P["wrist.L"], 0.2), P["wrist.L"], 0.07, 2.0, phase=1.0)
    arm_chain = kit.chain("ArmChain", wrap, soul_chain, link=0.032, wire=0.0065)
    rigid.append((arm_chain, "LowerArm.L"))
    hanging = kit.chain("HangingChain", hang, soul_chain, link=0.032, wire=0.0065)
    kit.skin(hanging, arm, segs, only=names(soul_bones), sharp=3.0)
    keep_smooth += [arm_chain, hanging]

    _bind(arm, segs, soft, rigid)
    kit.flat_shade([o for o in bpy.data.objects if o.type == 'MESH' and o not in keep_smooth])
    build_warrior_animations(arm)
    _export(arm, "chainwarden_lp")


def build_body_check():
    """Just the muscled body and head (no clothes), for checking anatomy."""
    kit.reset_scene()
    P = kit.body_points(build=1.0)
    P["grips"] = ()
    arm, segs = kit.build_armature(P)
    suit = mat("Suit", (0.62, 0.6, 0.58), rough=0.55)
    skin_m = mat("Skin", SKIN)
    eye = mat("Eye", (0.05, 0.05, 0.06))
    soft, rigid = [make_body(P, suit)], []
    for piece in make_head(P, skin_m, eye, mat("Brow", (0.25, 0.15, 0.08))):
        rigid.append((piece, "Head"))
    for piece, bone in make_hands(P, skin_m):
        rigid.append((piece, bone))
    _bind(arm, segs, soft, rigid)
    common_animations(arm, _merge(FREE_ARM["L"], FREE_ARM["R"]))
    _export(arm, "body_check")


HEROES = {"body_check": build_body_check, "warrior": build_warrior, "ranger": build_ranger, "mage": build_mage, "rogue": build_rogue, "chainwarden": build_chainwarden, "chainwarden_lp": build_chainwarden_lp}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in HEROES] or [h for h in HEROES if h != "body_check"]
    for n in names:
        HEROES[n]()
