"""THE RED KNIGHT: the owner's own first knight, his own armour (pieces, facets, colours) worn by the Quaternius man (2026-12-23).
Pale faceted plate, slotted great helm, sun disc and horn on his right shoulder, torn red mantle, tabard and cape,
two-handed sword with a ruby. 1.90 m to the top of the helm.

 python red_knight.py              -> red_knight.jpg (stand, walk, sword on the hip, kneel, sit x front/3-4/side/back)

In a scene:  import red_knight as RK
 RK.draw(RK.walk(cycles),loc,f,t)                 hands itself to light.py, no done() needed; f = facing (level). Move loc by f*RK.STRIDE*cycles or the feet slide
 sword='carry' both hands, blade up (walk) | 'plant' point in the ground, right hand on it (stand, kneel, sit) | 'hip' sheathed, hands free
 rh=, lh= dict(t=world point) moves a free hand there; look = turn of the head, pitch = nod (radians)
No plate is redrawn, only the boots are new (the owner chose them): each one is only moved onto the man's own joint and drawn in to his limb (FIT), so nothing floats or opens up when he moves."""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import templar as T,manrig as MR
from templar import *
from templar import _tent,_clear,_len
from scipy.ndimage import map_coordinates,grey_dilation
from scipy.interpolate import NearestNDInterpolator
_y=MR.C.V[MR._COV][:,:,1];_BODY=MR._COV[(_y.max(1)<.13)|(_y.min(1)>.43)]     # his calves are inside the greaves
SUIT=arr([.030,.033,.042]);GLOVE_=arr([.030,.028,.028]);DEEP=arr([.15,.010,.014]);GOLD=arr([.66,.42,.13]);RIM=arr([.46,.29,.10])
DYE=dict(tabard=.50,mantle=.50,scarf=.50,cape=.55)                        # how dark his red cloths are dyed
HELM_SIZE=.83                                                             # helm against its first size
BL=1.10;TOP=1.903                                                         # sole to the top of the helm, standing: same as the first version
# ------------------------------------------------------------ his pieces, each in the space of the joint that carries it (y up the limb, z front)
_D=np.load(os.path.join(HERE,'cast','red_knight.npz'));RAW={k[:-2]:[_D[k[:-2]+e].astype(float) for e in ('_v','_n','_c')] for k in _D.files if k.endswith('_v')}
for k,q in DYE.items():RAW[k][2]=RAW[k][2]*q
FIT=dict(tas=.95,knee=.92,greave=.95,cap=.94,lame=.90,elbow=.70)     # how much a plate is drawn in around its limb
def piece(k,o,end=None,s=1.,sy=1.):
 """o = the joint in the armour's own space; end = the next joint down the limb"""
 v,n,c=RAW[k];R=basis(arr(o,float)-end,Z) if end is not None else np.eye(3);d=arr([s,sy,s]);q=((v-o)@R.T)*d;m=(n@R.T)/d;m/=np.linalg.norm(m,axis=1)[:,None]+1e-9
 return q,m,np.arange(len(v)).reshape(-1,3),c
HIP,KNE,ANK=arr([.135,.97,-.028]),arr([.160,.535,-.034]),arr([.208,.086,-.060]);SHO,ELB=arr([.236,1.445,-.050]),arr([.272,1.170,-.056]);_m=lambda p,sd:p*[sd,1,1]
P_={}
for s,sd in (('l',1),('r',-1)):
 for k in range(4):P_['tas%d'%k,s]=piece(f'tas{k}_{s}',_m(HIP,sd),_m(KNE,sd),FIT['tas'])
 P_['knee',s]=piece('knee_'+s,_m(KNE,sd),_m(ANK,sd),FIT['knee']);P_['greave',s]=piece('greave_'+s,_m(KNE,sd),_m(ANK,sd),FIT['greave'])
 q=FIT['cap'] if s=='r' else .74;P_['cap',s]=piece('cap_'+s,_m(SHO,sd),None,q,q)      # the left one lies under the mantle
 for k in range(3):P_['lame%d'%k,s]=piece(f'lame{k}_{s}',_m(SHO,sd),_m(ELB,sd),FIT['lame'])
 for k in '01':P_['elbow'+k,s]=piece(f'elbow{k}_{s}',_m(ELB,sd),_m(ELB+ELB-SHO,sd),FIT['elbow'],.85)
