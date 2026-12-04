"""
Shared toolkit for building the Soul Chain heroes in Blender (run headless).

Everything is made from code: simple shapes (spheres, tubes, boxes) are
combined into stylized low-poly characters, all sharing ONE skeleton so every
animation works on every hero.

Coordinate system (Blender): Z is up, the character faces -Y, and +X is the
character's LEFT side ("L" bones). 1 unit = 1 metre.
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

# ---------------------------------------------------------------------------
# Scene
# ---------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials.clear()
    bpy.context.scene.render.fps = 30


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Materials (simple coloured, slightly rough "hand-painted" look)
# ---------------------------------------------------------------------------
_materials = {}


def to_linear(c):
    """Colours are written as you'd pick them in a paint program (sRGB);
    Blender and Godot store them in linear light."""
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, color, rough=0.65, metal=0.0, emit=0.0):
    """A colour material. `color` is (r, g, b) 0..1 as picked in a paint program."""
    if name in _materials:
        return _materials[name]
    color = to_linear(color)
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*color, 1.0)
    _materials[name] = m
    return m


# ---------------------------------------------------------------------------
# Building blocks. Each returns a mesh object placed in the scene.
# ---------------------------------------------------------------------------

def _finish(bm, name, material, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(material)
    return link(bpy.data.objects.new(name, me))


def _aim_matrix(a, b):
    """Matrix that places a unit shape built along Z (from -0.5 to 0.5) between points a and b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    return Matrix.Translation((a + b) * 0.5) @ rot


