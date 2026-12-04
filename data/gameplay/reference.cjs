"use strict";
// GAMEPLAY-001 original offline reference, not runtime or shared schema.
function hash32(s){let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619)>>>0;return h}

function draw(seed,encounter,instance){if(!Number.isInteger(seed)||seed<0||seed>4294967295||!validKey(instance))throw Error("invalid_seed_or_instance");let x=hash32(JSON.stringify([seed,encounter,instance]));const limit=4294960000;do{x=(Math.imul(x,1664525)+1013904223)>>>0}while(x>=limit);return x%10000}

function validKey(x){return typeof x==="string"&&/^[A-Za-z0-9_.:-]{1,96}$/.test(x)}

function pick(entries,ticket){if(!Number.isInteger(ticket)||ticket<0||ticket>=10000)throw Error("invalid_ticket");let n=ticket;for(const e of entries){if(n<e.weight)return e.item;n-=e.weight}throw Error("bad_weight_total")}

function getItem(c,id){return c.items.find(x=>x.id===id)}

function getEncounter(c,id){return c.encounters.find(x=>x.id===id)}

function clone(x){return JSON.parse(JSON.stringify(x))}

function blank(c,progress){return {balance:progress?c.currency.starting_balance:0,inventory:progress?Object.fromEntries(c.inventory.starting_items.map(x=>[x,1])):{},equipped:progress?clone(c.inventory.starting_equipped):Object.fromEntries(c.inventory.slots.map(s=>[s,null])),claims:[],transactions:[]}}

function createState(c){return {version:c.version,mode:"progression",progression:blank(c,true),creative:blank(c,false)}}

function stats(c,s){const p=s[s.mode],out={};for(const [k,b] of Object.entries(c.stats)){let v=b.base;for(const id of Object.values(p.equipped)){if(id!==null)v+=getItem(c,id).modifiers[k]||0}out[k]=Math.max(b.min,Math.min(b.max,v))}return out}

function credit(c,p,amount){const before=p.balance;p.balance=Math.min(c.currency.max_balance,p.balance+amount);return p.balance-before}

function grant(c,p,i,overflow){const n=p.inventory[i.id]||0;if(n>=c.inventory.max_copies_per_item){if(!overflow)throw Error("inventory_full");return {item:i.id,added:0,overflow_credits:credit(c,p,i.duplicate_salvage)}}p.inventory[i.id]=n+1;return {item:i.id,added:1,overflow_credits:0}}

function apply(c,state,req){
 const fail=code=>({ok:false,code,state});
 if(!req||!validKey(req.tx)||state.version!==c.version||!["progression","creative"].includes(state.mode))return fail("invalid_request");
 if(req.op==="mode"){if(!["progression","creative"].includes(req.mode))return fail("invalid_mode");if(req.mode===state.mode)return fail("already_in_mode");const n=clone(state);n.mode=req.mode;return {ok:true,code:"mode_changed",state:n}}
 const current=state[state.mode];if(current.transactions.includes(req.tx))return fail("duplicate_transaction");
 const n=clone(state),p=n[n.mode],i=getItem(c,req.item);let result={};
 switch(req.op){
 case "buy":
  if(n.mode!=="progression")return fail("wrong_mode");
  if(!i||i.buy_price===null)return fail("not_for_sale");
  if(p.balance<i.buy_price)return fail("insufficient_money");
  if((p.inventory[i.id]||0)>=c.inventory.max_copies_per_item)return fail("inventory_full");
  p.balance-=i.buy_price;result=grant(c,p,i,false);break;
 case "salvage":
  if(n.mode!=="progression")return fail("wrong_mode");
  if(!i||(p.inventory[i.id]||0)<2)return fail("no_duplicate");
  if(p.balance+i.duplicate_salvage>c.currency.max_balance)return fail("wallet_full");
  p.inventory[i.id]--;result={credits:credit(c,p,i.duplicate_salvage)};break;
 case "equip":
  if(!i||!i.slot||!p.inventory[i.id])return fail("not_equippable_or_owned");
  p.equipped[i.slot]=i.id;break;
 case "unequip":
  if(!c.inventory.slots.includes(req.slot))return fail("invalid_slot");
  p.equipped[req.slot]=null;break;
 case "reward":{
  if(n.mode!=="progression")return fail("wrong_mode");
  const e=getEncounter(c,req.encounter);
  if(!e||req.eligible!==true||req.completed!==true||!validKey(req.instance))return fail("ineligible_encounter");
  if(p.claims.includes(req.instance))return fail("already_claimed");
  let ticket;try{ticket=draw(req.seed,e.id,req.instance)}catch{return fail("invalid_seed_or_instance")}
  const id=pick(e.loot,ticket);p.claims.push(req.instance);
  result={ticket,credits:credit(c,p,e.credits),drop:id===null?null:grant(c,p,getItem(c,id),true)};break;
 }
 case "creative_grant":
  if(n.mode!=="creative")return fail("wrong_mode");
  if(!i)return fail("unknown_item");
  if((p.inventory[i.id]||0)>=c.inventory.max_copies_per_item)return fail("inventory_full");
  result=grant(c,p,i,false);break;
 case "reset":
  if(n.mode==="creative"){p.inventory={};p.equipped=blank(c,false).equipped}
  result={reset_physics_requested:true};break;
 default:return fail("unknown_operation");
 }
 p.transactions.push(req.tx);
 return {ok:true,code:"accepted",state:n,result}
}

