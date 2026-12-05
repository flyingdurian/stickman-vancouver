extends "res://toybox.gd"
# ENGINE-009: Rainline Yard, a separate fictional playground composition.
# Preserve the prior scene and its versioned source. New stage, feedback and motion adapter.
var pins: Array[RigidBody3D] = []
var ball: RigidBody3D
var pin_hits: Dictionary = {}
var pin_count := 0
var chain_live := false
var chain_time := 0.0
var total_pins := 0
var best_pins := 0
var top_line: Label
var bottom_line: Label
var help_line: Label
var toast: Label
var health_bar: ProgressBar
var title_panel: PanelContainer
var objective_panel: PanelContainer
var fx: Array[Node3D] = []
var motion: Dictionary = {}
var clips: Dictionary = {}
var motion_names: Array = []
var motion_frames_used: Dictionary = {}
var motion_label := "PROVISIONAL_LEAD"
var last_step := 0
var last_sound_time := 0
var start_msec := 0
var orbit_yaw := 0.0
var previous_camera_pos := Vector3.ZERO
var presentation_ready := false
var launch_count := 0
var ambience_voice: AudioStreamPlayer
var motor_voice: AudioStreamPlayer
var foot_voice: AudioStreamPlayer
var steps: Array[AudioStream] = []
var step_distance := 0.0
var prior_player_pos := Vector3.ZERO
var mix_peak := -200.0
var foot_count := 0
var motor_starts := 0
var chain_records := 0
var separated_fragments: Array[RigidBody3D] = []

func _ready() -> void:
	if FileAccess.file_exists("res://assets/motion_pack.json"):
		motion = read_json("res://assets/motion_pack.json")
		for clip in motion.get("clips",[]):
			clips[clip.id] = clip
		motion_names = motion.get("source_rig",{}).get("joint_names",[])
		if clips.size()==8 and motion_names.size()==18:
			motion_label = "ART-005A"
	super._ready()
	start_msec = Time.get_ticks_msec()
	for child in get_children():
		if child is WorldEnvironment:
			var env: Environment = child.environment
			env.background_color = Color("#7796a6")
			env.ambient_light_color = Color("#b9d2da")
			env.ambient_light_energy = .66
			env.fog_enabled = true
			env.fog_light_color = Color("#7994a4")
			env.fog_density = .012
		if child is DirectionalLight3D:
			child.light_color = Color("#ffdfad")
			child.light_energy = 1.55
			child.rotation_degrees = Vector3(-36,-47,0)
	camera.fov = 58
	hud.hide()
	status_line.hide()
	setup_yard_audio()
	presentation_ready = true
	print("YARD_READY stage=rainline_v1 motion=",motion_label)

func setup_yard_audio() -> void:
	for n in ["step1","step2"]:
		var stream := load("res://audio/"+n+".ogg") as AudioStream
		if stream != null:
			steps.append(stream)
	ambience_voice = AudioStreamPlayer.new()
	add_child(ambience_voice)
	var harbour := load("res://audio/harbour.ogg") as AudioStreamOggVorbis
	if harbour != null:
		harbour.loop = true
		ambience_voice.stream = harbour
		ambience_voice.volume_db = -16
		if not test_mode:
			ambience_voice.play()
	motor_voice = AudioStreamPlayer.new()
	add_child(motor_voice)
	var motor := load("res://audio/motor.ogg") as AudioStreamOggVorbis
	if motor != null:
		motor.loop = true
		motor_voice.stream = motor
	foot_voice = AudioStreamPlayer.new()
	add_child(foot_voice)
	foot_voice.volume_db = -10
	prior_player_pos = player.position
	print("YARD_AUDIO loaded=",steps.size()+int(harbour!=null)+int(motor!=null)," ambience=",ambience_voice.playing)

