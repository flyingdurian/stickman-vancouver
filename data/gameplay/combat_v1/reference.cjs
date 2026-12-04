"use strict";
// Engine-neutral GAMEPLAY-002 reference; no runtime authority.
function clone(x){return JSON.parse(JSON.stringify(x))}

function clamp(x,l,h){return Math.max(l,Math.min(h,x))}

function key(x){return typeof x==="string"&&/^[A-Za-z0-9_.:-]{1,96}$/.test(x)}

function integer(x,l,h){return Number.isSafeInteger(x)&&x>=l&&x<=h}

function roll(seed,epoch,target,actor,action){let h=2166136261;for(const c of JSON.stringify([seed,epoch,target,actor,action]))h=Math.imul(h^c.charCodeAt(0),16777619)>>>0;h^=h>>>16;h=Math.imul(h,0x7feb352d);h^=h>>>15;h=Math.imul(h,0x846ca68b);h^=h>>>16;return (h>>>0)%10000}

function projected(c,gp,progress,detached){const p=clone(progress);for(const slot of detached)p[p.mode].equipped[slot]=null;return gp.stats(c,p)}

function make(r,c,gp,progress,opts){
 if(!key(opts.epoch)||!key(opts.id)||!Object.hasOwn(r.profiles,opts.profile)||!integer(opts.now,0,1e12)||!integer(opts.seed,0,4294967295))throw Error("bad_init");
 const b=projected(c,gp,progress,[]);if(!integer(opts.hp??b.health,1,b.health))throw Error("bad_hp");
 return {id:opts.id,epoch:opts.epoch,seed:opts.seed,profile:opts.profile,now:opts.now,hp:opts.hp??b.health,phase:"ready",phase_until:opts.now,protected_until:opts.now,poise_milli:0,injury:Object.fromEntries(Object.keys(r.regions).map(k=>[k,0])),bleed:{next:null,left:0,spent:0},detached:[],interruptions:0,seen:[],terminal:false}
}

function level(r,n){return r.injury.thresholds.filter(t=>n>=t).length}

function status(r,c,gp,progress,s){const b=projected(c,gp,progress,s.detached),left=level(r,s.injury.leg_L),right=level(r,s.injury.leg_R);return {...b,move_speed:Math.max(c.stats.move_speed.min,b.move_speed-Math.min(r.injury.leg_speed_penalty_cap,(left+right)*r.injury.leg_speed_penalty_per_level)),limp:left===0&&right===0?null:left===right?"bilateral":left>right?"leg_L":"leg_R",injury_levels:Object.fromEntries(Object.entries(s.injury).map(([k,n])=>[k,level(r,n)])),can_act:!s.terminal&&s.phase==="ready",stagger_protected:s.now<s.protected_until}}

function terminal(s){s.hp=0;s.terminal=true;s.phase="terminal";s.phase_until=s.now;s.poise_milli=0;s.bleed.next=null;s.bleed.left=0}

function advance(r,c,gp,progress,state,to){
 if(!integer(to,state.now,1e12))throw Error("invalid_time");const s=clone(state),events=[];
 if(s.terminal){s.now=to;return {state:s,events}}
 const decay=(dt)=>{s.poise_milli=Math.max(0,s.poise_milli-dt*r.poise.decay_per_ms_permille);s.now+=dt};
 while(s.now<=to&&!s.terminal){
  const phaseTime=s.phase==="ready"?Infinity:s.phase_until,bleedTime=s.bleed.next??Infinity,next=Math.min(phaseTime,bleedTime);
  if(next>to){decay(to-s.now);break}
  decay(next-s.now);
  if(bleedTime===next){const damage=Math.min(s.hp,r.injury.bleed_hp_per_tick,r.injury.bleed_max_total_hp-s.bleed.spent);s.hp-=damage;s.bleed.spent+=damage;s.bleed.left--;s.bleed.next=s.bleed.left>0&&s.bleed.spent<r.injury.bleed_max_total_hp?next+r.injury.bleed_interval_ms:null;events.push({key:"bleed",at:next,damage,visual_optional:true});if(s.hp===0){terminal(s);break}}
  if(phaseTime===next){if(s.phase==="grounded"){s.phase="recovering";s.phase_until=next+r.poise.recovery_ms}else {s.phase="ready";s.phase_until=next;s.protected_until=Math.max(s.protected_until,next+r.poise.protected_after_ms);s.interruptions=0}events.push({phase:s.phase,at:next})}
 }
 s.now=to;return {state:s,events}
}

