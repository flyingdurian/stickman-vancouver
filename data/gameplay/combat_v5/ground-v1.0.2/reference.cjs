"use strict";
const finite=Number.isFinite,vec=(x,n)=>Array.isArray(x)&&x.length===n&&x.every(finite),cp=x=>JSON.parse(JSON.stringify(x)),eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),near=(a,b,e=1e-6)=>Math.abs(a-b)<=e;
function validate(p,base,effective,sim,art){
 const u=p.unchanged,g=base.powers.grapple,s=effective.powers.slam,k=base.kinetic.mass_strength,c=cp(effective);c.powers.slam.lift=base.powers.slam.lift;
 if(!eq(c,base)||base.powers.slam.lift!==-550||s.lift!==u.lift||s.launch!==u.intensity||s.hp!==u.hp||s.cost!==u.stamina||s.cap!==u.target_cap||s.cooldown!==u.cooldown_ms||g.cost!==u.grapple_cost||g.reach/1000!==u.grapple_reach_m||base.grapple.hold_ms!==u.hold_ms||base.grapple.throw_earliest_ms!==u.earliest_ms||base.grapple.escape_after_ms!==u.escape_ms||base.grapple.throw_window_extension_ms!==u.extension_ms||base.motion.plant_dwell_ms!==u.plant_dwell_ms||k.absolute_impulse_cap_Ns!==u.impulse_ns||k.absolute_energy_cap_J!==u.work_j||k.speed_cap_mps!==u.speed_mps||k.max_activation_impulse_Ns!==u.impulse_ns||k.max_activation_work_J!==u.work_j||!eq([sim.ground.damaged_j,sim.ground.fractured_j],u.thresholds_j)||!eq(sim.ground.depths_m.slice(1),u.depths_m)||sim.ground.protected_substrate!==true||sim.launch.landing_stable_ms!==u.landing_stable_ms||sim.launch.settled_speed_mps!==u.settled_speed_mps)throw Error("unchanged rule mismatch");
 for(const id of ["slam_L","slam_R"]){const a=art.action_bindings[id];if(a.contact_joint!=="hand_"+id.at(-1)||a.actual_constraint_required!==true||a.marker_authorized!==false||a.never_sets_target_transform!==true||a.markers_s.release_intent*1000!==u.release_ms||a.markers_s.ready*1000!==u.ready_ms)throw Error("ART mismatch")}
 return true;
}
function gap(a,b){return Math.hypot(b[0]-a[0],b[1]-a[1])}
function inside(x,center,size,inset=0){return vec(x,2)&&vec(center,2)&&vec(size,2)&&size.every(s=>s>2*inset)&&x.every((v,i)=>Math.abs(v-center[i])<=size[i]/2-inset+1e-9)}
function advise(p,q){
 const o=p.observation,u=p.unchanged,answer=(hint,reason,extra={})=>({hint,reason,...extra,authority:"advisory_only",force_applied:false,damage_granted:false});
 if(!q||!Number.isInteger(q.tick)||!Number.isInteger(q.epoch)||q.epoch!==q.trial_epoch||!Number.isInteger(q.start_tick)||q.start_tick>q.tick||!Number.isInteger(q.attempts)||q.attempts<0)return answer("STOP","invalid_or_stale_epoch");
 if(q.tick-q.start_tick>=o.route_timeout_ticks||q.attempts>=o.max_grip_attempts_per_target)return answer("STOP","bounded_route_exhausted");
 if(q.player_alive!==true||q.target_alive!==true)return answer("STOP","terminal_or_ko");
 if(q.held){
  const h=q.held;if(!h.id||h.target!==q.target_id||h.epoch!==q.epoch||h.valid!==true||!Number.isInteger(h.grip_tick)||h.grip_tick>q.tick||!Number.isInteger(h.until_tick)||h.until_tick<=q.tick)return answer("WAIT","constraint_missing_or_expired");
  if(h.throw_committed===true)return answer("WAIT","observe_actual_release");
  if(h.swinging===true)return answer("WAIT","not_matched_unswung_trial");
  if(!Number.isInteger(h.sample_tick)||!Number.isInteger(q.player_tick)||h.sample_tick>q.tick||q.player_tick>q.tick||q.tick-Math.min(h.sample_tick,q.player_tick)>o.max_age_ticks||h.sample_tick!==q.player_tick)return answer("OBSERVE","stale_held_ready");
  if(q.tick-h.grip_tick<Math.ceil(u.earliest_ms*o.tick_hz/1000)||h.ready!==true||q.player_ready!==true||q.guard_pressed!==false||q.moving!==false||!finite(q.stamina)||q.stamina<u.stamina)return answer("WAIT","legal_held_ready_required");
  if(!finite(q.attack_rate)||q.attack_rate<75||q.attack_rate>125||q.planted!==true)return answer("OBSERVE","actual_plant_and_rate_required");
  const releaseTicks=Math.ceil(u.release_ms*o.tick_hz/(10*q.attack_rate)),slack=h.until_tick-q.tick;
  // Actual engine adds existing extension at commit, not at key press. Conservative slack for normal input and planting.
  if(slack<o.preferred_held_start_slack_ticks||slack+Math.ceil(u.extension_ms*o.tick_hz/1000)<=releaseTicks+o.settle_min_ticks)return answer("WAIT","insufficient_hold_margin");
  return answer("K_ONCE","fresh_legal_held_window",{release_ticks_nominal:releaseTicks,remaining_ticks:slack});
 }
 if(q.previous_release===true&&(q.stable_landing!==true||q.blend_done!==true||q.recovered!==true))return answer("DEFEND_OR_WAIT","actual_landing_and_blend_required");
 if(q.threat===true){
  if(q.parry_confirmed===true)return answer("OBSERVE","confirmed_parry_reobserve_no_free_grip");
  if(q.evade_requested===true&&q.evade_clear===true&&q.evade_ready===true&&finite(q.stamina)&&q.stamina>=o.evade_stamina)return answer("Q_OPTION","ordinary_evade_then_recover");
  return answer("B_OPTION","ordinary_guard_or_timed_parry_only");
 }
 if(!Number.isInteger(q.player_tick)||!Number.isInteger(q.target_tick)||q.player_tick>q.tick||q.target_tick>q.tick||q.tick-Math.min(q.player_tick,q.target_tick)>o.max_age_ticks||Math.abs(q.player_tick-q.target_tick)>o.max_pair_skew_ticks)return answer("OBSERVE","stale_or_unsynchronized_readiness");
 if(q.player_ready!==true||q.target_ready!==true||q.guard_pressed!==false||q.moving!==false||q.planted!==true||q.cooldowns_ready!==true||q.target_unprotected!==true||q.target_unguarded!==true||!finite(q.stamina)||q.stamina<u.grapple_cost+u.stamina)return answer("WAIT","existing_readiness_gates");
 if(!vec(q.player_xz,2)||!vec(q.target_xz,2)||!vec(q.facing_xz,2)||!vec(q.socket_center_xz,2)||!vec(q.socket_size_m,2))return answer("OBSERVE","missing_live_geometry");
 const d=gap(q.player_xz,q.target_xz),n=Math.hypot(...q.facing_xz),dot=d>0&&n>0?((q.target_xz[0]-q.player_xz[0])*q.facing_xz[0]+(q.target_xz[1]-q.player_xz[1])*q.facing_xz[1])/(d*n):-1;
 if(d>u.grapple_reach_m||dot<u.grip_dot_min)return answer("REPOSITION","outside_actual_grip_envelope",{gap_m:d,dot});
 if(d<o.preferred_gap_m[0]||d>o.preferred_gap_m[1]||dot<o.preferred_facing_dot||!inside(q.target_xz,q.socket_center_xz,q.socket_size_m,o.preferred_target_inset_m))return answer("REPOSITION","outside_preferred_trial_placement",{gap_m:d,dot});
 if(q.path_clear!==true||q.posed_candidate_confirmed!==true)return answer("OBSERVE","actual_clearance_or_posed_candidate_missing");
 return answer("G_ONCE","fresh_candidate_only_actual_contact_still_required",{gap_m:d,dot});
}
function audit(p,e){
 const center=e.actual_socket.center_xz_m,size=e.actual_socket.size_m,ids=new Set(e.releases.map(r=>r.id)),seen=new Set();let stageLinked=0,finalLinked=0,unlinked=0,ambiguousStageOrder=0;
 for(const x of e.credits){if(x.epoch!==e.epoch||x.source!=="ragdoll"||!x.pair.endsWith(":ground8.socket"))continue;const key=[x.epoch,x.pair,x.seq].join("|");if(seen.has(key))continue;seen.add(key);if(!ids.has(x.launch)){unlinked+=x.credit_j;continue}const release=e.releases.find(r=>r.id===x.launch);if(x.tick<release.tick)continue;finalLinked+=x.credit_j;if(x.tick<e.stage.tick||(x.tick===e.stage.tick&&Number.isInteger(x.ordinal)&&Number.isInteger(e.stage.ordinal)&&x.ordinal<e.stage.ordinal))stageLinked+=x.credit_j;else if(x.tick===e.stage.tick&&(!Number.isInteger(x.ordinal)||!Number.isInteger(e.stage.ordinal)))ambiguousStageOrder++}
 return {stage_linked_j:stageLinked,final_linked_j:finalLinked,unlinked_j:unlinked,ambiguous_stage_order:ambiguousStageOrder,stage_shortfall_j:Math.max(0,p.unchanged.thresholds_j[0]-stageLinked),third_gap_m:gap(e.third_timeout.player,e.third_timeout.target),release_diagnostics:e.releases.map(r=>({id:r.id,hold_ticks:r.tick-r.grip_tick,inside_centers:r.bodies.filter(b=>inside([b.pos_m[0],b.pos_m[2]],center,size)).length,body_count:r.bodies.length,nominal_cap_ns:r.prior_impulse_ns+r.impulse_ns,prior_speed_mps:Math.hypot(...r.velocity_mps),prior_impulse_ns:r.prior_impulse_ns,impulse_ns:r.impulse_ns,actual_work_j:r.work_j})),authority:"read_only_diagnostic_not_acceptance"};
}
function matchedAngle(p,base,core,release,strength=105){
 const m=base.kinetic.mass_strength,heading=[release.direction[0],release.direction[2]],q={contact_confirmed:true,already_applied:false,planar_normal:heading,velocity_mps:release.velocity_mps,mass_kg:release.mass_kg,heavy_budget_Ns:Math.hypot(4.5,2)*6*Math.sqrt(50/9),cap_Ns:m.absolute_impulse_cap_Ns,solver_transferred_Ns:release.prior_impulse_ns,energy_cap_J:m.absolute_energy_cap_J,solver_energy_J:release.prior_work_j,activation_remaining_impulse_Ns:m.max_activation_impulse_Ns,activation_remaining_work_J:m.max_activation_work_J};
 // Hypothetical matched scalar evaluation only; never return an apply-able impulse.
 const plan=lift=>core.planKinetic(base,{launch_intent:{identity:["diagnostic","A","act","B"],flight_id:"diagnostic",strength,intensity_permille:p.unchanged.intensity,lift_permille:lift}},q);
 const a=plan(p.ab.control_lift),b=plan(p.ab.candidate_lift);if(!a||!b)return {eligible:false,force_applied:false};return {eligible:true,scalar_equal:near(a.budget_Ns,b.budget_Ns),work_equal:near(a.max_added_energy_J,b.max_added_energy_J),budget_ns:b.budget_Ns,work_bound_j:b.max_added_energy_J,baseline_downward_impulse_only_j:a.budget_Ns**2/(2*q.mass_kg)*.55**2,candidate_downward_impulse_only_j:b.budget_Ns**2/(2*q.mass_kg)*.95**2,force_applied:false};
}
// Read-only ordinary pre-grip navigation suggestions, never a movement/aim command.
// Candidate paths are engine-observed/probed, not assumed from geometry.
function chooseApproach(p,q){
 const o=p.observation,out=(hint,reason,extra={})=>({hint,reason,...extra,authority:"advisory_only",force_applied:false,damage_granted:false});
 if(!q||!Number.isInteger(q.tick)||q.epoch!==q.trial_epoch||q.held||q.player_alive!==true||q.target_alive!==true)return out("STOP","no_pregrip_route");
 if(!Number.isInteger(q.sample_tick)||q.sample_tick>q.tick||q.tick-q.sample_tick>o.max_age_ticks||!vec(q.player_xz,2)||!vec(q.target_xz,2)||!vec(q.socket_center_xz,2)||!vec(q.socket_size_m,2))return out("OBSERVE","fresh_geometry_required");
 if(Number.isInteger(q.last_replan_tick)&&q.tick-q.last_replan_tick<o.replan_min_ticks)return out("WAIT","replan_cadence");
 if(!Array.isArray(q.candidates)||q.candidates.length>o.max_candidate_count)return out("OBSERVE","bounded_measured_candidates_required");
 const inPatch=inside(q.target_xz,q.socket_center_xz,q.socket_size_m,o.preferred_target_inset_m),rx=q.target_xz[0]-q.socket_center_xz[0],rz=q.target_xz[1]-q.socket_center_xz[1],rn=Math.hypot(rx,rz);
 const lure=rn>0?[q.socket_center_xz[0]-rx/rn*o.lure_standoff_m,q.socket_center_xz[1]-rz/rn*o.lure_standoff_m]:null;
 const legal=q.candidates.filter(c=>c&&vec(c.xz,2)&&c.path_clear===true&&c.capsule_clear===true&&c.stance_clear===true&&c.observed_tick===q.sample_tick&& (inPatch?gap(c.xz,q.target_xz)>=o.preferred_gap_m[0]&&gap(c.xz,q.target_xz)<=o.preferred_gap_m[1]:lure&&gap(c.xz,lure)<=.25));
 if(!legal.length)return out("OBSERVE","no_verified_ordinary_route");
 legal.sort((a,b)=>gap(q.player_xz,a.xz)-gap(q.player_xz,b.xz)||a.xz[0]-b.xz[0]||a.xz[1]-b.xz[1]);
 return out(inPatch?"APPROACH_STANCE":"LURE_OPPOSITE_EDGE","walk_with_ordinary_input_then_reobserve",{waypoint_xz:cp(legal[0].xz),max_walk_ticks:o.walk_burst_ticks});
}
function compareReleaseMatch(p,a,b){
 const t=p.ab.match_tolerances,why=[],diff=(x,y)=>Math.abs(x-y),vDiff=(x,y)=>vec(x,3)&&vec(y,3)?Math.hypot(...x.map((n,i)=>n-y[i])):Infinity;
 for(const k of ["seed","target","side","loadout","socket_stage","initial_snapshot","route_id"])if(a[k]===undefined||a[k]!==b[k])why.push(k);
 if(!vec(a.socket_center_xz,2)||!vec(b.socket_center_xz,2)||gap(a.socket_center_xz,b.socket_center_xz)>.001)why.push("socket_transform");
 if(a.lift!==p.ab.control_lift||b.lift!==p.ab.candidate_lift)why.push("angle_assignment");
 for(const [key,limit] of [["strength",t.strength_index],["attack_rate",t.attack_rate_index],["mass_kg",t.mass_kg],["grip_age_ticks",t.grip_age_ticks],["prior_impulse_ns",t.prior_impulse_ns],["prior_work_j",t.prior_work_j],["activation_remaining_impulse_ns",t.prior_impulse_ns],["activation_remaining_work_j",t.prior_work_j]])if(!finite(a[key])||!finite(b[key])||diff(a[key],b[key])>limit)why.push(key);
 if(!vec(a.heading_xz,2)||!vec(b.heading_xz,2)||Math.hypot(...a.heading_xz)<.01||Math.hypot(...b.heading_xz)<.01||((a.heading_xz[0]*b.heading_xz[0]+a.heading_xz[1]*b.heading_xz[1])/(Math.hypot(...a.heading_xz)*Math.hypot(...b.heading_xz)))<Math.cos(t.heading_deg*Math.PI/180))why.push("heading");
 if(!Array.isArray(a.bodies)||!Array.isArray(b.bodies)||a.bodies.length!==p.unchanged.bodies||b.bodies.length!==p.unchanged.bodies||new Set(a.bodies.map(x=>x.segment)).size!==p.unchanged.bodies||new Set(b.bodies.map(x=>x.segment)).size!==p.unchanged.bodies)why.push("body_identity");
 else for(const x of a.bodies){const y=b.bodies.find(z=>z.segment===x.segment);if(!x.segment||!y||!finite(x.mass_kg)||!finite(y.mass_kg)||diff(x.mass_kg,y.mass_kg)>t.mass_kg||vDiff(x.pos_m,y.pos_m)>t.position_m||vDiff(x.velocity_mps,y.velocity_mps)>t.body_velocity_mps)why.push("body:"+x.segment)}
 return {matched:why.length===0,reason:why,retain_trial:true,authority:"comparison_only_not_acceptance"};
}
module.exports={validate,advise,audit,matchedAngle,chooseApproach,compareReleaseMatch};