func update_yard_audio(dt: float) -> void:
	if motor_voice==null:
		return
	if seated:
		if not motor_voice.playing and motor_voice.stream!=null:
			motor_voice.play()
			motor_starts+=1
		var speed := planar(car.linear_velocity).length()
		motor_voice.pitch_scale = lerpf(motor_voice.pitch_scale,1.0+minf(speed*.095,1.0),dt*5)
		motor_voice.volume_db = lerpf(motor_voice.volume_db,-16+minf(speed,8),dt*5)
	elif motor_voice.playing:
		motor_voice.stop()
	if not seated and player.is_on_floor() and actors[0].down<=0 and not shop_open:
		var distance := planar(player.position-prior_player_pos).length()
		if distance<.3:
			step_distance += distance
		if step_distance>=.92 and not steps.is_empty():
			step_distance=0
			foot_voice.stream=steps[foot_count%steps.size()]
			foot_voice.pitch_scale = 1.0+float(foot_count%3)*.035
			foot_voice.play()
			foot_count+=1
	prior_player_pos = player.position
	if trace_mode:
		mix_peak = maxf(mix_peak,AudioServer.get_bus_peak_volume_left_db(0,0))
		if tick%180==0:
			print("YARD_AUDIO_MIX peak_db=",mix_peak," steps=",foot_count," motor_starts=",motor_starts," driver=",AudioServer.get_driver_name())
			mix_peak=-200.0

func shutdown() -> void:
	for v in [ambience_voice,motor_voice,foot_voice]:
		if is_instance_valid(v):
			v.stop()
			v.stream=null
	steps.clear()
	super.shutdown()

func matte_box(p: Vector3, size: Vector3, color: String) -> MeshInstance3D:
	return mesh_box(arena,p,size,Color(color))

func cylinder(parent: Node3D, p: Vector3, rad: float, height: float, color: Color, sides: int = 16) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = rad
	mesh.bottom_radius = rad
	mesh.height = height
	mesh.radial_segments = sides
	var v := MeshInstance3D.new()
	v.mesh = mesh
	v.material_override = mat(color)
	parent.add_child(v)
	v.position = p
	return v

func sign_at(p: Vector3, content: String, size: int, color: Color, billboard: bool = false) -> Label3D:
	var l := Label3D.new()
	arena.add_child(l)
	l.position = p
	l.text = content
	l.font_size = size
	l.pixel_size = .007
	l.outline_size = 5
	l.modulate = color
	l.rotation_degrees.y = 180
	if billboard:
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	return l

func stripe(p: Vector3, length: float, along_z: bool, color: String) -> void:
	matte_box(p,Vector3(.085,.018,length) if along_z else Vector3(length,.018,.085),color)

func warehouse(x: float, z: float, width: float, color: String, words: String) -> void:
	# Original simple industrial modular architecture; not a surveyed building.
	static_box(Vector3(x,2.3,z),Vector3(width,4.6,2.6),Color(color))
	matte_box(Vector3(x,4.67,z),Vector3(width+.3,.2,2.9),"#26343c")
	matte_box(Vector3(x,3.95,z-1.33),Vector3(width,.23,.12),"#d2a46a")
	var door_width := minf(2.5,width-.6)
	matte_box(Vector3(x,1.23,z-1.34),Vector3(door_width,2.46,.08),"#344953")
	for i in range(10):
		matte_box(Vector3(x,.17+float(i)*.23,z-1.40),Vector3(door_width,.038,.035),"#687c80")
	for off in [-1.0,1.0]:
		var xx := x+float(off)*width*.31
		matte_box(Vector3(xx,3.18,z-1.39),Vector3(width*.24,.8,.11),"#192f3a")
		matte_box(Vector3(xx,3.18,z-1.46),Vector3(width*.19,.62,.025),"#91b6b9")
		matte_box(Vector3(xx,3.18,z-1.49),Vector3(.05,.7,.035),"#384d55")
	sign_at(Vector3(x,3.87,z-1.5),words,43,Color("#fff1d1"))
	for off in [-1.0,1.0]:
		matte_box(Vector3(x+float(off)*(width*.5-.13),2.2,z-1.38),Vector3(.18,4.4,.18),"#53676b")

