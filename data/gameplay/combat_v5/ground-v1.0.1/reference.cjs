"use strict";
// Additive overlay; original GP006 files and reference remain byte-identical.
const cp=x=>JSON.parse(JSON.stringify(x));
const canon=x=>Array.isArray(x)?x.map(canon):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canon(x[k])])):x;
const eq=(a,b)=>JSON.stringify(canon(a))===JSON.stringify(canon(b));
function requireMatch(ok,label){if(!ok)throw Error("GP006 ground compatibility: "+label)}
function applyPolicy(p,base,sim,art){
 requireMatch(p.id==="GAMEPLAY-006"&&p.version==="1.0.1-ground"&&p.status==="gameplay_action_owner_approved_controlled_runtime_trial","approval/version");
 requireMatch(eq(p.change,{action_ids:["slam_L","slam_R"],path:"powers.slam.lift",from:-550,to:-950,unit:"per mille"}),"only authorized change");
 const b=p.baseline,s=sim.launch;
 requireMatch(base.id===b.id&&base.version===b.version&&base.id==="GAMEPLAY-006"&&base.version==="1.0.0","base identity");
 requireMatch(eq(base.powers.slam,b.slam)&&eq(base.actions.slam,b.action)&&eq(base.grapple,b.grapple)&&eq(base.swing,b.swing)&&eq(base.air,b.air)&&eq(base.kinetic,b.kinetic),"pinned baseline rules");
 requireMatch(base.powers.slam.lift===-550&&base.powers.slam.launch===1500&&base.powers.slam.hp===28&&base.powers.slam.cost===25&&base.powers.slam.cap===1&&base.powers.slam.cooldown===1800&&base.powers.slam.paired===true,"slam invariant");
 requireMatch(base.keys.includes("slam_L")&&base.keys.includes("slam_R"),"side keys");
 requireMatch(sim.task_id==="SIM-008"&&sim.version==="0.1.1-ground"&&sim.dependencies.gp006.commit===p.dependencies.gameplay.commit&&eq(s.action_ids,p.change.action_ids)&&s.baseline_lift_permille===-550&&s.proposed_lift_permille===-950&&s.intensity_permille===1500&&s.damage_base===28&&s.stamina_cost===25&&s.target_cap===1&&s.cooldown_ms===1800&&s.grip_earliest_ms===base.grapple.throw_earliest_ms&&eq(s.limits,base.kinetic.mass_strength),"SIM008 compatibility");
 const k=base.kinetic.mass_strength;
 requireMatch(k.absolute_impulse_cap_Ns===420&&k.absolute_energy_cap_J===900&&k.speed_cap_mps===8&&k.max_activation_impulse_Ns===420&&k.max_activation_work_J===900,"unchanged caps");
 requireMatch(eq([sim.ground.damaged_j,sim.ground.fractured_j],p.invariants.ground_threshold_j)&&eq(p.invariants.ground_threshold_j,[120,420])&&eq(sim.ground.depths_m,p.invariants.ground_depths_m)&&eq(p.invariants.ground_depths_m,[0,.065,.17])&&sim.ground.protected_substrate===true&&p.invariants.protected_substrate===true&&s.landing_stable_ms===120&&s.settled_speed_mps===1,"ground and landing invariants");
 requireMatch(art.gameplay_pin===p.dependencies.gameplay.commit,"ART GP pin");
 for(const id of p.change.action_ids){const x=art.action_bindings[id],m=x?.markers_s;
 requireMatch(x&&x.clip===id&&x.kind==="slam"&&x.contact_joint==="hand_"+id.at(-1)&&x.actual_constraint_required===true&&x.downward_intent_only===true&&x.actual_ground_contact_required_for_dent===true&&x.never_sets_target_transform===true&&x.marker_authorized===false&&x.cumulative_root_samples_s_m.every(v=>v.slice(1).every(n=>n===0)),"ART paired clip "+id);
 requireMatch(eq([m.contact_start,m.contact_end,m.chain_open,m.ready].map(v=>Math.round(v*1000)),base.actions.slam.fixture)&&Math.round(m.release_intent*1000)===360&&Math.round(m.recovery_start*1000)===550&&["foot_L","foot_R"].every(f=>x.support_foot_intervals_s[f].some(([l,h])=>l<=m.contact_start&&h>=m.contact_end)),"ART timings/support "+id)}
 const result=cp(base);result.powers.slam.lift=p.change.to;return result;
}
module.exports={applyPolicy};
