"use strict";
const c=require("./catalog.json");
const api=require("./reference.cjs");
function runTests(c,api){
 const {createState,apply,stats,draw,pick,validate,saveProgression,restoreProgression}=api;
 let passed=0; const test=(name,fn)=>{if(!fn())throw Error("FAIL "+name);passed++};
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 let s=createState(c),id=0;
 const run=(op,fields={},ok=true,code)=>{const prev=s,before=JSON.stringify(s);const r=apply(c,s,{op,tx:"t"+(++id),...fields});if(r.ok!==ok||(code&&r.code!==code)||JSON.stringify(prev)!==before||(!ok&&r.state!==prev))throw Error("unexpected "+op+" "+r.code);s=r.state;return r};
 test("catalog",()=>validate(c));
 test("golden tickets",()=>eq(c.encounters.map(e=>draw(42,e.id,"enc-001")),[1736,9236,3539]));
 test("ticket boundaries",()=>pick(c.encounters[0].loot,2499)===null&&pick(c.encounters[0].loot,2500)==="gp.vest.padded"&&pick(c.encounters[0].loot,9999)==="gp.vest.breakwater");
 test("starting loadout",()=>s.progression.balance===60&&stats(c,s).health===105&&stats(c,s).power===110);
 test("insufficient money",()=>!run("buy",{item:"gp.tool.spring"},false,"insufficient_money").ok);
 test("unknown item and unique not for sale",()=>!run("buy",{item:"missing"},false,"not_for_sale").ok&&!run("buy",{item:"gp.cap.showboat"},false,"not_for_sale").ok);
 test("buy and equip",()=>run("buy",{item:"gp.vest.padded"}).ok&&run("equip",{item:"gp.vest.padded"}).ok&&s.progression.balance===15&&stats(c,s).armor===12);
 test("sole copy protected",()=>!run("salvage",{item:"gp.vest.padded"},false,"no_duplicate").ok);
 const reward={encounter:"toybox.brace",seed:42,instance:"enc-001",eligible:true,completed:true};
 test("reward no drop fixed currency",()=>run("reward",reward).result.drop===null&&s.progression.balance===50);
 test("different transaction cannot repeat encounter",()=>!run("reward",reward,false,"already_claimed").ok);
 test("same transaction rejected",()=>!run("buy",{item:"gp.cap.canvas",tx:s.progression.transactions[0]},false,"duplicate_transaction").ok);
 test("bystander or incomplete encounter cannot grant",()=>!run("reward",{...reward,instance:"ordinary-1",encounter:"civilian"},false,"ineligible_encounter").ok&&!run("reward",{...reward,instance:"enc-2",completed:false},false,"ineligible_encounter").ok&&!run("reward",{...reward,instance:"enc-2",eligible:false},false,"ineligible_encounter").ok);
 test("invalid seed",()=>!run("reward",{...reward,instance:"enc-2",seed:-1},false,"invalid_seed_or_instance").ok);
 test("duplicate salvage retains equipped copy",()=>run("buy",{item:"gp.vest.padded"}).ok&&run("salvage",{item:"gp.vest.padded"}).ok&&s.progression.balance===17&&s.progression.inventory["gp.vest.padded"]===1&&s.progression.equipped.chest==="gp.vest.padded");
 const beforeReset=JSON.stringify(s.progression);
 test("progression reset preserves all except reset ledger",()=>{const r=run("reset");const p=JSON.parse(beforeReset);p.transactions.push(s.progression.transactions.at(-1));return r.result.reset_physics_requested&&eq(p,s.progression)&&!run("reward",reward,false,"already_claimed").ok});
 const saved=saveProgression(c,s);
 test("creative isolation",()=>run("mode",{mode:"creative"}).ok&&run("creative_grant",{item:"gp.cap.showboat"}).ok&&run("equip",{item:"gp.cap.showboat"}).ok&&!run("buy",{item:"gp.cap.canvas"},false,"wrong_mode").ok&&!run("reward",reward,false,"wrong_mode").ok&&!run("salvage",{item:"gp.cap.showboat"},false,"wrong_mode").ok&&saveProgression(c,s)===saved);
 test("stat caps and tradeoff",()=>{for(const i of ["gp.vest.breakwater","gp.boots.rebound","gp.tool.spring"]){run("creative_grant",{item:i});run("equip",{item:i})}const a=stats(c,s);return a.health===140&&a.power===145&&a.armor===30&&a.move_speed===106&&a.attack_rate===100});
 test("unequip",()=>run("unequip",{slot:"tool"}).ok&&stats(c,s).power===120);
 test("creative reset",()=>run("reset").ok&&Object.keys(s.creative.inventory).length===0&&stats(c,s).health===100&&saveProgression(c,s)===saved);
 test("restore progression without creative",()=>{const r=restoreProgression(c,saved);return r.mode==="progression"&&eq(r.progression,s.progression)&&Object.keys(r.creative.inventory).length===0});
 test("return to progression",()=>run("mode",{mode:"progression"}).ok&&saveProgression(c,s)===saved&&!run("creative_grant",{item:"gp.cap.showboat"},false,"wrong_mode").ok);
 test("vehicle cannot equip",()=>{run("mode",{mode:"creative"});run("creative_grant",{item:"gp.vehicle.runabout"});return !run("equip",{item:"gp.vehicle.runabout"},false,"not_equippable_or_owned").ok});
 test("inventory cap",()=>{for(let n=0;n<9;n++)run("creative_grant",{item:"gp.cap.canvas"});return !run("creative_grant",{item:"gp.cap.canvas"},false,"inventory_full").ok});
 test("overflow duplicate compensation",()=>{const q=createState(c);q.progression.inventory["gp.vest.padded"]=9;let seed=0;while(pick(c.encounters[0].loot,draw(seed,"toybox.brace","overflow"))!=="gp.vest.padded")seed++;const r=apply(c,q,{...reward,op:"reward",tx:"overflow-tx",instance:"overflow",seed});return r.ok&&r.result.drop.added===0&&r.result.drop.overflow_credits===12&&r.state.progression.balance===107&&r.state.progression.inventory["gp.vest.padded"]===9});
 test("wallet cap and rejected salvage atomic",()=>{const q=createState(c);q.progression.balance=c.currency.max_balance;q.progression.inventory["gp.cap.canvas"]=2;const a=apply(c,q,{op:"salvage",tx:"full",item:"gp.cap.canvas"});const b=apply(c,q,{...reward,op:"reward",tx:"full-reward"});return !a.ok&&a.code==="wallet_full"&&a.state===q&&b.ok&&b.result.credits===0&&b.state.progression.balance===c.currency.max_balance});
 test("invalid save rejected",()=>{const q=JSON.parse(saved);q.progression.balance=-1;try{restoreProgression(c,JSON.stringify(q));return false}catch{return true}});
 const distributions={};
 for(const e of c.encounters){
  const counts=Object.fromEntries(e.loot.map(l=>[l.item??"none",0])),exact={...counts};
  for(let t=0;t<10000;t++)exact[pick(e.loot,t)??"none"]++;
  test("exhaustive weights "+e.id,()=>e.loot.every(l=>exact[l.item??"none"]===l.weight));
  for(let j=0;j<20000;j++)counts[pick(e.loot,draw(j,e.id,"sample-"+j))??"none"]++;
  test("seeded distribution "+e.id,()=>e.loot.every(l=>Math.abs(counts[l.item??"none"]/20000-l.weight/10000)<=0.015));
  distributions[e.id]={samples:20000,counts,exact_tickets:exact}
 }
 return {passed,distributions};
}
console.log(JSON.stringify(runTests(c,api),null,2));