func build_yard() -> void:
	pins.clear()
	separated_fragments.clear()
	pin_hits.clear()
	pin_count = 0
	chain_live = false
	chain_time = 0.0
	fx.clear()
	static_box(Vector3(0,-.25,0),Vector3(30,.5,30),Color("#394d54")).set_meta("ground",true)
	# Contrasting surfaces and real curb boundaries. All decoration stays noncolliding.
	matte_box(Vector3(0,.009,-.7),Vector3(6.5,.018,7.4),"#55696a")
	for z in range(-13,14,2):
		stripe(Vector3(-10,.019,z),1.1,true,"#7b8f8d")
		stripe(Vector3(10,.019,z),1.1,true,"#7b8f8d")
	for x in range(-10,11,2):
		matte_box(Vector3(x,.023,-9.4),Vector3(1.15,.028,.15),"#ddbc75")
	for side in [-1.0,1.0]:
		static_box(Vector3(12*float(side),.43,0),Vector3(.35,.86,28),Color("#34434b"))
		for z in range(-12,13,3):
			matte_box(Vector3(12*float(side),.95,z),Vector3(.16,.46,.16),"#c69a55")
			matte_box(Vector3(12*float(side),1.10,z),Vector3(.24,.08,.24),"#f6d39b")
	for z in [-13,13]:
		static_box(Vector3(0,.45,z),Vector3(24,.9,.35),Color("#394c55"))
	# Sparring ring: inset circular mat, ring outlines, floor markings.
	cylinder(arena,Vector3(0,.022,-.6),3.15,.035,Color("#263e47"),48)
	cylinder(arena,Vector3(0,.043,-.6),2.96,.02,Color("#44696b"),48)
	cylinder(arena,Vector3(0,.057,-.6),1.05,.012,Color("#578181"),48)
	for x in [-3.25,3.25]:
		for z in [-3.9,2.7]:
			matte_box(Vector3(x,.04,z),Vector3(.60,.03,.18),"#e9b861")
	sign_at(Vector3(0,2.9,3.15),"01   /   SPAR",40,Color("#f1d096"))
	# Chain lane and separate vehicle lane are readable on the ground.
	for x in [-8.3,-3.6,4.9,9.2]:
		stripe(Vector3(x,.03,1.2),14.0,true,"#d8ae68")
	for z in range(-6,7,2):
		matte_box(Vector3(7,.026,z),Vector3(.13,.03,.85),"#b3b8a4")
	for x in range(5,10):
		matte_box(Vector3(x,.028,4.1),Vector3(.45,.028,.16),"#e2ad54")
	sign_at(Vector3(7,3.0,6.1),"03   /   CRASH",44,Color("#ffcc83"))
	sign_at(Vector3(-6,2.7,5.8),"02   /   CHAIN REACTION",39,Color("#f1d096"))
	# Warehouse elevation, lit windows, cargo details, waterfront silhouette.
	warehouse(-8.3,11.4,5.8,"#4b7478","RAINLINE")
	warehouse(-1.8,11.4,6.2,"#765e50","WORKSHOP")
	warehouse(5.5,11.4,6.6,"#42606a","MOTOR POOL")
	for x in [-11.0,11.0]:
		cylinder(arena,Vector3(x,1.85,4.0),.07,3.7,Color("#273c47"))
		matte_box(Vector3(x,3.75,3.6),Vector3(.7,.10,.85),"#253741")
		var lamp := matte_box(Vector3(x,3.68,3.6),Vector3(.55,.07,.62),"#ffd397")
		var emissive := mat(Color("#ffd397"))
		emissive.emission_enabled = true
		emissive.emission = Color("#ffcc88")
		emissive.emission_energy_multiplier = .7
		lamp.material_override = emissive
	for x in [-10.7,10.8]:
		for z in [-6.7,7.5]:
			cylinder(arena,Vector3(x,.45,z),.16,.90,Color("#a0a8a0"),12)
			cylinder(arena,Vector3(x,.62,z),.17,.19,Color("#e4b05c"),12)
	for i in range(7):
		var x := -24.0+float(i)*8.0
		var h := 6.0+float((i*7)%5)*1.6
		matte_box(Vector3(x,h*.5,22),Vector3(5.4,h,6),"#627b87")
		for row in range(1,int(h)):
			for col in [-1.4,1.4]:
				matte_box(Vector3(x+float(col),float(row),18.94),Vector3(.66,.25,.08),"#91a7ad")
	# Low poly mountain silhouettes behind skyline, not a geographic reconstruction.
	for i in range(5):
		var m := MeshInstance3D.new()
		var cone := CylinderMesh.new()
		cone.top_radius = 0
		cone.bottom_radius = 12
		cone.height = 16+float(i%3)*4
		cone.radial_segments = 5
		m.mesh = cone
		m.material_override = mat(Color("#708591"))
		arena.add_child(m)
		m.position = Vector3(-30+float(i)*15,4,43)
	batch_stage_boxes()

