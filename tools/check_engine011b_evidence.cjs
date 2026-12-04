#!/usr/bin/env node
'use strict';
// Lead-owned release evidence audit; does not drive or mutate gameplay.
// Usage: node tools/check_engine011b_evidence.cjs controls.log [controls-results.json]
function analyzeEvidence(raw, controlResults) {
  const lines=raw.split(/\r?\n/).map(l=>l.replace(/^\d{4}-\d\d-\d\dT\S+Z\s+/,"").replace(/\x1b\[[0-9;]*m/g,"").trim());
  const tag=(prefix,ls=lines)=>ls.filter(l=>l.startsWith(prefix));
  let results=controlResults||null;
  for(const l of tag("FEEL_CONTROL_RESULT ")){try{results=JSON.parse(l.slice("FEEL_CONTROL_RESULT ".length))}catch{}}
  const controls={...(results||{})};
  // Explicit aliases for established harness keys, not inferred success.
  for(const [canonical,actual] of Object.entries({cargo_secondary_contacts:"cargo_secondary_contact",combo_jjk:"normal_jjk_chain",combo_jl:"normal_jl_chain",parry_success:"normal_parry"})){
    if(controls[canonical]===undefined&&controls[actual]!==undefined)controls[canonical]=controls[actual];
  }
  if(controls.steering_impairment===undefined && controls.steering_command_reduced_L===true && controls.steering_command_reduced_R===true)controls.steering_impairment=true;
  const baseline=["parked_0","parked_1","parked_2","weak_breakthrough","weak_panels","weak_approach","weak_exit_stable","hard_stops","hard_damage","localized_deform","hard_hold_no_repeat_damage","repeat_front","rear_damage","hard_exit_stable","far_whiff","light_contact","evade","retaliation","art007_clips","module_detach","single_resolver","kick_attempt","no_script_errors","no_shutdown_leak"];
  const epochs=[[]];
  for(const l of lines){if(l.startsWith("RY04_MODULE region=center ")&&epochs[epochs.length-1].length)epochs.push([]);epochs[epochs.length-1].push(l);}
  const damage=(ep,region)=>tag(`RY04_DAMAGE region=${region} `,ep).map(l=>({score:Number(l.match(/\bscore=([\d.]+)/)?.[1]),stage:Number(l.match(/\bstage=(\d+)/)?.[1])})).filter(x=>Number.isFinite(x.score)&&Number.isFinite(x.stage));
  const staged=(ep,region,min=1)=>damage(ep,region).some(x=>x.stage>=min);
  const progressing=ep=>{let d=damage(ep,"front");return d.some((x,i)=>x.stage>=2&&d.slice(0,i).some(y=>y.stage===1&&y.score<x.score));};
  const parts=ep=>new Set(tag("RY04_DETACH ",ep).map(l=>l.match(/\bpart=(\S+)/)?.[1]).filter(Boolean));
  const combo=needle=>tag("RY04_COMBO ").some(l=>{let m=l.match(/sequence=\[([^\]]+)\]/);return m&&m[1].replace(/["'\s]/g,"")===needle});
  const target=(l,key)=>l.match(new RegExp(`\\b${key}=(\\S+)`))?.[1];
  const pairedCounter=epochs.some(ep=>ep.some((l,i)=>l.startsWith("RY04_PARRY_SUCCESS ")&&ep.slice(i+1).some(x=>x.startsWith("RY04_COUNTER ")&&target(x,"target")===target(l,"actor"))));
  const detachedAll=["front_bumper","rear_bumper","front_hood","rear_trunk_lid","headlamp_L","headlamp_R","taillamp_L","taillamp_R","mirror_L","mirror_R"];
  const observedParts=new Set(epochs.flatMap(ep=>[...parts(ep)]));
  const npcIDs=["toybox.brace","toybox.rebound","toybox.rare_showboat"];
  const fps=tag("TOYBOX_METRICS ").map(l=>Number(l.match(/\bfps=([\d.]+)/)?.[1])).filter(Number.isFinite).sort((a,b)=>a-b);
  const requiredControls=["side_contact_L","side_contact_R","steering_impairment","drive_impairment","cargo_secondary_contacts","combo_jjk","combo_jl","combo_whiff_break","combo_guard_break","combo_interrupted","parry_success","parry_early_guard","parry_late_guard","parry_wrong_facing","parry_spam_cooldown","counter_consumed_once","counter_expired","limb_mobility_compare","limb_power_compare","grounded_left_contact","grounded_right_contact","paddle_owned_equip_contact","paddle_recovery_tradeoff","npc_brawler","npc_duelist","npc_heavy","npc_repeated_action_adaptation","obstructed_whiff","loot_reset_no_duplicate","post_exit_new_impact","audio_compound_outcome"];
  const checks={
    baseline_controls:baseline.every(k=>controls[k]===true),
    repeat_front_s1_to_s2:epochs.some(progressing),
    front_rear_same_reset_epoch:epochs.some(ep=>staged(ep,"front",2)&&staged(ep,"rear")),
    side_L_stage:epochs.some(ep=>staged(ep,"side_L")),
    side_R_stage:epochs.some(ep=>staged(ep,"side_R")),
    all_detachable_part_types:detachedAll.every(k=>observedParts.has(k)),
    measured_secondary_cargo_contact:tag("RY04_CARGO_EDGE ").some(l=>target(l,"source")?.startsWith("CascadeCrate")&&target(l,"target")?.startsWith("CascadeCrate")&&target(l,"source")!==target(l,"target")),
    combo_jjk_trace:combo("light,light,heavy"),
    combo_jl_trace:combo("light,kick"),
    parry_and_target_scoped_counter:pairedCounter,
    paddle_equipped_and_contact:epochs.some(ep=>ep.some((l,i)=>l.startsWith("RY04_PADDLE equipped=true")&&ep.slice(i+1).some(x=>x.startsWith("RY04_PADDLE contact=true")))),
    grounded_actual_contact:tag("RY03_HIT ").some(l=>/\bgrounded=true\b/.test(l)),
    all_three_npc_decision_traces:npcIDs.every(id=>tag("RY03_AI ").some(l=>target(l,"actor")===id)),
    actual_player_and_npc_contact:tag("TOYBOX_CONTACT player->").length>0&&tag("RY03_NPC_HIT ").length>0,
    no_script_error:controls.no_script_errors===true&&!lines.some(l=>/^(SCRIPT ERROR|Parse Error)/.test(l)),
    no_shutdown_leak:controls.no_shutdown_leak===true,
  };
  const missingControls=requiredControls.filter(k=>controls[k]!==true);
  return {schema:"engine011b-evidence-gate-v1",scope:"Telemetry presence and explicit normal-control assertions only; not visual, audio, physical Windows or independent QA acceptance.",baseline_passed:baseline.filter(k=>controls[k]===true).length,baseline_total:baseline.length,checks,missing_required_control_assertions:missingControls,observed:{regions:Object.fromEntries(["front","rear","side_L","side_R"].map(k=>[k,Math.max(0,...epochs.flatMap(ep=>damage(ep,k).map(x=>x.stage)))])),detached_parts:[...observedParts].sort(),moving_cargo_crates:tag("RY02_CASCADE ").length,secondary_cargo_edges:tag("RY04_CARGO_EDGE ").length,combo_events:tag("RY04_COMBO ").length,parry_successes:tag("RY04_PARRY_SUCCESS ").length,counter_events:tag("RY04_COUNTER ").length,paddle_events:tag("RY04_PADDLE ").length,injury_events:tag("RY02_INJURY ").length,limb_function_events:tag("RY04_LIMB_FUNCTION ").length,npc_decisions:tag("RY03_AI ").length,delayed_visible_cues:tag("RY04_AI_CUE ").length,counter_expirations:tag("RY04_COUNTER_EXPIRED ").length,render_fps_samples:fps.length,render_fps_min:fps.length?fps[0]:null,render_fps_median:fps.length?fps[Math.floor(fps.length/2)]:null,render_fps_max:fps.length?fps[fps.length-1]:null},telemetry_gate: Object.values(checks).every(Boolean)&&missingControls.length===0?"PASS":"BLOCKED",creative_acceptance:"NOT_EVALUATED"};
}
if (require.main===module){
 const fs=require('node:fs');
 if(!process.argv[2]){console.error('Usage: node tools/check_engine011b_evidence.cjs <controls.log|CI-job.log> [controls-results.json]');process.exit(2);}
 const r=analyzeEvidence(fs.readFileSync(process.argv[2],'utf8'),process.argv[3]?JSON.parse(fs.readFileSync(process.argv[3],'utf8')):null);
 console.log(JSON.stringify(r,null,2));
 process.exitCode=r.telemetry_gate==='PASS'?0:1;
}
module.exports={analyzeEvidence};
