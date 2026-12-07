extends Node3D
# ENGINE-014: bounded authored masonry/floor experiment. The solver remains
# authoritative. No impulse or HP write is made by this module's observation path.
const SENSOR=preload("res://impact_car.gd")
var host:Node
var maps:Dictionary={}
var policy:Dictionary={}
var epoch:=0
var tick:=0
var modules:Dictionary={}
var sources:Dictionary={}
var previous:Dictionary={}
var episodes:Dictionary={}
var queue:Array=[]
var dynamic_count:=0
var car_id:=0
var weight:RigidBody3D
var observed_count:=0
var car_group_tokens:Dictionary={}
var car_group_members:Dictionary={}
var car_group_touches:Dictionary={}
var chain_fixtures:Dictionary={}
var fixture_pending:Dictionary={}
var art8:Dictionary={}
var sim8:Dictionary={}
var facade8_origin:=Vector3(-6,0,-16.5)
var facade8_yaw:=PI*.5
# Lead layout correction: CI47650651027 measured ordinary slam segment
# release positions around x=-.35, z=-.75, outside the old southern edge.
# This fixed world-space socket is placed at that actual sparring zone.
# Same 1.4m authored proxy, thresholds, substrate and contact authority.
var ground8_origin:=Vector3(-.25,0,-.65)
var ground8_body:StaticBody3D
var ground8_shape:CollisionShape3D
var ground8_visual:Node3D
var structure8_credits:=0
var structure8_seen:=0
var ground8_pending:Dictionary={}
var ground8_initial_probed:=false
# Local, session-scoped sector cache. Off-tree nodes are absent from the
# rendering/physics world, but retain their exact identities and shapes.
# No disk save or city-wide streaming is claimed.
var sector8_nodes:Dictionary={}
var sector8_cache:Dictionary={}
var sector8_confirm:Dictionary={}
var sector8_rest_since:Dictionary={}
var sector8_last_reason:Dictionary={}
var sector8_transaction:=0
var sector8_protected:StaticBody3D

func sector8_block(key:String,reason:String) -> bool:
	if bool(host.get("trace_mode")) and tick-int(sector8_last_reason.get(key,-999))>=120:
		print("RY08_SECTOR_DEFER key=",key," reason=",reason," epoch=",epoch," tick=",tick)
		sector8_last_reason[key]=tick
	return false

func _exit_tree() -> void:
	for sector in sector8_cache.values():
		for node in sector.nodes:
			if is_instance_valid(node) and node.get_parent()==null:
				node.free()

func sector8_snapshot(key:String) -> Dictionary:
	var result:Dictionary={"modules":{},"episodes":{},"bodies":{}}
	var ids:Array=["ground8.socket"] if key=="ground" else ["facade_f01","facade_f11"]
	for id in ids:
		var m:Dictionary=modules[id]
		var detached:Array=[]
		for child in m.cells:
			if bool(m.cells[child].detached):
				detached.append(child)
		detached.sort()
		result.modules[id]={"stage":m.stage,"energy":m.energy,"detached":detached}
	for pair in episodes:
		for id in ids:
			if str(pair).ends_with(":"+str(id)):
				var row:Dictionary=episodes[pair]
				result.episodes[pair]={"seq":row.seq,"consumed":row.consumed,"observed":row.observed,"left":row.left,"touching":row.touching.keys()}
	for node in sector8_nodes[key]:
		if node is PhysicsBody3D:
			var shapes:Array=[]
			for child in node.get_children():
				if child is CollisionShape3D and child.shape!=null:
					shapes.append({"rid":child.shape.get_rid().get_id(),"transform":str(child.transform),"disabled":child.disabled})
			result.bodies[str(node.get_instance_id())]={"transform":str(node.transform),"layer":node.collision_layer,"mask":node.collision_mask,"mounted":bool(node.get_meta("ry07_mounted",false)),"shapes":shapes,"frozen":node.freeze if node is RigidBody3D else true}
	return result

func sector8_clear(key:String,origin:Vector3,radius:float) -> bool:
	# Do not stream beneath a character, vehicle or active foreign ragdoll.
	var nodes:Array=sector8_nodes[key]
	for body in host.arena.find_children("*","PhysicsBody3D",true,false):
		if body in nodes or not (body is CharacterBody3D or body is RigidBody3D):
			continue
		var delta:Vector3=body.global_position-origin
		delta.y=0
		# Actual patch half-diagonal is .99m; include body radius, margin
		# and enough room for safe reload. A parked sedan needs a larger
		# buffer than a pedestrian. Check detached pieces at their actual
		# positions too, not only the original facade pivot.
		var safe_radius:=radius
		if key=="ground":
			safe_radius=3.4 if body.get_instance_id()==car_id else 1.65
		if delta.length()<safe_radius:
			return sector8_block(key,"near_body:"+str(body.name))
		if key=="facade":
			for node in nodes:
				if not node is PhysicsBody3D:
					continue
				var node_pos:Vector3=node.global_position if node.is_inside_tree() else to_global(node.position)
				var separation:Vector3=body.global_position-node_pos
				separation.y=0
				if separation.length()<(3.4 if body.get_instance_id()==car_id else 1.5):
					return sector8_block(key,"near_fragment:"+str(body.name))
	return true

# Trace-only identities for exact solver/ledger reconciliation. Resource
# margins are configured values, not measured effective backend clearance.
func facade8_trace_body(body:Node) -> Dictionary:
	if not is_instance_valid(body):
		return {"valid":false}
	var out:Dictionary={"id":body.get_instance_id(),"name":str(body.name),"class":body.get_class(),"module":str(body.get_meta("ry07_module","none")),"fragment":str(body.get_meta("ry07_fragment","none")),"mounted":bool(body.get_meta("ry07_mounted",false)),"in_tree":body.is_inside_tree()}
	if body is PhysicsBody3D:
		out["rid"]=body.get_rid().get_id()
		out["space"]=PhysicsServer3D.body_get_space(body.get_rid()).get_id()
		out["transform"]=str(body.global_transform)
		var shapes:Array=[]
		for child in body.get_children():
			if child is CollisionShape3D and child.shape!=null:
				shapes.append({"rid":child.shape.get_rid().get_id(),"margin_resource_m":child.shape.margin,"type":child.shape.get_class(),"transform":str(child.global_transform),"disabled":child.disabled})
		out["shapes"]=shapes
	if body is RigidBody3D:
		out["linear"]=str(body.linear_velocity)
		out["angular"]=str(body.angular_velocity)
		out["sleeping"]=body.sleeping
		out["frozen"]=body.freeze
	return out

