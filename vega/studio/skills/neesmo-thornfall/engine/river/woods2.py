import moderngl as gl,numpy as np,random,sys
from math import *
from PIL import Image,ImageFilter
from scipy.spatial.transform import Rotation
ctx=gl.create_standalone_context(backend='egl')
fb=ctx.framebuffer([ctx.texture((1440,600),4)],ctx.depth_renderbuffer((1440,600)));fb.use()
ctx.enable(gl.DEPTH_TEST)
prog=ctx.program(vertex_shader="""#version 330
uniform int passID;uniform mat3 sunMat;
uniform float time;uniform int moving;
in vec3 p,n,c;uniform vec3 eye,right,up,front;uniform float zoom;out vec3 P,N,C;
void main(){
vec3 q=p;
if(moving==0 && c.g>1.08*c.r && c.b<2.*c.g){ // leaves only, never the blue cord
 float w=sin(p.x*1.6+p.z-time*3.)+.5*sin(p.z*4.+time*5.);
 q.x+=w*(p.y>2.? .065:.045)*clamp((c.b-.015)*15.,0.,1.);
}vec3 v=(passID==2?vec3(q.x,.01-q.y,q.z):q)-eye;float d=dot(v,front);
gl_Position=vec4(1.67*zoom*dot(v,right),4.008*zoom*dot(v,up),d*1.001-.08,d);
if(passID==1) gl_Position=vec4(sunMat*(q-vec3(0,1,0)),1.);
if(passID==1 && (p.y>2.42||moving==2))gl_Position=vec4(3,3,3,1);P=q;N=n;C=c;
}""",fragment_shader="""#version 330
uniform vec4 rings[12];uniform float bar=-99.; in vec3 P,N,C;out vec4 color;uniform vec3 eye;uniform float light,time;
uniform sampler2D floorMap,grainMap,mirrorMap; uniform int moving;uniform sampler2DShadow depthTex;uniform mat3 sunMat;uniform int passID;uniform sampler2D depthRaw,aoMap;uniform int fx; // fx 1 = full light (forest.py), 0 = fast plain light
// soft shadows: find the average blocker, then widen the blur with its distance
float visibility(vec3 pos){
vec3 q=.5+.5*(sunMat*(pos-vec3(0,1,0)));
if(fx==0||passID==2)return texture(depthTex,q-vec3(0,0,.00013));
float a0=6.2832*fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
float bd=0.,bn=0.;
for(int i=0;i<12;i++){float r=sqrt((float(i)+.5)/12.)*.011,a=a0+2.39996*float(i);
 float z=textureLod(depthRaw,q.xy+r*vec2(cos(a),sin(a)),0.).r;if(z<q.z-.0004){bd+=z;bn+=1.;}}
if(bn<.5)return texture(depthTex,q-vec3(0,0,.00013));
float w=clamp((q.z-bd/bn)*80.*.075/16.,.0007,.011),s=0.;
for(int i=0;i<24;i++){float r=sqrt((float(i)+.5)/24.)*w,a=a0+2.39996*float(i);
 s+=texture(depthTex,vec3(q.xy+r*vec2(cos(a),sin(a)),q.z-.00013-r*.10));}
return s/24.;}
// light net on the stream bed
float caustic(vec2 p){
vec2 i=p;float c=1.,t0=time*.7;
for(int n=0;n<4;n++){float t=t0*(1.-3.5/float(n+1));
 i=p+vec2(cos(t-i.x)+sin(t+i.y),sin(t-i.y)+cos(t+i.x));
 c+=1./length(vec2(p.x/(sin(i.x+t)/.005),p.y/(cos(i.y+t)/.005)));}
c=1.17-pow(c/4.,1.4);return clamp(pow(abs(c),8.),0.,1.);}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
float hash(vec2 p){return fract(sin(dot(p,vec2(23.74,86.5)))*4231.);}
float canopy(vec3 p){
vec2 uv=p.xz+p.y*vec2(.727,.485)+vec2(.135*sin(time*1.7+p.z),.018*cos(time));
vec4 n=textureLod(grainMap,uv*.084,0.);
float open_=smoothstep(.605,.651,n.a*.71+n.b*.29+.04*sin(uv.x*3.));
if(bar>-90.)open_=max(open_,.95*smoothstep(.34,.12,abs(uv.x*.35+uv.y-bar))); // clip 4: one bar of sun crossing the ford
return open_;}
void main(){
if(passID==1||passID==3){color=vec4(0);return;}
if(passID==2 && P.y<.016)discard; vec3 v=P-eye;float d=length(v);vec3 ray=v/d;
vec3 normal=faceforward(normalize(N),ray,normalize(N));
vec3 key=normalize(vec3(-.72,.99,-.48));
vec3 gold=vec3(1.,.79,.43);
float edge=pow(1.-abs(dot(normal,ray)),2.8);
float shade=visibility(P+normal*.012);
float a=max(0.,dot(normal,key));float b=max(0.,dot(normal,normalize(vec3(.4,.6,.7))));
float leaf=canopy(P);
vec3 al=C;
if(moving==0){
 vec4 n=texture(grainMap,P.xz*.19+P.y*vec2(.01,.063));
 al*=.64+.85*n.a+.06*n.r;
 if(false) al=mix(vec3(.23,.135,.079),vec3(.16,.29,.059),smoothstep(.2,1.3,abs(P.z)+n.a-.42))*(.32+n.b*.81+n.r*.45);
}
if(moving==0 && P.y<.07)al*=.65;
float ao=(fx==1&&passID==0&&moving!=2)?texelFetch(aoMap,ivec2(gl_FragCoord.xy),0).r:1.;
vec3 occ=pow(vec3(ao),vec3(1.,1.08,1.12));
vec3 col=al*((vec3(.22,.38,.48)+b*vec3(.52,.46,.32))*occ+shade*(.24+leaf*2.85)*gold*(a+.19)*mix(1.,ao,.45));
if(fx==1&&moving==0){
 // light through leaves and grass, and a warm edge on skin where light turns to shade
 float nk=dot(normal,key),toSun=pow(max(0.,dot(ray,key)),3.);
 if(C.g>1.08*C.r&&C.b<2.*C.g)col+=al*vec3(.95,1.15,.38)*(.5*max(0.,-nk)+.8*toSun)*(.35+1.5*leaf)*mix(.35,1.,shade)*ao;
 float skin=smoothstep(.45,.6,C.r)*step(C.b*1.15,C.g)*step(C.g*1.2,C.r)*step(.25,C.b)*smoothstep(.34,.44,1.-C.b/max(C.r,.01));
 col+=skin*al*vec3(.55,.15,.07)*smoothstep(-.45,.05,nk)*(1.-smoothstep(.05,.5,nk))*(.35+leaf)*ao;}
if(fx==1&&moving<2&&P.y>-.02&&P.y<1.2&&abs(P.x-.45*sin(P.z*1.25))<3.1)
 col+=al*gold*caustic(P.xz*2.6+P.y*vec2(1.7,2.3))*exp(-P.y*2.0)*(.9+1.6*leaf)*(1.-.6*max(0.,normal.y));
float rim=pow(max(0.,dot(normal,normalize(key-ray))),38.);
col+=gold*(edge*.31+rim*1.6)*shade*(.19+leaf)*(.32+a);
if(moving==1)col+=gold*rim*.53+vec3(.34,.48,.62)*edge*.42+pow(b,12.)*.16;
if(moving==2){
 vec2 uv=P.xz;vec2 st=uv*.29-vec2(.015,.16)*time;
 vec4 g=texture(grainMap,st);vec4 h=texture(grainMap,uv*.15+vec2(.04,-.055)*time);
 float wave=g.g*.5+h.b*.5-.5;
 float ring=0.;
 for(int i=0;i<12;i++){
 vec4 R=rings[i];float age=time-R.z;
 if(age<0.||R.w<=0.)continue;
 float dist=length(uv-R.xy);
 ring+=exp(-abs(dist-.05-age*.76)*37.)*max(0.,1.-age*.64/max(.3,R.w))*min(1.,R.w);}
 float shore=abs(P.x-.45*sin(P.z*1.25))+.28*(h.a-.5);
 float shallow=smoothstep(.35,2.24,shore);
 vec2 screen=gl_FragCoord.xy/vec2(1440,600);
 vec3 refl=texture(mirrorMap,screen+vec2(.015,.066)*(wave+ring*.38)).rgb;
 float fres=pow(1.-abs(ray.y),3.);
 col=mix(vec3(.026,.30,.32),vec3(.27,.65,.49),shallow)*(.76+leaf*.85*shade);
 if(fx==1)col+=vec3(.75,1.,.72)*caustic((P.xz+.05*wave)*2.6)*shallow*(.30+1.3*leaf*shade);
 col+=gold*(smoothstep(.76,.9,g.g)*.42+shallow*.19*pow(1.-abs(h.b-.5),18.))*leaf;
 col=mix(col,refl,.22+.51*fres);
 col+=vec3(.72,.93,.84)*(.65*ring+smoothstep(2.04,2.14,shore+wave*.42)*.59+smoothstep(.24,.34,wave)*leaf);
}
float mist=1.-exp(-.099*max(0.,d-3.));
col=mix(col,vec3(.26,.46,.43),mist);
float fog=0.;float reach=min(d,10.);
float jitter=0.5+0.84*(fract(0.75487766*gl_FragCoord.x+0.56984029*gl_FragCoord.y)-.5);
for(int j=0;j<40;j++)fog+=canopy(eye+ray*(reach*(float(j)+jitter)/40.));
col+=gold*fog*reach*.002555;
col+=light*vec3(.19,.084,.013);
if(C.r>2.)col=C.g>.6?vec3(1.7,1.5,.83):vec3(1.6,.58,.055);
col*=1.-.94*dot(gl_FragCoord.xy/vec2(1440,600)-.5,gl_FragCoord.xy/vec2(1440,600)-.5);
if(fx==1&&passID==0)col=pow(aces(pow(max(col,0.),vec3(2.2))*.80),vec3(1./2.2));
color=vec4(col,1.);
}""")
arr=np.array
depth=ctx.depth_texture((1024,1024));depth.repeat_x=depth.repeat_y=False
shadow=ctx.framebuffer(depth_attachment=depth)
sun=arr([-.72,.99,-.48]);sun/=np.linalg.norm(sun)
axis=np.cross([0,1,0],sun);axis/=np.linalg.norm(axis)
prog['sunMat'].write(arr([axis/8,np.cross(sun,axis)/8,-sun/40]).T.astype('f').tobytes())
rng=random.Random(44);r=rng.uniform
def unit(x):return x/np.linalg.norm(x)
extras=[]
texs=[]
def mesh(v,n,f,c):
 extras.append(np.hstack((v,n,c)).astype('f')[f])
