"""THE CHAMPIONS: dark knight (thorn axe), lion knight (greatsword), wrath knight (burning sword + kite shield), king knight (flail), Ragecleaver (great blade; her tail swings by itself), horned knight (long axe + tall spiked shield), furnace knight (double axe). The weapon is always in the fist.

In a scene use characters.py: put('dark_knight','walk',...).
In code:  import champions as C;  k=C.load('dark_knight');  W=k.stand(t) or k.walk(c);  V,N,C=k.soup(W)
Only stand and walk are checked. A pose made another way: W=k.floor(k.arm(W,False)) puts the weapon in the hand (and lets the wrath knight's skirt give way), then look at it from four sides.
"""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import numpy as np
from scipy.spatial.transform import Rotation as R
import orcs,qchar
from qchar import libs
GRIP=dict(Regent=1.36,Lion=.62,King=1.03,Rage=.62,Furnace=1.24,**{'Wrath-Sword':-.02,'Wrath-Shield':0.,'Horned-Axe':0.,'Horned-Shield':0.})      # where the hand is, up the weapon
un=lambda x:np.asarray(x,float)/np.linalg.norm(x)
FILES=dict(dark_knight='Dark-Knight.glb',lion_knight='Lion-Knight.glb',wrath_knight='Wrath-Knight.glb',king_knight='King-Knight.glb',ragecleaver='Rage-Knight.glb',horned_knight='Horned-Knight.glb',furnace_knight='Furnace-Knight.glb')
EMBER={'Horned-Shield':((3*50906,3*2700,.85),),'King':((3*21782,3*20261,1.6),),'Rage':((0,3*9592,1.),),'Wrath-Sword':((0,3*8589,1.),)}      # parts of a weapon that burn: first corner, how many, how strong
def embers(n,c):
 from light import glow
 if n=='Wrath-Shield':c=np.clip(c*1.5*(c@np.array([.21,.72,.07])+1e-3)[:,None]**-.28,0,.75)      # dark red leather turns black in the meadow without this
 if n in('Horned-Shield','Horned-Axe','Furnace'):c=np.clip(c*1.5*(c@np.array([.21,.72,.07])+1e-3)[:,None]**-.22,0,.75)      # black iron too
 for a,k,g in EMBER.get(n,()):c[a:a+k]=glow(c[a:a+k]+(.16*(1-c[a:a+k]) if n=='Rage' else 0),g)
 return c
def hang(v,n,B):
 """flail: the burning head and the little ember hang straight down, whatever the handle does"""
 g,r=qchar._glb(f'{HERE}/cast/Weapon-King.glb');a=g['meshes'][0]['primitives'][0]['attributes'];j=r(a['JOINTS_0'])[np.arange(len(v)),r(a['WEIGHTS_0']).argmax(1)];v=v.copy();n=n.copy()
 for k,at,sg in ((2,(0,.425,0),-1.),(3,(-.03,-.724,0),1.)):
  M=B.T@np.diag([sg,sg,1.]);m=j==k;v[m]=(v[m]-at)@M.T+at;n[m]=n[m]@M.T
 return v,n
def weapon(n):
 g,r=qchar._glb(f'{HERE}/cast/Weapon-{n}.glb');p=g['meshes'][0]['primitives'][0]['attributes'];v=r(p['POSITION']).astype(float);HAFT[n]=slim(n,v);v=roomy(v) if n=='Wrath-Shield' else v;return v,r(p['NORMAL']).astype(float),embers(n,r(p['COLOR_0'])[:,:3].astype(float))
HAFT={}      # thickness inside the fist
SLIM={'Regent':.62,'Lion':.80,'King':.72,'Rage':.74,'Wrath-Sword':.86,'Wrath-Shield':.90,'Horned-Axe':.66,'Horned-Shield':.86,'Furnace':.74}
def roomy(v,out=.065,back=.035):
 """the drawn kite shield sits too close for an armoured forearm: its board stands further off the grip, the strap behind the arm further back"""
 sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1));v=v.copy();z=v[:,2].copy();low=v[:,1]<-.24;v[:,2]+=out*np.where(low,1,sm((z-.022)/.045))-back*sm((.05-z)/.06)*(v[:,0]>.10)*~low;return v
def slim(n,v):
 """the drawn handles are too fat for fingers to close around: thinner where the fist sits, fading out along the handle. Returns the radius there"""
 l,x=(0,1) if n=='Horned-Shield' else (1,0);o=GRIP.get(n,0.);s=v[:,l]-o;d=np.hypot(v[:,x],v[:,2]);m=d<.06;f=1-(1-SLIM[n])*(1-np.clip((abs(s)-.075)/.06,0,1)**2*(3-2*np.clip((abs(s)-.075)/.06,0,1)));f=np.where(m,f,1)
 v[:,x]*=f;v[:,2]*=f;q=m&(abs(s)<.05);return float(np.quantile(np.hypot(v[q][:,x],v[q][:,2]),.80))
