extends SceneTree
## Close-up renders of a hero's hand from 3 angles during several animations,
## to check that weapons sit properly in the grip. Saves one PNG per shot:
##   <out>_<anim>_<angle>.png
##   xvfb-run godot --path . --script res://tools/hand_check.gd -- --hero=chainwarden --bone=Hand.R --anims=Idle,Run,Attack --out=/path/prefix

func _initialize() -> void:
	var hero := "chainwarden"
	var bone := "Hand.R"
	var anims := "Idle,Run,Attack"
	var out := "/tmp/hand"
	var at := 0.5
	var dist := 0.42
	var lift := 0.0
	var views := [Vector3(0.3, 0.2, 1), Vector3(1, 0.3, 0), Vector3(-0.2, 0.25, -1)]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hero="): hero = a.get_slice("=", 1)
		elif a.begins_with("--bone="): bone = a.get_slice("=", 1)
		elif a.begins_with("--anims="): anims = a.get_slice("=", 1)
		elif a.begins_with("--out="): out = a.get_slice("=", 1)
		elif a.begins_with("--at="): at = float(a.get_slice("=", 1))
		elif a.begins_with("--dist="): dist = float(a.get_slice("=", 1))
		elif a.begins_with("--lift="): lift = float(a.get_slice("=", 1))
		elif a == "--face": views = [Vector3(0, 0.05, 1), Vector3(0.6, 0.1, 0.8), Vector3(1, 0.05, 0.05)]
	var root := Node3D.new()
	get_root().add_child(root)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.17, 0.17, 0.19)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.7, 0.7, 0.75)
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 30, 0)
	sun.light_energy = 1.4
	root.add_child(sun)
	var h: Node3D = (load("res://assets/heroes/%s.glb" % hero) as PackedScene).instantiate()
	root.add_child(h)
	var skel: Skeleton3D = h.find_children("*", "Skeleton3D", true, false)[0]
	var ap: AnimationPlayer = h.find_child("AnimationPlayer", true, false)
	var cam := Camera3D.new()
	cam.fov = 35
	root.add_child(cam)
	await process_frame
	for anim in anims.split(","):
		ap.play(anim)
		ap.seek(ap.get_animation(anim).length * at, true)
		ap.pause()
		await process_frame
		var hand: Vector3 = (skel.global_transform * skel.get_bone_global_pose(skel.find_bone(bone))).origin + Vector3(0, lift, 0)
		var i := 0
		for dir in views:
			var eye: Vector3 = hand + dir.normalized() * dist
			var up := Vector3.UP if absf(dir.normalized().y) < 0.95 else Vector3.FORWARD
			cam.transform = Transform3D(Basis.looking_at(hand - eye, up), eye)
			for f in 3:
				await process_frame
			get_root().get_texture().get_image().save_png("%s_%s_%d.png" % [out, anim, i])
			i += 1
	print("saved ", out)
	quit()