func facade8_trace_manifold(body:RigidBody3D) -> Dictionary:
	# No wake, test motion, force, mask, pose or ledger write. An unavailable
	# or empty sleeping-body direct state is NOT evidence of separation.
	var state:PhysicsDirectBodyState3D=PhysicsServer3D.body_get_direct_state(body.get_rid())
	if state==null:
		return {"available":false,"contacts":[]}
	var contacts:Array=[]
	for i in range(state.get_contact_count()):
		var other:Object=state.get_contact_collider_object(i)
		contacts.append({"other_id":other.get_instance_id() if is_instance_valid(other) else -1,"local_shape":state.get_contact_local_shape(i),"other_shape":state.get_contact_collider_shape(i),"local_point_raw":str(state.get_contact_local_position(i)),"other_point_raw":str(state.get_contact_collider_position(i)),"normal_raw":str(state.get_contact_local_normal(i)),"impulse":str(state.get_contact_impulse(i))})
	return {"available":true,"contacts":contacts}

func sector8_can_unload(key:String) -> bool:
	if not queue.is_empty():
		return sector8_block(key,"queue_pending")
	if key=="ground" and not ground8_pending.is_empty():
		return sector8_block(key,"pending_proxy")
	var ids:Array=["ground8.socket"] if key=="ground" else ["facade_f01","facade_f11"]
	var changed:=false
	for id in ids:
		changed=changed or str(modules[id].stage)!="intact"
		if not car_group_touches.get(id,{}).is_empty():
			return sector8_block(key,"vehicle_contact:"+str(id))
	if not changed:
		return false
	for pair in episodes:
		for id in ids:
			if str(pair).ends_with(":"+str(id)) and is_instance_id_valid(int(str(pair).get_slice(":",0))) and (not episodes[pair].touching.is_empty() or tick-int(episodes[pair].left)<5):
				# Read-only diagnostic: distinguish a stranded contacting sedan
				# from an historical ledger entry. Do not clear/rearm contacts.
				if key=="facade" and bool(host.get("trace_mode")) and tick-int(sector8_last_reason.get(key,-999))>=120:
					var source_body:=instance_from_id(int(str(pair).get_slice(":",0))) as RigidBody3D
					if is_instance_valid(source_body) and source_body.is_inside_tree():
						var actual:Array=[]
						for other in source_body.get_colliding_bodies():
							if is_instance_valid(other):
								actual.append(other.get_instance_id())
						var counterparts:Array=[]
						for other_id in actual:
							counterparts.append(facade8_trace_body(instance_from_id(int(other_id)) as Node))
						var cluster:Array=[]
						for member in sector8_nodes[key]:
							cluster.append(facade8_trace_body(member))
						print("RY08_SECTOR_CONTACT_DETAIL key=",key," pair=",pair," source=",source_body.get_meta("ry07_source_kind","unknown")," pos=",source_body.global_position," velocity=",source_body.linear_velocity," observed_ids=",actual," ledger_ids=",episodes[pair].touching.keys()," car_pos=",host.car.global_position," tick=",tick," epoch=",epoch," source_detail=",JSON.stringify(facade8_trace_body(source_body))," counterpart_detail=",JSON.stringify(counterparts)," cluster=",JSON.stringify(cluster)," manifold=",JSON.stringify(facade8_trace_manifold(source_body)))
				return sector8_block(key,"live_episode:"+str(pair))
	for node in sector8_nodes[key]:
		if node is RigidBody3D and not node.freeze:
			var id:int=node.get_instance_id()
			if not node.sleeping or node.linear_velocity.length()>.05 or node.angular_velocity.length()>.05:
				sector8_rest_since.erase(id)
				return sector8_block(key,"moving_fragment:"+str(node.name))
			if not sector8_rest_since.has(id):
				sector8_rest_since[id]=tick
			if tick-int(sector8_rest_since[id])<ceili(float(sim8.structure.settled_ms)*.06):
				return sector8_block(key,"settling_fragment:"+str(node.name))
	return true

func sector8_step() -> void:
	if sector8_nodes.is_empty() or tick%15!=0:
		return
	for key in sector8_nodes:
		var origin:Vector3=ground8_origin if key=="ground" else facade8_origin
		var focus:Vector3=host.car.global_position if host.seated else host.player.global_position
		var delta:=focus-origin
		delta.y=0
		if sector8_confirm.has(key):
			var pending:Dictionary=sector8_confirm[key]
			var saved:Dictionary=pending.snapshot
			var ok:bool=sector8_snapshot(key)==saved
			for node in sector8_nodes[key]:
				ok=ok and is_instance_valid(node) and node.is_inside_tree()
				if node is PhysicsBody3D:
					ok=ok and PhysicsServer3D.body_get_space(node.get_rid())==get_world_3d().space
			if key=="ground":
				var state:String=str(modules["ground8.socket"].stage)
				var stage:=2 if state=="fractured" else (1 if state=="damaged" else 0)
				ok=ok and ground_probe8(stage)
			if key=="facade":
				ok=ok and is_instance_valid(sector8_protected) and sector8_protected.is_inside_tree() and PhysicsServer3D.body_get_space(sector8_protected.get_rid())==get_world_3d().space
			if not ok:
				sector8_block(key,"reload_confirmation_pending")
			if ok:
				print("RY08_SECTOR_RELOAD key=",key," epoch=",epoch," tick=",tick," transaction=",pending.token," preserved=true snapshot=",JSON.stringify(saved))
				sector8_confirm.erase(key)
			continue
		if sector8_cache.has(key):
			if delta.length()>8.5 and sector8_clear(key,origin,3.5 if key=="ground" else 6.0):
				continue
			var saved:Dictionary=sector8_cache[key]
			if sector8_snapshot(key)!=saved.snapshot:
				push_error("RY08 sector ledger changed while unloaded")
				continue
			for node in saved.nodes:
				add_child(node)
				if node is RigidBody3D and not node.freeze:
					node.sleeping=true
			sector8_confirm[key]={"snapshot":saved.snapshot,"token":saved.token}
			sector8_cache.erase(key)
			continue
		if delta.length()<10.0:
			continue
		if not sector8_can_unload(key) or not sector8_clear(key,origin,2.5 if key=="ground" else 5.0):
			continue
		var snapshot:=sector8_snapshot(key)
		var nodes:Array=sector8_nodes[key].duplicate()
		for node in nodes:
			remove_child(node)
		sector8_transaction+=1
		sector8_cache[key]={"nodes":nodes,"snapshot":snapshot,"token":sector8_transaction}
		var absent:=true
		for node in nodes:
			absent=absent and not node.is_inside_tree()
			if node is PhysicsBody3D:
				absent=absent and not PhysicsServer3D.body_get_space(node.get_rid()).is_valid()
		print("RY08_SECTOR_UNLOAD key=",key," epoch=",epoch," tick=",tick," transaction=",sector8_transaction," nodes=",nodes.size()," absent=",absent," snapshot=",JSON.stringify(snapshot))


