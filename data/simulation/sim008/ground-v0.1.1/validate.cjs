// Node >=18. Supply exact pinned files from policies.json, in this order.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const args=process.argv.slice(2);
if(args.length!==4)throw Error('usage: node validate.cjs GP006-rules.json GP006-reference.cjs SIM008-policies.json ART013-environment-map.json');
const load=p=>JSON.parse(fs.readFileSync(p,'utf8')),local=n=>load(path.join(__dirname,n));
const result=require('./reference.cjs')(local('policies.json'),local('scenarios.json'),load(args[0]),load(args[2]),load(args[3]),require(path.resolve(args[1])).planKinetic);
if(JSON.stringify(result.detail)!==JSON.stringify(local('validation.json').detail))throw Error('trace mismatch');
for(const line of fs.readFileSync(path.join(__dirname,'SHA256SUMS'),'utf8').trim().split('\n')){const [h,n]=line.split('  ');if(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,n))).digest('hex')!==h)throw Error('checksum '+n)}
console.log(JSON.stringify({result:result.result,cases:result.cases,expected_fields:result.expected_fields,replay_checks:result.replay_checks,planner_comparisons:result.planner_comparisons},null,2));
