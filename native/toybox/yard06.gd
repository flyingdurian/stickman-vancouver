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
var recovery_impact_sled:RigidBody3D
var visual_look:="stylized"
var new_cues:Dictionary={}
var cue_serial:=0
var high_requested:=false
var queued_high:=false
var high_active:=false
var step_requested:=false
var plant_ticks:=0
var commit_heading:=Vector3.FORWARD*-1
var root_applied:=Vector3.ZERO
var launch_events:Dictionary={}
var support_anchors:Dictionary={}
var state_audio:Dictionary={}
var last_scrape_tick:=-999
var inspection_fov:=75.0
var inspection_up:=Vector3.UP
var inspection_mode:="requested"
var inspection_visible:=0
var inspection_total:=12
var inspection_frame_ok:=false
var impact_episode:Dictionary={}
var contact_left:Dictionary={}
var velocity_history:Array[Vector3]=[]

func _ready() -> void:
	art8=read_json("res://assets/sedan_wreckage_map.json")
	art9=read_json("res://assets/ART-009_action_map.json")
	gp4=read_json("res://assets/gp004_rules.json")
	sim6=read_json("res://assets/sim006_policies.json")
	super._ready()
	for clip in read_json("res://assets/ART-009_motion.json").get("clips",[]):
		clips[clip.id]=clip
	var high_rule:Dictionary=combat_rules.actions.kick.duplicate(true)
	for key in ["hp","poise","injury","critical_bp","can_down","detach"]:
		high_rule[key]=gp4.high[key]
	combat_rules.actions.high_kick=high_rule
	# Runtime-local merged view retains catalog/tool/parry and previous rules paths.
	for key in ["combo","limbs","resources","evade","tool","actions"]:
		gp3[key]=gp4[key]
	print("RY06_DELIVERIES art8=",art8.get("version","missing")," art9=",art9.get("version","missing")," gp4=",gp4.get("version","missing")," sim6=",sim6.get("asset_version","missing")," clips=",clips.size())
	load_new_audio()
	for label in bottom_line.get_parent().find_children("*","Label",true,false):
		if label.text.begins_with("WASD move"):
			label.text="WASD • J light • K heavy • L low / Shift+L high • B guard • E interact • T reset • Y look"
			label.add_theme_font_size_override("font_size",13)
	for label in title_panel.find_children("*","Label",true,false):
		if label.text=="RAINLINE YARD 05":
			label.text="RAINLINE YARD 06"

func reset_arena() -> void:
	wreck.reset()
	impact_episode.clear()
	contact_left.clear()
	velocity_history.clear()
	walk_command=Vector3.ZERO
	failure_reported=false
	component_state.clear()
	detached_components.clear()
	cue_serial=0
	last_scrape_tick=-999
	for voice in state_audio.values():
		if is_instance_valid(voice):
			voice.stop()
	high_requested=false
	queued_high=false
	high_active=false
	step_requested=false
	plant_ticks=0
	root_applied=Vector3.ZERO
	launch_events.clear()
	support_anchors.clear()
	super.reset_arena()
	car.body_entered.connect(wreck_contact_entered)
	car.body_exited.connect(wreck_contact_exited)
	for child in car.get_children():
		if child is CollisionShape3D and child.shape is BoxShape3D:
			vehicle_body_shape=child
			vehicle_body_shape.shape=child.shape.duplicate()
		elif child is Label3D:
			child.font_size=19
			child.outline_size=4
			child.text="E • Sedan"
	recovery_impact_sled=null
	if hard_target:
		setup_recovery_impact_sled()

# Optional visible one-shot crash-yard fixture. It applies impulse to its own
# real rigid body, not the sedan, and works independently of sedan condition.
# The same ordinary solver/contact episode path decides damage.
func setup_recovery_impact_sled() -> void:
	recovery_impact_sled=rigid_box(Vector3(10.85,.55,7.0),Vector3(.95,.85,1.25),Color("#e9a64b"),100.0)
	recovery_impact_sled.name="RecoveryImpactSled"
	recovery_impact_sled.freeze=true
	recovery_impact_sled.continuous_cd=true
	recovery_impact_sled.linear_damp=.08
	recovery_impact_sled.axis_lock_linear_y=true
	recovery_impact_sled.axis_lock_linear_z=true
	recovery_impact_sled.axis_lock_angular_x=true
	recovery_impact_sled.axis_lock_angular_y=true
	recovery_impact_sled.axis_lock_angular_z=true
	var material:=PhysicsMaterial.new()
	material.friction=.05
	material.bounce=.10
	recovery_impact_sled.physics_material_override=material
	mesh_box(recovery_impact_sled,Vector3(0,.43,0),Vector3(.82,.10,.35),Color("#39434c"))
	for z in [6.35,7.65]:
		matte_box(Vector3(8.7,.025,z),Vector3(5.8,.035,.07),"#d9aa63")
	sign_at(Vector3(10.7,1.55,7.85),"V • IMPACT SLED",22,Color("#ffdb9b"),true)

