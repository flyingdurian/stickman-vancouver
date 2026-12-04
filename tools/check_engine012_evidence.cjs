#!/usr/bin/env node
'use strict';
// ENGINE-012 diagnostic checkpoint only. This audit does not authorize creative acceptance.
const fs=require('node:fs');
const raw=fs.readFileSync(process.argv[2],'utf8');
const lines=raw.split(/\r?\n/).map(l=>l.replace(/^\d{4}-\d\d-\d\dT\S+Z\s+/,'').trim());
let controls=process.argv[3]?JSON.parse(fs.readFileSync(process.argv[3],'utf8')):{};
for(const l of lines)if(l.startsWith('FEEL_CONTROL_RESULT '))try{controls=JSON.parse(l.slice(20))}catch{}
const tag=p=>lines.filter(l=>l.startsWith(p));
const expected=['parked_0','parked_1','parked_2','weak_breakthrough','weak_panels','weak_approach','weak_exit_stable','hard_stops','hard_damage','localized_deform','hard_hold_no_repeat_damage','repeat_front','rear_damage','hard_exit_stable','far_whiff','light_contact','evade','retaliation','art007_clips','module_detach','single_resolver','kick_attempt','cargo_secondary_contact','normal_jjk_chain','normal_jl_chain','normal_parry','normal_counter','side_contact_L','steering_command_reduced_L','side_contact_R','steering_command_reduced_R','empty_parry_expires','parry_spam_cooldown','parry_rearms_after_cooldown','npc_brawler','npc_duelist','npc_heavy','npc_visible_cue_delay','no_script_errors','no_shutdown_leak','inspection_rear','inspection_side_L','inspection_side_R','focus_contact_grounded_kick','focus_contact_grounded_kick_L','focus_contact_grounded_strike','focus_contact_grounded_strike_L','rear_severe_repeat','rear_hood_bumper_detach','inspection_rear_severe','counter_expired'];
const variants=['grounded_kick','grounded_kick_L','grounded_strike','grounded_strike_L'];
const contacts=tag('TOYBOX_CONTACT player->');
const hits=tag('RY03_HIT ');
const adjacent=lines.reduce((n,l,i)=>n+(l.startsWith('TOYBOX_CONTACT player->')&&lines[i+1]?.startsWith('RY03_HIT ')?1:0),0);
const inspection=tag('RY05_INSPECT ');
const live=tag('RY05_GROUNDED_SELECT ').filter(l=>l.includes('focus=true'));
const fps=tag('TOYBOX_METRICS ').map(l=>Number(l.match(/fps=([\d.]+)/)?.[1])).filter(Number.isFinite).sort((a,b)=>a-b);
const missing=expected.filter(k=>controls[k]!==true);
const checks={
 all_expected_controls:missing.length===0,
 exact_contact_pairs:contacts.length>0&&contacts.length===hits.length&&adjacent===contacts.length,
 focused_live_anchor:live.some(l=>/proxy=(torso|head|arm_[LR]|leg_[LR]) /.test(l)),
 grounded_variants:variants.every(v=>hits.some(l=>l.includes('grounded=true')&&l.endsWith('clip='+v))),
 requested_faces:['left','right','rear'].every(side=>inspection.some(l=>l.includes('side='+side+' ')&&l.includes('visible=6 total=6'))),
 counter_expiry:tag('RY04_COUNTER_EXPIRED ').length>0,
 no_runtime_error:!lines.some(l=>/^(SCRIPT ERROR|Parse Error|FEEL_HARNESS_ERROR)/.test(l)),
};
const result={scope:'ENGINE-012 diagnostic checkpoint, not formal acceptance',expected:expected.length,passed:expected.length-missing.length,missing,checks,contacts:contacts.length,paired:adjacent,npc_contacts:tag('RY03_NPC_HIT ').length,focused_grounded_selections:live.length,inspection_samples:inspection.length,detached_ids:[...new Set(tag('RY04_DETACH ').map(l=>l.match(/part=(\S+)/)?.[1]))],render_fps:{n:fps.length,min:fps[0],median:fps[Math.floor(fps.length/2)],max:fps.at(-1)},diagnostic_gate:Object.values(checks).every(Boolean)?'PASS':'BLOCKED',creative_acceptance:'NOT_EVALUATED'};
console.log(JSON.stringify(result,null,2));process.exitCode=result.diagnostic_gate==='PASS'?0:1;