def _boots():
 """leather boot with four lames over the toes and a heel plate; the sole bends at the ball of the foot"""
 k=dict(DARK=arr([.222,.217,.210]),LEATH=arr([.05,.036,.028]),LIP=arr([.46,.29,.10]));o={n:getattr(T,n) for n in k}
 for n,v in k.items():setattr(T,n,v)
 try:return T._boot()
 finally:
  for n,v in o.items():setattr(T,n,v)
BOOT=_boots()
HELM=piece('helm',arr([0,1.686,0]));NECK,TORSO,BELT,SCARF,MANT,HORN,DISC=[piece(k,Y*1.455) for k in ('neck','torso','belt','scarf','mantle','horn','disc')];SWORD=piece('sword',arr([0.,0,0]))
BELT[0][:]*=[.90,1,.90]                                          # drawn in to the waist
def tube(rows,k=10):
 """faceted closed plate around the forearm: rows (distance from the elbow 0-1, radius, colour), a new colour starts a new band"""
 V=[];C=[]
 a=np.linspace(0,2*pi,k+1)+pi/k
 for (y0,r0,c0),(y1,r1,c1) in zip(rows,rows[1:]):
  A,B_=[np.stack([r*np.cos(a),0*a-y,r*.92*np.sin(a)],1) for y,r in ((y0,r0),(y1,r1))]
  for i in range(k):V+=[A[i],B_[i],B_[i+1],A[i],B_[i+1],A[i+1]];C+=[c1]*6
 V=arr(V);q=V.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12;n*=np.sign((n*(q.mean(1)*[1,0,1])).sum(1)+1e-9)[:,None]
 return V,np.repeat(n,3,0),np.arange(len(V)).reshape(-1,3),arr(C,float)
_b,_s,_g,_k=(.123,.133,.148),(.31,.34,.36),(.56,.36,.15),(.050,.045,.043)
FORE=tube([(.02,.050,_b),(.02,.067,_b),(.09,.067,_b),(.09,.072,_g),(.13,.0715,_g),(.13,.069,_s),(.50,.063,_s),(.50,.060,_b),(.84,.053,_b),(.84,.058,_g),(.885,.058,_g),(.885,.053,_k),(.95,.055,_k),(.95,.050,_k),(1.02,.052,_k),(1.02,.046,_k),(1.10,.040,_k)])
SCAB=None
FISTS={}
def fist(c=1.):
 """black segmented glove"""
 c=round(float(c)*20)/20
 if c not in FISTS:
  k=dict(STEEL=arr([.10,.10,.105]),DARK=arr([.050,.048,.050]),LIP=arr([.12,.115,.11]),BLACK=GLOVE_);o={n:getattr(T,n) for n in k}
  for n,v in k.items():setattr(T,n,v)
  try:FISTS[c]=T._fist(c)
  finally:
   for n,v in o.items():setattr(T,n,v)
 return FISTS[c]
def _scabbard():
 L=[]
 def s(y0,y1,w0,w1,t,col):
  a,v=np.meshgrid(np.linspace(0,2*pi,13),np.linspace(0,1,5));w=w0+(w1-w0)*v;P=np.stack([w*np.cos(a),y0+(y1-y0)*v,t*np.sin(a)],-1);return sheet(P,col,None,.002,col=np.broadcast_to(arr(col),P.shape))
 return merge([s(.03,1.12,.056,.040,.024,DEEP*1.3),s(.03,.12,.060,.058,.028,GOLD),s(.36,.39,.056,.055,.026,GOLD),s(1.02,1.17,.043,.008,.025,GOLD)])
