extends SceneTree
const Adapter=preload("res://yard08_mobility.gd")
const Model=preload("res://yard06_condition.gd")
const Legacy=preload("res://yard07_support.gd")
var failures:Array[String]=[]
var count:=0
var policy:Dictionary={}
var old:Dictionary={}
func check(name:String,ok:bool) -> void:
	count+=1
	if not ok:
		failures.append(name)
func cmd(m:RefCounted,hp:int,support:int,throttle:float=1.0,speed:float=0.0,brake:bool=false) -> Dictionary:
	var state:Dictionary=m.condition(hp)
	return Adapter.command(policy,state,1000.0,hp,support,4-int(state.missing_wheels),throttle,speed,brake)
func _initialize() -> void:
	policy=JSON.parse_string(FileAccess.get_file_as_string("res://assets/ry08/sim008_policies.json")).vehicle
	old=JSON.parse_string(FileAccess.get_file_as_string("res://assets/ry07/sim007_policies.json")).vehicle.wheel_factors
	var m=Model.new()
	check("healthy matches inherited baseline",is_equal_approx(float(cmd(m,100,4).thrust_N),float(m.drive_force(1000,1,0,false,100).thrust_N)))
	m.crush.front=2.0
	var old_cmd:Dictionary=m.drive_force(1000,1,0,false,50)
	var improved:Dictionary=cmd(m,50,4)
	check("preterminal engine still damaged but higher usable thrust",improved.thrust_N>old_cmd.thrust_N and improved.thrust_N<12500.0 and not improved.failed)
	m.reset()
	m.lose_wheel("wheel_front_L")
	var previous:Dictionary=m.drive_force(1000,1,0,false,70)
	var old_f:Dictionary=Legacy.factors(old,3,3,false)
	var three:Dictionary=cmd(m,70,3)
	check("three wheels stronger single support factor",three.thrust_N>float(previous.thrust_N)*float(old_f.drive) and is_equal_approx(float(three.power),.7275))
	check("support cannot exceed attachment",is_equal_approx(float(cmd(m,70,4).thrust_N),float(three.thrust_N)))
	m.lose_wheel("wheel_front_R")
	var two:Dictionary=cmd(m,70,2)
	check("two wheels limp below three",two.thrust_N>0 and two.thrust_N<three.thrust_N and two.limit_mps==10.0)
	check("one support cannot propel",cmd(m,70,1).thrust_N==0.0 and cmd(m,70,1,-1).thrust_N==0.0)
	check("brake cancels propulsion",cmd(m,70,2,1,0,true).thrust_N==0.0)
	check("speed cap is propulsion only",cmd(m,70,2,1,10).thrust_N==0.0 and cmd(m,70,2,-1,10).thrust_N<0)
	m.lose_wheel("wheel_rear_L")
	check("third wheel loss terminal both signs",cmd(m,70,4).failed and cmd(m,70,4).thrust_N==0.0 and cmd(m,70,4,-1).thrust_N==0.0)
	m.reset()
	m.crush.front=3.25
	check("engine failure remains latched",cmd(m,100,4).failed and cmd(m,100,4,-1).thrust_N==0.0)
	m.crush.front=0.0
	check("apparent repair cannot rearm terminal",cmd(m,100,4).failed and cmd(m,100,4).thrust_N==0.0)
	m.reset()
	check("fresh epoch restores and zero HP stays terminal",cmd(m,100,4).thrust_N==12500.0 and cmd(m,0,4).failed and cmd(m,100,4,-1).thrust_N==0.0)
	print("RY08_MOBILITY_RESULT passed=",count-failures.size()," total=",count," failures=",failures)
	quit(0 if failures.is_empty() else 1)
