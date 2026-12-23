"""THE PEOPLE. Plain bodies to dress, like Rowan: man, woman, vera, fat_man, fat_woman. In shirt, tunic, belt, trousers and boots: man_dressed, woman_dressed, vera_dressed,
teen_girl, teen_boy. The teens only exist dressed. Never show a plain body in a film.
Faceless and without hair, like the line-up: a base for your own people. Change COLOURS, or copy this file and add hair and props.

In code:  import people as P;  o=P.load('vera');  W=o.stand(t) or o.walk(c) or o.floor(o.retarget('<UAL clip>',t));  o.skin(W)[0], o.F, o.paint
In a river scene use characters.py: put('vera','walk',...).
"""
import os
import numpy as np
from scipy.spatial import cKDTree,ConvexHull
from scipy.spatial.transform import Rotation as Rot
from qchar import Character,libs
HERE=os.path.dirname(os.path.abspath(__file__))
FILES=dict(man='Adult-Man.glb',woman='Adult-Woman.glb',vera='Vera.glb',teen_girl='Teen-Girl.glb',teen_boy='Teen-Boy.glb',fat_man='Fat-Man.glb',fat_woman='Fat-Woman.glb')
HEIGHT=dict(man=1.85,woman=1.713,vera=1.905,teen_girl=1.45,teen_boy=1.54,fat_man=1.90,fat_woman=1.90)      # metres, feet to top of the head
SKIN=(.80,.53,.38);BOOT=(.13,.085,.055);BELT=(.24,.14,.07);BONE=(.62,.52,.33)
COLOURS=dict(                                # shirt, trousers
 man=((.17,.29,.50),(.20,.17,.15)),woman=((.10,.40,.36),(.22,.18,.16)),vera=((.56,.10,.12),(.13,.14,.18)),
 teen_girl=((.13,.44,.38),(.24,.19,.15)),teen_boy=((.22,.34,.54),(.23,.18,.14)))
