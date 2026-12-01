// Harbour dock scene (original ship "S.S. LUMEN"), reel-style: soft shading, thin outlines, perspective deck
const VP=[1500,960];
function plankDeck(){
 let s=P_('M-120,960 L1300,960 L1300,2100 L-120,2100Z','#85634e');const x0=-120,x1=1200;
 const yAt=(yk,x)=>VP[1]+(yk-VP[1])*(VP[0]-x)/(VP[0]-x0);
 const cols=['#8a6650','#7f5e4a','#92705a','#85634e','#8d6a54','#7a5a48'];
 for(let k=0;k<9;k++){const ya=VP[1]+k*86+k*k*7, yb=VP[1]+(k+1)*86+(k+1)*(k+1)*7;
  const c=cols[(k*7)%cols.length];
  s+=P_(`M${x0},${ya} L${x1},${yAt(ya,x1)} L${x1},${yAt(yb,x1)} L${x0},${yb}Z`,c);
  // butt joints
  let jx=(k*173)%260-100;while(jx<x1){const f=(VP[0]-jx)/(VP[0]-x0);const ja=yAt(ya,jx),jb=yAt(yb,jx);
   s+=L_(`M${jx},${ja} L${jx},${jb}`,'#3a2418',2.4,.35);jx+=330+((k*91+jx)%140);}
  s+=L_(`M${x0},${ya+4} L${x1},${yAt(ya,x1)+2}`,'#b89478',2.5,.22);
  // wood grain
  s+=L_(`M${x0+40},${ya+(yb-ya)*.5} L${x1-40},${yAt(ya,x1-40)+(yAt(yb,x1-40)-yAt(ya,x1-40))*.45}`,'#4a3024',1.6,.12);
 }
 return s;}
function deckLight(){return `<rect x="-120" y="960" width="1400" height="1150" fill="url(#deckGl)"/>`
 +`<ellipse cx="560" cy="1190" rx="330" ry="46" fill="#2a1630" opacity=".28"/><ellipse cx="190" cy="1610" rx="170" ry="28" fill="#2a1630" opacity=".3"/><ellipse cx="810" cy="1705" rx="190" ry="30" fill="#2a1630" opacity=".3"/>`;}
function box(x,y,w,h,d,c,top,side){ // front face at (x,y)-(x+w,y+h), depth d toward VP-ish (up-right)
 const dx=d*.7, dy=-d*.45;
 return P_(`M${x},${y} L${x+w},${y} L${x+w},${y+h} L${x},${y+h}Z`,c)
  +P_(`M${x},${y} L${x+dx},${y+dy} L${x+w+dx},${y+dy} L${x+w},${y}Z`,top)
  +P_(`M${x+w},${y} L${x+w+dx},${y+dy} L${x+w+dx},${y+h+dy} L${x+w},${y+h}Z`,side)
  +L_(`M${x+8},${y+h*.5} L${x+w-8},${y+h*.5}`,'#00000033',3,.5);}
function bldgs(){let s='';const items=[[420,60,120,300],[540,40,100,360],[640,70,160,280],[800,50,110,330],[920,40,200,380],[210,80,140,260],[330,70,100,300]];
 for(const [x,y,w,h] of items){s+=P_(`M${x},${940-h} L${x+w},${940-h} L${x+w},940 L${x},940Z`,'#8a6fa8');
  for(let r=0;r<Math.floor(h/46);r++)for(let c=0;c<Math.floor(w/34);c++){const lit_=((r*7+c*13+x)%5)<2;
   s+=`<rect x="${x+10+c*34}" y="${940-h+16+r*46}" width="20" height="26" fill="${lit_?'#ffd89a':'#6a5590'}"/>`;}}
 return s;}
