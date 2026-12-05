extends SceneTree
const Adapter=preload("res://yard07_support.gd")
const Condition=preload("res://yard06_condition.gd")
var failures:Array[String]=[]
var count:=0
func check(name:String,ok:bool) -> void:
	count+=1
	if not ok:
		failures.append(name)
func _initialize() -> void:
	var rows:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://assets/ry07/sim007_policies.json")).vehicle.wheel_factors
	var c=Condition.new()
	var f:=Adapter.factors(rows,4,4,false)
	check("four support unchanged",f.drive==1.0 and f.steer==1.0 and f.brake==1.0 and f.speed==1.0)
	c.lose_wheel("wheel_front_L")
	f=Adapter.factors(rows,3,3,false)
	check("three support without duplicate loss",f.drive==1.0 and c.drive_force(150,1,0,false,70).thrust_N>0 and is_equal_approx(f.speed,.65))
	c.lose_wheel("wheel_front_R")
	f=Adapter.factors(rows,2,2,false)
	check("two support limp",f.drive==1.0 and c.drive_force(150,1,0,false,50).thrust_N>0 and is_equal_approx(f.speed,.35))
	f=Adapter.factors(rows,2,3,false)
	check("additional unsupported wheel",f.drive<1.0 and f.drive>0.0 and f.steer<1.0 and f.brake<1.0)
	f=Adapter.factors(rows,1,2,false)
	check("one support zero drive",f.drive==0.0 and f.steer>0.0)
	f=Adapter.factors(rows,0,4,false)
	check("zero support zero drive and steer",f.drive==0.0 and f.steer==0.0 and f.brake>0.0)
	c.lose_wheel("wheel_rear_L")
	f=Adapter.factors(rows,1,1,true)
	check("terminal remains zero",f.drive==0.0 and f.speed==0.0 and c.drive_force(150,-1,0,false,30).thrust_N==0.0)
	c.reset()
	check("reset restores condition",not c.condition(100).failed and c.drive_force(150,1,0,false,100).thrust_N>0)
	print("RY07_SUPPORT_RESULT passed=",count-failures.size()," total=",count," failures=",failures)
	quit(0 if failures.is_empty() else 1)
