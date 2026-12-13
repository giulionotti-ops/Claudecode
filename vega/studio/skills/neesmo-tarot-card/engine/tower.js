// ---------- XVI THE TOWER
function towerBG(c){
  c.fillStyle=P.slate;c.fillRect(22,56,356,520);
  hatchP(c,()=>{c.beginPath();c.rect(22,56,356,420)},[22,56,378,476],{a:2.0,g:3.6,w:.8,col:'#1b242f',f0:1.1,f1:.2,seed:500,al:.8});
  hatchP(c,()=>{c.beginPath();c.rect(22,56,356,420)},[22,56,378,476],{a:2.2,g:7,w:.7,col:'#7f93a6',f0:.3,f1:.8,seed:501,al:.35});
  // rock mountain
  shape(c,[[22,574],[22,462],[70,430],[110,452],[150,466],[250,466],[300,440],[340,424],[378,452],[378,574]],P.greyD,{lw:2.4,h:[{a:2.3,g:3,w:1,f0:.3,f1:1.2,seed:510},{a:.6,g:4.5,w:.8,f0:1.1,f1:.2,seed:511}],st:[150,1.3,INK,512]});
  // tower body
  const body=[[152,470],[160,232],[240,232],[248,470]];
  shape(c,body,'#b8afa0',{lw:2.6,h:[{a:PI/2,g:3,w:1,f0:0,f1:1.2,seed:520},{a:.1,g:6,w:.6,al:.5,seed:521}],st:[60,1,INK,522]});
  // brick courses
  c.strokeStyle=INK;c.lineWidth=1.1;for(let y=244;y<470;y+=13){const xl=lerp(160,152,(y-232)/238),xr=lerp(240,248,(y-232)/238);c.beginPath();c.moveTo(xl,y);c.lineTo(xr,y);c.stroke();for(let x=xl+((y/13|0)%2?10:0);x<xr;x+=20){c.beginPath();c.moveTo(x,y);c.lineTo(x,y+13);c.stroke()}}
  shape(c,[[160,232],[240,232],[246,244],[154,244]],P.greyL,{lw:2});
  // grass at base
  grass(c,22,378,520,574,22,INK);
}
function tfig(c,x,y,rot,col,seed){c.save();c.translate(x,y);c.rotate(rot);
  // height 48: head r5.2 (1/7)
  const sk='#d8b08a';
  limb(c,[-2,9],[-9,26],3,2.4,'#2a2622',{lw:1.4});limb(c,[2,9],[9,26],3,2.4,'#2a2622',{lw:1.4}); // legs
  limb(c,[0,-8],[0,10],5,4.6,col,{lw:1.6,h:[{a:1.2,g:2,w:.6,seed:seed}]});
  limb(c,[-4,-6],[-13,-18+Math.sin(seed)*3],2.3,2,col,{lw:1.3});limb(c,[4,-6],[13,-16],2.3,2,col,{lw:1.3});
  circ(c,0,-16,5.2,sk,1.5);c.fillStyle=INK;c.beginPath();c.arc(0,-18,5.4,PI,2*PI);c.fill();c.restore()}
function drawTower(c,t){
  const fl=Math.pow(Math.max(0,Math.sin(t*3.1+.4)),14);
  chrome(c,'XVI','THE TOWER',{tls:4,corners:c=>{c.save();c.translate(40,36);for(let i=0;i<3;i++)flame(c,-8+i*8,8,.3,t,i+3);c.restore();c.save();c.translate(360,36);for(let i=0;i<3;i++)flame(c,-8+i*8,8,.3,t,i+8);c.restore()}});
  c.save();windowClip(c);
  if(!c.__L)c.__L={};
  if(!c.__L.t){const[lc,lx]=mk(400*SC,628*SC);lx.scale(SC,SC);towerBG(lx);c.__L.t=lc}
  c.save();c.setTransform(1,0,0,1,0,0);c.drawImage(c.__L.t,0,0);c.restore();
  // stars
  const r=rng(77);for(let i=0;i<14;i++){const x=30+r()*340,y=64+r()*150;star4(c,x,y,3+r()*3.5*(.6+.4*Math.sin(t*3+i)),P.cream)}
  // storm cloud
  c.save();c.translate(300,86);cloudP(c,-20,0,1.4,P.blueD,t);cloudP(c,((t*4)%200)-100+40,30,1,P.blue,t);c.restore();
  // windows with flames
  [[200,290],[200,350],[200,410]].forEach(([x,y],i)=>{shape(c,[[x-9,y+14],[x-9,y-4],[x,y-14],[x+9,y-4],[x+9,y+14]],'#1a1410',{s:false,lw:2});flame(c,x,y+14,.7,t,i+1)});
  // tower crown (blown off)
  c.save();const lift=6+6*Math.sin(t*4.2);c.translate(200+Math.sin(t*2.3)*4,225-lift-14);c.rotate(Math.sin(t*3)*.1);c.translate(-200,-225);
  shape(c,[[158,236],[242,236],[246,214],[232,214],[232,200],[218,200],[218,214],[182,214],[182,200],[168,200],[168,214],[154,214]],P.must,{lw:2.4,h:[{a:PI/2,g:2.6,w:.8,f0:0,f1:1.1,seed:530}]});
  c.restore();
  // lightning
  const bolt=[[318,118],[290,160],[302,162],[262,214],[276,216],[226,262],[238,262],[204,236]];
  c.save();c.globalAlpha=.35+.65*fl;c.strokeStyle=INK;c.lineWidth=7;c.lineJoin='miter';c.beginPath();bolt.forEach((q,i)=>i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]));c.stroke();c.strokeStyle=P.must;c.lineWidth=4.2;c.stroke();c.strokeStyle='#fff6d8';c.lineWidth=1.6;c.stroke();c.restore();
  if(fl>.2){c.fillStyle=`rgba(255,240,200,${fl*.28})`;c.fillRect(22,56,356,520)}
  // flames at tower top and base
  [[176,232,1.2],[200,232,1.5],[224,232,1.2]].forEach(([x,y,s],i)=>flame(c,x,y,s,t,i+11));
  [[120,468,1],[160,474,1.3],[240,474,1.3],[282,468,1],[200,478,.9]].forEach(([x,y,s],i)=>flame(c,x,y,s,t,i+21));
  // falling figures
  [[0,92,P.red],[1,308,P.blueD]].forEach(([i,x0,col])=>{const ph=(t*.32+i*.5)%1,y=70+ph*470,x=x0+Math.sin(t*1.6+i*3)*12+(i?20:-20)*ph;c.save();c.globalAlpha=Math.min(1,ph*8,(1-ph)*8);tfig(c,x,y,(i?1:-1)*(.5+ph*5.5)*.6+PI*(i?.9:-.9)*.2,col,i+2);c.restore()});
  // sparks falling
  c.fillStyle=P.must;for(let i=0;i<18;i++){const rr=rng(900+i),ph=(t*(.2+rr()*.2)+rr())%1;c.save();c.translate(40+rr()*320+Math.sin(t*2+i)*6,70+ph*500);c.rotate(PI/4);c.fillRect(-2,-2,4,4);c.strokeStyle=INK;c.lineWidth=.8;c.strokeRect(-2,-2,4,4);c.restore()}
  c.restore();
}
