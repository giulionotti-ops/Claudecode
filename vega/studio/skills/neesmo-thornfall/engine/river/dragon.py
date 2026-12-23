"""THE DRAGON: 5 m tall, 7.7 m long, moves written by hand.
 python dragon.py sheet turnaround.jpg | clip walk|stand|fly out.mp4 [seconds] | check
In a scene:  d=Dragon();  d.show(d.walk(c),loc,facing);  done(matte=True)
 walk(c): c = steps in cycles; move loc by STRIDE metres per cycle or the feet slide.   stand(t), fly(t): t = seconds
"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__));A_=[os.path.abspath(a) if a.endswith(('.jpg','.mp4')) else a for a in sys.argv[1:]]
sys.path.insert(0,HERE);import clip as C
from light import *
from scipy.spatial.transform import Rotation as Ro
STRIDE=1.5;DUTY=.66;CYCLE=1.5;FLAP=1.15                                    # metres, share of the time a foot is down, seconds, seconds
E=lambda x=0,y=0,z=0:Ro.from_euler('zyx',[z,y,x],degrees=True).as_matrix() # x: nose down / tail up, y: look to his left, z: roll
_u=lambda v:v/(np.linalg.norm(v)+1e-12)
ez=lambda u:u*u*(3-2*u)
def swing_(a,b):
 a,b=_u(a),_u(b);v=np.cross(a,b);s=np.linalg.norm(v);return np.eye(3) if s<1e-9 else Ro.from_rotvec(v/s*np.arctan2(s,a@b)).as_matrix()
def frame_(d,n):d=_u(d);n=_u(n-(n@d)*d);return np.stack([d,n,np.cross(d,n)],1)
WING={'L':('spine_06','spine_12','spine_11',('spine_27','spine_26','spine_25'),('spine_30','spine_29','spine_28'),('spine_32','spine_31'),('spine_34','spine_33')),
      'R':('spine_05','spine_08','spine_07',('spine_17','spine_16','spine_15'),('spine_20','spine_19','spine_18'),('spine_22','spine_21'),('spine_24','spine_23'))}
NECK=('neck_01','neck1','neck2','neck_04');TAIL=('tail_01','tail_02','tail1','tail2','tail_05','tail4','tail_07')
class Dragon(C.Creature):
 stride=STRIDE;CYCLE=CYCLE
 def __init__(s,path=os.path.join(HERE,'cast','Dragon.glb'),height=5.):
  super().__init__(path,height);n=len(s.names);s.i={x:i for i,x in enumerate(s.names)};s.par=[max((j for j in s.above[i] if j!=i),key=lambda j:len(s.above[j]),default=-1) for i in range(n)]
  s.order=sorted(range(n),key=lambda i:len(s.above[i]));s.p=s.pivot;s.U=s.v[:,1].max()/.75;s.sole={}     # U: metres per unit of the original file
 def _sole(s,k):
  """points under the paw, seen from the foot joint"""
  if k not in s.sole:
   kind,sd=k.split('.');f=s.i[f'{kind}Foot.{sd}'];own=[j for j in range(len(s.p)) if f in s.above[j]]+([s.i[n] for n in ('frontLeg.%s_%02d'%(sd,q) for q in range(7,13)) if n in s.i] if kind=='front' else [])
   v=s.v[np.isin(s.j[np.arange(len(s.j)),s.w.argmax(1)],own)];s.sole[k]=np.unique(v[v[:,1]<s.p[f][1]].round(4),axis=0)-s.p[f]
  return s.sole[k]
 def steps(s):
  """(foot joint, moment in the cycle it lands, share of the cycle it is down, the middle of its sole at rest)"""
  return [(s.i['%sFoot.%s'%tuple(k.split('.'))],ph,DUTY,(s.p[s.i['%sFoot.%s'%tuple(k.split('.'))]]+s._sole(k).mean(0))*[1,0,1]) for k,ph in (('rear.L',0.),('front.L',.25),('rear.R',.5),('front.R',.75))]
 def solve(s,R,move=(0,0,0),feet=None,wings=None,ground=True):
  """R {joint: 3x3 turn on top of the parent}, move of the hips, feet {'rear.L':(place of the foot joint, shin turn, paw turn)...}, wings {'L':(arm,forearm,finger1,finger2 directions, up)} -> 4x4 per joint"""
  G=[None]*len(s.p);hold={}
  def put(j,rot,at):G[j]=(rot,at-rot@s.p[j])                              # joint j turned by rot, sitting at 'at'
  at=lambda q,j:G[q][0]@s.p[j]+G[q][1]
  def legs(k):
   kind,sd=k.split('.');a,b,c,f=[s.i[f'{kind}{x}.{sd}'] for x in ('Upr','Lwr','Horselink','Foot')];q=s.par[a];h=at(q,a);goal,shin,paw=feet[k];goal=goal+arr([0,max(0,-(goal[1]+(s._sole(k)@E(paw).T)[:,1].min())) if ground else 0,0]);Rq=G[q][0]
   seg=s.p[c]-s.p[f];w=goal+E(shin)@seg;l1,l2=np.linalg.norm(s.p[b]-s.p[a]),np.linalg.norm(s.p[c]-s.p[b]);d=w-h;D=np.linalg.norm(d);s.reach=max(getattr(s,'reach',0),D/(l1+l2))
   if D>(l1+l2)*.999:w=h+d/D*(l1+l2)*.999;d=w-h;D=(l1+l2)*.999;goal=w-E(shin)@seg
   D=max(D,abs(l1-l2)*1.02);x=(l1*l1-l2*l2+D*D)/(2*D);y=np.sqrt(max(l1*l1-x*x,0));e=_u(d);b0=s.p[c]-s.p[a];o=s.p[b]-s.p[a];o=o-(o@_u(b0))*_u(b0);o=swing_(b0,d)@o;o=_u(o-(o@e)*e);kn=h+e*x+o*y
   put(a,swing_(Rq@(s.p[b]-s.p[a]),kn-h)@Rq,h);put(b,swing_(Rq@(s.p[c]-s.p[b]),w-kn)@Rq,kn);put(c,E(shin),w);put(f,E(paw),goal);hold[f]=1;hold[b]=hold[c]=1
   return goal
  def wing(sd):
   r,el,wr,f1,f2,c1,c2=[s.i[x] if isinstance(x,str) else [s.i[y] for y in x] for x in WING[sd]];arm,fore,d1,d2,up=[_u(arr(x,float)) for x in wings[sd]];P=s.p;sg=1 if sd=='L' else -1
   n0=_u(np.cross(P[wr]-P[el],P[f1[2]]-P[wr]))*sg;T=lambda a,b,d:frame_(d,up)@frame_(P[b]-P[a],n0).T
   put(r,T(r,el,arm),at(s.par[r],r));put(el,T(el,wr,fore),at(r,el));put(wr,T(el,wr,fore),at(el,wr))
   for f,d in ((f1,d1),(f2,d2)):
    Q=T(f[0],f[2],d)
    for j in f:put(j,Q,at(s.par[j],j));hold[j]=1
   hold[el]=hold[wr]=1
  wr={s.i[WING[k][0]]:k for k in (wings or {})};lg={s.i[k.split('.')[0]+'Upr.'+k.split('.')[1]]:k for k in (feet or {})}
  for j in s.order:
   if j in hold:continue
   q=s.par[j]
   if j in wr:wing(wr[j]);continue
   if j in lg:legs(lg[j]);continue
   a=at(q,j) if q>=0 else s.p[j]+arr(move,float);r=(G[q][0] if q>=0 else np.eye(3))@R.get(s.names[j],np.eye(3));put(j,r,a)
  M=np.zeros((len(G),3,4))
  for j,(r,t) in enumerate(G):M[j,:,:3]=r;M[j,:,3]=t
  # toes hang on the paw; front toes are children of the wrist in this rig
  for sd in 'LR':
   f=s.i['frontFoot.'+sd]
   for k in range(7,13):
    if 'frontLeg.%s_%02d'%(sd,k) in s.i and feet:M[s.i['frontLeg.%s_%02d'%(sd,k)]]=M[f]
  return M
 def corners(s,M):
  v=np.c_[s.v,np.ones(len(s.v))];return sum(s.w[:,k,None]*np.einsum('nij,nj->ni',M[s.j[:,k]],v) for k in range(4))*s.k
 def show(s,M,loc=(0,0,0),f=(0,0,1.)):
  f=_u(arr([f[0],0,f[2]],float));v=s.corners(M);v=v[:,:1]*np.cross(Y,f)+v[:,1:2]*Y+v[:,2:]*f+arr(loc,float)
  q=v.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
  mesh(v,np.repeat(n,3,0),np.arange(len(v)).reshape(-1,3),np.repeat(s.c.reshape(-1,3,3).mean(1),3,0))
 def rest(s):return {k:(s.p[s.i['%sFoot.%s'%tuple(k.split('.'))]].copy(),0.,0.) for k in ('rear.L','rear.R','front.L','front.R')}
 def _line(s,R,t,neck=(0,0),sway=3.,tail=5.,per=4.,lift=0.):
  """neck and tail as one wave that runs outwards"""
  for i,n in enumerate(NECK):R[n]=E(neck[0]/4+.8*sin(2*pi*(t/per-.08*i)),neck[1]/4+sway/4*sin(2*pi*(t/(per*1.7)-.06*i)))
  for i,n in enumerate(TAIL):R[n]=E(lift/7+.7*sin(2*pi*(t/per-.1*i)),tail/3*sin(2*pi*(t/per-.11*i)))
  return R
 def _wingrest(s,R,a,b=0.):
  for sd,sg in (('L',1),('R',-1)):
   r,el,w,f1,f2,_,_=WING[sd];R[r]=E(0,0,sg*a);R[w]=E(b);R[f1[0]]=E(0,0,-sg*a*.6)
  return R
 def stand(s,t):
  b=sin(2*pi*t/3.6);R=s._line({},t,(2,0),14,7,5.2,2.5);R['spine_03']=E(-.6*b);R['chest']=E(.5*b);R['head']=E(1.5*sin(2*pi*t/4.4));s._wingrest(R,1.6*b+1.,.8*b);return s.solve(R,(0,-.035+.018*b,0),s.rest())
 def walk(s,c):
  U=s.U;F={}
  for k,ph in (('rear.L',0),('front.L',.25),('rear.R',.5),('front.R',.75)):
   u=(c-ph)%1;p,_,_=s.rest()[k];L=STRIDE/s.k*DUTY/2;rear=k[0]=='r'
   if u<DUTY:
    a=u/DUTY;z=L*(1-2*a);y=0;late=ez(max(0,(a-.62)/.38));shin=(-7+14*a+20*late) if rear else (-4+8*a+20*late);paw=14*late;y=.02*U*late*.5
   else:
    a=(u-DUTY)/(1-DUTY);z=-L+2*L*ez(a);y=(.052 if rear else .058)*U*sin(pi*a)**1.1+.01*U*(1-a)**2;shin=(27*(1-a)-7*a if rear else 24*(1-a)-4*a)+34*sin(pi*a);paw=14*(1-a)**2+44*sin(pi*a*.92)*(1-a*.55)
   F[k]=(p+arr([0,y,z+(.0 if rear else -.004*U)]),shin,paw)
  w=2*pi*c;R=s._line({},c*CYCLE,(9,0),0,9,CYCLE*2,6)
  for i,n in enumerate(NECK):R[n]=R[n]@E(1.1*sin(2*w-.5*i),-.9*sin(w+.8))
  R['hips']=E(1.*sin(2*w+1.),2.2*sin(w+.5),1.8*sin(w-1.2));R['spine2']=E(0,-1.8*sin(w+.4),-1.2*sin(w-1.2));R['spine_03']=E(-.8*sin(2*w+1),-1.8*sin(w+.2),-.8*sin(w-1.));R['chest']=E(0,-1.*sin(w),.9*sin(w+.6));R['head']=E(-6-1.6*sin(2*w-2.2),1.2*sin(w+.8))
  s._wingrest(R,3+1.6*sin(2*w-.9),1.2*sin(2*w-1.6));return s.solve(R,(0,(-.0215+.0035*cos(2*w+.6))*U,-.004*U),F)
 def fly(s,t):
  """wing beat on the spot; the way through the air is up to the scene"""
  U=s.U;q=(t/FLAP)%1;down=.56;a=cos(pi*q/down) if q<down else -cos(pi*(q-down)/(1-down));up=0 if q<down else sin(pi*(q-down)/(1-down));lag=lambda d:(lambda x:cos(pi*x/down) if x<down else -cos(pi*(x-down)/(1-down)))((q-d)%1)
  W={}
  for sd,sg in (('L',1),('R',-1)):
   th=[10+36*x for x in (a,lag(.05),lag(.10),lag(.14))]                  # shoulder, forearm, inner and outer finger follow each other
   th[0]*=.8;fold=up*26
   def d(el,back):b=radians(back);e=radians(el);return arr([sg*cos(b)*cos(e),cos(b)*sin(e),-sin(b)])
   e=radians(th[1]);n=arr([-sg*sin(e),cos(e),.10*(1 if up else -.6)]);W[sd]=(d(th[0]+up*12,14+fold*.7),d(th[1]-up*10,-12+fold*.4),d(th[2]-up*14,72+fold*.45),d(th[3]-up*20,22+fold),n)
  bob=-a*.05*U+.0*U;R=s._line({},t,(0,0),5,6,3.4,16);R['hips']=E(12+2*a);R['spine_03']=E(-1.5*a);R['chest']=E(2*a);R['head']=E(-8+2*a)
  for n,x in zip(NECK,(38,20,-8,-46)):R[n]=R[n]@E(x)
  F={}
  for k in s.rest():
   rear=k[0]=='r';h=s.p[s.i[('rearUpr.' if rear else 'frontUpr.')+k[-1]]];o=1 if k[-1]=='L' else -1;sw=2*sin(2*pi*(t/FLAP-.2+(.06*o)))
   F[k]=(h+arr([o*(.030 if rear else .012)*U,(-.115 if rear else -.150)*U+bob+(0 if rear else -.03*U),(-.235 if rear else -.070)*U]),(78 if rear else 72)+sw,(100 if rear else 92)+sw)
  return s.solve(R,(0,bob,0),F,W,False)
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
  for n,fn,T in (('stand',d.stand,3.6),('walk',d.walk,1.),('fly',d.fly,FLAP)):
   d.reach=0;L=[]
   for i in range(12):
    M=fn(T*i/12);v=d.corners(M);L.append(v[:,1].min())
    if i%3==0:
     for g,p_,z_ in make.loose(v,.03):print('  LOOSE',n,i,round(g,3),p_.round(2),round(z_,2))
   print(n,'lowest point %.3f .. %.3f m, legs stretched to %.2f'%(min(L),max(L),d.reach))
 else:
  act,out=A_[1:3];sec=float(A_[3]) if len(A_)>3 else 6.;studio_(1620,1080);d=Dragon()
  def frame(t):
   if act=='walk':
    f=face_(62);x=STRIDE*t/CYCLE;p=arr([f[0],0,f[2]])*(x-STRIDE*sec/CYCLE/2);d.show(d.walk(t/CYCLE),p,f);tg=[p[0]*.92,2.45,p[2]*.6];z=6.9
   elif act=='stand':p=(0,0,0);d.show(d.stand(t),p,face_(38+6*t));tg=[0,2.5,0];z=6.6
   else:d.show(d.fly(t),(0,2.6,0),face_(30+22*t));tg=[0,4.6,0];z=10.
   done(matte=True);return shoot(t,cam_(tg,z),tg,1.)
  import tempfile,shutil;tmp=os.environ.get('TF_CLIP') or tempfile.mkdtemp();os.environ['TF_CLIP']=tmp;film(frame,sec,tmp,24)
  subprocess.run(['ffmpeg','-v','error','-y','-framerate','24','-i',tmp+'/f%03d.jpg','-vf','scale=1080:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-crf','17',out],check=True);shutil.rmtree(tmp)