func configure(owner_node:Node,manifest:Dictionary,sim:Dictionary,run_epoch:int,vehicle:RigidBody3D,lane_mode:bool,floor_bay:bool,chain_bay:bool) -> void:
	host=owner_node
	maps=manifest.modules
	policy=sim
	epoch=run_epoch
	car_id=vehicle.get_instance_id()
	# Isolated from the existing sparring/chain/forward-crash test routes.
	add_module("wall_panel","kinetic.wall.01",Vector3(7,0,7.6) if lane_mode else Vector3(-6,0,9.5),26.0)
	add_module("floor_tile","kinetic.floor.01",Vector3(0,.22,.8) if floor_bay else (Vector3(-10,.22,10) if chain_bay else Vector3(-6,.22,7.5)),16.0)
	if floor_bay:
		setup_weight()
	if chain_bay:
		setup_chain_fixture("Wall",Vector3(-6,6.6,-4.0),Vector3(-6,.08,7.7))
		setup_chain_fixture("Vehicle",Vector3(7,6.6,-9.0),Vector3(7,.08,2.7))
	register_source(vehicle,"sedan")
	print("RY07_ENV_READY epoch=",epoch," modules=",modules.size()," mounted=",mounted_count())

# Ordinary-control, gravity-only fixture. No impulse is applied by this path.
func setup_weight() -> void:
	weight=SENSOR.new()
	add_child(weight)
	weight.name="FloorTestWeight"
	weight.position=Vector3(0,4.5,.8)
	weight.mass=100.0
	weight.freeze=true
	weight.continuous_cd=true
	weight.set("min_impulse",.05)
	var c:=CollisionShape3D.new()
	var box:=BoxShape3D.new()
	box.size=Vector3(.72,.55,.72)
	c.shape=box
	weight.add_child(c)
	var mesh:=MeshInstance3D.new()
	var cube:=BoxMesh.new()
	cube.size=box.size
	mesh.mesh=cube
	var material:=StandardMaterial3D.new()
	material.albedo_color=Color("#e9a64b")
	mesh.material_override=material
	weight.add_child(mesh)
	register_source(weight,"gravity_weight")

func release_weight() -> void:
	if not is_instance_valid(weight) or not weight.freeze:
		return
	weight.freeze=false
	weight.sleeping=false
	print("RY07_FLOOR_WEIGHT_RELEASE epoch=",epoch," tick=",tick," mass=",weight.mass," height=",weight.position.y)
	host.call("notify","Gravity weight released • solver contact determines damage")

# Visible, optional solver lab: the weight collides with a mounted test
# fragment. Only that resolved impact can release the mount; gravity/ramp
# subsequently transfer motion. No impulse or damage is written to targets.
func setup_chain_fixture(label:String,top:Vector3,bottom:Vector3) -> void:
	var direction:=(bottom-top).normalized()
	var ramp_basis:=Basis(Quaternion(Vector3.BACK,direction))
	var normal:=ramp_basis.y
	var ramp:=StaticBody3D.new()
	add_child(ramp)
	ramp.name="ChainRamp"+label
	ramp.global_transform=Transform3D(ramp_basis,(top+bottom)*.5-normal*.10)
	var shape:=CollisionShape3D.new()
	var box:=BoxShape3D.new()
	box.size=Vector3(1.8,.20,top.distance_to(bottom))
	shape.shape=box
	ramp.add_child(shape)
	var mesh:=MeshInstance3D.new()
	var cube:=BoxMesh.new()
	cube.size=box.size
	mesh.mesh=cube
	var material:=StandardMaterial3D.new()
	material.albedo_color=Color("#546c73")
	mesh.material_override=material
	ramp.add_child(mesh)
	var friction:=PhysicsMaterial.new()
	friction.friction=.08
	friction.bounce=.02
	ramp.physics_material_override=friction
	var block:RigidBody3D=SENSOR.new()
	add_child(block)
	block.name="ChainDebris"+label
	block.mass=float(policy.debris.max_fragment_kg)
	block.freeze=true
	block.continuous_cd=true
	block.linear_damp=.04
	block.angular_damp=.05
	block.physics_material_override=friction
	block.set("min_impulse",.05)
	var start:=top+direction*.65+normal*.43
	block.global_position=start
	var sphere_shape:=CollisionShape3D.new()
	var sphere:=SphereShape3D.new()
	sphere.radius=.42
	sphere_shape.shape=sphere
	block.add_child(sphere_shape)
	var sphere_visual:=MeshInstance3D.new()
	var sphere_mesh:=SphereMesh.new()
	sphere_mesh.radius=.42
	sphere_mesh.height=.84
	sphere_mesh.radial_segments=12
	sphere_mesh.rings=6
	sphere_visual.mesh=sphere_mesh
	var fragment_material:=StandardMaterial3D.new()
	fragment_material.albedo_color=Color("#a49a86")
	sphere_visual.material_override=fragment_material
	block.add_child(sphere_visual)
	var weight_body:RigidBody3D=SENSOR.new()
	add_child(weight_body)
	weight_body.name="ChainReleaseWeight"+label
	weight_body.position=start+Vector3.UP*2.2
	weight_body.mass=40.0
	weight_body.freeze=true
	weight_body.continuous_cd=true
	weight_body.axis_lock_linear_x=true
	weight_body.axis_lock_linear_z=true
	weight_body.axis_lock_angular_x=true
	weight_body.axis_lock_angular_y=true
	weight_body.axis_lock_angular_z=true
	weight_body.set("min_impulse",.05)
	weight_body.contact_monitor=true
	weight_body.max_contacts_reported=8
	var weight_shape:=CollisionShape3D.new()
	var weight_box:=BoxShape3D.new()
	weight_box.size=Vector3(.66,.48,.66)
	weight_shape.shape=weight_box
	weight_body.add_child(weight_shape)
	var weight_visual:=MeshInstance3D.new()
	var weight_mesh:=BoxMesh.new()
	weight_mesh.size=weight_box.size
	weight_visual.mesh=weight_mesh
	var weight_material:=StandardMaterial3D.new()
	weight_material.albedo_color=Color("#e9a64b")
	weight_visual.material_override=weight_material
	weight_body.add_child(weight_visual)
	var id:=weight_body.get_instance_id()
	chain_fixtures[id]={"weight":weight_body,"block":block,"label":label,"armed":false,"released":false}
	weight_body.connect("impact",fixture_mount_impact)
	print("RY07_FIXTURE_READY label=",label," mounted=true mass_kg=",block.mass," height_m=",start.y)

