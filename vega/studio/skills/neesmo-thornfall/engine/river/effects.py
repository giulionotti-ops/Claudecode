"""SPLASHES, WAVES AND DUST. Every effect is worked out from its start time, so any frame can be rendered alone and in any order.

 import effects as E
 rings=E.steps('orc_warrior','run',t,start,f)      every footfall of a character: splash and waves in water, dust and pebbles on the ground.
                                                   Same name, action, t, start and phase as the character. start = where he is at t=0
                                                   (walk and run move by themselves at L.speed; a leap or a clip stays at start).
                                                   where=lambda t:[x,y,z] for any other path. dust=0..2: 0 wet ground, 1 forest path, 2 very dry road
 rings+=E.hit(t,t0,[x,y,z],s,f)                    one hit at time t0: s .3 a step, .6 a running step, 2 a heavy landing. f = direction it is thrown in
 shoot(t,eye,target,zoom,rings)                    give the rings to shoot, they are the waves
steps() and hit() pick water or dust from the ground at that spot. splash() and dust_hit() force one of them.
Works on every set. A new set tells the effects about its ground: light.land=ground (function x,z -> y; below 0 = water) and, if you like,
light.dry=lambda x,z:(how dusty 0-2, dust colour). Without them: flat dusty ground at y=0.
"""
import light as _f
from light import *
import characters as L
from functools import lru_cache
G=9.81
WATER=arr([.80,.86,.90]);DUST=arr([.60,.47,.33]);GRASS=arr([.50,.45,.30])
def _ball():
 """round low-poly ball, 80 facets"""
 g=(1+5**.5)/2;v=[unit(arr(p,float)) for p in ((-1,g,0),(1,g,0),(-1,-g,0),(1,-g,0),(0,-1,g),(0,1,g),(0,-1,-g),(0,1,-g),(g,0,-1),(g,0,1),(-g,0,-1),(-g,0,1))]
 F=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
 T=[]
 for a,b,c in F:
  a,b,c=v[a],v[b],v[c];d,e,h=unit(a+b),unit(b+c),unit(c+a);T+=[(a,d,h),(d,b,e),(h,e,c),(d,e,h)]
 return arr(T)
BALL=_ball();BIT=arr([[(1,0,0),(0,1,0),(0,0,1)],[(0,1,0),(-1,0,0),(0,0,1)],[(-1,0,0),(0,-1,0),(0,0,1)],[(0,-1,0),(1,0,0),(0,0,1)],[(0,1,0),(1,0,0),(0,0,-1)],[(-1,0,0),(0,1,0),(0,0,-1)],[(0,-1,0),(-1,0,0),(0,0,-1)],[(1,0,0),(0,-1,0),(0,0,-1)]],float)
def _rng(t0,x,z,k=0):return np.random.default_rng([int(abs(t0)*1000),int(abs(x)*1000),int(abs(z)*1000),k])
def _solid(P,S,col,axis=None):
 """small solid facets at P. axis = stretch along this vector (its length is the stretch)"""
 if not len(P):return
 S=np.broadcast_to(np.asarray(S,float),(len(P),));v=BIT[None]*S[:,None,None,None]
 if axis is not None:
  n=np.linalg.norm(axis,axis=1)[:,None]+1e-9;d=axis/n;v=v+(v@d[:,None,:,None])*d[:,None,None,:]*np.minimum(n,3.)[:,:,None,None]
 v=(v+P[:,None,None,:]).reshape(-1,3,3);n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
 c=np.repeat(np.broadcast_to(col,(len(P),3)),len(BIT)*3,0);mesh(v.reshape(-1,3),np.repeat(n,3,0),np.arange(len(v)*3).reshape(-1,3),c)