func release_recovery_impact_sled() -> void:
	if not is_instance_valid(recovery_impact_sled) or not recovery_impact_sled.freeze:
		return
	if not seated or absf(car.position.z-7.0)>2.2 or car.position.x<4.0 or car.position.x>9.5:
		notify("Bring the sedan to the reinforced test bay to use V")
		return
	recovery_impact_sled.freeze=false
	recovery_impact_sled.sleeping=false
	recovery_impact_sled.apply_central_impulse(Vector3(-700,0,0))
	print("RY06_SLED_RELEASE tick=",tick," mass=",recovery_impact_sled.mass," impulse_Ns=700 position=",recovery_impact_sled.position)
	notify("IMPACT SLED • independent physical contact")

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

# Yard05 retains stale module_records for children removed on stage swaps.
# Keep the authoritative ledger limited to currently attached live nodes.
# Purge old bindings before the inherited installer queues their meshes.
func install_module(region:String,record:Dictionary) -> void:
	for node_id in module_records.keys():
		var old:Dictionary=module_records[node_id]
		var node=old.get("node")
		if str(old.get("region",""))==region or not is_instance_valid(node) or not node.is_inside_tree() or node.is_queued_for_deletion():
			module_records.erase(node_id)
	var current:Array[Node3D]=[]
	for node in module_nodes.get(region,[]):
		if is_instance_valid(node) and node.is_inside_tree() and node.get_parent()!=null and not node.is_queued_for_deletion():
			current.append(node)
	# Imported PackedScene nodes keep their authored owner even after removal.
	# Clear transient ownership before attaching runtime geometry to a new tree.
	for old_node in current:
		old_node.get_parent().remove_child(old_node)
		old_node.queue_free()
	var installed:Array[Node3D]=[]
	module_nodes[region]=installed
	var scene:=load("res://assets/"+str(record.path).get_file()) as PackedScene
	if scene==null:
		push_error("RY06 missing module "+str(record.path))
		return
	var root:=scene.instantiate() as Node3D
	for row in record.nodes:
		var name_id:=str(row.node)
		if lost_parts.has(name_id):
			continue
		var node:=root.find_child(name_id,true,false) as Node3D
		var parent:=source_node(str(row.attach_parent))
		if node==null or parent==null or node.get_parent()==null:
			push_error("RY06 missing module binding "+name_id+" parent "+str(row.attach_parent))
			continue
		clear_runtime_scene_owners(node)
		node.get_parent().remove_child(node)
		parent.add_child(node)
		node.transform=matrix_transform(row.rest_node_local_matrix_row_major)
		node.set_meta("part_id",name_id)
		module_records[name_id]={"node":node,"row":row,"region":region}
		installed.append(node)
	root.free()
	module_nodes[region]=installed
	print("RY04_MODULE region=",region," count=",installed.size()," path=",record.path)

func clear_runtime_scene_owners(node:Node) -> void:
	# These instances are runtime-only, never serialized back into PackedScenes.
	node.owner=null
	for child in node.get_children():
		clear_runtime_scene_owners(child)

