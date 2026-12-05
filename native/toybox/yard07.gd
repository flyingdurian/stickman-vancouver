extends "res://yard06.gd"
# ENGINE-014 isolated integration. Exact Yard06 is immutable.
# Initial playable slice: visual assets, sprint, camera, charge/spin/burst, finite boost.
# Grapple/throw, boss skills and solver-driven modular fracture are separate remaining gates.
var gp5:Dictionary={}
var sim7:Dictionary={}
var visual7:Dictionary={}
var action7:Dictionary={}
var environment7:Dictionary={}
var kinetic_bank:Dictionary={}
var kinetic_serial:=0
var kinetic_loops:Dictionary={}
var power_pending:=""
var power_active:=""
var power_targets:Dictionary={}
var power_candidate_filter:=""
var group_mode:=false
var power_ready:Dictionary={}
var charge_tick:=-1
var charge_scale:=1.0
var charge_announced:=false
var boost_ms:=1600.0
var boost_rest:=0
var boost_active:=false
var inspection_probe:Camera3D
var camera_goal:=Vector3.ZERO
var camera_step_us:=0
var sprint_phase:=0.0
var sprint_visible:=false

func _ready() -> void:
	gp5=read_json("res://assets/ry07/gp005_rules.json")
	sim7=read_json("res://assets/ry07/sim007_policies.json")
	visual7=read_json("res://assets/ry07/ART-010_visual_map.json")
	action7=read_json("res://assets/ry07/ART-010_action_map.json")
	environment7=read_json("res://assets/ry07/environment_map.json")
	super._ready()
	for row in read_json("res://assets/ry07/ART-010_motion.json").get("clips",[]):
		clips[row.id]=row
	for bindings in action7.get("action_bindings",{}).values():
		for row in bindings:
			if row.markers_s.has("contact_start"):
				art9.clip_adapters[row.clip]=row
	for key in ["charge","spin","burst","shoulder_rush","rebound_spin","showboat_burst"]:
		var p:Dictionary=gp5.powers[key]
		var rule:Dictionary=combat_rules.actions.heavy.duplicate(true)
		for field in ["hp","poise","injury","critical_bp"]:
			rule[field]=p[field]
		rule.can_down=p.has("launch")
		rule.detach=false
		combat_rules.actions[key]=rule
		gp3.actions[key]=gp5.actions[key]
	inspection_probe=Camera3D.new()
	inspection_probe.current=false
	add_child(inspection_probe)
	inspection_probe.current=false
	camera.make_current()
	for label in title_panel.find_children("*","Label",true,false):
		if label.text=="RAINLINE YARD 06":
			label.text="RAINLINE YARD 07"
	for label in bottom_line.get_parent().find_children("*","Label",true,false):
		if label.text.begins_with("WASD"):
			label.text="Shift run • Q evade • Shift+L high kick • Hold Shift+K charge • U spin • O burst • M group • I shop"
			label.add_theme_font_size_override("font_size",12)
	print("RY07_DELIVERIES clips=",clips.size()," gear_rows=",visual7.get("assets",[]).size()," audio_groups=",kinetic_bank.size()," sim=",sim7.get("asset_version","missing"))

func reset_arena() -> void:
	power_pending=""
	power_active=""
	power_targets.clear()
	power_candidate_filter=""
	group_mode=false
	power_ready.clear()
	charge_tick=-1
	charge_scale=1.0
	charge_announced=false
	boost_ms=1600.0
	boost_rest=0
	boost_active=false
	for cue in kinetic_loops.keys():
		kinetic_loop(cue,false)
	sprint_phase=0.0
	sprint_visible=false
	super.reset_arena()
	for actor in actors:
		if not actor.is_player and gp5.get("bosses",{}).has(actor.id):
			actor.hp=int(gp5.bosses[actor.id].hp_target)
			print("RY07_BOSS_HP actor=",actor.id," hp=",actor.hp)

func gear_mesh(a:Dictionary,row:Dictionary) -> Node3D:
	var scene:=load("res://assets/ry07/"+str(row.path).get_file()) as PackedScene
	if scene==null:
		push_error("RY07 missing gear "+str(row.path))
		return null
	var v:=attach(a.sk,str(row.joint),scene)
	if v==null:
		push_error("RY07 gear bone "+str(row.joint))
		return null
	v.position=v_from(row.translation_m)
	v.quaternion=q_from(row.rotation_xyzw)
	print("RY07_GEAR actor=",a.id," item=",row.get("catalog_id",row.get("expression_id","prototype"))," asset=",scene.resource_path)
	return v

func make_actor(p:Vector3,id:String,is_player:bool) -> Dictionary:
	var a:=super.make_actor(p,id,is_player)
	if visual_look!="stylized" or visual7.is_empty():
		return a
	var sk:Skeleton3D=a.sk
	if not is_player:
		for child in sk.get_children():
			if child is BoneAttachment3D:
				sk.remove_child(child)
				child.queue_free()
		a.gear.clear()
		a.face=null
		var boss:Dictionary=gp5.get("bosses",{}).get(id,{})
		for row in visual7.assets:
			if str(row.get("catalog_id","")) in boss.get("loadout",[]):
				var v:=gear_mesh(a,row)
				if v!=null:
					a.gear.append(v)
	var expression:="focused" if is_player else ("brace" if id=="toybox.brace" else ("rebound" if id=="toybox.rebound" else "showboat"))
	for row in visual7.assets:
		if row.get("expression_id","")==expression:
			a.face=gear_mesh(a,row)
			break
	return a

func rebuild_player_gear() -> void:
	if visual_look!="stylized" or visual7.is_empty():
		super.rebuild_player_gear()
		return
	var a:Dictionary=actors[0]
	for g in a.gear:
		if is_instance_valid(g):
			var parent:Node=g.get_parent()
			if parent is BoneAttachment3D:
				parent.hide()
				parent.queue_free()
			else:
				g.queue_free()
	a.gear.clear()
	for row in visual7.assets:
		if not str(row.get("catalog_id","")).is_empty() and equipped.values().has(row.catalog_id):
			var v:=gear_mesh(a,row)
			if v!=null:
				a.gear.append(v)

func load_new_audio() -> void:
	super.load_new_audio()
	var bank:=read_json("res://assets/ry07/audio007_manifest.json")
	for row in bank.get("new_assets",[]):
		var path:="res://audio/ry07/"+str(row.runtime_path).get_file()
		var stream:=load(path) as AudioStream
		if stream==null:
			push_error("RY07 missing audio "+path)
			continue
		var label:String=row.cue_label
		if not kinetic_bank.has(label):
			kinetic_bank[label]=[]
		if row.loop and stream is AudioStreamWAV:
			stream=stream.duplicate()
			stream.loop_mode=AudioStreamWAV.LOOP_FORWARD
			stream.loop_begin=int(row.loop_start_sample)
			stream.loop_end=int(row.loop_end_sample_exclusive)
		kinetic_bank[label].append({"stream":stream,"gain":float(row.gain_db),"loop":bool(row.loop),"priority":int(row.priority)})
	print("RY07_AUDIO groups=",kinetic_bank.size())

func play_kinetic(cue:String) -> void:
	if not kinetic_bank.has(cue):
		return
	var variants:Array=kinetic_bank[cue]
	var row:Dictionary=variants[kinetic_serial%variants.size()]
	kinetic_serial+=1
	if row.loop:
		return
	var key:="ry07_"+cue
	audio[key]=row.stream
	var before:=audio_starts
	play_layer(key,float(row.gain)-5.0,4 if int(row.priority)>=95 else 2)
	if audio_starts>before:
		print("RY07_AUDIO_START cue=",cue," tick=",tick)

func kinetic_loop(cue:String,on:bool) -> void:
	if not kinetic_bank.has(cue):
		return
	var voice:AudioStreamPlayer=kinetic_loops.get(cue)
	if not is_instance_valid(voice):
		if not on:
			return
		voice=AudioStreamPlayer.new()
		add_child(voice)
		var row:Dictionary=kinetic_bank[cue][0]
		voice.stream=row.stream
		voice.volume_db=float(row.gain)-8.0
		kinetic_loops[cue]=voice
	if on and not voice.playing:
		voice.play()
		print("RY07_LOOP cue=",cue," on=true tick=",tick)
	elif not on and voice.playing:
		voice.stop()
		print("RY07_LOOP cue=",cue," on=false tick=",tick)

