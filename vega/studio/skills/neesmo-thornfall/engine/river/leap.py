"""THE LEAP: an orc warrior runs in, jumps, slams his fist into the ground and gets up. 6.6 s, approved by the owner 2026-12-23.
It is the example of every rule in neesmo-director/references/character-animation.md: wind-up, a true jump arc, a hit that lands at full
speed, planted feet, hands that close, hair and cloth that start late and settle late. Copy it to build another big move.

 characters.put('orc_warrior','leap',t,start,facing)     t = 0..END. He travels by himself: start stays the same for the whole shot
Beats (seconds): A last step, T take-off, L landing, HIT the fist meets the ground, R0 he gets up. Put dust, sound and camera shake on L and HIT.
He faces +Z, his left is +X. Metres, seconds."""
import numpy as np
from functools import lru_cache
import orcs as O
from scipy.interpolate import PchipInterpolator as P,CubicSpline as CS
from scipy.spatial.transform import Rotation as R
rx=lambda a:R.from_euler('x',a,degrees=True).as_matrix()
un=lambda v:v/(np.linalg.norm(v)+1e-9)
def ypr(p,y,r):return R.from_euler('YXZ',[y,p,r],degrees=True).as_matrix()
def ss(t,a,b):x=np.clip((t-a)/(b-a),0,1);return x*x*(3-2*x)
o=O.load('warrior');ix=o.ix;NJ=len(o.names);B=o.T[:,:3,3];I=np.eye(3)
LIB=O.libs()[0];CLIP='Sprint_Loop';LEN=LIB.length(CLIP);PER=.76;SF=.33            # upper body from the clip; the legs and the bounce are ours. SF = part of the cycle a foot is down
HZ=240;FPS=30
# ---- run clip, sampled once
def rel(D):return np.array([D[o.parent[i]].T@D[i] if o.parent[i]>=0 else D[i] for i in range(NJ)])
NS=48;run=[]
for k in range(NS):
 W=o.retarget(CLIP,LEN*k/NS);D=W[:,:3,:3]@np.linalg.inv(o.T[:,:3,:3]);v=o.skin(W)[0];run.append((D,W[:,:3,3],v[:,1].min()))
low=min(r[2] for r in run)
FT={s:(ix('foot_'+s),ix('ball_'+s),ix('thigh_'+s),ix('calf_'+s)) for s in 'lr'}
# ---- leg cycle, u=0 when the foot lands. Reach out nearly straight, land, sink, push off straight, heel up, knee through
ZC,ZO=.52,-.68;V=(ZC-ZO)/(SF*PER)                           # ball ahead of / behind the hip at landing / push-off
XF=.15;HIP=1.12;BOB=.032
_u=[SF,.43,.53,.63,.73,.83,.93,1.];_v=-V*PER
SWZ=CS(_u,[ZO,ZO-.07,ZO-.02,-.27,.20,ZC+.01,ZC+.02,ZC],bc_type=((1,_v),(1,_v)))
SWY=CS(_u,[0,.27,.45,.50,.40,.26,.14,0],bc_type=((1,2.6),(1,-1.5)))
PIT=P([-.09,0,.05,.16,.25,SF,.43,.55,.73,.86,.91,1.,1.05],[-10,-14,0,4,28,58,84,78,30,0,-10,-14,0])
def leg(u):
 u=u%1.;return (np.array([ZC+_v*u,0.]) if u<SF else np.array([SWZ(u),SWY(u)])),float(PIT(u))
def bob(t):return HIP+BOB*np.cos(4*np.pi*((t/PER+PH0)-(SF+.5)/2))     # highest in the middle of each flight, lowest just after landing
# ---- beats
A=1.62;T=A+.27;L=T+.84;LOW=L+.23
PH0=-A/PER                                     # left foot strikes at A
def runpose(t):
 x=((t/PER+PH0-.03)%1)*NS;k=int(x)%NS;f=x-int(x);a,b=run[k],run[(k+1)%NS]
 Ra,Rb=rel(a[0]),rel(b[0]);d=R.from_matrix(np.einsum('nji,njk->nik',Ra,Rb)).as_rotvec()*f
 pos=a[1]*(1-f)+b[1]*f;pos=pos-[0,pos[0][1]-bob(t),pos[0][2]]
 return Ra@R.from_rotvec(d).as_matrix(),pos
