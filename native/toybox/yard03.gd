extends "res://yard02.gd"
# Separate experiment; prior scenes and code unchanged.
var hard_target := false
var panels: Array[RigidBody3D] = []
var panel_origins: Dictionary = {}
var panel_moved: Dictionary = {}
var breakthrough := false
var approach_speed := 0.0
var approach_logged := false
var car_meshes: Array[Dictionary] = []
var deform: Dictionary = {"front":0.0,"rear":0.0,"left":0.0,"right":0.0}
var last_stage: Dictionary = {}
var combo_hits: Array[String] = []
var combo_deadline := 0
var combo_serial := 0
var prev_hit_count := 0
var prev_attack_count := 0
var dodge_until := 0
var dodge_ready := 0
var combat_focus := false
var player_stamina := 100.0
var aim_body := false
var last_contact_guard := false
var gp3:Dictionary={}
var sim5:Dictionary={}
var inspect_car:=false
var weapon_recovery:=0.0

func _ready() -> void:
	gp3=read_json("res://assets/gp003_rules.json")
	sim5=read_json("res://assets/sim005_policies.json")
	super._ready()
	for l in title_panel.find_children("*","Label",true,false):
		if l.text=="RAINLINE YARD 02":
			l.text="RAINLINE YARD 03"
	print("RY03_DATA gp=",gp3.get("version","missing")," sim=",sim5.get("asset_version","missing"))

func reset_arena() -> void:
	panels.clear()
	panel_origins.clear()
	panel_moved.clear()
	car_meshes.clear()
	deform={"front":0.0,"rear":0.0,"left":0.0,"right":0.0}
	last_stage.clear()
	breakthrough=false
	approach_logged=false
	approach_speed=0
	combo_hits.clear()
	combo_deadline=0
	prev_hit_count=hit_count
	prev_attack_count=attack_count
	dodge_until=0
	dodge_ready=0
	combat_focus=false
	inspect_car=false
	weapon_recovery=0
	player_stamina=100.0
	aim_body=false
	super.reset_arena()
	car.set("min_impulse",1.0)
	# Remove original static wall from tree BEFORE adding real dynamic target.
	if is_instance_valid(wall):
		arena.remove_child(wall)
		wall.queue_free()
		wall=null
	if hard_target:
		wall=static_box(Vector3(7,1,9),Vector3(3.6,2,.45),Color("#59636a"))
		wall.name="ReinforcedTestBarrier"
		wall.set_meta("hard_target",true)
		for x in [-1.4,-.7,0,.7,1.4]:
			mesh_box(wall,Vector3(x,0,-.24),Vector3(.20,1.9,.035),Color("#aeb8b9"))
	else:
		for row in range(3):
			for col in range(4):
				var p:=Vector3(7+(float(col)-1.5)*.81,.31+float(row)*.625,9)
				var b:=rigid_box(p,Vector3(.80,.62,.28),Color("#cbb387") if row%2==0 else Color("#a99875"),7.0)
				b.name="BreakawayPanel_"+str(row)+"_"+str(col)
				b.set_meta("weak_panel",true)
				b.continuous_cd=true
				b.contact_monitor=true
				b.max_contacts_reported=8
				b.linear_damp=.12
				b.angular_damp=.18
				var pm:=PhysicsMaterial.new()
				pm.friction=.55
				pm.bounce=.05
				b.physics_material_override=pm
				mesh_box(b,Vector3(0,0,-.15),Vector3(.72,.065,.025),Color("#e5c678"))
				panels.append(b)
				panel_origins[b.get_instance_id()]=p
	sign_at(Vector3(7,2.6,8.8),"REINFORCED • STOP" if hard_target else "BREAKAWAY • DRIVE THROUGH",34,Color("#ffdb9b"),true)
	cache_car_meshes(active_car_visual)
	print("RY03_TARGET hard=",hard_target," panels=",panels.size()," chassis_mass=",car.mass)
	notify("C switches breakaway / reinforced target and resets. T resets current target.")