def sphere(name, center, radius, material, segs=16, rings=10, smooth=True, rot=(0, 0, 0)):
    """Ellipsoid. radius can be a number or (rx, ry, rz)."""
    if isinstance(radius, (int, float)):
        radius = (radius, radius, radius)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    m = Matrix.Translation(center) @ Euler([math.radians(r) for r in rot]).to_matrix().to_4x4() \
        @ Matrix.Diagonal((*radius, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _finish(bm, name, material, smooth)


def tube(name, a, b, r1, r2, material, segs=12, smooth=True, caps=True, squash=(1.0, 1.0)):
    """Tapered cylinder from point a (radius r1) to point b (radius r2)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs,
                          radius1=r1, radius2=r2, depth=1.0)
    length = (Vector(b) - Vector(a)).length
    m = _aim_matrix(a, b) @ Matrix.Diagonal((squash[0], squash[1], length, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _finish(bm, name, material, smooth)


def box(name, center, size, material, bevel=0.02, rot=(0, 0, 0), smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if bevel > 0:
        rel = bevel / max(min(size), 0.001)
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=min(rel, 0.45), segments=2,
                        affect='EDGES', profile=0.5)
    m = Matrix.Translation(center) @ Euler([math.radians(r) for r in rot]).to_matrix().to_4x4() \
        @ Matrix.Diagonal((*size, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _finish(bm, name, material, smooth)


def torus(name, center, major, minor, material, segs=24, rings=8, rot=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new()
    verts = []
    for i in range(segs):
        u = 2 * math.pi * i / segs
        ring = []
        for j in range(rings):
            v = 2 * math.pi * j / rings
            x = (major + minor * math.cos(v)) * math.cos(u)
            y = (major + minor * math.cos(v)) * math.sin(u)
            z = minor * math.sin(v)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(segs):
        for j in range(rings):
            a = verts[i][j]
            b = verts[(i + 1) % segs][j]
            c = verts[(i + 1) % segs][(j + 1) % rings]
            d = verts[i][(j + 1) % rings]
            bm.faces.new((a, b, c, d))
    m = Matrix.Translation(center) @ Euler([math.radians(r) for r in rot]).to_matrix().to_4x4() \
        @ Matrix.Diagonal((*scale, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _finish(bm, name, material, True)


def lathe(name, profile, material, segs=20, center=(0, 0, 0), smooth=True, scale_xy=(1, 1)):
    """Spins a side profile [(radius, z), ...] around the Z axis (skirts, hats, robes)."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(segs):
            u = 2 * math.pi * i / segs
            ring.append(bm.verts.new((center[0] + r * math.cos(u) * scale_xy[0],
                                      center[1] + r * math.sin(u) * scale_xy[1],
                                      center[2] + z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(segs):
            a, b = rings[k][i], rings[k][(i + 1) % segs]
            c, d = rings[k + 1][(i + 1) % segs], rings[k + 1][i]
            bm.faces.new((a, b, c, d))
    # close a top point / bottom point when radius is ~0
    return _finish(bm, name, material, smooth)


def skin_body(name, points, edges, radii, material, subdiv=2, root=0):
    """Smooth organic shape grown around a stick figure (Blender's Skin modifier).
    points: list of (x, y, z); edges: pairs of indices; radii: (rx, ry) per point."""
    me = bpy.data.meshes.new(name + "_skel")
    me.from_pydata(points, edges, [])
    obj = link(bpy.data.objects.new(name, me))
    obj.modifiers.new("skin", 'SKIN')
    sv = me.skin_vertices[0].data
    for i, r in enumerate(radii):
        sv[i].radius = r
    sv[root].use_root = True
    sub = obj.modifiers.new("subd", 'SUBSURF')
    sub.levels = subdiv
    sub.render_levels = subdiv
    return bake_modifiers(obj, material)


def bake_modifiers(obj, material=None):
    """Turns an object with modifiers into a plain mesh object."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    name = obj.name
    bpy.data.objects.remove(obj)
    new = link(bpy.data.objects.new(name, me))
    for p in me.polygons:
        p.use_smooth = True
    if material:
        me.materials.clear()
        me.materials.append(material)
    return new


def join(name, objs):
    """Merge several mesh objects (keeps each part's material)."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def mirror_x(obj, name=None):
    """A copy of obj mirrored to the other side of the body."""
    me = obj.data.copy()
    me.transform(Matrix.Diagonal((-1, 1, 1, 1)))
    me.flip_normals()
    new = link(bpy.data.objects.new(name or obj.name + "_m", me))
    return new


# ---------------------------------------------------------------------------
# Skeleton (shared by every hero)
# ---------------------------------------------------------------------------

def body_points(build=1.0):
    """Key joint positions. `build` widens shoulders/chest for bulkier heroes."""
    s = 0.19 * build
    arm_dir = Vector((math.cos(math.radians(45)), 0, -math.sin(math.radians(45))))  # A-pose
    P = {
        "root": Vector((0, 0, 0)),
        "pelvis": Vector((0, 0, 0.98)),
        "spine": Vector((0, 0, 1.12)),
        "chest": Vector((0, 0, 1.27)),
        "neck": Vector((0, 0, 1.47)),
        "head": Vector((0, 0, 1.57)),
        "head_top": Vector((0, 0, 1.80)),
    }
    for side, sx in (("L", 1), ("R", -1)):
        sh = Vector((sx * s, 0, 1.43))
        d = Vector((sx * arm_dir.x, 0, arm_dir.z))
        P["clav." + side] = Vector((sx * 0.035, 0, 1.42))
        P["shoulder." + side] = sh
        P["elbow." + side] = sh + d * 0.29
        P["wrist." + side] = sh + d * 0.55
        P["hand_tip." + side] = sh + d * 0.72
        P["hip." + side] = Vector((sx * 0.095, 0, 0.94))
        P["knee." + side] = Vector((sx * 0.105, -0.01, 0.52))
        P["ankle." + side] = Vector((sx * 0.11, 0.02, 0.09))
        P["ball." + side] = Vector((sx * 0.115, -0.10, 0.03))
        P["toe." + side] = Vector((sx * 0.115, -0.18, 0.03))
    return P


# (bone, head point, tail point, parent)
BONES = [
    ("Root", "root", "pelvis_low", None),
    ("Hips", "pelvis", "spine", "Root"),
    ("Spine", "spine", "chest", "Hips"),
    ("Chest", "chest", "neck", "Spine"),
    ("Neck", "neck", "head", "Chest"),
    ("Head", "head", "head_top", "Neck"),
]
for _s in ("L", "R"):
    BONES += [
        ("Shoulder." + _s, "clav." + _s, "shoulder." + _s, "Chest"),
        ("UpperArm." + _s, "shoulder." + _s, "elbow." + _s, "Shoulder." + _s),
        ("LowerArm." + _s, "elbow." + _s, "wrist." + _s, "UpperArm." + _s),
        ("Hand." + _s, "wrist." + _s, "hand_tip." + _s, "LowerArm." + _s),
        ("UpperLeg." + _s, "hip." + _s, "knee." + _s, "Hips"),
        ("LowerLeg." + _s, "knee." + _s, "ankle." + _s, "UpperLeg." + _s),
        ("Foot." + _s, "ankle." + _s, "ball." + _s, "LowerLeg." + _s),
        ("Toes." + _s, "ball." + _s, "toe." + _s, "Foot." + _s),
    ]

DEFORM = [b[0] for b in BONES if b[0] != "Root"]


def build_armature(P, name="Armature", extra=()):
    """Builds the skeleton: the body bones, finger bones for both hands (see
    hand_layout), and any `extra` bones (cloth / hair chains), given as
    (name, head, tail, parent) with head/tail as Vectors."""
    P = dict(P)
    P["pelvis_low"] = Vector((0, 0, 0.25))
    extra = list(finger_bones(P)) + list(extra)
    arm_data = bpy.data.armatures.new(name)
    arm = link(bpy.data.objects.new(name, arm_data))
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones
    for (bname, h, t, parent) in BONES:
        b = eb.new(bname)
        b.head = P[h]
        b.tail = P[t]
        b.roll = 0.0
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
        b.use_deform = bname != "Root"
    for (bname, h, t, parent) in extra:
        b = eb.new(bname)
        b.head = h
        b.tail = t
        b.roll = 0.0
        b.parent = eb[parent]
        b.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    segs = {}
    for b in arm_data.bones:
        segs[b.name] = (b.head_local.copy(), b.tail_local.copy())
    arm["segments"] = 0  # marker
    return arm, segs


# ---------------------------------------------------------------------------
# Skinning: decide which bones move each vertex.
# ---------------------------------------------------------------------------

def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (a + ab * t - p).length


def _allowed(bone, co):
    """Keeps left-side vertices off right-side bones (and vice versa), arms off legs, etc."""
    if bone.endswith(".L") and co.x < -0.03:
        return False
    if bone.endswith(".R") and co.x > 0.03:
        return False
    arm_bone = any(bone.startswith(n) for n in ("Shoulder", "UpperArm", "LowerArm", "Hand"))
    leg_bone = any(bone.startswith(n) for n in ("UpperLeg", "LowerLeg", "Foot", "Toes"))
    if arm_bone and co.z < 0.95:
        return False
    if leg_bone and co.z > 1.08:
        return False
    if bone in ("Neck", "Head") and co.z < 1.36:
        return False
    return True


def skin(obj, arm, segs, rigid=None, only=None, sharp=4.0):
    """Binds a mesh to the skeleton.
    rigid: bone name -> the whole piece moves with that one bone (helmets, weapons...).
    only: list of bones the piece may follow (e.g. a cape only follows the spine).
    sharp: higher = each vertex sticks more to its nearest bone."""
    for b in dict.fromkeys(list(DEFORM) + list(only or []) + ([rigid] if rigid else [])):
        obj.vertex_groups.new(name=b)
    groups = {g.name: g for g in obj.vertex_groups}
    mw = obj.matrix_world
    for v in obj.data.vertices:
        if rigid:
            groups[rigid].add([v.index], 1.0, 'REPLACE')
            continue
        co = mw @ v.co
        scores = []
        for b in (only or DEFORM):
            if not _allowed(b, co):
                continue
            d = _seg_dist(co, *segs[b])
            scores.append((1.0 / (d * d + 1e-4) ** (sharp / 2.0), b))
        scores.sort(reverse=True)
        scores = scores[:3]
        total = sum(s for s, _ in scores) or 1.0
        for s, b in scores:
            w = s / total
            if w > 0.04:
                groups[b].add([v.index], w, 'REPLACE')
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    obj.parent = arm
    return obj


# ---------------------------------------------------------------------------
# Animation helpers.
# Poses are written as rotations in the skeleton's REST frame:
#   X axis = pitch (positive leans the spine forward; negative swings
#            legs/arms forward; positive bends knees back),
#   Y axis = roll  (negative raises the LEFT arm outward, positive the right),
#   Z axis = twist / turn.
# ---------------------------------------------------------------------------

def new_action(arm, name):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    return act


class Aim:
    """Pose value meaning "point this bone in this direction" (skeleton space:
    +X = character's left, -Y = forward, +Z = up), optionally twisted (degrees)
    around that direction. Much easier to write than raw rotation angles."""
    def __init__(self, x, y, z, twist=0.0):
        self.dir = Vector((x, y, z)).normalized()
        self.twist = twist


class Point:
    """Pose value for a HAND: turn the wrist so the held weapon points in this
    direction (weapons are built pointing forward, -Y, in the rest pose)."""
    REST_AXIS = Vector((0, -1, 0))

    def __init__(self, x, y, z):
        self.dir = Vector((x, y, z)).normalized()


def key_pose(arm, frame, pose, bones):
    """pose: {bone: (x_deg, y_deg, z_deg) or Aim(...)} plus optional "_hips": (dx, dy, dz).
    A tuple rotates the bone relative to its parent; an Aim points it in an
    absolute direction. bones: every bone used in this action (others rest)."""
    total = {}  # bone -> its full rotation away from rest, in skeleton space
    order = [b.name for b in arm.data.bones]  # created parents-first
    for bname in order:
        parent = arm.data.bones[bname].parent
        parent_total = total[parent.name] if parent else Quaternion()
        rest = arm.data.bones[bname].matrix_local.to_quaternion()
        value = pose.get(bname, (0, 0, 0))
        if isinstance(value, Point):
            now = parent_total @ Point.REST_AXIS
            relative = parent_total.inverted() @ now.rotation_difference(value.dir) @ parent_total
        elif isinstance(value, Aim):
            rest_dir = (arm.data.bones[bname].tail_local - arm.data.bones[bname].head_local).normalized()
            mine = rest_dir.rotation_difference(value.dir)
            if value.twist:
                mine = Quaternion(value.dir, math.radians(value.twist)) @ mine
            relative = parent_total.inverted() @ mine
        else:
            relative = Euler([math.radians(a) for a in value], 'XYZ').to_quaternion()
        total[bname] = parent_total @ relative
        if bname in bones:
            pb = arm.pose.bones[bname]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = rest.inverted() @ relative @ rest
            pb.keyframe_insert("rotation_quaternion", frame=frame)
    pb = arm.pose.bones["Hips"]
    rest = arm.data.bones["Hips"].matrix_local.to_quaternion()
    off = Vector(pose.get("_hips", (0, 0, 0)))
    pb.location = rest.inverted() @ off
    pb.keyframe_insert("location", frame=frame)


def stash(arm, act, cyclic=False):
    """Stores the action in its own NLA track so the exporter writes it out."""
    if cyclic:
        try:
            for fc in _fcurves(act):
                fc.modifiers.new('CYCLES')
        except Exception:
            pass
    track = arm.animation_data.nla_tracks.new()
    track.name = act.name
    track.strips.new(act.name, int(act.frame_range[0]), act)
    track.mute = True
    arm.animation_data.action = None


def _fcurves(act):
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])) > 0:
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


def animate(arm, name, keys, length, cyclic=False):
    """keys: list of (frame, pose). Frames start at 1."""
    act = new_action(arm, name)
    bones = set()
    for _, p in keys:
        bones |= {b for b in p if not b.startswith("_")}
    bones = sorted(bones | {"Hips"})
    for frame, p in keys:
        key_pose(arm, frame, p, bones)
    act.frame_range = (1, length)
    stash(arm, act, cyclic)
    return act


def export_glb(path):
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        export_animation_mode='NLA_TRACKS',
        export_force_sampling=True,
        export_apply=False,
        export_yup=True,
        export_skins=True,
        export_morph=False,
    )


# ---------------------------------------------------------------------------
# Cloth: capes and cloaks
# ---------------------------------------------------------------------------

def cloak(name, material, top=1.44, length=0.9, top_w=0.17, bottom_w=0.27, y0=0.1, curve=0.07,
          folds=5, fold_depth=0.025, ragged=0.0, thickness=0.012, x_shift=0.0, tilt=0.06, seed=1, cols=28, rows=14):
    """A hanging cape behind the body: narrow at the shoulders, wider at the
    hem, curved around the back, with vertical folds that deepen toward the
    bottom. ragged > 0 cuts a torn, uneven hem (for rangers and rogues)."""
    import random
    rnd = random.Random(seed)
    hem = [0.0] * (cols + 1)
    if ragged > 0:
        for i in range(cols + 1):
            hem[i] = ragged * (0.5 + 0.5 * math.sin(i * 1.7)) * rnd.uniform(0.4, 1.0)
    bm = bmesh.new()
    grid = []
    for r in range(rows + 1):
        t = r / rows  # 0 at the shoulders, 1 at the hem
        w = top_w + (bottom_w - top_w) * t
        row = []
        for c in range(cols + 1):
            u = -1 + 2 * c / cols
            z = top - length * t - (hem[c] * t ** 3)
            fold = fold_depth * t * math.sin(u * folds * math.pi)
            x = x_shift + w * u
            y = y0 + curve * (1 - u * u) * (0.4 + 0.6 * t) + fold + tilt * t
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for r in range(rows):
        for c in range(cols):
            bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
    obj = _finish(bm, name, material, True)
    if thickness > 0:
        sol = obj.modifiers.new("thick", 'SOLIDIFY')
        sol.thickness = thickness
        obj = bake_modifiers(obj, material)
    return obj


def hood(name, material, center=(0, 0.012, 1.672), size=(0.135, 0.15, 0.155), peak=0.09, open_w=0.072,
         open_top=1.735, open_bottom=1.56):
    """A loose hood: rounder and bigger than the head, open at the front so
    the face shows, with a soft point at the back. Returns (hood, cowl) -
    the cowl is the part that drapes onto the shoulders."""
    c = Vector(center)
    h = sphere(name, c, size, material, segs=40, rings=30)
    # Pull the back of the hood out into a gentle point.
    for v in h.data.vertices:
        if v.co.y > c.y + 0.02 and v.co.z > c.z - 0.03:
            k = (v.co.y - c.y) / size[1]
            v.co.y += peak * k ** 3
            v.co.z -= peak * 0.6 * k ** 3
    # Open the front: an oval window for the face.
    def in_window(co):
        if co.y > c.y - 0.03:
            return False
        nx = co.x / open_w
        nz = (co.z - (open_top + open_bottom) / 2) / ((open_top - open_bottom) / 2)
        return nx * nx + nz * nz < 1.0
    _delete_verts(h, in_window)
    sol = h.modifiers.new("thick", 'SOLIDIFY')
    sol.thickness = 0.01
    h = bake_modifiers(h, material)
    # A rolled hem around the face opening hides the cut edge.
    zc, hz = (open_top + open_bottom) / 2, (open_top - open_bottom) / 2
    ring = []
    n = 36
    for k in range(n):
        a = 2 * math.pi * k / n
        x = (open_w + 0.004) * math.cos(a)
        z = zc + (hz + 0.004) * math.sin(a)
        inside = 1 - (x / size[0]) ** 2 - ((z - c.z) / size[2]) ** 2
        y = c.y - size[1] * math.sqrt(max(0.0, inside)) + 0.004
        ring.append(Vector((x, y, z)))
    pieces = []
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        ext = (b - a) * 0.2
        pieces.append(tube(name + "Hem", a - ext, b + ext, 0.011, 0.011, material, segs=8))
    hem = join(name + "Hem", pieces)
    h = join(name, [h, hem])
    cowl = lathe(name + "Cowl", [(0.075, 0.07), (0.11, 0.0), (0.19, -0.08), (0.21, -0.1)], material, segs=24,
                 center=(0, 0.01, 1.49))
    return h, cowl


def _delete_verts(obj, test):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if test(v.co)], context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()


# ---------------------------------------------------------------------------
# Sculpting: muscles, grooves and facial structure
# ---------------------------------------------------------------------------

class Bump:
    """A soft bulge (strength > 0) or groove (strength < 0) on a surface.
    center: where it is; radius: its size along X, Y, Z (a number or 3 numbers);
    strength: how far the surface moves out (metres). mirror=True adds the
    same feature on the other side of the body."""
    def __init__(self, center, radius, strength, mirror=True):
        self.center = Vector(center)
        self.radius = Vector(radius if not isinstance(radius, (int, float)) else (radius,) * 3)
        self.strength = strength
        self.mirror = mirror and abs(self.center.x) > 1e-4


def sculpt(obj, bumps):
    """Pushes the surface in or out along its normals using soft bumps."""
    me = obj.data
    me.update()
    normals = [v.normal.copy() for v in me.vertices]
    centers = []
    for b in bumps:
        centers.append((b.center, b))
        if b.mirror:
            centers.append((Vector((-b.center.x, b.center.y, b.center.z)), b))
    for v, n in zip(me.vertices, normals):
        p = v.co
        d = 0.0
        for c, b in centers:
            q = ((p.x - c.x) / b.radius.x) ** 2 + ((p.y - c.y) / b.radius.y) ** 2 + ((p.z - c.z) / b.radius.z) ** 2
            if q < 9.0:
                d += b.strength * math.exp(-q)
        if d:
            v.co = p + n * d
    me.update()
    return obj


def shell(source, name, material, keep, offset=0.02, thickness=0.012, bumps=None, trim=None, trim_radius=0.005,
          smooth_edge=0, soften=0, detail=0):
    """Clothing or armour that hugs the body: a copy of the body's surface,
    pushed out by `offset`, keeping only the vertices where keep(co) is True,
    then given thickness. Because it follows the body, muscles show through.
    smooth_edge: passes that even out the cut edge (no ragged stair-steps).
    trim: a material for a rolled/stitched hem along every open edge.
    Returns the shell, or (shell, trim) when trim is given."""
    me = source.data.copy()
    obj = link(bpy.data.objects.new(name, me))
    me.update()
    for v in me.vertices:
        v.co = v.co + v.normal * offset
    # detail: subdivide the region first so cut edges (openings, necklines) are precise
    _delete_verts(obj, lambda co: not keep(co) and not _near_keep(co, keep))
    for _ in range(detail):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=1.0)
        bm.to_mesh(obj.data)
        bm.free()
    _delete_verts(obj, lambda co: not keep(co))
    if soften:
        # Stiff material (thick leather): smooth over the body's muscle detail
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        inner = [v for v in bm.verts if not v.is_boundary]
        for _ in range(soften):
            bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5,
                                  use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.to_mesh(obj.data)
        bm.free()
    if smooth_edge:
        _smooth_boundary(obj, smooth_edge)
    if bumps:
        sculpt(obj, bumps)
    hem = None
    if trim is not None:
        hem = _edge_trim(obj, name + "Trim", trim, trim_radius)
    me.materials.clear()
    me.materials.append(material)
    obj.data.update()
    if thickness > 0:
        sol = obj.modifiers.new("thick", 'SOLIDIFY')
        sol.thickness = thickness
        sol.offset = 1.0
        obj = bake_modifiers(obj, material)
    return (obj, hem) if trim is not None else obj


