const W=1080,H=1920,OL='#2a1a18';const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));const lerp=(a,b,x)=>a+(b-a)*x;const sn=Math.sin,cs=Math.cos;const ST3D=' stroke="#2a1a18" ';
function defs(){return `<defs>
<linearGradient id="skyG" gradientUnits="userSpaceOnUse" x1="0" y1="-300" x2="0" y2="1350">
 <stop offset="0" stop-color="#2e2660"/><stop offset=".35" stop-color="#7c52a2"/>
 <stop offset=".62" stop-color="#e086a0"/><stop offset=".84" stop-color="#f6b384"/><stop offset="1" stop-color="#ffd89c"/></linearGradient>
<linearGradient id="skyD" gradientUnits="userSpaceOnUse" x1="0" y1="-300" x2="0" y2="1350">
 <stop offset="0" stop-color="#151230"/><stop offset=".45" stop-color="#40306a"/>
 <stop offset=".8" stop-color="#a6648a"/><stop offset="1" stop-color="#e0967e"/></linearGradient>
<linearGradient id="seaG" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#d494ae"/><stop offset=".08" stop-color="#8a7cbc"/><stop offset=".35" stop-color="#5162a8"/><stop offset="1" stop-color="#22306c"/></linearGradient>
<linearGradient id="seaD" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#8a5f8e"/><stop offset=".15" stop-color="#3f4a8a"/><stop offset="1" stop-color="#141c44"/></linearGradient>
<linearGradient id="rockG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9c7c96"/><stop offset="1" stop-color="#4a3658"/></linearGradient>
<linearGradient id="grassG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8cbc62"/><stop offset="1" stop-color="#4a7646"/></linearGradient>
<linearGradient id="dirtG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2bf92"/><stop offset="1" stop-color="#b48a6a"/></linearGradient>
<linearGradient id="stoneG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a88c88"/><stop offset="1" stop-color="#6a5260"/></linearGradient>
<linearGradient id="woodG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a87650"/><stop offset="1" stop-color="#6e4630"/></linearGradient>
<linearGradient id="hazeG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f0a8b0" stop-opacity="0"/><stop offset="1" stop-color="#f0a8b0" stop-opacity=".55"/></linearGradient>
<radialGradient id="sunG"><stop offset="0" stop-color="#fff6d6"/><stop offset=".4" stop-color="#ffe2a0" stop-opacity=".85"/><stop offset="1" stop-color="#ffb680" stop-opacity="0"/></radialGradient>
<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#160c20" stop-opacity=".55"/></radialGradient>
<radialGradient id="lampG"><stop offset="0" stop-color="#fff6c8"/><stop offset="1" stop-color="#ffd27a" stop-opacity="0"/></radialGradient>
<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff3c0" stop-opacity=".7"/><stop offset="1" stop-color="#fff3c0" stop-opacity="0"/></linearGradient>
<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a2238"/><stop offset="1" stop-color="#15111f"/></linearGradient>
<linearGradient id="wyrmG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#4a92e8"/><stop offset="1" stop-color="#2552a8"/></linearGradient>
<filter id="f3d" x="-15%" y="-15%" width="130%" height="130%" color-interpolation-filters="sRGB">
 <feGaussianBlur in="SourceAlpha" stdDeviation="10" result="b"/>
 <feDiffuseLighting in="b" surfaceScale="8" diffuseConstant="1" lighting-color="#fff" result="lt"><feDistantLight azimuth="315" elevation="46"/></feDiffuseLighting>
 <feComposite in="SourceGraphic" in2="lt" operator="arithmetic" k1="1.34" result="lit"/>
 <feSpecularLighting in="b" surfaceScale="8" specularConstant=".55" specularExponent="22" lighting-color="#fff0d0" result="sp"><feDistantLight azimuth="315" elevation="46"/></feSpecularLighting>
 <feComposite in="sp" in2="SourceAlpha" operator="in" result="spc"/>
 <feMerge><feMergeNode in="lit"/><feMergeNode in="spc"/></feMerge><feComposite in2="SourceAlpha" operator="in"/></filter>
<filter id="f3b" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB">
 <feGaussianBlur in="SourceAlpha" stdDeviation="16" result="b"/>
 <feDiffuseLighting in="b" surfaceScale="6" diffuseConstant="1" lighting-color="#fff" result="lt"><feDistantLight azimuth="315" elevation="50"/></feDiffuseLighting>
 <feComposite in="SourceGraphic" in2="lt" operator="arithmetic" k1="1.28" result="lit"/>
 <feSpecularLighting in="b" surfaceScale="6" specularConstant=".35" specularExponent="16" lighting-color="#ffe6c0" result="sp"><feDistantLight azimuth="315" elevation="50"/></feSpecularLighting>
 <feComposite in="sp" in2="SourceAlpha" operator="in" result="spc"/>
 <feMerge><feMergeNode in="lit"/><feMergeNode in="spc"/></feMerge><feComposite in2="SourceAlpha" operator="in"/></filter>
<filter id="f3c" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB">
 <feGaussianBlur in="SourceAlpha" stdDeviation="22" result="b"/>
 <feDiffuseLighting in="b" surfaceScale="5" diffuseConstant="1" lighting-color="#fff" result="lt"><feDistantLight azimuth="300" elevation="40"/></feDiffuseLighting>
 <feComposite in="SourceGraphic" in2="lt" operator="arithmetic" k1="1.45" result="lit"/>
 <feComposite in="lit" in2="SourceAlpha" operator="in"/></filter>
<filter id="drop" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur in="SourceAlpha" stdDeviation="12"/><feOffset dx="-16" dy="14" result="d"/>
 <feFlood flood-color="#160a26" flood-opacity=".45"/><feComposite in2="d" operator="in"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="dof" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="7"/></filter>
<filter id="dof2" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="2.5"/></filter>
</defs>`}
// apply lighting to every outlined, filled shape (character = f3d, scenery = f3b)
function lit(str,f='f3d'){return str.replace(/<(path|ellipse|circle|rect|polygon)([^>]*?)fill="(#[0-9a-f]{6}|url\(#\w+\))"([^>]*?)stroke="#2a1a18"/g,(m,tag,a,fl,b)=>`<${tag}${a}fill="${fl}"${b}filter="url(#${f})" stroke="#2a1a18"`)}
const P0=(d,fill,w=6,extra='')=>`<path d="${d}" fill="${fill}"${ST3D}stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round" ${extra}/>`;
const L0=(d,col=OL,w=4,op=1)=>`<path d="${d}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" opacity="${op}"/>`;