func combat_audio(outcome:String,guard:bool,grounded:bool,kick:bool,crit:bool,affinity:int,actual:int) -> void:
	if actual<=0:
		super.combat_audio(outcome,guard,grounded,kick,crit,affinity,actual)
		return
	var cue:="guard_clack" if guard else ("fight_heavy" if attack_heavy else "fight_light")
	if not kinetic_bank.has(cue):
		super.combat_audio(outcome,guard,grounded,kick,crit,affinity,actual)
	else:
		play_kinetic(cue)
	if crit and not guard:
		play_kinetic("critical_flash")
	elif affinity>1000 and not guard:
		play_kinetic("effective_flash")
	if kick and high_active and not guard:
		play_kinetic("kick_power")

func crash_audio(dv:float) -> void:
	super.crash_audio(dv)
	if dv>=4.0:
		play_kinetic("vehicle_slam")

func pose(a:Dictionary,dt:float,speed:float) -> void:
	super.pose(a,dt,speed)
	if not a.is_player or a.down>0 or a.terminal or seated:
		return
	if charge_tick>=0 and attack_elapsed<0:
		sample_clip(a,"charge_prepare_R",minf(.35,float(tick-charge_tick)/60.0),1.0)
		return
	var use_sprint:bool=attack_elapsed<0 and tick>=dodge_until and a.blend<=0 and a.stagger<=0 and Input.is_physical_key_pressed(KEY_SHIFT) and speed>4.15 and clips.has("sprint")
	if use_sprint:
		sprint_phase+=dt*speed/6.2
		sample_clip(a,"sprint",sprint_phase,1.0)
	if use_sprint!=sprint_visible:
		sprint_visible=use_sprint
		print("RY07_SPRINT active=",use_sprint," tick=",tick," speed=",speed," clip=",("sprint" if use_sprint else "legacy"))

func can_power() -> bool:
	return presentation_ready and not quitting and not actors.is_empty() and not seated and not shop_open and player_hp>0 and actors[0].down<=0 and actors[0].stagger<=0 and tick>=dodge_until and attack_elapsed<0 and attack_buffer<=0 and cooldown<=0 and not Input.is_physical_key_pressed(KEY_B)

func queue_power(kind:String) -> void:
	if not can_power() or tick<int(power_ready.get(kind,0)) or player_stamina<float(gp5.powers[kind].cost):
		notify("Power unavailable • recover first")
		return
	if limb_level(actors[0],"arm_R")>=3 and limb_level(actors[0],"arm_L")>=3:
		notify("Power unavailable • arm injury")
		return
	power_pending=kind
	attack_buffer=.23
	input_expiry=tick+ceili(float(gp4.motion.prepare_timeout_ms)*.06)
	queued_combo=false
	queued_kick=false
	queued_high=false
	print("RY07_POWER_REQUEST kind=",kind," tick=",tick)

func _unhandled_key_input(e:InputEvent) -> void:
	if e is InputEventKey and e.keycode==KEY_K and not e.pressed and charge_tick>=0:
		var held:=tick-charge_tick
		charge_tick=-1
		if held>=21 and held<=72:
			charge_scale=lerpf(1.0,1.25,clampf(float(held-21)/39.0,0,1))
			queue_power("charge")
		else:
			notify("Charge canceled • hold at least 0.35 s")
		return
	if e is InputEventKey and e.pressed and not e.echo and not actors.is_empty():
		if e.keycode==KEY_K and e.shift_pressed and not seated and not shop_open:
			if can_power() and player_stamina>=35 and tick>=int(power_ready.get("charge",0)):
				charge_tick=tick
				charge_announced=false
				player_stamina-=5
				notify("Charging • release Shift+K after ready")
				kinetic_loop("charge_loop",true)
			return
		if charge_tick>=0 and e.keycode in [KEY_J,KEY_K,KEY_L,KEY_U,KEY_O,KEY_Q,KEY_B]:
			charge_tick=-1
			notify("Charge canceled")
			return
		if e.keycode==KEY_M and not seated and not shop_open and player_hp>0:
			group_mode=not group_mode
			for a in actors:
				if a.is_player or a.terminal:
					continue
				if group_mode:
					a.aggressive=true
					a.expiry=20.0
				elif str(a.get("npc_clip","")).is_empty():
					a.aggressive=false
			notify("Group sparring "+("ON" if group_mode else "OFF"))
			print("RY07_GROUP active=",group_mode," tick=",tick)
			return
		if e.keycode==KEY_U and not seated and not shop_open:
			queue_power("spin")
			return
		if e.keycode==KEY_O and not seated and not shop_open:
			queue_power("burst")
			return
		if e.keycode==KEY_Q:
			var before:=dodge_until
			super._unhandled_key_input(e)
			if dodge_until>before:
				var side:=float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D))
				if Input.is_physical_key_pressed(KEY_W):
					evasion_clip="fight_bob"
					actors[0].knock=Vector3.ZERO
				elif side!=0:
					evasion_clip="fight_weave_L" if side>0 else "fight_weave_R"
				else:
					evasion_clip="evade_back"
				print("RY07_EVADE clip=",evasion_clip," tick=",tick)
			return
	super._unhandled_key_input(e)

func strike(heavy:bool) -> void:
	if charge_tick>=0 or not power_pending.is_empty() or not power_active.is_empty():
		return
	super.strike(heavy)

func attack_step(dt:float) -> void:
	if not power_pending.is_empty() and (tick>input_expiry or attack_buffer<=0 or seated or shop_open or actors[0].down>0 or actors[0].stagger>0):
		power_pending=""
		attack_buffer=0
	if not power_pending.is_empty() and attack_elapsed<0 and cooldown<=0:
		var kind:=power_pending
		power_pending=""
		attack_buffer=0
		var rule:Dictionary=gp5.powers[kind]
		if player_stamina<float(rule.cost):
			return
		active_side="R" if limb_level(actors[0],"arm_R")<3 else "L"
		if limb_level(actors[0],"arm_"+active_side)>=3:
			return
		active_clip=kind+"_"+active_side
		if not clips.has(active_clip):
			push_error("RY07 missing power clip "+active_clip)
			return
		player_stamina-=float(rule.cost)
		power_active=kind
		power_targets.clear()
		power_ready[kind]=tick+ceili(float(rule.cooldown)*.06)
		attack_elapsed=0
		attack_heavy=true
		kicking=false
		grounded_action=false
		high_active=false
		commit_heading=planar(Vector3(actors[0].facing)).normalized()
		root_applied=Vector3.ZERO
		support_anchors.clear()
		combo_hits.clear()
		attack_count+=1
		strike_done=false
		previous_tip=attack_tip(actors[0])
		print("RY07_POWER_COMMIT kind=",kind," clip=",active_clip," tick=",tick," stamina=",player_stamina," plant_ticks=",plant_ticks)
		notify(kind.to_upper())
		play_kinetic("charge_release" if kind=="charge" else ("spin_sweep" if kind=="spin" else "area_pulse"))
	if power_active.is_empty():
		super.attack_step(dt)
		return
	if seated or shop_open or player_hp<=0 or actors[0].down>0 or actors[0].stagger>0:
		finish_power(true)
		return
	attack_elapsed+=dt
	var clip:Dictionary=clips[active_clip]
	var phase:=attack_elapsed*float(stats.attack_rate)/100.0
	pose(actors[0],0,0)
	var tip:=attack_tip(actors[0])
	var cap:=int(gp5.powers[power_active].cap)
	if phase>=float(clip.markers_s.contact_start) and phase<=float(clip.markers_s.contact_end) and power_targets.size()<cap:
		if power_active=="burst":
			# Explicit physical area overlap, then the same posed/LOS resolver;
			# each actual target at most once. No radial damage outside overlap.
			var q:=PhysicsShapeQueryParameters3D.new()
			var sphere:=SphereShape3D.new()
			sphere.radius=float(gp5.powers.burst.reach)/1000.0
			q.shape=sphere
			q.transform=Transform3D(Basis.IDENTITY,player.global_position+Vector3.UP*.8)
			q.collision_mask=1
			q.exclude=[player.get_rid()]
			var overlaps:=get_world_3d().direct_space_state.intersect_shape(q,64)
			for hit in overlaps:
				if power_targets.size()>=cap:
					break
				for a in actors:
					if not a.is_player and not a.terminal and a.down<=0 and a.body==hit.collider and not power_targets.has(a.id):
						var sk:Skeleton3D=a.sk
						var bone:=sk.find_bone("chest")
						if bone>=0:
							var point:Vector3=sk.global_transform*sk.get_bone_global_pose(bone).origin
							if point.distance_to(q.transform.origin)<=sphere.radius and clear_strike(actors[0],a,point):
								power_candidate_filter=a.id
								resolve_contact(point)
								power_candidate_filter=""
		else:
			for n in range(7):
				if power_targets.size()>=cap:
					break
				resolve_contact(previous_tip.lerp(tip,float(n)/6.0))
	previous_tip=tip
	if phase>=float(clip.duration_s):
		finish_power(false)

