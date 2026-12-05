import sys,json,hashlib,struct,copy
from pathlib import Path
import numpy as np,trimesh as tm
D=Path(sys.argv[1]);O=Path(sys.argv[2]);A=O/'assets/art/characters/ART-009';A.mkdir(parents=True,exist_ok=True)
# reuse exact original GLB encoder and primitive helper functions, but not previous authoring statements.
src=D/'assets/art/_delivery/ART-001/source/build.py';exec(compile(src.read_text().split('# ART-001A:')[0],str(src),'exec'))
base=D/'assets/art/characters/stickman_base.glb';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(base)=='1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31'
b=base.read_bytes();n=struct.unpack_from('<I',b,12)[0];orig=json.loads(b[20:20+n]); names=[orig['nodes'][i]['name'] for i in orig['skins'][0]['joints']];parents=[-1]*18
for i,node in enumerate(orig['nodes'][:18]):
 for j in node.get('children',[]):
  if j<18:parents[j]=i
rest=np.array([orig['nodes'][i]['translation'] for i in range(18)]);world=rest.copy()
for i,pa in enumerate(parents):
 if pa>=0:world[i]+=world[pa]
I={n:i for i,n in enumerate(names)};B={n:world[i] for i,n in enumerate(names)}
# Mesh volumes kept centered on original bone segments. No joint, scale or socket changes.
looks=[('rain_runner',{'body':('#315F66',.7,0),'ink':('#263C49',.78,0),'accent':('#70C5BA',.65,0),'face':('#D8C6AA',.85,0),'shoe':('#303740',.8,0),'eye':('#24313A',.8,0),'white':('#F4EFE5',.8,0),'trim':('#B7A17D',.7,0)}),('dock_jacket',{'body':('#A65A38',.75,0),'ink':('#384858',.78,0),'accent':('#E0AA58',.65,0),'face':('#C9A47F',.85,0),'shoe':('#34383D',.8,0),'eye':('#292F35',.8,0),'white':('#F4EFE5',.8,0),'trim':('#B3CAD0',.7,0)})]
meta=[]
for name,palette in looks:
 PALETTE.update(palette);g=GLB(name);g.g['asset']['generator']='ART-009 compatible stylized prototype';J={};parts=[]
 for i,n in enumerate(names):J[n]=g.node(n,None if parents[i]<0 else parents[i],rest[i].tolist());assert J[n]==i
 def part(j,k,m):parts.append((k,m,I[j]))
 def ell(j,k,offset,radii,sub=2):part(j,k,ball(B[j]+np.array(offset),1,sub,radii))
 def cap(j,end,r1,r2,k):
  p=B[j];e=B[end];part(j,k,rod(p,e,r1,14,r2));part(j,k,ball(p,r1,2));part(j,k,ball(e,r2,1))
 # purposeful shaped torso with separate shoulder and hip volumes, restrained rounded silhouette
 ell('pelvis','ink',(0,.025,0),(.145,.102,.095));part('pelvis','ink',rod(B['pelvis'],B['spine'],.095,14,.105));ell('spine','body',(0,.055,0),(.135,.15,.10));ell('chest','body',(0,-.025,0),(.179,.145,.105));ell('chest','accent',(0,.037,0),(.155,.053,.104));cap('neck','head',.044,.038,'ink')
 # chest panels, pocket or zipper; geometry follows joint in motion
 for s in [-1,1]:
  if name=='rain_runner':ell('chest','trim',(s*.079,-.065,.091),(.030,.043,.010),1)
  else:ell('chest','ink',(s*.080,-.058,.092),(.039,.048,.015),2)
 part('chest','trim',rod(B['chest']+[0,-.108,.104],B['chest']+[0,.023,.106],.009,8));ell('chest','accent',(0,-.008,.114),(.014,.020,.009),1)
 ell('head','face',(0,0,0),(.23,.23,.23),3)
 for s in [-1,1]:
  # eyes and rounded cheeks are stylized geometry, no textures or new face bones
  ell('head','white',(s*.080,.035,.210),(.043,.052,.020));ell('head','eye',(s*.076,.035,.230),(.022,.031,.013));ell('head','white',(s*.070,.047,.241),(.008,.009,.005),1)
  a=B['head']+[s*.039,.100,.205];b=B['head']+[s*.114,.115,.186];part('head','eye',rod(a,b,.012,10));ell('head','face',(s*.217,-.020,0),(.021,.045,.033),2)
 for x in [-.055,-.027,0,.027]:
  a=B['head']+[x,-.075+.012*abs(x)/.055,.217];b=B['head']+[x+.027,-.075+.012*abs(x+.027)/.055,.217];part('head','eye',rod(a,b,.009,8))
 for s,side in [(1,'L'),(-1,'R')]:
  ua='upper_arm_'+side;fa='forearm_'+side;h='hand_'+side;th='thigh_'+side;sh='shin_'+side;fo='foot_'+side
  cap(ua,fa,.059,.047,'body');cap(fa,h,.047,.038,'ink');ell(fa,'accent',(s*.104,-.16,0),(.048,.047,.045),1);ell(h,'face',(0,-.023,0),(.046,.062,.044));ell(h,'face',(-s*.032,-.014,.012),(.022,.029,.024),1)
  cap(th,sh,.065,.051,'ink');cap(sh,fo,.052,.038,'body' if name=='rain_runner' else 'ink');ell(sh,'accent',(s*.003,-.235,0),(.048,.060,.048),2)
  # rounded shoe entirely within ART001 box footprint, exact sole floor y=0.
  ell(fo,'shoe',(0,-.047,.062),(.0525,.048,.1175),2)
  part(fo,'trim',rod(B[fo]+[-.035,-.011,.067],B[fo]+[.035,-.011,.067],.007,8));part(fo,'trim',rod(B[fo]+[-.032,-.007,.096],B[fo]+[.032,-.007,.096],.007,8))
 ib=[]
 for p in world:t=np.eye(4);t[:3,3]=-p;ib.append(t.T.flatten())
 ibacc=g.acc(np.array(ib,dtype='<f4'),'MAT4');g.g['skins']=[{'name':'stickman_shared_rigid_skin','joints':list(range(18)),'skeleton':0,'inverseBindMatrices':ibacc}];meshidx=g.mesh('stickman_body',parts,True);g.node('stickman_geometry',mesh=meshidx,skin=0);p=A/(name+'.glb');g.write(p)
 verts=np.concatenate([np.asarray(m.vertices) for _,m,_ in parts]);meta.append({'id':name,'path':str(p.relative_to(O)),'sha256':sha(p),'triangles':g.tris,'material_count':len(g.g['materials']),'bounds_m':[verts.min(0).tolist(),verts.max(0).tolist()],'materials':list(g.mat),'source_rig_sha256':sha(base),'skin':'one exact existing joint per vertex','lod':'LOD0 prototype; use original ART001 as far/crowd fallback, not a measured LOD switch','compatibility':'Same joint IDs, rest translations, inverse bind matrices, geometry node; original collider authority unchanged. Enlarged visual volumes may exceed old proxy edges; do not silently enlarge hit boxes.'});print(meta[-1])
(A/'prototype_map.json').write_text(json.dumps({'request_id':'ART-009A','version':'0.3','status':'proposed visual prototypes, creative approval pending','source_rig':{'path':str(base.relative_to(D)),'sha256':sha(base),'names':names,'parents':parents,'rest':rest.tolist()},'looks':meta,'binding':'Swap whole visual scene only; use same Skeleton3D joint lookup, actor collision and poses. Do not spawn two rigs. Uniform scale inherited. Preserve prior model. Existing ART004 face overlays and injury accessories may require visual fit update; when expression cover used suppress custom face geometry or use old model. No new gear stats.','budget':'Two shared-topology skin looks, <= 15k triangles per LOD0 and 8 material primitives; lead benchmark needed; ART001 fallback','provenance':'Original project geometry, based only on ART001 rig, project commercial redistribution.'},indent=2)+'\n')
