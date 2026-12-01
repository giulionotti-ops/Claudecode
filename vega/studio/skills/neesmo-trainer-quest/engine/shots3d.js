// ---------------------------------------------------------------- shots (2.5D camera)
const ST=TM.starts, LN=TM.lines;
function capFor(i,t,a,b,split=.5,y=1520){const [s,e]=LN[i];if(t<s-.05)return '';const m=s+(e-s)*split;return t<m?caption(a,t-s+.05,y):caption(b,t-m,y);}
// cove backdrop: sky, sun, clouds, sea, headland at depth
function cove(t,dark,seaY,{head=[880,1300,1,4.5],sunx=760}={}){
 return layer(40,skyL(dark,t)+sunL(sunx,seaY-150,dark))
  +layer(16,cloudsFar(t,dark))
  +layer(9,cloudsNear(t,dark)+(dark<.5?birds(t,seaY-560):''))
  +layer(6,scen(()=>islands(seaY))+seaL(seaY,t,dark,sunx)+(dark<.5?scen(()=>boat(200,seaY+70,t)):''))
  +(head?layer(head[3],scen(()=>headland(head[0],head[1],head[2],t,dark))):'');
}
function frame(t){
 let shot=0;for(let i=0;i<ST.length;i++) if(t>=ST[i]) shot=i;
 const lt=t-ST[shot], dur=(ST[shot+1]||TM.end)-ST[shot], p=clamp(lt/dur);
 let world='',ui='',shake=0,flash=0;
 CAM={x:0,y:0,z:0,roll:0};
 if(shot===0){ // vote result over the cove — slow dolly in, roll settles
  CAM.z=.12*ease(p);CAM.roll=2*(1-ease(p));CAM.x=-30*p;
  world=cove(t,0,1250)+layer(2.2,scen(()=>hillsL(t)))+layer(1,scen(()=>groundL(t)))+layer(.55,scen(()=>fgL(t)));
  ui=`<rect width="${W}" height="${H}" fill="#120a18" opacity=".35"/>`+voteResult(lt)+capFor(0,t,'YOU *CHOSE*','THE *CLIFF PATH.*',.45);
 }
 if(shot===1){ // walk along the path — truck right with the heroes
  const wk=t*7, wx=lt*200;
  CAM.x=wx;CAM.z=.05*p;CAM.y=30;CAM.roll=-1+1*p;
  world=cove(t,.25+.1*p,1250)+layer(2.2,scen(()=>hillsL(t)))
   +layer(1,scen(()=>groundL(t))
    +fizz('front',650+wx,1470,.85,t,{hop:Math.abs(sn(wk*1.2))*22})
    +mira('front',430+wx,1450,1.05,{bob:Math.abs(sn(wk))*10,step:sn(wk),blink:lt>.9&&lt<1,worried:lt>.8}))
   +layer(.55,scen(()=>fgL(t)));
  const tm=lt<.5?'10 MIN':'9 MIN';
  ui=hud(64,'7:42 PM','LANTERN COVE',tm,0,lt>.5&&lt<.8?'#ff6a5a':'#fff')+capFor(1,t,'STORM HITS','IN *NINE* MINUTES.',.45);
 }
 if(shot===2){ // the sea stands up — shake, dolly out, crane up
  const r=ease(clamp((lt-.15)/.9));
  shake=lt<1.1?1-lt/1.1:0;
  CAM.z=-.25*ease(p);CAM.y=-150*ease(p);CAM.roll=4*shake*sn(t*31);
  world=cove(t,.4,900,{head:[1500,960,1,5]})
   +layer(2.4,wyrm(560,1500,1.1,t,r,{mouth:clamp((lt-.8)*3)*.6})+splash(560,1590,1.4,lt-.1))
   +layer(.9,scen(()=>ledge())+fizz('back',360,1820,.9,t,{})+mira('back',170,1900,1.1,{}));
  flash=lt<.08?1-lt/.08:0;
  ui=hud(64,'7:44 PM','LANTERN COVE','8 MIN')+capFor(2,t,'THEN THE SEA','*STANDS UP.*',.5);
 }
 if(shot===3){ // close on the serpent — dolly in, dutch roll
  CAM.z=.25*ease(p);CAM.roll=-5*ease(p);CAM.x=40*sn(t*.8);CAM.y=-60;
  world=cove(t,.45,1500,{head:null})
   +layer(1.6,wyrm(540,2150,1.3,t,1,{mouth:.5+.3*sn(lt*8),glow:lt>.6})+splash(540,2250,1.6,lt-1.5));
  ui=(lt>.15?badge('⚡ RARE',lt-.15,540,420):'')+capFor(3,t,'A WILD *TIDEWYRM.*','LEVEL *THIRTY.*',.55);
 }
 if(shot===4||shot===5){ // battle on the harbour
  const hit=shot===5, la=lt;
  let ehp=1,me=57,d='',da=0;
  if(!hit){ d=la<.9?'Wild TIDEWYRM appeared!':'FIZZ used EMBER!'; da=la<.9?la:la-.9; ehp=la<1.5?1:lerp(1,.93,clamp((la-1.5)/.3)); }
  else { d=la<.5?'TIDEWYRM used RIPTIDE!':'It\'s super effective!'; da=la<.5?la:la-.5; ehp=.93; me=la<.35?57:lerp(57,9,ease((la-.35)/.5)); }
  const g=(t-ST[4]); // continuous across both battle shots
  CAM.x=-60*g;CAM.z=.04+.02*sn(g*.9);CAM.roll=1.5*sn(g*.7);
  if(hit){shake=la>.4&&la<.9?1-(la-.4)*1.6:0;CAM.roll+=hit&&la>.4&&la<.7?-6*(1-(la-.4)/.3):0;flash=la>.42&&la<.5?.8:0;}
  const wz=2.3, fx=hit&&la>.35?470-30*clamp(1-(la-.35)*3):470;
  let fxs='';
  if(!hit&&la>.95&&la<1.55){const q=ease((la-.95)/.6);fxs+=fireball(lerp(470,760,q),lerp(1560,820,q),lerp(1,.6,q),t);}
  if(!hit&&la>1.5&&la<1.8) fxs+=`<circle cx="760" cy="820" r="${(la-1.5)*500}" fill="#ffd25a" opacity="${1-(la-1.5)/.3}"/>`;
  if(hit&&la>.15&&la<.55){const q=ease((la-.15)/.4);fxs+=`<path d="M760,840 L${lerp(760,470,q)},${lerp(840,1640,q)}" stroke="#bfefff" stroke-width="${60*(1-q*.3)}" stroke-linecap="round" opacity=".9"/><path d="M760,840 L${lerp(760,470,q)},${lerp(840,1640,q)}" stroke="#fff" stroke-width="22" stroke-linecap="round"/>`;}
  if(hit&&la>.5) fxs+=splash(470,1700,.9,la-.5);
  world=cove(t,.5,560,{head:[-200,600,.9,5]})
   +layer(wz,wyrm(780,1050,.62,t,1,{mouth:hit&&la<.6?.8:.3}))
   +layer(1,scen(()=>dock(t)))
   +layer(.95,mira('back',190,1900,1.25,{point:!hit&&la>.9})+fizz('back',fx,1820,1.15,t,{hop:!hit&&la>.9&&la<1.3?40*sn((la-.9)/.4*Math.PI):0}))
   +`<g>${fxs}</g>`;
  const thp=hit?lerp(64,22,ease(clamp((la-.35)/.5))):64;
  ui=battle(ehp,me,57,d,da)
   +`<g transform="translate(0,-60)" opacity=".95">${hud(thp,hit?'7:46 PM':'7:45 PM','LANTERN COVE','',hit&&la>.4&&(la*8|0)%2===0)}</g>`
   +(hit?capFor(5,t,'FIZZ IS ON','*NINE HP.*',.5,1650):capFor(4,t,'FIZZ USES *EMBER...*','*BARELY* TICKLES.',.45,1650));
 }
 if(shot===6){ // the choice — crane down + dolly out over the stormy cliff
  CAM.z=.15*(1-ease(p*1.4));CAM.y=80*(1-ease(p*1.4));CAM.roll=-1.5*(1-p);
  world=layer(40,skyL(.8,t))+layer(16,storm(t,.9)+cloudsFar(t,1))+layer(9,cloudsNear(t,1))
   +layer(6,scen(()=>islands(1150))+seaL(1150,t,.7,760)
    +`<g opacity=".9" transform="translate(-300,40)"><path d="M770,1160 Q780,1080 800,1060 Q830,1050 845,1075 Q850,1100 860,1160Z" fill="#141a38"/><circle cx="810" cy="1080" r="6" fill="#ffe25a"/><circle cx="832" cy="1080" r="6" fill="#ffe25a"/></g>`)
   +layer(4.5,scen(()=>headland(1250,1160,.8,t,1)))
   +layer(1,scen(()=>cliffTop(t)))
   +layer(1.1,mira('back',470,1620,.7,{})+fizz('back',600,1610,.55,t,{}))
   +rain(t,.5);
  ui=voteOptions(lt);
 }
 const sx=shake*sn(t*67)*12, sy=shake*sn(t*59+2)*12;
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${defs()}
  <g transform="translate(${sx},${sy})">${world}</g>
  <rect width="${W}" height="${H}" fill="url(#vig)"/>${ui}
  ${flash?`<rect width="${W}" height="${H}" fill="#fff" opacity="${flash}"/>`:''}</svg>`;
 S.innerHTML=svg;
}
window.frame=frame;
const q=new URLSearchParams(location.search);if(q.has('t'))frame(+q.get('t'));
