"""Plain grey turntable for checking a character: soft key + rim light, shadows, contact shade. CPU (llvmpipe)."""
import os
os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1')
import numpy as np,moderngl
from PIL import Image
from math import radians,sin,cos
_c=None
VS='''#version 330
uniform mat4 M,LM;in vec3 p,n,c;in float k;out vec3 P,N,C;out vec4 L;flat out float K;
void main(){P=p;N=n;C=c;K=k;L=LM*vec4(p,1);gl_Position=M*vec4(p,1);}'''
FS='''#version 330
uniform vec3 eye,key,rim;uniform sampler2D sh,sg;uniform mat4 GM;uniform vec3 gold;uniform int pass_;in vec3 P,N,C;in vec4 L;flat in float K;layout(location=0) out vec4 o;layout(location=1) out vec4 g;
vec3 env(vec3 r){float s=smoothstep(-.2,1.,r.y);vec3 c=mix(vec3(.10,.10,.105),vec3(.55,.57,.60),s);
 c+=vec3(1.05,1.02,.96)*smoothstep(.80,.97,dot(r,normalize(key+vec3(-.1,.1,.2))));c+=vec3(.75,.78,.82)*smoothstep(.80,.95,dot(r,rim));
 c+=vec3(.5)*smoothstep(.12,.0,abs(r.x-.75))*smoothstep(-.3,.2,r.y);return c;}
float shad(vec3 n){vec3 q=L.xyz*.5+.5;if(any(lessThan(q,vec3(.01)))||any(greaterThan(q,vec3(.99))))return 1.;float b=.0010+.0022*(1.-max(dot(n,key),0.)),s=0.;for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++)s+=step(q.z-b,texture(sh,q.xy+vec2(i,j)*1.3/3072.).r);return s/25.;}
// warm light from high behind: touches only the edges it can really reach
float warm(vec3 n,float nv){float d=smoothstep(.25,.60,dot(n,gold))*smoothstep(.72,.40,nv)*smoothstep(.95,1.35,P.y);if(K==2.){vec3 f=normalize(cross(dFdx(P),dFdy(P)));d=smoothstep(.45,.75,dot(n,gold))*smoothstep(.12,.42,dot(f,gold))*smoothstep(1.55,1.72,P.y);}if(d<=0.)return 0.;vec3 q=(GM*vec4(P+n*.006,1)).xyz*.5+.5;float s=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)s+=step(q.z-.0022,texture(sg,q.xy+vec2(i,j)*1.2/3072.).r);return d*s/9.;}
void main(){if(pass_==1){o=vec4(1);return;}
 vec3 n=normalize(N),v=normalize(eye-P);if(!gl_FrontFacing&&dot(n,v)<0.)n=-n;if(dot(n,v)<0.)n=normalize(n-v*dot(n,v)*1.02);
 float s=shad(n),d=max(dot(n,key),0.),nv=max(dot(n,v),.02);vec3 h=normalize(key+v),r=reflect(-v,n);
 float w=max(dot(n,rim),0.);vec3 amb=mix(vec3(.30,.29,.28),vec3(.62,.65,.70),n.y*.5+.5);
 vec3 c=C*(amb*.62+vec3(1.62,1.56,1.46)*d*s+vec3(.80,.84,.90)*w*w*.6);
 float metal=(K==1.||K==4.)?1.:0.,f=pow(1.-nv,5.);
 if(metal>.5){vec3 F=K==4.?vec3(.95,.64,.25):C*1.7+.05;F=mix(F,vec3(.7),f*.6);float sp=pow(max(dot(n,h),0.),K==4.?60.:38.);
  c=c*.62+F*env(r)*(.20+.20*s)+F*sp*1.5*s;}
 else if(K==0.){float sp=pow(max(dot(n,h),0.),22.);c+=vec3(.16)*sp*s+vec3(.05,.052,.056)*env(r)*(.4+f*3.);}
 else if(K==3.)c+=C*pow(1.-nv,3.)*.6;
 else if(K==2.)c+=C*(.35*pow(1.-nv,2.)+.25*s);
 if(K<4.5){float g_=warm(n,nv);c+=g_*(C*vec3(3.4,1.95,.62)+vec3(.42,.21,.045)*(metal>.5?1.3:K==3.?.25:.5));}
 if(K==5.)c=mix(c,vec3(.27,.27,.275),smoothstep(.5,2.4,length(P.xz)));
 o=vec4(c,1);g=vec4(K==5.?n*(.5-.4*smoothstep(.45,1.0,length(P.xz))):n,(K==5.&&length(P.xz)>1.1?-1.:1.)*length(eye-P));}'''
