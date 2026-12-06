extends "res://yard06.gd"
# ENGINE-014 isolated integration. Exact Yard06 is immutable.
# Initial playable slice: visual assets, sprint, camera, charge/spin/burst, finite boost.
# Grapple/throw, boss skills and solver-driven modular fracture are separate remaining gates.
var gp5:Dictionary={}
var gp6:Dictionary={}
var motion8:Dictionary={}
const AIR8_ACTIONS=["jump_punch","jump_kick","flying_knee"]
# Query-only NPC membership bit. Existing physical collision layer/masks stay intact.
const NPC_BURST_QUERY_LAYER:=1<<19
var takeoff8_tick:=-999
var takeoff8_height:=0.0
var takeoff8_speed:=0.0
var takeoff8_sprint:=false
var takeoff8_spent:=false
var takeoff8_live:=false
var air8_motion:=Vector3.ZERO
var land8_tick:=-999
var evade8_heading:=Vector3.FORWARD
var evade8_kind:=""
var evade8_scale:=1.0
var sim7:Dictionary={}
var sim8:Dictionary={}
var visual7:Dictionary={}
var visual8:Dictionary={}
var vehicle8:Dictionary={}
var wreck8_nodes:Dictionary={}
var wreck8_stages:Dictionary={}
var glass8_pattern:=""
var action7:Dictionary={}
var environment7:Dictionary={}
var kinetic_bank:Dictionary={}
var impact8_bank:Dictionary={}
var impact8_serial:=0
var impact8_activation:=-1
var impact8_primary_count:=0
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
var grip_target:Dictionary={}
var grip_anchor:AnimatableBody3D
var grip_joint:PinJoint3D
var grip_body:RigidBody3D
var grip_local:=Vector3.ZERO
var grip_heading:=Vector3.FORWARD
var grip_side:="R"
var grip_start:=0
var grip_until:=0
var grip_id:=""
var grip_escape_checked:=false
var swing8_dir:=0.0
var swing8_travel:=0.0
var swing8_radial:=Vector3.ZERO
var swing8_tangent:=Vector3.ZERO
var swing8_sample_tick:=-999
var swing8_sample_valid_tick:=-999
var kinetic_field:Node3D
var kinetic_lane:=false
var kinetic_floor_bay:=false
var handling_bay:=false
var rear_test_sled:RigidBody3D
var rear_sled_direction:=Vector3.ZERO
var rear_sled_spent:=false
var chain_bay:=false
var support_visual7:Dictionary={}
var support_nodes7:Dictionary={}
var mark_map7:Dictionary={}
var marks_enabled7:=false
var prototype_mode:=""
var controls_help:PanelContainer
var controls_help_title:Label
var prototype_visual:Node3D
var last_underbody_tick:=-999
var underbody_logged_tick:=-999
var chassis8_ready:=false
var wheel8_shapes:Dictionary={}
var chassis8_clearance:=0.0
var launch8_activations:Dictionary={}
var fx8_map:Dictionary={}
var fx8_seen:Dictionary={}
var fx8_counts:Dictionary={}
var sheets8:Dictionary={}
var sheet8_queue:Array=[]

func _ready() -> void:
	gp5=read_json("res://assets/ry07/gp005_rules.json")
	if FileAccess.file_exists("res://assets/ry08/gp006_rules.json"):
		gp6=read_json("res://assets/ry08/gp006_rules.json")
	sim7=read_json("res://assets/ry07/sim007_policies.json")
	if FileAccess.file_exists("res://assets/ry08/sim008_policies.json"):
		sim8=read_json("res://assets/ry08/sim008_policies.json")
	visual7=read_json("res://assets/ry07/ART-010_visual_map.json")
	if FileAccess.file_exists("res://assets/ry08/characters/ART-012/integration_binding.json"):
		visual8=read_json("res://assets/ry08/characters/ART-012/integration_binding.json")
		fx8_map=read_json("res://assets/ry08/effects/ART-012/impact_visual_map.json")
		vehicle8=read_json("res://assets/ry08/vehicles/damage/ART-013/vehicle_visual_map.json")
	action7=read_json("res://assets/ry07/ART-010_action_map.json")
	environment7=read_json("res://assets/ry07/environment_map.json")
	support_visual7=read_json("res://assets/ry07/vehicle_visual_map.json")
	mark_map7=read_json("res://assets/ry07/kinetic_marks.json")
	super._ready()
	for row in read_json("res://assets/ry07/ART-010_motion.json").get("clips",[]):
		clips[row.id]=row
	for bindings in action7.get("action_bindings",{}).values():
		for row in bindings:
			if row.markers_s.has("contact_start"):
				art9.clip_adapters[row.clip]=row
	for key in ["charge","spin","burst","grapple","throw","shoulder_rush","rebound_spin","showboat_burst","blade_arc","pulse_cast"]:
		var p:Dictionary=gp5.powers[key]
		var rule:Dictionary=combat_rules.actions.heavy.duplicate(true)
		for field in ["hp","poise","injury","critical_bp"]:
			rule[field]=p[field]
		rule.can_down=p.has("launch")
		rule.detach=false
		combat_rules.actions[key]=rule
		gp3.actions[key]=gp5.actions[key]
	install_combat8()
	inspection_probe=Camera3D.new()
	inspection_probe.current=false
	add_child(inspection_probe)
	inspection_probe.current=false
	camera.make_current()
	for label in title_panel.find_children("*","Label",true,false):
		if label.text=="RAINLINE YARD 06":
			label.text="RAINLINE YARD 08" if not gp6.is_empty() else "RAINLINE YARD 07"
	for label in bottom_line.get_parent().find_children("*","Label",true,false):
		if label.text.begins_with("WASD"):
			label.text="F1 controls • J/K punch (stows weapon) • L kick • 5 use selected prototype • T reset"
			label.add_theme_font_size_override("font_size",12)
	build_controls_help()
	print("RY07_DELIVERIES clips=",clips.size()," gear_rows=",visual7.get("assets",[]).size()," audio_groups=",kinetic_bank.size()," sim=",sim7.get("asset_version","missing"))

# Admit actual authored source joints and clip times only; these are not
# authorization to hit. Every accepted contact still uses the posed resolver.
func install_combat8() -> void:
	if gp6.is_empty():
		return
	var base:="res://assets/ry08/characters/motion/ART-012/"
	var pack:=read_json(base+"ART-012_motion.json")
	var mapping:=read_json(base+"ART-012_action_map.json")
	if pack.source_rig.joint_names!=motion_names:
		push_error("RY08 motion joint order mismatch")
		return
	var ids:Array=["high_kick_L","high_kick_R","bob","weave_L","weave_R","sidestep_L","sidestep_R","evade_back","air_land_recover","throw_L","throw_R","slam_L","slam_R","swing_L","swing_R"]
	# GP006 #119: exact one-leaf overlay; preserve the admitted base row.
	gp5.powers["slam"]=gp6.powers.slam.duplicate(true)
	var ground_policy:=read_json("res://assets/ry08/gp006_ground_policy.json")
	var change:Dictionary=ground_policy.get("change",{})
	if str(change.get("path",""))!="powers.slam.lift" or int(change.get("from",0))!=int(gp6.powers.slam.lift) or int(change.get("to",0))!=-950:
		push_error("RY08 ground slam policy mismatch")
	else:
		gp5.powers["slam"].lift=int(change.to)
		print("RY08_GROUND_SLAM_POLICY lift=",gp5.powers.slam.lift," baseline=",gp6.powers.slam.lift)
	gp3.actions["slam"]=gp6.actions.slam
	for action in AIR8_ACTIONS:
		ids.append(action+"_L")
		ids.append(action+"_R")
		var power:Dictionary=gp6.powers[action]
		gp5.powers[action]=power
		gp3.actions[action]=gp6.actions[action]
		var rule:Dictionary=combat_rules.actions.heavy.duplicate(true)
		for field in ["hp","poise","injury","critical_bp"]:
			rule[field]=power[field]
		rule.can_down=power.has("launch")
		rule.detach=false
		combat_rules.actions[action]=rule
	for row in pack.clips:
		if row.id in ids:
			clips[row.id]=row
			var binding:Dictionary=mapping.action_bindings[row.id]
			motion8[row.id]=binding
			if binding.markers_s.has("contact_start"):
				art9.clip_adapters[row.id]=binding
	print("RY08_MOTION admitted=",motion8.size())

func air8_valid() -> bool:
	return not gp6.is_empty() and takeoff8_live and not player.is_on_floor() and player.global_position.y-takeoff8_height>=float(gp6.air.min_height_mm)/1000.0

func evade8_root(phase:float) -> Vector3:
	var samples:Array=motion8.get(evade8_kind,{}).get("cumulative_root_samples_s_m",[])
	if samples.size()<2:
		return Vector3.ZERO
	for i in range(1,samples.size()):
		if phase<=float(samples[i][0]):
			var a:Array=samples[i-1]
			var b:Array=samples[i]
			var w:=clampf((phase-float(a[0]))/maxf(.0001,float(b[0])-float(a[0])),0,1)
			var local:=Vector3(float(a[1]),0,float(a[3])).lerp(Vector3(float(b[1]),0,float(b[3])),w)
			return (Vector3(evade8_heading.z,0,-evade8_heading.x)*local.x+evade8_heading*local.z)*evade8_scale
	var last:Array=samples.back()
	return (Vector3(evade8_heading.z,0,-evade8_heading.x)*float(last[1])+evade8_heading*float(last[3]))*evade8_scale

# Yard08-only visual opening for the actual 1.4m concrete socket.
# Earlier yard source and all optional regression layouts retain their mat.
func ground8_visible_layout() -> bool:
	return not sim8.is_empty() and not handling_bay and not kinetic_lane and not kinetic_floor_bay and not chain_bay

func matte_box(p:Vector3,size:Vector3,color:String) -> MeshInstance3D:
	if ground8_visible_layout() and p.is_equal_approx(Vector3(0,.009,-.7)) and size.is_equal_approx(Vector3(6.5,.018,7.4)):
		# Four noncolliding mat strips around the actual socket at z=.25.
		super.matte_box(Vector3(-1.975,p.y,p.z),Vector3(2.55,size.y,7.4),color)
		super.matte_box(Vector3(1.975,p.y,p.z),Vector3(2.55,size.y,7.4),color)
		super.matte_box(Vector3(0,p.y,-2.425),Vector3(1.4,size.y,3.95),color)
		return super.matte_box(Vector3(0,p.y,1.975),Vector3(1.4,size.y,2.05),color)
	return super.matte_box(p,size,color)

func cylinder(parent:Node3D,p:Vector3,rad:float,height:float,color:Color,sides:int=16) -> MeshInstance3D:
	if ground8_visible_layout() and absf(p.x)<.001 and absf(p.z+.6)<.001 and (is_equal_approx(rad,3.15) or is_equal_approx(rad,2.96) or is_equal_approx(rad,1.05)):
		# Outline the sparring zone without painting over the damageable patch.
		var outline:=super.cylinder(parent,p,rad,height,color,sides)
		outline.hide()
		if rad>2.0:
			var ring:=TorusMesh.new()
			ring.inner_radius=rad-.045
			ring.outer_radius=rad
			outline.mesh=ring
			outline.position.y=.035
			outline.show()
		return outline
	return super.cylinder(parent,p,rad,height,color,sides)

func reset_arena() -> void:
	launch8_activations.clear()
	fx8_seen.clear()
	fx8_counts.clear()
	release_grip("reset")
	rear_test_sled=null
	rear_sled_spent=false
	chassis8_ready=false
	wheel8_shapes.clear()
	chassis8_clearance=0.0
	for row in sheets8.values():
		if is_instance_valid(row.get("next_visual")):
			row.next_visual.queue_free()
	sheets8.clear()
	sheet8_queue.clear()
	kinetic_field=null
	support_nodes7.clear()
	wreck8_nodes.clear()
	wreck8_stages.clear()
	glass8_pattern=""
	takeoff8_tick=-999
	takeoff8_live=false
	takeoff8_spent=false
	air8_motion=Vector3.ZERO
	land8_tick=-999
	evade8_kind=""
	last_underbody_tick=-999
	underbody_logged_tick=-999
	prototype_visual=null
	prototype_mode="" # T always restores ordinary unarmed/equipped-tool controls.
	if is_instance_valid(controls_help):
		controls_help.hide()
	impact8_activation=-1
	impact8_primary_count=0
	print("RY08_RESET_LOADOUT standard tick=",tick)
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
	if handling_bay:
		# Keep actual NPCs in the western spectator area only in this optional
		# reset layout; do not disable their collisions or alter combat values.
		for a in actors:
			if a.id=="toybox.rare_showboat":
				a.home=Vector3(-1.6,0,6.2)
				a.body.position=a.home
		# Mirror the proven east-side rail and corner in an explicit optional
		# handling layout. Keep the approach from the spawn to the sedan open.
		var corner:=arena.find_child("SideTestCornerRight",true,false) as StaticBody3D
		if is_instance_valid(corner):
			arena.remove_child(corner)
			corner.queue_free()
		var mirrored:=static_box(Vector3(3.4,.8,-1.0),Vector3(.7,1.6,2.8),Color("#78878b"))
		mirrored.name="HandlingMirrorCorner"
		var rail:=static_box(Vector3(2,.43,5.6),Vector3(.35,.86,16.8),Color("#34434b"))
		rail.name="HandlingMirrorRail"
		sign_at(Vector3(2,1.5,8),"06 / HANDLING BAY • 8 REAR SLED",24,Color("#ffdb9b"),true)
		print("RY07_HANDLING_BAY enabled=true tick=",tick)
	kinetic_field=preload("res://yard07_kinetics.gd").new()
	arena.add_child(kinetic_field)
	if kinetic_floor_bay:
		car.position=Vector3(0,.57,4.0)
		car.linear_velocity=Vector3.ZERO
	elif chain_bay:
		car.position=Vector3(7,.57,6.2)
		car.linear_velocity=Vector3.ZERO
	if not sim8.is_empty():
		install_chassis8()
	kinetic_field.call("configure",self,environment7,sim7,combat_epoch,car,kinetic_lane,kinetic_floor_bay,chain_bay)
	if not sim8.is_empty() and not handling_bay and not kinetic_lane and not kinetic_floor_bay and not chain_bay:
		var map8:=read_json("res://assets/ry08/world/destruction/ART-013/v0.4/environment_map.json")
		kinetic_field.call("configure_structure8",map8,sim8,arena)
		if chassis8_ready:
			setup_sheets8(map8)
	if chain_bay:
		sign_at(Vector3(-1,2.4,6),"07 / DEBRIS TRANSFER • Z RELEASE",30,Color("#ffdb9b"),true)
		print("RY07_CHAIN_BAY enabled=true tick=",tick)
	sign_at(Vector3(7,2.65,7.6) if kinetic_lane else Vector3(-6,2.65,9.5),"04 / KINETIC • MASONRY + FLOOR",30,Color("#ffdb9b"),true)
	print("RY07_ENV_MODE lane=",kinetic_lane," floor_bay=",kinetic_floor_bay," tick=",tick)
	if kinetic_floor_bay:
		sign_at(Vector3(-1.9,2.1,.8),"Z • GRAVITY TEST",28,Color("#ffdb9b"),true)
	for actor in actors:
		if not actor.is_player and gp5.get("bosses",{}).has(actor.id):
			actor.hp=int(gp5.bosses[actor.id].hp_target)
			print("RY07_BOSS_HP actor=",actor.id," hp=",actor.hp)

