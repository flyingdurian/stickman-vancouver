// Standalone engine-neutral reference. Node >=18, no deps.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
function run(cfg,speech,vec,depProfiles,depTiers){
const A=(v,m)=>{if(!v)throw Error(m)},eq=(a,b,m)=>A(JSON.stringify(a)===JSON.stringify(b),m+": got "+JSON.stringify(a)+" expected "+JSON.stringify(b)),clone=x=>JSON.parse(JSON.stringify(x)),next=x=>(Math.imul(x,1664525)+1013904223)>>>0,cmp=(a,b)=>a<b?-1:a>b?1:0;
const archetype=id=>cfg.archetypes.find(a=>a.id===id);
if(depProfiles)for(const a of cfg.archetypes)A(depProfiles.includes(a.profile_id),"missing SIM-001/002 profile");
if(depTiers)for(const a of cfg.archetypes)A(depTiers[a.tier]?.profile===true,"invalid SIM-003 tier");
eq(cfg.emotions.length,6,"six emotions");eq(Object.keys(speech.templates),cfg.emotions,"speech emotion keys");for(const group of Object.values(speech.templates)){A(group.length>=3,"speech variety");for(const line of group)A(line.length<=cfg.speech.max_chars,"bubble length")}
function simulate(c){
const a=archetype(c.initial.archetype),mode=c.initial.mode||"progression",state={seq:0,time:-1,target:null,expires:0,lastSeen:null,telegraph:null,cooldown:0,terminal:false,completed:false,emotion:"neutral"},logs=[];
for(const x of c.initial.steps){let intent="none",completion=false,rejected=false;
if(x.seq<=state.seq||x.t<state.time){rejected=true;logs.push({intent,completion,rejected,target:state.target,emotion:state.emotion,terminal:state.terminal});continue}
state.seq=x.seq;state.time=x.t;
if(x.reset){state.target=null;state.telegraph=null;state.lastSeen=null;state.cooldown=0;state.emotion=state.terminal?"neutral":"relieved";/* reset is not a new encounter or a revival */}
else if(state.terminal||x.physical==="terminal"||x.health_zero===true){state.terminal=true;state.target=null;state.telegraph=null;state.emotion="neutral";if(a&&mode==="progression"&&x.completion_confirmed===true&&!state.completed){state.completed=true;completion=true}}
else{
 const contact=x.contact;
 if(contact?.confirmed&&contact?.perceived&&typeof contact.source==="string"&&contact.source){
  if(a){if(state.target!==contact.source)state.telegraph=null;state.target=contact.source;state.expires=x.t+a.retaliation_ms;state.lastSeen=x.t;state.emotion="angry"}
  else state.emotion="fearful";
 }
 const ready=x.physical==="ready"&&x.safe===true;
 const sees=state.target!==null&&x.visible===true&&(x.perceived_target||"player.fixture")===state.target;
 if(!ready){state.telegraph=null;state.emotion=x.physical==="recovering"&&state.target?"determined":x.physical==="ragdoll"||x.physical==="stagger"?"startled":state.emotion}
 else if(a&&state.target){
  if(sees)state.lastSeen=x.t;
  if(x.disengage||x.t>=state.expires||x.home_distance_m>a.return_m||x.t-state.lastSeen>=a.lost_target_ms){state.target=null;state.telegraph=null;state.emotion="relieved";intent="disengage"}
  else{
   state.emotion="determined";
   const canCounter=sees&&x.path_clear&&x.range_m>=0&&x.range_m<=3&&x.stamina>=a.min_stamina&&x.t>=state.cooldown;
   if(!canCounter){state.telegraph=null;if(sees&&x.path_clear&&x.range_m>3&&x.range_m<=a.pursuit_m&&x.stamina>=a.min_stamina)intent="pursue"}
   else if(!state.telegraph){state.telegraph={target:state.target,at:x.t};intent="telegraph"}
   else if(state.telegraph.target===state.target&&x.t-state.telegraph.at>=a.telegraph_ms){intent="counterattack";state.telegraph=null;state.cooldown=x.t+a.counter_cooldown_ms}
  }
 }
}
const output={intent,completion,rejected,target:state.target,emotion:state.emotion,terminal:state.terminal};
A(Object.keys(output).every(k=>["intent","completion","rejected","target","emotion","terminal"].includes(k)),"no physics fields");
if(x.physical!=="ready"||!x.safe||state.terminal)A(!["counterattack","telegraph","pursue"].includes(intent),"incapacitated action");
if(!a)A(!completion&&state.target===null,"civilian aggression");logs.push(output);
}
return {intents:logs.map(l=>l.intent),targets:logs.map(l=>l.target),emotions:logs.map(l=>l.emotion),terminal:logs.map(l=>l.terminal),rejected:logs.map(l=>l.rejected),completions:logs.filter(l=>l.completion).length};
}
function spawn(seed,s){const roll=(next(seed)>>>16)%100,keys=s.enabled?cfg.encounters.keys.slice(0,Math.max(0,Math.min(cfg.encounters.max_core,s.capacity))):[];if(s.enabled&&s.rare_enabled&&s.capacity>=3&&roll<cfg.encounters.rare_pct)keys.push(cfg.encounters.keys[2]);return {roll,keys,rare_count:keys.filter(x=>x===cfg.encounters.keys[2]).length,eligible:s.mode==="progression"&&keys.length>0,instances:keys.map(k=>({key:k,encounter_instance_id:"fixture."+s.world+"."+s.cycle+"."+k,tier:"persistent"}))}}
function profile(seed,s,emotion){let x=seed;const draw=arr=>{x=next(x);return arr[(x>>>16)%arr.length]};return {identity:s.identity,fictional:true,alias:draw(cfg.profile.prefixes)+" "+draw(cfg.profile.suffixes),archetype:s.archetype||"civilian",trait:draw(cfg.profile.traits),pastime:draw(cfg.profile.pastimes),emotion}}
function bubbles(c){let seed=c.seed,last=-Infinity,prev={},out=[];for(const x of c.initial.steps){const ok=x.cue&&x.visible!==false&&(x.range??0)<=cfg.speech.near_m&&(x.physical||"ready")==="ready"&&x.t-last>=cfg.speech.cooldown_ms;let line=null;if(ok){const arr=speech.templates[x.emotion];seed=next(seed);let i=(seed>>>16)%arr.length;if(i===prev[x.emotion])i=(i+1)%arr.length;prev[x.emotion]=i;line=arr[i];last=x.t;A(line.length<=cfg.speech.max_chars,"line too long")}out.push({emotion:x.emotion,line})}const by={};let no_repeat=true;for(const o of out)if(o.line){if(by[o.emotion]===o.line)no_repeat=false;by[o.emotion]=o.line}return {emitted:out.map(x=>!!x.line),no_repeat,lines:out.map(x=>x.line)}}
function cap(s){return [...s.candidates].filter(x=>x.emotion!=="terminal").sort((a,b)=>cfg.speech.priority.indexOf(a.emotion)-cfg.speech.priority.indexOf(b.emotion)||cmp(a.id,b.id)).slice(0,3).map(x=>x.id)}
let checks=0,meta=0;const detail=[];
for(const c of vec.cases){let a;
if(c.kind==="behavior"){a=simulate(c);eq(simulate(clone(c)),a,c.id+" replay");meta++;A(a.completions<=1,"completion cap");for(const e of a.emotions)A(cfg.emotions.includes(e),"emotion");}
if(c.kind==="spawn"){a=spawn(c.seed,c.initial);eq(spawn(c.seed,clone(c.initial)),a,"spawn replay");meta++;A(a.keys.length<=c.initial.capacity&&a.rare_count<=1,"spawn cap");eq(new Set(a.instances.map(x=>x.encounter_instance_id)).size,a.instances.length,"unique instance");const other=spawn(c.seed,{...c.initial,cycle:c.initial.cycle+1});A(other.instances.every(x=>!a.instances.some(y=>y.encounter_instance_id===x.encounter_instance_id)),"new cycle identity");meta++;}
if(c.kind==="profile"){const x=profile(c.seed,c.initial,"neutral"),y=profile(c.seed,c.initial,"angry");const {emotion:e,...p}=x,{emotion:f,...q}=y;a={stable:JSON.stringify(profile(c.seed,c.initial,"neutral"))===JSON.stringify(x),fictional:x.fictional,emotion_changes_only:JSON.stringify(p)===JSON.stringify(q),example:x};eq(Object.keys(x).sort(),["alias","archetype","emotion","fictional","identity","pastime","trait"],"profile whitelist");meta++;}
if(c.kind==="speech"){a=bubbles(c);eq(bubbles(clone(c)),a,"speech replay");meta++;}
if(c.kind==="speech_cap"){a={ids:cap(c.initial)};eq(cap({candidates:[...c.initial.candidates].reverse()}),a.ids,"speech order independent");meta++;}
for(const [k,v] of Object.entries(c.expected)){eq(a[k],v,c.id+" "+k);checks++}detail.push({id:c.id,result:"PASS",actual:a});
}
const rare=Array.from({length:10000},(_,i)=>spawn(i,{enabled:true,capacity:3,rare_enabled:true,mode:"progression",world:"fixture",cycle:1}).rare_count).reduce((a,b)=>a+b,0);A(rare>=800&&rare<=1200,"rare roll sanity");meta++;
return {result:"PASS",cases:vec.cases.length,expected_fields:checks,metamorphic_checks:meta,rare_seed_sweep:{seeds:10000,rare_count:rare,rate_pct:rare/100},dependency_profile_ids_verified:!!depProfiles,dependency_tiers_verified:!!depTiers,detail};
}
const load=n=>JSON.parse(fs.readFileSync(path.join(__dirname,n),'utf8'));
const dep1=path.resolve(__dirname,'../../personality_profiles.json'),dep2=path.resolve(__dirname,'../../sim003/v0.1.0/crowd_tiers.json');
const profiles=fs.existsSync(dep1)?JSON.parse(fs.readFileSync(dep1,'utf8')).profiles.map(p=>p.id):null,tiers=fs.existsSync(dep2)?JSON.parse(fs.readFileSync(dep2,'utf8')).tiers:null;
const report=run(load('opponent_archetypes.json'),load('speech_templates.json'),load('scenario_vectors.json'),profiles,tiers);
for(const line of fs.readFileSync(path.join(__dirname,'SHA256SUMS'),'utf8').trim().split('\n')){const [hash,name]=line.split('  ');if(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex')!==hash)throw Error('Checksum mismatch '+name)}
console.log(JSON.stringify(report,null,2));if(!profiles||!tiers)console.error('Open upstream SIM PR(s) not installed: dependency join partially skipped.');