func finish_power(interrupted:bool) -> void:
	print("RY07_POWER_END kind=",power_active," targets=",power_targets.size()," interrupted=",interrupted," tick=",tick)
	power_active=""
	power_pending=""
	attack_elapsed=-1
	active_clip=""
	attack_buffer=0
	cooldown=.1
	actors[0].attack_pose=0
	charge_scale=1.0
	power_targets.clear()

func power_launch(target:Dictionary,dir:Vector3,kind:String) -> void:
	var key:=str(combat_epoch)+":"+str(attack_count)+":"+str(target.id)
	if launch_events.has(key) or target.dolls.is_empty():
		return
	launch_events[key]=true
	var existing:=Vector2(4.5,2.0).length()*float(target.dolls.size())
	var row:Dictionary=gp5.powers[kind]
	var extra:=maxf(0,minf(48.0,existing*float(row.launch)/1000.0)-existing)
	var lift:=float(row.lift)/1000.0
	var each:Vector3=(dir*sqrt(1-lift*lift)+Vector3.UP*lift)*extra/float(target.dolls.size())
	for b in target.dolls:
		if is_instance_valid(b):
			b.apply_central_impulse(each)
	if extra>0:
		play_kinetic("launch_rise")
	print("RY07_POWER_LAUNCH target=",target.id," extra_Ns=",extra," terminal=",target.terminal," tick=",tick)

func supported_wheels() -> int:
	var count:=0
	for id in wreck.WHEEL_IDS:
		if wreck.missing_wheels.has(id):
			continue
		var pivot:=source_node(id+"_pivot") as Node3D
		if not is_instance_valid(pivot):
			continue
		var p:=pivot.global_position
		var q:=PhysicsRayQueryParameters3D.create(p,p+Vector3.DOWN*.48,1,[car.get_rid(),player.get_rid()])
		if not get_world_3d().direct_space_state.intersect_ray(q).is_empty():
			count+=1
	return count

func present_camera(goal:Vector3,aim:Vector3,up:Vector3,fov:float,dt:float) -> void:
	var start_us:=Time.get_ticks_usec()
	var from:=camera.global_position
	var next:=from.lerp(goal,1.0-exp(-dt*10.0))
	var query:=PhysicsRayQueryParameters3D.create(aim,next,3,[car.get_rid(),player.get_rid()])
	var obs:=get_world_3d().direct_space_state.intersect_ray(query)
	if not obs.is_empty():
		if inspect_car:
			# A clear selected endpoint takes precedence over blending through obstruction.
			next=goal
		else:
			next=Vector3(obs.position)+(aim-Vector3(obs.position)).normalized()*.26
	var move_ray:=PhysicsRayQueryParameters3D.create(from,next,3,[car.get_rid(),player.get_rid()])
	if not get_world_3d().direct_space_state.intersect_ray(move_ray).is_empty():
		next=goal if inspect_car else from
	camera.global_position=next
	camera.fov=lerpf(camera.fov,fov,1.0-exp(-dt*10.0))
	if next.distance_to(aim)>.05:
		var direction:=(aim-next).normalized()
		var safe_up:=up if absf(direction.dot(up))<.98 else Vector3.FORWARD
		camera.look_at(aim,safe_up)
	camera_goal=goal
	camera_step_us=Time.get_ticks_usec()-start_us
	if trace_mode and tick%12==0:
		print("RY07_CAMERA tick=",tick," view=",inspection_side," delta_m=",from.distance_to(next)," error_m=",next.distance_to(goal)," present_us=",camera_step_us," frame_fps=",Engine.get_frames_per_second())

func _physics_process(dt:float) -> void:
	if not power_active.is_empty() and (attack_elapsed<0 or active_clip.is_empty()):
		finish_power(true)
	var old_parry:=parry_count
	super._physics_process(dt)
	if not presentation_ready or quitting or actors.is_empty():
		return
	if parry_count>old_parry:
		play_kinetic("parry_confirm")
	if charge_tick>=0:
		if tick-charge_tick>72 or seated or shop_open or actors[0].down>0 or actors[0].stagger>0:
			charge_tick=-1
			notify("Charge canceled")
		elif tick-charge_tick>=21 and not charge_announced:
			charge_announced=true
			play_kinetic("charge_ready")
			notify("CHARGE READY • release K")
	if seated and not wreck.failed and not inspect_car:
		bottom_line.text="Shift boost %d%% • W/S drive • A/D steer • X view • Brake+E exit" % roundi(boost_ms/16)
	elif not seated and message_time<=0:
		bottom_line.text="Shift+L high • Q+direction evade • Shift+K charge • U spin • O burst • M group • B parry"
	kinetic_loop("charge_loop",charge_tick>=0)
	if (not seated or wreck.failed) and boost_active:
		boost_active=false
		kinetic_loop("boost_loop",false)


func step_core(dt: float) -> void:
	if quitting or actors.is_empty():
		return
	tick += 1
	cooldown = maxf(0,cooldown-dt)
	car_contact_cd = maxf(0,car_contact_cd-dt)
	seat_transition_cd = maxf(0,seat_transition_cd-dt)
	car_pre_velocity = car.linear_velocity
	velocity_history.append(car_pre_velocity)
	if velocity_history.size()>6:
		velocity_history.pop_front()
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
		if tick>input_expiry:
			attack_buffer=0
		var pending:=attack_buffer>0 and cooldown<=0
		var planted:=committed or pending or cooldown>0 or tick<dodge_until or charge_tick>=0
		var horizontal:=Vector3.ZERO
		if planted:
			# No voluntary translation through an active strike; collision-clipped authored root is separate.
			walk_command=walk_command.move_toward(Vector3.ZERO,dt*float(gp4.motion.brake_mmps2)/1000)
			if pending and not committed:
				horizontal=walk_command
			elif committed:
				walk_command=Vector3.ZERO
		else:
			walk_command=walk_command.move_toward(desired,dt*float(gp4.motion.brake_mmps2 if desired.length()<walk_command.length() else gp4.motion.accel_mmps2)/1000)
			horizontal=walk_command
		if pending and not committed and walk_command.length()<=float(gp4.motion.plant_speed_max_mmps)/1000 and player.is_on_floor():
			plant_ticks+=1
		else:
			plant_ticks=0
		var old_position:=player.position
		var root_delta:=authored_delta(active_clip,attack_elapsed,dt,float(stats.attack_rate)/100,commit_heading) if committed else Vector3.ZERO
		p.knock = Vector3(p.knock).move_toward(Vector3.ZERO,dt*7)
		player.velocity.x = horizontal.x+Vector3(p.knock).x+root_delta.x/dt
		player.velocity.z = horizontal.z+Vector3(p.knock).z+root_delta.z/dt
		if not player.is_on_floor():
			player.velocity.y -= 18*dt
		else:
			player.velocity.y = 0
			if Input.is_physical_key_pressed(KEY_SPACE) and not shop_open and not planted:
				player.velocity.y = 5
		if committed:
			p.facing=commit_heading
		elif move.length()>.1 and tick>=dodge_until:
			p.facing = move.normalized()
		player.move_and_slide()
		pose(p,dt,horizontal.length())
		if committed:
			root_applied+=planar(player.position-old_position)-Vector3(p.knock)*dt
		if not pending or committed or plant_ticks>=ceili(float(gp4.motion.plant_dwell_ms)*.06):
			attack_step(dt)
		if trace_mode and (committed or pending) and tick%3==0:
			print("RY06_PLANT tick=",tick," committed=",committed," input=",move.length()," voluntary_mps=",horizontal.length()," recoil_mps=",planar(Vector3(p.knock)).length()," actual_delta_m=",planar(player.position-old_position).length()," root_request_m=",root_delta.length()," clip=",active_clip)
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
	var offset := Vector3(0,5.0,-8.0) if seated else (Vector3(0,2.7,-4.25) if combat_focus else Vector3(0,3.7,-5.8))
	if inspect_car:
		update_inspection_camera()
	else:
		var goal:=focus+offset
		var aim:=focus+Vector3(0,1,1.25)
		present_camera(goal,aim,Vector3.UP,75.0,dt)
	hud.text = "STICKMAN: VANCOUVER   /   RAINLINE 07\nHP %d/%d    Credits %d    Tool: %s\nWASD move • J/K attack • B guard • E collect/drive • I shop • T reset" % [player_hp,int(stats.health),cash,items[equipped.tool].name]
	status_line.text = message if message_time>0 else ("Wall: %d   Vehicle: %d%%   Drops: %d" % [maxi(0,wall_hp),car_hp,drops.size()])
	if seated:
		status_line.text = "%s   |   Speed %.1f m/s   |   Integrity %d%%" % [message if message_time>0 else "Driving",planar(car.linear_velocity).length(),car_hp]
	if player_hp <= 0:
		status_line.text = "Knocked out — T resets the arena"
	if trace_mode and tick%6==0 and not seated:
		if combat_focus and not focus_actor_id.is_empty():
			for actor in actors:
				if actor.id==focus_actor_id and actor.down>0:
					var anchor:=live_focus_anchor(actor)
					if not anchor.is_empty():
						print("RY06_LIVE_GROUND tick=",tick," target=",actor.id," pos=",anchor.point," range=",anchor.distance," remaining_s=",actor.down," proxy=",anchor.proxy)
		print("FEEL_WALK tick=",tick," pos=",player.position," hp=",player_hp," brace=",actors[1].body.position," brace_hp=",actors[1].hp," wall=",wall_hp," car=",car_hp," hits=",hit_count)
	if tick % 180 == 0:
		print("TOYBOX_METRICS attacks=",attack_count," hits=",hit_count," npc_hits=",enemy_hits," cash=",cash," drops=",drops.size()," wall=",wall_hp," car=",car_hp," audio=",audio_starts," fps=",Engine.get_frames_per_second())
	if test_mode:
		run_test()


