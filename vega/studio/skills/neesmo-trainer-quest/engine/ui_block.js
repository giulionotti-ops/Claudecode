// ---------------------------------------------------------------- UI
const T=(x,y,txt,sz,fill='#fff',anchor='start',font='Barlow',extra='')=>`<text x="${x}" y="${y}" font-family="${font}" font-size="${sz}" fill="${fill}" text-anchor="${anchor}" ${extra}>${txt}</text>`;
function hud(hp,time,place,timer,flash=0,timerCol='#fff'){
 const col=hp>50?'#4fe07a':'#ff4a4a';
 let caps='';for(let i=0;i<6;i++){caps+=`<g transform="translate(${84+i*30},152)"><circle r="10" fill="#fff" stroke="#111" stroke-width="2"/><path d="M-10,0 A10,10 0 0,1 10,0Z" fill="${i<2?'#e8483a':'#8a8a9a'}"/></g>`;}
 let s=`<g opacity=".96"><rect x="60" y="90" width="420" height="120" rx="16" fill="url(#panel)" stroke="${flash?'#ff4a4a':'#6a3a4a'}" stroke-width="${flash?6:3}"/>
 ${T(84,128,'TEAM HP',28,'#fff')}${caps}
 ${T(460,172,Math.round(hp)+'<tspan font-size="40">%</tspan>',78,col,'end','Anton')}
 <rect x="84" y="182" width="376" height="12" rx="6" fill="#3a3348"/><rect x="84" y="182" width="${376*hp/100}" height="12" rx="6" fill="${col}"/>
 <rect x="500" y="90" width="320" height="120" rx="16" fill="url(#panel)" stroke="#6a5a3a" stroke-width="3"/>
 <rect x="520" y="110" width="110" height="34" rx="8" fill="#f2b33a"/>${T(575,137,'DAY 3',28,'#1a1424','middle')}
 ${T(800,150,time,58,'#fff','end','Anton')}${T(524,190,'📍 '+place,26,'#ffd98a')}</g>`;
 if(timer) s+=`<g><rect x="250" y="232" width="580" height="74" rx="14" fill="url(#panel)" stroke="#5a5a7a" stroke-width="3"/>
  ${T(280,282,'⛈ STORM HITS IN',36,'#fff')}${T(800,288,timer,54,timerCol,'end','Anton')}</g>`;
 return s;
}
function voteResult(age){const p=Math.round(71*ease(age/.7)), sc=outBack(age/.3);
 return `<g transform="translate(540,760) scale(${sc}) translate(-540,-760)">
 <rect x="170" y="560" width="740" height="420" rx="26" fill="#14111c" opacity=".93" stroke="#3a3550" stroke-width="4"/>
 <rect x="390" y="590" width="300" height="50" rx="10" fill="#2a2638"/>${T(540,626,'PART 1 · YOUR VOTE',32,'#ffd36a','middle')}
 <circle cx="290" cy="760" r="62" fill="#2fcf6a"/><path d="M258,762 l22,24 l44,-50" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>
 ${T(380,800,p+'%',150,'#3ff07e','start','Anton')}
 ${T(540,890,'TAKE THE CLIFF PATH',60,'#fff','middle','Anton')}
 <rect x="230" y="920" width="620" height="16" rx="8" fill="#2c2a3a"/><rect x="230" y="920" width="${620*p/100}" height="16" rx="8" fill="#3ff07e"/></g>`;}
function voteOptions(age){
 const opts=[['1','FIGHT ON','#2fbf5a','#fff'],['2','RUN FOR THE LIGHTHOUSE','#f2c53a','#2a1a10'],['3','THROW YOUR LAST CAPSULE','#e8443a','#fff']];
 let s=`<g opacity="${clamp(age*5)}">${T(540,560,'DAY 3',110,'#fff','middle','Anton','stroke="#1a1020" stroke-width="10" paint-order="stroke"')}</g>`;
 opts.forEach((o,i)=>{const a=age-.35-i*.55; if(a<0) return; const sc=outBack(a/.25), y=630+i*130;
  s+=`<g transform="translate(540,${y+50}) scale(${sc}) translate(-540,${-y-50})">
   <rect x="140" y="${y}" width="800" height="104" rx="22" fill="#1a1020" opacity=".5" transform="translate(0,8)"/>
   <rect x="140" y="${y}" width="800" height="104" rx="22" fill="${o[2]}" stroke="#fff" stroke-width="5"/>
   <circle cx="210" cy="${y+52}" r="38" fill="#fff"/>${T(210,y+72,o[0],56,o[2]==='#f2c53a'?'#b08000':o[2],'middle','Anton')}
   ${T(270,y+74,o[1],60,o[3],'start','Anton')}</g>`;});
 const a=age-2.2; if(a>0) s+=`<g opacity="${clamp(a*4)}" transform="translate(540,1080) scale(${outBack(a/.25)}) translate(-540,-1080)">${T(540,1100,'COMMENT <tspan fill="#3ff07e">1</tspan> · <tspan fill="#ffd23a">2</tspan> · <tspan fill="#ff5a4a">3</tspan>',72,'#fff','middle','Anton','stroke="#1a1020" stroke-width="10" paint-order="stroke"')}</g>`;
 return s;}
