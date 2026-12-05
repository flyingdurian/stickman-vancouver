extends "res://yard05.gd"
# ENGINE-013 integration: source-pinned specialist deliveries; runtime validation required.
# Do not present this scene as the major milestone or final creative candidate.
const Condition=preload("res://yard06_condition.gd")
var wreck=Condition.new()
var walk_command:=Vector3.ZERO
var failure_reported:=false
var art8:Dictionary={}
var art9:Dictionary={}
var gp4:Dictionary={}
var sim6:Dictionary={}
var component_state:Dictionary={}
var detached_components:Dictionary={}
var vehicle_body_shape:CollisionShape3D
var visual_look:="stylized"
var new_cues:Dictionary={}
var cue_serial:=0

func _ready() -> void:
	art8=read_json("res://assets/sedan_wreckage_map.json")
	art9=read_json("res://assets/ART-009_action_map.json")
	gp4=read_json("res://assets/gp004_rules.json")
	sim6=read_json("res://assets/sim006_policies.json")
	super._ready()
	for clip in read_json("res://assets/ART-009_motion.json").get("clips",[]):
		clips[clip.id]=clip
	print("RY06_DELIVERIES art8=",art8.get("version","missing")," art9=",art9.get("version","missing")," gp4=",gp4.get("version","missing")," sim6=",sim6.get("asset_version","missing")," clips=",clips.size())
	load_new_audio()
	for label in title_panel.find_children("*","Label",true,false):
		if label.text=="RAINLINE YARD 05":
			label.text="RAINLINE YARD 06"

func reset_arena() -> void:
	wreck.reset()
	walk_command=Vector3.ZERO
	failure_reported=false
	component_state.clear()
	detached_components.clear()
	cue_serial=0
	super.reset_arena()
	for child in car.get_children():
		if child is CollisionShape3D and child.shape is BoxShape3D:
			vehicle_body_shape=child
			vehicle_body_shape.shape=child.shape.duplicate()
		elif child is Label3D:
			child.font_size=19
			child.outline_size=4
			child.text="E • Sedan"

# Preserve canonical pivots; exclude legacy glass at every stage.
func setup_modular_car() -> void:
	if art8.is_empty():
		super.setup_modular_car()
		return
	for side in ["side_L","side_R"]:
		var exclude:Array=art8.regions[side].exclude_ART007_nodes
		for record in vehicle_map.regions[side].stages.values():
			var retained:Array=[]
			for row in record.nodes:
				if not row.node in exclude:
					retained.append(row)
			record.nodes=retained
	for component in art8.glass:
		hide_original_nodes(art8.glass[component].hide_source_nodes)
	for component in art8.wheels:
		hide_original_nodes(art8.wheels[component].hide_source_nodes)
	hide_original_nodes(art8.regions.roof.hide_source_nodes)
	super.setup_modular_car()
	for component in art8.glass:
		set_independent_component(component,art8.glass[component],0)
	for component in art8.wheels:
		set_independent_component(component,art8.wheels[component],0)
	set_independent_component("roof",art8.regions.roof,0)
	for key in art8.detachment_groups:
		vehicle_map.detachment_groups[key]=art8.detachment_groups[key]

func hide_original_nodes(names:Array) -> void:
	for name_id in names:
		var node:=source_node(str(name_id))
		if is_instance_valid(node):
			node.hide()

func set_independent_component(key:String,record:Dictionary,stage:int) -> void:
	if detached_components.has(key) or int(component_state.get(key,-1))>=stage:
		return
	var old:=int(component_state.get(key,-1))
	if not record.stages.has(str(stage)):
		push_error("RY06 missing stage "+key+" "+str(stage))
		return
	install_module(key,record.stages[str(stage)])
	component_state[key]=stage
	if old>=0:
		print("RY06_COMPONENT id=",key," before=",old," after=",stage," tick=",tick)
		if art8.glass.has(key):
			play_new("glass_shatter" if stage==2 else "glass_crack")
		elif art8.wheels.has(key):
			play_new("buckle_severe" if stage==2 else "buckle_moderate")