def _near_keep(co, keep, r=0.03):
    """True if any point within r of co is kept (so a margin survives the first cut)."""
    for d in ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r)):
        if keep(co + Vector(d)):
            return True
    return False


def _boundary_loops(bm):
    """Open edges of a mesh, as lists of connected vertices."""
    edges = [e for e in bm.edges if e.is_boundary]
    nbr = {}
    for e in edges:
        a, b = e.verts
        nbr.setdefault(a, []).append(b)
        nbr.setdefault(b, []).append(a)
    return nbr


def _smooth_boundary(obj, passes):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    nbr = _boundary_loops(bm)
    for _ in range(passes):
        new = {v: (v.co + sum((n.co for n in ns), Vector()) / len(ns)) * 0.5 for v, ns in nbr.items() if len(ns) == 2}
        for v, co in new.items():
            v.co = co
    bm.to_mesh(obj.data)
    bm.free()


def _edge_trim(obj, name, material, radius):
    """A rolled hem: a small tube along every open edge of the mesh."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    pieces = []
    for e in bm.edges:
        if e.is_boundary:
            a, b = e.verts[0].co.copy(), e.verts[1].co.copy()
            ext = (b - a) * 0.25
            pieces.append(tube(name, a - ext, b + ext, radius, radius, material, segs=6))
    bm.free()
    return join(name, pieces) if pieces else None


def sleeve(source, name, material, a, b, c, radius=0.09, offset=0.012, folds=1.0, seed=2, bunch_at=0.85):
    """A loose shirt sleeve over an arm (shoulder a, elbow b, wrist c): a
    shell of the arm pushed out, with cloth folds - wrinkles along the arm,
    creases at the elbow, and fabric bunching near the end (above a cuff or
    bracer, at `bunch_at` along the forearm)."""
    import random
    rnd = random.Random(seed)
    a, b, c = Vector(a), Vector(b), Vector(c)

    def on_arm(co):
        if _seg_dist(co, a, b) < radius:
            return (co - a).dot(b - a) > -0.02
        if _seg_dist(co, b, c) < radius * 0.9:
            t = (co - b).dot(c - b) / (c - b).length_squared
            return t < bunch_at + 0.04
        return False
    bumps = []
    for (p0, p1, n_rings, strength) in ((a, b, 4, 0.004), (b, c, 4, 0.0035)):
        axis = (p1 - p0).normalized()
        perp1 = axis.cross(Vector((0, 1, 0))).normalized()
        perp2 = axis.cross(perp1).normalized()
        for k in range(n_rings):
            t = (k + 0.5 + rnd.uniform(-0.2, 0.2)) / n_rings
            centre = p0.lerp(p1, t)
            for j in range(5):
                ang = j * 2 * math.pi / 5 + rnd.uniform(0, 1)
                d = perp1 * math.cos(ang) + perp2 * math.sin(ang)
                bumps.append(Bump(centre + d * 0.055, (0.022, 0.022, 0.022),
                                  strength * folds * (1 if (j + k) % 2 else -0.7), mirror=False))
    # Elbow creases and bunching above the cuff
    for j in range(6):
        ang = j * math.pi / 3
        axis = (c - b).normalized()
        perp1 = axis.cross(Vector((0, 1, 0))).normalized()
        perp2 = axis.cross(perp1).normalized()
        d = perp1 * math.cos(ang) + perp2 * math.sin(ang)
        bumps.append(Bump(b + d * 0.045, (0.016, 0.016, 0.016), -0.004 * folds, mirror=False))
        bumps.append(Bump(b.lerp(c, bunch_at - 0.06) + d * 0.05, (0.018, 0.018, 0.014), 0.006 * folds, mirror=False))
    return shell(source, name, material, on_arm, offset=offset, thickness=0.004, bumps=bumps, smooth_edge=4)


def pauldron(name, shoulder, side, material, trim=None, plates=3, size=1.0):
    """Layered shoulder armour: a top dome plus overlapping curved plates
    below it, like real plate armour (instead of one round ball).
    Returns the pieces (all should follow the upper arm)."""
    sx = 1 if side == "L" else -1
    parts = []
    for k in range(plates):
        r = (0.105 + 0.012 * k) * size
        drop = 0.035 * k * size
        prof = [(0.0, 0.04), (r * 0.55, 0.033), (r * 0.9, 0.012), (r, -0.012), (r * 1.02, -0.03)]
        if k > 0:
            prof = [(r * 0.62, 0.03), (r * 0.9, 0.012), (r, -0.012), (r * 1.02, -0.032)]
        p = lathe(name + str(k), prof, material, segs=24,
                  center=(shoulder.x + sx * (0.02 + 0.012 * k) * size, shoulder.y, shoulder.z + 0.035 * size - drop))
        # Keep only the outer half (away from the neck), tilted down the arm.
        _delete_verts(p, lambda co, sh=shoulder: (co.x - sh.x) * sx < -0.035 * size)
        sol = p.modifiers.new("thick", 'SOLIDIFY')
        sol.thickness = 0.008
        p = bake_modifiers(p, material)
        p.data.transform(Matrix.Translation(shoulder) @ Matrix.Rotation(math.radians(-sx * 22), 4, 'Y')
                         @ Matrix.Translation(-shoulder))
        parts.append(p)
        if trim is not None:
            t = torus(name + "Trim" + str(k), (0, 0, 0), r * 1.02, 0.006, trim, segs=32, rings=6)
            _delete_verts(t, lambda co: co.x * sx < -0.035 * size)
            t.data.transform(Matrix.Translation(shoulder) @ Matrix.Rotation(math.radians(-sx * 22), 4, 'Y')
                             @ Matrix.Translation(Vector((sx * (0.02 + 0.012 * k) * size, 0, 0.035 * size - drop - 0.03))))
            parts.append(t)
    return parts


# ---------------------------------------------------------------------------
# Chains and surface details
# ---------------------------------------------------------------------------

def chain(name, points, material, link=0.034, wire=0.0065):
    """Interlocking chain links following a path of points. Each link is an
    oval ring turned 90 degrees from the one before, like a real chain."""
    pts = [Vector(p) for p in points]
    # Walk along the path, dropping a link every `step` metres.
    step = link * 1.35
    centers, dirs = [], []
    carry = 0.0
    for a, b in zip(pts, pts[1:]):
        seg = b - a
        length = seg.length
        if length < 1e-6:
            continue
        d = seg / length
        t = carry
        while t < length:
            centers.append(a + d * t)
            dirs.append(d)
            t += step
        carry = t - length
    pieces = []
    for k, (c, d) in enumerate(zip(centers, dirs)):
        up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        side = d.cross(up).normalized()
        axis = side if k % 2 == 0 else d.cross(side).normalized()
        x = axis.cross(d).normalized()
        rot = Matrix((x, d, axis)).transposed().to_4x4()
        ring = torus(name, (0, 0, 0), link * 0.42, wire, material, segs=14, rings=6, scale=(1.0, 1.6, 1.0))
        ring.data.transform(Matrix.Translation(c) @ rot)
        pieces.append(ring)
    return join(name, pieces)


def spiral(a, b, radius, turns, steps=40, phase=0.0):
    """Points spiralling around the line from a to b (chains wrapped round an arm)."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    u = d.cross(up).normalized()
    v = d.cross(u).normalized()
    out = []
    for i in range(steps + 1):
        t = i / steps
        ang = phase + turns * 2 * math.pi * t
        out.append(a.lerp(b, t) + (u * math.cos(ang) + v * math.sin(ang)) * radius)
    return out


