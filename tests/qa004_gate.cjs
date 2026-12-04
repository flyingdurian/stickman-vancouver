// QA-004 v0.1 — offline acceptance evidence checker. No engine dependency.
// node tests/qa004_gate.cjs --self-test
// node tests/qa004_gate.cjs candidate.json [artifact-root]
function evaluate(e, catalog, hashArtifact){
 const out=[],check=(id,ok,detail)=>out.push({id,status:ok===null?"BLOCKED":ok?"PASS":"FAIL",detail});
 const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
 const str=x=>typeof x==="string"&&x.trim().length>0;
 const sha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/i.test(x);
 const commit=x=>typeof x==="string"&&/^[a-f0-9]{40}$/i.test(x);
 const pos=x=>typeof x==="number"&&Number.isFinite(x)&&x>0;
 const nonneg=x=>typeof x==="number"&&Number.isFinite(x)&&x>=0;
 const all=(a,f)=>Array.isArray(a)&&a.length>0&&a.every(f);
 const unique=a=>new Set(a).size===a.length;
 const statusBool=(x,fn)=>x===undefined||x===null?null:!!fn(x);
 const b=e.build||{};
 check("build_identity",obj(e.build)?commit(b.commit)&&str(b.id)&&sha(b.projectHash)&&sha(b.sceneHash)&&str(b.engine)&&str(b.engineVersion)&&str(b.backend)&&str(b.buildLog)&&sha(b.templateHash)&&str(b.source):null,"Pinned build, project, scene, template, toolchain and build logs required.");
 const artifacts=Array.isArray(e.artifacts)?e.artifacts:[];
 const native=artifacts.filter(a=>a.kind==="native"),web=artifacts.filter(a=>a.kind==="web");
 check("dual_export",artifacts.length?native.length===1&&web.length===1&&artifacts.every(a=>a.commit===b.commit&&a.buildId===b.id&&a.projectHash===b.projectHash&&a.sceneHash===b.sceneHash&&str(a.platform)&&str(a.path)&&sha(a.sha256)&&pos(a.bytes))&&unique(artifacts.map(a=>a.path)):null,"Both native and web exports must identify same source, build and scene; fallback-only is not parity.");
 for(const a of artifacts){
  let actual=null;try{actual=hashArtifact?hashArtifact(a.path):null;}catch(err){check("artifact:"+a.kind,false,"Artifact verification error: "+String(err));continue;}
  check("artifact:"+a.kind,actual===null?null:actual.sha256===a.sha256&&actual.bytes===a.bytes,"Independent local byte hash and byte size (not manifest echo).");
 }
 const paths=e.launches||{};
 for(const kind of ["native","web"]){
  const l=paths[kind];
  check("launch:"+kind,statusBool(l,x=>x.buildId===b.id&&x.artifactSha256===(kind==="native"?native[0]?.sha256:web[0]?.sha256)&&str(x.platform)&&str(x.evidence)&&x.cleanDevice===true&&x.playable===true&&x.editorRequired===false&&x.developerSetup===false&&x.normalInput===true&&nonneg(x.secondsToControl)&&Number.isInteger(x.actions)&&x.actions>=1),"Actual clean-device launch, controls and friction record. No editor or developer setup.");
 }
 const route=e.directorRoute;
 check("director_route",route?route==="native"&&paths.native?.deliveryVerified===true||route==="web"&&paths.web?.deliveryVerified===true&&paths.web?.https===true&&paths.web?.restricted===true&&paths.web?.authorizedLaunch===true&&paths.web?.unauthorizedDenied===true&&paths.web?.directAssetsProtected===true&&str(paths.web?.accessEvidence):null,"Director route verified; hosted link requires restricted HTTPS and authorized/unauthorized/direct-asset checks. No public or paid deployment authorization inferred.");
 const required=["contact","guard","retaliation","ragdoll","destruction","vehicle","loot","shop","equip","reset","save","audio","input"];
 const parity=e.parity;
 check("feature_parity",statusBool(parity,p=>p.sameInitialScene===true&&str(p.seed)&&all(p.features,f=>required.includes(f.id)&&f.native==="PASS"&&f.web==="PASS"&&str(f.nativeEvidence)&&str(f.webEvidence)&&f.invariantMatch===true)&&unique(p.features.map(f=>f.id))&&required.every(id=>p.features.some(f=>f.id===id))),"Paired actual feature evidence; a reported PASS still needs independent human review of the cited artifacts.");
 function stats(a){if(!all(a,pos))return null;const s=a.slice().sort((x,y)=>x-y),p=q=>s[Math.ceil(q*s.length)-1];return {count:s.length,meanFPS:1000*s.length/s.reduce((x,y)=>x+y,0),p50:p(.5),p95:p(.95),p99:p(.99),max:s[s.length-1],over33_3:s.filter(x=>x>33.3).length,over50:s.filter(x=>x>50).length};}
 const benchmarks=e.benchmarks||{};
 for(const kind of ["native","web"]){
  const runs=benchmarks[kind]; const workloads=["baseline","active","debris"];
  check("benchmark_coverage:"+kind,statusBool(runs,a=>all(a,x=>workloads.includes(x.workload)&&str(x.hardware)&&str(x.renderer)&&str(x.backend)&&str(x.resolution)&&str(x.evidence)&&x.realtime===true&&x.warmupSeconds>=10&&x.durationSeconds>=60&&stats(x.frameMs)!==null&&all(x.physicsTickMs,nonneg)&&nonneg(x.tickOverruns)&&nonneg(x.peakBodies))&&unique(a.map(x=>x.workload))&&workloads.every(w=>a.some(x=>x.workload===w))),"Actual separate real-time frame and physics measurements per workload, 60 seconds after warmup.");
  if(Array.isArray(runs))for(const x of runs){const s=stats(x.frameMs);if(s)out.push({id:"metrics:"+kind+":"+x.workload,status:"MEASURED",metrics:s});}
 }
 const budgets=e.performanceBudget;
 for(const kind of ["native","web"]){
  const runs=benchmarks[kind],lim=budgets?.[kind];
  check("performance_budget:"+kind,!lim||!Array.isArray(runs)||runs.length===0?null:str(lim.approvedReference)&&pos(lim.maxP95Ms)&&pos(lim.maxP99Ms)&&nonneg(lim.maxTickOverruns)&&runs.every(x=>{const s=stats(x.frameMs);return s&&s.p95<=lim.maxP95Ms&&s.p99<=lim.maxP99Ms&&x.tickOverruns<=lim.maxTickOverruns;}),"Lead-approved platform/workload budget, not an invented FPS threshold.");
 }
 const audio=e.audio||{};
 for(const kind of ["native","web"]){
  const a=audio[kind];
  check("audio_signal:"+kind,statusBool(a,x=>x.normalUnlock===true&&x.muted===false&&nonneg(x.masterGain)&&x.masterGain>0&&str(x.captureEvidence)&&all(x.cues,c=>str(c.id)&&sha(c.assetSha256)&&c.sourceStarted===true&&c.outputObserved===true&&nonneg(c.peakLinear)&&c.peakLinear>0&&nonneg(c.rmsLinear)&&c.rmsLinear>0&&c.rmsLinear<=c.peakLinear&&nonneg(c.clippedSamples)&&c.clippedSamples===0)&&["hit","miss","guard","fall","vehicle","destruction","shop","ambience"].every(id=>x.cues.some(c=>c.id===id))),"Output capture aligned to required cues; source starts/ambient nonzero alone insufficient.");
  check("audio_listening:"+kind,!a?.listening?null:a.listening.defaultMix===true&&a.listening.headphones==="PASS"&&a.listening.speakers==="PASS"&&a.listening.localCombatAudible===true&&str(a.listening.evidence),"Actual human audition on default mix. No inferred speaker audibility from signal.");
 }
 const sessions=e.sessions||{};
 for(const kind of ["native","web"]){
  const s=sessions[kind];check("freeplay:"+kind,statusBool(s,x=>x.buildId===b.id&&x.normalControls===true&&x.continuousForegroundSeconds>=900&&x.inputEvidence&&str(x.recording)&&x.crashes===0&&x.softlocks===0&&x.criticalDefects===0&&x.lostProgress===false),"At least 15 minutes actual interactive foreground run, target 20. No idle automation.");
 }
 const results=Array.isArray(e.cases)?e.cases:[];
 check("case_ids",results.length?unique(results.map(x=>x.id))&&results.every(x=>catalog.cases.some(c=>c.id===x.id)):null,"No duplicate/unknown case IDs.");
 for(const c of catalog.cases){
  const z=results.find(x=>x.id===c.id);
  const mayNA=c.id==="T03"&&route==="native";
  const ok=z===undefined||z.status==="BLOCKED"||z.status==="NOT_RUN"?null:z.status==="PASS"&&str(z.evidence)&&str(z.platform)&&["live","fixture","paired","human","artifact"].includes(z.method)||z.status==="N/A"&&mayNA&&str(z.leadDisposition);
  // Fixture-only evidence cannot pass a required normal-control/human/delivery case.
  const liveRequired=["T02","T05","T06","C01","C03","V01","G01","G02","G03","S01","A01","A02","F01","F02","D01"].includes(c.id);
  const valid=ok===true&&liveRequired&&z.method==="fixture"?false:ok;
  check("case:"+c.id,valid,c.priority+" "+c.area+"; "+(z?.evidence||z?.reason||"No candidate evidence."));
 }
 const director=e.director;
 check("creative_signoff",statusBool(director,x=>x.approved===true&&x.buildId===b.id&&x.artifactSha256===(route==="web"?web[0]?.sha256:native[0]?.sha256)&&str(x.evidence)&&str(x.platform)),"Actual director approval tied to tested artifact. Checker does not confer creative approval.");
 const mandatory=out.filter(x=>x.status!=="MEASURED"&&!catalog.cases.some(c=>c.priority==="P1"&&x.id==="case:"+c.id));
 const p1=out.filter(x=>catalog.cases.some(c=>c.priority==="P1"&&x.id==="case:"+c.id)&&x.status!=="PASS");
 const disposition=p1.every(x=>str(results.find(z=>"case:"+z.id===x.id)?.leadDisposition));
 return {recommendation:mandatory.every(x=>x.status==="PASS")&&disposition?"EVIDENCE_COMPLETE_FOR_MANUAL_REVIEW":"HOLD",checks:out,note:"Offline evidence consistency only. Actual independent review remains required."};
}
function selfTest(){
 const h="a".repeat(64),c="b".repeat(40),b={commit:c,id:"fixture",projectHash:h,sceneHash:h,engine:"synthetic",engineVersion:"fixture",backend:"fixture",buildLog:"fixture",templateHash:h,source:"fixture"};
 const art=kind=>({kind,commit:c,buildId:b.id,projectHash:h,sceneHash:h,platform:kind,path:kind,sha256:h,bytes:10});
 const launch=kind=>({buildId:b.id,artifactSha256:h,platform:kind,evidence:"synthetic",cleanDevice:true,playable:true,editorRequired:false,developerSetup:false,normalInput:true,secondsToControl:1,actions:1,deliveryVerified:true,https:true,restricted:true,authorizedLaunch:true,unauthorizedDenied:true,directAssetsProtected:true,accessEvidence:"synthetic"});
 const e={build:b,artifacts:[art("native"),art("web")],launches:{native:launch("native"),web:launch("web")},directorRoute:"web"};
 const catalog={cases:[{id:"C01",priority:"P0",area:"combat"},{id:"D01",priority:"P0",area:"creative"}]};
 const hash=()=>({sha256:h,bytes:10}),tests=[];
 const test=(name,id,expected,mutate=()=>{},hasher=hash)=>{const x=JSON.parse(JSON.stringify(e));mutate(x);const r=evaluate(x,catalog,hasher);let observed=id==="recommendation"?r.recommendation:r.checks.find(z=>z.id===id)?.status;tests.push({name,id,expected,observed,matched:expected===observed});};
 test("same scene","dual_export","PASS");test("mismatched scene","dual_export","FAIL",x=>x.artifacts[1].sceneHash="c".repeat(64));
 test("independent hash","artifact:web","PASS");test("bad bytes","artifact:web","FAIL",()=>{},()=>({sha256:"c".repeat(64),bytes:10}));
 test("missing local file","artifact:web","BLOCKED",()=>{},()=>null);
 test("editor friction","launch:native","FAIL",x=>x.launches.native.editorRequired=true);
 test("public access leak","director_route","FAIL",x=>x.launches.web.unauthorizedDenied=false);
 test("fixture cannot pass normal play","case:C01","FAIL",x=>x.cases=[{id:"C01",status:"PASS",method:"fixture",evidence:"synthetic",platform:"native"}]);
 test("missing listening","audio_listening:web","BLOCKED");test("missing performance budget","performance_budget:web","BLOCKED");
 test("short soak","freeplay:web","FAIL",x=>x.sessions={web:{buildId:b.id,normalControls:true,continuousForegroundSeconds:899,inputEvidence:"fixture",recording:"fixture",crashes:0,softlocks:0,criticalDefects:0,lostProgress:false}});
 test("missing director approval","creative_signoff","BLOCKED");test("incomplete must hold","recommendation","HOLD");
 test("source starts not output","audio_signal:web","FAIL",x=>x.audio={web:{normalUnlock:true,muted:false,masterGain:.42,captureEvidence:"fixture",cues:[{id:"hit",assetSha256:h,sourceStarted:true,outputObserved:false,peakLinear:0,rmsLinear:0,clippedSamples:0}]}});
 return tests;
}
if(typeof module!=="undefined")module.exports={evaluate,selfTest};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
 if(process.argv[2]==="--self-test"){const r=selfTest();console.log(JSON.stringify(r,null,2));if(r.some(x=>!x.matched))process.exitCode=1;}
 else{
  if(!process.argv[2])throw Error("Provide candidate JSON or --self-test");
  const root=fs.realpathSync(process.argv[3]||path.dirname(path.resolve(process.argv[2])));
  const hashArtifact=p=>{if(typeof p!=="string"||path.isAbsolute(p))throw Error("Artifact path must be relative");const target=path.resolve(root,p);if(!target.startsWith(root+path.sep))throw Error("Artifact outside root");if(!fs.existsSync(target))return null;const real=fs.realpathSync(target);if(!real.startsWith(root+path.sep)||!fs.statSync(real).isFile())throw Error("Artifact must be regular file inside root");const bytes=fs.readFileSync(real);return {sha256:crypto.createHash("sha256").update(bytes).digest("hex"),bytes:bytes.length};};
  const e=JSON.parse(fs.readFileSync(process.argv[2],"utf8")),catalog=JSON.parse(fs.readFileSync(path.join(__dirname,"qa004_cases.json"),"utf8"));
  const result=evaluate(e,catalog,hashArtifact);console.log(JSON.stringify(result,null,2));if(result.recommendation==="HOLD")process.exitCode=1;
 }
}