# ART-009 explicitly binds the legacy and new authored contact trajectories.

func resolve_contact(tip:Vector3) -> bool:
	var radius:=.30 if attack_heavy else .25
	if equipped.tool==gp3.tool.id and attack_heavy and not kicking:
		radius+=.065
	var selected:Dictionary={}
	var target:Node3D
	var region: String=""
	var grounded:=false
	var best:=INF
	for candidate in actors:
		if candidate.is_player or candidate.terminal or (not power_candidate_filter.is_empty() and candidate.id!=power_candidate_filter) or (not power_active.is_empty() and power_targets.has(candidate.id)) or not clear_strike(actors[0],candidate,tip):
			continue
		if candidate.down>0:
			if not grounded_action:
				continue
			var query:=PhysicsShapeQueryParameters3D.new()
			var sphere:=SphereShape3D.new()
			sphere.radius=radius
			query.shape=sphere
			query.transform=Transform3D(Basis.IDENTITY,tip)
			query.collision_mask=2
			for h in get_world_3d().direct_space_state.intersect_shape(query,24):
				if candidate.dolls.has(h.collider):
					var d:float=tip.distance_to(h.collider.global_position)
					if d<best:
						best=d
						selected=candidate
						target=h.collider
						region=str(target.get_meta("region","torso"))
						grounded=true
		else:
			if (grounded_action and candidate.blend<=0) or (high_active and candidate.blend>0):
				continue
			var hit:=posed_region(candidate,tip,radius)
			if not hit.is_empty() and float(hit.gap)<best:
				best=float(hit.gap)
				selected=candidate
				target=candidate.body
				region=hit.region
				grounded=false
	if selected.is_empty():
		return prop_contact(tip,radius) if power_active.is_empty() else false
	var a:=selected
	var dir:=planar(target.global_position-player.position).normalized()
	var kind := power_active if not power_active.is_empty() else ("grounded" if grounded_action else ("high_kick" if high_active else ("kick" if kicking else ("heavy" if attack_heavy else "light"))))
	if not power_active.is_empty():
		power_targets[a.id]=true
	if (grounded and not grounded_action) or (grounded_action and not grounded and a.blend<=0):
		return false
	var rule: Dictionary = combat_rules.actions[kind]
	var profile: Dictionary = combat_rules.profiles.get(a.id,combat_rules.profiles.neutral)
	var affinity_kind:=str(gp5.powers[kind].affinity) if gp5.powers.has(kind) else ("kick" if kind=="high_kick" else kind)
	var affinity := int(profile.affinity.get(affinity_kind,1000))
	var ticket := critical_roll(a.id)
	var immune: bool = affinity_kind in profile.immune
	var guard: bool = tick<int(a.get("guard_until",0)) and tick>=int(a.get("guard_open_until",0)) and float(a.get("guard_meter",100))>=25 and Vector3(a.facing).dot(-dir)>.45
	var bonus:=int(gp5.parry.critical_bonus_bp) if tick<=counter_until and counter_target==a.id and not grounded and not guard and not immune else 0
	if bonus>0:
		counter_until=0
		counter_target=""
		print("RY04_COUNTER target=",a.id," bonus_bp=",bonus," ticket=",ticket)
	var crit := not guard and not immune and ticket<mini(8500,int(rule.critical_bp)+bonus)
	var outcome := "immune" if immune else ("resisted" if guard else ("critical" if crit else ("effective" if affinity>1000 else ("resisted" if affinity<1000 else "hit"))))
	if guard:
		region="arm_L" if Vector3(a.facing).cross(dir).y>0 else "arm_R"
		a.guard_meter=maxf(0,float(a.get("guard_meter",100))-float(gp3.actions[kind].wear)*float(gp3.limbs.guardWear[limb_level(a,region)])/1000)
		if a.guard_meter<float(gp3.resources.rearm)/1000:
			a.guard_meter=0.0
			a.guard_open_until=tick+ceili(float(gp3.resources.guardBreak)*.06)
			a.guard_until=0
			print("RY04_GUARD_BREAK actor=",a.id)
	last_contact_guard=guard
	var tool_damage:=float(gp3.tool.damage)/1000 if equipped.tool==gp3.tool.id and kind=="heavy" else 1.0
	var raw := float(rule.hp)*float(stats.strength)/100*tool_damage*limb_power(actors[0],("leg_" if kicking else "arm_")+active_side)*float(affinity)/1000*(1.5 if crit else 1.0)*(.35 if guard else 1.0)*(charge_scale if kind=="charge" else 1.0)
	var actual := 0 if immune else mini(int(a.hp),clampi(roundi(raw),int(combat_rules.damage.min_positive),int(combat_rules.damage.max_per_hit)))
	var tool_poise:=float(gp3.tool.poise)/1000 if equipped.tool==gp3.tool.id and kind=="heavy" else 1.0
	var poise := roundi(float(rule.poise)*float(stats.power)/100*tool_poise*limb_poise(actors[0],("leg_" if kicking else "arm_")+active_side)*float(profile.poise_permille)/1000*(.2 if guard else 1.0)*(float(gp5.parry.counter_poise_permille)/1000.0 if bonus>0 else 1.0))
	var protected: bool = tick<int(a.get("protected_tick",0)) or guard
	# A staggered target can remain protected from repeated downing by the explicit timer.
	var recoil := .22 if protected else 1.0
	a.aggressive=true
	a.expiry=float(archetypes[a.id].retaliation_ms)/1000
	var old_telegraph: float=a.telegraph
	var old_stagger:float=a.stagger
	var old_cd:float=a.cd
	if actual>0:
		if grounded:
			a.hp=maxi(0,int(a.hp)-actual)
			(target as RigidBody3D).apply_central_impulse(dir*3+Vector3.DOWN*2)
			if int(a.get("interruptions",0))<int(combat_rules.poise.max_interruptions):
				a.down+=float(combat_rules.poise.recovery_extension_ms)/1000
				a.interruptions=int(a.get("interruptions",0))+1
			if a.hp==0:
				a.terminal=true
				a.aggressive=false
				award_drop(a)
		else:
			var down: bool=rule.can_down and poise>=int(combat_rules.poise.down_threshold) and not protected
			damage_actor(a,actual,dir,down)
			if kind=="high_kick" and down and not a.terminal:
				apply_high_launch(a,dir)
			elif not power_active.is_empty() and not guard and gp5.powers[kind].has("launch") and (down or a.terminal):
				power_launch(a,dir,kind)
			if not a.terminal:
				if protected:
					a.telegraph=old_telegraph
					a.stagger=old_stagger
					a.cd=maxf(float(a.cd),old_cd)
					a.knock=Vector3(a.knock)*recoil
				elif not down:
					a.npc_clip=""
					release_npc_slot(a)
					a.stagger=float(combat_rules.poise.stagger_ms)/1000
					var hit_tier:String=sim5.encounter_mapping.get(a.id,"brawler")
					a.cd=maxf(float(a.cd),float(a.stagger)+float(sim6.tier_overrides[hit_tier].extra_exposure_ms)/1000)
					a.protected_tick=tick+ceili(float(combat_rules.poise.stagger_ms+combat_rules.poise.protected_after_ms)*.06)
		var points: Dictionary=a.get("injury_points",{})
		points[region]=mini(100,int(points.get(region,0))+maxi(1,roundi(float(rule.injury)*float(affinity)/1000*(.65 if guard else 1.45))))
		a.injury_points=points
		if region.begins_with("leg"):
			a.leg_damage=int(points[region])
			a.injury_leg=region
		if int(points[region])>=20:
			add_injury(a,region)
			update_limb_indicator(a,region,int(points[region]))
		if rule.detach and not guard and poise>=int(combat_rules.detach.min_poise) and int(points[region])>=45:
			detach_wearable(a,region,dir)
		if not guard and int(points[region])>=45 and int(a.get("bleed_left",0))==0 and int(a.get("bleed_spent",0))<6 and not a.terminal:
			a.bleed_left=mini(3,6-int(a.get("bleed_spent",0)))
			a.bleed_tick=tick+45
	var resist: bool = protected or affinity<1000
	last_hit_target=a.id
	last_hit_positive=actual>0 and not guard
	hit_count+=1
	hit_serial+=1
	camera_kick=.18 if crit else (.13 if attack_heavy else .065)
	combat_audio(outcome,guard,grounded,kicking,crit,affinity,actual)
	if crit and affinity<1000:
		schedule_layer("critical",-8,1,2)
	elif crit and affinity>1000:
		schedule_layer("effective",-10,3,2)
	damage_fx(tip,actual,outcome)
	if crit and affinity!=1000:
		preset_fx(tip+Vector3.UP*.13,"effective" if affinity>1000 else "resisted")
	if protected and actual>0:
		preset_fx(tip,"stagger_resisted")
	notify("%s  %s  -%d HP" % [archetypes[a.id].label,outcome.to_upper(),actual])
	if kind=="high_kick" and actual>0 and not guard:
		play_new("high_kick")
		camera_kick=maxf(camera_kick,.24)
		preset_fx(tip,"effective")
	if equipped.tool==gp3.tool.id and kind=="heavy" and active_side=="R":
		print("RY04_PADDLE contact=true damage=",actual," poise=",poise)
	if not power_active.is_empty():
		print("RY07_POWER_CONTACT action=",power_active," serial=",attack_count," target=",a.id," count=",power_targets.size()," damage=",actual," tick=",tick," epoch=",combat_epoch)
	print("TOYBOX_CONTACT player->",a.id," hp=",a.hp," heavy=",attack_heavy," sweep=true tick=",tick," tip=",tip)
	print("RY03_HIT serial=",hit_serial," region=",region," outcome=",outcome," damage=",actual," kick=",kicking," grounded=",grounded," affinity=",affinity," crit=",crit," ticket=",ticket," protected=",protected," clip=",active_clip)
	return true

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
	var requested_boost:=Input.is_physical_key_pressed(KEY_SHIFT) and throttle>.5 and not brake and not bool(state.failed) and boost_ms>0 and supported_wheels()>=int(sim7.vehicle.boost.min_wheels)
	if requested_boost:
		thrust*=float(sim7.vehicle.boost.drive_multiplier_permille)/1000.0
		boost_ms=maxf(0,boost_ms-dt*1000.0)
		boost_rest=tick+ceili(float(sim7.vehicle.boost.cooldown_ms)*.06)
	elif tick>=boost_rest and not Input.is_physical_key_pressed(KEY_SHIFT):
		boost_ms=minf(float(sim7.vehicle.boost.capacity_ms),boost_ms+dt*float(sim7.vehicle.boost.refill_permille))
	if requested_boost!=boost_active:
		boost_active=requested_boost
		kinetic_loop("boost_loop",boost_active)
		if boost_active:
			play_kinetic("boost_start")
		print("RY07_BOOST active=",boost_active," tick=",tick," thrust_N=",thrust," fuel_ms=",boost_ms," failed=",state.failed)
	if state.failed:
		thrust=0.0
	car.apply_central_force(forward*(thrust-longitudinal*car.mass*float(cmd.resistance)))
	car.apply_central_force(-right*lateral*car.mass*8.0*float(state.grip))
	var desired_yaw:=move.x*clampf(longitudinal*.13,-1.25,1.25)*float(state.steering)
	var asym:=float(wreck.crush.side_L)-float(wreck.crush.side_R)
	car.apply_torque(Vector3.UP*((desired_yaw-car.angular_velocity.y)*car.mass*6.5+asym*planar(car.linear_velocity).length()*car.mass*.20))
	car.apply_central_force(-planar(car.linear_velocity)*car.mass*float(state.drag))
	if trace_mode and tick%6==0:
		print("FEEL_DRIVE tick=",tick," pos=",car.position," yaw=",car.rotation.y," speed=",longitudinal," lateral=",lateral," steer=",move.x," throttle=",throttle," brake=",brake," hp=",car_hp)
		print("RY02_OCCUPANT layer=",player.collision_layer," mask=",player.collision_mask," disabled=",actors[0].collision.disabled," pos=",player.position)
		print("RY06_FORCE tick=",tick," failed=",state.failed," thrust_N=",thrust," power=",state.power," steering=",state.steering," grip=",state.grip," brake_scale=",state.brake," missing_wheels=",state.missing_wheels," throttle=",throttle," speed=",longitudinal)
	var v:=planar(car.linear_velocity).length()
	if not approach_logged and car.position.z>=5.5 and car.position.z<6.6:
		approach_speed=v
		approach_logged=true
		print("RY03_APPROACH hard=",hard_target," speed=",v," pos=",car.position)
	if not breakthrough and car.position.z>9.75 and car.linear_velocity.z>0:
		breakthrough=true
		print("RY03_BREAKTHROUGH speed=",v," approach=",approach_speed," pos=",car.position," hp=",car_hp)