# Same ragdoll shapes/mass/solver as Yard06; add contact monitoring only.
func doll_part(pose_world:Transform3D,size:Vector3,offset:Vector3) -> RigidBody3D:
	var b:RigidBody3D=preload("res://impact_car.gd").new()
	# Publish the final pose and shape before registering a passive grip body
	# with the physics server. Ordinary impact ragdolls retain their old path.
	if passive_doll_start:
		b.transform=arena.global_transform.affine_inverse()*pose_world
	else:
		arena.add_child(b)
		b.global_transform=pose_world
	b.mass=1.5
	b.collision_layer=2
	b.collision_mask=1
	b.linear_damp=.5
	b.angular_damp=1.0
	shape_box(b,size,offset)
	if passive_doll_start:
		arena.add_child(b)
	b.set("min_impulse",.05)
	if is_instance_valid(kinetic_field):
		kinetic_field.call("register_source",b,"ragdoll")
	return b

# Admit a replacement only for the exact existing catalog/prototype socket.
# Bounds are measured from actual imported mesh instances. Gameplay tip,
# inventory and rarity remain owned by their original rules.
func gear_bounds8(v:Node3D) -> AABB:
	var found:=false
	var bounds:=AABB()
	var nodes:Array[Node]=v.find_children("*","MeshInstance3D",true,false)
	if v is MeshInstance3D:
		nodes.append(v)
	for node in nodes:
		var mesh:=node as MeshInstance3D
		if mesh.mesh==null:
			continue
		var b: AABB=(v.global_transform.affine_inverse()*mesh.global_transform)*mesh.get_aabb()
		bounds=bounds.merge(b) if found else b
		found=true
	return bounds

func gear_mesh(a:Dictionary,row:Dictionary) -> Node3D:
	var scene:=load("res://assets/ry07/"+str(row.path).get_file()) as PackedScene
	if scene==null:
		push_error("RY07 missing gear "+str(row.path))
		return null
	var joint_name:=str(row.joint)
	for candidate in visual8.get("equipment",[]):
		var catalog_match:bool=not str(row.get("catalog_id","")).is_empty() and row.get("catalog_id","")==candidate.get("catalog_id","")
		var prototype_match:bool=not str(row.get("prototype_id","")).is_empty() and row.get("prototype_id","")==candidate.get("prototype_id","")
		if not (catalog_match or prototype_match) or not joint_name in candidate.joints or not row.has("bounds_m"):
			continue
		var replacement:=load("res://assets/ry08/characters/ART-012/"+str(candidate.file)) as PackedScene
		if replacement==null:
			break
		var v8:=attach(a.sk,joint_name,replacement)
		if v8==null:
			break
		v8.position=v_from(candidate.translation_m)
		v8.quaternion=q_from(candidate.rotation_xyzw)
		var bound:=gear_bounds8(v8)
		var prior_min:=v_from(row.bounds_m[0])
		var prior_max:=v_from(row.bounds_m[1])
		var difference:Vector3=(bound.position-prior_min).abs().max((bound.end-prior_max).abs())
		if bound.size.length()>.01 and difference.x<=.13 and difference.y<=.15 and difference.z<=.13:
			print("RY08_GEAR_BIND actor=",a.id," joint=",joint_name," asset=",candidate.file," bounds=",bound," unchanged_tip=true")
			# Preserve inherited RY07_GEAR evidence and item lookup.
			print("RY07_GEAR actor=",a.id," item=",row.get("catalog_id",row.get("expression_id","prototype"))," asset=",replacement.resource_path)
			return v8
		var holder:=v8.get_parent()
		holder.hide()
		holder.get_parent().remove_child(holder)
		holder.queue_free()
		print("RY08_GEAR_FALLBACK actor=",a.id," joint=",joint_name," asset=",candidate.file," difference=",difference)
		break
	var v:=attach(a.sk,joint_name,scene)
	if v==null:
		push_error("RY07 gear bone "+joint_name)
		return null
	v.position=v_from(row.translation_m)
	v.quaternion=q_from(row.rotation_xyzw)
	print("RY07_GEAR actor=",a.id," item=",row.get("catalog_id",row.get("expression_id","prototype"))," asset=",scene.resource_path)
	return v

func make_actor(p:Vector3,id:String,is_player:bool) -> Dictionary:
	var a:=super.make_actor(p,id,is_player)
	if not is_player:
		var npc_body:CharacterBody3D=a.body
		npc_body.collision_layer=npc_body.collision_layer|NPC_BURST_QUERY_LAYER
	if visual_look!="stylized" or visual7.is_empty():
		return a
	if not is_player and not visual8.is_empty():
		install_identity8(a,id)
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
	# Full-rig heads include their own facial geometry. Do not overlay ART010 faces.
	if a.get("identity8",false):
		return a
	var expression:="focused" if is_player else ("brace" if id=="toybox.brace" else ("rebound" if id=="toybox.rebound" else "showboat"))
	for row in visual7.assets:
		if row.get("expression_id","")==expression:
			a.face=gear_mesh(a,row)
			break
	return a

# Full canonical skinned replacement, not a second head overlay. Existing
# body physics, joint indices, progression, and actor IDs stay unchanged.
func install_identity8(a:Dictionary,id:String) -> void:
	var variant:="head_crop" if id=="toybox.brace" else ("head_swept" if id=="toybox.rebound" else "head_curls")
	var path:="res://assets/ry08/characters/ART-012/full_rig_variants/"+variant+"_full.glb"
	var scene:=load(path) as PackedScene
	if scene==null:
		push_error("RY08 missing identity "+path)
		return
	var previous:Node3D=a.rig
	var old_sk:Skeleton3D=a.sk
	var rig:=scene.instantiate() as Node3D
	a.body.add_child(rig)
	rig.transform=previous.transform
	var sk:=find_skeleton(rig)
	if sk==null or sk.get_bone_count()!=old_sk.get_bone_count():
		rig.queue_free()
		push_error("RY08 identity rig count "+id)
		return
	for i in range(sk.get_bone_count()):
		if sk.get_bone_name(i)!=old_sk.get_bone_name(i) or sk.get_bone_parent(i)!=old_sk.get_bone_parent(i) or not sk.get_bone_rest(i).is_equal_approx(old_sk.get_bone_rest(i)):
			rig.queue_free()
			push_error("RY08 identity rig rest "+id)
			return
	a.body.remove_child(previous)
	previous.queue_free()
	a.rig=rig
	a.sk=sk
	a.identity8=true
	print("RY08_IDENTITY actor=",id," variant=",variant," bones=",sk.get_bone_count())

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
				if row.joint=="hand_R":
					v.visible=prototype_mode.is_empty()
	install_prototype_visual()

func install_prototype_visual() -> void:
	if is_instance_valid(prototype_visual):
		var old:=prototype_visual.get_parent()
		old.hide()
		old.queue_free()
	prototype_visual=null
	if actors.is_empty() or prototype_mode.is_empty():
		return
	for row in visual7.assets:
		if row.get("prototype_id","")==prototype_mode+"_R":
			prototype_visual=gear_mesh(actors[0],row)
			break

func set_prototype(kind:String) -> void:
	if not can_power() or not grip_target.is_empty() or charge_tick>=0 or (not kind.is_empty() and visual_look!="stylized"):
		notify("Finish current action before changing loadout")
		return
	prototype_mode=kind
	rebuild_player_gear()
	print("RY07_PROTOTYPE mode=",("standard" if kind.is_empty() else kind)," equipped_tool=",equipped.tool," cash=",cash," tick=",tick)
	notify("Standard gear" if kind.is_empty() else ("Ribbon Arc • 5 use" if kind=="blade_arc" else "Glow Popper • 5 use"))

# Nonmodal, on-demand keyboard guide; no simulation or physics changes.
func build_controls_help() -> void:
	var layer:=CanvasLayer.new()
	layer.layer=20
	add_child(layer)
	var root:=Control.new()
	layer.add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter=Control.MOUSE_FILTER_IGNORE
	controls_help=PanelContainer.new()
	root.add_child(controls_help)
	controls_help.anchor_left=.05
	controls_help.anchor_right=.95
	controls_help.anchor_top=.055
	controls_help.anchor_bottom=.945
	controls_help.mouse_filter=Control.MOUSE_FILTER_IGNORE
	var panel_style:=StyleBoxFlat.new()
	panel_style.bg_color=Color(.045,.065,.085,.97)
	panel_style.border_color=Color("#729ca7")
	panel_style.set_border_width_all(1)
	panel_style.set_corner_radius_all(12)
	panel_style.content_margin_left=16
	panel_style.content_margin_right=16
	panel_style.content_margin_top=12
	panel_style.content_margin_bottom=12
	controls_help.add_theme_stylebox_override("panel",panel_style)
	var body:=VBoxContainer.new()
	controls_help.add_child(body)
	body.add_theme_constant_override("separation",7)
	controls_help_title=Label.new()
	controls_help_title.text="CONTROLS / Standard"
	controls_help_title.add_theme_font_size_override("font_size",23)
	body.add_child(controls_help_title)
	var sub:=Label.new()
	sub.text="F1 / Esc close guide  •  Live game continues  •  J/K/L stow experimental weapons"
	sub.add_theme_font_size_override("font_size",13)
	body.add_child(sub)
	var scroll:=ScrollContainer.new()
	scroll.size_flags_vertical=Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	body.add_child(scroll)
	var groups:=GridContainer.new()
	groups.columns=2
	groups.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	groups.add_theme_constant_override("h_separation",16)
	groups.add_theme_constant_override("v_separation",10)
	scroll.add_child(groups)
	for section in [
		["MOVE / FIGHT",["W A S D|Move / steer","Shift + move|Sprint","Space|Jump / vehicle brake","J / K / L|Light / heavy / low kick","Shift + L|High kick","Airborne J/K/L|Punch / kick / sprint knee","B|Guard / timed parry","Q / direction + Q|Evade / bob / sidestep","F / R|Combat focus / aim"]],
		["POWERS / GEAR",["Shift + K (hold)|Charge, release K","U / O|Spin / area burst","G / G / Q|Grab / throw / release","Held: A/D / K|Swing / slam","1 / 2 / 3|Standard / blade / pulse","5|Use selected prototype","J / K|Stow and punch","4 / H|Optional / all injury marks","I|Shop"]],
		["DRIVE / EXPLORE",["E|Interact / enter / exit","W / S / A / D|Accelerate / reverse / steer","Shift / Space|Boost / brake","X|Cycle inspection views","T|Reset arena and prototype","Y|Character look","M|Group sparring","Esc|Quit (guide closed)"]],
		["OPTIONAL TEST BAYS",["C|Switch crash target / reset","N|Modular wall bay","P / Z|Floor bay / gravity release","6 / 8|Handling bay / rear sled","7 / Z|Debris transfer bay / release","V|Reinforced impact sled","F1|Open / close this guide"]]
	]:
		var block:=VBoxContainer.new()
		block.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		groups.add_child(block)
		var heading:=Label.new()
		heading.text=section[0]
		heading.modulate=Color("#a2e8ed")
		heading.add_theme_font_size_override("font_size",15)
		block.add_child(heading)
		for item in section[1]:
			var split:PackedStringArray=str(item).split("|",true,1)
			var row:=HBoxContainer.new()
			row.add_theme_constant_override("separation",8)
			block.add_child(row)
			var cap:=Label.new()
			cap.text=split[0]
			cap.custom_minimum_size.x=145
			cap.add_theme_font_size_override("font_size",13)
			cap.modulate=Color("#ffd49a")
			row.add_child(cap)
			var action:=Label.new()
			action.text=split[1]
			action.add_theme_font_size_override("font_size",13)
			row.add_child(action)
	controls_help.hide()

func add_injury(a:Dictionary,region:String) -> void:
	super.add_injury(a,region)
	sync_optional_mark(a,region)

func sync_optional_mark(a:Dictionary,region:String) -> void:
	var legacy:Node3D=a.get("injuries",{}).get(region)
	var marks:Dictionary=a.get("ry07_marks",{})
	var level:=limb_level(a,region) if region.begins_with("arm") or region.begins_with("leg") else 0
	var show_new:=marks_enabled7 and injury_effects and level>=2
	if show_new and not marks.has(region):
		for row in mark_map7.get("assets",[]):
			if row.region_id==region:
				var mark:=gear_mesh(a,row)
				if is_instance_valid(mark):
					marks[region]=mark
					a.ry07_marks=marks
				break
	var mark:Node3D=marks.get(region)
	if is_instance_valid(mark):
		mark.visible=show_new
		var band:=mark.find_child("severity_band_1",true,false) as Node3D
		if is_instance_valid(band):
			band.visible=level>=3
	if is_instance_valid(legacy):
		legacy.visible=injury_effects and not (show_new and is_instance_valid(mark))
	if show_new and is_instance_valid(mark):
		print("RY07_OPTIONAL_MARK actor=",a.id," region=",region," level=",level," visible=true")
	var state_key:=str(level)+":"+str(is_instance_valid(mark) and mark.visible)+":"+str(is_instance_valid(legacy) and legacy.visible)
	var last:Dictionary=a.get("ry07_mark_states",{})
	if last.get(region,"")!=state_key:
		last[region]=state_key
		a.ry07_mark_states=last
		print("RY07_MARK_VISUAL actor=",a.id," region=",region," level=",level," points=",a.get("injury_points",{}).get(region,0)," new=",is_instance_valid(mark) and mark.visible," legacy=",is_instance_valid(legacy) and legacy.visible," enabled=",marks_enabled7," tick=",tick)

func sync_all_optional_marks() -> void:
	for a in actors:
		for region in a.get("injury_points",{}):
			sync_optional_mark(a,str(region))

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
	load_impact8_audio()

