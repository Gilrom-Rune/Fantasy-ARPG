extends SceneTree
## Renders a grid of a hero's animation poses to a PNG so they can be checked
## without opening the game.
##   xvfb-run godot --path . --script res://tools/pose_grid.gd -- --hero=warrior --out=/path/grid.png
## Rows = animations, columns = moments through each animation.

const TIMES := [0.0, 0.25, 0.5, 0.75]


func _initialize() -> void:
	var hero := "warrior"
	var out := "/tmp/grid.png"
	var only := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hero="):
			hero = a.get_slice("=", 1)
		elif a.begins_with("--out="):
			out = a.get_slice("=", 1)
		elif a.begins_with("--anims="):
			only = a.get_slice("=", 1)
	var scene: PackedScene = load("res://assets/heroes/%s.glb" % hero)
	var probe: Node = scene.instantiate()
	var ap: AnimationPlayer = probe.find_child("AnimationPlayer", true, false)
	var rows: Array = Array(ap.get_animation_list()) if only == "" else Array(only.split(","))
	probe.free()

	var root := Node3D.new()
	get_root().add_child(root)
	_lights(root)
	var spacing := Vector2(1.5, 2.2)
	var items := []
	for r in rows.size():
		for c in TIMES.size():
			var h: Node3D = scene.instantiate()
			root.add_child(h)
			h.position = Vector3((c - 1.5) * spacing.x, (rows.size() - 1 - r) * spacing.y, 0)
			h.rotation.y = deg_to_rad(30)  # three-quarter view (models face +Z, towards the camera)
			items.append([h, rows[r], TIMES[c]])
	await process_frame
	for e in items:
		var p: AnimationPlayer = e[0].find_child("AnimationPlayer", true, false)
		var length: float = p.get_animation(e[1]).length
		p.play(e[1])
		p.seek(length * float(e[2]), true)
		p.pause()
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = rows.size() * spacing.y + 0.3
	root.add_child(cam)
	cam.position = Vector3(0, rows.size() * spacing.y * 0.5 - 0.25, 10)
	for i in 8:
		await process_frame
	get_root().get_texture().get_image().save_png(out)
	print("saved ", out, " rows=", rows)
	quit()


func _lights(root: Node3D) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.16, 0.15, 0.14)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.62, 0.68)
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, 25, 0)
	sun.light_energy = 1.5
	root.add_child(sun)
