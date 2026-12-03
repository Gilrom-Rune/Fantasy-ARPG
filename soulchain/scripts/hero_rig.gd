class_name HeroRig
extends RefCounted
## Gives a hero life-like secondary motion. Every bone chain named
## Cloth_<Chain>_<0..n> (cloak, coat panels, hair, hanging chains) gets
## spring physics: it lags behind, swings and settles as the hero moves.
## Collision capsules on the body and legs stop cloth passing through him.
##
## Usage:  HeroRig.setup(hero_node)

## Feel of each kind of chain (matched by the start of the chain name).
##   stiffness: how strongly it springs back to its shape
##   drag:      how quickly swinging dies down (air resistance)
##   gravity:   how much it hangs/sags
##   radius:    how far it stays from the body (collision thickness)
const STYLES := {
	"Cloak": {"stiffness": 1.1, "drag": 0.55, "gravity": 2.2, "radius": 0.045},
	"Coat": {"stiffness": 2.0, "drag": 0.6, "gravity": 2.0, "radius": 0.035},
	"Hair": {"stiffness": 1.3, "drag": 0.45, "gravity": 0.3, "radius": 0.018},
	"SoulChain": {"stiffness": 0.35, "drag": 0.25, "gravity": 1.0, "radius": 0.01},
}
const DEFAULT_STYLE := {"stiffness": 0.8, "drag": 0.4, "gravity": 0.5, "radius": 0.03}

## Body collision shapes: bone, radius, and the child bone it reaches to.
const COLLIDERS := [
	["Hips", 0.15, "Spine"], ["Spine", 0.14, "Chest"], ["Chest", 0.165, "Neck"],
	["UpperLeg.L", 0.085, "LowerLeg.L"], ["LowerLeg.L", 0.065, "Foot.L"],
	["UpperLeg.R", 0.085, "LowerLeg.R"], ["LowerLeg.R", 0.065, "Foot.R"],
	["UpperArm.L", 0.06, "LowerArm.L"], ["UpperArm.R", 0.06, "LowerArm.R"],
]


static func setup(hero: Node3D) -> SpringBoneSimulator3D:
	var found := hero.find_children("*", "Skeleton3D", true, false)
	if found.is_empty():
		return null
	var skel: Skeleton3D = found[0]
	# Find chains: root bones are Cloth_<Chain>_0; the end is the last index.
	var chains := {}
	for i in skel.get_bone_count():
		var n := skel.get_bone_name(i)
		if not n.begins_with("Cloth_"):
			continue
		var chain := n.substr(6, n.rfind("_") - 6)
		var idx := int(n.substr(n.rfind("_") + 1))
		if not chains.has(chain) or idx > int(chains[chain]):
			chains[chain] = idx
	if chains.is_empty():
		return null

	var sim := SpringBoneSimulator3D.new()
	sim.name = "SpringBones"
	skel.add_child(sim)
	sim.setting_count = chains.size()
	var k := 0
	for chain in chains:
		var style: Dictionary = DEFAULT_STYLE
		for prefix in STYLES:
			if String(chain).begins_with(prefix):
				style = STYLES[prefix]
		sim.set_root_bone_name(k, "Cloth_%s_0" % chain)
		sim.set_end_bone_name(k, "Cloth_%s_%d" % [chain, chains[chain]])
		sim.set_extend_end_bone(k, true)  # let the last bone swing too
		sim.set_end_bone_length(k, 0.08)
		sim.set_stiffness(k, style["stiffness"])
		sim.set_drag(k, style["drag"])
		sim.set_gravity(k, style["gravity"])
		sim.set_gravity_direction(k, Vector3.DOWN)
		sim.set_radius(k, style["radius"])
		sim.set_enable_all_child_collisions(k, true)
		k += 1

	for c in COLLIDERS:
		var b := skel.find_bone(c[0])
		var child := skel.find_bone(c[2])
		if b < 0 or child < 0:
			continue
		var length: float = skel.get_bone_rest(child).origin.length()
		var cap := SpringBoneCollisionCapsule3D.new()
		cap.name = "Collide_" + String(c[0])
		cap.bone_name = c[0]
		cap.radius = c[1]
		cap.height = length + c[1] * 2.0
		cap.position_offset = Vector3(0, length * 0.5, 0)  # bones point along +Y
		sim.add_child(cap)
	var head := skel.find_bone("Head")
	if head >= 0:
		var ball := SpringBoneCollisionSphere3D.new()
		ball.name = "Collide_Head"
		ball.bone_name = "Head"
		ball.radius = 0.11
		ball.position_offset = Vector3(0, 0.09, 0)
		sim.add_child(ball)
	return sim
