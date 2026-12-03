extends Node3D
## Hero Viewer: shows the four heroes on a stage.
##  - Buttons along the bottom play an animation on every hero.
##  - Drag with the left mouse button to turn the heroes around.
##  - Scroll the mouse wheel to zoom.
## Command line (for automated screenshots): -- --anim=Run --shot=/path.png

const HEROES := [
	{"id": "warrior", "name": "Warrior", "weapon": "Greatsword"},
	{"id": "ranger", "name": "Ranger", "weapon": "Longbow"},
	{"id": "mage", "name": "Mage", "weapon": "Crystal Staff"},
	{"id": "rogue", "name": "Rogue", "weapon": "Twin Daggers"},
]
const LOOPING := ["Idle", "Run"]
const SPACING := 1.7

var heroes: Array = []  ## the hero model nodes
var players: Array = [] ## their AnimationPlayers
var turn := 0.0
var zoom := 6.2
var camera: Camera3D
var current := "Idle"
var _dragging := false


func _ready() -> void:
	_build_stage()
	for i in HEROES.size():
		var scene: PackedScene = load("res://assets/heroes/%s.glb" % HEROES[i]["id"])
		var h: Node3D = scene.instantiate()
		h.position = Vector3((i - 1.5) * SPACING, 0, 0)
		add_child(h)
		HeroRig.setup(h)  # cloth / hair physics (if the hero has any)
		heroes.append(h)
		var ap: AnimationPlayer = h.find_child("AnimationPlayer", true, false)
		for a in LOOPING:
			if ap.has_animation(a):
				ap.get_animation(a).loop_mode = Animation.LOOP_LINEAR
		ap.animation_finished.connect(func(_n): ap.play("Idle", 0.25))
		players.append(ap)
	_build_ui()
	play_all("Idle")
	_handle_args()


func _build_stage() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.02, 0.03)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.58, 0.7)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.6
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-38, 28, 0)
	key.light_energy = 1.35
	key.light_color = Color(1.0, 0.93, 0.82)
	key.shadow_enabled = true
	add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-20, 200, 0)
	rim.light_energy = 0.9
	rim.light_color = Color(0.55, 0.7, 1.0)
	add_child(rim)

	# Round stone stage with a glowing rim.
	var floor_mi := MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = 4.2
	disc.bottom_radius = 4.4
	disc.height = 0.2
	disc.radial_segments = 64
	floor_mi.mesh = disc
	floor_mi.position.y = -0.1
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color(0.1, 0.095, 0.09)
	stone.roughness = 0.9
	floor_mi.material_override = stone
	add_child(floor_mi)
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 4.15
	torus.outer_radius = 4.25
	torus.rings = 96
	ring.mesh = torus
	var glow := StandardMaterial3D.new()
	glow.albedo_color = Color(0.5, 0.8, 1.0)
	glow.emission_enabled = true
	glow.emission = Color(0.45, 0.75, 1.0)
	glow.emission_energy_multiplier = 2.5
	ring.material_override = glow
	ring.scale = Vector3(1, 0.3, 1)
	add_child(ring)

	camera = Camera3D.new()
	camera.fov = 40
	add_child(camera)
	_update_camera()


func _build_ui() -> void:
	var ui := CanvasLayer.new()
	add_child(ui)
	var title := Label.new()
	title.text = "SOUL CHAIN  -  Heroes"
	title.add_theme_font_size_override("font_size", 30)
	title.add_theme_color_override("font_color", Color(0.95, 0.82, 0.55))
	title.position = Vector2(24, 18)
	ui.add_child(title)
	var hint := Label.new()
	hint.text = "Drag to turn   •   Scroll to zoom"
	hint.add_theme_color_override("font_color", Color(0.6, 0.6, 0.65))
	hint.position = Vector2(26, 60)
	ui.add_child(hint)

	var bar := HBoxContainer.new()
	bar.anchor_left = 0.5
	bar.anchor_right = 0.5
	bar.anchor_top = 1.0
	bar.anchor_bottom = 1.0
	bar.offset_left = -330
	bar.offset_right = 330
	bar.offset_top = -64
	bar.offset_bottom = -20
	bar.alignment = BoxContainer.ALIGNMENT_CENTER
	bar.add_theme_constant_override("separation", 8)
	ui.add_child(bar)
	for a in ["Idle", "Run", "Attack", "Attack2", "Cast", "Hit", "Death"]:
		var b := Button.new()
		b.text = a
		b.custom_minimum_size = Vector2(84, 40)
		b.pressed.connect(play_all.bind(a))
		bar.add_child(b)

	# Name plates under each hero.
	for i in HEROES.size():
		var l := Label3D.new()
		l.text = "%s\n%s" % [HEROES[i]["name"], HEROES[i]["weapon"]]
		l.font_size = 40
		l.outline_size = 10
		l.modulate = Color(0.95, 0.85, 0.6)
		l.pixel_size = 0.004
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.position = Vector3((i - 1.5) * SPACING, 2.45, 0)
		add_child(l)


func play_all(anim_name: String) -> void:
	current = anim_name
	for ap in players:
		if ap.has_animation(anim_name):
			ap.play(anim_name, 0.2)


func _update_camera() -> void:
	var look := Vector3(0, 0.95, 0)
	camera.position = look + Vector3(0, 0.55, zoom)
	camera.look_at(look, Vector3.UP)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			zoom = maxf(2.5, zoom - 0.4)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			zoom = minf(11.0, zoom + 0.4)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		turn += event.relative.x * 0.01
		for h in heroes:
			h.rotation.y = turn


## Used by automated screenshots: -- --anim=Run --turn=30 --shot=/path.png
func _handle_args() -> void:
	var shot := ""
	var at := 0.4
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--anim="):
			play_all(a.get_slice("=", 1))
		elif a.begins_with("--turn="):
			turn = deg_to_rad(float(a.get_slice("=", 1)))
			for h in heroes:
				h.rotation.y = turn
		elif a.begins_with("--at="):
			at = float(a.get_slice("=", 1))
		elif a.begins_with("--shot="):
			shot = a.get_slice("=", 1)
	if shot != "":
		await get_tree().create_timer(at).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(shot)
		print("saved ", shot)
		get_tree().quit()
