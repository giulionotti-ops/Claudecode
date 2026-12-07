// 2.5D world: every layer has a depth z; the camera trucks (x), cranes (y), dollies (z) and rolls.
// Characters are flat billboards that always face the camera.
const W=1080,H=1920,OL='#2a1a18';
const S=document.getElementById('stage');
function fit(){S.style.transform=`scale(${innerWidth/W})`}
fit();
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const ease=x=>{x=clamp(x);return x<.5?2*x*x:1-Math.pow(-2*x+2,2)/2};
const outBack=x=>{x=clamp(x);const c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const lerp=(a,b,x)=>a+(b-a)*x;
const sn=Math.sin, cs=Math.cos;
const ST3D=' stroke="#2a1a18" ';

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
function blades(x0,x1,y0,y1,n,col,seed=1){let s='';for(let i=0;i<n;i++){const u=((i*97+seed*31)%n)/n,x=lerp(x0,x1,(i+.5)/n)+((i*53)%23)-11,y=lerp(y0,y1,u),h=10+(i*7)%14,l=(i%3)-1;
 s+=L0(`M${x},${y} q${l*3},${-h/2} ${l*6+2},${-h}`,col,3,.55);}return s}

// ---------------------------------------------------------------- camera / layers
let CAM={x:0,y:0,z:0,roll:0};
function layer(z,content,extra=''){const k=1.07/(1-CAM.z/z);
 return `<g transform="translate(540,960) rotate(${CAM.roll}) scale(${k}) translate(${-540-CAM.x/z},${-960-CAM.y/z})" ${extra}>${content}</g>`}

// ---------------------------------------------------------------- scenery
function skyL(dark,t){
 let s=`<rect x="-900" y="-900" width="2880" height="3800" fill="url(#skyG)"/>`;
 if(dark>0) s+=`<rect x="-900" y="-900" width="2880" height="3800" fill="url(#skyD)" opacity="${dark}"/>`;
 return s;}
function sunL(x,y,dark){return `<g opacity="${1-dark*.55}"><circle cx="${x}" cy="${y}" r="340" fill="url(#sunG)"/>
 <circle cx="${x}" cy="${y}" r="120" fill="#ffe9b0" opacity=".5"/><circle cx="${x}" cy="${y}" r="80" fill="#fff6dc"/></g>`}
function cloud(x,y,k,o,dark=0){const base=dark>.5?'#5a4478':'#c493c0', top=dark>.5?'#8a6a98':'#f6c8cc', und=dark>.5?'#3a2a58':'#9a6aa6';
 return `<g transform="translate(${x},${y}) scale(${k})" opacity="${o}">
 <path d="M-230,50 Q-250,-10 -170,-25 Q-170,-100 -80,-95 Q-50,-170 40,-140 Q90,-190 160,-130 Q240,-140 240,-50 Q300,-30 280,50 Z" fill="${base}" filter="url(#f3c)" ${THIN}/>
 <path d="M-210,30 Q-215,-5 -160,-15 Q-150,-80 -80,-78 Q-45,-145 40,-118 Q90,-160 150,-108 Q215,-112 220,-40 Q190,-60 120,-40 Q40,-90 -40,-40 Q-120,-60 -210,30Z" fill="${top}" opacity=".9"/>
 <path d="M-230,50 Q0,10 280,50 Q200,72 0,70 Q-160,72 -230,50Z" fill="${und}" opacity=".8"/></g>`}
function cloudsFar(t,dark){return cloud(80+t*6,380,1.4,.95,dark)+cloud(900-t*5,240,1.1,.9,dark)+cloud(1500,520,1.2,.8,dark)+cloud(-480,560,1.1,.8,dark)}
function cloudsNear(t,dark){return cloud(300+t*9,760,1.0,.85,dark)+cloud(820-t*7,880,.8,.75,dark)+cloud(-200+t*8,980,.7,.6,dark)+cloud(1300,700,.9,.7,dark)}
function storm(t,o){return `<g opacity="${o}">
 <path d="M-700,140 Q-400,0 -150,110 Q60,-30 300,90 Q460,20 600,140 Q700,300 420,330 Q100,400 -300,360 Q-760,330 -700,140Z" fill="#2b2246" transform="translate(${t*14},0)" filter="url(#f3c)"/>
 <path d="M-700,300 Q-300,220 0,300 Q260,240 500,320 Q380,430 60,440 Q-400,450 -700,300Z" fill="#3a2d58" transform="translate(${t*20},0)" filter="url(#f3c)"/></g>`}
function birds(t,y=640){let s='';for(let i=0;i<5;i++){const x=(200+i*90+t*70)%1600-200, yy=y+((i*37)%60)+8*sn(t*3+i), f=10*sn(t*12+i);
 s+=L_(`M${x-20},${yy-f} Q${x-10},${yy-6} ${x},${yy} Q${x+10},${yy-6} ${x+20},${yy-f}`,'#3a2848',4,.8);}return s}
function islands(y){return `<path d="M-900,${y} Q-700,${y-90} -520,${y-60} Q-420,${y-120} -300,${y-40} L-200,${y}Z M380,${y} Q470,${y-70} 560,${y-30} Q620,${y-80} 700,${y-20} L760,${y}Z M1250,${y} Q1400,${y-110} 1560,${y-50} L1700,${y}Z" fill="#a46a9a" opacity=".75"/>
 <rect x="-900" y="${y-140}" width="2880" height="140" fill="url(#hazeG)"/>`}
function seaL(y,t,dark=0,sunx=760){
 let s=`<rect x="-900" y="${y}" width="2880" height="2200" fill="url(#seaG)"/>`;
 if(dark) s+=`<rect x="-900" y="${y}" width="2880" height="2200" fill="url(#seaD)" opacity="${dark}"/>`;
 // sun glitter column
 for(let i=0;i<16;i++){const yy=y+8+i*i*4.2, w=(40+i*12)*(1+.3*sn(t*4+i)); s+=`<rect x="${sunx-w/2+10*sn(t*2+i*1.7)}" y="${yy}" width="${w}" height="${3+i*.6}" rx="3" fill="#ffe8c0" opacity="${(.85-i*.04)*(1-dark*.6)}"/>`;}
 for(let i=0;i<22;i++){const yy=y+24+i*i*3.6, w=50+i*16, x=((i*263+t*(16+i*3))%(2600))-900;
  s+=`<path d="M${x},${yy} q${w/4},-${3+i*.4} ${w/2},0 t${w/2},0" fill="none" stroke="#ffd2c8" stroke-width="${2+i*.25}" opacity="${.55-i*.018}" stroke-linecap="round"/>`;
  s+=`<path d="M${x+640},${yy+12} q${w/5},${3+i*.3} ${w/2.5},0" fill="none" stroke="#2a2a6a" stroke-width="${2+i*.3}" opacity=".35" stroke-linecap="round"/>`;}
 return s;}
function boat(x,y,t){const b=4*sn(t*2);return `<g transform="translate(${x},${y+b}) rotate(${2*sn(t*1.6)})">
 ${P_('M-60,0 L60,0 L44,22 L-44,22Z','#6a3a3a',4)}${P_('M0,0 L0,-110 L52,-12Z','#f2e6da',4)}${P_('M-6,-4 L-6,-90 L-50,-10Z','#e8c6b0',4)}</g>`}
function lighthouseL(x,y,k,t,dark=0){const bo=.3+.25*sn(t*3);return `<g transform="translate(${x},${y}) scale(${k})">
 <path d="M0,-560 L-1100,-760 L-1100,-380 Z" fill="url(#beam)" opacity="${bo*(.6+dark)}" transform="scale(-1,1)"/>
 <path d="M0,-560 L-900,-680 L-900,-450 Z" fill="url(#beam)" opacity="${bo*.6*(.6+dark)}"/>
 ${lit(P_('M-64,0 L-42,-460 L42,-460 L64,0Z','#f4ecea')+P_('M-58,-110 L-53,-200 L53,-200 L58,-110Z','#d6463e',4)+P_('M-48,-300 L-45,-380 L45,-380 L48,-300Z','#d6463e',4),'f3b')}
 ${L_('M-30,-250 L-30,-230 M20,-330 L20,-310',OL,6)}
 <rect x="-14" y="-262" width="18" height="30" rx="4" fill="#ffd98a" stroke="${OL}" stroke-width="3"/>
 ${lit(P_('M-78,-470 L78,-470 L70,-452 L-70,-452Z','#3b2c3c',5)+P_('M-40,-560 L40,-560 L40,-470 L-40,-470Z','#ffe7a0',5)+P_('M-56,-560 L0,-616 L56,-560Z','#d6463e',5),'f3b')}
 ${L_('M-74,-490 L74,-490 M-60,-490 L-60,-470 M-30,-490 L-30,-470 M0,-490 L0,-470 M30,-490 L30,-470 M60,-490 L60,-470',OL,3)}
 ${L_('M-14,-560 L-14,-470 M14,-560 L14,-470',OL,3,.6)}
 <circle cx="0" cy="-516" r="${60+8*sn(t*6)}" fill="url(#lampG)" opacity=".9"/><circle cx="0" cy="-616" r="7" fill="${OL}"/>
 ${P_('M-16,-2 L-16,-60 Q0,-76 16,-60 L16,-2Z','#5a3a3a',4)}</g>`}
function cottage(x,y,k){return `<g transform="translate(${x},${y}) scale(${k})">${lit(P_('M-90,0 L-90,-110 L90,-110 L90,0Z','#efe0cc')+P_('M-110,-100 L0,-190 L110,-100Z','#4a6aa8')+P_('M40,-150 L40,-200 L66,-200 L66,-128Z','#8a5a4a',4),'f3b')}
 <rect x="-60" y="-80" width="36" height="36" fill="#ffd98a" stroke="${OL}" stroke-width="4"/><rect x="20" y="-80" width="36" height="36" fill="#ffd98a" stroke="${OL}" stroke-width="4"/>
 ${L_('M-42,-80 L-42,-44 M-60,-62 L-24,-62 M38,-80 L38,-44 M20,-62 L56,-62',OL,3)}</g>`}
function headland(x,y,k,t,dark=0){ // rocky point with lighthouse + cottage
 return `<g transform="translate(${x},${y}) scale(${k})">
 ${lit(P_('M-420,40 Q-380,-60 -280,-90 Q-200,-160 -60,-150 Q60,-190 180,-140 Q300,-120 380,-40 L460,40Z','url(#rockG)')
  +P_('M-330,-80 Q-200,-170 -60,-158 Q60,-200 190,-148 Q260,-130 300,-100 Q160,-120 40,-110 Q-120,-130 -330,-80Z','url(#grassG)',5),'f3b')}
 ${L_('M-250,-40 L-200,10 M-100,-60 L-60,0 M120,-70 L160,-10 M260,-50 L300,20',OL,3,.5)}
 ${cottage(-170,-120,.6)}${lighthouseL(80,-150,.62,t,dark)}
 <ellipse cx="0" cy="44" rx="470" ry="16" fill="#ffd8c8" opacity=".5"/></g>`}
function tuft(x,y,k,t,col='#5f9150',i=0){const w=3*sn(t*2+i);return `<g transform="translate(${x},${y}) scale(${k}) rotate(${w})">${P_('M-24,0 Q-30,-40 -18,-62 Q-14,-30 -6,-20 Q-4,-70 6,-88 Q10,-40 12,-22 Q20,-58 32,-66 Q24,-30 26,0Z',col,3)}</g>`}
function flower(x,y,k,col){return `<g transform="translate(${x},${y}) scale(${k})">${L_('M0,0 L0,-40','#4a7a40',4)}${[0,72,144,216,288].map(a=>`<circle cx="${12*cs(a/57.3)}" cy="${-46+12*sn(a/57.3)}" r="9" fill="${col}" stroke="${OL}" stroke-width="2.5"/>`).join('')}<circle cx="0" cy="-46" r="6" fill="#ffd24a"/></g>`}
function rock(x,y,k,col='url(#stoneG)'){return `<g transform="translate(${x},${y}) scale(${k})">${lit(P_('M-90,0 Q-100,-50 -50,-80 Q0,-110 50,-80 Q100,-60 96,0Z',col),'f3b')}${L_('M-30,-70 L-10,-30 L20,-36 M40,-60 L60,-20',OL,3,.55)}</g>`}
function fence(x0,y0,x1,y1,n,t){let s='';const pts=[];for(let i=0;i<n;i++){const u=i/(n-1),x=lerp(x0,x1,u),y=lerp(y0,y1,u);pts.push([x,y]);
  s+=lit(P_(`M${x-12},${y} L${x-10},${y-120} Q${x},${y-132} ${x+10},${y-120} L${x+12},${y}Z`,'url(#woodG)',4),'f3b')+L_(`M${x-4},${y-100} L${x-4},${y-20}`,'#4a2a1a',2,.6);}
 let r='';for(let i=0;i<n-1;i++){const [a,b]=[pts[i],pts[i+1]];const sag=14+3*sn(t*2+i);r+=L_(`M${a[0]},${a[1]-96} Q${(a[0]+b[0])/2},${(a[1]+b[1])/2-96+sag} ${b[0]},${b[1]-96}`,'#c8a070',5)+L_(`M${a[0]},${a[1]-56} Q${(a[0]+b[0])/2},${(a[1]+b[1])/2-56+sag} ${b[0]},${b[1]-56}`,'#c8a070',5);}
 return s+r;}
function sign(x,y,k){return `<g transform="translate(${x},${y}) scale(${k})">${lit(P_('M-10,0 L-10,-200 L10,-200 L10,0Z','url(#woodG)',4)+P_('M-110,-230 L90,-230 L130,-190 L90,-150 L-110,-150Z','#c8925e',5),'f3b')}
 <text x="-6" y="-178" font-family="Anton" font-size="36" fill="#3a2214" text-anchor="middle">LANTERN COVE</text>${L_('M-100,-158 L80,-158','#8a5a3a',3,.5)}</g>`}
function hillsL(t){ // mid ground hills behind the path
 return lit(P_('M-900,1260 Q-500,1150 -100,1190 Q300,1220 600,1160 Q900,1110 1300,1140 Q1700,1170 1980,1150 L1980,1700 L-900,1700Z','url(#grassG)'),'f3b')
  +L_('M-600,1230 Q-300,1200 0,1215 M500,1190 Q800,1150 1100,1170',OL,3,.25)+blades(-880,1960,1200,1680,120,'#3f6a3c',1)+blades(-880,1960,1180,1400,60,'#c8e88a',2)
  +fence(-200,1250,560,1215,6,t)+[[-60,1260],[700,1205],[1180,1190]].map((p,i)=>tuft(p[0],p[1],.8,t,'#5f9150',i)).join('');}
function groundL(t){ // path the heroes walk on
 let s=lit(P_('M-900,1380 Q-400,1330 100,1350 Q600,1370 1000,1330 Q1500,1300 1980,1320 L1980,2600 L-900,2600Z','url(#grassG)')
  +P_('M-900,1440 Q-400,1400 100,1420 Q600,1440 1000,1410 Q1500,1385 1980,1400 L1980,1600 Q1500,1600 1000,1620 Q500,1640 100,1620 Q-400,1600 -900,1640Z','url(#dirtG)',5),'f3b');
 for(let i=0;i<16;i++){const x=-700+i*170+((i*53)%40), y=1500+((i*31)%70); s+=`<ellipse cx="${x}" cy="${y}" rx="${26+(i%3)*8}" ry="${11+(i%2)*3}" fill="#c9a07a" stroke="${OL}" stroke-width="3"/>`;}
 s+=L_('M-900,1530 Q-300,1490 300,1520 Q900,1550 1980,1490','#a07858',4,.4)+blades(-880,1960,1360,1420,90,'#3f6a3c',3)+blades(-880,1960,1660,2500,160,'#3f6a3c',4)+blades(-880,1960,1650,2400,70,'#c8e88a',5);
 s+=sign(-160,1430,.9)+rock(1100,1430,.8)+[[-420,1420],[200,1410],[780,1400],[1400,1395]].map((p,i)=>tuft(p[0],p[1],1,t,'#6a9a52',i+3)).join('');
 s+=[[-300,1700,'#f2a0c0'],[900,1720,'#fff0a0'],[1300,1690,'#c0b0ff'],[-600,1680,'#fff0a0']].map(p=>flower(p[0],p[1],1.1,p[2])).join('');
 return s;}
function fgL(t){ // out-of-focus foreground grass
 return `<g filter="url(#dof)">${[[-260,2080,2.6],[60,2160,2.2],[1150,2100,2.8],[1400,2160,2.4]].map((p,i)=>tuft(p[0],p[1],p[2],t,'#3e5e3a',i+7)).join('')}${rock(1250,2180,1.8,'#4a3a50')}</g>`}
function dock(t){ // stone harbour edge with bollard (battle + rise shots)
 let s=lit(P_('M-900,1500 L1980,1440 L1980,2600 L-900,2600Z','url(#stoneG)')+P_('M-900,1500 L1980,1440 L1980,1500 L-900,1560Z','#b89c94',5),'f3b');
 for(let r=0;r<5;r++){const y=1600+r*r*40+r*60;s+=L_(`M-900,${y} L1980,${y-60+r*6}`,OL,3,.35);for(let c=0;c<12;c++){const x=-800+c*240+(r%2)*120;s+=L_(`M${x},${y-50+r*4} L${x+r*14},${y+40+r*14}`,OL,3,.25);}}
 s+=`<g transform="translate(980,1530)">${lit(P_('M-46,0 L-40,-90 Q0,-112 40,-90 L46,0Z','#3a3a4a',5)+P_('M-56,-90 Q0,-128 56,-90 Q0,-70 -56,-90Z','#4a4a5a',5),'f3b')}${L_('M-44,-40 Q-140,-10 -200,30','#c8a070',8)}</g>`;
 s+=`<g transform="translate(-180,1520)">${lit(P_('M-10,0 L-8,-420 L8,-420 L10,0Z','#2a2a3a',4)+P_('M-40,-470 L40,-470 L30,-420 L-30,-420Z','#ffe7a0',4),'f3b')}<circle cx="0" cy="-445" r="70" fill="url(#lampG)" opacity=".8"/></g>`;
 return s;}
function ledge(){return lit(P_('M-900,1720 Q-400,1650 0,1690 Q400,1730 700,1680 Q1000,1640 1980,1680 L1980,2600 L-900,2600Z','url(#rockG)'),'f3b')+L_('M-600,1760 L-540,1830 M-100,1740 L-60,1810 M500,1740 L560,1820',OL,3,.4)}
function cliffTop(t){return lit(P_('M-900,1500 Q-300,1450 300,1480 Q900,1510 1980,1450 L1980,2600 L-900,2600Z','#5a4a6a')+P_('M-900,1500 Q-300,1450 300,1480 Q900,1510 1980,1450 L1980,1560 Q900,1600 300,1590 Q-300,1580 -900,1610Z','url(#grassG)',5),'f3b')
 +blades(-880,1960,1470,1570,80,'#2f5030',6)+fence(80,1520,1000,1500,4,t)+[[-200,1510],[640,1500],[1200,1480]].map((p,i)=>tuft(p[0],p[1],1,t,'#4a7046',i)).join('')}

// ---------------------------------------------------------------- cast (originals, detailed)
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
 return `<g filter="url(#drop)">${lit(s+`</g></g>`)}</g>`;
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
 return `<g filter="url(#drop)">${lit(s+`</g></g>`)}</g>`;
}
function bez(p,u){const a=1-u;return[a*a*a*p[0][0]+3*a*a*u*p[1][0]+3*a*u*u*p[2][0]+u*u*u*p[3][0],a*a*a*p[0][1]+3*a*a*u*p[1][1]+3*a*u*u*p[2][1]+u*u*u*p[3][1]]}
function wyrm(bx,by,k,t,rise=1,o={}){
 const sw=30*sn(t*1.6), h=700*rise, mouth=o.mouth||0, glow=o.glow;
 const P=[[0,80],[-170+sw,-h*.3],[200-sw,-h*.7],[30+sw*.6,-h]];
 const d=`M${P[0]} C${P[1]} ${P[2]} ${P[3]}`;
 let fins='',scales='';for(let i=2;i<10;i++){const u=i/11,[px,py]=bez(P,u),[qx,qy]=bez(P,u+.02);const ang=Math.atan2(qy-py,qx-px)*180/Math.PI;
  fins+=`<g transform="translate(${px},${py}) rotate(${ang})">${P_('M-34,64 L0,130 L34,64Z','#7fe0f0',5)}${L_('M0,70 L0,118','#3aa8c8',3)}</g>`;}
 for(let i=1;i<26;i++){const u=i/27,[px,py]=bez(P,u),[qx,qy]=bez(P,u+.01);const ang=Math.atan2(qy-py,qx-px)*180/Math.PI;
  scales+=`<g transform="translate(${px},${py}) rotate(${ang})">${L_('M-10,30 Q6,40 -10,50 M-10,-30 Q6,-40 -10,-50','#1c3f8a',4,.55)}${L_('M-18,-14 L-18,14','#6aa8d0',3,.8)}</g>`;}
 const hp=P[3];
 const head=`<g transform="translate(${hp[0]},${hp[1]}) rotate(${sw*.15})">
  ${P_('M-150,-150 Q-196,-262 -120,-336 Q-132,-232 -70,-170Z M150,-150 Q196,-262 120,-336 Q132,-232 70,-170Z','#7fe0f0')}
  ${L_('M-140,-190 l24,8 M-150,-230 l26,6 M-140,-270 l22,4 M140,-190 l-24,8 M150,-230 l-26,6 M140,-270 l-22,4','#3aa8c8',4)}
  ${P_('M-40,-150 L0,-304 L40,-150Z','#bff3fa')}${L_('M0,-290 L0,-160','#7fd0e8',4)}
  ${P_('M-170,-40 Q-256,-62 -290,12 Q-226,-10 -150,22Z M170,-40 Q256,-62 290,12 Q226,-10 150,22Z','#7fe0f0')}
  ${L_('M-180,-26 L-260,0 M-170,-10 L-240,14 M180,-26 L260,0 M170,-10 L240,14','#3aa8c8',3)}
  <g transform="translate(0,${mouth*40})">
   ${P_(`M-110,40 Q0,${150+mouth*30} 110,40 L90,120 Q0,${190+mouth*20} -90,120Z`,'#a8e4f4')}
   ${L_(`M-70,110 Q0,${150+mouth*20} 70,110`,'#6ab8d8',3)}
   ${P_('M-74,50 l14,36 l14,-32Z M50,50 l14,36 l14,-32Z M-20,56 l8,18 l8,-16Z M12,56 l8,18 l8,-16Z','#fff',3)}</g>
  <path d="M-96,40 Q0,${60+mouth*90} 96,40Z" fill="#7a1f2e" opacity="${clamp(mouth*2)}"/>
  <path d="M-40,52 Q0,${60+mouth*70} 40,52Z" fill="#d85a6a" opacity="${clamp(mouth*2)}"/>
  ${P_('M-170,-60 Q-160,-192 0,-202 Q160,-192 170,-60 L120,60 Q0,90 -120,60Z','url(#wyrmG)')}
  ${L_('M-120,-150 Q-60,-176 0,-178 Q60,-176 120,-150 M-140,-110 Q-70,-130 -40,-128 M140,-110 Q70,-130 40,-128','#1c3f8a',4,.5)}
  ${P_('M-90,20 Q0,40 90,20 L80,60 Q0,84 -80,60Z','#3a7ad8',4)}
  ${P_('M-118,-40 Q-80,-76 -28,-56 Q-60,-12 -118,-40Z M118,-40 Q80,-76 28,-56 Q60,-12 118,-40Z',glow?'#ffef5a':'#ffd23a',5)}
  <path d="M-76,-62 Q-66,-46 -72,-26 Q-62,-46 -70,-62Z M76,-62 Q66,-46 72,-26 Q62,-46 70,-62Z" fill="${OL}" stroke="${OL}" stroke-width="5"/>
  <circle cx="-90" cy="-50" r="5" fill="#fff"/><circle cx="56" cy="-50" r="5" fill="#fff"/>
  ${L_('M-134,-84 L-28,-60 M134,-84 L28,-60',OL,11)}
  ${L_(`M-60,30 Q-180,70 -250,${154+sw} M60,30 Q180,70 250,${154-sw}`,OL,7)}
  <ellipse cx="-30" cy="18" rx="8" ry="5" fill="${OL}"/><ellipse cx="30" cy="18" rx="8" ry="5" fill="${OL}"/></g>`;
 const body=`<path d="${d}" fill="none" stroke="${OL}" stroke-width="176" stroke-linecap="round"/>${fins}
  <g filter="url(#f3d)"><path d="${d}" fill="none" stroke="url(#wyrmG)" stroke-width="160" stroke-linecap="round"/>
  <path d="${d}" fill="none" stroke="#a8e4f4" stroke-width="56" stroke-linecap="round" transform="translate(-28,6)"/>
  <path d="${d}" fill="none" stroke="#1c3f8a" stroke-width="40" stroke-linecap="round" transform="translate(48,0)" opacity=".35"/></g>
  <path d="${d}" fill="none" stroke="#7ac0e0" stroke-width="56" stroke-dasharray="4 38" transform="translate(-28,6)" opacity=".8"/>${scales}`;
 return `<g transform="translate(${bx},${by}) scale(${k})" filter="url(#drop)">${lit(body+head)}
  <ellipse cx="0" cy="90" rx="${240+20*sn(t*5)}" ry="46" fill="#e8f2ff" stroke="${OL}" stroke-width="5" opacity=".95"/>
  <ellipse cx="0" cy="96" rx="160" ry="22" fill="#9fc0f0"/>
  ${[-200,-120,120,200].map((dx,i)=>`<path d="M${dx},86 q${10},-${30+10*sn(t*6+i)} 22,0" fill="#f2f8ff" stroke="${OL}" stroke-width="3"/>`).join('')}</g>`;
}
function splash(x,y,k,age){ if(age<0||age>1.4) return '';let s='';
 for(let i=0;i<22;i++){const a=-Math.PI*(.1+.8*((i*37)%22)/22), v=420+((i*53)%9)*70, tt=age;
  const px=Math.cos(a)*v*tt, py=Math.sin(a)*v*tt+700*tt*tt, r=(16+(i%5)*7)*(1-tt/1.5);
  if(r>0) s+=`<circle cx="${px}" cy="${py}" r="${r}" fill="#f2f8ff" stroke="${OL}" stroke-width="4"/>`;}
 const c=clamp(age*3);
 s+=`<path d="M-260,0 Q-220,${-260*c} -120,${-120*c} Q-60,${-360*c} 0,${-160*c} Q60,${-380*c} 130,${-120*c} Q220,${-280*c} 260,0Z" fill="#f2f8ff" stroke="${OL}" stroke-width="5" opacity="${1-clamp((age-.6)*1.6)}"/>`;
 return `<g transform="translate(${x},${y}) scale(${k})">${lit(s,'f3b')}</g>`;}