VJ=min(V,3.0)
hipz=lambda t:V*t if t<A else V*A+(V*(t-A)+(VJ-V)*(t-A)**2/2/(T-A) if t<T else (V+VJ)/2*(T-A)+VJ*(t-T))
ZT,ZL=hipz(T),hipz(L);YT,YL=1.10,.93;G=9.81;V0=(YL-YT+G/2*(L-T)**2)/(L-T)
def herm(t,t0,t1,p0,p1,v0,v1=0):
 h=t1-t0;u=(t-t0)/h;return (2*u**3-3*u*u+1)*p0+(u**3-2*u*u+u)*h*v0+(-2*u**3+3*u*u)*p1+(u**3-u*u)*h*v1
K=lambda *k:P([q[0] for q in k],np.array([q[1] for q in k],float),extrapolate=False)
def at(f,t):return f(np.clip(t,f.x[0],f.x[-1]))
ylow=.60;R0=3.62                                            # R0 = he starts to get up
ygr=K((LOW,ylow),(LOW+.16,ylow+.02),(LOW+.36,ylow+.01),(R0,ylow),(R0+.12,ylow-.035),(R0+.5,.86),(R0+.95,1.075),(R0+1.2,1.09),(R0+1.45,1.055),(6.8,1.065))
zgr=K((LOW+.12,.40),(LOW+.3,.37),(R0,.37),(R0+.5,.30),(R0+1,.26),(6.8,.26))
xgr=K((L,0),(LOW,.02),(R0,.02),(R0+.45,.05),(R0+1,-.01),(6.8,0))
ygo=K((A,bob(A)),(A+.11,.97),(T,YT))
def pelvis(t):
 if t<T:
  y=herm(t,A+.11,T,.97,YT,0,V0) if t>A+.11 else at(ygo,t)
  return np.array([0.,y,hipz(t)])
 if t<L:return np.array([0,YT+V0*(t-T)-G/2*(t-T)**2,hipz(t)])
 y=herm(t,L,LOW,YL,ylow,V0-G*(L-T)) if t<LOW else at(ygr,t)
 z=herm(t,L,LOW+.12,0,.40,VJ) if t<LOW+.12 else at(zgr,t)
 return np.array([at(xgr,t),y,ZL+z])