faces=[]
def ring(pos,size,col,k=8,tip=1,angle=0,rot=None):
 a=np.arange(k)*2*pi/k+angle
 base=np.stack([np.cos(a)*size[0],np.zeros(k),np.sin(a)*size[2]],1)
 low=base-[0,size[1]/2,0];high=base*tip+[0,size[1]/2,0]
 if rot is not None: low=low@rot.T;high=high@rot.T
 low+=pos;high+=pos
 for a,b,c,d in zip(low,np.roll(low,-1,0),high,np.roll(high,-1,0)):
  faces.extend([(a,c,b,col),(b,c,d,col),(high[0],d,c,col),(low[0],a,b,col)])
def box(x,y,z,w,h,d,c,tilt=0):
 ring([x,y,z],[w*.7071,h,d*.7071],c,4,1,pi/4,Rotation.from_euler('z',tilt).as_matrix())
def limb(a,b,width,c,tip=.86):
 v=arr(b)-a
 axis=np.cross([0,1,0],v)
 rot=Rotation.from_rotvec(unit(axis)*acos(v[1]/np.linalg.norm(v))).as_matrix() if np.linalg.norm(axis)>0 else None
 ring((arr(a)+b)/2,[width,np.linalg.norm(v),width],c,8,tip,rot=rot)
