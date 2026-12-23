"""Rowan's armour, piece by piece, in bind space. build() -> one skinned soup: V,N,C,J,W,K (K: 0 leather 1 steel 2 fur 3 cloth 4 gold)."""
import os
from forge import *
from qchar import Character,HERE
BODY=Character(os.path.join(HERE,'cast','Rowan.glb'));ix=BODY.ix;JT=BODY.T[:,:3,3]
STEEL=arr([.080,.082,.089]);DSTEEL=arr([.053,.054,.060]);LIP=arr([.20,.20,.206]);DLIP=arr([.16,.16,.165])
HIDE=arr([.150,.150,.156]);LEATH=arr([.060,.057,.057]);LLIP=arr([.17,.165,.16]);GOLD=arr([.44,.275,.10])
BLUE=arr([.180,.194,.216]);FURD=arr([.285,.268,.245]);FURL=arr([.560,.528,.480]);BROWN=arr([.215,.125,.066])
LEA,STL,FUR,CLO,GLD=range(5)
# dense samples of the body surface, with their skin weights
_r=np.random.RandomState(1)
def _samples(n=260000):
 F=BODY.F;V=BODY.V;q=V[F];a=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1);f=_r.choice(len(F),n,p=a/a.sum())
 u=np.sqrt(_r.rand(n));v=_r.rand(n);b=np.stack([1-u,u*(1-v),u*v],1);t=F[f]
 return (V[t]*b[...,None]).sum(1),unit((BODY.N[t]*b[...,None]).sum(1)),t[np.arange(n),b.argmax(1)]
SP,SN,SV=_samples()
_full=np.zeros((len(BODY.V),len(BODY.names)));np.add.at(_full,(np.arange(len(BODY.V))[:,None],BODY.J),BODY.W)
grp=lambda *k:sum(_full[:,i] for i,n in enumerate(BODY.names) if any(n.startswith(q) for q in k))
WARM=grp('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb');WLEG=grp('thigh','calf','foot','ball');WTOR=grp('spine','pelvis','clavicle','neck')
TREE=cKDTree(BODY.V)
tor=(WARM[SV]<.45)&(SP[:,1]<1.93)&(SP[:,1]>1.0)
TORSO=Section(SP[tor],1,lambda s:np.stack([0*s,0*s-.02],-1),1.02,1.92,smooth=(1.6,1.2))
armL=(SP[:,0]>.2)&(WARM[SV]>.5)&(SP[:,0]<.93)
ARM=Section(SP[armL],0,lambda s:np.stack([1.785+0*s,-.092+.02*sm(s,.6,.9)],-1),.22,.92)
legL=(SP[:,0]>0)&(SP[:,1]<1.08)&(SP[:,1]>.12)
def _lc(s):return np.stack([np.interp(s,[.1,.4,.7,1.05],[.150,.156,.150,.130]),np.interp(s,[.1,.2,.4,.7,1.05],[-.095,-.10,-.10,-.055,-.03])],-1)
LEG=Section(SP[legL],1,_lc,.13,1.05,smooth=(1.4,1.2))

OUT=[]
def put(p,joint=None,kind=STL,k=6):
 """joint: name, {name:weight}, callable V->(n,65) weights, or None = follow the skin under it"""
 V=p[0];n=len(V)
 if joint is None:
  d,i=TREE.query(V,k=k);w=1/(d+.01);w/=w.sum(1,keepdims=True);M=(_full[i]*w[...,None]).sum(1)
 elif callable(joint):M=joint(V)
 else:
  M=np.zeros((n,len(BODY.names)))
  for a,b in ({joint:1.} if isinstance(joint,str) else joint).items():M[:,ix(a)]=b
 J=np.argsort(-M,1)[:,:4];W=np.take_along_axis(M,J,1);W/=W.sum(1,keepdims=True)
 OUT.append((V,p[1],p[3],J,W,np.full(n,kind)))
def both(p,joint,kind=STL):
 put(p,joint+'_l' if isinstance(joint,str) else joint,kind);put(flip(p),joint+'_r' if isinstance(joint,str) else joint,kind)
def only(*names):
 """skin weights limited to some joints (keeps collars off the arms)"""
 I=[ix(n) for n in names]
 def f(V):
  d,i=TREE.query(V,k=8);w=1/(d+.02);M=(_full[i]*w[...,None]).sum(1);K=np.zeros_like(M);K[:,I]=M[:,I]+1e-4;return K/K.sum(1,keepdims=True)
 return f
def cracked(P,s=.085,seed=2):
 """cracked hide: distance to the cell border and a value per cell"""
 r=np.random.RandomState(seed);lo=P.min(0)-.1;hi=P.max(0)+.1;n=int(np.prod(hi-lo)/s**3*1.4);c=lo+r.rand(n,3)*(hi-lo);q=P+(np.stack([noise(P+k,26) for k in (0,3,7)],-1)-.5)*.045
 sc=arr([.75,1.35,1.]);d,i=cKDTree(c*sc).query(q*sc,k=2);return d[:,1]-d[:,0],r.rand(n)[i[:,0]]

# ================================================================ the man under it: hide, wrapped legs, gloves
def body():
 V=BODY.V.copy();N=BODY.N;F=BODY.F;J=BODY.J;W=BODY.W
 # split every triangle in four so the hide can carry relief
 e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);u,inv=np.unique(e,axis=0,return_inverse=True);inv=inv.ravel();m=len(F);o=len(V)
 a,b,c=(inv[:m]+o,inv[m:2*m]+o,inv[2*m:]+o);Fu=_full
 V=np.concatenate([V,V[u].mean(1)]);N=unit(np.concatenate([N,N[u].mean(1)]));Fu=np.concatenate([Fu,Fu[u].mean(1)])
 F=np.concatenate([np.stack([F[:,0],a,c],1),np.stack([a,F[:,1],b],1),np.stack([c,b,F[:,2]],1),np.stack([a,b,c],1)])
 g=lambda *k:sum(Fu[:,i] for i,n in enumerate(BODY.names) if any(n.startswith(q) for q in k))
 hand=g('hand','index','middle','ring','pinky','thumb');leg=g('thigh','calf','foot','ball')*sm(-V[:,1],-1.12,-1.02);head=g('Head')
 d,cv=cracked(V);crack=sm(d,.003,.022);h=.011*crack+.006*cv*crack
 col=paint(V,HIDE,.35)*(.80+.42*cv)[:,None]*(.48+.52*crack)[:,None]
 col=lerp(col,LLIP,.55*bump(d,.020,.006)*noise(V,30))
 # wrapped thighs: slanting bands
 th=np.arctan2(np.abs(V[:,0])-_lc(V[:,1])[:,0],V[:,2]-_lc(V[:,1])[:,1]);sl=(V[:,1]*1.+.030*np.sin(th*1.+.6)+.010*noise(V,9))/.052;fr=sl-np.floor(sl)
 hb=.012*fr**.7;cb=paint(V,HIDE*.75,.35)*(.35+.65*sm(fr,.0,.22))[:,None];cb=lerp(cb,LLIP*.8,.6*sm(fr,.86,.97)*noise(V,24))
 h=h*(1-leg)+hb*leg;col=lerp(col,cb,leg)
 h=h*(1-hand)+.011*hand;col=lerp(col,paint(V,DSTEEL*.9,.35),hand);h*=1-head
 V=V+N*h[:,None]
 keep=(head[F].max(1)<.5)&(V[F][:,:,1].max(1)>.17)
 F=F[keep];p=crease(V,F,col,.55)
 q=V[F].reshape(-1,3);M=Fu[F].reshape(-1,65);ok=np.linalg.norm(np.cross(*(np.diff(V[F],axis=1).transpose(1,0,2))),axis=1)>1e-10;M=M[np.repeat(ok,3)]
 put(p,lambda _:M,LEA)