func cache_car_meshes(root:Node3D) -> void:
	if root is MeshInstance3D and root.mesh is ArrayMesh:
		var n:Node=root
		var wheel:=false
		while n!=active_car_visual and is_instance_valid(n):
			if "wheel" in str(n.name).to_lower():
				wheel=true
			n=n.get_parent()
		if not wheel:
			car_meshes.append({"node":root,"mesh":root.mesh,"local":active_car_visual.global_transform.affine_inverse()*root.global_transform})
	for child in root.get_children():
		if child is Node3D:
			cache_car_meshes(child)

func region_deform(point:Vector3,dv:float,hard:bool) -> void:
	var local:=car.to_local(point)
	var region: String="front" if local.z>1.15 else ("rear" if local.z< -1.15 else ("left" if local.x>0 else "right"))
	var add:=clampf(dv*(.10 if hard else .075),.025,.7)
	deform[region]=minf(1,float(deform[region])+add)
	var stage:=floori(float(deform[region])*4)
	if stage<=int(last_stage.get(region,0)):
		return
	last_stage[region]=stage
	for row in car_meshes:
		var v:MeshInstance3D=row.node
		if not is_instance_valid(v) or not active_car_visual.is_ancestor_of(v):
			continue
		var src_mesh:ArrayMesh=row.mesh
		var mesh:=ArrayMesh.new()
		var trans:Transform3D=row.local
		var inv:=trans.affine_inverse()
		for k in range(src_mesh.get_surface_count()):
			var arrays:=src_mesh.surface_get_arrays(k)
			var verts:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			for i in range(verts.size()):
				var p:=trans*verts[i]
				var q:=p
				var f:=smoothstep(.85,2.35,p.z)*float(deform.front)
				var rear:=smoothstep(.85,2.35,-p.z)*float(deform.rear)
				var left:=smoothstep(.35,.95,p.x)*float(deform.left)
				var right:=smoothstep(.35,.95,-p.x)*float(deform.right)
				q.z-=.68*f
				q.z+=.56*rear
				q.y+=f*(.32+.16*sin(p.x*7+p.z*4))*smoothstep(.25,.95,p.y)
				q.x-=.32*left
				q.x+=.32*right
				verts[i]=inv*q
			arrays[Mesh.ARRAY_VERTEX]=verts
			mesh.add_surface_from_arrays(src_mesh.surface_get_primitive_type(k),arrays)
			mesh.surface_set_material(k,src_mesh.surface_get_material(k))
		v.mesh=mesh
	print("RY03_DEFORM region=",region," stage=",stage," amount=",deform[region]," nodes=",car_meshes.size())
	if is_instance_valid(bumper) and (float(deform.front)>.42 or car_hp<75):
		detach_bumper()

func process_impacts() -> void:
	# Sum the contact manifold for each collider per solver observation.
	var groups:Dictionary={}
	for e in impact_queue:
		var id:=int(e.body)
		if not groups.has(id):
			groups[id]=e.duplicate()
		else:
			groups[id].impulse=Vector3(groups[id].impulse)+Vector3(e.impulse)
	for id in groups:
		var e:Dictionary=groups[id]
		var body:=instance_from_id(id) as Node3D
		if not is_instance_valid(body) or body.has_meta("ground"):
			continue
		var impulse:Vector3=e.impulse
		var dv:=planar(impulse).length()/car.mass
		var normal_speed:=absf(Vector3(e.relative).dot(Vector3(e.normal)))
		if dv<.06 or normal_speed<1.25 or absf(Vector3(e.normal).y)>.75 or tick-int(last_contact_tick.get(id,-999))<12:
			continue
		last_contact_tick[id]=tick
		var weak:=body.has_meta("weak_panel")
		var hard:=body is StaticBody3D
		var loss:=clampi(roundi(dv*(4.5 if hard else (2.0 if weak else 3.0))),1,45)
		car_hp=maxi(0,car_hp-loss)
		crash_count+=1
		crash_audio(maxf(dv,.6))
		camera_kick=maxf(camera_kick,clampf(dv*.045,.04,.32))
		var point:Vector3=e.point
		# Local contact position accessor is world-space in Godot's direct state;
		# reject an implausible point instead of deforming the wrong end.
		if point.distance_to(car.global_position)>4:
			point=car.global_position+car.global_basis.z*1.8
		region_deform(point,dv,hard)
		print("RY03_IMPACT body=",body.name," weak=",weak," hard=",hard," dv=",dv," impulse=",impulse," speed=",planar(car.linear_velocity).length()," hp=",car_hp)
		print("TOYBOX_CAR_DAMAGE hp=",car_hp," pre_speed=",absf(Vector3(e.relative).dot(Vector3(e.normal)))," body=",body.name)
		if dv>1.8:
			impact_mark(point,true)
	impact_queue.clear()

