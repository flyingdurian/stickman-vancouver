/* ENGINE-005B: bounded 2-D rigid-body contact solver for the stylized 3-D city. */
const Physics05B=(()=>{
 const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),dot=(x,z,a,b)=>x*a+z*b;
 function axes(b){return [[Math.cos(b.heading),-Math.sin(b.heading)],[Math.sin(b.heading),Math.cos(b.heading)]]}
 function extent(b,ax){let [r,f]=axes(b);return b.halfW*Math.abs(dot(...r,...ax))+b.halfL*Math.abs(dot(...f,...ax))}
 function support(b,nx,nz){let [r,f]=axes(b);let a=dot(...r,nx,nz),c=dot(...f,nx,nz);return [b.x+r[0]*b.halfW*Math.sign(Math.abs(a)<1e-5?0:a)+f[0]*b.halfL*Math.sign(Math.abs(c)<1e-5?0:c),b.z+r[1]*b.halfW*Math.sign(Math.abs(a)<1e-5?0:a)+f[1]*b.halfL*Math.sign(Math.abs(c)<1e-5?0:c)]}
 function contact(a,b){let dx=b.x-a.x,dz=b.z-a.z,best=Infinity,nx=0,nz=0;if(Math.hypot(dx,dz)>Math.hypot(a.halfW,a.halfL)+Math.hypot(b.halfW,b.halfL))return null;for(const axis of [...axes(a),...axes(b)]){const d=dot(dx,dz,...axis),depth=extent(a,axis)+extent(b,axis)-Math.abs(d);if(depth<=0)return null;if(depth<best){best=depth;nx=axis[0]*(d<0?-1:1);nz=axis[1]*(d<0?-1:1)}}let pa=support(a,nx,nz),pb=support(b,-nx,-nz);return {nx,nz,depth:best,x:(pa[0]+pb[0])*.5,z:(pa[1]+pb[1])*.5}}
 function body(x,z,heading=0,halfW=.9,halfL=2.2,mass=1200){return {x,z,heading,halfW,halfL,mass,inv:mass>0?1/mass:0,ii:mass>0?3/(mass*(halfW*halfW+halfL*halfL)):0,vx:0,vz:0,omega:0}}
 function solve(a,b,c,e=.28){let {nx,nz,depth,x,z}=c,arx=x-a.x,arz=z-a.z,brx=x-b.x,brz=z-b.z;let ra=arz*nx-arx*nz,rb=brz*nx-brx*nz;let avx=a.vx+a.omega*arz,avz=a.vz-a.omega*arx,bvx=b.vx+b.omega*brz,bvz=b.vz-b.omega*brx,rv=dot(bvx-avx,bvz-avz,nx,nz),den=a.inv+b.inv+ra*ra*a.ii+rb*rb*b.ii;let j=den>0&&rv<0?-(1+e)*rv/den:0;
  a.vx-=nx*j*a.inv;a.vz-=nz*j*a.inv;a.omega-=ra*j*a.ii;b.vx+=nx*j*b.inv;b.vz+=nz*j*b.inv;b.omega+=rb*j*b.ii;
  let total=a.inv+b.inv;if(total){let correction=Math.max(0,depth-.018)*.78/total;a.x-=nx*correction*a.inv;a.z-=nz*correction*a.inv;b.x+=nx*correction*b.inv;b.z+=nz*correction*b.inv}return {impulse:j,closing:Math.max(0,-rv)}}
 function advance(b,dt){b.x+=b.vx*dt;b.z+=b.vz*dt;b.heading+=b.omega*dt;b.omega=clamp(b.omega,-4,4)}
 function pointDistance(b,x,z){let dx=x-b.x,dz=z-b.z,[r,f]=axes(b);let a=dot(dx,dz,...r),c=dot(dx,dz,...f);return Math.hypot(Math.max(0,Math.abs(a)-b.halfW),Math.max(0,Math.abs(c)-b.halfL))}
 function world(b,x,z){let [r,f]=axes(b);return {x:b.x+x*r[0]+z*f[0],z:b.z+x*r[1]+z*f[1]}}
 return Object.freeze({body,contact,solve,advance,pointDistance,world,clamp});
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Physics05B;
