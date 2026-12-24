"""THE DRAGON: 5 m tall, 7.7 m long, moves written by hand.
 python dragon.py sheet turnaround.jpg | clip stand|walk|look|roar|fire|fly|turn out.mp4 [seconds] | check
In a scene:  d=Dragon();  d.show(d.walk(c),loc,facing);  done(matte=True)
 walk(c): c = steps in cycles; move loc by STRIDE metres per cycle or the feet slide.   stand(t), fly(t): t = seconds
 look_(t) 0..LOOKT, roar(t) 0..ROAR, fire(t) 0..FIRE seconds: play once, start and end in the same pose
 flames:   B=d.breath(lambda t:(d.fire(t),loc,facing),F_ON,F_OFF,floor=loc[1]);  each frame B.draw(t) before done()
 flying round:   M,f=d.steer(t,way);  d.show(M,along(way,t),f)      way(t) = heading in degrees, + = to his left. The head goes first
"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__));A_=[os.path.abspath(a) if a.endswith(('.jpg','.mp4')) else a for a in sys.argv[1:]]
sys.path.insert(0,HERE);import clip as C,mouth
from light import *
from scipy.spatial.transform import Rotation as Ro
STRIDE=1.5;DUTY=.66;CYCLE=1.5;FLAP=1.15                                    # metres, share of the time a foot is down, seconds, seconds
E=lambda x=0,y=0,z=0:Ro.from_euler('zyx',[z,y,x],degrees=True).as_matrix() # x: nose down / tail up, y: look to his left, z: roll
_u=lambda v:v/(np.linalg.norm(v)+1e-12)
ez=lambda u:u*u*(3-2*u)
from scipy.interpolate import PchipInterpolator as _P
def loop_(*keys):
 "a curve through (moment in the cycle, value) that repeats; uneven on purpose, a body never moves in clean waves"
 x,y=np.array(sorted(keys),float).T;f=_P(np.r_[x-1,x,x+1],np.r_[y,y,y]);return lambda c:float(f(c%1))
def soft_(f,c,w=.09):return sum(f(c+w*(i-3)/3)*(4-abs(i-3)) for i in range(7))/16   # loose parts: the same curve, rounder
def part_(*keys):f=_P(*np.array(keys,float).T);return lambda a:float(f(a))
# the walk: left hind lands at 0, left front .25, right hind .5, right front .75. Lengths in U, turns in degrees
HIP_Y=loop_((0,-0.0238),(.055,-0.0307),(.17,-0.0219),(.29,-0.0156),(.38,-0.0161),(.5,-0.0243),(.555,-0.0320),(.68,-0.0210),(.80,-0.0148),(.89,-0.0157))
CHEST_Y=loop_((.25,-0.0201),(.305,-0.0261),(.42,-0.0186),(.54,-0.0131),(.63,-0.0136),(.75,-0.0196),(.805,-0.0251),(.92,-0.0177),(.05,-0.0126),(.14,-0.0135))
HIP_X=loop_((0,-0.0049),(.05,0.0009),(.14,0.0082),(.32,0.0068),(.5,0.0049),(.55,-0.0009),(.64,-0.0088),(.82,-0.0068))
CHEST_X=loop_((.25,-0.0030),(.30,0.0008),(.39,0.0051),(.57,0.0038),(.75,0.0030),(.80,-0.0008),(.89,-0.0047),(.07,-0.0038))
PITCH=loop_((.98,-2.7200),(.05,-2.0400),(.165,3.5360),(.32,0.4080),(.48,-2.4480),(.555,-1.6320),(.675,2.9920),(.83,0.1360))
TWIST=loop_((0,-4.4200),(.12,-3.6400),(.33,0.7800),(.5,4.1600),(.63,3.5100),(.84,-0.9100))
TILT=loop_((.96,-3.6800),(.04,-2.2400),(.15,3.0400),(.33,1.7600),(.46,3.6800),(.54,2.2400),(.65,-3.3600),(.84,-1.9200))
POP=loop_((0,0.0132),(.05,0.0164),(.12,0.0172),(.30,0.0132),(.45,0.0048),(.62,-0.0008),(.80,-0.0008),(.93,0.0016))      # shoulder blade, 0 = that front paw lands
ELBOW=loop_((0,6.),(.055,8.),(.13,-1.),(.19,2.),(.26,0.),(.66,-1.),(.83,-6.),(.95,6.))
TOES=loop_((0,8.),(.08,9.),(.5,8.),(.66,0.),(.75,-5.),(.92,-5.),(.975,2.))
SW_Z=part_((0,0),(.14,.045),(.45,.52),(.72,.94),(.87,1.025),(1,1));SW_Y=part_((0,0),(.18,.45),(.42,1.),(.68,.90),(.87,.52),(1,0));SW_X=part_((0,0),(.45,1),(.8,.45),(1,0))
RISE,LEVEL=.044,8.                                                         # hips this much higher than in the file (U), back tipped level by this many degrees: he stands on his hind legs instead of squatting
UNDER={'rear':.020,'front':.0}                                             # planted feet stand this much further in than at rest
STEADY=loop_((0.0000,1.03),(0.0833,0.28),(0.1667,0.73),(0.2500,0.92),(0.3333,0.33),(0.4167,-1.23),(0.5000,-0.94),(0.5833,-0.30),(0.6667,-0.85),(0.7500,-1.03),(0.8333,-0.33),(0.9167,1.40))                                                 # lean of the neck that keeps the head on one line while the body rolls
def keys_(*keys):f=_P(*np.array(keys,float).T);a,b=keys[0][0],keys[-1][0];return lambda t:float(f(min(max(t,a),b)))
# the neck is one heavy arm driven from the shoulders: how steep it stands at 4 places from chest to head (degrees above level; at rest 73,106,115,88),
# how far it turns to his left at the shoulders and at the top, where the head points (nose down, left, roll). The head leads, the shoulders come last
REST4=(73,106,115,88)
class Neck:
 "poses in time: (t, (4 steepnesses), (turn low, turn high), (nose down, extra left, roll))"
 def __init__(s,*P,lead=.10):
  T=[p[0] for p in P];s.lead=lead;s.f=[[keys_(*[(p[0],p[k][i]) for p in P]) for i in range(len(P[0][k]))] for k in (1,2,3)];s.T=T[-1]
 def __call__(s,t):
  a,b,c=s.f;L=s.lead;return [f(t-L*(1-i/3.)) for i,f in enumerate(a)],(b[0](t-L),b[1](t-.3*L)),tuple(f(t+.4*L) for f in c)
P0=(REST4,(0,0),(2,0,0))
LOOKS=Neck((0,)+P0,(.35,(73,108,117,90),(0,3),(6,6,0)),(1.15,(64,96,106,86),(16,38),(0,16,-7)),(1.9,(63,95,105,85),(17,40),(1,15,-7)),(2.05,(64,97,108,88),(16,39),(4,14,-6)),
 (2.9,(34,38,30,14),(2,4),(10,2,3)),(3.55,(30,34,24,8),(-20,-34),(2,-12,7)),(4.35,(31,35,25,9),(-21,-35),(1,-13,7)),(4.55,(33,38,30,14),(-20,-33),(5,-11,5)),(5.5,(72,108,120,94),(-3,-5),(10,-2,1)),(6.1,(74,107,116,89),(0,0),(3,0,0)),(6.5,)+P0)
LOOKT=6.5
TAILUP=30.
# the roar, seconds: chin on the chest, lunge down and forward, hold and shake, heavy way back
ROAR=6.
ROARN=Neck((0,)+P0,(.35,(74,106,113,84),(0,0),(8,0,0)),(1.15,(84,124,122,66),(-5,-9),(38,-3,3)),(1.38,(85,126,123,64),(-5,-10),(41,-3,3)),(1.78,(38,26,17,12),(4,6),(-26,2,-3)),(1.95,(42,33,24,16),(3,5),(-20,1,-2)),(2.6,(39,29,20,15),(8,13),(-24,3,-6)),(3.7,(42,33,24,18),(-6,-12),(-22,-3,5)),(4.15,(40,46,46,36),(-4,-7),(-4,-2,3)),(5.1,(75,110,120,92),(0,0),(9,0,0)),(5.6,(74,107,115,88),(0,0),(3,0,0)),(6,)+P0,lead=.07)
R_JAW=keys_((0,0),(.55,0),(.85,9),(1.1,7),(1.35,11),(1.44,14),(1.76,54),(1.95,48),(2.6,52),(3.5,47),(3.9,24),(4.1,20),(4.45,0),(6,0))
R_CHEST=keys_((0,0),(1.15,-8),(1.36,-9),(1.76,17),(2.,14),(3.7,13),(4.9,-1),(6,0))
R_DOWN=keys_((0,0),(1.2,.02),(1.38,.0),(1.80,-.34),(1.98,-.27),(3.7,-.27),(4.9,.02),(6,0))       # metres: the chest goes down and forward with the lunge
R_FORE=keys_((0,0),(1.2,-.22),(1.4,-.24),(1.78,.30),(2.,.23),(3.7,.22),(4.9,-.02),(6,0))
R_WING=keys_((0,0),(1.15,-3),(1.4,-3),(1.95,15),(2.2,12),(3.6,11),(4.9,-1),(6,0))
R_SHAKE=keys_((0,0),(.8,0),(1.0,.35),(1.4,.4),(1.6,0),(1.85,1),(3.3,.8),(3.9,0),(6,0))
# breathing fire: long breath in (the throat starts to glow), lunge, a jet while the neck swings from one side to the other, mouth shut, settle
FIRE=7.2;F_ON,F_OFF=1.86,4.75
FIREN=Neck((0,)+P0,(.4,(74,106,113,84),(0,2),(6,0,0)),(1.35,(88,130,124,58),(8,15),(30,3,-3)),(1.55,(89,131,125,56),(8,16),(32,3,-3)),(1.92,(42,32,20,8),(17,30),(-20,4,-5)),(2.15,(46,38,27,14),(17,31),(-15,4,-5)),(2.7,(44,36,24,11),(12,22),(-16,3,-3)),(4.2,(45,37,25,13),(-15,-27),(-17,-4,5)),(4.75,(47,40,28,15),(-18,-32),(-14,-4,5)),(5.1,(46,52,52,38),(-15,-26),(8,-2,3)),(6.1,(76,111,120,92),(-2,-3),(9,0,0)),(6.7,(74,107,115,88),(0,0),(3,0,0)),(7.2,)+P0,lead=.08)
F_JAW=keys_((0,0),(.9,0),(1.3,7),(1.55,9),(1.90,45),(2.1,40),(4.6,41),(4.8,34),(5.05,8),(5.3,12),(5.7,0),(7.2,0))
F_CHEST=keys_((0,0),(1.35,-10),(1.55,-11),(1.95,15),(2.2,12),(4.7,11),(5.9,-1),(7.2,0))
F_DOWN=keys_((0,0),(1.35,.04),(1.55,.03),(1.98,-.24),(2.2,-.17),(4.7,-.17),(5.9,.02),(7.2,0))
F_FORE=keys_((0,0),(1.35,-.26),(1.57,-.28),(1.96,.22),(2.2,.13),(4.7,.10),(5.9,-.02),(7.2,0))
F_WING=keys_((0,0),(1.35,-3),(1.57,-3),(2.1,15),(2.4,12),(4.7,11),(6.,-1),(7.2,0))
F_SHAKE=keys_((0,0),(1.8,0),(2.0,.55),(4.6,.5),(5.0,0),(7.2,0))
# one wing beat, 0 = wings highest. Down fast and deep with the tips bent up by the air; on the way up the wrists lead and the hand hangs
BEAT=1.9
W_ARM=loop_((0,50),(.10,44),(.22,12),(.34,-24),(.44,-38),(.54,-32),(.66,2),(.78,34),(.90,49))
W_FORE=loop_((0,50),(.10,48),(.23,18),(.36,-26),(.47,-48),(.56,-40),(.67,4),(.79,42),(.91,54))
W_IN=loop_((0,40),(.10,50),(.24,31),(.37,-14),(.49,-52),(.60,-62),(.70,-42),(.81,-6),(.92,24))
W_OUT=loop_((0,34),(.10,52),(.24,40),(.37,-4),(.50,-54),(.61,-74),(.72,-60),(.83,-22),(.93,14))
W_FOLD=loop_((0,.10),(.12,0),(.45,0),(.58,.45),(.70,1),(.82,.75),(.93,.28))
W_HUMP=loop_((0,-.75),(.14,-.9),(.30,.1),(.46,.95),(.58,.85),(.76,-.1),(.90,-.6))                          # the back arches when the wings are low, hangs through when they are high
W_BOB=loop_((0,-.55),(.12,-1),(.30,-.1),(.48,.85),(.58,1),(.76,.35),(.90,-.25))
def swing_(a,b):
 a,b=_u(a),_u(b);v=np.cross(a,b);s=np.linalg.norm(v);return np.eye(3) if s<1e-9 else Ro.from_rotvec(v/s*np.arctan2(s,a@b)).as_matrix()
def frame_(d,n):d=_u(d);n=_u(n-(n@d)*d);return np.stack([d,n,np.cross(d,n)],1)
WING={'L':('spine_06','spine_12','spine_11',('spine_27','spine_26','spine_25'),('spine_30','spine_29','spine_28'),('spine_32','spine_31'),('spine_34','spine_33')),
      'R':('spine_05','spine_08','spine_07',('spine_17','spine_16','spine_15'),('spine_20','spine_19','spine_18'),('spine_22','spine_21'),('spine_24','spine_23'))}
NECK=tuple('neck_%02d'%i for i in range(1,11));TAIL=('tail_01','tail_02','tail1','tail2','tail_05','tail4','tail_07')          # a snake's neck: ten joints, then `head`
NEWP={'spine_04': (0.0, np.float64(1.793), np.float64(1.624)), 'chest': (0.0, np.float64(1.995), np.float64(2.12)), 'neck_01': (0.0, np.float64(2.292), np.float64(2.286)), 'neck_02': (0.0, np.float64(2.525), np.float64(2.267)), 'neck_03': (0.0, np.float64(2.696), np.float64(2.161)), 'neck_04': (0.0, np.float64(2.856), np.float64(2.023)), 'neck_05': (0.0, np.float64(3.033), np.float64(1.894))}                                   # rest places of the moved joints
BACK=1.;CAP=9.;SPIKE=.05;HEADZ=9.;SLACK=.0005;FREE=.5;STEER=(.95,.68,.42,1.15);FLY_HIPS=4.;FLY_CHEST=3.;FLY_NECK=(9,9,7,4);FLY_TAIL=(-3.,3.)
ez_=lambda u:(lambda u:u*u*(3-2*u))(np.clip(u,0,1))
class Dragon(C.Creature):
 stride=STRIDE;CYCLE=CYCLE
 def __init__(s,path=os.path.join(HERE,'cast','Dragon.glb'),height=5.):
  super().__init__(path,height);s.U=s.v[:,1].max()/.75;mouth.open_up(s);s._rig();n=len(s.names);s.i={x:i for i,x in enumerate(s.names)};s.par=[max((j for j in s.above[i] if j!=i),key=lambda j:len(s.above[j]),default=-1) for i in range(n)]
  s.order=sorted(range(n),key=lambda i:len(s.above[i]));s.p=s.pivot;s.U=s.v[:,1].max()/.75;s.sole={};s._supple();s._slack();T_=list(TAIL);s.back={a:degrees(np.arctan2(s.p[s.i[b]][1]-s.p[s.i[a]][1],s.p[s.i[a]][2]-s.p[s.i[b]][2])) for a,b in zip(T_,T_[1:])};s.back[T_[-1]]=s.back[T_[-2]];c=s.c.reshape(-1,3,3).mean(1);m=c.max(1,keepdims=True);s.pale=c*np.where(m>.40,(.40+.40*(m-.40))/m,1.)     # U: metres per unit of the original file; pale: the white belly held back so it does not glow
 def _rig(s):
  """the owner's drawing: the spine runs low through the chest and the neck starts right behind the breast plate, so the chest goes down with the neck instead of sticking out"""
  i=lambda n:s.names.index(n);ch=list(NECK)+['head'];p=s.pivot;s.rise={a:degrees(np.arctan2(*(p[i(b)]-p[i(a)])[[1,2]])) for a,b in zip(ch,ch[1:])}
  new=len(s.names);s.names=list(s.names)+['spine_04'];c=i('chest');s.above=[set(a)|({new} if c in a else set()) for a in s.above]+[set(s.above[i('spine_03')])|{new}]
  s.pivot=np.vstack([p,NEWP['spine_04']])
  for n,q in NEWP.items():s.pivot[i(n)]=q
  J=[i(n) for n in ('spine2','spine_03','spine_04','chest')+NECK];K=s.pivot[J+[i('head')]][:,1:];core=J[1:3]+J[3:]                 # the line, seen from the side
  v,first,back=np.unique(s.v.round(4),axis=0,return_index=True,return_inverse=True);back=back.ravel();W=np.zeros((len(v),new+1));np.add.at(W,(np.repeat(np.arange(len(v)),4),s.j[first].ravel()),s.w[first].ravel())
  t=np.linspace(0,len(K)-1,40*(len(K)-1)+1);from scipy.interpolate import PchipInterpolator as Pc
  L=np.stack([np.interp(t,np.arange(len(K)),K[:,k]) for k in (0,1)],1);share=W[:,core].sum(1);at=np.flatnonzero(share>.01)
  x=v[at][:,1:].copy();back_=np.clip(np.interp(x[:,0],K[4:,0],K[4:,1])-x[:,1]-.25,0,CAP)*np.clip((x[:,0]-2.1)/.4,0,1)*np.maximum(np.clip((3.35-x[:,0])/.5,0,1),np.clip((np.abs(v[at][:,0])-.25)/.15,0,1));x[:,0]-=BACK*back_            # skin on the withers stays with the back, or it is thrown up in a hump
  D=((x[:,None]-L[None])**2).sum(2);w=np.exp(-(D-D.min(1,keepdims=True))/(2*.20**2));u=(w*t).sum(1)/w.sum(1)                # where along the line this bit of skin belongs, softly
  keep=np.clip((u-9.2)/1.2,0,1)                                                       # the upper neck and the head keep the skin they had
  B=np.zeros((len(at),len(J)))
  for k in range(len(J)):
   up=1. if k==0 else ez_(u-k+.5);dn=0. if k==len(J)-1 else ez_(u-k-.5);B[:,k]=up-dn
  B[:,1]+=B[:,0];B[:,0]=0;N=W.copy();N[at[:,None],core]=(1-keep[:,None])*share[at][:,None]*B[:,1:]+keep[:,None]*W[at[:,None],core]
  # a spike on the back is stiff: it moves with the skin it grows from
  import scipy.sparse as sp
  T=back.reshape(-1,3);e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);e=np.concatenate([e,e[:,::-1]]);A=sp.csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(v),)*2);A.data[:]=1;A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A;m=v
  for _ in range(25):m=.5*m+.5*(A@m)
  tip=(np.linalg.norm(v-m,axis=1)>SPIKE)&(np.abs(v[:,0])<.42)&(v[:,1]>2.2)&(share>.6)&(v[:,2]<2.05);s.tips=v[tip];N0=N.copy();N0[tip]=0;w=(~tip).astype(float)
  for _ in range(80):N0[tip]=(A@N0)[tip];w[tip]=(A@w)[tip]
  g=tip&(w>.02);N[g]=N0[g]/N0[g].sum(1,keepdims=True)
  o=np.argsort(-N,1)[:,:4];q=np.take_along_axis(N,o,1);q/=q.sum(1,keepdims=True);new_=np.abs(N-W).max(1)>1e-6;new_&=v[:,2]<HEADZ;h=new_[back];s.j=s.j.copy();s.w=s.w.copy();s.j[h]=o[back][h];s.w[h]=q[back][h]                 # only what changed: the lips share their places but not their joints
 def _supple(s,r=.18):
  """the skin where the neck leaves the chest follows its joints softly, so the breast plate does not fold into a ledge when the neck goes low"""
  from scipy.spatial import cKDTree
  J=[s.i[n] for n in ('spine_03','spine_04','chest','clavicle.L','clavicle.R','neck_01','neck_02','neck_03','neck_04','neck_05','neck_06','neck_07','neck_08')];v,first,back=np.unique(s.v.round(4),axis=0,return_index=True,return_inverse=True);back=back.ravel()
  W=np.zeros((len(v),len(s.p)));np.add.at(W,(np.repeat(np.arange(len(v)),4),s.j[first].ravel()),s.w[first].ravel())
  ok=W[:,J].sum(1)>.98;k=ok&(v[:,1]>1.7)&(v[:,1]<3.75)&(v[:,2]>1.4);at=np.flatnonzero(k);src=np.flatnonzero(ok);T=cKDTree(v[src]);N=W.copy()
  fade=np.clip((v[at,1]-1.7)/.35,0,1)*np.clip((3.75-v[at,1])/.35,0,1)*np.clip((v[at,2]-1.4)/.45,0,1)
  for a,f,nb in zip(at,fade,T.query_ball_point(v[at],2.2*r)):
   q=src[nb];g=np.exp(-((v[q]-v[a])**2).sum(1)/(2*r*r));N[a]=(1-f)*W[a]+f*(g@W[q])/g.sum()
  o=np.argsort(-N[at],1)[:,:4];w=np.take_along_axis(N[at],o,1);w/=w.sum(1,keepdims=True);to=np.full(len(v),-1);to[at]=np.arange(len(at));m=to[back];h=m>=0;s.j=s.j.copy();s.w=s.w.copy();s.j[h]=o[m[h]];s.w[h]=w[m[h]]
  # and what still folds is evened out after the pose: smooth the posed skin, then put its own scales back on top
  import scipy.sparse as sp
  L=T.query_ball_point(v[src],.26);i=np.repeat(np.arange(len(src)),[len(x) for x in L]);j=np.concatenate(L).astype(int);g=np.exp(-((v[src][i]-v[src][j])**2).sum(1)/(2*.12**2));A=sp.csr_matrix((g,(i,j)),(len(src),)*2);A=sp.diags(1/np.asarray(A.sum(1)).ravel())@A
  pos=np.full(len(v),-1);pos[src]=np.arange(len(src));S=A[pos[at]]
  for _ in range(6):S=S@A
  s.even=(S,first[src],first[at],h,m[h],fade[:,None],v[at]-S@v[src])
 def _evened(s,v,M):
  S,src,at,h,m,f,d=s.even;x=v[at];B=sum(s.w[at,k,None,None]*M[s.j[at,k]][:,:,:3] for k in range(4));v[h]=((1-f)*x+f*(S@v[src]+np.einsum('nij,nj->ni',B,d)))[m];return v
 def _slack(s):
  """skin slides: where the neck leans away from the back a few scales would be pulled out long. Instead every scale of back and neck keeps its shape as well as it can and the pull is shared by all of them"""
  import scipy.sparse as sp;from scipy.sparse.linalg import splu
  v,first,back=np.unique(s.v.round(4),axis=0,return_index=True,return_inverse=True);back=back.ravel();n=len(v);W=np.zeros((n,len(s.names)));np.add.at(W,(np.repeat(np.arange(n),4),s.j[first].ravel()),s.w[first].ravel())
  J=[s.i[x] for x in ('hips','spine2','spine_03','spine_04','chest','clavicle.L','clavicle.R')+NECK+TAIL[:4]];fr=(W[:,J].sum(1)>FREE)&(v[:,1]>1.75)&(v[:,2]>-.9)&(v[:,1]<4.4)
  T=back.reshape(-1,3);e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);e=np.unique(np.sort(e,1),axis=0);e=e[(e[:,0]!=e[:,1])&(fr[e[:,0]]|fr[e[:,1]])]
  # scales that only touch (separate shells in the model) are held together by their nearest neighbours
  from scipy.spatial import cKDTree
  at=np.flatnonzero(fr);near=cKDTree(v).query_pairs(.05,output_type='ndarray');near=near[fr[near[:,0]]|fr[near[:,1]]];e=np.unique(np.concatenate([e,np.sort(near,1)]),axis=0)
  w=1/np.maximum(np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1),.02);m=len(e);D=sp.csr_matrix((np.r_[np.ones(m),-np.ones(m)],(np.r_[np.arange(m),np.arange(m)],np.r_[e[:,0],e[:,1]])),(m,n));Q=(D.T@sp.diags(w)).tocsr()
  L=(Q@D).tocsr();rest=np.flatnonzero(~fr);hold=sp.diags(SLACK*L.diagonal()[at])
  s.slack=(splu((L[at][:,at]+hold).tocsc()),L[at][:,rest],Q[at],hold,first,at,rest,e,v,fr[back],np.cumsum(fr)[back]-1)
 def _slid(s,v,M):
  S,Lr,Q,hold,first,at,rest,e,r,h,to=s.slack;x=v[first];f=first;B=sum(s.w[f,k,None,None]*M[s.j[f,k]][:,:,:3] for k in range(4));a,_,c=np.linalg.svd(B);B=a@c
  d=r[e[:,0]]-r[e[:,1]];g=np.einsum('nij,nj->ni',.5*(B[e[:,0]]+B[e[:,1]]),d);y=S.solve(np.asarray(Q@g+hold@x[at]-Lr@x[rest]));v=v.copy();v[h]=y[to[h]];return v
 def _sole(s,k):
  """points under the paw, seen from the foot joint"""
  if k not in s.sole:
   kind,sd=k.split('.');f=s.i[f'{kind}Foot.{sd}'];own=[j for j in range(len(s.p)) if f in s.above[j]]+([s.i[n] for n in ('frontLeg.%s_%02d'%(sd,q) for q in range(7,13)) if n in s.i] if kind=='front' else [])
   v=s.v[np.isin(s.j[np.arange(len(s.j)),s.w.argmax(1)],own)];s.sole[k]=np.unique(v[v[:,1]<s.p[f][1]].round(4),axis=0)-s.p[f]
  return s.sole[k]
 def steps(s):
  """(foot joint, moment in the cycle it lands, share of the cycle it is down, the middle of its sole at rest)"""
  return [(s.i['%sFoot.%s'%tuple(k.split('.'))],ph,DUTY,(s.p[s.i['%sFoot.%s'%tuple(k.split('.'))]]+s._sole(k).mean(0)-arr([(1 if k[-1]=='L' else -1)*UNDER[k[:-2]]*s.U,0,0]))*[1,0,1]) for k,ph in (('rear.L',0.),('front.L',.25),('rear.R',.5),('front.R',.75))]
 def solve(s,R,move=(0,0,0),feet=None,wings=None,ground=True,slip={},link=False):
  """R {joint: 3x3 turn on top of the parent}, move of the hips, feet {'rear.L':(place of the foot joint, shin turn, paw turn)...}, wings {'L':(arm,forearm,finger1,finger2 directions, up)} -> 4x4 per joint"""
  R=dict(R);half=Ro.from_rotvec(.5*Ro.from_matrix(R.get('chest',np.eye(3))).as_rotvec()).as_matrix();R['spine_04']=R['chest']=half               # the low spine shares the bend
  G=[None]*len(s.p);hold={};own={s.i[k[1:]]:v for k,v in R.items() if k[0]=='@'}                    # '@joint': this joint's direction in the world, whatever its parent does
  def put(j,rot,at):G[j]=(rot,at-rot@s.p[j])                              # joint j turned by rot, sitting at 'at'
  at=lambda q,j:G[q][0]@s.p[j]+G[q][1]
  def legs(k):
   kind,sd=k.split('.');a,b,c,f=[s.i[f'{kind}{x}.{sd}'] for x in ('Upr','Lwr','Horselink','Foot')];q=s.par[a];h=at(q,a);goal,shin,paw,*el=feet[k];goal=goal+arr([0,max(0,-(goal[1]+(s._sole(k)@E(paw).T)[:,1].min())) if ground else 0,0]);Rq=G[q][0]
   if link and kind=='rear':                                            # one tendon: the hock turns as much as the thigh does
    l1,l2=np.linalg.norm(s.p[b]-s.p[a]),np.linalg.norm(s.p[c]-s.p[b]);r0=s.p[b]-s.p[a];a0=np.arctan2(r0[2],-r0[1]);hk=s.p[c]-s.p[a];bow=l1*np.sin(a0-np.arctan2(hk[2],-hk[1]))
    def off(x):
     w=goal+E(x)@(s.p[c]-s.p[f]);d=w-h;D=min(np.linalg.norm(d),(l1+l2)*.999);D=max(D,abs(l1-l2)*1.02);th=np.arctan2(d[2],-d[1])+np.arccos(np.clip((l1*l1+D*D-l2*l2)/(2*l1*D),-1,1));return -degrees(th-a0)-x
    X=np.arange(-45,80,2.5);V=[off(x) for x in X];Z=[X[i]+2.5*V[i]/(V[i]-V[i+1]) for i in range(len(X)-1) if V[i]*V[i+1]<=0];s.tie=getattr(s,'tie',[]);s.tie.append((k,shin,Z));shin=link*(min(Z,key=lambda z:abs(z-shin)) if Z else X[np.argmin(np.abs(V))])+(1-link)*shin
   seg=s.p[c]-s.p[f];w=goal+E(shin)@seg;l1,l2=np.linalg.norm(s.p[b]-s.p[a]),np.linalg.norm(s.p[c]-s.p[b]);d=w-h;D=np.linalg.norm(d);s.reach=max(getattr(s,'reach',0),D/(l1+l2))
   if D>(l1+l2)*.999:w=h+d/D*(l1+l2)*.999;d=w-h;D=(l1+l2)*.999;goal=w-E(shin)@seg
   D=max(D,abs(l1-l2)*1.02);x=(l1*l1-l2*l2+D*D)/(2*D);y=np.sqrt(max(l1*l1-x*x,0));e=_u(d);b0=s.p[c]-s.p[a];o=s.p[b]-s.p[a];o=o-(o@_u(b0))*_u(b0);o=swing_(b0,d)@o;o=_u(o-(o@e)*e);o=Ro.from_rotvec(e*radians(el[0] if el else 0)).as_matrix()@o;s.straight=getattr(s,'straight',{});s.straight[k]=D/(l1+l2);kn=h+e*x+o*y
   put(a,swing_(Rq@(s.p[b]-s.p[a]),kn-h)@Rq,h);put(b,swing_(Rq@(s.p[c]-s.p[b]),w-kn)@Rq,kn);put(c,E(shin),w);put(f,E(paw),goal);hold[f]=1;hold[b]=hold[c]=1
   return goal
  def wing(sd):
   r,el,wr,f1,f2,c1,c2=[s.i[x] if isinstance(x,str) else [s.i[y] for y in x] for x in WING[sd]];arm,fore,d1,d2=[_u(arr(x,float)) for x in wings[sd][:4]];up=arr(wings[sd][4],float);up=np.stack([up]*4) if up.ndim==1 else up;P=s.p;sg=1 if sd=='L' else -1
   n0=_u(np.cross(P[wr]-P[el],P[f1[2]]-P[wr]))*sg;T=lambda a,b,d,q=0:frame_(d,up[q])@frame_(P[b]-P[a],n0).T
   put(r,T(r,el,arm),at(s.par[r],r));put(el,T(el,wr,fore,1),at(r,el));put(wr,T(el,wr,fore,1),at(el,wr))
   for f,d,q_ in ((f1,d1,2),(f2,d2,3)):
    Q=T(f[0],f[2],d,q_)
    for j in f:put(j,Q,at(s.par[j],j));hold[j]=1
   hold[el]=hold[wr]=1
  wr={s.i[WING[k][0]]:k for k in (wings or {})};lg={s.i[k.split('.')[0]+'Upr.'+k.split('.')[1]]:k for k in (feet or {})}
  for j in s.order:
   if j in hold:continue
   q=s.par[j]
   if j in wr:wing(wr[j]);continue
   if j in lg:legs(lg[j]);continue
   a=at(q,j) if q>=0 else s.p[j]+arr(move,float);a=a+slip.get(s.names[j],0);r=(G[q][0] if q>=0 else np.eye(3))@R.get(s.names[j],np.eye(3))
   if j in own:r=own[j]
   if s.names[j]=='head' and 'look' in R:r=R['look']                        # the head keeps its own direction, whatever the neck does
   put(j,r,a)
  M=np.zeros((len(G),3,4))
  for j,(r,t) in enumerate(G):M[j,:,:3]=r;M[j,:,3]=t
  # the snout hangs half on the last neck joint, half on the head; the jaw turns from there
  Q=lambda B,j,r:np.c_[B[:,:3]@r,B[:,:3]@(s.p[j]-r@s.p[j])+B[:,3]];M[s.i['jaw']]=Q((M[s.i['head']]+M[s.i['neck_10']])/2,s.i['jaw'],E(R.get('open',0.)));M[s.i['tongue']]=Q(M[s.i['jaw']],s.i['tongue'],E(-R.get('curl',0.)))
  # toes hang on the paw; front toes are children of the wrist in this rig
  for sd in 'LR':
   f=s.i['frontFoot.'+sd]
   for k in range(7,13):
    if 'frontLeg.%s_%02d'%(sd,k) in s.i and feet:
     j=s.i['frontLeg.%s_%02d'%(sd,k)];M[j]=M[f];sp=feet['front.'+sd][4] if len(feet['front.'+sd])>4 else 0
     if sp:
      sg=(1 if sd=='L' else -1)*(-1 if k<9 else 1);o=s.p[s.i['frontLeg.%s_%02d'%(sd,(k+1)//2*2)]];Q=E(0,sg*sp);M[j]=np.c_[M[f][:,:3]@Q,M[f][:,:3]@(o-Q@o)+M[f][:,3]]
  return M
 def corners(s,M):
  v=np.c_[mouth.tuck(s,M),np.ones(len(s.v))];return s._slid(s._evened(sum(s.w[:,k,None]*np.einsum('nij,nj->ni',M[s.j[:,k]],v) for k in range(4)),M),M)*s.k
 def show(s,M,loc=(0,0,0),f=(0,0,1.)):
  f=_u(arr([f[0],0,f[2]],float));v=s.corners(M);v=v[:,:1]*np.cross(Y,f)+v[:,1:2]*Y+v[:,2:]*f+arr(loc,float)
  q=v.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
  mesh(v,np.repeat(n,3,0),np.arange(len(v)).reshape(-1,3),np.repeat(s.pale,3,0))
 def rest(s):return {k:(s.p[s.i['%sFoot.%s'%tuple(k.split('.'))]].copy(),0.,0.) for k in ('rear.L','rear.R','front.L','front.R')}
 def _line(s,R,t,neck=(0,0),snake=(3.5,3.5),tail=5.,per=4.,lift=0.,arch=0.,look=None):
  """neck and tail as one wave that runs outwards, like a snake. neck: lean of the whole neck (nose down, to his left) in degrees;
  snake: height of the wave per joint (up-down, side to side); arch: + = a deeper S; look: (x,y,z) where the head points, it stays steady while the neck winds"""
  m=len(NECK)
  for i,n in enumerate(NECK):
   u=i/(m-1.);e=.45+.55*sin(pi*min(1,u*1.25+.1));w=2*pi*(t/per-.06*i)                 # the wave starts small at the shoulders
   R[n]=E(neck[0]/m+snake[0]*e*sin(2*w+.6)*.55+arch/m*cos(pi*u)*2,neck[1]/m+snake[1]*e*sin(w))
  if look is not None:R['look']=E(*look)
  for i,n in enumerate(TAIL):R[n]=E(lift/7+.7*sin(2*pi*(t/per-.1*i)),tail/3*sin(2*pi*(t/per-.11*i)))
  return R
 def _neck(s,R,el,az=(0,0),look=(0,0,0),shake=None):
  ch=[s.i[n] for n in NECK]+[s.i['head']];f=_P((0,1/3.,2/3.,1.),el);m=len(NECK)
  for i,n in enumerate(NECK):
   r=s.rise[n];u=i/(m-1.);q=ez(u);R['@'+n]=E(0,az[0]*(.35+.65*min(1,u*2.2))+(az[1]-az[0])*q)@E(r-float(f(u)))@E(0,0,look[2]*.5*q)
   if shake:R['@'+n]=R['@'+n]@E(shake(6.3,-.5*i)*.35*u,shake(5.1,1-.5*i)*.45*u)
  sh=(1.1*shake(6.3),.9*shake(5.1,1),1.3*shake(5.7,2)) if shake else (0,0,0);R['look']=E(0,az[1]+look[1]+sh[1])@E(look[0]+sh[0])@E(0,0,look[2]+sh[2]);return R
 def _wingrest(s,R,a,b=0.):
  for sd,sg in (('L',1),('R',-1)):
   r,el,w,f1,f2,_,_=WING[sd];R[r]=E(0,0,sg*a);R[w]=E(b);R[f1[0]]=E(0,0,-sg*a*.6)
  return R
 def stand(s,t):
  b=sin(2*pi*t/3.6);turn=0;T_=lambda q:26*np.tanh(2.4*sin(2*pi*q/8.6)+.5*sin(2*pi*q/5.3+1));R=s._line({},t,(1.5*b,1.5*turn),(0,0),7,5.2,2.5,10);R['spine_03']=E(-.6*b);R['chest']=E(.5*b);s._wingrest(R,1.6*b+1.,.8*b)
  R['hips']=E(LEVEL);R['chest']=E(-.65*LEVEL)@R['chest'];R['neck_01']=E(-.35*LEVEL)@R['neck_01'];R['tail_01']=E(-1.45*LEVEL)@R['tail_01']
  for n,x in zip(TAIL[1:],(-1.5,0,1.5,2.5,2.,1.)):R[n]=R[n]@E(x)
  s._neck(R,(73+1.2*b,106+1.5*b,115+.05*abs(T_(t)),88),(.35*T_(t-.28),.8*T_(t-.08)),(3+1.5*sin(2*pi*t/3.6-.8),.35*T_(t),-.12*T_(t)))
  return s.solve(R,(0,RISE*s.U-.125+.018*b,0),s.rest(),link=.9)
 def _up(s,R):
  R['hips']=E(LEVEL)@R.get('hips',np.eye(3));R['chest']=E(-.65*LEVEL)@R['chest'];R['neck_01']=E(-.35*LEVEL)@R['neck_01'];R['tail_01']=E(-1.45*LEVEL)@R['tail_01']
  for n,x in zip(TAIL[1:],(-1.5,0,1.5,2.5,2.,1.)):R[n]=R[n]@E(x)
  return R
 def _body(s,t,N,chest,down,fore,wing,q,jaw,tail=0.):
  sh=lambda f,p=0.:q*(sin(2*pi*f*t+p)+.5*sin(2*pi*f*1.63*t+p*2.1));el,az,look=N(t);b=sin(2*pi*t/3.6)
  R=s._line({},t,(0,0),(0,0),7+5*q,3.,2.5+tail+TAILUP*max(0,-down(t)),0);c=chest(t);R['spine_03']=E(.4*chest(t+.06)-.5*b,.10*az[0]);R['chest']=E(c+.4*b+.25*sh(6.3,.8),.18*az[0]);s._wingrest(R,1.+.8*sh(4.7),.6*b)
  for sd,sg in (('L',1),('R',-1)):x=WING[sd][0];R[x]=R[x]@E(0,0,sg*wing(t-.05))        # the whole wing lifts in one piece, or its skin folds through itself
  s._up(R);s._neck(R,el,az,look,sh);R['open']=jaw(t)+(1.4*sh(8.1) if jaw(t)>1 else 0);R['curl']=jaw(t-.05)*.42+(2*sh(7.3,1) if jaw(t)>1 else 0)
  return s.solve(R,(0,RISE*s.U-.125+.012*b+down(t),fore(t)),s.rest(),link=.9)
 def look_(s,t):
  """t = 0 .. LOOKT seconds: the neck of a dragon. Turns to his left, lowers and swings to his right close to the ground, rises again"""
  z=lambda t:0.;return s._body(t,LOOKS,lambda t:.10*(LOOKS(t)[0][0]-73)*-1*.6,lambda t:-.004*(73-LOOKS(t)[0][0]),lambda t:.002*(73-LOOKS(t)[0][0]),z,0.,z)
 def roar(s,t):
  """t = 0 .. ROAR seconds: chin on the chest, lunge, roar, settle. Starts and ends in the same pose"""
  return s._body(t,ROARN,R_CHEST,R_DOWN,R_FORE,R_WING,R_SHAKE(t),R_JAW,6*R_SHAKE(t))
 def fire(s,t):
  """t = 0 .. FIRE seconds: the body of a fire breath; the flames (breath.py) come between F_ON and F_OFF"""
  return s._body(t,FIREN,F_CHEST,F_DOWN,F_FORE,F_WING,F_SHAKE(t),F_JAW,5*F_SHAKE(t))
 def maw(s,M):
  """(place between the teeth, direction out of the mouth) in his own space, metres"""
  h=(M[s.i['head']]+M[s.i['neck_10']])/2;j=M[s.i['jaw']];p=arr([0,4.05,2.45]);a=h[:,:3]@p+h[:,3];b=j[:,:3]@p+j[:,3];return (.5*a+.5*b)*s.k,_u(h[:,:3]@arr([0,0,1.])+j[:,:3]@arr([0,0,1.]))
 def breath(s,at,on=None,off=None,**k):
  """his fire. at(t) -> (pose, loc, facing) for any t from .8 s before on to .8 s after off; floor=height of the ground, None in the open air; seed="""
  from breath import Breath
  def world(t):
   M,p,f=at(t);f=_u(arr([f[0],0,f[2]],float));q,v=s.maw(M);R=np.stack([np.cross(Y,f),Y,f],1);return R@q+arr(p,float),R@v
  return Breath(world,F_ON if on is None else on,F_OFF if off is None else off,**k)
 def walk(s,c):
  U=s.U;F={};slip={}
  for k,ph in (('rear.L',0),('front.L',.25),('rear.R',.5),('front.R',.75)):
   u=(c-ph)%1;p,_,_=s.rest()[k];L=STRIDE/s.k*DUTY/2;rear=k[0]=='r';o=1 if k[-1]=='L' else -1;x=-UNDER[k[:-2]]
   if u<DUTY:
    a=u/DUTY;z=L*(1-2*a);y=0;late=ez(max(0,(a-.66)/.34));shin=(-7+14*a+20*late) if rear else (-6+10*a+20*late);paw=16*late
   else:                                                                 # up, out around the standing leg, almost a stop in front, then straight down
    a=(u-DUTY)/(1-DUTY);z=-L+2*L*SW_Z(a);y=(.055 if rear else .062)*U*SW_Y(a);x+=(.020 if rear else .026)*SW_X(a);shin=(27*(1-a)-7*a if rear else 24*(1-a)-6*a)+34*sin(pi*a);paw=16*(1-ez(min(1,a/.3)))+44*sin(pi*min(1,a*1.06))*(1-a*.5)*ez(min(1,a/.25))
   F[k]=(p+arr([o*x*U,y,z+(.0 if rear else -.004*U)]),shin,paw)+(() if rear else (o*ELBOW(u),TOES(u)))
   if not rear:slip['clavicle.'+k[-1]]=arr([o*.25*max(0,POP(u)-.004),POP(u),.010*cos(2*pi*(u/DUTY)*.5) if u<DUTY else -.010*cos(pi*(u-DUTY)/(1-DUTY))])*U
  w=2*pi*c;hx,hy,hz=PITCH(c),TWIST(c),TILT(c);up=CHEST_Y(c)-.0085-HIP_Y(c);side=CHEST_X(c)-HIP_X(c);g=180/pi
  R=s._line({},c*CYCLE,(16-140*(soft_(CHEST_Y,c-.06)+.02),0),(0,0),9,CYCLE,12,-6,(5-170*(soft_(CHEST_Y,c-.10)+.02)+.5*sin(w*3+1),0,.8*soft_(TILT,c-.33)))
  H=E(hx+LEVEL,hy,hz);x2=(-up*g-hx*.063)/.103;y2=(side*g-hy*.063)/.103                                                # the back carries the chest at its own height and side, whatever the hips do
  S2=E(x2+LEVEL,y2,.5*hz);S3=E(.4*x2+LEVEL,.4*y2,.35*TILT(c-.2));CH=E(.35*LEVEL,.2*y2,.45*TILT(c-.25))
  R['hips']=H;R['spine2']=H.T@S2;R['spine_03']=S2.T@S3;R['chest']=S3.T@CH
  R['neck_01']=E(-.35*LEVEL)@R['neck_01'];R['tail_01']=H.T@E(-.75*LEVEL+.65*soft_(PITCH,c-.03),.3*soft_(TWIST,c-.05),.35*soft_(TILT,c-.03))@R['tail_01']                 # the tail lifts with the hips but never copies their jolts
  for i,n in enumerate(TAIL[1:]):R[n]=R[n]@E((-1.5,0,1.5,2.5,2.,1.)[i]+(.05,.08,.08,.05,0,0)[i]*soft_(PITCH,c-.05*i-.09))
  R['neck_02']=E(0,0,STEADY(c))@R['neck_02']
  b=(soft_(CHEST_Y,c-.08)+.019)*g;s._wingrest(R,3+3.4*b,2.4*(soft_(CHEST_Y,c-.13)+.019)*g)
  return s.solve(R,(HIP_X(c)*U,(HIP_Y(c)+RISE)*U,-.004*U),F,slip=slip,link=.92)
 def fly(s,t,glide=0.,bank=0.,climb=0.,look=0.,jaw=0.,neck=None,nose=2.,turn=None):
  """slow deep wing beats, nose, neck, back and tail in one line; the way through the air is up to the scene. glide 0..1: wings held out in a shallow V; bank: degrees, + = leans to his left; climb: nose up, degrees;
  look: neck and head turned to his left; jaw: mouth open, degrees; neck: other steepnesses (4) for the neck, for aiming at something; turn: comes from steer()"""
  U=s.U;g=min(max(glide,0),1);k=1-g;q=t/BEAT+.030*sin(2*pi*t/6.7)+.018*sin(2*pi*t/4.1+1);pw=k*(1+.10*sin(2*pi*t/5.3+.6));W={}      # no two beats quite the same length or strength
  for sd,sg in (('L',1),('R',-1)):
   o=q-.010*(1+sg);fl=g*(1.8*sin(2*pi*t/1.7+.8*sg)+.8*sin(2*pi*t/.63+sg));f=W_FOLD(o)*k                       # left and right never quite together
   th=[W_ARM(o)*pw+(17+fl)*g,W_FORE(o-.012)*pw+(14+1.4*fl)*g,W_IN(o-.030)*pw+(13+2.2*fl)*g,W_OUT(o-.050)*pw+(21+3.4*fl)*g]          # the tip trails the arm
   def d(e,back):b=radians(back);e=radians(e);return arr([sg*cos(b)*cos(e),cos(b)*sin(e),-sin(b)])
   tw=-.16*k*max(0,sin(2*pi*(o%1)/.9)) if o%1<.45 else .18*f
   W[sd]=(d(th[0],12+16*f),d(th[1],-14+12*f+4*g),d(th[2],70+10*f),d(th[3],24+26*f+6*g),[arr([-sg*sin(radians(e)),cos(radians(e)),tw]) for e in th])
  # the wings push at the chest: the back answers from there to the hips and out through the tail, each a little later and the tail further
  H=lambda l:W_HUMP(q-l)*pw;air=lambda l:g*sin(2*pi*(t/3.1-l));side=lambda l:sin(2*pi*(t/(2.3*BEAT)-l));bob=(W_BOB(q)*.050*k+.010*air(0))*U
  R=s._line({},t,(0,0),(0,0),0,2*BEAT,0,0);hd_,nk_,bs_,tl_=turn or (0,0,0,[0]*len(TAIL));dip=sin(radians(bank))      # leaning, a look to the side would drop to the ground: dip lifts it back to the horizon
  hp=FLY_HIPS-7.5*H(.09)-1.5*air(.1);R['hips']=E(hp,1.6*side(.10),2.2*side(.05));R['spine2']=E(4.5*H(.06),-.8*side(.05));R['spine_03']=E(6*H(.03)+1.*air(0),-.8*side(0)+.22*bs_);R['chest']=E(FLY_CHEST+6.5*H(0),.22*bs_,-1.6*side(.02))
  el=neck or FLY_NECK;bend=[(6,1.0),(9,.9),(5,.6),(1,.3)]                                                # the neck gives at the shoulders and takes the bounce out before it gets to the head
  s._neck(R,[e-w*H(.03+.05*i)+1.6*a*air(.15*i)+dip*(bs_,.7*bs_+.3*nk_,.3*bs_+.7*nk_,nk_)[i] for i,(e,(w,a)) in enumerate(zip(el,bend))],(.35*look+bs_+1.2*side(-.05),.8*look+nk_+.6*side(-.12)),(nose+2.5*H(.16)-dip*hd_,.5*look+hd_-nk_,(.6 if turn else .25)*bank))
  R['open']=jaw;R['curl']=.4*jaw
  for i,n in enumerate(TAIL):
   u=(i+1)/len(TAIL);R['@'+n]=E(0,-(2.+7.*u)*side(.16+.075*i)+(tl_[i] if turn else -.175*bank*u))@E(FLY_TAIL[0]+(FLY_TAIL[1]-FLY_TAIL[0])*u-s.back[n]-(4+9*u)*H(.13+.075*i)-(2+4*u)*air(.15+.09*i))
  F={}
  for f in s.rest():
   rear=f[0]=='r';h=s.p[s.i[('rearUpr.' if rear else 'frontUpr.')+f[-1]]];o=1 if f[-1]=='L' else -1;l=.20+.05*o+(.0 if rear else -.06);sw=9*H(l)+4*air(l)+2.*sin(2*pi*t/2.3+o)
   F[f]=(h+arr([o*(.012 if rear else .008)*U,((-.070 if rear else -.128)-.016*H(l))*U+bob+(0 if rear else -.03*U),((-.268 if rear else -.105)+.008*sin(2*pi*t/2.9+o))*U]),(88 if rear else 84)+sw,(122 if rear else 112)+1.5*sw)
  M=s.solve(R,(0,bob,0),F,W,False);B=E(-climb)@E(0,0,-bank);o=s.p[s.i['chest']]
  return np.concatenate([B@M[:,:,:3],(M[:,:,3]@B.T+o-B@o)[:,:,None]],2)

 def steer(s,t,way,glide=0.,climb=0.,**k):
  """flight that changes direction, head first. way(seconds) -> heading in degrees (+ = to his left), smooth. The eyes and head go to the new way STEER[0] s before the body, then the neck from the skull down to the shoulders,
  then he leans into the turn, the body follows, and the tail swings through last. Gives (pose, facing): move him along facing"""
  y=way(t);d=lambda l,m:m*np.tanh((way(t+l)-y)/m);bank=44*np.tanh(STEER[3]*(way(t+.30)-way(t-.20))/.5/44)
  return s.fly(t,glide,bank,climb,turn=(d(STEER[0],62),d(STEER[1],46),d(STEER[2],24),[d(-.13*(i+1),14+5*i) for i in range(len(TAIL))]),**k),face_(y)
def along(way,t,speed=9.,start=(0,0,0)):
 "where he is after t seconds of flight along way(t), at speed metres per second"
 n=max(2,int(abs(t)*50)+1);g=np.linspace(0,t,n);a=np.radians([way(x) for x in g]);m=lambda y:float(((y[1:]+y[:-1])/2*np.diff(g)).sum())*speed
 return arr(start,float)+arr([m(np.sin(a)),0,m(np.cos(a))])
def studio_(w,h,H=5.,reach=9.):
 size(w,h);faces.clear();top,low=arr([.30,.38,.42]),arr([.17,.19,.21]);look('studio',gold=(.86,.78,.66),amb=(.52,.54,.58),sky=(top,low),reach=reach,centre=(0,H/2,0));Q=90.
 faces.extend([(arr([-Q,0.,-Q]),arr([-Q,0,Q]),arr([Q,0,-Q]),low),(arr([Q,0,-Q]),arr([-Q,0,Q]),arr([Q,0,Q]),low)]);stage(backdrop=True)
def face_(yaw):a=radians(yaw);return (sin(a),0,cos(a))
def cam_(tg,sz):d=2.004*sz;return [tg[0],tg[1]+.09*d,tg[2]+d]
if __name__=='__main__':
 job=A_[0]
 if job=='sheet':
  studio_(1200,900);d=Dragon();S=Image.new('RGB',(2400,2700));k=0
  for M,yaws,y in ((d.stand(0.),(35,90),2.4),(d.walk(.1),(60,180),2.4),(d.fly(.12),(35,150),4.6)):
   for w in yaws:up=0 if y<3 else 2.2;d.show(M,(0,up,0),face_(w));done(matte=True);tg=[0,y,0];z=6.6 if up==0 else 9.2;S.paste(shoot(0,cam_(tg,z),tg,1.),(k%2*1200,k//2*900));k+=1
  S.save(A_[1],quality=92)
 elif job=='check':
  d=Dragon();import make
  for n,fn,T in (('stand',d.stand,3.6),('walk',d.walk,1.),('fly',d.fly,BEAT),('look',d.look_,LOOKT),('roar',d.roar,ROAR),('fire',d.fire,FIRE)):
   d.reach=0;L=[]
   for i in range(12):
    M=fn(T*i/12);v=d.corners(M);L.append(v[:,1].min())
    if i%3==0:
     for g,p_,z_ in make.loose(v,.03):print('  LOOSE',n,i,round(g,3),p_.round(2),round(z_,2))
   print(n,'lowest point %.3f .. %.3f m, legs stretched to %.2f'%(min(L),max(L),d.reach))
 else:
  act,out=A_[1:3];sec=float(A_[3]) if len(A_)>3 else 6.;studio_(1620,1080);d=Dragon();side=face_(62);way=lambda t:20+90*sin(2*pi*t/9.);B=d.breath(lambda t:(d.fire(t),(-2.,0,0),side)) if act=='fire' else None
  def frame(t):
   if act=='walk':
    f=face_(62);x=STRIDE*t/CYCLE;p=arr([f[0],0,f[2]])*(x-STRIDE*sec/CYCLE/2);d.show(d.walk(t/CYCLE),p,f);tg=[p[0]*.92,2.45,p[2]*.6];z=6.9
   elif act=='stand':p=(0,0,0);d.show(d.stand(t),p,face_(38+6*t));tg=[0,2.5,0];z=6.6
   elif act in('look','roar'):d.show(d.look_(t) if act=='look' else d.roar(t),(0,0,0),side);tg=[.6,2.5,0];z=7.
   elif act=='fire':d.show(d.fire(t),(-2.,0,0),side);B.draw(t);tg=[.7,2.7,0];z=9.
   elif act=='turn':M,f=d.steer(t,way,.4);d.show(M,(0,2.6,0),f);tg=[0,4.6,0];z=10.
   else:d.show(d.fly(t),(0,2.6,0),face_(30+22*t));tg=[0,4.6,0];z=10.
   done(matte=True);return shoot(t,cam_(tg,z),tg,1.)
  import tempfile,shutil;tmp=os.environ.get('TF_CLIP') or tempfile.mkdtemp();os.environ['TF_CLIP']=tmp;film(frame,sec,tmp,24)
  subprocess.run(['ffmpeg','-v','error','-y','-framerate','24','-i',tmp+'/f%03d.jpg','-vf','scale=1080:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-crf','17',out],check=True);shutil.rmtree(tmp)