def bake():
 a,b,c,colors=map(arr,zip(*faces));faces.clear()
 n=np.cross(b-a,c-a);n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
 verts=np.stack([a,b,c],1)
 normals=np.repeat(n[:,None,:],3,1)
 if len(verts)<70000:
  keys=np.ascontiguousarray(np.round(verts*50000).astype('i4')).reshape(-1,3).view('V12').ravel()
  _,idx=np.unique(keys,return_inverse=True)
  mean=np.stack([np.bincount(idx,weights=k) for k in normals.reshape(-1,3).T],1)
  mean/=np.maximum(1e-8,np.linalg.norm(mean,axis=1)[:,None])
  shared=mean[idx].reshape(normals.shape)
  normals=np.where((np.sum(normals*shared,2)>.35)[:,:,None],.94*shared+.06*normals,normals)
 data=np.concatenate([verts,normals,np.repeat(colors[:,None,:],3,1)],2)
 if extras:data=np.concatenate([data.astype('f'),*extras]);extras.clear()
 return ctx.simple_vertex_array(prog,ctx.buffer(data.astype('f4')), 'p','n','c')
wood=(.27,.19,.14);black=(.055,.065,.069);pine=(.055,.147,.128)
import numpy as np,ctypes
from math import *
A=np.array
def ease(t,a,b):
 v=min(1,max(0,(t-a)/(b-a)))
 return v*v*(3-2*v)
