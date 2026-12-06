extends RigidBody3D
signal impact(body_id:int, impulse:Vector3, relative:Vector3, point:Vector3, normal:Vector3, source_id:int)
signal shaped_impact(body_id:int, impulse:Vector3, relative:Vector3, point:Vector3, normal:Vector3, source_id:int, collider_shape:int)
var min_impulse := 15.0
func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	for i in range(state.get_contact_count()):
		var other:=state.get_contact_collider_object(i)
		if not is_instance_valid(other):
			continue
		var j:=state.get_contact_impulse(i)
		if j.length()<min_impulse:
			continue
		var relative:=state.get_contact_local_velocity_at_position(i)-state.get_contact_collider_velocity_at_position(i)
		var n:=state.get_contact_local_normal(i)
		impact.emit(other.get_instance_id(),j,relative,state.get_contact_local_position(i),n,get_instance_id())
		if not shaped_impact.get_connections().is_empty():
			shaped_impact.emit(other.get_instance_id(),j,relative,state.get_contact_local_position(i),n,get_instance_id(),state.get_contact_collider_shape(i))