function hull(){return P_('M-60,-60 L760,-60 L600,900 L-60,1000Z','#6d6fb4')
 +P_('M-60,-60 L330,-60 L230,930 L-60,990Z','#8486cc')
 +P_('M-60,860 L598,820 L590,930 L-60,1000Z','#c8342e')+L_('M-60,850 L598,810','#f4e9e0',9)
 +P_('M-60,-60 L760,-60 L740,40 L-60,60Z','#efeaf6')
 +[0,1,2].map(i=>P_(`M-60,${60+i*70} L${740-i*14},${40+i*66} L${738-i*14},${96+i*66} L-60,${118+i*70}Z`,i%2?'#d9d3ec':'#f4f0fa')+[...Array(22)].map((_,c)=>`<rect x="${-30+c*34}" y="${78+i*70-c*1.2}" width="14" height="10" rx="2" fill="#5a5694" opacity=".8"/>`).join('')).join('')
 +[0,1,2].map(i=>`<g transform="translate(${330+i*150},${250-i*22})"><path d="M0,0 Q60,-34 130,-4 L124,22 Q60,34 4,22Z" fill="#e8483a" stroke="#120a14" stroke-width="2.2" vector-effect="non-scaling-stroke"/><path d="M6,6 Q60,-12 124,6" fill="none" stroke="#fff" stroke-width="5" opacity=".8"/></g>`).join('')
 +L_('M-60,420 L690,300','#3a3466',12)+L_('M-60,432 L690,312','#b8b4e0',3,.7)
 +[0,1,2,3,4,5,6].map(i=>`<circle cx="${40+i*88}" cy="${620-i*15}" r="21" fill="#2a2240" stroke="#f0e6d8" stroke-width="6"/><circle cx="${40+i*88}" cy="${620-i*15}" r="13" fill="${i%3==0?'#ffd89a':'#3d3a78'}"/>`).join('')
 +`<text x="-10" y="372" font-family="Anton" font-size="104" fill="#f4e9e0" transform="rotate(-9 -10 372)" opacity=".9">S.S. LUMEN</text>`
 +[...Array(15)].map((_,i)=>L_(`M${-40+i*52},${420-i*8} L${-40+i*52},${380-i*8}`,'#b8b4e0',4,.8)).join('')
 
+`<path d="M-60,60 L760,40 L600,900 L-60,1000Z" fill="url(#hullSh)"/>`
 +`<path d="M470,-60 Q480,160 530,330" fill="none" stroke="#2a2a30" stroke-width="16"/><ellipse cx="520" cy="-30" rx="90" ry="40" fill="#e6dff0" opacity=".5"/>`;}
function kitBoy(x,y,k){ // simple original boy: hoodie
 const s=`<g transform="translate(${x},${y}) scale(${k})"><ellipse cx="0" cy="0" rx="90" ry="16" fill="#000" opacity=".25"/>
 ${P_('M-50,-170 L-8,-170 L-10,-34 L-50,-34Z M8,-170 L50,-170 L50,-34 L10,-34Z','#2e3768')}
 ${P_('M-62,-34 q0,-30 34,-30 q36,0 36,30z M28,-34 q0,-30 34,-30 q36,0 36,30z','#f1efe8',4)}
 ${P_('M-92,-330 Q-100,-170 -82,-150 L82,-150 Q100,-170 92,-330 Q0,-362 -92,-330Z','#35407a')}
 ${P_('M-40,-338 Q0,-300 40,-338 L50,-310 Q0,-270 -50,-310Z','#2a3366',4)}
 ${P_('M-96,-312 Q-130,-230 -104,-170 L-70,-176 Q-84,-236 -64,-300Z M96,-312 Q130,-230 104,-170 L70,-176 Q84,-236 64,-300Z','#35407a')}
 ${P_('M-112,-176 q-4,26 22,26 q22,0 20,-26Z M112,-176 q4,26 -22,26 q-22,0 -20,-26Z','#f6c9a8',4)}
 ${P_('M-18,-360 L18,-360 L16,-326 L-16,-326Z','#e8b38f',3)}
 ${P_('M0,-540 Q104,-540 104,-440 Q104,-352 0,-340 Q-104,-352 -104,-440 Q-104,-540 0,-540Z','#f6c9a8')}
 ${P_('M-110,-440 Q-120,-560 0,-566 Q120,-560 110,-440 Q96,-490 60,-500 Q30,-470 -10,-496 Q-70,-486 -110,-440Z','#3a2a22')}
 ${`<path d="M30,-340 Q100,-352 104,-440 Q104,-520 40,-536 Q92,-470 60,-380Z" fill="#c9906e" opacity=".45"/><path d="M40,-330 Q100,-170 82,-150 L50,-150 Q70,-230 52,-330Z" fill="#1a2050" opacity=".4"/><ellipse cx="-50" cy="-520" rx="34" ry="10" fill="#fff" opacity=".22" transform="rotate(-20 -50 -520)"/><ellipse cx="-60" cy="-396" rx="16" ry="9" fill="#ff8a80" opacity=".35"/><ellipse cx="60" cy="-396" rx="16" ry="9" fill="#ff8a80" opacity=".35"/>`}${eye(-38,-430,1,'#4a6a9a',.95)}${eye(38,-430,1,'#4a6a9a',.95)}
 ${L_('M-60,-462 Q-40,-474 -20,-466 M60,-462 Q40,-474 20,-466',OL,6)}
 ${P_('M-14,-376 Q0,-358 14,-376 Q0,-368 -14,-376Z','#8a3a3a',4)}</g>`;
 return s;}
