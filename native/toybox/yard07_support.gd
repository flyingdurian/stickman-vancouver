extends RefCounted
# SIM-007 adapter; never duplicate the inherited missing-wheel penalties.
static func factors(rows:Dictionary,support:int,attached:int,terminal:bool) -> Dictionary:
	var actual:=clampi(support,0,clampi(attached,0,4))
	var baseline:Dictionary=rows[str(clampi(attached,0,4))]
	var row:Dictionary=rows[str(actual)]
	return {"drive":0.0 if terminal or actual<2 else minf(1.0,float(row.drive)/maxf(1.0,float(baseline.drive))),"steer":minf(1.0,float(row.steer)/maxf(1.0,float(baseline.steer))),"brake":minf(1.0,float(row.brake)/maxf(1.0,float(baseline.brake))),"speed":0.0 if terminal else float(row.speed)/1000.0}