# ================================================================ helm (origin = head joint)
H0=JT[ix('Head')]
def helm():
 L=[];o=H0+arr([0,.115,-.004])
 def rad(th):return .128*np.sin(th),np.where(np.cos(th)>0,.150,.152)*np.cos(th)
 # skull: long overlapping lames running front to back
 nu,nv=97,34;a=np.linspace(-1,1,nu);v=np.linspace(0,1,nv);A,V_=np.meshgrid(a,v)      # a: ear to ear over the top, v: brow to nape
 ph=A*pi/2*1.12;lat=np.sin(ph);up=np.cos(ph);t=radians(8)+V_*radians(205)
 band=np.abs(A)*5.4+.5;fr=band-np.floor(band);step=.0042*(1-fr)**.8
 R_=1+.045*np.cos(t-1.9)
 y=up*np.sin(t);z=up*np.cos(t)+0*A;x=lat
 P=np.stack([x*.130*R_,y*.172*R_+.0*V_,z*.158*R_+.0],-1);nn=unit(P*[1/.130**2,1/.172**2,1/.158**2])
 cr=.004*bump(A,0,.055);P=P+nn*(step+cr+.004*noise(P,22))[...,None]
 c=paint(P,DSTEEL*1.05,.6)*(.40+.6*sm(fr,.02,.20)*sm(1-fr,.0,.10))[...,None];c=lerp(c,LIP*.8,.55*bump(fr,.10,.08)*sm(noise(P,20),.35,.7))
 L.append((sheet(P,DSTEEL,DLIP,.007,col=c,out=(0,0,0)),STL))
 # cheek and nape lames
 for k,(y0,y1,s0,s1) in enumerate([(.075,-.035,1.05,1.05),(-.018,-.092,1.00,1.03),(-.080,-.135,.95,1.05)]):
  a,v=np.meshgrid(np.linspace(radians(62),radians(298),53),ticks(8));x,z=rad(a);s=s0+(s1-s0)*v;yy=y0+(y1-y0)*v-.018*np.abs(np.sin(a*4))*(v>.9)*(k>0)
  L.append((sheet(np.stack([x*s,yy,z*s-.004],-1),DSTEEL*(1.-.1*k),DLIP,.006,out=(0,0,0)),STL))
 # the face: one hard-edged mask, cut eyes, breath holes
 def zc(y):return np.interp(y,[-.175,-.150,-.09,-.03,.012,.05,.10],[.150,.160,.176,.188,.166,.163,.160])
 def face(uv,d,off=0.):
  x,y=uv[:,0],uv[:,1];ax=np.abs(x);w=np.interp(y,[-.175,-.09,0,.1],[.050,.095,.124,.128])
  side=.60*np.minimum(ax,.030)+.30*np.clip(ax-.030,0,.032)+1.25*np.clip(ax-.062,0,1)
  ck=-.012*bump(ax,.045,.018)*bump(y,-.085,.040)                                  # sunken cheeks
  br=.016*sm(y,.004,.020)*(1-sm(y,.045,.085))*sm(.115-ax,0,.03)                      # brow shelf
  eye=-.016*bump(ax,.052,.028)*bump(y-.32*(ax-.05),-.016,.018)
  return np.stack([x,y,zc(y)-side+ck+br+eye+off],1)
 out=[(0,-.178),(.026,-.160),(.052,-.128),(.080,-.080),(.098,-.050),(.116,-.022),(.119,.030),(.112,.064),(.070,.074),(.030,.092),(0,.110)]
 out=out+[(-x,y) for x,y in out[::-1][1:-1]]
 eye=lambda s:[(s*.016,-.023),(s*.050,-.010),(s*.097,.004),(s*.091,-.013),(s*.062,-.024),(s*.034,-.031)]
 slot=lambda s,x,y,h:[(s*(x-.0030),y-h*.4),(s*x,y-h),(s*(x+.0034),y-h*.2),(s*(x+.0022),y+h),(s*(x-.0022),y+h*.8)]
 holes=[eye(1),eye(-1)]+[slot(s,x,y,h) for s in (-1,1) for x,y,h in ((.030,-.104,.0055),(.049,-.086,.0060),(.044,-.118,.0050),(.063,-.098,.0045))]
 def fc(V,uv,d):
  x,y=uv[:,0],uv[:,1];c=paint(V,STEEL*1.05,.7);c=lerp(c,LIP*1.15,.75*bump(np.abs(x),0,.006)*sm(-y,-.03,.01));c=lerp(c,LIP*.9,.6*bump(y,.012,.007)*(np.abs(x)<.1))
  c=c*(1-.45*bump(np.abs(x),.047,.018)*bump(y,-.085,.04))[:,None];return c*(1-.6*bump(np.abs(x),.052,.04)*bump(y-.32*(np.abs(x)-.05),-.022,.020))[:,None]
 L.append((cut(out,face,STEEL,holes,.006,.0065,LIP*.9,.005,.003,colf=fc,out=(0,0,-.1),ang=.86),STL))
 L.append((cut([(x*.97,y*.97) for x,y in out],lambda u,d:face(u,d,-.022),(.004,.004,.005),(),.003,.02,out=(0,0,-.1)),LEA))
 # second brow plate, a widow's peak riding over the mask
 bp=[(0,-.050),(.012,-.022),(.050,-.006),(.098,.009),(.123,.018),(.119,.056),(.086,.086),(.045,.102),(0,.112)];bp=bp+[(-x,y) for x,y in bp[::-1][1:-1]]
 def bf(uv,d):
  p=face(np.stack([uv[:,0],np.minimum(uv[:,1],.05)],1),d,.006);p[:,1]=uv[:,1];p[:,2]+=.006-.10*np.minimum(np.abs(uv[:,0]),.05)-.9*np.clip(uv[:,1]-.075,0,1)*.55+.004*bump(np.abs(uv[:,0]),.045,.010);return p
 L.append((cut(bp,bf,STEEL,(),.007,.009,LIP,.006,.003,wear=.6,out=(0,0,-.1)),STL))
 L.append((horn([0,.145,.036],[0,.285,.050],.031,DSTEEL*1.15,(0,0,0),tip=LIP*.9),STL))      # the tall horn
 L.append((horn([0,.122,.094],[0,.212,.126],.022,DSTEEL*1.15,(0,0,0),tip=LIP*.9),STL))
 L.append((horn([0,.150,-.060],[0,.205,-.078],.016,DSTEEL*1.15,(0,0,0),tip=LIP*.9),STL))
 for x in (-1,1):L+=[(q,STL) for q in studs([[x*.124,.030,.055],[x*.128,-.004,.02]],.007,LIP*.8)]
 for p,k in L:put(move((p[0]*1.06,)+p[1:],None,o),'Head',k)