// scenery mode: rim-lit shapes (highlight top-left, shade bottom-right) + one very thin black outline
let SCEN=false, CID=0;
const MAT={'url(#grassG)':['#b4dc7a','#3f6a3c'],'url(#dirtG)':['#f6dcb0','#9a7254'],'url(#rockG)':['#c4a0bc','#3a2a48'],
 'url(#stoneG)':['#cdb4ae','#54404e'],'url(#woodG)':['#cc9a66','#54341f']};
function shade(h,f){const n=parseInt(h.slice(1),16);let r=n>>16,g=n>>8&255,b=n&255;
 const c=v=>Math.round(f>1?v+(255-v)*(f-1):v*f).toString(16).padStart(2,'0');return '#'+c(r)+c(g)+c(b)}
const THIN='stroke="#120a14" stroke-width="2.2" vector-effect="non-scaling-stroke"';
function PS(d,fill){const m=MAT[fill]||(fill[0]=='#'?[shade(fill,1.3),shade(fill,.66)]:null);
 if(!m) return `<path d="${d}" fill="${fill}" ${THIN}/>`;
 const id='c'+(CID++), a='translate(-8,-13)', b='translate(8,13)';
 return `<clipPath id="${id}"><path d="${d}"/></clipPath><clipPath id="${id}b"><path d="${d}" transform="${a}"/></clipPath>
 <g filter="url(#f3b)"><g clip-path="url(#${id})"><path d="${d}" fill="${m[1]}"/><path d="${d}" fill="${m[0]}" transform="${a}"/><g clip-path="url(#${id}b)"><path d="${d}" fill="${fill}" transform="${b}"/></g></g></g>
 <path d="${d}" fill="none" ${THIN} stroke-linejoin="round"/>`}
const P_=(d,fill,w=6,extra='')=>SCEN&&!extra?PS(d,fill):P0(d,fill,w,extra);
const L_=(d,col=OL,w=4,op=1)=>SCEN&&col===OL?L0(d,'#2a1630',Math.min(w,3),op*.4):L0(d,col,w,op);
function scen(fn){SCEN=true;const s=fn();SCEN=false;
 return s.replace(/stroke="#2a1a18"\s+stroke-width="[\d.]+"/g,THIN);}