# AUDIO-008 uses a separate verified bank. Preserve all prior cues and loop
# semantics. These one-shots are admitted once from resolved contact/edges.
func load_impact8_audio() -> void:
	var manifest_path:="res://assets/ry08/audio008_manifest.json"
	if not FileAccess.file_exists(manifest_path):
		return
	var bank:=read_json(manifest_path)
	var count:=0
	for row in bank.get("new_assets",[]):
		var path:="res://audio/ry08/"+str(row.runtime_path).get_file()
		var stream:=load(path) as AudioStream
		if stream==null:
			push_error("RY08 missing verified audio "+path)
			continue
		var cue:String=row.cue_label
		if not impact8_bank.has(cue):
			impact8_bank[cue]=[]
		# Hold loops until a real swing/constraint lifetime is wired.
		impact8_bank[cue].append({"stream":stream,"gain":float(row.gain_db),"priority":int(row.priority),"cap":int(row.group_voice_cap),"loop":bool(row.loop)})
		count+=1
	print("RY08_AUDIO_BANK assets=",count," groups=",impact8_bank.size())
	if count!=71:
		push_error("RY08 incomplete impact bank")

func play_impact8(cue:String,category:String) -> bool:
	if not impact8_bank.has(cue):
		return false
	var variants:Array=impact8_bank[cue]
	var row:Dictionary=variants[impact8_serial%variants.size()]
	impact8_serial+=1
	if row.loop:
		return false
	var active:=0
	for voice in voices:
		if not voice.playing:
			continue
		for variant in variants:
			if voice.stream==variant.stream:
				active+=1
				break
	if active>=int(row.cap):
		return false
	var key:="ry08_"+cue
	audio[key]=row.stream
	var before:=audio_starts
	# Manifest gain is applied once; existing master remains -3 dB.
	play_layer(key,float(row.gain),4 if int(row.priority)>=95 else 2)
	if audio_starts>before:
		print("RY08_AUDIO_START cue=",cue," category=",category," attack=",attack_count," tick=",tick," epoch=",combat_epoch)
		return true
	return false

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
	if not impact8_bank.is_empty():
		if impact8_activation!=attack_count:
			impact8_activation=attack_count
			impact8_primary_count=0
		if impact8_primary_count>=3:
			return
		impact8_primary_count+=1
		var primary:="heavy_contact" if attack_heavy else "clean_punch"
		if guard:
			primary="guard_deflect"
		elif high_active:
			primary="snap_kick"
		elif power_active in AIR8_ACTIONS:
			primary="air_punch" if power_active=="jump_punch" else ("air_kick" if power_active=="jump_kick" else "flying_knee")
		elif power_active=="spin":
			primary="spin_contact"
		elif power_active=="burst":
			primary="push_contact"
		elif grounded or kick:
			# Retain previous dedicated low/grounded kick cues as one primary.
			play_sound("grounded" if grounded else "kick",-3.0)
			return
		var started:=play_impact8(primary,"player_contact")
		if started and crit and not guard:
			play_impact8("critical_accent","confirmed_critical")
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
	# The inherited resolver calls this only after consuming a real chassis
	# damage episode. No speculative material cue or second primary.
	if not impact8_bank.is_empty():
		play_impact8("chassis_heavy" if dv>=4.0 else "chassis_light","vehicle_damage")
		print("RY02_CRASH_AUDIO intensity=",clampf(dv/7.0,0,1)," delta_v=",dv)
		return
	super.crash_audio(dv)
	if dv>=4.0:
		play_kinetic("vehicle_slam")

func pose(a:Dictionary,dt:float,speed:float) -> void:
	super.pose(a,dt,speed)
	if not a.is_player or a.down>0 or a.terminal or seated:
		return
	if not evade8_kind.is_empty() and tick<dodge_until and attack_elapsed<0:
		a.facing=evade8_heading
		a.rig.rotation.y=atan2(evade8_heading.x,evade8_heading.z)
		sample_clip(a,evade8_kind,float(tick-evasion_start)/60.0,1.0)
		return
	if tick-land8_tick<16 and attack_elapsed<0 and clips.has("air_land_recover"):
		sample_clip(a,"air_land_recover",float(tick-land8_tick)/60.0,1.0)
		return
	if not grip_target.is_empty() and attack_elapsed<0:
		a.facing=grip_heading
		a.rig.rotation.y=atan2(grip_heading.x,grip_heading.z)
		if swing8_dir!=0 and clips.has("swing_"+grip_side):
			sample_clip(a,"swing_"+grip_side,fmod(swing8_travel/TAU,1.0)*1.2,1.0)
		else:
			sample_clip(a,"grapple_"+grip_side,.27,1.0)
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
	if kind in ["blade_arc","pulse_cast"] and (prototype_mode!=kind or limb_level(actors[0],"arm_R")>=3 or not is_instance_valid(prototype_visual)):
		return
	if (kind in ["throw","slam"] and grip_target.is_empty()) or (not kind in ["throw","slam"] and not grip_target.is_empty()):
		return
	if not can_power() or tick<int(power_ready.get(kind,0)) or player_stamina<float(gp5.powers[kind].cost):
		if trace_mode and kind in ["burst","grapple","slam"]:
			print("RY08_POWER_REJECT kind=",kind," tick=",tick," hp=",player_hp," down=",actors[0].down," stagger=",actors[0].stagger," stamina=",player_stamina," elapsed=",attack_elapsed," buffer=",attack_buffer," cooldown=",cooldown," ready_tick=",power_ready.get(kind,0)," dodge_until=",dodge_until," guarding=",Input.is_physical_key_pressed(KEY_B))
		notify("Power unavailable • recover first")
		return
	var limb:="leg_" if kind in ["jump_kick","flying_knee"] else "arm_"
	if limb_level(actors[0],limb+"R")>=3 and limb_level(actors[0],limb+"L")>=3:
		notify("Power unavailable • limb injury")
		return
	power_pending=kind
	attack_buffer=.23
	input_expiry=tick+ceili(float(gp4.motion.prepare_timeout_ms)*.06)
	queued_combo=false
	queued_kick=false
	queued_high=false
	print("RY07_POWER_REQUEST kind=",kind," tick=",tick)

