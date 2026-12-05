"""Original ART-010 equipment and face geometry; python build_assets.py prior_repo output_repo."""
import sys,json,hashlib,math,struct
from pathlib import Path
import numpy as np,trimesh as tm
from trimesh.visual.material import PBRMaterial
D=Path(sys.argv[1]);O=Path(sys.argv[2]);A=O/'assets/art/characters/ART-010';A.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=D/'assets/art/characters/stickman_base.glb';assert sha(base)=='1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31'
# authored geometry, no brands or real weapon mechanics
pal={'canvas':'#486576','stitch':'#C5BA94','navy':'#283C50','padded':'#78918B','deep':'#253D48','gold':'#E5B854','silver':'#A7C3CD','epic':'#674B91','cyan':'#53D9DE','boot':'#304855','rubber':'#222C34','lime':'#A4C957','cream':'#FAF0DB','ink':'#293340','skin':'#D8C6AA','amber':'#BA7D47','rose':'#C88E78','violet':'#7761C9'}
def mat(k):
 h=pal[k];return PBRMaterial(name=k,baseColorFactor=[int(h[i:i+2],16)/255 for i in (1,3,5)]+[1],roughnessFactor=.72,metallicFactor=.28 if k in ['silver','gold'] else 0)
def scene():return tm.Scene(base_frame='attachment_root')
def add(s,n,m,k,at=(0,0,0),rot=None):
 m.visual=tm.visual.TextureVisuals(material=mat(k));T=tm.transformations.translation_matrix(at)
 if rot is not None:T=T@rot
 s.add_geometry(m,node_name=n,geom_name=n,transform=T);return m
def ell(s,n,at,r,k,sub=2):m=tm.creation.icosphere(subdivisions=sub);m.apply_scale(r);return add(s,n,m,k,at)
def box(s,n,at,r,k,rot=None):return add(s,n,tm.creation.box(extents=r),k,at,rot)
def rod(s,n,a,b,r,k,sections=12):
 a=np.array(a);b=np.array(b);v=b-a;T=tm.geometry.align_vectors([0,0,1],v);return add(s,n,tm.creation.cylinder(radius=r,height=np.linalg.norm(v),sections=sections),k,(a+b)/2,T)
def tube(s,n,at,r,thick,k,axis=(0,0,1)):
 m=tm.creation.torus(major_radius=r,minor_radius=thick,major_sections=32,minor_sections=8);return add(s,n,m,k,at,tm.geometry.align_vectors([0,0,1],axis))
def path(s,n,pts,r,k):
 for i,(a,b) in enumerate(zip(pts,pts[1:])):rod(s,f'{n}_{i}',a,b,r,k,8)
def hull(s,n,points,k):return add(s,n,tm.convex.convex_hull(np.array(points)),k)
records=[]
def save(s,name,joint,extra):
 p=A/(name+'.glb');p.write_bytes(s.export(file_type='glb'));q=tm.load(p,force='scene',process=False);assert set(s.graph.nodes_geometry)==set(q.graph.nodes_geometry);rec=dict(path=str(p.relative_to(O)),sha256=sha(p),joint=joint,translation_m=[0,0,0],rotation_xyzw=[0,0,0,1],bounds_m=q.bounds.tolist(),triangles=sum(len(m.faces) for m in q.geometry.values()),nodes=sorted(q.graph.nodes_geometry),**extra);records.append(rec);return rec
# Canvas cap: domed crown, visor with rounded profile, stitched seams and front patch.
s=scene();ell(s,'crown',[0,.13,-.015],[.238,.133,.233],'canvas',3);ell(s,'bill',[0,.147,.205],[.198,.020,.153],'navy');ell(s,'bill_top',[0,.156,.205],[.187,.012,.147],'canvas');tube(s,'crown_band',[0,.147,-.015],.225,.008,'stitch',(0,1,0));ell(s,'top_button',[0,.265,-.015],[.020,.013,.020],'navy',1);ell(s,'woven_patch',[0,.165,.205],[.048,.030,.013],'stitch');save(s,'canvas_cap','head',dict(catalog_id='gp.cap.canvas',rarity='common',visual_ref='toybox.cap',binding='head-local cap; suppress old slot visual'))
# Rounded padded vest with segmented cloth cushions, zipper, pockets; chest fits ART009 .179m torso width.
s=scene();ell(s,'vest_shell',[0,-.032,0],[.197,.176,.126],'deep');
for k,y in enumerate([-.12,-.052,.016,.082]):
 for side in [-1,1]:ell(s,f'quilt_{k}_{side}',[side*.087,y,.107],[.082,.044,.036],'padded')