// grass blade texture
function eye(x,y,blink,iris='#4a8a5a',r=1){return blink<.3?L_(`M${x-14*r},${y} Q${x},${y+6*r} ${x+14*r},${y}`,OL,5):`<g transform="translate(${x},${y}) scale(${r},${r*blink})">
 <ellipse cx="0" cy="0" rx="16" ry="21" fill="#fff" stroke="${OL}" stroke-width="3"/><ellipse cx="1" cy="3" rx="12" ry="16" fill="${iris}"/><ellipse cx="1" cy="5" rx="7" ry="10" fill="#1a1010"/>
 <circle cx="-4" cy="-4" r="5" fill="#fff"/><circle cx="6" cy="10" r="2.5" fill="#fff"/>
 <path d="M-19,-12 Q0,-30 19,-12 L21,-16 Q0,-38 -21,-16Z" fill="${OL}"/></g>`}
function mira(view,x,y,k,o={}){
 const bob=o.bob||0, step=o.step||0, bl=o.blink?0.1:1, worried=o.worried;
 const shoe=(sx,dy)=>P_(`M${sx-34},${dy} q0,-34 34,-34 q38,0 38,34z`,'#f4f1ea',5)+P_(`M${sx-36},${dy} L${sx+40},${dy} L${sx+40},${dy-9} L${sx-36},${dy-9}Z`,'#d84a3a',3)+L_(`M${sx-8},${dy-28} L${sx+10},${dy-26} M${sx-4},${dy-20} L${sx+14},${dy-18}`,OL,2.5);
 const legs=P_(`M-50,${-160-step*6} L-8,${-160-step*6} L-10,-30 L-50,-30Z`,'#34407a',5)+P_(`M8,${-160+step*6} L50,${-160+step*6} L50,-30 L10,-30Z`,'#34407a',5)
  +P_(`M-52,-48 L-8,-48 L-8,-28 L-52,-28Z M8,-48 L52,-48 L52,-28 L8,-28Z`,'#5a6aa8',3)+L_(`M-22,${-150} L-24,-50 M30,${-150} L30,-50`,'#5a6aa8',3)
  +shoe(-30,-4-step*10)+shoe(30,-4+step*10);
 const arm=(sx,sw)=>{const ex=sx*(96+sw),hx=sx*(90+sw);return `${L_(`M${sx*66},-292 Q${ex},-232 ${hx},-176`,OL,48)}${L_(`M${sx*66},-292 Q${ex},-232 ${hx},-176`,'#2fa89a',36)}
  ${L_(`M${sx*82},-236 q${sx*10},4 ${sx*14},-4`,'#1d6f66',3)}${P_(`M${hx-20},-190 L${hx+20},-190 L${hx+18},-168 L${hx-18},-168Z`,'#1d7f74',4)}
  ${P_(`M${hx-18},-166 Q${hx-22},-136 ${hx},-132 Q${hx+22},-136 ${hx+18},-166Z`,'#f6c9a8',4)}${L_(`M${hx+sx*14},-160 q${sx*8},6 ${sx*2},16`,OL,3)}`};
 const jacket=P_('M-84,-148 L-74,-304 Q0,-336 74,-304 L84,-148 Q0,-128 -84,-148Z','#2fa89a')
  +P_('M-86,-170 L86,-170 L86,-146 Q0,-126 -86,-146Z','#1f857a',4)
  +P_('M-70,-232 L-30,-232 L-30,-196 L-70,-196Z M30,-232 L70,-232 L70,-196 L30,-196Z','#2a9a8e',3)
  +L_('M-70,-222 L-30,-222 M30,-222 L70,-222','#1d6f66',3);
 let s=`<g transform="translate(${x},${y}) scale(${k})"><ellipse cx="0" cy="0" rx="95" ry="18" fill="#000" opacity=".25"/>${legs}<g transform="translate(0,${-bob})">`;
 if(view==='front'){
  s+=P_('M-96,-440 Q-140,-290 -100,-230 Q-66,-290 -80,-410Z M96,-440 Q140,-290 100,-230 Q66,-290 80,-410Z','#6b3b26')
   +L_('M-110,-380 Q-118,-320 -104,-262 M110,-380 Q118,-320 104,-262','#4a2618',3)
   +arm(-1,step*4)+arm(1,-step*4)+jacket
   +P_('M-46,-322 Q0,-300 46,-322 L60,-300 Q0,-276 -60,-300Z','#36b8aa',4)
   +P_('M-18,-318 L0,-290 L18,-318Z','#f2ead8',3)
   +L_('M0,-290 L0,-150','#1d6f66',5)+`<rect x="-6" y="-262" width="12" height="20" rx="3" fill="#d8d8d8" stroke="${OL}" stroke-width="2.5"/>`
   +L_('M-22,-306 L-26,-262 M22,-306 L26,-262','#f2ead8',3)+`<circle cx="-26" cy="-260" r="4" fill="#d8d8d8"/><circle cx="26" cy="-260" r="4" fill="#d8d8d8"/>`
   +`<rect x="-20" y="-350" width="40" height="34" fill="#e8b38f"/>`
   +P_('M-118,-430 q-22,0 -20,26 q2,24 22,22Z M118,-430 q22,0 20,26 q-2,24 -22,22Z','#f6c9a8',5)
   +P_('M0,-528 Q110,-528 110,-420 Q110,-330 0,-318 Q-110,-330 -110,-420 Q-110,-528 0,-528Z','#f6c9a8')
   +P_('M-112,-420 Q-114,-530 0,-534 Q114,-530 112,-420 Q96,-462 60,-476 Q50,-452 20,-446 Q26,-466 10,-480 Q-20,-452 -56,-458 Q-46,-472 -48,-482 Q-90,-462 -112,-420Z','#7a4430')
   +L_('M-80,-480 Q-60,-500 -30,-506 M30,-506 Q70,-500 92,-470','#a8664a',4,.8)
   +P_('M-116,-474 Q-104,-584 0,-588 Q104,-584 116,-474 Q0,-504 -116,-474Z','#f08a2e')
   +L_('M-80,-500 Q-74,-550 -60,-570 M-40,-498 Q-36,-560 -28,-582 M0,-500 L0,-586 M40,-498 Q36,-560 28,-582 M80,-500 Q74,-550 60,-570','#c9622a',3,.7)
   +P_('M-120,-474 Q0,-510 120,-474 L118,-446 Q0,-484 -118,-446Z','#d06a2c',5)
   +L_('M-100,-476 L-100,-452 M-70,-484 L-70,-460 M-40,-490 L-40,-466 M-10,-492 L-10,-468 M20,-492 L20,-468 M50,-488 L50,-464 M80,-482 L80,-458 M106,-474 L106,-452','#a84a1c',3,.8)
   +P_('M0,-620 m-26,0 a26,26 0 1,0 52,0 a26,26 0 1,0 -52,0','#ffd27a',5)+L_('M-14,-628 l8,8 M6,-634 l6,10 M-4,-608 l10,4','#c99a4a',3)
   +eye(-40,-408,bl,'#5a8a4a')+eye(40,-408,bl,'#5a8a4a')
   +(worried?L_('M-62,-446 Q-42,-450 -20,-438 M62,-446 Q42,-450 20,-438',OL,6):L_('M-62,-448 Q-42,-460 -20,-450 M62,-448 Q42,-460 20,-450',OL,6))
   +L_('M-4,-388 q6,8 0,12','#c88870',4)
   +`<ellipse cx="-70" cy="-374" rx="16" ry="10" fill="#f29a90" opacity=".75"/><ellipse cx="70" cy="-374" rx="16" ry="10" fill="#f29a90" opacity=".75"/>`
   +L_('M-76,-378 l6,-4 M-66,-376 l6,-4 M64,-378 l6,-4 M74,-376 l6,-4','#e06a60',2)
   +(worried?P_('M-16,-352 Q0,-366 16,-352 Q0,-346 -16,-352Z','#8a3a3a',4):P_('M-18,-360 Q0,-340 18,-360 Q0,-354 -18,-360Z','#8a3a3a',4));
 } else {
  s+=arm(-1,o.point?-30:0)+arm(1,0)+jacket
   +P_('M-70,-318 Q0,-350 70,-318 Q60,-272 0,-270 Q-60,-272 -70,-318Z','#2a9a8e',4)
   +L_('M-46,-306 L-56,-176 M46,-306 L56,-176','#5a3a24',12)
   +P_('M-60,-292 Q-60,-302 -48,-302 L48,-302 Q60,-302 60,-292 L64,-172 Q0,-160 -64,-172Z','#9a6a44')
   +P_('M-60,-262 Q0,-238 60,-262 L60,-284 Q60,-300 42,-300 L-42,-300 Q-60,-300 -60,-284Z','#7d5235',4)
   +P_('M-40,-230 L40,-230 L40,-186 L-40,-186Z','#8a5c3a',3)+L_('M-40,-210 L40,-210','#5a3a24',3)
   +`<circle cx="0" cy="-252" r="7" fill="#e8c060" stroke="${OL}" stroke-width="3"/>`+L_('M30,-186 l6,30',OL,2)+P_('M36,-156 l-10,10 l10,10 l10,-10z','#ff7a5a',2.5)
   +P_('M0,-528 Q114,-528 112,-420 Q110,-334 0,-326 Q-110,-334 -112,-420 Q-114,-528 0,-528Z','#7a4430')
   +L_('M-70,-480 Q-80,-420 -66,-350 M-30,-500 Q-36,-420 -28,-340 M30,-500 Q36,-420 28,-340 M70,-480 Q80,-420 66,-350','#5a2c1c',4,.7)
   +P_('M-24,-336 Q-46,-250 0,-196 Q46,-250 24,-336Z','#7a4430')+L_('M-8,-320 Q-16,-260 0,-212 M10,-320 Q14,-260 4,-214','#5a2c1c',3,.7)
   +P_('M-22,-342 L22,-342 L20,-322 L-20,-322Z','#e85a6a',3)
   +P_('M-116,-474 Q-104,-584 0,-588 Q104,-584 116,-474 Q0,-504 -116,-474Z','#f08a2e')
   +L_('M-80,-500 Q-74,-550 -60,-570 M-40,-498 Q-36,-560 -28,-582 M0,-500 L0,-586 M40,-498 Q36,-560 28,-582 M80,-500 Q74,-550 60,-570','#c9622a',3,.7)
   +P_('M-120,-474 Q0,-510 120,-474 L118,-446 Q0,-484 -118,-446Z','#d06a2c',5)
   +P_('M0,-620 m-26,0 a26,26 0 1,0 52,0 a26,26 0 1,0 -52,0','#ffd27a',5);
 }
 return `${lit(s+`</g></g>`)}`;
}
function flame(x,y,k,t){const f=1+.12*sn(t*23)+.08*sn(t*37);return `<g transform="translate(${x},${y}) scale(${k*f},${k/f})">
 <path d="M0,20 Q-34,0 -22,-36 Q-14,-20 -6,-28 Q-10,-60 10,-80 Q8,-50 26,-40 Q36,-10 0,20Z" fill="#ff5a2a" stroke="${OL}" stroke-width="5" stroke-linejoin="round"/>
 <path d="M0,12 Q-18,0 -10,-20 Q-2,-10 4,-30 Q20,-10 0,12Z" fill="#ffd25a"/><circle cx="-2" cy="2" r="5" fill="#fff6c0"/></g>`}