func _unhandled_key_input(e:InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and is_instance_valid(controls_help):
		if e.keycode==KEY_F1 or (e.keycode==KEY_ESCAPE and controls_help.visible):
			controls_help.visible=not controls_help.visible
			controls_help_title.text="CONTROLS / "+("Standard" if prototype_mode.is_empty() else ("Ribbon Arc" if prototype_mode=="blade_arc" else "Glow Popper"))
			print("RY08_HELP visible=",controls_help.visible," tick=",tick)
			get_viewport().set_input_as_handled()
			return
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
		if e.keycode in [KEY_1,KEY_2,KEY_3] and not seated and not shop_open:
			set_prototype("" if e.keycode==KEY_1 else ("blade_arc" if e.keycode==KEY_2 else "pulse_cast"))
			return
		if e.keycode==KEY_4 and not seated and not shop_open:
			marks_enabled7=not marks_enabled7
			sync_all_optional_marks()
			print("RY07_MARK_SETTING enabled=",marks_enabled7," tick=",tick)
			notify("Optional injury marks "+("ON" if marks_enabled7 else "OFF"))
			return
		if e.keycode==KEY_H:
			super._unhandled_key_input(e)
			sync_all_optional_marks()
			return
		if e.keycode==KEY_5 and not prototype_mode.is_empty():
			queue_power(prototype_mode)
			return
		if not prototype_mode.is_empty() and e.keycode in [KEY_J,KEY_K,KEY_L]:
			# Standard attacks stow the experimental weapon on the same key press.
			if not can_power() or not grip_target.is_empty() or charge_tick>=0:
				notify("Finish current action before using punches")
				return
			set_prototype("")
			print("RY08_AUTO_STOW key=",("J" if e.keycode==KEY_J else ("K" if e.keycode==KEY_K else "L"))," tick=",tick)
		if e.keycode==KEY_7:
			chain_bay=not chain_bay
			handling_bay=false
			kinetic_floor_bay=false
			kinetic_lane=false
			reset_arena()
			notify("Debris transfer bay "+("ON • Z releases weights" if chain_bay else "OFF"))
			return
		if e.keycode==KEY_Z and chain_bay:
			if is_instance_valid(kinetic_field):
				kinetic_field.call("release_chain_weights")
			return
		if e.keycode==KEY_8 and handling_bay:
			operate_rear_test_sled()
			return
		if e.keycode==KEY_6:
			chain_bay=false
			handling_bay=not handling_bay
			kinetic_floor_bay=false
			kinetic_lane=false
			reset_arena()
			notify("Symmetric handling bay "+("ON" if handling_bay else "OFF"))
			return
		if e.keycode==KEY_P:
			chain_bay=false
			handling_bay=false
			kinetic_floor_bay=not kinetic_floor_bay
			kinetic_lane=false
			reset_arena()
			notify("Floor / launch bay "+("ON • Z releases test weight" if kinetic_floor_bay else "OFF"))
			return
		if e.keycode==KEY_Z and kinetic_floor_bay:
			if is_instance_valid(kinetic_field):
				kinetic_field.call("release_weight")
			return
		if e.keycode==KEY_N:
			chain_bay=false
			handling_bay=false
			kinetic_floor_bay=false
			kinetic_lane=not kinetic_lane
			reset_arena()
			notify("Modular crash lane "+("ON" if kinetic_lane else "OFF"))
			return
		if e.keycode==KEY_G:
			if not grip_target.is_empty():
				if tick-grip_start>=ceili(float(gp5.grapple.throw_earliest_ms)*.06):
					if swing8_dir!=0 and not swing8_release_ready():
						notify("Keep swinging • measured release not ready")
					else:
						queue_power("throw")
				else:
					notify("Hold briefly before throwing")
			else:
				queue_power("grapple")
			return
		if not grip_target.is_empty():
			if e.keycode==KEY_Q:
				release_grip("player_release")
				return
			if e.keycode==KEY_K and gp5.powers.has("slam"):
				if tick-grip_start>=ceili(float(gp5.grapple.throw_earliest_ms)*.06):
					queue_power("slam")
				return
			if e.keycode in [KEY_E,KEY_I,KEY_J,KEY_K,KEY_L,KEY_U,KEY_O,KEY_B]:
				return
		if not gp6.is_empty() and takeoff8_live and not player.is_on_floor() and e.keycode in [KEY_J,KEY_K,KEY_L] and not seated and not shop_open:
			if air8_valid() and not takeoff8_spent and tick-takeoff8_tick<=ceili(float(gp6.air.max_takeoff_age_ms)*.06):
				var air_kind:="jump_punch" if e.keycode!=KEY_L else ("flying_knee" if takeoff8_sprint else "jump_kick")
				queue_power(air_kind)
			else:
				notify("Aerial action unavailable • land first")
			return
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
			var previous_knock:=Vector3(actors[0].knock)
			var heading:=planar(Vector3(actors[0].facing)).normalized()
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
				if not gp6.is_empty() and motion8.has("bob"):
					evade8_kind="bob" if Input.is_physical_key_pressed(KEY_W) else (("sidestep_" if Input.is_physical_key_pressed(KEY_SHIFT) else "weave_")+("L" if side>0 else "R") if side!=0 else "evade_back")
					evade8_heading=heading
					evade8_scale=float(gp3.limbs.evade[maxi(limb_level(actors[0],"leg_L"),limb_level(actors[0],"leg_R"))])/1000.0
					actors[0].knock=previous_knock
					print("RY08_EVADE_PATH kind=",evade8_kind," tick=",tick," scale=",evade8_scale)
				print("RY07_EVADE clip=",evasion_clip," tick=",tick)
			return
	super._unhandled_key_input(e)

func strike(heavy:bool) -> void:
	if charge_tick>=0 or not power_pending.is_empty() or not power_active.is_empty() or not grip_target.is_empty():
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
		if kind in ["throw","slam"] and grip_target.is_empty():
			return
		var limb:="leg_" if kind in ["jump_kick","flying_knee"] else "arm_"
		if kind in AIR8_ACTIONS and (not air8_valid() or takeoff8_spent):
			return
		active_side="R" if kind in ["blade_arc","pulse_cast"] else (grip_side if kind in ["throw","slam"] else ("R" if limb_level(actors[0],limb+"R")<3 else "L"))
		if limb_level(actors[0],limb+active_side)>=3:
			return
		active_clip=kind+"_"+active_side
		if not clips.has(active_clip):
			push_error("RY07 missing power clip "+active_clip)
			return
		player_stamina-=float(rule.cost)
		if kind in ["throw","slam"]:
			grip_until+=ceili(float(gp5.grapple.throw_window_extension_ms)*.06)
		power_active=kind
		power_targets.clear()
		power_ready[kind]=tick+ceili(float(rule.cooldown)*.06)
		attack_elapsed=0
		attack_heavy=true
		kicking=kind in ["jump_kick","flying_knee"]
		if kind in AIR8_ACTIONS:
			takeoff8_spent=true
			air8_motion=planar(player.velocity).limit_length(takeoff8_speed)
			print("RY08_AIR_COMMIT kind=",kind," takeoff=",takeoff8_tick," tick=",tick," height=",player.global_position.y-takeoff8_height," speed=",takeoff8_speed," sprint=",takeoff8_sprint)
		grounded_action=false
		high_active=false
		commit_heading=grip_heading if kind in ["throw","slam"] else planar(Vector3(actors[0].facing)).normalized()
		root_applied=Vector3.ZERO
		support_anchors.clear()
		combo_hits.clear()
		attack_count+=1
		strike_done=false
		previous_tip=attack_tip(actors[0])
		print("RY07_POWER_COMMIT kind=",kind," clip=",active_clip," tick=",tick," stamina=",player_stamina," plant_ticks=",plant_ticks)
		notify(kind.to_upper())
		if kind in ["charge","spin","burst"]:
			if not impact8_bank.is_empty() and kind!="charge":
				play_impact8("spin_motion" if kind=="spin" else "area_release","motion")
			else:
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
	if phase>=float(clip.markers_s.contact_start) and phase<=float(clip.markers_s.contact_end) and power_targets.size()<cap and (not power_active in AIR8_ACTIONS or air8_valid()):
		if power_active=="grapple":
			for n in range(7):
				if acquire_grip(previous_tip.lerp(tip,float(n)/6.0)):
					break
		elif power_active in ["throw","slam"]:
			if phase>=float(clip.markers_s.get("release_intent",clip.markers_s.get("throw_release",.34))) and not grip_target.is_empty():
				commit_throw(tip)
		elif power_active=="blade_arc":
			var sk:Skeleton3D=actors[0].sk
			var hand:Vector3=sk.global_transform*sk.get_bone_global_pose(sk.find_bone("hand_R")).origin
			for n in range(7):
				if power_targets.size()>=cap:
					break
				resolve_contact(previous_tip.lerp(tip,float(n)/6.0))
			for n in range(5):
				if power_targets.size()>=cap:
					break
				resolve_contact(hand.lerp(tip,.2+float(n)/5.0))
		elif power_active=="pulse_cast":
			if not strike_done and phase>=float(clip.markers_s.get("cast_release",.38)):
				strike_done=true
				cast_prototype_pulse(tip)
		elif power_active=="burst":
			# Explicit physical area overlap, then the same posed/LOS resolver;
			# each actual target at most once. No radial damage outside overlap.
			var q:=PhysicsShapeQueryParameters3D.new()
			var sphere:=SphereShape3D.new()
			sphere.radius=float(gp5.powers.burst.reach)/1000.0
			q.shape=sphere
			q.transform=Transform3D(Basis.IDENTITY,player.global_position+Vector3.UP*.8)
			# The shared world layer can saturate the query with static mesh
			# shapes before a nearby NPC is returned. Query only NPC bodies;
			# the original physical overlap, posed volume and LOS checks remain.
			q.collision_mask=NPC_BURST_QUERY_LAYER
			q.exclude=[player.get_rid()]
			var overlaps:=get_world_3d().direct_space_state.intersect_shape(q,64)
			if trace_mode and tick%3==0:
				var candidates:Array=[]
				for a in actors:
					if a.is_player:
						continue
					var overlapped:=false
					for h in overlaps:
						if h.collider==a.body:
							overlapped=true
					var chest:int=a.sk.find_bone("chest")
					var point:Vector3=a.sk.global_transform*a.sk.get_bone_global_pose(chest).origin if chest>=0 else Vector3(a.body.position)+Vector3.UP*.85
					candidates.append({"actor":a.id,"overlap":overlapped,"range":point.distance_to(q.transform.origin),"clear":clear_strike(actors[0],a,point),"posed":not posed_region(a,point,.30).is_empty(),"down":a.down,"terminal":a.terminal})
				print("RY08_BURST_AUDIT serial=",attack_count," tick=",tick," pos=",player.position," radius=",sphere.radius," overlaps=",overlaps.size()," candidates=",JSON.stringify(candidates))
			for hit in overlaps:
				if power_targets.size()>=cap:
					break
				for a in actors:
					if not a.is_player and not a.terminal and a.down<=0 and a.body==hit.collider and not power_targets.has(a.id):
						var sk:Skeleton3D=a.sk
						# Area strikes may touch any exposed posed region inside the
						# actual overlap, not only one potentially occluded chest
						# point. Keep the identical reach, LOS and per-target cap.
						for joint_name in ["chest","pelvis","neck","head","upper_arm_L","upper_arm_R","thigh_L","thigh_R"]:
							var bone:=sk.find_bone(joint_name)
							if bone<0:
								continue
							var point:Vector3=sk.global_transform*sk.get_bone_global_pose(bone).origin
							if point.distance_to(q.transform.origin)>sphere.radius or not clear_strike(actors[0],a,point):
								continue
							power_candidate_filter=a.id
							var connected:=resolve_contact(point)
							power_candidate_filter=""
							if connected or power_targets.has(a.id):
								break
		else:
			for n in range(7):
				if power_targets.size()>=cap:
					break
				resolve_contact(previous_tip.lerp(tip,float(n)/6.0))
	previous_tip=tip
	if phase>=float(clip.duration_s):
		finish_power(false)

# Game-only energy effect: one committed, finite physical ray, no homing,
# no real-world weapon model, no damage outside the existing contact resolver.
func cast_prototype_pulse(origin:Vector3) -> void:
	var reach:=float(gp5.powers.pulse_cast.reach)/1000.0
	var distance:=maxf(.05,reach-planar(origin-player.global_position).length())
	var end:=origin+commit_heading*distance
	var query:=PhysicsRayQueryParameters3D.create(origin,end,1,[player.get_rid()])
	query.hit_from_inside=true
	var hit:=get_world_3d().direct_space_state.intersect_ray(query)
	var point:Vector3=hit.get("position",end)
	if not hit.is_empty():
		for a in actors:
			if not a.is_player and not a.terminal and a.down<=0 and hit.collider==a.body:
				power_candidate_filter=a.id
				# Confirm a posed segment along the actual ray, not a target-centre shortcut.
				for n in range(5):
					var sample:=point.lerp(end,float(n)/4.0*.25)
					if resolve_contact(sample):
						break
				power_candidate_filter=""
				break
	var streak:=MeshInstance3D.new()
	var cylinder:=CylinderMesh.new()
	cylinder.top_radius=.045
	cylinder.bottom_radius=.045
	cylinder.height=maxf(.02,origin.distance_to(point))
	streak.mesh=cylinder
	var color:=StandardMaterial3D.new()
	color.albedo_color=Color("#80eaff")
	color.emission_enabled=true
	color.emission=Color("#80eaff")
	streak.material_override=color
	arena.add_child(streak)
	streak.global_position=(origin+point)*.5
	var direction:=(point-origin).normalized()
	if direction.length()>.01:
		streak.global_basis=Basis(Quaternion(Vector3.UP,direction))
	var tween:=streak.create_tween()
	tween.tween_interval(.12)
	tween.tween_callback(streak.queue_free)
	play_kinetic("area_pulse")
	print("RY07_PULSE_CAST tick=",tick," serial=",attack_count," distance=",origin.distance_to(point)," hits=",power_targets.size())

func finish_power(interrupted:bool) -> void:
	if interrupted or power_active in ["throw","slam"]:
		release_grip("interrupted" if interrupted else "throw_end")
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
	var activation:=str(combat_epoch)+":"+str(attack_count)
	var key:=activation+":"+str(target.id)
	if launch_events.has(key) or target.dolls.is_empty():
		return
	if sim8.is_empty():
		legacy_power_launch(target,dir,kind)
		return
	launch_events[key]=true
	var row:Dictionary=gp5.powers[kind]
	var lift:=float(row.lift)/1000.0
	var extra:=launch8_budget(target,dir*sqrt(1-lift*lift)+Vector3.UP*lift,float(row.launch)/1000.0,key,activation,float(stats.strength),true)
	if extra>0:
		play_kinetic("launch_rise")
	print("RY07_POWER_LAUNCH target=",target.id," extra_Ns=",extra," terminal=",target.terminal," tick=",tick)

func legacy_power_launch(target:Dictionary,dir:Vector3,kind:String) -> void:
	var key:=str(combat_epoch)+":"+str(attack_count)+":"+str(target.id)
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

func apply_high_launch(target:Dictionary,dir:Vector3) -> void:
	if sim8.is_empty():
		super.apply_high_launch(target,dir)
		return
	var activation:=str(combat_epoch)+":"+str(attack_count)
	var key:=activation+":"+str(target.id)
	if launch_events.has(key) or target.dolls.is_empty() or target.terminal:
		return
	launch_events[key]=true
	var lift:=float(gp4.high.launch_lift_permille)/1000.0
	var extra:=launch8_budget(target,dir*sqrt(1-lift*lift)+Vector3.UP*lift,float(gp4.high.launch_intensity_permille)/1000.0,key,activation,float(stats.strength),true)
	print("RY06_LAUNCH target=",target.id," action=",attack_count," base_Ns=",Vector2(4.5,2.0).length()*float(target.dolls.size())," extra_Ns=",extra," bodies=",target.dolls.size()," tick=",tick)
	if extra>0:
		play_new("launch_accent")

func apply_npc_launch(source:Dictionary,target:Dictionary,dir:Vector3) -> void:
	if sim8.is_empty():
		super.apply_npc_launch(source,target,dir)
		return
	var activation:=str(combat_epoch)+":"+str(source.id)+":"+str(source.npc_serial)
	var key:=activation+":"+str(target.id)
	if launch_events.has(key) or target.dolls.is_empty() or target.terminal:
		return
	launch_events[key]=true
	var lift:=float(gp4.high.launch_lift_permille)/1000.0
	var extra:=launch8_budget(target,dir*sqrt(1-lift*lift)+Vector3.UP*lift,float(gp4.high.launch_intensity_permille)/1000.0,key,activation,100.0,true)
	print("RY06_LAUNCH target=",target.id," source=",source.id," extra_Ns=",extra," tick=",tick)
	if extra>0:
		play_new("launch_accent")

func acquire_grip(tip:Vector3) -> bool:
	if not grip_target.is_empty():
		return false
	var p:Dictionary=actors[0]
	for a in actors:
		if a.is_player or a.terminal or a.down>0 or a.blend>0 or not str(a.get("npc_clip","")).is_empty() or tick<int(a.get("protected_tick",0)):
			continue
		var delta:=planar(Vector3(a.body.position)-player.position)
		if delta.length()>float(gp5.powers.grapple.reach)/1000.0 or delta.normalized().dot(commit_heading)<.35:
			continue
		if (tick<int(a.get("guard_until",0)) and tick>=int(a.get("guard_open_until",0)) and float(a.get("guard_meter",100))>=25) or not clear_strike(p,a,tip):
			continue
		var profile:Dictionary=combat_rules.profiles.get(a.id,combat_rules.profiles.neutral)
		if "light" in profile.immune:
			continue
		var hit:=posed_region(a,tip,.22)
		if hit.is_empty():
			continue
		var point:Vector3=hit.point
		# A grip is a constraint acquisition, not an impact. Avoid the base
		# fall impulse/torque being queued before the grip velocity reset.
		passive_doll_start=true
		start_doll(a,Vector3.ZERO)
		passive_doll_start=false
		if a.dolls.is_empty():
			return false
		var nearest:=INF
		for doll in a.dolls:
			var body:RigidBody3D=doll
			body.linear_velocity=Vector3.ZERO
			body.angular_velocity=Vector3.ZERO
			# A held body and its holder are one constrained pair, not
			# independent collision opponents. Restore the pair on release.
			body.add_collision_exception_with(player)
			player.add_collision_exception_with(body)
			var gap:=body.global_position.distance_squared_to(point)
			if gap<nearest:
				nearest=gap
				grip_body=body
		grip_anchor=AnimatableBody3D.new()
		grip_anchor.collision_layer=0
		grip_anchor.collision_mask=0
		grip_anchor.sync_to_physics=false
		grip_anchor.position=arena.to_local(point)
		arena.add_child(grip_anchor)
		grip_joint=PinJoint3D.new()
		grip_joint.position=arena.to_local(point)
		arena.add_child(grip_joint)
		grip_joint.node_a=grip_joint.get_path_to(grip_anchor)
		grip_joint.node_b=grip_joint.get_path_to(grip_body)
		# Jolt ignores pin impulse clamps. Bound anchor travel, hold duration and separation instead.
		grip_target=a
		grip_local=grip_body.to_local(point)
		grip_heading=commit_heading
		grip_side=active_side
		grip_start=tick
		grip_until=tick+ceili(float(gp5.grapple.hold_ms)*.06)
		grip_id=str(combat_epoch)+":"+str(attack_count)+":"+str(a.id)
		grip_escape_checked=false
		swing8_dir=0.0
		swing8_travel=0.0
		swing8_radial=Vector3.ZERO
		swing8_tangent=Vector3.ZERO
		swing8_sample_tick=-999
		swing8_sample_valid_tick=-999
		a.down=2.0
		a.aggressive=true
		a.expiry=float(archetypes[a.id].retaliation_ms)/1000
		release_npc_slot(a)
		power_targets[a.id]=true
		notify("GRAB • A/D swing / G throw / K slam / Q release")
		print("RY07_GRIP_ACQUIRED id=",grip_id," target=",a.id," hp=",a.hp," tick=",tick," joint=",grip_joint.get_instance_id()," body=",grip_body.get_instance_id()," distance=",delta.length())
		if trace_mode:
			print("RY08_GRIP_INITIAL id=",grip_id," tick=",tick," anchor=",grip_anchor.global_position," body_point=",grip_body.to_global(grip_local)," body_pos=",grip_body.global_position," local=",grip_local," pair_exceptions=",a.dolls.size())
		return true
	return false

func grip_valid() -> bool:
	return not grip_target.is_empty() and is_instance_valid(grip_joint) and is_instance_valid(grip_body) and is_instance_valid(grip_anchor) and not grip_joint.is_queued_for_deletion() and not grip_joint.node_a.is_empty() and not grip_joint.node_b.is_empty()

func release_grip(reason:String) -> void:
	if grip_target.is_empty():
		return
	var target_id:String=grip_target.id
	if is_instance_valid(grip_joint):
		grip_joint.node_a=NodePath("")
		grip_joint.node_b=NodePath("")
		grip_joint.queue_free()
	if is_instance_valid(grip_anchor):
		grip_anchor.queue_free()
	# Restore all holder contacts before any release impulse; never disable
	# world, vehicle or third-party contacts during a hold.
	for doll in grip_target.dolls:
		if is_instance_valid(doll) and is_instance_valid(player):
			doll.remove_collision_exception_with(player)
			player.remove_collision_exception_with(doll)
	if not grip_target.terminal:
		grip_target.down=minf(float(grip_target.down),1.1)
	print("RY07_GRIP_RELEASE id=",grip_id," target=",target_id," reason=",reason," tick=",tick)
	grip_target={}
	grip_joint=null
	grip_anchor=null
	grip_body=null
	grip_id=""
	swing8_dir=0.0
	swing8_travel=0.0
	swing8_sample_valid_tick=-999

func swing8_release_ready() -> bool:
	return swing8_travel>=float(gp6.swing.min_release_travel_mrad)/1000.0 and tick-swing8_sample_valid_tick<=ceili(float(gp6.swing.release_sample_max_age_ms)*.06) and swing8_tangent.length()>.9

func update_swing8(dt:float) -> bool:
	if gp6.is_empty():
		return false
	var rule:Dictionary=gp6.swing
	var input_dir:=float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D))
	var radial:=planar(grip_body.to_global(grip_local)-player.global_position)
	var radius:=radial.length()
	if swing8_dir==0 and power_active.is_empty() and absf(input_dir)>.5 and tick-grip_start>=ceili(float(rule.start_ms)*.06) and player_stamina>=float(rule.cost) and radius>=float(rule.min_radius_mm)/1000.0 and radius<=float(rule.max_radius_mm)/1000.0:
		swing8_dir=input_dir
		swing8_radial=radial.normalized()
		swing8_sample_tick=tick
		grip_until=grip_start+ceili(float(rule.hold_max_ms)*.06)
		player_stamina-=float(rule.cost)
		print("RY08_SWING_BEGIN id=",grip_id," direction=",swing8_dir," tick=",tick)
	if swing8_dir==0:
		return false
	# Observe actual constrained body travel, not commanded anchor travel.
	if tick-swing8_sample_tick>=2:
		var elapsed:=float(tick-swing8_sample_tick)/60.0
		if radius>=float(rule.min_radius_mm)/1000.0 and radius<=float(rule.max_radius_mm)/1000.0:
			var current:=radial.normalized()
			var angle:=atan2(swing8_radial.cross(current).y,swing8_radial.dot(current))*swing8_dir
			var tangent:=Vector3.UP.cross(current)*swing8_dir
			if angle>0 and angle/elapsed<=float(rule.max_rate_mrad_s)/1000.0 and swing8_travel+angle<=float(rule.max_travel_mrad)/1000.0 and (swing8_tangent.is_zero_approx() or swing8_tangent.dot(tangent)>=cos(deg_to_rad(float(rule.max_release_tangent_change_deg)))):
				swing8_travel+=angle
				swing8_tangent=tangent
				swing8_sample_valid_tick=tick
				print("RY08_SWING_SAMPLE id=",grip_id," tick=",tick," travel_rad=",swing8_travel," radius_m=",radius," rate=",angle/elapsed)
			swing8_radial=current
		else:
			swing8_sample_valid_tick=-999
		swing8_sample_tick=tick
	if power_active=="slam":
		return false
	if (input_dir==swing8_dir or power_active=="throw") and swing8_travel<float(rule.max_travel_mrad)/1000.0:
		var offset:=grip_anchor.global_position-player.global_position
		var next:=player.global_position+offset.rotated(Vector3.UP,swing8_dir*3.0*dt)
		var ray:=PhysicsRayQueryParameters3D.create(grip_anchor.global_position,next,1,[player.get_rid()])
		if get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
			grip_anchor.global_position=next
	return true