func release_chain_weights() -> void:
	for f in chain_fixtures.values():
		if bool(f.armed):
			continue
		f.armed=true
		f.weight.freeze=false
		f.weight.sleeping=false
		print("RY07_FIXTURE_WEIGHT_RELEASE label=",f.label," tick=",tick)

func fixture_mount_impact(body_id:int,impulse:Vector3,_relative:Vector3,_point:Vector3,_normal:Vector3,source_id:int) -> void:
	if not chain_fixtures.has(source_id):
		return
	var f:Dictionary=chain_fixtures[source_id]
	if not bool(f.armed) or bool(f.released) or body_id!=f.block.get_instance_id() or impulse.length()<5.0:
		return
	if not fixture_pending.has(source_id):
		fixture_pending[source_id]=impulse.length()

func release_confirmed_fixtures() -> void:
	for id in fixture_pending:
		var f:Dictionary=chain_fixtures[id]
		if bool(f.released) or dynamic_count>=int(policy.debris.max_dynamic):
			continue
		f.released=true
		var block:RigidBody3D=f.block
		block.freeze=false
		block.sleeping=false
		register_source(block,"fixture_debris")
		dynamic_count+=1
		print("RY07_FIXTURE_DETACH label=",f.label," tick=",tick," impulse_Ns=",fixture_pending[id]," mass_kg=",block.mass," dynamic=",dynamic_count)
	fixture_pending.clear()

func v3(row:Array) -> Vector3:
	return Vector3(float(row[0]),float(row[1]),float(row[2]))

func load_stage(family:String,state:String,origin:Vector3) -> Node3D:
	var row:Dictionary=maps[family].states[state]
	var packed:=load("res://assets/ry07/"+str(row.path).get_file()) as PackedScene
	if packed==null:
		push_error("RY07 environmental asset missing "+str(row.path))
		return null
	var scene:=packed.instantiate() as Node3D
	add_child(scene)
	scene.position=origin
	return scene

func shape_for(row:Dictionary) -> ConvexPolygonShape3D:
	var points:=PackedVector3Array()
	for p in row.proxy.points_local_m:
		points.append(v3(p))
	var shape:=ConvexPolygonShape3D.new()
	shape.points=points
	return shape

func add_module(family:String,id:String,origin:Vector3,total_mass:float) -> void:
	var scene:=load_stage(family,"intact",origin)
	if scene==null:
		return
	var cells:Dictionary={}
	for row in maps[family].states.intact.nodes:
		var visual:=scene.find_child(str(row.node),true,false) as Node3D
		if visual==null:
			push_error("RY07 environmental cell missing "+str(row.node))
			continue
		var b:RigidBody3D=SENSOR.new()
		add_child(b)
		b.name=id.replace(".","_")+"_"+str(row.node)
		b.global_transform=visual.global_transform.orthonormalized()
		b.freeze=true
		b.mass=clampf(total_mass*float(row.mass_weight_fraction),.25,float(policy.debris.max_fragment_kg))
		b.collision_layer=1
		b.collision_mask=3
		b.continuous_cd=true
		b.linear_damp=.12
		b.angular_damp=.18
		b.set("min_impulse",.05)
		b.set_meta("ry07_module",id)
		b.set_meta("ry07_fragment",str(row.fragment_id))
		b.set_meta("ry07_mounted",true)
		b.set_meta("weak_panel",true)
		var material:=PhysicsMaterial.new()
		material.friction=.6
		material.bounce=.05
		b.physics_material_override=material
		visual.reparent(b,true)
		var c:=CollisionShape3D.new()
		c.shape=shape_for(row)
		b.add_child(c)
		c.transform=visual.transform
		cells[str(row.fragment_id)]={"body":b,"visual":visual,"shape":c,"eligible":bool(row.eligible_detach),"detached":false}
	scene.queue_free()
	modules[id]={"family":family,"origin":origin,"energy":0.0,"stage":"intact","cells":cells}
	# A non-colliding ledger key represents the stationary authored module,
	# not a new physics body. Actual impulse/point/normal still come from solver.
	var token:=Node3D.new()
	add_child(token)
	token.name="KineticModule_"+id.replace(".","_")
	token.set_meta("weak_panel",true)
	car_group_tokens[id]=token
	car_group_touches[id]={}

# The existing vehicle resolver receives one logical mounted-module episode.
# A detached cell still touching the sedan retains its old logical key until
# a genuine exit. On subsequent separate contact it is an independent body.
func car_group_key(body:Node) -> String:
	var id:=body.get_instance_id()
	if car_group_members.has(id):
		return str(car_group_members[id])
	if bool(body.get_meta("ry07_mounted",false)):
		return str(body.get_meta("ry07_module",""))
	return ""

func car_group_enter(body:Node) -> Dictionary:
	var group:=car_group_key(body)
	if group.is_empty() or not car_group_tokens.has(group):
		return {}
	var touches:Dictionary=car_group_touches[group]
	var first:=touches.is_empty()
	var id:=body.get_instance_id()
	touches[id]=true
	car_group_members[id]=group
	return {"token":car_group_tokens[group],"edge":first}

func car_group_exit(body:Node) -> Dictionary:
	var id:=body.get_instance_id()
	if not car_group_members.has(id):
		return {}
	var group:String=car_group_members[id]
	car_group_members.erase(id)
	var touches:Dictionary=car_group_touches[group]
	touches.erase(id)
	return {"token":car_group_tokens[group],"edge":touches.is_empty()}

