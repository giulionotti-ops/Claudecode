"""The boy: Quaternius Teen-Boy.glb (Thornfall cast) resized to a child (~1.25 m):
larger head, shorter neck; wool tunic, belt, trousers, short hair. Same UAL retarget + arm IK as kid.py."""
import numpy as np
from qchar import Character,lib_for
from scipy.spatial.transform import Rotation as Rot,Slerp
import woods2 as _w
SKIN=(.8,.53,.38);TUNIC=(.36,.37,.3);BELT=(.2,.12,.06);HAIR=(.2,.12,.065);TROUS=(.3,.2,.12);SHOE=(.14,.08,.045)
HEIGHT=1.25
C=Character(__import__('os').path.join(__import__('os').path.dirname(__file__),'cast','Teen-Boy.glb'))
# bring the scaled teen rig to Base-Girl units so the hair/chest/bib measurements below apply unchanged
_K=1.584/1.541
C.V=C.V*_K;C.T=C.T.copy();C.T[:,:3,3]*=_K;C.ibm=np.linalg.inv(C.T);C.offs[:,:3,3]*=_K
ix=C.ix
def _adapt():
 V=C.V.copy();hj=ix('Head');Hp=C.T[hj][:3,3]
 wH=(C.W*(C.J==hj)).sum(1)
 # bigger head (child proportions), grown from the jaw/neck joint
 V=Hp+(V-Hp)*(1+.32*wH)[:,None]   # bigger head (child proportions), grown from the neck joint
 # shorter neck: pull the head (and neck top) down a little
 wN=(C.W*(C.J==ix('neck_01'))).sum(1)
 V[:,1]-=.025*np.clip(wH+.5*wN,0,1)   # shorter neck
 return V
C.V=_adapt()
def _normals(V,F):
 fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);N=np.zeros_like(V)
 for k in range(3):np.add.at(N,F[:,k],fn)
 return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
_Nn=_normals(C.V,C.F);_chg=(C.M==3)|(C.M==0)
# shift the Head joint bind with the head so skinning stays rigid (head verts moved in bind space only: fine)
SC=HEIGHT/C.V[:,1].max()
COL=np.array([SKIN,SHOE,TROUS,TUNIC])[C.M].astype(float)
# hair: scalp region of the head piece (head-local), shell offset along the normal
_p=C.V-C.T[ix('Head')][:3,3];_wH=(C.W*(C.J==ix('Head'))).sum(1)
HAIRM=(_wH>.6)&(C.M==0)&((_p[:,1]>.12)|((_p[:,2]<-.02)&(_p[:,1]>.0))|((_p[:,2]<.075)&(_p[:,1]>.085)))
HAIRF=C.F[HAIRM[C.F].all(1)]
def _blend(parts):
 """parts: [(clip,t,w)] -> joint worlds, rotations blended per joint (D-space slerp) then FK"""
 Ws=[C.retarget(c,t) for c,t,w in parts];ws=np.array([w for *_,w in parts],float);ws/=ws.sum()
 if len(Ws)==1:return Ws[0]
 out=np.zeros_like(Ws[0])
 # blend world rotations relative to bind, then rebuild positions down the chain
 for i in C.order:
  qs=[Rot.from_matrix(W[i][:3,:3]@C.T[i][:3,:3].T) for W in Ws]
  q=qs[0];acc=ws[0]
  for qq,w in zip(qs[1:],ws[1:]):
   acc+=w;q=Slerp([0,1],Rot.concatenate([q,qq]))(w/acc)
  D=q.as_matrix()
  out[i][:3,:3]=D@C.T[i][:3,:3];out[i][3,3]=1
  p=C.parent[i]
  if p<0:out[i][:3,3]=C.T[i][:3,3]
  elif C.names[i]=='pelvis':out[i][:3,3]=sum(w*W[i][:3,3] for W,w in zip(Ws,ws))
  else:out[i][:3,3]=out[p][:3,3]+out[p][:3,:3]@C.offs[i][:3,3]
 return out

def _rot_to(a,b):
 a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);s=np.linalg.norm(v);c=a@b
 if s<1e-8:return np.eye(3)
 return Rot.from_rotvec(v/s*np.arctan2(s,c)).as_matrix()