rod(s,'zipper',[0,-.17,.132],[0,.117,.132],.009,'stitch');ell(s,'zip_tab',[0,.006,.145],[.014,.023,.008],'stitch',1)
for side in [-1,1]:ell(s,'shoulder_'+str(side),[side*.143,.095,-.002],[.058,.060,.120],'navy');ell(s,'pocket_'+str(side),[side*.093,-.125,.136],[.057,.039,.016],'deep')
save(s,'padded_vest','chest',dict(catalog_id='gp.vest.padded',rarity='common',visual_ref='toybox.vest',binding='replacement chest-local visual; overlay fit needs runtime shoulder check'))
# Breakwater vest: angular layered armor silhouette, winged shoulder plates and wave-shaped gold crest.
s=scene();ell(s,'armored_underlay',[0,-.035,0],[.203,.183,.136],'deep');
for side in [-1,1]:
 hull(s,'breast_plate_'+str(side),[[side*x,y,z] for x,y,z in [(0,.08,.15),(.157,.095,.095),(.18,-.055,.125),(.045,-.143,.15),(.018,.065,.095),(.13,-.10,.07)]],'epic');
 ell(s,'shoulder_shell_'+str(side),[side*.193,.09,0],[.087,.074,.137],'silver');ell(s,'shoulder_inset_'+str(side),[side*.205,.12,.025],[.07,.039,.105],'epic');
 for k,y in enumerate([-.12,-.165]):ell(s,f'armor_lamella_{side}_{k}',[side*.10,y,.117],[.086,.038,.038],'navy')
 path(s,'gold_ridge_'+str(side),[[0,.064,.158],[side*.065,.028,.168],[side*.15,.072,.139]],.009,'gold')
ell(s,'crest',[0,-.016,.168],[.035,.044,.015],'gold',1);save(s,'breakwater_vest','chest',dict(catalog_id='gp.vest.breakwater',rarity='epic',visual_ref='toybox.vest',binding='replacement chest-local visual; broader shoulder silhouette, inspect arbitrary poses'))
# Pair of symmetrical boots; foot pivots and sole floor height unchanged (ART001 ankle rest y=.095).
for side in ['L','R']:
 s=scene();ell(s,'toe',[0,-.042,.084],[.060,.043,.108],'boot');ell(s,'ankle',[0,-.002,.001],[.059,.078,.065],'boot');box(s,'sole',[0,-.080,.068],[.124,.029,.228],'rubber');
 for k,z in enumerate(np.linspace(-.024,.159,5)):box(s,f'tread_{k}',[0,-.089,z],[.127,.011,.025],'lime' if k in [0,4] else 'rubber')
 for k,z in enumerate([.034,.067,.100]):rod(s,f'lace_{k}',[-.039,.000,z],[.039,.000,z],.007,'stitch')
 ell(s,'heel_pull',[0,.047,-.055],[.025,.032,.015],'lime',1);save(s,'grip_boot_'+side,'foot_'+side,dict(catalog_id='gp.boots.grip',rarity='uncommon',visual_ref='toybox.boots',binding='paired slots, attach both once; sole y=-.0945m from ankle'))