func fracture_wall() -> void:
	# Reinforced comparison target must never fracture; weak target is already dynamic.
	return

func drive(dt:float,move:Vector3) -> void:
	# Keep existing force controller; damage reduces propulsion through integrity.
	super.drive(dt,move)
	var v:=planar(car.linear_velocity).length()
	if not approach_logged and car.position.z>=5.5 and car.position.z<6.6:
		approach_speed=v
		approach_logged=true
		print("RY03_APPROACH hard=",hard_target," speed=",v," pos=",car.position)
	if not breakthrough and car.position.z>9.75 and car.linear_velocity.z>0:
		breakthrough=true
		print("RY03_BREAKTHROUGH speed=",v," approach=",approach_speed," pos=",car.position," hp=",car_hp)

func _unhandled_key_input(e:InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode==KEY_X:
			inspect_car=not inspect_car
			return
		if e.keycode==KEY_C:
			hard_target=not hard_target
			reset_arena()
			return
		if e.keycode==KEY_F and not seated:
			combat_focus=not combat_focus
			notify("Combat focus "+("ON" if combat_focus else "OFF"))
			return
		if e.keycode==KEY_R and not seated:
			aim_body=not aim_body
			notify("Aim: "+("BODY" if aim_body else "HIGH"))
			return
		if e.keycode==KEY_Q and player_stamina>=float(gp3.evade.cost)/1000 and not seated and not shop_open and tick>=dodge_ready and attack_elapsed<0 and actors[0].down<=0:
			var side:=float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D))
			var f:Vector3=actors[0].facing
			var direction:=Vector3(f.z,0,-f.x)*side if absf(side)>.1 else -f
			actors[0].knock=direction*4.8
			dodge_until=tick+ceili(float(gp3.evade.commit)*.06)
			dodge_ready=tick+ceili(float(gp3.evade.cooldown)*.06)
			player_stamina-=float(gp3.evade.cost)/1000
			print("RY03_EVADE dir=",direction," tick=",tick)
			return
	super._unhandled_key_input(e)

func pose(a:Dictionary,dt:float,speed:float) -> void:
	if a.is_player and combat_focus and not seated and attack_elapsed<0:
		var target:Dictionary={}
		var nearest:=5.0
		for other in actors:
			if other.is_player or other.terminal:
				continue
			var d:=planar(Vector3(other.body.position)-player.position)
			if d.length()<nearest:
				nearest=d.length()
				target=other
		if not target.is_empty():
			a.facing=planar(Vector3(target.body.position)-player.position).normalized()
	super.pose(a,dt,speed)
	if not a.is_player and not str(a.get("npc_clip","")).is_empty() and a.down<=0:
		sample_clip(a,str(a.npc_clip),float(a.npc_time),1.0)
	if a.is_player and aim_body and attack_elapsed>=0 and not kicking and not grounded_action:
		var sk:Skeleton3D=a.sk
		var id:=sk.find_bone("chest")
		if id>=0:
			sk.set_bone_pose_rotation(id,sk.get_bone_pose_rotation(id)*Quaternion(Vector3.RIGHT,.27))
			sk.force_update_all_bone_transforms()
	if a.is_player and tick<dodge_until and a.down<=0:
		var sk:Skeleton3D=a.sk
		var id:=sk.find_bone("spine")
		if id>=0:
			sk.set_bone_pose_rotation(id,sk.get_bone_pose_rotation(id)*Quaternion(Vector3.RIGHT,.30))
			sk.force_update_all_bone_transforms()

