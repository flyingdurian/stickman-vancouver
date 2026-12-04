"use strict";
// Local additive reference; collision authority stays in engine.
function copy(x){return JSON.parse(JSON.stringify(x))}

function key(x){return typeof x==="string"&&/^[A-Za-z0-9_.:-]{1,96}$/.test(x)}

function int(x,l,h){return Number.isSafeInteger(x)&&x>=l&&x<=h}

function lev(old,n){return old.injury.thresholds.filter(t=>n>=t).length}

function actor(w,id){return Object.hasOwn(w.actors,id)?w.actors[id]:null}

function decode(r,k){if(!r.keys.includes(k))return null;const [kind,side]=k.split("_");return {kind,side,limb:(["kick","grounded"].includes(kind)?"leg_":"arm_")+side}}

function regionOf(old,b){return Object.keys(old.regions).find(k=>old.regions[k].bones.includes(b))??null}

function init(r,old,c,gp,v1,epoch,seed,now,entries){if(!key(epoch)||!int(seed,0,4294967295)||!int(now,0,1e12)||entries.length<2)throw Error("init");const actors=Object.create(null);for(const e of entries){if(!key(e.id)||Object.hasOwn(actors,e.id))throw Error("actor");actors[e.id]={combat:v1.make(old,c,gp,e.progress,{id:e.id,epoch,seed,now,profile:e.profile??"neutral",hp:e.hp}),progress:copy(e.progress),stamina:r.resources.max,guard:r.resources.max,guardSide:null,guardLock:now,evade:null,evadeCooldown:now,action:null,buffer:null,seen:[],heading:0}}return {epoch,seed,now,actors}}

function invalidate(a){a.action=null;a.buffer=null;a.guardSide=null;a.evade=null}

function free(a,t){return a.combat.phase==="ready"&&!a.combat.terminal&&(!a.action||t>=a.action.end)&&(!a.evade||t>=a.evade.end)}

function tick(r,old,c,gp,v1,w,to){if(!int(to,w.now,1e12))throw Error("time");const z=copy(w),events=[];for(const [id,a] of Object.entries(z.actors)){const pre=a.combat,adv=v1.advance(old,c,gp,a.progress,pre,to);a.combat=adv.state;events.push(...adv.events.map(e=>({...e,actor:id})));const ready=pre.phase==="ready"?w.now:(adv.events.filter(e=>e.phase==="ready").at(-1)?.at??to);if(a.combat.phase!=="ready")invalidate(a);else{const busy=Math.max(ready,a.action?.end??w.now,a.evade?.end??w.now);a.stamina=Math.min(r.resources.max,a.stamina+Math.max(0,to-Math.max(w.now,busy))*r.resources.staminaRegen);if(!a.guardSide)a.guard=Math.min(r.resources.max,a.guard+Math.max(0,to-Math.max(w.now,ready,a.guardLock))*r.resources.guardRegen)}if(a.action&&to>a.action.end+r.combo.grace){a.action=null;a.buffer=null}if(a.evade&&to>=a.evade.end)a.evade=null}events.sort((a,b)=>a.at-b.at||a.actor.localeCompare(b.actor));z.now=to;return {state:z,events}}

function option(r,old,c,gp,v1,a,k,use,clip){const d=decode(r,k);if(!d)return null;const l=lev(old,a.combat.injury[d.limb]),tool=use?r.tool:null;if(use&&(k!==tool.action||a.progress[a.progress.mode].equipped.tool!==tool.id))return null;if(l===3&&(d.kind!=="light"||use))return null;if(!clip||clip.authorized!==true||!key(clip.id)||!Array.isArray(clip.markers)||clip.markers.length!==4||!clip.markers.every(x=>int(x,0,r.markers.maxEnd)))return null;const [s,e,ch,end]=clip.markers;if(s<r.markers.minStart||s>=e||e>r.markers.maxActiveEnd||ch<e+r.combo.minRecovery||ch>end||end-ch>r.combo.maxCut)return null;const stat=v1.status(old,c,gp,a.progress,a.combat),b=r.actions[d.kind],scale=x=>Math.ceil(x*100/stat.attack_rate),extra=tool?.recoveryExtra??0;return {...d,id:k,clip:clip.id,tool:tool?.id??null,markers:[scale(s),scale(e),scale(ch)+extra,scale(end)+extra],cost:b.cost+(tool?.costExtra??0),reach:b.reach+(tool?.reachBonus??0),damageScale:Math.round((d.limb.startsWith("arm")?r.limbs.armDamage:r.limbs.legDamage)[l]*(tool?.damage??1000)/1000),poiseScale:Math.round((d.limb.startsWith("arm")?r.limbs.armPoise:r.limbs.legPoise)[l]*(tool?.poise??1000)/1000)}}

