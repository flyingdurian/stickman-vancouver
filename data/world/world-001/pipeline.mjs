// WORLD-001: isolated proposal, no runtime dependency.
const origin=[492200,5458850],bounds=[0,0,200,200],cell=100;
function sha256(s) {
 const bytes=Array.from(unescape(encodeURIComponent(s)), c=>c.charCodeAt(0)), bit=bytes.length*8;
 bytes.push(128);while(bytes.length%64!==56)bytes.push(0);for(let i=7;i>=0;i--)bytes.push(Math.floor(bit/2**(i*8))&255);
 const primes=[];for(let n=2;primes.length<64;n++)if(!primes.some(p=>n%p===0))primes.push(n);
 const frac=x=>(x%1*2**32)>>>0,k=primes.map(n=>frac(Math.cbrt(n))),h=primes.slice(0,8).map(n=>frac(Math.sqrt(n))),r=(x,n)=>(x>>>n)|(x<<(32-n));
 for(let i=0;i<bytes.length;i+=64){const w=[];for(let j=0;j<16;j++)w[j]=(bytes[i+4*j]<<24)|(bytes[i+4*j+1]<<16)|(bytes[i+4*j+2]<<8)|bytes[i+4*j+3];for(let j=16;j<64;j++){let a=w[j-15],b=w[j-2];w[j]=((r(a,7)^r(a,18)^(a>>>3))+w[j-16]+(r(b,17)^r(b,19)^(b>>>10))+w[j-7])|0;}let [a,b,c,d,e,f,g,z]=h;for(let j=0;j<64;j++){let t=(z+(r(e,6)^r(e,11)^r(e,25))+((e&f)^(~e&g))+k[j]+w[j])|0,u=((r(a,2)^r(a,13)^r(a,22))+((a&b)^(a&c)^(b&c)))|0;[a,b,c,d,e,f,g,z]=[(t+u)|0,a,b,c,(d+t)|0,e,f,g];} [a,b,c,d,e,f,g,z].forEach((v,j)=>h[j]=(h[j]+v)>>>0);}
 return h.map(n=>n.toString(16).padStart(8,"0")).join("");
}

function utm(lon,lat){
 if(!Number.isFinite(lon)||!Number.isFinite(lat)||lon< -126||lon> -120||lat<0||lat>=84)throw Error("Outside UTM zone 10N");
 const a=6378137,e2=0.0066943799901413165,ep=e2/(1-e2),k=.9996,p=lat*Math.PI/180,l=(lon+123)*Math.PI/180,s=Math.sin(p),c=Math.cos(p),t=Math.tan(p)**2,n=a/Math.sqrt(1-e2*s*s),C=ep*c*c,A=c*l;
 const M=a*((1-e2/4-3*e2**2/64-5*e2**3/256)*p-(3*e2/8+3*e2**2/32+45*e2**3/1024)*Math.sin(2*p)+(15*e2**2/256+45*e2**3/1024)*Math.sin(4*p)-(35*e2**3/3072)*Math.sin(6*p));
 return [500000+k*n*(A+(1-t+C)*A**3/6+(5-18*t+t*t+72*C-58*ep)*A**5/120),k*(M+n*Math.tan(p)*(A*A/2+(5-t+9*C+4*C*C)*A**4/24+(61-58*t+t*t+600*C-330*ep)*A**6/720))];
}

function bbox(g){let pts=[];function walk(c){if(typeof c[0]==="number")pts.push(c);else c.forEach(walk)}walk(g.coordinates);if(!pts.length||pts.some(p=>p.length!==2||!p.every(Number.isFinite)))throw Error("invalid coordinates");return [Math.min(...pts.map(p=>p[0])),Math.min(...pts.map(p=>p[1])),Math.max(...pts.map(p=>p[0])),Math.max(...pts.map(p=>p[1]))];}

function overlap(a,b){return a[0]<=b[2]&&a[2]>=b[0]&&a[1]<=b[3]&&a[3]>=b[1]}

function ringArea(r){return r.slice(1).reduce((s,p,i)=>s+r[i][0]*p[1]-p[0]*r[i][1],0)/2;}

function geometryCheck(g){
 const line=l=>{if(l.length<2||l.every(p=>p[0]===l[0][0]&&p[1]===l[0][1]))throw Error("degenerate line")};
 const poly=p=>{if(!p.length)throw Error("empty polygon");for(const r of p){if(r.length<4||JSON.stringify(r[0])!==JSON.stringify(r.at(-1))||Math.abs(ringArea(r))<.01)throw Error("invalid ring");}};
 bbox(g);
 if(g.type==="LineString")line(g.coordinates);else if(g.type==="MultiLineString")g.coordinates.forEach(line);else if(g.type==="Polygon")poly(g.coordinates);else if(g.type==="MultiPolygon")g.coordinates.forEach(poly);else throw Error("unsupported geometry");
}