# Retain the inherited effect shape/lifetime but choose an orthogonal up
# vector for vertical streaks; look_at cannot use a collinear up vector.
func fx_segment(parent:Node3D,a:Vector3,b:Vector3,width:float,material:Material) -> MeshInstance3D:
	var v:=MeshInstance3D.new()
	var mesh:=BoxMesh.new()
	mesh.size=Vector3(width,width,maxf(.001,a.distance_to(b)))
	v.mesh=mesh
	v.material_override=material
	parent.add_child(v)
	v.position=(a+b)*.5
	if a.distance_to(b)>.001:
		var target:=parent.to_global(b)
		var direction:Vector3=(target-v.global_position).normalized()
		var up:Vector3=parent.global_basis.y.normalized()
		if absf(direction.dot(up))>.999:
			up=Vector3.RIGHT if absf(direction.dot(Vector3.RIGHT))<.9 else Vector3.FORWARD
		if direction.length_squared()>.000001:
			v.look_at(target,up)
	return v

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
			var node=record.node
			if is_instance_valid(node) and node.is_inside_tree() and node.get_parent()!=null and not node.is_queued_for_deletion() and not lost_parts.has(node_id) and module_nodes.get(record.region,[]).has(node):
				live.append(node_id)
	if live.is_empty():
		return
	var first:Node3D=module_records[live[0]].node
	var body:=RigidBody3D.new()
	arena.add_child(body)
	body.name="WreckPart_"+key
	body.mass=8.0 if key.begins_with("wheel") else (5.0 if key.begins_with("door") else (3.0 if "hood" in key or "trunk" in key or "bumper" in key else .6))
	var material:=PhysicsMaterial.new()
	material.friction=.22
	material.bounce=.14
	body.physics_material_override=material
	body.continuous_cd=true
	body.global_transform=Transform3D(first.global_basis.orthonormalized(),first.global_position)
	var count:=0
	var moved:=0
	for node_id in live:
		var record:Dictionary=module_records[node_id]
		var node:Node3D=record.node
		var proxy=record.row.detached_proxy
		if proxy!=null:
			var local_transform:=body.global_transform.affine_inverse()*node.global_transform
			var shape:=BoxShape3D.new()
			shape.size=v_from(proxy.size_m).abs().max(Vector3.ONE*.025)
			# Decorative submeshes are still rendered; their compound proxy stays physical.
			var collision:=CollisionShape3D.new()
			collision.shape=shape
			body.add_child(collision)
			collision.transform=local_transform*Transform3D(Basis.IDENTITY,v_from(proxy.center_m))
			count+=1
		node.reparent(body,true)
		if node.get_parent()!=body:
			push_error("RY06 failed live component reparent "+str(node_id))
			continue
		module_nodes[record.region].erase(node)
		module_records.erase(node_id)
		lost_parts[node_id]=true
		moved+=1
	if moved==0:
		body.queue_free()
		push_error("RY06 no live mesh moved for "+key)
		return
	# Reserve future descendants even when they are absent in the current mesh.
	for node_id in ids:
		lost_parts[node_id]=true
	if key.begins_with("door"):
		detached_components[key.replace("door","side_window")]=true
	detached_components[key]=true
	if key.begins_with("wheel") and wreck.lose_wheel(key):
		print("RY06_WHEEL_LOSS id=",key," missing=",wreck.missing_wheels.size()," tick=",tick)
	if count==0:
		push_error("RY06 detached component has no authored proxy "+key)
		shape_box(body,Vector3(.12,.12,.12))
	body.add_collision_exception_with(car)
	car.add_collision_exception_with(body)
	# Thin sheet-metal parts cannot be overrun by the current solid chassis
	# proxy (it has no wheel/underbody clearance). Keep an owner-only exception
	# for these parts, not for walls, crates, other actors or future vehicles.
	# Wheels retain ordinary collision after actual separation.
	if key.begins_with("wheel"):
		separated_fragments.append(body)
	var tangent:=Vector3(dir.z,0,-dir.x).normalized()
	var lateral_sign:=1.0 if key.ends_with("_L") or part_debris.size()%2==0 else -1.0
	body.linear_velocity=car.linear_velocity+dir*.65+tangent*lateral_sign*2.2+Vector3.UP*1.8
	body.angular_velocity=Vector3(.8,1.2,.5)
	print("RY06_DEBRIS_POLICY id=",key," owner_exception=",not key.begins_with("wheel")," mass=",body.mass," layer=",body.collision_layer," mask=",body.collision_mask)
	part_debris.append(body)
	print("RY06_DETACH component=",key," body=",body.name," tick=",tick," shapes=",count," moved=",moved)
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
	var failed_before:bool=wreck.failed
	var event:Dictionary=wreck.impact(region,dv,hard,side_contact,car_hp)
	if event.is_empty():
		return
	last_scrape_tick=tick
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
			var wheel:String="wheel_"+region+"_"+str(wheel_side)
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
		var wheel:String="wheel_"+end+"_"+side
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
	print("RY06_CRUSH serial=",event.serial," region=",region," before=",event.before," after=",event.after," stage=",event.stage," hp=",car_hp," tick=",tick," failed_before=",failed_before," failed_after=",wreck.failed)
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
			if row.loop and stream is AudioStreamWAV:
				stream=stream.duplicate()
				stream.loop_mode=AudioStreamWAV.LOOP_FORWARD
				stream.loop_begin=int(row.loop_start_sample)
				stream.loop_end=int(row.loop_end_sample_exclusive)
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
	var before:=audio_starts
	play_layer(key,float(row.gain)-3,3 if cue in ["mechanical_fail","engine_cutout","launch_accent","high_kick"] else 2)
	if audio_starts>before:
		print("RY06_AUDIO_START cue=",cue," tick=",tick)
	else:
		print("RY06_AUDIO_DROPPED cue=",cue," tick=",tick)

# Contact-monitor enter/exit owns the episode boundary, independent of whether
# an early solver sample was below the impulse threshold.
func wreck_contact_entered(body:Node) -> void:
	if not is_instance_valid(body) or body.has_meta("ground"):
		return
	var id:=body.get_instance_id()
	var elapsed:=tick-int(contact_left.get(id,-999))
	if elapsed>=5 or not impact_episode.has(id):
		impact_episode[id]={"start":tick,"consumed":false,"reported":false}
		if trace_mode:
			print("RY06_CONTACT_ENTER tick=",tick," body=",body.name," separated_ticks=",elapsed," speed=",planar(car.linear_velocity).length())

func wreck_contact_exited(body:Node) -> void:
	if is_instance_valid(body):
		contact_left[body.get_instance_id()]=tick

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
		var normal:Vector3=e.normal
		var other_velocity:Vector3=body.linear_velocity if body is RigidBody3D else Vector3.ZERO
		var normal_speed:=maxf(absf(Vector3(e.relative).dot(normal)),absf((car_pre_velocity-other_velocity).dot(normal)))
		var previous:=int(last_impact_seen.get(id,-999))
		last_impact_seen[id]=tick
		if not impact_episode.has(id):
			impact_episode[id]={"start":tick,"consumed":false,"reported":false}
		var episode:Dictionary=impact_episode[id]
		var age:=tick-int(episode.start)
		if bool(episode.consumed) or age>8 or absf(normal.y)>.75 or tick-int(last_contact_tick.get(id,-999))<12:
			continue
		# Sample actual incoming velocity before solver contact, not requested
		# throttle or the post-collision velocity at the instant of the callback.
		for sample in velocity_history:
			normal_speed=maxf(normal_speed,absf((sample-other_velocity).dot(normal)))
		if dv<.22 or normal_speed<1.25:
			if trace_mode and not bool(episode.reported):
				episode.reported=true
				print("RY06_CONTACT_DEFER tick=",tick," body=",body.name," age=",age," dv=",dv," incoming=",normal_speed," previous_gap=",tick-previous)
			continue
		episode.consumed=true
		impact_episode[id]=episode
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
		print("RY03_IMPACT body=",body.name," weak=",weak," hard=",hard," dv=",dv," impulse=",impulse," speed=",planar(car.linear_velocity).length()," hp=",car_hp," approach_normal=",normal_speed," episode_start=",episode.start)
		print("TOYBOX_CAR_DAMAGE hp=",car_hp," pre_speed=",absf(Vector3(e.relative).dot(Vector3(e.normal)))," body=",body.name)
		if dv>1.8:
			impact_mark(point,true)
	impact_queue.clear()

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
func buy_equip(id:String) -> bool:
	var before:=cash
	var previously_owned:=owned.has(id)
	var ok:=super.buy_equip(id)
	if ok:
		print("RY06_PURCHASE id=",id," new=",not previously_owned," spent=",before-cash," cash=",cash," equipped=",equipped.values().has(id))
	return ok

