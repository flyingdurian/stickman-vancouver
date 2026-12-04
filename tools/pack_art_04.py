from pathlib import Path
import struct,json,base64,numpy as np,sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);
def read(p):
 d=p.read_bytes();n=struct.unpack_from('<I',d,12)[0];j=json.loads(d[20:20+n]);b=d[28+n:]
 def arr(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(b,dtype=dt,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
 return j,arr
def pack(a):return base64.b64encode(np.asarray(a,dtype='<f4').tobytes()).decode()
def mat(n):
 m=np.eye(4);m[:3,3]=n.get('translation',[0,0,0]);m[:3,:3]=np.diag(n.get('scale',[1,1,1]));
 if 'matrix' in n:m=np.array(n['matrix']).reshape(4,4).T
 if 'rotation' in n:
  from scipy.spatial.transform import Rotation
  m[:3,:3]=Rotation.from_quat(n['rotation']).as_matrix()@m[:3,:3]
 return m
def rgba(m):
 c=np.array(m['pbrMetallicRoughness']['baseColorFactor'][:3]);return np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
def build(p):
 j,a=read(p);nodes=j['nodes'];parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])};world={}
 def wm(i):
  if i not in world:world[i]=(wm(parents[i]) if i in parents else np.eye(4))@mat(nodes[i])
  return world[i]
 rig=bool(j.get('skins'));parts={};name=p.stem
 for i,n in enumerate(nodes):
  if 'mesh' not in n:continue
  node=wm(i);key='all'
  if name=='street_kit':
   r=i
   while r in parents and parents[r] in parents:r=parents[r]
   key=nodes[r]['name'];node=np.linalg.inv(wm(r))@node
  for prim in j['meshes'][n['mesh']]['primitives']:
   idx=a(prim['indices']).ravel().astype(int);at=prim['attributes'];p0=a(at['POSITION'])[idx].astype(float);norm=a(at['NORMAL'])[idx].astype(float);col=rgba(j['materials'][prim['material']]);colors=np.tile(col,(len(idx),1));ji=np.full((len(idx),1),-1.)
   if rig:
    joints=a(at['JOINTS_0'])[idx,0].astype(int);ji=joints[:,None];p0-=np.array([wm(int(k))[:3,3] for k in joints]);
   else:p0=p0@node[:3,:3].T+node[:3,3];norm=norm@node[:3,:3].T
   parts.setdefault(key,[]).append(np.c_[p0,norm,colors,ji])
 result={k:pack(np.concatenate(v)) for k,v in parts.items()};
 if rig: result['joints']=[{'name':n['name'],'p':parents.get(i,-1),'t':n.get('translation',[0,0,0])} for i,n in enumerate(nodes[:18])]
 return result
assets={p.stem:build(p) for p in root.rglob('*.glb')};out.write_text('const ART04='+json.dumps(assets,separators=(',',':'))+';\n')
print({k:list(v) for k,v in assets.items()},out.stat().st_size)