function hit(r,c,gp,progress,state,req){
 const reject=code=>({ok:false,code,state});
 if(!req||!key(req.actor)||req.actor===state.id||!key(req.action_id)||req.epoch!==state.epoch||req.target!==state.id||!integer(req.at,state.now,1e12)||!Object.hasOwn(r.actions,req.kind)||!Object.hasOwn(r.regions,req.region)||!integer(req.guard_dot,-1000,1000)||typeof req.guard!=="boolean")return reject("invalid_request");
 if(req.contact!==true||req.active_window!==true||req.obstructed!==false||req.attacker_can_act!==true)return reject("unconfirmed_contact");
 const token=JSON.stringify([req.actor,req.action_id]);if(state.seen.includes(token))return reject("duplicate_action");
 const advanced=advance(r,c,gp,progress,state,req.at),s=advanced.state;
 if(s.terminal)return {ok:false,code:"terminal_target",state:s,events:advanced.events};
 const a=r.actions[req.kind],p=r.profiles[s.profile];
 if(!a.targets.includes(s.phase))return {ok:false,code:"invalid_target_phase",state:s,events:advanced.events};
 s.seen.push(token);
 const affinity=p.affinity[req.kind]??1000,guard=req.guard&&s.phase==="ready"&&req.guard_dot>=r.damage.guard_front_dot_permille;
 const attacker=req.attacker_stats;
 if(!attacker||!integer(attacker.strength,c.stats.strength.min,c.stats.strength.max)||!integer(attacker.power,c.stats.power.min,c.stats.power.max))return reject("invalid_attacker_stats");
 const b=status(r,c,gp,progress,s),ticket=roll(s.seed,s.epoch,s.id,req.actor,req.action_id),immune=p.immune.includes(req.kind);
 const critical=!immune&&ticket<a.critical_bp,affinity_outcome=immune?"immune":affinity>1000?"effective":affinity<1000?"resisted":"hit";
 const armor=Math.max(r.damage.armor_min_permille,1000-b.armor*r.damage.armor_scale_per_point);
 const raw=a.hp*attacker.strength/100*affinity/1000*(critical?r.damage.critical_permille:1000)/1000*armor/1000*(guard?r.damage.guard_damage_permille:1000)/1000;
 const damage=immune?0:Math.min(s.hp,clamp(Math.round(raw),r.damage.min_positive,r.damage.max_per_hit));
 const effects=immune?["immune"]:["hit",...(affinity_outcome==="hit"?[]:[affinity_outcome]),...(critical?["critical"]:[])];
 let reaction="none",recoil=0,detached=null,injuryAdded=0,interrupted=false;
 if(damage>0){
  s.hp-=damage;
  const before=s.injury[req.region];s.injury[req.region]=clamp(before+Math.max(1,Math.round(a.injury*affinity/1000*(guard?r.injury.guard_permille:1000)/1000)),0,r.injury.max);injuryAdded=s.injury[req.region]-before;
  const poise=Math.round(a.poise*attacker.power/100*p.poise_permille/1000*(guard?r.damage.guard_poise_permille:1000)/1000);
  if(s.hp===0){terminal(s);reaction="terminal";recoil=r.poise.recoil_normal_permille}
  else if(s.phase==="grounded"||s.phase==="recovering"){
   reaction="stagger_resisted";recoil=r.poise.recoil_resisted_permille;
   if(!guard&&poise>=r.poise.threshold&&s.interruptions<r.poise.max_interruptions){s.phase_until+=r.poise.recovery_extension_ms;s.interruptions++;interrupted=true;reaction="recovery_interrupted"}
  }else if(s.phase==="stagger"||s.now<s.protected_until||guard){
   reaction="stagger_resisted";recoil=guard?r.poise.recoil_guard_permille:r.poise.recoil_resisted_permille;
  }else{
   s.poise_milli=Math.min(r.poise.max*1000,s.poise_milli+poise*1000);
   if(a.can_down&&poise>=r.poise.down_threshold){s.phase="grounded";s.phase_until=s.now+r.poise.down_ms;s.interruptions=0;s.poise_milli=0;reaction="downed";recoil=r.poise.recoil_normal_permille}
   else if(s.poise_milli>=r.poise.threshold*1000){s.phase="stagger";s.phase_until=s.now+r.poise.stagger_ms;s.protected_until=s.phase_until+r.poise.protected_after_ms;s.poise_milli=0;reaction="stagger";recoil=r.poise.recoil_normal_permille}
   else{reaction="flinch";recoil=r.poise.recoil_normal_permille}
  }
  if(reaction==="stagger_resisted")effects.push("stagger_resisted");
  const slot=r.regions[req.region].slot,eq=progress[progress.mode].equipped;
  if(a.detach&&!guard&&slot&&r.detach.slots.includes(slot)&&!s.detached.includes(slot)&&eq[slot]&&level(r,s.injury[req.region])>=r.detach.min_injury_level&&poise>=r.detach.min_poise){s.detached.push(slot);detached={slot,item:eq[slot],collectible:false};effects.push("gear_detached");s.hp=Math.min(s.hp,projected(c,gp,progress,s.detached).health)}
  if(!s.terminal&&level(r,s.injury[req.region])>=r.injury.bleed_level&&s.bleed.next===null&&s.bleed.spent<r.injury.bleed_max_total_hp&&!guard){s.bleed.left=Math.min(r.injury.bleed_ticks_per_episode,r.injury.bleed_max_total_hp-s.bleed.spent);s.bleed.next=s.now+r.injury.bleed_interval_ms;effects.push("bleed")}
 }
 return {ok:true,code:"accepted",state:s,events:advanced.events,outcome:{region:req.region,damage,hp_after:s.hp,critical,ticket,affinity:affinity_outcome,guarded:guard,armor_permille:armor,reaction,recoil_permille:recoil,injury_added:injuryAdded,injury_level:level(r,s.injury[req.region]),interrupted,detached,effects,terminal:s.terminal,reward_granted:false}}
}

function reset(r,c,gp,progress,state,opts){if(!key(opts.epoch)||opts.epoch===state.epoch||!integer(opts.now,state.now,1e12))throw Error("invalid_reset");return make(r,c,gp,progress,{...opts,id:state.id,profile:state.profile,seed:state.seed})}

function validate(r,c,gp){if(!gp.validate(c)||r.upstream.version!==c.version)throw Error("upstream");for(const e of c.encounters)if(!Object.hasOwn(r.profiles,e.id))throw Error("profile");for(const [id,x] of Object.entries(r.regions))if(x.slot&&!c.inventory.wearable_slots.includes(x.slot))throw Error("slot");for(const x of Object.values(r.actions))if(!integer(x.critical_bp,0,10000)||!integer(x.hp,1,r.damage.max_per_hit))throw Error("action");if(r.poise.protected_after_ms<r.poise.counter_startup_budget_ms)throw Error("counter_budget");return true}
module.exports={make,status,advance,hit,reset,roll,validate};
