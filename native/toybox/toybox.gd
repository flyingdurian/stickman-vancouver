extends Node3D
# ENGINE-007 vertical slice. Fictional arena, +Z forward, metric units.
const RIG = preload("res://assets/stickman_base.glb")
const WALL = preload("res://assets/toy_wall_intact.glb")
const FRAG = preload("res://assets/toy_wall_fragments.glb")
const CAR = preload("res://assets/sedan.glb")
const BUMPER = preload("res://assets/front_bumper_fixture.glb")
const HELMET = preload("res://assets/ridge_helmet.glb")
const VEST = preload("res://assets/harbour_guard.glb")
const CUFF = preload("res://assets/pulse_cuff_L.glb")
const FACE = preload("res://assets/angry.glb")
const DAZED = preload("res://assets/dazed.glb")
var arena: Node3D
var player: CharacterBody3D
var actors: Array[Dictionary] = []
var camera: Camera3D
var wall: StaticBody3D
var wall_hp := 65
var chunks: Array[RigidBody3D] = []
var car: RigidBody3D
var bumper: Node3D
var car_hp := 100
var seated := false
var car_contact_cd := 0.0
var drops: Array[Dictionary] = []
var claims: Dictionary = {}
var pending: Dictionary = {}
var owned: Dictionary = {}
var equipped: Dictionary = {}
var items: Dictionary = {}
var encounters: Dictionary = {}
var archetypes: Dictionary = {}
var catalog: Dictionary
var cash := 60
var player_hp := 105
var cooldown := 0.0
var message := "Try the Bopper. Challenge Brace or Rebound."
var message_time := 0.0
var hud: Label
var shop: PanelContainer
var shop_list: VBoxContainer
var status_line: Label
var audio: Dictionary = {}
var voices: Array[AudioStreamPlayer] = []
var voice_index := 0
var audio_starts := 0
var attack_count := 0
var hit_count := 0
var enemy_hits := 0
var tick := 0
var test_mode := false
var test_fail: Array[String] = []
var test_stage := 0
var test_stage_tick := 0
var seed_rng := RandomNumberGenerator.new()
var stats: Dictionary = {}
var last_metrics_tick := 0
var shop_open := false
var trace_mode := false
var car_pre_velocity := Vector3.ZERO
var camera_kick := 0.0
var crash_count := 0
var seat_transition_cd := 0.0
var quitting := false
var attack_buffer := 0.0
var buffered_heavy := false
var attack_heavy := false
var attack_elapsed := -1.0
var strike_done := false
var impact_marks: Array[Label3D] = []
var previous_tip := Vector3.ZERO
var whiff_count := 0

func read_json(path: String) -> Dictionary:
	var v = JSON.parse_string(FileAccess.get_file_as_string(path))
	return v if v is Dictionary else {}

func _ready() -> void:
	get_tree().auto_accept_quit = false
	test_mode = "--toybox-test" in OS.get_cmdline_user_args()
	trace_mode = "--feel-trace" in OS.get_cmdline_user_args()
	catalog = read_json("res://assets/catalog.json")
	var sim := read_json("res://assets/opponent_archetypes.json")
	for row in catalog.get("items", []):
		items[row.id] = row
	for row in catalog.get("encounters", []):
		encounters[row.id] = row
	for row in sim.get("archetypes", []):
		archetypes[row.id] = row
	if items.is_empty() or archetypes.is_empty():
		push_error("Catalog/encounter adapter failed")
		get_tree().quit(2)
		return
	cash = int(catalog.currency.starting_balance)
	for id in catalog.inventory.starting_items:
		owned[id] = 1
	equipped = catalog.inventory.starting_equipped.duplicate()
	seed_rng.seed = 707
	recompute_stats()
	player_hp = int(stats.health)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("#90b5c7")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("#c0d3e5")
	e.ambient_light_energy = 0.8
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees = Vector3(-52,-32,0)
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	camera = Camera3D.new()
	add_child(camera)
	camera.current = true
	camera.fov = 65
	for cue in ["punch","guard","fall","wood","pickup","shop","toy","car_heavy"]:
		audio[cue] = load("res://audio/" + cue + ".wav")
	for i in range(4):
		var v := AudioStreamPlayer.new()
		add_child(v)
		voices.append(v)
	make_ui()
	reset_arena()
	print("TOYBOX_READY version=",Engine.get_version_info().string," web=",OS.has_feature("web")," catalog=",items.size()," sim=",archetypes.size()," audio=",audio.size()," engine_setting=",ProjectSettings.get_setting("physics/3d/physics_engine"))

func mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.75
	return m

func mesh_box(parent: Node3D, p: Vector3, size: Vector3, c: Color) -> MeshInstance3D:
	var v := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	v.mesh = mesh
	v.material_override = mat(c)
	parent.add_child(v)
	v.position = p
	return v

func shape_box(parent: PhysicsBody3D, size: Vector3, p := Vector3.ZERO) -> void:
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = size
	c.shape = s
	parent.add_child(c)
	c.position = p

func static_box(p: Vector3, size: Vector3, c: Color) -> StaticBody3D:
	var b := StaticBody3D.new()
	arena.add_child(b)
	b.position = p
	shape_box(b,size)
	mesh_box(b,Vector3.ZERO,size,c)
	return b

func rigid_box(p: Vector3, size: Vector3, c: Color, mass_value := 1.0) -> RigidBody3D:
	var b := RigidBody3D.new()
	arena.add_child(b)
	b.position = p
	b.mass = mass_value
	shape_box(b,size)
	mesh_box(b,Vector3.ZERO,size,c)
	return b

func find_skeleton(n: Node) -> Skeleton3D:
	if n is Skeleton3D:
		return n
	for child in n.get_children():
		var s := find_skeleton(child)
		if s != null:
			return s
	return null

