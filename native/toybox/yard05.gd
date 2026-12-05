extends "res://yard02.gd"
# ENGINE-012: immutable Yard04 base; separate QA remediation scene.
var inspection_cached:=Vector3.ZERO
var inspection_aim:=Vector3.ZERO
var inspection_cached_side:=-1
var inspection_last_tick:=-999
var inspection_last_visible:=-1
var focus_actor_id:=""
var focus_proxy_id:=""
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
var vehicle_map:Dictionary={}
var action_map:Dictionary={}
var module_nodes:Dictionary={}
var module_records:Dictionary={}
var lost_parts:Dictionary={}
var part_debris:Array[RigidBody3D]=[]
var stage_points:Dictionary={}
var last_impact_seen:Dictionary={}
var inspection_side:=0
var next_left:=false
var active_side:="R"
var parry_until:=0
var parry_ready:=0
var counter_until:=0
var counter_target:=""
var parry_count:=0
var last_guard_recoil:=0
var guard_meter:=100.0
var evasion_clip:=""
var evasion_start:=0
var chain_target:=""
var last_hit_target:=""
var last_hit_positive:=false
var impact_normal:=Vector3.ZERO
var input_expiry:=0
var queued_kick:=false
var queued_combo:=false
var parry_flash_until:=0
var cargo_edges:Dictionary={}
var guard_recoil_clip:="guard_recoil_R"
var completed_attack_tick:=-1
var completed_attack_serial:=-1
var completed_attack_kind:=""
var npc_slot_owner:=""
var npc_slot_rest_until:=0

func _ready() -> void:
	vehicle_map=read_json("res://assets/sedan_damage_map.json")
	action_map=read_json("res://assets/ART-007_action_bindings.json")
	gp3=read_json("res://assets/gp003_rules.json")
	sim5=read_json("res://assets/sim005_policies.json")
	super._ready()
	var extra:=read_json("res://assets/ART-007_motion.json")
	for clip in extra.get("clips",[]):
		clips[clip.id]=clip
	injury_map=read_json("res://assets/ART-007_injury_map.json")
	motion_label="ART-005/006/007"
	print("RY04_ART clips=",clips.size()," regions=",vehicle_map.regions.size())
	for l in title_panel.find_children("*","Label",true,false):
		if l.text=="RAINLINE YARD 02":
			l.text="RAINLINE YARD 05"
	# Compact readouts stay inside the original safe areas.
	top_line.add_theme_font_size_override("font_size",14)
	toast.add_theme_font_size_override("font_size",13)
	bottom_line.add_theme_font_size_override("font_size",16)
	objective_panel.offset_left=-288
	for label in objective_panel.find_children("*","Label",true,false):
		if label.text=="FREE PLAY  /  THREE TOYS":
			label.text="FREE PLAY  /  RAINLINE"
	print("RY03_DATA gp=",gp3.get("version","missing")," sim=",sim5.get("asset_version","missing"))

func reset_arena() -> void:
	module_nodes.clear()
	module_records.clear()
	lost_parts.clear()
	part_debris.clear()
	stage_points={"front":0.0,"rear":0.0,"side_L":0.0,"side_R":0.0}
	last_impact_seen.clear()
	inspection_side=0
	print("RY05_INSPECT_VIEW index=0 side=chase tick=",tick)
	inspection_cached_side=-1
	inspection_last_tick=-999
	inspection_last_visible=-1
	focus_actor_id=""
	focus_proxy_id=""
	parry_until=0
	parry_ready=0
	counter_until=0
	counter_target=""
	guard_meter=100
	next_left=false
	active_side="R"
	chain_target=""
	last_hit_target=""
	last_hit_positive=false
	impact_normal=Vector3.ZERO
	input_expiry=0
	queued_kick=false
	queued_combo=false
	parry_flash_until=0
	cargo_edges.clear()
	combo_serial=0
	parry_count=0
	last_guard_recoil=0
	guard_recoil_clip="guard_recoil_R"
	completed_attack_tick=-1
	completed_attack_serial=-1
	completed_attack_kind=""
	npc_slot_owner=""
	npc_slot_rest_until=0
	evasion_clip=""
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
	setup_modular_car()
	var rear_barrier:=static_box(Vector3(7,1,-15.3),Vector3(8.4,2,.5),Color("#5b656a"))
	rear_barrier.name="RearTestBarrier"
	sign_at(Vector3(7,2.5,-15),"REAR TEST",30,Color("#ffe1a0"),true)
	var corner:=static_box(Vector3(10.6,.8,-1.0),Vector3(.7,1.6,2.8),Color("#78878b"))
	corner.name="SideTestCorner"
	# Symmetric side test fixture, separate from the entry and forward routes.
	var opposite:=static_box(Vector3(4.0,.8,2.0),Vector3(.7,1.6,1.2),Color("#78878b"))
	opposite.name="SideTestCornerRight"
	if archetypes.has("toybox.rare_showboat"):
		var rare:=make_actor(Vector3(3.1,0,3.7),"toybox.rare_showboat",false)
		actors.append(rare)
		rare.hp=120
		rare.rig.scale=Vector3.ONE*1.18
	print("RY03_TARGET hard=",hard_target," panels=",panels.size()," chassis_mass=",car.mass)
	notify("C switches breakaway / reinforced target and resets. T resets current target.")

func matrix_transform(rows:Array) -> Transform3D:
	return Transform3D(Basis(Vector3(rows[0][0],rows[1][0],rows[2][0]),Vector3(rows[0][1],rows[1][1],rows[2][1]),Vector3(rows[0][2],rows[1][2],rows[2][2])),Vector3(rows[0][3],rows[1][3],rows[2][3]))

func source_node(node_name:String) -> Node3D:
	if node_name=="asset_root":
		return active_car_visual
	return active_car_visual.find_child(node_name,true,false) as Node3D

