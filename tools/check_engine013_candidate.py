#!/usr/bin/env python3
"""Fail closed on incomplete ENGINE-013 engineering evidence. No creative sign-off."""
import json,sys
from pathlib import Path
root=Path(sys.argv[1])
required={
    "controls-results.json": {
        "stylized_four_rigs","audio_bank_loaded","held_w_planted",
        "ordinary_jjk","ordinary_jl","high_kick_contact","high_kick_physical_launch",
        "held_throttle_no_extra_damage","repeated_front_contacts",
        "terminal_visual_stage","genuine_deep_stage","glass_transition",
        "wheel_transition","genuine_component_debris","new_audio_contact_events",
        "four_hud_safe_views","inspection_disclosed_alternative",
        "terminal_zero_propulsion","exit_after_damage","reset_restores_integrity",
        "no_script_errors","no_shutdown_leak",
    },
    "regression/controls-results.json": {
        "parked_cycle_0","parked_cycle_1","parked_cycle_2","weak_breakthrough",
        "weak_panel_movement","cargo_secondary","weak_exit_stable",
        "rear_contact","contact_side_L","contact_side_R","steering_side_L","steering_side_R",
        "step_heavy_bounded_root","step_heavy_collision_clipped",
        "focus_grounded_kick","focus_grounded_kick_L","focus_grounded_strike","focus_grounded_strike_L",
        "empty_parry_expires","actual_parry","same_target_counter","evade",
        "earned_defeat","earned_paddle_purchase","paddle_contact_after_reset","paddle_recovery",
        "single_contact_authority","no_script_errors","no_shutdown_leak",
        # These must be added as actual ordinary-input checks, not hand-authored true.
        "severe_rear_progression","severe_side_door_detach","damaged_wheel_detach",
        "mixed_region_same_vehicle","late_post_cutout_contact","bowling_chain",
        "functional_injury_contrast","npc_commitment_fairness",
    }
}
errors=[]
for rel,keys in required.items():
    try:
        data=json.loads((root/rel).read_text())
        assert isinstance(data,dict)
    except (OSError,ValueError,AssertionError) as e:
        errors.append(f"{rel}: unavailable/invalid: {e}")
        continue
    errors.extend(f"{rel}: missing or not true: {k}" for k in sorted(keys) if data.get(k) is not True)
    errors.extend(f"{rel}: failed check: {k}" for k,v in data.items() if v is not True and k not in keys)
if errors:
    print("ENGINE013_CANDIDATE_HOLD")
    print("\n".join(errors))
    sys.exit(1)
print("ENGINE013_CANDIDATE_ENGINEERING_GATE_PASS")