func attach(s: Skeleton3D, joint: String, scene: PackedScene) -> Node3D:
	if s == null or s.find_bone(joint) < 0:
		return null
	var a := BoneAttachment3D.new()
	a.bone_name = joint
	s.add_child(a)
	var v := scene.instantiate() as Node3D
	a.add_child(v)
	return v

func primitive_attachment(s: Skeleton3D, joint: String, size: Vector3, color: Color, offset: Vector3) -> Node3D:
	if s == null or s.find_bone(joint) < 0:
		return null
	var a := BoneAttachment3D.new()
	a.bone_name = joint
	s.add_child(a)
	return mesh_box(a,offset,size,color)

func make_actor(p: Vector3, id: String, is_player: bool) -> Dictionary:
	var body := CharacterBody3D.new()
	arena.add_child(body)
	body.position = p
	body.floor_snap_length = 0.2
	var c := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.30
	capsule.height = 1.65
	c.shape = capsule
	body.add_child(c)
	c.position.y = 0.83
	var rig := RIG.instantiate() as Node3D
	body.add_child(rig)
	var sk := find_skeleton(rig)
	if sk == null:
		push_error("Missing ART-001 skeleton")
	var label := Label3D.new()
	body.add_child(label)
	label.position.y = 2.05
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.font_size = 38
	label.outline_size = 8
	label.modulate = Color("#b2dafa") if is_player else Color("#ffcc86")
	var arche: Dictionary = archetypes.get(id,{})
	label.text = "YOU" if is_player else str(arche.get("label",id))
	var data := {"id":id,"body":body,"rig":rig,"sk":sk,"label":label,"collision":c,"hp":105 if is_player else (82 if id == "toybox.brace" else 58),"stagger":0.0,"down":0.0,"terminal":false,"aggressive":false,"expiry":0.0,"telegraph":0.0,"cd":0.0,"phase":0.0,"attack_pose":0.0,"knock":Vector3.ZERO,"joints":[],"doll_bones":[],"recover_poses":[],"blend":0.0,"facing":Vector3(0,0,1),"home":p,"dolls":[],"gear":[],"face":null,"is_player":is_player}
	if not is_player:
		data.face = attach(sk,"head",FACE)
		if id == "toybox.brace":
			attach(sk,"chest",VEST)
			attach(sk,"head",HELMET)
			primitive_attachment(sk,"hand_L",Vector3(.24,.19,.22),Color("#a98a5b"),Vector3.ZERO)
			primitive_attachment(sk,"hand_R",Vector3(.24,.19,.22),Color("#a98a5b"),Vector3.ZERO)
			rig.scale = Vector3(1.12,1.12,1.12)
		else:
			attach(sk,"forearm_L",CUFF)
			primitive_attachment(sk,"foot_L",Vector3(.22,.20,.33),Color("#b758df"),Vector3(0,-.03,.03))
			primitive_attachment(sk,"foot_R",Vector3(.22,.20,.33),Color("#b758df"),Vector3(0,-.03,.03))
			primitive_attachment(sk,"head",Vector3(.41,.07,.44),Color("#8855ad"),Vector3(0,.13,0))
	return data

func rebuild_player_gear() -> void:
	var a: Dictionary = actors[0]
	for g in a.gear:
		if is_instance_valid(g):
			var parent: Node = g.get_parent()
			if parent is BoneAttachment3D:
				parent.queue_free()
			else:
				g.queue_free()
	a.gear.clear()
	var sk: Skeleton3D = a.sk
	var head: String = str(equipped.get("head",""))
	if head == "gp.cap.showboat":
		a.gear.append(attach(sk,"head",HELMET))
		for x in [-.16,.0,.16]:
			a.gear.append(primitive_attachment(sk,"head",Vector3(.065,.19,.075),Color("#ffb638"),Vector3(x,.25,0)))
	else:
		a.gear.append(primitive_attachment(sk,"head",Vector3(.41,.09,.44),Color("#56788d"),Vector3(0,.18,0)))
	var vest: String = str(equipped.get("chest",""))
	if vest == "gp.vest.padded" or vest == "gp.vest.breakwater":
		a.gear.append(attach(sk,"chest",VEST))
		if vest == "gp.vest.breakwater":
			for x in [-.19,.19]:
				a.gear.append(primitive_attachment(sk,"chest",Vector3(.14,.20,.28),Color("#e8af48"),Vector3(x,.06,0)))
	var boots: String = str(equipped.get("feet",""))
	if boots == "gp.boots.grip" or boots == "gp.boots.rebound":
		for joint in ["foot_L","foot_R"]:
			a.gear.append(primitive_attachment(sk,joint,Vector3(.22,.16,.34),Color("#b758df") if boots.ends_with("rebound") else Color("#4b6477"),Vector3(0,-.02,.04)))
			if boots.ends_with("rebound"):
				a.gear.append(primitive_attachment(sk,joint,Vector3(.13,.18,.13),Color("#edb7ff"),Vector3(0,.13,0)))
	var tool: String = str(equipped.get("tool",""))
	var size := Vector3(.19,.48,.19)
	var color := Color("#ef8c5b")
	if tool == "gp.tool.puff":
		size = Vector3(.48,.20,.23)
		color = Color("#64d4ed")
	elif tool == "gp.tool.spring":
		size = Vector3(.53,.32,.28)
		color = Color("#fbc04c")
		a.gear.append(primitive_attachment(sk,"hand_R",Vector3(.11,.45,.11),Color("#6b7289"),Vector3(0,0,.25)))
	a.gear.append(primitive_attachment(sk,"hand_R",size,color,Vector3(0,0,.28)))

