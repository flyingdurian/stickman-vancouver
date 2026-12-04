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
	super.reset_arena()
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
				var b:=rigid_box(p,Vector3(.80,.62,.28),Color("#cbb387") if row%2==0 else Color("#a99875"),4.0)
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
		if dv<.18 or absf(Vector3(e.normal).y)>.75 or tick-int(last_contact_tick.get(id,-999))<12:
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
		if e.keycode==KEY_C:
			hard_target=not hard_target
			reset_arena()
			return
		if e.keycode==KEY_F and not seated:
			combat_focus=not combat_focus
			notify("Combat focus "+("ON" if combat_focus else "OFF"))
			return
		if e.keycode==KEY_Q and not seated and not shop_open and tick>=dodge_ready and attack_elapsed<0 and actors[0].down<=0:
			var side:=float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D))
			var f:Vector3=actors[0].facing
			var direction:=Vector3(f.z,0,-f.x)*side if absf(side)>.1 else -f
			actors[0].knock=direction*4.8
			dodge_until=tick+12
			dodge_ready=tick+42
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
	super.attack_step(dt)
	if tick>combo_deadline:
		combo_hits.clear()
	if attack_count>prior:
		print("RY03_COMMIT clip=",active_clip," buffered_chain=",combo_hits)
	if hit_count>prev:
		var kind:="kick" if kicking else ("heavy" if attack_heavy else "light")
		combo_hits.append(kind)
		combo_deadline=tick+65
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
	super._physics_process(dt)
	if not presentation_ready or quitting:
		return
	for b in panels:
		if is_instance_valid(b) and not panel_moved.has(b.get_instance_id()) and (b.position-Vector3(panel_origins[b.get_instance_id()])).length()>.65:
			panel_moved[b.get_instance_id()]=true
			print("RY03_PANEL moved=",panel_moved.size()," body=",b.name," velocity=",b.linear_velocity)
	if trace_mode and tick%30==0:
		print("RY03_STATUS hard=",hard_target," panels_moved=",panel_moved.size()," car=",car.position," speed=",planar(car.linear_velocity).length()," integrity=",car_hp)
	toast.text="Panels %d/12 • Cargo %d/6 • Combo %d" % [panel_moved.size(),cascade_count,combo_serial]
	if seated:
		bottom_line.text="%.0f km/h  •  %d%% integrity  •  C compares target  •  Brake + E exit" % [planar(car.linear_velocity).length()*3.6,car_hp]
	elif message_time<=0:
		bottom_line.text="F combat focus  •  Q evade  •  J/K/L attacks  •  C compare crash targets  •  T reset"