func attack_step(dt:float) -> void:
	var prior:=attack_count
	var prev:=hit_count
	var previous_clip:=active_clip
	if attack_elapsed<0 and attack_buffer>0 and cooldown<=0:
		var kind:="kick" if kick_buffer else ("heavy" if buffered_heavy else "light")
		var cost:=float(gp3.actions[kind].cost)
		if kind=="heavy" and equipped.tool==gp3.tool.id:
			cost+=float(gp3.tool.costExtra)
		if player_stamina<cost:
			attack_buffer=0
			notify("Recover stamina")
			return
		player_stamina-=cost
	super.attack_step(dt)
	if previous_clip!="" and active_clip=="" and previous_clip=="heavy_swing" and equipped.tool==gp3.tool.id:
		cooldown+=float(gp3.tool.recoveryExtra)/1000
	if tick>combo_deadline:
		combo_hits.clear()
	if attack_count>prior:
		print("RY03_COMMIT clip=",active_clip," buffered_chain=",combo_hits)
	if hit_count>prev and last_contact_guard:
		combo_hits.clear()
	elif hit_count>prev:
		var kind:="kick" if kicking else ("heavy" if attack_heavy else "light")
		combo_hits.append(kind)
		combo_deadline=tick+ceili((float(gp3.combo.buffer)+float(gp3.combo.grace)+650)*.06)
		if combo_hits.size()>3:
			combo_hits.pop_front()
		if combo_hits==["light","light","heavy"] or (combo_hits.size()>=2 and combo_hits[-2]=="light" and combo_hits[-1]=="kick"):
			combo_serial+=1
			print("RY03_COMBO sequence=",combo_hits," serial=",combo_serial)
			notify("COMBINATION!  "+str(combo_serial))
			combo_hits.clear()
	elif previous_clip!="" and active_clip=="" and not strike_done:
		combo_hits.clear()

func _physics_process(dt:float) -> void:
	step_ry03(dt)
	if not presentation_ready or quitting:
		return
	for b in panels:
		if is_instance_valid(b) and not panel_moved.has(b.get_instance_id()) and (b.position-Vector3(panel_origins[b.get_instance_id()])).length()>.65:
			panel_moved[b.get_instance_id()]=true
			print("RY03_PANEL moved=",panel_moved.size()," body=",b.name," velocity=",b.linear_velocity)
	if trace_mode and tick%30==0:
		print("RY03_STATUS hard=",hard_target," panels_moved=",panel_moved.size()," car=",car.position," speed=",planar(car.linear_velocity).length()," integrity=",car_hp)
	toast.text="Panels %d/12 • Cargo %d/6 • Combo %d" % [panel_moved.size(),cascade_count,combo_serial]
	top_line.text+="  •  STAMINA "+str(roundi(player_stamina))
	if seated:
		bottom_line.text="%.0f km/h  •  %d%% integrity  •  C compares target  •  Brake + E exit" % [planar(car.linear_velocity).length()*3.6,car_hp]
	elif message_time<=0:
		bottom_line.text="F focus • Q evade • R aim high/body • J/K/L attacks • C compare • T reset"

# Posed anatomical segments, evaluated in world coordinates. Actor contact has one authority.
func posed_region(a:Dictionary,tip:Vector3,radius:float) -> Dictionary:
	var sk:Skeleton3D=a.sk
	if sk==null:
		return {}
	var parts:=[["head","head","head",.22],["torso","pelvis","neck",.14],["arm_L","upper_arm_L","forearm_L",.09],["arm_L","forearm_L","hand_L",.09],["arm_R","upper_arm_R","forearm_R",.09],["arm_R","forearm_R","hand_R",.09],["leg_L","thigh_L","shin_L",.10],["leg_L","shin_L","foot_L",.10],["leg_R","thigh_R","shin_R",.10],["leg_R","shin_R","foot_R",.10]]
	var best:Dictionary={}
	var distance:=INF
	for row in parts:
		var i:=sk.find_bone(row[1])
		var j:=sk.find_bone(row[2])
		if i<0 or j<0:
			continue
		var p:=sk.global_transform*sk.get_bone_global_pose(i).origin
		var q:=sk.global_transform*sk.get_bone_global_pose(j).origin
		if row[0]=="head":
			p+=Vector3.UP*.09
			q=p
		var nearest:=p if p.distance_squared_to(q)<.00001 else Geometry3D.get_closest_point_to_segment(tip,p,q)
		var gap:=tip.distance_to(nearest)-float(row[3])
		if gap<=radius and gap<distance:
			distance=gap
			best={"region":row[0],"gap":gap,"point":nearest}
	return best