# ---- keys: pitch(+ forward), yaw(+ to his left), roll
M1=T+.24;M2=L-.16
PR=K((A,(12,-8,0)),(A+.12,(19,-3,-3)),(T,(4,8,2)),(M1,(-6,14,3)),(M2,(6,6,0)),(L,(24,2,0)),(LOW,(48,10,9)),(LOW+.16,(46,9,9)),(R0,(46,8,8)),(R0+.5,(27,0,-3)),(R0+.95,(3,-10,0)),(R0+1.2,(-4,-12,1)),(R0+1.5,(2,-12,1)),(6.8,(3,-12,1)))
SPN=K((A,(8,10,0)),(A+.12,(20,4,2)),(T,(-6,-6,0)),(M1,(-24,-20,-4)),(M2,(-14,-14,-2)),(L,(16,6,0)),(LOW,(40,20,20)),(LOW+.16,(38,19,19)),(R0,(39,17,18)),(R0+.5,(34,4,3)),(R0+.95,(6,-6,0)),(R0+1.22,(-14,-8,0)),(R0+1.55,(5,-8,-1)),(6.8,(6,-8,-1)))
HD=K((A,(-10,0,0)),(T,(-2,0,0)),(M1,(18,4,0)),(M2,(28,4,0)),(L,(10,0,0)),(LOW+.05,(-4,-8,-10)),(LOW+.28,(-14,-6,-10)),(3.31,(-12,-8,-10)),(3.58,(-44,-34,6)),(R0+.5,(-40,-30,5)),(R0+.95,(-6,-26,2)),(R0+1.2,(-16,-24,2)),(R0+1.45,(8,-27,5)),(6.8,(6,-27,5)))
# hands from the shoulder in the chest frame, in arm lengths: out, up, forward ; elbow direction the same way
HR=K((A,(.35,-.62,-.55)),(A+.12,(.32,-.60,-.62)),(T,(.30,-.15,.75)),(M1-.06,(.38,.80,.20)),(M1+.12,(.34,.72,-.30)),(M2,(.32,.76,-.28)),(L-.02,(.25,.55,.66)),(LOW,(.10,-.1,.9)),(R0,(.10,-.1,.9)),(R0+.5,(.30,-.78,.25)),(R0+.95,(.50,-.62,.0)),(R0+1.2,(.66,-.50,-.10)),(R0+1.5,(.52,-.70,.18)),(6.8,(.52,-.70,.18)))
HL=K((A,(.35,-.60,-.50)),(A+.12,(.36,-.55,-.62)),(T,(.38,-.05,.78)),(M1-.06,(.52,.45,.62)),(M2,(.62,.20,.66)),(L,(.80,.12,.10)),(LOW,(.78,-.50,-.18)),(LOW+.2,(.70,-.62,-.12)),(R0,(.66,-.66,-.06)),(R0+.5,(.50,-.68,.10)),(R0+.95,(.52,-.62,-.02)),(R0+1.22,(.68,-.48,-.12)),(R0+1.53,(.54,-.69,.16)),(6.8,(.54,-.69,.16)))
EL=K((A,(.5,-.1,-1)),(T,(.8,-.4,-.4)),(M1,(1,0,.1)),(M2,(1,0,.1)),(L,(1,.1,-.2)),(LOW,(.9,.3,-.5)),(R0,(.9,.3,-.5)),(R0+.6,(.7,0,-1)),(6.8,(.8,0,-.8)))
# feet = ball of the foot. planted keys never change
PL={'l':np.array([.24,.02,0]),'r':np.array([-.34,.02,0])}
LAND={'l':np.array([.30,.02,ZL+.62]),'r':np.array([-.36,.02,ZL+.12])}
def runu(t,s):return t/PER+PH0+(.5 if s=='r' else 0)
def runfoot(t,s):
 (z,y),_=leg(runu(t,s));return np.array([XF if s=='l' else -XF,.02+y,z+V*t])
def rp(k):return K(*k)
PLANT=runfoot(A,'l')
FA={}
for s in 'lr':
 end=LAND[s]-pelvis(L)
 if s=='l':FA[s]=K((T,PLANT-pelvis(T)),(T+.12,(.20,-1.02,-.72)),(M1+.10,(.24,-.66,-.55)),(M2-.05,(.30,-.66,.12)),(L-.05,end+[0,.03,-.02]),(L,end))
 else:FA[s]=K((A,runfoot(A,s)-pelvis(A)),(A+.13,(-.16,-.70,-.25)),(T,(-.18,-.52,.42)),(M1,(-.24,-.50,.38)),(M2-.05,(-.34,-.62,.22)),(L-.05,end+[0,.03,-.01]),(L,end))
FP={'l':K((A,-14),(A+.08,0),(A+.16,14),(T,62),(T+.12,66),(M1+.1,45),(M2,8),(L-.02,6),(L+.03,0),(6.8,0)),
    'r':K((A,80),(T,18),(M1,22),(M2,20),(L,26),(LOW,40),(R0+.1,42),(R0+.55,18),(R0+.85,0),(6.8,0))}
