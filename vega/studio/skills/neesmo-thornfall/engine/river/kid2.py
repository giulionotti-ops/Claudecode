"""The girl for clips 2-4: same body, dress and hair as kid.py, but free to run, crouch, sit, hold and turn her head.
Barefoot (script). The skirt is a swept cloth: waist, hips, lap, knees, hem, so it folds when she sits."""
from kid import *
from kid import _blend,_rot_to,_w,_hid
Y=_w.Y;unit=_w.unit
COLB=np.array([SKIN,SKIN,SKIN,LINEN])[C.M].astype(float)
FLEN={s:[np.linalg.norm(C.T[ix(a+s)][:3,3]-C.T[ix(b+s)][:3,3]) for a,b in (('thigh_','calf_'),('calf_','foot_'))] for s in 'lr'}
ARM=(np.linalg.norm(C.T[ix('upperarm_l')][:3,3]-C.T[ix('lowerarm_l')][:3,3])+np.linalg.norm(C.T[ix('lowerarm_l')][:3,3]-C.T[ix('hand_l')][:3,3]))*SC
def _two(W,a,b,c,tgt,pole):
 S0,E0,H0=[W[i][:3,3].copy() for i in (a,b,c)];l1=np.linalg.norm(E0-S0);l2=np.linalg.norm(H0-E0)
 d=tgt-S0;n=np.linalg.norm(d);n2=min(max(n,abs(l1-l2)+1e-3),(l1+l2)*.999);d=d/n
 x=(l1*l1-l2*l2+n2*n2)/(2*n2);r=np.sqrt(max(l1*l1-x*x,0));pv=pole-d*(pole@d);pv/=np.linalg.norm(pv)+1e-9
 E=S0+d*x+pv*r;C.rotate(W,a,_rot_to(E0-S0,E-S0));C.rotate(W,b,_rot_to(W[c][:3,3]-W[b][:3,3],S0+d*n2-W[b][:3,3]))
def _hand(W,s,fd,pn,curl):
 h=ix('hand_'+s);d0=unit(C.T[ix('middle_01_'+s)][:3,3]-C.T[h][:3,3]);p0=-Y-d0*(-Y@d0);p0=unit(p0)
 fd=unit(fd);pn=unit(pn-fd*(pn@fd))
 fr=lambda a,b:np.stack([a,b,np.cross(a,b)],1)
 Q=fr(fd,pn)@fr(d0,p0).T;pos=W[h][:3,3].copy();D={h:Q}
 ax=np.cross(fd,pn)
 for j in C.subtree(h):
  if j!=h:
   p=C.parent[j];nm=C.names[j];k=int(nm.split('_')[1][1]) if nm.split('_')[1].isdigit() else 4
   a=0 if k>3 else curl*((.55,.5,.4) if 'thumb' in nm else (.75,1.0,.8))[k-1]
   D[j]=Rot.from_rotvec(ax*a).as_matrix()@D[p] if 'thumb' not in nm else Rot.from_rotvec(ax*a*.6).as_matrix()@D[p]
   pos=W[p][:3,3]+W[p][:3,:3]@C.offs[j][:3,3]
  W[j][:3,:3]=D[j]@C.T[j][:3,:3];W[j][:3,3]=pos
