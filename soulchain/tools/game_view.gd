extends SceneTree
## Shows a hero the way a player would see them in a survivors-style game:
## high camera, dark ground, fog, moody light. Also renders a closer
## "hero shot". Usage:
##   xvfb-run godot --path . --script res://tools/game_view.gd -- --hero=chainwarden --anim=Run --out=/path.png [--close]

func _initialize() -> void:
	var hero := "chainwarden"
	var anim := "Idle"
	var out := "/tmp/game_view.png"
	var close := false
	var at := 0.3
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hero="):
			hero = a.get_slice("=", 1)
		elif a.begins_with("--anim="):
			anim = a.get_slice("=", 1)
		elif a.begins_with("--out="):
			out = a.get_slice("=", 1)
		elif a.begins_with("--at="):
			at = float(a.get_slice("=", 1))
		elif a == "--close":
			close = true
	var root := Node3D.new()
	get_root().add_child(root)

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.02, 0.025)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.35, 0.38, 0.5)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.9
	env.glow_bloom = 0.15
	env.fog_enabled = true
	env.fog_light_color = Color(0.06, 0.07, 0.1)
	env.fog_density = 0.035
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var moon := DirectionalLight3D.new()
	moon.rotation_degrees = Vector3(-55, 35, 0)
	moon.light_color = Color(0.65, 0.72, 1.0)
	moon.light_energy = 1.1
	moon.shadow_enabled = true
	root.add_child(moon)
	var ember := OmniLight3D.new()  # warm light from a nearby fire
	ember.position = Vector3(2.2, 1.0, 1.5)
	ember.light_color = Color(1.0, 0.45, 0.15)
	ember.light_energy = 2.5
	ember.omni_range = 7.0
	root.add_child(ember)

	# Dark cracked ground
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(40, 40)
	ground.mesh = plane
	var gm := StandardMaterial3D.new()
	var noise := FastNoiseLite.new()
	noise.frequency = 0.08
	noise.fractal_octaves = 5
	var ramp := Gradient.new()
	ramp.set_color(0, Color(0.05, 0.045, 0.045))
	ramp.set_color(1, Color(0.2, 0.18, 0.17))
	var tex := NoiseTexture2D.new()
	tex.noise = noise
	tex.color_ramp = ramp
	tex.seamless = true
	tex.width = 512
	tex.height = 512
	gm.albedo_texture = tex
	gm.uv1_scale = Vector3(8, 8, 1)
	gm.roughness = 0.95
	ground.material_override = gm
	root.add_child(ground)
	# A few dead stones for scale
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	for i in 14:
		var rock := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = rng.randf_range(0.15, 0.45)
		sm.height = sm.radius * rng.randf_range(0.8, 1.4)
		sm.radial_segments = 6
		sm.rings = 3
		rock.mesh = sm
		var rm := StandardMaterial3D.new()
		rm.albedo_color = Color(0.12, 0.11, 0.11)
		rock.material_override = rm
		var ang := rng.randf() * TAU
		var dist := rng.randf_range(2.0, 7.0)
		rock.position = Vector3(cos(ang) * dist, 0.05, sin(ang) * dist)
		root.add_child(rock)

	var h: Node3D = (load("res://assets/heroes/%s.glb" % hero) as PackedScene).instantiate()
	root.add_child(h)
	HeroRig.setup(h)
	h.rotation.y = deg_to_rad(25)
	# The hero's soul-light: a soft blue glow that travels with them, so
	# they stay readable on dark ground. (The game will do the same.)
	var aura := OmniLight3D.new()
	aura.light_color = Color(0.35, 0.65, 1.0)
	aura.light_energy = 1.6
	aura.omni_range = 3.2
	aura.position = Vector3(0, 1.3, 0)
	h.add_child(aura)
	var cam := Camera3D.new()
	root.add_child(cam)
	if close:
		cam.fov = 32
		var eye := Vector3(0.9, 1.5, 3.4)
		cam.transform = Transform3D(Basis.looking_at(Vector3(0, 1.0, 0) - eye, Vector3.UP), eye)
	else:
		cam.fov = 45
		var eye2 := Vector3(0, 7.0, 5.0)
		cam.transform = Transform3D(Basis.looking_at(Vector3(0, 0.6, 0) - eye2, Vector3.UP), eye2)
	await process_frame
	var ap: AnimationPlayer = h.find_child("AnimationPlayer", true, false)
	ap.play(anim)
	ap.seek(ap.get_animation(anim).length * at, true)
	ap.pause()
	for i in 10:
		await process_frame
	get_root().get_texture().get_image().save_png(out)
	print("saved ", out)
	quit()
