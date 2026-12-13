// ---------- XI JUSTICE
function curtainBG(c){
  // mustard arch sky
  c.fillStyle=P.must;c.fillRect(22,56,356,520);
  // red curtain
  const cur=[[60,56],[340,56],[340,300],[332,430],[332,500],[68,500],[68,430],[60,300]];
  shape(c,cur,P.red,{lw:2,h:[{a:1.55,g:3,w:.9,f0:.2,f1:1.1,seed:101,dash:14},{a:1.3,g:6,w:.9,f0:.8,f1:.4,seed:102,dash:20}]});
  // swag at top: mustard sky showing through curved top
  c.beginPath();c.moveTo(60,56);c.quadraticCurveTo(200,168,340,56);c.closePath();c.fillStyle=P.must;c.fill();
  c.strokeStyle=INK;c.lineWidth=2.2;c.beginPath();c.moveTo(60,56);c.quadraticCurveTo(200,168,340,56);c.stroke();
  const r=rng(5);for(let i=0;i<30;i++){const x=70+i*9,yb=56+Math.sin((x-60)/280*PI)*0+ (112*Math.sin((x-60)/280*PI)*0.5);}
  // swag fold ticks (drawn like ref: short ink ticks on red)
  c.strokeStyle=INK;c.lineWidth=1.1;for(let i=0;i<46;i++){const u=i/46,x=lerp(66,334,u),yb=56+112*2*u*(1-u)*1.0;c.beginPath();c.moveTo(x,yb+2);c.lineTo(x+(u-.5)*-10,yb+16+r()*24);c.stroke()}
  // floor + steps
  shape(c,[[22,498],[378,498],[378,530],[22,530]],P.greyL,{lw:1.8,h:[{a:0,g:3,w:.6,f0:.2,f1:.9,seed:110}],st:[80,1,INK,111]});
  shape(c,[[22,530],[378,530],[378,574],[22,574]],P.greyL,{lw:2,h:[{a:PI/2,g:3.2,w:1.2,f0:1,f1:1,seed:112}]});
  pillar(c,42,56,500,40,P.grey,120,false);pillar(c,358,56,500,40,P.grey,130,false);
  // yellow side bands
  shape(c,[[22,56],[26,56],[26,500],[22,500]],P.must,{lw:0});
}
function drawJustice(c,t){
  chrome(c,'XI','JUSTICE',{tls:6});
  c.save();windowClip(c);
  if(!c.__L)c.__L={};
  if(!c.__L.j){const[lc,lx]=mk(400*SC,628*SC);lx.scale(SC,SC);curtainBG(lx);c.__L.j=lc}
  c.save();c.setTransform(1,0,0,1,0,0);c.drawImage(c.__L.j,0,0);c.restore();
  // stars/dust in the mustard
  [[150,84,5],[250,80,5],[200,110,4]].forEach(([x,y,r],i)=>star4(c,x,y,r*(.7+.3*Math.sin(t*3+i*2)),INK));
  const sway=Math.sin(t*1.7)*3;
  // chair back + armrests
  shape(c,[[134,230],[266,230],[272,420],[128,420]],P.greyD,{lw:2,h:[{a:PI/2,g:3,w:.9,seed:140}]});
  // black cloak behind
  const cl=(sx)=>[[200+sx*52,248],[200+sx*92,296],[200+sx*104,420],[200+sx*118,520],[200+sx*60,526],[200+sx*58,420]];
  shape(c,cl(-1),'#25221f',{s:true,lw:2,lc:INK,h:[]});shape(c,cl(1),'#25221f',{s:true,lw:2});
  for(const sx of[-1,1])drape(c,()=>sp(c,cl(sx)),{x0:200+sx*60,x1:200+sx*112,y0:270,y1:524,n:34,spread:sx*10,col:'#a79f93',w:1,al:.7,seed:150+sx,jy:40});
  // gown
  const gown=[[176,238],[224,238],[250,250],[256,300],[246,345],[252,380],[274,432],[270,510],[264,534],[136,534],[130,510],[126,432],[148,380],[154,345],[144,300],[150,250]];
  const gp=()=>sp(c,gown);
  shape(c,gown,P.blue,{s:true,lw:2.2,h:[{a:1.45,g:2.8,w:.9,f0:0,f1:1.2,seed:160,dash:30}]});
  drape(c,gp,{x0:130,x1:272,y0:392,y1:534,n:70,spread:70,bend:12,w:1.1,seed:161,jy:20});
  drape(c,gp,{x0:150,x1:250,y0:300,y1:380,n:22,spread:-20,w:.8,al:.8,seed:162,jy:20});
  // knees
  c.strokeStyle=INK;c.lineWidth=1.8;[[160,408],[240,408]].forEach(([x,y])=>{c.beginPath();c.moveTo(x-26,y+6);c.quadraticCurveTo(x,y-14,x+26,y+6);c.stroke()});
  // boots
  [[168],[232]].forEach(([x])=>{shape(c,[[x-17,534],[x+17,534],[x+19,552],[x-19,552]],'#1d1a17',{s:true,lw:1.8,h:[{a:.3,g:2.2,w:.6,col:'#a79f93',seed:x}]})});
  // belt
  shape(c,[[148,332],[252,332],[250,346],[150,346]],P.must,{lw:1.8,h:[{a:PI/2,g:3,w:.7,seed:170}]});
  shape(c,[[192,330],[208,330],[208,348],[192,348]],P.must,{lw:1.8,h:[{a:.8,g:2,w:.6,seed:171}]});
  // neck + neckline
  shape(c,[[188,222],[212,222],[214,244],[186,244]],P.skin,{lw:1.5,h:[{a:1.4,g:2.4,w:.7,f0:1,f1:0,seed:172}]});
  line(c,[[182,240],[200,262],[218,240]],1.6);
  // hair behind face (long, sways)
  const hs=Math.sin(t*2)*3;
  const hair=[[200,160],[224,166],[238,190],[242,232],[250+hs,276],[236+hs,286],[226,246],[174,246],[164+hs*.6,286],[150+hs*.6,276],[158,232],[162,190],[176,166]];
  shape(c,hair,'#2d2018',{s:true,lw:2,h:[]});
  drape(c,()=>sp(c,hair),{x0:154,x1:246,y0:166,y1:286,n:46,spread:0,bend:6,col:'#9b8670',w:.9,al:.8,seed:180,jy:20});
  // face + crown
  face(c,200,198,{female:true,seed:3});
  // hair fringe over forehead
  shape(c,[[182,166],[218,166],[214,176],[200,172],[186,176]],'#2d2018',{s:true,lw:1.5});
  shape(c,[[178,170],[222,170],[224,152],[212,158],[206,142],[200,156],[194,142],[188,158],[176,152]],P.must,{lw:2,h:[{a:PI/2,g:2.4,w:.7,f0:1,f1:.2,seed:181}]});
  c.fillStyle=P.red;[[200,164],[184,166],[216,166]].forEach(q=>{c.beginPath();c.arc(q[0],q[1],2.2,0,2*PI);c.fill();c.strokeStyle=INK;c.lineWidth=.9;c.stroke()});
  // shoulder clasps
  circ(c,200,262,5,P.must,1.5);
  // --- left (viewer) arm: raised with sword
  const wob=Math.sin(t*1.9)*.03;
  limb(c,[152,262],[116,326],15,12,P.blue,{lw:2,h:[{a:.9,g:2.4,w:.8,f0:0,f1:1,seed:190}]});
  limb(c,[116,326],[110,268],12,9,P.blue,{lw:2,h:[{a:1.5,g:2.2,w:.7,f0:1,f1:0,seed:191}]});
  drape(c,()=>{c.beginPath();c.rect(96,262,34,70)},{x0:98,x1:128,y0:268,y1:328,n:10,spread:6,w:.8,seed:192});
  // sword (rotate about hand)
  c.save();c.translate(108,262);c.rotate(wob);c.translate(-108,-262);
  shape(c,[[104,60],[112,60],[114,250],[102,250]],'#b9c3c8',{lw:2,h:[{a:PI/2,g:2.4,w:.9,f0:.2,f1:1.2,seed:195,dash:40}]});
  shape(c,[[104,60],[108,46],[112,60]],'#b9c3c8',{lw:2});line(c,[[108,62],[108,248]],1,INK);
  shape(c,[[90,250],[126,250],[126,258],[90,258]],P.must,{lw:2});
  shape(c,[[104,258],[112,258],[112,290],[104,290]],P.red,{lw:1.8,h:[{a:.3,g:2,w:.7,seed:196}]});
  circ(c,108,296,5,P.must,1.8);
  c.restore();
  fist(c,108,270,wob,1.05,P.skin);
  // --- right (viewer) arm: scales
  limb(c,[248,262],[284,326],15,12,P.blue,{lw:2,h:[{a:2.2,g:2.4,w:.8,f0:0,f1:1,seed:200}]});
  limb(c,[284,326],[306,384],12,9,P.blue,{lw:2,h:[{a:1.1,g:2.2,w:.7,f0:1,f1:0,seed:201}]});
  fist(c,308,392,-.1,.95,P.skin);
  const tilt=.26*Math.sin(t*2.3)*(0.55+0.45*Math.cos(t*.9));
  const bx=308,by=432,L=40;
  line(c,[[308,400],[308,by-4]],1.6);
  c.save();c.translate(bx,by);c.rotate(tilt);
  line(c,[[-L,0],[L,0]],3,INK);circ(c,0,0,4,P.must,1.5);
  c.restore();
  for(const sx of[-1,1]){const ex=bx+sx*L*Math.cos(tilt),ey=by+sx*L*Math.sin(tilt);
    line(c,[[ex,ey],[ex-14,ey+44]],1.1);line(c,[[ex,ey],[ex+14,ey+44]],1.1);
    shape(c,[[ex-18,ey+44],[ex+18,ey+44],[ex+12,ey+54],[ex-12,ey+54]],P.must,{s:true,lw:1.8,h:[{a:.2,g:2,w:.7,f0:0,f1:1,seed:210}]});}
  c.restore();
}
