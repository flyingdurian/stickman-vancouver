// QA-002 v0.1: source-level reproduction, not a browser or integration test.
// Node 18+: node tests/qa002_baseline.cjs /path/to/engine-004-checkout
// Executes exact single-line definitions from the checked-out 0.4 inputs in isolated fixtures.
function probe(base, ext) {
  function line(s, prefix) {
    const matches=s.split(/\r?\n/).filter(x=>x.startsWith(prefix));
    if(matches.length!==1) throw Error("Expected exactly one source line: "+prefix);
    return matches[0];
  }
  const definitions=["function nearest(","function blocked(","function move(","function strike(","function dodge(","function tickPerson(","function interact(","function saveGame(","function loadGame(","function boomFraction("].map(p=>line(base,p)).join("\n");
  const wrapper=line(ext,"strike=function(kick)");
  const fixture=`
    let sim=10, paused=false, phoneOpen=false, wanted=2, rainy=true, news=[], newsAt=0;
    let bounds=100, buildings=[], npcs=[], cars=[], police=[{}], keys={}, stamina=100, windup=null;
    const player={x:0,z:0,heading:0,hp:100,attackUntil:0,dodgeUntil:0,car:null,cash:150};
    const starter={}; let stored=null;
    const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z), rand=()=>.99;
    const tone=()=>{}, notify=()=>{}, reportIncident=()=>{}, renderPhone=()=>{};
    const localStorage={setItem:(k,v)=>stored=v,getItem:()=>stored};
    function npc(x,z){return {id:"fixture",name:"fixture",x,z,hp:100,downUntil:0,attackUntil:0,staggerUntil:0,lastHit:0,reaction:0,bravery:.5,aggression:.5,memory:0,trust:0,angry:false,heading:0};}
    ${definitions}
    const oldStrike=strike,oldDodge=dodge,oldTick=tickPerson;
    ${wrapper}
    function reset(){Object.assign(player,{x:0,z:0,hp:100,heading:0,attackUntil:0,dodgeUntil:0,car:null,cash:150});sim=10;stamina=100;windup=null;buildings=[];npcs=[];cars=[];keys={};wanted=2;police=[{}];}
    function punch(){strike(false);if(!windup)throw Error("No windup");sim=windup.at;const w=windup;windup=null;oldStrike(w.kick);}
    const results=[];
    function check(id,observed,expected,defect){results.push({id,observed,expectedBaseline:expected,matched:JSON.stringify(observed)===JSON.stringify(expected),kind:defect?"defect reproduced in isolation":"control"});}
    reset();npcs=[npc(0,1.5)];buildings=[{x:0,z:.75,w:2,d:.2,h:3}];punch();
    check("B01-wall-contact",{hp:npcs[0].hp,playerBlocked:blocked(0,0,.4),targetBlocked:blocked(0,1.5,.3)},{hp:76,playerBlocked:false,targetBlocked:false},true);
    reset();npcs=[npc(0,-1.5)];punch();
    check("B02-auto-facing",{hp:npcs[0].hp,heading:player.heading},{hp:76,heading:Math.PI},true);
    reset();npcs=[npc(0,3)];punch();check("B03-outside-legacy-radius",npcs[0].hp,100,false);
    reset();npcs=[npc(0,-1)];npcs[0].angry=true;keys.b=true;tickPerson(npcs[0],1/60);
    check("B04-rear-guard-refund",{hp:Math.round(player.hp*10)/10,stamina},{hp:98.2,stamina:94},true);
    reset();player.hp=8;npcs=[npc(0,1)];npcs[0].angry=true;keys.b=true;tickPerson(npcs[0],1/60);
    check("B05-lethal-before-refund",{hp:player.hp,x:player.x,z:player.z,stamina},{hp:100,x:3,z:10,stamina:100},true);
    reset();player.dodgeUntil=sim+.1;npcs=[npc(0,-1)];npcs[0].angry=true;tickPerson(npcs[0],1/60);
    check("B06-timer-only-dodge",player.hp,100,true);
    reset();player.car={x:0,z:0,heading:0,speed:0};buildings=[{x:2.5,z:0,w:1,d:1,h:3},{x:-2.5,z:0,w:1,d:1,h:3}];interact();
    check("B07-both-exits-blocked",{inCar:!!player.car,x:player.x,z:player.z},{inCar:false,x:0,z:0},true);
    reset();player.cash=321;saveGame();player.cash=1;loadGame();
    check("B08-save-scope",{cash:player.cash,wanted,police:police.length},{cash:321,wanted:0,police:0},true);
    reset();buildings=[{x:0,z:-3,w:4,d:2,h:8}];let fraction=boomFraction([0,1.25,0],[0,5,-9.5]);
    check("B09-camera-boom-obstacle",fraction>0&&fraction<1,true,false);
    return results;
  `;
  return Function(fixture)();
}
if(typeof module!=="undefined") module.exports={probe};
if(typeof require!=="undefined" && require.main===module){
  const fs=require("node:fs"),path=require("node:path");
  const root=process.argv[2];if(!root)throw Error("Provide 0.4 checkout path");
  const read=p=>fs.readFileSync(path.join(root,p),"utf8");
  const result=probe(read("builds/stickman_sandbox_03.html"),read("engine/waterfront04.js"));
  process.stdout.write(JSON.stringify(result,null,2)+"\n");
  if(result.some(x=>!x.matched)) process.exitCode=1;
}