function saveProgression(c,s){return JSON.stringify({version:c.version,progression:s.progression})}

function restoreProgression(c,serialized){
 const z=JSON.parse(serialized),p=z.progression;
 if(z.version!==c.version||!p||!Number.isInteger(p.balance)||p.balance<0||p.balance>c.currency.max_balance||!p.inventory||!p.equipped||!Array.isArray(p.claims)||!Array.isArray(p.transactions))throw Error("invalid_save");
 for(const [id,count] of Object.entries(p.inventory)){if(!getItem(c,id)||!Number.isInteger(count)||count<1||count>c.inventory.max_copies_per_item)throw Error("invalid_inventory")}
 if(Object.keys(p.equipped).length!==c.inventory.slots.length)throw Error("invalid_slots");
 for(const slot of c.inventory.slots){const id=p.equipped[slot];if(id!==null&&(!getItem(c,id)||getItem(c,id).slot!==slot||!p.inventory[id]))throw Error("invalid_equipment")}
 for(const a of [p.claims,p.transactions])if(a.some(x=>!validKey(x))||new Set(a).size!==a.length)throw Error("invalid_ledger");
 const s=createState(c);s.progression=clone(p);return s
}

function validate(c){
 const check=(b,msg)=>{if(!b)throw Error(msg)};
 check(c.items.length>=8&&c.items.length<=12,"catalog_size");
 check(new Set(c.items.map(i=>i.id)).size===c.items.length,"unique_items");
 check(new Set(c.encounters.map(e=>e.id)).size===c.encounters.length,"unique_encounters");
 check(c.encounters.length>=2&&c.encounters.length<=3,"encounter_count");
 check(c.inventory.wearable_slots.length===3,"wearable_count");
 for(const [k,b] of Object.entries(c.stats))check([b.min,b.base,b.max].every(Number.isInteger)&&b.min<=b.base&&b.base<=b.max,"stat_bounds "+k);
 for(const i of c.items){
 check(c.rarity.includes(i.rarity)&&!!c.visuals[i.visual_ref],"item_refs "+i.id);
 check(["wearable","tool","vehicle"].includes(i.kind),"kind");
 check(i.kind==="wearable"?c.inventory.wearable_slots.includes(i.slot):i.kind==="tool"?i.slot==="tool":i.slot===null,"slot "+i.id);
 check(Number.isInteger(i.duplicate_salvage)&&i.duplicate_salvage>0&&(i.buy_price===null||(Number.isInteger(i.buy_price)&&i.buy_price>i.duplicate_salvage)),"price "+i.id);
 for(const [k,v] of Object.entries(i.modifiers))check(!!c.stats[k]&&Number.isInteger(v),"modifier "+i.id)
 }
 check(c.rarity.every(r=>c.items.some(i=>i.rarity===r)),"rarity coverage");
 for(const e of c.encounters){check(Number.isInteger(e.credits)&&e.credits>0,"credits");check(e.loot.reduce((a,b)=>a+b.weight,0)===10000,"weight_sum");check(new Set(e.loot.map(l=>l.item)).size===e.loot.length,"unique_loot");check(e.loot.every(l=>Number.isInteger(l.weight)&&l.weight>0&&(l.item===null||getItem(c,l.item))),"loot_refs");check(e.equipped.every(x=>getItem(c,x)&&getItem(c,x).slot),"equipped_refs");check(new Set(e.equipped.map(x=>getItem(c,x).slot)).size===e.equipped.length,"equipped_slots")}
 restoreProgression(c,saveProgression(c,createState(c)));return true
}
module.exports={createState,apply,stats,draw,pick,validate,saveProgression,restoreProgression};