# Log only successful, actual inventory transactions from the inherited authority.

func update_inspection_camera() -> void:
	var side:=inspection_side
	if side<1 or side>4:
		return
	var live_camera:=camera
	camera=inspection_probe
	var changed:=inspection_cached_side!=side
	if changed or tick-inspection_last_tick>=30:
		inspection_last_tick=tick
		inspection_cached_side=side
		var directions:Array[Vector3]=[Vector3.ZERO,Vector3.BACK,Vector3.RIGHT,Vector3.FORWARD,Vector3.LEFT]
		var dir:Vector3=directions[side]
		var lateral:=Vector3(-dir.z,0,dir.x)
		var bounds:=inspection_body_bounds()
		var center:=bounds.get_center()
		var half:=bounds.size*.5
		var longitudinal:=side==1 or side==3
		var extent:float=half.z if longitudinal else half.x
		var half_width:float=(half.x if longitudinal else half.z)*.76
		var basis:=car.global_basis.orthonormalized()
		var anchors:Array[Vector3]=[]
		# A conservative inset samples the actual current body silhouette, not
		# the missing intact bumper. Camera scoring still checks every ray.
		for h in [-.64,-.18,.30,.70]:
			for w in [-half_width,0.0,half_width]:
				anchors.append(car.global_position+basis*(center+dir*maxf(.05,extent-.13)+lateral*float(w)+Vector3.UP*float(h)*half.y))
		var corners:Array[Vector3]=[]
		for x in [bounds.position.x,bounds.end.x]:
			for y in [bounds.position.y,bounds.end.y]:
				for z in [bounds.position.z,bounds.end.z]:
					corners.append(car.global_position+basis*Vector3(x,y,z))
		var exclude:Array[RID]=[car.get_rid(),player.get_rid()]
		var space:=get_world_3d().direct_space_state
		var probe:=SphereShape3D.new()
		probe.radius=.24
		var target:=car.global_position+basis*center
		var best:=-INF
		var best_position:=target+Vector3.UP*8+dir*3
		var best_fov:=75.0
		var best_up:=Vector3.UP
		var best_mode:="requested"
		var best_visible:=-1
		var best_frame:=false
		var best_rect:=Rect2()
		var size:=get_viewport().get_visible_rect().size
		var safe:=Rect2(size*Vector2(.10,.25),size*Vector2(.80,.56))
		var complete:=false
		for height in [3.3,4.7,6.0,7.8,9.5]:
			if complete:
				break
			for angle in [0.0,25.0,-25.0,43.0,-43.0,60.0,-60.0]:
				if complete:
					break
				var orbit:=dir.rotated(Vector3.UP,deg_to_rad(angle))
				for radius in [7.0,5.8,4.5,3.0,1.8,1.1,.55]:
					var candidate:=target+basis*(orbit*float(radius)+Vector3.UP*float(height))
					var clearance:=PhysicsShapeQueryParameters3D.new()
					clearance.shape=probe
					clearance.transform=Transform3D(Basis.IDENTITY,candidate)
					clearance.collision_mask=3
					clearance.exclude=exclude
					if not space.intersect_shape(clearance,1).is_empty():
						continue
					var visible:=0
					for point in anchors:
						var ray:=PhysicsRayQueryParameters3D.create(candidate,point,3,exclude)
						ray.hit_from_inside=true
						if space.intersect_ray(ray).is_empty():
							visible+=1
					camera.global_position=candidate
					camera.look_at(target)
					for fov in [65.0,78.0,90.0]:
						camera.fov=fov
						var lo:=Vector2(INF,INF)
						var hi:=Vector2(-INF,-INF)
						var behind:=false
						for corner in corners:
							behind=behind or camera.is_position_behind(corner)
							var pixel:=camera.unproject_position(corner)
							lo=lo.min(pixel)
							hi=hi.max(pixel)
						var frame:=Rect2(lo,hi-lo)
						var fits:=not behind and safe.encloses(frame)
						var score:=float(visible)*100+(60 if fits else 0)-absf(angle)*.12-absf(float(radius)-5.8)*2.0-(float(height)-3.3)*1.0-absf(fov-75)*.25
						if score>best:
							best=score
							best_visible=visible
							best_frame=fits
							best_position=candidate
							best_fov=fov
							best_rect=frame
						if visible==anchors.size() and fits:
							complete=true
							break
					if complete:
						break
		# Do not conceal walls or detached parts. When a requested face is
		# physically occluded, find a genuinely clear elevated whole-body
		# alternative, label it explicitly, and preserve requested-face evidence.
		var requested_visible:=best_visible
		var requested_frame:=best_frame
		if best_visible<anchors.size() or not best_frame:
			var overview:Array[Vector3]=[]
			for x in [-.72,0.0,.72]:
				for z in [-.72,-.24,.24,.72]:
					overview.append(target+basis*Vector3(float(x)*half.x,half.y*.68,float(z)*half.z))
			var fallback_best:=-INF
			for height in [5.8,7.5,9.5,11.5]:
				for angle in [0.0,30.0,-30.0,60.0,-60.0,90.0,-90.0,180.0]:
					var orbit:=dir.rotated(Vector3.UP,deg_to_rad(angle))
					var candidate:=target+basis*(orbit*1.05+Vector3.UP*float(height))
					var clearance:=PhysicsShapeQueryParameters3D.new()
					clearance.shape=probe
					clearance.transform=Transform3D(Basis.IDENTITY,candidate)
					clearance.collision_mask=3
					clearance.exclude=exclude
					if not space.intersect_shape(clearance,1).is_empty():
						continue
					var visible:=0
					for point in overview:
						var ray:=PhysicsRayQueryParameters3D.create(candidate,point,3,exclude)
						ray.hit_from_inside=true
						if space.intersect_ray(ray).is_empty():
							visible+=1
					var up:=basis*dir
					camera.global_position=candidate
					camera.look_at(target,up)
					for fov in [55.0,65.0,78.0]:
						camera.fov=fov
						var lo:=Vector2(INF,INF)
						var hi:=Vector2(-INF,-INF)
						var behind:=false
						for corner in corners:
							behind=behind or camera.is_position_behind(corner)
							var pixel:=camera.unproject_position(corner)
							lo=lo.min(pixel)
							hi=hi.max(pixel)
						var frame:=Rect2(lo,hi-lo)
						var fits:=not behind and safe.encloses(frame)
						var score:=float(visible)*100+(60 if fits else 0)-absf(angle)*.1-absf(float(height)-7.5)
						if visible==overview.size() and fits and score>fallback_best:
							fallback_best=score
							best_visible=visible
							best_frame=fits
							best_position=candidate
							best_fov=fov
							best_rect=frame
							best_up=up
							best_mode="elevated alternative"
		inspection_cached=best_position
		inspection_aim=target
		inspection_up=best_up
		inspection_mode=best_mode
		inspection_visible=best_visible
		inspection_total=anchors.size()
		inspection_frame_ok=best_frame
		inspection_fov=best_fov
		if trace_mode and (changed or inspection_last_visible!=best_visible or tick%30==0):
			print("RY06_FRAMING tick=",tick," side=",["chase","front","left","rear","right"][side]," visible=",best_visible," total=",anchors.size()," frame_ok=",best_frame," rect=",best_rect," fov=",best_fov," local_bounds=",bounds," requested_visible=",requested_visible," requested_frame=",requested_frame," mode=",best_mode)
		inspection_last_visible=best_visible
	camera=live_camera
	present_camera(inspection_cached,inspection_aim,inspection_up,inspection_fov,1.0/60.0)