func canonical_car_contact(body:Node) -> Node:
	var group:=car_group_key(body)
	return car_group_tokens.get(group)

func mounted_count() -> int:
	var count:=0
	for m in modules.values():
		for c in m.cells.values():
			if not bool(c.detached):
				count+=1
	return count

func register_source(body:RigidBody3D,kind:String) -> void:
	var id:=body.get_instance_id()
	if sources.has(id):
		return
	sources[id]=kind
	previous[id]=body.linear_velocity
	body.set_meta("ry07_source_kind",kind)
	body.contact_monitor=true
	body.max_contacts_reported=maxi(body.max_contacts_reported,16)
	body.connect("impact",record_impact)
	body.body_entered.connect(entered.bind(id))
	body.body_exited.connect(exited.bind(id))

func pair_key(source:int,module_id:String) -> String:
	return str(source)+":"+module_id

func new_pair() -> Dictionary:
	return {"touching":{},"left":-999,"seq":1,"consumed":false,"observed":false}

func entered(other:Node,source:int) -> void:
	if not is_instance_valid(other) or (not other.has_meta("ry07_module") and other.get_instance_id()!=car_id):
		return
	var id:String=str(other.get_meta("ry07_module",""))
	var key:=pair_key(source,id)
	if not episodes.has(key) and episodes.size()>=int(policy.kinetic.max_epoch_records):
		return
	var row:Dictionary=episodes.get(key,new_pair())
	if row.touching.is_empty() and int(row.left)>=0 and tick-int(row.left)>=5:
		row.seq=int(row.seq)+1
		row.consumed=false
		row.observed=false
	row.touching[other.get_instance_id()]=true
	episodes[key]=row

func exited(other:Node,source:int) -> void:
	if not is_instance_valid(other) or (not other.has_meta("ry07_module") and other.get_instance_id()!=car_id):
		return
	var key:=pair_key(source,str(other.get_meta("ry07_module","")))
	if not episodes.has(key):
		return
	var row:Dictionary=episodes[key]
	row.touching.erase(other.get_instance_id())
	if row.touching.is_empty():
		row.left=tick

func record_impact(body_id:int,impulse:Vector3,relative:Vector3,point:Vector3,normal:Vector3,source_id:int) -> void:
	if queue.size()>=256 or not sources.has(source_id):
		return
	if not is_instance_id_valid(body_id):
		return
	var other:=instance_from_id(body_id) as Node3D
	if not is_instance_valid(other):
		return
	if other.has_meta("ry07_module") and bool(other.get_meta("ry07_mounted",false)):
		queue.append({"source":source_id,"other":body_id,"module":str(other.get_meta("ry07_module")),"impulse":impulse,"relative":relative,"point":point,"normal":normal})
	elif body_id==car_id and source_id!=car_id:
		# The existing vehicle solver/episode resolver receives its own contact.
		# This is only an observational marker, never a second car-damage path.
		queue.append({"source":source_id,"other":body_id,"module":"","impulse":impulse,"relative":relative,"point":point,"normal":normal})

