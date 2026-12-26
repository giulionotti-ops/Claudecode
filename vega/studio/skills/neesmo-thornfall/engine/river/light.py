"""THE LIGHT: the one renderer for every Thornfall scene, river or not. CPU only (Mesa llvmpipe).
Soft shadows, contact shade, light through leaves, warm skin edge, light nets on water, lamps, surfaces, glow, bloom, colour grade.

  from light import *
  look('meadow')                       # which light: forest, meadow, dusk, night, winter, cave, studio. look('dusk',mist=.02) changes one value
  ...draw the set with ring/box/limb/faces...;  stage()        # once: the still set. stage(water=True) bakes a stream or lake surface
  each frame: draw a character;  done();  im=shoot(t,eye,target,zoom,rings)
  film(frame,seconds)                  # renders frames/f000.jpg ... on all processor cores. frame(t) returns the picture
Surfaces: use pbr(colour,rough,metal) or glow(colour,strength) wherever a colour goes (ring, box, limb, faces, mesh).
Lamps: lamp([x,y,z],colour,strength) before shoot() = for this frame; lamp(...,stay=True) after stage() = belongs to the set.
Metres, Y up. forest.py is the ready river set. size(1080,1920) before the first shoot() = upright video.
"""
import os,sys,subprocess,time as _time
os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from base import *
import moderngl
from scipy.ndimage import gaussian_filter
FPS=24
# ---- the looks. sun = direction to the sun; leaves 1 = light only through gaps in a roof of leaves, 0 = open sky with `open` as sun strength;
# shafts = strength of light beams; mist = how fast things fade into mistcol; river 1 = the stream of forest.py runs through the set;
# bump = small noise relief on the set; wet 0-1 = rain-wet shine; snow 0-1 = snow lying on everything that faces up;
# colour grade: bloom = glow round bright things, contrast, sat, temp (+ warm, - cold), shadows / lights = colour added to dark / bright parts
# top = things above this height cast no shadow; reach = half the width in metres that gets shadows, around centre
_F=dict(sun=(-.72,.99,-.48),gold=(1.,.79,.43),amb=(.22,.38,.48),fill=(.52,.46,.32),mistcol=(.26,.46,.43),mist=.099,shafts=1.,leaves=1.,open=.6,river=0.,
 top=99.,reach=8.,centre=(0,1,0),sky=((.59,.71,.64),(.59,.71,.64)),expo=.80,vig=.94,bar=-99.,
 bump=.5,wet=0.,snow=0.,bloom=.11,contrast=1.,sat=1.,temp=0.,shadows=(0,0,0),lights=(0,0,0))
LOOKS=dict(
 forest=dict(_F,river=1.,top=2.42),
 meadow=dict(_F,sun=(-.62,.95,.55),gold=(1.,.87,.66),amb=(.34,.41,.50),fill=(.36,.36,.32),mistcol=(.62,.74,.76),mist=.020,shafts=.10,leaves=0.,open=.38,sky=((.36,.60,.78),(.80,.87,.82))),
 dusk=dict(_F,sun=(-.90,.46,.16),gold=(1.15,.62,.34),amb=(.33,.33,.48),fill=(.44,.32,.38),mistcol=(.74,.46,.38),mist=.030,shafts=.10,leaves=0.,open=.55,sky=((.30,.32,.52),(.98,.62,.40))),
 night=dict(_F,sun=(-.75,.95,.25),gold=(.46,.62,.95),amb=(.17,.24,.38),fill=(.18,.23,.36),mistcol=(.09,.15,.25),mist=.050,shafts=.10,leaves=0.,open=.44,sky=((.03,.05,.12),(.14,.23,.36))),
 winter=dict(_F,sun=(-.65,.85,.35),gold=(1.,.88,.72),amb=(.40,.48,.60),fill=(.28,.30,.34),mistcol=(.76,.83,.90),mist=.035,shafts=.08,leaves=0.,open=.36,sky=((.55,.69,.84),(.88,.92,.95))),
 cave=dict(_F,sun=(-.42,1.2,-.30),gold=(1.,.80,.50),amb=(.13,.19,.26),fill=(.14,.13,.15),mistcol=(.07,.12,.15),mist=.070,shafts=1.,leaves=1.,sky=((.04,.07,.09),(.07,.12,.14))),
 studio=dict(_F,sun=(-.55,.95,.62),gold=(1.,.90,.76),amb=(.50,.52,.56),fill=(.50,.49,.47),mistcol=(.32,.33,.35),mist=0.,shafts=0.,leaves=0.,open=.27,sky=((.26,.27,.29),(.40,.41,.42)),reach=4.))