func clear_strike(source:Dictionary,target:Dictionary,tip:Vector3) -> bool:
	var ray:=PhysicsRayQueryParameters3D.create(Vector3(source.body.position)+Vector3(0,.85,0),tip,3)
	ray.exclude=[source.body.get_rid(),target.body.get_rid()]
	var excludes:Array[RID]=[source.body.get_rid(),target.body.get_rid()]
	for b in target.dolls:
		if is_instance_valid(b):
			excludes.append(b.get_rid())
	ray.exclude=excludes
	return get_world_3d().direct_space_state.intersect_ray(ray).is_empty()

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
		if candidate.is_player or candidate.terminal or not clear_strike(actors[0],candidate,tip):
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
			if grounded_action and candidate.blend<=0:
				continue
			var hit:=posed_region(candidate,tip,radius)
			if not hit.is_empty() and float(hit.gap)<best:
				best=float(hit.gap)
				selected=candidate
				target=candidate.body
				region=hit.region
				grounded=false
	if selected.is_empty():
		return prop_contact(tip,radius)
	var a:=selected
	var dir:=planar(target.global_position-player.position).normalized()
	var kind := "grounded" if grounded_action else ("kick" if kicking else ("heavy" if attack_heavy else "light"))
	if (grounded and not grounded_action) or (grounded_action and not grounded and a.blend<=0):
		return false
	var rule: Dictionary = combat_rules.actions[kind]
	var profile: Dictionary = combat_rules.profiles.get(a.id,combat_rules.profiles.neutral)
	var affinity := int(profile.affinity.get(kind,1000))
	var ticket := critical_roll(a.id)
	var crit := ticket<int(rule.critical_bp)
	var immune: bool = kind in profile.immune
	var outcome := "immune" if immune else ("critical" if crit else ("effective" if affinity>1000 else ("resisted" if affinity<1000 else "hit")))
	var guard: bool = tick<int(a.get("guard_until",0)) and Vector3(a.facing).dot(-dir)>.45
	last_contact_guard=guard
	var tool_damage:=float(gp3.tool.damage)/1000 if equipped.tool==gp3.tool.id and kind=="heavy" else 1.0
	var raw := float(rule.hp)*float(stats.strength)/100*tool_damage*limb_power(actors[0],"leg_R" if kicking else "arm_R")*float(affinity)/1000*(1.5 if crit else 1.0)*(.35 if guard else 1.0)
	var actual := 0 if immune else mini(int(a.hp),clampi(roundi(raw),int(combat_rules.damage.min_positive),int(combat_rules.damage.max_per_hit)))
	var tool_poise:=float(gp3.tool.poise)/1000 if equipped.tool==gp3.tool.id and kind=="heavy" else 1.0
	var poise := roundi(float(rule.poise)*float(stats.power)/100*tool_poise*float(profile.poise_permille)/1000*(.2 if guard else 1.0))
	var protected: bool = tick<int(a.get("protected_tick",0)) or a.stagger>0 or guard
	var recoil := .22 if protected else 1.0
	a.aggressive=true
	a.expiry=float(archetypes[a.id].retaliation_ms)/1000
	var old_telegraph: float=a.telegraph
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
			if not a.terminal:
				if protected:
					a.telegraph=old_telegraph
					a.stagger=0
					a.knock=Vector3(a.knock)*recoil
				elif not down:
					a.stagger=float(combat_rules.poise.stagger_ms)/1000
					a.protected_tick=tick+ceili(float(combat_rules.poise.stagger_ms+combat_rules.poise.protected_after_ms)*.06)
		var points: Dictionary=a.get("injury_points",{})
		points[region]=mini(100,int(points.get(region,0))+maxi(1,roundi(float(rule.injury)*float(affinity)/1000*(.25 if guard else 1.0))))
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
	hit_count+=1
	hit_serial+=1
	camera_kick=.18 if crit else (.13 if attack_heavy else .065)
	combat_audio(outcome,guard,grounded,kicking,crit,affinity,actual)
	if crit and affinity<1000:
		schedule_layer("critical",-8,1,2)
	elif crit and affinity>1000:
		schedule_layer("effective",-10,3,2)
	damage_fx(tip,actual,outcome)
	if protected and actual>0:
		preset_fx(tip,"stagger_resisted")
	notify("%s  %s  -%d HP" % [archetypes[a.id].label,outcome.to_upper(),actual])
	print("TOYBOX_CONTACT player->",a.id," hp=",a.hp," heavy=",attack_heavy," sweep=true tick=",tick," tip=",tip)
	print("RY03_HIT serial=",hit_serial," region=",region," outcome=",outcome," damage=",actual," kick=",kicking," grounded=",grounded," affinity=",affinity," crit=",crit," ticket=",ticket," protected=",protected," clip=",active_clip)
	return true