SCAB=_scabbard()
# ------------------------------------------------------------ his cloths: the folds and torn edges are his, the smooth surface under them moves
class Cloth:
 def __init__(s,k,o,nu,nv):
  v,n,c=RAW[k];v=v-o;s.c=c;w,inv=np.unique(v.round(4),axis=0,return_inverse=True);s.inv=inv.reshape(-1);s.tri=np.arange(len(v)).reshape(-1,3)
  y1,y0=w[:,1].max(),w[:,1].min();q=(y1-w[:,1])/(y1-y0);b=np.linspace(0,1,nv);lo=arr([w[abs(q-t)<.06][:,0].min() for t in b]);hi=arr([w[abs(q-t)<.06][:,0].max() for t in b]);lo,hi=[gaussian_filter(x,2,mode='nearest') for x in (lo,hi)]
  cx,hw=np.interp(q,b,(lo+hi)/2),np.interp(q,b,(hi-lo)/2);u=np.clip((w[:,0]-cx)/hw,-1,1);s.U,s.V=np.meshgrid(np.linspace(-1,1,nu),b)
  g=NearestNDInterpolator(np.c_[u,q*3],w[:,2])(s.U,s.V*3);s.G=np.stack([((lo+hi)/2)[:,None]+((hi-lo)/2)[:,None]*s.U,y1-(y1-y0)*s.V,gaussian_filter(g,(1.5,nu/14),mode='nearest')],-1)
  s.at=np.stack([q*(nv-1),(u+1)/2*(nu-1)]);s.off=w-s.take(s.G);s.w=w
 def take(s,G):return np.stack([map_coordinates(G[...,k],s.at,order=1,mode='nearest') for k in range(3)],1)
 def frame(s,G):
  a=np.gradient(G,axis=1);b=-np.gradient(G,axis=0);a/=np.linalg.norm(a,axis=-1)[...,None]+1e-9;b-=a*(a*b).sum(-1)[...,None];b/=np.linalg.norm(b,axis=-1)[...,None]+1e-9;return a,b,np.cross(a,b)
 def on(s,G):
  """vertices of the cloth when its smooth surface is G (same grid): folds are carried along with the surface"""
  if not hasattr(s,'loc'):F=[s.take(x) for x in s.frame(s.G)];s.loc=np.stack([(s.off*x).sum(1) for x in F],1)
  F=[s.take(x) for x in s.frame(G)];return s.take(G)+sum(s.loc[:,k:k+1]*F[k] for k in range(3))
 def draw(s,Q):
  v=Q[s.inv];q=v.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12;mesh(v,np.repeat(n,3,0),s.tri,s.c)
TAB=Cloth('tabard',arr([0,.95,0]),31,41);CAPE=Cloth('cape',Y*1.455,41,61);RU,RV,KU,KV=TAB.U,TAB.V,CAPE.U,CAPE.V
CAPE_G=CAPE.G.copy();CAPE_G[...,0]=KU*np.interp(KV,[0,.12,1],[.225,.262,.315])     # it lay on one shoulder only and slid off: now it hangs from both, straight down his back
# ------------------------------------------------------------ the knight
STRIDE=MR.STR;SCALE=1.
def walk(c):
 """c = phase in cycles. Hips a little higher than the bare man's, so the leg is nearly straight when it lands and when it carries"""
 a=MR.walk(c);a['pel']=a['pel']+[0,.012,0];a['c']=c;return a
def stand(t):
 """at ease: point of the sword in the ground at his right, right hand on the grip, left arm loose, weight on the left leg.
 He breathes, his weight drifts, now and then he looks around"""
 a=MR.stand(t);W=a['W'];ft=a['feet'];b0=(ft['l'][0]+ft['r'][0])/2;R=lambda ax,d:Rotation.from_euler(ax,np.radians(d)).as_matrix();J=MR.J0
 for s,x,z,y in (('l',.125,-.035,14),('r',-.150,.075,-24)):          # model space: x = his left, z = forward
  Q=R('y',y);b=arr([b0[0]+x,.015,b0[2]+z]);ft[s]=(b+Q@(J[MR.ix('foot_'+s)]-J[MR.ix('ball_'+s)]),Q,Q,b)
 br=sin(2*pi*t/3.9);dr=sin(2*pi*t/7.3+.5);lag=lambda q:sin(2*pi*t/7.3+.5-q)
 a['pel']=arr([b0[0]+.036+.010*dr,.957+.0025*br,b0[2]-.052+.004*sin(2*pi*t/5.9)])
 for n,ax,d in (('pelvis','z',3.2+.5*dr),('spine_01','z',-2.4-.5*lag(.35)),('spine_02','x',-1.2-.9*br),('spine_03','z',-2.0-.6*lag(.7)),('spine_03','y',3.+1.2*lag(.6)),('clavicle_l','z',.8*sin(2*pi*t/3.9-.3)),('upperarm_l','z',5+.8*lag(1.1)),('upperarm_l','x',-12.+1.5*lag(1.3)),('lowerarm_l','x',-10.+1.*lag(1.6))):MR.C.rotate(W,MR.ix(n),R(ax,d))
 u=(t%9.)/9.;g=lambda a_,b_:float(sm(arr(u),a_,b_));lk=.42*(g(.20,.27)-g(.42,.50))-.30*(g(.62,.70)-g(.88,.96))
 a['idle']=dict(look=.10+lk+.02*lag(.9),pitch=-.05-.015*br,arm=.010*lag(1.2));return a