func update_grip(dt:float) -> void:
	if grip_target.is_empty():
		return
	if not grip_valid() or actors.is_empty() or seated or shop_open or quitting or actors[0].down>0 or actors[0].stagger>0 or grip_target.terminal or tick>=grip_until:
		release_grip("expired_or_interrupted")
		return
	var separation:=grip_body.to_global(grip_local).distance_to(grip_anchor.global_position)
	if trace_mode and tick-grip_start<=3:
		print("RY08_GRIP_FIRST_STEP id=",grip_id," tick=",tick," age=",tick-grip_start," separation_m=",separation," velocity=",grip_body.linear_velocity," anchor=",grip_anchor.global_position," body_point=",grip_body.to_global(grip_local))
	if separation>.60 or planar(grip_anchor.global_position-player.global_position).length()>1.2:
		if trace_mode:
			print("RY08_GRIP_BREAK id=",grip_id," tick=",tick," separation_m=",separation," anchor=",grip_anchor.global_position," body_point=",grip_body.to_global(grip_local)," anchor_range_m=",planar(grip_anchor.global_position-player.global_position).length())
		release_grip("constraint_break")
		return
	if tick-grip_start>=ceili(float(gp5.grapple.escape_after_ms)*.06) and not grip_escape_checked:
		grip_escape_checked=true
		# Heavy archetypes deliberately escape once able; ordinary targets remain throwable.
		if sim5.encounter_mapping.get(grip_target.id,"brawler")=="heavy" and float(grip_target.npc_stamina)>=float(gp5.grapple.escape_cost):
			grip_target.npc_stamina-=float(gp5.grapple.escape_cost)
			release_grip("npc_escape")
			return
	var swinging:=update_swing8(dt)
	if power_active in ["throw","slam"] and not swinging:
		var desired:=authored_contact_tip(actors[0],active_clip)
		var next:=grip_anchor.global_position.move_toward(desired,dt*2.0)
		if clear_strike(actors[0],grip_target,next):
			grip_anchor.global_position=next
	if trace_mode and tick%6==0:
		print("RY07_GRIP_PROOF id=",grip_id," tick=",tick," separation_m=",separation," joint_valid=true")

func commit_throw(tip:Vector3) -> void:
	if not grip_valid():
		return
	var a:Dictionary=grip_target
	var id:=grip_id
	var target:String=a.id
	var action:=power_active
	var rule:Dictionary=gp5.powers[action]
	var direction:=grip_heading
	if action=="throw" and swing8_dir!=0:
		if not swing8_release_ready():
			release_grip("unconfirmed_swing_release")
			return
		direction=swing8_tangent
		print("RY08_SWING_RELEASE id=",id," tangent=",direction," travel_rad=",swing8_travel," sample_age_ticks=",tick-swing8_sample_valid_tick)
	var profile:Dictionary=combat_rules.profiles.get(a.id,combat_rules.profiles.neutral)
	var affinity:=int(profile.affinity.get("heavy",1000))
	var crit:bool=critical_roll(a.id)<int(rule.critical_bp) and not ("heavy" in profile.immune)
	var raw:=float(rule.hp)*float(stats.strength)/100*limb_power(actors[0],"arm_"+active_side)*float(affinity)/1000*(1.5 if crit else 1.0)
	var actual:=0 if "heavy" in profile.immune else mini(int(a.hp),clampi(roundi(raw),int(combat_rules.damage.min_positive),int(combat_rules.damage.max_per_hit)))
	release_grip(action)
	power_targets[target]=true
	if actual<=0:
		return
	a.hp=maxi(0,int(a.hp)-actual)
	a.down=1.6
	if a.hp==0:
		a.terminal=true
		a.aggressive=false
		award_drop(a)
	var points:Dictionary=a.get("injury_points",{})
	points.torso=mini(100,int(points.get("torso",0))+int(rule.injury))
	a.injury_points=points
	# Existing ragdoll has no initial launch budget: acquisition zeroed it.
	# Apply one capped impulse, exactly once after the constraint is released.
	var lift:=float(rule.lift)/1000.0
	var vector:=direction*sqrt(1-lift*lift)+Vector3.UP*lift
	var budget:=launch8_grip(a,vector,float(rule.launch)/1000.0,id)
	play_kinetic("throw_release")
	play_kinetic("launch_rise")
	combat_audio("critical" if crit else "hit",false,false,false,crit,affinity,actual)
	damage_fx(tip,actual,"critical" if crit else "hit")
	contact_fx8(tip,direction,"power",str(combat_epoch)+":"+str(attack_count),target)
	last_hit_target=target
	last_hit_positive=true
	hit_count+=1
	hit_serial+=1
	notify(action.to_upper()+" • -%d HP" % actual)
	if action=="throw":
		print("RY07_THROW id=",id," target=",target," damage=",actual," hp=",a.hp," impulse_Ns=",budget," tick=",tick)
	else:
		print("RY08_SLAM id=",id," target=",target," damage=",actual," impulse_Ns=",budget," tick=",tick," player_pos=",player.global_position," contact_tip=",tip," direction=",vector)
	print("RY07_POWER_CONTACT action=",action," serial=",attack_count," target=",target," count=1 damage=",actual," tick=",tick," epoch=",combat_epoch)

func launch8_grip(a:Dictionary,direction:Vector3,intensity:float,id:String) -> float:
	return launch8_budget(a,direction,intensity,id,str(combat_epoch)+":"+str(attack_count),float(stats.strength),false)

# A single activation ledger for every high kick, power and grip release.
# Preserve prior heavy transfer, debit it once; never allocate a fresh cap
# per target. NPCs use the neutral reference strength, not player equipment.
func launch8_budget(a:Dictionary,direction:Vector3,intensity:float,id:String,activation:String,strength_percent:float,base_transferred:bool) -> float:
	var mass:=0.0
	var momentum:=Vector3.ZERO
	var segment_work:=0.0
	for b in a.dolls:
		if is_instance_valid(b):
			mass+=float(b.mass)
			momentum+=b.linear_velocity*float(b.mass)
			segment_work+=.5*float(b.mass)*b.linear_velocity.length_squared()
	var policy:Dictionary=sim8.launch
	if mass<float(policy.mass_min_kg) or mass>float(policy.mass_max_kg) or direction.length()<.01:
		return 0.0
	if not launch8_activations.has(activation) and launch8_activations.size()>=4096:
		return 0.0
	var debit:Dictionary=launch8_activations.get(activation,{"impulse":0.0,"work":0.0})
	var velocity:=momentum/mass
	var speed:=velocity.length()
	var strength:=clampf(strength_percent*10.0,float(policy.strength_min_permille),float(policy.strength_max_permille))/1000.0
	var legacy_mass:=9.0
	var legacy_heavy:=Vector2(4.5,2.0).length()*6.0
	var nominal:=legacy_heavy*sqrt(float(policy.nominal_mass_kg)/legacy_mass)*intensity
	var authorized:=48.0 if base_transferred else float(policy.absolute_impulse_cap_ns)
	var cap:=minf(authorized,minf(float(policy.absolute_impulse_cap_ns),nominal*strength*sqrt(mass/float(policy.nominal_mass_kg))))
	var used:=momentum.length()
	# The inherited start_doll applies impulses immediately before this call.
	# Some solver backends have not exposed that velocity yet; count the
	# known physical transfer as a conservative lower bound, not twice.
	if base_transferred:
		used=maxf(used,Vector2(4.5,2.0).length()*float(a.dolls.size()))
		speed=maxf(speed,used/mass)
	var used_work:=maxf(segment_work,.5*mass*speed*speed)
	var work_left:=maxf(0.0,minf(float(policy.absolute_work_cap_j),float(policy.activation_work_cap_j)-float(debit.work))-used_work)
	var impulse_left:=maxf(0.0,minf(cap,float(policy.activation_impulse_cap_ns)-float(debit.impulse))-used)
	var budget:=maxf(0.0,minf(impulse_left,minf(mass*maxf(0.0,float(policy.speed_cap_mps)-speed),mass*(sqrt(speed*speed+2.0*work_left/mass)-speed))))
	for b in a.dolls:
		if is_instance_valid(b):
			b.set_meta("ry07_launch_id",id)
			if trace_mode and power_active=="slam" and not base_transferred:
				print("RY08_SLAM_BODY id=",id," epoch=",combat_epoch," body=",b.get_instance_id()," mass_kg=",b.mass," pos=",b.global_position," velocity=",b.linear_velocity," impulse_Ns=",budget*float(b.mass)/mass," tick=",tick)
			if budget>0:
				b.apply_central_impulse(direction.normalized()*budget*float(b.mass)/mass)
	var added_work:=speed*budget+budget*budget/(2.0*mass)
	if trace_mode and power_active=="slam" and not base_transferred:
		print("RY08_SLAM_ENVELOPE id=",id," epoch=",combat_epoch," activation=",activation," mass_kg=",mass," com_velocity=",velocity," prior_Ns=",used," prior_work_J=",used_work," impulse_Ns=",budget," work_J=",added_work," direction=",direction.normalized()," tick=",tick)
	debit.impulse=float(debit.impulse)+used+budget
	debit.work=float(debit.work)+used_work+added_work
	launch8_activations[activation]=debit
	a.ry08_landing_required=true
	a.ry08_ground_ticks=0
	print("RY08_LAUNCH_BUDGET id=",id," mass_kg=",mass," impulse_Ns=",budget," existing_Ns=",used," cap_Ns=",cap," work_left_J=",work_left)
	print("RY08_LAUNCH_ACTIVATION id=",activation," target=",a.id," transferred_Ns=",debit.impulse," work_J=",debit.work," tick=",tick)
	return budget

func landed8(a:Dictionary) -> bool:
	if not bool(a.get("ry08_landing_required",false)):
		return true
	var support:=false
	var settled:=true
	for b in a.dolls:
		if not is_instance_valid(b):
			continue
		if b.linear_velocity.length()>1.0:
			settled=false
		for other in b.get_colliding_bodies():
			if is_instance_valid(other) and other.has_meta("ground"):
				support=true
	a.ry08_ground_ticks=int(a.get("ry08_ground_ticks",0))+1 if support and settled else 0
	if int(a.ry08_ground_ticks)>=ceili(float(sim8.launch.landing_stable_ms)*.06):
		a.ry08_landing_required=false
		print("RY08_TARGET_LAND target=",a.id," tick=",tick," stable=true")
		return true
	return false

# Explicit optional test instrument: place a visible frozen ram next to a
# parked sedan, then release it with a second key press. It acts on its own
# rigid body only. Damage and wheel loss remain entirely contact-driven.
func operate_rear_test_sled() -> void:
	if not seated or rear_sled_spent or wreck.failed or planar(car.linear_velocity).length()>.45:
		return
	if is_instance_valid(rear_test_sled):
		rear_sled_spent=true
		rear_test_sled.freeze=false
		rear_test_sled.sleeping=false
		rear_test_sled.apply_central_impulse(rear_sled_direction*700.0)
		print("RY07_REAR_SLED_RELEASE tick=",tick," mass=",rear_test_sled.mass," impulse_Ns=700")
		return
	# Select the opposite axle on the side that has already lost a wheel.
	# No region/HP/stage writes: this merely positions a physical test rig.
	var side:float=-1.0 if wreck.missing_wheels.has("wheel_front_R") else 1.0
	if wreck.missing_wheels.size()!=1 or not (wreck.missing_wheels.has("wheel_front_R") or wreck.missing_wheels.has("wheel_front_L")):
		return
	var right:=planar(car.global_basis.x).normalized()
	var forward:=planar(car.global_basis.z).normalized()
	var target:=car.global_position-forward*1.38+right*side*.92
	var start:=target+right*side*1.85
	var query:=PhysicsRayQueryParameters3D.create(target,start,3,[car.get_rid(),player.get_rid()])
	if not get_world_3d().direct_space_state.intersect_ray(query).is_empty():
		notify("Rear sled needs clear side space")
		return
	var check_shape:=BoxShape3D.new()
	check_shape.size=Vector3(.72,.80,.72)
	var shape_query:=PhysicsShapeQueryParameters3D.new()
	shape_query.shape=check_shape
	shape_query.transform=Transform3D(Basis.IDENTITY,start)
	shape_query.collision_mask=3
	shape_query.exclude=[car.get_rid(),player.get_rid()]
	if not get_world_3d().direct_space_state.intersect_shape(shape_query,8).is_empty():
		return
	rear_test_sled=rigid_box(start,Vector3(.62,.70,.62),Color("#e9a64b"),100.0)
	rear_test_sled.name="RearAxleTestSled"
	rear_test_sled.freeze=true
	rear_test_sled.continuous_cd=true
	rear_test_sled.axis_lock_linear_y=true
	rear_test_sled.axis_lock_angular_x=true
	rear_test_sled.axis_lock_angular_y=true
	rear_test_sled.axis_lock_angular_z=true
	rear_sled_direction=-right*side
	print("RY07_REAR_SLED_READY tick=",tick," side=",side," target=",target," start=",start)
	notify("Rear axle test sled ready • 8 releases")

