// ---------- IV THE EMPEROR
function emperorBG(c){
  // red mountains
  mountain(c,[[22,360],[56,300],[90,250],[118,310],[134,330],[134,470],[22,470]],'#b0432b',301);
  mountain(c,[[266,330],[286,310],[320,254],[352,300],[378,350],[378,470],[266,470]],'#b0432b',302);
  // castle walls and towers
  [[30,360,26,110],[340,376,30,100],[78,382,22,90],[300,386,22,90]].forEach(([x,y,w,h],i)=>{
    shape(c,[[x,y],[x+w,y],[x+w,y+h],[x,y+h]],P.greyL,{lw:1.8,h:[{a:PI/2,g:3,w:.8,f0:0,f1:1,seed:310+i}]});
    for(let k=0;k<4;k++)shape(c,[[x+k*w/4,y-7],[x+k*w/4+w/6,y-7],[x+k*w/4+w/6,y],[x+k*w/4,y]],P.greyL,{lw:1.4});
    shape(c,[[x+w*.4,y+18],[x+w*.6,y+18],[x+w*.6,y+32],[x+w*.4,y+32]],'#2a231d',{lw:1})});
  // ground
  shape(c,[[22,470],[378,470],[378,574],[22,574]],P.sage,{lw:2,h:[{a:.05,g:3.4,w:.8,f0:.3,f1:1,seed:320,dash:16}],st:[200,1.2,INK,321]});
  grass(c,22,378,470,574,12,INK);
  // laurel sprigs left+right
  for(const sx of[0,1]){const x0=sx?352:48;for(let k=0;k<7;k++){const y=490-k*20;for(const d of[-1,1])shape(c,[[x0,y],[x0+d*9,y-8],[x0+d*15,y-19],[x0+d*4,y-8]],P.olive,{s:true,lw:1.4,h:[{a:.8,g:2,w:.6,seed:330+k}]})}line(c,[[x0,540],[x0,360]],1.6,INK)}
  // steps
  shape(c,[[22,534],[378,534],[378,574],[22,574]],P.greyL,{lw:2,h:[{a:PI/2,g:3.4,w:1.1,seed:340}]});
  shape(c,[[22,520],[378,520],[378,534],[22,534]],P.grey,{lw:1.8,h:[{a:0,g:2.6,w:.7,seed:341}]});
}
function drawEmperor(c,t){
  chrome(c,'IV','THE EMPEROR',{tls:2.5,tsize:29,corners:c=>{c.save();c.translate(40,36);c.rotate(0);sunRays(c,0,0,7,performance?0:0,12,INK,6);circ(c,0,0,5.5,P.must,1.4);c.restore();c.save();c.translate(360,36);for(let i=0;i<3;i++)shape(c,[[-9+i*6,6],[-6+i*6,-6],[-3+i*6,6]],P.must,{lw:1.2});c.restore()}});
  c.save();windowClip(c);
  if(!c.__L)c.__L={};
  if(!c.__L.e){const[lc,lx]=mk(400*SC,628*SC);lx.scale(SC,SC);emperorBG(lx);c.__L.e=lc}
  // sun arch + rotating rays
  c.fillStyle=P.must;c.fillRect(22,56,356,520);
  hatchP(c,()=>{c.beginPath();c.rect(22,56,356,150)},[22,56,378,206],{a:0,g:3.4,w:.7,f0:1,f1:0,al:.45,seed:77});
  sunRays(c,200,210,86,t*.6,36,INK,26);
  c.save();c.setTransform(1,0,0,1,0,0);c.drawImage(c.__L.e,0,0);c.restore();
  circ(c,200,210,86,P.cream,2.4,{h:[{a:.7,g:4,w:.7,f0:0,f1:.8,seed:350}]});
  c.fillStyle=P.must;c.beginPath();c.arc(200,210,80,PI,2*PI);c.lineTo(280,210);c.fill();
  // throne back
  shape(c,[[118,420],[118,150],[132,128],[200,112],[268,128],[282,150],[282,420]],P.greyL,{s:false,lw:2.4,h:[{a:PI/2,g:3.4,w:1,f0:0,f1:1.2,seed:360},{a:2.2,g:7,w:.6,al:.5,seed:361}],st:[90,1.1,INK,362]});
  shape(c,[[130,160],[270,160],[270,420],[130,420]],P.grey,{lw:1.6,h:[{a:PI/2,g:3,w:.8,f0:1,f1:0,seed:363}]});
  [[150,150],[250,150]].forEach(([x,y],i)=>star4(c,x,y,5*(.7+.3*Math.sin(t*3+i)),INK));
  const sway=Math.sin(t*1.4)*2.5;
  // cloak (ochre) behind
  const cl=(sx)=>[[200+sx*50,248],[200+sx*92,290],[200+sx*104,420],[200+sx*114,516],[200+sx*60,526],[200+sx*58,420]];
  [-1,1].forEach(sx=>{shape(c,cl(sx),P.must,{s:true,lw:2});drape(c,()=>sp(c,cl(sx)),{x0:200+sx*60,x1:200+sx*112,y0:270,y1:524,n:30,spread:sx*10,w:1.1,al:.9,seed:380+sx,jy:40})});
  // armrests with ram heads
  [-1,1].forEach(sx=>{const x=200+sx*100;shape(c,[[x-22,370],[x+22,370],[x+24,500],[x-24,500]],P.greyL,{lw:2.2,h:[{a:PI/2,g:3,w:.9,f0:0,f1:1.1,seed:390+sx}]});
    // ram head
    c.save();c.translate(x,392);
    for(const d of[-1,1]){c.beginPath();c.strokeStyle=INK;c.lineWidth=4;for(let a=0;a<4.6;a+=.2){const rr=11-a*1.5;c.lineTo(d*(10+Math.cos(a+PI*.9)*rr+rr*.2),4+Math.sin(a+PI*.9)*rr*.95)}c.stroke();c.strokeStyle=P.cream;c.lineWidth=1.6;c.stroke()}
    ell(c,0,4,10,13,P.greyL,1.8,{h:[{a:1.3,g:2.2,w:.7,f0:1,f1:0,seed:395}]});line(c,[[0,-6],[0,10]],1);ell(c,-4,0,1.8,1.2,INK,0);ell(c,4,0,1.8,1.2,INK,0);ell(c,0,12,4.5,3.5,P.grey,1.3);
    c.restore()});
  // robe (red), legs
  const gown=[[170,238],[230,238],[256,250],[264,300],[256,345],[262,380],[286,432],[278,512],[270,534],[130,534],[122,512],[114,432],[138,380],[144,345],[136,300],[144,250]];
  const gp=()=>sp(c,gown);
  shape(c,gown,P.red,{s:true,lw:2.4,h:[{a:1.45,g:2.8,w:.9,f0:0,f1:1.2,seed:400,dash:30}]});
  drape(c,gp,{x0:118,x1:282,y0:392,y1:534,n:76,spread:70,bend:12,w:1.1,seed:401,jy:20});
  drape(c,gp,{x0:140,x1:260,y0:290,y1:380,n:26,spread:-20,w:.8,al:.8,seed:402,jy:20});
  // armour breastplate band (mustard trim)
  shape(c,[[148,262],[252,262],[246,276],[154,276]],P.must,{lw:1.8,h:[{a:PI/2,g:3,w:.7,seed:403}]});
  shape(c,[[144,332],[256,332],[258,346],[142,346]],P.must,{lw:1.8,h:[{a:PI/2,g:3,w:.7,seed:404}]});
  shape(c,[[192,330],[208,330],[208,348],[192,348]],P.cream,{lw:1.8});
  c.strokeStyle=INK;c.lineWidth=1.8;[[158,410],[242,410]].forEach(([x,y])=>{c.beginPath();c.moveTo(x-28,y+6);c.quadraticCurveTo(x,y-16,x+28,y+6);c.stroke()});
  // boots
  [[160],[240]].forEach(([x])=>shape(c,[[x-18,534],[x+18,534],[x+20,554],[x-20,554]],P.greyD,{s:true,lw:1.8,h:[{a:.3,g:2.2,w:.6,seed:x}]}));
  // neck
  shape(c,[[186,220],[214,220],[218,244],[182,244]],P.skin,{lw:1.5,h:[{a:1.4,g:2.4,w:.7,f0:1,f1:0,seed:410}]});
  // hair, face, beard, crown
  const bs=Math.sin(t*2.1)*1.6;
  shape(c,[[176,172],[224,172],[232,196],[236,238],[228,262],[216,230],[184,230],[172,262],[164,238],[168,196]],'#d8d2c2',{s:true,lw:1.8,h:[{a:1.5,g:2.6,w:.7,seed:420}]});
  face(c,200,198,{seed:4});
  // beard
  const beard=[[181,208],[191,224],[209,224],[219,208],[226,236],[220+bs,278],[206+bs,296],[200+bs*1.4,304],[194+bs,296],[180+bs,278],[174,236]];
  shape(c,beard,'#ece6d4',{s:true,lw:1.9,h:[{a:1.5,g:2.4,w:.9,f0:1,f1:.4,seed:421}]});
  drape(c,()=>sp(c,beard),{x0:176,x1:224,y0:220,y1:302,n:30,spread:0,bend:5,w:.9,seed:422,jy:30,sway:bs});
  shape(c,[[184,216],[200,213],[216,216],[210,224],[200,221],[190,224]],'#ece6d4',{s:true,lw:1.4}); // moustache
  // crown
  shape(c,[[176,166],[224,166],[226,150],[214,158],[208,140],[200,156],[192,140],[186,158],[174,150]],P.must,{lw:2,h:[{a:PI/2,g:2.4,w:.7,f0:1,f1:.2,seed:430}]});
  c.fillStyle=P.red;[[200,160],[184,162],[216,162]].forEach(q=>{c.beginPath();c.arc(q[0],q[1],2.2,0,2*PI);c.fill();c.strokeStyle=INK;c.lineWidth=.9;c.stroke()});
  // viewer-left arm: orb on hand
  limb(c,[148,262],[110,328],17,13,P.red,{lw:2,h:[{a:.9,g:2.4,w:.8,f0:0,f1:1,seed:440}]});
  limb(c,[110,328],[116,386],13,10,P.red,{lw:2,h:[{a:1.5,g:2.2,w:.7,f0:1,f1:0,seed:441}]});
  shape(c,[[96,376],[128,376],[130,384],[94,384]],P.must,{lw:1.4});
  fist(c,118,392,.2,1,P.skin);
  circ(c,118,360,13,P.must,2,{h:[{a:.8,g:2.4,w:.7,f0:0,f1:1.1,seed:442}]});line(c,[[105,360],[131,360]],1.2);line(c,[[118,347],[118,373]],1.2);
  // viewer-right arm raising sceptre
  const lift=.5+.5*Math.sin(t*1.7-.5);
  const E=[292,322],aa=-1.9+lift*.55,Wr=[E[0]+62*Math.cos(aa)*-1*-1,E[1]+62*Math.sin(aa)];
  const Wp=[E[0]+Math.cos(aa)*62,E[1]+Math.sin(aa)*62];
  limb(c,[252,262],E,17,13,P.red,{lw:2,h:[{a:2.2,g:2.4,w:.8,f0:0,f1:1,seed:450}]});
  limb(c,E,Wp,13,10,P.red,{lw:2,h:[{a:aa,g:2.2,w:.7,f0:1,f1:0,seed:451}]});
  // sceptre pole through hand
  const sa=(aa+1.57)*-.35,su=[Math.sin(sa),-Math.cos(sa)];
  const sb=[Wp[0]-su[0]*80,Wp[1]-su[1]*80],st=[Wp[0]+su[0]*116,Wp[1]+su[1]*116];
  limb(c,sb,st,3.6,3.2,P.must,{lw:1.8,h:[{a:Math.atan2(su[1],su[0]),g:2.2,w:.7,seed:455}]});
  circ(c,st[0],st[1],9,P.must,2,{h:[{a:.7,g:2.2,w:.7,f0:0,f1:1.1,seed:456}]});line(c,[[st[0]-9,st[1]],[st[0]+9,st[1]]],1);
  for(const d of[-1,0,1])shape(c,[[st[0]+d*5-3,st[1]-8],[st[0]+d*5,st[1]-22+Math.abs(d)*6],[st[0]+d*5+3,st[1]-8]],P.must,{s:true,lw:1.5});
  fist(c,Wp[0],Wp[1]+2,aa+1.57,1,P.skin);
  c.restore();
}
