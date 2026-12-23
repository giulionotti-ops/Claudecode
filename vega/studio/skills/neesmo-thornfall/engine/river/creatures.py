"""MOVES of Morel and Reed, written to the animation lessons: feet stay where they land, weight goes over the standing foot, loose parts arrive later.
 python creatures.py clip morel|reed walk|stand out.mp4 [seconds] | sheet morel|reed out.jpg | check
In a scene:  r=Reed();  r.show(r.walk(c),loc,facing);  done(matte=True)
 walk(c): c = steps in cycles; move loc by r.stride metres per cycle or the feet slide.   stand(t): t = seconds
"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__));A_=[os.path.abspath(a) if a.endswith(('.jpg','.mp4')) else a for a in sys.argv[1:]]
sys.path.insert(0,HERE);import clip as C
from light import *
from scipy.spatial.transform import Rotation as Ro
E=lambda x=0,y=0,z=0:Ro.from_euler('zyx',[z,y,x],degrees=True).as_matrix()   # x: nose down, hanging limbs back; y: look to his left; z: his left side up
_u=lambda v:v/(np.linalg.norm(v)+1e-12)
ez=lambda u:u*u*(3-2*u)
I=np.eye(3)
wv=lambda c,ph=0.:sin(2*pi*(c-ph))
cs=lambda c,ph=0.:cos(2*pi*(c-ph))
def swing_(a,b):
 a,b=_u(a),_u(b);v=np.cross(a,b);s=np.linalg.norm(v);return I if s<1e-9 else Ro.from_rotvec(v/s*np.arctan2(s,a@b)).as_matrix()
class Walker(C.Creature):
 def __init__(s,name,height):
  super().__init__(os.path.join(HERE,'cast',name+'.glb'),height);n=len(s.names);s.i={x:i for i,x in enumerate(s.names)};s.p=s.pivot
  s.par=[max((j for j in s.above[i] if j!=i),key=lambda j:len(s.above[j]),default=-1) for i in range(n)];s.order=sorted(range(n),key=lambda i:len(s.above[i]));s.bend={};s.stride=s.STRIDE*s.k
 def solve(s,R,move=(0,0,0),limbs=()):
  """R {joint: turn on top of the parent}, move of the hips, limbs [(joints from hip or shoulder down, place of the last one, its turn in the world)] -> 3x4 per joint"""
  G=[None]*len(s.p);P=s.p;L={s.i[l[0][0]]:l for l in limbs};hold=set()
  def put(j,r,at):G[j]=(r,at-r@P[j]);hold.add(j)
  for j in s.order:
   if j in hold:continue
   q=s.par[j];Rq=G[q][0] if q>=0 else I;at=Rq@P[j]+G[q][1] if q>=0 else P[j]+arr(move,float)
   if j not in L:put(j,Rq@R.get(s.names[j],I),at);continue
   J,goal,turn=L[j];J=[s.i[x] for x in J];goal=arr(goal,float)
   if len(J)==2:                                                         # a stump of a leg: one piece, it squashes and stretches
    b=P[J[1]]-P[j];e=_u(b);d=goal-at;k=np.linalg.norm(d)/np.linalg.norm(b);s.bend.setdefault(J[1],[]).append(k);put(j,swing_(Rq@b,d)@Rq@(I+(k-1)*np.outer(e,e)),at);put(J[1],turn,goal);continue
   a,b,c=J;l1,l2=np.linalg.norm(P[b]-P[a]),np.linalg.norm(P[c]-P[b]);d=goal-at;D=np.linalg.norm(d);s.over=max(getattr(s,'over',0),D/(l1+l2));D=min(D,(l1+l2)*.9995);e=_u(d)
   r0=P[c]-P[a];o=P[b]-P[a];o=o-(o@_u(r0))*_u(r0);o=swing_(Rq@r0,d)@Rq@o;o=_u(o-(o@e)*e);x=(l1*l1-l2*l2+D*D)/(2*D);kn=at+e*x+o*np.sqrt(max(l1*l1-x*x,0));w=at+e*D
   s.bend.setdefault(c,[]).append(degrees(np.arccos(np.clip(_u(kn-at)@_u(w-kn),-1,1))));put(a,swing_(Rq@(P[b]-P[a]),kn-at)@Rq,at);put(b,swing_(G[a][0]@(P[c]-P[b]),w-kn)@G[a][0],kn);put(c,turn,w)
  M=np.zeros((len(G),3,4))
  for j,(r,t) in enumerate(G):M[j,:,:3]=r;M[j,:,3]=t
  return M
 def corners(s,M):
  v=np.c_[s.v,np.ones(len(s.v))];return sum(s.w[:,k,None]*np.einsum('nij,nj->ni',M[s.j[:,k]],v) for k in range(4))*s.k
 def show(s,M,loc=(0,0,0),f=(0,0,1.)):
  f=_u(arr([f[0],0,f[2]],float));v=s.corners(M);v=v[:,:1]*np.cross(Y,f)+v[:,1:2]*Y+v[:,2:]*f+arr(loc,float)
  q=v.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12;mesh(v,np.repeat(n,3,0),np.arange(len(v)).reshape(-1,3),np.repeat(s.c.reshape(-1,3,3).mean(1),3,0))
 def foot(s,sd,u,land,off,lift,x=0.,out=0.):
  """place of the foot joint, tilt of the foot, turn of the toes. u 0..1: lands at 0 on the heel, rolls flat, peels off over the ball at DUTY"""
  p=s.p[s.i['Foot.'+sd]];g=1 if sd=='L' else -1;H,B=arr([0,-p[1],s.SOLE[0]]),arr([0,s.BALL-p[1],s.SOLE[1]]);L=s.STRIDE*s.DUTY/2
  if u<s.DUTY:
   a=u/s.DUTY;z=L*(1-2*a);e=max(0,(a-.58)/.42)**1.6;q=-land*(1-ez(min(1,a/.16)))+off*e;y=0;V=H if q<0 else B;toe=-off*e
  else:
   a=(u-s.DUTY)/(1-s.DUTY);z=-L-s.STRIDE*(1-s.DUTY)*a+s.STRIDE*ez(a);y=lift*sin(pi*a)**1.2*(1.15-.3*a);q=off*(1-ez(min(1,a/.75)))-land*ez(max(0,(a-.35)/.65));V=B+(H-B)*ez(a);toe=-off*(1-a)**3+s.DROOP*sin(pi*min(1,a*1.1))
  T=E(0,out*g)@E(q);return p+arr([x*g,y,z])+E(0,out*g)@V-T@V,T,E(toe)
 def steps(s):
  """(foot joint, moment in the cycle it lands, share of the cycle it is down, the middle of its sole at rest)"""
  return [(j,ph,s.DUTY,s.p[j]*[1,0,1]+arr([0,0,s.SOLE[1]*.6])) for j,ph in ((s.i['Foot.L'],0.),(s.i['Foot.R'],.5))]
 def feet(s,c,**k):return {sd:s.foot(sd,(c-ph)%1,**k) for sd,ph in (('L',0.),('R',.5))}
class Morel(Walker):
 """short legs: quick small steps, he rocks from foot to foot and the big cap follows late"""
 STRIDE=.25;DUTY=.60;CYCLE=.56;SOLE=(-.045,.075);DROOP=8.;BALL=0.
 def __init__(s,height=1.24):super().__init__('Morel',height)
 def _legs(s,F):return [((f'Thigh.{d}',f'Foot.{d}'),F[d][0],F[d][1]) for d in 'LR']
 def walk(s,c):
  F=s.feet(c,land=9,off=18,lift=.024);w=lambda ph=0.:wv(c,ph);w2=lambda ph=0.:cs(2*c,2*ph)
  R={'Hips':E(3,-11*cs(c),4.5*w(.03)),'Spine':E(1.5*w2(.12),9*cs(c,.03),-2.2*w(.06)),'Chest':E(1.5*w2(.16),9*cs(c,.05),-2.*w(.10)),'Head':E(-3-1.8*w2(.2),-5*cs(c,.07),-2.*w(.12)),
     'Cap':E(2.6*w2(.27),2.5*cs(c,.20),3.4*w(.24)),'Sword':E(0,0,2.2*w2(.25))}
  for d,g in (('L',1),('R',-1)):R['UpperArm.'+d]=E(g*20*cs(c,.05)-3,0,g*(9+2*w2(.2)));R['Forearm.'+d]=E(-16+g*10*cs(c,.13));R['Hand.'+d]=E(g*9*cs(c,.20))
  return s.solve(R,(.022*w(.03),-.004-.011*w2(.06),.004*w2(.2)),s._legs(F))
 def stand(s,t):
  b=wv(t/3.4);sh=wv(t/7.1);k=ez(min(1,max(0,((t%8.)-1.2)/.7)))-ez(min(1,max(0,((t%8.)-3.6)/.8)));m=ez(min(1,max(0,((t%8.)-5.)/.7)))-ez(min(1,max(0,((t%8.)-6.8)/.8)));k2=ez(min(1,max(0,((t%8.)-1.4)/.9)))-ez(min(1,max(0,((t%8.)-3.8)/1.)));y=26*k-20*m
  F={d:(s.p[s.i['Foot.'+d]]+arr([0,0,.018 if d=='L' else -.010]),E(0,6 if d=='L' else -9),I) for d in 'LR'}
  R={'Hips':E(0,2+.12*y,1.6*sh),'Spine':E(-.9*b,.15*y,-1.*sh),'Chest':E(-1.3*b,.12*y,-1.3*sh),'Head':E(1.2*wv(t/3.4,.12)-3*k,.6*y,2.5*k-2*m),'Cap':E(1.5*wv(t/3.4,.22)+2.5*(k-k2),-7*(k-k2),1.4*wv(t/7.1,.1)-1.5*k2),'Sword':E(0,0,.8*wv(t/3.4,.2))}
  for d,g,h in (('L',1,0.),('R',-1,.09)):R['UpperArm.'+d]=E(-3+1.5*wv(t/3.4,.1+h)+(4 if g>0 else 0),0,g*(6+1.6*wv(t/3.4,.05+h)));R['Forearm.'+d]=E(-(14 if g>0 else 8)-2*wv(t/3.4,.18+h));R['Hand.'+d]=E(3*wv(t/5.3,.2+h))
  return s.solve(R,(.014*sh,-.006+.004*b,0),s._legs(F))
class Reed(Walker):
 """long legs: an easy stride, the staff goes down with the right foot and stays where it is put"""
 STRIDE=1.06;DUTY=.62;CYCLE=1.18;SOLE=(-.075,.10);DROOP=16.;BALL=.05
 def __init__(s,height=2.05):
  super().__init__('Reed',height);v=s.v[(s.w*(s.j==s.i['Staff'])).sum(1)>.5];s.tip=v[v[:,1]<v[:,1].min()+.03].mean(0);s.tip[1]=v[:,1].min();s.grip=s.p[s.i['Hand.L']]
 def _limbs(s,F,tip,hand):
  """tip: where the staff stands; hand: where the fist wants to be (x,z); its height follows from the length of the staff"""
  a=s.grip-s.tip;n=np.linalg.norm(a);d=arr([hand[0]-tip[0],0,hand[1]-tip[2]]);d[1]=np.sqrt(n*n-d[0]**2-d[2]**2);T=swing_(a,d)
  return [((f'Thigh.{q}',f'Shin.{q}',f'Foot.{q}'),F[q][0],F[q][1]) for q in 'LR']+[(('UpperArm.L','Forearm.L','Hand.L'),arr(tip)+d,T)]
 def _toes(s,R,F):
  for d in 'LR':R['Toes.'+d]=F[d][2]
 def walk(s,c):
  F=s.feet(c,land=16,off=38,lift=.075,x=-.02,out=5);w=lambda ph=0.:wv(c,ph);w2=lambda ph=0.:cs(2*c,2*ph)
  R={'Hips':E(2,-6*cs(c,.02),2.6*w(.02)),'Spine':E(2+.8*w2(.1),5*cs(c,.04),-1.6*w(.05)),'Chest':E(2+.9*w2(.14),6*cs(c,.06),-1.6*w(.08)),'Neck':E(-1.5-1.2*w2(.18),-2*cs(c,.08),-.5*w(.12)),'Head':E(-3-1.6*w2(.22),-2.5*cs(c,.09),-.6*w(.16)),
     'UpperArm.R':E(-4-19*cs(c,.04),0,-4-1.5*w2(.15)),'Forearm.R':E(-20-12*cs(c,.12)),'Hand.R':E(4-10*cs(c,.21),0,-3)}
  for i in range(3):R[f'Finger{i}.R']=E(6-7*cs(c,.27+.03*i))
  s._toes(R,F);u=(c-.5)%1;q=.60;L=s.STRIDE*q/2;x=s.tip[0]+.03
  if u<q:z=L*(1-2*u/q);y=0.
  else:a=(u-q)/(1-q);z=-L-s.STRIDE*(1-q)*a+s.STRIDE*ez(a);y=.075*sin(pi*a)**1.3
  tip=arr([x,y,z+s.tip[2]]);hand=(s.grip[0]+.01*w(.1),s.grip[2]+.06+.36*z)
  return s.solve(R,(.022*w(.02),-.026-.019*w2(.05),.008*w2(.2)),s._limbs(F,tip,hand))
 def stand(s,t):
  b=wv(t/4.1);sh=wv(t/8.3);T=t%9.;on=lambda a,z,r=.8:ez(min(1,max(0,(T-a)/r)))-ez(min(1,max(0,(T-z)/r)));y=24*on(1.,3.6)-30*on(5.2,7.8);y2=24*on(1.15,3.8,1.)-30*on(5.35,8.,1.)
  F={d:(s.p[s.i['Foot.'+d]]+arr([.0 if d=='L' else -.02,0,-.02 if d=='L' else .09]),E(0,8 if d=='L' else -17),I) for d in 'LR'}
  R={'Hips':E(0,-4+.05*y2,-1.8+.8*sh),'Spine':E(1.5-.6*b,.12*y2,1.2-.5*sh),'Chest':E(1.-1.1*b,.12*y2,1.2-.5*sh),'Neck':E(-1+.7*wv(t/4.1,.1),.25*y,0),'Head':E(-1+1.*wv(t/4.1,.16)+3*on(5.2,7.8),.45*y,-2*on(1.,3.6)+3*on(5.2,7.8)),'Jaw':E(1.+1.*b),
     'UpperArm.R':E(3+1.5*wv(t/4.1,.08),0,-4-1.2*b),'Forearm.R':E(-16-2.5*wv(t/4.1,.16)),'Hand.R':E(3+3*wv(t/5.7,.2),0,-3)}
  for i in range(3):R[f'Finger{i}.R']=E(7+6*wv(t/3.1,.12*i))
  tip=s.tip+arr([.05,-s.tip[1],.10]);return s.solve(R,(.028-.012*sh,-.018+.004*b,0),s._limbs(F,tip,(s.grip[0]+.004*sh,s.grip[2]+.03+.004*b)))
WHO=dict(morel=Morel,reed=Reed)
def studio_(w,h,H):
 size(w,h);faces.clear();top,low=arr([.30,.38,.42]),arr([.17,.19,.21]);look('studio',gold=(.86,.78,.66),amb=(.52,.54,.58),sky=(top,low),reach=max(2.5,H*1.6),centre=(0,H/2,0));Q=60.
 faces.extend([(arr([-Q,0.,-Q]),arr([-Q,0,Q]),arr([Q,0,-Q]),low),(arr([Q,0,-Q]),arr([-Q,0,Q]),arr([Q,0,Q]),low)])
 for k in range(-12,13):                                                 # thin lines on the floor: they show that the feet do not slide
  for a,b in ((arr([k*.5,.002,-6.]),arr([.012,0,0])),(arr([-6.,.002,k*.5]),arr([0,0,.012]))):
   l=arr([0,0,12.]) if b[0] else arr([12.,0,0]);col=low*1.9;q=[a-b,a-b+l,a+b,a+b+l];faces.extend([(q[0],q[1],q[2],col),(q[2],q[1],q[3],col)] if b[0] else [(q[0],q[2],q[1],col),(q[2],q[3],q[1],col)])
 stage(backdrop=True)
def face_(yaw):a=radians(yaw);return (sin(a),0,cos(a))
def cam_(tg,sz):d=2.004*sz;return [tg[0],tg[1]+.12*d,tg[2]+d]
if __name__=='__main__':
 job=A_[0]
 if job=='check':
  import make
  for n,K in WHO.items():
   o=K()
   for act,T in (('walk',1.),('stand',9.)):
    o.bend={};o.over=0;slip=[];last={};low_=[]
    for i in range(48):
     c=T*i/48;M=getattr(o,act)(c);v=o.corners(M);low_.append(v[:,1].min())
     for d in 'LR':
      if act=='stand' or ((c-(0 if d=='L' else .5))%1)/o.DUTY<.55:
       j=o.i['Foot.'+d];B=(M[j,:,:3]@(o.p[j]+arr([0,-o.p[j][1],o.SOLE[1]]))+M[j,:,3])*o.k+(arr([0,0,c*o.stride]) if act=='walk' else 0)
       if d in last and last[d][0]==i-1 and (act=='stand' or ((c-(0 if d=='L' else .5))%1)/o.DUTY>.17):slip.append(np.linalg.norm((B-last[d][1])[[0,2]]))
       last[d]=(i,B)
     if i%8==0:
      for g,p_,z_ in make.loose(v,.012*o.height):print('  LOOSE',n,act,i,round(g,3),p_.round(2),round(z_,2))
    print(n,act,'lowest %.3f .. %.3f m | slide per frame max %.4f m | arm/leg reach %.3f'%(min(low_),max(low_),max(slip),o.over))
    for j,b in o.bend.items():print('   ',o.names[j],np.round(b[::4],2 if o.names[j][0]=='F' and n=='morel' else 0))
 elif job=='sheet':
  o=WHO[A_[1]]();H=o.height;studio_(560,700,H);S=Image.new('RGB',(560*8,700*4))
  for r,(act,yaw) in enumerate((('walk',90),('walk',25),('walk',180),('stand',20))):
   for i in range(8):o.show(getattr(o,act)(i/8 if act=='walk' else i*9/8),(0,0,0),face_(yaw));done(matte=True);tg=[0,H*.5,0];S.paste(shoot(0,cam_(tg,H*1.25),tg,1.),(560*i,700*r))
  S.save(A_[2],quality=90)
 else:
  who,act,out=A_[1:4];sec=float(A_[4]) if len(A_)>4 else 6.;o=WHO[who]();H=o.height;studio_(1440,1080,H);n=sec/o.CYCLE
  def frame(t):
   if act=='walk':f=face_(55);x=o.stride*(t/o.CYCLE-n/2);p=arr([f[0],0,f[2]])*x;o.show(o.walk(t/o.CYCLE),p,f)
   else:p=arr([0,0,0.]);o.show(o.stand(t),p,face_(18))
   done(matte=True);tg=[p[0]*.9,H*.5,p[2]*.75];return shoot(t,cam_(tg,H*1.3),tg,1.)
  import tempfile,shutil;tmp=os.environ.get('TF_CLIP') or tempfile.mkdtemp();os.environ['TF_CLIP']=tmp;film(frame,sec,tmp,24)
  subprocess.run(['ffmpeg','-v','error','-y','-framerate','24','-i',tmp+'/f%03d.jpg','-vf','scale=960:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-crf','17',out],check=True);shutil.rmtree(tmp)