def _skin2(piece,W,B,a,b,anchor,w):
 """bend a piece between two joints; w = share of joint b per vertex"""
 x,n,tri,c=piece;q=x+anchor;v=0;m=0
 for k,u in ((a,1-w[:,None]),(b,w[:,None])):
  D_=MR.D(W,k);v=v+u*((q-MR.J0[MR.ix(k)])@D_.T+W[MR.ix(k)][:3,3]);m=m+u*(n@D_.T)
 mesh(v@B,(m/np.maximum(1e-9,np.linalg.norm(m,axis=1))[:,None])@B,tri,c);return v@B
def _over(z,x,y,V,sign=1,gap=.012,most=9.):
 """lay a hanging cloth (rows go down) in front of (sign 1) or behind (-1) the plates V: pushed out where they touch, falling freely below"""
 z=z*sign;g=.008;V=V*[1,1,sign];lo=arr([-.6,-1.1]);n=(150,240);H=np.full(n,-1.);i=((V[:,:2]-lo)/g).round().astype(int);k=((i>=0)&(i<n)).all(1);np.maximum.at(H,(i[k,0],i[k,1]),V[k,2]);H=grey_dilation(H,size=(9,9))
 p=np.clip(((np.stack([x,y],-1)-lo)/g).round().astype(int),0,arr(n)-1);need=np.clip(H[p[...,0],p[...,1]]+gap-z,0,most);d=need.copy()
 for a in range(1,len(d)):d[a]=np.maximum(d[a],d[a-1]*(1-1.6/len(d)))
 return sign*(z+np.maximum(need,gaussian_filter(grey_dilation(d,size=(3,5)),(1.5,2.2),mode='nearest')))
def _taut(y,z):
 """a cloth pushed out by a knee: pulled straight from the belt to the knee, the whole width comes along, and it keeps its length"""
 n=len(z);z0=z[:1]+np.linspace(0,1,n)[:,None]*.02;d=np.maximum(z-z0,0);d=.45*d+.55*d.max(1,keepdims=True);r=np.arange(n)[:,None]/(n-1.)
 k=d/np.maximum(r,.15);k=np.maximum.accumulate(k[::-1],0)[::-1];d=np.maximum(d,k*r);d=gaussian_filter(d,(2.,3.),mode='nearest');d*=sm(r,0,.10);z=np.maximum(z,z0+d)
 dy,dz=np.diff(y,axis=0),np.diff(z,axis=0);dy=-np.sqrt(np.maximum(dy**2-dz**2,(.35*dy)**2));return np.concatenate([y[:1],y[:1]+np.cumsum(dy,0)]),z
def _dense(v):
 """corners, edge middles and centres of the triangles"""
 q=v.reshape(-1,3,3);return np.concatenate([v,(q[:,0]+q[:,1])/2,(q[:,1]+q[:,2])/2,(q[:,2]+q[:,0])/2,q.mean(1)])
