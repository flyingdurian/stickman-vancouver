// QA-003 v0.1: offline numerical evidence checker; not engine implementation.
function validate(t){
 const out=[],check=(id,ok,detail)=>out.push({id,status:ok===null?"BLOCKED":ok?"PASS":"FAIL",detail});
 const finite=x=>typeof x==="number"&&Number.isFinite(x);
 const vec=x=>Array.isArray(x)&&x.length===3&&x.every(finite);
 const norm=x=>Math.hypot(...x),add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,m)=>a.map(v=>v*m);
 const lim=t.limits||{},cap=k=>finite(lim[k])&&lim[k]>=0;
 const frames=t.frames, pairs=t.pairs, contacts=t.contacts;
 const present=a=>Array.isArray(a)&&a.length>0;
 const samples=present(frames)&&frames.every(f=>finite(f.tick)&&Array.isArray(f.actors)&&Array.isArray(f.seats)&&Array.isArray(f.ragdollIds)&&finite(f.voices)&&f.voices>=0&&Array.isArray(f.staticBodies));
 check("metadata",!!(t.commit&&t.buildSha256&&/^[0-9a-f]{64}$/i.test(t.buildSha256)&&t.artifact&&t.platform&&t.renderer&&finite(t.fixedDt)&&t.fixedDt>0),"Require commit, build hash, source artifact, platform, renderer, positive fixed timestep.");
 check("sample_coverage",samples?frames.every((f,i)=>i===0||f.tick===frames[i-1].tick+1):null,"Consecutive physics samples only; missing interval blocks whole-run claims.");
 if(!samples){for(const id of ["finite","budgets","identity","seats","penetration","joint_error","static","recovery"])check(id,null,"Missing/invalid frames");}
 else{
  const actors=frames.flatMap(f=>f.actors);
  check("finite",actors.length?actors.every(a=>vec(a.position)&&vec(a.velocity)&&finite(a.hp)&&finite(a.penetrationM)&&a.penetrationM>=0&&(!a.joints||Array.isArray(a.joints)&&a.joints.every(vec))):null,"Finite actor states; joint coverage checked separately.");
  check("budgets",["actors","ragdolls","voices"].every(cap)?frames.every(f=>f.actors.length<=lim.actors&&f.ragdollIds.length<=lim.ragdolls&&f.voices<=lim.voices):null,"Use lead-declared caps; no inferred limits.");
  check("identity",frames.every(f=>{const ids=f.actors.map(a=>a.id);return ids.every(x=>typeof x==="string"&&x.length>0)&&new Set(ids).size===ids.length&&new Set(f.ragdollIds).size===f.ragdollIds.length&&f.ragdollIds.every(id=>ids.includes(id));}),"Unique live IDs; every ragdoll owned by live actor.");
  check("seats",frames.every(f=>{const keys=f.seats.map(s=>JSON.stringify([s.vehicle,s.seat]));const occ=f.seats.filter(s=>s.actor!=null).map(s=>s.actor);return f.seats.every(s=>typeof s.vehicle==="string"&&typeof s.seat==="string")&&new Set(keys).size===keys.length&&new Set(occ).size===occ.length&&occ.every(id=>f.actors.some(a=>a.id===id));}),"Unique seat and occupant; no dangling seat owner.");
  check("penetration",cap("penetrationM")&&actors.length?actors.every(a=>finite(a.penetrationM)&&a.penetrationM<=lim.penetrationM):null,"All sampled body penetration <= declared tolerance; tag transient allowance in source artifact or run settled interval.");
  const rag=frames.flatMap(f=>f.ragdollIds.map(id=>f.actors.find(a=>a.id===id)));
  check("joint_error",cap("jointErrorM")&&rag.length?rag.every(a=>a&&Array.isArray(a.joints)&&a.joints.length===18&&a.joints.every(vec)&&finite(a.maxJointErrorM)&&a.maxJointErrorM>=0&&a.maxJointErrorM<=lim.jointErrorM):null,"18 finite joints and declared max link error for every sampled ragdoll.");
  const s0=frames[0].staticBodies;
  check("static",s0.length?frames.every(f=>f.staticBodies.length===s0.length&&s0.every(b=>{const c=f.staticBodies.find(x=>x.id===b.id);return c&&vec(b.position)&&vec(c.position)&&norm(sub(c.position,b.position))<=1e-9&&finite(b.yaw)&&c.yaw===b.yaw})):null,"Static fixture transforms unchanged.");
  const zero=actors.filter(a=>a.hp<=0);
  check("recovery",zero.length?zero.every(a=>["down","recovering","dead"].includes(a.state)):null,"Zero HP cannot remain inert; declared terminal state allowed, live usability still manual.");
 }
 check("contact",present(contacts)?contacts.every(c=>typeof c.actionId==="string"&&typeof c.target==="string"&&finite(c.damage)&&c.damage>=0&&vec(c.impulse)&&(!c.obstructed&&!c.outOfRange||c.damage===0&&norm(c.impulse)===0)&&(!c.guard||finite(c.decisionTick)&&finite(c.damageTick)&&c.decisionTick<=c.damageTick&&c.preDamageDecision===true)):null,"No damage/impulse on wall/range misses; guard decision recorded before HP mutation.");
 if(present(contacts)){const hits=contacts.filter(c=>c.damage>0||vec(c.impulse)&&norm(c.impulse)>0);check("dedupe",new Set(hits.map(c=>JSON.stringify([c.actionId,c.target]))).size===hits.length,"At most one result per action and target (one run, globally unique action IDs).");}else check("dedupe",null,"No contact records");
 const eligible=present(pairs)?pairs.filter(p=>p.isolated===true):[];
 const pairValid=p=>Array.isArray(p.bodies)&&p.bodies.length===2&&p.bodies.every(b=>finite(b.mass)&&b.mass>0&&vec(b.before)&&vec(b.after)&&vec(b.externalImpulse));
 check("pair_momentum",eligible.length&&cap("momentumError")?eligible.every(p=>{if(!pairValid(p))return false;const j=p.bodies.map(b=>sub(mul(sub(b.after,b.before),b.mass),b.externalImpulse));return norm(add(j[0],j[1]))<=lim.momentumError&&j.every(x=>norm(x)>0)}):null,"Isolated two movable bodies: both respond; residual pair momentum within tolerance after subtracting measured external impulses.");
 check("impulse_bound",cap("impulse")&&eligible.length?eligible.every(p=>pairValid(p)&&p.bodies.every(b=>norm(sub(mul(sub(b.after,b.before),b.mass),b.externalImpulse))<=lim.impulse)):null,"Declared impulse cap; no energy-conservation assertion.");
 return out;
}
function selfTest(){
 const actor=(id)=>({id,position:[0,0,0],velocity:[0,0,0],hp:100,penetrationM:0,state:"standing"});
 const t={commit:"fixture",buildSha256:"0".repeat(64),artifact:"synthetic checker self-test only",platform:"synthetic",renderer:"synthetic",fixedDt:1/60,limits:{actors:2,ragdolls:1,voices:4,penetrationM:.02,jointErrorM:.05,momentumError:.001,impulse:10},frames:[{tick:0,actors:[actor("a"),actor("b")],seats:[],ragdollIds:[],voices:1,staticBodies:[{id:"w",position:[0,0,0],yaw:0}]}],contacts:[{actionId:"a:1",target:"b",damage:0,impulse:[0,0,0],obstructed:true}],pairs:[{isolated:true,bodies:[{mass:2,before:[1,0,0],after:[0,0,0],externalImpulse:[0,0,0]},{mass:1,before:[0,0,0],after:[2,0,0],externalImpulse:[0,0,0]}]}]};
 const get=(r,id)=>r.find(x=>x.id===id).status;
 const cases=[];const expect=(name,id,want,obj)=>{let actual=get(validate(obj),id);cases.push({name,id,expected:want,actual,matched:want===actual});};
 expect("balanced pair","pair_momentum","PASS",t);expect("clean frame","identity","PASS",t);expect("missing ragdoll evidence","joint_error","BLOCKED",t);
 const bad=JSON.parse(JSON.stringify(t));bad.pairs[0].bodies[1].after=[0,0,0];bad.frames[0].actors[1].id="a";bad.frames[0].voices=5;bad.contacts[0].damage=1;
 expect("one-sided response","pair_momentum","FAIL",bad);expect("duplicate id","identity","FAIL",bad);expect("voice overflow","budgets","FAIL",bad);expect("wall damage","contact","FAIL",bad);
 const missing={...t,limits:{}};expect("missing caps","budgets","BLOCKED",missing);
 return cases;
}
if(typeof module!=="undefined")module.exports={validate,selfTest};
if(typeof require!=="undefined"&&require.main===module){const fs=require("node:fs");if(process.argv[2]==="--self-test"){const r=selfTest();console.log(JSON.stringify(r,null,2));if(r.some(x=>!x.matched))process.exitCode=1;}else{if(!process.argv[2])throw Error("Provide candidate evidence JSON or --self-test");const r=validate(JSON.parse(fs.readFileSync(process.argv[2],"utf8")));console.log(JSON.stringify(r,null,2));if(r.some(x=>x.status!=="PASS"))process.exitCode=1;}}
