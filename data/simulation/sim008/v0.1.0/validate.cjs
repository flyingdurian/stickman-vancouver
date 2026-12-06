// Node >=18. Install pinned upstream files at paths in policies.json.
// Pass exact SIM007 prior GP005 draft rules file separately.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../../../..'),load=p=>JSON.parse(fs.readFileSync(path.resolve(root,p),'utf8'));
const local=n=>JSON.parse(fs.readFileSync(path.join(__dirname,n),'utf8'));
const cfg=local('policies.json'),vec=local('scenarios.json'),old=load(cfg.dependencies.sim007.path),art=load(cfg.dependencies.art011.path),gp=load(cfg.dependencies.gp005.path),g6=load(cfg.dependencies.gp006.path);
const result=require('./reference.cjs')(cfg,vec,old,art,gp,g6);
const oldDir='data/simulation/sim007/v0.1.0/';
const prior=require(path.resolve(root,oldDir+'reference.cjs'))(old,load(oldDir+'scenarios.json'),...old.dependencies.paths.map(load),load(process.argv[2]||'data/simulation/sim008_dependencies/gp005_draft.rules.json'));
const planner=require(path.resolve(root,'data/gameplay/combat_v5/reference.cjs')).planKinetic;
const base=vec.cases.find(c=>c.id==='launch_mass_scaling').steps[0];let comparisons=0;
for(const mass_kg of [8,30,60,120,180])for(const strength_permille of [700,1000,1350])for(const speed of [0,3,7.9,8])for(const cap of [420,90]){
 const x={...base,mass_kg,strength_permille,velocity_mps:[speed,0,0],authorized_work_j:900,already_work_j:100,activation_remaining_impulse_ns:cap,activation_remaining_work_j:cap===420?900:250};
 const got=require('./reference.cjs')(cfg,{cases:[{id:'cross',kind:'launch',steps:[x],expected:{}}]},old,art,gp,g6).detail[0].actual.approved[0];
 const p=planner(g6,{launch_intent:{identity:['e1','player','act.1','npc'],flight_id:'flight',strength:strength_permille/10,intensity_permille:1000,lift_permille:0}},{contact_confirmed:true,already_applied:false,planar_normal:[1,0],velocity_mps:x.velocity_mps,mass_kg,heavy_budget_Ns:x.nominal_impulse_ns,cap_Ns:x.authorized_impulse_ns,solver_transferred_Ns:x.already_transferred_ns,energy_cap_J:x.authorized_work_j,solver_energy_J:x.already_work_j,activation_remaining_impulse_Ns:x.activation_remaining_impulse_ns,activation_remaining_work_J:x.activation_remaining_work_j});
 if(got!==Math.round((p?.budget_Ns??0)*1000)/1000)throw Error('GP006 mismatch');comparisons++;
}
for(const line of fs.readFileSync(path.join(__dirname,'SHA256SUMS'),'utf8').trim().split('\n')){const [h,n]=line.split('  ');if(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,n))).digest('hex')!==h)throw Error('checksum '+n)}
console.log(JSON.stringify({...result,prior_sim007:{cases:prior.cases,expected_fields:prior.expected_fields,metamorphic_checks:prior.metamorphic_checks},gp006_direct:comparisons},null,2));