# ================================================================ scarf
def scarf():
 W=only('neck_01','spine_03','clavicle_l','clavicle_r')
 cen=lambda y:arr([0*y,y,-.030+.02*sm(1.95-y,0,.2)])
 def wrap(y0,y1,r0,r1,dip0,dip1,ph,amp,seed,nv=22):
  a,v=np.meshgrid(np.linspace(-pi,pi,121)[:-1],np.linspace(0,1,nv));fr=np.exp(-(a/.75)**2)
  y=(y0+(y1-y0)*v)-(dip0+(dip1-dip0)*v)*fr;r=(r0+(r1-r0)*v**.8)
  fold=amp*np.sin(v*9.+1.8*np.cos(a+ph)+ph+2.5*noise(np.stack([a*0,v*.3,a*.1],-1)+seed,6))+amp*.5*np.sin(v*19+a*1.5+ph)
  rx=r*1.10+fold;rz=r*np.where(np.cos(a)>0,.98,.92)+fold
  P=np.stack([rx*np.sin(a),y+.010*np.sin(3*a+ph)*v,-.028+rz*np.cos(a)+.035*v*fr],-1)
  # never inside the chest
  b=TORSO.at(np.clip(P[...,1],1.03,1.915),a,.030+.35*fold);inside=np.hypot(P[...,0],P[...,2]+.02)<np.hypot(b[...,0],b[...,2]+.02);P=np.where((inside&(P[...,1]<1.88))[...,None],np.stack([b[...,0],P[...,1],b[...,2]],-1),P)
  c=BLUE*(.62+.55*noise(P,14)+.30*noise(P*[1,3,1],40))[...,None]*(1+22*fold)[...,None].clip(.45,1.5);c[:1]*=1.35;c[-1:]*=1.35
  return sheet(P,BLUE,None,.007,wrap=True,col=c,inner=BLUE*.35,ang=.3)
 put(wrap(1.985,1.875,.114,.165,.108,.098,.4,.007,1),W,CLO)
 put(wrap(1.945,1.82,.131,.202,.098,.094,2.1,.009,2),W,CLO)
 put(wrap(1.900,1.785,.158,.230,.075,.100,4.,.010,3),W,CLO)
 # hanging point over the breastbone
 def f(uv,d):
  a=uv[:,0]/.20;p=TORSO.at(uv[:,1],a,.044+.010*np.sin(uv[:,0]*70+uv[:,1]*30));return p
 put(cut([(-.130,1.82),(.130,1.82),(.112,1.800),(.082,1.790),(.060,1.765),(.034,1.778),(.006,1.748),(-.026,1.770),(-.066,1.782),(-.100,1.80)],f,BLUE,(),.005,.010,colf=lambda V,uv,d:BLUE*(.55+.7*noise(V,16)+.35*np.sin(uv[:,0]*70+uv[:,1]*30))[:,None].clip(.3,2),inner=BLUE*.3,ang=.3),W,CLO)

# ================================================================ fur
def mantle():
 r=np.random.RandomState(7);W=only('spine_03','clavicle_l','clavicle_r','neck_01')
 P=[];N=[];D=[];Ln=[];Wi=[];Tm=[]
 for layer,(n,ln,wd) in enumerate([(330,.095,.036),(230,.110,.042),(70,.120,.040)]):
  s=r.uniform(-1,1,n);s=np.sign(s)*np.abs(s)**.9;phi=r.uniform(-1.9,1.75,n) if layer<2 else r.uniform(.35,1.3,n)
  a=pi-s*pi*.80                                          # ring angle: pi = nape, small = front ends
  sx=np.sin(a);cz=np.cos(a);end=sm(np.abs(s),.72,1.)
  c=np.stack([.203*sx,1.925-.125*sm(cz,.0,.9)-.02*np.abs(sx),-.055+.150*cz+.045*sm(cz,0,1)],1)
  o=unit(np.stack([sx*1.0,0*sx,cz*.9],1));rad=.080*(1-.42*end)
  nn=unit(np.cos(phi)[:,None]*(o*.9+Y*.45)+np.sin(phi)[:,None]*(Y*.9-o*.45));p=c+nn*rad[:,None]
  up_=sm(np.sin(phi),.35,.85);d=unit(nn*(.18+.35*up_)[:,None]+o*(.35-.1*up_)[:,None]+Y*(-.95+1.65*up_-.45*end*(1-up_))[:,None]+Z*(.10*end)[:,None])
  P.append(p);N.append(nn);D.append(d);L_=ln*r.uniform(.7,1.35,n);Ln.append(L_);Wi.append(wd*r.uniform(.75,1.3,n));Tm.append((np.sin(phi)>.6)*(r.rand(n)<.5)*(cz<.1))
 P,N,D,Ln,Wi,Tm=[np.concatenate(x) for x in (P,N,D,Ln,Wi,Tm)]
 k=~((np.abs(P[:,0]+D[:,0]*Ln*.6)<.118)&(P[:,2]>.0));P,N,D,Ln,Wi,Tm=[x[k] for x in (P,N,D,Ln,Wi,Tm)]          # none under the scarf
 put(fur(P,N,D,Ln,Wi,FURD,FURL,None,None,3,chunk=False),W,FUR)
 a,v=np.meshgrid(pi-np.linspace(-1,1,81)*pi*.80,np.linspace(0,2*pi,17));sx,cz=np.sin(a),np.cos(a);c=np.stack([.203*sx,1.925-.125*sm(cz,.0,.9)-.02*np.abs(sx),-.055+.150*cz+.045*sm(cz,0,1)],-1);o=unit(np.stack([sx,0*sx,cz*.9],-1))
 Pp=c+(np.cos(v)[...,None]*(o*.9+Y*.45)+np.sin(v)[...,None]*(Y*.9-o*.45))*.076*(1-.93*sm(np.abs(pi-a)/(pi*.8),.72,1.))[...,None]
 put(sheet(Pp,FURD,None,.004,col=np.broadcast_to(lerp(FURD,FURL,.45),Pp.shape)),W,FUR)
 # the two long tongues lying on the chest
 for s,n,yb in ((-1,300,1.800),(1,240,1.815)):
  y=r.uniform(yb,1.885,n);q=(1.885-y)/(1.885-yb);x=s*(.182+.004*q+r.uniform(-1,1,n)*.050*(1-.55*q));a=np.arctan2(x,.17);p=TORSO.at(y,a,.040+.028*(1-q)*r.rand(n));nn=unit(np.stack([np.sin(a),.2+0*a,np.cos(a)],1))
  d=unit(-Y*1.0+nn*.22+X*(x-s*.18)[:,None]*5)
  L_=r.uniform(.07,.125,n);W_=r.uniform(.012,.018,n);k=(np.abs(x)>.160)|(y<1.835);p,nn,d,L_,W_=[v[k] for v in (p,nn,d,L_,W_)]   # keep the scarf clear
  put(fur(p,nn,d,L_,W_,FURD,FURL,seed=11+s),W,FUR)
def furring(P,N,D,ln,wd,joint,seed,tip=None,left=True,right=True):
 r=np.random.RandomState(seed);n=len(P);p=fur(P,N,D,ln*r.uniform(.65,1.35,n),wd*r.uniform(.75,1.3,n),FURD,FURL,tip,(r.rand(n)<.3) if tip is not None else None,seed)
 if left:put(p,joint+'_l' if joint else None,FUR)
 if right:put(flip(p),joint+'_r' if joint else None,FUR)
