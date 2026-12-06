#!/usr/bin/env python3
"""Fail closed on missing actual Yard07 source/export evidence; no creative sign-off."""
import json,subprocess,sys
from pathlib import Path
root=Path(sys.argv[1])
mode=sys.argv[2]
assert mode in ("source","exported_linux")
required={
 "yard07/controls-results.json": ["help_overlay_on_demand","prototype_punch_auto_stow","reset_restores_punches","all_power_caps","authored_sprint","blade_contact","bob_acknowledged","boost_actual","boss_distinct_skills","boss_hp","burst_contact","burst_three_targets","camera_present","character_floor_contact","character_vehicle_contact","charge_contact","charge_loop_lifecycle","clean_exit","floor_bay_loaded","floor_eligible_fragments","floor_no_scripted_damage","floor_reset","floor_solver_fracture","grapple_release","grapple_throw","grapple_whiff","group_slot_exclusive","group_three_observed","kinetic_episode_debris_bounds","kinetic_modules_loaded","kinetic_reset","kinetic_wall_contact","kinetic_wall_fracture","mounted_module_single_vehicle_damage","new_asset_bank","optional_mark_toggle","power_caps","prototype_inventory_unchanged","prototype_requires_loadout","pulse_contact","rig_gear","showboat_area_resolved","showboat_phase2","showboat_warning","spin_contact","strict_diagnostics","vehicle_support_actual"],
 "extra/controls-results.json": ["actual_moving_underbody_scrape","actual_three_wheel_limp","actual_two_wheel_limp_no_boost","clean_exit","optional_mark_real_injury_exclusive_toggle","right_detached_hub_visual","right_severe_wheel_detach","strict_diagnostics"]
}
# Additional contact-damage proof must be delivered by actual normal-control
# validation. Low-mass contact-only markers do not satisfy this gate.
required["kinetic-chain-results.json"]=["character_or_debris_module_damage","character_or_debris_vehicle_damage","single_vehicle_damage_authority","clean_exit","strict_diagnostics"]
errors=[]
for rel,keys in required.items():
 try:
  d=json.loads((root/rel).read_text())
  if not isinstance(d,dict):raise ValueError("not an object")
  errors += [f"{rel}: missing or false {k}" for k in keys if d.get(k) is not True]
  errors += [f"{rel}: failed extra {k}" for k,v in d.items() if v is not True and k not in keys]
 except (OSError,ValueError) as exc:errors.append(f"{rel}: {exc}")
if mode=="source":
 for rel,needle in [("condition.log","RY06_FOUNDATION_RESULT passed=26 total=26"),("support.log","RY07_SUPPORT_RESULT passed=8 total=8")]:
  try:
   if needle not in (root/rel).read_text():errors.append(rel+": missing pass")
  except OSError as exc:errors.append(str(exc))
legacy=subprocess.run([sys.executable,str(Path(__file__).with_name("check_engine013_candidate.py")),str(root/"legacy")])
if legacy.returncode:errors.append("legacy 59 checks incomplete")
if errors:
 print("ENGINE014_CANDIDATE_HOLD",mode)
 print("\n".join(errors))
 sys.exit(1)
print("ENGINE014_CANDIDATE_GATE_PASS",mode)