func detach_component(key:String,dir:Vector3) -> void:
	if detached_components.has(key) or not art8.detachment_groups.has(key) or part_debris.size()>=32:
		return
	var ids:Array=art8.detachment_groups[key]
	var live:Array=[]
	for node_id in ids:
		if module_records.has(node_id):
			var record:Dictionary=module_records[node_id]
			if is_instance_valid(record.node) and not lost_parts.has(node_id):
				live.append(node_id)
	if live.is_empty():
		return
	var first:Node3D=module_records[live[0]].node
	var body:=RigidBody3D.new()
	arena.add_child(body)
	body.name="WreckPart_"+key
	body.mass=8.0 if key.begins_with("wheel") else (5.0 if key.begins_with("door") else (3.0 if "hood" in key or "trunk" in key or "bumper" in key else .6))
	body.global_transform=Transform3D(first.global_basis.orthonormalized(),first.global_position)
	var count:=0
	for node_id in live:
		var record:Dictionary=module_records[node_id]
		var node:Node3D=record.node
		var proxy=record.row.detached_proxy
		if proxy!=null:
			var local_transform:=body.global_transform.affine_inverse()*node.global_transform
			var shape:=BoxShape3D.new()
			shape.size=v_from(proxy.size_m).abs().max(Vector3.ONE*.025)
			var collision:=CollisionShape3D.new()
			collision.shape=shape
			body.add_child(collision)
			collision.transform=local_transform*Transform3D(Basis.IDENTITY,v_from(proxy.center_m))
			count+=1
		module_nodes[record.region].erase(node)
		node.reparent(body,true)
		lost_parts[node_id]=true
	# Reserve future descendants even when they are absent in the current mesh.
	for node_id in ids:
		lost_parts[node_id]=true
	if key.begins_with("door"):
		detached_components[key.replace("door","side_window")]=true
	detached_components[key]=true
	if count==0:
		shape_box(body,Vector3(.12,.12,.12))
	body.add_collision_exception_with(car)
	car.add_collision_exception_with(body)
	separated_fragments.append(body)
	body.linear_velocity=car.linear_velocity+dir*1.8+Vector3.UP*1.1
	body.angular_velocity=Vector3(.8,1.2,.5)
	part_debris.append(body)
	print("RY06_DETACH component=",key," body=",body.name," tick=",tick," shapes=",count)
	print("RY04_DETACH part=",key," count=",part_debris.size())
	if key.begins_with("door"):
		play_new("detach_door")
	elif key.begins_with("wheel"):
		play_new("detach_wheel")
	elif "hood" in key or "trunk" in key:
		play_new("detach_hood")
	else:
		play_new("buckle_moderate")