def draw(body,loc,f,t,P=None,sword=None,look=0.,pitch=0.,rh=None,lh=None,tip=None,split=True):
 """body = walk()/stand(), or None with P=dict(root,up,mode='kneel'|'sit'|'stand',ank,pole,...) for an authored pose (metres, before his size factor)"""
 loc=arr(loc,float);R=T.solve(body,f,t,P);rest=body.get('idle') if P is None else None;mode='walk' if P is None else P.get('mode','stand');floor=None if P is None else P.get('floor');cfloor=None if P is None else P.get('capefloor',floor)
 sword=sword or ('plant' if mode in('kneel','sit') or rest else 'carry')
 if rest:look=look+rest['look'];pitch=pitch+rest['pitch']
 S,B,W,root,up,chest,front,M,Mp,g=[R[k] for k in ('S','B','W','root','up','chest','front','M','Mp','g')];head=R['head']
 hf=unit(f*cos(look)+S*sin(look));hu=unit(Y*cos(pitch)+hf*sin(pitch));hf=unit(hf*cos(pitch)-Y*sin(pitch));H=basis(hu-.06*hf if not pitch else hu,hf)
 J={s:[g(n+s) for n in ('thigh_','calf_','foot_','upperarm_','lowerarm_','hand_')] for s in 'lr'}
 if rest and lh is None:lh=dict(rest=J['l'][3]-S*.165-Y*.445+f*.035+S*rest['arm'],c=.5,pole=-S*.6-f*.8)
 first=len(extras);scaled=[first];LT=sys.modules.get('light') if split else None
 def size():
  for o in extras[scaled[0]:]:o[:,:,:3]=o[:,:,:3]*SCALE+loc
  scaled[0]=len(extras)
 st=sin(2*pi*t/1.1)
 # ---- sword and hands. G rows: across, blade, flat
 hold={}
 if sword=='carry':
  bd=unit(Y+f*.10+S*.10+.015*st*S);c=chest+f*.305-Y*.425+S*(.055+.010*st)+Y*.006*sin(4*pi*t/1.1)
  for _ in range(40):                                            # both hands must really reach the grip
   gu=c+bd*.18;ta={'r':gu-bd*.095,'l':gu-bd*.245};far=max(np.linalg.norm(ta[s]-J[s][3]) for s in 'lr')
   if far<.480:break
   c=c+unit((J['l'][3]+J['r'][3])/2-c)*.008
  hold=ta
 elif sword=='plant':
  d=arr(tip,float)/SCALE-loc/SCALE if tip is not None else f*(.50 if mode!='sit' else .56)+S*.27+Y*(floor or 0.)
  bd=-unit(d-Y*.10-(J['r'][3]+f*.30-Y*.02));bd=unit(-Y*1.-f*.10+S*.02);gr=d-bd*(BL+.10)
  for _ in range(60):                                            # the point stays, the sword leans until his hand is on the grip
   v=J['r'][3]-gr;n_=np.linalg.norm(v)
   if n_<.470:break
   gr=gr+v/n_*.012;bd=unit(d-gr);gr=d-bd*(BL+.10)
  if rest and tip is None:gr=f*.30+S*.315+Y*1.165;d=gr+f*.13+S*.05;d=d-Y*d[1];bd=unit(d-gr);gr=d-bd*(BL+.10)     # it stands still, he moves behind it
  gu=d-bd*BL;hold={'r':gu-bd*.10}
  if lh is None and mode=='kneel':lh=dict(rest=J['l'][1]+Y*.120-f*.015,zz=Y,kx=unit(S+.2*f),c=.45)
  elif lh is None:lh=dict(rest=J['l'][1]+Y*.125-f*.09,zz=Y,kx=unit(S+.2*f),c=.45)
 else:
  L_=unit(Mp[0]-Y*Mp[0][1]);bd=unit(-Y*.62-f*.80+L_*.16);gu=root+L_*.262-f*.02+Y*.03
 for s,sg in (('l',-1),('r',1)):
  sh=J[s][3];hd=rh if sg>0 else lh;tg=hold.get(s)
  if tg is None and hd is not None:tg=hd['rest'] if 'rest' in hd else (arr(hd['t'],float)-loc)/SCALE
  if tg is None:continue
  hand=T.reach(sh,tg,.490);w=1. if hd is None else hd.get('w',1.);hand=J[s][5]+(hand-J[s][5])*w;el=ik2(sh,hand,sg*S*.55-Y-.40*f if hd is None or 'pole' not in hd else arr(hd['pole'],float),UPA,FOA)
  MR.limb2(W,'upperarm_'+s,'lowerarm_'+s,'hand_'+s,B@el,B@hand);J[s][4]=el;J[s][5]=hand
 MR.setrot(W,'Head',(H@B.T).T);c_=MR._COV;MR._COV=_BODY;MR.skin(W,B,H,SUIT);MR._COV=c_
 def put(piece,pos,ax):
  x,n,tri,c=piece;nn=n@np.linalg.inv(ax).T;nn/=np.maximum(1e-9,np.linalg.norm(nn,axis=1))[:,None];mesh(x@ax+pos,nn,tri,c);return x@ax+pos
 put(HELM,head,H);tor=_skin2(TORSO,W,B,'pelvis','spine_03',MR.CHB+[0,0,.043],sm(TORSO[0][:,1]+1.455,1.0,1.26));bel=_skin2(BELT,W,B,'pelvis','spine_03',MR.CHB+[0,0,.043],sm(BELT[0][:,1]+1.455,1.06,1.32));put(NECK,chest,M)
 caps={};arms=[];legs=[];plate=[tor,bel]                               # plate = what the cloths have to stay in front of or behind
 for s,sd in (('l',1),('r',-1)):
  hip,knee,ank,sh,el,w=J[s];sg=-sd
  th=basis(hip-knee,f if abs(unit(hip-knee)@f)<.9 else up)
  if th[0]@Mp[0]<0:th=np.diag([-1.,1,-1])@th
  for k in range(4):plate.append(put(P_['tas%d'%k,s],hip,MR.slerp(Mp.T,th.T,(.30,.62,.88,1.)[k]).T))
  sa=basis(knee-ank,f if abs(unit(knee-ank)@f)<.9 else -Y);sa=_len(sa,np.linalg.norm(knee-ank)/np.linalg.norm(KNE-ANK));plate.append(put(P_['greave',s],knee,sa))
  ka=unit(unit(hip-knee)*.6+unit(knee-ank));kf=unit(knee-(hip+ank)/2) if np.linalg.norm(knee-(hip+ank)/2)>.06 else f;plate.append(put(P_['knee',s],knee,basis(ka,unit(f*.25+kf) if ka@kf<.9 else f)))
  i=MR.ix('foot_'+s);x=BOOT[0];_skin2(BOOT,W,B,'foot_'+s,'ball_'+s,MR.J0[i],sm(x[:,2],.10,.17))
  ua=basis(sh-el,front if abs(unit(sh-el)@front)<.9 else up)
  if ua[0]@M[0]<-.2:ua=np.diag([-1.,1,-1])@ua
  caps[s]=put(P_['cap',s],sh,MR.slerp(M.T,ua.T,.18 if s=='r' else 0.).T)
  for k,q in enumerate((.42,.70,.92)):put(P_['lame%d'%k,s],sh,MR.slerp(M.T,ua.T,q).T)
  ax=unit(sh-w);o=el-(sh+w)/2;o=unit(unit(o-ax*(o@ax)+1e-6*S)+.25*sg*S)
  for k,d in (('1',unit(unit(sh-el)*1.6+unit(el-w))),('0',unit(unit(sh-el)+unit(el-w)*1.6))):put(P_['elbow'+k,s],el,basis(d,unit(np.cross(d,o))*sd))
  # glove: x along the knuckles to the index side, y to the elbow, z out of the back of the hand
  hd=rh if sg>0 else lh;fa=unit(el-w);ob=unit(sg*S+.35*f);on=s in hold;q=fist(1. if hd is None or on else hd.get('c',1.))
  kx=(bd if sword=='carry' else -bd if False else bd) if on else unit(np.cross(fa,ob)*(1 if np.cross(fa,ob)@f>0 else -1))
  if hd is not None and 'kx' in hd and not on:kx=unit(arr(hd['kx'],float))
  y_=unit(fa-kx*(fa@kx));z_=np.cross(kx,y_);z_=z_ if z_@(unit(arr(hd['zz'],float)) if hd is not None and 'zz' in hd and not on else ob)>0 else -z_
  if hd is not None and 'zz' in hd and not on:z_=unit(arr(hd['zz'],float));kx=unit(kx-z_*(kx@z_));y_=np.cross(z_,kx);y_=y_ if y_@fa>0 else -y_
  A=arr([kx,y_,z_]);gp=w+(arr([0,.022,.006])@A if on else 0);put(q,gp,A);wr=gp+y_*.042-z_*.0;put(FORE,el,_len(basis(el-wr,z_),np.linalg.norm(el-w)))
  arms+=[(sh,el,.104),(el,w,.085)];legs+=[(hip+(knee-hip)*.15,knee,.115),(knee,ank,.09)]
 put(HORN,chest,M);put(DISC,chest,M)
 fl_=unit(f-bd*(f@bd)) if sword!='hip' else unit(S-bd*(S@bd));G=basis(bd,fl_);put(SWORD,gu,G)
 if sword=='hip':put(SCAB,gu,G)
 size()
 if LT:LT.done();scaled[0]=0                                     # steel shines, wool does not: two groups for the light
 # ---- cloth, in the walk frame B around the root
 put(SCARF,chest,M);
 sh,el=J['l'][3],J['l'][4];ua=basis(sh-el,front if abs(unit(sh-el)@front)<.9 else up);ua=np.diag([-1.,1,-1])@ua if ua[0]@M[0]<-.2 else ua
 x,n,tri,c=MANT;w=(sm(x[:,0],.13,.30)*(1-.35*sm(x[:,1],-.02,.10)))[:,None];Q_=MR.slerp(M.T,ua.T,.45).T;o=(sh-chest)@M.T;v=(x@M+chest)*(1-w)+((x-o)@Q_+sh)*w;m=(n@M)*(1-w)+(n@Q_)*w
 mesh(v,m/(np.linalg.norm(m,axis=1)[:,None]+1e-9),tri,c)
 loc_=lambda q:(q-root)@B.T
 lc=lambda c:[(loc_(a_),loc_(b_),r_) for a_,b_,r_ in c]
 kn=[J['l'][1],J['r'][1]];low=(_dense(np.concatenate([q for i_,q in enumerate(plate) if i_<4 or 8<=i_<12]))-root)@B.T;back=(_dense(np.concatenate(plate+list(caps.values())))-root)@B.T;plate=(_dense(np.concatenate(plate))-root)@B.T
 ph=2*pi*body['c'] if P is None and 'c' in body else None;go=ph is not None       # cloth swings with his own steps, a little late
 w=sm(RV,0,.28)[...,None];G=loc_((TAB.G@Mp)*(1-w)+(TAB.G@B)*w+root);x,y,z=G[...,0],G[...,1],G[...,2]     # the top edge is fixed to the belt
 x=x+(.020*RV*np.sin(ph-1.-RV) if go else .006*RV*np.sin(1.3*t-RV));z=z+(.014*RV**1.5*np.sin(2*ph-1.-2*RV) if go else .004*RV**1.5*np.sin(1.9*t-2*RV))
 if mode=='sit':
  kl=(loc_(kn[0])+loc_(kn[1]))/2;o=arr([0,.05,.19]);d=kl+arr([0,.05,-.01])-o;Lk=np.linalg.norm(d);s_=RV*.62;g_=np.clip(s_/Lk,0,1);ov=np.maximum(s_-Lk,0);x=RU*.128
  xt=.114+(abs(kn[0]-kn[1])@abs(S)/2-.114)*g_;lift=np.sqrt(np.maximum(.135**2-(abs(x)-xt)**2,0))*sm(g_,.02,.3);y=o[1]+d[1]*g_+lift*(1-sm(ov,0,.1))+.02-np.maximum(ov-.03,0)*.97;z=o[2]+d[2]*g_+.08*sm(ov,0,.07)+lift*.5*sm(ov,0,.05)
 elif mode=='kneel':x=x*(1-.25*sm(RV,0,.3))-.075*sm(RV,0,.35);z=_tent(z,x,y,[(a_,b_,r_*.72) for a_,b_,r_ in lc(legs[:2])],1,.62)
 if mode!='sit':fr_=low if mode=='kneel' else plate;z=_over(z,x,y,fr_[fr_[:,2]>0],1,.022)
 if mode=='walk':y,z=_taut(y,z)
 if floor is not None:fy=floor-root[1]+.012;b_=np.maximum(fy-y,0);y=np.maximum(y,fy+.004*np.sin(RU*7));z=z+b_*.6
 TAB.draw(TAB.on(np.stack([x,y,z],-1))@B+root)
 # cape: hangs from the chest, below the shoulders it hangs in the walk frame
 w=sm(KV,.10,.50)[...,None];Q=loc_((CAPE_G@M)*(1-w)+(CAPE_G@B)*w+chest)
 x=Q[...,0]*1.;y=Q[...,1]*1.;z=Q[...,2]+.045*sm(KV,.02,.22);d=KV**1.5
 if go:x=x+d*.045*np.sin(ph-1.3-1.6*KV);z=z-d*(.16+.035*np.sin(2*ph-1.2-3*KV));y=y+d*(.03+.012*np.sin(2*ph-1.2-3*KV))
 else:x=x+d*.012*np.sin(.86*t+.2-1.5*KV);z=z-d*(.05+.010*np.sin(1.25*t-2*KV))
 sc=[(gu+bd*.05,gu+bd*1.05,.06)] if sword=='hip' else []
 if mode=='sit':x=x*(1-.35*sm(KV,.15,.5))
 z=lerp(z[...,None],_tent(z,x,y,lc((legs if mode!='sit' else [])+arms+sc),-1,.05)[...,None],sm(KV,.22,.46))[...,0]
 z=_over(z,x,y,back[back[:,2]<0],-1,.022)
 if cfloor is not None:fy=cfloor-root[1]+.03;b_=np.maximum(fy-y,0);y=np.where(b_>0,fy+.012*np.sin(KU*14+b_*20)*np.clip(b_*8,0,1)+.012,y);z=z-b_*.72
 if mode=='sit':e_=np.maximum(-.45-z,0);z=z+e_*.94;y=np.maximum(y-e_/.72,.03-root[1])        # what is left hangs over the back edge of the seat
 Q=CAPE.on(np.stack([x,y,z],-1))
 if cfloor is not None and mode!='sit':Q[:,1]=np.maximum(Q[:,1],cfloor-root[1]+.008)
 CAPE.draw(Q@B+root)
 size()
 if LT:LT.done(matte=True)
 w_=lambda p:p*SCALE+loc
 return dict(root=w_(root),chest=w_(chest),head=w_(head),rhand=w_(J['r'][5]),lhand=w_(J['l'][5]),guard=w_(gu),blade=bd,lknee=w_(kn[0]),rknee=w_(kn[1]),lankle=w_(J['l'][2]),rankle=w_(J['r'][2]),H=H,M=M,S=S,f=f)