def foot(t,s):
 if t<T and s=='l':return PLANT
 return pelvis(t)+at(FA[s],t) if t<L else LAND[s]
FIST=np.array([-.16,.195,ZL+1.02])                            # where the right fist hits the floor
HIT=LOW-.03
def breath(t):return np.sin((t-R0-1.3)*2*np.pi/1.7)*ss(t,R0+1.2,R0+1.9)
# ---- solve one moment
AL=o.align
def limb(up,lo,end,Rs,Re,Rest,tgt,pole,pos,D,l1,l2):
 a=pos[up];d=tgt-a;n=np.linalg.norm(d);m=min(n,(l1+l2)*.997);d=d/(n+1e-9)
 h=un(-np.cross(d,pole));c=np.clip((l1*l1+m*m-l2*l2)/(2*l1*m),-1,1);an=np.arccos(c)
 b=R.from_rotvec(-h*an).as_matrix()@d;kn=a+b*l1;f=un(a+d*m-kn)
 F=lambda x:np.stack([x,h,np.cross(x,h)],1)
 def G0(i,j):x=un(AL[i]@(B[j]-B[i]));q=Rest[:,1];return fr(x,un(q-x*(x@q)))
 D[up]=F(b)@G0(up,lo).T@AL[up];D[lo]=F(f)@G0(lo,end).T@AL[lo];pos[lo]=kn;pos[end]=kn+f*l2
 return max(0,n-(l1+l2))
fr=lambda b,h:np.stack([b,h,np.cross(b,h)],1)
RARM={'l':fr(np.array([1.,0,0]),np.array([0,-1.,0])),'r':fr(np.array([-1.,0,0]),np.array([0,1.,0]))};RLEG=fr(np.array([0,-1.,0]),np.array([1.,0,0]))
ln=lambda a,b:np.linalg.norm(B[a]-B[b])
MAIN=[ix(n) for n in ('pelvis','spine_01','spine_02','spine_03','neck_01','Head')]
FING={s:[(i,int(n[-1]),'Index' in n) for i,n in enumerate(o.names) if n.startswith('mixamorig:'+('Left' if s=='l' else 'Right'))] for s in 'lr'}
def thumb(i,k,sg,g):
 """open hand (g=0) to folded across the fingers (g=1)"""
 kid=[j for j in range(NJ) if o.parent[j]==i];e=B[kid[0]]-B[i] if kid else B[i]-B[o.parent[i]];d=un(AL[i]@e)
 to=un(np.array([(.58,-.74,.05),(.42,-.50,-.76),(.10,.05,-.99)][k-1])*[sg,1,1]);v=np.cross(d,to);a=np.arctan2(np.linalg.norm(v),d@to);return R.from_rotvec(un(v)*a*g).as_matrix()@AL[i]
def fk(D,p0):
 pos=np.zeros((NJ,3))
 for i in o.order:
  q=o.parent[i];pos[i]=p0 if i==0 else pos[q]+D[q]@(B[i]-B[q])
 return pos
