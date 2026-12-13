// ---------- XIII DEATH
function skull(c,x,y,s){c.save();c.translate(x,y);c.scale(s,s);
  shape(c,[[-19,-4],[-18,-19],[-8,-28],[8,-28],[18,-19],[19,-4],[15,6],[12,13],[-12,13],[-15,6]],P.cream,{s:true,lw:1.8,h:[{a:1.3,g:2.4,w:.9,f0:1.3,f1:0,seed:5},{a:.4,g:3,w:.6,f0:.2,f1:.2,al:.6,seed:6}],st:[30,.9,INK,2]});
  shape(c,[[-12,13],[12,13],[11,27],[-11,27]],P.cream,{lw:1.6,h:[{a:1.5,g:2.6,w:.7,f0:1,f1:0,seed:8}]});
  for(let i=-3;i<=3;i++)line(c,[[i*3.2,16],[i*3.2,26]],1,INK);line(c,[[-10,21],[10,21]],1,INK);
  ell(c,-9,-4,6.5,7.5,'#0b0908',1.5);ell(c,9,-4,6.5,7.5,'#0b0908',1.5);
  shape(c,[[0,4],[-3.5,12],[3.5,12]],'#0b0908',{lw:1});
  line(c,[[-15,6],[-12,13]],1.2);line(c,[[15,6],[12,13]],1.2);line(c,[[-4,-17],[0,-14],[4,-17]],1,INK);
  c.restore()}
function bonehand(c,x,y,a,open){c.save();c.translate(x,y);c.rotate(a);
  ell(c,0,0,9,8,P.cream,1.6,{h:[{a:1,g:2.4,w:.7,f0:1,f1:0,seed:4}]});
  for(let i=0;i<4;i++){const fx=-7+i*4.7,ln=open?15:10;limb(c,[fx,-4],[fx+(i-1.5)*(open?1.4:-.3),-4-ln],2.1,1.7,P.cream,{lw:1.3});line(c,[[fx-1.6,-4-ln*.5],[fx+1.6,-4-ln*.5]],.8)}
  limb(c,[-8,0],[-15,-9],2.3,1.8,P.cream,{lw:1.3});c.restore()}
function lily(c,x,y,ang,s,t,seed){c.save();c.translate(x,y);c.rotate(ang);c.scale(s,s);
  const petals=[-70,-38,-8,22,52,80];
  for(const d of petals){c.save();c.rotate(d*PI/180);shape(c,[[0,0],[-5.5,-12],[-3,-25],[0,-34],[3,-25],[5.5,-12]],P.white,{s:true,lw:1.5,h:[{a:1.5,g:2.2,w:.7,f0:1,f1:0,seed:seed+d}]});line(c,[[0,-2],[0,-28]],.8);c.restore()}
  c.fillStyle=P.mustD;for(let i=0;i<5;i++){const a=(i-2)*.3;c.beginPath();c.arc(Math.sin(a)*14,-Math.cos(a)*14,1.8,0,2*PI);c.fill();line(c,[[0,0],[Math.sin(a)*14,-Math.cos(a)*14]],.8)}
  c.restore()}
function rose(c,x,y,r,t){c.save();c.translate(x,y);ell(c,0,0,r,r*.92,'#15110e',1.5);
  c.strokeStyle='#8a8272';c.lineWidth=.9;c.beginPath();for(let a=0;a<14;a+=.2){const rr=r*.1+a*r*.062;c.lineTo(Math.cos(a)*rr,Math.sin(a)*rr*.92)}c.stroke();
  c.beginPath();c.arc(0,0,r*.9,.6,2.4);c.stroke();c.restore()}