def _puffs(P,S,A,col,rg):
 """see-through faceted balls"""
 if not len(P):return
 for p,s,a in zip(P,S,A):
  if a<.004:rg.random(7);continue
  M=Rotation.from_rotvec(rg.random(3)*6).as_matrix();q=.8+.4*rg.random(3);v=(BALL*q)@M.T*s;n=(BALL/q)@M.T;n/=np.linalg.norm(n,axis=2)[:,:,None]
  _f.soft((v+p).reshape(-1,3),n.reshape(-1,3),np.full((len(v)*3,1),a),np.broadcast_to(col*(.93+.14*rg.random()),(len(v)*3,3)))
def splash(t,t0,x,z,s=.6,f=None):
 """water thrown up at (x,z). Returns the waves"""
 a=t-t0
 if a<0 or a>4.5:return []
 rg=_rng(t0,x,z);f=np.zeros(3) if f is None else arr(f,float);v=3.5*sqrt(s);rings=[(x,z,t0,min(3.,s*1.25))]
 if s>1:rings+=[(x,z,t0+.16,s*.55),(x,z,t0+.36,s*.4)]
 # drops: thrown out and up, fall back on a true arc
 n=int(30+190*s);th=rg.random(n)*2*pi;up=v*(.35+.65*rg.random(n)**1.6);out=v*(.12+.38*rg.random(n));d=np.stack([np.cos(th),0*th,np.sin(th)],1)
 V=d*out[:,None]+up[:,None]*Y+f*v*.22*rg.random(n)[:,None];b=a-rg.random(n)*.07*min(2,1+s);P=arr([x,.0,z])+d*(.07+.07*s)+V*b[:,None]-Y*(G/2*b*b)[:,None]
 size=(.004+.013*rg.random(n)**3)*(1+.35*min(s,2));U=V-Y*(G*b)[:,None];k=(b>0)&(P[:,1]>0);_solid(P[k],size[k],WATER,U[k]*.55)
 # the sheet of water that stands up round the hit and tears into the drops
 T=1.15*v*.62/G*2
 if a<T:
  K=20;q=np.arange(K)*2*pi/K+rg.random()*6;h=v*(.42+.22*rg.random(K));D=np.stack([np.cos(q),0*q,np.sin(q)],1);r0=.07+.07*s
  top=arr([x,0,z])+D*(r0+v*.30*a)+Y*np.maximum(.0,h*a-G/2*a*a)[:,None]+f*v*.1*a;low=arr([x,.0,z])+D*(r0+v*.17*a);mid=(top+low)/2-D*.05*v*a*.5
  A0=.62*(1-a/T)**.8;ee=np.roll(np.arange(K),-1);tri=[];al=[]
  for i,j in zip(range(K),ee):
   m=(top[i]+top[j])/2-Y*(top[i,1]+top[j,1])*.16
   for w,u in (((low[i],low[j],mid[i]),(1,1,.75)),((mid[i],low[j],mid[j]),(.75,1,.75)),((mid[i],mid[j],m),(.75,.75,.4)),((mid[i],m,top[i]),(.75,.4,.15)),((mid[j],top[j],m),(.75,.15,.4))):tri.append(w);al.append(u)
  tri=arr(tri);nn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
  _f.soft(tri.reshape(-1,3),np.repeat(nn,3,0),A0*arr(al).reshape(-1,1),np.broadcast_to(WATER,(len(tri)*3,3)),sheet=True)
 # fine spray hanging in the air after a heavy hit
 if s>.9:
  n=int(7*s);th=rg.random(n)*2*pi;sp=v*(.2+.4*rg.random(n));u=a/(.5+.25*s)
  if u<1:
   g=(1-np.exp(-4*a))/4;P=arr([x,.08,z])+np.stack([np.cos(th)*sp*.8,sp*1.3,np.sin(th)*sp*.8],1)*g-Y*.25*a*a;_puffs(P,(.07+.10*rg.random(n))*(.6+1.3*u)*sqrt(s),np.full(n,.17*min(1,a/.06)*(1-u)**1.4),arr([.80,.90,.92]),rg)
 return rings