function battle(enemyHp,me,meMax,dialog,dAge,menu){
 const ecol=enemyHp>.5?'#4fe07a':enemyHp>.2?'#f2c53a':'#ff4a4a', mf=me/meMax, mcol=mf>.5?'#4fe07a':mf>.2?'#f2c53a':'#ff4a4a';
 let s=`<g><rect x="50" y="250" width="520" height="160" rx="18" fill="#f4f1ea" stroke="#2a2a3a" stroke-width="6"/>
 ${T(80,312,'TIDEWYRM <tspan fill="#3a7ae0">♂</tspan>',50,'#1a1a2a','start','Anton')}${T(540,312,'Lv30',40,'#1a1a2a','end','Anton')}
 <rect x="80" y="330" width="80" height="22" rx="6" fill="#2a2a3a"/>${T(120,348,'HP',20,'#ffd23a','middle')}
 <rect x="160" y="330" width="380" height="22" rx="6" fill="#55505a"/><rect x="164" y="334" width="${372*enemyHp}" height="14" rx="5" fill="${ecol}"/>
 <rect x="80" y="364" width="96" height="30" rx="8" fill="#3a8ae8"/>${T(128,387,'WATER',22,'#fff','middle')}<rect x="186" y="364" width="110" height="30" rx="8" fill="#7a5ae0"/>${T(241,387,'DRAGON',22,'#fff','middle')}
 <rect x="560" y="1130" width="470" height="170" rx="18" fill="#f4f1ea" stroke="#2a2a3a" stroke-width="6"/>
 ${T(590,1190,'FIZZ',50,'#1a1a2a','start','Anton')}${T(1000,1190,'Lv14',40,'#1a1a2a','end','Anton')}
 <rect x="590" y="1210" width="80" height="22" rx="6" fill="#2a2a3a"/>${T(630,1228,'HP',20,'#ffd23a','middle')}
 <rect x="670" y="1210" width="330" height="22" rx="6" fill="#55505a"/><rect x="674" y="1214" width="${322*mf}" height="14" rx="5" fill="${mcol}"/>
 ${T(1000,1282,Math.round(me)+'/ '+meMax,44,mf<.2?'#d8302a':'#1a1a2a','end','Anton')}</g>`;
 if(dialog){const n=Math.floor(clamp(dAge/.45)*dialog.length);
  s+=`<rect x="60" y="1330" width="960" height="170" rx="18" fill="#1d2a44" stroke="#e8eef8" stroke-width="7"/><rect x="72" y="1342" width="936" height="146" rx="12" fill="none" stroke="#3a5080" stroke-width="3"/>
  ${T(100,1435,dialog.slice(0,n),58,'#fff','start','Barlow','font-weight="700"')}`;}
 return s;}
function caption(text,age,ypos=1520){ // text with *yellow* words
 const lines=text.split('|'), sc=age<.12?lerp(1.25,1,ease(age/.12)):1;
 let s=`<g transform="translate(540,${ypos}) scale(${sc}) translate(-540,${-ypos})" font-family="Anton" font-size="96" text-anchor="middle" stroke="#120a10" stroke-width="16" paint-order="stroke" stroke-linejoin="round">`;
 lines.forEach((l,i)=>{const y=ypos+i*108-(lines.length-1)*54;
  const parts=l.split('*').map((p,j)=>`<tspan fill="${j%2?'#ffd83a':'#fff'}">${p}</tspan>`).join('');
  s+=`<text x="540" y="${y}" filter="url(#none)">${parts}</text>`;});
 return s+`</g>`;}
function badge(txt,age,x,y,col='#c8202a'){const sc=outBack(age/.25);return `<g transform="translate(${x},${y}) scale(${sc}) rotate(-4)">
 <rect x="-190" y="-50" width="380" height="100" rx="14" fill="${col}" stroke="#ffd36a" stroke-width="6"/>${T(0,24,txt,66,'#ffd36a','middle','Anton')}</g>`}
function fireball(x,y,k,t){return `<g transform="translate(${x},${y}) scale(${k})"><circle r="70" fill="#ff7a2a" opacity=".5"/>${flame(0,30,2.2,t)}</g>`}
function rain(t,o){let s=`<g opacity="${o}" stroke="#d8dcff" stroke-width="4" stroke-linecap="round">`;for(let i=0;i<70;i++){const x=(i*157+t*300)%1200-60,y=(i*389+t*1900)%2000-60;s+=`<line x1="${x}" y1="${y}" x2="${x-18}" y2="${y+60}"/>`;}return s+'</g>'}