function sceneDeathBG(c){
  // mountains
  mountain(c,[[22,432],[38,398],[56,372],[70,392],[84,382],[118,432]],P.blue,21);
  mountain(c,[[282,432],[306,404],[336,370],[356,396],[372,384],[378,384],[378,432]],P.blue,22);
  // water
  shape(c,[[22,428],[378,428],[378,466],[22,466]],'#a9b5ba',{lw:1.4,h:[{a:0,g:2.8,w:.7,f0:1,f1:0,seed:30,dash:22}]});
  // ground
  shape(c,[[22,468],[90,458],[170,474],[250,462],[330,456],[378,462],[378,574],[22,574]],P.sage,{s:false,lw:1.8,h:[{a:0.05,g:3.4,w:.8,f0:.3,f1:1,seed:31,dash:16},{a:2.4,g:6,w:.6,f0:.5,f1:.5,al:.6,seed:32}],st:[220,1.2,INK,33]});
  // path
  c.save();const pp=[[262,576],[282,548],[312,528],[296,502],[318,482],[344,470],[352,458]];
  for(let k=0;k<pp.length-1;k++){const w0=15-k*2,w1=15-(k+1)*2;limb(c,pp[k],pp[k+1],Math.max(w0,2),Math.max(w1,2),P.must,{lw:1.4,s:false})}
  c.restore();
  grass(c,22,378,478,574,9,INK);
  // foreground earth
  shape(c,[[22,552],[110,545],[200,556],[300,548],[378,552],[378,574],[22,574]],P.brown,{lw:1.5,h:[{a:.1,g:2.6,w:.9,f0:1,f1:.3,seed:40,dash:12}],st:[120,1.3,INK,41]});
  pillar(c,52,196,462,34,P.greyL,50,true);pillar(c,348,224,462,34,P.greyL,60,true);
}
function drawDeath(c,t){
  chrome(c,'XIII','DEATH',{tls:9});
  c.save();windowClip(c);
  c.fillStyle=P.cream;c.fillRect(22,56,356,520);
  // sky hatch near top
  hatchP(c,()=>{c.beginPath();c.rect(22,56,356,70)},[22,56,378,126],{a:0,g:3.6,w:.7,f0:1,f1:0,al:.5,seed:70});
  const sx=95,sy=152;sunRays(c,sx,sy,40,t,30,INK,36);
  circ(c,sx,sy,38,P.must,2.4,{h:[{a:.7,g:3.4,w:.8,f0:0,f1:1.1,seed:71}],st:[80,1,INK,72]});
  // sun face-less rings
  c.save();c.strokeStyle=INK;c.lineWidth=1;c.beginPath();c.arc(sx,sy,30,0,2*PI);c.stroke();c.restore();
  // clouds drift
  const cx=((t*7)%440)-70;cloudP(c,cx,118,.8,P.cream,t);cloudP(c,((t*5+200)%460)-90,292,.7,P.cream,t);
  // stars twinkle
  [[255,96,7],[332,86,6],[218,172,6],[300,150,5],[350,212,5]].forEach(([x,y,r],i)=>star4(c,x,y,r*(.7+.3*Math.sin(t*3+i*2)),INK));
  const key='deathbg';if(!c.__L)c.__L={};
  if(!c.__L[key]){const[lc,lx]=mk(400*SC,628*SC);lx.scale(SC,SC);sceneDeathBG(lx);c.__L[key]=lc}
  c.save();c.setTransform(1,0,0,1,0,0);c.drawImage(c.__L[key],0,0);c.restore();
  // crescent moon on right pillar
  c.save();c.translate(348,214);c.rotate(-.3);c.beginPath();c.arc(0,0,13,0,2*PI);c.save();c.clip();c.fillStyle=P.must;c.fillRect(-14,-14,28,28);c.beginPath();c.arc(6,-4,12,0,2*PI);c.fillStyle=P.cream;c.fill();c.restore();
  c.restore();
  // ----- figure
  const sway=Math.sin(t*1.5)*5+Math.sin(t*3.1)*1.5;
  const G=[284,352],a0=Math.atan2(-38,-480),da=Math.sin(t*1.5+.6)*.03,ua=a0+da+PI;
  // direction up: (sin(an), -cos(an)) with an = angle from vertical
  const an=Math.atan2(-38,480)*-1; // lean left
  const ang=-0.079+da;const u=[Math.sin(ang),-Math.cos(ang)],nl=[u[1],-u[0]];
  const T=[G[0]+u[0]*250,G[1]+u[1]*250],B=[G[0]-u[0]*250,G[1]-u[1]*250];
  const drawScythe=()=>{
  limb(c,B,T,4.2,3.6,P.brown,{lw:2,h:[{a:Math.atan2(u[1],u[0]),g:2.2,w:.8,f0:1,f1:.2,seed:81}],s:false});
  const W=(lx,ly)=>[T[0]+nl[0]*lx+u[0]*ly,T[1]+nl[1]*lx+u[1]*ly];
  const blade=[W(0,16),W(30,34),W(75,40),W(118,28),W(152,-4),W(158,-20),W(128,6),W(90,18),W(48,14),W(10,2)];
  shape(c,blade,'#8d979f',{s:true,lw:2.2,h:[{a:Math.atan2(nl[1],nl[0])+.05,g:2.4,w:.8,f0:1.3,f1:.2,seed:82}]});
  shape(c,[W(-7,-8),W(7,-8),W(9,16),W(-9,16)],P.brown,{lw:2,h:[{a:0,g:2,w:.8,seed:83}]});
  c.fillStyle=P.must;[W(0,2),W(0,10)].forEach(q=>{c.beginPath();c.arc(q[0],q[1],2,0,2*PI);c.fill()});
  };
  // ---- robe (sheared)
  c.save();c.transform(1,0,sway/410,1,-sway*138/410,0);
  const keys=[[138,2],[150,24],[172,40],[205,52],[240,60],[262,90],[300,110],[360,122],[430,132],[500,142],[548,150]];
  const hw=y=>{for(let i=0;i<keys.length-1;i++)if(y<=keys[i+1][0]){const u=(y-keys[i][0])/(keys[i+1][0]-keys[i][0]);return lerp(keys[i][1],keys[i+1][1],u)}return 150};
  const r=rng(13),Ls=[],Rs=[];
  for(let y=138;y<=548;y+=9){const j=(r()-.5)*5+(r()>.8?6*r():0),k=(r()-.5)*5+(r()>.8?6*r():0);Ls.push([200-hw(y)-j,y]);Rs.push([200+hw(y)+k,y])}
  const hem=[];for(let x=200+150;x>=200-150;x-=11)hem.push([x,556+((Math.round(x/11)%2)?10:-4)+r()*6]);
  const robe=Ls.concat(hem.reverse()).concat(Rs.reverse());
  const rpath=()=>pl(c,robe);
  shape(c,robe,'#17120e',{lw:2.2});
  // fold strokes (engraved, light on black)
  drape(c,rpath,{x0:96,x1:304,y0:268,y1:560,n:130,spread:60,bend:14,col:'#9a917f',w:1.1,al:.8,seed:91,jy:40,sway:sway*.2});
  drape(c,rpath,{x0:100,x1:190,y0:285,y1:556,n:60,spread:34,bend:10,col:'#c4bba6',w:1,al:.75,seed:92,jy:50});
  drape(c,rpath,{x0:162,x1:238,y0:140,y1:268,n:34,spread:64,bend:8,col:'#8a8272',w:1.1,al:.85,seed:93,jy:16});
  // hood opening
  ell(c,200,205,32,40,'#0a0807',1.8);
  // frayed tatters (animated)
  c.strokeStyle='#17120e';c.lineWidth=2.2;c.lineCap='round';
  for(let i=0;i<26;i++){const rr=rng(200+i);const px=200-150+i*11.6,py=556+(i%2?9:-3),L=10+rr()*12,ph=Math.sin(t*2.4+i*.9)*4;
    c.beginPath();c.moveTo(px,py);c.quadraticCurveTo(px+ph*.6,py+L*.5,px+ph+(rr()-.5)*6,py+L);c.stroke();
    c.strokeStyle='#17120e';}
  c.restore();
  // skull + hood rim (follow slight sway)
  const hx=sway*.2;
  skull(c,200+hx,206,1.02);
  line(c,[[170+hx,172],[163+hx,215],[170+hx,248]],1.6,'#9a917f',true);line(c,[[230+hx,172],[238+hx,215],[230+hx,248]],1.6,'#9a917f',true);
  line(c,[[176+hx,160],[200+hx,148],[224+hx,160]],1.4,'#9a917f',true);
  // necklace chain + pendant
  line(c,[[176,262],[190,296],[210,296],[224,262]],1,'#c4bba6',true);
  // left arm (viewer) holding hourglass
  limb(c,[138,270],[106,336],17,14,'#1f1913',{lw:1.6,lc:'#9a917f',s:true});
  limb(c,[106,336],[100,368],14,10,'#1f1913',{lw:1.6,lc:'#9a917f',s:true});
  drape(c,()=>{c.beginPath();c.rect(84,296,60,76)},{x0:90,x1:130,y0:300,y1:370,n:14,spread:-10,col:'#9a917f',w:.9,al:.7,seed:95});
  const hgx=96,hgy=330;
  // hourglass
  shape(c,[[hgx-12,hgy-22],[hgx+12,hgy-22],[hgx+2,hgy],[hgx+12,hgy+22],[hgx-12,hgy+22],[hgx-2,hgy]],'#d7dcd8',{lw:1.6});
  const lvl=1-((t/5)%1)*.5;
  shape(c,[[hgx-9,hgy-20+(1-lvl)*16],[hgx+9,hgy-20+(1-lvl)*16],[hgx+1.5,hgy-2],[hgx-1.5,hgy-2]],P.must,{lw:0});
  shape(c,[[hgx-10,hgy+21],[hgx+10,hgy+21],[hgx+3,hgy+6+(lvl)*4],[hgx-3,hgy+6+lvl*4]],P.must,{lw:0});
  line(c,[[hgx,hgy-2],[hgx,hgy+8]],1,P.mustD);
  shape(c,[[hgx-15,hgy-27],[hgx+15,hgy-27],[hgx+15,hgy-22],[hgx-15,hgy-22]],P.brown,{lw:1.6});
  shape(c,[[hgx-15,hgy+22],[hgx+15,hgy+22],[hgx+15,hgy+27],[hgx-15,hgy+27]],P.brown,{lw:1.6});
  bonehand(c,98,374,-.06,true);
  // right arm to scythe
  limb(c,[262,270],[296,334],17,14,'#1f1913',{lw:1.6,lc:'#9a917f',s:true});
  limb(c,[296,334],[G[0]+2,G[1]+4],14,10,'#1f1913',{lw:1.6,lc:'#9a917f',s:true});
  drape(c,()=>{c.beginPath();c.rect(262,290,46,70)},{x0:268,x1:304,y0:296,y1:356,n:12,spread:8,col:'#9a917f',w:.9,al:.7,seed:96});
  drawScythe();
  // grip hand over pole
  ell(c,G[0],G[1]+3,10,8,P.cream,1.6);
  for(let i=0;i<4;i++){const yy=G[1]-5+i*5;limb(c,[G[0]-12,yy],[G[0]+13,yy+1],2.4,2.4,P.cream,{lw:1.3})}
  limb(c,[G[0]-6,G[1]+8],[G[0]-14,G[1]-6],2.4,2,P.cream,{lw:1.3});
  // front: lilies + roses
  grass(c,22,150,520,574,19,INK);
  [[48,540,-.35,1.15],[78,548,-.05,1.3],[112,544,.35,1.05]].forEach(([x,y,a,s],i)=>{line(c,[[x,574],[x+a*20,y+14],[x,y]],2,P.olive,true);lily(c,x+Math.sin(t*1.1+i)*1.2,y,a+Math.sin(t*1.1+i)*.03,s,t,i*30)});
  [[330,520],[356,486],[318,550]].forEach(([x,y],i)=>{line(c,[[x+(i-1)*10,574],[x+4,y+14],[x,y]],2.2,P.olive,true);
    shape(c,[[x+3,y+26],[x+20,y+20],[x+14,y+34]],P.olive,{lw:1.4,h:[{a:.5,g:2,w:.7,seed:i}]});rose(c,x,y,14-(i==2?3:0),t)});
  // petals falling
  for(let i=0;i<5;i++){const ph=(t*0.5+i*.21)%1,px=330+Math.sin(ph*6+i*2)*14-ph*10,py=500+ph*70;c.save();c.translate(px,py);c.rotate(ph*7+i);c.globalAlpha=1-Math.max(0,ph-.8)*5;ell(c,0,0,4.2,2.6,'#15110e',1.1);c.restore()}
  c.restore();
}