# Boss preference remains inside the inherited planted, visible, single-slot gate.
func npc_option6(a:Dictionary,policy:Dictionary,tuning:Dictionary,distance:float) -> Dictionary:
	var config:Dictionary=gp5.get("bosses",{}).get(a.id,{})
	if config.is_empty():
		return super.npc_option6(a,policy,tuning,distance)
	var boss:Dictionary={}
	for row in sim7.crowd.boss.values():
		if row.encounter==a.id:
			boss=row
			break
	if boss.is_empty():
		return super.npc_option6(a,policy,tuning,distance)
	var kind:String=config.skill
	var rule:Dictionary=gp5.powers[kind]
	var phase:=2 if float(a.hp)*10000.0<=float(config.hp_target)*float(config.phase_bp) else 1
	var cue:=int(a.get("seen_cue",-1))
	var seen_at:=int(a.get("cue_ready",0))-ceili(float(policy.reaction_ms)*.06)
	var cue_ready:bool=cue>=0 and cue!=int(a.get("ry07_skill_cue",-1)) and tick>=int(a.get("cue_ready",0)) and tick>=seen_at+ceili(float(boss.reaction_ms)*.06) and tick<=int(a.get("cue_expiry",0))
	var side:="R" if int(a.get("npc_serial",0))%2==0 else "L"
	var other:="L" if side=="R" else "R"
	if limb_level(a,"arm_"+side)>limb_level(a,"arm_"+other):
		side=other
	var clip:=kind+"_"+side
	if phase>=int(boss.phase_min) and cue_ready and tick>=int(a.get("ry07_skill_ready",0)) and distance<=float(rule.reach)/1000.0 and float(a.npc_stamina)>=float(rule.cost) and limb_level(a,"arm_"+side)<3 and clips.has(clip):
		var start:float=float(clips[clip].markers_s.contact_start)
		var duration:float=float(clips[clip].duration_s)
		var min_warning:float=float(boss.min_warning_ms)/1000.0
		var min_recovery:float=float(boss.min_authored_recovery_ms)/1000.0
		var after:float=duration-float(clips[clip].markers_s.contact_end)
		var rate:=minf(1.0,minf(start/maxf(.01,min_warning),after/maxf(.01,min_recovery)))
		var cd:=maxf(float(boss.cooldown_ms),float(rule.cooldown)*(float(config.phase2_cooldown_permille)/1000.0 if phase==2 else 1.0))
		var warning:="boss_warning_a" if kind=="shoulder_rush" else ("boss_warning_b" if kind=="rebound_spin" else "area_warning")
		return {"kind":kind,"side":side,"cost":float(rule.cost),"clip":clip,"boss":true,"rate":rate,"extra_recovery":float(boss.extra_recovery_ms)/1000.0,"warning":warning,"warning_ms":roundi(start/rate*1000),"cooldown_ms":cd,"phase":phase,"cue":cue}
	return super.npc_option6(a,policy,tuning,distance)

func release_npc_slot(a:Dictionary) -> void:
	var owned_slot:bool=npc_slot_owner==a.id
	super.release_npc_slot(a)
	if owned_slot and not sim7.is_empty():
		npc_slot_rest_until=maxi(npc_slot_rest_until,tick+ceili(float(sim7.crowd.rest_ms)*.06))

func boss_launch(source:Dictionary,target:Dictionary,dir:Vector3,kind:String) -> void:
	var key:=str(combat_epoch)+":"+str(source.id)+":"+str(source.npc_serial)+":"+str(target.id)
	if launch_events.has(key) or target.dolls.is_empty():
		return
	launch_events[key]=true
	var existing:=Vector2(4.5,2.0).length()*float(target.dolls.size())
	var rule:Dictionary=gp5.powers[kind]
	var extra:=maxf(0,minf(48.0,existing*float(rule.launch)/1000.0)-existing)
	var lift:=float(rule.lift)/1000.0
	for body in target.dolls:
		if is_instance_valid(body):
			body.apply_central_impulse((dir*sqrt(1-lift*lift)+Vector3.UP*lift)*extra/float(target.dolls.size()))
	if extra>0:
		play_kinetic("launch_rise")
	print("RY07_BOSS_LAUNCH actor=",source.id," target=",target.id," extra_Ns=",extra," tick=",tick)

