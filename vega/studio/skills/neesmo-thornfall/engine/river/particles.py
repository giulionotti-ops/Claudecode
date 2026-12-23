"""PARTICLES: weather, fire, smoke and drifting things. Every one is worked out from t alone, so any frame can be rendered by itself, in any order.
Call them each frame after the characters and before shoot():

 import particles as Q
 Q.snow(t);  Q.rain(t);  Q.leaves(t);  Q.pollen(t)       fill a box round `centre` (give it the camera target when the camera travels)
 Q.embers(t,[x,y,z]);  Q.fire(t,[x,y,z],.5);  Q.smoke(t,[x,y,z]);  Q.steam(t,...)
 Q.campfire(t,[x,y,z],.5)                               fire + embers + smoke for build.firewood (stay-lamp: Q.firelight(pos) once in the set)
 Q.mist(t)                                              low fog banks that drift and melt into whatever stands in them
wind = metres per second (x,z). amount = 1 normal. For rain: look(...,wet=.8); for lying snow: look('winter',snow=.8).
Splashes, footstep dust and hits are in effects.py."""
from light import *
import light as _l
from effects import BIT,BALL
_R={}
def _rand(n,k,seed):
 if (n,k,seed) not in _R:_R[n,k,seed]=np.random.default_rng([seed,n,k]).random((n,k))
 return _R[n,k,seed]
def _box(n,seed,centre,size,shift):
 """n points in a box that keeps them inside when they move by shift: they come back in on the other side"""
 q=_rand(n,3,seed);s=arr(size,float);lo=arr(centre,float)-s/2;return lo+(q*s+shift-lo)%s,q
def _fade(P,centre,size):
 """0 at the walls of the box, so nothing pops in or out"""
 d=1-np.abs((P-arr(centre,float))/(arr(size,float)/2));return np.clip(d.min(1)*7,0,1)
def _put(V,c,a,kind,centre=None):
 """V (n,m,3,3): m facets each. c (n,3) or one, a (n,)"""
 n,m=V.shape[:2];k=np.asarray(a)>.004;V=V[k]
 if not len(V):return
 c=np.broadcast_to(np.asarray(c,float),(n,3))[k];a=np.broadcast_to(np.asarray(a,float),(n,))[k]
 N=np.cross(V[:,:,1]-V[:,:,0],V[:,:,2]-V[:,:,0]) if centre is None else None
 if N is not None:N=N/np.maximum(1e-12,np.linalg.norm(N,axis=-1))[...,None];N=np.repeat(N[:,:,None],3,2)
 else:N=V-np.asarray(centre)[k][:,None,None];N=N/np.maximum(1e-9,np.linalg.norm(N,axis=-1))[...,None]
 _l.soft(V.reshape(-1,3),N.reshape(-1,3),np.repeat(a,m*3)[:,None],np.repeat(c,m*3,0),kind=kind)
def _spin(n,seed,t,speed):
 q=_rand(n,4,seed+50);ax=q[:,:3]-.5;ax/=np.linalg.norm(ax,axis=1)[:,None]+1e-9;return Rotation.from_rotvec(ax*(q[:,3]*6+t*speed*(.5+q[:,3]))[:,None]).as_matrix()
def _bits(P,S,c,a,M=None,flat=(1,1,1)):
 V=np.broadcast_to(BIT*arr(flat,float),(len(P),8,3,3))*np.broadcast_to(S,(len(P),))[:,None,None,None]
 if M is not None:V=np.einsum('nij,nfkj->nfki',M,V)
 _put(V+P[:,None,None],c,a,2)
def _glows(P,S,c,strength):
 """small shining facets, solid, with bloom round them"""
 V=(BIT[None]*np.broadcast_to(S,(len(P),))[:,None,None,None]+P[:,None,None]).reshape(-1,3);n=np.tile(np.repeat(unit(arr([0,1.,.3]))[None],24,0),(len(P),1))
 mesh(V,n,np.arange(len(V)).reshape(-1,3),np.repeat(glow(np.broadcast_to(np.asarray(c,float),(len(P),3)),strength),24,0))
# ---- weather
def snow(t,amount=1.,centre=(0,2,0),size=(15,6.5,13),wind=(.35,.1),flake=.016,seed=1):
 n=int(1500*amount);q=_rand(n,3,seed+9);sh=np.stack([wind[0]*t*(.7+.6*q[:,0])+.22*np.sin(t*(.8+q[:,1])+q[:,2]*6.3),-t*(.65+.55*q[:,1]),wind[1]*t+.22*np.cos(t*(.7+q[:,2])+q[:,0]*6.3)],1)
 P,_=_box(n,seed,centre,size,sh);_bits(P,flake*(.55+.9*q[:,2]),(.93,.96,1.),.92*_fade(P,centre,size),_spin(n,seed,t,1.5),(1,.55,1))