func prop_contact(tip:Vector3,radius:float) -> bool:
	var q:=PhysicsShapeQueryParameters3D.new()
	var sp:=SphereShape3D.new()
	sp.radius=radius
	q.shape=sp
	q.transform=Transform3D(Basis.IDENTITY,tip)
	q.collision_mask=1
	q.exclude=[player.get_rid()]
	for h in get_world_3d().direct_space_state.intersect_shape(q,24):
		var b:=h.collider as RigidBody3D
		if not is_instance_valid(b) or b==car:
			continue
		var ray:=PhysicsRayQueryParameters3D.create(player.position+Vector3(0,.85,0),tip,1)
		ray.exclude=[player.get_rid()]
		var obs:=get_world_3d().direct_space_state.intersect_ray(ray)
		if not obs.is_empty() and obs.collider!=b:
			continue
		var force:=float(stats.power)*(.15 if equipped.tool=="gp.tool.puff" else .085)
		b.apply_central_impulse(Vector3(actors[0].facing)*force+Vector3.UP*1.4)
		play_sound("toy",-4)
		impact_mark(tip,attack_heavy)
		print("RY03_PROP body=",b.name," tool=",equipped.tool," impulse=",force)
		return true
	return false

func limb_power(a:Dictionary,region:String) -> float:
	var points:=float(a.get("injury_points",{}).get(region,0))
	var level:=0 if points<20 else (1 if points<45 else (2 if points<70 else 3))
	var values:Array=gp3.limbs.legDamage if region.begins_with("leg") else gp3.limbs.armDamage
	return float(values[level])/1000

func leg_mobility(a:Dictionary) -> float:
	var p:Dictionary=a.get("injury_points",{})
	return clampf(1-maxf(float(p.get("leg_L",0)),float(p.get("leg_R",0)))*.006,.40,1.0)

func update_limb_indicator(a:Dictionary,region:String,points:int) -> void:
	var labels:Dictionary=a.get("limb_labels",{})
	var l:Label3D
	if labels.has(region):
		l=labels[region]
	else:
		var joint:Dictionary={"head":"head","torso":"chest","arm_L":"forearm_L","arm_R":"forearm_R","leg_L":"shin_L","leg_R":"shin_R"}
		var sk:Skeleton3D=a.sk
		var node:=BoneAttachment3D.new()
		node.bone_name=joint[region]
		sk.add_child(node)
		l=Label3D.new()
		node.add_child(l)
		l.position=Vector3(.17,0,0)
		l.billboard=BaseMaterial3D.BILLBOARD_ENABLED
		l.font_size=24
		l.outline_size=8
		labels[region]=l
		a.limb_labels=labels
	l.text=region.replace("_"," ").to_upper()+" "+str(points)
	l.modulate=Color("#ff997e") if points>=45 else Color("#e9c17d")
	l.visible=injury_effects

func attack_tip(a:Dictionary) -> Vector3:
	var tip:=super.attack_tip(a)
	if a.is_player and equipped.tool==gp3.tool.id and attack_heavy and not kicking and not grounded_action:
		tip+=Vector3(a.facing)*float(gp3.tool.reachBonus)/1000
	return tip

func npc_tip(a:Dictionary) -> Vector3:
	var sk:Skeleton3D=a.sk
	var id:=sk.find_bone("hand_R")
	return sk.global_transform*sk.get_bone_global_pose(id)*Vector3(0,0,.12)