func step_npc(a:Dictionary,dt:float) -> void:
	var b:CharacterBody3D=a.body
	a.cd=maxf(0,float(a.cd)-dt)
	a.guard_meter=minf(100,float(a.get("guard_meter",100))+dt*(0.0 if tick<int(a.get("guard_until",0)) else float(gp3.resources.guardRegen)))
	a.stagger=maxf(0,float(a.stagger)-dt)
	a.expiry=maxf(0,float(a.expiry)-dt)
	if a.terminal or a.down>0:
		a.npc_clip=""
		a.motor_velocity=Vector3.ZERO
		a.plant_count=0
		release_npc_slot(a)
		a.label.text="DEFEATED" if a.terminal else "Recovering..."
		return
	var cfg:Dictionary=archetypes[a.id]
	var delta:=planar(player.position-b.position)
	var dist:=delta.length()
	var direction:=delta.normalized()
	var tier:String=sim5.encounter_mapping.get(a.id,"brawler")
	var policy:Dictionary=sim5.tiers[tier]
	var tuning:Dictionary=sim6.tier_overrides[tier]
	var motor:Vector3=a.get("motor_velocity",Vector3.ZERO)
	var plant_count:int=a.get("plant_count",0)
	var root_delta:=Vector3.ZERO
	var committed:=not str(a.get("npc_clip","")).is_empty()
	a.npc_stamina=minf(100,float(a.get("npc_stamina",100))+dt*(0.0 if committed else float(gp3.resources.staminaRegen)))
	var vel:=Vector3.ZERO
	var state: String="READY"
	if a.aggressive and a.expiry>0 and dist<float(cfg.pursuit_m) and player_hp>0 and not seated:
		# Keep orientation fixed through the authored committed strike.
		if not committed:
			a.facing=direction
		observe_npc_cues(a,policy,dist,direction)
		if committed:
			state="COMMITTED"
			motor=Vector3.ZERO
			a.facing=a.get("commit_heading",a.facing)
			var rate:float=float(a.get("ry07_skill_rate",1.0))
			root_delta=authored_delta(str(a.npc_clip),float(a.npc_time),dt,rate,Vector3(a.facing))
			a.npc_time=float(a.npc_time)+dt*rate
			var clip:Dictionary=clips[a.npc_clip]
			if float(a.npc_time)<float(clip.markers_s.contact_start):
				state="WINDUP • "+str(a.get("npc_kind","light")).to_upper()
			pose(a,0,0)
			var tip:=npc_tip(a)
			if not bool(a.get("npc_hit",false)) and a.npc_time>=float(clip.markers_s.contact_start) and a.npc_time<=float(clip.markers_s.contact_end):
				for n in range(5):
					var sample:=Vector3(a.npc_prev).lerp(tip,float(n)/4)
					var hit:=posed_region(actors[0],sample,.27)
					if not hit.is_empty() and clear_strike(a,actors[0],sample) and actors[0].down<=0 and not shop_open:
						npc_damage(a,hit.region,sample,a.get("npc_kind","light")=="heavy")
						a.npc_hit=true
						break
			a.npc_prev=tip
			if not str(a.get("npc_clip","")).is_empty() and a.npc_time>=float(clip.duration_s):
				a.npc_clip=""
				release_npc_slot(a)
				a.cd=maxf(float(policy.recovery_floor_ms),float(tuning.extra_exposure_ms)+(float(tuning.high_extra_exposure_ms) if a.get("npc_kind","")=="high_kick" else 0.0))/1000
				a.cd=maxf(a.cd,float(a.get("ry07_skill_recovery",0.0)))
				a.ry07_skill_rate=1.0
				a.ry07_skill_recovery=0.0
				a.plant_count=0
				plant_count=0
				a.telegraph=0.0
				state="RECOVER"
				if trace_mode:
					print("RY06_NPC_END actor=",a.id," tier=",tier," ack=",a.npc_serial," tick=",tick," recovery_ms=",roundi(float(a.cd)*1000))
		elif a.stagger<=0 and a.blend<=0:
			var reach_band:=float(gp4.actions.kick.reach)/1000*float(tuning.approach_band_fraction)
			if motor.length()>.12 and dist<=reach_band+.20:
				state="BRAKE"
			if not npc_slot_owner.is_empty() and npc_slot_owner!=a.id and dist<=float(sim7.crowd.flank_max_m):
				# Close into the authored flank band, not an endless orbit at its outer edge.
				# Keep actual separation and use only collision-checked motor movement.
				var side:=1.0 if tier=="duelist" else -1.0
				var lateral:=Vector3(direction.z,0,-direction.x)*side
				var band:=float(sim7.crowd.flank_min_m)+.10
				var radial:=clampf((dist-band)*2.4,-1.2,1.5)
				var crowding:=false
				for other_actor in actors:
					if other_actor.id==a.id or other_actor.is_player or other_actor.terminal or other_actor.down>0:
						continue
					var other_delta:=planar(Vector3(other_actor.body.position)-b.position)
					if other_delta.length()<1.10 and other_delta.dot(direction)>-.25:
						crowding=true
						if absf(other_delta.dot(lateral))>.08 and other_delta.dot(lateral)>0:
							lateral=-lateral
				var flank:=direction*radial+lateral*(1.1 if crowding else .0)
				if flank.length()>.06:
					if not b.test_move(b.global_transform,flank.normalized()*.16):
						vel=flank.limit_length(1.6)*leg_mobility(a)
					elif not b.test_move(b.global_transform,lateral*.16):
						vel=lateral*.85*leg_mobility(a)
				state="FLANK"
				plant_count=0
			elif dist>reach_band+.08:
				vel=direction*minf((2.1 if tier=="heavy" else 3.1)*leg_mobility(a),sqrt(2.0*15.0*maxf(0,dist-reach_band)))
				state="APPROACH"
				plant_count=0
			elif motor.length()>float(sim6.limits.plant_speed_mps) or not b.is_on_floor():
				state="BRAKE"
				plant_count=0
			elif plant_count<ceili(float(tuning.plant_ms)*.06):
				state="PLANT"
				plant_count+=1
			elif a.cd<=0 and tick>=int(a.get("guard_until",0)) and tick>=int(a.get("guard_open_until",0)):
				if tick>=int(a.get("defense_window_until",0)):
					a.defense_used=0
					a.defense_window_until=tick+ceili(float(policy.defense_window_ms)*.06)
				var cue:=int(a.get("seen_cue",-1))
				var delayed:=cue>=0 and cue!=int(a.get("used_cue",-1)) and tick>=int(a.get("cue_ready",0)) and tick<=int(a.get("cue_expiry",0))
				var defended:=false
				if delayed:
					a.used_cue=cue
					var bonus:=int(policy.pattern_bonus) if int(a.get("light_streak",0))>=int(policy.pattern_threshold) else 0
					var chance:=mini(int(sim5.limits.defense_chance_cap),int(policy.defense_pct)+bonus)
					if int(a.get("defense_used",0))<int(policy.defense_tokens) and float(a.npc_stamina)>=float(sim5.limits.min_defense_stamina) and float(a.guard_meter)>=25 and npc_rng(a).randi_range(0,99)<chance:
						a.guard_until=tick+ceili(float(policy.guard_ms)*.06)
						a.defense_used=int(a.get("defense_used",0))+1
						a.npc_stamina=maxf(0,float(a.npc_stamina)-8)
						a.cd=float(policy.defense_recovery_ms)/1000
						state="GUARD"
						defended=true
						print("RY03_AI actor=",a.id," decision=guard tier=",tier," cue=",cue," tick=",tick," tokens=",a.defense_used," pattern=",a.light_streak)
				if not defended and npc_slot_owner.is_empty() and tick>=npc_slot_rest_until and tick>=int(a.get("decision_ready",0)) and float(a.npc_stamina)>=float(sim5.limits.min_attack_stamina) and clear_strike(a,actors[0],player.position+Vector3.UP*.85):
					a.decision_ready=tick+ceili(float(policy.decision_ms)*.06)
					var option:=npc_option6(a,policy,tuning,dist)
					if not option.is_empty():
						a.npc_serial=int(a.get("npc_serial",0))+1
						a.npc_kind=option.kind
						a.npc_clip=option.clip
						a.ry07_skill_rate=float(option.get("rate",1.0))
						a.ry07_skill_recovery=float(option.get("extra_recovery",0.0))
						if option.has("boss"):
							a.ry07_skill_ready=tick+ceili(float(option.cooldown_ms)*.06)
							a.ry07_skill_cue=option.cue
							play_kinetic(str(option.warning))
							print("RY07_BOSS_COMMIT actor=",a.id," skill=",option.kind," tick=",tick," warning_ms=",option.warning_ms," phase=",option.phase," slot=",a.id," cue=",option.cue)
						a.commit_heading=direction
						a.rig.rotation.y=atan2(direction.x,direction.z)
						if option.kind=="high_kick":
							a.high_ready=tick+ceili(float(sim6.limits.high_window_ms)*.06)
						a.npc_stamina-=float(option.cost)
						npc_slot_owner=a.id
						var timing:Dictionary=clips[a.npc_clip].markers_s
						a.npc_time=0.0
						a.npc_hit=false
						a.npc_prev=npc_tip(a)
						a.telegraph=float(clips[a.npc_clip].markers_s.contact_start)/float(a.ry07_skill_rate)
						state="WINDUP"
						print("RY03_AI actor=",a.id," decision=",a.npc_clip," range=",dist," tick=",tick," contact_at=",tick+ceili(float(timing.contact_start)*60/float(a.ry07_skill_rate))," tier=",tier," stamina=",a.npc_stamina," plant_ticks=",plant_count," ack=",a.npc_serial)
			elif tier=="duelist" and a.cd>0 and tick>=int(a.get("guard_until",0)) and dist<reach_band*.85:
				var side:=1.0 if int(tick/90)%2==0 else -1.0
				var lateral:=Vector3(direction.z,0,-direction.x)*side
				if not b.test_move(b.global_transform,lateral*.4):
					vel=lateral*1.15*leg_mobility(a)
					state="CIRCLE"
					plant_count=0
	else:
		a.aggressive=false
		a.npc_clip=""
		release_npc_slot(a)
	if not str(a.get("npc_clip","")).is_empty():
		motor=Vector3.ZERO
	else:
		motor=motor.move_toward(vel,dt*(15.0 if vel.length()<motor.length() else 9.0))
	a.motor_velocity=motor
	a.plant_count=plant_count
	a.knock=Vector3(a.knock).move_toward(Vector3.ZERO,dt*6)
	b.velocity=Vector3(motor.x+Vector3(a.knock).x+root_delta.x/dt,b.velocity.y-18*dt if not b.is_on_floor() else 0,motor.z+Vector3(a.knock).z+root_delta.z/dt)
	var before_move:=b.position
	b.move_and_slide()
	pose(a,dt,motor.length())
	if trace_mode and a.aggressive and tick%6==0:
		var active:bool=committed or not str(a.get("npc_clip","")).is_empty()
		var actual_m:=planar(b.position-before_move).length()
		var locked:float=Vector3(a.facing).dot(Vector3(a.get("commit_heading",a.facing))) if active else 1.0
		print("RY06_NPC_PROOF actor=",a.id," tier=",tier," tick=",tick," ack=",a.get("npc_serial",0)," state=",state.split(" ")[0]," committed=",active," range=",dist," mobility=",leg_mobility(a)," motor_mps=",motor.length()," recoil_mps=",planar(Vector3(a.knock)).length()," root_m=",root_delta.length()," actual_m=",actual_m," actual_mps=",actual_m/dt," locked_dot=",locked)
	a.label.text="%s  %d HP • %s" % [cfg.label,a.hp,state]
	if trace_mode and tick%30==0:
		print("RY04_ACTOR tick=",tick," actor=",a.id," tier=",tier," pos=",b.position," hp=",a.hp," mobility=",leg_mobility(a)," state=",state," speed=",planar(b.velocity).length()," light_streak=",a.get("light_streak",0))

