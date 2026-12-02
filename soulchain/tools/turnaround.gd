extends SceneTree
## Renders one hero from four sides (front, three-quarter, side, back) plus a
## close-up of the face, for checking the model's design.
##   xvfb-run godot --path . --script res://tools/turnaround.gd -- --hero=mage --out=/path.png

const ANGLES := [0.0, 40.0, 90.0, 180.0]


func _initialize() -> void:
	var hero := "warrior"
	var out := "/tmp/turn.png"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hero="):
			hero = a.get_slice("=", 1)
		elif a.begins_with("--out="):
			out = a.get_slice("=", 1)
	var scene: PackedScene = load("res://assets/heroes/%s.glb" % hero)
	var root := Node3D.new()
	get_root().add_child(root)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.15, 0.15, 0.17)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.6, 0.68)
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, 25, 0)
	sun.light_energy = 1.4
	root.add_child(sun)
	var side := DirectionalLight3D.new()  # low side light so muscles and shapes read clearly
	side.rotation_degrees = Vector3(-15, 75, 0)
	side.light_energy = 0.9
	side.light_color = Color(1.0, 0.92, 0.85)
	root.add_child(side)
	var items := []
	for i in ANGLES.size():
		var h: Node3D = scene.instantiate()
		root.add_child(h)
		h.position = Vector3((i - 2.0) * 1.15, 0, 0)
		h.rotation.y = deg_to_rad(ANGLES[i])
		items.append(h)
	# Face close-up on the right.
	var face: Node3D = scene.instantiate()
	root.add_child(face)
	face.scale = Vector3.ONE * 2.6
	face.position = Vector3(2.45, -3.35, 0)
	face.rotation.y = deg_to_rad(20)
	items.append(face)
	await process_frame
	for h in items:
		var p: AnimationPlayer = h.find_child("AnimationPlayer", true, false)
		p.play("Idle")
		p.seek(0.0, true)
		p.pause()
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 2.15
	root.add_child(cam)
	cam.position = Vector3(0.65, 0.97, 10)
	for i in 8:
		await process_frame
	get_root().get_texture().get_image().save_png(out)
	print("saved ", out)
	quit()