func install_module(region:String,record:Dictionary) -> void:
	for old in module_nodes.get(region,[]):
		if is_instance_valid(old):
			old.get_parent().remove_child(old)
			old.queue_free()
	var installed:Array[Node3D]=[]
	var scene:=load("res://assets/"+str(record.path).get_file()) as PackedScene
	if scene==null:
		push_error("RY04 missing module "+str(record.path))
		return
	var root:=scene.instantiate() as Node3D
	for row in record.nodes:
		var name_id:=str(row.node)
		if lost_parts.has(name_id):
			continue
		var node:=root.find_child(name_id,true,false) as Node3D
		var parent:=source_node(str(row.attach_parent))
		if node==null or parent==null:
			push_error("RY04 missing module binding "+name_id+" parent "+str(row.attach_parent))
			continue
		node.get_parent().remove_child(node)
		parent.add_child(node)
		node.transform=matrix_transform(row.rest_node_local_matrix_row_major)
		node.set_meta("part_id",name_id)
		module_records[name_id]={"node":node,"row":row,"region":region}
		installed.append(node)
	root.free()
	module_nodes[region]=installed
	print("RY04_MODULE region=",region," count=",installed.size()," path=",record.path)

func setup_modular_car() -> void:
	if vehicle_map.is_empty():
		return
	if is_instance_valid(bumper):
		bumper.get_parent().remove_child(bumper)
		bumper.queue_free()
		bumper=null
	for n in vehicle_map.base_adapter.hide_source_nodes:
		var node:=source_node(str(n))
		if node!=null:
			node.hide()
	install_module("center",vehicle_map.base_adapter)
	for key in vehicle_map.regions:
		for n in vehicle_map.regions[key].hide_source_nodes:
			var node:=source_node(str(n))
			if node!=null:
				node.hide()
		install_module(key,vehicle_map.regions[key].stages["0"])
		last_stage[key]=0

func detach_part(part:String,dir:Vector3) -> void:
	if lost_parts.has(part) or part_debris.size()>=12 or not module_records.has(part):
		return
	var rec:Dictionary=module_records[part]
	var visual:Node3D=rec.node
	if not is_instance_valid(visual) or rec.row.detached_proxy==null:
		return
	var world:=visual.global_transform
	var body:=RigidBody3D.new()
	arena.add_child(body)
	body.name="VehiclePart_"+part
	body.mass=3.0 if "bumper" in part or "hood" in part or "trunk" in part else .5
	body.global_transform=Transform3D(world.basis.orthonormalized(),world.origin)
	var proxy:Dictionary=rec.row.detached_proxy
	shape_box(body,v_from(proxy.size_m),v_from(proxy.center_m))
	body.add_collision_exception_with(car)
	car.add_collision_exception_with(body)
	separated_fragments.append(body)
	for name_id in vehicle_map.detachment_groups.get(part,[part]):
		if not module_records.has(name_id):
			continue
		var entry:Dictionary=module_records[name_id]
		var n:Node3D=entry.node
		if is_instance_valid(n):
			module_nodes[entry.region].erase(n)
			n.reparent(body,true)
			lost_parts[name_id]=true
	body.linear_velocity=car.linear_velocity+dir*1.1+Vector3.UP*.8
	part_debris.append(body)
	print("RY04_DETACH part=",part," count=",part_debris.size())