function combo(r,x,kind){return !!x&&x.resolution==="clean"&&r.combo.paths.some(p=>x.path.length<p.length&&[...x.path,kind].every((k,i)=>k===p[i]))}

function view(r,old,c,gp,v1,w,id,clips){const a=actor(w,id);if(!a)return null;const s=v1.status(old,c,gp,a.progress,a.combat),options=[];for(const k of r.keys)for(const use of [false,true]){const o=option(r,old,c,gp,v1,a,k,use,clips[k+(use?":tool":"")]);if(o)options.push({action_key:o.kind,action_id:k,limb:o.limb,tool:o.tool,reach_mm:o.reach,startup_ms:o.markers[0],recovery_ms:o.markers[3]-o.markers[1],cost:o.cost,affordable:a.stamina>=o.cost*1000,protected_startup_fits:w.now+o.markers[0]<=a.combat.protected_until})}return {...s,can_act:free(a,w.now)&&!a.guardSide,stamina:a.stamina/1000,guard_integrity:a.guard/1000,guard_side:a.guardSide,commit_until:Math.max(a.action?.end??w.now,a.evade?.end??w.now),available_action_options:options}}

function begin(r,old,c,gp,v1,a,q,at,path,discount){const o=option(r,old,c,gp,v1,a,q.action,q.use_tool===true,q.clip);if(!o)return "unavailable_action";if(!key(q.action_id)||a.seen.includes(q.action_id)||!r.aim.includes(q.aim)||!int(q.heading,-180000,180000))return "invalid_action";const cost=(o.cost-discount)*1000;if(a.stamina<cost)return "stamina";a.stamina-=cost;a.seen.push(q.action_id);a.heading=q.heading;a.action={...o,action_id:q.action_id,aim:q.aim,heading:q.heading,path,start:at,active_start:at+o.markers[0],active_end:at+o.markers[1],chain_open:at+o.markers[2],end:at+o.markers[3],resolution:null};a.buffer=null;return null}

