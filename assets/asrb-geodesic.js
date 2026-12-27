/* ASRB Geodesic Explorer. All distances use a spherical Earth, R=6371 km. */
(function(root){
"use strict";
const R=6371, rad=Math.PI/180, deg=1/rad, clamp=(n,a,b)=>Math.min(b,Math.max(a,n));
const wrap=x=>((x+Math.PI)%(2*Math.PI)+2*Math.PI)%(2*Math.PI)-Math.PI;
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), norm=a=>Math.hypot(...a), unit=a=>{const n=norm(a);return n?a.map(x=>x/n):[0,0,1]};
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const vec=(lat,lon)=>[Math.cos(lat)*Math.cos(lon),Math.cos(lat)*Math.sin(lon),Math.sin(lat)];
const ll=v=>[Math.asin(clamp(v[2],-1,1)),Math.atan2(v[1],v[0])];
const merc=lat=>Math.asinh(Math.tan(lat)), invMerc=y=>Math.atan(Math.sinh(y));
function calculate(a,b){
 const p=a.map(v=>v*rad),q=b.map(v=>v*rad),u=vec(...p),v=vec(...q);
 const c=clamp(dot(u,v),-1,1),sin=norm(cross(u,v)),angle=Math.atan2(sin,c);
 const dlat=q[0]-p[0],dlon=wrap(q[1]-p[1]),dpsi=merc(q[0])-merc(p[0]);
 const scale=Math.abs(dpsi)>1e-11?dlat/dpsi:Math.cos(p[0]);
 const great=R*angle,rhumb=R*Math.hypot(dlat,scale*dlon);
 // At exact antipodes there are infinitely many shortest routes. Choose one deterministic plane.
 const antipodal=c<0&&sin<1e-10;
 const tangent=antipodal?unit(cross(unit(Math.abs(u[2])<.9?[0,0,1]:[0,1,0]),u)):sin>1e-15?unit(v.map((x,i)=>x-c*u[i])):unit(cross([0,0,1],u));
 const gc=[],rh=[];for(let i=0;i<=240;i++){
  const t=i/240;
  gc.push(i===0?u:i===240?v:unit(u.map((x,j)=>x*Math.cos(angle*t)+tangent[j]*Math.sin(angle*t))));
  rh.push(vec(invMerc(merc(p[0])+dpsi*t),p[1]+dlon*t));
 }
 const savings=Math.max(0,rhumb-great);
 return {great,rhumb,savings,percent:rhumb>0?100*savings/rhumb:0,gc,rh,antipodal};
}
const math={calculate,vec,ll,wrap,merc,invMerc};
if(typeof module!=="undefined"&&module.exports)module.exports=math;
if(!root||!root.document)return;
const doc=root.document,$=id=>doc.getElementById(id),canvas=$("route-canvas");if(!canvas)return;
const ctx=canvas.getContext("2d");if(!ctx)return;
const cities=[
 ["Tokyo",35.6762,139.6503],["New York",40.7128,-74.006],["Toronto",43.6532,-79.3832],["Vancouver",49.2827,-123.1207],["Los Angeles",34.0522,-118.2437],["Chicago",41.8781,-87.6298],["Mexico City",19.4326,-99.1332],["São Paulo",-23.5505,-46.6333],["Buenos Aires",-34.6037,-58.3816],["London",51.5072,-0.1276],["Paris",48.8566,2.3522],["Frankfurt",50.1109,8.6821],["Berlin",52.52,13.405],["Moscow",55.7558,37.6173],["Saint Petersburg",59.9311,30.3609],["Novosibirsk",55.0084,82.9357],["Istanbul",41.0082,28.9784],["Cairo",30.0444,31.2357],["Johannesburg",-26.2041,28.0473],["Dubai",25.2048,55.2708],["Delhi",28.6139,77.209],["Singapore",1.3521,103.8198],["Beijing",39.9042,116.4074],["Shanghai",31.2304,121.4737],["Hong Kong",22.3193,114.1694],["Harbin",45.8038,126.535],["Seoul",37.5665,126.978],["Sydney",-33.8688,151.2093],["Auckland",-36.8485,174.7633],["Anchorage",61.2181,-149.9003],["Reykjavík",64.1466,-21.9426],["Honolulu",21.3099,-157.8581]
];
const translate=s=>root.ALD?.t(s)||s, number=(x,places=0)=>new Intl.NumberFormat(root.ALD?.active||"en",{minimumFractionDigits:places,maximumFractionDigits:places}).format(x);
let mode="globe",route,labels=["Tokyo","New York"],center=[0,0],coasts=[],grid=[],coastLL=[],frame=0,drag=null;
const gridLL=[];
for(let lat=-75;lat<=75;lat+=15)gridLL.push(Array.from({length:181},(_,i)=>[lat*rad,(-180+i*2)*rad]));
for(let lon=-180;lon<180;lon+=15)gridLL.push(Array.from({length:91},(_,i)=>[(-90+i*2)*rad,lon*rad]));
grid=gridLL.map(r=>r.map(p=>vec(...p)));
function schedule(){if(!frame)frame=requestAnimationFrame(()=>{frame=0;draw()})}
function setCity(side,index){const select=$(side+"-city");select.value=String(index);if(index!=="custom"){const c=cities[Number(index)];$(side+"-lat").value=c[1];$(side+"-lon").value=c[2]}}
for(const side of ["from","to"]){
 const sel=$(side+"-city");
 cities.forEach((c,i)=>sel.append(new Option(c[0],String(i))));
 sel.append(new Option("Custom coordinates","custom"));
 sel.addEventListener("change",()=>{if(sel.value!=="custom"){setCity(side,sel.value);compare()}});
 for(const part of ["lat","lon"])$(side+"-"+part).addEventListener("input",()=>{$(side+"-city").value="custom";clear("Coordinates changed. Select Compare routes to update.")});
}
function values(side){return [$(side+"-lat").valueAsNumber,$(side+"-lon").valueAsNumber]}
function name(side){const i=$(side+"-city").value;return i==="custom"?(side==="from"?"Departure":"Destination"):cities[Number(i)][0]}
function clear(message){route=null;$("route-status").textContent=message;for(const id of ["great-distance","rhumb-distance","saved-distance","saved-percent"])$(id).textContent="—";schedule()}
function fit(){if(route){const mid=ll(route.gc[Math.floor(route.gc.length/2)]);center=[mid[0],mid[1]];}schedule()}
function showResults(){if(!route)return;$("great-distance").textContent=number(route.great)+" km";$("rhumb-distance").textContent=number(route.rhumb)+" km";$("saved-distance").textContent=number(route.savings)+" km";$("saved-percent").textContent=number(route.percent,1)+"%"}
function compare(){
 const a=values("from"),b=values("to");
 if(![a,b].every(p=>Number.isFinite(p[0])&&Number.isFinite(p[1])&&Math.abs(p[0])<=89.9999&&Math.abs(p[1])<=180)){
  clear("Enter valid latitude and longitude values.");return}
 const candidate=calculate(a,b);
 if(candidate.great<160){clear("Choose locations at least 160 km apart.");return}
 route=candidate;labels=[name("from"),name("to")];
 $("route-status").textContent=route.antipodal?"Antipodal points have multiple equally short great-circle routes. One is shown.":"";
 showResults();fit();
}
$("route-form").addEventListener("submit",e=>{e.preventDefault();compare()});
$("swap").addEventListener("click",()=>{const a=values("from"),b=values("to"),f=$("from-city").value,t=$("to-city").value;setCity("from",t);setCity("to",f);if(t==="custom"){ $("from-lat").value=Number.isFinite(b[0])?b[0]:"";$("from-lon").value=Number.isFinite(b[1])?b[1]:""}if(f==="custom"){ $("to-lat").value=Number.isFinite(a[0])?a[0]:"";$("to-lon").value=Number.isFinite(a[1])?a[1]:""}compare()});
function example(){setCity("from","0");setCity("to","1");compare()}
$("example").addEventListener("click",example);
function changeMode(m){mode=m;$("globe-mode").setAttribute("aria-pressed",String(m==="globe"));$("map-mode").setAttribute("aria-pressed",String(m==="map"));$("globe-hint").hidden=m!=="globe";$("map-hint").hidden=m==="globe";$("back-legend").hidden=m!=="globe";schedule()}
$("globe-mode").onclick=()=>changeMode("globe");$("map-mode").onclick=()=>changeMode("map");$("reset-view").onclick=fit;
canvas.addEventListener("pointerdown",e=>{if(mode!=="globe")return;drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)});
canvas.addEventListener("pointermove",e=>{if(!drag)return;center[1]=wrap(center[1]-(e.clientX-drag[0])*.008);center[0]=clamp(center[0]+(e.clientY-drag[1])*.008,-Math.PI/2,Math.PI/2);drag=[e.clientX,e.clientY];schedule()});
for(const ev of ["pointerup","pointercancel","lostpointercapture"])canvas.addEventListener(ev,()=>{drag=null});
canvas.addEventListener("keydown",e=>{if(mode!=="globe"||!["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].includes(e.key))return;e.preventDefault();if(e.key==="ArrowLeft")center[1]-=.13;if(e.key==="ArrowRight")center[1]+=.13;if(e.key==="ArrowUp")center[0]+=.13;if(e.key==="ArrowDown")center[0]-=.13;center[0]=clamp(center[0],-Math.PI/2,Math.PI/2);center[1]=wrap(center[1]);schedule()});
function draw(){
 const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;const dpr=Math.min(2,root.devicePixelRatio||1);
 if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)}
 ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
 const globe=mode==="globe",r=Math.min(w,h)*.44,cx=w/2,cy=h/2,forward=vec(...center),east=[-Math.sin(center[1]),Math.cos(center[1]),0],north=cross(forward,east);
 const px=v=>[cx+r*dot(v,east),cy-r*dot(v,north),dot(v,forward)];
 const maxMerc=merc(85*rad),left=18,top=22,mw=w-36,mh=h-44;
 // Center longitude on the selected route so trans-Pacific examples do not split at the date line.
 const mapPoint=p=>[left+(wrap(p[1]-center[1])+Math.PI)/(2*Math.PI)*mw,top+(maxMerc-merc(clamp(p[0],-89.9999*rad,89.9999*rad)))/(2*maxMerc)*mh];
 function strokeGlobe(points,color,width,dash=[],far=false){
  ctx.beginPath();let last=null;
  for(const v of points){const p=px(v);
   if(last){const good=far?p[2]<0:p[2]>=0,previous=far?last[2]<0:last[2]>=0;
    if(good!==previous){const t=last[2]/(last[2]-p[2]),x=last[0]+(p[0]-last[0])*t,y=last[1]+(p[1]-last[1])*t;
      if(good){ctx.moveTo(x,y);ctx.lineTo(p[0],p[1])}else{ctx.moveTo(last[0],last[1]);ctx.lineTo(x,y)}}
    else if(good){ctx.moveTo(last[0],last[1]);ctx.lineTo(p[0],p[1])}
   }last=p;
  }
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([]);
 }
 // Use continuous paths for dashed routes so the dash pattern remains visible.
 function pathGlobe(points,color,width,dash=[],far=false){
  ctx.beginPath();let last=null,open=false;
  for(const v of points){const p=px(v),good=far?p[2]<0:p[2]>=0;
   if(last){const prev=far?last[2]<0:last[2]>=0;
    if(good&&!prev){const t=last[2]/(last[2]-p[2]);ctx.moveTo(last[0]+(p[0]-last[0])*t,last[1]+(p[1]-last[1])*t);open=true}
    if(!good&&prev){const t=last[2]/(last[2]-p[2]);ctx.lineTo(last[0]+(p[0]-last[0])*t,last[1]+(p[1]-last[1])*t);open=false}
   }
   if(good){if(open)ctx.lineTo(p[0],p[1]);else ctx.moveTo(p[0],p[1]);open=true}last=p;
  }
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([]);
 }
 function pathMap(points,color,width,dash=[]){
  ctx.beginPath();let last=null;for(const v of points){const p=mapPoint(v);if(!last||Math.abs(p[0]-last[0])>mw/2)ctx.moveTo(p[0],p[1]);else ctx.lineTo(p[0],p[1]);last=p}ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([])
 }
 if(globe){
  const gradient=ctx.createRadialGradient(cx-r*.33,cy-r*.4,r*.1,cx,cy,r);gradient.addColorStop(0,"#2c5771");gradient.addColorStop(.75,"#16405a");gradient.addColorStop(1,"#0c263e");
  ctx.beginPath();ctx.arc(cx,cy,r,0,2*Math.PI);ctx.fillStyle=gradient;ctx.fill();ctx.strokeStyle="#89a7b8";ctx.lineWidth=1.3;ctx.stroke();ctx.save();ctx.clip();
  if(route){pathGlobe(route.gc,"#469bb6",2,[3,5],true);pathGlobe(route.rh,"#ba8558",2,[3,5],true)}
  for(const g of grid)strokeGlobe(g,"#8aafc23c",.7);
  for(const coast of coasts)pathGlobe(coast,"#add3c4b5",1.1);
  if(route){pathGlobe(route.rh,"#ffb16d",3,[8,5]);pathGlobe(route.gc,"#65d5ff",3)}
  ctx.restore();
 }else{
  ctx.fillStyle="#173b53";ctx.fillRect(left,top,mw,mh);ctx.save();ctx.beginPath();ctx.rect(left,top,mw,mh);ctx.clip();
  for(const g of gridLL)pathMap(g,"#8aafc23c",.7);
  for(const coast of coastLL)pathMap(coast,"#add3c4b5",1.1);
  if(route){pathMap(route.rh.map(ll),"#ffb16d",3,[8,5]);pathMap(route.gc.map(ll),"#65d5ff",3)}
  ctx.restore();ctx.strokeStyle="#89a7b8";ctx.strokeRect(left,top,mw,mh)
 }
 if(route)for(const [i,v] of [route.gc[0],route.gc.at(-1)].entries()){
  const p=globe?px(v):mapPoint(ll(v));if(globe&&p[2]<0||!globe&&(p[1]<top||p[1]>top+mh))continue;
  ctx.beginPath();ctx.arc(p[0],p[1],5,0,2*Math.PI);ctx.fillStyle="#fff5de";ctx.fill();ctx.lineWidth=1.5;ctx.strokeStyle="#0c2038";ctx.stroke();
  const label=translate(labels[i]);ctx.font="bold 13px Arial";const tw=ctx.measureText(label).width;
  const tx=clamp(p[0]+9,5,Math.max(5,w-tw-6)),ty=clamp(p[1]-10,15,h-8);
  ctx.lineWidth=4;ctx.strokeStyle="#0c2038";ctx.strokeText(label,tx,ty);ctx.fillStyle="#fff5de";ctx.fillText(label,tx,ty)
 }
}
root.ASRBGeodesic=math;
new ResizeObserver(schedule).observe(canvas);
root.addEventListener("ald:languagechange",()=>{showResults();schedule()});
fetch("/assets/asrb-geodesic-coasts.json",{credentials:"same-origin"}).then(r=>{if(!r.ok)throw Error("coastlines");return r.json()}).then(rings=>{coastLL=rings.map(r=>r.map(([lon,lat])=>[lat*rad,lon*rad]));coasts=coastLL.map(r=>r.map(p=>vec(...p)));schedule()}).catch(()=>{});
example();
})(typeof window!=="undefined"?window:null);