func _physics_process(dt:float) -> void:
	super._physics_process(dt)
	if not presentation_ready or quitting or actors.is_empty():
		return
	for child in car.get_children():
		if child is Label3D:
			child.visible=not seated and not inspect_car and player.global_position.distance_to(car.global_position)<3.5
	if not inspect_car:
		camera.fov=75.0
	elif inspection_mode!="requested" or inspection_visible<inspection_total or not inspection_frame_ok:
		bottom_line.text="Inspection: "+inspection_mode+" • "+str(inspection_visible)+"/"+str(inspection_total)+" clear samples • X next view"
	if seated:
		toast.text="FRONT %d  |  REAR %d\nLEFT %d  |  RIGHT %d" % [last_stage.get("front",0),last_stage.get("rear",0),last_stage.get("side_L",0),last_stage.get("side_R",0)]
	if seated and wreck.failed and not inspect_car:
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
		var planted:=committed or pending or cooldown>0 or tick<dodge_until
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
func authored_contact_tip(a:Dictionary,clip_id:String,paddle:bool=false) -> Vector3:
	var adapter:Dictionary=art9.get("clip_adapters",{}).get(clip_id,{})
	var trajectory:Dictionary=clips.get(clip_id,{}).get("contact_trajectory",{})
	var joint_name:=str(adapter.get("contact_joint",trajectory.get("joint","hand_R")))
	var offset:=v_from(adapter.get("nominal_contact_offset_m",trajectory.get("contact_offset_joint_local_m",[0,0,.12])))
	if paddle:
		joint_name="hand_R"
		offset=Vector3(0,0,.410)
	var sk:Skeleton3D=a.sk
	var bone:=sk.find_bone(joint_name)
	if bone<0:
		push_error("Missing authored contact bone "+joint_name+" for "+clip_id)
		return Vector3(100000,100000,100000)
	return sk.global_transform*sk.get_bone_global_pose(bone)*offset

func attack_tip(a:Dictionary) -> Vector3:
	return authored_contact_tip(a,active_clip,a.is_player and equipped.tool==gp3.tool.id and active_clip=="heavy_swing" and not grounded_action)

func npc_tip(a:Dictionary) -> Vector3:
	return authored_contact_tip(a,str(a.get("npc_clip","")))