def surface_point(obj, x, z, from_y=-1.0, lift=0.002):
    """Where a straight line at (x, z), shot from the front (or back with
    from_y=+1), first hits obj. Used to lay details like cracks or emblems
    exactly on a curved surface. Returns None if it misses."""
    origin = Vector((x, from_y, z))
    direction = Vector((0, -math.copysign(1, from_y), 0))
    hit, loc, normal, _ = obj.ray_cast(origin, direction)
    if not hit:
        return None
    return loc + normal * lift


def blade(name, base, length, width, thickness, material, tip=0.18, taper=0.82, segs=12):
    """A straight sword blade pointing along -Y from `base`: diamond
    cross-section (raised centre ridge, sharp edges), straight edges that
    narrow slightly toward the end, then a clean point. tip: length of the
    point as a fraction of the blade."""
    base = Vector(base)
    bm = bmesh.new()
    rings = []
    body_end = 1.0 - tip
    for i in range(segs + 1):
        t = i / segs
        if t <= body_end:
            w = width * (1.0 - (1.0 - taper) * t / body_end)
        else:
            k = (t - body_end) / tip            # 0..1 along the point
            w = width * taper * (1.0 - k ** 0.9)
        w = max(w, 0.0005)
        th = thickness * (w / width) ** 0.5
        y = base.y - length * t
        # left edge, top ridge, right edge, bottom ridge
        ring = [bm.verts.new((base.x - w / 2, y, base.z)), bm.verts.new((base.x, y, base.z + th / 2)),
                bm.verts.new((base.x + w / 2, y, base.z)), bm.verts.new((base.x, y, base.z - th / 2))]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(4):
            bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
    bm.faces.new(list(reversed(rings[0])))
    tipv = bm.verts.new((base.x, base.y - length * 1.0 - 0.002, base.z))
    for j in range(4):
        bm.faces.new((rings[-1][j], rings[-1][(j + 1) % 4], tipv))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(bm, name, material, smooth=False)



