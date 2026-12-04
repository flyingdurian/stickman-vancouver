/* ENGINE-005A: deterministic melee primitives; no DOM, physics engine or random dependency. */
const Combat05 = (() => {
  'use strict';
  const cfg = Object.freeze({ punch:Object.freeze({wind:.16,active:.12,recover:.28,cost:12,damage:19,force:2.4,radius:.115}), kick:Object.freeze({wind:.26,active:.14,recover:.42,cost:23,damage:31,force:4.2,radius:.14}) });
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), sub=(a,b)=>a.map((v,i)=>v-b[i]), add=(a,b)=>a.map((v,i)=>v+b[i]), scale=(a,s)=>a.map(v=>v*s), dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0), lerp=(a,b,t)=>add(a,scale(sub(b,a),t));
  const len=a=>Math.hypot(...a), EPS=1e-9;
  // Closest points on two finite 3-D segments, including zero-length endpoints.
  function closest(p,q,a,b){const u=sub(q,p),v=sub(b,a),w=sub(p,a),A=dot(u,u),B=dot(u,v),C=dot(v,v),D=dot(u,w),E=dot(v,w);let s=0,t=0;
    if(A<=EPS&&C<=EPS){} else if(A<=EPS)t=clamp(E/C,0,1);else if(C<=EPS)s=clamp(-D/A,0,1);else{const den=A*C-B*B;s=den>EPS?clamp((B*E-C*D)/den,0,1):0;t=(B*s+E)/C;if(t<0){t=0;s=clamp(-D/A,0,1)}else if(t>1){t=1;s=clamp((B-D)/A,0,1)}}
    const x=lerp(p,q,s),y=lerp(a,b,t);return {distance:len(sub(x,y)),s,t,point:x,targetPoint:y};}
  // Slab intersection, expanded by the strike sphere radius.
  function boxEntry(a,b,box,r=0){let lo=0,hi=1;for(let i=0;i<3;i++){const x=a[i],d=b[i]-x,l=box.min[i]-r,h=box.max[i]+r;if(Math.abs(d)<EPS){if(x<l||x>h)return null;continue}const p=(l-x)/d,q=(h-x)/d;lo=Math.max(lo,Math.min(p,q));hi=Math.min(hi,Math.max(p,q));if(lo>hi)return null}return lo;}
  const obstructed=(a,b,solids,r=0)=>solids.some(box=>boxEntry(a,b,box,r)!==null);
  function state(){return {stamina:100,action:null,queued:null,guard:false,evadeUntil:-Infinity,stunUntil:-Infinity,sequence:0};}
  const duration=k=>cfg[k].wind+cfg[k].active+cfg[k].recover;
  function phase(action,now){if(!action)return 'idle';const t=now-action.start,d=cfg[action.kind];return t<d.wind?'windup':t<d.wind+d.active?'active':t<duration(action.kind)?'recovery':'idle';}
  function request(s,kind,now,heading,allowQueue=true){if(!cfg[kind]||now<s.stunUntil||now<s.evadeUntil)return false;if(s.action&&phase(s.action,now)!=='idle'){if(allowQueue&&phase(s.action,now)==='recovery')s.queued={kind,until:now+.32,heading};return false;}if(s.stamina<cfg[kind].cost)return false;s.stamina-=cfg[kind].cost;s.guard=false;s.action={id:++s.sequence,kind,start:now,heading,resolved:false,last:null,cursor:cfg[kind].wind};return true;}
  function finish(s,now,dt,heading){if(s.action&&phase(s.action,now)==='idle'){s.action=null;let q=s.queued;s.queued=null;if(q&&q.until>=now)request(s,q.kind,now,heading,false);}if(!s.action&&!s.guard&&now>=s.stunUntil)s.stamina=clamp(s.stamina+dt*17,0,100);}
  function cancel(s,now,stun=0){s.action=null;s.queued=null;s.guard=false;s.stunUntil=Math.max(s.stunUntil,now+stun);}
  function evade(s,now){if(s.stamina<15||now<s.evadeUntil||now<s.stunUntil||s.action)return false;s.stamina-=15;s.guard=false;s.evadeUntil=now+.22;return true;}
  function facing(heading,origin,other){let d=sub(other,origin),l=Math.hypot(d[0],d[2]);return l>EPS?(Math.sin(heading)*d[0]+Math.cos(heading)*d[2])/l:1;}
  // Targets expose capsules generated from the same joint transforms used by the renderer.
  function contact(a,b,r,origin,targets,solids){let hits=[];for(const target of targets){for(const part of target.parts){const c=closest(a,b,part.a,part.b);if(c.distance>r+part.radius)continue;if(obstructed(a,c.point,solids,r)||obstructed(origin,c.targetPoint,solids,r*.5))continue;hits.push({target,part:part.id,point:c.point,targetPoint:c.targetPoint,distance:c.distance,s:c.s})}}hits.sort((x,y)=>x.s-y.s||x.distance-y.distance||String(x.target.id).localeCompare(String(y.target.id))||String(x.part).localeCompare(String(y.part)));return hits[0]||null;}
  function resolve(action,hit,defender,now,attackerOrigin){if(!hit||action.resolved)return null;action.resolved=true;const d=cfg[action.kind];if(defender.evadeUntil>now)return {kind:'evade',damage:0,force:0};const front=facing(hit.target.heading,hit.target.origin,attackerOrigin)>=.35;if(defender.guard&&front&&defender.stamina>=10){defender.stamina-=10;return {kind:'guard',damage:Math.round(d.damage*.18),force:d.force*.22};}return {kind:'hit',damage:d.damage,force:d.force};}
  // Piecewise ease: wind-up to extension, active extension to follow-through, recovery to idle.
  function envelope(kind,t){const c=cfg[kind],ease=x=>{x=clamp(x,0,1);return x*x*(3-2*x)};if(t<c.wind)return {wind:ease(t/c.wind),extend:0};if(t<c.wind+c.active){const k=ease((t-c.wind)/c.active);return {wind:1-k,extend:k}}return {wind:0,extend:1-ease((t-c.wind-c.active)/c.recover)};}
  return Object.freeze({cfg,closest,boxEntry,obstructed,state,duration,phase,request,finish,cancel,evade,facing,contact,resolve,envelope});
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Combat05;
