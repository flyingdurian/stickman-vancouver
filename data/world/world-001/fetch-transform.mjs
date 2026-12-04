// Node 20+; no dependencies. Run from this folder. Network required.
import {writeFile,readFile,mkdir} from 'node:fs/promises';
import {generate,validate,sha256} from './pipeline.mjs';
const out=process.argv[2]||'./world-output';
await mkdir(out,{recursive:true});
const save=async(name,obj)=>writeFile(out+'/'+name,JSON.stringify(obj,null,2)+'\n');
if(process.argv.includes('--synthetic')){
 const input=JSON.parse(await readFile(new URL('./synthetic-input.json',import.meta.url),'utf8'));
 const sector=generate(input,true);await save('sector.json',sector);await save('validation.json',validate(sector));
 if(!validate(sector).pass)process.exitCode=1;
}else{
 const endpoint='https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/';
 const inputs={},lineage={};
 // Conservative geographic envelope around target 200m square. Exact selection is projected bounding-box based.
 const polygon="POLYGON((-123.110 49.280,-123.102 49.280,-123.102 49.286,-123.110 49.286,-123.110 49.280))";
 for(const [kind,dataset] of Object.entries({road:'public-streets',building:'building-footprints-2015'})){
  const metaUrl=endpoint+dataset;
  const get=async(url)=>{const r=await fetch(url,{signal:AbortSignal.timeout(120000)});if(!r.ok)throw Error(r.status+' '+url);return r.text();};
  const metadata=await get(metaUrl);const meta=JSON.parse(metadata);
  const geom=meta.fields?.find(f=>f.type==='geo_shape')?.name;
  if(!geom||!/^[a-zA-Z0-9_]+$/.test(geom))throw Error('Missing geometry field; inspect catalog metadata');
  const url=new URL(metaUrl+'/exports/geojson');
  url.searchParams.set('where',"intersects("+geom+", geom'"+polygon+"')");
  const raw=await get(url.href);const obj=JSON.parse(raw);
  if(obj.type!=='FeatureCollection'||!Array.isArray(obj.features)||!obj.features.length)throw Error('Empty or unexpected export '+dataset);
  // Raw bytes kept in local working folder only: review license and data minimization before redistribution.
  await writeFile(out+'/'+dataset+'.raw.geojson',raw);await writeFile(out+'/'+dataset+'.metadata.json',metadata);
  inputs[kind]=obj;lineage[kind]={dataset,metadata_url:metaUrl,export_url:url.href,sha256:sha256(raw),metadata_sha256:sha256(metadata),retrieved_utc:new Date().toISOString(),raw_count:obj.features.length,license:'Open Government Licence - Vancouver; verify current catalog terms'};
 }
 const sector=generate(inputs,false);sector.source_lineage=lineage;
 const report=validate(sector);await save('sector.json',sector);await save('validation.json',report);
 if(!report.pass)process.exitCode=1;
}
