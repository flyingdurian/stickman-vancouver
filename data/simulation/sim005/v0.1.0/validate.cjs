// SIM-005 offline reference, Node >=18, no dependencies.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const load=n=>JSON.parse(fs.readFileSync(path.join(__dirname,n),'utf8'));
const optional=p=>fs.existsSync(p)?JSON.parse(fs.readFileSync(p,'utf8')):null;
const gp=optional(path.resolve(__dirname,'../../../gameplay/combat_v1/rules.json')),sim=optional(path.resolve(__dirname,'../../sim004/v0.1.0/opponent_archetypes.json'));
const result=require('./reference.cjs')(load('policies.json'),load('scenarios.json'),gp,sim);
for(const line of fs.readFileSync(path.join(__dirname,'SHA256SUMS'),'utf8').trim().split('\n')){const [hash,name]=line.split('  ');if(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex')!==hash)throw Error('Checksum mismatch '+name)}
console.log(JSON.stringify(result,null,2));if(!gp||!sim)console.error('Upstream dependency not installed: join partially skipped.');
