extends RefCounted
# ENGINE-015 adapter. Existing Yard06 condition is sole damage/failure ledger.
# Actual support cannot exceed actual attached wheels; this is a propulsion
# command, not a velocity write, physics impulse, damage, or repair.
static func command(policy:Dictionary,state:Dictionary,mass:float,hp:int,support:int,attached:int,throttle:float,longitudinal:float,brake:bool) -> Dictionary:
	var actual:=clampi(support,0,clampi(attached,0,4))
	var failed:bool=bool(state.failed) or hp<=0 or float(state.engine)<=float(policy.engine_failure_threshold) or attached<2
	var limit:float=0.0 if failed else float(policy.speed_cap_mps_by_support[str(actual)])
	var power:=0.0
	var thrust:=0.0
	if not failed and actual>=2:
		var hp_floor:=float(policy.hp_factor_floor)
		var engine_factor:=clampf(float(state.engine),float(policy.preterminal_engine_floor),1.0)
		var hp_factor:=lerpf(hp_floor,1.0,clampf(float(hp)/100.0,0.0,1.0))
		power=engine_factor*hp_factor*float(policy.support_factors[str(actual)])/1000.0
		var requested:=clampf(throttle,-1.0,1.0)
		if not brake and (absf(longitudinal)<limit or signf(requested)!=signf(longitudinal)):
			thrust=requested*mass*12.5*power*clampf(1.0-absf(longitudinal)/limit,.08,1.0)
	return {"thrust_N":thrust,"limit_mps":limit,"power":power,"failed":failed,"support":actual}