func reset_arena() -> void:
	if is_instance_valid(arena):
		remove_child(arena)
		arena.queue_free()
	actors.clear()
	impact_marks.clear()
	chunks.clear()
	drops.clear()
	arena = Node3D.new()
	add_child(arena)
	seated = false
	wall_hp = 65
	car_hp = 100
	player_hp = int(stats.health)
	cooldown = 0.0
	attack_elapsed = -1.0
	attack_buffer = 0.0
	car_pre_velocity = Vector3.ZERO
	car_contact_cd = 0.0
	seat_transition_cd = 0.0
	static_box(Vector3(0,-.25,0),Vector3(30,.5,30),Color("#52666b")).set_meta("ground",true)
	# Art-directed test court, not surveyed Vancouver.
	for x in [-12,12]:
		static_box(Vector3(x,.55,0),Vector3(.35,1.1,28),Color("#9baaa9"))
	for z in [-13,13]:
		static_box(Vector3(0,.55,z),Vector3(24,1.1,.35),Color("#9baaa9"))
	for x in range(-10,11,2):
		mesh_box(arena,Vector3(x,.012,-7),Vector3(.7,.025,.12),Color("#e4bd73"))
	for x in [-10,-7,7,10]:
		static_box(Vector3(x,2.5,12),Vector3(2.5,5,1.8),Color("#927d72"))
		for y in [1.4,3.5]:
			mesh_box(arena,Vector3(x,y,11.06),Vector3(1.6,.95,.09),Color("#98c7d1"))
	actors.append(make_actor(Vector3(0,0,-3.4),"player",true))
	player = actors[0].body
	actors.append(make_actor(Vector3(0,0,-.5),"toybox.brace",false))
	actors.append(make_actor(Vector3(-5,0,2),"toybox.rebound",false))
	rebuild_player_gear()
	wall = StaticBody3D.new()
	arena.add_child(wall)
	wall.position = Vector3(7,0,5)
	shape_box(wall,Vector3(3,2,.24),Vector3(0,1,0))
	wall.add_child(WALL.instantiate())
	var wl := Label3D.new()
	wall.add_child(wl)
	wl.position.y = 2.4
	wl.text = "BREAKABLE WALL"
	wl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	wl.font_size = 30
	for p in [Vector3(3,.4,-1),Vector3(4,.4,-1.3),Vector3(-3,.4,5)]:
		rigid_box(p,Vector3(.75,.75,.75),Color("#b08c54"),2.0)
	car = RigidBody3D.new()
	arena.add_child(car)
	car.position = Vector3(7,.57,-6)
	car.mass = 150
	car.continuous_cd = true
	car.contact_monitor = true
	car.max_contacts_reported = 8
	car.linear_damp = 0.2
	car.angular_damp = 3.0
	car.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	car.center_of_mass = Vector3(0,-.24,0)
	var tire := PhysicsMaterial.new()
	tire.friction = .08
	tire.bounce = .04
	car.physics_material_override = tire
	car.axis_lock_angular_x = true
	car.axis_lock_angular_z = true
	shape_box(car,Vector3(1.9,1.1,4.4))
	var car_vis := CAR.instantiate() as Node3D
	car.add_child(car_vis)
	car_vis.position.y = -.65
	bumper = BUMPER.instantiate() as Node3D
	car_vis.add_child(bumper)
	car.body_entered.connect(car_collision)
	var sign_label := Label3D.new()
	car.add_child(sign_label)
	sign_label.position.y = 1.6
	sign_label.text = "SEDAN • E to drive"
	sign_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sign_label.font_size = 34
	for claim in pending.values():
		spawn_drop(claim,Vector3(0,0,-1.8))
	camera.position = player.position + Vector3(0,5.7,-8)
	camera.look_at(player.position+Vector3(0,1,1))
	notify("Arena ready. W/A/S/D • J bopper • K heavy • I shop")

func recompute_stats() -> void:
	stats.clear()
	for k in catalog.stats:
		stats[k] = int(catalog.stats[k].base)
	for id in equipped.values():
		if items.has(id):
			for k in items[id].modifiers:
				stats[k] += int(items[id].modifiers[k])
	for k in stats:
		stats[k] = clampi(int(stats[k]),int(catalog.stats[k].min),int(catalog.stats[k].max))

func buy_equip(id: String) -> bool:
	if not items.has(id):
		return false
	var it: Dictionary = items[id]
	if not owned.has(id):
		if it.buy_price == null or cash < int(it.buy_price):
			notify("Not enough credits or encounter-only item.")
			return false
		cash -= int(it.buy_price)
		owned[id] = 1
	if it.slot != null:
		equipped[it.slot] = id
		recompute_stats()
		player_hp = mini(player_hp,int(stats.health))
		rebuild_player_gear()
	play_sound("shop",-8)
	notify("Equipped / collected " + str(it.name))
	refresh_shop()
	return true

func play_sound(id: String, gain: float) -> void:
	if not audio.has(id) or audio[id] == null:
		return
	var v := voices[voice_index]
	voice_index = (voice_index+1)%voices.size()
	v.stream = audio[id]
	v.volume_db = gain
	v.play()
	audio_starts += 1

func notify(s: String) -> void:
	message = s
	message_time = 3.5

func make_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	layer.add_child(hud)
	hud.position = Vector2(20,14)
	hud.add_theme_font_size_override("font_size",22)
	hud.add_theme_color_override("font_outline_color",Color("#182830"))
	hud.add_theme_constant_override("outline_size",6)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	status_line = Label.new()
	layer.add_child(status_line)
	status_line.position = Vector2(20,112)
	status_line.add_theme_font_size_override("font_size",18)
	status_line.add_theme_constant_override("outline_size",5)
	status_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shop = PanelContainer.new()
	layer.add_child(shop)
	shop.position = Vector2(32,170)
	shop.custom_minimum_size = Vector2(520,400)
	var margin := MarginContainer.new()
	shop.add_child(margin)
	for side in ["left","right","top","bottom"]:
		margin.add_theme_constant_override("margin_"+side,12)
	shop_list = VBoxContainer.new()
	margin.add_child(shop_list)
	shop.hide()
	refresh_shop()

