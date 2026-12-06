"""Reuse ART-001 packer, preserving ART-002 door and wheel pivot-local geometry."""
from pathlib import Path
import sys,json,base64,numpy as np
# Reuse exact parser functions, no top-level asset scan.
ns={'__name__':'packer'}
source=(Path(__file__).parent/'pack_art_04.py').read_text()
source=source[:source.index('assets={p.stem:build')].replace('root=Path(sys.argv[1]);out=Path(sys.argv[2]);','')
exec(source,ns)
root=Path(sys.argv[1]);out=Path(sys.argv[2]);build=ns['build'];read=ns['read'];mat=ns['mat'];rgba=ns['rgba'];pack=ns['pack']
assets={};pivots={};meta={}
for p in sorted(root.rglob('*.glb')):
 if p.parent.name!='vehicles':
  assets[p.stem]=build(p);continue
 j,a=read(p);nodes=j['nodes'];parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])};cache={}
 def wm(i):
  if i not in cache:cache[i]=(wm(parents[i]) if i in parents else np.eye(4))@mat(nodes[i])
  return cache[i]
 parts={};pivots[p.stem]={}
 for i,n in enumerate(nodes):
  if 'mesh' not in n:continue
  k=i;pivot=None
  while k in parents:
   k=parents[k]
   if nodes[k].get('name','').endswith('_pivot'):pivot=k;break
  key=nodes[pivot]['name'] if pivot is not None else 'all';node=wm(i)
  if pivot is not None:
   pivots[p.stem][key]=wm(pivot)[:3,3].tolist();node=np.linalg.inv(wm(pivot))@node
  for prim in j['meshes'][n['mesh']]['primitives']:
   idx=a(prim['indices']).ravel().astype(int);at=prim['attributes'];p0=a(at['POSITION'])[idx].astype(float);norm=a(at['NORMAL'])[idx].astype(float);col=rgba(j['materials'][prim['material']]);p0=p0@node[:3,:3].T+node[:3,3];norm=norm@node[:3,:3].T
   parts.setdefault(key,[]).append(np.c_[p0,norm,np.tile(col,(len(idx),1)),np.full((len(idx),1),-1.)])
 assets[p.stem]={k:pack(np.concatenate(v)) for k,v in parts.items()};m=json.loads(p.with_suffix('.delivery.json').read_text());meta[p.stem]={'dimensions':m['nominal_dimensions_m'],'radius':m['wheel_radius_m'],'sockets':m['sockets']}
out.write_text('const ART04='+json.dumps(assets,separators=(',',':'))+';\nconst VEHICLE05B='+json.dumps({'pivots':pivots,'meta':meta},separators=(',',':'))+';\n')
print('packed',len(assets),'models',out.stat().st_size,'bytes')
