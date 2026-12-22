"""The knight's body and motion: Quaternius Adult-Man (cast pack) moved by the Universal Animation Library 1+2.
Body frame: x = his left, y up, z front, ground at y=0. Bones keep their own lengths.
walk(c): Walk_Loop at phase c (cycles) with each planted boot locked by the ball of the foot, so nothing slides:
the body travels STR metres per cycle."""
import os,numpy as np
from math import pi,sqrt,exp
from scipy.spatial.transform import Rotation as Rot,Slerp
from qchar import Character,lib_for
from woods2 import mesh
C=Character(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cast','Adult-Man.glb'))
ix=C.ix;Y=np.array([0.,1.,0.]);T3=C.T[:,:3,:3];J0=C.T[:,:3,3]
unit=lambda d:d/(np.linalg.norm(d)+1e-12)
_COV=C.F[(abs(C.V[C.F][:,:,0]).max(1)<.70)&(C.V[C.F][:,:,1].max(1)<1.665)]      # hands and head are inside the armour
THI=np.linalg.norm(J0[ix('thigh_l')]-J0[ix('calf_l')]);SHI=np.linalg.norm(J0[ix('calf_l')]-J0[ix('foot_l')])
UPA=np.linalg.norm(J0[ix('upperarm_l')]-J0[ix('lowerarm_l')]);FOA=np.linalg.norm(J0[ix('lowerarm_l')]-J0[ix('hand_l')])
CHB=np.array([0,1.455,-.043]);HDB=np.array([0,1.687,-.003])      # chest and helm anchors in bind space
def D(W,n):i=ix(n);return W[i][:3,:3]@T3[i].T
def at(W,n,q=None):
 i=ix(n);return W[i][:3,3].copy() if q is None else W[i][:3,3]+D(W,n)@(np.asarray(q,float)-J0[i])
def rot_to(a,b):
 a=unit(a);b=unit(b);v=np.cross(a,b);n=np.linalg.norm(v)
 return Rot.from_rotvec(v/n*np.arctan2(n,a@b)).as_matrix() if n>1e-9 else np.eye(3)
def slerp(A,B_,w):return Slerp([0,1],Rot.from_matrix(np.stack([A,B_])))(float(np.clip(w,0,1))).as_matrix()
def blend(parts):
 """[(clip,seconds,weight)] -> joint worlds; rotations blended per joint, positions rebuilt down the chain"""
 parts=[q for q in parts if q[2]>1e-4];Ws=[C.retarget(c,t%lib_for(c).length(c)) for c,t,_ in parts];ws=[q[2] for q in parts]
 out=Ws[0]
 acc=ws[0]
 for W2,w in zip(Ws[1:],ws[1:]):
  acc+=w;u=w/acc;A=out;out=np.zeros_like(A)
  R=[slerp(A[i][:3,:3]@T3[i].T,W2[i][:3,:3]@T3[i].T,u) for i in range(len(A))]
  for i in C.order:
   out[i][:3,:3]=R[i]@T3[i];out[i][3,3]=1;p=C.parent[i]
   out[i][:3,3]=C.T[i][:3,3] if p<0 else (A[i][:3,3]*(1-u)+W2[i][:3,3]*u if C.names[i]=='pelvis' else out[p][:3,3]+out[p][:3,:3]@C.offs[i][:3,3])
 return out
# ---- walk
K=.80;LEN=lib_for('Walk_Loop').length('Walk_Loop');N=96;MID=.28;OFF=.57;ON=1.03
_W=[C.retarget('Walk_Loop',LEN*k/N) for k in range(N)]
_b={s:np.array([at(w,'ball_'+s) for w in _W]) for s in 'lr'}
_g=lambda s,p:np.array([np.interp((p%1)*N,np.arange(N+1),np.r_[_b[s][:,k],_b[s][:1,k]]) for k in range(3)])
STR=-K*np.polyfit(np.linspace(.08,.5,20),[_g('l',q)[2] for q in np.linspace(.08,.5,20)],1)[0]
def _err(s,p):
 """own phase p (0 = heel strike): lateral and forward correction that pins the ball in stance"""
 sh=0. if s=='l' else .5;q=lambda p:_g(s,p+sh)*[1,1,K]
 m=q(MID);e=lambda p:np.array([m[0]-q(p)[0],0,m[2]-STR*(p-MID)-q(p)[2]])
 p=p%1
 if p<=OFF:return e(p)
 w=(p-OFF)/(ON-OFF);w=w*w*(3-2*w);return e(OFF)*(1-w)+e(ON-1)*w
def walk(c):
 """-> dict W, pel, feet {s:(ankle,foot rot,ball rot,ball point)}"""
 W=C.retarget('Walk_Loop',LEN*(c%1));ft={}
 for s,sh in (('l',0.),('r',.5)):
  b=at(W,'ball_'+s)*[1,1,K]+_err(s,c-sh);p=(c-sh)%1
  st=1-np.clip((p-OFF)/.06,0,1) if p<.9 else np.clip((p-.97)/.05,0,1)                    # on the ground
  b[1]=max(.015,b[1]-.008)*(1-st)+.015*st
  F=D(W,'foot_'+s);ft[s]=(b+F@(J0[ix('foot_'+s)]-J0[ix('ball_'+s)]),F,D(W,'ball_'+s),b)
 pel=at(W,'pelvis');return dict(W=W,pel=np.array([pel[0]*.8,pel[1]+.006,pel[2]*K-.022]),feet=ft)
def settle(st,w,t):
 """he stops: the boots stay exactly where they are (heels come down), the body eases into Idle over them"""
 if w<=0:return st
 I=blend([('Idle_Loop',t*.7,1.)]);ft={}
 for s in 'lr':
  a,F,Bq,b=st['feet'][s];F2=slerp(F,np.eye(3),w);b=b.copy();b[1]=b[1]*(1-w)+.015*w
  ft[s]=(b+F2@(J0[ix('foot_'+s)]-J0[ix('ball_'+s)]),F2,slerp(Bq,np.eye(3),w),b)
 mid=(ft['l'][0]+ft['r'][0])/2;W=_mixW(st['W'],I,w)
 pel=st['pel']*(1-w)+np.array([mid[0],.925+(at(I,'pelvis')[1]-.90),mid[2]+.03])*w
 return dict(W=W,pel=pel,feet=ft)
def _mixW(A,B_,w):
 out=np.zeros_like(A)
 for i in C.order:
  out[i][:3,:3]=slerp(A[i][:3,:3]@T3[i].T,B_[i][:3,:3]@T3[i].T,w)@T3[i];out[i][3,3]=1;p=C.parent[i]
  out[i][:3,3]=C.T[i][:3,3] if p<0 else (A[i][:3,3]*(1-w)+B_[i][:3,3]*w if C.names[i]=='pelvis' else out[p][:3,3]+out[p][:3,:3]@C.offs[i][:3,3])
 return out
# ---- solving
def shift(W,d):W[:,:3,3]+=d
def limb2(W,a,b,c,mid,end):
 """turn bones a,b so that joint b sits at mid and c at end (lengths already fit)"""
 a,b,c=ix(a),ix(b),ix(c)
 C.rotate(W,a,rot_to(W[b][:3,3]-W[a][:3,3],mid-W[a][:3,3]));C.rotate(W,b,rot_to(W[c][:3,3]-W[b][:3,3],end-W[b][:3,3]))
def setrot(W,n,R,sub=True):
 i=ix(n);C.rotate(W,i,R@D(W,n).T)
def ik2(a,b,pole,la,lb):
 d=b-a;n=min(np.linalg.norm(d),(la+lb)*.9995);ax=unit(d);u=unit(pole-ax*(pole@ax));q=(la*la-lb*lb+n*n)/(2*n)
 return a+ax*q+u*sqrt(max(0.,la*la-q*q))
def legs(W,feet,poles=None):
 for s in 'lr':
  h=at(W,'thigh_'+s);a=feet[s][0];d=a-h;n=np.linalg.norm(d);L=THI+SHI-.003
  if n>L:a=h+d*L/n
  k=at(W,'calf_'+s);o=at(W,'foot_'+s);ax=unit(o-h);pole=k-h-ax*((k-h)@ax);pole=unit(pole+np.array([0,0,.03])) if poles is None else poles[s]
  kn=ik2(h,a,pole,THI,SHI);limb2(W,'thigh_'+s,'calf_'+s,'foot_'+s,kn,a);setrot(W,'foot_'+s,feet[s][1]);setrot(W,'ball_'+s,feet[s][2])
def drop(W,feet):
 """sink the hips just enough for both legs to reach, softly"""
 e=.008;q=[]
 for s in 'lr':
  d=at(W,'thigh_'+s)-feet[s][0];q.append(d[1]-sqrt(max(.01,(THI+SHI-.004)**2-d[0]**2-d[2]**2)))
 shift(W,-Y*e*np.log(1+sum(np.exp(np.clip(v/e,-40,40)) for v in q)))
def from_walk(st):
 W=st['W'].copy();shift(W,st['pel']-at(W,'pelvis'));drop(W,st['feet']);legs(W,st['feet']);return W
def from_pose(root,up,parts,feet,poles,twist=.35):
 """authored body: hips at root, torso along up (bent over the hips and the spine), legs to the feet; the library clip gives breath and carriage"""
 W=blend(parts);shift(W,root-at(W,'pelvis'))
 y=D(W,'pelvis')@np.array([0,0,1.]);yaw=np.arctan2(y[0],y[2]);C.rotate(W,ix('pelvis'),Rot.from_euler('y',-yaw*(1-twist)).as_matrix())
 Q=rot_to(at(W,'neck_01')-at(W,'pelvis'),up);v=Rot.from_matrix(Q).as_rotvec()
 for n,k in (('pelvis',.45),('spine_01',.35),('spine_02',.35)):C.rotate(W,ix(n),Rot.from_rotvec(v*k).as_matrix())
 legs(W,feet,poles);return W
def skin(W,B,H,col,hands=False):
 """B: rows left, up, front in the world; H rows: head axes"""
 W=W.copy()
 for s,sg in (('l',1),('r',-1)):
  for d in ('index','middle','ring','pinky','thumb'):
   for k,a in zip((1,2,3),(.28,.38,.36) if d=='thumb' else (.88,1.2,.95)):
    n=f'{d}_0{k}_{s}';ax=D(W,n)@np.array([0,0,-sg*1.]);C.rotate(W,ix(n),Rot.from_rotvec(ax*a*.8).as_matrix())
 v,n=C.skin(W);v=v@B;n=n@B
 mesh(v,n,C.F if hands else _COV,np.tile(np.asarray(col,float),(len(v),1)));return v
# ---- stops and half steps
def moved(st,dz):
 """the same state seen from a frame dz further back along his path"""
 d=np.array([0,0,dz]);return dict(W=st['W'],pel=st['pel']+d,feet={s:(a+d,F,q,b+d) for s,(a,F,q,b) in st['feet'].items()})
def mixst(A,B_,u,lift=0.):
 """A -> B: joints blended, boots on their own straight lines; lift raises a boot that travels"""
 if u<=0:return A
 if u>=1:return B_
 ft={}
 for s in 'lr':
  (a,F,q,b),(a2,F2,q2,b2)=A['feet'][s],B_['feet'][s];Fm=slerp(F,F2,u);go=min(1.,np.linalg.norm((b2-b)[[0,2]])/.15)
  bm=b*(1-u)+b2*u;bm[1]+=lift*go*np.sin(pi*u);ft[s]=(bm+Fm@(J0[ix('foot_'+s)]-J0[ix('ball_'+s)]),Fm,slerp(q,q2,u),bm)
 return dict(W=_mixW(A['W'],B_['W'],u),pel=A['pel']*(1-u)+B_['pel']*u,feet=ft)
CS=.53                                       # both boots down, right one ahead: where a halt begins
def stand(t,back=.15):
 """quiet stand over the right print of walk(CS); left boot drawn up `back` behind it. Idle_Loop above"""
 w=walk(CS);I=blend([('Idle_Loop',t*.7,1.)]);y=np.radians(8);ft={}
 r=w['feet']['r'][3];xl=walk(.28)['feet']['l'][3][0]
 for s,b in (('r',np.array([r[0],.015,r[2]])),('l',np.array([xl,.015,r[2]-back]))):
  F=Rot.from_euler('y',y if s=='l' else -y).as_matrix();ft[s]=(b+F@(J0[ix('foot_'+s)]-J0[ix('ball_'+s)]),F,F,b)
 m=(ft['l'][0]+ft['r'][0])/2
 yw=D(I,'pelvis')@np.array([0,0,1.]);C.rotate(I,ix('pelvis'),Rot.from_euler('y',-np.arctan2(yw[0],yw[2])*.7).as_matrix())
 return dict(W=I,pel=np.array([m[0]+.008*np.sin(t*.9),.932+.004*np.sin(t*1.5),m[2]+.045]),feet=ft)
STZ=stand(0)['pel'][2]                        # how far past the walk frame he comes to rest
def halt(c,t):
 """c counts cycles past CS: he draws the left boot up and stands. -> state in the frame of walk(CS), progress"""
 u=np.clip(c/.46,0,1);u=u*u*(3-2*u);return mixst(moved(walk(CS+min(c,.5)),STR*min(c,.5)),stand(t),u,.02),u
def halfstep(v,t,c=.30):
 """left boot goes out as if to walk on (v=1: held in the air, mid swing) and can come back to its own print"""
 return mixst(stand(t),moved(walk(CS+c),STR*c),v,.05)