def furs():
 r=np.random.RandomState(4)
 # waist
 for k,(n,y,ln,dy) in enumerate([(330,1.435,.070,-.8),(330,1.447,.085,.0),(260,1.457,.078,.7)]):
  a=r.uniform(-pi,pi,n);p=TORSO.at(y+r.normal(0,.008,n),a,.030);nn=unit(np.stack([np.sin(a),0*a,np.cos(a)],1));put(fur(p,nn,unit(nn*.75+Y*dy+np.stack([np.cos(a),0*a,-np.sin(a)],1)*r.normal(0,.35,n)[:,None]),ln*r.uniform(.65,1.3,n),.015*r.uniform(.8,1.4,n),FURD,FURL,seed=20+k),only('spine_01','spine_02'),FUR)
 # elbows
 for k,(n,s,dx) in enumerate([(230,.545,-1.),(230,.560,-.3),(170,.572,.5)]):
  a=r.uniform(-pi,pi,n);p=ARM.at(s+r.normal(0,.006,n),a,.024);nn=unit(np.stack([0*a,np.sin(a),np.cos(a)],1));furring(p,nn,unit(nn*.85+X*dx),.092,.0145,'lowerarm',30+k)
 # under the knees, open at the front
 for k,(n,y,dy) in enumerate([(210,.565,-.2),(210,.545,-.75),(170,.53,-1.3)]):
  a=r.uniform(.55,2*pi-.55,n);p=LEG.at(y+r.normal(0,.008,n),a,.030);nn=unit(np.stack([np.sin(a),0*a,np.cos(a)],1));furring(p,nn,unit(nn*.8+Y*dy),.100,.016,'calf',40+k)
 # his left ankle
 for k,(n,y,dy) in enumerate([(190,.265,.3),(190,.245,-.5),(140,.23,-1.)]):
  a=r.uniform(-pi,pi,n);p=LEG.at(y+r.normal(0,.008,n),a,.050);nn=unit(np.stack([np.sin(a),0*a,np.cos(a)],1));furring(p,nn,unit(nn*.85+Y*dy),.085,.0155,'calf',50+k,right=False)

# ================================================================ shoulders (drawn with the arm hanging, then turned into the T-pose)
DROP=70
def hang(p,s=1):
 """shoulder space with the arm hanging (x out, y up, z front) -> bind space of his left arm"""
 return move((p[0]*1.10+arr([.030,.004,.010]),)+p[1:],rot(Z,DROP),JT[ix('upperarm_l')])
def dome(a0,a1,e0,e1,rx,ry,rz,off,hf=None,base=STEEL,lip=LIP,nu=60,nv=50,edge=None,th=.008,wear=.7,cf=None):
 A,E=np.meshgrid(np.linspace(radians(a0),radians(a1),nu),np.linspace(radians(e1),radians(e0),nv))
 if edge is not None:E=radians(e1)+(E-radians(e1))*edge(A)
 d=np.stack([np.cos(E)*np.sin(A),np.sin(E),np.cos(E)*np.cos(A)],-1);h=0 if hf is None else hf(A,E);P=d*(arr([rx,ry,rz])+0)+unit(d/arr([rx,ry,rz]))*np.asarray(h)[...,None] if hf is not None else d*arr([rx,ry,rz])
 c=paint(P,base,wear)
 if hf is not None:c=c*np.clip(1+16*(h-gaussian_filter(h,4))+7*(h-.004),.10,1.9)[...,None]
 if cf is not None:c=cf(P,A,E,c)
 l=arr(lip)*(.55+.8*noise(P,38))[...,None];c[:1]=l[:1];c[-2:]=l[-2:];c[:,:2]=l[:,:2];c[:,-2:]=l[:,-2:]
 return sheet(P+arr(off),base,None,th,col=c,out=arr(off)-arr([0,.05,0]),ang=.72)
def lame(y0,y1,r0,r1,a0,a1,off=(.010,0,0),base=STEEL,point=0.,jag=0.,n=41,flare=0.,sq=1.):
 a,v=np.meshgrid(np.linspace(radians(a0),radians(a1),n),ticks(9));m=radians((a0+a1)/2)
 y=y0+(y1-y0)*v-point*np.exp(-((a-m)/.32)**2)*v-jag*np.abs(((a*3.2/pi*2)%2)-1)*v
 r=r0+(r1-r0)*v+flare*v**3+.006*np.sin(pi*v);r=r*(1+.07*np.exp(-((a-m)/.18)**2))
 return sheet(np.stack([r*np.sin(a),y,r*np.cos(a)*sq],-1)+arr(off),base,LIP,.007,wear=.6,out=off+arr([0,(y0+y1)/2,0]))
def pauldrons():
 # ---- his right: the beast skull (drawn on the left, mirrored)
 c0=radians(27)
 def sk(A,E):
  u=(A-c0)*.17;v=E*.17-.012;au=np.abs(u);h=.0
  h=h+.020*np.exp(-(u/.052)**2-((v+.035)/.075)**2)                       # muzzle
  h=h+.022*np.exp(-((au-.050)/.030)**2-((v-.046-.25*au)/.014)**2)          # brow ridges
  h=h-.055*np.exp(-(((au-.050)/.030)**2+((v-.010-.34*(au-.05))/.026)**2)**1.5)     # sockets
  h=h-.030*np.exp(-((au-.009)/.0065)**2-((v+.036+1.2*au)/.020)**2)           # nose
  h=h+.022*np.exp(-((au-.078)/.020)**2-((v+.026)/.016)**2)                 # cheekbones
  h=h-.020*np.exp(-((au-.080)/.020)**2-((v+.066)/.018)**2)                 # hollow under them
  te=np.exp(-((v+.088)/.016)**2)*(au<.066);h=h+te*(.010*np.abs(np.sin(u*105))-.006)   # teeth
  h=h-.007*np.exp(-(u/.004)**2)*(v>.035)                                  # seam of the brow
  h=h+.006*(noise(np.stack([u,v,0*u],-1),40)-.5)
  cr=np.abs(noise(np.stack([u,v,0*u+3],-1),24)-.5);return h-.005*(1-sm(cr,.0,.07))*sm(v,.03,.06)
 S=[]
 S.append(dome(-52,176,-42,80,.178,.176,.176,(.004,-.006,-.004),sk,STEEL*1.02,LIP,150,96,edge=lambda A:1+.10*np.cos((A-c0)*7)*np.exp(-((A-c0)/.7)**2)-.10*np.abs(np.sin(A*5))))
 for s in (-1,1):                                                        # fangs
  a=c0+s*.27;d=arr([sin(a),0,cos(a)]);S.append(horn(d*.176+arr([0,-.088,0]),d*.196+arr([0,-.158,0]),.013,LIP*.75,d*.008,tip=LIP*1.3))
 S.append(horn([.150,.040,-.040],[.300,.120,-.060],.040,DSTEEL*1.3,(0,0,0),tip=LIP*.8))
 for a in (100,128,156):                                       # torn iron ruff between plate and fur
  q=radians(a);d=arr([sin(q),0,cos(q)]);S.append(horn(d*.100+arr([0,.115,0]),d*.140+arr([0,.205+.02*sin(a),0]),.028,DSTEEL,tip=LIP*.7,n=6,k=5))
 S.append(lame(-.105,-.180,.128,.146,-68,196,(-.004,0,0),STEEL,.018))
 S.append(lame(-.160,-.232,.118,.136,-68,196,(-.006,0,0),STEEL*.9,.022))
 for p in S:put(flip(hang(p)),'upperarm_r',STL)
 # ---- his left: three stacked lames and long spikes
 S=[dome(-55,178,-14,82,.170,.172,.170,(.002,-.004,-.004),lambda A,E:.014*bump(A,radians(70),.10)+.007*(E>radians(38))+.007*(E>radians(60))-.006*bump(E,radians(37),.03)-.006*bump(E,radians(59),.03)+.004*(noise(np.stack([A,E,0*A],-1),6)-.5),STEEL,LIP,70,40),
  lame(-.020,-.105,.168,.182,-58,180,(0,0,0),STEEL*.95,.026,.010),lame(-.085,-.168,.150,.166,-62,186,(-.002,0,0),STEEL*.88,.030,.014),lame(-.148,-.238,.130,.146,-66,192,(-.004,0,0),STEEL*.8,.040,.020)]
 S+=[horn([.115,.090,.055],[.295,.205,.085],.044,DSTEEL*1.3,(0,0,0),tip=LIP*.7,tipw=.30),horn([.150,.010,.045],[.318,.062,.070],.036,DSTEEL*1.3,(0,0,0),tip=LIP*.7,tipw=.35),
  horn([.125,.070,-.075],[.245,.165,-.120],.034,DSTEEL*1.3,(0,0,0),tip=LIP*.7,tipw=.4),horn([.045,.150,.03],[.080,.245,.045],.022,DSTEEL*1.2,tip=LIP*.7)]
 for a in (105,140):
  q=radians(a);d=arr([sin(q),0,cos(q)]);S.append(horn(d*.085+arr([0,.125,0]),d*.125+arr([0,.190,0]),.026,DSTEEL,tip=LIP*.7,n=6,k=5))
 S+=studs([[.182*sin(radians(a)),-.034,.182*cos(radians(a))] for a in (-20,20,60,100,140)],.0085,LIP)
 for p in S:put(hang(p),'upperarm_l',STL)
 # round upper-arm plates under the lames
 for s0,s1,o in ((.405,.475,.020),(.455,.530,.024)):
  a,v=np.meshgrid(np.linspace(radians(-60),radians(240),45),ticks(8));P=ARM.at(s0+(s1-s0)*v,a,o+.010*np.sin(pi*v));both(sheet(P,STEEL*.85,DLIP,.006,out=(.47,1.785,-.09)),'upperarm')