function hudR(hp,day,time,place){
 const T_=(x,y,t,sz,c,a='start',f='Anton')=>`<text x="${x}" y="${y}" font-family="${f}" font-size="${sz}" fill="${c}" text-anchor="${a}">${t}</text>`;
 let dots='';for(let i=0;i<6;i++)dots+=`<circle cx="${96+i*26}" cy="146" r="8" fill="${i<2?'#e8483a':'#c9c4d8'}" stroke="#15111f" stroke-width="2"/>`;
 return `<g>
 <rect x="62" y="90" width="446" height="118" rx="20" fill="#15111fdd" stroke="#ffffff22" stroke-width="2"/>
 ${T_(84,122,'TEAM HP',24,'#fff','start','Barlow')}${dots}
 ${T_(486,164,Math.round(hp)+'<tspan font-size="36">%</tspan>',84,'#ff5a4a','end')}
 <rect x="84" y="170" width="402" height="14" rx="7" fill="#ffffff1c"/><rect x="84" y="170" width="${402*hp/100}" height="14" rx="7" fill="#ff5a4a"/>
 <rect x="530" y="90" width="330" height="118" rx="20" fill="#15111fdd" stroke="#ffffff22" stroke-width="2"/>
 <circle cx="566" cy="122" r="12" fill="#ffc44a"/><path d="M550,134 h32" stroke="#ffc44a" stroke-width="5"/>
 ${T_(590,130,'DAY '+day,26,'#ffd98a','start','Barlow')}${T_(836,150,time,58,'#fff','end')}
 <path d="M556,176 q-8,-14 0,-22 q8,8 0,22z" fill="#ffc44a"/>${T_(574,190,place,22,'#fff','start','Barlow')}</g>`;}
function dialogR(txt){return `<g><rect x="70" y="1700" width="940" height="150" rx="22" fill="#143a46" stroke="#fff" stroke-width="7"/>
 <rect x="82" y="1712" width="916" height="126" rx="14" fill="none" stroke="#2c6a7a" stroke-width="3"/>
 <text x="118" y="1790" font-family="Anton" font-size="60" fill="#fff" letter-spacing="1">${txt}</text></g>`;}
function smoke(cx,cy,sc,t){let s='';const pts=[[-190,10,110],[-90,-80,140],[40,-120,150],[170,-60,130],[230,50,110],[110,90,140],[-30,60,150],[-150,100,100],[0,-10,130]];
 pts.forEach(([x,y,r],i)=>{const p=1+.04*sn(t*2+i);s+=`<circle cx="${cx+x*sc}" cy="${cy+y*sc}" r="${r*sc*p}" fill="url(#smokeG)"/>`;});return `<g filter="url(#dof2)">${s}</g>`;}
function dockStill(t,mode){
 mode=mode||new URLSearchParams(location.search).get('mode')||'a';
 CAM={x:0,y:0,z:0,roll:0};
 const world=layer(40,skyL(.3,t))+layer(16,cloudsFar(t,.3))
  +layer(6,scen(()=>bldgs()+`<rect x="0" y="930" width="1200" height="40" fill="#6a5590"/>`))
  +layer(3,scen(()=>hull()))
  +layer(1,scen(()=>plankDeck()+deckLight()
    +box(430,1010,170,150,100,'#4a62c8','#6f86e6','#34469a')+box(590,1000,190,170,110,'#c8342e','#e8584a','#9a2420')
    +box(520,1150,130,110,80,'#e0a43a','#f4c864','#b27c22')))
  +`<rect width="${W}" height="${H}" fill="url(#glowG)" opacity=".5"/>`+layer(1,scen(()=>kitBoy(190,1600,1.25)+mira('front',810,1700,1.35,{})));
 const extra=defs().replace('</defs>',`<linearGradient id="deckGl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb890" stop-opacity=".28"/><stop offset=".35" stop-color="#ff9a80" stop-opacity=".12"/><stop offset="1" stop-color="#1a0c28" stop-opacity=".55"/></linearGradient>
 <linearGradient id="hullSh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".18"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#1a1040" stop-opacity=".35"/></linearGradient><radialGradient id="smokeG" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#fff"/><stop offset=".7" stop-color="#e9e4f2"/><stop offset="1" stop-color="#b9b2cf"/></radialGradient>
 <radialGradient id="glowG" cx=".72" cy=".46" r=".6"><stop offset="0" stop-color="#ffd8a0" stop-opacity=".55"/><stop offset="1" stop-color="#ffd8a0" stop-opacity="0"/></radialGradient>
 <linearGradient id="grade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5a3a9a" stop-opacity=".22"/><stop offset=".6" stop-color="#ff9a70" stop-opacity=".08"/><stop offset="1" stop-color="#3a1a50" stop-opacity=".25"/></linearGradient></defs>`);
 const lightUp=`<rect width="${W}" height="${H}" fill="url(#grade)" opacity=".6"/>`;
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${extra}${world}${mode==='b'?smoke(560,1150,.65,t):''}${lightUp}<rect width="${W}" height="${H}" fill="url(#vig)"/>${hudR(17,8,'6:31 AM','LUMEN HARBOUR')}${mode==='b'?dialogR('NOVA used DISABLE!')+caption('DISABLE *WON\'T* LAST.',1,1590):caption('I\'VE NEVER|SEEN *ONE.*',1,1560)}</svg>`;
 S.innerHTML=svg;}
window.frame=dockStill;