func region_deform(point:Vector3,dv:float,hard:bool) -> void:
	var local:=car.to_local(point)
	var local_n:=car.global_basis.inverse()*impact_normal
	var side_contact:=absf(local_n.x)>absf(local_n.z)*1.15 and absf(local.x)>.70
	var region: String=("side_L" if local.x>0 else "side_R") if side_contact else ("front" if local.z>1.25 else ("rear" if local.z< -1.25 else ("side_L" if local.x>0 else "side_R")))
	var amount:=clampf(dv*(.078 if hard else .047),.008,.85)
	if side_contact and hard:
		amount=clampf(dv*.20,.008,.72)
	stage_points[region]=minf(1,float(stage_points[region])+amount)
	var score:=float(stage_points[region])
	var stage:=2 if score>=.82 else (1 if score>=.24 else 0)
	if stage>int(last_stage.get(region,0)):
		last_stage[region]=stage
		install_module(region,vehicle_map.regions[region].stages[str(stage)])
		print("RY04_STAGE region=",region," stage=",stage," score=",score)
		print("RY03_DEFORM region=",region," stage=",stage," amount=",score)
	var dir:=planar(point-car.position).normalized()
	if stage>=1 and dv>(1.1 if side_contact else 2.0):
		if region=="front":
			detach_part("headlamp_L" if local.x>0 else "headlamp_R",dir)
		elif region=="rear":
			detach_part("taillamp_L" if local.x>0 else "taillamp_R",dir)
		else:
			detach_part("mirror_L" if region=="side_L" else "mirror_R",dir)
	if stage==2 and dv>2:
		if region=="front":
			detach_part("front_bumper",dir)
			if dv>=3.5:
				detach_part("front_hood",dir)
		elif region=="rear":
			detach_part("rear_bumper",dir)
			if dv>=3.5:
				detach_part("rear_trunk_lid",dir)
	print("RY04_DAMAGE region=",region," score=",score," stage=",stage," point=",local," dv=",dv)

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
		var previous:=int(last_impact_seen.get(id,-999))
		last_impact_seen[id]=tick
		if dv<.06 or normal_speed<1.25 or absf(Vector3(e.normal).y)>.75 or tick-int(last_contact_tick.get(id,-999))<12 or tick-previous<5:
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
			point=car.global_position-Vector3(e.normal)*1.8
		impact_normal=Vector3(e.normal)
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
	var asym:=float(stage_points.side_L)-float(stage_points.side_R)
	var steering_scale:=1.0-.35*maxf(float(stage_points.side_L),float(stage_points.side_R))
	var longitudinal:=car.linear_velocity.dot(planar(car.global_basis.z).normalized())
	var desired_yaw:=move.x*clampf(longitudinal*.17,-1.35,1.35)
	# Correct the inherited steering command, not the measured rigid-body velocity.
	car.apply_torque(Vector3.UP*(desired_yaw*(steering_scale-1.0)*car.mass*5.5+asym*planar(car.linear_velocity).length()*car.mass*.20))
	var drag:=float(stage_points.front)*.45+float(stage_points.rear)*.25
	car.apply_central_force(-planar(car.linear_velocity)*car.mass*drag)
	if trace_mode and tick%30==0:
		print("RY04_DRIVE_FUNCTION tick=",tick," steering_scale=",steering_scale," drag=",drag," speed_cap=",12.0*maxf(.35,float(car_hp)/100)," yaw_rate=",car.angular_velocity.y," speed=",longitudinal," steer=",move.x," throttle=",move.z)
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
			inspection_side=(inspection_side+1)%5
			inspect_car=inspection_side!=0
			print("RY05_INSPECT_VIEW index=",inspection_side," side=",["chase","front","left","rear","right"][inspection_side]," tick=",tick)
			return
		if e.keycode==KEY_C:
			hard_target=not hard_target
			reset_arena()
			return
		if e.keycode==KEY_F and not seated:
			combat_focus=not combat_focus
			focus_actor_id=""
			focus_proxy_id=""
			notify("Combat focus "+("ON" if combat_focus else "OFF"))
			return
		if e.keycode==KEY_H:
			for actor in actors:
				for label in actor.get("limb_labels",{}).values():
					if is_instance_valid(label):
						label.visible=not injury_effects
		if e.keycode==KEY_B and not seated and not shop_open and tick>=parry_ready and attack_elapsed<0 and actors[0].down<=0 and actors[0].stagger<=0 and tick>=dodge_until and tick>=int(actors[0].get("guard_open_until",0)) and guard_meter>=25 and player_stamina>=12:
			parry_until=tick+12
			parry_ready=tick+40
			player_stamina-=4
			print("RY04_PARRY_OPEN tick=",tick," until=",parry_until)
		if e.keycode==KEY_R and not seated:
			aim_body=not aim_body
			notify("Aim: "+("BODY" if aim_body else "HIGH"))
			return
		if e.keycode==KEY_Q and player_stamina>=float(gp3.evade.cost)/1000 and not seated and not shop_open and tick>=dodge_ready and attack_elapsed<0 and actors[0].down<=0:
			var side:=float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D))
			var f:Vector3=actors[0].facing
			var direction:=Vector3(f.z,0,-f.x)*side if absf(side)>.1 else -f
			var evade_level:=maxi(limb_level(actors[0],"leg_L"),limb_level(actors[0],"leg_R"))
			actors[0].knock=direction*2.5*float(gp3.limbs.evade[evade_level])/1000
			dodge_until=tick+ceili(float(gp3.evade.commit)*.06)
			dodge_ready=tick+ceili(float(gp3.evade.cooldown)*.06)
			evasion_clip="sidestep_L" if side>0 else ("sidestep_R" if side<0 else "evade_back")
			evasion_start=tick
			player_stamina-=float(gp3.evade.cost)/1000
			print("RY03_EVADE dir=",direction," tick=",tick)
			return
	super._unhandled_key_input(e)

# Return the closest live physical anchor, not the disabled standing capsule.
func live_focus_anchor(a:Dictionary) -> Dictionary:
	if a.down>0:
		var best:Dictionary={}
		var distance:=INF
		for proxy in a.dolls:
			if not is_instance_valid(proxy):
				continue
			var point:Vector3=proxy.global_position
			var d:=planar(point-player.position).length()
			if d<distance and clear_strike(actors[0],a,point):
				distance=d
				best={"point":point,"distance":d,"proxy":str(proxy.get_meta("region","body"))}
		return best
	var point:Vector3=a.body.global_position+Vector3.UP*.8
	return {"point":point,"distance":planar(point-player.position).length(),"proxy":"recovering" if a.blend>0 else "standing"}

func grounded_nearby() -> bool:
	for other in actors:
		if other.is_player or other.terminal or (other.down<=0 and other.blend<=0):
			continue
		if combat_focus and not focus_actor_id.is_empty() and other.id!=focus_actor_id:
			continue
		var anchor:=live_focus_anchor(other)
		if anchor.is_empty():
			continue
		var d:=planar(Vector3(anchor.point)-player.position)
		if d.length()<1.65 and (d.length()<.08 or d.normalized().dot(Vector3(actors[0].facing))>.05) and clear_strike(actors[0],other,anchor.point):
			print("RY05_GROUNDED_SELECT actor=",other.id," proxy=",anchor.proxy," range=",d.length()," focus=",combat_focus," tick=",tick)
			return true
	return false

func pose(a:Dictionary,dt:float,speed:float) -> void:
	if a.is_player and combat_focus and not seated and attack_elapsed<0:
		var target:Dictionary={}
		var best:Dictionary={}
		var nearest:=5.0
		for other in actors:
			if other.is_player or other.terminal:
				continue
			var anchor:=live_focus_anchor(other)
			if not anchor.is_empty() and float(anchor.distance)<nearest:
				nearest=float(anchor.distance)
				target=other
				best=anchor
		if not target.is_empty():
			var direction:=planar(Vector3(best.point)-player.position)
			if direction.length()>.08:
				a.facing=direction.normalized()
			var proxy:String=best.proxy
			if focus_actor_id!=target.id or focus_proxy_id!=proxy:
				print("RY05_FOCUS actor=",target.id," proxy=",proxy," range=",nearest," tick=",tick)
			focus_actor_id=target.id
			focus_proxy_id=proxy
		else:
			focus_actor_id=""
			focus_proxy_id=""
	super.pose(a,dt,speed)
	if not a.is_player and not str(a.get("npc_clip","")).is_empty() and a.down<=0:
		sample_clip(a,str(a.npc_clip),float(a.npc_time),1.0)
	if a.is_player and aim_body and attack_elapsed>=0 and not kicking and not grounded_action and not active_clip.begins_with("punch_"):
		var sk:Skeleton3D=a.sk
		var id:=sk.find_bone("chest")
		if id>=0:
			sk.set_bone_pose_rotation(id,sk.get_bone_pose_rotation(id)*Quaternion(Vector3.RIGHT,.27))
			sk.force_update_all_bone_transforms()
	if a.is_player and a.down<=0 and attack_elapsed<0:
		if tick<dodge_until and clips.has(evasion_clip):
			sample_clip(a,evasion_clip,float(tick-evasion_start)/60,1.0)
		elif tick<last_guard_recoil and clips.has(guard_recoil_clip):
			sample_clip(a,guard_recoil_clip,.37-float(last_guard_recoil-tick)/60,1.0)
		elif next_left and speed<.15 and Input.is_physical_key_pressed(KEY_B):
			sample_clip(a,"ready_guard_mirrored",float(a.get("motion_time",0)),1.0)