func npc_damage(a:Dictionary,region:String,point:Vector3,heavy:bool) -> void:
	var p:Dictionary=actors[0]
	var dir:=planar(player.position-Vector3(a.body.position)).normalized()
	var front:bool=Vector3(p.facing).dot(-dir)>.45
	if front and parry_until>0 and tick<=parry_until and tick>=int(p.get("guard_open_until",0)) and guard_meter>=25 and player_stamina>=8 and attack_elapsed<0 and p.stagger<=0 and tick>=dodge_until and not p.terminal:
		parry_until=0
		player_stamina-=8
		a.npc_clip=""
		release_npc_slot(a)
		a.telegraph=0.0
		a.stagger=.45
		a.cd=.65
		a.guard_until=0
		a.guard_open_until=tick+60
		a.knock=Vector3(-dir)*1.2
		counter_target=a.id
		counter_until=tick+90
		parry_count+=1
		parry_flash_until=tick+30
		last_guard_recoil=tick+22
		guard_recoil_clip="guard_recoil_L" if Vector3(p.facing).cross(dir).y>0 else "guard_recoil_R"
		play_sound("guard",-3)
		preset_fx(point,"effective")
		var burst:=Label3D.new()
		arena.add_child(burst)
		burst.global_position=point+Vector3.UP*.50
		burst.billboard=BaseMaterial3D.BILLBOARD_ENABLED
		burst.text="PARRY!"
		burst.font_size=60
		burst.outline_size=12
		burst.modulate=Color("#8ff5ff")
		var tw:=burst.create_tween()
		tw.tween_property(burst,"position",burst.position+Vector3.UP*.55,.65)
		tw.parallel().tween_property(burst,"modulate:a",0.0,.65)
		tw.tween_callback(burst.queue_free)
		notify("PARRY! Counter opening • +50 percentage points critical chance")
		print("RY04_PARRY_SUCCESS tick=",tick," actor=",a.id," count=",parry_count)
		return
	var guard:bool=Input.is_physical_key_pressed(KEY_B) and front and guard_meter>=25 and player_stamina>=8 and tick>=int(p.get("guard_open_until",0)) and attack_elapsed<0 and p.stagger<=0 and tick>=dodge_until and not p.terminal
	var kind:String=str(a.get("npc_kind","heavy" if heavy else "light"))
	var rule:Dictionary=combat_rules.actions[kind]
	var side:="L" if str(a.npc_clip).contains("_L") else "R"
	var amount:=maxi(1,roundi(float(rule.hp)*.65*limb_power(a,("leg_" if kind in ["kick","high_kick"] else "arm_")+side)*(.28 if guard else 1.0)-float(stats.armor)*.1))
	amount=mini(player_hp,amount)
	if guard:
		player_stamina=maxf(0,player_stamina-8)
		var guard_limb:="arm_L" if p.facing.cross(dir).y>0 else "arm_R"
		guard_meter=maxf(0,guard_meter-float(gp3.actions[kind].wear)*float(gp3.limbs.guardWear[limb_level(p,guard_limb)])/1000)
		last_guard_recoil=tick+22
		guard_recoil_clip="guard_recoil_L" if Vector3(p.facing).cross(dir).y>0 else "guard_recoil_R"
		if guard_meter<float(gp3.resources.rearm)/1000:
			guard_meter=0.0
			p.guard_open_until=tick+ceili(float(gp3.resources.guardBreak)*.06)
			parry_until=0
			notify("GUARD BROKEN • Recover before blocking")
			print("RY04_GUARD_BREAK actor=player")
		region="arm_L" if p.facing.cross(dir).y>0 else "arm_R"
	var points:Dictionary=p.get("injury_points",{})
	points[region]=mini(100,int(points.get(region,0))+roundi(float(rule.injury)*(.75 if guard else 1.4)))
	p.injury_points=points
	if region.begins_with("leg"):
		p.leg_damage=int(points[region])
		p.injury_leg=region
	if int(points[region])>=20:
		add_injury(p,region)
		update_limb_indicator(p,region,int(points[region]))
	var boss_power:bool=gp5.powers.has(kind) and gp5.powers[kind].has("boss")
	var high_down:bool=(kind=="high_kick" or (boss_power and gp5.powers[kind].has("launch"))) and not guard and not p.terminal and p.stagger<=0 and amount>0 and roundi(float(rule.poise)*limb_poise(a,("leg_" if kind=="high_kick" else "arm_")+side))>=int(combat_rules.poise.down_threshold)
	damage_actor(p,amount,dir,high_down)
	if high_down and not p.terminal:
		if boss_power:
			boss_launch(a,p,dir,kind)
		else:
			apply_npc_launch(a,p,dir)
	if not guard:
		if not power_active.is_empty():
			finish_power(true)
		charge_tick=-1
		power_pending=""
		attack_elapsed=-1
		attack_buffer=0
		combo_hits.clear()
		queued_combo=false
		queued_kick=false
		queued_high=false
		high_active=false
		parry_until=0
		active_clip=""
		kicking=false
		grounded_action=false
		print("RY04_CHAIN_INTERRUPT tick=",tick," actor=",a.id)
	if guard and not p.terminal:
		p.stagger=0
		p.knock=Vector3(p.knock)*.25
	enemy_hits+=1
	play_kinetic("guard_clack" if guard else ("fight_heavy" if boss_power or heavy else "fight_light"))
	damage_fx(point,amount,"resisted" if guard else "hit")
	print("TOYBOX_CONTACT ",a.id,"->player hp=",player_hp)
	if boss_power:
		print("RY07_BOSS_HIT actor=",a.id," skill=",kind," damage=",amount," guard=",guard," tick=",tick)
	print("RY03_NPC_HIT actor=",a.id," region=",region," damage=",amount," guard=",guard," actual_pose=true"," kind=",kind)