# ================================================================ forearms and hands
def bracers():
 def band(s0,s1,o0,o1,base,pt=0.,top=0.,flare=0.,a0=-85,a1=265,key=90):
  a,v=np.meshgrid(np.linspace(radians(a0),radians(a1),61),ticks(12));m=np.exp(-((a-radians(key))/.42)**2)
  s=s0+(s1-s0)*v+pt*m*v-top*m*(1-v);r=ARM.r(np.clip((s0+s1)/2+0*a,.3,.9),a)*.35+(.084-.016*sm(s,.62,.84))*.65-.012*sm(s,.66,.84)
  r=r+o0+(o1-o0)*v+flare*v**3+.006*np.sin(pi*v)+.014*np.exp(-((a-radians(key))/.13)**2)
  P=ARM.at(s,a,r=r);return sheet(P,base,LIP,.007,wear=.65,out=((s0+s1)/2,1.785,-.085))
 def bandr(p):both(p,'lowerarm')
 bandr(band(.585,.690,.046,.040,STEEL,.012,.034,.004));bandr(band(.660,.760,.028,.028,STEEL*.92,.022,0,.008));bandr(band(.735,.850,.022,.030,STEEL*.95,.030,0,.010))
 a=np.linspace(-pi,pi,60)[:-1]
 for s,o in ((.697,.038),(.765,.024)):                                    # rolled ridges
  bandr(tube(np.concatenate([ARM.at(s,a,r=.082+o-.004+.014*np.exp(-((((a-pi/2+pi)%(2*pi))-pi)/.13)**2))]*1),.0055,LIP*.6,6))
 for ang in (70,110):bandr(merge(studs([ARM.at(arr(.62),arr(radians(ang)),r=.137)],.0075,LIP)))
 # corner points standing off the outside, as in the drawing
 bandr(horn(ARM.at(arr(.600),arr(radians(92)),r=.118),ARM.at(arr(.555),arr(radians(92)),r=.185),.026,STEEL,(.0,.006,0),tip=LIP));bandr(horn(ARM.at(arr(.835),arr(radians(92)),r=.090),ARM.at(arr(.880),arr(radians(92)),r=.122),.022,STEEL,tip=LIP))
 # gauntlet: hand plate, knuckles, finger lames following each bone
 hj=JT[ix('hand_l')]
 def hp(uv,d):
  x=hj[0]+uv[:,0];z=-.055+uv[:,1];m=sm(d,0,.02);return np.stack([x,1.836+.016*m+.010*np.exp(-(uv[:,1]/.018)**2)-1.3*uv[:,1]**2*4,z],1)
 both(cut([(-.035,-.045),(.02,-.058),(.085,-.060),(.135,-.052),(.148,-.02),(.150,.012),(.135,.045),(.08,.055),(.02,.046),(-.035,.035)],hp,STEEL*.9,(),.006,.010,LIP,.006,.003,out=(hj[0]+.05,1.75,-.05)),'hand')
 both(cut([(-.055,-.055),(.045,-.062),(.060,0),(.045,.055),(-.055,.045)],lambda u,d:hp(u,d)+arr([0,.010,0]),STEEL,(),.006,.010,LIP,.006,.003,out=(hj[0]+.05,1.75,-.05)),'hand')
 for fg in ('index','middle','ring','pinky','thumb'):
  ch=[f'{fg}_0{k}_l' for k in (1,2,3)];pts=[JT[ix(c)] for c in ch];lf=[n for n in BODY.names if n.startswith(fg) and 'leaf' in n and n.endswith('_l')];pts.append(JT[ix(lf[0])] if lf else pts[2]+(pts[2]-pts[1])*.8)
  for k in range(3):
   if fg=='thumb' and k==0:continue
   A,B=pts[k],pts[k+1];d=unit(B-A);up=unit((Y if fg!='thumb' else unit(Y*.5+Z*.85))-d*((Y if fg!='thumb' else unit(Y*.5+Z*.85))@d));sd=np.cross(d,up);ln=np.linalg.norm(B-A);r0=(.0235 if fg!='pinky' else .0205)*(1-.07*k)+(.003 if fg=='thumb' else 0)
   a,v=np.meshgrid(np.linspace(-1.75,1.75,13),ticks(6,.08));r=r0*(1.02+.16*np.exp(-(v/.22)**2)+.10*np.exp(-(a/.3)**2));P=A+d*((-.10+1.14*v)*ln)[...,None]+up*(r*np.cos(a))[...,None]+sd*(r*np.sin(a))[...,None]
   both(sheet(P,STEEL*.95,LIP*.9,.003,out=(A+B)/2),ch[k][:-2])
  if fg!='thumb':both(move(ball(.021,STEEL*1.5,(1.1,.8,1.)),o=pts[0]+Y*.020),'hand')

