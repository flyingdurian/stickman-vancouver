extends SceneTree
const Model=preload("res://yard06_condition.gd")
var failures:Array[String]=[]
var checks:=0
func check_case(ok:bool,label:String) -> void:
	checks+=1
	print("RY06_FOUNDATION ",label," ",ok)
	if not ok:
		failures.append(label)
func _initialize() -> void:
	var m=Model.new()
	var healthy:Dictionary=m.drive_force(1000,1,0,false,100)
	check_case(is_equal_approx(healthy.thrust_N,12500.0),"intact_force_preserved")
	check_case(m.drive_force(1000,1,0,true,100).thrust_N==0,"brake_no_engine_force")
	var stages:Array[int]=[]
	var last:=0.0
	var monotonic:=true
	for i in range(6):
		var hit:Dictionary=m.impact("front",9.0,true,false,100)
		if hit.after<last:
			monotonic=false
		last=hit.after
		if not stages.has(int(hit.stage)):
			stages.append(int(hit.stage))
	check_case(monotonic and m.crush.front>2.85 and stages.has(5),"progresses_to_terminal_visual_stage")
	check_case(m.crush.front<=Model.MAX_CRUSH,"bounded_terminal_crush")
	check_case(m.crush.rear==0.0 and m.crush.side_L==0.0 and m.crush.side_R==0.0,"regional_independence")
	check_case(m.failed,"severe_front_latches_failure")
	check_case(m.drive_force(1000,1,4,false,100).thrust_N==0.0,"failed_no_forward_propulsion")
	check_case(m.drive_force(1000,-1,-4,false,100).thrust_N==0.0,"failed_no_reverse_propulsion")
	check_case(m.drive_force(1000,1,4,false,100).resistance>0,"failed_coast_resistance")
	var old_serial:int=m.impact_serial
	m.impact("rear",4.0,true,false,0)
	check_case(m.impact_serial==old_serial+1 and m.crush.rear>0 and m.failed,"later_impacts_still_accumulate")
	m.reset()
	check_case(not m.failed and m.impact_serial==0 and m.crush.front==0.0 and m.crush.rear==0.0,"reset_clears_ledger")
	var side:Dictionary=m.impact("side_L",3.6,true,true,80)
	check_case(side.condition.wheel_L<side.condition.wheel_R and side.condition.steering<1,"asymmetric_wheel_steering_impairment")
	check_case(side.condition.brake<1 and side.condition.grip<1,"mechanical_grip_and_brake_impairment")
	check_case(m.drive_force(1000,1,0,false,80).thrust_N<healthy.thrust_N,"damaged_propulsion_reduced")
	check_case(m.drive_force(1000,1,6,false,0).thrust_N==0 and m.failed,"zero_hp_terminal")
	check_case(m.drive_force(1000,-1,0,false,100).thrust_N==0,"no_rearm_from_hp_only")
	m.reset()
	check_case(m.impact("unknown",10,true,false,100).is_empty() and m.impact_serial==0,"invalid_region_rejected")
	check_case(m.impact("front",0,true,false,100).is_empty() and m.impact_serial==0,"zero_impact_rejected")
	check_case(is_equal_approx(m.drive_force(1000,1,0,false,100).thrust_N,12500.0),"reset_restores_propulsion")
	var intact:Dictionary=m.condition(100)
	check_case(m.lose_wheel("wheel_front_L"),"actual_wheel_component_edge")
	check_case(not m.lose_wheel("wheel_front_L") and m.missing_wheels.size()==1,"wheel_detach_idempotent")
	check_case(not m.lose_wheel("hood"),"reject_nonwheel_component")
	var missing:Dictionary=m.condition(100)
	check_case(missing.wheel_L<intact.wheel_L and missing.wheel_R==intact.wheel_R,"wheel_loss_localized")
	check_case(missing.steering<intact.steering and missing.brake<intact.brake and missing.power<intact.power and missing.drag>intact.drag,"wheel_loss_additional_impairment")
	m.lose_wheel("wheel_front_R")
	m.lose_wheel("wheel_rear_L")
	check_case(m.drive_force(1000,1,0,false,100).thrust_N==0 and m.failed,"three_wheels_terminal_propulsion")
	m.reset()
	check_case(m.missing_wheels.is_empty() and not m.failed and m.condition(100).power==1.0,"reset_restores_wheels")
	print("RY06_FOUNDATION_RESULT passed=",checks-failures.size()," total=",checks," failures=",failures)
	quit(0 if failures.is_empty() else 1)