func attack_step(dt: float) -> void:
	if attack_buffer>0 and tick>input_expiry:
		attack_buffer=0
	if seated or shop_open or player_hp<=0 or actors[0].down>0:
		kicking=false
		attack_elapsed=-1.0
		attack_buffer=0
		actors[0].attack_pose=0.0
		return
	if attack_elapsed<0 and attack_buffer>0 and cooldown<=0:
		attack_elapsed=0
		attack_heavy=buffered_heavy
		kicking=queued_kick
		grounded_action=(kicking or attack_heavy) and grounded_nearby()
		var kind:="grounded" if grounded_action else ("kick" if kicking else ("heavy" if attack_heavy else "light"))
		var side:=choose_side(actors[0],"kick" if kicking else kind)
		active_side=side
		var cost:=float(gp3.actions[kind].cost)
		if kind=="heavy" and equipped.tool==gp3.tool.id and side=="R":
			cost+=float(gp3.tool.costExtra)
		if queued_combo and valid_combo_followup(kind):
			cost=maxf(0,cost-float(gp3.combo.discount))
		if player_stamina<cost or limb_power(actors[0],("leg_" if kicking else "arm_")+side)<.5:
			attack_elapsed=-1
			attack_buffer=0
			notify("Recover stamina or change damaged limb")
			return
		player_stamina-=cost
		var binding:Dictionary=action_map.actions[kind+"_"+side]
		active_clip=str(binding["foot" if kicking else "hand"] if grounded_action else (binding["torso" if aim_body else "head"] if kind=="light" else binding["default"]))
		print("RY04_ACTION kind=",kind," side=",side," clip=",active_clip," stamina=",player_stamina," limb_power=",limb_power(actors[0],("leg_" if kicking else "arm_")+side)," limb_poise=",limb_poise(actors[0],("leg_" if kicking else "arm_")+side))
		kick_buffer=false
		queued_kick=false
		queued_combo=false
		attack_buffer=0
		attack_count+=1
		strike_done=false
		last_hit_positive=false
		previous_tip=attack_tip(actors[0])
		print("FEEL_SWING start=",tick," heavy=",attack_heavy)
		print("RY02_SWING tick=",tick," kick=",kicking," clip=",active_clip)
	if attack_elapsed<0:
		attack_buffer=maxf(0,attack_buffer-dt)
	if attack_elapsed<0:
		return
	attack_elapsed+=dt
	var clip: Dictionary = clips[active_clip]
	var phase := attack_elapsed*float(stats.attack_rate)/100.0
	var start := float(clip.markers_s.contact_start)
	var end := float(clip.markers_s.contact_end)
	pose(actors[0],0,0)
	var tip := attack_tip(actors[0])
	if phase>=start and phase<=end and not strike_done:
		for n in range(7):
			if try_contact(previous_tip.lerp(tip,float(n)/6)):
				strike_done=true
				if last_hit_positive:
					record_combo()
				break
	previous_tip=tip
	var next_kind:="kick" if queued_kick else ("heavy" if buffered_heavy else "light")
	var cut:float=maxf(float(clip.markers_s.contact_end)+float(gp3.combo.minRecovery)/1000,float(clip.duration_s)-float(gp3.combo.maxCut)/1000)
	var can_chain:=attack_buffer>0 and queued_combo and strike_done and last_hit_positive and valid_combo_followup(next_kind) and phase>=cut and phase<float(clip.duration_s)
	if phase>=float(clip.duration_s) or can_chain:
		completed_attack_tick=tick
		completed_attack_serial=attack_count
		completed_attack_kind="grounded" if grounded_action else ("kick" if kicking else ("heavy" if attack_heavy else "light"))
		if can_chain:
			print("RY04_CHAIN_TRANSITION tick=",tick," clip=",active_clip," cut_ms=",roundi((float(clip.duration_s)-phase)*1000)," next=",next_kind)
		if not strike_done or not last_hit_positive:
			combo_hits.clear()
		var extra:=float(gp3.tool.recoveryExtra)/1000 if active_clip=="heavy_swing" and equipped.tool==gp3.tool.id else 0.0
		if trace_mode:
			print("RY05_RECOVERY tick=",tick," clip=",active_clip," extra_ms=",roundi(extra*1000)," cooldown_ms=",roundi(((0.0 if can_chain else .025)+extra)*1000))
		if not strike_done:
			whiff_count+=1
			print("FEEL_WHIFF tick=",tick)
			notify("Miss — step closer and face your target")
		attack_elapsed=-1.0
		kicking=false
		grounded_action=false
		active_clip=""
		cooldown=(0.0 if can_chain else .025)+extra
		actors[0].attack_pose=0.0

func valid_combo_followup(kind:String) -> bool:
	return tick<=combo_deadline and ((combo_hits==["light"] and kind in ["light","kick"]) or (combo_hits==["light","light"] and kind=="heavy"))

