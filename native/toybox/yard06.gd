extends "res://yard05.gd"
# ENGINE-013 foundation; ART008/009, GP004, SIM006, AUDIO006 pending actual pin.
# Do not present this scene as the major milestone or final creative candidate.
const Condition=preload("res://yard06_condition.gd")
var wreck=Condition.new()
var walk_command:=Vector3.ZERO
var failure_reported:=false

func _ready() -> void:
	super._ready()
	for label in title_panel.find_children("*","Label",true,false):
		if label.text=="RAINLINE YARD 05":
			label.text="RAINLINE YARD 06"

func reset_arena() -> void:
	wreck.reset()
	walk_command=Vector3.ZERO
	failure_reported=false
	super.reset_arena()

func region_deform(point:Vector3,dv:float,hard:bool) -> void:
	var local:=car.to_local(point)
	var local_n:=car.global_basis.inverse()*impact_normal
	var side_contact:=absf(local_n.x)>absf(local_n.z)*1.15 and absf(local.x)>.70
	var region: String=("side_L" if local.x>0 else "side_R") if side_contact else ("front" if local.z>1.25 else ("rear" if local.z< -1.25 else ("side_L" if local.x>0 else "side_R")))
	var event:Dictionary=wreck.impact(region,dv,hard,side_contact,car_hp)
	# Preserve exact ART007 S0–S2 visuals until delivered ART008 stage mapping.
	super.region_deform(point,dv,hard)
	if not event.is_empty():
		print("RY06_CRUSH serial=",event.serial," region=",region," before=",event.before," after=",event.after," stage=",event.stage," hp=",car_hp)
		if event.condition.failed and not failure_reported:
			failure_reported=true
			notify("POWERTRAIN FAILED • coast, brake and exit")
			print("RY06_PROPULSION_FAILED tick=",tick," hp=",car_hp," engine=",event.condition.engine)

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
	if seated and wreck.failed:
		bottom_line.text="WRECKED • NO PROPULSION • Brake + E exit • T reset"
	elif not seated and tick<=combo_deadline and not combo_hits.is_empty():
		if combo_hits==["light"]:
			toast.text+="\nCHAIN • J then K / L"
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