func batch_stage_boxes() -> void:
	# Static visual boxes only; collision-bearing scene nodes and moving props unchanged.
	var groups: Dictionary = {}
	var materials: Dictionary = {}
	for n in arena.get_children():
		if not n is MeshInstance3D or not n.mesh is BoxMesh or not n.material_override is StandardMaterial3D:
			continue
		var v: MeshInstance3D = n
		var m: StandardMaterial3D = v.material_override
		var key := str(m.albedo_color)+"/"+str(m.emission_enabled)
		if not groups.has(key):
			groups[key] = []
			materials[key] = m
		groups[key].append(Transform3D(v.basis*Basis.from_scale(v.mesh.size),v.position))
		arena.remove_child(v)
		v.queue_free()
	for key in groups:
		var mesh := BoxMesh.new()
		mesh.size = Vector3.ONE
		var mult := MultiMesh.new()
		mult.transform_format = MultiMesh.TRANSFORM_3D
		mult.mesh = mesh
		mult.instance_count = groups[key].size()
		for i in range(groups[key].size()):
			mult.set_instance_transform(i,groups[key][i])
		var node := MultiMeshInstance3D.new()
		node.multimesh = mult
		node.material_override = materials[key]
		arena.add_child(node)
	print("YARD_BATCH groups=",groups.size())

func build_chain_lane() -> void:
	# A real heavy ball and ten independent pins. No scripted pin falls.
	ball = RigidBody3D.new()
	arena.add_child(ball)
	ball.position = Vector3(-6,.57,-2.1)
	ball.mass = 3.4
	ball.linear_damp = .22
	ball.angular_damp = .22
	ball.continuous_cd = true
	ball.contact_monitor = true
	ball.max_contacts_reported = 8
	ball.set_meta("yard_ball",true)
	var bm := PhysicsMaterial.new()
	bm.friction = .3
	bm.bounce = .10
	ball.physics_material_override = bm
	var c := CollisionShape3D.new()
	var sp := SphereShape3D.new()
	sp.radius = .55
	c.shape = sp
	ball.add_child(c)
	var v := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = .55
	sm.height = 1.1
	sm.radial_segments = 24
	sm.rings = 12
	v.mesh = sm
	v.material_override = mat(Color("#e7a747"))
	ball.add_child(v)
	for p in [Vector3(.15,.42,-.20),Vector3(-.15,.42,-.20),Vector3(0,.50,.10)]:
		var hole := SphereMesh.new()
		hole.radius = .075
		hole.height = .15
		var dot := MeshInstance3D.new()
		dot.mesh = hole
		dot.material_override = mat(Color("#3b4649"))
		ball.add_child(dot)
		dot.position = p
	ball.body_entered.connect(ball_contact)
	for row in range(4):
		for col in range(row+1):
			var p := Vector3(-6+(float(col)-float(row)*.5)*.42,.46,.85+float(row)*.44)
			var b := RigidBody3D.new()
			arena.add_child(b)
			b.position = p
			b.mass = .48
			var pin_material := PhysicsMaterial.new()
			pin_material.friction = .28
			pin_material.bounce = .12
			b.physics_material_override = pin_material
			b.linear_damp = .13
			b.angular_damp = .18
			b.contact_monitor = true
			b.max_contacts_reported = 5
			b.set_meta("yard_pin",true)
			var cc := CollisionShape3D.new()
			var cap := CylinderShape3D.new()
			cap.radius = .17
			cap.height = .92
			cc.shape = cap
			b.add_child(cc)
			cylinder(b,Vector3(0,-.04,0),.18,.66,Color("#f1e4c8"))
			cylinder(b,Vector3(0,.27,0),.12,.14,Color("#d56c50"))
			cylinder(b,Vector3(0,.37,0),.13,.12,Color("#ede3c9"))
			pins.append(b)
	# Side rail catchers keep the lane readable.
	for x in [-8.1,-3.9]:
		static_box(Vector3(x,.15,1.5),Vector3(.18,.30,6.8),Color("#657e80"))
	for x in [-8.8,-3.2]:
		for y in range(2):
			var b := rigid_box(Vector3(x,.42+float(y)*.84,6.8),Vector3(.82,.82,.82),Color("#8b6b47"),4.5)
			for off in [-.30,.30]:
				mesh_box(b,Vector3(float(off),0,-.42),Vector3(.075,.82,.035),Color("#cfa56d"))
			mesh_box(b,Vector3(0,.26,-.445),Vector3(.82,.09,.025),Color("#b48b5a"))