SOLE={s:o.V[np.isin(o.J[np.arange(len(o.V)),o.W.argmax(1)],FT[s][:2])]-B[FT[s][1]] for s in 'lr'}
def floor(x,R_,s):return np.array([x[0],max(x[1],-(SOLE[s]@R_[1]).min()+.002),x[2]])
def pose(t,miss=None):
 b=breath(t);D=np.array([I]*NJ);Rp=ypr(*at(PR,t));sp=at(SPN,t-.02)+[-2.2*b,0,0];D[0]=Rp
 for j,k in ((1,.33),(2,.66),(3,1.)):D[MAIN[j]]=Rp@ypr(*(sp*k))
 ch=D[MAIN[3]];hd=at(HD,t-.02)+[1.2*b,0,0];D[MAIN[4]]=ch@ypr(*(hd*.4));D[MAIN[5]]=ch@ypr(*hd)
 for i in o.order:
  if i not in MAIN:D[i]=D[o.parent[i]]
 p0=pelvis(t)+[0,.006*b,0];w=ss(t,A-.02,A+.15);RD=None
 # arms
 for s,H,lag in (('l',HL,.05),('r',HR,.02)):
  sg=1 if s=='l' else -1;cl=ix('clavicle_'+s);h=at(H,t-lag)*[sg,1,1];lift=np.clip(h[1],0,1)*22+2*b+ss(t,R0+.9,R0+1.2)*(1-ss(t,R0+1.25,R0+1.6))*12
  D[cl]=ch@R.from_euler('z',sg*lift,degrees=True).as_matrix()
  u,f,e=(ix(n+s) for n in ('upperarm_','lowerarm_','hand_'));pos=fk(D,p0);l1,l2=ln(u,f),ln(f,e);tg=pos[u]+ch@h*(l1+l2);pl=at(EL,t-lag)*[sg,1,1]
  if s=='r':
   g=ss(t,L-.06,HIT)*(1-ss(t,R0+.02,R0+.42));wr=FIST+[0,.0,0];tg=tg*(1-g)+wr*g
  limb(u,f,e,None,None,RARM[s],tg,ch@pl,pos,D,l1,l2)
  Mh=D[f]@AL[f].T;D[e]=Mh@AL[e];fist=1+1.25*(ss(t,T,M1)*(1-ss(t,R0+.1,R0+.6))+1.0*ss(t,R0+.75,R0+1.2))*(1 if s=='r' else .95)
  for i,k,th in FING[s]:D[i]=Mh@(thumb(i,k,sg,np.clip((fist-.8)/.7,0,1)) if th else R.from_euler('z',-sg*30*fist*k,degrees=True).as_matrix()@AL[i])
  for i in o.order:
   if o.names[i].startswith('Bone') and o.parent[i] in (u,f,cl):D[i]=D[o.parent[i]]
 Rl=rel(D)
 feet={};fd={};pole={}
 for s in 'lr':feet[s]=foot(t,s) if t>=A else None;fd[s]=rx(float(at(FP[s],t)));pole[s]=Rp@np.array([(.38 if s=='l' else -.42)*(.12+.28*ss(t,T-.05,T+.2)+.6*ss(t,M1,L-.02)),0,1.])
 if w<1:                                                    # run clip, blended out at the plant
  Rr,pr=runpose(t)
  q=R.from_matrix(np.einsum('nji,njk->nik',Rr,Rl)).as_rotvec()*w;Rl=Rr@R.from_rotvec(q).as_matrix()
  rp0=pr[0]+[0,0,V*t];rp0[2]+=(hipz(t)-V*t);p0=rp0*(1-w)+p0*w;Dr=np.zeros((NJ,3,3))
  for i in o.order:Dr[i]=Rr[i] if o.parent[i]<0 else Dr[o.parent[i]]@Rr[i]
  for s in 'lr':
   ft,bl,th,ca=FT[s];x=runfoot(t,s);pt=leg(runu(t,s))[1];feet[s]=x if feet[s] is None else x*(1-w)+feet[s]*w
   if s=='l' and t>=A:feet[s]=PLANT
   fd[s]=rx(pt*(1-w)+float(at(FP[s],t))*w)
   pole[s]=np.array([.10 if s=='l' else -.10,0,1.])*(1-w)+un(pole[s])*w
 D=np.zeros((NJ,3,3))
 for i in o.order:D[i]=Rl[i] if o.parent[i]<0 else D[o.parent[i]]@Rl[i]
 pos=fk(D,p0)
 for s in 'lr':
  ft,bl,th,ca=FT[s];feet[s]=floor(feet[s],fd[s],s);an=feet[s]-fd[s]@(B[bl]-B[ft])
  e=limb(th,ca,ft,None,None,RLEG,an,pole[s],pos,D,ln(th,ca),ln(ca,ft))
  if miss is not None:miss.append((s,t,e))
  D[ft]=D[bl]=fd[s]
 return D,fk(D,p0)