func strike(heavy:bool) -> void:
	if player_hp<=0 or seated or shop_open or actors[0].down>0 or tick<dodge_until or actors[0].stagger>0 or Input.is_physical_key_pressed(KEY_B):
		return
	var kind:="kick" if kick_buffer else ("heavy" if heavy else "light")
	var chained:=valid_combo_followup(kind)
	if attack_elapsed>=0 and clips.has(active_clip):
		if attack_buffer>0:
			return
		var clip:Dictionary=clips[active_clip]
		var phase:=attack_elapsed*float(stats.attack_rate)/100
		var cut:=maxf(float(clip.markers_s.contact_end)+float(gp3.combo.minRecovery)/1000,float(clip.duration_s)-float(gp3.combo.maxCut)/1000)
		var open_at:=maxf(float(clip.markers_s.contact_end),cut-float(gp3.combo.buffer)/1000) if chained else float(clip.duration_s)-float(gp3.combo.buffer)/1000
		if phase<open_at:
			return
	attack_buffer=.23
	buffered_heavy=heavy
	queued_kick=kick_buffer
	queued_combo=chained
	input_expiry=tick+ceili((float(gp3.combo.buffer)+float(gp3.combo.grace))*.06)
	print("RY04_BUFFER tick=",tick," kind=",kind," chain=",chained," expires=",input_expiry)

func choose_side(a:Dictionary,kind:String) -> String:
	if kind=="heavy" and a.is_player and equipped.tool==gp3.tool.id:
		return "R"
	var side:="L" if next_left else "R"
	next_left=not next_left
	var prefix:="leg_" if kind=="kick" else "arm_"
	var other:="R" if side=="L" else "L"
	if limb_power(a,prefix+side)<limb_power(a,prefix+other)*.8:
		side=other
	return side

func record_combo() -> void:
	if tick>combo_deadline or chain_target!=last_hit_target:
		combo_hits.clear()
	chain_target=last_hit_target
	var kind:="grounded" if grounded_action else ("kick" if kicking else ("heavy" if attack_heavy else "light"))
	if kind=="grounded":
		combo_hits.clear()
		return
	combo_hits.append(kind)
	combo_deadline=tick+65
	if combo_hits==["light","light","heavy"] or combo_hits==["light","kick"]:
		combo_serial+=1
		notify("COMBINATION! "+str(combo_serial))
		print("RY04_COMBO sequence=",combo_hits," target=",chain_target," serial=",combo_serial)
		preset_fx(attack_tip(actors[0]),"effective")
		combo_hits.clear()
	elif combo_hits!=["light"] and combo_hits!=["light","light"]:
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
	toast.text="Cargo %d/6 • Contacts %d\nPanels %d/12 • Combos %d" % [cascade_count,cargo_edges.size(),panel_moved.size(),combo_serial]
	top_line.text="%d HP • %d credits\n%s\nSTAMINA %d  |  GUARD %d" % [player_hp,cash,items[equipped.tool].name,roundi(player_stamina),roundi(guard_meter)]
	if tick<counter_until:
		toast.text+="\nCOUNTER READY"
	if tick<parry_flash_until:
		bottom_line.text="PARRY!  Strike during the opening."
	if seated:
		toast.text="FRONT %d  |  REAR %d\nLEFT %d  |  RIGHT %d" % [last_stage.get("front",0),last_stage.get("rear",0),last_stage.get("side_L",0),last_stage.get("side_R",0)]
	if seated:
		bottom_line.text="%.0f km/h  |  %d%% integrity  |  X: %s  |  C compare  |  Brake + E" % [planar(car.linear_velocity).length()*3.6,car_hp,["chase","front","left","rear","right"][inspection_side]]
	elif message_time<=0:
		bottom_line.text="F focus %s  |  Q evade  |  R %s  |  B timed parry / hold guard" % ["ON" if combat_focus else "OFF","BODY" if aim_body else "HIGH"]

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
	var immune: bool = kind in profile.immune
	var guard: bool = tick<int(a.get("guard_until",0)) and tick>=int(a.get("guard_open_until",0)) and float(a.get("guard_meter",100))>=25 and Vector3(a.facing).dot(-dir)>.45
	var bonus:=3000 if tick<=counter_until and counter_target==a.id and not grounded and not guard and not immune else 0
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
			a.guard_open_until=tick+ceili(float(gp3.resources.guardBreak)*.06)
			a.guard_until=0
			print("RY04_GUARD_BREAK actor=",a.id)
	last_contact_guard=guard
	var tool_damage:=float(gp3.tool.damage)/1000 if equipped.tool==gp3.tool.id and kind=="heavy" else 1.0
	var raw := float(rule.hp)*float(stats.strength)/100*tool_damage*limb_power(actors[0],("leg_" if kicking else "arm_")+active_side)*float(affinity)/1000*(1.5 if crit else 1.0)*(.35 if guard else 1.0)
	var actual := 0 if immune else mini(int(a.hp),clampi(roundi(raw),int(combat_rules.damage.min_positive),int(combat_rules.damage.max_per_hit)))
	var tool_poise:=float(gp3.tool.poise)/1000 if equipped.tool==gp3.tool.id and kind=="heavy" else 1.0
	var poise := roundi(float(rule.poise)*float(stats.power)/100*tool_poise*limb_poise(actors[0],("leg_" if kicking else "arm_")+active_side)*float(profile.poise_permille)/1000*(.2 if guard else 1.0))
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
					a.npc_clip=""
					release_npc_slot(a)
					a.stagger=float(combat_rules.poise.stagger_ms)/1000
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
	if equipped.tool==gp3.tool.id and kind=="heavy" and active_side=="R":
		print("RY04_PADDLE contact=true damage=",actual," poise=",poise)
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
		if equipped.tool==gp3.tool.id and active_clip=="heavy_swing":
			print("RY04_PADDLE prop_contact=true body=",b.name)
		return true
	return false

func limb_level(a:Dictionary,region:String) -> int:
	var points:=float(a.get("injury_points",{}).get(region,0))
	return 0 if points<15 else (1 if points<35 else (2 if points<60 else 3))

func limb_power(a:Dictionary,region:String) -> float:
	var values:Array=gp3.limbs.legDamage if region.begins_with("leg") else gp3.limbs.armDamage
	return float(values[limb_level(a,region)])/1000

func limb_poise(a:Dictionary,region:String) -> float:
	var values:Array=gp3.limbs.legPoise if region.begins_with("leg") else gp3.limbs.armPoise
	return float(values[limb_level(a,region)])/1000