def pulse(t,a,pre=.25,post=.36):return ease(t,a-pre,a)*(1-ease(t,a,a+post))
def joint(a,b,pole,length):
 d=b-a
 axis=d/(np.linalg.norm(d)+1e-8)
 u=pole-np.dot(pole,axis)*axis
 return (a+b)/2+u/(np.linalg.norm(u)+1e-7)*sqrt(max(.001,length**2-np.dot(d,d)/4))
X,Y,Z=np.eye(3)
pink=(2,0,0);cyan=(0,0,2);gold=(4,0,0)
steel=(.18,.19,.23);ink=(.032,.034,.048)
box(0,-.05,0,36,.11,32,black)
box(0,2,-5,25,5,.25,ink)
box(12,2,0,.2,6,20,black)
for i in [-5,-2,2,5]:
 box(i,2,-4.5,.55,5,.6,black)
 box(i,1.9,-4.18,.027,3.8,.02,pink if i>0 else cyan)
for i in range(3):
 box(11.85,1.65,-2+i*1.7,.05,3.3,.032,pink)
for j in range(54):
 a=j*pi/27;b=a+pi/27
 limb([2.5+1.23*cos(a),1.81+1.23*sin(a),-4.1],[2.5+1.23*cos(b),1.81+1.23*sin(b),-4.1],.015,pink,1)
box(2,.52,-2.62,10,1,.97,ink)
box(2,1.055,-2.61,10,.065,1.08,steel)
box(2,.978,-2.12,10,.017,.026,cyan)
for i in range(54):
 x=r(-3,6.8);h=r(.15,.31)
 ring([x,1.08+h/2,-2.8],[.046,h,.046],pine,9)
 ring([x,1.11+h,-2.8],[.022,.088,.022],wood,9)
import haze as env
maps=env.materials(ctx,prog,[],[]);prog['depthRaw'].value=4;prog['aoMap'].value=5

prog['zoom'].value=1.