def rain(t,amount=1.,centre=(0,2.2,0),size=(13,6.5,11),wind=(.9,.2),seed=2,ground=None,splashes=True):
 """streaks, and little crowns where drops land. ground=function (x,z)->y, else the set's own"""
 n=int(1300*amount);q=_rand(n,3,seed+9);v=8.5+2*q[:,1];d=np.stack([np.full(n,wind[0]),-v,np.full(n,wind[1])],1);P,_=_box(n,seed,centre,size,d*t);L=d*(.030+.016*q[:,:1]);w=.0022+.0018*q[:,2];C=[]
 for k in range(3):a=k*2*pi/3;C.append(np.stack([np.cos(a)*w,0*w,np.sin(a)*w],1))
 C=np.stack(C,1);B=P[:,None]+C;T=B-L[:,None];F=[]
 for k in range(3):j=(k+1)%3;F+=[np.stack([B[:,k],T[:,k],T[:,j]],1),np.stack([B[:,k],T[:,j],B[:,j]],1)]
 _put(np.stack(F,1),(.72,.80,.88),.34*_fade(P,centre,size),2)
 if splashes:
  g=ground or _l.land or (lambda x,z:0.);m=int(210*amount);r0=_rand(m,2,seed+20);T0=.34;ph=t/T0+r0[:,0];i=np.floor(ph).astype(int);u=ph-i;h=np.modf(np.abs(np.sin(i[:,None]*[12.99,78.23]+r0*[391.,167.]))*43758.5)[0]
  X_=centre[0]+(h[:,0]-.5)*size[0]*.9;Z_=centre[2]+(h[:,1]-.5)*size[2]*.9;G_=arr([max(g(x,z),0. if _l.LOOK.get('river') else -9) for x,z in zip(X_,Z_)]);D=[]
  for k in range(4):a=k*pi/2+r0[:,1]*6;D.append(np.stack([X_+np.cos(a)*u*.055,G_+.006+.20*u*(1-u)*(.6+.5*r0[:,0]),Z_+np.sin(a)*u*.055],1))
  _bits(np.concatenate(D),np.tile(.0085*(1-u*.6),4),(.80,.87,.93),np.tile(.75*(1-u),4))
def leaves(t,amount=1.,centre=(0,1.8,0),size=(12,4.5,10),wind=(.7,.15),colours=((.72,.32,.07),(.80,.52,.10),(.55,.16,.06)),seed=3,leaf=.035):
 """falling autumn leaves (green ones: give other colours)"""
 n=int(90*amount);q=_rand(n,3,seed+9);s=np.sin(t*(1.6+q[:,0])+q[:,2]*6.3);sh=np.stack([wind[0]*t*(.6+.8*q[:,1])+.35*s,-t*(.42+.3*q[:,2])+.10*np.cos(2*t*(1.6+q[:,0])),wind[1]*t+.25*np.cos(t*(1.2+q[:,1]))],1)
 P,_=_box(n,seed,centre,size,sh);F=arr([[(-1.2,0,0),(0,.12,.55),(1.3,0,0)],[(-1.2,0,0),(1.3,0,0),(0,.12,-.55)]]);V=np.einsum('nij,fkj->nfki',_spin(n,seed,t,2.4),F)*(leaf*(.7+.6*q[:,0]))[:,None,None,None];c=arr(colours,float)[(q[:,1]*len(colours)).astype(int)]*(.75+.5*q[:,2:])
 _put(V+P[:,None,None],c,_fade(P,centre,size),2)
def pollen(t,amount=1.,centre=(0,1.4,0),size=(9,3,7),colour=(1.,.86,.52),strength=1.2,seed=4,speck=.0045):
 """slow bright specks in the air: pollen, magic dust, fireflies (few, strength 4, blink)"""
 n=int(150*amount);q=_rand(n,3,seed+9);sh=np.stack([.10*t+.30*np.sin(t*(.3+.4*q[:,0])+q[:,1]*6.3),.16*np.sin(t*(.4+.3*q[:,1])+q[:,2]*6.3)+.02*t,.30*np.cos(t*(.25+.4*q[:,2])+q[:,0]*6.3)],1);P,_=_box(n,seed,centre,size,sh)
 b=(.35+.65*np.sin(t*(.8+q[:,1])+q[:,0]*6.3)**2)*_fade(P,centre,size);k=b>.05;_glows(P[k],speck*(.6+.8*q[k,2])*b[k]**.5,colour,strength)
def fireflies(t,amount=1.,centre=(0,1.,0),size=(10,1.8,8),seed=5):
 pollen(t,.22*amount,centre,size,(.75,1.,.25),5.,seed,.010)