function act(r,old,c,gp,v1,w,q){const bad=(code,state=w,events=[])=>({ok:false,code,state,events});if(!q||q.epoch!==w.epoch||!actor(w,q.actor)||!int(q.at,w.now,1e12))return bad("invalid_request");const adv=tick(r,old,c,gp,v1,w,q.at),z=adv.state,a=actor(z,q.actor),reject=code=>bad(code,z,adv.events),ok=(outcome={})=>({ok:true,code:"accepted",state:z,events:adv.events,outcome});if(a.combat.terminal)return reject("terminal_actor");
 if(q.op==="start"){if(!free(a,z.now)||a.guardSide)return reject("committed");const d=decode(r,q.action);if(!d)return reject("invalid_action");const e=begin(r,old,c,gp,v1,a,q,z.now,[d.kind],0);return e?reject(e):ok({action:copy(a.action)})}
 if(q.op==="buffer"){const x=a.action,d=decode(r,q.action);if(!x||!d||a.buffer||!combo(r,x,d.kind)||z.now<Math.max(x.active_end,x.chain_open-r.combo.buffer)||z.now>x.end||!key(q.action_id)||a.seen.includes(q.action_id)||!r.aim.includes(q.aim)||!int(q.heading,-180000,180000)||!option(r,old,c,gp,v1,a,q.action,q.use_tool===true,q.clip))return reject("buffer_unavailable");a.buffer=copy(q);return ok({buffered:true})}
 if(q.op==="commit_buffer"){const x=a.action,b=a.buffer;if(!x||!b||a.combat.phase!=="ready"||a.guardSide||z.now<x.chain_open||z.now>x.end+r.combo.grace||!combo(r,x,decode(r,b.action).kind))return reject("combo_unavailable");const path=[...x.path,decode(r,b.action).kind],e=begin(r,old,c,gp,v1,a,b,z.now,path,r.combo.discount);return e?reject(e):ok({action:copy(a.action),combo:path})}
 if(q.op==="guard_release"){a.guardSide=null;return ok()}
 if(q.op==="guard"){if(!free(a,z.now)||!["L","R"].includes(q.side)||lev(old,a.combat.injury["arm_"+q.side])===3||z.now<a.guardLock||a.guard<r.resources.rearm)return reject("guard_unavailable");a.guardSide=q.side;a.action=null;a.buffer=null;return ok({guard_side:q.side})}
 if(q.op==="evade"){if(!free(a,z.now)||a.guardSide||!r.evade.keys.includes(q.direction)||z.now<a.evadeCooldown||a.stamina<r.evade.cost||q.clearance_confirmed!==true)return reject("evade_unavailable");const L=lev(old,a.combat.injury.leg_L),R=lev(old,a.combat.injury.leg_R),side=q.direction.endsWith("_L")?L:q.direction.endsWith("_R")?R:Math.max(L,R);if((q.direction==="evade_back"?Math.min(L,R):side)===3)return reject("leg_unavailable");a.stamina-=r.evade.cost;a.evade={direction:q.direction,end:z.now+r.evade.commit,scale:r.limbs.evade[side]};a.evadeCooldown=z.now+r.evade.cooldown;a.action=null;a.buffer=null;return ok({movement_intent:copy(a.evade),invulnerable:false})}
 if(q.op==="whiff"){const x=a.action;if(!x||x.action_id!==q.action_id||x.resolution!==null||z.now<x.active_end||q.sweep_finished!==true)return reject("whiff_unavailable");x.resolution="whiff";a.buffer=null;return ok({whiff:true})}
 if(q.op!=="contact")return reject("unknown_op");const x=a.action,t=actor(z,q.target),region=regionOf(old,q.target_bone);
 if(!x||!t||t===a||x.action_id!==q.action_id||x.resolution!==null||z.now<x.active_start||z.now>x.active_end||a.combat.phase!=="ready"||t.combat.terminal)return reject("contact_unavailable");
 const source=x.tool?r.tool.source:(x.limb.startsWith("arm")?"hand_":"foot_")+x.side;
 if(q.contact_confirmed!==true||q.obstructed!==false||q.posed_segment_confirmed!==true||q.source_bone!==source||!region||!int(q.distance_mm,0,x.reach)||!int(q.guard_dot,-1000,1000))return reject("unconfirmed_contact");
 const guard=!!t.guardSide&&region==="arm_"+t.guardSide&&t.combat.phase==="ready"&&q.guard_dot>=old.damage.guard_front_dot_permille&&q.guard_intercept_confirmed===true&&z.now>=t.guardLock&&t.guard>0&&lev(old,t.combat.injury["arm_"+t.guardSide])<3;
 const st=v1.status(old,c,gp,a.progress,a.combat),local=copy(old),spec=local.actions[x.kind];spec.hp=Math.max(1,Math.round(spec.hp*x.damageScale/1000));spec.poise=Math.max(1,Math.round(spec.poise*x.poiseScale/1000));spec.injury=Math.max(1,Math.round(spec.injury*x.damageScale/1000));
 const h=v1.hit(local,c,gp,t.progress,t.combat,{actor:q.actor,target:q.target,action_id:x.action_id,epoch:z.epoch,at:z.now,kind:x.kind,region,guard,guard_dot:q.guard_dot,contact:true,active_window:true,obstructed:false,attacker_can_act:true,attacker_stats:{strength:st.strength,power:st.power}});t.combat=h.state;if(!h.ok)return reject(h.code);
 let wear=0,broken=false;if(h.outcome.guarded&&h.outcome.damage>0){const l=lev(old,t.combat.injury[region]);wear=Math.min(t.guard,r.actions[x.kind].wear*r.limbs.guardWear[l]);t.guard-=wear;if(t.guard===0){broken=true;t.guardSide=null;t.guardLock=z.now+r.resources.guardBreak}else if(l===3)t.guardSide=null}
 x.resolution=h.outcome.damage===0?"immune":h.outcome.guarded?"guarded":"clean";if(x.resolution!=="clean")a.buffer=null;if(t.guardSide&&lev(old,t.combat.injury["arm_"+t.guardSide])===3)t.guardSide=null;if(t.combat.phase!=="ready")invalidate(t);
 return ok({...h.outcome,action:x.id,aim:x.aim,actual_region:region,guard_wear:wear/1000,guard_broken:broken,combo:x.path,tool:x.tool,reward_granted:false})}

function reset(r,old,c,gp,v1,w,epoch,now){if(epoch===w.epoch||!key(epoch)||!int(now,w.now,1e12))throw Error("reset");return init(r,old,c,gp,v1,epoch,w.seed,now,Object.entries(w.actors).map(([id,a])=>({id,progress:a.progress,profile:a.combat.profile})))}

function validate(r,old,c,gp,v1){if(!v1.validate(old,c,gp)||r.aim.some(k=>!Object.hasOwn(old.regions,k))||r.keys.some(k=>!decode(r,k))||!c.items.some(i=>i.id===r.tool.id&&i.slot==="tool"))throw Error("compatibility");return true}
module.exports={init,tick,act,view,reset,validate,regionOf};