def basis(a,b):
 """axes a, then b made square to it, then the third"""
 a=un(a);b=un(np.asarray(b,float)-a*np.dot(a,b));return np.stack([a,b,np.cross(a,b)],1)
FINE,MOST=.014,450000      # metres: the longest edge of a facet; bigger ones smear the painted runes, rivets and rims. No more facets than MOST, or loading gets slow
LIFT=dict(dark_knight=1.65,lion_knight=1.15,wrath_knight=1.2,king_knight=.85,ragecleaver=1.15,horned_knight=1.15,furnace_knight=1.15)      # how much light the paint gets
def facets(V,F,size):
 """cut big triangles more often than small ones, until no edge is longer than size (metres): triangle of each facet, its corners as weights (n,3,3)"""
 q=V[F];e=np.linalg.norm(q-np.roll(q,1,1),axis=2).max(1);k=np.clip(np.ceil(np.log2(np.maximum(e,1e-9)/size)),0,5).astype(int);T=[];B=[]
 for d in range(k.max()+1):
  i=np.where(k==d)[0];b=np.eye(3)[None]
  for _ in range(d):x,y,z=b[:,0],b[:,1],b[:,2];xy,yz,xz=(x+y)/2,(y+z)/2,(x+z)/2;b=np.concatenate([np.stack(c,1) for c in ((x,xy,xz),(xy,y,yz),(xz,yz,z),(xy,yz,xz))])
  T.append(np.repeat(i,len(b)));B.append(np.tile(b,(len(i),1,1)))
 return np.concatenate(T),np.concatenate(B)
HAMMER=((.42,-.80,.12),(.93,-.12,-.30)),((.42,-.80,.12),(.93,-.12,-.60))      # the furnace knight's double axe, standing and walking: hand, direction of the head
CLEAVE=((.45,.02,-.28),(-.95,.06,-.35)),((.45,-.80,.08),(.30,-.45,.80))      # the Ragecleaver's blade: standing it lies across the shoulders behind the hair, walking it hangs at the side
BLADE=((-.36,-.84,.30),(.66,-.44,.61)),((-.40,-.84,.12),(-.06,-.40,.92))      # the wrath knight's sword, standing and walking: hand, direction of the tip
BOARD=((.40,-.60,.52),(0,.88,.48),(.85,0,.40)),((.40,-.60,.50),(0,.86,.52),(.95,0,.22))      # his shield: hand, its upper end, where its face looks
HIP=dict(shift=.032,tilt=7.5,turn=10.,chest=7.,lean=2.5,line=.030,**{'pass':.066})      # her walk (stroll): metres and degrees
STAND=dict(side=(9,46),lift=(3,13),lag=.85,drop=(-52,-46,-26,2,16));WALK=dict(side=(8,30),lift=(3,8),lag=.80,drop=(-66,-62,-44,-14,8))
def shape(n,c,side,lift,lag,drop):
 """which way every joint points at c (0-1, loops): NOT the pose the tail was modelled in, that one is curled like a hook. It hangs back from the hips in a long
 slope (drop = degrees up or down, root to tip) and a wave runs down it: side to side (degrees at root, at tip) and a little up and down, each joint later than the one before"""
 u=np.arange(n)/(n-1);p=2*np.pi*(c-lag*u);g=u*.8+.2*u*u;y=side[0]+(side[1]-side[0])*g;z=lift[0]+(lift[1]-lift[0])*g
 yaw=np.radians(y*(np.sin(p)+.16*np.sin(2*p+.9)));up=np.radians(np.interp(u,np.linspace(0,1,len(drop)),drop)+z*np.sin(2*p+.6));up=np.r_[up[:1],(up[:-2]+2*up[1:-1]+up[2:])/4,up[-1:]]
 return np.stack([np.sin(yaw)*np.cos(up),np.sin(up),-np.cos(yaw)*np.cos(up)],1)
def frames(B,D):
 """turn the bind frames B (Y along the tail) to the directions D, no twist from one to the next"""
 q=R.align_vectors([D[0]],[B[0][:,1]])[0];x=q.apply(B[0][:,0]);o=[]
 for d in D:x=un(x-d*(x@d));o.append(np.stack([x,d,np.cross(x,d)],1))
 return np.array(o)
def sway(k,W,c,**how):
 """the same tail on a pose (how = STAND or WALK). It follows the hips"""
 J=[i for i,x in enumerate(k.names) if x.startswith('tail_')];h=k.ix('pelvis');G=W[h][:3,:3]@k.T[h][:3,:3].T;F=frames([k.T[j][:3,:3] for j in J],shape(len(J),c,**how));at=W[J[0]][:3,3].copy()
 for i,j in enumerate(J):
  W[j][:3,:3]=G@F[i];W[j][:3,3]=at
  if i+1<len(J):at=at+W[j][:3,1]*np.linalg.norm(k.T[J[i+1]][:3,3]-k.T[j][:3,3])
 return W
