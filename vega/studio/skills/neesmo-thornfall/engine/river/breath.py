"""A dragon's fire breath, worked out from t alone (any frame by itself, in any order).
 B=Breath(place, on, off)     place(t) -> (where the mouth is, which way it blows) in the world
 B.draw(t)                    each frame after the dragon, before shoot(): flames, smoke, embers and the light they throw
floor: height of the ground, None in the open air. Tongues leave the mouth thin and fast, are slowed by the air, swell, roll and rise."""
from light import *
import light as _l,particles as Q
from effects import BALL
RATE=520;V0=17.;TAU=.46;LIFE=1.02
def _ss(a,b,x):x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
class Breath:
 def __init__(s,place,on,off,floor=0.,seed=11,smoky=1.):
  s.on,s.off,s.floor,s.smoky=on,off,floor,smoky;T=np.arange(on-.8,off+.8,1/60.);g=[place(t) for t in T];s.T=T;s.P=arr([x[0] for x in g]);s.D=arr([x[1] for x in g])
  n=int((off-on)*RATE);r=np.random.default_rng(seed);s.te=on+(np.arange(n)+r.random(n))/RATE;s.q=r.random((n,8));m=int((off-on)*34);s.ts=on+(np.arange(m)+r.random(m))/34;s.qs=r.random((m,8));e=int((off-on)*70);s.tk=on+(np.arange(e)+r.random(e))/70;s.qe=r.random((e,8))
 def _at(s,A,t):return np.stack([np.interp(t,s.T,A[:,i]) for i in range(3)],-1)
 def power(s,t):return _ss(s.on,s.on+.16,t)*(1-_ss(s.off-.22,s.off,t))
 def _fly(s,te,a,q,wide=1.,tau=TAU,rise=1.1):
  """where a thing blown out at te is after a seconds, its direction and how far it went"""
  P,D=s._at(s.P,te),s._at(s.D,te);D/=np.linalg.norm(D,axis=1)[:,None];v=V0*(.80+.35*q[:,0])*(.55+.45*s.power(te));L=v*tau*(1-np.exp(-a/tau))
  X=np.cross(D,Y);X/=np.linalg.norm(X,axis=1)[:,None]+1e-9;U=np.cross(X,D);w=q[:,1]*6.283;rad=wide*(.035+.155*L)*np.sqrt(q[:,2]);wob=.030*L
  p=P+D*L[:,None]+X*(np.cos(w)*rad+wob*np.sin(te*9.+a*6))[:,None]+U*(np.sin(w)*rad+wob*np.sin(te*7.3+a*5+2))[:,None];p[:,1]+=rise*a**2*(.5+q[:,3])
  if s.floor is not None:                                         # it hits the ground: spreads out flat and rolls on
   h=p[:,1]-s.floor-.10;hit=np.maximum(0,-h);p[:,1]+=hit+.30*hit*q[:,4];o=D*[1,0,1];p+=o*(.35*hit)[:,None]+X*((q[:,5]-.5)*1.5*hit)[:,None]
  return p,D,L,np.sqrt(q[:,2])
 def draw(s,t):
  a=t-s.te;k=(a>0)&(a<LIFE*(.55+.45*s.q[:,6]));q=s.q[k];a=a[k]
  if len(a):
   p,D,L,edge=s._fly(s.te[k],a,q);u=a/(LIFE*(.55+.45*q[:,6]));S=(.036+.050*L)*(.45+1.0*q[:,4]**1.6)*np.minimum(1,(1-u)*1.9)**.7*(.4+.6*s.power(s.te[k]))
   heat=np.clip(1.10-.95*u-.38*edge*np.minimum(1,L/2.5)-.25*(q[:,5]-.5),0,1);c=np.stack([.55+.45*_ss(0,.35,heat),.055+.80*_ss(.10,1.,heat)**1.25,.012+.55*_ss(.55,1.05,heat)**1.6],1)
   st=1.55+2.0*np.exp(-a/.20);W=D+Y*(np.minimum(1.6,2.1*a)*(.4+q[:,3]))[:,None]+.5*(q[:,[5,6,7]]-.5);W/=np.linalg.norm(W,axis=1)[:,None];M=Q._spin(len(s.te),77,t,2.6)[k];B=np.einsum('nij,fkj->nfki',M,BALL*[1,.78,1.12]);al=np.einsum('nfki,ni->nfk',B,W);ax=W[:,None,None]*al[...,None];B=(B-ax)*(np.clip(.80-.62*al,.03,1.3)*(st**-.35)[:,None,None])[...,None]+ax*st[:,None,None,None]      # a tongue: round behind, pointed in front
   V=B*S[:,None,None,None]+p[:,None,None];m=V.shape[1];N=B.mean(2);N/=np.linalg.norm(N,axis=-1)[...,None]+1e-9
   f=1+.20*N[...,1]+.16*np.sin(N[...,0]*9+N[...,2]*7);C=np.clip(c[:,None]*f[...,None],0,1);G_=np.broadcast_to((1.2+4.6*heat**1.5)[:,None],f.shape);v=V.reshape(-1,3)
   mesh(v,np.repeat(N.reshape(-1,3),3,0),np.arange(len(v)).reshape(-1,3),np.repeat(glow(C.reshape(-1,3),G_.reshape(-1)),3,0))
  # smoke: born where the flames die
  a=t-s.ts-.42;k=(a>0)&(a<2.3);q=s.qs[k];a=a[k]
  if len(a):
   p,D,L,_=s._fly(s.ts[k],a+.42,q,1.15,TAU,0.);u=a/2.3;p[:,1]+=.75*a*(.6+.8*q[:,3]);S=(.24+.62*u**.6)*(.7+.6*q[:,4]);B=np.einsum('nij,fkj->nfki',Q._spin(len(s.ts),78,t,.5)[k],BALL*[1,.85,1.1])
   warm=np.exp(-a/.35)[:,None];Q._put(B*S[:,None,None,None]+p[:,None,None],(1-warm)*arr([.25,.24,.25])+warm*arr([.70,.27,.10]),.46*s.smoky*_ss(0,.18,u)*(1-u)**1.2,3,p)
  # sparks
  a=t-s.tk;life=.7+1.3*s.qe[:,6];k=(a>0)&(a<life);q=s.qe[k];a=a[k]
  if len(a):
   p,D,L,_=s._fly(s.tk[k],a,q,1.7,.55,.35);w=.10*a;p+=np.stack([w*np.sin(t*5+q[:,5]*6),0*w,w*np.cos(t*4.3+q[:,4]*6)],1);Q._glows(p,.017*(.5+.8*q[:,7])*np.minimum(1,(1-a/life[k])*2),(1.,.38,.08),5.)
  s.light(t)
 def light(s,t):
  P=s._at(s.P,arr([t]))[0];D=unit(s._at(s.D,arr([t]))[0]);g=_ss(s.on-.75,s.on,t)*(1-_ss(s.on,s.on+.1,t)) if t<s.on+.1 else 0
  if g>.02:lamp(P-D*.35,(1.,.40,.10),1.5*g,2.2,.6,size=.1)      # the throat starts to burn before the blast
  for d,q,r in ((.45,2.6,4.),(2.3,5.,8.),(4.8,6.,10.)):
   lag=-TAU*np.log(max(.05,1-d/(V0*TAU)));w=s.power(t-lag) if s.on<t-lag<s.off else max(0,1-(t-lag-s.off)/.35) if t-lag>=s.off and t-lag<s.off+.35 else 0
   if w>.02:
    x=s._at(s.P,arr([t-lag]))[0]+unit(s._at(s.D,arr([t-lag]))[0])*d
    if s.floor is not None:x[1]=max(x[1],s.floor+.45)
    lamp(x,(1.,.50,.16),q*w,r,.7,size=.3)