# ================================================================ straps, belts, buckles, pouch
def buckle(o,nrm,up,w,h,t=.011,style=0):
 nrm=unit(nrm);up=unit(arr(up)-nrm*(arr(up)@nrm));rt=np.cross(up,nrm);B=np.stack([rt,up,nrm],1);b=t*1.05
 if style:q=[(-w,-h*.86),(-w*.86,-h),(w*.52,-h),(w*.62,-h*.72),(w*.98,-h*.52),(w*.80,-h*.20),(w*1.02,0),(w*.80,h*.20),(w*.98,h*.52),(w*.62,h*.72),(w*.52,h),(-w*.86,h),(-w,h*.86)]
 else:q=[(-w,-h*.8),(-w*.8,-h),(w*.8,-h),(w,-h*.8),(w,h*.8),(w*.8,h),(-w*.8,h),(-w,h*.8)]
 hole=list(G.Polygon(q).buffer(-t*1.75,join_style=2).exterior.coords)[:-1]
 L=[cut(q,lambda u,d:np.stack([u[:,0],u[:,1],.004+.009*np.sqrt(np.clip(1-((np.minimum(d,t*1.75)-t*.87)/(t*.87))**2,0,1))-.25*u[:,0]**2/w],1),GOLD,[hole],.009,.005,wear=.8,out=(0,0,-.1),ang=.4)]
 L.append(tube([[-w*.92,0,.014],[-w*.3,0,.020],[w*.70,0,.013]],[.0065,.006,.004],GOLD*1.05,8))
 L.append(tube([[-w*.86,-h*.86,.004],[-w*.86,h*.86,.004]],.0065,GOLD*.8,8))
 return [move(p,B,o) for p in L]
def keeper(path,outd,n,i,w,base,lip):
 """small loop holding the strap end"""
 k=len(path);t=unit(path[(i+1)%k]-path[i-1]);B=np.stack([t,unit(n),outd[i]],1);return move(block(.013,w*.56,.008,base,.3),B,path[i]+outd[i]*.013)
def belts():
 tp=SP[(WARM[SV]<.35)&(SP[:,1]>1.0)&(SP[:,1]<1.93)];PEL=only('pelvis','spine_01')
 near=lambda p,q:int(np.argmin(np.linalg.norm(p-arr(q),axis=1)))
 def belt(C,n,w,off,base,W,**k):
  n=unit(n);p,o=loop(tp,C,n,off=off);put(strap(p,o,n,w,base,LLIP,**k),W,LEA);return p,o,n
 # wide belt with the big buckle
 p,o,n=belt([0,1.372,-.02],[.03,1,.02],.100,.030,LEATH*1.15,PEL);i=near(p,[-.020,1.372,.2])
 for q in buckle(p[i]+o[i]*.012,o[i],n,.066,.068,.0125,1):put(q,PEL,GLD)
 for x in (-.105,.10,.165):put(keeper(p,o,n,near(p,[x,1.372,.15]),.105,LEATH*1.5,LLIP),PEL,LEA)
 for x in (.050,.072,.094):put(merge(studs([p[near(p,[x,1.372,.15])]+o[near(p,[x,1.372,.15])]*.010],.0045,arr([.01,.01,.01]))),PEL,LEA)
 # second belt, slung to his left, small buckle
 p,o,n=belt([0,1.245,-.02],[.13,1,.05],.072,.044,LEATH*1.3,PEL);i=near(p,[.105,1.255,.2])
 for q in buckle(p[i]+o[i]*.012,o[i],n,.030,.047,.009):put(q,PEL,GLD)
 for x in (.045,.150):put(keeper(p,o,n,near(p,[x,1.255,.15]),.078,LEATH*1.6,LLIP),PEL,LEA)
 # third, slung to his right, carries the pouch
 p,o,n=belt([0,1.182,-.02],[-.24,1,.08],.054,.054,LEATH*1.0,PEL)
 # pouch on the right hip
 i=near(p,[-.20,1.15,.07]);z=o[i];rt=unit(np.cross(Y,z));B=np.stack([rt,Y,z],1);c=p[i]+z*.058-Y*.050
 a,v=np.meshgrid(np.linspace(0,2*pi,41)[:-1],np.linspace(0,1,14));se=lambda t,e:np.sign(t)*np.abs(t)**e;pr=np.interp(v,[0,.06,.2,.6,.93,1],[.55,.88,1,1.03,.92,.72])
 P=np.stack([.062*pr*se(np.cos(a),.55),-.095+.170*v,.040*pr*se(np.sin(a),.6)*(1.15-.25*v)],-1);P=P+unit(P)*(.006*(noise(P,24)-.5))[...,None];put(move(sheet(P,LEATH*1.25,LLIP,.005,wrap=True),B,c),PEL,LEA)
 f=lambda u,d:np.stack([u[:,0]*(1+.10*(u[:,1]<.02)),np.where(u[:,1]>.062,.084-.0*u[:,1],u[:,1]+.022),np.where(u[:,1]>.062,.050-(u[:,1]-.062),.050+.006*np.sin(np.clip(u[:,1]/.062,0,1)*pi))],1)
 put(move(cut([(-.066,.140),(.066,.140),(.069,.0),(.050,-.028),(0,-.040),(-.050,-.028),(-.069,0)],f,LEATH*1.5,(),.006,.009,LLIP,.005,.002,out=(0,0,-.05)),B,c),PEL,LEA)
 put(move(block(.013,.055,.005,LEATH*1.9,.3),B,c+B@arr([0,.010,.062])),PEL,LEA)
 for q in buckle(c+B@arr([0,-.008,.064]),z,Y,.019,.019,.005):put(q,PEL,GLD)
 # baldric: right shoulder to left hip
 W=only('spine_01','spine_02','spine_03','clavicle_r');n=unit([.66,.74,.06]);p,o=loop(tp,[0.0,1.612,-.02],n,off=.052,tol=.014)
 put(strap(p,o,n,.104,LEATH*1.45,LLIP),W,LEA);i=near(p,[-.070,1.680,.2])
 for q in buckle(p[i]+o[i]*.012,o[i],n,.046,.064,.012):put(q,W,GLD)
 for d in (.055,.13):
  j=near(p,p[i]+unit(np.cross(n,o[i]))*(-d if (np.cross(n,o[i])@arr([1,-1,0]))<0 else d));put(keeper(p,o,n,j,.088,LEATH*1.9,LLIP),W,LEA)
 # tail of the strap past the buckle
 put(merge(studs([p[(near(p,[x,1.612-.89*x,.18]))]+o[near(p,[x,1.612-.89*x,.18])]*.010 for x in (.045,.07,.095)],.0045,arr([.008,.008,.008]))),W,LEA)

