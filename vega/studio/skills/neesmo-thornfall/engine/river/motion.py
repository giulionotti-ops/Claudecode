"""HOW THE CAST MOVES: the approved run on any body of the library, leg solving, and hands that close.

 W=run(body,c)            bone matrices at phase c (cycles). body = rowan.BODY, orcs.load('fur'), people.load('vera')...
 speed(body), period(body)       metres per second and seconds per cycle that go with it
 orc_hand(o,W,'l',1.)     closes an orc's hand: 0 open, .3 loose, 1 fist with the thumb folded across the fingers
Lessons behind it: neesmo-director/references/character-animation.md.  python motion.py = numbers for every body (knee, slide, floor)
"""
import numpy as np
from scipy.spatial.transform import Rotation as R
import gait,qchar
un=lambda v:v/(np.linalg.norm(v)+1e-9)
rx=lambda a:R.from_euler('x',a,degrees=True).as_matrix()
LAND,FULL=.993,.996                          # leg length at landing and at push-off, part of straight: knee about 14 and 10 degrees
class _Rig:
 """what the leg solver needs to know about one body, measured once"""
 def __init__(s,o):
  s.o=o;s.B=o.T[:,:3,3];s.AL=getattr(o,'align',None) or [np.eye(3)]*len(o.names);s.legs={};dom=o.J[np.arange(len(o.V)),o.W.argmax(1)]
  for sd in 'lr':
   th,ca,ft,bl=(o.ix(n+sd) for n in ('thigh_','calf_','foot_','ball_'));sub=o.subtree(bl)
   heel=o.V[np.isin(dom,[j for j in o.subtree(ft) if j not in sub])]-s.B[bl];toe=o.V[np.isin(dom,sub)]-s.B[bl]
   s.legs[sd]=dict(th=th,ca=ca,ft=ft,bl=bl,sub=sub,heel=heel,toe=toe,l1=np.linalg.norm(s.B[ca]-s.B[th]),l2=np.linalg.norm(s.B[ft]-s.B[ca]))
  l=s.legs['l'];s.sole=min(l['heel'][:,1].min(),l['toe'][:,1].min())            # ground, measured from the ball
  s.run=gait.Run(l['l1']+l['l2']+s.B[l['ft']][1]-s.B[l['bl']][1]-s.sole);s.width=min(abs(s.B[l['th']][0])*1.05,.128*s.run.k)
  # hips: as high as lets the leg land nearly straight. Then the foot stays down behind him until the leg is nearly straight again
  s.rest=s.B[o.ix('pelvis')];k=s.run.k
  def largest(f,lo,hi):
   for _ in range(20):
    m=(lo+hi)/2;lo,hi=(m,hi) if f(m) else (lo,m)
   return lo
  def lands(h):s.hip=h;return max(s.reach(sd,c+(.5 if sd=='r' else 0)) for sd in 'lr' for c in (-.01,0.,.01))<LAND
  def pushes(b):s.run=gait.Run(k,-b);return max(s.reach(sd,c+(.5 if sd=='r' else 0)) for sd in 'lr' for c in (.27,.30,gait.STANCE-1e-6))<FULL
  s.hip=largest(lands,.6*k,1.1*k);b=largest(pushes,.2,.7);s.run=gait.Run(k,-b)
 def ankle(s,sd,c):
  """ankle position and the two foot rotations. The foot is lifted just enough that no part of the sole is under the ground"""
  l=s.legs[sd];u=c+(.5 if sd=='r' else 0);z,y=s.run.foot(u);H,T=rx(s.run.pitch(u)),rx(s.run.toes(u))
  need=-min((l['heel']@H[1]).min(),(l['toe']@T[1]).min());b=np.array([s.width*(1 if sd=='l' else -1),max(need+.002,y-s.sole),z+s.rest[2]])
  return b-H@(s.B[l['bl']]-s.B[l['ft']]),H,T
 def hips(s,c):return np.array([s.rest[0],s.hip+s.run.bob(c),s.rest[2]])
 def reach(s,sd,c):
  l=s.legs[sd];return np.linalg.norm(s.ankle(sd,c)[0]-(s.hips(c)+s.B[l['th']]-s.rest))/(l['l1']+l['l2'])
_R={}
def rig(o):
 if id(o) not in _R:_R[id(o)]=_Rig(o)
 return _R[id(o)]
