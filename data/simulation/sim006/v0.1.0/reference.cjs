module.exports=function run(cfg,vec,old,gp,g4){
 const A=(v,m)=>{if(!v)throw Error(m)},eq=(a,b,m)=>A(JSON.stringify(a)===JSON.stringify(b),m+" got "+JSON.stringify(a)+" expected "+JSON.stringify(b)),clone=x=>JSON.parse(JSON.stringify(x)),cmp=(a,b)=>a<b?-1:a>b?1:0,next=s=>(Math.imul(s,1664525)+1013904223)>>>0,L=cfg.limits;
 eq(cfg.encounter_mapping,old.encounter_mapping,"encounter mapping");for(const k of gp.keys)A(cfg.action_ids.includes(k),"GP key "+k);for(const k of gp.evade.keys)A(cfg.defense_ids.includes(k),"GP evade "+k);if(g4){eq(cfg.action_ids,g4.keys,"GP004 exact keys");eq(L.max_root_step_m,g4.motion.root_step_max_mm/1000,"root cap");eq(L.max_root_lateral_m,g4.motion.root_lateral_max_mm/1000,"lateral cap");eq(L.brake_decel_hint_mps2,g4.motion.brake_mmps2/1000,"brake units");A(L.plant_speed_mps<=g4.motion.plant_speed_max_mmps/1000,"plant speed");for(const q of Object.values(cfg.tier_overrides))A(q.plant_ms>=g4.motion.plant_dwell_ms,"plant dwell");A(g4.policy.no_parry_combo_gate&&g4.parry.optional,"optional parry");eq(g4.tool.id,gp.tool.id,"Paddle identity");}
 const base=id=>id.startsWith("high_kick")?"high":id.startsWith("grounded")?"grounded":id.split("_")[0],limb=id=>(["kick","high"].includes(base(id))||id.startsWith("grounded_foot")||/^grounded_[LR]$/.test(id)?"leg_":"arm_")+id.slice(-1);
 function simulate(c){
 const p=old.tiers[c.tier],q=cfg.tier_overrides[c.tier],s={seed:c.seed,seq:-1,t:-1,terminal:false,target:null,plant:null,lastPlant:null,pending:null,committed:null,exposeUntil:0,next:0,obs:[],seen:new Map(),attempted:new Set(),defenses:[],feints:[],high:[]},trace=[];
 const roll=()=>{s.seed=next(s.seed);return (s.seed>>>16)%100};
 const resetPlant=()=>{s.plant=null;s.lastPlant=null};
 for(const x of c.steps){
 const o={intent:"hold",action_id:null,request_id:null,motion_input_allowed:true,turn_allowed:true,ordinary_opening:false,counter:false,terminal:s.terminal,target:x.target??null,rejected:false,patterns:0,defense_chance:0,defense_tokens_used:0,reason:"idle"};
 const emit=(intent,reason)=>{o.intent=intent;o.reason=reason};
 const freeze=reason=>{o.motion_input_allowed=false;o.turn_allowed=false;o.reason=reason;resetPlant()};
 const output=()=>{trace.push(o)};
 if(x.seq<=s.seq||x.t<s.t){o.rejected=true;o.motion_input_allowed=false;o.turn_allowed=false;o.reason="stale";output();continue}
 s.seq=x.seq;s.t=x.t;
 if(s.terminal||x.health_zero||x.physical==="terminal"){s.terminal=true;s.pending=null;s.committed=null;o.terminal=true;o.target=null;freeze("terminal");output();continue}
 if(s.target!==x.target){s.target=x.target;s.obs=[];s.attempted.clear();resetPlant()}
 for(const [id,t] of s.seen)if(x.t-t>old.limits.memory_ms){s.seen.delete(id);s.attempted.delete(id)}
 for(const v of [...x.observations].sort((a,b)=>a.t-b.t||cmp(a.id,b.id))){
  if(!["threat","completed","recovery"].includes(v.kind)||v.target!==x.target||!v.visible||v.range_m<0||v.range_m>old.limits.max_cue_range_m||v.t>x.t||x.t-v.t>old.limits.memory_ms||s.seen.has(v.id)||s.seen.size>=L.max_observations)continue;
  s.seen.set(v.id,x.t);s.obs.push({id:v.id,t:v.t,kind:v.kind,action:v.action});
 }
 s.obs=s.obs.filter(v=>x.t-v.t<=old.limits.memory_ms).slice(-L.max_observations);
 const completed=s.obs.filter(v=>v.kind==="completed"&&x.t-v.t>=p.reaction_ms).sort((a,b)=>a.t-b.t||cmp(a.id,b.id));
 for(let i=completed.length-1;i>=0&&o.patterns<old.limits.max_patterns;i--){if(!["light","light_L","light_R"].includes(completed[i].action))break;o.patterns++}
 const busy=["windup","active","recovery","evade","guard","feint"].includes(x.phase);
 const ready=x.physical==="ready"&&x.safe&&x.can_act;
 if(!ready&&!busy){s.pending=null;s.committed=null;freeze("physical_gate");output();continue}
 if(s.pending){
  if(x.t>=s.pending.deadline){s.pending=null;s.exposeUntil=Math.max(s.exposeUntil,x.t+q.extra_exposure_ms)}
  else if(x.ack?.request_id===s.pending.id){
   if(x.ack.accepted){s.committed={id:s.pending.id,high:s.pending.high,heading:s.pending.heading,end_floor:x.t+s.pending.end_ms};if(s.pending.high)s.high.push(x.t)}
   else s.exposeUntil=Math.max(s.exposeUntil,x.t+q.extra_exposure_ms);
   s.pending=null;
  }
 }
 if(busy){if(!s.committed&&x.phase!=="guard"&&x.phase!=="evade"&&x.phase!=="feint")s.committed={id:"external",high:false,heading:x.heading_mdeg,end_floor:x.t};freeze("authored_"+x.phase);o.ordinary_opening=x.phase==="recovery";if(s.committed){s.committed.last_busy=x.t;o.frozen_heading_mdeg=s.committed.heading}output();continue}
 if(s.pending){freeze("pending_ack");output();continue}
 if(s.committed){if(x.t<s.committed.end_floor){freeze("minimum_clip_commitment");o.frozen_heading_mdeg=s.committed.heading;output();continue}const extra=q.extra_exposure_ms+(s.committed.high?q.high_extra_exposure_ms:0);s.exposeUntil=Math.max(s.exposeUntil,(s.committed.last_busy!==undefined&&s.committed.last_busy>=s.committed.end_floor?x.t:s.committed.end_floor)+extra);s.committed=null}
 if(x.t<s.exposeUntil){freeze("ordinary_exposure");o.ordinary_opening=true;output();continue}
 if(!ready||x.phase!=="free"){freeze("physical_or_unknown_phase_gate");output();continue}
 if(!x.target){resetPlant();output();continue}
 if(x.t>=x.grievance_until||x.disengage){resetPlant();emit("disengage","grievance_expired");o.target=null;output();continue}
 if(!Number.isFinite(x.distance_m)||x.distance_m<0||!Number.isFinite(x.speed_mps)||x.speed_mps<0||!Number.isFinite(x.turn_error_mdeg)||!Number.isFinite(x.heading_mdeg)){freeze("invalid_snapshot");output();continue}
 if(!x.visible){resetPlant();emit("hold","no_local_visibility");output();continue}
 s.defenses=s.defenses.filter(t=>x.t-t<p.defense_window_ms);s.feints=s.feints.filter(t=>x.t-t<old.limits.feint_window_ms);s.high=s.high.filter(t=>x.t-t<L.high_window_ms);
 const facing=Math.abs(x.turn_error_mdeg)<=L.max_turn_error_mdeg;
 const due=x.t>=s.next;
 if(due)s.next=x.t+p.decision_ms;
 const cue=s.obs.find(v=>v.kind==="threat"&&!s.attempted.has(v.id)&&x.t-v.t>=p.reaction_ms&&x.t-v.t<=old.limits.observation_ttl_ms);
 if(due&&cue){
  s.attempted.add(cue.id);const chance=Math.min(old.limits.defense_chance_cap,p.defense_pct+(o.patterns>=p.pattern_threshold?p.pattern_bonus:0));o.defense_chance=chance;o.defense_tokens_used=s.defenses.length;
  const guards=x.defense_options.filter(k=>["guard_L","guard_R"].includes(k)).sort((a,b)=>(x.injury["arm_"+a.slice(-1)]||0)-(x.injury["arm_"+b.slice(-1)]||0)||cmp(a,b));
  const evades=x.defense_options.filter(k=>gp.evade.keys.includes(k)&&(k==="evade_back"?x.retreat_clear:x.lateral_clear)).sort(cmp);
  if(facing&&x.speed_mps<=L.plant_speed_mps&&x.support&&x.stamina_milli>=old.limits.min_defense_stamina*1000&&s.defenses.length<p.defense_tokens&&(guards.length||p.dodge_ms&&evades.length)&&roll()<chance){
   const dodge=p.dodge_ms&&evades.length&&(!guards.length||roll()<30);o.action_id=dodge?evades[0]:guards[0];o.request_id=c.actor_id+"."+c.epoch+"."+x.seq;emit(dodge?"dodge":"guard","delayed_visible_cue");s.defenses.push(x.t);s.exposeUntil=x.t+(dodge?p.dodge_ms:p.guard_ms)+p.defense_recovery_ms;freeze("defense_commitment");o.intent=dodge?"dodge":"guard";A(s.defenses.length<=p.defense_tokens,"defense cap");output();continue
  }
 }
 const legal=x.options.filter(v=>cfg.action_ids.includes(v.id)&&v.verified===true&&v.root_clear===true&&Number.isFinite(v.step_m)&&v.step_m>=0&&v.step_m<=L.max_root_step_m&&Number.isFinite(v.lateral_step_m)&&Math.abs(v.lateral_step_m)<=L.max_root_lateral_m&&Number.isInteger(v.reach_mm)&&v.reach_mm>0&&Number.isInteger(v.cost_milli)&&v.cost_milli>=0&&v.cost_milli<=x.stamina_milli&&Number.isInteger(v.startup_ms)&&Number.isInteger(v.end_ms)&&v.startup_ms>0&&v.end_ms>v.startup_ms&&v.end_ms<=L.max_clip_end_ms&&(base(v.id)==="grounded"?["grounded","recovering"].includes(x.target_state):x.target_state==="standing")&&(base(v.id)!=="high"||v.startup_ms>=L.high_min_startup_ms&&v.end_ms>=L.high_min_end_ms&&s.high.length<L.high_max_per_window));
 if(!legal.length){resetPlant();emit("hold","no_authorized_option");output();continue}
 const best=Math.max(...legal.map(v=>v.reach_mm/1000)),near=best*L.min_range_fraction,desired=best*q.approach_band_fraction;
 if(x.distance_m<near){resetPlant();emit(x.retreat_clear?"retreat":"hold","too_close");output();continue}
 if(!facing){resetPlant();emit(x.turn_clear?"turn":"hold","free_facing");output();continue}
 const stopping=Math.min(L.max_brake_lead_m,Math.max(0,x.speed_mps)**2/(2*L.brake_decel_hint_mps2));if(x.distance_m>desired){resetPlant();if(x.approach_clear&&x.speed_mps>L.plant_speed_mps&&x.distance_m<=desired+stopping){emit("brake","brake_before_band");o.motion_input_allowed=false;o.turn_allowed=false}else emit(x.approach_clear?"approach":"hold","outside_preferred_reach");output();continue}
 if(!x.slot){resetPlant();if(due&&x.lateral_clear&&p.circle_pct&&roll()<p.circle_pct){emit("circle","no_attack_slot");o.side=roll()<50?"left":"right"}else emit("hold","no_attack_slot");output();continue}
 if(!x.support||x.speed_mps>L.plant_speed_mps||!Number.isFinite(x.foot_drift_m)||x.foot_drift_m>L.max_foot_drift_m||x.foot_drift_m<0){resetPlant();emit("brake","await_support_and_low_speed");o.motion_input_allowed=false;o.turn_allowed=false;output();continue}
 if(s.lastPlant===null||x.t-s.lastPlant>L.max_sample_gap_ms)s.plant=x.t;s.lastPlant=x.t;
 if(x.t-s.plant<q.plant_ms){emit("plant","support_dwell");o.motion_input_allowed=false;o.turn_allowed=false;output();continue}
 const inRange=legal.filter(v=>x.distance_m<=v.reach_mm/1000-L.reach_margin_m);
 if(!inRange.length){resetPlant();emit(x.approach_clear?"approach":"hold","no_option_within_effective_reach");output();continue}
 const pick=arr=>{const keys=[...new Set(arr.map(v=>base(v.id)))].sort(cmp),weight=k=>k==="high"?q.high_weight:k==="grounded"?100:p.attack_weights[k]||0;let n=keys.length===1?0:roll()*keys.reduce((a,k)=>a+weight(k),0)/100;const k=keys.find(k=>(n-=weight(k))<0)||keys.at(-1);return arr.filter(v=>base(v.id)===k).sort((a,b)=>(x.injury[limb(a.id)]||0)-(x.injury[limb(b.id)]||0)||cmp(a.id,b.id))[0]};
 let counter=false,choice;
 const fit=inRange.filter(v=>base(v.id)!=="high"&&v.startup_ms<=Math.min(x.protected_remaining_ms||0,old.limits.protected_startup_budget_ms));
 if(fit.length&&roll()<p.counter_pct){counter=true;choice=pick(fit)}
 const recovery=s.obs.find(v=>v.kind==="recovery"&&!s.attempted.has(v.id)&&x.t-v.t>=p.reaction_ms&&x.t-v.t<=old.limits.observation_ttl_ms);
 if(!choice&&recovery){s.attempted.add(recovery.id);counter=roll()<Math.min(85,p.counter_pct+(o.patterns>=p.pattern_threshold?p.pattern_bonus:0))}
 if(!choice)choice=pick(inRange);
 if(!counter&&p.feint_pct&&inRange.length>1&&s.feints.length<old.limits.max_feints_per_window&&roll()<p.feint_pct){s.feints.push(x.t);s.exposeUntil=x.t+p.feint_ms+p.defense_recovery_ms;freeze("feint_commitment");o.intent="feint";A(s.feints.length<=old.limits.max_feints_per_window,"feint cap");output();continue}
 emit("attack","planted_authored_startup");o.action_id=choice.id;o.request_id=c.actor_id+"."+c.epoch+"."+x.seq;o.counter=counter;o.frozen_heading_mdeg=x.heading_mdeg;s.pending={id:o.request_id,deadline:x.t+L.ack_timeout_ms,high:base(choice.id)==="high",heading:x.heading_mdeg,end_ms:choice.end_ms};freeze("planted_attack_request");o.intent="attack";output();
 }
 for(let i=0;i<trace.length;i++){const o=trace[i],x=c.steps[i];if(o.intent==="attack"){A(x.safe&&x.can_act&&x.physical==="ready"&&x.phase==="free"&&x.slot&&x.visible&&x.support&&x.speed_mps<=L.plant_speed_mps&&x.foot_drift_m<=L.max_foot_drift_m&&!x.health_zero,"attack gate");A(x.options.some(v=>v.id===o.action_id&&v.verified&&v.root_clear&&v.reach_mm/1000-L.reach_margin_m>=x.distance_m),"effective reach gate");A(!o.motion_input_allowed&&!o.turn_allowed,"no glide")}if(["windup","active","recovery"].includes(x.phase)&&!o.rejected)A(o.intent==="hold"&&!o.motion_input_allowed&&!o.turn_allowed,"authored lock");A(!Object.hasOwn(o,"damage")&&!Object.hasOwn(o,"impulse")&&!Object.hasOwn(o,"position")&&!Object.hasOwn(o,"root_delta"),"no physics authority")}
 return {intents:trace.map(o=>o.intent),actions:trace.map(o=>o.action_id),motion:trace.map(o=>o.motion_input_allowed),openings:trace.map(o=>o.ordinary_opening),terminal:trace.map(o=>o.terminal),targets:trace.map(o=>o.target),counter:trace.map(o=>o.counter),patterns:trace.map(o=>o.patterns),defense_chance:trace.map(o=>o.defense_chance),defense_tokens_used:trace.map(o=>o.defense_tokens_used),rejected:trace.map(o=>o.rejected),defenses:trace.filter(o=>["guard","dodge"].includes(o.intent)).length,trace};
 }
 function group(c){let lease=null,last=null,rest=0;const owners=[],grants=[];let conflicts=0;for(const x of c.steps){const ids=[...new Set(x.eligible)].sort(cmp);if(lease&&!x.active.includes(lease.id)&&(x.t>=lease.until||!ids.includes(lease.id))){last=lease.id;lease=null;rest=x.t+old.limits.slot_rest_ms}if(x.active.length>1){conflicts++;grants.push([]);continue}if(x.active.length===1&&lease?.id!==x.active[0]){lease={id:x.active[0],until:x.t+old.limits.slot_lease_ms}}if(!lease&&x.t>=rest&&ids.length){let i=last===null?0:ids.findIndex(id=>cmp(id,last)>0);lease={id:ids[i<0?0:i],until:x.t+old.limits.slot_lease_ms};owners.push(lease.id)}grants.push(lease?[lease.id]:[])}return {owners,grants,conflicts,max_concurrent:Math.max(0,...grants.map(g=>g.length))}}
 let fields=0,meta=0;const detail=[];
 for(const c of vec.cases){let a;
 if(c.kind==="policy"){a=simulate(c);eq(simulate(clone(c)),a,c.id+" replay");const noisy=clone(c);for(const x of noisy.steps){x.player_input="J";x.future_input="K";x.target_world_position=[999,0,999];x.parry_credit=true}eq(simulate(noisy),a,c.id+" forbidden input invariance");meta+=2}
 else if(c.kind==="group"){a=group(c);eq(group({...c,steps:c.steps.map(x=>({...x,eligible:[...x.eligible].reverse()}))}),a,"group permutation");meta++}
 else{const sample=vec.cases.find(x=>x.id==="one_cue_only"),counts={};for(const tier of Object.keys(old.tiers)){let n=0;for(let seed=0;seed<1000;seed++){const x=clone(sample.steps[0]);x.t=600;x.seq=601;n+=simulate({...sample,tier,seed,steps:[x]}).defenses}counts[tier]=n;A(n>0&&n<650,"imperfect defense")}a={trials_per_tier:1000,all_imperfect:Object.values(counts).every(n=>n<1000),counts}}
 for(const [k,v] of Object.entries(c.expected)){eq(a[k],v,c.id+" "+k);fields++}detail.push({id:c.id,result:"PASS",actual:a})}
 return {result:"PASS",cases:vec.cases.length,expected_fields:fields,metamorphic_checks:meta,dependencies_verified:{sim005:true,gp003:true,gp004_draft:!!g4},detail};
};
