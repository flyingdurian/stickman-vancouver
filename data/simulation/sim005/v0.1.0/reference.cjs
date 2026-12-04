module.exports=function run(cfg,vec,gp,sim){
const A=(x,m)=>{if(!x)throw Error(m)},eq=(a,b,m)=>A(JSON.stringify(a)===JSON.stringify(b),m+": "+JSON.stringify(a)+" != "+JSON.stringify(b)),clone=x=>JSON.parse(JSON.stringify(x)),next=x=>(Math.imul(x,1664525)+1013904223)>>>0,cmp=(a,b)=>a<b?-1:a>b?1:0,L=cfg.limits;
if(gp){eq(L.protected_startup_budget_ms,gp.poise.counter_startup_budget_ms,"GP002 budget");for(const k of ["light","heavy","kick"])A(gp.actions[k],"GP action");for(const k of ["arm_L","arm_R","leg_L","leg_R"])A(gp.regions[k],"GP region")}
if(sim)eq(Object.keys(cfg.encounter_mapping),sim.archetypes.map(a=>a.id),"SIM004 mapping");
function simulate(c){
const p=cfg.tiers[c.tier],st={seed:c.seed,seq:-1,t:-1,terminal:false,target:null,plan:null,lock:0,next:0,observations:[],seen:new Map(),attempted:new Set(),defenses:[],feints:[]},out=[];
const roll=()=>{st.seed=next(st.seed);return (st.seed>>>16)%100};
for(const x of c.steps){
let o={intent:"hold",action:null,action_id:null,limb:null,counter:false,rejected:false,target:x.target??null,terminal:st.terminal,patterns:0,defense_chance:0,defense_tokens_used:0};
const emit=(intent,opt=null,counter=false)=>{o.intent=intent;o.action=opt?.key??null;o.limb=opt?.limb??null;o.action_id=opt?opt.key+"_"+opt.limb.slice(-1):null;o.counter=counter;if(intent!=="hold")o.request_id=(c.actor_id||"fixture.npc")+"."+ (c.epoch||"fixture.epoch")+"."+x.seq+"."+intent;};
if(x.seq<=st.seq||x.t<st.t){o.rejected=true;out.push(o);continue}st.seq=x.seq;st.t=x.t;
if(st.terminal||x.health_zero||x.physical==="terminal"){st.terminal=true;st.plan=null;o.terminal=true;o.target=null;out.push(o);continue}
if(st.target!==x.target){if(st.target!==null&&st.plan){st.plan=null;st.target=x.target;out.push(o);continue}st.target=x.target;st.observations=[];st.attempted.clear()}
for(const [id,t] of st.seen)if(x.t-t>L.memory_ms){st.seen.delete(id);st.attempted.delete(id)}
for(const v of [...x.observations].sort((a,b)=>a.t-b.t||cmp(a.id,b.id))){
if(!["threat","completed","recovery"].includes(v.kind)||v.target!==x.target||!v.visible||v.range<0||v.range>L.max_cue_range_m||v.t>x.t||x.t-v.t>L.memory_ms||st.seen.has(v.id)||st.seen.size>=L.max_observations)continue;
st.seen.set(v.id,x.t);st.observations.push({id:v.id,t:v.t,kind:v.kind,target:v.target,action:v.action});
}
st.observations=st.observations.filter(v=>x.t-v.t<=L.memory_ms).slice(-L.max_observations);
const completed=st.observations.filter(v=>v.kind==="completed"&&x.t-v.t>=p.reaction_ms).sort((a,b)=>a.t-b.t||cmp(a.id,b.id));const learned=[];for(let i=completed.length-1;i>=0&&learned.length<L.max_patterns;i--){if(!["light","light_L","light_R"].includes(completed[i].action))break;learned.push(completed[i])}o.patterns=learned.length;
const ready=x.physical==="ready"&&x.safe&&x.can_act;
if(!ready){st.plan=null;out.push(o);continue}
if(!x.target){st.plan=null;out.push(o);continue}
if(x.t>=x.grievance_until||x.disengage===true){st.plan=null;emit("disengage");o.target=null;out.push(o);continue}
if(x.t<st.lock){out.push(o);continue}
const front=x.facing>=L.front_dot,legal=x.options.filter(v=>["light","heavy","kick"].includes(v.key)&&((["light","heavy"].includes(v.key)&&["arm_L","arm_R"].includes(v.limb))||(v.key==="kick"&&["leg_L","leg_R"].includes(v.limb)))&&v.cost<=x.stamina&&v.reach>=x.distance&&v.startup>=0&&v.recovery>=0&&x.stamina>=L.min_attack_stamina),canAttack=x.slot&&x.visible&&x.path&&front;
if(st.plan){
const opt=legal.find(v=>v.key===st.plan.opt.key&&v.limb===st.plan.opt.limb);
if(!canAttack||!opt||x.distance<p.near_m||x.distance>p.far_m){st.plan=null;out.push(o);continue}
if(x.t>=st.plan.until){emit("attack",opt,st.plan.counter);st.lock=x.t+opt.startup+Math.max(opt.recovery,p.recovery_floor_ms);st.plan=null}
out.push(o);continue
}
if(x.t<st.next){out.push(o);continue}st.next=x.t+p.decision_ms;
if(!x.visible||!x.path){out.push(o);continue}
st.defenses=st.defenses.filter(t=>x.t-t<p.defense_window_ms);st.feints=st.feints.filter(t=>x.t-t<L.feint_window_ms);
const guardOptions=(x.defense_options||[]).filter(k=>["guard_L","guard_R"].includes(k)).sort((a,b)=>(x.injury["arm_"+a.slice(-1)]||0)-(x.injury["arm_"+b.slice(-1)]||0)||cmp(a,b));const evadeOptions=(x.defense_options||[]).filter(k=>["evade_L","evade_R","evade_back"].includes(k)).sort(cmp);const guardOk=x.guard_allowed&&guardOptions.length>0,dodgeOk=p.dodge_ms&&x.dodge_allowed&&x.lateral&&evadeOptions.length>0;const cue=st.observations.find(v=>v.kind==="threat"&&!st.attempted.has(v.id)&&x.t-v.t>=p.reaction_ms&&x.t-v.t<=L.observation_ttl_ms);
if(cue){st.attempted.add(cue.id);const chance=Math.min(L.defense_chance_cap,p.defense_pct+(learned.length>=p.pattern_threshold?p.pattern_bonus:0));o.defense_chance=chance;o.defense_tokens_used=st.defenses.length;if(front&&x.stamina>=L.min_defense_stamina&&st.defenses.length<p.defense_tokens&&(guardOk||dodgeOk)&&roll()<chance){let dodge=(!guardOk||roll()<30)&&dodgeOk;if(dodge||guardOk){emit(dodge?"dodge":"guard");o.action_id=dodge?evadeOptions[0]:guardOptions[0];o.duration_ms=dodge?p.dodge_ms:p.guard_ms;st.defenses.push(x.t);A(st.defenses.length<=p.defense_tokens,"rolling defense cap");st.lock=x.t+o.duration_ms+p.defense_recovery_ms;out.push(o);continue}}}
const pick=(arr)=>{const keys=[...new Set(arr.map(v=>v.key))].sort(cmp);if(!keys.length)return null;const sum=keys.reduce((n,k)=>n+p.attack_weights[k],0);let n=keys.length===1?0:roll()*sum/100;let k=keys.find(k=>(n-=p.attack_weights[k])<0)||keys.at(-1);return arr.filter(v=>v.key===k).sort((a,b)=>(x.injury[a.limb]||0)-(x.injury[b.limb]||0)||cmp(a.limb,b.limb))[0]};
if(canAttack&&x.protected_remaining>0){const fit=legal.filter(v=>v.startup<=Math.min(x.protected_remaining,L.protected_startup_budget_ms));if(fit.length&&roll()<p.counter_pct){const opt=pick(fit);emit("attack",opt,true);st.lock=x.t+opt.startup+Math.max(opt.recovery,p.recovery_floor_ms);out.push(o);continue}}
if(x.distance<p.near_m){if(x.retreat_clear!==false)emit("retreat");out.push(o);continue}if(x.distance>p.far_m){emit("approach");out.push(o);continue}
if(!front){emit("hold");out.push(o);continue}
if(canAttack&&legal.length){const recovery=st.observations.find(v=>v.kind==="recovery"&&!st.attempted.has(v.id)&&x.t-v.t>=p.reaction_ms&&x.t-v.t<=L.observation_ttl_ms);
let counter=false;if(recovery){st.attempted.add(recovery.id);counter=roll()<Math.min(85,p.counter_pct+(learned.length>=p.pattern_threshold?p.pattern_bonus:0))}
const opt=pick(legal);if(!counter&&p.feint_pct&&st.feints.length<L.max_feints_per_window&&legal.length>1&&roll()<p.feint_pct){emit("feint");st.feints.push(x.t);A(st.feints.length<=L.max_feints_per_window,"feint cap");st.lock=x.t+p.feint_ms+p.defense_recovery_ms}
else{emit("telegraph",opt,counter);st.plan={opt,until:x.t+p.telegraph_ms,counter}}
}else if(x.lateral&&p.circle_pct&&roll()<p.circle_pct){emit("circle");o.side=roll()<50?"left":"right"}
out.push(o)
}
for(let i=0;i<out.length;i++){const o=out[i],x=c.steps[i];if(o.intent==="attack"){A(x.safe&&x.can_act&&x.physical==="ready"&&!x.health_zero&&x.slot&&x.path&&x.visible&&x.facing>=L.front_dot,"attack authority gate");A(x.options.some(v=>v.key===o.action&&v.limb===o.limb&&v.reach>=x.distance&&v.cost<=x.stamina),"authorized action option")}if(["guard","dodge"].includes(o.intent))A(x.defense_options.includes(o.action_id),"authorized defense option");A(!Object.hasOwn(o,"damage")&&!Object.hasOwn(o,"position")&&!Object.hasOwn(o,"impulse"),"no physics outputs")}
return {intents:out.map(x=>x.intent),actions:out.map(x=>x.action),limbs:out.map(x=>x.limb),action_ids:out.map(x=>x.action_id),counter:out.map(x=>x.counter),terminal:out.map(x=>x.terminal),targets:out.map(x=>x.target),rejected:out.map(x=>x.rejected),patterns:out.map(x=>x.patterns),defense_chance:out.map(x=>x.defense_chance),defense_tokens_used:out.map(x=>x.defense_tokens_used),defenses:out.filter(x=>["guard","dodge"].includes(x.intent)).length,trace:out}
}
function group(c){let last=null,lease=null,rest=0,max=0;const owners=[],trace=[];for(const step of c.steps){const t=step.t,ids=[...new Set(step.eligible)].sort(cmp);if(lease&&(!ids.includes(lease.id)||t>=lease.until)){last=lease.id;rest=t+L.slot_rest_ms;lease=null}if(!lease&&t>=rest&&ids.length){const i=last===null?0:ids.findIndex(id=>cmp(id,last)>0);lease={id:ids[i<0?0:i],until:t+L.slot_lease_ms};owners.push(lease.id)}const grants=lease?[lease.id]:[];max=Math.max(max,grants.length);trace.push({t,grants})}return {owners,max_concurrent:max,trace}}
let fields=0,meta=0;const detail=[];
for(const c of vec.cases){let a;if(c.kind==="policy"){a=simulate(c);eq(simulate(clone(c)),a,c.id+" replay");meta++}else if(c.kind==="group"){a=group(c);eq(group({...c,steps:c.steps.map(s=>({...s,eligible:[...s.eligible].reverse()}))}),a,"group permutation");meta++}else{const byTier={};for(const tier of Object.keys(cfg.tiers)){let n=0;for(let seed=0;seed<1000;seed++){const sample=vec.cases.find(x=>x.id==="one_cue_one_attempt");const b=simulate({...sample,tier,seed,steps:[{...sample.steps[0],t:600,seq:601}]});n+=b.defenses}byTier[tier]=n;A(n>0&&n<650,"fair defense rate")}a={trials:1000,perfect_defense:false,all_tiers_have_misses:Object.values(byTier).every(n=>n<1000),byTier}}
for(const [k,v] of Object.entries(c.expected)){eq(a[k],v,c.id+" "+k);fields++}detail.push({id:c.id,actual:a,result:"PASS"})}
return {result:"PASS",cases:vec.cases.length,expected_fields:fields,metamorphic_checks:meta,dependency_gp002:!!gp,dependency_sim004:!!sim,detail};
};