PV='#version 330\nin vec2 a;out vec2 u;void main(){u=a*.5+.5;gl_Position=vec4(a,0,1);}'
PF='''#version 330
uniform sampler2D ci,gi;uniform vec2 px;uniform float foc;in vec2 u;out vec4 o;
float R(vec2 p){return fract(sin(dot(p,vec2(12.99,78.23)))*43758.5);}
void main(){vec4 g=texture(gi,u);vec3 c=texture(ci,u).rgb;
 if(g.w>0.){float a=0.,t=0.;float ph=R(gl_FragCoord.xy)*6.28;for(int k=0;k<28;k++){float f=(k+.5)/28.,an=ph+k*2.4;float rad=mix(.012,.16,f*f)*foc/g.w;
   vec2 q=u+vec2(cos(an),sin(an))*rad*vec2(px.x/px.y,1.);vec4 h=abs(texture(gi,q));if(h.w<=0.){t+=1.;continue;}float dz=g.w-h.w;float w=smoothstep(.30,.05,dz);a+=smoothstep(.002,.02+.05*f,dz)*w;t+=1.;}
  float ao=1.-a/t;float ln=length(g.xyz);if(ln<.6)ao=mix(1.,ao,clamp((ln-.1)/.4,0.,1.));c*=mix(.18,1.,pow(clamp(ao*1.12,0.,1.),1.5));
  float e=0.;for(int k=0;k<4;k++){vec2 q=u+vec2(k==0?1:k==1?-1:0,k==2?1:k==3?-1:0)*px*1.6;vec4 h=abs(texture(gi,q));float dz=(h.w<=0.?9.:h.w)-g.w;e=max(e,smoothstep(.025,.07,dz));}
  c*=1.-.62*e;}
 c=c*1.02;c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);o=vec4(pow(c,vec3(1./2.2)),1);}'''
def _look(e,t,u=(0,1,0)):
 f=np.subtract(t,e).astype(float);f/=np.linalg.norm(f);r=np.cross(f,u);r/=np.linalg.norm(r);v=np.cross(r,f);M=np.eye(4);M[0,:3]=r;M[1,:3]=v;M[2,:3]=-f;M[:3,3]=-M[:3,:3]@np.asarray(e,float);return M