function fizz(view,x,y,k,t,o={}){
 const hop=o.hop||0, hurt=o.hurt, wag=6*sn(t*5);
 const tail=`<g transform="rotate(${wag} 30 -70)">${P_('M30,-50 Q170,-40 168,-178 Q166,-280 92,-300 Q132,-210 86,-152 Q58,-112 30,-92Z','#f08a2e')}
  ${P_('M168,-178 Q166,-280 92,-300 Q120,-250 112,-206 Q130,-214 140,-196 Q154,-204 168,-178Z','#fde6c4',4)}
  ${L_('M100,-90 Q130,-100 146,-80 M120,-140 Q150,-150 162,-130','#c9622a',5,.8)}</g>`;
 const ears=P_('M-62,-206 L-96,-326 L-16,-238Z M62,-206 L96,-326 L16,-238Z','#f08a2e')
  +P_(`M-58,-222 L-84,-296 L-32,-240Z M58,-222 L84,-296 L32,-240Z`,view==='front'?'#ffb3a0':'#d86d22',3)
  +P_('M-94,-322 L-84,-290 L-74,-306Z M94,-322 L84,-290 L74,-306Z','#5a3020',2.5)
  +(view==='front'?L_('M-56,-236 l-8,-20 M-48,-238 l-4,-24 M56,-236 l8,-20 M48,-238 l4,-24','#fde6c4',3):'');
 const feet=P_('M-62,-4 Q-60,-26 -34,-26 Q-8,-26 -8,-4Z M8,-4 Q8,-26 34,-26 Q60,-26 62,-4Z','#c9622a',5)+L_('M-44,-6 l0,-10 M-28,-6 l0,-10 M28,-6 l0,-10 M44,-6 l0,-10',OL,2.5);
 let s=`<g transform="translate(${x},${y}) scale(${k})"><ellipse cx="0" cy="0" rx="76" ry="15" fill="#000" opacity=".25"/><g transform="translate(0,${-hop})">`;
 if(view==='front'){
  s+=tail+P_('M-70,-70 Q-72,-132 0,-134 Q72,-132 70,-70 Q68,-12 0,-10 Q-68,-12 -70,-70Z','#f08a2e')
   +P_('M-38,-110 L-28,-96 L-18,-112 L-8,-96 L0,-114 L8,-96 L18,-112 L28,-96 L38,-110 Q46,-50 0,-30 Q-46,-50 -38,-110Z','#fde6c4',4)
   +L_('M-40,-50 q-10,10 -6,24 M40,-50 q10,10 6,24','#c9622a',3)+feet
   +P_('M-76,-118 Q-90,-80 -60,-62 Q-70,-90 -58,-110Z M76,-118 Q90,-80 60,-62 Q70,-90 58,-110Z','#e07a28',4)
   +ears+P_('M0,-246 Q78,-246 76,-172 Q74,-102 0,-100 Q-74,-102 -76,-172 Q-78,-246 0,-246Z','#f08a2e')
   +P_('M-80,-170 L-104,-160 L-82,-148 L-100,-136 L-70,-128 Q-60,-150 -70,-170Z M80,-170 L104,-160 L82,-148 L100,-136 L70,-128 Q60,-150 70,-170Z','#fde6c4',4)
   +P_('M-50,-142 Q0,-112 50,-142 Q46,-104 0,-102 Q-46,-104 -50,-142Z','#fde6c4',4)
   +L_('M-20,-232 l4,14 M0,-236 l0,16 M20,-232 l-4,14','#c9622a',4)
   +(hurt?L_('M-44,-184 l22,12 l-22,12 M44,-184 l-22,12 l22,12',OL,6):eye(-32,-176,o.blink?0.1:1,'#c87a1a',1.05)+eye(32,-176,o.blink?0.1:1,'#c87a1a',1.05))
   +P_('M-8,-148 Q0,-142 8,-148 Q0,-138 -8,-148Z',OL,4)+L_('M-14,-132 q7,9 14,0 q7,9 14,0',OL,4)+P_('M4,-129 l3,8 l3,-7z','#fff',2)
   +`<ellipse cx="-56" cy="-148" rx="11" ry="7" fill="#e8483a" opacity=".7"/><ellipse cx="56" cy="-148" rx="11" ry="7" fill="#e8483a" opacity=".7"/>`
   +flame(0,-244,1.05,t);
 } else {
  s+=`<g transform="scale(-1,1) translate(-10,0)">${tail}</g>`+P_('M-70,-70 Q-72,-132 0,-134 Q72,-132 70,-70 Q68,-12 0,-10 Q-68,-12 -70,-70Z','#f08a2e')+feet
   +L_('M-30,-110 Q0,-100 30,-110 M-36,-80 Q0,-70 36,-80','#c9622a',5,.7)
   +ears+P_('M0,-246 Q78,-246 76,-172 Q74,-102 0,-100 Q-74,-102 -76,-172 Q-78,-246 0,-246Z','#f08a2e')
   +P_('M-80,-170 L-104,-160 L-82,-148 L-100,-136 L-70,-128 Q-60,-150 -70,-170Z M80,-170 L104,-160 L82,-148 L100,-136 L70,-128 Q60,-150 70,-170Z','#e07a28',4)
   +L_('M-20,-220 Q0,-210 20,-220 M-24,-196 Q0,-186 24,-196','#c9622a',4,.7)+flame(0,-244,1.05,t);
 }
 return `${lit(s+`</g></g>`)}`;
}