func refresh_shop() -> void:
	for c in shop_list.get_children():
		shop_list.remove_child(c)
		c.queue_free()
	var heading := Label.new()
	heading.text = "TOYBOX SUPPLY  /  %d credits  /  I to close" % cash
	shop_list.add_child(heading)
	for id in items:
		var it: Dictionary = items[id]
		var button := Button.new()
		var price := "Encounter only" if it.buy_price == null else "%d credits" % int(it.buy_price)
		button.text = "%s | %s | %s" % [str(it.name),str(it.rarity).to_upper(),("EQUIPPED" if equipped.values().has(id) else ("EQUIP" if owned.has(id) else price))]
		button.disabled = not owned.has(id) and (it.buy_price == null or cash < int(it.buy_price))
		button.pressed.connect(buy_equip.bind(id))
		shop_list.add_child(button)

func toggle_shop() -> void:
	shop_open = not shop_open
	shop.visible = shop_open
	if shop_open:
		refresh_shop()

func bone_aim(s: Skeleton3D, bone: String, child: String, direction: Vector3, weight: float) -> void:
	var i := s.find_bone(bone)
	var j := s.find_bone(child)
	if i < 0 or j < 0:
		return
	var parent_index := s.get_bone_parent(i)
	var parent_basis := Basis.IDENTITY if parent_index < 0 else s.get_bone_global_pose(parent_index).basis
	var local_dir := (parent_basis.inverse()*direction).normalized()
	var rest_dir := s.get_bone_rest(j).origin.normalized()
	if local_dir.length_squared() < .1 or rest_dir.length_squared() < .1:
		return
	var q := Quaternion(rest_dir,local_dir)
	s.set_bone_pose_rotation(i,s.get_bone_rest(i).basis.get_rotation_quaternion().slerp(q,weight))
	s.force_update_all_bone_transforms()

func pose(a: Dictionary, dt: float, speed: float) -> void:
	var s: Skeleton3D = a.sk
	if s == null:
		return
	a.phase += dt*speed*4.7
	var stride := sin(float(a.phase))*minf(.65,speed*.19)
	var lean := clampf(speed*.035,0,.18)
	for pair in [["thigh_L",stride],["thigh_R",-stride],["shin_L",maxf(0,-stride)*.8],["shin_R",maxf(0,stride)*.8],["spine",-lean],["upper_arm_L",-stride*.65],["upper_arm_R",stride*.65],["forearm_R",0.0],["forearm_L",0.0]]:
		var i := s.find_bone(pair[0])
		if i >= 0:
			s.set_bone_pose_rotation(i,s.get_bone_rest(i).basis.get_rotation_quaternion()*Quaternion(Vector3.RIGHT,float(pair[1])))
	var amount := float(a.attack_pose)
	if amount > 0:
		bone_aim(s,"upper_arm_R","forearm_R",Vector3(.15,-.08,.32),amount)
		bone_aim(s,"forearm_R","hand_R",Vector3(.10,.05,.33),amount)
		bone_aim(s,"upper_arm_L","forearm_L",Vector3(-.10,-.15,.15),amount*.6)
	if not a.is_player:
		a.attack_pose = maxf(0,amount-dt*4)
	var pos := Vector3(a.facing)
	a.rig.rotation.y = atan2(pos.x,pos.z)
	if float(a.blend)>0:
		a.blend = maxf(0,float(a.blend)-dt*4.0)
		for row in a.recover_poses:
			s.set_bone_global_pose_override(int(row[0]),s.global_transform.affine_inverse()*row[1],float(a.blend),true)
		if a.blend <= 0:
			s.clear_bones_global_pose_override()
			a.recover_poses.clear()
	s.force_update_all_bone_transforms()

func planar(a: Vector3) -> Vector3:
	return Vector3(a.x,0,a.z)

func hand_tip(a: Dictionary) -> Vector3:
	var s: Skeleton3D = a.sk
	var i := s.find_bone("hand_R")
	if i < 0:
		return a.body.position+Vector3(0,1,0)+Vector3(a.facing)*.7
	return s.global_transform * (s.get_bone_global_pose(i).origin) + Vector3(a.facing)*.27

func strike(heavy: bool) -> void:
	if player_hp <= 0 or seated or shop_open or actors[0].down > 0:
		return
	attack_buffer = .23
	buffered_heavy = heavy

func attack_step(dt: float) -> void:
	if seated or shop_open or player_hp <= 0 or actors[0].down > 0:
		attack_elapsed = -1.0
		attack_buffer = 0
		actors[0].attack_pose = 0.0
		return
	if attack_elapsed < 0 and attack_buffer > 0 and cooldown <= 0:
		attack_elapsed = 0.0
		attack_heavy = buffered_heavy
		attack_buffer = 0
		attack_count += 1
		strike_done = false
		previous_tip = hand_tip(actors[0])
		print("FEEL_SWING start=",tick," heavy=",attack_heavy)
	attack_buffer = maxf(0,attack_buffer-dt)
	if attack_elapsed < 0:
		actors[0].attack_pose = 0.0
		return
	attack_elapsed += dt
	var scale_time := 100.0/float(stats.attack_rate)
	var wind := (.16 if attack_heavy else .085)*scale_time
	var contact := (.18 if attack_heavy else .14)*scale_time
	var recover_time := (.28 if attack_heavy else .16)*scale_time
	var end := wind+contact+recover_time
	var ext := clampf((attack_elapsed-wind)/(.09 if attack_heavy else .055),0,1)
	actors[0].attack_pose = ext if attack_elapsed < wind+contact else maxf(0,1-(attack_elapsed-wind-contact)/recover_time)
	pose(actors[0],0,0)
	var tip := hand_tip(actors[0])
	if attack_elapsed >= wind and attack_elapsed <= wind+contact and not strike_done:
		for n in range(5):
			if try_contact(previous_tip.lerp(tip,float(n)/4)):
				strike_done = true
				break
	previous_tip = tip
	if attack_elapsed >= end:
		if not strike_done:
			whiff_count += 1
			notify("Miss — move closer and face the target")
			print("FEEL_WHIFF tick=",tick)
		attack_elapsed = -1.0
		cooldown = .035
		actors[0].attack_pose = 0.0