func region_deform(point:Vector3,dv:float,hard:bool) -> void:
	var local:=car.to_local(point)
	var local_n:=car.global_basis.inverse()*impact_normal
	var side_contact:=absf(local_n.x)>absf(local_n.z)*1.15 and absf(local.x)>.70
	var region: String=("side_L" if local.x>0 else "side_R") if side_contact else ("front" if local.z>1.25 else ("rear" if local.z< -1.25 else ("side_L" if local.x>0 else "side_R")))
	var event:Dictionary=wreck.impact(region,dv,hard,side_contact,car_hp)
	if event.is_empty():
		return
	var stage:=int(event.stage)
	var score:=float(event.after)
	stage_points[region]=minf(score,1.0)
	if stage>int(last_stage.get(region,0)):
		if stage>=3:
			hide_original_nodes(art8.regions[region].hide_source_nodes)
			install_module(region,art8.regions[region].stages[str(stage)])
		else:
			install_module(region,vehicle_map.regions[region].stages[str(stage)])
		last_stage[region]=stage
		print("RY04_STAGE region=",region," stage=",stage," score=",score)
		print("RY03_DEFORM region=",region," stage=",stage," amount=",score)
		play_new("buckle_terminal" if stage==5 else ("buckle_severe" if stage>=3 else "buckle_moderate"))
	var dir:=planar(point-car.position).normalized()
	var side:="L" if local.x>0 else "R"
	var end:="front" if local.z>=0 else "rear"
	var glass_stage:=2 if score>=1.35 or (hard and dv>=5.5) else (1 if score>=.45 else 0)
	if region=="front" or region=="rear":
		var glass:="windshield" if region=="front" else "rear_window"
		set_independent_component(glass,art8.glass[glass],glass_stage)
		for wheel_side in ["L","R"]:
			var wheel:="wheel_"+region+"_"+wheel_side
			var wstage:=2 if score>=2.05 else (1 if score>=.82 else 0)
			set_independent_component(wheel,art8.wheels[wheel],wstage)
		if stage>=1 and dv>2:
			detach_component(("headlamp_" if region=="front" else "taillamp_")+side,dir)
		if stage>=2:
			detach_component(region+"_bumper",dir)
		if stage>=3:
			detach_component("front_hood" if region=="front" else "rear_trunk_lid",dir)
		if stage>=5:
			detach_component(("headlamp_" if region=="front" else "taillamp_")+("R" if side=="L" else "L"),dir)
	else:
		var side_glass:="side_window_"+end+"_"+side
		set_independent_component(side_glass,art8.glass[side_glass],glass_stage)
		var wheel:="wheel_"+end+"_"+side
		set_independent_component(wheel,art8.wheels[wheel],2 if score>=1.75 else (1 if score>=.72 else 0))
		if stage>=1 and dv>1.1:
			detach_component("mirror_"+side,dir)
		if stage>=3:
			detach_component("door_"+end+"_"+side,dir)
		if stage>=4:
			detach_component("wheel_"+end+"_"+side,dir)
		if stage>=5:
			detach_component("door_"+("rear" if end=="front" else "front")+"_"+side,dir)
	var maximum:=maxf(maxf(float(wreck.crush.front),float(wreck.crush.rear)),maxf(float(wreck.crush.side_L),float(wreck.crush.side_R)))
	if maximum>=2.05:
		set_independent_component("roof",art8.regions.roof,mini(5,stage if stage>=4 else 4))
	elif maximum>=1.35:
		set_independent_component("roof",art8.regions.roof,3)
	# Actual body proxy follows longitudinal and lateral crush; keep conservative floor support.
	if is_instance_valid(vehicle_body_shape):
		var shape:BoxShape3D=vehicle_body_shape.shape
		var front_loss:=minf(.85,maxf(0,float(wreck.crush.front)-.82)*.34)
		var rear_loss:=minf(.80,maxf(0,float(wreck.crush.rear)-.82)*.32)
		var left_loss:=minf(.30,maxf(0,float(wreck.crush.side_L)-.82)*.12)
		var right_loss:=minf(.30,maxf(0,float(wreck.crush.side_R)-.82)*.12)
		shape.set_deferred("size",Vector3(1.9-left_loss-right_loss,1.1,4.4-front_loss-rear_loss))
		vehicle_body_shape.set_deferred("position",Vector3((right_loss-left_loss)*.5,0,(rear_loss-front_loss)*.5))
	print("RY04_DAMAGE region=",region," score=",score," stage=",stage," point=",local," dv=",dv)
	print("RY06_CRUSH serial=",event.serial," region=",region," before=",event.before," after=",event.after," stage=",event.stage," hp=",car_hp)
	if event.condition.failed and not failure_reported:
		failure_reported=true
		notify("POWERTRAIN FAILED • coast, brake and exit")
		play_new("mechanical_fail")
		play_new("engine_cutout")
		print("RY06_PROPULSION_FAILED tick=",tick," hp=",car_hp," engine=",event.condition.engine)

func make_actor(p:Vector3,id:String,is_player:bool) -> Dictionary:
	var actor:=super.make_actor(p,id,is_player)
	var scene:=load("res://assets/"+("rain_runner.glb" if is_player or id=="toybox.rebound" else "dock_jacket.glb")) as PackedScene
	if visual_look!="stylized" or scene==null:
		return actor
	var old:Node3D=actor.rig
	var old_sk:Skeleton3D=actor.sk
	var rig:=scene.instantiate() as Node3D
	actor.body.add_child(rig)
	rig.transform=old.transform
	var sk:=find_skeleton(rig)
	if sk==null or sk.get_bone_count()!=old_sk.get_bone_count():
		rig.queue_free()
		push_error("RY06 prototype rig mismatch "+id)
		return actor
	for i in range(sk.get_bone_count()):
		if sk.get_bone_name(i)!=old_sk.get_bone_name(i):
			rig.queue_free()
			push_error("RY06 prototype joint mismatch "+id)
			return actor
	for attachment in old_sk.get_children():
		if attachment is BoneAttachment3D:
			attachment.reparent(sk,false)
	if is_instance_valid(actor.face):
		actor.face.hide()
	actor.rig=rig
	actor.sk=sk
	actor.body.remove_child(old)
	old.queue_free()
	actor.label.font_size=24
	actor.label.outline_size=5
	print("RY06_RIG actor=",id," bones=",sk.get_bone_count()," look=",scene.resource_path)
	return actor