func leg_mobility(a:Dictionary) -> float:
	var p:Dictionary=a.get("injury_points",{})
	return clampf(1-maxf(float(p.get("leg_L",0)),float(p.get("leg_R",0)))*.010,.28,1.0)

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
	if region.begins_with("leg"):
		l.text+=" • MOVE "+str(roundi(leg_mobility(a)*100))+"%"
	elif region.begins_with("arm"):
		l.text+=" • POWER "+str(roundi(limb_power(a,region)*100))+"%"
	if region.begins_with("arm") or region.begins_with("leg"):
		print("RY04_LIMB_FUNCTION actor=",a.id," region=",region," points=",points," power=",limb_power(a,region)," poise=",limb_poise(a,region)," mobility=",leg_mobility(a))
	l.modulate=Color("#ff997e") if points>=45 else Color("#e9c17d")
	l.visible=injury_effects

func attack_tip(a:Dictionary) -> Vector3:
	var tip:=super.attack_tip(a)
	if a.is_player and equipped.tool==gp3.tool.id and active_clip=="heavy_swing" and not grounded_action:
		var sk:Skeleton3D=a.sk
		var id:=sk.find_bone("hand_R")
		return sk.global_transform*sk.get_bone_global_pose(id)*Vector3(0,0,.410)
	return tip

func npc_tip(a:Dictionary) -> Vector3:
	var sk:Skeleton3D=a.sk
	var clip:Dictionary=clips.get(str(a.get("npc_clip","")), {})
	var tr:Dictionary=clip.get("contact_trajectory",{})
	var id:=sk.find_bone(str(tr.get("joint","hand_R")))
	return sk.global_transform*sk.get_bone_global_pose(id)*v_from(tr.get("contact_offset_joint_local_m",[0,0,.12]))

# A cue is an observed authored motion, not a key event. Each actor owns delayed,
# bounded history and a separate deterministic RNG; reward/critical RNG is untouched.
func observe_npc_cues(a:Dictionary,policy:Dictionary,dist:float,direction:Vector3) -> void:
	var limits:Dictionary=sim5.limits
	var delay:=ceili(float(policy.reaction_ms)*.06)
	var visible:=dist<=float(limits.max_cue_range_m) and planar(a.rig.global_basis.z).normalized().dot(direction)>=float(limits.front_dot) and clear_strike(a,actors[0],player.position+Vector3.UP*.85)
	if visible and attack_elapsed>=0 and clips.has(active_clip) and int(a.get("seen_cue",-1))!=attack_count:
		var motion:Dictionary=clips[active_clip]
		var phase:=attack_elapsed*float(stats.attack_rate)/100
		if phase>=float(motion.markers_s.get("windup_end",.08)) and phase<=float(motion.markers_s.contact_end):
			a.seen_cue=attack_count
			a.cue_ready=tick+delay
			a.cue_expiry=tick+ceili(float(limits.observation_ttl_ms)*.06)
			print("RY04_AI_CUE actor=",a.id," serial=",attack_count," visible_tick=",tick," ready_tick=",a.cue_ready)
	var history:Array=a.get("pattern_history",[])
	if visible and completed_attack_tick==tick and int(a.get("seen_completion",-1))!=completed_attack_serial:
		a.seen_completion=completed_attack_serial
		history.append({"at":tick,"ready":tick+delay,"kind":completed_attack_kind})
	while history.size()>int(limits.max_patterns):
		history.pop_front()
	while not history.is_empty() and tick-int(history[0].at)>ceili(float(limits.memory_ms)*.06):
		history.pop_front()
	a.pattern_history=history
	var streak:=0
	for entry in history:
		if tick<int(entry.ready):
			continue
		streak=streak+1 if entry.kind=="light" else 0
	a.light_streak=streak

func npc_rng(a:Dictionary) -> RandomNumberGenerator:
	if not a.has("decision_rng"):
		var rng:=RandomNumberGenerator.new()
		rng.seed=hash(str(a.id))+17011
		a.decision_rng=rng
	return a.decision_rng

func npc_action(a:Dictionary,policy:Dictionary) -> Dictionary:
	var eligible:Array=[]
	var total:=0
	for kind in ["light","heavy","kick"]:
		var prefix:="leg_" if kind=="kick" else "arm_"
		var side:="L" if int(a.get("npc_serial",0))%2==0 else "R"
		var other:="R" if side=="L" else "L"
		if limb_level(a,prefix+side)>limb_level(a,prefix+other):
			side=other
		if limb_level(a,prefix+side)>=3 and kind!="light":
			continue
		var cost:=float(gp3.actions[kind].cost)
		if float(a.get("npc_stamina",100))<cost:
			continue
		var weight:=int(policy.attack_weights[kind])
		total+=weight
		eligible.append({"kind":kind,"side":side,"cost":cost,"weight":weight})
	if total<=0:
		return {}
	var roll:=npc_rng(a).randi_range(1,total)
	for option in eligible:
		roll-=int(option.weight)
		if roll<=0:
			return option
	return {}

func release_npc_slot(a:Dictionary) -> void:
	if npc_slot_owner==a.id:
		npc_slot_owner=""
		npc_slot_rest_until=tick+ceili(float(sim5.limits.slot_rest_ms)*.06)