class Knight(orcs.Orc):
 sword=(((.40,-.74,.40),(-.78,-.50,.45)),((.40,-.74,.40),(.15,-.32,.93)))
 carry=(((.52,-.80,-.04),(.90,.24,.36)),((.60,-.70,-.22),(.35,.22,.90)))      # dark knight's axe, standing and walking: hand, direction of the head
 def __init__(s,name):
  super().__init__(os.path.join(HERE,'cast',FILES[name]));s.name=name;s.held=[];size=FINE;s.tri,s.at3=facets(s.V,s.F,size)
  while len(s.tri)>MOST:size*=1.1;s.tri,s.at3=facets(s.V,s.F,size)
  s.gear={'dark_knight':[('l','Regent')],'lion_knight':[('l','Lion')],'wrath_knight':[('r','Wrath-Sword'),('l','Wrath-Shield')],'king_knight':[('l','King')],'ragecleaver':[('l','Rage')],'horned_knight':[('r','Horned-Axe'),('l','Horned-Shield')],'furnace_knight':[('l','Furnace')]}[name];s.gear=[(sd,n,weapon(n)) for sd,n in s.gear]
 def at(s,W,n):return W[s.ix(n)][:3,3].copy()
 def fj(s,sd,f):return [s.names.index(n) for n in (f"mixamorig:{'Left' if sd=='l' else 'Right'}Hand{f}{i}" for i in (1,2,3)) if n in s.names]
 def turn(s,W,n,deg,axis,only=None):s.rotate(W,s.ix(n),R.from_rotvec(np.radians(deg)*un(axis)).as_matrix())
 def hand(s,W,sd):
  """fingers' direction, toward the index finger, out of the palm"""
  i,p,m=[W[s.fj(sd,f)[0]][:3,3] for f in ('Index','Pinky','Middle')];f=un(m-s.at(W,'hand_'+sd));B=basis(f,i-p);return f,B[:,1],np.cross(f,B[:,1])*(1 if sd=='l' else -1)
 def reach(s,W,sd,target,pole,limb=('upperarm','lowerarm','hand'),most=.985):
  """two-bone arm: wrist to target, elbow toward pole (or a leg: ankle and knee)"""
  u,l,h=['%s_%s'%(b,sd) for b in limb];a=s.at(W,u);b=s.at(W,l);c=s.at(W,h);A=np.linalg.norm(b-a);B=np.linalg.norm(c-b);d=np.asarray(target,float)-a;D=min(np.linalg.norm(d),(A+B)*most);d=un(d)
  q=un(np.asarray(pole,float)-d*np.dot(pole,d));x=(A*A+D*D-B*B)/(2*D);e=a+d*x+q*np.sqrt(max(A*A-x*x,0))
  for n,frm,to in ((u,b-a,e-a),(l,None,a+d*D-e)):
   if frm is None:frm=s.at(W,h)-s.at(W,l)
   s.rotate(W,s.ix(n),R.align_vectors([un(to)],[un(frm)])[0].as_matrix())
 def aim(s,W,sd,fingers,index):
  """turn the hand: fingers' direction and the thumb side"""
  f,i,_=s.hand(W,sd);s.rotate(W,s.ix('hand_'+sd),basis(fingers,index)@basis(f,i).T)
 def curl(s,W,sd,deg,thumb=(20,25,20)):
  f,i,p=s.hand(W,sd);ax=np.cross(f,p)
  if len(s.fj(sd,'Index'))==2:deg=(deg[0],(deg[1]+deg[2])*.72);thumb=(thumb[0],(thumb[1]+thumb[2])*.8)      # the dark knight has two bones a finger
  for k in ('Index','Middle','Ring','Pinky'):
   for j,d in zip(s.fj(sd,k),deg):s.rotate(W,j,R.from_rotvec(np.radians(d)*ax).as_matrix())
  for j,d in zip(s.fj(sd,'Thumb'),thumb):s.rotate(W,j,R.from_rotvec(np.radians(d)*un(ax*.6-i*.0+np.cross(i,p)*(-.8))).as_matrix())
 def open(s,W,sd,deg=(26,34,22),thumb=.45):
  """a hand modelled as a fist, opened: every finger bone turned to a gentle bend from the back of the hand"""
  f,i,p=s.hand(W,sd);ax=un(np.cross(f,p));sh=s.shape(sd)
  for k,x in zip(('Index','Middle','Ring','Pinky'),(-.10,-.02,.06,.13)):
   j=s.fj(sd,k);t=0
   for n,d in enumerate(deg):
    t+=d*(1+x);a=W[j[n]][:3,3];b=W[j[n+1]][:3,3] if n<2 else (W[j[2]]@sh[k][0])[:3];v=np.cos(np.radians(t))*f+np.sin(np.radians(t))*p-i*x*.6;s.rotate(W,j[n],R.align_vectors([un(v)],[un(b-a)])[0].as_matrix())
  j=s.fj(sd,'Thumb')
  for n,v in enumerate((i*.62+f*.62+p*.42,i*.34+f*.86+p*.38,i*.10+f*.95+p*.30)):
   a=W[j[n]][:3,3];b=W[j[n+1]][:3,3] if n<2 else (W[j[2]]@sh['Thumb'][0])[:3];s.rotate(W,j[n],R.align_vectors([un(v)],[un(b-a)])[0].as_matrix())
 def grip(s,W,sd,r=.03,back=.0):
  """middle of a closed fist"""
  f,i,p=s.hand(W,sd);k=np.mean([W[s.fj(sd,q)[0]][:3,3] for q in ('Index','Middle','Ring','Pinky')],0);return k+p*(r+.028)+f*back
 def shape(s,sd):
  """measured once in the bind pose: finger tips, finger thickness, how far the palm stands out (all in the bones' own frames)"""
  if not hasattr(s,'_sh'):s._sh={}
  if sd not in s._sh:
   o={};f,i,p=s.hand(s.T,sd)
   for q in ('Thumb','Index','Middle','Ring','Pinky'):
    j=s.fj(sd,q);w=sum(((s.J==x)*s.W).sum(1) for x in j);P=s.V[w>.6];a=s.T[j[0]][:3,3];d=un(P[np.argsort(-np.linalg.norm(P-a,axis=1))[:6]].mean(0)-a);z=(P-a)@d;tip=a+d*z.max();b=P[(z>.25*z.max())&(z<.75*z.max())];u=np.cross(d,p);u=un(u)
    o[q]=(np.linalg.inv(s.T[j[2]])@np.r_[s.T[j[2]][:3,3]+(tip-s.T[j[2]][:3,3])*.9,1],min(np.ptp(b@u),np.ptp(b@np.cross(d,u)))/2)
   k=np.mean([s.T[s.fj(sd,q)[0]][:3,3] for q in ('Index','Middle','Ring','Pinky')],0);h=((s.J==s.ix('hand_'+sd))*s.W).sum(1)>.5;P=s.V[h]-k;z=P@f;P=P[(z>-.045)&(z<.01)];o['palm']=float(np.quantile(P@p,.93));s._sh[sd]=o
  return s._sh[sd]
 def fist(s,W,sd,ax,r):
  """the closed hand is solved once per grip (8 s), after that it is carried along with the hand"""
  if not hasattr(s,'_fist'):s._fist={}
  h=s.ix('hand_'+sd);J=[j for q in ('Thumb','Index','Middle','Ring','Pinky') for j in s.fj(sd,q)];key=(sd,*np.round(ax,3))
  if key not in s._fist:c=s._close(W,sd,ax,r);I=np.linalg.inv(W[h]);s._fist[key]=[I@W[j] for j in J],I@np.r_[c,1]
  K,c=s._fist[key]
  for j,k in zip(J,K):W[j]=W[h]@k
  return (W[h]@c)[:3]
 def _close(s,W,sd,ax,r):
  """close the hand around a round handle: returns the middle of the handle. Every finger bone lies flat on it, the thumb comes round from the other side"""
  sh=s.shape(sd);f,i,p=s.hand(W,sd);ax=un(ax);ax=ax if ax@i>0 else -ax;K1={q:s.fj(sd,q) for q in ('Thumb','Index','Middle','Ring','Pinky')};k=np.mean([W[K1[q][0]][:3,3] for q in ('Index','Middle','Ring','Pinky')],0)
  p2=un(p-ax*(p@ax));f2=np.cross(ax,p2);f2=f2 if f2@f>0 else -f2;c=k+p2*(max(sh['palm'],.010)+r)-f2*r*.10;sg=1. if np.cross(f2,p2)@ax>0 else -1.
  flat=lambda x:np.array([(x-c)@f2,(x-c)@p2])
  for q in ('Index','Middle','Ring','Pinky'):
   tip,th=sh[q];R_=r+th*.92
   for n,top in zip(range(3),(100,112,85)):
    a=W[K1[q][n]][:3,3];b=W[K1[q][n+1]][:3,3] if n<2 else (W[K1[q][2]]@tip)[:3];A,B=flat(a),flat(b);D=np.linalg.norm(A);w=np.arcsin(min(R_/max(D,1e-6),1.));u=-A/max(D,1e-6)      # toward the handle's middle, then off to its outer side
    v=np.array([u[0]*np.cos(w)+u[1]*np.sin(w),-u[0]*np.sin(w)+u[1]*np.cos(w)]);e=un(B-A);t=np.degrees(np.arctan2(e[0]*v[1]-e[1]*v[0],e@v));t=np.clip(t,-12 if n==0 else 0,top)
    s.rotate(W,K1[q][n],R.from_rotvec(np.radians(t)*sg*ax).as_matrix())
  # thumb: opposite way round, its tip beside the index finger on the far side of the handle
  from scipy.optimize import minimize
  j=K1['Thumb'];tip,th=sh['Thumb'];th=min(th,1.1*sh['Index'][1]);X=[W[q][:3,3].copy() for q in j]+[(W[j[2]]@tip)[:3]];wi=sh['Index'][1];ti=(np.mean([W[q][:3,3] for q in K1['Index'][1:]],0)-c)@ax;goal=c+ax*(ti+wi+th*.95)+(p2*.92+f2*.40)*(r+th*.95);hx=un(np.cross(X[1]-X[0],p))
  def bend(x):
   Q=[R.from_rotvec(x[:3])];Q.append(Q[0]*R.from_rotvec(hx*x[3]));Q.append(Q[1]*R.from_rotvec(hx*x[4]));Y=[X[0]]
   for m in range(3):Y.append(Y[-1]+Q[m].apply(X[m+1]-X[m]))
   return Q,Y
  bones=[(W[K1[q][n]][:3,3],W[K1[q][n+1]][:3,3] if n<2 else (W[K1[q][2]]@sh[q][0])[:3],sh[q][1]) for q in ('Index','Middle') for n in range(3)]
  def cost(x):
   Q,Y=bend(x);z=0.
   for m in range(3):
    for t in (.35,.7,1.):
     y=Y[m]+(Y[m+1]-Y[m])*t;d=y-c;d=d-ax*(d@ax);z+=30*max(0,(r+th*.95)-np.linalg.norm(d))**2*1e3
     for a,b,w in bones:h=np.clip((y-a)@(b-a)/((b-a)@(b-a)),0,1);z+=20*max(0,(w+th)*.9-np.linalg.norm(y-a-(b-a)*h))**2*1e3
   z+=3e3*sum(max(0,(y-goal)@ax-.004)**2 for y in Y[1:3])      # no arch standing up above the fist
   return z+1e3*((Y[3]-goal)@(Y[3]-goal))*1.5+.02*x[:3]@x[:3]+.02*((x[3]-.35)**2+(x[4]-.35)**2)+2*sum(max(0,-v)**2+max(0,v-.85)**2 for v in x[3:])+2*max(0,np.linalg.norm(x[:3])-1.2)**2
  best=min((minimize(cost,np.r_[x0,.4,.4],method='Powell',options=dict(maxiter=25,xtol=1e-3,ftol=1e-4)) for x0 in ([0,0,0],p*.5,f*.4,-ax*.5,ax*.5,p*.5-ax*.5)),key=lambda o:o.fun);x=best.x;s.miss=(float(best.fun),float(np.linalg.norm(bend(x)[1][3]-goal)),np.degrees(x[3:]).round())
  s.rotate(W,j[0],R.from_rotvec(x[:3]).as_matrix());G=R.from_rotvec(x[:3])
  for m,v in ((1,x[3]),(2,x[4])):s.rotate(W,j[m],(G*R.from_rotvec(hx*v)*G.inv()).as_matrix());G=G*R.from_rotvec(hx*v)
  return c
 def chest(s,W,deg):
  """straighten the back, keep the head level"""
  for n,k in (('spine_01',.4),('spine_02',.35),('spine_03',.25)):s.turn(W,n,-deg*k,(1,0,0))
  s.turn(W,'neck_01',deg*.5,(1,0,0));s.turn(W,'Head',deg*.5,(1,0,0))
 def stroll(s,W,c):
  """the Ragecleaver's walk: hips go over the standing leg, that side up, and turn with the step; shoulders answer the other way; feet land almost on one line.
  c = 0-1, the left foot lands at 0 and carries her until .5"""
  w=2*np.pi*c;st,fw=np.sin(w),np.cos(w);foot={q:(s.at(W,'foot_'+q),W[s.ix('foot_'+q)][:3,:3].copy()) for q in 'lr'};mid=s.at(W,'pelvis')[0]
  for j in s.subtree(s.ix('pelvis')):W[j][0,3]+=HIP['shift']*st
  s.turn(W,'pelvis',-HIP['turn']*fw,(0,1,0));s.turn(W,'pelvis',HIP['tilt']*st,(0,0,1))
  for n,k in (('spine_01',.40),('spine_02',.35),('spine_03',.25)):s.turn(W,n,(HIP['turn']+HIP['chest'])*fw*k,(0,1,0));s.turn(W,n,-(HIP['tilt']+HIP['lean'])*st*k,(0,0,1))
  s.turn(W,'neck_01',-HIP['chest']*fw*.5,(0,1,0));s.turn(W,'Head',-HIP['chest']*fw*.5,(0,1,0));s.turn(W,'neck_01',HIP['lean']*st*.8,(0,0,1))
  low=min(P[1] for P,_ in foot.values())
  for q,sg in (('l',1),('r',-1)):
   P,O=foot[q];x=mid+sg*(HIP['line']+HIP['pass']*max(0,-sg*st)**1.5);s.reach(W,q,(x,P[1]-.36*max(0,P[1]-low),P[2]),(.05*sg,.1,1),('thigh','calf','foot'),.997);i=s.ix('foot_'+q);s.rotate(W,i,O@W[i][:3,:3].T)
  return W
 def arm(s,W,raise_hand=True,c=0.):
  """weapons in the hands. Everything relative to the chest, so it follows the body"""
  s.held=[];sh={q:s.at(W,'upperarm_'+q) for q in 'lr'}
  for q in 'lr':L=np.linalg.norm(s.at(W,'lowerarm_'+q)-sh[q])+np.linalg.norm(s.at(W,'hand_'+q)-s.at(W,'lowerarm_'+q))
  if s.name=='lion_knight':
   # greatsword low in the left hand, the blade across in front of the legs. Right arm out wide, fingers like claws
   at,ax=s.sword[0 if raise_hand else 1];s.reach(W,'l',sh['l']+L*np.array(at),(.6,-.1,-.8));ax=un(ax);s.aim(W,'l',(.05,-.90,.40),ax)
   s.held.append(('Lion',s.fist(W,'l',ax,HAFT['Lion']),basis(np.cross(ax,(0,0,1.)),ax)))
   if raise_hand:s.reach(W,'r',sh['r']+L*np.array([-.88,.10,.36]),(-.2,-.95,-.2));s.aim(W,'r',(-.62,.72,.20),(.70,.55,.35));s.curl(W,'r',(16,42,34),(4,14,20))
  elif s.name=='king_knight':
   # the flail: handle through the left fist, its knob up and outward; the burning head hangs plumb from the lower end
   s.reach(W,'l',sh['l']+L*np.array([.68,-.68,.24]),(.7,-.1,-.7));ax=un((.06,-.56,.83));s.aim(W,'l',(.10,-.80,-.60),ax)
   s.held.append(('King',s.fist(W,'l',ax,HAFT['King']),basis(np.cross(ax,(0,0,1.)),ax)))
   if raise_hand:s.reach(W,'r',sh['r']+L*np.array([-.62,-.30,.42]),(-.25,-.95,-.2));s.aim(W,'r',(-.62,.72,.30),(.55,.30,.60));s.curl(W,'r',(8,12,10),(0,4,4))
  elif s.name=='ragecleaver':
   # the cleaver across her shoulders, behind the hair, palm forward as in the drawing. Right arm out to the side, claws open
   at,ax=CLEAVE[0 if raise_hand else 1];ax=un(ax);s.reach(W,'l',sh['l']+L*np.array(at),(.55,-.85,.15) if raise_hand else (.5,-.1,-.85));s.aim(W,'l',(.15,.97,-.05) if raise_hand else (.25,-.93,.20),ax)
   up=un((0,1,0) if raise_hand else (0,.4,-1));s.held.append(('Rage',s.fist(W,'l',ax,HAFT['Rage']),basis(un(up-ax*(up@ax)),ax)))
   if raise_hand:s.reach(W,'r',sh['r']+L*np.array([-.80,-.38,.34]),(-.35,-.6,-.7));s.aim(W,'r',(-.80,-.10,.55),(.30,.35,.85));s.curl(W,'r',(14,34,26),(4,10,14))
  elif s.name=='wrath_knight':
   # burning sword low in the right hand, the blade across in front of the legs. The shield on the left arm: forearm along its back, face out to the side, the long lower end trails behind him
   at,ax=BLADE[0 if raise_hand else 1];ax=un(ax);s.reach(W,'r',sh['r']+L*np.array(at),(-.75,-.1,-.65));s.aim(W,'r',(-.10,-.93,.25),ax);s.held.append(('Wrath-Sword',s.fist(W,'r',ax,HAFT['Wrath-Sword']),basis(np.cross(ax,(0,0,1.)),ax)))
   at,up,n=BOARD[0 if raise_hand else 1];up=un(up);s.reach(W,'l',sh['l']+L*np.array(at),(.8,-.3,-.6));f=un(s.at(W,'hand_l')-s.at(W,'lowerarm_l'));n=un(n);n=un(un(n-f*(n@f))+.30*f);up=un(up-n*(up@n));x=np.cross(up,n);s.aim(W,'l',-x,up);s.held.append(('Wrath-Shield',s.fist(W,'l',up,HAFT['Wrath-Shield']),np.stack([x,up,n],1)))
   s.drape(W)
  elif s.name=='horned_knight':
   # the axe upright in the right hand, out to the side. The shield in front of the left shoulder, turned a little outward
   s.reach(W,'r',sh['r']+L*np.array([-.80,-.34,.30]),(-.3,-.75,-.5));up=un((-.10,.97,.22));s.aim(W,'r',(-.55,-.05,.83),up)
   s.held.append(('Horned-Axe',s.fist(W,'r',up,HAFT['Horned-Axe']),basis(np.array([1,0,-.45]),up)))
   n=un((.62,.0,.78));up=un([.10,1,-.10]);n=un(n-up*np.dot(n,up));s.reach(W,'l',sh['l']+L*np.array([.36,.02,.34]),(.25,-1,-.05));s.aim(W,'l',up*.95+[0,0,.05],np.cross(up,n)*-1.)
   s.held.append(('Horned-Shield',s.fist(W,'l',np.cross(up,n),HAFT['Horned-Shield']),np.stack([np.cross(up,n),up,n],1)))
  elif s.name=='furnace_knight':
   # the double axe low in the left hand, in front of hip and cape. Right hand high
   at,ax=HAMMER[0 if raise_hand else 1];s.reach(W,'l',sh['l']+L*np.array(at),(.5,-.1,-.85));ax=un(ax);s.aim(W,'l',(.22,-.95,-.10),ax)
   s.held.append(('Furnace',s.fist(W,'l',ax,HAFT['Furnace']),basis(np.cross(ax,un((.36,.12,-.93))),ax)))
   if raise_hand:s.reach(W,'r',sh['r']+L*np.array([-.60,.10,.52]),(-.45,-.85,-.1));s.aim(W,'r',(-.25,.92,.10),(.80,.15,.25));s.curl(W,'r',(14,20,14),(4,6,6))
  elif s.name=='dark_knight':
   # the axe low in the left hand, its head out to the side; the haft passes behind the hips. Right hand high, fingers spread
   at,ax=s.carry[0 if raise_hand else 1];s.reach(W,'l',sh['l']+L*np.array(at),(.5,-.1,-.85));ax=un(ax);s.aim(W,'l',(.30,-.94,-.10),ax)
   s.held.append(('Regent',s.fist(W,'l',ax,HAFT['Regent']),basis(np.cross(ax,un((.36,.12,-.93))),ax)))
   if raise_hand:s.reach(W,'r',sh['r']+L*np.array([-.62,.60,.24]),(-.75,-.65,-.05));s.aim(W,'r',(-.12,.98,.05),(.95,.10,.15));s.curl(W,'r',(-4,8,8),(-6,0,4))
  if s.name=='ragecleaver' and not raise_hand:      # free arm close to the body, swings against the legs from the shoulder, the hand trails a little
   w=2*np.pi*c;g=np.cos(w);t=np.cos(w-.5);s.reach(W,'r',sh['r']+L*un((-.30,-.93,.05+.36*g))*(.965-.02*g),(-.25,-.1,-1));s.aim(W,'r',(-.26,-.90,.10+.42*t),(.25,.1,.95))
  if not raise_hand and s.name not in('wrath_knight','horned_knight'):s.curl(W,'r',(24,32,20),(8,12,10))      # free hand, relaxed
  return W
 def drape(s,W,room=.025):
  """the wrath knight's long skirt gives way to his legs: each hanging strip swings out until the leg behind it is covered (in front as it was in the bind pose)"""
  if not hasattr(s,'_leg'):
   w=sum(((s.J==s.ix(n+q))*s.W).sum(1) for n in ('calf_','thigh_') for q in 'lr');s._leg=np.where((w>.6)&(s.V[:,1]<.95))[0]
  def look(M,ch):
   c=s.at(M,'pelvis');P=[M[j][:3,3].copy() for j in ch];P.append(P[-1]+(P[-1]-P[-2])*.7);return c,P
  def ahead(X,p,o,side,wide):
   m=(abs(X[:,1]-p[1])<.10)&(abs((X-p)@side)<wide);return ((X[m]-p)@o).max() if m.any() else -9.
  B=s.skin(s.T)[0][s._leg];L=s.skin(W)[0][s._leg];G=W[s.ix('pelvis')][:3,:3]@s.T[s.ix('pelvis')][:3,:3].T
  for a in (14,18,22,26,30,34):
   ch=[s.names.index(f'Bone_0{a-i}') for i in range(4)];c,P=look(s.T,ch);o=un((P[2]-c)*[1,0,1]) if a<20 else np.array([0,0,-1. if a<30 else 1.]);wide=.27 if 20<a<30 else .13;sd=np.cross([0,1,0],o);g0=[ahead(B,p,o,sd,wide) for p in P]
   o2=un((G@o)*[1,0,1]);s2=np.cross([0,1,0],o2);c,Q=look(W,ch);T=[]
   for p,g in zip(Q,g0):T.append(p+o2*np.clip(ahead(L,p,o2,s2,wide)-(max(g,-room) if a>=30 else -room),0,.45))
   for i in range(4):
    p=W[ch[i]][:3,3];e=W[ch[i+1]][:3,3] if i<3 else p+W[ch[3]][:3,:3]@s.T[ch[3]][:3,:3].T@(P[4]-P[3])
    s.rotate(W,ch[i],R.align_vectors([un(T[i+1]-p)],[un(e-p)])[0].as_matrix())
  return W
 def ready(s,t=0.,raise_hand=True):
  W=s.retarget('Idle_Loop',t%libs()[0].length('Idle_Loop'));s.chest(W,6)
  for q,d in (('l',1),('r',-1)):s.turn(W,'thigh_'+q,5*d,(0,0,1));s.turn(W,'foot_'+q,-5*d,(0,0,1))
  if s.name=='ragecleaver':sway(s,W,t/libs()[0].length('Idle_Loop'),**STAND)
  return s.floor(s.arm(W,raise_hand))
 def floor(s,W):
  y=W[0][1,3];W=super().floor(W);d=W[0][1,3]-y;s.held=[(n,p+[0,d,0],B) for n,p,B in s.held];return W
 def walk_armed(s,c):
  W=s.retarget('Walk_Loop',(c%1.)*libs()[0].length('Walk_Loop'));s.chest(W,9)
  if s.name=='ragecleaver':s.stroll(W,c);sway(s,W,c,**WALK)
  return s.floor(s.arm(W,False,c))
 def paint(s):
  """colour of every small facet, from the texture"""
  if not hasattr(s,'_paint'):
   from light import pbr
   u=np.einsum('ijk,ikl->ijl',s.at3,s.uv[s.F][s.tri]);h,w=s.cmap.shape[:2];C=0
   for q in ((1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6)):p=np.einsum('k,nkj->nj',np.array(q),u);C=C+s.cmap[(p[:,1]%1*h).astype(int)%h,(p[:,0]%1*w).astype(int)%w]**2.2
   C=C/4;r,g,b=C.T;cape=(r>=g)&(r>=b)&(C@[.3,.59,.11]<.18)&(g<.62*r)&(b<.4*r)&(s.name=='furnace_knight')      # his cape shares triangles with the collar: decided per facet
   l=C@np.array([.21,.72,.07])[:,None]+1e-4      # as for the orcs: dark parts are lifted most, or they turn black in the full light
   k=dict(king_knight=.22,ragecleaver=.24).get(s.name)
   if k:C=C+k*(l.reshape(-1,1)-C)      # the strong light would turn dark red into signal red
   if s.name in('horned_knight','furnace_knight'):      # and yellow into orange, amber into red: more green, a little less colour
    r,g,b=C.T;w=np.clip((r-b)/(r+1e-6)*1.6-.5,0,1)*(r>=g)*(g>=b)*(g>.2*r);C=C.copy();C[:,1]+=(.20 if s.name=='horned_knight' else .25)*w*(r-g);C[:,0]*=1-.10*w;C+=(.14*w)[:,None]*(C@np.array([.21,.72,.07])[:,None]-C)
   C=np.minimum(C*LIFT[s.name]*l**-.32,.8);m=np.stack([np.bincount(s.tri,q) for q in C.T],1)/np.bincount(s.tri)[:,None];r,g,b=m.T;hi=m.max(1);dull=(hi-m.min(1))/(hi+1e-6)
   soft=((g<=np.minimum(r,b))&(b>.7*r)&(dull>.38))|((b>=hi)&(dull>.25)&(g<.8*b))|((r>=hi)&(g<.42*r)&(b<.5*r))      # purple, navy and red are cloth and hair: chalk, or they gleam like steel
   if s.name=='lion_knight':soft|=(r>=hi)&(hi>.25)                                                                  # his skin too
   if s.name=='ragecleaver':red=(r>=hi)&(dull>.45);soft|=red;C=np.where(red[s.tri][:,None],C*.78,C)      # skin, hair and cloth; bone and iron stay hard and light
   C=np.where((soft[s.tri]|cape)[:,None],pbr(C,.95),C);s._paint=np.repeat(C,3,0)
  return s._paint
 def soup(s,W):
  """flat facets, big triangles cut until no edge is longer than FINE (a little more on the heaviest knights), so the painted scratches, rivets and edges stay readable; weapon included: positions, normals, colours"""
  v=np.einsum('ijk,ikl->ijl',s.at3,s.skin(W)[0][s.F][s.tri]);n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12;X=[[v.reshape(-1,3)],[np.repeat(n,3,0)],[s.paint()]]
  for name,p,B in s.held:
   v,m,c=next(g[2] for g in s.gear if g[1]==name)
   v=v-[0,GRIP[name],0]
   if name=='King':v,m=hang(v,m,B)
   for a,b in zip(X,(v@B.T+p,m@B.T,c)):a.append(b)
  return [np.concatenate(x) for x in X]
 # the names characters.py calls
 def stand(s,t=0.):return s.ready(t)
 def walk(s,c):return s.walk_armed(c)
_K={}
def load(n):
 if n not in _K:_K[n]=Knight(n)
 return _K[n]