func step(now:int) -> void:
	tick=now
	confirm_ground8()
	release_confirmed_fixtures()
	var grouped:Dictionary={}
	for e in queue:
		var key:=pair_key(int(e.source),str(e.module))
		if not grouped.has(key) or Vector3(e.impulse).length_squared()>Vector3(grouped[key].impulse).length_squared():
			grouped[key]=e
	queue.clear()
	for key in grouped:
		var e:Dictionary=grouped[key]
		if not sources.has(int(e.source)) or not is_instance_id_valid(int(e.source)) or not is_instance_id_valid(int(e.other)):
			continue
		var source:=instance_from_id(int(e.source)) as RigidBody3D
		var other:=instance_from_id(int(e.other)) as Node3D
		if not is_instance_valid(source) or not is_instance_valid(other) or not source.is_inside_tree() or not other.is_inside_tree():
			continue
		var is_vehicle:bool=str(e.module).is_empty()
		if not is_vehicle and (not bool(other.get_meta("ry07_mounted",false)) or not modules.has(e.module)):
			continue
		if not episodes.has(key):
			if episodes.size()>=int(policy.kinetic.max_epoch_records):
				continue
			episodes[key]=new_pair()
		var pair:Dictionary=episodes[key]
		# Contact observations are distinct from accepted damage energy. A low
		# mass ragdoll can transfer real impulse without earning a fracture.
		if not bool(pair.observed) and Vector3(e.impulse).length()>.05 and observed_count<int(policy.kinetic.max_epoch_records):
			pair.observed=true
			pair.touching[int(e.other)]=true
			observed_count+=1
			print("RY07_KINETIC_CONTACT epoch=",epoch," tick=",tick," pair=",key," seq=",pair.seq," target=",("sedan" if is_vehicle else str(e.module))," source=",source.get_meta("ry07_source_kind","unknown")," actor=",source.get_meta("actor_id","none")," launch=",source.get_meta("ry07_launch_id","none")," impulse_Ns=",Vector3(e.impulse).length())
		if is_vehicle:
			continue
		# Fail closed once the observation ledger saturates. Unrecorded contacts
		# must never earn optional energy credit; already-observed pairs may earn it once.
		if not bool(pair.observed) or bool(pair.consumed):
			continue
		var is_structure8:bool=str(modules[e.module].family) in ["facade8","ground8"]
		if is_structure8:
			if structure8_seen>=int(sim8.limits.epoch_episodes):
				continue
			structure8_seen+=1
			pair.consumed=true # consume invalid first observations too
		# A manifold's strongest resolved normal contact is counted once for
		# the source/module episode; simultaneous cells cannot multiply its energy.
		var n:=Vector3(e.normal).normalized()
		var pre:=Vector3(previous.get(int(e.source),Vector3.ZERO))
		var incoming:float=-pre.dot(n) if is_structure8 else absf(pre.dot(n))
		var outgoing:=absf(source.linear_velocity.dot(n))
		var mass:=minf(source.mass,float(sim8.limits.max_mass_kg if is_structure8 else policy.kinetic.max_effective_mass_kg))
		var normal_j:=absf(Vector3(e.impulse).dot(n))
		if is_structure8:
			if source.mass<=0 or source.mass>float(sim8.limits.max_mass_kg) or incoming<=0 or incoming>float(sim8.limits.max_closing_mps):
				print("RY08_STRUCTURE_REJECT module=",e.module," reason=closing_or_mass mass_kg=",mass," closing_mps=",incoming," outgoing_mps=",outgoing," impulse_Ns=",normal_j," launch=",source.get_meta("ry07_launch_id","none")," tick=",tick)
				continue
		else:
			incoming=minf(incoming,float(policy.kinetic.max_normal_speed_mps))
		if incoming<.5 or normal_j<.05 or normal_j>minf(2.0*mass*incoming,float(sim8.limits.max_impulse_ns if is_structure8 else policy.kinetic.max_normal_impulse_ns))+float(sim8.limits.contact_impulse_tolerance_ns if is_structure8 else policy.kinetic.impulse_tolerance_ns):
			if is_structure8:
				print("RY08_STRUCTURE_REJECT module=",e.module," reason=solver_envelope mass_kg=",mass," closing_mps=",incoming," outgoing_mps=",outgoing," impulse_Ns=",normal_j," launch=",source.get_meta("ry07_launch_id","none")," tick=",tick)
			continue
		var loss:=maxf(0.0,.5*mass*(incoming*incoming-outgoing*outgoing))
		var credit:=minf(minf(loss,.5*normal_j*incoming),float(sim8.limits.max_credit_j if is_structure8 else policy.kinetic.max_energy_j))
		if credit<=.05:
			continue
		pair.consumed=true
		pair.touching[int(e.other)]=true
		var m:Dictionary=modules[e.module]
		m.energy=float(m.energy)+credit
		var point:Vector3=e.point
		if point.distance_to(other.global_position)>2.5:
			point=other.global_position
		print("RY07_ENV_EPISODE epoch=",epoch," tick=",tick," pair=",key," seq=",pair.seq," fragment=",other.get_meta("ry07_fragment")," source=",source.get_meta("ry07_source_kind")," mass_kg=",mass," normal_speed=",incoming," normal_impulse=",normal_j," credit_J=",credit," total_J=",m.energy)
		if str(m.family) in ["facade8","ground8"]:
			print("RY08_STRUCTURE_CREDIT module=",e.module," credit_J=",credit," total_J=",m.energy," launch=",source.get_meta("ry07_launch_id","none")," closing_mps=",incoming," outgoing_mps=",outgoing," tick=",tick," epoch=",epoch," pair=",key," seq=",pair.seq," mass_kg=",mass," normal_impulse=",normal_j," source=",source.get_meta("ry07_source_kind"))
			structure8_credits+=1
			var threshold8:Dictionary=sim8.structure.families["yard08.facade_panel" if m.family=="facade8" else "yard08.ground_patch"]
			if float(m.energy)>=float(threshold8.fractured_j) and m.stage!="fractured":
				stage_structure8(str(e.module),"fractured")
			elif float(m.energy)>=float(threshold8.damaged_j) and m.stage=="intact":
				stage_structure8(str(e.module),"damaged")
			continue
		var threshold:Dictionary=policy.kinetic.environment[maps[m.family].family_id]
		if float(m.energy)>=float(threshold.fractured_j) and m.stage!="fractured":
			stage_module(str(e.module),"fractured",point)
		elif float(m.energy)>=float(threshold.damaged_j) and m.stage=="intact":
			stage_module(str(e.module),"damaged",point)
	# Read-only facade transit evidence. Use actual segment centers, stable
	# launch identity and physics-space positions; never move the ragdoll.
	if not art8.is_empty() and bool(host.get("trace_mode")) and tick%3==0:
		for id in sources.keys():
			if not is_instance_id_valid(int(id)):
				continue
			var segment:=instance_from_id(int(id)) as RigidBody3D
			if not is_instance_valid(segment) or not segment.is_inside_tree() or segment.is_queued_for_deletion() or str(segment.get_meta("ry07_source_kind",""))!="ragdoll":
				continue
			var launch:=str(segment.get_meta("ry07_launch_id","none"))
			var pos:=segment.global_position
			if launch!="none" and absf(pos.x-facade8_origin.x)<=2.5 and absf(pos.z-facade8_origin.z)<=1.5:
				print("RY08_FACADE_BODY epoch=",epoch," tick=",tick," launch=",launch," body=",id," pos=",pos)
	for id in sources.keys():
		if is_instance_id_valid(int(id)):
			var body:=instance_from_id(int(id)) as RigidBody3D
			if is_instance_valid(body) and not body.is_queued_for_deletion():
				if body.is_inside_tree():
					previous[id]=body.linear_velocity
				continue
		sources.erase(id)
		previous.erase(id)
	sector8_step()

func stage_module(id:String,state:String,point:Vector3) -> void:
	var m:Dictionary=modules[id]
	var scene:=load_stage(str(m.family),state,m.origin)
	if scene==null:
		return
	# Swap only still-mounted cells. Detached IDs retain their actual rigid body.
	for row in maps[m.family].states[state].nodes:
		var c:Dictionary=m.cells.get(str(row.fragment_id),{})
		if c.is_empty() or bool(c.detached):
			continue
		var visual:=scene.find_child(str(row.node),true,false) as Node3D
		if visual==null:
			push_error("RY07 environmental replacement missing "+str(row.node))
			continue
		var body:RigidBody3D=c.body
		var old:Node3D=c.visual
		body.remove_child(old)
		old.queue_free()
		visual.reparent(body,true)
		c.visual=visual
		c.shape.set_deferred("shape",shape_for(row))
		c.shape.set_deferred("transform",visual.transform)
	scene.queue_free()
	m.stage=state
	var released:=0
	if state=="fractured":
		var limit:=mini(int(policy.debris.max_per_fracture),int(policy.debris.max_dynamic)-dynamic_count)
		for i in range(maxi(0,limit)):
			var selected:Dictionary={}
			var best:=INF
			for c in m.cells.values():
				if not bool(c.eligible) or bool(c.detached):
					continue
				var d:float=Vector3(c.body.global_position).distance_squared_to(point)
				if d<best:
					best=d
					selected=c
			if selected.is_empty():
				break
			var b:RigidBody3D=selected.body
			selected.detached=true
			b.set_meta("ry07_mounted",false)
			b.freeze=false
			b.sleeping=false
			register_source(b,"module_debris")
			dynamic_count+=1
			released+=1
			# No new force: released cells only move from gravity/actual solver contact.
			print("RY07_ENV_DETACH epoch=",epoch," module=",id," fragment=",b.get_meta("ry07_fragment")," dynamic=",dynamic_count," tick=",tick)
	print("RY07_ENV_STAGE epoch=",epoch," module=",id," state=",state," energy_J=",m.energy," released=",released," tick=",tick)
	host.call("play_kinetic",("wall_fracture" if state=="fractured" else "wall_hit") if m.family=="wall_panel" else ("floor_crater" if state=="fractured" else "floor_hit"))