# Recognizable padded toys (not realistic weapons). Hand-local +Z; same grip convention and actual visual tip.
s=scene();rod(s,'paddle_handle',[0,0,-.07],[0,0,.29],.036,'navy');
for k,z in enumerate([-.025,.04,.105]):tube(s,'grip_ring_'+str(k),[0,0,z],.036,.006,'stitch')
ell(s,'rim',[0,0,.366],[.223,.166,.069],'navy');ell(s,'cushion',[0,0,.408],[.205,.149,.063],'cyan');tube(s,'contrast_border',[0,0,.431],.121,.014,'gold');ell(s,'puff_symbol',[0,.014,.468],[.055,.039,.014],'cream',1);save(s,'puff_paddle','hand_R',dict(catalog_id='gp.tool.puff',rarity='rare',visual_ref='toybox.puff',sweep_reference={'shape':'ellipsoid','center_m':[0,0,.408],'radii_m':[.205,.149,.063],'tip_m':[0,.014,.482]},binding='optional new visual for existing item, not duplicate ART007 paddle; retain GP recovery'))
s=scene();rod(s,'spring_grip',[0,0,-.065],[0,0,.19],.039,'navy');tube(s,'grip_flange',[0,0,.19],.062,.016,'gold');
pts=[[.065*math.cos(i*2*math.pi/16),.065*math.sin(i*2*math.pi/16),.19+.26*i/80] for i in range(81)];coil=[]
for a,b in zip(np.array(pts),np.array(pts)[1:]):
 v=b-a;m=tm.creation.cylinder(radius=.014,height=np.linalg.norm(v),sections=8);m.apply_transform(tm.geometry.align_vectors([0,0,1],v));m.apply_translation((a+b)/2);coil.append(m)
add(s,'spring_coil',tm.util.concatenate(coil),'silver');ell(s,'slapper_head',[0,0,.48],[.145,.123,.075],'epic');ell(s,'impact_pad',[0,0,.535],[.129,.109,.038],'gold');tube(s,'halo',[0,0,.49],.131,.012,'cyan');save(s,'spring_slapper','hand_R',dict(catalog_id='gp.tool.spring',rarity='legendary',visual_ref='toybox.spring',sweep_reference={'shape':'ellipsoid','center_m':[0,0,.535],'radii_m':[.129,.109,.038],'tip_m':[0,0,.573]},binding='fictional static coil, no actual spring physics or stats'))
# Original abstract game-only blade and ranged energy prop. No real weapon internals or mechanisms.
s=scene();rod(s,'grip',[0,0,-.08],[0,0,.15],.038,'navy');ell(s,'guard',[0,0,.15],[.105,.036,.030],'gold',1);hull(s,'energy_blade',[[0,0,.66],[-.079,0,.24],[.079,0,.24],[0,.025,.25],[0,-.025,.25],[0,0,.18]],'cyan');rod(s,'light_core',[0,0,.20],[0,0,.59],.012,'cream');save(s,'aurora_blade','hand_R',dict(prototype_id='blade_arc_R',label='Ribbon Arc',rarity='unassigned',sweep_reference={'shape':'abstract tapered visual','tip_m':[0,0,.66]},binding='prototype only; no catalog/reward changes, game-only'))
s=scene();ell(s,'pulse_core',[0,0,.20],[.095,.095,.16],'epic');rod(s,'grip',[0,0,-.08],[0,0,.13],.045,'navy');tube(s,'front_energy_ring',[0,0,.335],.106,.021,'cyan');ell(s,'orb',[0,0,.365],[.071,.071,.065],'cyan');
for a in np.linspace(0,2*math.pi,5)[:-1]:ell(s,'petal_'+str(round(a,3)),[.098*math.cos(a),.098*math.sin(a),.255],[.039,.039,.082],'gold',1)
save(s,'pulse_orb','hand_R',dict(prototype_id='pulse_cast_R',label='Glow Popper',rarity='unassigned',emitter_m=[0,0,.43],binding='abstract handheld energy orb, not a firearm; no projectile or gameplay logic'))
# Existing actual boss loadouts: unique trophy cap, rare rebound shoes and common bopper.
s=scene();ell(s,'crown_cap_shell',[0,.146,-.015],[.239,.122,.235],'epic',2);ell(s,'brim',[0,.155,.18],[.20,.019,.14],'navy');tube(s,'crown_band',[0,.175,-.015],.194,.014,'gold',(0,1,0))
for k,a in enumerate(np.linspace(0,2*math.pi,6)[:-1]):
 x,z=.173*math.cos(a),.173*math.sin(a);hull(s,'crest_'+str(k),[[x-.035,.20,z-.035],[x+.035,.20,z-.035],[x,.20,z+.045],[x*.9,.306,z*.9]],'gold');ell(s,'gem_'+str(k),[x*.9,.286,z*.9],[.025,.024,.025],'cyan',1)