def _persp(foc,asp,n=.3,f=30.):return np.array([[foc/asp,0,0,0],[0,foc,0,0],[0,0,(f+n)/(n-f),2*f*n/(n-f)],[0,0,-1,0]])
class Studio:
 def __init__(s,W=900,H=1100,ss=2):
  global _c
  _c=_c or moderngl.create_standalone_context(backend='egl');c=s.c=_c;s.W,s.H,s.ss=W,H,ss;w,h=W*ss,H*ss
  s.p=c.program(vertex_shader=VS,fragment_shader=FS);s.q=c.program(vertex_shader=PV,fragment_shader=PF)
  s.ct,s.gt=c.texture((w,h),4,dtype='f2'),c.texture((w,h),4,dtype='f4');s.fb=c.framebuffer([s.ct,s.gt],c.depth_renderbuffer((w,h)))
  s.sd=c.depth_texture((3072,3072));s.sd.compare_func='';s.gd=c.depth_texture((3072,3072));s.gd.compare_func='';s.gf=c.framebuffer(depth_attachment=s.gd);s.sf=c.framebuffer(depth_attachment=s.sd);s.of=c.simple_framebuffer((w,h),3)
  s.qv=c.vertex_array(s.q,[(c.buffer(np.array([-1,-1,3,-1,-1,3],'f4').tobytes()),'2f','a')])
 def shot(s,V,N,C,K,az=0,el=4,dist=7.2,target=(0,1.12,0),foc=4.6,floor=True):
  c=s.c;V=np.asarray(V,'f4')
  if floor:
   q=np.array([[-9,0,-9],[-9,0,9],[9,0,9],[-9,0,-9],[9,0,9],[9,0,-9]],'f4')
   V=np.concatenate([V,q]);N=np.concatenate([N,np.tile([0,1,0],(6,1))]);C=np.concatenate([C,np.full((6,3),.30)]);K=np.concatenate([K,np.full(6,5.)])
  d=np.concatenate([V,N,C,np.asarray(K)[:,None]],1).astype('f4');b=c.buffer(d.tobytes());va=c.vertex_array(s.p,[(b,'3f 3f 3f 1f','p','n','c','k')])
  a=radians(az);e=radians(el);t=np.array(target,float);dr=np.array([sin(a)*cos(e),sin(e),cos(a)*cos(e)]);eye=t+dr*dist
  rt=np.cross([0,1,0],dr);rt/=np.linalg.norm(rt);key=-.55*rt+np.array([0,.80,0])+.72*np.array([sin(a),0,cos(a)]);key/=np.linalg.norm(key)
  rim=.75*rt+np.array([0,.55,0])-.75*np.array([sin(a),0,cos(a)]);rim/=np.linalg.norm(rim)
  LV=_look(t+key*6,t);O=np.diag([1/1.75,1/1.75,-1/5.,1.]);O[2,3]=-1.2;LM=O@LV;M=_persp(foc,s.W/s.H)@_look(eye,t)
  p=s.p;p['LM'].write(LM.T.astype('f4').tobytes());p['key'].value=tuple(key);p['rim'].value=tuple(rim);p['eye'].value=tuple(eye)
  c.enable(moderngl.DEPTH_TEST);c.disable(moderngl.CULL_FACE);s.sf.use();s.sf.clear(depth=1.);p['M'].write(LM.T.astype('f4').tobytes());p['pass_'].value=1;va.render(vertices=len(V)-(6 if floor else 0))
  gold=.22*rt+np.array([0,.80,0])-.55*np.array([sin(a),0,cos(a)]);gold/=np.linalg.norm(gold);GM=O@_look(t+gold*6,t);p['gold'].value=tuple(gold);p['GM'].write(GM.T.astype('f4').tobytes());s.gf.use();s.gf.clear(depth=1.);p['M'].write(GM.T.astype('f4').tobytes());va.render(vertices=len(V)-(6 if floor else 0));s.gd.use(2);p['sg'].value=2
  s.fb.use();s.fb.clear(0,0,0,0);s.ct.write(np.tile(np.array([.27,.27,.275,1],'f2'),(s.W*s.H*s.ss**2,1)).tobytes());s.sd.use(0);p['sh'].value=0;p['pass_'].value=0;p['M'].write(M.T.astype('f4').tobytes());va.render()
  c.disable(moderngl.DEPTH_TEST);s.of.use();s.ct.use(0);s.gt.use(1);s.q['ci'].value=0;s.q['gi'].value=1;s.q['px'].value=(1/(s.W*s.ss),1/(s.H*s.ss));s.q['foc'].value=foc/2;s.qv.render()
  im=Image.frombytes('RGB',s.of.size,s.of.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM);b.release();va.release()
  return im.resize((s.W,s.H),Image.LANCZOS)
