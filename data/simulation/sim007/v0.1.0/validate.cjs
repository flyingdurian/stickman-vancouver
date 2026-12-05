// Node >=18; install pinned upstream files in their existing paths first.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const load=p=>JSON.parse(fs.readFileSync(path.resolve(__dirname,p),'utf8'));
const cfg=load('policies.json'),vec=load('scenarios.json'),sim=load('../../sim006/v0.1.0/policies.json'),gp=load('../../../gameplay/combat_v3/rules.json'),art=load('../../../../assets/art/vehicles/damage/ART-008/sedan_wreckage_map.json'),g5=load('../../../gameplay/combat_v4/rules.json');
const result=require('./reference.cjs')(cfg,vec,sim,gp,art,g5);
const prior=require('../../sim006/v0.1.0/reference.cjs')(sim,load('../../sim006/v0.1.0/scenarios.json'),load('../../sim005/v0.1.0/policies.json'),load('../../../gameplay/combat_v2/rules.json'),gp);
for(const line of fs.readFileSync(path.join(__dirname,'SHA256SUMS'),'utf8').trim().split('\n')){const [hash,name]=line.split('  ');if(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex')!==hash)throw Error('Checksum mismatch '+name)}
console.log(JSON.stringify({...result,prior_sim006:{cases:prior.cases,expected_fields:prior.expected_fields,metamorphic_checks:prior.metamorphic_checks}},null,2));