save(s,'showboat_crown_cap','head',dict(catalog_id='gp.cap.showboat',rarity='unique',visual_ref='toybox.cap',binding='existing rare encounter trophy visual; no reward changes'))
for side in ['L','R']:
 s=scene();ell(s,'boot_shell',[0,-.025,.067],[.066,.065,.113],'navy');ell(s,'ankle_shell',[0,.011,.012],[.064,.075,.072],'epic');box(s,'sole',[0,-.080,.068],[.137,.029,.23],'rubber');
 for k,z in enumerate([-.014,.058,.130]):box(s,'cushion_'+str(k),[0,-.060,z],[.145,.035,.043],'cyan');rod(s,'sole_rib_'+str(k),[-.063,-.082,z],[.063,-.082,z],.009,'silver')
 for side2 in [-1,1]:ell(s,'heel_wing_'+str(side2),[side2*.064,.006,-.035],[.021,.050,.054],'gold',1)
 save(s,'rebound_boot_'+side,'foot_'+side,dict(catalog_id='gp.boots.rebound',rarity='rare',visual_ref='toybox.boots',binding='pair, actual boot shell and visible cushioning; no mobility effects'))
s=scene();rod(s,'grip',[0,0,-.065],[0,0,.21],.035,'navy');ell(s,'foam_head',[0,0,.30],[.104,.096,.145],'padded');tube(s,'seam',[0,0,.30],.094,.008,'stitch');ell(s,'end_patch',[0,0,.434],[.043,.043,.015],'cream',1);save(s,'foam_bopper','hand_R',dict(catalog_id='gp.tool.bopper',rarity='common',visual_ref='toybox.bopper',sweep_reference={'shape':'ellipsoid','center_m':[0,0,.30],'radii_m':[.104,.096,.145],'tip_m':[0,0,.449]},binding='existing item only; no catalog/stats edits'))
# Head-local expression cover. A smooth faceted patch encloses all ART009 front eye geometry, fades to original spherical surface at edges.
# Color override face_cover to actor's existing skin; never stack ART004 overlays. Faces vary eye and brow geometry/mouth, not recolors.
def facez(x,y):
 r=math.hypot(x/.215,y/.212);return math.sqrt(max(0,.23**2-x*x-y*y))+.004+.043*(1-r*r)**2+.054*math.exp(-((abs(x)-.115)/.055)**2-((y-.117)/.050)**2)*min(1,max(0,(1-r)/.11))
def oval_patch(s,n,cx,cy,rx,ry,k,gap=.004,bump=.012):
 N=32;L=5;vv=[[cx,cy,facez(cx,cy)+gap+bump]];ff=[]
 for r in range(1,L+1):
  for i in range(N):
   a=2*math.pi*i/N;x=cx+rx*r/L*math.cos(a);y=cy+ry*r/L*math.sin(a);vv.append([x,y,facez(x,y)+gap+bump*(1-(r/L)**2)])
 for i in range(N):ff.append([0,1+i,1+(i+1)%N])
 for r in range(1,L):
  j=1+(r-1)*N;k0=j+N
  for i in range(N):ni=(i+1)%N;ff.extend([[j+i,k0+i,k0+ni],[j+i,k0+ni,j+ni]])
 m=tm.Trimesh(vv,ff,process=False);m.fix_normals();return add(s,n,m,k)