def girl2(base,F,parts,t=0.,pel=None,lean=0.,turn=0.,feet=None,rh=None,lh=None,look=None,breath=0.,braid=None,seat=None,drop=0.,drape=0.):
 """parts [(clip,time,weight)]; pel: world pelvis; feet: {'l':(ankle world,toe dir)}; rh/lh dict(t,w,fd,pn,c,pole); look (world point,weight); seat: board height under the skirt"""
 F=unit(np.asarray(F,float));Lft=np.cross(Y,F);Rb=np.stack([Lft,Y,F],1);base=np.asarray(base,float)
 W=_blend(parts);v3=lambda d:Rb.T@np.asarray(d,float);inv=lambda p:v3(np.asarray(p,float)-base)/SC
 if pel is not None:W[:,:3,3]+=inv(pel)-W[ix('pelvis')][:3,3]
 if drop:W[:,1,3]-=drop/SC
 if lean:C.rotate(W,ix('spine_01'),Rot.from_rotvec([lean,0,0]).as_matrix())
 if turn:C.rotate(W,ix('spine_02'),Rot.from_rotvec([0,turn,0]).as_matrix())
 if breath:C.rotate(W,ix('spine_03'),Rot.from_rotvec([-.03*breath,0,0]).as_matrix())
 for s,q in (feet or {}).items():
  f=ix('foot_'+s);_two(W,ix('thigh_'+s),ix('calf_'+s),f,inv(q[0]),np.array([.12 if s=='l' else -.12,.25,1.]))
  a=W[f][:3,:3]@C.T[f][:3,:3].T;td=v3(q[1]);td=unit(td);l=unit(np.cross(Y,td));Q=np.stack([l,np.cross(td,l),td],1)
  C.rotate(W,f,Q@a.T)
 if look is not None:
  hd=ix('Head');nk=ix('neck_01');fw=W[hd][:3,:3]@C.T[hd][:3,:3].T@np.array([0,0,1.])
  d=unit(inv(look[0])-W[hd][:3,3]-np.array([0,.1,0]))
  # keep the head within a natural cone of the chest
  ch=ix('spine_03');cf=W[ch][:3,:3]@C.T[ch][:3,:3].T@np.array([0,0,1.]);ang=np.arccos(np.clip(cf@d,-1,1));mx=1.25
  if ang>mx:d=Rot.from_rotvec(unit(np.cross(cf,d))*mx).as_matrix()@cf
  yaw=lambda q:np.arctan2(q[0],q[2]);pit=lambda q:np.arcsin(np.clip(q[1],-1,1))
  dy=(yaw(d)-yaw(fw)+np.pi)%(2*np.pi)-np.pi;dp=pit(d)-pit(fw)
  for j,k in ((nk,.35),(hd,.65)):
   k*=look[1];cy=yaw(d);rt=np.array([np.cos(cy),0,-np.sin(cy)])
   C.rotate(W,j,Rot.from_rotvec(rt*-dp*k).as_matrix()@Rot.from_rotvec([0,dy*k,0]).as_matrix())
 for s,q in (('r',rh),('l',lh)):
  if q is None:continue
  sg=-1 if s=='r' else 1;arm_ik(W,s,inv(q['t']),v3(q['pole']) if 'pole' in q else np.array([sg*.7,-.5,-.5]),q.get('w',1.))
  if 'fd' in q:_hand(W,s,v3(q['fd']),v3(q['pn']),q.get('c',.4))
 v,n=C.skin(W);P=base+(v*SC)@Rb.T;N=n@Rb.T
 _w.mesh(P,N,BODYF,COLB)
 G=[[P[i]+N[i]*.006 for i in row] for row in BIB]
 for r in range(len(G)-1):
  for c in range(3):
   A,B_,Cc,D=G[r][c],G[r][c+1],G[r+1][c+1],G[r+1][c];_w.faces.extend([(A,B_,Cc,APRON),(A,Cc,D,APRON)])
 for i0,i1 in STRAP:_w.limb(P[i0]+N[i0]*.006,P[i1]+N[i1]*.008,.012,APRON,1)
 _w.mesh(P+N*.009,N,HAIRF,np.tile(HAIR,(len(P),1)))
 Wd=lambda n:base+Rb@(W[ix(n)][:3,3]*SC)
 WR=lambda n:Rb@W[ix(n)][:3,:3]@C.T[ix(n)][:3,:3].T@Rb.T
 Hc=Wd('Head');HR=WR('Head');p=Hc+HR@Rb@(np.array([0,.07,-.11])*SC*1.24)
 sw=np.zeros(3) if braid is None else np.asarray(braid,float)                 # running: the braid flies back
 up_=WR('spine_03')@Y;bk=WR('spine_03')@F
 for k in range(6):
  d=unit(-Y+sw*(.4+.12*k)+Lft*.12*np.sin(t*3+k*.7)-F*.1);q=p+d*.052
  c_=Wd('spine_03');dep=(q-c_)@bk                                            # stay outside the back
  if (q-c_)@up_<.13 and dep>-.088:q=q-bk*(dep+.088)
  _w.ring((p+q)/2,[.02,.055,.02],HAIR if k<5 else (.8,.7,.5),6,.8,rot=_rot_to(Y,p-q));p=q
 # ---- skirt
 wa=Wd('spine_01')+WR('spine_01')@Y*.02;pe=Wd('pelvis');kl,kr=Wd('calf_l'),Wd('calf_r');kn=(kl+kr)/2
 dn=unit(((Wd('foot_l')+Wd('foot_r'))/2-kn)*.6-Y*.4*np.linalg.norm(kn-pe));th=unit(kn-pe)
 if drape:                                                                     # moving fast: the cloth hangs and trails, it does not ride the front knee
  hang=pe-Y*np.linalg.norm(kn-pe)*.97-F*.05*drape;kn=kn+(hang-kn)*drape;th=unit(kn-pe);dn=dn*(1-drape)-(Y*.42+F*.10)*drape
 bent=np.clip((th@F)*1.2,0,1)                                                  # 0 standing .. 1 lap
 C_=[wa,pe-WR('spine_01')@Y*.01-F*.01*(1-bent),pe+(kn-pe)*.5,kn+th*.02*(1-bent)+th*.03*bent,kn+dn*.085+th*.045*bent]
 T_=[unit(pe-wa),unit(unit(pe-wa)+th*.8),th,unit(th+dn*.8*bent),unit(dn*(.35+.65*bent)+th*(1-bent)*.65)]
 dk=kl-kr;fa=abs(dk@unit(np.cross(th,Lft)))/2+(abs(((kl+kr)/2-kn)@F)*.8 if drape else 0);la=abs(dk@Lft)/2
 A_=[.106,.140,max(.150,la*.7+.085),max(.160,la+.075),max(.185,la+.085)];B_=[.090,.112,.112+fa*.5-.02*bent,.118+fa-.03*bent,.140+fa-.03*bent]
 n=16;R_=[];FR=[]
 for i,(c,tn,a,b) in enumerate(zip(C_,T_,A_,B_)):
  la_=unit(Lft-tn*(Lft@tn));dp_=np.cross(tn,la_);q=np.arange(n)*2*np.pi/n
  k=1+.05*(i/4)*np.where(np.arange(n)%2,1,-1)
  pts=c+np.outer(np.cos(q)*a*k,la_)+np.outer(np.sin(q)*b*k,dp_)
  if seat is not None:pts[:,1]=np.maximum(pts[:,1],np.where((pts-pe)@F<.42,seat+.006,-9))
  R_.append(pts);FR.append((la_,dp_,a,b,c))
 for i in range(4):
  for j in range(n):
   a,b,c,d=R_[i][j],R_[i][(j+1)%n],R_[i+1][(j+1)%n],R_[i+1][j]
   sh=np.array(LINEN)*(1.0 if j%2 else .9);_w.faces.extend([(a,b,c,sh),(a,c,d,sh)])
 for j in range(n):a,b=R_[4][j],R_[4][(j+1)%n];_w.faces.append((a,C_[4]-T_[4]*.05,b,np.array(LINEN)*.35))
 ap=[]
 for i in range(5):
  la_,dp_,a,b,c=FR[i];w=(.62,.60,.58,.58,.56)[i] if i<4 else .54
  c2=c if i<4 else c-T_[4]*.022
  ap.append([c2+la_*a*np.cos(q)*1.02+dp_*(b*np.sin(q)*1.03+.009) for q in np.pi/2+np.array([-1,-.5,0,.5,1])*w])
 for i in range(4):
  for j in range(4):
   a,b,c,d=ap[i][j],ap[i][j+1],ap[i+1][j+1],ap[i+1][j];_w.faces.extend([(a,b,c,APRON),(a,c,d,APRON)])
 la_,dp_,a,b,c=FR[0];_w.ring(c,[.112,.028,.096],APRON,10,1.,.3,np.stack([la_,-T_[0],np.cross(la_,-T_[0])],1))
 return dict(rh=Wd('hand_r'),lh=Wd('hand_l'),head=Hc+HR@Y*.11,chest=Wd('spine_03'),shr=Wd('upperarm_r'),shl=Wd('upperarm_l'),
             face=HR@F,pel=pe,kl=kl,kr=kr,fl=Wd('foot_l'),fr=Wd('foot_r'),F=F,L=Lft,lap=FR[2][4]+FR[2][1]*FR[2][3])