# ---- fire and air
def embers(t,pos,amount=1.,height=2.2,spread=.22,wind=(.18,0),seed=6):
 n=int(46*amount);q=_rand(n,3,seed+9);T0=1.5+1.6*q[:,0];ph=t/T0+q[:,1];u=ph%1;k=np.floor(ph);a=q[:,2]*6.3+k*2.4;w=.10+.16*u
 P=arr(pos,float)+np.stack([np.cos(a)*spread*(.4+u)+w*np.sin(t*3+a)*.7+wind[0]*u*T0,height*u**.85*(.55+.45*q[:,2]),np.sin(a)*spread*(.4+u)+w*np.cos(t*2.6+a*2)*.7+wind[1]*u*T0],1);s=(1-u)**.6*np.minimum(1,u*12);_glows(P,.0085*(.55+.7*q[:,0])*s,(1.,.36,.07),4.5)
def fire(t,pos,size=.5,seed=7):
 """faceted flames: tongues that rise, bend and tear off. size = height of the fire. Bring light with firelight()"""
 pos=arr(pos,float);n=15;q=_rand(n,4,seed)
 for i in range(n):
  T0=.42+.30*q[i,0];ph=t/T0+q[i,1];u=ph%1;k=int(ph);a=2.4*i+k*1.7;x=.30*size*(1-.55*u)*(.25+.75*q[i,2]);p=pos+[cos(a)*x,size*(.02+.80*u*(1-.45*q[i,2])),sin(a)*x];s=size*.21*sin(pi*min(1,.16+.84*u))**.8*(1.1-.5*u)*(1.15-.5*q[i,2])
  if s<.004:continue
  sw=size*.10*u;p=p+[sw*sin(t*7+i),0,sw*cos(t*6+2*i)];hot=(1-u)*(1-.55*q[i,2]);c=arr([1.,.20+.52*hot,.03+.16*hot**2]);ring(p,[s,s*(1.5+1.3*u),s],glow(c,1.6+3.2*hot),5,.18,i,Rotation.from_euler('y',t*2+i).as_matrix())
def firelight(pos,strength=3.6,colour=(1.,.50,.17)):
 """call once while building the set: the light of a campfire"""
 lamp(arr(pos,float)+[0,.45,0],colour,strength,flicker=1.,stay=True,size=.2)
def smoke(t,pos,amount=1.,height=3.,size=.5,wind=(.25,.05),colour=(.36,.36,.38),seed=8,alpha=.16,rise=.75):
 n=int(16*max(.3,amount));q=_rand(n,4,seed);T0=height/rise;ph=t/T0+(np.arange(n)+.5*q[:,0])/n;u=ph%1;a=q[:,1]*6.3+np.floor(ph)*2.4
 P=arr(pos,float)+np.stack([wind[0]*T0*u**1.4+np.cos(a)*size*.35*u+.10*np.sin(t*1.1+a)*u,height*u,wind[1]*T0*u**1.4+np.sin(a)*size*.35*u],1);S=size*(.16+.72*u)*(.75+.5*q[:,2]);M=_spin(n,seed,t,.35)
 V=np.einsum('nij,fkj->nfki',M,BALL*[1,.85,1.1])*S[:,None,None,None]+P[:,None,None];_put(V,arr(colour)*(.85+.3*q[:,3:]),alpha*amount**.5*np.minimum(1,u*7)*(1-u)**1.1,3,P)
def steam(t,pos,height=1.1,size=.22,**k):smoke(t,pos,k.pop('amount',.8),height,size,colour=k.pop('colour',(.86,.89,.92)),alpha=k.pop('alpha',.13),**k)
def campfire(t,pos,size=.5,smoky=1.):
 pos=arr(pos,float);fire(t,pos+[0,size*.12,0],size*1.25);embers(t,pos+[0,size*.5,0],height=2.*max(.6,size*2),spread=size*.35)
 if smoky:smoke(t,pos+[0,size*1.4,0],smoky,size=size*1.1)
def mist(t,amount=1.,centre=(0,.25,0),size=(16,.5,12),drift=(.22,.04),colour=None,seed=9,alpha=.10):
 """flat fog banks near the ground. colour: the mist colour of the look"""
 n=int(26*amount);sh=np.stack([np.full(n,drift[0]*t),0.*np.arange(n),np.full(n,drift[1]*t)],1);P,q=_box(n,seed,centre,size,sh);S=1.1+1.3*q[:,0];c=arr(_l.LOOK['mistcol'] if colour is None else colour,float);V=BALL[None]*S[:,None,None,None]*[1.6,.20,1.1]+P[:,None,None]
 _put(V,.45*c+.45*c.mean(),alpha*_fade(P,centre,[size[0],99,size[2]]),3,P-[0,.6,0])
