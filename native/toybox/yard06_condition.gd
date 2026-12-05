extends RefCounted
# ENGINE-013 runtime-local foundation. Not a shared gameplay or art contract.
# Scores are dimensionless; impact delta-v is m/s. ART008 owns the actual stage meshes.
const REGIONS := ["front","rear","side_L","side_R"]
const THRESHOLDS := [0.24,0.82,1.35,2.05,2.85]
const MAX_CRUSH := 3.25
var crush:Dictionary={"front":0.0,"rear":0.0,"side_L":0.0,"side_R":0.0}
var failed:=false
var impact_serial:=0
var missing_wheels:Dictionary={}
const WHEEL_IDS:=["wheel_front_L","wheel_front_R","wheel_rear_L","wheel_rear_R"]

func reset() -> void:
	for region in REGIONS:
		crush[region]=0.0
	failed=false
	impact_serial=0
	missing_wheels.clear()

func visual_stage(score:float) -> int:
	var result:=0
	for threshold in THRESHOLDS:
		if score>=float(threshold):
			result+=1
	return result

func impact(region:String,dv:float,hard:bool,side_contact:bool,hp:int) -> Dictionary:
	if not crush.has(region) or not is_finite(dv) or dv<=0:
		return {}
	var before:=float(crush[region])
	# Previously buckled structures lose resistance to subsequent real impacts.
	var fatigue:=1.0+minf(before,2.85)*.34
	var amount:=clampf(dv*(.14 if hard else .047)*fatigue,.008,1.12)
	if side_contact and hard:
		amount=clampf(dv*.23*fatigue,.008,1.12)
	crush[region]=minf(MAX_CRUSH,before+amount)
	impact_serial+=1
	var state:=condition(hp)
	return {"serial":impact_serial,"region":region,"before":before,"after":float(crush[region]),"old_stage":visual_stage(before),"stage":visual_stage(float(crush[region])),"condition":state}

# Called only after actual component detachment has committed in Yard06.
func lose_wheel(component:String) -> bool:
	if not component in WHEEL_IDS or missing_wheels.has(component):
		return false
	missing_wheels[component]=true
	return true

func condition(hp:int) -> Dictionary:
	var front:=float(crush.front)
	var rear:=float(crush.rear)
	var left:=float(crush.side_L)
	var right:=float(crush.side_R)
	var engine:=clampf(1.0-.30*front-.045*rear-.035*(left+right),0.0,1.0)
	if hp<=0 or engine<=.08:
		failed=true
	var wheel_l:=clampf(1.0-.21*left-.075*front-.04*rear,.12,1.0)
	var wheel_r:=clampf(1.0-.21*right-.075*front-.04*rear,.12,1.0)
	var missing_left:=int(missing_wheels.has("wheel_front_L"))+int(missing_wheels.has("wheel_rear_L"))
	var missing_right:=int(missing_wheels.has("wheel_front_R"))+int(missing_wheels.has("wheel_rear_R"))
	var missing_front:=int(missing_wheels.has("wheel_front_L"))+int(missing_wheels.has("wheel_front_R"))
	var missing_count:=missing_left+missing_right
	wheel_l*=pow(.40,float(missing_left))
	wheel_r*=pow(.40,float(missing_right))
	if missing_count>=3:
		failed=true
	var traction:=pow(.58,float(missing_count))
	var power:=0.0 if failed else maxf(.42,engine)*clampf(.72+.28*float(hp)/100,.72,1.0)*traction
	return {"failed":failed,"engine":engine,"power":power,"wheel_L":wheel_l,"wheel_R":wheel_r,"missing_wheels":missing_count,"steering":clampf((1.0-.35*maxf(left,right))*pow(.52,float(missing_front)),.04,1.0),"grip":minf(wheel_l,wheel_r),"brake":clampf((wheel_l+wheel_r)*.5,.08,1.0),"drag":front*.45+rear*.25+(left+right)*.12+float(missing_count)*.70}

func drive_force(mass:float,throttle:float,longitudinal:float,brake:bool,hp:int) -> Dictionary:
	var state:=condition(hp)
	var limit:=20.0*maxf(.55,float(hp)/100)
	var requested:=clampf(throttle,-1.0,1.0)
	var thrust:=0.0
	if not state.failed and not brake:
		thrust=requested*mass*12.5*float(state.power)*clampf(1.0-absf(longitudinal)/limit,.08,1.0)
	var resistance:=8.5*float(state.brake) if brake else (1.3 if absf(requested)<.1 or state.failed else .12)
	return {"thrust_N":thrust,"resistance":resistance,"state":state,"limit_mps":0.0 if state.failed else limit}

# The state ledger is updated only by the existing separated collision episode authority.
# Failed propulsion never re-arms via later contacts; reset is the only recovery here.