_COMMON='''#version 330
uniform float time,zoom,leaves,open,river,top,reach,mist,shafts,expo,vig,bar,bump,wet,snow;uniform vec3 eye,right,up,front,sun,gold,amb,fill,mistcol,centre;uniform vec2 proj,res;uniform mat3 sunMat;
#define PASS %d
'''
_VS='''uniform int moving,actor;in vec3 p,n,c;out vec3 P,N,C;flat out vec4 M;flat out int K;out float A;invariant gl_Position;
void main(){
vec3 q=p,cc=c;
// surface packed into the colour by pbr() and glow(): M = rough, metal, glow, 1 if given
vec3 k8=floor(c/8.);cc-=k8*8.;
#if PASS==0||PASS==2
M=vec4((k8.r-1.)/15.,k8.g>15.5?0.:mod(k8.g,16.)/15.,k8.b*.25,k8.r>0.?1.:0.);
#endif
if(actor==0&&moving==0&&(k8.r+k8.b>0.?k8.g>15.5:cc.g>1.08*cc.r&&cc.b<2.*cc.g)){ // only leaves and grass of the set sway (green, or pbr sway=True), never a character
 float hw=k8.g>15.5?mod(k8.g,16.)/15.:0.;                                  // grass from flora.py: height above the root, bends in the gusts
 if(hw>0.){vec2 D=normalize(vec2(1.,.30));float s=dot(p.xz,D),v=dot(p.xz,vec2(-D.y,D.x));
  float g=.5+.5*sin(s*.95-time*2.3+1.1*sin(v*.55+time*.25)+.5*sin(s*.31));g=g*g*(3.-2.*g);g*=.65+.35*sin(v*.8-s*.4-time*.9);
  float f=sin(p.x*9.+p.z*7.+time*(6.+3.*g))*(.012+.016*g);
  float b=hw*hw*(.03+.36*g);q.xz+=D*b+vec2(-D.y,D.x)*f*hw+D*f*hw*.5;q.y-=b*b*1.25/max(hw,.2);cc*=1.+.30*g*hw;}
 else{
 float w=sin(p.x*1.6+p.z-time*3.)+.5*sin(p.z*4.+time*5.);
 q.x+=w*(p.y>2.? .065:.045)*(k8.g>15.5?.8:clamp((cc.b-.015)*15.,0.,1.))*(.35+.9*(.5+.5*sin(p.x*.5+p.z*.2-time*1.3)));}}
#if PASS==1
 gl_Position=(p.y>top||moving==2)?vec4(3,3,3,1):vec4(sunMat*(q-centre),1.);
#else
 vec3 v=(PASS==2?vec3(q.x,.01-q.y,q.z):q)-eye;float d=dot(v,front);
 gl_Position=vec4(proj.x*zoom*dot(v,right),proj.y*zoom*dot(v,up),d*1.001-.08,d);
#endif
#if PASS==2
 gl_ClipDistance[0]=q.y-.016;
#endif
#if PASS==0||PASS==2
 P=q;N=n;C=cc;K=0;A=1.;
 if(moving==3){float l=length(n);K=int(l*.5+.0001);A=l-2.*float(K);if(K>1)N=n/l;} // see-through facets: length of n = alpha, +2 per kind
#endif
}'''
_CANOPY='''uniform sampler2D grainMap;
float canopy(vec3 p){
if(leaves<=0.)return open;
vec3 k=normalize(sun);
vec2 uv=p.xz-p.y*k.xz/k.y+vec2(.135*sin(time*1.7+p.z),.018*cos(time));
vec4 n=textureLod(grainMap,uv*.084,0.);
float o=smoothstep(.605,.651,n.a*.71+n.b*.29+.04*sin(uv.x*3.));
if(bar>-90.)o=max(o,.95*smoothstep(.34,.12,abs(uv.x*.35+uv.y-bar))); // one bar of sun
return mix(open,o,leaves);}
'''
# half-size pass: r = light beams, g = contact shade, b = distance
_LOW=_COMMON%4+_CANOPY+'''uniform sampler2D zMap;out vec4 o;
float dist(ivec2 q){return min(.08/max(1.001-(2.*texelFetch(zMap,clamp(q,ivec2(0),ivec2(res)-1),0).r-1.),1e-4),60.);}
vec3 at(ivec2 q){float d=dist(q);vec2 s=((vec2(q)+.5)/res*2.-1.)/(proj*zoom);return vec3(s*d,d);}
void main(){
ivec2 q=ivec2(gl_FragCoord.xy)*2;vec3 P=at(q);float d=P.z;
vec3 a=at(q+ivec2(1,0))-P,b=P-at(q-ivec2(1,0)),e=at(q+ivec2(0,1))-P,f=P-at(q-ivec2(0,1));
vec3 N=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(e.z)<abs(f.z)?e:f)+1e-12);if(dot(N,P)>0.)N=-N;
float ph=6.2832*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),tot=0.;
if(d<59.)for(int k=0;k<2;k++){float R=k==0?.6:.15,oc=0.,px=min(R/d*res.x*.5*proj.x*zoom,220.);
 if(px<1.5)continue;
 for(int i=0;i<14;i++){float t=ph+2.39996*float(i);vec3 v=at(q+ivec2(vec2(cos(t),sin(t))*px*sqrt((float(i)+.5)/14.)))-P;
  float l=dot(v,v);oc+=max(dot(v,N)/sqrt(l+1e-8)-.12,0.)*max(1.-l/(R*R),0.);}
 tot+=(k==0?.55:.6)*min(oc/14.*4.4,1.);}
vec2 s=((vec2(q)+.5)/res*2.-1.)/(proj*zoom);vec3 ray=front+right*s.x+up*s.y;float len=length(ray);ray/=len;
float fog=0.,far=min(d*len,10.);
if(shafts>0.){float j0=.5+.84*(fract(dot(gl_FragCoord.xy,vec2(.75487766,.56984029)))-.5);
 for(int j=0;j<40;j++)fog+=canopy(eye+ray*(far*(float(j)+j0)/40.));fog*=far*.002555*shafts;}
o=vec4(fog,tot,d,1);}'''
_BLUR=_COMMON%5+'''uniform sampler2D low;uniform vec2 dir;out vec4 o;
void main(){ivec2 q=ivec2(gl_FragCoord.xy),m=textureSize(low,0)-1;vec4 c=texelFetch(low,q,0);vec3 s=vec3(0);
for(int i=-2;i<=2;i++){vec4 h=texelFetch(low,clamp(q+ivec2(dir)*i,ivec2(0),m),0);float w=exp(-abs(h.b-c.b)/(.02*c.b));s+=vec3(h.rg,1.)*w;}
o=vec4(s.rg/s.b,c.b,1);}'''
_UN='''vec3 unaces(vec3 y){y=pow(clamp(y,0.,.97),vec3(2.2));vec3 a=2.51-2.43*y,b=.03-.59*y;return (-b+sqrt(max(b*b+.56*a*y,0.)))/(2.*a);} // the light that ends up as this colour
'''
_LAMP='''uniform vec4 lampP[8],lampC[8];uniform int lampN; // place + size of the bulb, colour + reach
'''
_SKY=_COMMON%6+_UN+'''uniform vec3 sky0,sky1;out vec4 o;void main(){o=vec4(unaces(mix(sky1,sky0,smoothstep(.25,1.,gl_FragCoord.y/res.y))),1);}'''
# finishing: glow of the lamps in the air, bloom, ACES, colour grade. Everything before this is linear light without upper limit
_DOWN=_COMMON%7+'''uniform sampler2D src;uniform float cut;out vec4 o;
vec3 g(vec2 p){vec3 c=textureLod(src,p,0.).rgb;float m=max(c.r,max(c.g,c.b));return cut>0.?min(c,vec3(14.))*max(m-cut,0.)/max(m,1e-4)/(1.+.12*m):c;}
void main(){vec2 s=1./vec2(textureSize(src,0)),p=gl_FragCoord.xy*s*2.;o=vec4((g(p)*4.+g(p+s*vec2(1.5,1.5))+g(p+s*vec2(-1.5,1.5))+g(p+s*vec2(1.5,-1.5))+g(p-s*1.5))/8.,1);}'''
_UP=_COMMON%8+'''uniform sampler2D src;out vec4 o;
void main(){vec2 s=1./vec2(textureSize(src,0)),p=gl_FragCoord.xy*s*.5;vec3 c=textureLod(src,p,0.).rgb*4.;
for(int i=0;i<4;i++){vec2 d=vec2(i&1,i>>1)*2.-1.;c+=textureLod(src,p+d*s,0.).rgb+textureLod(src,p+(i<2?vec2(d.x,0):vec2(0,d.x))*s,0.).rgb*2.;}o=vec4(c/16.,1);}'''
_END=_COMMON%9+_LAMP+'''uniform sampler2D src,glowMap,zMap;uniform float bloom,contrast,sat,temp;uniform vec3 shadows,lights;out vec4 o;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){ivec2 q=ivec2(gl_FragCoord.xy);vec2 uv=gl_FragCoord.xy/res;vec3 c=texelFetch(src,q,0).rgb;
if(lampN>0){float d=min(.08/max(1.001-(2.*texelFetch(zMap,q,0).r-1.),1e-4),40.);vec2 s=(uv*2.-1.)/(proj*zoom);vec3 ray=front+right*s.x+up*s.y;float len=length(ray);ray/=len;d*=len;
 for(int i=0;i<lampN;i++){vec3 L=lampP[i].xyz-eye;float b=dot(L,ray),h=sqrt(max(dot(L,L)-b*b,0.)+.02);
  c+=lampC[i].rgb*(atan((d-b)/h)+atan(b/h))/h*(.0012+.10*mist)*exp(-h*3./lampC[i].w);}}
c+=textureLod(glowMap,uv,0.).rgb*bloom;
c*=vec3(1.+temp,1.,1.-temp);
c=pow(aces(c),vec3(1./2.2));
float l=dot(c,vec3(.299,.587,.114));c=mix(vec3(l),c,sat);
c+=shadows*(1.-l)*(1.-l)*min(1.,l*5.+.25)+lights*l*l;
c=mix(c,mix(c*c*(3.-2.*c),c,step(contrast,1.)),clamp(contrast-1.,0.,1.));if(contrast<1.)c=mix(vec3(.45),c,contrast);
c+=(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5)/255.;
o=vec4(c,1);}'''
_FS=_CANOPY+_LAMP+'''in vec3 P,N,C;flat in vec4 M;flat in int K;in float A;uniform int actor;out vec4 color;uniform vec4 rings[12];uniform int moving;
uniform sampler2D mirrorMap,depthRaw,low;uniform sampler2DShadow depthTex;
// soft shadows: find the average blocker, then widen the blur with its distance
float visibility(vec3 pos){
vec3 q=.5+.5*(sunMat*(pos-centre));
if(any(greaterThan(abs(q-.5),vec3(.5))))return 1.;
#if PASS==2
return texture(depthTex,q-vec3(0,0,.00013));
#else
float a0=6.2832*fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))),sc=8./reach;
float bd=0.,bn=0.;
for(int i=0;i<12;i++){float r=sqrt((float(i)+.5)/12.)*.011*sc,a=a0+2.39996*float(i);
 float z=textureLod(depthRaw,q.xy+r*vec2(cos(a),sin(a)),0.).r;if(z<q.z-.0004){bd+=z;bn+=1.;}}
if(bn<.5)return texture(depthTex,q-vec3(0,0,.00013));
float w=clamp((q.z-bd/bn)*.375,.0007,.011)*sc,s=0.;
for(int i=23;i>=0;i--){float r=sqrt((float(i)+.5)/24.)*w,a=a0+2.39996*float(i);
 s+=texture(depthTex,vec3(q.xy+r*vec2(cos(a),sin(a)),q.z-.00013-r*.10));
 if(i==15&&(s<.001||s>8.999))return s/9.;} // the outer ring all dark or all lit: so is the rest
return s/24.;
#endif
}
float caustic(vec2 p){ // light net on the stream bed
vec2 i=p;float c=1.,t0=time*.7;
for(int n=0;n<4;n++){float t=t0*(1.-3.5/float(n+1));
 i=p+vec2(cos(t-i.x)+sin(t+i.y),sin(t-i.y)+cos(t+i.x));
 c+=1./length(vec2(p.x/(sin(i.x+t)/.005),p.y/(cos(i.y+t)/.005)));}
c=1.17-pow(c/4.,1.4);return clamp(pow(abs(c),8.),0.,1.);}
uniform vec3 sky0,sky1;
'''+_UN+'''// shine of a surface: x = towards the light
float ggx(vec3 n,vec3 v,vec3 x,float r,float nl){float a=max(r*r,.012),a2=a*a;vec3 h=normalize(v+x);float nh=max(dot(n,h),0.),nv=max(dot(n,v),.03),d=nh*nh*(a2-1.)+1.;
 return a2/(d*d)*.25/mix(nl*nv+.02,1.,a*.5);}
vec3 lin(vec3 c){return pow(max(c,0.),vec3(2.2));}
vec3 triplane(vec3 p,vec3 n,float s){vec3 a=abs(n);return texture(grainMap,(a.y>a.x&&a.y>a.z?p.xz:a.x>a.z?p.zy:p.xy)*s).rgb;}
void main(){
vec3 v=P-eye;float d=length(v);vec3 ray=v/d;
vec3 normal=faceforward(normalize(N),ray,normalize(N));
vec3 key=normalize(sun);
float rough=.88,metal=0.;vec3 paint=C;bool still=moving==0&&actor==0;
if(M.w>0.){rough=M.x;metal=M.y;}
else if(moving==1){rough=.42;metal=.75;}
#if PASS==0
if(still||(M.w>0.&&moving<2)){
 vec3 g0=normal;
 if(bump>0.&&d<16.){ // small relief from noise
  vec3 a=abs(g0);int ax=a.y>a.x&&a.y>a.z?1:a.x>a.z?0:2;float k=still?.34:1.3;vec2 u=(ax==1?P.xz:ax==0?P.zy:P.xy)*k;
  const vec4 w=vec4(0.,.12,.45,.43);const float e=.006;float h=dot(texture(grainMap,u),w),hx=dot(texture(grainMap,u+vec2(e,0)),w)-h,hy=dot(texture(grainMap,u+vec2(0,e)),w)-h;
  vec2 q=vec2(hx,hy)*(k/e)*(.055/k*.34)*bump*(still?1.:.5)*(1.-smoothstep(9.,16.,d))*mix(1.,.3,metal);
  vec3 gr=ax==1?vec3(q.x,0.,q.y):ax==0?vec3(0.,q.y,q.x):vec3(q,0.);gr-=g0*dot(gr,g0);normal=normalize(g0-gr);}
 if(M.w>0.)rough=clamp(rough+(triplane(P,g0,.8).b-.5)*.35*(1.-metal*.5),.05,1.);}
#endif
bool green=C.g>1.08*C.r&&C.b<2.*C.g;
if(still&&M.w==0.&&green)rough=.74;
if(snow>0.&&still&&M.z==0.){float k=texture(grainMap,P.xz*.23).b*.7+texture(grainMap,P.xz*1.3).g*.3;
 k=smoothstep(.0,.12,snow*1.25-.30-(k-.5)*1.1-(1.-(M.w>0.?normalize(N).y:abs(normalize(N).y)))*(green?.75:1.15))*(1.-float(river>0.&&P.y<.02));paint=mix(paint,vec3(.80,.84,.90),k);rough=mix(rough,.55,k);metal*=1.-k;}
if(moving<2||moving==4){float w=max(wet*smoothstep(.25,.75,normal.y+.35),still&&river>0.?smoothstep(.10,.03,P.y):0.);
 if(w>0.){float pool=wet*smoothstep(.50,.62,texture(grainMap,P.xz*.10).a)*smoothstep(.93,.99,normal.y)*float(still&&!green);rough=mix(rough,mix(.34,.07,pool),w);paint*=1.-.35*w*(1.-metal);}}
float edge=pow(max(0.,1.-abs(dot(normal,ray))),2.8);
float shade=visibility(P+normal*.012);
float a=max(0.,dot(normal,key));float b=max(0.,dot(normal,normalize(vec3(.4,.6,.7))));
float leaf=canopy(P);
vec3 al=paint;
if(moving==0){vec4 n=texture(grainMap,P.xz*.19+P.y*vec2(.01,.063));al*=.64+.85*n.a+.06*n.r;if(river>0.&&P.y<.07)al*=.65;}
if(M.w>0.)al*=1.-.92*metal;
float ao=1.,fog=0.;
#if PASS==0
{ // read the half-size pass, only from pixels at the same distance
 vec2 h=gl_FragCoord.xy*.5-.5;ivec2 q=ivec2(floor(h)),m=textureSize(low,0)-1;vec2 f=h-vec2(q);float z=dot(v,front);vec3 s=vec3(0);
 for(int i=0;i<4;i++){ivec2 o=ivec2(i&1,i>>1);vec4 g=texelFetch(low,clamp(q+o,ivec2(0),m),0);
  float w=(o.x==1?f.x:1.-f.x)*(o.y==1?f.y:1.-f.y)+.02;w*=exp(-min(abs(g.b-z)/(.02*z),9.));s+=vec3(g.rg,1.)*w;}
 fog=s.r/s.b;if(moving==3)fog*=min(1.,z/max(texelFetch(low,clamp(q,ivec2(0),m),0).b,.1));else if(moving!=2)ao=clamp(1.-s.g/s.b,.12,1.);}
#endif
vec3 occ=pow(vec3(ao),vec3(1.,1.08,1.12));
vec3 col=al*((amb+b*fill)*occ+shade*(.24+leaf*2.85)*gold*(a+.19)*mix(1.,ao,.45));
#if PASS==0
if(moving==0){
 // light through leaves and grass, and a warm edge on skin where light turns to shade
 float nk=dot(normal,key),toSun=pow(max(0.,dot(ray,key)),3.);
 if(green)col+=al*gold*vec3(.95,1.456,.884)*(.5*max(0.,-nk)+.8*toSun)*(.35+1.5*leaf)*mix(.35,1.,shade)*ao;
 float skin=smoothstep(.45,.6,C.r)*step(C.b*1.15,C.g)*step(C.g*1.2,C.r)*step(.25,C.b)*smoothstep(.34,.44,1.-C.b/max(C.r,.01));
 col+=skin*al*vec3(.55,.15,.07)*smoothstep(-.45,.05,nk)*(1.-smoothstep(.05,.5,nk))*(.35+leaf)*ao;}
if(river>0.&&moving<2&&P.y>-.02&&P.y<1.2&&abs(P.x-.45*sin(P.z*1.25))<3.1)
 col+=al*gold*caustic(P.xz*2.6+P.y*vec2(1.7,2.3))*exp(-P.y*2.0)*(.9+1.6*leaf)*(1.-.6*max(0.,normal.y));
#endif
float rim=pow(max(0.,dot(normal,normalize(key-ray))),38.);
if(M.w==0.)col+=gold*(edge*.31+rim*1.6)*shade*(.19+leaf)*(.32+a);
if(moving==1&&M.w==0.)col+=gold*rim*.53+vec3(.34,.48,.62)*edge*.42+pow(b,12.)*.16;
if(moving==2){
 vec2 uv=P.xz;vec2 st=uv*.29-vec2(.015,.16)*time;
 vec4 g=texture(grainMap,st);vec4 h=texture(grainMap,uv*.15+vec2(.04,-.055)*time);
 float wave=g.g*.5+h.b*.5-.5;
 float ring=0.,foam=0.;
 for(int i=0;i<12;i++){
 vec4 R=rings[i];float age=time-R.z;
 if(age<0.||R.w<=0.)continue;
 float dist=length(uv-R.xy);
 ring+=exp(-abs(dist-.05-age*.76)*37.)*max(0.,1.-age*.64/max(.3,R.w))*min(1.,R.w);
 if(R.w>1.){float big=R.w-1.,x=dist-.1-age*1.05; // heavy hit: a train of tall waves, and churned foam in the middle
  float fade=max(0.,1.-age*.42);
  ring+=min(1.,big)*fade*(.75*exp(-x*x*90.)-.45*exp(-(x+.17)*(x+.17)*90.)+.5*exp(-(x+.36)*(x+.36)*70.));
  foam+=min(1.4,.5+big)*exp(-age*1.5)*smoothstep(.25+.55*min(1.5,age)+.25*big,.0,dist)*smoothstep(.38,.62,texture(grainMap,uv*.9+.05*age).b*.6+h.b*.4);}}
 float shore=river>0.?abs(P.x-.45*sin(P.z*1.25))+.28*(h.a-.5):.6;
 float shallow=smoothstep(.35,2.24,shore);
 vec3 refl=texture(mirrorMap,gl_FragCoord.xy/res+vec2(.015,.066)*(wave+ring*.38)).rgb;
 float fres=pow(1.-abs(ray.y),3.);
 vec3 tint=(amb+.3*fill)/vec3(.376,.518,.576);
 col=mix(vec3(.026,.30,.32),vec3(.27,.65,.49),shallow)*tint*(.76+leaf*.85*shade);
 col+=gold*vec3(.75,1.266,1.674)*caustic((P.xz+.05*wave)*2.6)*shallow*(.30+1.3*leaf*shade);
 col+=gold*(smoothstep(.76,.9,g.g)*.42+shallow*.19*pow(1.-abs(h.b-.5),18.))*leaf;
 col=mix(col,refl,.22+.51*fres);
 col+=vec3(.72,.93,.84)*tint*(.65*ring+.8*foam+smoothstep(2.04,2.14,shore+wave*.42)*.59*river+smoothstep(.24,.34,wave)*leaf);
}
float alpha=1.;
if(moving==3){ // dust, spray and sheets of water: length of the normal = how solid, +2 for sheets, +4 for solid bits, +6 for mist
 float k=length(N);bool sheet=K<2&&k>1.5,plain=K==2,veil=K==3;alpha=K>1?A:sheet?k-2.:k;
 vec3 fn=normalize(cross(dFdx(P),dFdy(P)));fn=faceforward(fn,ray,fn);vec3 m=sheet||plain?fn:normalize(mix(normalize(N),fn,.45));
 if(!sheet&&!plain){float q=dot(normalize(N),-ray);alpha*=q<=0.?0.:smoothstep(.0,.75,q)*(river>0.?smoothstep(-.02,.10,P.y):1.);}
 col=C*(amb*vec3(1.55,1.21,1.04)+max(0.,dot(m,normalize(vec3(.4,.6,.7))))*fill*vec3(.58,.61,.69)+(.30+1.9*leaf)*mix(.35,1.,shade)*gold*(.45+.55*max(0.,dot(m,key))));
 #if PASS==0
 if(veil)alpha*=smoothstep(0.,.55,texelFetch(low,clamp(ivec2(gl_FragCoord.xy*.5),ivec2(0),textureSize(low,0)-1),0).b-dot(v,front));
 #endif
 if(sheet)col+=vec3(.5,.6,.58)*(amb+.3*fill)/vec3(.376,.518,.576)*pow(edge,.6)+gold*rim*.8;
}
// linear light on top: sun shine, sky mirrored in the surface, lamps, glow
vec3 add=vec3(0);vec3 base=lin(moving==3?C:moving==1&&M.w==0.?C+.12:paint*(still?1.2:1.));
if(moving!=2&&moving!=4||wet>0.&&moving==4){vec3 V=-ray,f0=mix(vec3(.04),base,metal);float nv=max(dot(normal,V),.02),nl=max(dot(normal,key),0.);
 if(moving<2&&(M.w>0.||wet>0.||snow>0.||(still&&rough<.8))||moving==4){
  add+=lin((.24+leaf*2.85)*gold)*expo*shade*nl*ggx(normal,V,key,rough,nl)*(f0+(1.-f0)*pow(max(0.,1.-dot(normalize(V+key),V)),5.));
  vec3 R=reflect(ray,normal);float w=.10+rough*.9;vec3 hi=lin(mix(sky1,sky0,clamp(R.y,0.,1.)))*mix(1.,.45+.9*leaf,leaves),lo=lin(amb*.55+fill*.12)*.5;
  vec3 e=mix(lo,hi,smoothstep(-w*.6,w,R.y))+lin(mistcol)*.5*exp(-R.y*R.y*18.)*(1.-rough);
  vec4 r4=rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);float a4=min(r4.x*r4.x,exp2(-9.28*nv))*r4.x+r4.y;vec2 ab=vec2(-1.04,1.04)*a4+r4.zw;
  add+=e*expo*(f0*ab.x+ab.y)*mix(ao,1.,.25)*(M.w>0.||wet>0.?1.:.5);}
 for(int i=0;i<lampN;i++){vec3 L=lampP[i].xyz-P;float q=dot(L,L),l=sqrt(q);vec3 x=L/l;float fall=1.-q/(lampC[i].w*lampC[i].w);if(fall<=0.)continue;
  float ndl=dot(normal,x),n1=max(ndl,0.);vec3 E=lampC[i].rgb*fall*fall/(q+lampP[i].w*lampP[i].w);
  if(moving==3)add+=E*q/(q+.5)*base*(.35+.65*max(ndl*.5+.5,0.));
  else{add+=E*base*(1.-metal)*(n1+(green&&still?.45*max(-ndl,0.):0.)+.05)*mix(ao,1.,.3)+E*n1*ggx(normal,V,x,max(rough,.16),n1)*(f0+(1.-f0)*pow(max(0.,1.-dot(normalize(V+x),V)),5.));}}}
if(moving==2)for(int i=0;i<lampN;i++){vec3 L=lampP[i].xyz-P;float q=dot(L,L),fall=max(0.,1.-q/(lampC[i].w*lampC[i].w));vec3 n=normalize(vec3((texture(grainMap,P.xz*.9+.06*time).b-.5)*.5,1.,(texture(grainMap,P.xz*.7-.05*time).g-.5)*.5));
 add+=lampC[i].rgb*fall*fall/(q+.1)*(.05+ggx(n,-ray,L/sqrt(q),.22,max(dot(n,L/sqrt(q)),0.))*.12);}
add*=exp(-mist*max(0.,d-3.));
col=mix(col,mistcol,1.-exp(-mist*max(0.,d-3.)));
#if PASS==2
if(shafts>0.){float far=min(d,10.),j0=.5+.84*(fract(dot(gl_FragCoord.xy,vec2(.75487766,.56984029)))-.5);
 for(int j=0;j<14;j++)fog+=canopy(eye+ray*(far*(float(j)+j0)/14.));fog*=far*.0073*shafts;} // a small rippled picture: 14 steps do
#endif
col+=gold*fog;
if(C.r>2.)col=C.g>.6?vec3(1.7,1.5,.83):vec3(1.6,.58,.055);
if(M.z>0.){col*=0.;add=lin(C)*M.z*(moving==3?1.:.72+.28*abs(dot(normal,ray)))*mix(1.,exp(-mist*max(0.,d-3.)),.6);}
vec2 k=gl_FragCoord.xy/res;
#if PASS==2
k*=vec2(.311,.42);  // keeps the reflection a little darker than the world
#endif
k-=.5;float vg=1.-vig*dot(k,k);col*=vg;add*=vg;
#if PASS==0
col=pow(max(col,0.),vec3(2.2))*expo+add;
if(moving==4)col=unaces(mix(sky1,sky0,smoothstep(.25,1.,gl_FragCoord.y/res.y))*mix(.62,1.,shade)*mix(1.,ao,.7))+add; // studio floor: the backdrop itself, it only catches shadow
#else
col=pow(lin(col)+add/expo,vec3(1./2.2));
#endif
if(moving==3&&K<2){col=min(col,vec3(1.1));alpha=pow(clamp(alpha,0.,1.),1.4);} // dust and spray stay as soft as they were before the HDR picture
color=vec4(dot(col,vec3(1))<1e4?clamp(col,0.,60.):vec3(0),clamp(alpha,0.,1.)); // one broken pixel would spread through the bloom
}'''
_QUAD='#version 330\nin vec2 a;void main(){gl_Position=vec4(a,0,1);}'
class Tiles(Batch):
 """a big still set, sorted into 2 m tiles so each pass skips what it cannot see. Leaves and grass come last: they sway, their shadows are drawn every frame"""
 def __init__(s,d):
  q=d.reshape(-1,3,9);v=q[:,:,:3].astype(float);c=q[:,0,6:9].astype(float);k=np.floor(c/8);c-=k*8;sway=np.where(k[:,0]+k[:,2]>0,k[:,1]>15,(c[:,1]>1.07*c[:,0])&(c[:,2]<2.01*c[:,1]))
  m=np.floor(v.mean(1)/2.).astype(int);key=np.c_[m[:,1],m[:,2],m[:,0],sway];o=np.lexsort(key.T);key=key[o];v=v[o]
  a=np.r_[0,np.flatnonzero((key[1:]!=key[:-1]).any(1))+1];s.a=a;s.n=np.diff(np.r_[a,len(o)]);s.sway=key[a,3]>0
  lo=np.minimum.reduceat(v.min(1),a)-.5;hi=np.maximum.reduceat(v.max(1),a)+.5;s.box=np.stack([np.where([i&1,i&2,i&4],hi,lo) for i in range(8)],1);super().__init__(q[o].reshape(-1,9))
 def render(s,p,see=None,only=None):
  s.array(p)
  k=np.ones(len(s.a),bool) if see is None else see(s.box)
  if only is not None:k&=s.sway==only
  i=np.flatnonzero(k)
  if not len(i):return
  g=np.split(i,np.flatnonzero(np.diff(i)>1)+1)                                              # neighbours in one go
  for x in g:s.va[p.glo].render(vertices=int(s.n[x].sum())*3,first=int(s.a[x[0]])*3)