func impact_mark(p: Vector3, heavy: bool) -> void:
	if impact_marks.size() >= 8:
		return
	var n := Label3D.new()
	arena.add_child(n)
	n.global_position = p+Vector3(0,.22,0)
	n.text = "WHAM!" if heavy else "POW!"
	n.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	n.font_size = 56 if heavy else 40
	n.outline_size = 10
	n.modulate = Color("#ffd05b") if heavy else Color("#fff2ce")
	impact_marks.append(n)
	var tw := n.create_tween()
	tw.tween_property(n,"position",n.position+Vector3(0,.55,0),.30)
	tw.parallel().tween_property(n,"modulate:a",0.0,.30)
	tw.tween_callback(func():
		impact_marks.erase(n)
		if is_instance_valid(n):
			n.queue_free())

func try_contact(tip: Vector3) -> bool:
	var query := PhysicsShapeQueryParameters3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = .40 if attack_heavy else .32
	query.shape = sphere
	query.transform = Transform3D(Basis.IDENTITY,tip)
	query.exclude = [player.get_rid()]
	query.collision_mask = 1
	var hits := get_world_3d().direct_space_state.intersect_shape(query,16)
	for h in hits:
		var target: Node = h.collider
		if target == null:
			continue
		var ray := PhysicsRayQueryParameters3D.create(player.position+Vector3(0,.92,0),tip)
		ray.exclude = [player.get_rid()]
		var obstruction := get_world_3d().direct_space_state.intersect_ray(ray)
		if not obstruction.is_empty() and obstruction.collider != target:
			continue
		for a in actors:
			if a.is_player or a.terminal or a.down > 0 or a.body != target:
				continue
			var dir := planar(a.body.position-player.position).normalized()
			a.aggressive = true
			a.expiry = float(archetypes[a.id].retaliation_ms)/1000.0
			var damage := int((28 if attack_heavy else 17)*float(stats.strength)/100.0)
			if a.id=="toybox.brace" and a.telegraph>0 and not attack_heavy:
				damage = int(damage*.6)
				play_sound("guard",-7)
			else:
				play_sound("toy" if attack_heavy else "punch",-5)
			hit_count += 1
			camera_kick = .16 if attack_heavy else .075
			impact_mark(tip,attack_heavy)
			damage_actor(a,damage,dir,attack_heavy)
			notify("%s  -%d HP" % [archetypes[a.id].label,damage])
			print("TOYBOX_CONTACT player->",a.id," hp=",a.hp," heavy=",attack_heavy," sweep=true tick=",tick," tip=",tip)
			return true
		if is_instance_valid(wall) and target == wall and wall_hp>0:
			wall_hp = maxi(0,wall_hp-(40 if attack_heavy else 25))
			play_sound("wood",-8)
			camera_kick = .12
			impact_mark(tip,attack_heavy)
			if wall_hp<=0:
				fracture_wall()
			else:
				notify("Wall integrity %d" % wall_hp)
			print("TOYBOX_WALL hp=",wall_hp," sweep=true")
			return true
		if target is RigidBody3D and target != car:
			target.apply_central_impulse(Vector3(actors[0].facing)*float(stats.power)*.09+Vector3.UP*2)
			play_sound("toy",-8)
			return true
	return false

func damage_actor(a: Dictionary, amount: int, dir: Vector3, heavy: bool) -> void:
	a.hp = maxi(0,int(a.hp)-amount)
	if a.is_player:
		player_hp = int(a.hp)
	a.telegraph = 0.0
	a.stagger = .21 if not heavy else .42
	a.knock = Vector3(a.knock)+dir*(4.0 if heavy else 2.3)
	if a.is_player:
		camera_kick = .10
	if a.hp <= 0:
		a.terminal = true
		a.aggressive = false
		start_doll(a,dir)
		if not a.is_player:
			award_drop(a)
	elif heavy:
		start_doll(a,dir)

func doll_part(pose_world: Transform3D, size: Vector3, offset: Vector3) -> RigidBody3D:
	var b := RigidBody3D.new()
	arena.add_child(b)
	b.global_transform = pose_world
	b.mass = 1.5
	b.collision_layer = 2
	b.collision_mask = 1
	b.linear_damp = .5
	b.angular_damp = 1.0
	shape_box(b,size,offset)
	return b

func joint(a: RigidBody3D,b: RigidBody3D,p: Vector3) -> PinJoint3D:
	var j := PinJoint3D.new()
	if passive_doll_start:
		j.position=arena.to_local(p)
		arena.add_child(j)
	else:
		arena.add_child(j)
		j.position = p
	j.node_a = j.get_path_to(a)
	j.node_b = j.get_path_to(b)
	return j

var passive_doll_start:=false # Only true during an already-confirmed paired grip acquisition.

func start_doll(a: Dictionary, dir: Vector3) -> void:
	if a.down > 0:
		return
	var s: Skeleton3D = a.sk
	a.down = 1.6
	a.collision.set_deferred("disabled",true)
	a.body.velocity = Vector3.ZERO
	a.knock = Vector3.ZERO
	a.joints = []
	a.doll_bones = []
	a.dolls = []
	a.recover_poses.clear()
	a.blend = 0.0
	s.clear_bones_global_pose_override()
	s.force_update_all_bone_transforms()
	var specs := [["pelvis",Vector3(.30,.54,.24),Vector3(0,.23,0)],["head",Vector3(.40,.40,.40),Vector3.ZERO],["upper_arm_L",Vector3(.16,.32,.16),Vector3(.09,-.12,0)],["upper_arm_R",Vector3(.16,.32,.16),Vector3(-.09,-.12,0)],["thigh_L",Vector3(.14,.64,.15),Vector3(.015,-.28,0)],["thigh_R",Vector3(.14,.64,.15),Vector3(-.015,-.28,0)]]
	for spec in specs:
		var id := s.find_bone(str(spec[0]))
		if id < 0:
			continue
		var p: Transform3D = s.global_transform*s.get_bone_global_pose(id)
		p.basis = p.basis.orthonormalized()
		var b := doll_part(p,spec[1],spec[2])
		if passive_doll_start:
			# The standing proxy is being retired deferred. Never let it
			# depenetrate its own replacement bodies on the first step.
			b.add_collision_exception_with(a.body)
			a.body.add_collision_exception_with(b)
		a.dolls.append(b)
		a.doll_bones.append(id)
		if a.dolls.size()>1:
			a.joints.append(joint(a.dolls[0],b,p.origin))
		if not passive_doll_start:
			b.apply_central_impulse(dir*4.5+Vector3.UP*2.0)
			b.apply_torque_impulse(Vector3(.6,0,.4))
	play_sound("fall",-8)
	print("FEEL_FALL id=",a.id," bodies=",a.dolls.size()," rig_visible=",a.rig.visible)