func step_npc(a:Dictionary,dt:float) -> void:
	var b:CharacterBody3D=a.body
	a.cd=maxf(0,float(a.cd)-dt)
	a.stagger=maxf(0,float(a.stagger)-dt)
	a.expiry=maxf(0,float(a.expiry)-dt)
	if a.terminal or a.down>0:
		a.npc_clip=""
		a.label.text="DEFEATED" if a.terminal else "Recovering..."
		return
	var cfg:Dictionary=archetypes[a.id]
	var delta:=planar(player.position-b.position)
	var dist:=delta.length()
	var direction:=delta.normalized()
	var tier:String=sim5.encounter_mapping.get(a.id,"brawler")
	var policy:Dictionary=sim5.tiers[tier]
	var heavy:bool=tier=="heavy" or (tier=="brawler" and int(a.get("npc_serial",0))%3==2)
	var vel:=Vector3.ZERO
	var state: String="READY"
	if a.aggressive and a.expiry>0 and dist<float(cfg.pursuit_m) and player_hp>0 and not seated:
		a.facing=direction
		if tick>=int(a.get("sense_at",0)):
			a.sense_at=tick+ceili(float(policy.reaction_ms)*.06)
			a.sensed_attack=attack_elapsed>=0
		if not str(a.get("npc_clip","")).is_empty():
			state="COMMITTED"
			a.npc_time=float(a.npc_time)+dt
			var clip:Dictionary=clips[a.npc_clip]
			pose(a,0,0)
			var tip:=npc_tip(a)
			if not bool(a.get("npc_hit",false)) and a.npc_time>=float(clip.markers_s.contact_start) and a.npc_time<=float(clip.markers_s.contact_end):
				for n in range(5):
					var sample:=Vector3(a.npc_prev).lerp(tip,float(n)/4)
					var hit:=posed_region(actors[0],sample,.27)
					if not hit.is_empty() and clear_strike(a,actors[0],sample) and actors[0].down<=0 and not shop_open:
						npc_damage(a,hit.region,sample,a.npc_clip=="heavy_swing")
						a.npc_hit=true
						break
			a.npc_prev=tip
			if a.npc_time>=float(clip.duration_s):
				a.npc_clip=""
				a.cd=float(policy.recovery_floor_ms)/1000
				a.telegraph=0.0
				state="RECOVER"
		elif a.stagger<=0:
			if dist>float(policy.near_m)+.12:
				vel=direction*(2.1 if heavy else 3.1)*leg_mobility(a)
				state="APPROACH"
			elif a.cd<=0 and tick>=int(a.get("guard_until",0)):
				if bool(a.get("sensed_attack",false)) and tick>=int(a.get("defense_ready",0)) and seed_rng.randi_range(0,99)<int(policy.defense_pct):
					a.guard_until=tick+ceili(float(policy.guard_ms)*.06)
					a.defense_ready=tick+ceili(float(policy.defense_window_ms)*.06)
					a.cd=float(policy.defense_recovery_ms)/1000
					state="GUARD"
					print("RY03_AI actor=",a.id," decision=guard")
				else:
					a.npc_serial=int(a.get("npc_serial",0))+1
					a.npc_clip="heavy_swing" if heavy else "light_swing"
					a.npc_time=0.0
					a.npc_hit=false
					a.npc_prev=npc_tip(a)
					a.telegraph=float(clips[a.npc_clip].markers_s.contact_start)
					state="WINDUP"
					print("RY03_AI actor=",a.id," decision=",a.npc_clip," range=",dist)
			elif tier=="duelist" and a.cd>0:
				var side:=1.0 if int(tick/90)%2==0 else -1.0
				vel=Vector3(direction.z,0,-direction.x)*side*1.15*leg_mobility(a)
				state="CIRCLE"
	else:
		a.aggressive=false
		a.npc_clip=""
	a.knock=Vector3(a.knock).move_toward(Vector3.ZERO,dt*6)
	b.velocity=Vector3(vel.x+Vector3(a.knock).x,b.velocity.y-18*dt if not b.is_on_floor() else 0,vel.z+Vector3(a.knock).z)
	b.move_and_slide()
	pose(a,dt,vel.length())
	a.label.text="%s  %d HP • %s" % [cfg.label,a.hp,state]