function generate(inputs,synthetic){
 const features=[],seen=new Set(),rejected=[],counts={road:0,building:0},selected={road:0,building:0};
 for(const [kind,fc] of Object.entries(inputs)){
 if(!["road","building"].includes(kind)||fc.type!=="FeatureCollection"||!Array.isArray(fc.features))throw Error("expected feature collection");
 for(const f of fc.features){counts[kind]++;try{
 const g=f.geometry; if(!g||!(kind==="road"?["LineString","MultiLineString"]:["Polygon","MultiPolygon"]).includes(g.type))throw Error("wrong geometry type");
 const project=c=>typeof c[0]==="number"?(synthetic?c:utm(c[0],c[1]).map((v,i)=>v-origin[i])).map(v=>Math.round(v*100)/100):c.map(project);
 const geom={type:g.type,coordinates:project(g.coordinates)};geometryCheck(geom);const bb=bbox(geom);if(!overlap(bb,bounds))continue;
 const id=(synthetic?"synthetic":kind==="road"?"cov-public-streets":"cov-building-footprints-2015")+":"+kind+":"+sha256(JSON.stringify(g)).slice(0,24);
 if(seen.has(id))throw Error("duplicate geometry");seen.add(id);
 const h=synthetic&&kind==="building"?f.properties?.height_m??null:null;if(h!==null&&(!Number.isFinite(h)||h<=0))throw Error("invalid height");
 const style=kind==="building"?(h===null?"generic_unclassified":h<12?"generic_lowrise":h<25?"generic_midrise":"generic_tall") :null;
 const chunks=[];for(let y=0;y<2;y++)for(let x=0;x<2;x++)if(overlap(bb,[x*cell,y*cell,(x+1)*cell,(y+1)*cell]))chunks.push("c_"+x+"_"+y);
 features.push({id,kind,geometry:geom,bbox_m:bb,source:{dataset:synthetic?"original_synthetic":kind==="road"?"public-streets":"building-footprints-2015",record_id:f.id??null,geometry_sha256:sha256(JSON.stringify(g))},height_m:h,height_status:h===null?"unknown":"synthetic",style,owner_chunk:chunks[0],chunk_refs:chunks});selected[kind]++;
 }catch(e){rejected.push({kind,record_id:f.id??null,reason:String(e.message)});}}
 }
 features.sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
 const chunks=[];for(let y=0;y<2;y++)for(let x=0;x<2;x++){let id="c_"+x+"_"+y;chunks.push({id,bounds_m:[x*cell,y*cell,(x+1)*cell,(y+1)*cell],feature_ids:features.filter(f=>f.chunk_refs.includes(id)).map(f=>f.id)});}
 const terrain={spacing_m:50,shape:[5,5],order:"south_to_north rows, west_to_east columns",vertical_datum:synthetic?"synthetic local":"unknown",samples_m:Array.from({length:5},(_,y)=>Array.from({length:5},(_,x)=>synthetic?x*.5+y*.75:null))};
 return {task_id:"WORLD-001",version:"0.1.0-proposal",status:synthetic?"synthetic_fixture":"municipal_vector_candidate_not_accepted",synthetic,attribution:synthetic?null:"Contains information licensed under the Open Government Licence - Vancouver.",crs:synthetic?null:"EPSG:32610",origin_en_m:synthetic?null:origin,axes:"geometry [east,north] metres; engine proposal [east,up,-north]",bounds_m:bounds,chunk_size_m:cell,features,chunks,terrain,counts,selected,rejected};
}

function validate(s){
 const checks={},check=(name,v)=>{checks[name]=!!v;};
 check("nonempty roads and buildings",s.selected.road>0&&s.selected.building>0);
 check("unique ids",new Set(s.features.map(f=>f.id)).size===s.features.length);
 check("no rejected features",s.rejected.length===0);
 check("geometry checks",s.features.every(f=>{try{geometryCheck(f.geometry);return overlap(f.bbox_m,s.bounds_m)}catch{return false}}));
 check("chunk references reciprocal",s.features.every(f=>f.chunk_refs.includes(f.owner_chunk)&&f.chunk_refs.every(id=>s.chunks.some(c=>c.id===id&&c.feature_ids.includes(f.id))))&&s.chunks.every(c=>c.feature_ids.every(id=>s.features.some(f=>f.id===id&&f.chunk_refs.includes(c.id)))));
 check("terrain dimensions",s.terrain.samples_m.length===5&&s.terrain.samples_m.every(r=>r.length===5&&r.every(v=>v===null||Number.isFinite(v))));
 check("no fabricated real elevations",s.synthetic||s.features.every(f=>f.height_m===null)&&s.terrain.samples_m.flat().every(v=>v===null));
 check("explicit synthetic marker",s.synthetic?s.crs===null&&s.origin_en_m===null:s.crs==="EPSG:32610");
 return {checks,pass:Object.values(checks).every(Boolean),counts:s.selected,unknown_building_heights:s.features.filter(f=>f.kind==="building"&&f.height_m===null).length,terrain_valid_samples:s.terrain.samples_m.flat().filter(v=>v!==null).length,rejections:s.rejected};
}
export {generate,validate,sha256,utm};
