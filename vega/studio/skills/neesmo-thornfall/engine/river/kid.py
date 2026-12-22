"""The girl: Quaternius Teen-Girl.glb (Thornfall cast, 1.45 m), kept at her own size:
resized to a child (~1.2 m): larger head, shorter neck, flattened chest under the pinafore; linen dress + apron, red hair shell + braid.
Motion: Quaternius UAL clips (Idle_Loop / Idle_Rail_Loop / Idle_Rail_Call) + 2-bone arm IK for contacts."""
import numpy as np
from qchar import Character,lib_for
from scipy.spatial.transform import Rotation as Rot,Slerp
import woods2 as _w
SKIN=(.8,.53,.38);LINEN=(.56,.43,.27);APRON=(.42,.25,.14);HAIR=(.48,.16,.06);STOCK=(.2,.15,.11);SHOE=(.14,.08,.045)
HEIGHT=1.2
C=Character(__import__('os').path.join(__import__('os').path.dirname(__file__),'cast','Teen-Girl.glb'))
# bring the scaled teen rig to Base-Girl units so the hair/chest/bib measurements below apply unchanged
_K=1.584/1.452
C.V=C.V*_K;C.T=C.T.copy();C.T[:,:3,3]*=_K;C.ibm=np.linalg.inv(C.T);C.offs[:,:3,3]*=_K
ix=C.ix
def _adapt():
 V=C.V.copy();hj=ix('Head');Hp=C.T[hj][:3,3]
 wH=(C.W*(C.J==hj)).sum(1)
 # bigger head (child proportions), grown from the jaw/neck joint
 V=Hp+(V-Hp)*(1+.32*wH)[:,None]   # bigger head (child proportions), grown from the neck joint
 # flat child chest: pull the front of the ribcage back toward a plane
 y=V[:,1];band=np.clip((y-1.06)/.04,0,1)*np.clip((1.27-y)/.03,0,1)*np.clip((.15-abs(V[:,0]))/.04,0,1)*(C.M==3)
 zt=.042+.008*np.clip((1.12-y)/.06,0,1)-np.maximum(0,y-1.2)*.3
 V[:,2]=np.where(V[:,2]>zt,V[:,2]+(zt-V[:,2])*band,V[:,2])
 # loose boxy tunic: torso section becomes a plain rounded oval (no body shape through the cloth), back closed flat up to the neck
 y=V[:,1];tor=(C.M==3)&(abs(V[:,0])<.135)
 k=tor*np.clip((1.21-y)/.07,0,1);cz=-.018
 u,v=V[:,0],V[:,2]-cz;th=np.arctan2(v/.08,u/.12)
 bz=np.where(v>0,.068,.082)
 V[:,0]+=(.124*np.cos(th)-V[:,0])*k;V[:,2]+=(cz+bz*np.sin(th)-V[:,2])*k
 y=V[:,1];kb=tor*(V[:,2]<-.03)*np.clip((y-1.14)/.05,0,1)*np.clip((1.31-y)/.05,0,1)
 V[:,2]+=(-.1*np.sqrt(np.maximum(1-(V[:,0]/.23)**2,0))-V[:,2])*kb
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
C.N=np.where(((C.V[:,1]>.88)&(C.V[:,1]<1.32)&(C.M==3))[:,None],_Nn,C.N)
# shift the Head joint bind with the head so skinning stays rigid (head verts moved in bind space only: fine)
SC=HEIGHT/C.V[:,1].max()
COL=np.array([SKIN,SHOE,STOCK,LINEN])[C.M].astype(float)
# hair: scalp region of the head piece (head-local), shell offset along the normal
_p=C.V-C.T[ix('Head')][:3,3];_wH=(C.W*(C.J==ix('Head'))).sum(1)
HAIRM=(_wH>.6)&(C.M==0)&((_p[:,1]>.125)|((_p[:,2]<.02)&(_p[:,1]>-.01))|((_p[:,2]<.07)&(_p[:,1]>.06))|(_p[:,1]>.105))
HAIRF=C.F[HAIRM[C.F].all(1)]
# hips and thighs are hidden by the skirt: never draw them, so nothing can poke through the dress
_dom=np.take_along_axis(C.J,C.W.argmax(1)[:,None],1)[:,0]
_hid=np.isin(_dom,[ix(n) for n in ('pelvis','thigh_l','thigh_r')])
BODYF=C.F[~_hid[C.F].any(1)]
# pinafore bib: grid of shirt vertices on the chest front (follows the body exactly)
def _near(x,y):
 m=np.where((C.M==3)&(C.V[:,2]>0))[0];d=(C.V[m,0]-x)**2+(C.V[m,1]-y)**2-C.V[m,2]*1e-3
 return m[np.argmin(d)]
BIB=[[_near(x*w,y) for x in (-1,-.33,.33,1)] for y,w in ((.97,.075),(1.05,.07),(1.13,.068),(1.2,.064),(1.25,.058))]
STRAP=[[_near(sx*.058,1.25),_near(sx*.075,1.31)] for sx in (-1,1)]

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