def _top():
 """his height standing, sole to helm"""
 keep=extras[:],faces[:];extras.clear();faces.clear()                    # a scene may already have things waiting to be drawn
 draw(stand(0.),arr([0.,0,0]),-X,0.,split=False);v=[e.reshape(-1,9)[:,:3] for e in extras];extras[:]=keep[0];faces[:]=keep[1];z=[q for q in v if len(q)==len(HELM[0])][0];return z[:,1].max()-min(q[:,1].min() for q in v)
_lo=arr([0,HELM[0][:,1].min()+.03,0]);HELM=((HELM[0]-_lo)*HELM_SIZE+_lo,)+HELM[1:]
SCALE=TOP/_top();STRIDE=MR.STR*SCALE;CYCLE=1.1                              # measured with the small helm: he stays 1.90 m to the top of it
def _authored(mode):
 f=-X;S=np.cross(f,Y)
 if mode=='kneel':return dict(root=arr([0,.55,0]),up=unit(Y+f*.22),mode='kneel',floor=0.,capefloor=0.,ank=[f*.36-S*.13+Y*.09,-f*.36+S*.13+Y*.11],pole=[f+Y*.4,f-Y*.6])
 return dict(root=arr([0,.55,0]),up=unit(Y+f*.05),mode='sit',floor=0.,capefloor=.45,ank=[f*.42-S*.15+Y*.09,f*.42+S*.15+Y*.09],pole=[f+Y*.5,f+Y*.5])