func ball_contact(body: Node) -> void:
	if not is_instance_valid(body):
		return
	if body.has_meta("yard_pin"):
		print("YARD_BALL_CONTACT pin=",body.get_instance_id()," speed=",ball.linear_velocity.length())
		play_sound("wood",-11)

func try_contact(tip: Vector3) -> bool:
	if is_instance_valid(ball):
		var query := PhysicsShapeQueryParameters3D.new()
		var sp := SphereShape3D.new()
		sp.radius = .40 if attack_heavy else .32
		query.shape = sp
		query.transform = Transform3D(Basis.IDENTITY,tip)
		query.exclude = [player.get_rid()]
		for row in get_world_3d().direct_space_state.intersect_shape(query,16):
			if row.collider == ball:
				var ray := PhysicsRayQueryParameters3D.create(player.position+Vector3(0,.8,0),tip)
				ray.exclude = [player.get_rid()]
				var obs := get_world_3d().direct_space_state.intersect_ray(ray)
				if not obs.is_empty() and obs.collider != ball:
					continue
				var radial := planar(ball.position-player.position).normalized()
				var direction := (Vector3(actors[0].facing)*.92+radial*.08).normalized()
				ball.apply_central_impulse(direction*(30.0 if attack_heavy else 12.0)+Vector3.UP*.6)
				chain_live = true
				chain_time = 6.0
				launch_count += 1
				camera_kick = .13
				impact_mark(tip,attack_heavy)
				play_sound("toy",-4)
				notify("ROLLING! Watch the pins.")
				print("YARD_LAUNCH heavy=",attack_heavy," ball=",ball.position," impulse=",30 if attack_heavy else 12)
				return true
	return super.try_contact(tip)

func panel_style(bg: Color, border: Color) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(1)
	s.set_corner_radius_all(9)
	s.content_margin_left = 14
	s.content_margin_right = 14
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	return s

func text_line(parent: Control, value: String, size: int, tint: Color) -> Label:
	var l := Label.new()
	parent.add_child(l)
	l.text = value
	l.add_theme_font_size_override("font_size",size)
	l.add_theme_color_override("font_color",tint)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