def dust_hit(t,t0,p,s=.6,f=None,dry=1.,colour=DUST):
 """dust, and pebbles from a hard hit, at ground point p"""
 a=t-t0;life=1.5+.6*min(2.4,s)
 if a<0 or s*dry<=0:return []
 p=arr(p,float);rg=_rng(t0,p[0],p[2],1);f=np.zeros(3) if f is None else arr(f,float);S=sqrt(s);kick=np.linalg.norm(f)
 if a<life*1.25:
  n=int(13+14*s);th=rg.random(n)*2*pi;d=np.stack([np.cos(th),0*th,np.sin(th)],1);out=(1.0+1.5*rg.random(n))*S*(1-.55*min(1,kick));up=(.25+1.0*rg.random(n)**2)*S
  V=d*out[:,None]+Y*up[:,None]+f*(1.8*S*(.3+rg.random(n)))[:,None];g=(1-np.exp(-3.6*a))/3.6;u=a/(life*(.65+.6*rg.random(n)))
  size=(.05+.07*rg.random(n))*(.75+.5*S)*(1+2.6*np.minimum(u,1)**.6);P=p+d*.05*S+V*g+Y*(size*.45+.16*S*a)[:,None]+X*.05*a*a
  _puffs(P,size,np.where(u<1,min(1,a/.05)*.42*min(1.5,dry**.7)*(1-np.minimum(u,1))**1.5,0),colour,rg)
 n=int(max(0,s-.25)*22*min(1,dry+.3));th=rg.random(n)*2*pi                       # pebbles and clods: one bounce, then they lie still and sink away
 V=np.stack([np.cos(th),0*th,np.sin(th)],1)*((.4+1.1*rg.random(n))*S)[:,None]+f*(1.0*S*rg.random(n))[:,None];w=(1.0+1.7*rg.random(n))*S;T=2*w/G;b=np.minimum(a,T);c=np.clip(a-T,0,.6*T/2*1.0)
 y=w*b-G/2*b*b+np.maximum(0,.3*w*c-G/2*c*c);sz=(.008+.016*rg.random(n)**2)*(.7+.4*S)*np.clip((3.2-a)/.6,0,1)
 if a<3.2:_solid(p+V*(b+.45*c)[:,None]+Y*(y+sz*.4)[:,None],sz,colour*.55)
 return []
def height(x,z):return _f.land(x,z) if getattr(_f,'land',None) else 0.
def on_water(x,z):return height(x,z)<-.004 and any(k==2 for k,_ in _f._set)      # low ground is only wet if the set has water
def _ground(x,z):
 if getattr(_f,'dry',None):return _f.dry(x,z)                # another set (road.py) says how dry it is
 return (1.,DUST)
def hit(t,t0,p,s=.6,f=None,dust=1.):
 """one hit at the ground point under p"""
 x,z=float(p[0]),float(p[2])
 if t<t0:return []
 if on_water(x,z):return splash(t,t0,x,z,s,f)
 k,c=_ground(x,z);return dust_hit(t,t0,[x,height(x,z),z],s,f,k*dust,c)
HZ=48
def _balls(name,action,c,t):
 """both balls of the feet in his own space: x left, y up, z ahead"""
 W=L._pose(name,action,c,t)
 if name in L.KNIGHTS:return arr([W['feet'][s][3] for s in 'lr'])*getattr(L._mod(name),'SCALE',1.)
 b=L._body(name);return arr([W[b.ix('ball_'+s)][:3,3] for s in 'lr'])