# ---- hair and cloth: spring bones that start late and stop late
cen=lambda i:(o.V*np.where(o.J==i,o.W,0).sum(1)[:,None]).sum(0)/np.where(o.J==i,o.W,0).sum()
CH=[]                                                       # bone, tail(bind), stiffness, drag, gravity
def chain(names,k,dr,g):
 for a,n in enumerate(names):
  i=ix(n);kids=[j for j in range(NJ) if o.parent[j]==i];tail=B[kids[0]] if kids else B[i]+(cen(i)-B[i])*1.8;CH.append((i,tail,k,dr,g))
chain(['Bone_009','Bone_008','Bone_007','Bone_006','Bone_005','Bone_004'],30,7,9.8);chain(['Bone_025','Bone_024','Bone_023','Bone_022'],30,7,9.8)
chain(['Bone_021','Bone_020','Bone_019','Bone_018'],30,6,9.8);chain(['Bone_027','Bone_026'],90,9,6);chain(['Bone_029','Bone_028'],90,9,6)
HAIR=max(('Bone_042','Bone_043'),key=lambda n:-cen(ix(n))[2]);chain([HAIR],330,15,4);chain(['Bone_035'],260,11,4)
SKIRT={ix(f'Bone_{n:03d}') for n in (9,8,7,6,5,4,25,24,23,22,21,20,19,18)}
def simulate(t0,t1):
 st={};out=[];dt=1/HZ;n0=int(round((t0-.6)*HZ))
 for n in range(n0,int(round(t1*HZ))+1):
  t=n/HZ;D,pos=pose(t);pos=pos.copy()
  caps=[(pos[a],pos[b],r) for s in 'lr' for a,b,r in ((FT[s][2],FT[s][3],.135),(FT[s][3],FT[s][0],.13))]
  for i,tb,k,dr,g in CH:
   q=o.parent[i];pos[i]=pos[q]+D[q]@(B[i]-B[q]);r=tb-B[i];l=np.linalg.norm(r);rest=D[q]@r
   if i not in st:st[i]=[pos[i]+rest,np.zeros(3)]
   x,v=st[i];a=(pos[i]+rest-x)*k-v*dr+[0,-g,0];v=v+(a-v*8*ss(t,4.9,5.6)*(i in SKIRT))*dt;y=x+v*dt
   hit=False
   if i in SKIRT:
    for ca,cb,rad in caps:
     ab=cb-ca;c=ca+ab*np.clip((y-ca)@ab/(ab@ab),0,1);d=y-c;m=np.linalg.norm(d)
     if m<rad+.02:
      y=c+d/m*(rad+.02);hit=True
    y[1]=max(y[1],.12)
   y=pos[i]+un(y-pos[i])*l;st[i]=[y,(y-x)/dt*(.90 if hit else 1.)];D[i]=R.align_vectors((y-pos[i])[None]/l,(rest/l)[None])[0].as_matrix()@D[q]
   for j in range(NJ):
    if o.parent[j]==i:pos[j]=y if np.allclose(tb,B[j]) else pos[i]+D[i]@(B[j]-B[i])
  if t>=t0-1e-9:
   W=np.zeros((NJ,4,4));W[:,3,3]=1;W[:,:3,:3]=D@o.T[:,:3,:3];W[:,:3,3]=pos;out.append(W)
 return np.array(out)
END=6.6
@lru_cache(None)
def _film():return simulate(0,END)[::4].astype('f4')      # hair and cloth need the whole move: about a minute, once per run
def matrices(t):return _film()[int(round(np.clip(t,0,END)*HZ/4))].astype(float)
if __name__=='__main__':print('run %.2f m/s, A %.2f T %.2f L %.2f HIT %.2f R0 %.2f, he ends %.1f m ahead'%(V,A,T,L,HIT,R0,pelvis(END)[2]))