func make_ui() -> void:
	super.make_ui()
	var layer: CanvasLayer = hud.get_parent()
	title_panel = PanelContainer.new()
	layer.add_child(title_panel)
	title_panel.position = Vector2(18,16)
	title_panel.add_theme_stylebox_override("panel",panel_style(Color("#23333de9"),Color("#668c90")))
	var v := VBoxContainer.new()
	title_panel.add_child(v)
	v.add_theme_constant_override("separation",2)
	text_line(v,"STICKMAN  /  VANCOUVER",17,Color("#e4ba7b"))
	text_line(v,"RAINLINE YARD",30,Color("#f7e8cb"))
	top_line = text_line(v,"",16,Color("#d0e0dd"))
	health_bar = ProgressBar.new()
	v.add_child(health_bar)
	health_bar.show_percentage = false
	health_bar.custom_minimum_size = Vector2(270,6)
	health_bar.add_theme_stylebox_override("background",panel_style(Color("#253a45"),Color("#253a45")))
	health_bar.add_theme_stylebox_override("fill",panel_style(Color("#73c1a1"),Color("#73c1a1")))
	objective_panel = PanelContainer.new()
	layer.add_child(objective_panel)
	objective_panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	objective_panel.offset_left = -290
	objective_panel.offset_right = -18
	objective_panel.offset_top = 16
	objective_panel.add_theme_stylebox_override("panel",panel_style(Color("#23333de9"),Color("#668c90")))
	var ov := VBoxContainer.new()
	objective_panel.add_child(ov)
	text_line(ov,"FREE PLAY  /  THREE TOYS",15,Color("#e4ba7b"))
	help_line = text_line(ov,"",15,Color("#e4e8df"))
	toast = text_line(ov,"",14,Color("#ffcf83"))
	var footer := PanelContainer.new()
	layer.add_child(footer)
	footer.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	footer.offset_left = 18
	footer.offset_right = -18
	footer.offset_top = -76
	footer.offset_bottom = -16
	footer.add_theme_stylebox_override("panel",panel_style(Color("#23333deb"),Color("#668c90")))
	var foot := VBoxContainer.new()
	footer.add_child(foot)
	bottom_line = text_line(foot,"",20,Color("#f7e8cb"))
	text_line(foot,"WASD move  •  J light  •  K heavy  •  B guard  •  E interact  •  I gear  •  T reset",15,Color("#c1d1d0"))
	shop.position = Vector2(22,170)
	shop.add_theme_stylebox_override("panel",panel_style(Color("#23333df2"),Color("#668c90")))
	shop.move_to_front()

func q_from(v: Array) -> Quaternion:
	return Quaternion(float(v[0]),float(v[1]),float(v[2]),float(v[3])).normalized()

func v_from(v: Array) -> Vector3:
	return Vector3(float(v[0]),float(v[1]),float(v[2]))

func sample_clip(a: Dictionary, clip_id: String, t: float, alpha: float) -> void:
	var sk: Skeleton3D = a.sk
	var clip: Dictionary = clips[clip_id]
	var frames: Array = clip.frames
	var duration := float(clip.duration_s)
	t = fposmod(t,duration) if clip.loop else clampf(t,0,duration)
	var hi := 1
	while hi<frames.size()-1 and float(frames[hi].t)<t:
		hi += 1
	var lo := hi-1
	var left: Dictionary = frames[lo]
	var right: Dictionary = frames[hi]
	var w := clampf((t-float(left.t))/maxf(.0001,float(right.t)-float(left.t)),0,1)
	for k in range(motion_names.size()):
		var id := sk.find_bone(str(motion_names[k]))
		if id<0:
			continue
		var q := q_from(left.q[k]).slerp(q_from(right.q[k]),w)
		# The source rest rotations are identity; Godot local pose uses absolute locals.
		sk.set_bone_pose_rotation(id,sk.get_bone_pose_rotation(id).slerp(q,alpha))
		if motion_names[k]=="pelvis":
			var p := v_from(left.p).lerp(v_from(right.p),w)
			sk.set_bone_pose_position(id,sk.get_bone_pose_position(id).lerp(p,alpha))
	sk.force_update_all_bone_transforms()
	motion_frames_used[clip_id] = int(motion_frames_used.get(clip_id,0))+1