# ---------------------------------------------------------------------------
# Hands with real fingers
# ---------------------------------------------------------------------------
# Each hand has a thumb and four fingers, 3 bones each. A hand listed in
# P["grips"] is closed around a weapon handle; the other hand is relaxed.
# The handle runs along the Y axis (weapons are built along -Y); the index
# finger is on the blade side (-Y), the pinky on the pommel side (+Y).

FINGERS = (("Index", -0.027, 0.95), ("Middle", -0.009, 1.05), ("Ring", 0.009, 1.0), ("Pinky", 0.026, 0.8))
FINGER_LEN = (0.036, 0.026, 0.021)
GRIP_CURL = (70, 60, 50)     # degrees at each joint: wraps a 0.017m-radius handle snugly
RELAXED_CURL = (18, 24, 16)
GRIP_RADIUS = 0.017


def hand_frame(P, side):
    """(wrist, along-hand dir u, knuckle-line dir v, palm-facing dir p)."""
    w, t = P["wrist." + side], P["hand_tip." + side]
    u = (t - w).normalized()
    v = Vector((0, 1, 0))
    p = u.cross(v).normalized() * (1 if side == "R" else -1)
    return w, u, v, p


def grip_center(P, side):
    """Where a held weapon's handle passes through the closed hand."""
    w, u, v, p = hand_frame(P, side)
    return w + u * 0.072 + p * 0.033