func wreck_contact_entered(body:Node) -> void:
	if is_instance_valid(kinetic_field) and is_instance_valid(body):
		var group:Dictionary=kinetic_field.call("car_group_enter",body)
		if not group.is_empty():
			if bool(group.edge):
				super.wreck_contact_entered(group.token)
			return
	super.wreck_contact_entered(body)

func wreck_contact_exited(body:Node) -> void:
	if is_instance_valid(kinetic_field) and is_instance_valid(body):
		var group:Dictionary=kinetic_field.call("car_group_exit",body)
		if not group.is_empty():
			if bool(group.edge):
				super.wreck_contact_exited(group.token)
			return
	super.wreck_contact_exited(body)

func process_impacts() -> void:
	# Do not award damage or apply a second force. Underbody sound requires
	# an actual upward-normal chassis contact, moving sedan, and missing wheel.
	if not wreck.missing_wheels.is_empty() and planar(car.linear_velocity).length()>.55:
		for e in impact_queue:
			if not is_instance_id_valid(int(e.body)):
				continue
			var body:=instance_from_id(int(e.body)) as Node3D
			if not is_instance_valid(body) or not body.has_meta("ground"):
				continue
			var normal:=Vector3(e.normal).normalized()
			var point:=Vector3(e.point)
			if absf(normal.y)<.65 or absf(Vector3(e.impulse).dot(normal))<1.0 or point.distance_to(car.global_position)>3.0 or car.to_local(point).y>-.35:
				continue
			last_underbody_tick=tick
			if tick-underbody_logged_tick>=30:
				underbody_logged_tick=tick
				print("RY07_UNDERBODY_CONTACT tick=",tick," missing=",wreck.missing_wheels.size()," impulse_Ns=",absf(Vector3(e.impulse).dot(normal))," speed=",planar(car.linear_velocity).length()," local_y=",car.to_local(point).y)
			break
	# Mounted convex cells are one fixed authored module, not six impacts.
	# Select the strongest real contact sample; never sum replicated cell
	# manifolds. Only the inherited Yard06 resolver can spend vehicle HP.
	if is_instance_valid(kinetic_field) and not impact_queue.is_empty():
		var merged:Dictionary={}
		var counts:Dictionary={}
		var retained:Array=[]
		for e in impact_queue:
			if not is_instance_id_valid(int(e.body)):
				continue
			var body:=instance_from_id(int(e.body)) as Node
			if not is_instance_valid(body):
				continue
			var token:Node=kinetic_field.call("canonical_car_contact",body)
			if not is_instance_valid(token):
				retained.append(e)
				continue
			var id:=token.get_instance_id()
			var strength:=planar(Vector3(e.impulse)).length_squared()
			counts[id]=int(counts.get(id,0))+1
			if not merged.has(id) or strength>planar(Vector3(merged[id].impulse)).length_squared():
				var sample:Dictionary=e.duplicate()
				sample.body=id
				sample.actual_body=body.get_instance_id()
				merged[id]=sample
		for id in merged:
			var sample:Dictionary=merged[id]
			retained.append(sample)
			if trace_mode and int(counts[id])>1:
				print("RY07_CAR_MODULE_GROUP tick=",tick," token=",id," samples=",counts[id]," actual_body=",sample.actual_body," impulse_Ns=",Vector3(sample.impulse).length())
		impact_queue.assign(retained)
	super.process_impacts()

func update_yard_audio(dt:float) -> void:
	super.update_yard_audio(dt)
	var scrape:bool=not wreck.missing_wheels.is_empty() and planar(car.linear_velocity).length()>.55 and tick-last_underbody_tick<=6
	kinetic_loop("wheel_scrape",scrape)
	if scrape:
		state_loop("drag_loop",false,-25.0)

func region_deform(point:Vector3,dv:float,hard:bool) -> void:
	super.region_deform(point,dv,hard)
	# Decorative hubs and exposed rails only follow authoritative detach/stage.
	for row in support_visual7.get("assets",[]):
		var key:String=str(row.get("component_id",row.get("region_id","")))
		if support_nodes7.has(key):
			continue
		var visible_now:bool=false
		if row.has("component_id"):
			visible_now=detached_components.has(key)
		else:
			visible_now=int(last_stage.get(key,0))>=int(row.minimum_stage) and detached_components.has("front_hood" if key=="front" else "rear_trunk_lid")
		if not visible_now:
			continue
		var scene:=load("res://assets/ry07/"+str(row.path).get_file()) as PackedScene
		if scene==null:
			push_error("RY07 missing exposed vehicle visual "+key)
			continue
		var visual:=scene.instantiate() as Node3D
		active_car_visual.add_child(visual)
		support_nodes7[key]=visual
		for node_id in row.get("replace_ART008_nodes",[]):
			var old:Dictionary=module_records.get(str(node_id),{})
			if is_instance_valid(old.get("node")):
				old.node.hide()
		print("RY07_WRECK_VISUAL key=",key," tick=",tick," detached=",detached_components.has(key))
	update_wreck8(point)
	update_chassis8()

# Staged severe accordion and glass visuals follow the existing authoritative
# damage stages; no new damage, collision shape, or detachment authority.
func update_wreck8(point:Vector3) -> void:
	if vehicle8.is_empty():
		return
	var glass_stage:=int(component_state.get("windshield",0))
	if glass_stage==1 and glass8_pattern.is_empty():
		glass8_pattern="windshield_driver_star" if car.to_local(point).x>=0.0 else "windshield_passenger_spider"
	for row in vehicle8.assets:
		var key:=str(row.get("region_id",row.get("component_id","")))
		var stage:=int(row.get("minimum_stage",row.get("stage",-1)))
		if stage<0:
			continue # Engine detach needs a separate approved physical binding.
		if key=="windshield":
			if detached_components.has(key) or glass_stage!=stage or (stage==1 and row.name!=glass8_pattern):
				continue
		elif int(last_stage.get(key,0))!=stage or not detached_components.has("front_hood" if key=="front" else "rear_trunk_lid"):
			continue
		if int(wreck8_stages.get(key,-1))==stage:
			# The inherited stage updater may install a new underlying module.
			hide_wreck8_sources(row,key)
			continue
		var path:="res://assets/ry08/vehicles/damage/ART-013/"+str(row.path).get_file()
		var scene:=load(path) as PackedScene
		if scene==null:
			push_error("RY08 missing wreck visual "+path)
			continue
		var node:=scene.instantiate() as Node3D
		active_car_visual.add_child(node)
		if is_instance_valid(wreck8_nodes.get(key)):
			wreck8_nodes[key].hide()
			wreck8_nodes[key].queue_free()
		wreck8_nodes[key]=node
		wreck8_stages[key]=stage
		hide_wreck8_sources(row,key)
		print("RY08_WRECK_VISUAL key=",key," stage=",stage," asset=",row.name," tick=",tick)

func hide_wreck8_sources(row:Dictionary,key:String) -> void:
	for name_id in row.get("replace_ART008_nodes",[]):
		var previous:Dictionary=module_records.get(str(name_id),{})
		if is_instance_valid(previous.get("node")):
			previous.node.hide()
	if is_instance_valid(support_nodes7.get(key)):
		support_nodes7[key].hide()

func install_chassis8() -> void:
	if not is_instance_valid(vehicle_body_shape) or art8.is_empty():
		return
	var layout:Dictionary={}
	var floor_distance:=0.0
	# Exact approved W0 tire proxy and live pivots. Fail closed before edits.
	for id in wreck.WHEEL_IDS:
		var pivot:=source_node(id+"_pivot") as Node3D
		if not is_instance_valid(pivot) or not art8.wheels.has(id):
			return
		var tire:Dictionary={}
		for row in art8.wheels[id].stages["0"].nodes:
			if str(row.node).ends_with("_tire"):
				tire=row.detached_proxy
				break
		if tire.is_empty():
			return
		var dims:=v_from(tire.size_m)
		var radius:=maxf(dims.y,dims.z)*.5
		var local:=car.to_local(pivot.to_global(v_from(tire.center_m)))
		if radius<.2 or radius>.5 or dims.x<.1 or dims.x>.5:
			return
		layout[id]={"position":local,"radius":radius,"width":dims.x}
		floor_distance=maxf(floor_distance,radius-local.y)
	if layout.size()!=4 or floor_distance<.45 or floor_distance>.85:
		print("RY08_CHASSIS_BLOCKED invalid_tire_layout")
		return
	for id in layout:
		var row:Dictionary=layout[id]
		var wheel:=CollisionShape3D.new()
		var cylinder:=CylinderShape3D.new()
		cylinder.radius=float(row.radius)
		cylinder.height=float(row.width)
		wheel.shape=cylinder
		wheel.name="AttachedProxy_"+str(id)
		car.add_child(wheel)
		wheel.position=row.position
		wheel.rotation.z=PI*.5
		wheel8_shapes[id]=wheel
	chassis8_ready=true
	# Attached tires support the intact sedan; leave an actual underbody void.
	chassis8_clearance=.15
	car.position.y=floor_distance+.015
	update_chassis8()
	print("RY08_CHASSIS_READY wheel_proxies=4 clearance_m=",chassis8_clearance," rest_center_y=",car.position.y," tick=",tick)

func update_chassis8() -> void:
	if not chassis8_ready or not is_instance_valid(vehicle_body_shape):
		return
	var shape:=vehicle_body_shape.shape as BoxShape3D
	var front_loss:=minf(.85,maxf(0,float(wreck.crush.front)-.82)*.34)
	var rear_loss:=minf(.80,maxf(0,float(wreck.crush.rear)-.82)*.32)
	var left_loss:=minf(.30,maxf(0,float(wreck.crush.side_L)-.82)*.12)
	var right_loss:=minf(.30,maxf(0,float(wreck.crush.side_R)-.82)*.12)
	var floor_distance:=0.0
	for wheel in wheel8_shapes.values():
		if is_instance_valid(wheel):
			floor_distance=maxf(floor_distance,float(wheel.shape.radius)-wheel.position.y)
	var bottom:=-floor_distance+chassis8_clearance
	var top:=.55
	shape.set_deferred("size",Vector3(1.9-left_loss-right_loss,top-bottom,4.4-front_loss-rear_loss))
	vehicle_body_shape.set_deferred("position",Vector3((right_loss-left_loss)*.5,(top+bottom)*.5,(rear_loss-front_loss)*.5))
	for id in wheel8_shapes:
		var wheel:CollisionShape3D=wheel8_shapes[id]
		if is_instance_valid(wheel) and wreck.missing_wheels.has(id) and not wheel.disabled:
			wheel.set_deferred("disabled",true)
			print("RY08_WHEEL_PROXY_RELEASE id=",id," tick=",tick)
	if not wreck.missing_wheels.is_empty():
		# Gravity and remaining physical contacts determine tilt and scrape.
		car.axis_lock_angular_x=false
		car.axis_lock_angular_z=false

