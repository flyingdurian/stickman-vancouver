// QA-003 v0.1. Independent checkpoint probes, NOT a browser/gameplay run.
// node tests/qa003_checkpoint.cjs /path/to/pinned-05a-checkout
function probe(core,runtime,base,waterfront,rigMeta){
 const line=(s,p)=>{const a=s.split(/\r?\n/).filter(x=>x.startsWith(p));if(a.length!==1)throw Error("source marker: "+p);return a[0]};
 const baseLines=base.split(/\r?\n/),start=baseLines.findIndex(x=>x.startsWith("function update(dt)")),end=baseLines.findIndex((x,i)=>i>start&&x.startsWith("// Software 3D renderer"));
 if(start<0||end<0)throw Error("base update markers");
 const defs=["function nearest(","function blocked(","function move(","function interact("].map(p=>line(base,p)).join("\n");
 const physics=["const I=new Float32Array","function pose(","const children=rig.map","function stepDoll("].map(p=>line(waterfront,p)).join("\n");
 const joints=JSON.parse(rigMeta).joint_transforms.slice().sort((a,b)=>a.joint_index-b.joint_index);
 const rig=joints.map(j=>({name:j.name,p:joints.findIndex(k=>k.name===j.parent),t:j.local_translation_m}));
 if(rig.length!==18)throw Error("rig not 18 joints");
 return Function("rig",`
 ${core}
 let sim=10,paused=false,phoneOpen=false,angle=0,wanted=0,heat=0,buildings=[],bounds=100,npcs=[],cars=[],police=[],keys={};
 const window={},starter={},events=[];
 const player={x:0,z:0,heading:0,hp:100,attackUntil:0,dodgeUntil:0,car:null,cash:150,moving:0,phase:0};
 const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
 const tickWorld=()=>{},notify=()=>{},tone=()=>{},reportIncident=()=>{},waypoint=()=>({x:40,z:40}),roads=[0],choose=a=>a[0];
 let strike=()=>{},dodge=()=>{},tickPerson=()=>false;
 ${defs}
 ${baseLines.slice(start,end).join("\n")}
 ${physics}
 ${runtime}
 const results=[];
 function reset(){window.engine05.reset();sim=10;paused=false;phoneOpen=false;angle=0;wanted=0;buildings=[];npcs=[];cars=[];keys={};Object.assign(player,{x:0,z:0,heading:0,hp:100,car:null,moving:0,phase:0});jumpY=jumpV=0;jumpHeld=false;ragAccumulator=0;}
 function n(x,z){return {id:"npc",name:"fixture",x,z,heading:Math.PI,hp:100,height:1,phase:0,moving:0,reaction:0,bravery:.5,aggression:.5,memory:0,trust:0,fear:0,timer:999,target:{x,z},downUntil:0,attackUntil:0,dodgeUntil:0,staggerUntil:0};}
 function log(id,expected,observed,ok){results.push({id,expected,observed,status:ok?"PASS":"FAIL"});}
 function step(seconds){for(let i=0;i<Math.ceil(seconds*120);i++)update(1/120);}
 function punch(target){npcs=[target];strike(false);step(.7);return target.hp;}
 reset();let q=n(0,3);log("A01","out of range: no damage",punch(q),q.hp===100);
 reset();q=n(0,.6);let hp=punch(q);let hits=window.engine05.events().filter(e=>e.actor==="player"&&e.kind==="hit").length;log("A02","close: one hit, HP 81",{hp,hits},hp===81&&hits===1);
 reset();q=n(0,.65);buildings=[{x:0,z:.325,w:2,d:.08,h:3}];hp=punch(q);log("A03","wall: no damage",hp,hp===100);
 reset();q=n(0,-.6);hp=punch(q);log("A04","rear: no auto-turn, no damage",{hp,heading:player.heading},hp===100&&player.heading===0);
 // Exact core resolution + actual runtime HP write, controlled synthetic contact.
 function guardCase(hp,heading,guard,stamina){reset();const attacker=n(0,.6);player.hp=hp;player.heading=heading;const s=combatState(player);s.guard=guard;s.stamina=stamina;const a={kind:"punch",resolved:false};const hit={target:body(player),part:"torso"};const out=C.resolve(a,hit,s,sim,origin(attacker));hitResult(attacker,player,hit,out);return {kind:out.kind,hp:player.hp,stamina:s.stamina,down:player.downUntil>sim,alive:alive(player)};}
 let g=guardCase(8,0,true,100);log("A05","front guard at 8HP: 5HP, no lethal reset",g,g.kind==="guard"&&g.hp===5&&g.stamina===90&&!g.down);
 g=guardCase(100,Math.PI,true,100);log("A06","rear guard: full 19 damage",g,g.kind==="hit"&&g.hp===81&&g.stamina===100);
 g=guardCase(2,0,true,100);log("A07","if chip damage kills, down/recovery path must activate (or HP remain positive)",g,g.hp>0||g.down);
 reset();const att=n(0,.6);const s=combatState(player);s.evadeUntil=sim+.1;let a={kind:"punch",resolved:false},hit={target:body(player),part:"torso"};let out=C.resolve(a,hit,s,sim,origin(att));let dup=C.resolve(a,hit,s,sim,origin(att));log("A08","timed evade zero damage; duplicate null",{out,duplicate:dup},out.kind==="evade"&&out.damage===0&&dup===null);
 // Actual lab vehicle update, with other vehicle static and no unrelated traffic/NPC updates.
 reset();let c={x:0,z:0,heading:0,speed:10,ai:false,owned:true},other={x:0,z:2.6,heading:0,speed:0,ai:false};player.car=c;cars=[c,other];keys.w=true;update(1/30);log("V01","both movable cars respond to contact",{a:{z:c.z,speed:c.speed},b:{z:other.z,speed:other.speed}},Math.abs(other.speed)>0||other.z!==2.6);
 reset();c={x:0,z:0,heading:0,speed:0,ai:false,owned:true};player.car=c;cars=[c];buildings=[{x:2.5,z:0,w:1,d:1,h:3},{x:-2.5,z:0,w:1,d:1,h:3}];interact();log("V02","both exits blocked: stay seated or clear safe point",{seated:!!player.car,x:player.x,z:player.z},!!player.car||dist(player,c)>1.45);
 reset();c={x:0,z:1,heading:0,speed:1,ai:true,owned:false};cars=[c];interact();log("V03","permitted simulated slow entry succeeds, seat assigned",{seated:player.car===c,owned:c.owned,speed:c.speed},player.car===c&&c.owned&&c.speed===0);
 // Passive doll solver with real sidecar joint translations, not GLB render validation.
 for(const wall of [false,true]){reset();q=n(0,0);q.pushX=4;q.pushZ=2;if(wall)buildings=[{x:1.3,z:0,w:.2,d:8,h:4}];const d=startDoll(q);let finite=true,penetration=0,maxLinkError=0;for(let i=0;i<240;i++){stepDoll(q,d,1/60);finite=finite&&d.p.every(p=>p.every(Number.isFinite));for(let j=1;j<d.p.length;j++){let p=d.p[j],r=j===5?.21:.065;if(blocked(p[0],p[2],r)||p[1]<r-1e-7)penetration++;}for(const [a,b,l] of d.links){maxLinkError=Math.max(maxLinkError,Math.abs(Math.hypot(...sub(d.p[a],d.p[b]))-l));}}log(wall?"R02":"R01","240 ticks: finite joints, no sampled floor/wall penetration",{finite,penetration,maxLinkErrorM:maxLinkError},finite&&penetration===0);}
 return results;
 `)(rig);
}
if(typeof module!=="undefined")module.exports={probe};
if(typeof require!=="undefined"&&require.main===module){const fs=require("node:fs"),path=require("node:path");const root=process.argv[2];if(!root)throw Error("Provide pinned 0.5A checkout");const read=p=>fs.readFileSync(path.join(root,p),"utf8");const results=probe(...["engine/combat05.js","engine/combat05_runtime.js","builds/stickman_sandbox_03.html","engine/waterfront04.js","assets/art/characters/stickman_base.rig.json"].map(read));console.log(JSON.stringify(results,null,2));if(results.some(x=>x.status==="FAIL"))process.exitCode=1;}