func sync_doll(a: Dictionary) -> void:
	var s: Skeleton3D = a.sk
	for i in range(a.dolls.size()):
		var b: RigidBody3D = a.dolls[i]
		if is_instance_valid(b):
			var local_pose: Transform3D = s.global_transform.affine_inverse()*b.global_transform
			s.set_bone_global_pose_override(int(a.doll_bones[i]),local_pose,1.0,true)
	s.force_update_all_bone_transforms()
	if not a.dolls.is_empty():
		a.label.global_position = a.dolls[0].position+Vector3(0,.9,0)

func recover(a: Dictionary) -> void:
	if a.terminal or a.dolls.is_empty():
		return
	var torso: RigidBody3D = a.dolls[0]
	var p := Vector3(torso.position.x,0,torso.position.z)
	p.x = clampf(p.x,-10,10)
	p.z = clampf(p.z,-11,11)
	a.recover_poses = []
	for i in range(a.dolls.size()):
		a.recover_poses.append([a.doll_bones[i],a.dolls[i].global_transform])
	for j in a.joints:
		j.queue_free()
	for b in a.dolls:
		b.queue_free()
	a.joints.clear()
	a.dolls.clear()
	a.doll_bones.clear()
	a.body.position = p
	a.collision.set_deferred("disabled",false)
	a.rig.show()
	a.down = 0
	a.label.position = Vector3(0,2.05,0)
	a.blend = 1.0
	print("TOYBOX_RECOVERY id=",a.id," hp=",a.hp," engaged=",a.aggressive," same_rig=true")

func award_drop(a: Dictionary) -> void:
	var key := "arena.0."+str(a.id)
	if claims.has(key) or pending.has(key):
		return
	var e: Dictionary = encounters[a.id]
	var roll := seed_rng.randi_range(0,9999)
	var selected: Variant = null
	for row in e.loot:
		roll -= int(row.weight)
		if roll < 0:
			selected = row.item
			break
	var entry := {"key":key,"item":selected,"credits":int(e.credits)}
	pending[key] = entry
	spawn_drop(entry,a.body.position+Vector3(0,0,-.4))
	print("TOYBOX_DROP key=",key," item=",selected," credits=",entry.credits)

func spawn_drop(entry: Dictionary, pos: Vector3) -> void:
	var n := Node3D.new()
	arena.add_child(n)
	n.position = pos+Vector3(0,.65,0)
	mesh_box(n,Vector3.ZERO,Vector3(.42,.42,.42),Color("#f5c75b"))
	var label := Label3D.new()
	n.add_child(label)
	label.position.y = .65
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.font_size = 34
	label.modulate = Color("#fff29b")
	label.text = "%d credits%s\nE: collect" % [entry.credits,(" + "+str(items[entry.item].name)) if entry.item != null else ""]
	drops.append({"entry":entry,"node":n})

func collect() -> bool:
	for i in range(drops.size()):
		var d: Dictionary = drops[i]
		if d.node.position.distance_to(player.position) < 2.2:
			var e: Dictionary = d.entry
			if not claims.has(e.key):
				claims[e.key] = true
				pending.erase(e.key)
				cash = mini(999999,cash+int(e.credits))
				if e.item != null:
					var count := int(owned.get(e.item,0))
					if count >= int(catalog.inventory.max_copies_per_item):
						cash = mini(999999,cash+int(items[e.item].duplicate_salvage))
					else:
						owned[e.item] = count+1
				play_sound("pickup",-7)
				notify("Collected %d credits%s" % [e.credits,(" + "+str(items[e.item].name)) if e.item != null else ""])
				print("TOYBOX_PICKUP key=",e.key," cash=",cash)
			d.node.queue_free()
			drops.remove_at(i)
			return true
	return false

func fragment_meshes(n: Node, result: Array[MeshInstance3D]) -> void:
	if n is MeshInstance3D:
		result.append(n)
	for c in n.get_children():
		fragment_meshes(c,result)

func fracture_wall() -> void:
	var pos := wall.position
	wall.queue_free()
	wall = null
	var f := FRAG.instantiate() as Node3D
	arena.add_child(f)
	f.position = pos
	var meshes: Array[MeshInstance3D] = []
	fragment_meshes(f,meshes)
	for v in meshes:
		var b := RigidBody3D.new()
		arena.add_child(b)
		b.mass = 2.0
		b.global_transform = v.global_transform
		var visual := MeshInstance3D.new()
		visual.mesh = v.mesh
		b.add_child(visual)
		var c := CollisionShape3D.new()
		c.shape = v.mesh.create_convex_shape()
		b.add_child(c)
		b.apply_central_impulse(Vector3(1.6,2.4,3.4)+Vector3(seed_rng.randf_range(-1,1),0,0))
		chunks.append(b)
	f.queue_free()
	notify("Wall fractured into %d physical chunks" % chunks.size())
	print("TOYBOX_FRACTURE chunks=",chunks.size())

func car_collision(body: Node) -> void:
	if not is_instance_valid(car) or car_contact_cd > 0 or not is_instance_valid(body):
		return
	if body.has_meta("ground") or (body == player and (seated or seat_transition_cd > 0)):
		return
	var speed := planar(car_pre_velocity).length()
	if speed < 2.8:
		return
	car_contact_cd = .35
	call_deferred("apply_car_damage",body,speed)

