extends SceneTree
## Makes a hero run around a circle, then stop and attack, and saves frames
## over time - to check that cloak, coat, hair and chains flow naturally.
##   xvfb-run godot --fixed-fps 30 --path . --script res://tools/motion_test.gd -- --hero=chainwarden --out=/path/prefix
## Saves <prefix>_00.png ... (one every `step` frames).

func _initialize() -> void:
	var hero := "chainwarden"
	var out := "/tmp/motion"
	var physics := true
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hero="): hero = a.get_slice("=", 1)
		elif a.begins_with("--out="): out = a.get_slice("=", 1)
		elif a == "--no-physics": physics = false
	var root := Node3D.new()
	get_root().add_child(root)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.16, 0.16, 0.18)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.65, 0.65, 0.7)
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 30, 0)
	sun.light_energy = 1.4
	root.add_child(sun)
	var floor_mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(20, 20)
	floor_mi.mesh = pm
	root.add_child(floor_mi)

	var h: Node3D = (load("res://assets/heroes/%s.glb" % hero) as PackedScene).instantiate()
	root.add_child(h)
	if physics:
		HeroRig.setup(h)
	var ap: AnimationPlayer = h.find_child("AnimationPlayer", true, false)
	ap.get_animation("Run").loop_mode = Animation.LOOP_LINEAR
	ap.play("Run")
	var cam := Camera3D.new()
	cam.fov = 40
	root.add_child(cam)

	var radius := 2.2
	var speed := 5.0  # metres per second
	var frames := 150
	var step := 10
	var shot := 0
	var angle := 0.0
	for f in frames:
		var dt := 1.0 / 30.0
		if f < 100:
			angle += speed / radius * dt
			h.position = Vector3(cos(angle) * radius, 0, sin(angle) * radius)
			var tangent := Vector3(-sin(angle), 0, cos(angle))
			h.rotation.y = atan2(tangent.x, tangent.z)  # models face +Z
		elif f == 100:
			ap.play("Attack", 0.1)
		# Camera follows at the side so the trailing cloth is visible.
		var side := Vector3(cos(angle), 0, sin(angle))
		var eye := h.position + side * 3.2 + Vector3(0, 1.4, 0)
		cam.transform = Transform3D(Basis.looking_at(h.position + Vector3(0, 0.95, 0) - eye, Vector3.UP), eye)
		await process_frame
		if f % step == step - 1:
			get_root().get_texture().get_image().save_png("%s_%02d.png" % [out, shot])
			shot += 1
	print("saved ", shot, " frames to ", out)
	quit()