REACH={}
def arm_ik(W,side,tgt,pole,w=1.):
 u,l,h=ix('upperarm_'+side),ix('lowerarm_'+side),ix('hand_'+side)
 S0,E0,H0=W[u][:3,3],W[l][:3,3],W[h][:3,3]
 tgt=H0+(tgt-H0)*w
 a=np.linalg.norm(E0-S0);b=np.linalg.norm(H0-E0);d=tgt-S0;n=np.linalg.norm(d)
 # soft reach: ease into full extension so the elbow never snaps when the target is near/over the limit
 mx=(a+b)*.995;sf=.1*(a+b);da=mx-sf
 n2=da+sf*(1-np.exp(-(n-da)/sf)) if n>da else n
 n2=max(n2,abs(a-b)+1e-4);dirn=d/n
 REACH[side]=n/(a+b)
 x=(a*a-b*b+n2*n2)/(2*n2);r=np.sqrt(max(a*a-x*x,0))
 pv=pole-dirn*(pole@dirn);pv/=np.linalg.norm(pv)+1e-9
 E=S0+dirn*x+pv*r
 C.rotate(W,u,_rot_to(E0-S0,E-S0))
 E1,H1=W[l][:3,3],W[h][:3,3]
 C.rotate(W,l,_rot_to(H1-E1,S0+dirn*n2-E1))

def girl(base,F,lean=0.,heel=0.,rh=None,lh=None,head_up=0.,breath=0.,t=0.,spoon=None,call=0.,clip_t=None):
 F=_w.unit(np.asarray(F,float));Lft=np.cross(_w.Y,F)          # her left
 Rb=np.stack([Lft,_w.Y,F],1)
 tt=t if clip_t is None else clip_t
 parts=[('Idle_Loop',tt%2.5,max(1-lean/.55,0)+1e-3),('Idle_Rail_Loop',(tt*.8)%2.5,min(lean/.55,1)*(1-call)+1e-4)]
 if call>0:parts.append(('Idle_Rail_Call',.35+1.6*call,call*min(lean/.55,1)+1e-4))
 W=_blend(parts)
 # the rail clip stands ~.3 m behind its origin: pin the feet to the idle stance so a lean moves the torso forward, not the body back
 I0=C.retarget('Idle_Loop',0.);ft=[ix('foot_l'),ix('foot_r')]
 dz=np.mean([I0[i][2,3]-W[i][2,3] for i in ft])
 W[:,2,3]+=dz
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
 _w.mesh(P,N,BODYF,COL)
 G=[[P[i]+N[i]*.006 for i in row] for row in BIB]
 for r in range(len(G)-1):
  for c in range(3):
   A,B_,Cc,D=G[r][c],G[r][c+1],G[r+1][c+1],G[r+1][c]
   _w.faces.extend([(A,B_,Cc,APRON),(A,Cc,D,APRON)])
 for i0,i1 in STRAP:_w.limb(P[i0]+N[i0]*.006,P[i1]+N[i1]*.008,.012,APRON,1)
 # hair shell
 Ph=P+N*.009
 _w.mesh(Ph,N,HAIRF,np.tile(HAIR,(len(P),1)))
 Wd=lambda i:base+Rb@(W[i][:3,3]*SC)
 WR=lambda i:Rb@W[i][:3,:3]@C.T[i][:3,:3].T@Rb.T
 hd=ix('Head');Hc=Wd(hd);HR=WR(hd)
 # braid from the back of the head, hanging and swinging a little
 p=Hc+HR@Rb@(np.array([0,.07,-.11])*SC*1.24)
 for k in range(6):
  q=p-_w.Y*.05-F*.008+Lft*.008*np.sin(t*3+k*.7)
  _w.ring((p+q)/2,[.02,.055,.02],HAIR if k<5 else (.8,.7,.5),6,.8);p=q
 # dress: skirt from the waist to below the knee, apron in front
 pel=Wd(ix('pelvis'));sp1=Wd(ix('spine_01'))
 kn=(Wd(ix('calf_l'))+Wd(ix('calf_r')))/2
 waist=sp1+_w.Y*.02;hem=kn-_w.Y*.07
 ax=_w.unit(waist-hem);fr=_w.unit(F-ax*(F@ax));Rm=np.stack([np.cross(ax,fr)*-1,ax,fr],1)
 Rm=np.stack([np.cross(fr,ax),ax,fr],1)
 Lk=np.linalg.norm(waist-hem)
 _w.ring((waist+hem)/2,[.19,Lk,.16],LINEN,10,.5,.3,Rm)
 sd=Rm[:,0]
 top=waist-ax*.02;bot=waist-ax*Lk*.82
 q=[top+sd*.075+fr*.092,top-sd*.075+fr*.092,bot-sd*.11+fr*.155,bot+sd*.11+fr*.155]
 nn=_w.unit(np.cross(q[1]-q[0],q[3]-q[0]))*.004
 for A,B,Cc in ((q[0],q[1],q[2]),(q[0],q[2],q[3])):
  _w.faces.extend([(A,B,Cc,APRON),(A+nn,Cc+nn,B+nn,APRON)])
 # waist tie
 _w.ring(top,[.112,.03,.096],APRON,10,1.,.3,Rm)
 return dict(rh=Wd(ix('hand_r')),lh=Wd(ix('hand_l')),head=Hc,chest=Wd(ix('spine_03')),S=-Lft,F=F)