func apply_car_damage(body: Node,speed: float) -> void:
	if not is_instance_valid(car) or not is_instance_valid(body):
		return
	car_hp = maxi(0,car_hp-int(speed*5))
	crash_count += 1
	camera_kick = .18
	play_sound("car_heavy",-7)
	if car_hp < 80 and is_instance_valid(bumper):
		var pose_world := bumper.global_transform
		var b := RigidBody3D.new()
		arena.add_child(b)
		b.global_transform = pose_world
		b.mass = 3.0
		shape_box(b,Vector3(1.7,.22,.23),Vector3(0,.35,2.3))
		bumper.reparent(b,true)
		b.apply_central_impulse(car.global_basis.z*5+Vector3.UP*2)
		bumper = null
		notify("Bumper detached • vehicle damage %d" % (100-car_hp))
		print("FEEL_BUMPER detached=true")
	if is_instance_valid(wall) and body == wall and wall_hp > 0:
		wall_hp = maxi(0,wall_hp-65)
		if wall_hp == 0:
			fracture_wall()
	print("TOYBOX_CAR_DAMAGE hp=",car_hp," pre_speed=",speed," body=",body.name)

func interact() -> void:
	if not seated and collect():
		return
	if seated:
		for side in [1.0,-1.0]:
			var p := car.position+car.global_basis.x*2.0*float(side)
			p.y = 0
			var query := PhysicsShapeQueryParameters3D.new()
			var capsule := CapsuleShape3D.new()
			capsule.radius = .32
			capsule.height = 1.55
			query.shape = capsule
			query.transform = Transform3D(Basis.IDENTITY,p+Vector3(0,.84,0))
			query.exclude = [car.get_rid(),player.get_rid()]
			if not get_world_3d().direct_space_state.intersect_shape(query,1).is_empty():
				continue
			seated = false
			seat_transition_cd = .35
			player.position = p
			player.collision_layer = 1
			player.collision_mask = 1
			player.velocity = Vector3.ZERO
			actors[0].rig.show()
			actors[0].collision.set_deferred("disabled",false)
			print("FEEL_EXIT side=",side," pos=",p)
			notify("Exited vehicle")
			return
		notify("Exit blocked on both sides")
		print("FEEL_EXIT_BLOCKED")
	elif player.position.distance_to(car.position)<3.2:
		seated = true
		seat_transition_cd = .35
		player.collision_layer = 0
		player.collision_mask = 0
		player.velocity = Vector3.ZERO
		actors[0].rig.hide()
		actors[0].collision.set_deferred("disabled",true)
		print("FEEL_ENTER pos=",car.position," heading=",car.rotation.y)
		notify("Driving • W/S throttle • A/D steer • E exit")

func drive(dt: float,move: Vector3) -> void:
	car_pre_velocity = car.linear_velocity
	var forward := planar(car.global_basis.z).normalized()
	var right := planar(car.global_basis.x).normalized()
	var longitudinal := car.linear_velocity.dot(forward)
	var lateral := car.linear_velocity.dot(right)
	var throttle := move.z
	var brake := Input.is_physical_key_pressed(KEY_SPACE)
	var max_speed := 12.0*maxf(.35,float(car_hp)/100)
	var thrust := 0.0
	if absf(throttle)>.01:
		thrust = throttle*car.mass*5.8*clampf(1-absf(longitudinal)/max_speed,.12,1)
	car.apply_central_force(forward*(thrust-longitudinal*car.mass*(5.5 if brake else (.9 if absf(throttle)<.1 else .22))))
	car.apply_central_force(-right*lateral*car.mass*7.5)
	var desired_yaw := move.x*clampf(longitudinal*.17,-1.35,1.35)
	car.apply_torque(Vector3.UP*(desired_yaw-car.angular_velocity.y)*car.mass*5.5)
	if absf(longitudinal)<.20 and absf(throttle)<.1:
		car.angular_velocity.y = move_toward(car.angular_velocity.y,0,dt*4)
	player.position = car.position
	if trace_mode and tick%6==0:
		print("FEEL_DRIVE tick=",tick," pos=",car.position," yaw=",car.rotation.y," speed=",longitudinal," lateral=",lateral," steer=",move.x," throttle=",move.z," brake=",brake," hp=",car_hp)

func _unhandled_key_input(e: InputEvent) -> void:
	if not e is InputEventKey or not e.pressed or e.echo:
		return
	match e.keycode:
		KEY_ESCAPE: shutdown()
		KEY_I: toggle_shop()
		KEY_T: reset_arena()
		KEY_J: strike(false)
		KEY_K: strike(true)
		KEY_E: interact()
		KEY_V: play_sound("punch",-5)

func shutdown() -> void:
	if quitting:
		return
	quitting = true
	for v in voices:
		v.stop()
		v.stream = null
	audio.clear()
	await get_tree().create_timer(.18).timeout
	get_tree().quit()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		shutdown()

