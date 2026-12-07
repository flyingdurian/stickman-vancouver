// Node >=18, no dependencies. Local reference only; requires upstream pinned SIM005 and GP003/004 files.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const load=p=>JSON.parse(fs.readFileSync(path.resolve(__dirname,p),'utf8'));
const cfg=load('policies.json'),vec=load('scenarios.json'),old=load('../../sim005/v0.1.0/policies.json'),gp=load('../../../gameplay/combat_v2/rules.json'),g4=load('../../../gameplay/combat_v3/rules.json');
const report=require('./reference.cjs')(cfg,vec,old,gp,g4);
const prior=require('../../sim005/v0.1.0/reference.cjs')(old,load('../../sim005/v0.1.0/scenarios.json'),load('../../../gameplay/combat_v1/rules.json'),load('../../sim004/v0.1.0/opponent_archetypes.json'));
for(const line of fs.readFileSync(path.join(__dirname,'SHA256SUMS'),'utf8').trim().split('\n')){const [hash,name]=line.split('  ');if(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex')!==hash)throw Error('Checksum mismatch '+name)}
console.log(JSON.stringify({...report,prior_sim005:{cases:prior.cases,expected_fields:prior.expected_fields,metamorphic_checks:prior.metamorphic_checks}},null,2));