OPEN=dict(fat_man=3,fat_woman=9)               # degrees the arms stay away from a wide body
PLAIN=('man','woman','vera','fat_man','fat_woman');CLAY=(.60,.55,.50)
K=18                                         # corners of every band
class Person(Character):
 def __init__(s,name):
  full=s.who=name;name=name.replace('_dressed','')
  super().__init__(os.path.join(HERE,'cast',FILES[name]))
  lo=s.V[:,1].min();k=HEIGHT[name]/np.ptp(s.V[:,1]);s.V=(s.V-[0,lo,0])*k;s.T[:,:3,3]=(s.T[:,:3,3]-[0,lo,0])*k;s.ibm=np.linalg.inv(s.T)
  s.offs=np.array([np.linalg.inv(s.T[q])@s.T[i] if q>=0 else s.T[i] for i,q in enumerate(s.parent)]);s.H=HEIGHT[name]
  if name in('vera','fat_man','fat_woman'):s.fit_apose()              # her arms hang in the bind pose, the others stand in a T
  if full in PLAIN:s.paint=np.tile(np.array(CLAY),(len(s.F),1));return
  s.dom=np.array(s.names)[s.J[np.arange(len(s.J)),s.W.argmax(1)]];s.waist=.60*s.H;s.shin=.15*s.H
  shirt,trous=[np.array(c,float) for c in COLOURS[name]]
  has=lambda *k:np.array([any(n.startswith(q) for q in k) for n in s.dom])
  arm=has('clavicle','upperarm','lowerarm');bare=has('Head','neck','hand','thumb','index','middle','ring','pinky');leg=has('thigh','calf','foot','ball')
  c=np.where(bare[:,None],SKIN,np.where((arm|(s.V[:,1]>s.waist))[:,None],shirt,trous));c[leg&(s.V[:,1]<s.shin)]=BOOT
  f=c[s.F];paint=np.where((f[:,1]==f[:,2]).all(1)[:,None],f[:,1],f[:,0])     # majority of the three corners
  s._v,s._w,s._f,s._c=[],[],[],[paint];s._n=len(s.V);up=np.array([0,1.,0])
  trunk=has('pelvis','spine','thigh');h=s.H
  # loose shirt over the body: hangs straight down from the chest, gathered under the belt
  body=has('pelvis','spine');shoulder=s.T[s.ix('upperarm_l')][1,3]+.004*h;ys=np.linspace(shoulder,s.waist,9);L=[];fall=0
  for i,y in enumerate(ys):
   cz=s.V[body&(abs(s.V[:,1]-y)<.02*h),2];o=np.array([0,y,(cz.max()+cz.min())/2])
   r,_=s.section(body,o,up,.014*h,(.002 if i==0 else .009)*h)
   r=np.maximum(r,fall);r=(np.roll(r,1)+2*r+np.roll(r,-1))/4
   if i==8:r=np.maximum(s.section(body,o,up,.014*h,.008*h)[0],fall-.012*h);gather=(o,r)
   fall=r-.007*h;L.append(o+np.stack([np.cos(s.A)*r,0*r,np.sin(s.A)*r],1))
  s.drape(np.concatenate(L[::-1]),s.tube(9),shirt,body)
  # tunic: waist, hips, upper thigh. It follows the hips and, lower down, the thigh on its own side
  P,TL,TR,S1=[s.ix(n) for n in ('pelvis','thigh_l','thigh_r','spine_01')];top=s.waist+.012*h;crotch=s.T[TL][1,3]-.07*h;rows=[top,s.waist-.05*h,s.T[TL][1,3]-.01*h,crotch,crotch-.085*h]
  L=[];least=0
  for i,y in enumerate(rows):
   r,o=s.section(trunk,np.array([0,y,s.T[P][2,3]]),up,.02*h,.008*h+.004*h*i);r=gather[1]+.002*h if i==0 else np.maximum(r,least);o=np.array([0,y,gather[0][2]]) if i==0 else o;least=r;L.append(o+np.stack([np.cos(s.A)*r,0*r,np.sin(s.A)*r],1))
  def ride(p,i):
   k=(0,.05,.35,.75,.95)[i];u=np.clip(p[:,0]/(.10*h)*.5+.5,0,1);u=u*u*(3-2*u);return [(P if i else S1,1-k+0*u),(TL,k*u),(TR,k*(1-u))]
  s.loops(L,shirt*.82,ride)
  # boots: a faceted shell round the heel and one round the toes
  gone=np.zeros(len(s.V),bool)
  for sd in 'lr':
   ft=has('foot_'+sd,'ball_'+sd);ak=s.T[s.ix('foot_'+sd)][:3,3];bl=s.T[s.ix('ball_'+sd)][:3,3];gone|=has('ball_'+sd)|(ft&(s.V[:,1]<ak[1]*.8))
   for m in (ft&(s.V[:,2]<bl[2]+.012*h),ft&(s.V[:,2]>bl[2]-.02*h)):
    q=s.V[m];c0=q.mean(0);d=q-c0;q=q+d/np.linalg.norm(d,axis=1)[:,None]*.005*h;q[:,1]=np.maximum(q[:,1],0)
    q=np.unique(np.round(q/(.011*h))*(.011*h),axis=0);H=ConvexHull(q);q2=q[H.vertices];back=np.full(len(q),-1);back[H.vertices]=np.arange(len(q2))
    f=back[H.simplices];nn=np.cross(q2[f[:,1]]-q2[f[:,0]],q2[f[:,2]]-q2[f[:,0]]);bad=(nn*H.equations[:,:3]).sum(1)<0;f[bad]=f[bad][:,::-1];s.drape(q2,f,BOOT,m)
  keep=~gone[s.F].all(1);s.F=s.F[keep];s._c[0]=s._c[0][keep]
  # belt with a buckle, cuffs, boot tops: each hides a colour border
  y=s.waist+.004*h;L=[]
  for dy in (-.013,.013):
   o,r=gather[0]*[1,0,1]+[0,y+dy*h,0],gather[1]+.007*h;L.append(o+np.stack([np.cos(s.A)*r,0*r,np.sin(s.A)*r],1))
  s.loops(L,BELT,lambda p,i:[(S1,np.ones(len(p)))])
  q=L[0][np.argmax(L[0][:,2])];z=q[2]+.004;a,b=.017*h,.017*h
  s.add(np.array([[-a,y-b,z],[a,y-b,z],[a,y+b,z],[-a,y+b,z]]),[(0,1,2),(0,2,3)],BONE,[(S1,np.ones(4))])
  for sd in 'lr':
   e,w=s.T[s.ix('lowerarm_'+sd)][:3,3],s.T[s.ix('hand_'+sd)][:3,3];d=(w-e)/np.linalg.norm(w-e)
   s.cuff(has('lowerarm_'+sd,'hand_'+sd),w-d*.022*h,d,.032*h,.005*h,shirt*.7,'lowerarm_'+sd)
   k,f_=s.T[s.ix('calf_'+sd)][:3,3],s.T[s.ix('foot_'+sd)][:3,3];d=(k-f_)/np.linalg.norm(k-f_)
   s.cuff(has('calf_'+sd),f_+d*(s.shin-f_[1]+.004*h)/d[1],d,.03*h,.008*h,np.array(BOOT)*1.5,'calf_'+sd)
  s.V=np.concatenate([s.V]+s._v);nw=np.concatenate([w for _,w in s._w]);nj=np.concatenate([j for j,_ in s._w]);s.J=np.concatenate([s.J,nj]);s.W=np.concatenate([s.W,nw])
  s.N=np.concatenate([s.N,np.tile(up,(len(s.V)-len(s.N),1))]);s.F=np.concatenate([s.F]+s._f);s.paint=np.concatenate(s._c)
 A=np.arange(K)*2*np.pi/K
 def section(s,mask,o,ax,half,gap):
  """radius of the body in K directions around the point o, axis ax"""
  u,v=s.frame(ax);d=s.V[mask]-o;d=d[abs(d@ax)<half];x,y=d@u,d@v
  r=np.array([max((x*np.cos(a)+y*np.sin(a)).max(),.01) for a in s.A])       # tight outline, no dents between the legs
  # support function -> corner points: the outline must contain the tangent polygon
  return np.maximum(r,.5*(np.roll(r,1)+np.roll(r,-1)))/np.cos(np.pi/K)+gap,o
 @staticmethod
 def frame(ax):
  u=np.array([1.,0,0])-ax*ax[0]
  if np.linalg.norm(u)<.3:u=np.array([0,0,1.])-ax*ax[2]
  u/=np.linalg.norm(u);v=np.cross(u,ax);return u,v
 def add(s,p,f,col,ride):
  j=np.zeros((len(p),4),int);w=np.zeros((len(p),4))
  for k,(b,x) in enumerate(ride):j[:,k]=b;w[:,k]=x
  s._v.append(p);s._w.append((j,w));s._f.append(np.array(f)+s._n);s._c.append(np.tile(np.array(col,float),(len(f),1)));s._n+=len(p)
 def loops(s,L,col,ride):
  R=[ride(p,i) for i,p in enumerate(L)]
  p=np.concatenate(L);j=np.zeros((len(p),4),int);w=np.zeros((len(p),4))
  for i,r in enumerate(R):
   for k,(b,x) in enumerate(r):j[i*K:i*K+K,k]=b;w[i*K:i*K+K,k]=x
  f=[t for i in range(len(L)-1) for a in range(K) for b in [(a+1)%K] for t in ((i*K+a,i*K+b,i*K+K+a),(i*K+b,i*K+K+b,i*K+K+a))]
  s._v.append(p);s._w.append((j,w));s._f.append(np.array(f)+s._n);s._c.append(np.tile(np.array(col,float),(len(f),1)));s._n+=len(p)
 def tube(s,n):return np.array([t for i in range(n-1) for a in range(K) for b in [(a+1)%K] for t in ((i*K+a,i*K+K+a,i*K+b),(i*K+b,i*K+K+a,i*K+K+b))])
 def drape(s,p,f,col,mask):
  """cloth that takes its bone weights from the nearest skin"""
  I=np.where(mask)[0];d,k=cKDTree(s.V[I]).query(p,k=12);w=np.zeros((len(p),len(s.names)))
  for a in range(12):
   for b in range(4):np.add.at(w,(np.arange(len(p)),s.J[I[k[:,a]],b]),s.W[I[k[:,a]],b])
  j=np.argsort(-w,1)[:,:4];w=np.take_along_axis(w,j,1);w/=w.sum(1,keepdims=True)
  s._v.append(p);s._w.append((j,w));s._f.append(np.array(f)+s._n);s._c.append(np.tile(np.array(col,float),(len(f),1)));s._n+=len(p)
 def cuff(s,mask,o,ax,h,gap,col,bone):
  u,v=s.frame(ax);r,_=s.section(mask,o,ax,h*.6,gap);p=[o+ax*e+np.outer(np.cos(s.A)*r*g,u)+np.outer(np.sin(s.A)*r*g,v) for e,g in ((-h/2,.9),(-h/2,1),(h/2,1),(h/2,.9))]
  s.loops(p,col,lambda q,i:[(s.ix(bone),np.ones(len(q)))])
 def retarget(s,clip,t):
  W=super().retarget(clip,t);a=OPEN.get(s.who,0)
  if a:
   for sd,g in(('l',1),('r',-1)):
    i=s.ix('upperarm_'+sd);d=W[s.ix('lowerarm_'+sd)][:3,3]-W[i][:3,3];down=max(0.,-d[1]/np.linalg.norm(d))      # only while the arm hangs
    s.rotate(W,i,Rot.from_euler('z',g*a*down,degrees=True).as_matrix())
  return W
 def floor(s,W):W=W.copy();W[:,1,3]-=s.skin(W)[0][:,1].min();return W
 def stand(s,t=0.):return s.floor(s.retarget('Idle_Loop',t%libs()[0].length('Idle_Loop')))
 def walk(s,c):return s.floor(s.retarget('Walk_Loop',(c%1.)*libs()[0].length('Walk_Loop')))
_L={}
def load(name):
 if name not in _L:_L[name]=Person(name)
 return _L[name]
