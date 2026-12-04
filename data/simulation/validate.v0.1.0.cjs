// Standalone reference evaluator, not runtime. Node.js >=18; no dependencies.
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto');
function run(p1,e1,p2,e2){
 const eq=(a,b,msg)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(msg+": "+JSON.stringify(a)+" != "+JSON.stringify(b))};
 const ok=(v,msg)=>{if(!v)throw Error(msg)};
 const next=s=>(Math.imul(s,1664525)+1013904223)>>>0;
 const validMemory=(m,t)=>m&&m.observed_at_s<=t&&t<m.expires_at_s&&!m.reported&&m.confidence>=60;
 const seen=(p,s)=>s.line_of_sight&&s.in_fov&&s.distance_m<=p.perception_range_m;
 const choose=(c)=>{
 const s=c.initial,p=p1.profiles.find(x=>x.id===s.profile_id),q=p2.profiles.find(x=>x.profile_id===p.id),rules=p2.rules;
 const reaction_delay_ms=p.reaction_delay_ms+next(c.seed)%101;
 const eligible=new Map();
 const offer=(a,bonus=0)=>{if(s.stamina>=rules.stamina_min[a])eligible.set(a,q.weights[a]+bonus)};
 if(s.elapsed_ms>=reaction_delay_ms){
 if(validMemory(s.memory,s.now_s))offer("report",rules.score_modifiers.report);
 if(!s.deescalated&&seen(p,s)){
 if(s.threat==="self"){offer("guard");offer("dodge",s.urgency>=80?40:0);offer("retreat",s.stamina<20?25:0);offer("flee")}
 if(s.threat==="other"){if(s.relationship>=60&&s.urgency<80)offer("help",15);if(!s.memory)offer("witness");if(s.urgency>=80){offer("retreat",s.stamina<20?25:0);offer("flee")}}
 }}
 let action="continue_schedule", best=q.min_utility-1;
 for(const a of rules.actions){if(eligible.has(a)&&eligible.get(a)>best){action=a;best=eligible.get(a)}}
 return {action,reaction_delay_ms,stamina_delta:0};
 };
 const eventEval=c=>{
 const s=c.initial,events=[...new Map(s.events.map(x=>[x.event_id,x])).values()];
 const e=events[0],incident=["character.hit","vehicle.theft","traffic.collision"].includes(e.type);
 const seenObservers=new Set(),reports=[];
 for(const o of s.observations){if(incident&&o.visible&&o.reported&&o.confidence>=60&&e.sim_time_s<=o.observed_at_s&&o.observed_at_s<=s.now_s&&s.now_s<o.expires_at_s&&!seenObservers.has(o.observer_id)){seenObservers.add(o.observer_id);reports.push(o)}}
 const claims=new Set(reports.map(o=>o.observed_actor_id).filter(x=>x!==null));
 const only=claims.size===1?[...claims][0]:null;
 const suspect=only&&reports.filter(o=>o.observed_actor_id===only&&o.confidence>=70).length>=2?only:null;
 const live=s.now_s-e.sim_time_s<120, rain=e.type==="weather.changed"&&e.payload.weather==="rain",coll=e.type==="traffic.collision";
 return {dispatch_count:reports.length?1:0,suspect_id:suspect,news_count:(e.type==="weather.changed"||incident&&s.public_confirmation)?1:0,traffic_speed_pct:live&&rain?80:live&&coll?90:100,caution_delta:live&&rain?15:live&&coll?10:0,accepted_reports:reports.length,unique_events:events.length};
 };
 const bounds=(value,pair,msg)=>ok(value>=pair[0]&&value<=pair[1],msg);
 eq(p1.profiles.length,12,"profile count");eq(new Set(p1.profiles.map(p=>p.id)).size,12,"unique profile ids");eq(new Set(p1.profiles.map(p=>p.seed)).size,12,"unique seeds");
 for(const p of p1.profiles){ok(p2.profiles.some(q=>q.profile_id===p.id),"profile join");ok(Object.values(p.traits).every(v=>Number.isInteger(v)&&v>=0&&v<=100),"trait bounds");ok(p1.schedules.some(q=>q.id===p.schedule_id),"schedule ref")}
 for(const q of p1.schedules){for(let m=0;m<1440;m++)eq(q.intervals.filter(i=>i.start_min<=m&&m<i.end_min).length,1,"schedule partition")}
 for(const c of p1.test_vectors){const p=p1.profiles.find(p=>p.id===c.initial.profile_id),m=((c.initial.minute_of_day%1440)+1440)%1440,i=p1.schedules.find(q=>q.id===p.schedule_id).intervals.find(i=>i.start_min<=m&&m<i.end_min);eq(i.activity,c.expected.activity,c.id);eq(i.zone,c.expected.zone,c.id);bounds(m,[c.bounds.minute_min,c.bounds.minute_max],c.id);if(c.expected.next_seed!==undefined)eq(next(c.seed),c.expected.next_seed,c.id)}
 for(const c of e1.cases){for(const e of c.initial.events){eq(Object.keys(e).sort(),["event_id","type","sim_time_s","position_m","actor_ids","subject_ids","payload","schema_version"].sort(),"envelope");eq(e.schema_version,"0.3","event schema");ok(e.position_m.length===3&&e.position_m.every(Number.isFinite),"position")}
 const a=eventEval(c);eq(a,c.expected,c.id);eq(eventEval(c),a,c.id+" repeat");for(const [k,b] of Object.entries(c.bounds))bounds(a[k],b,c.id+" "+k);
 if(a.accepted_reports===0)eq(a.dispatch_count,0,c.id+" no witness");if(a.accepted_reports<2)eq(a.suspect_id,null,c.id+" no corroboration");if(c.id==="contradictory")eq(a.suspect_id,null,c.id+" conflict");}
 for(const c of e2.cases){const a=choose(c);eq(a.action,c.expected.action,c.id);eq(choose(c),a,c.id+" repeat");for(const [k,b] of Object.entries(c.bounds))bounds(a[k],b,c.id+" "+k);for(const n of c.negative_checks)if(n.startsWith("not "))ok(a.action!==n.slice(4),c.id+" "+n);eq(a.stamina_delta,0,c.id+" no action-side stamina spend");}
 // Metamorphic checks: true actor must never leak into suspect determination.
 const c=e1.cases.find(x=>x.id==="corroborated");const changed=JSON.parse(JSON.stringify(c));changed.initial.events[0].actor_ids=["different.ground.truth"];eq(eventEval(changed),eventEval(c),"ground truth isolation");
 // Same input seeds replay; changing seed can change jitter but not the profile or action gate rules.
 const a=e2.cases[0];ok(choose(a).reaction_delay_ms!==choose({...a,seed:2}).reaction_delay_ms,"seed sensitivity");
 return {profile_count:p1.profiles.length,schedule_minutes_checked:2880,sim001_profile_vectors:p1.test_vectors.length,sim001_event_vectors:e1.cases.length,sim002_decision_vectors:e2.cases.length,metamorphic_checks:2,result:"PASS",scope:"engine-neutral reference fixtures only"};
}
const load=n=>JSON.parse(fs.readFileSync(path.join(__dirname,n),'utf8'));
const result=run(load('personality_profiles.json'),load('event_scenarios.json'),load('sim002_profiles.v0.1.0.json'),load('sim002_scenarios.v0.1.0.json'));
for(const line of fs.readFileSync(path.join(__dirname,'SHA256SUMS'),'utf8').trim().split('\n')){const [hash,name]=line.split('  ');if(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex')!==hash)throw Error('Checksum mismatch: '+name)}
console.log(JSON.stringify(result,null,2));