def hand_layout(P, side):
    """Joint positions of every finger: {finger: [knuckle, j1, j2, tip]}."""
    w, u, v, p = hand_frame(P, side)
    closed = side in P.get("grips", ())
    curl = GRIP_CURL if closed else RELAXED_CURL
    out = {}
    for name, off, scale in FINGERS:
        pts = [w + u * 0.088 + v * off + p * 0.004]
        th = 0.0
        for L, a in zip(FINGER_LEN, curl):
            th += math.radians(a)
            pts.append(pts[-1] + (u * math.cos(th) + p * math.sin(th)) * L * scale)
        out[name] = pts
    # Thumb: from the base of the palm on the index side. Closed, it wraps
    # over the handle and rests across the index finger.
    t0 = w + u * 0.028 - v * 0.03 + p * 0.016
    if closed:
        out["Thumb"] = [t0, t0 + u * 0.022 + p * 0.03 - v * 0.004, t0 + u * 0.048 + p * 0.05 - v * 0.004,
                        t0 + u * 0.07 + p * 0.05 + v * 0.0]
    else:
        out["Thumb"] = [t0, t0 + u * 0.03 + p * 0.012 - v * 0.012, t0 + u * 0.055 + p * 0.02 - v * 0.016,
                        t0 + u * 0.074 + p * 0.026 - v * 0.016]
    return out


def finger_bones(P):
    out = []
    for side in ("L", "R"):
        for name, pts in hand_layout(P, side).items():
            parent = "Hand." + side
            for k in range(3):
                bname = "%s%d.%s" % (name, k + 1, side)
                out.append((bname, pts[k], pts[k + 1], parent))
                parent = bname
    return out


def oriented_box(name, center, axes, size, material, bevel=0.006):
    """A box whose sides follow the given axes (3 vectors)."""
    b = box(name, (0, 0, 0), size, material, bevel=bevel)
    m = Matrix((axes[0], axes[1], axes[2])).transposed().to_4x4()
    b.data.transform(Matrix.Translation(center) @ m)
    return b


def make_hand_meshes(P, material, glove=None):
    """Palm, knuckles, finger segments and thumb for both hands.
    glove: a material for fingerless gloves (palm, knuckles and the first
    finger joint are leather; the rest of the fingers are bare).
    Returns [(piece, bone)] - each piece moves rigidly with its bone."""
    out = []
    g = glove or material
    for side in ("L", "R"):
        w, u, v, p = hand_frame(P, side)
        palm_c = w + u * 0.048
        out.append((oriented_box("Palm." + side, palm_c, (u, v, p), (0.088, 0.081, 0.033) if glove else (0.085, 0.078, 0.03),
                                 g, bevel=0.01), "Hand." + side))
        if glove:
            out.append((tube("GloveCuff." + side, w - u * 0.012, w + u * 0.012, 0.038, 0.037, g, segs=12, squash=(1.0, 0.7)), "Hand." + side))
        for name, pts in hand_layout(P, side).items():
            r = 0.0105 if name == "Thumb" else 0.0088
            for k in range(3):
                m = g if (glove and k == 0) else material
                grow = 1.12 if (glove and k == 0) else 1.0
                piece = tube("%s%d.%s" % (name, k + 1, side), pts[k], pts[k + 1], r * (1 - 0.08 * k) * grow, r * (0.92 - 0.08 * k) * grow, m, segs=8)
                out.append((piece, "%s%d.%s" % (name, k + 1, side)))
                out.append((sphere("Joint", pts[k + 1], r * (0.9 - 0.08 * k) * grow, m, segs=8, rings=5), "%s%d.%s" % (name, k + 1, side)))
            out.append((sphere("Knuckle", pts[0], r * 1.05 * (1.1 if glove else 1.0), g, segs=8, rings=5), "Hand." + side))
    return out


# ---------------------------------------------------------------------------
# Cloth & hair bone chains (driven by spring physics in Godot)
# Bones are named Cloth_<Chain>_<index>; index 0 is the root (pinned end).
# ---------------------------------------------------------------------------