func step_npc(a:Dictionary,dt:float) -> void:
	var b:CharacterBody3D=a.body
	a.cd=maxf(0,float(a.cd)-dt)
	a.guard_meter=minf(100,float(a.get("guard_meter",100))+dt*(0.0 if tick<int(a.get("guard_until",0)) else float(gp3.resources.guardRegen)))
	a.stagger=maxf(0,float(a.stagger)-dt)
	a.expiry=maxf(0,float(a.expiry)-dt)
	if a.terminal or a.down>0:
		a.npc_clip=""
		release_npc_slot(a)
		a.label.text="DEFEATED" if a.terminal else "Recovering..."
		return
	var cfg:Dictionary=archetypes[a.id]
	var delta:=planar(player.position-b.position)
	var dist:=delta.length()
	var direction:=delta.normalized()
	var tier:String=sim5.encounter_mapping.get(a.id,"brawler")
	var policy:Dictionary=sim5.tiers[tier]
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
			a.npc_time=float(a.npc_time)+dt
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
				a.cd=float(policy.recovery_floor_ms)/1000
				a.telegraph=0.0
				state="RECOVER"
		elif a.stagger<=0 and a.blend<=0:
			var reach_band:=minf(float(policy.near_m)+.12,1.12 if tier=="brawler" else (1.20 if tier=="duelist" else 1.32))
			if dist>reach_band:
				vel=direction*(2.1 if tier=="heavy" else 3.1)*leg_mobility(a)
				state="APPROACH"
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
					var option:=npc_action(a,policy)
					if not option.is_empty():
						a.npc_serial=int(a.get("npc_serial",0))+1
						a.npc_kind=option.kind
						var binding:Dictionary=action_map.actions[str(option.kind)+"_"+str(option.side)]
						a.npc_clip=str(binding["torso" if int(a.npc_serial)%2==1 else "head"] if option.kind=="light" else binding["default"])
						a.npc_stamina-=float(option.cost)
						npc_slot_owner=a.id
						var timing:Dictionary=clips[a.npc_clip].markers_s
						a.npc_time=-maxf(0,float(policy.telegraph_ms)/1000-float(timing.contact_start))
						a.npc_hit=false
						a.npc_prev=npc_tip(a)
						a.telegraph=float(clips[a.npc_clip].markers_s.contact_start)
						state="WINDUP"
						print("RY03_AI actor=",a.id," decision=",a.npc_clip," range=",dist," tick=",tick," contact_at=",tick+ceili(maxf(float(policy.telegraph_ms)/1000,float(timing.contact_start))*60)," tier=",tier," stamina=",a.npc_stamina)
			elif tier=="duelist" and a.cd>0 and tick>=int(a.get("guard_until",0)):
				var side:=1.0 if int(tick/90)%2==0 else -1.0
				var lateral:=Vector3(direction.z,0,-direction.x)*side
				if not b.test_move(b.global_transform,lateral*.4):
					vel=lateral*1.15*leg_mobility(a)
					state="CIRCLE"
	else:
		a.aggressive=false
		a.npc_clip=""
		release_npc_slot(a)
	a.knock=Vector3(a.knock).move_toward(Vector3.ZERO,dt*6)
	b.velocity=Vector3(vel.x+Vector3(a.knock).x,b.velocity.y-18*dt if not b.is_on_floor() else 0,vel.z+Vector3(a.knock).z)
	b.move_and_slide()
	pose(a,dt,vel.length())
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
		play_sound("guard",-1)
		schedule_layer("critical",-8,2,2)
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
		notify("PARRY! Counter opening • +30% critical chance")
		print("RY04_PARRY_SUCCESS tick=",tick," actor=",a.id," count=",parry_count)
		return
	var guard:bool=Input.is_physical_key_pressed(KEY_B) and front and guard_meter>=25 and player_stamina>=8 and tick>=int(p.get("guard_open_until",0)) and attack_elapsed<0 and p.stagger<=0 and tick>=dodge_until and not p.terminal
	var kind:String=str(a.get("npc_kind","heavy" if heavy else "light"))
	var rule:Dictionary=combat_rules.actions[kind]
	var side:="L" if str(a.npc_clip).contains("_L") else "R"
	var amount:=maxi(1,roundi(float(rule.hp)*.65*limb_power(a,("leg_" if kind=="kick" else "arm_")+side)*(.28 if guard else 1.0)-float(stats.armor)*.1))
	amount=mini(player_hp,amount)
	if guard:
		player_stamina=maxf(0,player_stamina-8)
		var guard_limb:="arm_L" if p.facing.cross(dir).y>0 else "arm_R"
		guard_meter=maxf(0,guard_meter-float(gp3.actions[kind].wear)*float(gp3.limbs.guardWear[limb_level(p,guard_limb)])/1000)
		last_guard_recoil=tick+22
		guard_recoil_clip="guard_recoil_L" if Vector3(p.facing).cross(dir).y>0 else "guard_recoil_R"
		if guard_meter<float(gp3.resources.rearm)/1000:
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
	damage_actor(p,amount,dir,false)
	if not guard:
		attack_elapsed=-1
		attack_buffer=0
		combo_hits.clear()
		queued_combo=false
		queued_kick=false
		parry_until=0
		active_clip=""
		kicking=false
		grounded_action=false
		print("RY04_CHAIN_INTERRUPT tick=",tick," actor=",a.id)
	if guard and not p.terminal:
		p.stagger=0
		p.knock=Vector3(p.knock)*.25
	enemy_hits+=1
	play_sound("guard" if guard else "punch",-4)
	damage_fx(point,amount,"resisted" if guard else "hit")
	print("TOYBOX_CONTACT ",a.id,"->player hp=",player_hp)
	print("RY03_NPC_HIT actor=",a.id," region=",region," damage=",amount," guard=",guard," actual_pose=true"," kind=",kind)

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
	var offset := Vector3(0,5.0,-8.0) if seated else (Vector3(0,2.7,-4.25) if combat_focus else Vector3(0,3.7,-5.8))
	camera.position = camera.position.lerp(focus+offset,minf(1,dt*8))+shake
	camera.look_at(focus+Vector3(0,1,1.25))
	if inspect_car:
		update_inspection_camera()
	hud.text = "STICKMAN: VANCOUVER   /   RAINLINE 05\nHP %d/%d    Credits %d    Tool: %s\nWASD move • J/K attack • B guard • E collect/drive • I shop • T reset" % [player_hp,int(stats.health),cash,items[equipped.tool].name]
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