func load_new_audio() -> void:
	var bank:=read_json("res://assets/audio006_manifest.json")
	for row in bank.get("new_assets",[]):
		var path:="res://audio/ry06/"+str(row.runtime_path).get_file()
		if not ResourceLoader.exists(path):
			continue
		var stream:=load(path) as AudioStream
		if stream!=null:
			var cue:String=row.cue_label
			if not new_cues.has(cue):
				new_cues[cue]=[]
			new_cues[cue].append({"stream":stream,"gain":float(row.gain_db),"loop":bool(row.loop)})
	print("RY06_AUDIO cue_groups=",new_cues.size())

func play_new(cue:String) -> void:
	if not new_cues.has(cue):
		return
	var variants:Array=new_cues[cue]
	var row:Dictionary=variants[cue_serial%variants.size()]
	cue_serial+=1
	if row.loop:
		return
	var key:="ry06_"+cue
	audio[key]=row.stream
	play_layer(key,float(row.gain)-3,2)
	print("RY06_AUDIO_START cue=",cue," tick=",tick)

func drive(dt:float,move:Vector3) -> void:
	# Single force controller; no inherited positive thrust and no forced velocity zero.
	var forward:=planar(car.global_basis.z).normalized()
	var right:=planar(car.global_basis.x).normalized()
	var longitudinal:=car.linear_velocity.dot(forward)
	var lateral:=car.linear_velocity.dot(right)
	var throttle:=0.0 if seat_phase!=0 else move.z
	var brake:=Input.is_physical_key_pressed(KEY_SPACE) or seat_phase!=0
	var cmd:Dictionary=wreck.drive_force(car.mass,throttle,longitudinal,brake,car_hp)
	var state:Dictionary=cmd.state
	if state.failed and not failure_reported:
		failure_reported=true
		print("RY06_PROPULSION_FAILED tick=",tick," hp=",car_hp," engine=",state.engine)
	var thrust:float=cmd.thrust_N
	car.apply_central_force(forward*(thrust-longitudinal*car.mass*float(cmd.resistance)))
	car.apply_central_force(-right*lateral*car.mass*8.0*float(state.grip))
	var desired_yaw:=move.x*clampf(longitudinal*.13,-1.25,1.25)*float(state.steering)
	var asym:=float(wreck.crush.side_L)-float(wreck.crush.side_R)
	car.apply_torque(Vector3.UP*((desired_yaw-car.angular_velocity.y)*car.mass*6.5+asym*planar(car.linear_velocity).length()*car.mass*.20))
	car.apply_central_force(-planar(car.linear_velocity)*car.mass*float(state.drag))
	if trace_mode and tick%6==0:
		print("FEEL_DRIVE tick=",tick," pos=",car.position," yaw=",car.rotation.y," speed=",longitudinal," lateral=",lateral," steer=",move.x," throttle=",throttle," brake=",brake," hp=",car_hp)
		print("RY02_OCCUPANT layer=",player.collision_layer," mask=",player.collision_mask," disabled=",actors[0].collision.disabled," pos=",player.position)
		print("RY06_FORCE tick=",tick," failed=",state.failed," thrust_N=",thrust," power=",state.power," steering=",state.steering," grip=",state.grip," brake_scale=",state.brake," throttle=",throttle," speed=",longitudinal)
	var v:=planar(car.linear_velocity).length()
	if not approach_logged and car.position.z>=5.5 and car.position.z<6.6:
		approach_speed=v
		approach_logged=true
		print("RY03_APPROACH hard=",hard_target," speed=",v," pos=",car.position)
	if not breakthrough and car.position.z>9.75 and car.linear_velocity.z>0:
		breakthrough=true
		print("RY03_BREAKTHROUGH speed=",v," approach=",approach_speed," pos=",car.position," hp=",car_hp)

func _physics_process(dt:float) -> void:
	super._physics_process(dt)
	if not presentation_ready or quitting or actors.is_empty():
		return
	if seated:
		toast.text="FRONT %d  |  REAR %d\nLEFT %d  |  RIGHT %d" % [last_stage.get("front",0),last_stage.get("rear",0),last_stage.get("side_L",0),last_stage.get("side_R",0)]
		for child in car.get_children():
			if child is Label3D:
				child.visible=false
	if seated and wreck.failed:
		bottom_line.text="WRECKED • NO PROPULSION • Brake + E exit • T reset"
	elif not seated and tick<=combo_deadline and not combo_hits.is_empty():
		if combo_hits==["light"]:
			toast.text+="\nCHAIN • J or L"
		elif combo_hits==["light","light"]:
			toast.text+="\nFINISH • K"
	if seated or actors[0].down>0 or actors[0].terminal:
		walk_command=Vector3.ZERO