def _prog(k,fs):
 p=ctx.program(vertex_shader=_COMMON%k+_VS,fragment_shader=fs);return p
_pS=_prog(1,'#version 330\nvoid main(){}');_pZ=_prog(3,'#version 330\nvoid main(){}');_pM=_prog(0,_COMMON%0+_FS);_pR=_prog(2,_COMMON%2+_FS);_pV=_prog(2,'#version 330\nvoid main(){}')
_pL,_pB,_pK,_pD,_pU,_pE=[ctx.program(vertex_shader=_QUAD,fragment_shader=f) for f in (_LOW,_BLUR,_SKY,_DOWN,_UP,_END)]
_pC=ctx.program(vertex_shader=_QUAD,fragment_shader='#version 330\nuniform sampler2D src;void main(){gl_FragDepth=texelFetch(src,ivec2(gl_FragCoord.xy),0).r;}')
_qb=ctx.buffer(arr([-1,-1,3,-1,-1,3],'f4').tobytes());_quad={p.glo:ctx.vertex_array(p,[(_qb,'2f','a')]) for p in (_pL,_pB,_pK,_pD,_pU,_pE,_pC)}
_ALL=(_pS,_pZ,_pM,_pR,_pV,_pL,_pB,_pK,_pD,_pU,_pE,_pC)
def setu(name,v,progs=_ALL):
 for p in progs:
  if name in p:p[name].value=v