func _physics_process(dt: float) -> void:
	if quitting or actors.is_empty():
		return
	tick += 1
	cooldown = maxf(0,cooldown-dt)
	car_contact_cd = maxf(0,car_contact_cd-dt)
	seat_transition_cd = maxf(0,seat_transition_cd-dt)
	car_pre_velocity = car.linear_velocity
	message_time = maxf(0,message_time-dt)
	var move := Vector3(float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D)),0,float(Input.is_physical_key_pressed(KEY_W))-float(Input.is_physical_key_pressed(KEY_S)))
	var p: Dictionary = actors[0]
	if seated:
		drive(dt,move)
	elif not p.terminal and p.down <= 0:
		var speed := (6.2 if Input.is_physical_key_pressed(KEY_SHIFT) else 4.0)*float(stats.move_speed)/100
		var horizontal := move.normalized()*speed if not shop_open else Vector3.ZERO
		if attack_elapsed >= 0:
			horizontal *= .45
		p.knock = Vector3(p.knock).move_toward(Vector3.ZERO,dt*7)
		player.velocity.x = horizontal.x+Vector3(p.knock).x
		player.velocity.z = horizontal.z+Vector3(p.knock).z
		if not player.is_on_floor():
			player.velocity.y -= 18*dt
		else:
			player.velocity.y = 0
			if Input.is_physical_key_pressed(KEY_SPACE) and not shop_open:
				player.velocity.y = 5
		if move.length()>.1 and attack_elapsed<0:
			p.facing = move.normalized()
		player.move_and_slide()
		pose(p,dt,horizontal.length())
		attack_step(dt)
	for a in actors:
		if a.down > 0:
			sync_doll(a)
			a.down = maxf(0,float(a.down)-dt)
			if a.down <= 0 and not a.terminal:
				recover(a)
			if a.terminal:
				a.down = .01
		if a.is_player:
			continue
		var b: CharacterBody3D = a.body
		a.cd = maxf(0,float(a.cd)-dt)
		a.stagger = maxf(0,float(a.stagger)-dt)
		a.expiry = maxf(0,float(a.expiry)-dt)
		if a.terminal or a.down > 0:
			a.label.text = "DEFEATED" if a.terminal else "Recovering..."
			continue
		var config: Dictionary = archetypes[a.id]
		var delta := planar(player.position-b.position)
		var dist := delta.length()
		var vel := Vector3.ZERO
		if a.aggressive and a.expiry > 0 and dist < float(config.pursuit_m) and player_hp > 0 and not seated:
			a.facing = delta.normalized()
			if a.stagger <= 0:
				if dist > 1.28:
					vel = delta.normalized()*(2.0 if a.id == "toybox.brace" else 3.4)
					a.telegraph = 0.0
				elif a.cd <= 0:
					if a.telegraph <= 0:
						a.telegraph = float(config.telegraph_ms)/1000
						notify(str(config.label)+" winds up!")
					else:
						a.telegraph -= dt
						if a.telegraph <= 0:
							a.cd = float(config.counter_cooldown_ms)/1000
							a.attack_pose = 1.0
							if p.down <= 0 and not p.terminal and not shop_open:
								enemy_hits += 1
								var dmg := maxi(2,(12 if a.id=="toybox.brace" else 8)-int(float(stats.armor)*.25))
								if Input.is_physical_key_pressed(KEY_B):
									dmg = maxi(1,int(dmg*.2))
									play_sound("guard",-7)
								else:
									play_sound("punch",-7)
								damage_actor(p,dmg,delta.normalized(),false)
								print("TOYBOX_CONTACT ",a.id,"->player hp=",player_hp)
			a.label.text = "%s  %d HP%s" % [config.label,a.hp,"  !" if a.telegraph>0 else ""]
		else:
			a.aggressive = false
			a.label.text = "%s  %d HP" % [config.label,a.hp]
		a.knock = Vector3(a.knock).move_toward(Vector3.ZERO,dt*6)
		b.velocity = Vector3(vel.x+Vector3(a.knock).x,b.velocity.y-18*dt if not b.is_on_floor() else 0,vel.z+Vector3(a.knock).z)
		b.move_and_slide()
		pose(a,dt,vel.length())
	for d in drops:
		d.node.rotate_y(dt*1.6)
	var focus := car.position if seated else player.position
	camera_kick = move_toward(camera_kick,0,dt*.8)
	var shake := Vector3(sin(tick*2.1),cos(tick*1.6),0)*camera_kick
	var offset := Vector3(0,5.0,-8.0) if seated else Vector3(0,3.7,-5.8)
	camera.position = camera.position.lerp(focus+offset,minf(1,dt*8))+shake
	camera.look_at(focus+Vector3(0,1,1.25))
	hud.text = "STICKMAN: VANCOUVER   /   0.6C PHYSICS FEEL\nHP %d/%d    Credits %d    Tool: %s\nWASD move • J/K attack • B guard • E collect/drive • I shop • T reset" % [player_hp,int(stats.health),cash,items[equipped.tool].name]
	status_line.text = message if message_time>0 else ("Wall: %d   Vehicle: %d%%   Drops: %d" % [maxi(0,wall_hp),car_hp,drops.size()])
	if seated:
		status_line.text = "%s   |   Speed %.1f m/s   |   Integrity %d%%" % [message if message_time>0 else "Driving",planar(car.linear_velocity).length(),car_hp]
	if player_hp <= 0:
		status_line.text = "Knocked out — T resets the arena"
	if trace_mode and tick%6==0 and not seated:
		print("FEEL_WALK tick=",tick," pos=",player.position," hp=",player_hp," brace=",actors[1].body.position," brace_hp=",actors[1].hp," wall=",wall_hp," car=",car_hp," hits=",hit_count)
	if tick % 180 == 0:
		print("TOYBOX_METRICS attacks=",attack_count," hits=",hit_count," npc_hits=",enemy_hits," cash=",cash," drops=",drops.size()," wall=",wall_hp," car=",car_hp," audio=",audio_starts," fps=",Engine.get_frames_per_second())
	if test_mode:
		run_test()

func check(ok: bool, label: String) -> void:
	if not ok:
		test_fail.append(label)
	print("TOYBOX_TEST ",label,"=",ok)

func run_test() -> void:
	# Only import and basic invariants here. Interactive input gate in CI.
	if tick == 60:
		check(actors[0].sk != null and actors[0].sk.get_bone_count()>=18,"rig_import")
		check(audio.size()==8 and audio.values().all(func(v):return v != null),"audio_loaded")
		check(items.size()==10 and archetypes.size()==3,"authored_catalog")
		check(player.position.is_finite() and car.position.is_finite(),"finite_start")
		print("TOYBOX_RESULT pass=",test_fail.is_empty()," failures=",test_fail)
		get_tree().quit(0 if test_fail.is_empty() else 1)