for name,eyes,brow,mouth in [('brace',(.047,.027),'stern','flat'),('rebound',(.043,.060),'lift','smile'),('showboat',(.052,.037),'asym','smirk'),('startled',(.052,.065),'raised','open'),('focused',(.038,.046),'flat','flat')]:
 s=scene();N=48;levels=10;xy=[[0,0]];faces=[]
 for r in range(1,levels+1):
  for i in range(N):a=2*math.pi*i/N;xy.append([.215*r/levels*math.cos(a),.212*r/levels*math.sin(a)])
 for i in range(N):faces.append([0,1+i,1+(i+1)%N])
 for r in range(1,levels):
  j=1+(r-1)*N;k=j+N
  for i in range(N):ni=(i+1)%N;faces.extend([[j+i,k+i,k+ni],[j+i,k+ni,j+ni]])
 v=[]
 for x,y in xy:
  v.append([x,y,facez(x,y)])
 cover=tm.Trimesh(v,faces,process=False);cover.fix_normals();add(s,'face_cover',cover,'skin')
 for side in [-1,1]:
  ey=.035+(.008*side if brow=='asym' else 0);ex=side*.079;oval_patch(s,'eye_white_'+str(side),ex,ey,*eyes,'cream',.004,.012);oval_patch(s,'iris_'+str(side),ex+(-.008 if name=='showboat' else 0),ey,eyes[0]*.49,eyes[1]*.72,'amber' if name=='rebound' else 'ink',.018,.006);oval_patch(s,'glint_'+str(side),ex-.009,ey+.012,.009,.009,'cream',.026,.002)
  iy=.083 if brow=='stern' else .106 if brow=='flat' else .128;oy=.128 if brow=='stern' else .104 if brow=='flat' else .105 if brow=='lift' else .137 if brow=='raised' else .112+side*.024;path(s,'brow_'+str(side),[[x,y,facez(x,y)+.006] for x,y in zip(np.linspace(side*.034,side*.122,5),np.linspace(iy,oy,5))],.010,'ink')
 if mouth=='open':oval_patch(s,'mouth',0,-.078,.034,.041,'ink',.005,.004)
 else:
  pts=[[x,-.08+(.028*(x/.065)**2 if mouth=='smile' else .022*(x/.065) if mouth=='smirk' else 0)] for x in np.linspace(-.065,.065,7)];path(s,'mouth',[[x,y,facez(x,y)+.005] for x,y in pts],.009,'ink')
 save(s,'face_'+name,'head',dict(expression_id=name,skin_material_override='skin',binding='exclusive face_cover; inherit original skin color; suppress previous face cover; fit checked against ART009 base face but cap clipping needs runtime'))
assetmap={'request_id':'ART-010A','version':'0.3','status':'delivered_offline_pending_runtime','source_rig_sha256':sha(base),'source_models':[{'path':str(p.relative_to(D)),'sha256':sha(p)} for p in sorted((D/'assets/art/characters/ART-009').glob('*.glb'))],'units':'metres; +Y up +Z forward; L +X','assets':records,'catalog_semantics':'Existing IDs and exact rarity from GP001 PR37; select by item id, not visual_ref alone. Blade/orb only staged prototypes. No inventory, damage or rarity mutation.','provenance':'Original project geometry; intended commercial redistribution; no external IP.','limitations':'Rigid bone-local meshes, single LOD0; arbitrary-pose/gear clipping, face cover seam/material tint, engine import and performance untested.'};(A/'ART-010_visual_map.json').write_text(json.dumps(assetmap,indent=2)+'\n');print('assets',len(records),'triangles',sum(r['triangles'] for r in records))
# Deterministic reusable FX layers, explicit gate: resolver values only, not gameplay authority.
F=O/'assets/art/effects/ART-010';F.mkdir(parents=True,exist_ok=True)
fx={}
for key,color,d,rad,spokes in [('parry_success','#7BF2E8',.26,.46,8),('critical','#FFD46A',.32,.68,12),('charge_ready','#8FA9FF',.35,.36,6),('charge_release','#B5DAFF',.28,.64,10),('boss_warning','#EB9B5A',.60,.85,8),('power_contact','#F5E2AD',.31,.78,10)]:
 fx[key]={'duration_s':d,'color_srgb':color,'layers':[{'primitive':'ring','radius_m_keys':[[0,.07],[d*.35,rad*.7],[d,rad]],'opacity_keys':[[0,.85],[d*.35,.75],[d,0]],'width_m':.025},{'primitive':'line_segments','paths_m':[[[math.cos(a)*rad*.30,math.sin(a)*rad*.30,0],[math.cos(a+.12)*rad*.65,math.sin(a+.12)*rad*.65,0],[math.cos(a)*rad,math.sin(a)*rad,0]] for a in np.arange(spokes)*2*math.pi/spokes],'opacity_keys':[[0,.9],[d,0]],'width_m':.018}],'space':'contact plane or emitter billboard; warning at authored telegraph, parry/crit/power only confirmed outcomes; charge_ready only actual held charge threshold','max_instances_per_activation':1}
(F/'impact_presets.json').write_text(json.dumps({'request_id':'ART-010C','version':'0.3','presets':fx,'cap_hint':24,'no_fullscreen_flash':True,'gates':'critical only crit=true; parry_success only actual successful parry; power_contact actual contact, launch separate outcome; cancel charge effects on interruption; boss warning once per committed visible telegraph. No hit authority.'},indent=2)+'\n')