def _noise():
 g=np.random.default_rng(774).normal(size=(512,512))
 def octave(w):
  v=gaussian_filter(g,w,mode='wrap');return v/v.std()
 t=ctx.texture((512,512),4,np.uint8(np.clip(128+43*np.stack([g,octave((.8,14)),octave(4),octave(22)],-1),0,255)).tobytes());t.build_mipmaps();return t
_grain=_noise()
_sun=ctx.depth_texture((1024,1024));_sun.repeat_x=_sun.repeat_y=False;_sunfb=ctx.framebuffer(depth_attachment=_sun)
_still=ctx.depth_texture((1024,1024));_still.compare_func='';_stillfb=ctx.framebuffer(depth_attachment=_still);_stillkey=None      # shadows of what never moves, kept between frames
_raw=ctx.sampler(compare_func='',texture=_sun);_raw.repeat_x=_raw.repeat_y=False
_mir=ctx.texture((448,252),3);_mir.repeat_x=_mir.repeat_y=False;_mirfb=ctx.framebuffer([_mir],ctx.depth_renderbuffer(_mir.size))
for _n,_i in (('depthTex',0),('low',1),('grainMap',2),('mirrorMap',3),('depthRaw',4),('zMap',5),('src',6),('glowMap',7)):setu(_n,_i)
_B={};DRAFT=os.environ.get('TF_DRAFT','0') not in('','0')
def size(w=1440,h=600):
 """picture size in pixels, even numbers. zoom keeps its meaning for the height of the picture"""
 if DRAFT:w,h=[max(2,int(x)//4*2) for x in (w,h)]
 for k in _B.values():
  for x in k if isinstance(k,list) else [k]:
   if hasattr(x,'release'):x.release()
 near=(moderngl.NEAREST,moderngl.NEAREST);z=ctx.depth_texture((w,h));z.compare_func='';z.filter=near
 lo=[ctx.texture(((w+1)//2,(h+1)//2),4,dtype='f4') for _ in 'ab']
 for x in lo:x.filter=near
 c=ctx.texture((w,h),4,dtype='f2');o=ctx.texture((w,h),4);g=[ctx.texture((max(2,w>>i),max(2,h>>i)),3,dtype='f2') for i in range(1,7)]
 for x in g+[c]:x.repeat_x=x.repeat_y=False
 _B.update(size=(w,h),z=z,zfb=ctx.framebuffer(depth_attachment=z),c=c,fb=ctx.framebuffer([c],z),o=o,ofb=ctx.framebuffer([o]),g=g,gfb=[ctx.framebuffer([x]) for x in g],a=lo[0],b=lo[1],afb=ctx.framebuffer([lo[0]]),bfb=ctx.framebuffer([lo[1]]))
 setu('res',(float(w),float(h)));setu('proj',(4.008*h/w,4.008))
size()
LOOK={}
def look(name='forest',**k):
 """choose the light. Extra values change the look: look('night',mist=.02)"""
 if name not in LOOKS:raise KeyError(f'{name}: choose from {", ".join(LOOKS)}')
 for x in k:
  if x not in _F:raise KeyError(f'{x}: choose from {", ".join(_F)}')
 L=dict(LOOKS[name],**k);LOOK.clear();LOOK.update(L)
 for n,v in L.items():
  if n not in('sky',):setu(n,tuple(map(float,v)) if isinstance(v,(tuple,list,np.ndarray)) else float(v))
 setu('sky0',tuple(L['sky'][0]));setu('sky1',tuple(L['sky'][1]))
 s=unit(arr(L['sun'],float));x=unit(np.cross([0,1,0],s));M=arr([x/L['reach'],np.cross(s,x)/L['reach'],-s/40]).T.astype('f').tobytes()
 global _sunkey;_sunkey=M
 for p in _ALL:
  if 'sunMat' in p:p['sunMat'].write(M)
look('forest')
_set=[];_actor=[]
_lamps=[]
def pbr(c,rough=.6,metal=0.,sway=False):
 """a colour that also says what the surface is made of: rough 0 mirror - 1 chalk, metal 0 or 1. Mix and shade the colour first, pbr() last.
 steel pbr((.55,.56,.58),.35,1), gold pbr((.9,.62,.25),.3,1), wet stone pbr(c,.25), polished wood pbr(c,.4), cloth pbr(c,.95).
 sway=True: leaves and grass, they move in the wind"""
 return np.clip(arr(c,float)[...,:3],0,7.9)+8*np.stack(np.broadcast_arrays(1+np.round(15*np.clip(rough,0,1)),np.round(15*np.clip(metal,0,1))+16*sway,0.),-1)
def glow(c,strength=2.):
 """a colour that shines by itself, 1 = just bright, 3 = lamp, 8 = fire. It does not light the things around it: put a lamp() there too"""
 return np.clip(arr(c,float)[...,:3],0,7.9)+8*np.stack(np.broadcast_arrays(0.,0.,np.clip(np.round(4*np.asarray(strength,float)),1,60)),-1)
def lamp(pos,c=(1.,.62,.28),strength=1.,reach=None,flicker=0.,stay=False,size=.12):
 """a light bulb, torch or fire at pos: lights everything around it and the mist. strength 1 = a lantern (bright within 1.5 m), 4 = campfire.
 The 8 that matter most are used per frame. It throws no shadow of its own, so keep it on the side the camera sees. flicker 0-1 = like a flame.
 stay=True: belongs to the set, until the next stage()"""
 _lamps.append((0 if not stay else 1 if faces or extras else 2,arr(pos,float),arr(c,float)**2.2*strength*1.6,float(reach or 5.5*max(.3,strength)**.4),float(flicker),float(size)))
def _light_lamps(t,eye,target):
 L=[]
 for i,(_,p,c,q,k,z) in enumerate(_lamps):
  h=p[0]*3.1+p[2]*7.7;b=1-k*(.20+.13*sin(t*6.5+h)+.08*sin(t*11.3+h*2)+.04*sin(t*19+h*3)) if k else 1.
  L.append((c.sum()*max(0,1-max(0,np.linalg.norm(p-target)-q)/14)/(1.+.05*np.sum((p-target)**2)),i,p,c*b,q,z))
 L=[x for x in sorted(L,key=lambda x:(-x[0],x[1])) if x[0]>0][:8];A=np.zeros((8,4),'f4');B=A.copy()
 for i,(_,_,p,c,q,z) in enumerate(L):A[i]=*p,z;B[i]=*c,q
 for p in _ALL:
  if 'lampN' in p:p['lampN'].value=len(L)
  if 'lampP' in p:p['lampP'].write(A.tobytes())
  if 'lampC' in p:p['lampC'].write(B.tobytes())
 _lamps[:]=[x for x in _lamps if x[0]]
land=dry=None      # the ground of the loaded set, for effects.py: land(x,z)=height, dry(x,z)=(how dusty, colour)
def stage(water=False,add=False,backdrop=False):
 """bake everything drawn so far as the still set. water=True: as the water surface (y=0).
 backdrop=True: a studio floor that melts into the sky colours and only catches shadow"""
 d=soup();b=Tiles(d) if len(d)>30000 else Batch(d);k=2 if water else 4 if backdrop else 0
 global land,dry
 if not add:_set[:]=[x for x in _set if water and x[0]!=2]     # a new set also takes away the old water
 if not(add or water):_lamps[:]=[(2,*x[1:]) if x[0]==1 else x for x in _lamps if x[0]!=2]
 if not(add or water):land=dry=None                             # and its ground; the set gives its own right after stage()
 _set.append((k,b));_set.sort(key=lambda x:x[0]);return b
def done(matte=False):
 """hand everything drawn so far to the renderer. Metal gets the armour shine; matte=True for skin, cloth and props.
 Call it once per group, e.g. knight then done(), child then done(matte=True)"""
 _actor.append((5 if matte else 1,bake()))
_soft=[]
def soft(v,n,alpha,c,sheet=False,kind=0):
 """see-through facets (dust, spray): v,n,c per corner, alpha 0-1 per corner. sheet=True: flat water, not a round puff.
 kind=2: solid little things (snow, rain, leaves), 3: mist that melts into whatever stands in it. Drawn last, far to near"""
 _soft.append(np.hstack((v,n*(alpha+(2. if sheet else 2.*kind)),c)).astype('f4').reshape(-1,27))
def _veil(v):
 ctx.enable(moderngl.BLEND);ctx.blend_func=(moderngl.SRC_ALPHA,moderngl.ONE_MINUS_SRC_ALPHA);ctx.fbo.depth_mask=False;v();ctx.fbo.depth_mask=True;ctx.disable(moderngl.BLEND)
def fireflies(t):
 for j in range(220):
  p=arr([6*sin(j*77+t*.098),1.52+1.49*sin(j*3.23+t*.49),3.7*cos(j*22.3)]);faces.append((p,p+X*.012,p+Y*.014,(4,1,0)))
def _draw(p,L,see=None,only=None):
 for k,o in L:
  if 'moving' in p:p['moving'].value=k%5                       # 5 = matte actor: shaded like the set (0), never swayed
  if 'actor' in p:p['actor'].value=int(k==5)
  o.render(p,see,only) if isinstance(o,Tiles) else o.render(p)
def _view(eye,r,u,f,zoom,mirror=False):
 """which boxes can be in the picture"""
 px,py=[float(x)*zoom for x in _pM['proj'].value]
 def see(b):
  v=(b*[1,-1,1]+[0,.01,0] if mirror else b)-eye;d=v@f;x=v@r*px;y=v@u*py;k=~((d<0).all(1)|(x>d).all(1)|(x<-d).all(1)|(y>d).all(1)|(y<-d).all(1));return k&(b[:,:,1].max(1)>.016) if mirror else k
 return see
def _shadows(solid):
 global _stillkey
 big=[x for x in solid if isinstance(x[1],Tiles)]
 if big:
  k=(tuple(id(x[1]) for x in big),_sunkey,LOOK['top'],LOOK['centre'])
  if k!=_stillkey:_stillfb.use();_stillfb.clear(depth=1.);_draw(_pS,big,only=False);_stillkey=k
  _sunfb.use();ctx.depth_func='1';_still.use(6);_quad[_pC.glo].render();ctx.depth_func='<';_draw(_pS,big,only=True)
 else:_sunfb.use();_sunfb.clear(depth=1.)
 _draw(_pS,[x for x in solid if not isinstance(x[1],Tiles)])
def _full(p,fb):fb.use();_quad[p.glo].render()
def shoot(t,eye,target,zoom=1.,rings=()):
 """rings: boot contacts (x,z,time,strength) already in the past; the last 12 are shown as ripples. Strength above 1 = tall wide waves and foam"""
 if faces or extras:done(matte=True)                             # particles drawn after the last done()
 eye=arr(eye,float);target=arr(target,float);f=unit(target-eye);r=unit(np.cross(f,Y));u=np.cross(r,f)
 for k,v in (('eye',eye),('right',r),('up',u),('front',f)):setu(k,tuple(v))
 setu('time',float(t));setu('zoom',float(zoom))
 G=np.zeros((12,4),'f4');G[:,2]=-99
 for i,e in enumerate(list(rings)[-12:]):G[i]=e
 for p in (_pM,_pR):
  if 'rings' in p:p['rings'].write(G.tobytes())
 _light_lamps(float(t),eye,target)
 solid=[x for x in _set if x[0]!=2]+_actor;wet=[x for x in _set if x[0]==2]
 fog=None
 if _soft:q=np.concatenate(_soft);_soft.clear();m=(q[:,0:3]+q[:,9:12]+q[:,18:21])/3-eye;fog=Batch(q[np.argsort(-(m@f))].reshape(-1,9))
 _grain.use(2);ctx.enable_only(moderngl.DEPTH_TEST);ctx.depth_func='<'
 _shadows(solid);see=_view(eye,r,u,f,zoom)
 _B['zfb'].use();_B['zfb'].clear(depth=1.);_draw(_pZ,solid,see)
 _sun.use(0);_raw.use(4)
 if wet:                                                     # the mirror picture in the water
  _mirfb.use();_mirfb.clear(*LOOK['sky'][1]);ctx.enable_direct(0x3000);setu('res',tuple(map(float,_mir.size)),(_pR,));low=_view(eye,r,u,f,zoom,True);_draw(_pV,solid,low);ctx.depth_func='<=';_draw(_pR,solid,low);ctx.depth_func='<'
  if fog:_veil(lambda:_draw(_pR,[(3,fog)]))
  ctx.disable_direct(0x3000)
 ctx.disable(moderngl.DEPTH_TEST);ctx.clear_samplers(5,6);_B['z'].use(5);_full(_pL,_B['afb'])
 _B['a'].use(1);_pB['dir'].value=(1,0);_full(_pB,_B['bfb']);_B['b'].use(1);_pB['dir'].value=(0,1);_full(_pB,_B['afb']);_B['a'].use(1)
 ctx.enable(moderngl.DEPTH_TEST)
 if wet:_B['zfb'].use();_draw(_pZ,wet)
 ctx.disable(moderngl.DEPTH_TEST);_full(_pK,_B['fb']);ctx.enable(moderngl.DEPTH_TEST)
 ctx.depth_func='<=';_mir.use(3);_B['fb'].use();_draw(_pM,solid+wet,see)      # every pixel is painted once: depth is already known
 if fog:_veil(lambda:_draw(_pM,[(3,fog)]));fog.release()
 ctx.depth_func='<'
 for _,a in _actor:a.release()
 _actor.clear();w,h=_B['size']
 ctx.disable(moderngl.DEPTH_TEST);G=_B['g'];F=_B['gfb'];ctx.clear_samplers(6,8);_B['c'].use(6);_pD['cut'].value=.95;_full(_pD,F[0]);_pD['cut'].value=0.
 for i in range(1,len(G)):G[i-1].use(6);_full(_pD,F[i])
 ctx.enable(moderngl.BLEND);ctx.blend_func=moderngl.ONE,moderngl.ONE                     # wide glow and tight glow added up
 for i in range(len(G)-1,0,-1):G[i].use(6);_full(_pU,F[i-1])
 ctx.disable(moderngl.BLEND);_B['c'].use(6);G[0].use(7);_full(_pE,_B['ofb'])
 return Image.frombytes('RGB',(w,h),_B['ofb'].read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def film(frame,seconds,out='frames',fps=FPS,start=0.,jobs=None):
 """render frame(t) for a whole shot into out/f000.jpg ... The script starts itself a few times, all copies share the frames.
 TF_DRAFT=1 python script.py = quick look: half size, every second picture, same length"""
 n=int(round(seconds*fps));part=os.environ.get('TF_PART');step=2 if DRAFT else 1;os.makedirs(out,exist_ok=True)
 def go(i):
  q=frame(start+i/fps)
  for k in range(i,min(i+step,n)):q.save(f'{out}/f{k:03d}.jpg',quality=96)      # a draft shows every picture twice: same length, half the work
 def work():
  for i in range(0,n,step):                                       # each copy takes the next free frame, a slow one holds nobody up
   try:os.close(os.open(f'{out}/{i:03d}.taken',os.O_CREAT|os.O_EXCL))
   except FileExistsError:continue
   go(i)
 if part:work();sys.exit()
 cpu=os.cpu_count() or 2
 try:free=int([l for l in open('/proc/meminfo') if l.startswith('MemAvailable')][0].split()[1])/1e6
 except Exception:free=4.
 jobs=jobs or max(1,min(cpu,1+int(free/.7)))                      # a copy needs about 0.5 GB
 if jobs==1 or n<12*step:
  for i in range(0,n,step):go(i)
  return
 for f in os.listdir(out):
  if f[:1]=='f' and f.endswith('.jpg') or f.endswith('.taken'):os.remove(os.path.join(out,f))
 s=_time.time();P=[subprocess.Popen([sys.executable]+sys.argv,env=dict(os.environ,TF_PART=f'{i}/{jobs}',LP_NUM_THREADS=str(max(1,round(cpu/jobs)))),preexec_fn=lambda:os.nice(10)) for i in range(1,jobs)]
 try:work();bad=[p.wait() for p in P]                             # this one is ready already: it starts while the others still load
 finally:
  for p in P:
   if p.poll() is None:p.kill();p.wait()
  for f in os.listdir(out):
   if f.endswith('.taken'):os.remove(os.path.join(out,f))
 miss=[i for i in range(n) if not os.path.exists(f'{out}/f{i:03d}.jpg')]
 if any(bad) or miss:raise RuntimeError(f'film: {len(miss)} frames missing, exit codes {bad}')
 print('%d frames in %.0f s, %.2f s per frame, %d jobs'%(n,_time.time()-s,(_time.time()-s)/n,jobs),flush=True)