def limb(o,W,up,lo,end,tgt,pole):
 """two-bone solve in place: puts joint `end` on tgt, the knee or elbow towards pole. The rest of the limb follows; returns how far it misses"""
 g=rig(o);B,AL=g.B,g.AL;a=W[up][:3,3].copy();l1,l2=np.linalg.norm(B[lo]-B[up]),np.linalg.norm(B[end]-B[lo]);d=tgt-a;n=np.linalg.norm(d);m=min(n,(l1+l2)*.997);d=d/(n+1e-9)
 h=un(-np.cross(d,pole));b=R.from_rotvec(-h*np.arccos(np.clip((l1*l1+m*m-l2*l2)/(2*l1*m),-1,1))).as_matrix()@d;kn=a+b*l1;f=un(a+d*m-kn);side=np.array([1.,0,0])
 F=lambda x:np.stack([x,h,np.cross(x,h)],1)
 def G(i,j):x=un(AL[i]@(B[j]-B[i]));return np.stack([x,un(side-x*(x@side)),np.cross(x,un(side-x*(x@side)))],1)
 old=W.copy();W[up][:3,:3]=F(b)@G(up,lo).T@AL[up]@o.T[up][:3,:3];W[lo][:3,:3]=F(f)@G(lo,end).T@AL[lo]@o.T[lo][:3,:3];W[lo][:3,3]=kn;e=kn+f*l2
 for root,skip,to in ((up,lo,W[up]),(lo,end,W[lo])):          # twist bones, straps
  K=to@np.linalg.inv(old[root]);gone=set(o.subtree(skip))
  for j in o.subtree(root):
   if j!=root and j not in gone:W[j]=K@old[j]
 for j in o.subtree(end):W[j][:3,3]+=e-old[end][:3,3]
 return max(0.,n-(l1+l2))
def _turn(o,W,i,D,at=None):
 """joint i and everything under it to rotation D (measured from the bind pose), at position at"""
 M=np.eye(4);M[:3,:3]=D@o.T[i][:3,:3];M[:3,3]=W[i][:3,3] if at is None else at;K=M@np.linalg.inv(W[i])
 for j in o.subtree(i):W[j]=K@W[j]
def run(o,c,miss=None):
 """upper body from the Quaternius sprint, legs and bounce ours"""
 g=rig(o);W=o.retarget('Sprint_Loop',((c-.03)%1.)*qchar.lib_for('Sprint_Loop').length('Sprint_Loop'));W[:,:3,3]+=g.hips(c)-W[o.ix('pelvis')][:3,3]
 for sd in 'lr':
  l=g.legs[sd];an,H,T=g.ankle(sd,c);e=limb(o,W,l['th'],l['ca'],l['ft'],an,np.array([.1 if sd=='l' else -.1,0,1.]))
  _turn(o,W,l['ft'],H);_turn(o,W,l['bl'],T)
  if miss is not None:miss.append(e)
 if hasattr(o,'cmap'):
  for sd in 'lr':orc_hand(o,W,sd,.3)
 return W
def speed(o):return rig(o).run.speed
def period(o):return rig(o).run.period
# ---- orc hands. Their finger bones are misnamed: Index = the thumb, Thumb = the little finger
FOLD=[(.58,-.74,.05),(.42,-.50,-.76),(.10,.05,-.99)]          # where the three thumb bones point in a fist, arm in T-pose
def orc_hand(o,W,s,close):
 sg=1 if s=='l' else -1;g=rig(o);B,AL=g.B,g.AL;h=o.ix('hand_'+s);M=W[h][:3,:3]@o.T[h][:3,:3].T@AL[h].T;amount=.8+1.45*close
 for i in o.order:
  n=o.names[i]
  if not n.startswith('mixamorig:'+('Left' if s=='l' else 'Right')) or i not in o.subtree(h):continue
  k=int(n[-1])
  if 'Index' in n:
   kid=[j for j in range(len(o.names)) if o.parent[j]==i];d=un(AL[i]@(B[kid[0]]-B[i] if kid else B[i]-B[o.parent[i]]));to=un(np.array(FOLD[min(k,3)-1])*[sg,1,1]);v=np.cross(d,to)
   Q=R.from_rotvec(un(v)*np.arctan2(np.linalg.norm(v),d@to)*np.clip((amount-.8)/.7,0,1)).as_matrix()
  else:Q=R.from_euler('z',-sg*30*amount*k,degrees=True).as_matrix()
  _turn(o,W,i,M@Q@AL[i])
 return W
def check(o,n=48):
 """knee angles, foot slide and floor through one cycle"""
 g=rig(o);miss=[];P=[run(o,i/n,miss) for i in range(n)];l=g.legs['l'];q=lambda i,j:P[i%n][j][:3,3]
 knee=[np.degrees(np.arccos(np.clip(un(q(i,l['ca'])-q(i,l['th']))@un(q(i,l['ft'])-q(i,l['ca'])),-1,1))) for i in range(n)];on=int(gait.STANCE*n)
 slide=max(abs(q(i,l['bl'])[2]+g.run.speed*g.run.period*i/n-q(0,l['bl'])[2]) for i in range(on+1));hy=[p[o.ix('pelvis')][1,3] for p in P];lo=[o.skin(p)[0][:,1].min() for p in P]
 return dict((a,float(b)) for a,b in dict(behind=round(g.run.behind,2),speed=round(g.run.speed,2),period=round(g.run.period,2),knee_land=round(knee[0]),knee_under_load=round(max(knee[:on])),knee_push=round(knee[on]),knee_swing=round(max(knee)),bounce_cm=round((max(hy)-min(hy))*100,1),slide_mm=round(slide*1000,1),miss_mm=round(max(miss)*1000,1),lowest_mm=round(min(lo)*1000,1),flight_cm=round(max(lo)*100,1)).items())
if __name__=='__main__':
 import characters as L
 for n in L.CAST:
  if n in('rowan','man_dressed','woman_dressed','vera_dressed','teen_girl','teen_boy') or n.startswith('orc'):print(n,check(L._body(n)),flush=True)