def arm_ik(W,side,tgt,pole,w=1.):
 u,l,h=ix('upperarm_'+side),ix('lowerarm_'+side),ix('hand_'+side)
 S0,E0,H0=W[u][:3,3],W[l][:3,3],W[h][:3,3]
 tgt=H0+(tgt-H0)*w
 a=np.linalg.norm(E0-S0);b=np.linalg.norm(H0-E0);d=tgt-S0;n=np.linalg.norm(d)
 n2=np.clip(n,abs(a-b)+1e-4,a+b-1e-4);dirn=d/n
 x=(a*a-b*b+n2*n2)/(2*n2);r=np.sqrt(max(a*a-x*x,0))
 pv=pole-dirn*(pole@dirn);pv/=np.linalg.norm(pv)+1e-9
 E=S0+dirn*x+pv*r
 C.rotate(W,u,_rot_to(E0-S0,E-S0))
 E1,H1=W[l][:3,3],W[h][:3,3]
 C.rotate(W,l,_rot_to(H1-E1,S0+dirn*n2-E1))

def boy(base,F,lean=0.,heel=0.,rh=None,lh=None,head_up=0.,breath=0.,t=0.,spoon=None,call=0.,clip_t=None):
 F=_w.unit(np.asarray(F,float));Lft=np.cross(_w.Y,F)          # her left
 Rb=np.stack([Lft,_w.Y,F],1)
 tt=t if clip_t is None else clip_t
 parts=[('Idle_Loop',tt%2.5,max(1-lean/.55,0)+1e-3),('Idle_Rail_Loop',(tt*.8)%2.5,min(lean/.55,1)*(1-call)+1e-4)]
 if call>0:parts.append(('Idle_Rail_Call',.35+1.6*call,call*min(lean/.55,1)+1e-4))
 W=_blend(parts)
 inv=lambda p:Rb.T@(np.asarray(p,float)-base)/SC
 if heel>0:
  hh=heel/SC
  for i in range(len(W)):W[i][1,3]+=hh
  for s in 'lr':
   b=W[ix('ball_'+s)][:3,3]-_w.Y*hh;f=W[ix('foot_'+s)][:3,3]
   C.rotate(W,ix('foot_'+s),_rot_to(W[ix('ball_'+s)][:3,3]-f,b-f))
 if head_up:C.rotate(W,ix('Head'),Rot.from_rotvec([-head_up,0,0]).as_matrix())
 for side,tgt in (('r',rh),('l',lh)):
  if tgt is not None:
   sg=-1 if side=='r' else 1
   arm_ik(W,side,inv(tgt),np.array([sg*.7,-.4,-.6]))
 v,n=C.skin(W)
 P=base+(v*SC)@Rb.T;N=n@Rb.T
 _w.mesh(P,N,C.F,COL)
 # hair shell
 Ph=P+N*.009
 _w.mesh(Ph,N,HAIRF,np.tile(HAIR,(len(P),1)))
 Wd=lambda i:base+Rb@(W[i][:3,3]*SC)
 WR=lambda i:Rb@W[i][:3,:3]@C.T[i][:3,:3].T@Rb.T
 hd=ix('Head');Hc=Wd(hd);HR=WR(hd)
 pel=Wd(ix('pelvis'));sp1=Wd(ix('spine_01'))
 th=(Wd(ix('thigh_l'))+Wd(ix('thigh_r'))+Wd(ix('calf_l'))+Wd(ix('calf_r')))/4
 waist=sp1+_w.Y*.02;hem=th-_w.Y*.02
 ax=_w.unit(waist-hem);fr=_w.unit(F-ax*(F@ax));Rm=np.stack([np.cross(fr,ax),ax,fr],1)
 Lk=np.linalg.norm(waist-hem)
 _w.ring((waist+hem)/2,[.155,Lk,.13],TUNIC,10,.8,.3,Rm)   # tunic skirt to mid-thigh
 _w.ring(waist-ax*.01,[.128,.035,.104],BELT,10,1.,.3,Rm)   # belt
 return dict(rh=Wd(ix('hand_r')),lh=Wd(ix('hand_l')),head=Hc,chest=Wd(ix('spine_03')),S=-Lft,F=F)