def chain_bones(chain, points, parent):
    """Bones along a path of points: [(name, head, tail, parent), ...]."""
    out = []
    prev = parent
    for k in range(len(points) - 1):
        bname = "Cloth_%s_%d" % (chain, k)
        out.append((bname, Vector(points[k]), Vector(points[k + 1]), prev))
        prev = bname
    return out


def cloak_xyz(u, t, top=1.44, length=0.9, top_w=0.17, bottom_w=0.27, y0=0.1, curve=0.07, tilt=0.06, x_shift=0.0, **_):
    """A point on a cloak() surface (without folds): u = -1..1 across, t = 0..1 down."""
    w = top_w + (bottom_w - top_w) * t
    return Vector((x_shift + w * u, y0 + curve * (1 - u * u) * (0.4 + 0.6 * t) + tilt * t, top - length * t))


def cloak_chains(chain, params, columns=4, links=4, parent="Chest", front=False):
    """Bone chains running down a cloak/panel built with cloak(**params).
    front=True for panels that were flipped to the front with -Y."""
    bones = []
    for c in range(columns):
        u = -1 + (2 * c + 1) / columns
        pts = []
        for k in range(links + 1):
            q = cloak_xyz(u, k / links, **params)
            if front:
                q.y = -q.y
            pts.append(q)
        bones += chain_bones("%s%d" % (chain, c), pts, parent)
    return bones


def bone_names(bones):
    return [b[0] for b in bones]


# ---------------------------------------------------------------------------
# Real-looking hair: many thin tapered strands ("hair cards")
# ---------------------------------------------------------------------------

def _ellipsoid_q(p, c, r):
    d = p - c
    return (d.x / r[0]) ** 2 + (d.y / r[1]) ** 2 + (d.z / r[2]) ** 2


def _push_out(p, obstacles):
    """Moves a point that is inside any (centre, radii) ellipsoid onto its surface."""
    for (c, r) in obstacles:
        q = _ellipsoid_q(p, c, r)
        if q < 1.0:
            p = c + (p - c) / math.sqrt(max(q, 1e-6))
    return p


def hair_strands(name, materials, head_c, head_r, obstacles, *, clumps=90, per_clump=5, length=(0.26, 0.34),
                 flow=(0.0, 1.0, -0.35), hairline=None, seed=7, width=(0.013, 0.003), segments=11, wave=0.004,
                 gravity=0.55, keep_clear=None, shell=(1.05, 1.16), hug=False):
    """Grows hair over a scalp ellipsoid (head_c, head_r).
    materials: a few hair colours, mixed randomly between strands.
    obstacles: [(centre, radii)] ellipsoids the hair must stay outside of
               (the head itself is added automatically).
    flow: the direction hair is combed (here: back and a little down).
    hairline(point) -> True where hair may grow.
    keep_clear(point) -> True where hair must never be (e.g. over the face);
               any strand passing there is left out.
    Returns one mesh object per material (join them or skin them)."""
    import random
    rnd = random.Random(seed)
    c = Vector(head_c)
    scalp_r = Vector(head_r)
    obs = [(c, scalp_r * 1.06)] + [(Vector(o[0]), Vector(o[1])) for o in obstacles]
    flow = Vector(flow).normalized()
    meshes = {m.name: bmesh.new() for m in materials}

    def scalp_point():
        while True:
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            p = c + Vector((d.x * scalp_r.x, d.y * scalp_r.y, d.z * scalp_r.z)) * 1.04
            if hairline is None or hairline(p):
                return p

    def grow(start, total, shell):
        """Path of one strand. While it is on the head it is combed along
        `flow` and HUGS the head (at height `shell`, so hair has volume);
        once it passes below the head it falls with gravity, staying off
        the body (obstacles)."""
        pts = [start]
        p = start
        step = total / segments
        down = Vector((0, 0, -1))
        for i in range(segments):
            n = (p - c).normalized()
            on_head = hug or (p - c).z > -0.03
            if on_head:
                d = (flow - n * flow.dot(n))
                d = (d + down * 0.25).normalized()
                q = p + d * step
                # project back onto the hair shell around the head
                qq = _ellipsoid_q(q, c, scalp_r * shell)
                q = c + (q - c) / math.sqrt(max(qq, 1e-6))
            else:
                d = (pts[-1] - pts[-2]).normalized() if len(pts) > 1 else down
                d = (d * 0.35 + down * gravity * 1.5).normalized()
                q = _push_out(p + d * step, obs)
            pts.append(q)
            p = q
        return pts

    for _ in range(clumps):
        root = scalp_point()
        n0 = (root - c).normalized()
        frontness = max(0.0, -(root - c).normalized().y)
        total = rnd.uniform(*length) + 0.1 * frontness
        shell_k = rnd.uniform(*shell)
        root = c + (root - c) / math.sqrt(_ellipsoid_q(root, c, scalp_r * 1.04))
        guide = grow(root, total, shell_k)
        # The strands of a lock start spread out and gather toward the tip.
        side = n0.cross(Vector((0, 0, 1)))
        if side.length < 1e-3:
            side = Vector((1, 0, 0))
        side.normalize()
        up = n0.cross(side).normalized()
        for s in range(per_clump):
            off = (side * rnd.uniform(-1, 1) + up * rnd.uniform(-1, 1)) * 0.012
            phase = rnd.uniform(0, 6.28)
            freq = rnd.uniform(1.5, 3.0)
            ln = rnd.uniform(0.85, 1.05)
            mat_name = rnd.choice(materials).name
            bm = meshes[mat_name]
            path = []
            for k, g in enumerate(guide):
                t = k / segments
                q = g + off * (1.0 - 0.75 * t)
                q += side * math.sin(phase + t * freq * 6.28) * wave * t
                path.append(q)
            # shorten some strands for a natural, uneven end
            cut = max(3, int(len(path) * ln))
            path = path[:cut]
            if keep_clear and any(keep_clear(q) for q in path):
                continue
            _ribbon(bm, path, c, width)
    out = []
    for m in materials:
        bm = meshes[m.name]
        if len(bm.verts) == 0:
            bm.free()
            continue
        obj = _finish(bm, name + "_" + m.name, m, smooth=True)
        out.append(obj)
    return out


def _push_strand_out(path, obs):
    return [_push_out(p, obs) for p in path]


