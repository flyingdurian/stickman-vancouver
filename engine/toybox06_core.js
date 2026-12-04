/* ENGINE-006 provisional lead-owned toybox progression. No shared schema change. */
const Toybox06=(()=>{
 const catalog=Object.freeze({cap:{name:'Harbour cap',slot:'head',price:45,rarity:'Common',armor:.08},vest:{name:'Impact vest',slot:'chest',price:90,rarity:'Rare',armor:.25},boots:{name:'Spring boots',slot:'feet',price:110,rarity:'Rare',power:1.22},gloves:{name:'Rebound gloves',slot:'tool',price:140,rarity:'Epic',power:1.5}});
 const create=()=>({cash:60,owned:[],equipped:{},granted:[],mode:'progression',round:1});
 function buy(s,id){const x=catalog[id];if(!x||s.owned.includes(id)||s.mode==='progression'&&s.cash<x.price)return false;if(s.mode==='progression')s.cash-=x.price;s.owned.push(id);return true}
 function equip(s,id){const x=catalog[id];if(!x||!s.owned.includes(id))return false;s.equipped[x.slot]=id;return true}
 function reward(s,instance,archetype){if(s.mode!=='progression'||s.granted.includes(instance)||!['toybox.brace','toybox.rebound'].includes(archetype))return null;s.granted.push(instance);const id=archetype==='toybox.brace'?'vest':'gloves',amount=archetype==='toybox.brace'?75:120;s.cash+=amount;if(!s.owned.includes(id))s.owned.push(id);else s.cash+=Math.floor(catalog[id].price/3);return {id,amount}}
 function stats(s){let armor=0,power=1;for(const id of Object.values(s.equipped)){const x=catalog[id];if(x){armor+=x.armor||0;power*=x.power||1}}return {armor:Math.min(.5,armor),power:Math.min(1.8,power)}}
 function reset(s){s.round++;return s}
 return {catalog,create,buy,equip,reward,stats,reset};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Toybox06;