func pose(a: Dictionary, dt: float, speed: float) -> void:
	if clips.size()!=8 or a.sk==null or a.down>0:
		super.pose(a,dt,speed)
		return
	var sk: Skeleton3D = a.sk
	var f: Vector3 = a.facing
	var desired := atan2(f.x,f.z)
	a.rig.rotation.y = lerp_angle(a.rig.rotation.y,desired,minf(1,dt*20.0)) if dt>0 else a.rig.rotation.y
	var id := "ready_loose"
	if a.aggressive or (bool(a.is_player) and Input.is_physical_key_pressed(KEY_B)):
		id = "ready_guard"
	var t := float(a.get("motion_time",0.0))
	var playback := 1.0
	if speed>.15:
		id = "run" if speed>2.4 else "walk"
		playback = clampf(speed/(3.1 if id=="run" else 1.35),.5,1.65)
	if a.get("motion_id","")!=id:
		t=0
	t += dt*playback
	a.motion_id = id
	a.motion_time = t
	var alpha := minf(1,dt*16.0)
	if bool(a.is_player) and attack_elapsed>=0:
		id = "heavy_swing" if attack_heavy else "light_swing"
		t = attack_elapsed*float(stats.attack_rate)/100.0
		alpha = 1.0
		a.rig.rotation.y = desired
	elif not bool(a.is_player) and float(a.attack_pose)>0:
		id = "light_swing"
		t = (1.0-float(a.attack_pose))*.385
		a.attack_pose = maxf(0,float(a.attack_pose)-dt/0.385)
		alpha = 1.0
	elif float(a.stagger)>0 and Vector3(a.knock).length()>.1:
		id = "stagger"
		t = clampf(.21-float(a.stagger),0,.56)
		alpha = maxf(.35,alpha)
	sample_clip(a,id,t,alpha)
	if float(a.blend)>0:
		a.blend = maxf(0,float(a.blend)-dt*2.8)
		for row in a.recover_poses:
			sk.set_bone_global_pose_override(int(row[0]),sk.global_transform.affine_inverse()*row[1],float(a.blend),true)
		if a.blend<=0:
			sk.clear_bones_global_pose_override()
			a.recover_poses.clear()
	sk.force_update_all_bone_transforms()

func hand_tip(a: Dictionary) -> Vector3:
	var sk: Skeleton3D = a.sk
	var id := sk.find_bone("hand_R")
	if id<0:
		return super.hand_tip(a)
	var pose_world := sk.global_transform*sk.get_bone_global_pose(id)
	return pose_world*Vector3(0,0,.27)

func attack_step(dt: float) -> void:
	if seated or shop_open or player_hp<=0 or actors[0].down>0:
		attack_elapsed=-1.0
		attack_buffer=0
		actors[0].attack_pose=0.0
		return
	if attack_elapsed<0 and attack_buffer>0 and cooldown<=0:
		attack_elapsed=0
		attack_heavy=buffered_heavy
		attack_buffer=0
		attack_count+=1
		strike_done=false
		previous_tip=hand_tip(actors[0])
		print("FEEL_SWING start=",tick," heavy=",attack_heavy)
	attack_buffer=maxf(0,attack_buffer-dt)
	if attack_elapsed<0:
		return
	attack_elapsed+=dt
	var clip: Dictionary = clips["heavy_swing" if attack_heavy else "light_swing"]
	var phase := attack_elapsed*float(stats.attack_rate)/100.0
	var start := float(clip.markers_s.contact_start)
	var end := float(clip.markers_s.contact_end)
	pose(actors[0],0,0)
	var tip := hand_tip(actors[0])
	if phase>=start and phase<=end and not strike_done:
		for n in range(7):
			if try_contact(previous_tip.lerp(tip,float(n)/6)):
				strike_done=true
				break
	previous_tip=tip
	if phase>=float(clip.duration_s):
		if not strike_done:
			whiff_count+=1
			print("FEEL_WHIFF tick=",tick)
			notify("Miss — step closer and face your target")
		attack_elapsed=-1.0
		cooldown=.025
		actors[0].attack_pose=0.0

func impact_mark(p: Vector3, heavy: bool) -> void:
	super.impact_mark(p,heavy)
	if fx.size()>32:
		return
	for i in range(8 if heavy else 4):
		var shard := mesh_box(arena,p,Vector3(.065,.065,.16),Color("#ffe3a0"))
		shard.rotation.y = float(i)*TAU/8
		fx.append(shard)
		var d := Vector3(cos(float(i)*TAU/8),.35+float(i%3)*.12,sin(float(i)*TAU/8))
		var tw := shard.create_tween()
		tw.tween_property(shard,"position",p+d*(.75 if heavy else .43),.23)
		tw.parallel().tween_property(shard,"scale",Vector3.ZERO,.28)
		tw.tween_callback(func():
			fx.erase(shard)
			if is_instance_valid(shard):
				shard.queue_free())