# ================================================================ torn skirt
def skirt():
 r=np.random.RandomState(12)
 def rag(x0,x1,y0,y1,teeth,seed,taper=.0,tipx=None):
  """panel in (arc, drop): torn, notched bottom made of pointed strips"""
  q=np.random.RandomState(seed);xs=np.linspace(x0,x1,2*teeth+1);xs[1:-1]+=q.uniform(-.2,.2,2*teeth-1)*(x1-x0)/(2*teeth);b=[]
  for i,x in enumerate(xs):
   m=1-taper*abs((x-(tipx if tipx is not None else (x0+x1)/2))/(x1-x0))*1.6;b.append((x,y0+(y1-y0)*m*(q.uniform(.88,1.04) if i%2 else q.uniform(.62,.82))))
  side=lambda x,ye,s:[(x+s*q.uniform(-.012,.010),y0+(ye-y0)*t) for t in np.linspace(0,1,9)[1:-1]]
  pts=[(x0,y0)]+side(x0,b[0][1],1)+b+side(x1,b[-1][1],1)[::-1]+[(x1,y0)];o=[]
  for a,c in zip(pts[:-1],pts[1:]):
   a,c=arr(a),arr(c);o.append(tuple(a));l=np.linalg.norm(c-a)
   if l>.06:o+= [tuple(a+(c-a)*t+q.normal(0,.007,2)) for t in np.linspace(0,1,int(l/.035)+1)[1:-1]]
  return o+[pts[-1]]
 def hole(x,y,w,h,s):
  q=np.random.RandomState(s);a=np.linspace(0,2*pi,10)[:-1];k=q.uniform(.6,1.25,9);return [(x+w*np.cos(t)*j,y+h*np.sin(t)*j) for t,j in zip(a,k)]
 tp=SP[(SP[:,1]>1.1)&(SP[:,1]<1.4)&(WARM[SV]<.3)]
 HY=1.27
 def surf(flare,fold,ph,off,front=False):
  def f(uv,d):
   th=uv[:,0]/.225;y=HY-uv[:,1];dn=uv[:,1];hy=np.clip(y,1.12,1.34);R=TORSO.r(hy,th);R=np.maximum(R,TORSO.r(1.18+0*hy,th)*sm(dn,.02,.16))+.012+(off-.012)*sm(dn,.05,.2)
   # clear of the thighs: hang from the widest point and swing out
   R=R+flare*dn+fold*sm(dn,.02,.35)*np.sin(uv[:,0]*46+ph+3*dn)*(.5+dn)+.006*np.sin(uv[:,0]*90+ph)
   P=np.stack([R*np.sin(th),y-.10*flare*dn,-.02+R*np.cos(th)],1);return P
  return f
 def W(V):
  M=np.zeros((len(V),65));dn=sm(HY-V[:,1],.10,.75);s=sm(V[:,0],-.13,.13);t=.78*dn;M[:,ix('pelvis')]=1-t;M[:,ix('thigh_l')]=t*s;M[:,ix('thigh_r')]=t*(1-s);return M
 def cf(ph):
  def f(V,uv,d):
   c=BLUE*(.50+.55*noise(V,9)+.35*noise(V*[4,.6,4],14))[:,None];fo=np.sin(uv[:,0]*46+ph+3*uv[:,1]);c=c*(1+.28*fo*sm(uv[:,1],.03,.3))[:,None]
   c=lerp(c,BLUE*.42,sm(uv[:,1],.35,.95)*.55*sm(noise(V,11),.3,.7));return lerp(c,BLUE*2.0+.02,.55*(1-sm(d,.002,.010)))
  return f
 def panel(o,holes,flare,fold,ph,off):put(cut(o,surf(flare,fold,ph,off),BLUE,holes,.005,.013,colf=cf(ph),inner=BLUE*.34,ang=.25,out=(0,1.0,-.02)),W,CLO)
 # long strip down the front, right of centre, cut to a point
 panel(rag(-.075,.120,0,1.02,4,3,.55,-.05),[hole(.080,.30,.011,.030,1),hole(.090,.385,.010,.022,2),hole(.070,.46,.013,.018,3),hole(-.02,.66,.010,.02,4)],.13,.018,.6,.052)
 # side and back panels, both sides
 panel(rag(-.42,-.150,0,.68,5,5,.35,-.40),[hole(-.31,.46,.026,.030,6)],.30,.026,1.9,.040)
 panel(rag(.165,.42,0,.86,5,8,.45,.40),[hole(.28,.40,.013,.022,7),hole(.33,.50,.018,.034,8),hole(.25,.56,.020,.028,9)],.30,.026,3.1,.040)
 panel(rag(.38,.735,0,.78,5,9,.2),[hole(.55,.55,.02,.04,10)],.20,.024,.2,.036)
 panel(rag(-.735,-.38,0,.72,5,11,.2),[hole(-.52,.48,.016,.03,12)],.20,.024,4.2,.044)

# ================================================================ legs
def legs():
 KN=JT[ix('calf_l')]
 # iron strips strapped to the outside of the thigh
 for k,(y0,y1) in enumerate([(.985,.905),(.920,.840),(.855,.775)]):
  a,v=np.meshgrid(np.linspace(radians(-38),radians(150),41),ticks(8));P=LEG.at(y0+(y1-y0)*v-.020*np.sin(a)-.018*np.exp(-((a-.5)/.3)**2)*v,a,.024+.006*np.sin(pi*v)+.006*v);both(sheet(P,DSTEEL*1.05,DLIP,.006,wear=.5,out=(.14,y0,-.05)),'thigh')
 half=lambda s:{'thigh'+s:.5,'calf'+s:.5}
 def knee(p):put(p,half('_l'),STL);put(flip(p),half('_r'),STL)
 c=arr([.150,.690,-.050])
 # big round cop
 A,E=np.meshgrid(np.linspace(-1.60,1.60,49),np.linspace(1.15,-1.15,37));d=np.stack([np.cos(E)*np.sin(A),np.sin(E),np.cos(E)*np.cos(A)],-1);P=d*arr([.112,.122,.128])+Z*.018*np.exp(-(A/.13)**2)[...,None]*np.cos(E)[...,None]*0+arr([0,0,.0])
 g=np.hypot(A,E*1.0);P=P+d*(.006*bump(g,1.0,.07)-.004*bump(g,.88,.05))[...,None];col=paint(P,STEEL*1.08,.85)*(1-.5*bump(g,.88,.05))[...,None]
 knee(move(sheet(P,STEEL,LIP,.008,col=col,out=(0,0,0)),None,c))
 for y0,y1,r0,r1,pt in ((.150,.078,.112,.124,-.018),(-.070,-.150,.122,.108,.050)):                            # lames above and below
  a,v=np.meshgrid(np.linspace(-1.75,1.75,41),ticks(8));y=y0+(y1-y0)*v-pt*np.exp(-(a/.36)**2)*(v if pt>0 else (v-1)*-1)
  r=r0+(r1-r0)*v+.005*np.sin(pi*v);knee(move(sheet(np.stack([r*np.sin(a),y,r*1.10*np.cos(a)],-1),STEEL*.9,LIP,.007,out=(0,y0,0)),None,c))
 for s in (-1,1):                                                                                      # side wings
  knee(move(cut([(-.050,-.045),(-.010,-.062),(.050,-.050),(.034,-.008),(.055,.044),(-.005,.055),(-.050,.040)],lambda u,d:np.stack([s*(.116+.016*sm(d,0,.03)),u[:,1],-.022-u[:,0]],1) if 0 else np.stack([s*(.114+.016*sm(d,0,.03)),u[:,1],-.022-u[:,0]],1),STEEL*.95,(),.006,.009,LIP,.006,.003,out=(0,0,0)),None,c))
 # greave: ridge, V-shaped spiked top, flared points
 def g_(y0,y1,o0,o1,base,vt,vb,a0=-172,a1=172,n=73,w=.42,ridge=.020,flare=0.):
  a,v=np.meshgrid(np.linspace(radians(a0),radians(a1),n),ticks(16));m=np.exp(-(np.abs(a)/w));side=bump(np.abs(a),1.25,.3)
  y=y0+(y1-y0)*v+vt*m*(1-v)+.030*side*(1-v)*(vt>0)-vb*m*v;yc=np.clip(y,.15,.60);R=LEG.r(yc,a)*.6+.068*.4
  R=R+o0+(o1-o0)*v+ridge*np.exp(-(np.abs(a)/.15))+flare*v**3+.010*side*(1-v)**2;P=LEG.at(y,a,r=R);return sheet(P,base,LIP,.007,wear=.7,out=(.155,(y0+y1)/2,-.09))
 both(g_(.500,.235,.036,.026,STEEL,.055,.0,flare=.010),'calf')
 both(g_(.535,.455,.052,.050,STEEL*.9,.060,.055,-120,120,49,.55,.016),'calf')                          # V collar
 both(g_(.275,.150,.024,.034,STEEL*.92,.040,.0,flare=.020),'calf')
 f=lambda y,o:LEG.at(arr(y),arr(0.),o)
 both(horn(f(.535,.060),f(.690,.170),.024,DSTEEL*1.2,(0,-.003,.006),tip=LIP*.8),'calf')                    # shin spikes
 both(horn(f(.330,.050),f(.440,.108),.016,DSTEEL*1.2,(0,-.003,.004),tip=LIP*.8),'calf')
 both(horn(LEG.at(arr(.262),arr(1.5),.045),LEG.at(arr(.300),arr(1.5),.100),.018,STEEL,tip=LIP),'calf')
 feet()