# ART-013 v0.4: two logical facade parents with actual split convex
# children and a prepartitioned local concrete socket. No global fracture.
func scene8(path:String,origin:Vector3) -> Node3D:
	var packed:=load("res://assets/ry08/world/destruction/ART-013/v0.4/"+path.get_file()) as PackedScene
	if packed==null:
		return null
	var node:=packed.instantiate() as Node3D
	add_child(node)
	node.position=origin
	return node

func configure_structure8(manifest:Dictionary,sim:Dictionary,arena:Node3D) -> void:
	art8=manifest
	sim8=sim
	var scene:=scene8(str(art8.facade.stages[0].path),facade8_origin)
	if scene==null:
		push_error("RY08 facade asset unavailable")
		return
	scene.rotation.y=facade8_yaw
	# Validate all required child names before removing any mounted geometry.
	for parent in art8.facade.logical_modules:
		for row in parent.children:
			if scene.find_child(str(row.node),true,false)==null or float(row.mass_kg)>float(sim8.structure.max_fragment_kg):
				push_error("RY08 facade child missing or over mass")
				scene.queue_free()
				return
	for parent in art8.facade.logical_modules:
		var id:String=str(parent.id)
		var cells:Dictionary={}
		for row in parent.children:
			var visual:=scene.find_child(str(row.node),true,false) as Node3D
			var body:RigidBody3D=SENSOR.new()
			add_child(body)
			body.global_transform=visual.global_transform.orthonormalized()
			body.mass=float(row.mass_kg)
			body.freeze=true
			body.collision_layer=1
			body.collision_mask=3
			body.continuous_cd=true
			body.set("min_impulse",.05)
			body.set_meta("ry07_module",id)
			body.set_meta("ry07_fragment",str(row.id))
			body.set_meta("ry07_mounted",true)
			visual.reparent(body,true)
			var shape:=CollisionShape3D.new()
			shape.shape=shape_for(row)
			body.add_child(shape)
			shape.transform=visual.transform
			cells[str(row.id)]={"body":body,"visual":visual,"shape":shape,"eligible":true,"detached":false}
		modules[id]={"family":"facade8","origin":facade8_origin,"energy":0.0,"stage":"intact","cells":cells}
		var token:=Node3D.new()
		add_child(token)
		token.name="Facade8_"+id
		car_group_tokens[id]=token
		car_group_touches[id]={}
	# Remaining protected cells/anchors retain exact mesh collision. Decorations
	# nested under already reparented children are not duplicated.
	var protected:=StaticBody3D.new()
	add_child(protected)
	protected.name="Facade8Protected"
	sector8_protected=protected
	for mesh in scene.find_children("*","MeshInstance3D",true,false):
		var visual:=mesh as MeshInstance3D
		if visual.mesh==null:
			continue
		var collider:=CollisionShape3D.new()
		collider.shape=visual.mesh.create_trimesh_shape()
		protected.add_child(collider)
		collider.global_transform=visual.global_transform
	# Protected anchors, roof, side panels and their collision stay in world.
	sector8_nodes["facade"]=[]
	for id in ["facade_f01","facade_f11"]:
		for cell in modules[id].cells.values():
			sector8_nodes["facade"].append(cell.body)
	print("RY08_FACADE_READY parents=2 mounted_children=4 protected_shapes=",protected.get_child_count()," epoch=",epoch)
	setup_ground8(arena)

func ground_shape8(row:Dictionary) -> ConcavePolygonShape3D:
	var vertices:Array=row.vertices_m
	var faces:=PackedVector3Array()
	for tri in row.triangle_indices:
		for i in tri:
			faces.append(v3(vertices[int(i)]))
	var shape:=ConcavePolygonShape3D.new()
	shape.set_faces(faces)
	# The authored proxy is a closed solid. Use both faces, independent of
	# importer winding, so top rays cannot incorrectly reach the substrate.
	shape.backface_collision=true
	return shape

func setup_ground8(arena:Node3D) -> void:
	# Only replace the one known flat ground box. If geometry differs, leave
	# the current floor intact. All four surrounding rectangles plus the lower
	# continuous substrate are retained throughout every stage.
	var original:StaticBody3D
	var matches:=0
	for node in arena.get_children():
		if not node is StaticBody3D or not node.has_meta("ground"):
			continue
		for child in node.get_children():
			if child is CollisionShape3D and child.shape is BoxShape3D and child.shape.size.is_equal_approx(Vector3(30,.5,44)) and node.position.is_equal_approx(Vector3(0,-.25,0)):
				original=node
				matches+=1
	if matches!=1 or not is_instance_valid(original):
		print("RY08_GROUND_BLOCKED original_socket_not_isolated")
		return
	var row:Dictionary=art8.ground[0]
	var visual:=scene8(str(row.visual_path),ground8_origin)
	if visual==null:
		return
	var patch_shape:=ground_shape8(row)
	var x0:=ground8_origin.x-.7
	var x1:=ground8_origin.x+.7
	var z0:=ground8_origin.z-.7
	var z1:=ground8_origin.z+.7
	var rectangles:Array=[[-15.0,x0,-22.0,22.0],[x1,15.0,-22.0,22.0],[x0,x1,-22.0,z0],[x0,x1,z1,22.0]]
	for rect in rectangles:
		var center:=Vector3((float(rect[0])+float(rect[1]))*.5,-.25,(float(rect[2])+float(rect[3]))*.5)
		var size:=Vector3(float(rect[1])-float(rect[0]),.5,float(rect[3])-float(rect[2]))
		var b:StaticBody3D=host.call("static_box",center,size,Color("#394d54"))
		b.set_meta("ground",true)
	var substrate:StaticBody3D=host.call("static_box",ground8_origin+Vector3(0,-.37,0),Vector3(1.4,.26,1.4),Color("#394d54"))
	substrate.set_meta("ground",true)
	substrate.set_meta("ry08_protected",true)
	ground8_body=StaticBody3D.new()
	add_child(ground8_body)
	ground8_body.position=ground8_origin
	ground8_body.set_meta("ground",true)
	ground8_body.set_meta("ry07_module","ground8.socket")
	ground8_body.set_meta("ry07_fragment","ground8.surface")
	ground8_body.set_meta("ry07_mounted",true)
	ground8_shape=CollisionShape3D.new()
	ground8_shape.shape=patch_shape
	ground8_body.add_child(ground8_shape)
	ground8_visual=visual
	sector8_nodes["ground"]=[ground8_body,ground8_visual]
	modules["ground8.socket"]={"family":"ground8","origin":ground8_origin,"energy":0.0,"stage":"intact","cells":{}}
	arena.remove_child(original)
	original.queue_free()
	print("RY08_GROUND_READY socket=1.4m substrate_top=-0.24m epoch=",epoch," origin=",ground8_origin)

