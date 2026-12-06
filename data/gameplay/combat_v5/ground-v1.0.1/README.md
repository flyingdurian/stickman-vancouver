# GAMEPLAY-006 1.0.1-ground — action-owner compatibility approval

Refs #105 comment7456518934, SIM008 #118 1df65e4896ef4fae1e2457d28b4dbb620b577f3a, GP006 #113 31a781ad99f01db9d3561d9d3f046679708cb1d4, ART012 #111 86dd3d1ef95ffd6bae566336cff0eba606f84de0, ENGINE015 #110 80d0e740a05f18206c50011386e81ae24ee52468 / CI47626995098. Original project code/data, commercial redistribution/modification permitted, no external content. Additive local gameplay policy only. No engine, shared contract, existing gameplay, SIM or ART files changed.

**Approved for controlled runtime trial, NOT runtime acceptance.** Change only existing GP006 powers.slam.lift from -550 to -950 per mille, both slam_L/R. Keep intensity1500, cap1, damage28, stamina25, cooldown1800ms, all reach/poise/injury/timing/guard/immunity/grip/escape/constraint/landing and 420Ns/900J/8m/s caps. No new power, threshold or scalar impulse. Preserve original committed grip heading, no socket aim/homing, no new measured-tangent override for slam (throw's swing tangent unchanged). ART slam metadata is downward intent, not target transform or fixed velocity; its measured-tangent flag does not override original slam direction. Actual paired hand release and support, both clips contact280–430ms, release intent360ms, recovery550ms, ready930ms, zero root, marker_authorized false. No animation change; lead verifies live marker/pose/contact and clearance. Reference test authorizes clip only in synthetic fixture.

## Exact lead binding
Pin all dependencies named in policy.json. Run reference.applyPolicy(policy, pinnedGP006Rules, pinnedSIM118Policies, pinnedART012ActionMap) for a cloned GP006 rules object with exactly one leaf changed; do not write over prior deliverable. Lead's runtime at 80d0e740 commit_throw reads gp5.powers[action].lift, constructs direction=grip_heading*sqrt(1-lift^2)+UP*lift and calls launch8_grip/launch8_budget once. Bind only action=="slam" to approved effective row -950 (or load effective rules clone), keep all other fields and previous direction choice. Validate exact pins and apply once, fail closed on mismatch. No second planner or solver/force. Actual mass and segment velocities, prior impulse/work, aggregate activation residual, actual release identity and normal remain mandatory. No change to SIM contact energy or physical damage writer. Ordinary G grab/K slam, actual target footprint and unobstructed positioning; if no route, use ordinary reposition/recovery and retry with original gates, do not home to socket. No forced special ground-only hit, no threshold reduction.

## Recovery and acceptance
Actual landing stable >=120ms with support and max body speed <=1m/s; actual completed recovery blend, alive/unprotected, legal stamina/reach/cooldown and fresh constraint/activation before another grip. No reset or terminal regrip. GP006 original airborne latch and recovery timers preserved; do not fabricate airborne proof when slam is near floor, use existing runtime landing proof path. SIM008 audit linked subtotal is read-only and separates unrelated car, pregrip, fixture and stale-epoch credit. 120J dent/420J fracture, actual depths 0/.065/.17m, protected substrate and original per-body selected manifold/separation/episode rules unchanged. Require actual same-epoch qualifying subtotal >=120J plus real proxy-confirmed dent; retain earlier gates and full runtime regressions. CI baseline best linked41.252J vs120J; 4/5 trials contact, repeat grip timed out. 9kg aggregate is observed source assumption; verify actual masses each release, never substitute aggregate for per-body credit. Direction alone changes impulse-only rest energy vertical fraction 30.25% to90.25%, ~2.98x; at observed ~34–38Ns ~19–24J to58–72J diagnostic, not actual credit or guaranteed contact. The steeper angle may shorten horizontal travel; match ordinary footprint/reposition and A/B actual contact. No facade, burst, persistence, QA or packaging changes.

## Reproduce
Node18+: install exact pinned GP001/002, GP006, SIM118 and ART012 files at original paths; run node data/gameplay/combat_v5/ground-v1.0.1/tests.cjs. Also run original GP006 tests.cjs with original and effective rules through test adapter (see validation.json). V8 serialized CommonJS run, standalone Node CLI and Godot not executed. No creative or independent QA acceptance; lead trial required. No self merge.

## Executed validation and cross-check
51/51 new cases (including 36 matched scalar/work/speed comparisons), actual GP006 43/43 baseline and 43/43 effective rules, identical complete output. SIM118 actual pinned reference rerun: 41/41, 64 expected fields, 41 replay checks, 18 GP planner comparisons; all detail rows match committed trace (validation wrapper metadata excluded). Earlier GP001–005 232/232 evidence is inherited from PR113, not rerun in this narrow correction. No Godot or standalone Node CLI execution. To reproduce the two original GP006 suite runs in separate Node processes from repository root, first `node data/gameplay/combat_v5/tests.cjs`, then:

```js
// node -e '<this script>' from repository root, exact pinned files installed
const root='./data/gameplay/combat_v5/';
const key=require.resolve(root+'rules.json');
const base=require(key);
const policy=require(root+'ground-v1.0.1/policy.json');
const overlay=require(root+'ground-v1.0.1/reference.cjs');
const sim=require('./data/simulation/sim008/ground-v0.1.1/policies.json');
const art=require('./assets/art/characters/motion/ART-012/ART-012_action_map.json');
require.cache[key].exports=overlay.applyPolicy(policy,base,sim,art);
require(root+'tests.cjs'); // process-local substitution; no disk write
```