func crate_contact(other:Node,crate:RigidBody3D) -> void:
	super.crate_contact(other,crate)
	if not is_instance_valid(other) or not is_instance_valid(crate) or not cascade_props.has(crate):
		return
	if not other is RigidBody3D or other==car or other==crate:
		return
	if not (other.has_meta("cascade") or other.has_meta("weak_panel")):
		return
	var source:=other as RigidBody3D
	var rel:float=(source.linear_velocity-crate.linear_velocity).length()
	if rel<.65 and maxf(source.linear_velocity.length(),crate.linear_velocity.length())<1.1:
		return
	var edge:=str(mini(source.get_instance_id(),crate.get_instance_id()))+":"+str(maxi(source.get_instance_id(),crate.get_instance_id()))
	if cargo_edges.has(edge):
		return
	cargo_edges[edge]=true
	print("RY04_CARGO_EDGE source=",source.name," target=",crate.name," relative_speed=",rel," count=",cargo_edges.size())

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
	if tool=="gp.tool.puff":
		var scene:=load("res://assets/puff_paddle.glb") as PackedScene
		a.gear.append(attach(sk,"hand_R",scene))
		print("RY04_PADDLE equipped=true")
	else:
		a.gear.append(primitive_attachment(sk,"hand_R",size,color,Vector3(0,0,.28)))

func add_injury(a: Dictionary,region: String) -> void:
	if not injury_map.get("regions",{}).has(region):
		return
	var data:Dictionary=injury_map.regions[region]
	var marks:Dictionary=a.get("injuries",{})
	var mark:Node3D
	if marks.has(region):
		mark=marks[region]
	else:
		var path:=str(data.expression_cover_asset if region=="head" and not a.is_player else data.asset).get_file()
		var scene:=load("res://assets/"+path) as PackedScene
		if scene==null:
			return
		mark=attach(a.sk,str(data.joint),scene)
		if mark==null:
			return
		mark.position=v_from(data.translation_m)
		mark.quaternion=q_from(data.rotation_xyzw)
		mark.scale=v_from(data.scale)
		marks[region]=mark
		injury_nodes.append(mark)
		a.injuries=marks
	mark.visible=injury_effects
	var points:=int(a.injury_points[region])
	for index in range(data.nodes_low_to_high.size()):
		var node:=mark.find_child(str(data.nodes_low_to_high[index]),true,false) as Node3D
		if node!=null:
			node.visible=index==0 or (index==1 and points>=35) or (index==2 and points>=60)
	print("RY02_INJURY region=",region," points=",points," asset=",mark.scene_file_path)

# Same-side inspection, tested against actual collision geometry. No hidden walls,
# car teleport, opposite-face substitution, or forced visibility.
func update_inspection_camera() -> void:
	var side:=inspection_side
	if side<1 or side>4:
		return
	var changed_view:=inspection_cached_side!=side
	if changed_view or tick-inspection_last_tick>=10:
		inspection_last_tick=tick
		inspection_cached_side=side
		var directions:Array[Vector3]=[Vector3.ZERO,Vector3.FORWARD*-1,Vector3.RIGHT,Vector3.FORWARD,Vector3.LEFT]
		var dir:Vector3=directions[side]
		var perpendicular:=Vector3(-dir.z,0,dir.x)
		var extent:=2.05 if side==1 or side==3 else .92
		var width:=.72 if side==1 or side==3 else 1.28
		var basis:=car.global_basis.orthonormalized()
		var face:=dir*extent
		var anchors:Array[Vector3]=[]
		# Upper body, low door/bumper and both ends. A roof-only view does not pass.
		for offset in [Vector3(0,.40,0),Vector3(0,-.12,0),Vector3(0,.05,0)+perpendicular*width,Vector3(0,.05,0)-perpendicular*width,Vector3(0,-.16,0)+perpendicular*width,Vector3(0,-.16,0)-perpendicular*width]:
			anchors.append(car.global_position+basis*(face+Vector3(offset)))
		var excluded:Array[RID]=[car.get_rid(),player.get_rid()]
		var state:=get_world_3d().direct_space_state
		var probe:=SphereShape3D.new()
		probe.radius=.22
		var best_score:=-INF
		var best_visible:=-1
		var best_position:=car.global_position+basis*(dir*3.4+Vector3.UP*6.5)
		var chosen_yaw:=0.0
		var chosen_height:=0.0
		var complete:=false
		var near_radius:=2.45 if side==1 or side==3 else 1.30
		for height in [2.7,3.8,5.0,6.5,8.0]:
			if complete:
				break
			for degrees in [0.0,25.0,-25.0,43.0,-43.0]:
				var orbit:=dir.rotated(Vector3.UP,deg_to_rad(degrees))
				for radius in [5.8,4.1,2.8,near_radius]:
					var candidate:=car.global_position+basis*(orbit*float(radius)+Vector3.UP*float(height))
					var clearance:=PhysicsShapeQueryParameters3D.new()
					clearance.shape=probe
					clearance.transform=Transform3D(Basis.IDENTITY,candidate)
					clearance.collision_mask=3
					clearance.exclude=excluded
					if not state.intersect_shape(clearance,1).is_empty():
						continue
					var visible:=0
					for anchor in anchors:
						var ray:=PhysicsRayQueryParameters3D.create(candidate,anchor,3,excluded)
						ray.hit_from_inside=true
						if state.intersect_ray(ray).is_empty():
							visible+=1
					var score:=float(visible)*100.0-absf(degrees)*.2-absf(float(radius)-5.8)*2.0-(float(height)-2.7)*3.0
					if score>best_score:
						best_score=score
						best_position=candidate
						best_visible=visible
						chosen_yaw=degrees
						chosen_height=height
					if visible==anchors.size():
						complete=true
						break
				if complete:
					break
		inspection_cached=best_position
		inspection_aim=car.global_position+basis*(dir*.25+Vector3.UP*.12)
		if trace_mode and (changed_view or inspection_last_visible!=best_visible or tick%30==0):
			print("RY05_INSPECT tick=",tick," side=",["chase","front","left","rear","right"][side]," visible=",best_visible," total=",anchors.size()," height=",chosen_height," yaw_offset=",chosen_yaw," pos=",best_position)
		inspection_last_visible=best_visible
	camera.global_position=inspection_cached
	camera.look_at(inspection_aim)
