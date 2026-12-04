// Standalone reference evaluator, not engine. Node >=18, no dependencies.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
function run(cfg,vec,depIds){
 const A=(v,m)=>{if(!v)throw Error(m)},eq=(a,b,m)=>A(JSON.stringify(a)===JSON.stringify(b),m+": got "+JSON.stringify(a)+" expected "+JSON.stringify(b)),clone=x=>JSON.parse(JSON.stringify(x)),cmp=(a,b)=>a<b?-1:a>b?1:0,next=x=>(Math.imul(x,1664525)+1013904223)>>>0,L=cfg.limits,tiers=cfg.tier_order;
 const id=i=>"crowd."+String(i).padStart(3,"0"),idx=s=>Number(s.split(".").at(-1)),counts=x=>tiers.map(t=>x.filter(a=>a.tier===t).length);
 if(depIds)eq(cfg.dependencies.profile_ids,depIds,"profile join");
 function spawn(c){
  const p=cfg.presets[c.preset],g=new Map(),x=[];
  for(let i=0;i<p.reduce((a,b)=>a+b,0);i++){
   const group=Math.floor(i/cfg.spawn.group_size);
   if(!g.has(group)){let s=next((c.seed^Math.imul(group+1,2654435761))>>>0);const attend=s%100<cfg.spawn.attendance_pct;s=next(s);g.set(group,{attend,route:cfg.spawn.routes[s%cfg.spawn.routes.length],event_route:cfg.spawn.event_routes[s%cfg.spawn.event_routes.length]})}
   const seed=next((c.seed^Math.imul(i+1,2246822519))>>>0),tier=i<p[0]?"persistent":i<p[0]+p[1]?"reactive":"ambient";
   x.push({id:id(i),i,tier,group,seed,...g.get(group),profile:tier==="ambient"?null:cfg.dependencies.profile_ids[seed%cfg.dependencies.profile_ids.length],d:20,since:0,busy:false,memory_until:0,relationship:0,memory:[]});
  }return x;
 }
 function step(x,p,now){
  const demoted=[],promoted=[];
  for(const a of x.filter(a=>a.tier==="reactive"&&a.d>=L.exit_m&&now-a.since>=L.dwell_s&&!a.busy&&a.memory_until<=now).sort((a,b)=>b.d-a.d||cmp(a.id,b.id)).slice(0,L.demotions)){a.tier="ambient";a.since=now;demoted.push(a.i)}
  for(const a of x.filter(a=>a.tier==="ambient"&&a.d<=L.enter_m&&now-a.since>=L.dwell_s).sort((a,b)=>a.d-b.d||cmp(a.id,b.id)).slice(0,Math.min(L.promotions,p[1]-counts(x)[1]))){a.tier="reactive";a.since=now;a.profile??=cfg.dependencies.profile_ids[a.seed%cfg.dependencies.profile_ids.length];promoted.push(a.i)}
  A(counts(x)[0]===p[0]&&counts(x)[1]<=p[1],"tier budget");return {counts:counts(x),promotions:promoted.length,demotions:demoted.length,promoted,demoted};
 }
 function expand(s){
  const events=clone(s.events||[]),obs=clone(s.observations||[]);
  if(s.generate){const g=s.generate;for(let i=0;i<g.unique;i++){const key="e"+String(i).padStart(3,"0");events.push({id:key,type:i===0?"traffic.collision":"character.hit",subject:i%250,zone:i===0?"festival_route":null});if(i<g.observed_events)for(let j=0;j<g.observers_per_event;j++)obs.push({event:key,observer:(i*3+j)%20,range:3,los:true,fov:true,confidence:80})}events.push(...clone(events.slice(0,g.duplicates)))}
  return {events:events.map(e=>({event_id:e.id,type:e.type,sim_time_s:s.now,position_m:[0,0,0],actor_ids:["fixture.ground_truth"],subject_ids:e.subject==null?[]:[id(e.subject)],payload:e.zone?{zone:e.zone}:{},schema_version:"0.3"})),obs};
 }
 function aggregate(x,events,obs,now,ledger={},traffic={}){
  const byId=new Map(x.map(a=>[a.id,a])),seen=Object.fromEntries(Object.entries(ledger).filter(([,t])=>now-t<L.ledger_ttl_s)),zones=Object.fromEntries(Object.entries(traffic).filter(([,t])=>t>now));
  const accepted=[],batch=new Set();let duplicates=0,overflow=0,ledger_rejected=0,ledgerSize=Object.keys(seen).length;
  for(const e of [...events].sort((a,b)=>a.sim_time_s-b.sim_time_s||cmp(a.event_id,b.event_id)||cmp(JSON.stringify(a),JSON.stringify(b)))){
   A(e.schema_version==="0.3"&&e.position_m.length===3,"v0.3 envelope");
   if(Object.hasOwn(seen,e.event_id)||batch.has(e.event_id)){duplicates++;continue}batch.add(e.event_id);
   if(ledgerSize>=L.ledger){ledger_rejected++;continue}seen[e.event_id]=now;ledgerSize++;
   if(accepted.length>=L.event_summaries){overflow++;continue}accepted.push(e);
  }
  const byEvent=new Map();for(const o of obs){if(!byEvent.has(o.event))byEvent.set(o.event,[]);byEvent.get(o.event).push(o)}
  const choices=new Map(),reports=[],rank={panic:0,avoid:1};
  function offer(actor,intent){if(!choices.has(actor)||rank[intent]<rank[choices.get(actor)])choices.set(actor,intent)}
  for(const e of accepted){
   if(e.type==="traffic.collision"&&e.payload.zone&&(Object.hasOwn(zones,e.payload.zone)||Object.keys(zones).length<L.traffic_zones))zones[e.payload.zone]=now+L.traffic_ttl_s;
   if(!["character.hit","character.downed","traffic.collision"].includes(e.type))continue;
   for(const subject of e.subject_ids){const a=byId.get(subject);if(a)offer(a.id,a.tier==="ambient"?"avoid":"panic")}
   const local=(byEvent.get(e.event_id)||[]).filter(o=>byId.has(id(o.observer))&&o.los&&o.fov&&o.range>=0&&o.range<=L.range_m).sort((a,b)=>a.observer-b.observer||b.confidence-a.confidence||cmp(JSON.stringify(a),JSON.stringify(b)));
   const used=new Set();let per=0;
   for(const o of local){if(used.has(o.observer))continue;used.add(o.observer);const a=byId.get(id(o.observer));offer(a.id,"avoid");
    // Explicit capture tier required in production; fixture defaults to the current tier for same-step observations only.
    if(!cfg.tiers[a.tier].witness||!cfg.tiers[o.capture||a.tier]?.witness||o.confidence<L.confidence||per>=L.witness_per_event||reports.length>=L.witness_reports)continue;
    reports.push({event_id:e.event_id,observer_id:a.id,observed_actor_id:o.claim??null,confidence:o.confidence});per++;
   }
  }
  const intents=[...choices].sort((a,b)=>rank[a[1]]-rank[b[1]]||cmp(a[0],b[0])).slice(0,L.local_intents).map(([actor_id,intent])=>({actor_id,intent}));
  return {summary:{processed:accepted.length,duplicates,overflow,ledger_rejected,intents:intents.length,reports:reports.length,panic:intents.filter(i=>i.intent==="panic").map(i=>idx(i.actor_id)),avoid:intents.filter(i=>i.intent==="avoid").map(i=>idx(i.actor_id)),reporters:reports.map(w=>idx(w.observer_id)),claims:reports.map(w=>w.observed_actor_id),zones:Object.keys(zones).length},intents,reports,ledger:seen,traffic:zones};
 }
 let fields=0,meta=0;const detail=[];
 for(const c of vec.cases){const p=cfg.presets[c.preset],s=c.initial,x=spawn(c);let a={};
  eq(counts(x),p,c.id+" counts");eq(new Set(x.map(y=>y.id)).size,x.length,c.id+" identity");
  for(const y of x){if(y.tier==="ambient")eq(y.profile,null,"ambient profile");const g=x[y.group*cfg.spawn.group_size];eq([y.route,y.attend,y.event_route],[g.route,g.attend,g.event_route],"group coherence")}
  eq(spawn(c),x,c.id+" deterministic spawn");meta++;
  if(s.kind==="spawn"){a={counts:counts(x),total:x.length};A(JSON.stringify(spawn({...c,seed:c.seed+1}))!==JSON.stringify(x),"seed sensitivity");meta++}
  if(s.kind==="tiers"){for(const q of s.ranges||[])for(let i=q.start;i<q.start+q.n;i++)x[i].d=q.d;for(const q of s.patches||[]){const {i,...patch}=q;Object.assign(x[i],patch)}const reverse=clone(x).reverse();a=step(x,p,s.now);eq(step(reverse,p,s.now),a,"tier permutation");meta++}
  if(s.kind==="identity"){const r=x[p[0]],amb=x[p[0]+p[1]],pers=x[0];pers.relationship=73;pers.memory=[{event_id:"fixture.memory",confidence:80}];const saved=clone(pers),orig=clone(r);r.d=40;amb.d=1;step(x,p,10);eq(r.tier,"ambient","demoted");eq(amb.tier,"reactive","promoted");const restored=clone(x),rr=restored[r.i],aa=restored[amb.i];rr.d=1;aa.d=40;step(restored,p,20);eq(rr.tier,"reactive","repromoted");a={counts:counts(restored),identity_preserved:["id","seed","route","group","profile"].every(k=>rr[k]===orig[k]),persistent_state_preserved:JSON.stringify(restored[0])===JSON.stringify(saved)}}
  if(s.kind==="festival"){const active=s.times.map(t=>t>=s.start&&t<s.start+cfg.festival.duration_s),routes=active.map(b=>x.map(y=>b&&y.attend?y.event_route:y.route));A(x.some(y=>y.attend)&&x.some(y=>!y.attend),"attendance diversity");a={active,traffic:active.map(b=>b?"yield":"normal"),route_reset:JSON.stringify(routes.at(-1))===JSON.stringify(x.map(y=>y.route))}}
  if(s.kind==="events"){const {events,obs}=expand(s),r=aggregate(x,events,obs,s.now);a=r.summary;const rev=aggregate(x,clone(events).reverse(),clone(obs).reverse(),s.now);eq(rev.summary,a,"event permutation");eq(rev.intents,r.intents,"intent permutation");eq(rev.reports,r.reports,"witness permutation");meta++;
   eq(new Set(r.intents.map(i=>i.actor_id)).size,r.intents.length,"unique intent");for(const i of r.intents)eq(Object.keys(i).sort(),["actor_id","intent"],"no physics fields");for(const w of r.reports){A(x[idx(w.observer_id)].tier!=="ambient","ambient report");A(w.observed_actor_id!=="fixture.ground_truth","truth leak");A(w.confidence>=L.confidence,"confidence")}
   const replay=aggregate(x,events,obs,s.now+1,r.ledger,r.traffic);eq([replay.summary.processed,replay.summary.intents,replay.summary.reports],[0,0,0],"replay");meta++;A(Object.keys(r.ledger).length<=L.ledger,"bounded ledger")}
  if(s.kind==="recovery")a={resume:s.states.filter(y=>y.safe&&s.now-y.last>=L.recovery_s).map(y=>y.i)};
  if(s.kind==="replay"){const {events}=expand({now:10,events:[{id:"replay",type:"traffic.collision",zone:"market_walk"}]});const f=aggregate(x,events,[],10),r=aggregate(x,events,[],11,f.ledger,f.traffic),e=aggregate(x,[],[],130,r.ledger,r.traffic);a={first:f.summary.processed,replay:r.summary.processed,duplicates:r.summary.duplicates,ledger_after_expiry:Object.keys(e.ledger).length,zones:e.summary.zones}}
  if(s.kind==="ledger"){const ledger=Object.fromEntries(Array.from({length:L.ledger},(_,i)=>["old."+i,9])),{events}=expand({now:10,events:[{id:"new",type:"character.hit",subject:8}]});const r=aggregate(x,events,[],10,ledger);a={processed:r.summary.processed,ledger_rejected:r.summary.ledger_rejected,ledger_size:Object.keys(r.ledger).length}}
  for(const [k,v] of Object.entries(c.expected)){eq(a[k],v,c.id+" "+k);fields++}
  for(const [k,b] of Object.entries(c.bounds)){const n=k==="total"?x.length:a[k];if(n!==undefined)A(n>=b[0]&&n<=b[1],c.id+" bound "+k)}
  detail.push({id:c.id,result:"PASS",actual:a});
 }return {result:"PASS",cases:vec.cases.length,expected_field_checks:fields,metamorphic_checks:meta,dependency_ids_verified:!!depIds,scope:"reference data only",detail};
}
const load=n=>JSON.parse(fs.readFileSync(path.join(__dirname,n),'utf8'));
const dep=path.resolve(__dirname,'../../personality_profiles.json');
const ids=fs.existsSync(dep)?JSON.parse(fs.readFileSync(dep,'utf8')).profiles.map(p=>p.id):null;
const report=run(load('crowd_tiers.json'),load('event_vectors.json'),ids);
for(const line of fs.readFileSync(path.join(__dirname,'SHA256SUMS'),'utf8').trim().split('\n')){const [hash,name]=line.split('  ');if(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex')!==hash)throw Error('Checksum mismatch: '+name)}
console.log(JSON.stringify(report,null,2));if(!ids)console.error('SIM-002 #11 not installed; profile join skipped locally.');