O_=arr([0.,0,0])
POSES=dict(stand=lambda:draw(stand(0.),O_,-X,0.),walk=lambda:draw(walk(.1),O_,-X,.1),hip=lambda:draw(walk(.55),O_,-X,.6,sword='hip'),kneel=lambda:draw(None,O_,-X,0.,P=_authored('kneel'),pitch=-.18),sit=lambda:draw(None,O_,-X,0.,P=_authored('sit')))
def _seat():
 q=[arr([x,y,z]) for y in (0,.44) for x,z in ((-.12,-.35),(.42,-.35),(.42,.35),(-.12,.35))];c=(.10,.085,.07)
 for a,b,d,e in ((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):faces.extend([(q[a],q[b],q[d],c),(q[a],q[d],q[e],c)])
def picture(poses=None,angles=(0,40,90,180),path='red_knight.jpg',w=600,h=760,dist=4.7,target=.98,zoom=1.):
 import light as L
 faces.clear();extras.clear();L.look('studio');L.size(w,h)
 for x in np.arange(-6,6,.5):
  for z in np.arange(-6,6,.5):q=[arr([x+i,0,z+j]) for i,j in ((0,0),(.5,0),(.5,.5),(0,.5))];faces.extend([(q[0],q[3],q[1],(.3,.3,.3)),(q[1],q[3],q[2],(.3,.3,.3))])
 L.stage(backdrop=True);poses=poses or list(POSES);im=Image.new('RGB',(w*len(angles),h*len(poses)));tg=arr([0,target,0],float)
 for j,n in enumerate(poses):
  for i,an in enumerate(angles):
   r=radians(an)
   if n=='sit':_seat();L.done(matte=True)
   POSES[n]();im.paste(L.shoot(1.,tg+arr([-cos(r),.06,sin(r)])*dist,tg,zoom),(w*i,h*j))
 im.save(path,quality=93)
if __name__=='__main__':picture()