func attack_step(dt: float) -> void:
	if attack_buffer>0 and tick>input_expiry:
		attack_buffer=0
	if seated or shop_open or player_hp<=0 or actors[0].down>0:
		kicking=false
		high_active=false
		queued_high=false
		attack_elapsed=-1.0
		attack_buffer=0
		actors[0].attack_pose=0.0
		return
	if attack_elapsed<0 and attack_buffer>0 and cooldown<=0:
		var queued_kind:="high_kick" if queued_high else ("kick" if queued_kick else ("heavy" if buffered_heavy else "light"))
		if queued_combo and not valid_combo_followup(queued_kind):
			attack_buffer=0
			queued_combo=false
			return
		attack_elapsed=0
		attack_heavy=buffered_heavy
		kicking=queued_kick
		grounded_action=(kicking or attack_heavy) and grounded_nearby()
		high_active=queued_high and not grounded_action
		var kind:="grounded" if grounded_action else ("high_kick" if high_active else ("kick" if kicking else ("heavy" if attack_heavy else "light")))
		var side:=choose_side(actors[0],"kick" if kicking else kind)
		var other:="L" if side=="R" else "R"
		var damaged:=limb_level(actors[0],("leg_" if kicking else "arm_")+side)>=3
		var support_damaged:=high_active and limb_level(actors[0],"leg_"+other)>=3
		active_side=side
		var cost:=float(gp3.actions[kind].cost)
		if kind=="heavy" and equipped.tool==gp3.tool.id and side=="R":
			cost+=float(gp3.tool.costExtra)
		if queued_combo and valid_combo_followup(kind):
			cost=maxf(0,cost-float(gp3.combo.discount))
		if player_stamina<cost or (damaged and kind!="light") or support_damaged:
			attack_elapsed=-1
			attack_buffer=0
			notify("Recover stamina or change damaged limb")
			return
		player_stamina-=cost
		if high_active:
			active_clip="high_kick_"+side
		elif kind=="heavy" and step_requested and equipped.tool!=gp3.tool.id:
			active_clip="step_heavy_"+side
		else:
			var binding:Dictionary=action_map.actions[kind+"_"+side]
			active_clip=str(binding["foot" if kicking else "hand"] if grounded_action else (binding["torso" if aim_body else "head"] if kind=="light" else binding["default"]))
		commit_heading=planar(Vector3(actors[0].facing)).normalized()
		root_applied=Vector3.ZERO
		support_anchors.clear()
		print("RY06_COMMIT tick=",tick," kind=",kind," clip=",active_clip," heading=",commit_heading," plant_ticks=",plant_ticks)
		print("RY04_ACTION kind=",kind," side=",side," clip=",active_clip," stamina=",player_stamina," limb_power=",limb_power(actors[0],("leg_" if kicking else "arm_")+side)," limb_poise=",limb_poise(actors[0],("leg_" if kicking else "arm_")+side))
		kick_buffer=false
		queued_kick=false
		queued_high=false
		step_requested=false
		queued_combo=false
		attack_buffer=0
		attack_count+=1
		strike_done=false
		last_hit_positive=false
		previous_tip=attack_tip(actors[0])
		print("FEEL_SWING start=",tick," heavy=",attack_heavy)
		print("RY02_SWING tick=",tick," kick=",kicking," clip=",active_clip)
	if attack_elapsed<0 and tick>input_expiry:
		attack_buffer=0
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
		observe_support(actors[0],active_clip,phase)
		for n in range(7):
			if try_contact(previous_tip.lerp(tip,float(n)/6)):
				strike_done=true
				if last_hit_positive:
					record_combo()
				break
	previous_tip=tip
	var next_kind:="high_kick" if queued_high else ("kick" if queued_kick else ("heavy" if buffered_heavy else "light"))
	var cut:float=maxf(float(clip.markers_s.contact_end)+float(gp4.combo.minRecovery)/1000,float(clip.duration_s)-float(gp4.combo.maxCut)/1000)
	cut=maxf(cut,float(art9.clip_adapters.get(active_clip,{}).get("markers_s",{}).get("chain_open",cut)))
	var can_chain:=attack_buffer>0 and queued_combo and strike_done and last_hit_positive and valid_combo_followup(next_kind) and phase>=cut and phase<float(clip.duration_s)
	if phase>=float(clip.duration_s) or can_chain:
		completed_attack_tick=tick
		completed_attack_serial=attack_count
		completed_attack_kind="grounded" if grounded_action else ("high_kick" if high_active else ("kick" if kicking else ("heavy" if attack_heavy else "light")))
		print("RY06_ROOT_END clip=",active_clip," actual_root_m=",root_applied," requested_root_m=",authored_root(active_clip,float(clip.duration_s))," tick=",tick)
		if can_chain:
			print("RY04_CHAIN_TRANSITION tick=",tick," clip=",active_clip," cut_ms=",roundi((float(clip.duration_s)-phase)*1000)," next=",next_kind)
		if not strike_done or not last_hit_positive:
			combo_hits.clear()
			if queued_combo:
				attack_buffer=0
				queued_combo=false
				queued_high=false
				queued_kick=false
		var extra:=float(gp3.tool.recoveryExtra)/1000 if active_clip=="heavy_swing" and equipped.tool==gp3.tool.id else 0.0
		if trace_mode:
			print("RY05_RECOVERY tick=",tick," clip=",active_clip," extra_ms=",roundi(extra*1000)," cooldown_ms=",roundi(((0.0 if can_chain else .025)+extra)*1000))
		if not strike_done:
			whiff_count+=1
			print("FEEL_WHIFF tick=",tick)
			notify("Miss — step closer and face your target")
		attack_elapsed=-1.0
		high_active=false
		kicking=false
		grounded_action=false
		active_clip=""
		cooldown=(0.0 if can_chain else .025)+extra
		actors[0].attack_pose=0.0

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
		return prop_contact(tip,radius)
	var a:=selected
	var dir:=planar(target.global_position-player.position).normalized()
	var kind := "grounded" if grounded_action else ("high_kick" if high_active else ("kick" if kicking else ("heavy" if attack_heavy else "light")))
	if (grounded and not grounded_action) or (grounded_action and not grounded and a.blend<=0):
		return false
	var rule: Dictionary = combat_rules.actions[kind]
	var profile: Dictionary = combat_rules.profiles.get(a.id,combat_rules.profiles.neutral)
	var affinity_kind:="kick" if kind=="high_kick" else kind
	var affinity := int(profile.affinity.get(affinity_kind,1000))
	var ticket := critical_roll(a.id)
	var immune: bool = affinity_kind in profile.immune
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
			a.guard_meter=0.0
			a.guard_open_until=tick+ceili(float(gp3.resources.guardBreak)*.06)
			a.guard_until=0
			print("RY04_GUARD_BREAK actor=",a.id)
	last_contact_guard=guard
	var tool_damage:=float(gp3.tool.damage)/1000 if equipped.tool==gp3.tool.id and kind=="heavy" else 1.0
	var raw := float(rule.hp)*float(stats.strength)/100*tool_damage*limb_power(actors[0],("leg_" if kicking else "arm_")+active_side)*float(affinity)/1000*(1.5 if crit else 1.0)*(.35 if guard else 1.0)
	var actual := 0 if immune else mini(int(a.hp),clampi(roundi(raw),int(combat_rules.damage.min_positive),int(combat_rules.damage.max_per_hit)))
	var tool_poise:=float(gp3.tool.poise)/1000 if equipped.tool==gp3.tool.id and kind=="heavy" else 1.0
	var poise := roundi(float(rule.poise)*float(stats.power)/100*tool_poise*limb_poise(actors[0],("leg_" if kicking else "arm_")+active_side)*float(profile.poise_permille)/1000*(.2 if guard else 1.0))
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
	print("TOYBOX_CONTACT player->",a.id," hp=",a.hp," heavy=",attack_heavy," sweep=true tick=",tick," tip=",tip)
	print("RY03_HIT serial=",hit_serial," region=",region," outcome=",outcome," damage=",actual," kick=",kicking," grounded=",grounded," affinity=",affinity," crit=",crit," ticket=",ticket," protected=",protected," clip=",active_clip)
	return true