func stage_structure8(id:String,state:String) -> void:
	var m:Dictionary=modules[id]
	if m.family=="ground8":
		if not ground8_pending.is_empty():
			return
		var stage:=2 if state=="fractured" else 1
		var row:Dictionary=art8.ground[stage]
		var visual:=scene8(str(row.visual_path),ground8_origin)
		if visual==null or not is_instance_valid(ground8_shape):
			return
		visual.hide()
		var candidate:=ground_shape8(row)
		ground8_pending={"id":id,"state":state,"stage":stage,"visual":visual,"shape":candidate,"previous":ground8_shape.shape,"tick":tick}
		ground8_shape.set_deferred("shape",candidate)
		return
	var scene:=scene8(str(art8.facade.stages[1].path),facade8_origin)
	if scene==null:
		return
	scene.rotation.y=facade8_yaw
	for id8 in m.cells:
		var cell:Dictionary=m.cells[id8]
		if bool(cell.detached):
			continue
		var visual:=scene.find_child(str(id8),true,false) as Node3D
		if visual==null:
			continue
		var body:RigidBody3D=cell.body
		var old:Node3D=cell.visual
		body.remove_child(old)
		old.queue_free()
		visual.reparent(body,true)
		cell.visual=visual
	scene.queue_free()
	m.stage="damaged"
	if state=="fractured":
		var remaining:=mini(int(sim8.structure.max_per_fracture),int(sim8.structure.max_dynamic_cosmetic)-dynamic_count)
		for id8 in m.cells:
			var cell:Dictionary=m.cells[id8]
			if bool(cell.detached) or remaining<=0:
				continue
			var body:RigidBody3D=cell.body
			if not is_instance_valid(body) or body.mass>float(sim8.structure.max_fragment_kg):
				continue
			cell.detached=true
			body.set_meta("ry07_mounted",false)
			body.freeze=false
			body.sleeping=false
			register_source(body,"facade_debris")
			dynamic_count+=1
			remaining-=1
			print("RY08_FACADE_RELEASE parent=",id," child=",id8," mass_kg=",body.mass," tick=",tick)
			if bool(host.get("trace_mode")):
				print("RY08_FACADE_RELEASE_DETAIL epoch=",epoch," tick=",tick," parent=",id," child=",id8," body=",JSON.stringify(facade8_trace_body(body)))
		var complete:=true
		for cell in m.cells.values():
			complete=complete and bool(cell.detached)
		if complete:
			m.stage="fractured"
	# Reparented children are now physically absent from the original opening;
	# do not hide protected cells or still-mounted deferred children.
	print("RY08_FACADE_STAGE parent=",id," state=",m.stage," energy_J=",m.energy," tick=",tick)
	host.call("play_kinetic","wall_fracture" if m.stage=="fractured" else "wall_hit")

# Confirm actual physics-space proxy, not just an assigned resource or mesh.
func ground_probe8(stage:int) -> bool:
	if not is_instance_valid(ground8_body):
		return false
	var depth:float=float(art8.ground[stage].depth_m)
	for offset in [Vector3.ZERO,Vector3(.68,0,0),Vector3(-.68,0,0),Vector3(0,0,.68),Vector3(0,0,-.68)]:
		var p:=ground8_origin+Vector3(offset)
		var excluded:Array[RID]=[]
		for body in host.arena.find_children("*","PhysicsBody3D",true,false):
			if body is CharacterBody3D or body is RigidBody3D:
				excluded.append(body.get_rid())
		var query:=PhysicsRayQueryParameters3D.create(p+Vector3.UP*.4,p-Vector3.UP*.35,1,excluded)
		var hit:=get_world_3d().direct_space_state.intersect_ray(query)
		var expected:float=-depth if Vector3(offset).is_zero_approx() else 0.0
		if hit.is_empty() or hit.collider!=ground8_body or absf(Vector3(hit.position).y-p.y-expected)>.015:
			return false
	return true

func confirm_ground8() -> void:
	if not is_instance_valid(ground8_body) or not ground8_body.is_inside_tree():
		return
	if not ground8_initial_probed and ground8_pending.is_empty() and str(modules["ground8.socket"].stage)=="intact" and ground_probe8(0):
		ground8_initial_probed=true
		print("RY08_GROUND_PROXY stage=0 actual_depth_m=0 perimeter=true tick=",tick)
	if ground8_pending.is_empty() or tick<=int(ground8_pending.tick)+1:
		return
	var p:Dictionary=ground8_pending
	# Nearby moving bodies can temporarily occlude a ray. Leave the old
	# visual until actual surface confirmation; preserve continuous substrate.
	if ground8_shape.shape==p.shape and ground_probe8(int(p.stage)):
		ground8_visual.hide()
		ground8_visual.queue_free()
		ground8_visual=p.visual
		sector8_nodes["ground"]=[ground8_body,ground8_visual]
		ground8_visual.show()
		modules[p.id].stage=p.state
		print("RY08_GROUND_STAGE stage=",p.stage," depth_m=",art8.ground[int(p.stage)].depth_m," energy_J=",modules[p.id].energy," tick=",tick," proxy_confirmed=true epoch=",epoch)
		host.call("play_kinetic","floor_crater" if int(p.stage)==2 else "floor_hit")
		ground8_pending={}
		if int(p.stage)==1 and float(modules[p.id].energy)>=float(sim8.structure.families["yard08.ground_patch"].fractured_j):
			stage_structure8(str(p.id),"fractured")
	elif tick-int(p.tick)>180:
		ground8_shape.set_deferred("shape",p.previous)
		p.visual.queue_free()
		ground8_pending={}
		push_error("RY08 ground collision probe failed; prior proxy retained")
