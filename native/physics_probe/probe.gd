extends Node3D
## Native/web share this exact feasibility scene, not the browser fallback.
var ball_body: RigidBody3D
var target: RigidBody3D
var linked: RigidBody3D
var headless_test := false
var ticks := 0
var peak_target_speed := 0.0
var manual_start_tick := -1
var camera: Camera3D
var label: Label
var rig_instance: Node3D
var pin: PinJoint3D

func make_box(pos: Vector3, size: Vector3, color: Color, dynamic: bool) -> PhysicsBody3D:
	var body: PhysicsBody3D
	if dynamic:
		body = RigidBody3D.new()
	else:
		body = StaticBody3D.new()
	add_child(body)
	body.position = pos
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	var visual := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	visual.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	visual.material_override = mat
	body.add_child(visual)
	return body

func _ready() -> void:
	headless_test = "--probe-test" in OS.get_cmdline_user_args()
	make_box(Vector3(0,-0.25,0),Vector3(18,0.5,18),Color("718687"),false)
	ball_body = make_box(Vector3(-3,0.7,0),Vector3(1,1,1),Color("7bb9c8"),true) as RigidBody3D
	target = make_box(Vector3(0,0.7,0),Vector3(1,1,1),Color("db9a5c"),true) as RigidBody3D
	linked = make_box(Vector3(0,1.9,0),Vector3(.5,1.0,.5),Color("aa819a"),true) as RigidBody3D
	pin = PinJoint3D.new()
	add_child(pin)
	pin.position = Vector3(0,1.25,0)
	pin.node_a = pin.get_path_to(target)
	pin.node_b = pin.get_path_to(linked)
	var dir := DirectionalLight3D.new()
	add_child(dir)
	dir.rotation_degrees = Vector3(-50,-35,0)
	dir.shadow_enabled = true
	camera = Camera3D.new()
	add_child(camera)
	camera.position = Vector3(8,7,10)
	camera.look_at(Vector3.ZERO)
	camera.current = true
	var ui := CanvasLayer.new()
	add_child(ui)
	label = Label.new()
	ui.add_child(label)
	label.position = Vector2(20,20)
	label.text = "ENGINE-006 / Jolt probe\nSpace: impulse   R: reset\nBlue body -> orange linked target"
	if ResourceLoader.exists("res://assets/stickman_base.glb"):
		var asset := load("res://assets/stickman_base.glb") as PackedScene
		if asset:
			rig_instance = asset.instantiate() as Node3D
			add_child(rig_instance)
			rig_instance.position = Vector3(3,0,0)
	print("PROBE version=",Engine.get_version_info().string," engine_setting=",ProjectSettings.get_setting("physics/3d/physics_engine")," imported_rig=",rig_instance != null," web=",OS.has_feature("web"))

func _physics_process(_delta: float) -> void:
	ticks += 1
	if headless_test and ticks == 30:
		ball_body.apply_central_impulse(Vector3(9,0,0))
	peak_target_speed = maxf(peak_target_speed,target.linear_velocity.length())
	if manual_start_tick >= 0 and ticks - manual_start_tick >= 180:
		var finite_manual := ball_body.position.is_finite() and target.position.is_finite() and linked.position.is_finite()
		var moved_manual := target.position.x > 0.15 and peak_target_speed > 0.2
		print("PROBE_MANUAL_RESULT finite=",finite_manual," momentum_transfer=",moved_manual," target_peak_mps=",peak_target_speed," imported_rig=",rig_instance != null," web=",OS.has_feature("web")," pass=",finite_manual and moved_manual and rig_instance != null)
		manual_start_tick = -1
	if headless_test and ticks >= 180:
		var finite := ball_body.position.is_finite() and target.position.is_finite() and linked.position.is_finite()
		var moved := target.position.x > 0.15 and peak_target_speed > 0.2
		var ok := finite and moved and rig_instance != null
		print("PROBE_RESULT finite=",finite," momentum_transfer=",moved," target_peak_mps=",peak_target_speed," imported_rig=",rig_instance != null," pass=",ok)
		get_tree().quit(0 if ok else 1)

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_SPACE:
			manual_start_tick = ticks
			peak_target_speed = 0.0
			ball_body.apply_central_impulse(Vector3(9,0,0))
		if event.keycode == KEY_R:
			get_tree().reload_current_scene()
