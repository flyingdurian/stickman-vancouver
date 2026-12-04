const assert=require('node:assert/strict');const P=require('../engine/physics05b.js');let count=0;function test(n,fn){fn();console.log('PASS',n);count++}const momentum=(a,b)=>[a.mass*a.vx+b.mass*b.vx,a.mass*a.vz+b.mass*b.vz];
test('separate OBBs',()=>assert.equal(P.contact(P.body(0,0),P.body(0,8)),null));
test('head-on momentum transfer',()=>{let a=P.body(0,0),b=P.body(0,4.2);a.vz=10;let before=momentum(a,b);let c=P.contact(a,b);assert(c);let j=P.solve(a,b,c);assert(j.impulse>0&&b.vz>4&&a.vz<6);assert(Math.abs(momentum(a,b)[1]-before[1])<1e-7);assert(a.z<0&&b.z>4.2)});
test('offset contact induces yaw',()=>{let a=P.body(0,0),b=P.body(.75,4);a.vz=9;let j=P.solve(a,b,P.contact(a,b));assert(j.impulse>0);assert(Math.abs(a.omega)+Math.abs(b.omega)>.05)});
test('static wall cannot move',()=>{let a=P.body(0,0),b=P.body(0,2.6,0,3,.6,0);a.vz=8;let c=P.contact(a,b);assert(c);P.solve(a,b,c);assert.equal(b.z,2.6);assert.equal(b.vz,0);assert(a.vz<0)});
test('separating contacts no new impulse',()=>{let a=P.body(0,0),b=P.body(0,4.2);a.vz=-3;b.vz=3;assert.equal(P.solve(a,b,P.contact(a,b)).impulse,0)});
test('rotated car point distance',()=>{let a=P.body(0,0,Math.PI/2);assert.equal(P.pointDistance(a,1.5,0),0);assert(P.pointDistance(a,0,2)>.9)});
test('bounded fixed-step contact stability',()=>{let a=P.body(0,0),b=P.body(.8,4);a.vz=16;for(let i=0;i<900;i++){P.advance(a,1/90);P.advance(b,1/90);let c=P.contact(a,b);if(c)P.solve(a,b,c);assert([a.x,a.z,a.vx,a.vz,a.omega,b.x,b.z,b.vx,b.vz,b.omega].every(Number.isFinite))}});
console.log(count+' deterministic checks passed');