func supported_wheels() -> int:
	var count:=0
	for id in wreck.WHEEL_IDS:
		if wreck.missing_wheels.has(id):
			continue
		var pivot:=source_node(id+"_pivot") as Node3D
		if not is_instance_valid(pivot):
			continue
		var p:=pivot.global_position
		var reach:=.48
		if chassis8_ready and wheel8_shapes.has(id):
			var wheel:CollisionShape3D=wheel8_shapes[id]
			if wheel.disabled:
				continue
			p=wheel.global_position
			reach=float(wheel.shape.radius)+.045
		var q:=PhysicsRayQueryParameters3D.create(p,p+Vector3.DOWN*reach,1,[car.get_rid(),player.get_rid()])
		var hit:=get_world_3d().direct_space_state.intersect_ray(q)
		if not hit.is_empty() and Vector3(hit.normal).y>.45:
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
	# Sheet samples were emitted by the preceding physics integration. Keep
	# the previous car sample aligned with each sheet's previous velocity;
	# step_core overwrites car_pre_velocity with the current solver result.
	var sheet_car_pre:=car_pre_velocity
	super._physics_process(dt)
	if not presentation_ready or quitting or actors.is_empty():
		return
	update_grip(dt)
	process_sheets8(sheet_car_pre)
	if is_instance_valid(kinetic_field):
		kinetic_field.call("step",tick)
	if parry_count>old_parry and impact8_bank.is_empty():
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
		bottom_line.text="Shift boost %d%% • W/S drive • A/D steer • X view • N wall • P floor / Z drop • 6 handling • 7 debris • Brake+E exit" % roundi(boost_ms/16)
	elif not seated and message_time<=0:
		bottom_line.text="Shift+L high • Q+direction evade • Shift+K charge • U spin • O burst • G grab/throw • M group • N wall • P floor / Z drop • 6 handling • 7 debris • 1–3 loadout / 5 use • 4 marks • B parry"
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
		var planted:=committed or pending or cooldown>0 or tick<dodge_until or charge_tick>=0 or not grip_target.is_empty()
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
		if power_active in AIR8_ACTIONS and not player.is_on_floor():
			horizontal=air8_motion
		var root_delta:=authored_delta(active_clip,attack_elapsed,dt,float(stats.attack_rate)/100,commit_heading) if committed else Vector3.ZERO
		if not evade8_kind.is_empty() and tick<dodge_until and not committed:
			var phase8:=float(tick-evasion_start)/60.0
			root_delta+=evade8_root(phase8)-evade8_root(maxf(0.0,phase8-dt))
		p.knock = Vector3(p.knock).move_toward(Vector3.ZERO,dt*7)
		player.velocity.x = horizontal.x+Vector3(p.knock).x+root_delta.x/dt
		player.velocity.z = horizontal.z+Vector3(p.knock).z+root_delta.z/dt
		if not player.is_on_floor():
			player.velocity.y -= 18*dt
		else:
			player.velocity.y = 0
			if Input.is_physical_key_pressed(KEY_SPACE) and not shop_open and not planted:
				player.velocity.y = 5
				if not gp6.is_empty():
					takeoff8_tick=tick
					takeoff8_height=player.global_position.y
					takeoff8_speed=horizontal.length()
					takeoff8_sprint=Input.is_physical_key_pressed(KEY_SHIFT) and takeoff8_speed>=float(gp6.air.min_sprint_mmps)/1000.0
					takeoff8_spent=false
					takeoff8_live=true
		if committed:
			p.facing=commit_heading
		elif not grip_target.is_empty():
			p.facing=grip_heading
		elif move.length()>.1 and tick>=dodge_until:
			p.facing = move.normalized()
		player.move_and_slide()
		if takeoff8_live and player.is_on_floor() and tick>takeoff8_tick:
			if power_active in AIR8_ACTIONS:
				finish_power(false)
			if takeoff8_spent:
				land8_tick=tick
				cooldown=maxf(cooldown,float(gp6.air.landing_recovery_ms)/1000.0)
				print("RY08_AIR_LAND takeoff=",takeoff8_tick," tick=",tick," floor=true")
				play_impact8("heavy_land","actual_landing")
			takeoff8_live=false
			air8_motion=Vector3.ZERO
		elif power_active in AIR8_ACTIONS:
			air8_motion=planar(player.get_real_velocity()).limit_length(takeoff8_speed)
		if not evade8_kind.is_empty() and tick<dodge_until and trace_mode:
			print("RY08_EVADE_STEP kind=",evade8_kind," tick=",tick," requested_m=",root_delta.length()," actual_m=",planar(player.position-old_position).length())
		pose(p,dt,horizontal.length())
		if committed:
			root_applied+=planar(player.position-old_position)-Vector3(p.knock)*dt
		if not pending or committed or power_pending in AIR8_ACTIONS or plant_ticks>=ceili(float(gp4.motion.plant_dwell_ms)*.06):
			attack_step(dt)
		if trace_mode and (committed or pending) and tick%3==0:
			print("RY06_PLANT tick=",tick," committed=",committed," input=",move.length()," voluntary_mps=",horizontal.length()," recoil_mps=",planar(Vector3(p.knock)).length()," actual_delta_m=",planar(player.position-old_position).length()," root_request_m=",root_delta.length()," clip=",active_clip)
	for a in actors:
		if a.down > 0:
			sync_doll(a)
			a.down = maxf(0,float(a.down)-dt)
			if not grip_target.is_empty() and a.id==grip_target.id:
				a.down=maxf(float(a.down),.10)
			if not a.terminal and not landed8(a):
				a.down=maxf(float(a.down),.05)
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
	hud.text = "STICKMAN: VANCOUVER   /   RAINLINE 08\nHP %d/%d    Credits %d    Tool: %s\nWASD move • J/K attack • B guard • E interact • F1 controls • T reset\nLoadout: %s" % [player_hp,int(stats.health),cash,items[equipped.tool].name,("Standard" if prototype_mode.is_empty() else ("Ribbon Arc" if prototype_mode=="blade_arc" else "Glow Popper"))]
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
		if not grip_target.is_empty():
			print("RY08_HELD_READY id=",grip_id," tick=",tick," remaining=",grip_until-tick," ready=",grip_valid() and can_power() and tick<int(grip_until) and tick-grip_start>=ceili(float(gp5.grapple.throw_earliest_ms)*.06) and tick>=int(power_ready.get("slam",0)) and player_stamina>=float(gp5.powers.slam.cost))
		print("RY08_PLAYER_GRIP_READY tick=",tick," ready=",can_power() and tick>=int(power_ready.get("grapple",0)) and tick>=int(power_ready.get("slam",0)) and player_stamina>=float(gp5.powers.grapple.cost)+float(gp5.powers.slam.cost)," stamina=",player_stamina," facing=",p.facing," stagger=",p.stagger," cooldown=",cooldown)
		print("FEEL_WALK tick=",tick," pos=",player.position," hp=",player_hp," brace=",actors[1].body.position," brace_hp=",actors[1].hp," wall=",wall_hp," car=",car_hp," hits=",hit_count)
	if tick % 180 == 0:
		print("TOYBOX_METRICS attacks=",attack_count," hits=",hit_count," npc_hits=",enemy_hits," cash=",cash," drops=",drops.size()," wall=",wall_hp," car=",car_hp," audio=",audio_starts," fps=",Engine.get_frames_per_second())
	if test_mode:
		run_test()


# ART-009 explicitly binds the legacy and new authored contact trajectories.

func resolve_contact(tip:Vector3) -> bool:
	if power_active in AIR8_ACTIONS and not air8_valid():
		return false
	var radius:=.30 if attack_heavy else .25
	if equipped.tool==gp3.tool.id and attack_heavy and not kicking and power_active.is_empty():
		radius+=.065
	var selected:Dictionary={}
	var target:Node3D
	var region: String=""
	var grounded:=false
	var best:=INF
	for candidate in actors:
		if candidate.is_player or candidate.terminal or (not power_candidate_filter.is_empty() and candidate.id!=power_candidate_filter) or (not power_active.is_empty() and power_targets.has(candidate.id)) or not clear_strike(actors[0],candidate,tip):
			continue
		if (power_active in ["blade_arc","pulse_cast"] or power_active in AIR8_ACTIONS) and planar(Vector3(candidate.body.position)-player.position).length()>float(gp5.powers[power_active].reach)/1000.0:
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
	if impact8_bank.is_empty():
		if crit and affinity<1000:
			schedule_layer("critical",-8,1,2)
		elif crit and affinity>1000:
			schedule_layer("effective",-10,3,2)
	damage_fx(tip,actual,outcome)
	if actual>0:
		contact_fx8(tip,dir,"guard" if guard else ("critical" if crit else ("power" if not power_active.is_empty() or high_active else "clean")),str(combat_epoch)+":"+str(attack_count),str(a.id))
	if crit and affinity!=1000:
		preset_fx(tip+Vector3.UP*.13,"effective" if affinity>1000 else "resisted")
	if protected and actual>0:
		preset_fx(tip,"stagger_resisted")
	notify("%s  %s  -%d HP" % [archetypes[a.id].label,outcome.to_upper(),actual])
	if kind=="high_kick" and actual>0 and not guard:
		if impact8_bank.is_empty():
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
	var support:=supported_wheels()
	var attached:=4-int(state.missing_wheels)
	var factors:Dictionary=preload("res://yard07_support.gd").factors(sim7.vehicle.wheel_factors,support,attached,bool(state.failed))
	# Condition already penalizes lost wheels; ratio only covers remaining unsupported wheels.
	var thrust:float=float(cmd.thrust_N)*float(factors.drive)
	var limit:float=maxf(.01,float(cmd.limit_mps)*float(factors.speed))
	var effective_power:float=float(state.power)*float(factors.drive)
	if not sim8.is_empty():
		# Replace the inherited compounded power product, never multiply it again.
		# Existing condition ledger alone owns terminal failure; steering/brake/grip stay physical.
		var revised:Dictionary=preload("res://yard08_mobility.gd").command(sim8.vehicle,state,car.mass,car_hp,support,attached,throttle,longitudinal,brake)
		thrust=float(revised.thrust_N)
		limit=maxf(.01,float(revised.limit_mps))
		effective_power=float(revised.power)
	if absf(longitudinal)>=limit and signf(thrust)==signf(longitudinal):
		thrust=0.0
	var requested_boost:=Input.is_physical_key_pressed(KEY_SHIFT) and throttle>.5 and not brake and not bool(state.failed) and boost_ms>0 and support>=int(sim7.vehicle.boost.min_wheels) and thrust>0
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
	car.apply_central_force(forward*(thrust-longitudinal*car.mass*float(cmd.resistance)*(float(factors.brake) if brake else 1.0)))
	car.apply_central_force(-right*lateral*car.mass*8.0*float(state.grip))
	var desired_yaw:=move.x*clampf(longitudinal*.13,-1.25,1.25)*float(state.steering)*float(factors.steer)
	var asym:=float(wreck.crush.side_L)-float(wreck.crush.side_R)
	car.apply_torque(Vector3.UP*((desired_yaw-car.angular_velocity.y)*car.mass*6.5+asym*planar(car.linear_velocity).length()*car.mass*.20))
	car.apply_central_force(-planar(car.linear_velocity)*car.mass*float(state.drag))
	if trace_mode and tick%6==0:
		print("FEEL_DRIVE tick=",tick," pos=",car.position," yaw=",car.rotation.y," speed=",longitudinal," lateral=",lateral," steer=",move.x," throttle=",throttle," brake=",brake," hp=",car_hp)
		print("RY02_OCCUPANT layer=",player.collision_layer," mask=",player.collision_mask," disabled=",actors[0].collision.disabled," pos=",player.position)
		print("RY07_TRACTION tick=",tick," supported=",support," attached=",attached," thrust_N=",thrust," boost=",requested_boost," failed=",state.failed," speed_cap=",limit)
		print("RY06_FORCE tick=",tick," failed=",state.failed," thrust_N=",thrust," power=",effective_power," steering=",state.steering," grip=",state.grip," brake_scale=",state.brake," missing_wheels=",state.missing_wheels," throttle=",throttle," speed=",longitudinal)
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
	var cue_pending:bool=cue>=0 and cue!=int(a.get("ry07_skill_cue",-1)) and tick<=int(a.get("cue_expiry",0))
	var cue_ready:bool=cue_pending and tick>=int(a.get("cue_ready",0)) and tick>=seen_at+ceili(float(boss.reaction_ms)*.06)
	var side:="R" if int(a.get("npc_serial",0))%2==0 else "L"
	var other:="L" if side=="R" else "R"
	if limb_level(a,"arm_"+side)>limb_level(a,"arm_"+other):
		side=other
	var clip:=kind+"_"+side
	var eligible:bool=phase>=int(boss.phase_min) and tick>=int(a.get("ry07_skill_ready",0)) and distance<=float(rule.reach)/1000.0 and float(a.npc_stamina)>=float(rule.cost) and limb_level(a,"arm_"+side)<3 and clips.has(clip)
	# An already observed cue must mature before Showboat can choose its slower ability.
	if kind=="showboat_burst" and eligible and cue_pending and not cue_ready:
		return {}
	if eligible and cue_ready:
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
	var activation:=str(combat_epoch)+":"+str(source.id)+":"+str(source.npc_serial)
	var key:=activation+":"+str(target.id)
	if launch_events.has(key) or target.dolls.is_empty():
		return
	launch_events[key]=true
	var rule:Dictionary=gp5.powers[kind]
	var lift:=float(rule.lift)/1000.0
	var extra:=0.0
	if sim8.is_empty():
		var existing:=Vector2(4.5,2.0).length()*float(target.dolls.size())
		extra=maxf(0,minf(48.0,existing*float(rule.launch)/1000.0)-existing)
		for body in target.dolls:
			if is_instance_valid(body):
				body.apply_central_impulse((dir*sqrt(1-lift*lift)+Vector3.UP*lift)*extra/float(target.dolls.size()))
	else:
		extra=launch8_budget(target,dir*sqrt(1-lift*lift)+Vector3.UP*lift,float(rule.launch)/1000.0,key,activation,100.0,true)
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
	var boss_config:Dictionary=gp5.bosses.get(a.id,{})
	if not boss_config.is_empty():
		var phase_now:=2 if float(a.hp)*10000.0<=float(boss_config.hp_target)*float(boss_config.phase_bp) else 1
		if phase_now!=int(a.get("ry07_phase",0)):
			a.ry07_phase=phase_now
			print("RY07_BOSS_PHASE actor=",a.id," phase=",phase_now," hp=",a.hp," tick=",tick)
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
			if not bool(a.get("npc_hit",false)) and a.npc_time>=float(clip.markers_s.contact_start) and a.npc_time<=float(clip.markers_s.contact_end) and a.npc_kind=="showboat_burst":
				var area:=SphereShape3D.new()
				area.radius=float(gp5.powers.showboat_burst.reach)/1000.0
				var query:=PhysicsShapeQueryParameters3D.new()
				query.shape=area
				query.transform=Transform3D(Basis.IDENTITY,b.global_position+Vector3.UP*.85)
				query.collision_mask=1
				query.exclude=[b.get_rid()]
				var point:Vector3=player.global_position+Vector3.UP*.85
				if actors[0].down<=0 and not shop_open and point.distance_to(query.transform.origin)<=area.radius and clear_strike(a,actors[0],point):
					for h in get_world_3d().direct_space_state.intersect_shape(query,32):
						if h.collider==player:
							npc_damage(a,"torso",point,true)
							a.npc_hit=true
							play_kinetic("area_pulse")
							print("RY07_BOSS_AREA actor=",a.id," serial=",a.npc_serial," phase=",a.get("ry07_phase",0)," contact=true tick=",tick," range=",point.distance_to(query.transform.origin))
							break
			elif not bool(a.get("npc_hit",false)) and a.npc_time>=float(clip.markers_s.contact_start) and a.npc_time<=float(clip.markers_s.contact_end):
				for n in range(5):
					var sample:=Vector3(a.npc_prev).lerp(tip,float(n)/4)
					var hit:=posed_region(actors[0],sample,.27)
					if not hit.is_empty() and clear_strike(a,actors[0],sample) and actors[0].down<=0 and not shop_open:
						npc_damage(a,hit.region,sample,a.get("npc_kind","light")=="heavy")
						a.npc_hit=true
						break
			a.npc_prev=tip
			if not str(a.get("npc_clip","")).is_empty() and a.npc_time>=float(clip.duration_s):
				if a.npc_kind=="showboat_burst" and not bool(a.npc_hit):
					print("RY07_BOSS_AREA actor=",a.id," serial=",a.npc_serial," phase=",a.get("ry07_phase",0)," contact=false tick=",tick)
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
						# Player snap-kick timing must not shorten NPC high-kick warnings.
						if option.kind=="high_kick":
							a.ry07_skill_rate=minf(float(a.ry07_skill_rate),float(clips[a.npc_clip].markers_s.contact_start)/.30)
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
	if trace_mode and tick%6==0:
		var active_now:bool=not str(a.get("npc_clip","")).is_empty()
		var grip_ready:bool=not a.terminal and a.down<=0 and a.blend<=0 and not active_now and tick>=int(a.get("protected_tick",0)) and not (tick<int(a.get("guard_until",0)) and tick>=int(a.get("guard_open_until",0)) and float(a.get("guard_meter",100))>=25)
		print("RY08_GRIP_READY actor=",a.id," tick=",tick," ready=",grip_ready," down=",a.down," blend=",a.blend," hp=",a.hp," pos=",b.position)
	if trace_mode and a.aggressive and tick%6==0:
		var active:bool=committed or not str(a.get("npc_clip","")).is_empty()
		var actual_m:=planar(b.position-before_move).length()
		var locked:float=Vector3(a.facing).dot(Vector3(a.get("commit_heading",a.facing))) if active else 1.0
		print("RY06_NPC_PROOF actor=",a.id," tier=",tier," tick=",tick," ack=",a.get("npc_serial",0)," state=",state.split(" ")[0]," committed=",active," range=",dist," mobility=",leg_mobility(a)," motor_mps=",motor.length()," recoil_mps=",planar(Vector3(a.knock)).length()," root_m=",root_delta.length()," actual_m=",actual_m," actual_mps=",actual_m/dt," locked_dot=",locked)
	a.label.text="%s  %d HP • %s%s" % [cfg.label,a.hp,state,(" • PHASE II" if int(a.get("ry07_phase",1))==2 else "")]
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
		if impact8_bank.is_empty():
			play_sound("guard",-3)
		else:
			play_impact8("parry_reward","confirmed_parry")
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
	if impact8_bank.is_empty():
		play_kinetic("guard_clack" if guard else ("fight_heavy" if boss_power or heavy else "fight_light"))
	elif amount>0:
		play_impact8("guard_deflect" if guard else ("heavy_contact" if boss_power or heavy else "clean_punch"),"npc_contact")
	damage_fx(point,amount,"resisted" if guard else "hit")
	if amount>0:
		contact_fx8(point,dir,"guard" if guard else ("power" if boss_power else "clean"),str(combat_epoch)+":"+str(a.id)+":"+str(a.npc_serial),"player")
	print("TOYBOX_CONTACT ",a.id,"->player hp=",player_hp)
	if boss_power:
		print("RY07_BOSS_HIT actor=",a.id," skill=",kind," damage=",amount," guard=",guard," tick=",tick)
	print("RY03_NPC_HIT actor=",a.id," region=",region," damage=",amount," guard=",guard," actual_pose=true"," kind=",kind)