func npc_damage(a:Dictionary,region:String,point:Vector3,heavy:bool) -> void:
	var p:Dictionary=actors[0]
	var dir:=planar(player.position-Vector3(a.body.position)).normalized()
	var guard:bool=Input.is_physical_key_pressed(KEY_B) and Vector3(p.facing).dot(-dir)>.45 and player_stamina>=8
	var rule:Dictionary=combat_rules.actions.heavy if heavy else combat_rules.actions.light
	var amount:=maxi(1,roundi(float(rule.hp)*.65*limb_power(a,"arm_R")*(.28 if guard else 1.0)-float(stats.armor)*.1))
	amount=mini(player_hp,amount)
	if guard:
		player_stamina=maxf(0,player_stamina-8)
		region="arm_L" if p.facing.cross(dir).y>0 else "arm_R"
	var points:Dictionary=p.get("injury_points",{})
	points[region]=mini(100,int(points.get(region,0))+roundi(float(rule.injury)*(.4 if guard else .8)))
	p.injury_points=points
	if region.begins_with("leg"):
		p.leg_damage=int(points[region])
		p.injury_leg=region
	if int(points[region])>=20:
		add_injury(p,region)
		update_limb_indicator(p,region,int(points[region]))
	damage_actor(p,amount,dir,false)
	if guard and not p.terminal:
		p.stagger=0
		p.knock=Vector3(p.knock)*.25
	enemy_hits+=1
	play_sound("guard" if guard else "punch",-4)
	damage_fx(point,amount,"resisted" if guard else "hit")
	print("TOYBOX_CONTACT ",a.id,"->player hp=",player_hp)
	print("RY03_NPC_HIT actor=",a.id," region=",region," damage=",amount," guard=",guard," actual_pose=true")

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
	var move := Vector3(float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D)),0,float(Input.is_physical_key_pressed(KEY_W))-float(Input.is_physical_key_pressed(KEY_S)))
	var p: Dictionary = actors[0]
	if seated:
		drive(dt,move)
	elif not p.terminal and p.down <= 0:
		var speed := (6.2 if Input.is_physical_key_pressed(KEY_SHIFT) else 4.0)*float(stats.move_speed)/100*leg_mobility(p)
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
		step_npc(a,dt)
	for d in drops:
		d.node.rotate_y(dt*1.6)
	var focus := car.position if seated else player.position
	camera_kick = move_toward(camera_kick,0,dt*.8)
	var shake := Vector3(sin(tick*2.1),cos(tick*1.6),0)*camera_kick
	var offset := Vector3(0,5.0,-8.0) if seated else Vector3(0,3.7,-5.8)
	camera.position = camera.position.lerp(focus+offset,minf(1,dt*8))+shake
	camera.look_at(focus+Vector3(0,1,1.25))
	if inspect_car:
		camera.position=car.position+car.global_basis.z*5.8+car.global_basis.x*3.8+Vector3.UP*2.7
		camera.look_at(car.position+Vector3.UP*.35)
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

func step_ry03(dt: float) -> void:
	if not actors.is_empty() and not quitting:
		advance_injuries()
		update_layers()
		seat_transaction()
		process_impacts()
		track_cascade()
	if not actors.is_empty():
		actors[0].stagger = maxf(0,float(actors[0].stagger)-dt)
	step_core(dt)
	if not presentation_ready or quitting or actors.is_empty():
		return
	update_yard_audio(dt)
	for b in separated_fragments.duplicate():
		if not is_instance_valid(b):
			separated_fragments.erase(b)
		elif fragment_clear(b):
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
	toast.text = "Pins: %d  •  Best: %d  •  Crates: %d/6" % [total_pins,best_pins,cascade_count]
	bottom_line.text = message if message_time>0 else ("Heavy swing the gold ball • knock over the pins" if player.position.x < -3.4 else ("W/S throttle • A/D steer • Space brake • E exit" if seated else "Choose a toy. No missions. T restores the yard."))
	if seated:
		bottom_line.text = "SEDAN   /   %.0f km/h    •    %d%% integrity    •    E exit" % [planar(car.linear_velocity).length()*3.6,car_hp]
	# Real render/physics trace for measuring the sequence; no state injection.
	if trace_mode and tick%180==0:
		print("YARD_MOTION ",motion_frames_used)
	if trace_mode and tick%30==0:
		print("YARD_TRACE tick=",tick," player=",player.position," ball=",ball.position," ball_speed=",ball.linear_velocity.length()," pins=",pin_count," fps=",Engine.get_frames_per_second())