def feet():
 FX=.158
 # sabaton: arched lames from the instep to a pointed toe
 zs=[(-.205,-.060,.118,.142,.076,.078),(-.085,.020,.150,.128,.080,.088),(-.005,.075,.126,.106,.088,.096),(.055,.130,.104,.088,.095,.096),(.110,.180,.088,.072,.095,.086)]
 def arch(z0,z1,h0,h1,w0,w1,base,close=False,n=33):
  a,v=np.meshgrid(np.linspace(-pi/2*1.02,pi/2*1.02,n),ticks(8));w=w0+(w1-w0)*v+.004*np.sin(pi*v);h=h0+(h1-h0)*v+.005*np.sin(pi*v);x=np.sign(np.sin(a))*np.abs(np.sin(a))**.75*w;y=.012+np.abs(np.cos(a))**.62*h+.016*np.exp(-np.abs(a)/.16)
  return np.stack([FX+x,y,z0+(z1-z0)*v+.022*np.exp(-np.abs(a)/.5)*v],-1)
 for k,(z0,z1,h0,h1,w0,w1) in enumerate(zs):
  both(sheet(arch(z0,z1,h0,h1,w0,w1,STEEL),STEEL*(1.-.05*(k%2)),LIP,.006,wear=.7,out=(FX,0,(z0+z1)/2)),'foot' if k<3 else 'ball')
 a,v=np.meshgrid(np.linspace(-pi/2*1.02,pi/2*1.02,33),np.linspace(0,1,14));q=np.sqrt(np.clip(1-v**1.7,0,1));P=np.stack([FX+np.sin(a)*.086*q*(1-.10*v),.012+np.abs(np.cos(a))**.7*(.072*q**.8+.0)+.013*np.exp(-np.abs(a)/.16)*q,.165+.135*v],-1)
 both(sheet(P,STEEL*1.05,LIP,.006,wear=.8,out=(FX,0,.18)),'ball')
 # heel cup and sole
 a,v=np.meshgrid(np.linspace(radians(80),radians(280),31),ticks(7));both(sheet(np.stack([FX+.082*np.sin(a),.012+.135*(1-v),-.120+.098*np.cos(a)],-1),STEEL*.85,LIP,.006,out=(FX,.07,-.12)),'foot')
 so=[(.0,.298),(.045,.262),(.082,.19),(.094,.10),(.078,-.02),(.076,-.14),(.045,-.215),(-.045,-.215),(-.076,-.14),(-.078,-.02),(-.094,.10),(-.082,.19),(-.045,.262)]
 WF=lambda s:lambda V:_foot(V,s)
 def _foot(V,s):
  M=np.zeros((len(V),65));b=sm(V[:,2],.03,.09);M[:,ix('ball'+s)]=b;M[:,ix('foot'+s)]=1-b;return M
 p=cut(so,lambda u,d:np.stack([FX+u[:,0],.020+0*d,u[:,1]],1),LEATH*.7,(),.020,.014,out=(FX,-.2,0));put(p,WF('_l'),LEA);put(flip(p),WF('_r'),LEA)
 # his right: one iron tongue over the instep with a point; his left: long curved spikes
 for sd in '_l','_r':
  t=cut([(0,.150),(.030,.075),(.062,.055),(.050,-.03),(.030,-.055),(-.030,-.055),(-.050,-.03),(-.062,.055),(-.030,.075)],lambda u,d:np.stack([FX+u[:,0],.195-.62*(u[:,1]+.055)-6.5*u[:,0]**2+.014*np.exp(-np.abs(u[:,0])/.010),-.045+u[:,1]],1),STEEL*1.05,(),.007,.009,LIP,.006,.003,out=(FX,0,-.05));put(t if sd=='_l' else flip(t),'foot'+sd,STL)
 put(horn([FX+.015,.150,-.030],[FX+.050,.390,.115],.036,DSTEEL*1.25,(0,-.008,.008),n=12,tip=LIP*.8),'foot_l',STL)
 put(horn([FX-.030,.140,.015],[FX-.055,.250,.095],.022,DSTEEL*1.25,(0,-.007,.008),tip=LIP*.8),'foot_l',STL)
 put(horn([FX+.030,.078,.175],[FX+.050,.215,.255],.024,DSTEEL*1.25,(0,-.005,.005),tip=LIP*.8),'ball_l',STL)
 put(horn([FX-.012,.066,.235],[FX-.015,.215,.345],.026,DSTEEL*1.25,(0,-.007,.006),n=12,tip=LIP*.8),'ball_l',STL)
 put(horn([-FX,.075,.215],[-FX,.120,.330],.022,DSTEEL*1.25,(0,-.007,.004),tip=LIP*.8),'ball_r',STL)

def build(cache=True):
 import hashlib
 key=hashlib.md5(b''.join(open(os.path.join(HERE,f),'rb').read() for f in ('armor.py','forge.py'))).hexdigest()[:12];fn=os.path.join(HERE,'armor-cache.npz')
 if cache and os.path.exists(fn):
  z=np.load(fn)
  if str(z['key'])==key:return [z[k] for k in 'VNCJWK']
 OUT.clear()
 for f in (body,helm,scarf,mantle,furs,pauldrons,bracers,belts,skirt,legs):
  k=len(OUT);f();print(f.__name__,sum(len(o[0]) for o in OUT[k:])//3)
 r=[np.concatenate([o[i] for o in OUT]) for i in range(6)];r=[x.astype('f4') if i!=3 else x.astype('u1') for i,x in enumerate(r)];r[2]=np.clip(r[2],0,1)
 np.savez(fn,key=key,**dict(zip('VNCJWK',r)));return r