func record_combo() -> void:
	if tick>combo_deadline or chain_target!=last_hit_target:
		combo_hits.clear()
	chain_target=last_hit_target
	var kind:="grounded" if grounded_action else ("high_kick" if high_active else ("kick" if kicking else ("heavy" if attack_heavy else "light")))
	if kind=="grounded" or kind=="high_kick":
		combo_hits.clear()
		return
	combo_hits.append(kind)
	combo_deadline=tick+65
	if combo_hits==["light","light","heavy"] or combo_hits==["light","kick"]:
		combo_serial+=1
		notify("COMBINATION! "+str(combo_serial))
		print("RY04_COMBO sequence=",combo_hits," target=",chain_target," serial=",combo_serial)
		preset_fx(attack_tip(actors[0]),"effective")
		play_new("finisher_jjk" if combo_hits.size()==3 else "finisher_jl")
		combo_hits.clear()
	elif combo_hits!=["light"] and combo_hits!=["light","light"]:
		combo_hits.clear()

func _unhandled_key_input(e:InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode==KEY_V and seated and hard_target:
			release_recovery_impact_sled()
			return
		if e.keycode==KEY_L:
			high_requested=e.shift_pressed
		elif e.keycode==KEY_J or e.keycode==KEY_K:
			high_requested=false
		if e.keycode==KEY_Y and not seated and attack_elapsed<0:
			visual_look="original" if visual_look=="stylized" else "stylized"
			reset_arena()
			return
	super._unhandled_key_input(e)

func strike(heavy:bool) -> void:
	if player_hp<=0 or seated or shop_open or actors[0].down>0 or tick<dodge_until or actors[0].stagger>0 or Input.is_physical_key_pressed(KEY_B):
		return
	if attack_buffer>0:
		return
	var kind:="high_kick" if kick_buffer and high_requested else ("kick" if kick_buffer else ("heavy" if heavy else "light"))
	var chained:=valid_combo_followup(kind)
	if attack_elapsed>=0 and clips.has(active_clip):
		var clip:Dictionary=clips[active_clip]
		var phase:=attack_elapsed*float(stats.attack_rate)/100
		var current:="high_kick" if high_active else ("kick" if kicking else ("heavy" if attack_heavy else "light"))
		var possible:=(current=="light" and kind in ["light","kick"] and combo_hits.size()<=1) or (current=="light" and kind=="heavy" and combo_hits.size()>=1)
		if phase<float(gp4.combo.early_after)/1000 or not (chained or possible):
			return
		chained=true
		input_expiry=tick+ceili((maxf(0,float(clip.duration_s)-phase)+float(gp4.combo.grace)/1000)*60)
	else:
		input_expiry=tick+ceili(float(gp4.motion.prepare_timeout_ms)*.06)
	attack_buffer=.23
	buffered_heavy=heavy
	queued_kick=kick_buffer
	queued_high=kick_buffer and high_requested
	queued_combo=chained
	step_requested=kind=="heavy" and walk_command.length()>.18
	print("RY04_BUFFER tick=",tick," kind=",kind," chain=",chained," expires=",input_expiry)
	if chained:
		notify("Follow-up queued")

func limb_level(a:Dictionary,region:String) -> int:
	var points:=float(a.get("injury_points",{}).get(region,0))
	return 0 if points<20 else (1 if points<45 else (2 if points<75 else 3))

func leg_mobility(a:Dictionary) -> float:
	var left:=float(gp4.limbs.mobility[limb_level(a,"leg_L")])/1000 if not gp4.is_empty() else 1.0
	var right:=float(gp4.limbs.mobility[limb_level(a,"leg_R")])/1000 if not gp4.is_empty() else 1.0
	return maxf(.30,left*right)

func authored_root(clip_id:String,phase:float) -> Vector3:
	var row:Dictionary=art9.get("clip_adapters",{}).get(clip_id,{})
	var samples:Array=row.get("cumulative_root_samples_s_m",[])
	if samples.size()<2:
		return Vector3.ZERO
	var p:=clampf(phase,0,float(row.markers_s.contact_start))
	for i in range(1,samples.size()):
		if p<=float(samples[i][0]):
			var lo:Array=samples[i-1]
			var hi:Array=samples[i]
			var w:=clampf((p-float(lo[0]))/maxf(.0001,float(hi[0])-float(lo[0])),0,1)
			return Vector3(float(lo[1]),float(lo[2]),float(lo[3])).lerp(Vector3(float(hi[1]),float(hi[2]),float(hi[3])),w)
	var last:Array=samples.back()
	return Vector3(float(last[1]),float(last[2]),float(last[3]))

func authored_delta(clip_id:String,elapsed:float,dt:float,rate:float,heading:Vector3) -> Vector3:
	if elapsed<0 or heading.length()<.5:
		return Vector3.ZERO
	var local:=authored_root(clip_id,(elapsed+dt)*rate)-authored_root(clip_id,elapsed*rate)
	var left:=Vector3(heading.z,0,-heading.x)
	return heading*local.z+left*local.x

func observe_support(actor:Dictionary,clip_id:String,phase:float) -> void:
	var map:Dictionary=art9.get("clip_adapters",{}).get(clip_id,{})
	var sk:Skeleton3D=actor.sk
	for foot in map.get("support_foot_intervals_s",{}):
		var planted:=false
		for interval in map.support_foot_intervals_s[foot]:
			if phase>=float(interval[0]) and phase<=float(interval[1]):
				planted=true
		if not planted:
			support_anchors.erase(foot)
			continue
		var index:=sk.find_bone(foot)
		if index<0:
			continue
		var point:Vector3=sk.global_transform*sk.get_bone_global_pose(index).origin
		if not support_anchors.has(foot):
			support_anchors[foot]=point
			if player.is_on_floor() and point.y-player.global_position.y<.18:
				play_new("plant_step")
		var drift:=point.distance_to(Vector3(support_anchors[foot]))
		print("RY06_SUPPORT tick=",tick," clip=",clip_id," foot=",foot," drift_m=",drift," floor=",player.is_on_floor())

func apply_high_launch(target:Dictionary,dir:Vector3) -> void:
	var key:=str(combat_epoch)+":"+str(attack_count)+":"+str(target.id)
	if launch_events.has(key) or target.dolls.is_empty() or target.terminal:
		return
	launch_events[key]=true
	# Existing start_doll applies 4.5 planar + 2 vertical N*s per proxy.
	# Apply only the incremental capped budget, not another full hit.
	var existing:float=Vector2(4.5,2.0).length()*float(target.dolls.size())
	var budget:=minf(48.0,existing*float(gp4.high.launch_intensity_permille)/1000)
	var extra:=maxf(0,budget-existing)
	var lift:=float(gp4.high.launch_lift_permille)/1000
	var per_body:Vector3=(dir*sqrt(1-lift*lift)+Vector3.UP*lift)*extra/float(target.dolls.size())
	for body in target.dolls:
		if is_instance_valid(body):
			body.apply_central_impulse(per_body)
	print("RY06_LAUNCH target=",target.id," action=",attack_count," base_Ns=",existing," extra_Ns=",extra," bodies=",target.dolls.size()," tick=",tick)
	if extra>0:
		play_new("launch_accent")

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
			root_delta=authored_delta(str(a.npc_clip),float(a.npc_time),dt,1.0,Vector3(a.facing))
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
				a.cd=maxf(float(policy.recovery_floor_ms),float(tuning.extra_exposure_ms)+(float(tuning.high_extra_exposure_ms) if a.get("npc_kind","")=="high_kick" else 0.0))/1000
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
			if dist>reach_band+.08:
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
						a.telegraph=float(clips[a.npc_clip].markers_s.contact_start)
						state="WINDUP"
						print("RY03_AI actor=",a.id," decision=",a.npc_clip," range=",dist," tick=",tick," contact_at=",tick+ceili(float(timing.contact_start)*60)," tier=",tier," stamina=",a.npc_stamina," plant_ticks=",plant_count," ack=",a.npc_serial)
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
	var high_down:bool=kind=="high_kick" and not guard and not p.terminal and p.stagger<=0 and amount>0 and roundi(float(rule.poise)*limb_poise(a,"leg_"+side))>=int(combat_rules.poise.down_threshold)
	damage_actor(p,amount,dir,high_down)
	if high_down and not p.terminal:
		apply_npc_launch(a,p,dir)
	if not guard:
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
	play_sound("guard" if guard else "punch",-4)
	damage_fx(point,amount,"resisted" if guard else "hit")
	print("TOYBOX_CONTACT ",a.id,"->player hp=",player_hp)
	print("RY03_NPC_HIT actor=",a.id," region=",region," damage=",amount," guard=",guard," actual_pose=true"," kind=",kind)

func npc_option6(a:Dictionary,policy:Dictionary,tuning:Dictionary,distance:float) -> Dictionary:
	var eligible:Array=[]
	var total:=0
	for kind in ["light","heavy","kick","high_kick"]:
		if distance>float(gp4.actions[kind].reach)/1000 or (kind=="high_kick" and tick<int(a.get("high_ready",0))):
			continue
		var prefix:="leg_" if kind in ["kick","high_kick"] else "arm_"
		var side:="L" if int(a.get("npc_serial",0))%2==0 else "R"
		var other:="R" if side=="L" else "L"
		if limb_level(a,prefix+side)>limb_level(a,prefix+other):
			side=other
			other="R" if side=="L" else "L"
		if (limb_level(a,prefix+side)>=3 and kind!="light") or (kind=="high_kick" and limb_level(a,"leg_"+other)>=3):
			continue
		var cost:=float(gp4.actions[kind].cost)
		if float(a.get("npc_stamina",100))<cost:
			continue
		var bindings:Array=art9.action_bindings.get(kind+"_"+side,[])
		if bindings.is_empty():
			continue
		var clip:String=bindings[0].clip
		if not clips.has(clip):
			continue
		var weight:=int(tuning.high_weight) if kind=="high_kick" else int(policy.attack_weights[kind])
		total+=weight
		eligible.append({"kind":kind,"side":side,"cost":cost,"weight":weight,"clip":clip})
	if total<=0:
		return {}
	var roll:=npc_rng(a).randi_range(1,total)
	for option in eligible:
		roll-=int(option.weight)
		if roll<=0:
			return option
	return {}

func apply_npc_launch(source:Dictionary,target:Dictionary,dir:Vector3) -> void:
	var key:=str(combat_epoch)+":"+str(source.id)+":"+str(source.npc_serial)+":"+str(target.id)
	if launch_events.has(key) or target.dolls.is_empty() or target.terminal:
		return
	launch_events[key]=true
	var existing:float=Vector2(4.5,2.0).length()*float(target.dolls.size())
	var extra:=maxf(0,minf(48.0,existing*float(gp4.high.launch_intensity_permille)/1000)-existing)
	var lift:=float(gp4.high.launch_lift_permille)/1000
	for body in target.dolls:
		body.apply_central_impulse((dir*sqrt(1-lift*lift)+Vector3.UP*lift)*extra/target.dolls.size())
	print("RY06_LAUNCH target=",target.id," source=",source.id," extra_Ns=",extra," tick=",tick)
	if extra>0:
		play_new("launch_accent")

# Loop states are edge-triggered; no running engine sound on a terminal wreck.
func state_loop(cue:String,enabled:bool,gain:float) -> void:
	if not new_cues.has(cue):
		return
	if not state_audio.has(cue):
		var voice:=AudioStreamPlayer.new()
		add_child(voice)
		voice.stream=new_cues[cue][0].stream
		state_audio[cue]=voice
	var player_voice:AudioStreamPlayer=state_audio[cue]
	player_voice.volume_db=gain
	if enabled and not player_voice.playing:
		player_voice.play()
		print("RY06_AUDIO_LOOP cue=",cue," state=start tick=",tick)
	elif not enabled and player_voice.playing:
		player_voice.stop()
		print("RY06_AUDIO_LOOP cue=",cue," state=stop tick=",tick)

func update_yard_audio(dt:float) -> void:
	# Base ambience and footstep tracking remain intact; suppress its motor
	# restart by handling the failed occupant separately.
	if not seated or not wreck.failed:
		super.update_yard_audio(dt)
	elif is_instance_valid(motor_voice):
		if motor_voice.playing:
			motor_voice.stop()
			print("RY06_MOTOR_STOP tick=",tick)
		prior_player_pos=player.position
	var speed:=planar(car.linear_velocity).length()
	var moving:=speed>.55
	var severe:=float(wreck.crush.front)>=1.35 or float(wreck.crush.rear)>=1.35
	state_loop("sputter_loop",seated and not wreck.failed and severe,-25.0)
	state_loop("rattle_loop",seated and moving and not detached_components.is_empty(),-28.0)
	state_loop("drag_loop",moving and (detached_components.has("wheel_front_L") or detached_components.has("wheel_front_R") or detached_components.has("wheel_rear_L") or detached_components.has("wheel_rear_R")),-25.0)
	# Scrape requires a recent measured collision and ongoing physical motion.
	state_loop("scrape_loop",moving and tick-last_scrape_tick<=12,-28.0)

func shutdown() -> void:
	for voice in state_audio.values():
		if is_instance_valid(voice):
			voice.stop()
			voice.stream=null
	state_audio.clear()
	super.shutdown()

# Full conservative vehicle silhouette must fit inside HUD-safe bounds. Rays
# include lower body and ends; report partial visibility honestly.
# Current rendered body bounds, excluding detached bodies and hidden source meshes.
# Recompute only when the cached inspection search runs.
func inspection_body_bounds() -> AABB:
	var bounds:=AABB()
	var valid:=false
	var inverse:=car.global_transform.affine_inverse()
	for child in active_car_visual.find_children("*","MeshInstance3D",true,false):
		var mesh:=child as MeshInstance3D
		if mesh==null or not mesh.is_visible_in_tree() or mesh.mesh==null:
			continue
		var local_box:AABB=(inverse*mesh.global_transform)*mesh.get_aabb()
		if not local_box.has_volume():
			continue
		bounds=bounds.merge(local_box) if valid else local_box
		valid=true
	return bounds if valid else AABB(Vector3(-1.04,-.53,-2.42),Vector3(2.08,1.66,4.84))

func update_inspection_camera() -> void:
	var side:=inspection_side
	if side<1 or side>4:
		return
	var changed:=inspection_cached_side!=side
	if changed or tick-inspection_last_tick>=15:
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
	camera.global_position=inspection_cached
	camera.fov=inspection_fov
	camera.look_at(inspection_aim,inspection_up)
