// Tarot v2 drawing library: engraving-style helpers (Canvas2D, deterministic)
const SC = 2.5, PI = Math.PI, INK = '#14100d';
const P = { paper:'#e4d5b3', cream:'#eadfc4', red:'#b0432b', redD:'#8c3322', must:'#d6a22c', mustD:'#b28420', sage:'#7e8c57', olive:'#5d6a3b', blue:'#8d9ba6', blueD:'#5f7080', slate:'#3f4c5b', grey:'#a69f93', greyL:'#c8c2b4', greyD:'#7b756b', skin:'#dcb78f', skinD:'#c39a74', brown:'#8a6a40', white:'#efe8d4' };
function rng(s){return function(){s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
const lerp=(a,b,u)=>a+(b-a)*u;
function mk(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return[c,c.getContext('2d')]}
function pl(c,p){c.beginPath();c.moveTo(p[0][0],p[0][1]);for(let i=1;i<p.length;i++)c.lineTo(p[i][0],p[i][1]);c.closePath()}
function sp(c,p){const n=p.length;c.beginPath();const m=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2];let m0=m(p[n-1],p[0]);c.moveTo(m0[0],m0[1]);
  for(let i=0;i<n;i++){const q=p[i],mm=m(q,p[(i+1)%n]);c.quadraticCurveTo(q[0],q[1],mm[0],mm[1])}c.closePath()}
function bbox(p){let a=1e9,b=1e9,c=-1e9,d=-1e9;p.forEach(q=>{a=Math.min(a,q[0]);b=Math.min(b,q[1]);c=Math.max(c,q[0]);d=Math.max(d,q[1])});return[a,b,c,d]}
// engraved hatch lines clipped to a path. o:{a,g,w,f0,f1,al,col,seed,dash}
function hatchP(c,path,bb,o){
  const r=rng(o.seed||7),a=o.a??.8,g=o.g||4,w=o.w||1,f0=o.f0??1,f1=o.f1??1;
  const cx=(bb[0]+bb[2])/2,cy=(bb[1]+bb[3])/2,d=Math.hypot(bb[2]-bb[0],bb[3]-bb[1])/2+2,ca=Math.cos(a),sa=Math.sin(a);
  c.save();path();c.clip();c.strokeStyle=o.col||INK;c.lineCap='round';c.globalAlpha=o.al??1;
  for(let off=-d;off<d;off+=g*(.8+.4*r())){const u=(off+d)/(2*d),f=f0+(f1-f0)*u;if(f<.12)continue;
    c.lineWidth=w*f;c.beginPath();const jx=(r()-.5)*1.2;
    const bx=cx-sa*off+jx,by=cy+ca*off;
    if(o.dash){let s=-d;while(s<d){const L=(.25+r()*.9)*o.dash,gp=r()*o.dash*.5;c.moveTo(bx+ca*s,by+sa*s);c.lineTo(bx+ca*(s+L),by+sa*(s+L)+(r()-.5)*.8);s+=L+gp}}
    else{c.moveTo(bx-ca*d,by-sa*d);c.lineTo(bx+ca*d,by+sa*d)}
    c.stroke()}
  c.restore()}
// stipple dots in path
function stip(c,path,bb,n,s,col,seed){const r=rng(seed||3);c.save();path();c.clip();c.fillStyle=col||INK;
  for(let i=0;i<n;i++){const x=lerp(bb[0],bb[2],r()),y=lerp(bb[1],bb[3],r());c.fillRect(x,y,s*(.6+r()*.8),s*(.6+r()*.8))}c.restore()}
// shape: fill (offset for misregistration) + hatches + stipple + outline
function shape(c,pts,fill,o={}){
  const path=()=>o.s?sp(c,pts):pl(c,pts),bb=o.bb||bbox(pts);
  if(fill){c.save();c.translate(o.mx??1.4,o.my??1);path();c.fillStyle=fill;c.fill();c.restore()}
  if(o.h)for(const h of o.h)hatchP(c,path,bb,h);
  if(o.st)stip(c,path,bb,o.st[0],o.st[1],o.st[2],o.st[3]);
  if(o.lw!==0){path();c.strokeStyle=o.lc||INK;c.lineWidth=o.lw||2.2;c.lineJoin='round';c.stroke()}
}
function line(c,pts,lw,col,smooth){c.beginPath();c.moveTo(pts[0][0],pts[0][1]);
  if(smooth&&pts.length>2){for(let i=1;i<pts.length-1;i++){const m=[(pts[i][0]+pts[i+1][0])/2,(pts[i][1]+pts[i+1][1])/2];c.quadraticCurveTo(pts[i][0],pts[i][1],m[0],m[1])}c.lineTo(pts[pts.length-1][0],pts[pts.length-1][1])}
  else for(let i=1;i<pts.length;i++)c.lineTo(pts[i][0],pts[i][1]);
  c.strokeStyle=col||INK;c.lineWidth=lw||1.5;c.lineCap='round';c.lineJoin='round';c.stroke()}
// flowing fold strokes: n curved strokes from (x0..x1, y0) fanning to y1; clipped to path
function drape(c,path,o){const r=rng(o.seed||11);c.save();path();c.clip();c.strokeStyle=o.col||INK;c.lineCap='round';
  for(let i=0;i<o.n;i++){const u=(i+r()*.8)/o.n,xs=lerp(o.x0,o.x1,u),ys=o.y0+r()*(o.jy||14),len=o.y1-ys*(0.6+0.4*r());
    const xe=xs+(u-.5)*o.spread+(o.sway||0)*(0.4+u*0.6),bend=(r()-.5)*(o.bend||10);
    const ye=ys+(o.y1-ys)*(.55+.45*r());
    c.lineWidth=(o.w||1.2)*(.6+.8*r());c.globalAlpha=o.al??1;c.beginPath();c.moveTo(xs,ys);c.quadraticCurveTo(xs+(xe-xs)*.4+bend,ys+(ye-ys)*.5,xe,ye);c.stroke()}
  c.restore()}
function circ(c,x,y,r,fill,lw,o={}){const pts=[];const n=18;for(let i=0;i<n;i++){const a=i/n*2*PI;pts.push([x+Math.cos(a)*r,y+Math.sin(a)*r*(o.sy||1)])}shape(c,pts,fill,Object.assign({s:true,lw:lw??2},o))}
function ell(c,x,y,rx,ry,fill,lw,o={}){const pts=[];const n=16;for(let i=0;i<n;i++){const a=i/n*2*PI;pts.push([x+Math.cos(a)*rx,y+Math.sin(a)*ry])}shape(c,pts,fill,Object.assign({s:true,lw:lw??2},o))}
// capsule limb between two points
function limb(c,a,b,w0,w1,fill,o={}){const dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1,nx=-dy/L,ny=dx/L;
  const pts=[[a[0]+nx*w0,a[1]+ny*w0],[a[0]-nx*w0,a[1]-ny*w0],[b[0]-nx*w1,b[1]-ny*w1],[b[0]+nx*w1,b[1]+ny*w1]];
  const ex=dx/L*w1*.8,ey=dy/L*w1*.8;pts.splice(3,0,[b[0]+ex,b[1]+ey]);const sx=-dx/L*w0*.8,sy=-dy/L*w0*.8;pts.splice(0,0,[a[0]+sx,a[1]+sy]);
  shape(c,pts,fill,Object.assign({s:true},o));return pts}
function star4(c,x,y,r,fill){c.beginPath();for(let i=0;i<8;i++){const a=i*PI/4-PI/2,rr=i%2?r*.28:r;c.lineTo(x+Math.cos(a)*rr,y+Math.sin(a)*rr)}c.closePath();c.fillStyle=fill||INK;c.fill()}
function text(c,s,x,y,size,col,ls){c.save();c.font=`bold ${size}px "Liberation Serif","DejaVu Serif",serif`;c.textAlign='center';c.textBaseline='alphabetic';c.letterSpacing=(ls||0)+'px';c.fillStyle=col||INK;c.fillText(s,x,y);c.restore()}
// ---- scene bits
function sunRays(c,x,y,r,t,n,col,len){c.save();c.strokeStyle=col||INK;c.lineCap='round';
  for(let i=0;i<n;i++){const a=i/n*2*PI+t*.25,L=(i%2?.55:1)*len;c.lineWidth=i%2?1:1.5;c.beginPath();c.moveTo(x+Math.cos(a)*(r+5),y+Math.sin(a)*(r+5));c.lineTo(x+Math.cos(a)*(r+5+L),y+Math.sin(a)*(r+5+L));c.stroke()}c.restore()}
function pillar(c,x,y0,y1,w,fill,seed,flute){const hw=w/2,capH=12,baseH=12;
  shape(c,[[x-hw,y0+capH],[x+hw,y0+capH],[x+hw,y1-baseH],[x-hw,y1-baseH]],fill,{h:[{a:PI/2,g:3.2,w:1,f0:0,f1:1.2,seed:seed},{a:PI/2+.05,g:7,w:.7,f0:.5,f1:.5,al:.7,seed:seed+1}],st:[60,1.1,INK,seed]});
  if(flute)for(let k=1;k<4;k++){const xx=x-hw+w*k/4;line(c,[[xx,y0+capH],[xx,y1-baseH]],1,INK)}
  shape(c,[[x-hw-5,y0],[x+hw+5,y0],[x+hw+3,y0+capH],[x-hw-3,y0+capH]],fill,{lw:2});
  shape(c,[[x-hw-5,y1-baseH],[x+hw+5,y1-baseH],[x+hw+7,y1],[x-hw-7,y1]],fill,{lw:2,h:[{a:0,g:3,w:.8,f0:0,f1:1,seed:seed+3}]});
  line(c,[[x-hw-3,y0+5],[x+hw+3,y0+5]],1,INK)}
function mountain(c,pts,fill,seed,dark){shape(c,pts,fill,{h:[{a:2.2,g:3.2,w:.9,f0:.3,f1:1.1,seed:seed},{a:.5,g:6,w:.7,f0:0,f1:.8,al:.7,seed:seed+1}],lw:1.8,st:[40,1,INK,seed]})}
function cloudP(c,x,y,s,fill,t){const parts=[[0,0,16],[18,-10,20],[40,-4,18],[56,4,13],[-14,6,12]];
  c.save();c.translate(x,y);c.scale(s,s);c.lineJoin='round';
  c.strokeStyle=INK;c.lineWidth=2.4/s;parts.forEach(q=>{c.beginPath();c.arc(q[0],q[1],q[2],0,2*PI);c.stroke()});
  c.fillStyle=fill;parts.forEach(q=>{c.beginPath();c.arc(q[0],q[1],q[2]-1.1,0,2*PI);c.fill()});
  c.fillRect(-12,4,66,14);c.strokeStyle=INK;c.lineWidth=2.4/s;c.beginPath();c.moveTo(-14,18);c.lineTo(58,18);c.stroke();
  c.lineWidth=1/s;parts.forEach(q=>{c.beginPath();c.arc(q[0]+2,q[1]+3,q[2]*.6,.3,2.2);c.stroke()});
  c.restore()}
function grass(c,x0,x1,y0,y1,seed,col){const r=rng(seed);c.save();c.strokeStyle=col||INK;c.lineCap='round';
  for(let i=0;i<(x1-x0)*(y1-y0)/38;i++){const x=lerp(x0,x1,r()),y=lerp(y0,y1,r()),h=3+r()*6;c.lineWidth=.8+r()*.5;c.beginPath();c.moveTo(x,y);c.lineTo(x+(r()-.5)*3,y-h);c.stroke()}c.restore()}
// card chrome
function chrome(c,num,title,o){const W=400,H=628;
  const path=()=>{c.beginPath();c.roundRect(0,0,W,H,16)};
  path();c.fillStyle=P.paper;c.fill();
  // age stains
  c.save();path();c.clip();for(const [x,y,r,a] of [[0,0,180,.28],[W,H,200,.3],[W,0,120,.2],[0,H,140,.22]]){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgba(150,110,60,${a})`);g.addColorStop(1,'rgba(150,110,60,0)');c.fillStyle=g;c.fillRect(0,0,W,H)}c.restore();
  c.beginPath();c.roundRect(5,5,W-10,H-10,13);c.strokeStyle=INK;c.lineWidth=4.5;c.stroke();
  c.beginPath();c.roundRect(12,12,W-24,H-24,9);c.lineWidth=1.2;c.stroke();
  c.beginPath();c.rect(22,56,W-44,518);c.lineWidth=3;c.stroke();
  c.beginPath();c.moveTo(22,578);c.lineTo(W-22,578);c.lineWidth=1.3;c.stroke();
  text(c,num,W/2,46,27,INK,3);
  c.save();if(window.GLOW>0){c.shadowColor='#f2b23a';c.shadowBlur=22*GLOW;text(c,title,W/2,614,(o&&o.tsize)||31,'#3a2a10',(o&&o.tls)||5)}text(c,title,W/2,614,(o&&o.tsize)||31,INK,(o&&o.tls)||5);c.restore();
  if(o&&o.corners)o.corners(c)}
function windowClip(c){c.beginPath();c.rect(23.5,57.5,353,516);c.clip()}

function face(c,x,y,o){o=o||{};c.save();c.translate(x,y);
  // ears
  ell(c,-18,0,3.5,6,P.skin,1.3);ell(c,18,0,3.5,6,P.skin,1.3);
  shape(c,[[-17,-12],[-15,-22],[0,-26],[15,-22],[17,-12],[16,4],[11,18],[0,25],[-11,18],[-16,4]],o.skin||P.skin,{s:true,lw:1.9,h:[{a:1.4,g:2.4,w:.8,f0:1.1,f1:0,seed:(o.seed||1)},{a:.5,g:2.8,w:.5,f0:0,f1:.6,seed:(o.seed||1)+1,al:.6}]});
  // brows, eyes
  const bw=o.female?1.3:2.1;line(c,[[-14,-8],[-8,-11],[-3,-9]],bw);line(c,[[14,-8],[8,-11],[3,-9]],bw);
  for(const sx of[-1,1]){c.save();c.scale(sx,1);c.beginPath();c.moveTo(4,-4);c.quadraticCurveTo(9,-8,14,-4);c.quadraticCurveTo(9,-1.5,4,-4);c.fillStyle='#efe8d4';c.fill();c.strokeStyle=INK;c.lineWidth=1.2;c.stroke();c.beginPath();c.arc(9,-4.3,2.1,0,2*PI);c.fillStyle=INK;c.fill();c.restore()}
  line(c,[[0,-6],[-3,6],[0,8],[3,7]],1.3);line(c,[[-4,9],[-2.5,10.5]],1);
  if(o.female){shape(c,[[-6,14],[0,12.5],[6,14],[0,18]],P.red,{lw:1.2,s:true})}else{line(c,[[-6,14.5],[0,13],[6,14.5]],1.6)}
  line(c,[[-9,-14],[-6,-15]],.8);c.restore()}
function fist(c,x,y,a,s,col){c.save();c.translate(x,y);c.rotate(a);c.scale(s||1,s||1);
  shape(c,[[-9,-8],[9,-8],[10,6],[0,10],[-10,6]],col||P.skin,{s:true,lw:1.7,h:[{a:1.2,g:2.4,w:.7,f0:1,f1:0,seed:5}]});
  for(let i=1;i<4;i++)line(c,[[-9+i*4.5,-7],[-9+i*4.5,1]],1);line(c,[[-9,1],[9,1]],1.1);
  limb(c,[-9,6],[-4,-6],2.6,2.2,col||P.skin,{lw:1.3});c.restore()}
function flame(c,x,y,s,t,seed,big){const r=rng(seed);c.save();c.translate(x,y);c.scale(s,s);
  const w=k=>Math.sin(t*(6+k)+seed*1.7+k)*2;
  const pts=[[-9,0],[-11,-9+w(1)],[-5,-18+w(2)],[-8,-30+w(3)],[-1,-42+w(4)*1.5],[2,-52+w(5)*2],[4,-38+w(1)],[10,-28+w(3)],[8,-14+w(2)],[11,-6],[7,0]];
  shape(c,pts,P.red,{s:true,lw:1.8,h:[{a:1.5,g:2.6,w:.8,f0:1,f1:0,seed:seed}]});
  const p2=[[-4,0],[-5,-8+w(2)],[-1,-20+w(1)],[1,-28+w(4)],[3,-16+w(3)],[5,-6],[3,0]];
  shape(c,p2,P.must,{s:true,lw:1.2});c.restore()}