func step_core(dt: float) -> void:
	if quitting or actors.is_empty():
		return
	tick += 1
	cooldown = maxf(0,cooldown-dt)
	car_contact_cd = maxf(0,car_contact_cd-dt)
	seat_transition_cd = maxf(0,seat_transition_cd-dt)
	car_pre_velocity = car.linear_velocity
	message_time = maxf(0,message_time-dt)
	player_stamina=minf(100,player_stamina+dt*(0.0 if attack_elapsed>=0 else float(gp3.resources.staminaRegen)))
	if parry_until>0 and tick>parry_until:
		print("RY04_PARRY_EXPIRED tick=",tick)
		parry_until=0
	if counter_until>0 and tick>counter_until:
		print("RY04_COUNTER_EXPIRED target=",counter_target," tick=",tick)
		counter_until=0
		counter_target=""
	if not Input.is_physical_key_pressed(KEY_B):
		guard_meter=minf(100,guard_meter+dt*float(gp3.resources.guardRegen))
	var move := Vector3(float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D)),0,float(Input.is_physical_key_pressed(KEY_W))-float(Input.is_physical_key_pressed(KEY_S)))
	var p: Dictionary = actors[0]
	if seated:
		drive(dt,move)
	elif not p.terminal and p.down <= 0:
		var speed := (6.2 if Input.is_physical_key_pressed(KEY_SHIFT) else 4.0)*float(stats.move_speed)/100*leg_mobility(p)
		var desired := move.normalized()*speed if not shop_open else Vector3.ZERO
		var committed:=attack_elapsed>=0
		var pending:=attack_buffer>0 and cooldown<=0
		var planted:=committed or pending or tick<dodge_until
		var horizontal:=Vector3.ZERO
		if planted:
			# No voluntary translation through an active strike. Authored root delta is
			# a separate adapter, populated only after ART009 has been validated.
			walk_command=walk_command.move_toward(Vector3.ZERO,dt*30.0)
			if pending and not committed:
				horizontal=walk_command
			elif committed:
				walk_command=Vector3.ZERO
		else:
			walk_command=walk_command.move_toward(desired,dt*(30.0 if desired.length()<.01 else 22.0))
			horizontal=walk_command
		var old_position:=player.position
		p.knock = Vector3(p.knock).move_toward(Vector3.ZERO,dt*7)
		player.velocity.x = horizontal.x+Vector3(p.knock).x
		player.velocity.z = horizontal.z+Vector3(p.knock).z
		if not player.is_on_floor():
			player.velocity.y -= 18*dt
		else:
			player.velocity.y = 0
			if Input.is_physical_key_pressed(KEY_SPACE) and not shop_open and not planted:
				player.velocity.y = 5
		if move.length()>.1 and not committed and tick>=dodge_until:
			p.facing = move.normalized()
		player.move_and_slide()
		pose(p,dt,horizontal.length())
		if not pending or committed or walk_command.length()<=.08:
			attack_step(dt)
		if trace_mode and (committed or pending) and tick%3==0:
			print("RY06_PLANT tick=",tick," committed=",committed," input=",move.length()," voluntary_mps=",horizontal.length()," recoil_mps=",planar(Vector3(p.knock)).length()," actual_delta_m=",planar(player.position-old_position).length()," clip=",active_clip)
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
		step_npc(a,dt)
	for d in drops:
		d.node.rotate_y(dt*1.6)
	var focus := car.position if seated else player.position
	camera_kick = move_toward(camera_kick,0,dt*.8)
	var shake := Vector3(sin(tick*2.1),cos(tick*1.6),0)*camera_kick
	var offset := Vector3(0,5.0,-8.0) if seated else (Vector3(0,2.7,-4.25) if combat_focus else Vector3(0,3.7,-5.8))
	camera.position = camera.position.lerp(focus+offset,minf(1,dt*8))+shake
	camera.look_at(focus+Vector3(0,1,1.25))
	if inspect_car:
		update_inspection_camera()
	hud.text = "STICKMAN: VANCOUVER   /   RAINLINE 06\nHP %d/%d    Credits %d    Tool: %s\nWASD move • J/K attack • B guard • E collect/drive • I shop • T reset" % [player_hp,int(stats.health),cash,items[equipped.tool].name]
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