@lru_cache(None)
def contacts(name,action):
 """(time, foot 0/1, 'land' or 'push', x, z, strength) in one cycle of walk or run, or in the whole move"""
 if name in L.BEASTS:                                        # their walks are written by hand: every foot knows when it lands and leaves
  if action!='walk':return [],1.
  b=L.beast(name);T=b.CYCLE;ev=[];big=min(1.5,(L.CAST[name][0]/2.1)**1.5)
  for i,(j,ph,duty,sole) in enumerate(b.steps()):
   for u,kind,s in ((ph+.03,'land',.34),(ph+duty,'push',.14)):
    M=b.walk(u%1.);p=(M[j,:,:3]@sole+M[j,:,3])*b.k;ev.append((u%1.*T,i,kind,p[0],p[2],s*big))
  return sorted(ev),T
 cyc=action in('walk','run');T=L._length(name,action) if name in L.KNIGHTS else L._mod('leap').END if action=='leap' else L._length(name,action)
 n=max(24,int(round(T*HZ)));Q=arr([_balls(name,action,i/n if cyc else 0.,i/n*T) for i in range(n)]);y=Q[:,:,1]-Q[:,:,1].min(0);dt=T/n;ev=[];big=L.CAST[name][0]/2.1
 for k in (0,1):
  up=y[-1,k]>.045 if cyc else False
  for r_ in range(2 if cyc else 1):
   for i in range(n):
    if up and y[i,k]<.022:
     up=False;v=max(y[(i-j-1)%n,k]-y[(i-j)%n,k] for j in range(3))/dt
     if r_==cyc:ev.append((i*dt,k,'land',Q[i,k,0],Q[i,k,2],float(np.clip(.5*(v/2)**1.5,.08,2.2))*big))
    elif not up and y[i,k]>.045:
     up=True;v=(y[(i+2)%n,k]-y[(i-1)%n,k])/(3*dt)
     if r_==cyc:ev.append((i*dt,k,'push',Q[i,k,0],Q[i,k,2],float(np.clip(.42*(v/2)**1.2,.05,.9))*big))
 return sorted(ev),T
def steps(name,action,t,start,f,phase=0.,where=None,dust=1.,power=1.,matte_done=True):
 """draws everything his feet throw up at time t, returns the waves for shoot"""
 f=unit(arr([f[0],0,f[2]],float));side=np.cross(Y,f);start=arr(start,float);ev,T=contacts(name,action);cyc=action in('walk','run');rings=[]
 v=L.speed(name,action) if cyc else 0.;at=where or (lambda q:start+f*v*q);E=[]
 if cyc:
  for m in range(int(floor((t-4.5)/T+phase))-1,int(ceil(t/T+phase))+1):E+=[((m-phase)*T+e[0],)+e[1:] for e in ev]
 else:E=[(e[0]-phase,)+e[1:] for e in ev]
 if action=='leap':
  H=L._mod('leap');W=H.matrices(H.HIT);o=L._body(name);h=min((W[o.ix('hand_'+s)][:3,3] for s in 'lr'),key=lambda q:q[1]);E=[e for e in E if not H.L-.1<e[0]<H.HIT+.1]
  a=_balls(name,action,0.,H.L+.02);E+=[(H.L-phase,k,'land',a[k,0],a[k,2],2.) for k in (0,1)]+[(H.HIT-phase,2,'land',h[0],h[2],1.7)]
 for t0,k,kind,x,z,s in sorted(E):
  if not t-4.5<t0<=t:continue
  p=arr(at(t0),float)+side*x+f*z
  if kind=='push':q=hit(t,t0,p,s*power*(.6 if on_water(p[0],p[2]) else 1.),-f*.9 if v>2 else -f*.4,dust);rings+=[(a,b,c,d*.6) for a,b,c,d in q]
  else:rings+=hit(t,t0,p,s*power,f*.35*min(1,v/3),dust)
 if matte_done:L._done(True)
 return sorted([q for q in rings if q[2]<=t],key=lambda q:q[3]*max(0,1-(t-q[2])*.4))
if __name__=='__main__':
 for n,a in (('orc_warrior','run'),('vera_dressed','run'),('man_dressed','walk'),('knight','walk'),('orc_warrior','leap')):print(n,a,[(round(e[0],2),e[1],e[2],round(e[5],2)) for e in contacts(n,a)[0]],flush=True)