# Only these registered ART013 sheet instances may compress. Rigid crates,
# facade fragments and previously detached vehicle components are untouched.
func sheet_scene8(row:Dictionary) -> Node3D:
	var path:="res://assets/ry08/world/destruction/ART-013/v0.4/"+str(row.name)+".glb"
	var packed:=load(path) as PackedScene
	return packed.instantiate() as Node3D if packed!=null else null

func setup_sheets8(map8:Dictionary) -> void:
	for family in ["sheet_cardboard","sheet_plastic"]:
		var fresh:Dictionary={}
		var compressed:Dictionary={}
		for row in map8.sheets:
			if row.material_family==family:
				if int(row.stage)==0:
					fresh=row
				else:
					compressed=row
		if fresh.is_empty() or compressed.is_empty():
			continue
		var visual:=sheet_scene8(fresh)
		if visual==null:
			continue
		var body:RigidBody3D=preload("res://impact_car.gd").new()
		arena.add_child(body)
		body.name="Yard08_"+family
		body.position=Vector3(3.8 if family=="sheet_cardboard" else 5.3,.012,-9.4)
		body.mass=float(fresh.mass_hint_kg)
		body.continuous_cd=true
		body.contact_monitor=true
		body.max_contacts_reported=12
		body.set("min_impulse",.05)
		body.add_child(visual)
		var collider:=CollisionShape3D.new()
		var box:=BoxShape3D.new()
		box.size=v_from(fresh.current_proxy.size_m)
		collider.shape=box
		body.add_child(collider)
		collider.position=v_from(fresh.current_proxy.center_m)
		var id:=body.get_instance_id()
		sheets8[id]={"body":body,"visual":visual,"collider":collider,"fresh":fresh,"compressed":compressed,"family":family,"stage":0,"pending":false,"consumed":false,"last_exit":-999,"sequence":1,"pre":Vector3.ZERO}
		body.connect("shaped_impact",observe_sheet8)
		body.body_entered.connect(sheet_enter8.bind(id))
		body.body_exited.connect(sheet_exit8.bind(id))
		print("RY08_SHEET_READY family=",family," mass_kg=",body.mass," height_m=",box.size.y," tick=",tick)

func sheet_enter8(other:Node,id:int) -> void:
	if other==car and sheets8.has(id):
		var row:Dictionary=sheets8[id]
		if int(row.last_exit)>=0 and tick-int(row.last_exit)>=5:
			row.sequence=int(row.sequence)+1
			row.consumed=false

func sheet_exit8(other:Node,id:int) -> void:
	if other==car and sheets8.has(id):
		sheets8[id].last_exit=tick

func observe_sheet8(body_id:int,impulse:Vector3,relative:Vector3,point:Vector3,normal:Vector3,source_id:int,collider_shape:int) -> void:
	if not is_instance_valid(car) or body_id!=car.get_instance_id() or not sheets8.has(source_id) or sheet8_queue.size()>=32:
		return
	var row:Dictionary=sheets8[source_id]
	if int(row.stage)!=0 or bool(row.consumed) or bool(row.pending):
		return
	var shape_owner:=car.shape_find_owner(collider_shape)
	var collider:Node=car.shape_owner_get_owner(shape_owner)
	sheet8_queue.append({"id":source_id,"seq":row.sequence,"impulse":impulse,"relative":relative,"point":point,"normal":normal,"underbody":collider==vehicle_body_shape})

func clearance8(row:Dictionary,new_box:BoxShape3D,center:Vector3,contact_point:Vector3) -> float:
	var body:RigidBody3D=row.body
	if body.global_basis.y.y<.97 or car.global_basis.y.y<.95:
		return 0.0
	var min_clearance:=INF
	var chassis_box:=vehicle_body_shape.shape as BoxShape3D
	# The incoming edge is not yet wholly under the car. Measure the actual
	# overlapping portion, including the resolved contact projection; verify
	# every corner is on the ground and the complete replacement fits.
	var samples:Array[Vector3]=[]
	for x in [-.5,.5]:
		for z in [-.5,.5]:
			samples.append(body.to_global(Vector3(float(x)*new_box.size.x,0,float(z)*new_box.size.z)))
	samples.append(body.global_position)
	var cp:=body.to_local(contact_point)
	samples.append(body.to_global(Vector3(clampf(cp.x,-new_box.size.x*.5,new_box.size.x*.5),0,clampf(cp.z,-new_box.size.z*.5,new_box.size.z*.5))))
	var overlap_samples:=0
	for corner in samples:
		var ray:=PhysicsRayQueryParameters3D.create(corner+Vector3.UP*.2,corner-Vector3.UP*.35,1,[car.get_rid(),body.get_rid(),player.get_rid()])
		var floor_hit:=get_world_3d().direct_space_state.intersect_ray(ray)
		if floor_hit.is_empty() or not floor_hit.collider.has_meta("ground") or Vector3(floor_hit.normal).y<.8 or absf(corner.y-Vector3(floor_hit.position).y)>.025:
			return 0.0
		var local:=car.to_local(corner)
		if absf(local.x-vehicle_body_shape.position.x)>chassis_box.size.x*.5+.015 or absf(local.z-vehicle_body_shape.position.z)>chassis_box.size.z*.5+.015:
			continue
		var under:=car.to_global(Vector3(local.x,vehicle_body_shape.position.y-chassis_box.size.y*.5,local.z))
		min_clearance=minf(min_clearance,under.y-Vector3(floor_hit.position).y)
		overlap_samples+=1
	if overlap_samples==0:
		return 0.0
	var query:=PhysicsShapeQueryParameters3D.new()
	query.shape=new_box
	query.transform=body.global_transform*Transform3D(Basis.IDENTITY,center)
	query.exclude=[body.get_rid()]
	query.collision_mask=3
	for hit in get_world_3d().direct_space_state.intersect_shape(query,16):
		# Ground touching is expected; the corner probes above confirm no
		# penetration. No other overlap, especially no attached wheel.
		if not hit.collider.has_meta("ground"):
			return 0.0
	return min_clearance

func process_sheets8(car_before:Vector3) -> void:
	if sheets8.is_empty():
		return
	var grouped:Dictionary={}
	for sample in sheet8_queue:
		var id:int=int(sample.id)
		if not grouped.has(id) or Vector3(sample.impulse).length_squared()>Vector3(grouped[id].impulse).length_squared():
			grouped[id]=sample
	sheet8_queue.clear()
	for id in grouped:
		if not sheets8.has(id):
			continue
		var row:Dictionary=sheets8[id]
		var body:RigidBody3D=row.body
		var e:Dictionary=grouped[id]
		if not is_instance_valid(body) or bool(row.consumed) or bool(row.pending) or int(row.stage)!=0 or int(e.seq)!=int(row.sequence):
			continue
		row.consumed=true
		var material:Dictionary=sim8.materials[row.family]
		var local:=car.to_local(Vector3(e.point))
		var chassis_box:=vehicle_body_shape.shape as BoxShape3D
		if trace_mode:
			print("RY08_SHEET_CONTACT family=",row.family," seq=",row.sequence," underbody=",e.underbody," local=",local," speed=",car_before.length()," tick=",tick)
		if not bool(e.underbody) or local.y>vehicle_body_shape.position.y-chassis_box.size.y*.5+.10 or body.mass>float(material.max_mass_kg):
			continue
		var n:=Vector3(e.normal).normalized()
		# Normal points away from the collider (the sedan), toward this sheet.
		# Only closing motion can earn solver loss; separating motion cannot.
		var incoming:float=(car_before-Vector3(row.pre)).dot(n)
		var outgoing:=absf((car.linear_velocity-body.linear_velocity).dot(n))
		var mass:=1.0/(1.0/car.mass+1.0/body.mass)
		var j:=absf(Vector3(e.impulse).dot(n))
		if incoming<=0 or incoming>float(sim8.limits.max_closing_mps) or j<=0 or j>minf(2.0*mass*incoming,float(sim8.limits.max_impulse_ns))+float(sim8.limits.contact_impulse_tolerance_ns):
			if trace_mode:
				print("RY08_SHEET_REJECT family=",row.family," seq=",row.sequence," reason=solver_envelope closing_mps=",incoming," outgoing_mps=",outgoing," impulse_Ns=",j," tick=",tick)
			continue
		var loss:=maxf(0,.5*mass*(incoming*incoming-outgoing*outgoing))
		var credit:=minf(minf(loss,.5*j*incoming),float(sim8.limits.max_credit_j))
		var next:Dictionary=row.compressed
		var box:=BoxShape3D.new()
		box.size=v_from(next.compressed_proxy.size_m)
		var center:=v_from(next.compressed_proxy.center_m)
		if credit<float(material.min_crush_j) or box.size.y>float(material.max_compressed_height_m):
			if trace_mode:
				print("RY08_SHEET_REJECT family=",row.family," seq=",row.sequence," reason=material_threshold credit_J=",credit," required_J=",material.min_crush_j," closing_mps=",incoming," outgoing_mps=",outgoing," impulse_Ns=",j," tick=",tick)
			continue
		var clearance:=clearance8(row,box,center,Vector3(e.point))
		if trace_mode:
			print("RY08_SHEET_CANDIDATE family=",row.family," seq=",row.sequence," credit_J=",credit," clearance_m=",clearance," required_m=",box.size.y+float(material.clearance_margin_m)," tick=",tick)
		if clearance<box.size.y+float(material.clearance_margin_m):
			continue
		var visual:=sheet_scene8(next)
		if visual==null:
			continue
		row.pending=true
		row.next_visual=visual
		row.credit=credit
		row.clearance=clearance
		row.collider.set_deferred("shape",box)
		row.collider.set_deferred("position",center)
	for id in sheets8:
		var row:Dictionary=sheets8[id]
		var body:RigidBody3D=row.body
		if not is_instance_valid(body):
			continue
		if bool(row.pending) and row.collider.shape.size.is_equal_approx(v_from(row.compressed.compressed_proxy.size_m)) and row.collider.position.is_equal_approx(v_from(row.compressed.compressed_proxy.center_m)):
			body.add_child(row.next_visual)
			row.visual.hide()
			row.visual.queue_free()
			row.visual=row.next_visual
			row.erase("next_visual")
			row.pending=false
			row.stage=1
			row.pass_side=signf(car.to_local(body.global_position).z-vehicle_body_shape.position.z)
			row.pass_reported=false
			print("RY08_SHEET_COMPRESSED family=",row.family," episode=",row.sequence," credit_J=",row.credit," height_m=",row.collider.shape.size.y," clearance_m=",row.clearance," tick=",tick)
		if int(row.stage)==1 and not bool(row.get("pass_reported",false)) and absf(float(row.get("pass_side",0)))>.5:
			var offset:=car.to_local(body.global_position).z-vehicle_body_shape.position.z
			var half_length:float=vehicle_body_shape.shape.size.z*.5
			if signf(offset)==-float(row.pass_side) and absf(offset)>half_length+.4 and planar(car.linear_velocity).length()>.5 and not car.get_colliding_bodies().has(body):
				row.pass_reported=true
				print("RY08_SHEET_PASS family=",row.family," seq=",row.sequence," speed=",planar(car.linear_velocity).length()," tick=",tick)
		row.pre=body.linear_velocity

# Presentation only: confirmed positive or guard contact, never a whiff.
# Actual world hit point and source direction, bounded per-target and
# per-activation; no collision shape, damage, hit-stop or impulse authority.
func contact_fx8(point:Vector3,direction:Vector3,outcome:String,activation:String,target:String) -> void:
	if fx8_map.is_empty() or not fx8_map.events.has(outcome):
		return
	var key:=activation+":"+target
	if fx8_seen.has(key) or fx8_seen.size()>=4096 or int(fx8_counts.get(activation,0))>=int(fx8_map.caps.max_contact_visuals_per_activation):
		return
	var name_id:String=str(fx8_map.events[outcome].get("asset",""))
	for row in fx8_map.assets:
		if row.name!=name_id or not str(row.kind).begins_with("confirmed_"):
			continue
		var packed:=load("res://assets/ry08/effects/ART-012/"+str(row.path).get_file()) as PackedScene
		if packed==null:
			return
		var visual:=packed.instantiate() as Node3D
		arena.add_child(visual)
		visual.global_position=point
		var facing:=direction.normalized()
		if facing.length()>.1 and absf(facing.dot(Vector3.UP))<.97:
			visual.look_at(point+facing,Vector3.UP,true)
		var lifetime:=minf(float(row.lifetime_s),float(fx8_map.caps.max_visible_lifetime_s))
		var tween:=visual.create_tween()
		tween.tween_interval(lifetime)
		tween.tween_callback(visual.queue_free)
		fx8_seen[key]=true
		fx8_counts[activation]=int(fx8_counts.get(activation,0))+1
		print("RY08_CONTACT_FX activation=",activation," target=",target," outcome=",outcome," asset=",name_id," count=",fx8_counts[activation]," point=",point," tick=",tick)
		return