def _ribbon(bm, path, head_c, width):
    """A flat strand along `path`, lying along the head's surface, tapering
    from width[0] at the root to width[1] at the tip."""
    n = len(path)
    prev = None
    for k, p in enumerate(path):
        d = (path[min(k + 1, n - 1)] - path[max(k - 1, 0)]).normalized()
        out = (p - head_c).normalized()
        side = d.cross(out)
        if side.length < 1e-4:
            side = d.cross(Vector((0, 0, 1)))
        side.normalize()
        t = k / max(1, n - 1)
        w = (width[0] + (width[1] - width[0]) * t) * 0.5
        a = bm.verts.new(p + side * w)
        b = bm.verts.new(p - side * w)
        if prev:
            bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)


def pin_above(obj, bone, z_full, z_free):
    """Hair/cloth near its roots stays fixed to `bone`; the physics bones only
    take over gradually below. Above z_full: 100% `bone`. Below z_free: the
    original (physics) weights. In between: a smooth blend."""
    pin = obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
    mw = obj.matrix_world
    for v in obj.data.vertices:
        z = (mw @ v.co).z
        if z <= z_free:
            continue
        k = min(1.0, (z - z_free) / max(z_full - z_free, 1e-6))
        k = k * k * (3 - 2 * k)  # smoothstep
        for g in v.groups:
            if g.group != pin.index:
                g.weight *= (1.0 - k)
        cur = 0.0
        for g in v.groups:
            if g.group == pin.index:
                cur = g.weight
        pin.add([v.index], cur * (1.0 - k) + k, 'REPLACE')


# ---------------------------------------------------------------------------
# Facial hair grown on the actual skin surface
# ---------------------------------------------------------------------------

def surface_hair(name, materials, surface, count, area, length, direction, *, seed=3, width=(0.0016, 0.0003),
                 lift=(0.0006, 0.0028), segments=6, curl=0.002, keep_clear=None):
    """Grows short hairs from the skin of `surface` (a mesh object) - for
    beards, moustaches and stubble.
      area(p) -> 0..1: how dense the hair is at skin point p (0 = none)
      length(p) -> metres: hair length at p
      direction(p) -> Vector: which way it is combed at p (it is laid flat
                    along the skin, so only the along-skin part matters)
    Each hair follows the curve of the skin, sitting `lift` above it (root ->
    tip), with a slight random curl. Returns one mesh per material."""
    import random
    from mathutils.bvhtree import BVHTree
    rnd = random.Random(seed)
    bm_src = bmesh.new()
    bm_src.from_mesh(surface.data)
    bm_src.transform(surface.matrix_world)
    bmesh.ops.triangulate(bm_src, faces=bm_src.faces)
    bm_src.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm_src)
    # Pick candidate faces (weighted by area) inside the beard region.
    faces, weights = [], []
    for f in bm_src.faces:
        a = area(f.calc_center_median())
        if a > 0:
            faces.append([v.co.copy() for v in f.verts])
            weights.append(f.calc_area() * a)
    bm_src.free()
    if not faces:
        return []
    out = {m.name: bmesh.new() for m in materials}
    for _ in range(count):
        tri = rnd.choices(faces, weights)[0]
        r1, r2 = rnd.random(), rnd.random()
        if r1 + r2 > 1:
            r1, r2 = 1 - r1, 1 - r2
        p = tri[0] + (tri[1] - tri[0]) * r1 + (tri[2] - tri[0]) * r2
        dens = area(p)
        if rnd.random() > dens:  # sparser toward the edges
            continue
        total = length(p) * rnd.uniform(0.75, 1.15) * (0.45 + 0.55 * dens)
        w_scale = 0.55 + 0.45 * dens  # finer hairs at the thin edges
        step = total / segments
        bend = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * curl
        path = []
        q = p
        free = False
        for k in range(segments + 1):
            t = k / segments
            loc, n, _, dist = tree.find_nearest(q)
            if loc is None:
                break
            if not free and dist < 0.006:
                q = loc + n * (lift[0] + (lift[1] - lift[0]) * t)
            else:
                free = True  # past the edge of the skin (e.g. under the chin): just hang
            path.append(q)
            d = Vector(direction(q))
            if not free:
                d = d - n * d.dot(n)  # lay it along the skin
            if d.length < 1e-6:
                break
            d = d.normalized() + bend * t * 70
            q = q + d.normalized() * step
        if len(path) < 3:
            continue
        if keep_clear and any(keep_clear(x) for x in path):
            continue
        bm = out[rnd.choice(materials).name]
        _hair_ribbon(bm, path, tree, (width[0] * w_scale, width[1] * w_scale))
    objs = []
    for m in materials:
        bm = out[m.name]
        if len(bm.verts):
            objs.append(_finish(bm, name + "_" + m.name, m, smooth=True))
        else:
            bm.free()
    return objs


def _hair_ribbon(bm, path, tree, width):
    """A tapered flat strand lying flat against the skin."""
    n = len(path)
    prev = None
    for k, p in enumerate(path):
        d = (path[min(k + 1, n - 1)] - path[max(k - 1, 0)]).normalized()
        _, nrm, _, _ = tree.find_nearest(p)
        side = d.cross(nrm) if nrm is not None else d.cross(Vector((0, 0, 1)))
        if side.length < 1e-6:
            side = d.cross(Vector((1, 0, 0)))
        side.normalize()
        t = k / max(1, n - 1)
        w = (width[0] + (width[1] - width[0]) * t) * 0.5
        a = bm.verts.new(p + side * w)
        b = bm.verts.new(p - side * w)
        if prev:
            bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)


def strap(name, points, width, thickness, material, facing=(0, -1, 0)):
    """A flat leather strap following a path of points: one smooth band,
    `width` wide, lying flat with its face pointing roughly `facing`."""
    pts = [Vector(p) for p in points]
    face = Vector(facing).normalized()
    bm = bmesh.new()
    prev = None
    n = len(pts)
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        side = d.cross(face).normalized() * (width / 2)
        a, b = bm.verts.new(p + side), bm.verts.new(p - side)
        if prev:
            bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    obj = _finish(bm, name, material, smooth=True)
    sol = obj.modifiers.new("thick", 'SOLIDIFY')
    sol.thickness = thickness
    return bake_modifiers(obj, material)



def flat_shade(objs):
    """Low-poly look: every face shows as a flat facet."""
    for o in objs:
        if o.type == 'MESH':
            for poly in o.data.polygons:
                poly.use_smooth = False