func _physics_process(dt: float) -> void:
	if not actors.is_empty():
		actors[0].stagger = maxf(0,float(actors[0].stagger)-dt)
	super._physics_process(dt)
	if not presentation_ready or quitting or actors.is_empty():
		return
	update_yard_audio(dt)
	for b in separated_fragments.duplicate():
		if not is_instance_valid(b):
			separated_fragments.erase(b)
		elif b.position.distance_to(car.position)>3.5:
			b.remove_collision_exception_with(car)
			car.remove_collision_exception_with(b)
			separated_fragments.erase(b)
	var count := 0
	if chain_live:
		chain_time = maxf(0,chain_time-dt)
		for b in pins:
			if not is_instance_valid(b):
				continue
			if absf(b.global_basis.y.normalized().dot(Vector3.UP))<.62:
				if not pin_hits.has(b.get_instance_id()):
					pin_hits[b.get_instance_id()] = true
					total_pins += 1
					play_sound("wood",-13)
			if pin_hits.has(b.get_instance_id()):
				count += 1
		if count>pin_count:
			pin_count = count
			best_pins = maxi(best_pins,pin_count)
			notify("%d / 10 pins knocked down" % count)
			print("YARD_CHAIN pins=",count," tick=",tick," ball_pos=",ball.position)
		if chain_time<=0:
			chain_live = false
			chain_records += 1
			print("YARD_CHAIN_END pins=",pin_count)
	health_bar.max_value = float(stats.health)
	health_bar.value = float(player_hp)
	top_line.text = "%d HP    •    %d credits   /   %s" % [player_hp,cash,items[equipped.tool].name]
	help_line.text = "01  SPAR  •  centre ring\n02  BOWL  •  right lane    %d/10\n03  CRASH •  left lane     %d%%" % [pin_count,car_hp]
	toast.text = "Chain score: %d  /  best run: %d" % [total_pins,best_pins]
	bottom_line.text = message if message_time>0 else ("Heavy swing the gold ball • knock over the pins" if player.position.x < -3.4 else ("W/S throttle • A/D steer • Space brake • E exit" if seated else "Choose a toy. No missions. T restores the yard."))
	if seated:
		bottom_line.text = "SEDAN   /   %.0f km/h    •    %d%% integrity    •    E exit" % [planar(car.linear_velocity).length()*3.6,car_hp]
	# Real render/physics trace for measuring the sequence; no state injection.
	if trace_mode and tick%180==0:
		print("YARD_MOTION ",motion_frames_used)
	if trace_mode and tick%30==0:
		print("YARD_TRACE tick=",tick," player=",player.position," ball=",ball.position," ball_speed=",ball.linear_velocity.length()," pins=",pin_count," fps=",Engine.get_frames_per_second())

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
	build_yard()
	actors.append(make_actor(Vector3(0,0,-3.4),"player",true))
	player = actors[0].body
	actors.append(make_actor(Vector3(0,0,-.5),"toybox.brace",false))
	actors.append(make_actor(Vector3(-2.5,0,3.8),"toybox.rebound",false))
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
	build_chain_lane()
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
	camera.position = player.position + Vector3(0,3.2,-4.8)
	camera.look_at(player.position+Vector3(0,1,1.4))
	notify("Three ways to play: spar, bowl, or crash.")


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
		if is_instance_valid(car) and v.global_position.distance_to(car.position)<3.5:
			b.add_collision_exception_with(car)
			car.add_collision_exception_with(b)
			separated_fragments.append(b)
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
		# Detached own bumper must not overlap-collide with its source chassis.
		b.add_collision_exception_with(car)
		car.add_collision_exception_with(b)
		b.set_meta("own_bumper",true)
		shape_box(b,Vector3(1.7,.22,.23),Vector3(0,.35,2.3))
		bumper.reparent(b,true)
		b.linear_velocity = car.linear_velocity + car.global_basis.z*2.0 + Vector3.UP*1.4
		bumper = null
		notify("Bumper detached • vehicle damage %d" % (100-car_hp))
		print("FEEL_BUMPER detached=true")
	if is_instance_valid(wall) and body == wall and wall_hp > 0:
		wall_hp = maxi(0,wall_hp-65)
		if wall_hp == 0:
			fracture_wall()
	print("TOYBOX_CAR_DAMAGE hp=",car_hp," pre_speed=",speed," body=",body.name)

