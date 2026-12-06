module.exports=function run(p,e,vectors){
 const round=x=>Math.round(x*1e6)/1e6, eq=(a,b,m)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(m+" "+JSON.stringify(a)+" != "+JSON.stringify(b))},assert=(v,m)=>{if(!v)throw Error(m)};
 function audit(g){
  const seen=new Map(),valid=[],errors=[],releaseMap=new Map();
  for(const l of g.releases){const unique=new Set(l.bodies.map(b=>b.id));if(l.bodies.length!==6||unique.size!==6||l.mass!==9||l.bodies.some(b=>b.mass!==1.5)||Math.abs(l.bodies.reduce((s,b)=>s+b.impulse,0)-l.impulse)>1e-5||l.impulse+l.prior_impulse>420||l.work+l.prior_work>900||Math.hypot(...l.com)+l.impulse/l.mass>8+1e-6||releaseMap.has(l.id)){errors.push("invalid_release:"+l.id);continue}releaseMap.set(l.id,l)}
  for(const c of g.credits){
   if(c.epoch!==g.epoch||c.module!=="ground8.socket")continue;
   const key=JSON.stringify([c.epoch,c.pair,c.seq]);if(seen.has(key)){if(JSON.stringify(seen.get(key))!==JSON.stringify(c))errors.push("conflicting_duplicate:"+key);continue}if(seen.size>=2048){errors.push("ledger_saturated");continue}seen.set(key,c);
   const bound=Math.min(Math.max(0,.5*c.mass*(c.incoming*c.incoming-c.outgoing*c.outgoing)),.5*c.impulse*c.incoming,100000);
   if(![c.credit,c.incoming,c.outgoing,c.mass,c.impulse,c.tick,c.seq].every(Number.isFinite)||c.mass<=0||c.incoming<.5||c.outgoing<0||c.impulse<.05||c.impulse>Math.min(2*c.mass*c.incoming,20000)+1||c.credit<=.05||Math.abs(c.credit-bound)>1e-5){errors.push("invalid_credit:"+key);continue}
   const l=releaseMap.get(c.launch),body=c.pair.split(":")[0];
   const linked=!!(l&&l.epoch===c.epoch&&c.tick>l.tick&&c.source==="ragdoll"&&l.bodies.some(b=>b.id===body&&b.mass===c.mass));
   valid.push({...c,linked});
  }
  const sum=(rows,linked=false)=>rows.filter(c=>!linked||c.linked).reduce((s,c)=>s+c.credit,0);
  const endLinked=round(sum(valid,true)),endWorld=round(sum(valid));
  const stages=g.stages.map(s=>{
   const before=valid.filter(c=>c.tick<s.tick||(c.tick===s.tick&&Number.isInteger(s.order)&&Number.isInteger(c.event_order)&&c.event_order<s.order));
   const world=round(sum(before)),linked=round(sum(before,true)),threshold=s.stage===2?420:120,depth=s.stage===2?.17:.065;
   const ambiguous=valid.some(c=>c.tick===s.tick&&(!Number.isInteger(s.order)||!Number.isInteger(c.event_order)));
   const consistent=Math.abs(world-s.energy)<1e-5;
   return {stage:s.stage,world,linked,unlinked:round(world-linked),shortfall:round(Math.max(0,threshold-linked)),ambiguous,pass:s.epoch===g.epoch&&[1,2].includes(s.stage)&&s.proxy===true&&s.depth===depth&&consistent&&!ambiguous&&errors.length===0&&linked>=threshold};
  });
  const half=g.socket.size/2;
  const footprint=g.releases.map(l=>({id:l.id,inside:l.bodies.filter(b=>Math.abs(b.position[0]-g.socket.center[0])<=half&&Math.abs(b.position[2]-g.socket.center[2])<=half).length,outside:l.bodies.filter(b=>Math.abs(b.position[0]-g.socket.center[0])>half||Math.abs(b.position[2]-g.socket.center[2])>half).length}));
  return {accepted:valid.length,linked_episodes:valid.filter(c=>c.linked).length,endWorld,endLinked,stages,footprint,errors};
 }
 function material(x){const m=p.preserved.material[x.family];if(!m)return "rigid_unchanged";if(!x.contact)return "no_contact";if(!x.underbody)return "not_underbody";if(!Number.isFinite(x.credit)||x.credit<m.min_j)return "below_energy";if(!Number.isFinite(x.height)||x.height>m.max_height_m||x.height<0)return "proxy_invalid";if(!Number.isFinite(x.clearance)||x.clearance<x.height+m.margin_m-1e-12)return "clearance_insufficient";if(!x.swap)return "swap_unconfirmed";if(!x.pass||!x.separated)return "pass_unconfirmed";return "qualified"}
 function drive(x){if(x.terminal)return x.forward===0&&x.reverse===0?"terminal_zero":"terminal_violation";if(!x.contact_R)return "route_miss";if(!x.same_epoch||!x.same_vehicle||x.throttle!==-1||!(x.steering<.99))return "steering_unproven";return "right_qualified"}
 const actual=audit(e.ground);const sheet=e.sheets.current.map(x=>({x:x.route_x,contacts:x.contacts.map(y=>y.family),reasons:x.rejects.map(y=>y.reason),credits:x.rejects.map(y=>round(y.credit)),passes:x.passes}));const best=e.sheets.current.flatMap(x=>x.rejects).sort((a,b)=>b.credit-a.credit)[0];
 const diagnosis={sheet,best:{credit:round(best.credit),shortfall:round(best.required-best.credit),impulse_bound:round(.5*best.impulse*best.incoming),minimum_impulse_at_same_speed:round(2*best.required/best.incoming)},prior_passes:[...new Set(e.sheets.prior.flatMap(x=>x.passes))].sort(),vehicle:e.vehicle};
 const results=[];for(const c of vectors){let a;
 if(c.kind==="ground"){let g=JSON.parse(JSON.stringify(e.ground));if(c.mutation==="duplicate")g.credits.push({...g.credits[2]});if(c.mutation==="conflict")g.credits.push({...g.credits[2],credit:g.credits[2].credit+1});if(c.mutation==="late"){const s=g.stages[0];s.energy=g.credits.at(-1).total;s.tick=g.credits.at(-1).tick-1}if(c.mutation==="same_tick"){g.stages[0].tick=g.credits[10].tick}if(c.mutation==="wrong_body"){g.credits[2].pair="other:ground8.socket"}if(c.mutation==="wrong_epoch"){g.credits[2].epoch=59}if(c.mutation==="bad_proxy")g.stages[0].proxy=false;if(c.mutation==="invalid_credit")g.credits[2].credit+=3;if(c.mutation==="wrong_release")g.releases[0].bodies[0].mass=9;if(c.mutation==="world_only")g.credits.forEach(x=>x.launch="none");if(c.mutation==="stage2"){g.stages[0].stage=2;g.stages[0].depth=.17}a=audit(g);a={pass:a.stages[0].pass,linked:a.stages[0].linked,errors:a.errors.length,accepted:a.accepted,ambiguous:a.stages[0].ambiguous}}
 else if(c.kind==="material")a=material(c.input);else if(c.kind==="vehicle")a=drive(c.input);else if(c.kind==="positive_ground"){let g={epoch:1,socket:e.ground.socket,releases:[],credits:[],stages:[]};for(let k=0;k<2;k++){const l={id:"1:"+k,epoch:1,tick:k*100,mass:9,impulse:36,work:72,prior_impulse:0,prior_work:0,com:[0,0,0],bodies:Array.from({length:6},(_,i)=>({id:"b"+k+i,mass:1.5,position:[-.25,1,-.65],impulse:6}))};g.releases.push(l);for(const b of l.bodies)g.credits.push({epoch:1,tick:l.tick+10,pair:b.id+":ground8.socket",seq:1,module:"ground8.socket",source:"ragdoll",launch:l.id,mass:1.5,incoming:4,outgoing:0,impulse:6,credit:12,total:0})}g.stages.push({epoch:1,tick:111,stage:1,depth:.065,energy:144,proxy:true});a=audit(g).stages[0].pass}
 else throw Error("unknown vector");
 if(typeof c.expected==="object"){for(const [k,val] of Object.entries(c.expected))eq(a[k],val,c.id+" "+k)}else eq(a,c.expected,c.id);results.push({id:c.id,actual:a});
 }
 assert(actual.accepted===12&&actual.linked_episodes===10,"epoch58 episode counts");eq(actual.stages[0].linked,116.431542,"stage linked");eq(actual.stages[0].world,122.5492,"stage world");eq(actual.endLinked,117.156503,"end linked");eq(actual.stages[0].pass,false,"runtime HOLD");eq(actual.footprint.map(x=>x.inside),[6,3],"center distribution");eq(diagnosis.prior_passes,["sheet_cardboard","sheet_plastic"],"prior sheet coverage");assert(sheet.every(x=>x.contacts.length===1&&x.contacts[0]==="sheet_plastic"&&x.passes.length===0),"current sheet coverage");eq(diagnosis.vehicle.current.contact_side_R,false,"right current");eq(diagnosis.vehicle.prior.contact_side_R,true,"right prior");
 return {status:"PASS_REFERENCE_ONLY",cases:results.length,actual,diagnosis,results};
};
