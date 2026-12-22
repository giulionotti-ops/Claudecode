"""Clip 1 knight, new armour after the user's reference picture (no crosses, no red).
Every plate is a shaped sheet: outline, bevelled lip, thickness, painted wear. Rigid parts are
authored once in joint space (x = his left, y up, z front); mantle, tabard and cape are cloth
sheets rebuilt each frame and pushed clear of the arms, legs and scabbard.
knight.py stays as the previous armour."""
import os
import base as old
from base import *
BAREBODY=bool(os.getenv('BAREBODY'))        # turntable check: the man without armour
from scipy.ndimage import gaussian_filter

STEEL=arr([.200,.204,.214]);DARK=arr([.062,.062,.068]);LIP=arr([.42,.415,.40]);DLIP=arr([.25,.245,.24])
BLACK=arr([.022,.021,.022]);LEATH=arr([.047,.041,.037]);STRAP=arr([.075,.064,.055])
CLOTH=arr([.43,.42,.385]);CLOTHD=arr([.105,.097,.085]);LINING=arr([.075,.073,.075])

# ------------------------------------------------------------ paint
_rs=np.random.RandomState(5);_LAT=_rs.rand(32,32,32)
def noise(p,s):
 """smooth value noise 0..1; p (...,3), s = cells per metre"""
 q=np.asarray(p)*s+100.;i=np.floor(q).astype(int);f=q-i;f=f*f*(3-2*f);r=0
 for a in (0,1):
  for b in (0,1):
   for c in (0,1):
    w=(f[...,0] if a else 1-f[...,0])*(f[...,1] if b else 1-f[...,1])*(f[...,2] if c else 1-f[...,2])
    r=r+w*_LAT[(i[...,0]+a)%32,(i[...,1]+b)%32,(i[...,2]+c)%32]
 return r
def sm(x,a,b):
 u=np.clip((x-a)/(b-a),0,1);return u*u*(3-2*u)
def lerp(a,b,w):return a+(b-a)*np.asarray(w)[...,None]
def paint(P,base,wear=.5):
 """brushy metal: broad value patches, bright scuffs, dark pits"""
 n=noise(P,14);m=noise(P*[1,.45,1],55);k=noise(P,130)
 c=base*(.62+.62*n+.22*m)[...,None]
 c=lerp(c,np.minimum(base*2.3+.05,.62),wear*sm(n*.6+m*.4,.60,.74))
 return c*(1-.42*sm(k,.72,.86))[...,None]

# ------------------------------------------------------------ sheets
def ticks(n,e=.035):return np.concatenate([[0,e],np.linspace(e,1-e,n)[1:-1],[1-e,1]])
def quads(nv,nu,wrap=False):
 a=np.arange(nv*nu).reshape(nv,nu);b=np.roll(a,-1,1) if wrap else a[:,1:]
 a_=a if wrap else a[:,:-1]
 A_,B_,C_,D_=a_[:-1],b[:-1],b[1:],a_[1:]
 return np.concatenate([np.stack([A_,B_,C_],-1).reshape(-1,3),np.stack([A_,C_,D_],-1).reshape(-1,3)])
def vnorm(P,tri):
 V=P.reshape(-1,3);fn=np.cross(V[tri[:,1]]-V[tri[:,0]],V[tri[:,2]]-V[tri[:,0]])
 N=np.stack([np.bincount(tri.ravel(),np.repeat(fn[:,k],3),len(V)) for k in range(3)],1)
 return N/np.maximum(1e-9,np.linalg.norm(N,axis=1))[:,None]
def crease(V,tri,C,cosang=.8):
 """split to flat soup, smooth only across soft edges"""
 q=V[tri];fn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);ar=np.linalg.norm(fn,axis=1);ok=ar>1e-11
 q=q[ok];fn=fn[ok]/ar[ok,None];C=C[tri][ok]
 key=np.ascontiguousarray(np.round(q.reshape(-1,3)*2e4).astype('i4')).view('V12').ravel()
 _,idx=np.unique(key,return_inverse=True);rep=np.repeat(fn,3,0)
 N=np.stack([np.bincount(idx,rep[:,k]) for k in range(3)],1);N/=np.maximum(1e-9,np.linalg.norm(N,axis=1))[:,None]
 s=N[idx];n=np.where(((s*rep).sum(1)>cosang)[:,None],s,rep)
 V=q.reshape(-1,3);return V,n,np.arange(len(V)).reshape(-1,3),C.reshape(-1,3)
def sheet(P,base,lip=None,th=.006,wrap=False,wear=.5,col=None,inner=None):
 """P (nv,nu,3) -> thick plate; the first/last rows and columns are the worn lip"""
 nv,nu=P.shape[:2];tri=quads(nv,nu,wrap);N=vnorm(P,tri).reshape(P.shape)
 if wrap is False and np.allclose(P[:,0],P[:,-1]):N[:,0]=N[:,-1]=(N[:,0]+N[:,-1])/2
 # outward side = away from the hollow of the sheet
 q=P.reshape(-1,3);sgn=1 if ((q-q.mean(0))*N.reshape(-1,3)).sum()>0 else -1
 c=paint(P,arr(base),wear) if col is None else col
 if lip is not None:
  c=c.copy();l=arr(lip)*(.7+.6*noise(P,40))[...,None]
  for s in [np.s_[:2],np.s_[-2:]]:c[s]=l[s]
  if not wrap:c[:,:2]=l[:,:2];c[:,-2:]=l[:,-2:]
 I=P-N*th*sgn;ci=np.broadcast_to(arr(inner if inner is not None else BLACK),P.shape)
 V=np.concatenate([P.reshape(-1,3),I.reshape(-1,3)]);C=np.concatenate([c.reshape(-1,3),ci.reshape(-1,3)])
 k=nv*nu;g=np.arange(k).reshape(nv,nu);T=[tri,tri[:,::-1]+k]
 E=[g[0],g[-1]] if wrap else [g[0],g[-1],g[:,0],g[:,-1]]
 for e in E:
  a,b=(e,np.roll(e,-1)) if wrap else (e[:-1],e[1:])
  # rim strip gets its own vertices so it carries the lip colour
  o=len(V);V=np.concatenate([V,V[e],V[e+k]]);cc=C[e]*1.15;C=np.concatenate([C,cc,cc])
  m=len(e);i=np.arange(m if wrap else m-1);j=(i+1)%m
  T+= [np.stack([o+i,o+j,o+m+j],1),np.stack([o+i,o+m+j,o+m+i],1)]
 return crease(V,np.concatenate(T),C)
def merge(L):
 return tuple(np.concatenate([p[i] for p in L]) for i in (0,1)) + (np.arange(sum(len(p[0]) for p in L)).reshape(-1,3),np.concatenate([p[3] for p in L]))
def move(p,R=None,o=(0,0,0)):
 v,n,t,c=p
 if R is not None:v=v@R.T;n=n@np.linalg.inv(R);n=n/np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None]
 return v+arr(o),n,t,c
def flip(p):return move(p,np.diag([-1.,1,1]))
def lumps(V,F,col):return crease(arr(V,float),arr(F,int),np.broadcast_to(arr(col),(len(V),3)) if np.ndim(col)==1 else col,.75)
def bevel(sx,sy,sz,col,b=.22):
 """bevelled block, half sizes"""
 V=[];h=arr([sx,sy,sz]);m=h.min()*b*2
 for ax in range(3):
  for s in (-1,1):
   for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
    p=np.zeros(3);p[ax]=s*h[ax];p[(ax+1)%3]=i*(h[(ax+1)%3]-m);p[(ax+2)%3]=j*(h[(ax+2)%3]-m);V.append(p)
 from scipy.spatial import ConvexHull
 V=arr(V);H=ConvexHull(V);F=[]
 for s,e in zip(H.simplices,H.equations):
  a,b_,c=V[s];F.append(s if np.cross(b_-a,c-a)@e[:3]>0 else s[::-1])
 v,n,t,c=crease(V,arr(F),np.broadcast_to(arr(col),V.shape),.97)
 flat=np.abs(n).max(1)>.97
 return v,n,t,np.where(flat[:,None],c,np.minimum(c*1.8+.02,.6))
def ball(r,col,sq=(1,1,1),n=1):
 V,F=old._sphere(n);return lumps(V*arr(sq)*r,F,col)
def spike(a,b,r,col,k=5):
 a=arr(a,float);b=arr(b,float);ax=unit(b-a);s=unit(np.cross(ax,Y if abs(ax[1])<.9 else X));u=np.cross(ax,s)
 V=[a+r*(cos(2*pi*i/k)*s+sin(2*pi*i/k)*u) for i in range(k)]+[b,a]
 return lumps(V,[(i,(i+1)%k,k) for i in range(k)]+[((i+1)%k,i,k+1) for i in range(k)],col)
def rivets(pts,r=.0055,col=LIP):return [move(ball(r,col,n=0),o=p) for p in pts]

# ------------------------------------------------------------ helm (origin = head joint)
def _helm():
 L=[]
 brow=lambda th:-.008+.043*sm(abs(th),.05,1.15)            # dips over the nose, rises to the temples
 def R(th,scale=1.,y=0.):
  k=.016*np.exp(-(th/.42)**2)                              # keel
  x=.112*np.sin(th);z=np.where(np.cos(th)>0,.134,.128)*np.cos(th)+k
  return x*scale,z*scale
 # skull: bullet dome with a drawn-up point and a sharp middle ridge
 th=np.unique(np.concatenate([np.linspace(-pi,pi,57),[-.1,-.05,-.025,.025,.05,.1]]))
 w=np.concatenate([[0,.035],np.linspace(.08,.8,9),[.86,.91,.95,.975,.99,1]])
 T,W=np.meshgrid(th,w);s=np.maximum(1-W**2.9,0)**.5;yb=brow(T);y=yb+(.197-yb)*W
 s=np.maximum(s,.02);y=y+.042*np.maximum(0,1-s/.42)**2
 x,z=R(T,1.0);rg=.006*np.exp(-(T/.035)**2)*sm(W,0,.2)
 P=np.stack([x*s,y,(z+rg)*s-.004*W],-1)
 L.append(sheet(P,STEEL,LIP,.007,wear=.7))
 # rolled brow band
 th=np.linspace(-1.22,1.22,41);T,V=np.meshgrid(th,np.linspace(0,1,6));x,z=R(T,1.035)
 L.append(sheet(np.stack([x,brow(T)-.004+.019*V,z+.004*np.sin(pi*V)],-1),STEEL*.8,LIP,.008))
 # temple plates
 for sg in (-1,1):
  a,v=np.meshgrid(ticks(9),ticks(10));TH=sg*(1.0+1.05*a)
  top=.075+.075*np.sqrt(np.maximum(0,1-(2*a-1)**2));y=brow(TH)-.02+(top+.02)*v
  q=np.maximum(1-((y-.035)/.162).clip(0,1)**2.9,.02)**.5
  x,z=R(TH,1.05);P=np.stack([x*q,y,z*q],-1);L.append(sheet(P,STEEL*.72,LIP*.9,.007,wear=.4))
  L+=rivets([[sg*.1185,.02,.03],[sg*.1185,.02,-.035]])
 # back and sides down to the nape, two lames
 for y0,y1,s0,s1,bc in [(.045,-.075,1.0,1.045,STEEL*.85),(-.05,-.15,1.075,1.17,STEEL*.7)]:
  a,v=np.meshgrid(ticks(40,.012),ticks(7,.07));TH=1.12+(2*pi-2.24)*a
  x,z=R(np.where(TH>pi,TH-2*pi,TH));sc=s0+(s1-s0)*v
  L.append(sheet(np.stack([x*sc,y0+(y1-y0)*v+.02*np.abs(np.cos(TH/1.))*0,z*sc],-1),bc,LIP*.85,.007))
 # cheek plates: slit above, slot between, tapering to the chin
 for sg in (-1,1):
  a,v=np.meshgrid(ticks(15,.03),ticks(13,.03));TH=.16+1.1*a
  yt=brow(TH)-(.024-.010*a);yl=-.182+.112*a**1.15;y=yl+(yt-yl)*v
  f=1.045+.05*np.clip(-y/.18,0,1)*(1-a);x,z=R(TH,f)
  x=np.where(a<.5,x*(1-.12*(1-v)*(1-a)),x)
  P=np.stack([sg*x,y,z+.012*(1-a)*np.clip(-y/.18,0,1)],-1)
  if sg<0:P=P[:,::-1]
  L.append(sheet(P,STEEL*.8,LIP,.008,wear=.45))
  # breaths
  for i in range(3):
   for j in range(2):
    t=.42+.16*i;x,z=R(arr(t),1.085);L.append(move(ball(.0045,BLACK,n=0),o=[sg*x,-.075-.026*j-.004*i,z+.004]))
 # darkness inside
 th=np.linspace(-pi,pi,33);T,V=np.meshgrid(th,np.linspace(-.17,.05,4));x,z=R(T,.93)
 L.append(sheet(np.stack([x,V,z],-1),BLACK,None,.002,col=np.broadcast_to(BLACK*.35,T.shape+(3,))))
 return merge(L)
HELM=_helm()

# ------------------------------------------------------------ torso (origin = chest joint, bind y-1.455)
CH=1.455
def torso_xz(th,y,off=0.):
 rx=np.interp(y,[.86,.95,1.05,1.2,1.32,1.42],[.205,.192,.178,.176,.2,.2])+off
 rz=np.interp(y,[.86,.95,1.05,1.2,1.32,1.42],[.165,.158,.15,.15,.165,.15])+off
 c,s=np.cos(th),np.sin(th);e=.86
 return rx*np.sign(s)*abs(s)**e,.035+rz*np.sign(c)*abs(c)**e
def tp(th,y,off=0.):
 x,z=torso_xz(arr(th,float),arr(y,float),off);return np.stack(np.broadcast_arrays(x,arr(y,float)-CH,z),-1)
def strap(keys,w,off=.012,col=STRAP,n=26,lip=DLIP):
 """leather band over the torso; keys (theta,y,offset)"""
 k=arr(keys,float);u=np.linspace(0,1,len(k));s=np.linspace(0,1,n);th,y,o=[np.interp(s,u,k[:,i]) for i in range(3)]
 C=tp(th,y,o+off);d=np.gradient(C,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
 nn=np.stack([np.sin(th),0*th,np.cos(th)],1);sd=np.cross(d,nn);sd/=np.linalg.norm(sd,axis=1)[:,None]
 v=arr([-1,-.86,0,.86,1]);P=C[None]+sd[None]*(v[:,None,None]*w)+nn[None]*(.003*(1-v**2))[:,None,None]
 return sheet(P,col,lip,.007,wear=.15)
def _torso():
 L=[]
 a,v=np.meshgrid(np.linspace(-pi,pi,61),np.linspace(.9,1.42,30))
 P=tp(a,v)
 pl=.006*np.exp(-(((v-1.13+.10*np.cos(a))/.012)**2))+.006*np.exp(-(((v-1.24+.08*np.cos(a))/.012)**2))
 P=P+np.stack([np.sin(a),0*a,np.cos(a)],-1)*pl[...,None]
 c=paint(P,LEATH*1.15,.12);patch=((a>-.1)&(a<.75)&(v<1.2-.1*np.cos(a)+.05)&(v>1.03));c=np.where(patch[...,None],c*2.1,c)
 L.append(sheet(P,LEATH,None,.004,wrap=False,col=c))
 L.append(strap([(-1.25,1.36,.004),(-.7,1.25,.004),(-.1,1.13,.004),(.42,1.035,.006)],.019))
 L.append(strap([(1.2,1.33,.0),(.6,1.21,.0),(0,1.10,.0),(-.75,1.0,.0)],.014,.010,STRAP*.8))
 # ring where the straps meet
 r=tp(.45,1.035,.028);t=np.linspace(0,2*pi,17)[:-1]
 for i in range(16):
  q=t[i];p=r+arr([.026*cos(q)*cos(.45),.026*sin(q),-.026*cos(q)*sin(.45)]);L.append(move(ball(.0075,LIP*.8,n=0),o=p))
 # main belt, buckle, hanging second belt with its knot
 a=np.linspace(-pi,pi,57)
 L.append(strap([(q,.985,0.) for q in a],.027,.018,STRAP*.75,n=57))
 for q in np.linspace(-2.6,2.6,17):L+=rivets([tp(q,.985,.0395)],.006,LIP*.7)
 b=tp(-.28,.985,.042);R=Rotation.from_euler('y',-.28).as_matrix()
 for sx,sy,o in [(.034,.006,(0,.034,0)),(.034,.006,(0,-.034,0)),(.006,.036,(.03,0,0)),(.006,.036,(-.03,0,0)),(.026,.004,(.004,0,.004))]:
  L.append(move(bevel(sx,sy,.006,STEEL*1.2),R,b+R@arr(o)))
 L.append(strap([(-1.5,.985,.022),(-.75,.965,.03),(-.1,.92,.040),(.52,.872,.050),(1.0,.89,.052),(1.7,.93,.04),(2.6,.97,.02)],.021,.016,STRAP,n=48))
 k=tp(.55,.872,.075)
 for o,s in [((0,0,0),(1.1,.8,.8)),((.018,.016,.0),(.8,1.1,.7)),((-.016,-.016,.004),(.9,.8,.8)),((.006,-.028,0),(.7,1.2,.6))]:
  L.append(move(ball(.021,STRAP*.8,s,1),o=k+arr(o)))
 return merge(L)
TORSO=_torso()

def _gorget():
 L=[]
 # tall dark collar, open at the throat, lip rolled outward
 a,v=np.meshgrid(ticks(44,.012),ticks(9,.05));th=.30+(2*pi-.6)*a;d=np.minimum(th,2*pi-th)
 yt=1.475+.115*sm(d,.28,.95)+.012*np.sin(d*5);yb=1.40+.03*sm(d,.3,1.5);y=yb+(yt-yb)*v
 r=1+.13*v**2.5;x=.152*np.sin(th)*r;z=.022+np.where(np.cos(th)>0,.178,.138)*np.cos(th)*r
 L.append(sheet(np.stack([x,y-CH,z],-1),DARK*1.1,LIP*.75,.008,wear=.35))
 a,v=np.meshgrid(np.linspace(-pi,pi,25),np.linspace(1.38,1.60,5))
 L.append(sheet(np.stack([.088*np.sin(a),v-CH,.03+.1*np.cos(a)],-1),BLACK,None,.002,col=np.broadcast_to(BLACK,a.shape+(3,))))
 return merge(L)
GORGET=_gorget()

def _roll():
 """rolled neck of the hood: a slack twisted tube, low at the throat"""
 n,k=72,14;u=np.linspace(-pi,pi,n);q=np.linspace(0,2*pi,k)
 C=np.stack([.205*np.sin(u),1.497-.075*np.maximum(0,np.cos(u))**1.5-CH+.006*np.sin(3*u),.022+np.where(np.cos(u)>0,.215,.17)*np.cos(u)],1)
 out=np.stack([np.sin(u),0*u,np.cos(u)],1)
 U,Q=np.meshgrid(u,q,indexing='ij');r=.033+.005*np.sin(2*U+1)+.0045*np.sin(Q*3+U*5)+.003*np.sin(Q*5-U*8)
 P=C[:,None]+out[:,None]*(np.cos(Q)*r*1.05)[...,None]+Y*(np.sin(Q)*r*.95)[...,None]
 c=clothpaint(P,CLOTH*.94);c=c*(.72+.28*sm(np.sin(Q*3+U*5),-1,.2))[...,None]
 return sheet(P,CLOTH,None,.003,col=c)
def clothpaint(P,base,grime=1.):
 n=noise(P,7);m=noise(P*[1,.35,1],34);k=noise(P,90)
 c=base*(.80+.28*n+.10*m)[...,None]
 cr=1-sm(abs(noise(P*[1.3,.6,1.3],11)-.5),.0,.035)         # drawn crease lines
 c=lerp(c,CLOTHD,.62*grime*cr*sm(k,.15,.5))
 return lerp(c,CLOTHD*1.3,.35*grime*sm(m*.5+n*.5,.62,.78))
ROLL=_roll()

# ------------------------------------------------------------ left pauldron (origin = shoulder joint)
def _pauldron():
 L=[]
 # main dome: a steep shell, highest toward the neck, closed front and back
 A,v=np.meshgrid(np.linspace(-pi,pi,49),np.concatenate([np.linspace(.03,.93,17),[.965,1]]))
 inn=.5-.5*np.cos(A);ph=v*(1.62-.80*inn**2)
 x=.078+(.180)*np.sin(ph)*np.cos(A);z=.012-.172*np.sin(ph)*np.sin(A);y=-.045+.165*np.sign(np.cos(ph))*abs(np.cos(ph))**.85
 x=x-.030*np.cos(ph).clip(0)
 rg=.012*np.exp(-((np.sin(A)*np.sin(ph)+.30+.25*np.cos(A)*np.sin(ph))/.07)**2)   # raised fold over the shoulder
 P=np.stack([x+rg*np.sin(ph)*np.cos(A),y+rg*np.cos(ph),z-rg*np.sin(ph)*np.sin(A)],-1)
 c=paint(P,STEEL*1.05,.7);bl=sm(noise(P,17)*.5+.75*np.exp(-(((x-.10)/.085)**2+((y-.06)/.06)**2+((z-.10)/.11)**2)),.50,.64)
 c=lerp(c,arr([.56,.55,.52])*(.75+.5*noise(P,60))[...,None],bl*.9)      # worn bare patch
 c[:1]=c[1:2].mean(1)
 q=sheet(P,STEEL,None,.008,col=np.where((v>.95)[...,None],LIP*(.7+.6*noise(P,40))[...,None],c));L.append(q)
 # flared skirt lames with drawn-out points
 for r0,r1,y0,yk,bc,o in [(.168,.232,-.028,[-.105,-.06,-.115,-.10,-.20,-.10,-.115,-.06,-.105],STEEL*.85,0),
                          (.150,.182,-.095,[-.17,-.15,-.19,-.17,-.225,-.17,-.19,-.15,-.17],DARK*1.25,1)]:
  a,v=np.meshgrid(ticks(50,.012),ticks(12,.05));az=np.radians(-104+208*a)
  yh=np.interp(a,np.linspace(0,1,9),yk);y=y0+.03*np.cos(az)*0+(yh-y0)*v
  fl=np.interp(a,np.linspace(0,1,9),[1.30,.97,1.10,1.0,1.42,1.0,1.12,.97,1.26])
  r=r0+(r1*fl-r0)*(.35*v+.65*v**2.2)
  x=.078+r*np.cos(az)*1.06;z=.012-r*np.sin(az)*.98
  ck=.006*np.cos(az*9)*v;P=np.stack([x+ck*np.cos(az),y,z-ck*np.sin(az)],-1)
  L.append(sheet(P,bc,LIP if o==0 else DLIP*1.4,.008,wear=.6 if o==0 else .25))
 # standing neck guard with a broken, toothed top
 a,v=np.meshgrid(ticks(34,.02),ticks(12,.05));s=2*a-1
 h=np.interp(s,[-1,-.82,-.74,-.52,-.44,-.30,-.14,0,.1,.3,.5,.62,.8,1],[.0,.060,.050,.09,.175,.215,.190,.208,.186,.196,.125,.11,.06,.0])
 az=np.radians(132+98*s)              # front-outer, round the neck side, to the back
 rr=1-.15*v;x=.050+.142*np.cos(az)*rr;z=.012+.168*np.sin(az)*(1-.22*v)
 by=.045+.05*np.sqrt(np.maximum(0,1-s**2));P=np.stack([x,by+h*v*.80,z],-1)
 L.append(sheet(P,STEEL*.78,LIP,.009,wear=.45))
 L+=rivets([[.078+.176*cos(q),-.018,.012-.170*sin(q)] for q in (-1.3,-.75,-.2,.35,.9,1.4)],.0065)
 return merge(L)
PAUL=_pauldron()

# ------------------------------------------------------------ limbs
def tube(y0,y1,r0,r1,base,lip,half=pi,n=22,cz=0.,ridge=0.,jag=None,fl=0.,wear=.4,sx=1.,m=7):
 """lame around a limb: y0 top, y1 bottom; half = half opening angle; ridge = front keel"""
 a,v=np.meshgrid(ticks(n,.03) if half<pi else np.linspace(0,1,n+1),ticks(m,.07));th=half*(2*a-1)
 yb=y1+(np.zeros_like(th) if jag is None else jag(th))
 r=r0+(r1-r0)*v+fl*np.clip((v-.6)/.4,0,1)**1.8
 k=ridge*np.exp(-(th/.28)**2)
 return sheet(np.stack([sx*r*np.sin(th),y0+(yb-y0)*v,cz+r*np.cos(th)+k],-1),base,lip,.006,wear=wear)
def shield(w,top,bot,A,r,ridge,base,lip,side_t=.0,side_b=.0,tipout=0.,pt=1.25,pb=1.25,wear=.6,skew=0.):
 """peaked plate wrapped on a cylinder of radius r: pointed top and bottom, keel down the middle"""
 u,v=np.meshgrid(2*ticks(21,.025)-1,ticks(17,.035));q=1-abs(u)
 yt=side_t+(top-side_t)*q**pt;yb=side_b+(bot-side_b)*q**pb;y=yb+(yt-yb)*v
 bul=.018*np.sin(pi*np.clip(v,0,1))*(1-u*u)
 z=r*np.cos(u*A)+ridge*q**1.5+bul+tipout*np.clip((v-.7)/.3,0,1)**2*q**1.5
 return sheet(np.stack([w*np.sin(u*A)/sin(A)+skew*v*v,y,z],-1),base,lip,.008,wear=wear)

def _uparm():
 L=[];J=lambda th:-.012*np.cos(2*th)
 for y0,y1,r0,r1 in [(.02,-.10,.084,.083),(-.075,-.165,.080,.080),(-.14,-.235,.077,.073)]:
  L.append(tube(y0,y1,r0,r1,DARK,DLIP*1.25,jag=J,fl=.006))
 for y in (-.045,-.19):L.append(tube(y+.011,y-.011,.089,.088,STRAP*.7,None,m=3))
 return merge(L)
UPARM=_uparm()
def _cop():
 """elbow: cup plus a winged fan drawn up to a point (z = out of the bend, y = up the arm)"""
 L=[shield(.082,.07,-.075,1.25,.074,.014,STEEL*.9,LIP,.02,-.02)]
 L.append(shield(.108,.150,-.06,1.2,.086,.022,STEEL,LIP,.012,-.035,.008,1.7,.8))
 L.append(shield(.092,.02,-.115,1.2,.079,.012,DARK*1.5,LIP*.8,-.03,-.06,0,1.2,1.4,.3))
 L+=rivets([[0,.0,.128]],.009)
 return merge(L)
COP=_cop()
def _fore(L0=1.):
 """vambrace, unit length along -y (0 elbow .. -1 cuff); radii in metres"""
 L=[]
 L.append(tube(-.02,-.62,.071,.066,DARK*1.35,LIP*.7,ridge=.010,wear=.4,n=26))
 L.append(tube(-.30,-.74,.072,.066,STEEL*.75,LIP*.9,ridge=.013,jag=lambda t:.07*np.cos(2*t),n=26))
 # cuff: scalloped flare with four drawn points
 L.append(tube(-.60,-.96,.066,.070,STEEL*.9,LIP,ridge=.010,jag=lambda t:-.17*abs(np.cos(t*2-pi/2*0))**5+.03,fl=.036,n=40,wear=.6,m=11))
 L.append(tube(-.18,-.27,.0765,.0765,STRAP*.7,None,m=3,n=22))
 return merge(L)
FORE=_fore()

def _fist(c=1.):
 """segmented gauntlet closed around the k axis. x=k (index side), y=toward elbow, z=back of hand"""
 L=[bevel(.040,.040,.030,BLACK*1.4)]
 L.append(move(sheet(_curve(.046,.052,.010),DARK*1.5,LIP*.8,.006),o=[0,.004,.030]))
 L.append(move(sheet(_curve(.049,.020,.012),STEEL*.9,LIP,.006),o=[0,-.036,.033]))
 L.append(move(sheet(_curve(.050,.018,.010),DARK*1.4,LIP*.8,.006),o=[0,.048,.030]))
 for i in range(4):
  x=(i-1.5)*.0235;s=[.94,1,1,.86][i]
  pts=[arr([x,-.045*s,.031]),arr([x,-.066*s,.004]),arr([x,-.053*s,-.028]),arr([x,-.018*s,-.042])]
  if c<1:                                                  # opened hand: same finger bones, less curl
   q=[pts[0]]
   for a_,l_ in ((.91,.034),(1.95,.036),(2.75,.034)):a_*=c;q.append(q[-1]+arr([(x*.10)*(1-c),-cos(a_),-sin(a_)])*l_*s)
   pts=q
  for j,(a,b) in enumerate(zip(pts,pts[1:])):
   d=unit(b-a);n=np.cross(X,d);R=np.stack([X,d,n],1)
   L.append(move(bevel(.0108,np.linalg.norm(b-a)*.52,.0125,(STEEL*.85,DARK*1.6,DARK*1.3)[j],.25),R,(a+b)/2))
  L.append(move(ball(.0125,STEEL*1.05,(1,1,.9),1),o=pts[0]+arr([0,-.004,.004])))
 for a,b in [((.045,.03,.0),(.056,-.012,-.018)),((.056,-.010,-.018),(.040,-.045,-.036))]:
  a,b=arr(a),arr(b)
  if c<1:a,b=[q_+(arr(o_)-q_)*(1-c) for q_,o_ in ((a,(.046,.028,0) if a[1]>0 else (.078,-.010,-.014)),(b,(.078,-.012,-.014) if b[1]>-.02 else (.088,-.052,-.018)))]
  d=unit(b-a);n=unit(np.cross(d,Z));R=np.stack([n,d,np.cross(n,d)],1)
  L.append(move(bevel(.0125,np.linalg.norm(b-a)*.54,.013,DARK*1.6,.25),R,(a+b)/2))
 return merge(L)
def _curve(w,h,c):
 u,v=np.meshgrid(2*ticks(8,.08)-1,2*ticks(5,.12)-1);return np.stack([w*u,-h*v,c*(1-u*u)+.004*(1-v*v)],-1)
FIST=_fist();GLOVE={1.:FIST}
def glove(c):
 c=round(float(c)*20)/20
 if c not in GLOVE:GLOVE[c]=_fist(c)
 return GLOVE[c]

def _thigh(sg):
 """sg=+1 left. outer side is +x*sg"""
 L=[]
 for y0,y1,r0,r1,bc in [(-.10,-.215,.112,.110,STEEL*.62),(-.195,-.295,.107,.104,STEEL*.5),(-.275,-.355,.102,.098,STEEL*.62)]:
  p=tube(y0,y1,r0,r1,bc,LIP*.75,half=2.0,ridge=.006,fl=.005,wear=.4)
  L.append(move(p,Rotation.from_euler('y',sg*.55).as_matrix()))
 # oval tasset with its bright rolled edge
 u,v=np.meshgrid(2*ticks(17,.03)-1,ticks(15,.04));y=.045-.205*v;w=np.sqrt(np.maximum(.0,1-(abs(2*v-.85)/1.16)**2.6))
 A=.92*w*u;P=np.stack([.128*np.sin(A),y,.125*np.cos(A)+.012*np.sin(pi*v)],-1)
 L.append(move(sheet(P,STEEL*.6,LIP,.009,wear=.4),Rotation.from_euler('y',sg*.86).as_matrix()))
 if sg>0:
  # tail of the hanging belt, slung round the thigh
  s=np.linspace(0,1,24);th=-.25+2.3*s;y=.0-.20*np.sin(pi*np.clip(s*1.15,0,1))**.8*1.0
  C=np.stack([.142*np.sin(th),y,.142*np.cos(th)],1);nn=np.stack([np.sin(th),0*th,np.cos(th)],1)
  d=np.gradient(C,axis=0);sd=np.cross(d,nn);sd/=np.linalg.norm(sd,axis=1)[:,None];vv=arr([-1,-.86,0,.86,1])
  L.append(sheet(C[None]+sd[None]*(vv[:,None,None]*.019)+nn[None]*(.003*(1-vv**2))[:,None,None],STRAP,DLIP,.007,wear=.1))
 return merge(L)
THIGH={1:_thigh(1),-1:_thigh(-1)}
def _knee():
 L=[shield(.100,-.045,-.165,1.2,.092,.016,DARK*1.3,DLIP*1.5,-.03,-.085,0,1.2,1.1,.3),
    shield(.098,-.02,-.125,1.2,.099,.018,DARK*1.6,LIP*.7,-.01,-.055,0,1.2,1.1,.3),
    shield(.106,.135,-.085,1.22,.104,.024,STEEL*1.05,LIP,.035,-.035,.010,1.35,1.2,.75),
    # raised second chevron along the peak
    move(shield(.088,.098,.045,1.02,.118,.024,STEEL*.95,LIP,.022,-.012,.006,1.35,1.35,.6),o=[0,.004,.004])]
 return merge(L)
KNEE=_knee()
def _greave():
 L=[tube(-.05,-.42,.080,.058,DARK*1.25,DLIP*1.3,ridge=.014,n=30,m=14,cz=-.008,wear=.35)]
 L.append(tube(-.13,-.155,.080,.079,STRAP*.7,None,m=3,cz=-.008));L.append(tube(-.30,-.322,.070,.069,STRAP*.7,None,m=3,cz=-.008))
 L.append(tube(-.36,-.445,.061,.068,DARK*1.6,LIP*.7,ridge=.012,cz=-.004,n=26,jag=lambda t:-.03*np.exp(-(t/.5)**2)))
 return merge(L)
GREAVE=_greave()
def _boot():
 L=[]
 hw=lambda t:np.interp(t,[0,.08,.3,.6,.78,.92,1],[.022,.040,.043,.054,.050,.030,.008])
 hh=lambda t:np.interp(t,[0,.08,.32,.5,.75,.92,1],[.075,.112,.118,.082,.052,.035,.014])
 def loft(t0,t1,s,off,base,lip,n=8,wear=.35):
  t,a=np.meshgrid(np.linspace(t0,t1,n) if lip is None else t0+(t1-t0)*ticks(n,.08),np.linspace(-pi/2,pi/2,17),indexing='ij')
  sx=np.sign(np.sin(a))*abs(np.sin(a))**.8;P=np.stack([hw(t)*s*sx,-.082+off+hh(t)*s*np.cos(a)**.75,-.068+.315*t],-1)
  return sheet(P,base,lip,.005,wear=wear)
 L.append(loft(0,1,1,.008,LEATH,None,24,.1))
 # sole
 t,a=np.meshgrid(np.linspace(0,1,24),np.linspace(-1,1,5),indexing='ij');L.append(sheet(np.stack([hw(t)*1.08*a,0*t-.078,-.069+.318*t],-1),LEATH*.6,None,.016))
 for i,(t0,t1) in enumerate([(.80,1.0),(.66,.84),(.52,.70),(.38,.56)]):L.append(loft(t0,t1,1.07+.02*i,.008,DARK*(1.5+.15*(i%2)),LIP*.75))
 L.append(loft(0,.16,1.07,.0,DARK*1.4,LIP*.6))
 return merge(L)
BOOT=_boot()

# ------------------------------------------------------------ sword hilt (y = blade direction, origin = guard)
def _hilt():
 L=[]
 # cross-guard: each arm is a tapering blade-like bar that flares into three points
 xs=arr([0,.03,.06,.095,.120,.135,.150,.172]);up=arr([.020,.014,.011,.012,.026,.040,.014,.002]);dn=arr([-.02,-.014,-.012,-.016,-.034,-.060,-.018,-.004]);tz=arr([.018,.013,.010,.0095,.008,.006,.005,.002])
 dr=.18*xs**1.6
 for sg in (-1,1):
  sec=[]
  for x,u,d,t,o in zip(xs,up,dn,tz,dr):
   sec.append([[sg*x,u+o,0],[sg*x,(u+d)/2+o+.3*(u-d)/2,t],[sg*x,(u+d)/2+o-.3*(u-d)/2,t],[sg*x,d+o,0],[sg*x,(u+d)/2+o-.3*(u-d)/2,-t],[sg*x,(u+d)/2+o+.3*(u-d)/2,-t],[sg*x,u+o,0]])
  P=arr(sec)[:,::sg];L.append(sheet(P,STEEL*.8,LIP*.9,.001,wear=.6))
 def skull(s,o,R=None):
  q=[move(ball(.024,arr([.40,.38,.34]),(1,1.08,.95),2),o=[0,.004,0]),move(bevel(.0125,.012,.013,arr([.36,.34,.3])),o=[0,-.023,.007]),
     move(ball(.0072,BLACK,(1.1,1,.7),1),o=[.0095,-.002,.0215]),move(ball(.0072,BLACK,(1.1,1,.7),1),o=[-.0095,-.002,.0215]),move(ball(.0035,BLACK,(1,1.3,1),0),o=[0,-.013,.023])]
  q+=[move(bevel(.0012,.006,.002,BLACK),o=[x,-.027,.0205]) for x in (-.007,-.0023,.0023,.007)]
  return move(move(merge(q),np.eye(3)*s if R is None else R*s),o=o)
 F=np.diag([1.,-1,-1])                                    # skulls sit upright when the point is down
 L+=[skull(1.0,[0,0,.010],np.diag([-1.,-1,1])),skull(1.0,[0,0,-.010],np.diag([1.,-1,-1]))]
 # grip, collars, spiral wrap
 for i in range(11):L.append(move(tube(.0095,-.0095,.0150+.0025*sin(pi*i/10),.0162+.0025*sin(pi*i/10),STRAP*(.8 if i%2 else 1.1),None,m=3,n=9),o=[0,-.045-.0185*i,0]))
 L.append(move(bevel(.021,.007,.021,STEEL),o=[0,-.032,0]));L.append(move(bevel(.021,.007,.021,STEEL),o=[0,-.252,0]))
 L+=[skull(1.12,[0,-.290,.004],np.diag([-1.,-1,1])),skull(1.0,[0,-.288,-.006],np.diag([1.,-1,-1]))]
 for a in (-.95,-.48,0,.48,.95):L.append(spike([.020*sin(a),-.290-.018*cos(a),0],[.052*sin(a),-.290-.058*cos(a),0],.0075,STEEL*1.1))
 # scabbard: flat, dark, steel throat and chape
 def scab(y0,y1,w0,w1,t,col,lip):
  a,v=np.meshgrid(np.linspace(0,1,17),ticks(8,.03));q=2*pi*a;w=w0+(w1-w0)*v
  return sheet(np.stack([-w*np.sign(np.sin(q))*abs(np.sin(q))**1.0,y0+(y1-y0)*v,t*np.cos(q)],-1),col,lip,.002,wear=.25)
 L.append(scab(.02,.90,.036,.025,.017,LEATH*1.1,None));L.append(scab(.018,.105,.041,.039,.021,STEEL*.8,LIP));L.append(scab(.30,.335,.0375,.037,.020,STEEL*.7,LIP*.8))
 L.append(scab(.80,.93,.031,.006,.020,STEEL*.8,LIP))
 for s in (-1,1):L.append(spike([s*.03,.075,0],[s*.070,.095,0],.010,STEEL))
 return merge(L)
HILT=_hilt()

# ------------------------------------------------------------ cloth
def _clear(P,caps):
 """push cloth vertices out of capsules (a,b,r)"""
 S_=P.shape;p=P.reshape(-1,3)
 for a,b,r in caps:
  ab=b-a;u=np.clip((p-a)@ab/(ab@ab),0,1);c=a+u[:,None]*ab;d=p-c;n=np.linalg.norm(d,axis=1);m=n<r
  p=np.where(m[:,None],c+d/np.maximum(n,1e-4)[:,None]*r,p)
 return p.reshape(S_)
def _tent(z,x,y,caps,sign,slope,gap=.012):
 """height field z over (x,y): lifted clear of capsules in the sign direction, and falling from whatever holds it"""
 need=np.full(z.shape,-9.)
 for a,b,r in caps:
  for q in np.linspace(0,1,14):
   c=a+(b-a)*q;h=r*r-(x-c[0])**2-(y-c[1])**2;need=np.where(h>0,np.maximum(need,sign*c[2]+np.sqrt(np.maximum(h,0))+gap),need)
 f=np.maximum(sign*z,need)
 dy=np.abs(np.diff(y,axis=0))
 for i in range(1,len(f)):f[i]=np.maximum(f[i],f[i-1]-slope*dy[i-1])
 g=gaussian_filter(f,(1.6,1.6),mode='nearest');g=np.maximum(g,need*.6+g*.4)
 return sign*gaussian_filter(np.maximum(g,f*.5+g*.5),(.8,.8),mode='nearest')
def _jag(u,k,seed):
 """torn edge 0..1: long rips and short fray"""
 q=np.stack([u*k,0*u+seed*3.7,0*u],-1);a=noise(q,1);b=noise(q*3.1+5,1);c=noise(q*9.+9,1);return np.clip(.55*sm(a,.45,.8)+.5*sm(b,.5,.9)+.28*c,0,1)
def cloth(P,C,tri):
 if BAREBODY:return
 N=vnorm(P,tri);mesh(P.reshape(-1,3),N,tri,C.reshape(-1,3))
def holes(tri,U,V,H):
 u,v=U.ravel()[tri].mean(1),V.ravel()[tri].mean(1);k=np.ones(len(tri),bool)
 for a,b,ra,rb in H:k&=(((u-a)/ra)**2+((v-b)/rb)**2)>1+.35*np.sin(9*np.arctan2(v-b,u-a))
 return tri[k]
# mantle in bind space
def _mantle():
 th=np.linspace(-pi,pi,181);v=np.concatenate([np.linspace(0,.94,30),[.965,.985,1]]);T,V=np.meshgrid(th,v)
 c,s=np.cos(T),np.sin(T);e=.80;sx=np.sign(s)*abs(s)**e;cz=np.sign(c)*abs(c)**e
 yn=1.500-.075*np.maximum(0,c)**1.5
 K=arr([-pi,-2.3,-1.75,-1.35,-.95,-.55,-.28,0,.3,.6,.95,1.3,1.8,2.4,pi])
 H_=arr([1.24,1.25,1.255,1.25,1.225,1.205,1.165,1.095,1.165,1.25,1.31,1.33,1.31,1.26,1.24])
 yh=np.interp(T,K,H_)+.085*_jag(T,3.2,1)*(1-.5*np.exp(-(T/.2)**2))
 w=np.where(s<0,.345,.30);n0=np.stack([.180*np.sin(T),yn-.012,.022+np.where(c>0,.188,.145)*np.cos(T)],-1)
 h=np.sin(np.clip(V/.42,0,1)*pi/2);ds=.045+.05*np.abs(c)
 ye=yn-ds;y=np.where(V<.42,yn-.012*(1-V/.42)-ds*(V/.42)**2.2,ye+(yh-ye)*np.clip((V-.42)/.58,0,1))
 fl=np.clip((V-.42)/.58,0,1);rx=w+.055*fl;rz=np.where(c>0,.212,.252)+.018*fl
 e2=np.stack([rx*sx,y,.022+rz*cz],-1);P=n0*(1-h[...,None])+e2*h[...,None];P[...,1]=y
 fold=.014*np.sin(T*9+2.5*np.sin(T*2)+V*2)+.007*np.sin(T*17-V*4)+.007*(noise(np.stack([T*1.6,V*2.2,0*T],-1),1.6)-.5)
 # pulled folds from the right shoulder to the breast
 dg=np.sin((V*7+T*3.2));fold=fold+.006*dg*np.exp(-((T+.7)/.7)**2)
 P=P+np.stack([np.sin(T),0*T,np.cos(T)],-1)*(fold*np.clip(V*2.4,0,1))[...,None]
 C=clothpaint(P,CLOTH);C=C*(.62+.38*sm(fold,-.020,.008))[...,None];C=lerp(C,CLOTHD,.75*sm(V,.95,1.0)*.8);C=lerp(C,CLOTHD*1.2,.3*sm(V,.75,1))
 for (t0,v0),(t1,v1),wd in [((-1.5,.42),(-.75,.62),.010),((-1.15,.36),(-.35,.60),.009),((-.95,.95),(-.7,.55),.010),((-.35,.30),(.15,.52),.008),((.55,.40),(.12,.80),.010),((.3,.32),(-.25,.95),.007),((-1.9,.5),(-1.7,.95),.012),((.75,.55),(.4,.92),.009),((2.4,.4),(2.7,.95),.012),((-2.6,.4),(-2.4,.95),.012)]:
  q=np.clip(((T-t0)*(t1-t0)*.09+(V-v0)*(v1-v0)*.16)/((t1-t0)**2*.09+(v1-v0)**2*.16),0,1)
  d=np.hypot((T-t0-q*(t1-t0))*.3,(V-v0-q*(v1-v0)-.02*np.sin(q*8))*.4);C=lerp(C,CLOTHD,.75*np.exp(-(d/wd)**2)*(1-.6*q))
 P[...,1]-=CH
 return P,C,holes(quads(*T.shape),T,V,[(-.42,.80,.05,.035),(-.36,.86,.03,.022),(.22,.9,.025,.02),(-1.2,.88,.03,.03)]),fl
MANT=_mantle()
# tabard: unit sheet
_u=np.linspace(-1,1,37);_v=np.concatenate([np.linspace(0,.955,48),[.97,.985,1]]);TU,TV=np.meshgrid(_u,_v)
TJ=_jag(TU,2.6,4);_tp=np.stack([TU*.17,-TV*.66,0*TU],-1)
TC=clothpaint(_tp,CLOTH*1.02)
for _a,_b in [((-1.,.50),(1.,.42)),((-.2,.10),(.02,.30)),((.45,.72),(.1,.95)),((-.6,.75),(-.3,.98))]:   # inked creases
 _x0,_y0=_a;_x1,_y1=_b;_s=np.clip(((TU-_x0)*(_x1-_x0)*.03+(TV-_y0)*(_y1-_y0)*.44)/((_x1-_x0)**2*.03+(_y1-_y0)**2*.44),0,1)
 _d=np.hypot((TU-_x0-_s*(_x1-_x0))*.17,(TV-_y0-_s*(_y1-_y0)-.02*np.sin(_s*9))*.66);TC=lerp(TC,CLOTHD,.6*np.exp(-(_d/.006)**2))
TC=lerp(TC,CLOTHD*.9,.75*sm(TV+.12*noise(_tp,14),.80,1.08));TC=lerp(TC,CLOTHD*.7,.8*sm(abs(TU),.955,1.))
TTRI=holes(quads(*TU.shape),TU,TV,[(.86,.70,.09,.022),(-.80,.66,.11,.026),(-.5,.9,.06,.015)])
# cape: unit sheet
_u=np.linspace(-1,1,61);_v=np.concatenate([np.linspace(0,.96,50),[.975,.99,1]]);CU,CV=np.meshgrid(_u,_v);CJ=_jag(CU,4.5,7)
_cp=np.stack([CU*.5,-CV*1.2,0*CU],-1);CC=clothpaint(_cp,CLOTH*.80);CC=lerp(CC,CLOTHD*.75,.85*sm(CV+.12*noise(_cp,9),.74,1.06))
CI=paint(_cp,LINING,.0)*1.1;CI=lerp(CI,CLOTH*.55,.9*sm(abs(CU),.93,.97))
CTRI=holes(quads(*CU.shape),CU,CV,[(.55,.86,.05,.02),(-.4,.8,.03,.022),(.1,.93,.04,.014)])

def fit(p,sx,sy,sz,o=(0,0,0)):
 """scale a finished piece about its own origin (human proportions over Adult-Man), then shift it"""
 k=arr([sx,sy,sz],float);n=p[1]/k;return (p[0]*k+arr(o,float),n/np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None],p[2],p[3])
HELM=fit(HELM,.86,.79,.86,(0,-.022,0))
TORSO=fit(TORSO,.89,1.,.90)
GORGET=fit(GORGET,.84,.95,.84,(0,.004,0));ROLL=fit(ROLL,.80,.85,.80,(0,-.008,0))
PAUL=fit(PAUL,.80,.80,.82,(-.006,-.008,0))
KNEE=fit(KNEE,.90,.92,.90);COP=fit(COP,.90,.92,.90);UPARM=fit(UPARM,.92,1.,.92);FORE=fit(FORE,.94,1.,.94)
THIGH={k:fit(v,.93,1.,.93) for k,v in THIGH.items()};GREAVE=fit(GREAVE,.94,1.,.94)
_P=MANT[0].copy();_P[...,0]*=.88;_P[...,2]*=.88;_P[...,1]=_P[...,1]*.95-.012;MANT=(_P,)+tuple(MANT[1:])
# ------------------------------------------------------------ the knight
import manrig as MR
from manrig import THI,SHI,UPA,FOA,ik2
ARMOUT=.17                                   # his right arm hangs a little wide of the helmet (radians)
def reach(a,b,r):
 d=b-a;n=np.linalg.norm(d);return a+d*min(1.,r/n)
IDLE=.7                                      # slow breath under the plate
def _parts(P,t):
 return P.get('parts') or [('Sitting_Idle_Loop' if P.get('mode')=='sit' else 'Idle_Loop',t*IDLE,1.)]
def solve(a,f,t,P=None):
 """a: manrig.walk()/settle() state, or P: authored body. -> W (body frame) and the anchors in the world"""
 S=np.cross(f,Y);B=arr([-S,Y,f])
 if P is None:W=MR.from_walk(a)
 else:
  up=unit(arr(P.get('up',Y),float));ft={};po={}
  for k,s in enumerate('lr'):
   F=arr(P['foot'][k]) if 'foot' in P else B;F=(F@B.T).T;q=F[:,2];fl=unit(arr([q[0],0,q[2]]))
   ball=np.stack([np.cross(Y,fl),Y,fl],1) if q[1]<-.02 and P.get('mode')!='kneel' else F      # heel up: the toes stay flat
   ft[s]=(B@arr(P['ank'][k],float),F,ball);po[s]=B@arr(P['pole'][k],float)
  W=MR.from_pose(B@arr(P['root'],float),B@up,_parts(P,t),ft,po)
 if P is None:                                               # right arm swings clear of the hanging helmet
  MR.C.rotate(W,MR.ix('upperarm_r'),Rotation.from_euler('z',-ARMOUT).as_matrix())
 g=lambda n,q=None:MR.at(W,n,q)@B
 M=MR.D(W,'spine_03').T@B;Mp=MR.D(W,'pelvis').T@B;root=g('pelvis');chest=g('spine_03',MR.CHB)
 return dict(S=S,B=B,W=W,root=root,chest=chest,M=M,Mp=Mp,up=M[1],front=M[2],head=g('Head',MR.HDB),g=g)
def rig(a,loc,f,t,sway=1.):
 R=solve(a,f,t)
 for k in ('root','chest','head'):R[k]=R[k]+loc
 return R
def headpos(root,up,f,t,mode='stand',parts=None):
 """where the helm will sit for an authored body"""
 S=np.cross(f,Y);z=arr(root,float)-Y*.8
 return solve(None,f,t,dict(root=root,up=up,mode=mode,parts=parts,ank=[z-S*.1,z+S*.1],pole=[f,f]))['head']
def put_torso(W,B):
 """belt half follows the hips, chest half follows the ribs"""
 if BAREBODY:return
 x,n,tri,c=TORSO;b=x+MR.CHB;w=sm(b[:,1],1.0,1.28)[:,None]
 v=0;m=0
 for k,q in (('pelvis',1-w),('spine_03',w)):
  i=MR.ix(k);D_=MR.D(W,k);v=v+q*((b-MR.J0[i])@D_.T+W[i][:3,3]);m=m+q*(n@D_.T)
 mesh(v@B,(m/np.maximum(1e-9,np.linalg.norm(m,axis=1))[:,None])@B,tri,c)
def put_boot(W,B,s):
 """two pieces in one: the sole bends at the ball of the foot"""
 if BAREBODY:return
 x,n,tri,c=BOOT;i,j=MR.ix('foot_'+s),MR.ix('ball_'+s);b=x+MR.J0[i];w=sm(x[:,2],.10,.17)[:,None];v=0;m=0
 for k,q in ((i,1-w),(j,w)):
  D_=W[k][:3,:3]@MR.T3[k].T;v=v+q*((b-MR.J0[k])@D_.T+W[k][:3,3]);m=m+q*(n@D_.T)
 mesh(v@B,(m/np.maximum(1e-9,np.linalg.norm(m,axis=1))[:,None])@B,tri,c)
def pose_knight(a,loc,f,t,rhand=None,look=0.,sway=1.,P=None,rh=None,lh=None,pitch=0.,sword=None):
 """a: walk state (manrig). P: authored body instead (world space, loc=0): root, up, ank=(left,right), pole=(left,right), foot=(left,right) row axes,
 mode 'stand'|'kneel'|'sit', floor, parts=library clips. rh/lh: dict(t=world target,w=weight,kx=knuckle axis to the index side,zz=back of hand,c=curl,pole).
 sword: (unit direction, guard offset from the hip) for a moved scabbard."""
 R=solve(a,f,t,P);mode='walk' if P is None else P.get('mode','stand');floor=None if P is None else P.get('floor');capefloor=None if P is None else P.get('capefloor',floor)
 S,B,W,root,up,chest,front,M,Mp,g=[R[k] for k in ('S','B','W','root','up','chest','front','M','Mp','g')]
 p=np.zeros((20,3));p[0]=root;p[1]=chest;head=p[2]=R['head']
 hf=unit(f*cos(look)+S*sin(look))
 if pitch:hu=unit(Y*cos(pitch)+hf*sin(pitch));hf=unit(hf*cos(pitch)-Y*sin(pitch));H=basis(hu-.06*hf,hf)
 else:H=basis(Y-.06*hf,hf)
 p[3]=head+f;L=unit(Mp[0]-Y*Mp[0][1])
 sdir=unit(-Y*.8-f*.56+L*.20);guard=root+L*.225+f*.07+Y*.045
 if sword is not None:sdir=unit(arr(sword[0],float));guard=guard+arr(sword[1],float)
 handle=-sdir
 for j,s,sg in [(8,'l',-1),(14,'r',1)]:
  p[j],p[j+1],p[j+2]=g('thigh_'+s),g('calf_'+s),g('foot_'+s)
  sh=p[j+3]=g('upperarm_'+s);el,hand=g('lowerarm_'+s),g('hand_'+s);free=sg>0
  if sg<0:hand=guard+handle*.095+L*.012
  if sg>0 and rhand is not None:tgt,w=rhand;hand=hand+(arr(tgt)-loc-hand)*w;free=w<=0
  hd=lh if sg<0 else rh
  if hd is not None:hand=hand+(arr(hd['t'])-loc-hand)*hd.get('w',1.);free=hd.get('w',1.)<=0
  if not free:
   hand=reach(sh,hand,.488);el0=el
   el=ik2(sh,hand,sg*S*.55-Y-.43*f if hd is None or 'pole' not in hd else arr(hd['pole'],float),UPA,FOA)
   wt=(rhand[1] if sg>0 and rhand is not None else 1.) if hd is None else hd.get('w',1.)*(1. if sg>0 else 0)+(1. if sg<0 else 0)
   if wt<1:                                                  # ease from the library arm into the reach
    ax=unit(hand-sh);u0=el0-sh;u0=unit(u0-ax*(u0@ax));u1=el-sh;u1=unit(u1-ax*(u1@ax));el=ik2(sh,hand,u0*(1-wt)+u1*wt,UPA,FOA)
   MR.limb2(W,'upperarm_'+s,'lowerarm_'+s,'hand_'+s,B@el,B@hand)
  p[j+4]=el;p[j+5]=hand
 p[4:8]=p[13],p[13]+handle,p[13]+up,p[19]
 first=len(extras)
 MR.setrot(W,'Head',(H@B.T).T);MR.skin(W,B,H,arr([.30,.29,.27]) if BAREBODY else BLACK*1.5,hands=BAREBODY)      # Quaternius adult man in a dark undersuit
 def put(piece,pos,axes):
  if BAREBODY:return
  x,n,tri,c=piece;nn=n@np.linalg.inv(axes).T;nn/=np.maximum(1e-9,np.linalg.norm(nn,axis=1))[:,None];mesh(x@axes+pos,nn,tri,c)
 put(HELM,head,H);put_torso(W,B);put(GORGET,chest,M);put(ROLL,chest,M)
 arms=[];legs=[]
 for j,sg in [(8,-1),(14,1)]:
  hip,knee,ankle,sh,el,w=p[j:j+6];ss=-sg
  put(THIGH[ss],hip,_len(basis(hip-knee,f),np.linalg.norm(hip-knee)/.43))
  g=_len(basis(knee-ankle,f),np.linalg.norm(knee-ankle)/.455);put(GREAVE,knee,g)
  put(KNEE,knee,basis(unit(hip-knee)*.45+unit(knee-ankle)*.55,f));put_boot(W,B,'l' if sg<0 else 'r')
  ua=basis(sh-el,front);put(UPARM,sh,_len(ua,np.linalg.norm(sh-el)/.258))
  out_=el-(sh+w)/2;ax=unit(sh-w);out_=unit(unit(out_-ax*(out_@ax))+.35*(sg*S))
  put(COP if ss>0 else COP,el,basis(ax,out_))
  knuck=handle if sg<0 else unit(np.cross(unit(w-el),S)+1e-6)
  grip=w-sg*.005*knuck;fa=unit(el-grip);end=grip+fa*.066
  ob=unit(sg*S*1.-Y*.0+(.6*f if sg<0 else 0*f));fr=basis(el-end,ob);put(FORE,el,_len(fr,np.linalg.norm(el-end)))
  # fist frame: x along the knuckles (thumb side, forward), y to the elbow, z out of the back of the hand
  kx=knuck if sg<0 else -knuck;yy=unit(fa-kx*(fa@kx));zz=np.cross(kx,yy);q=FIST
  if zz@ob<0:zz=-zz
  hd=lh if sg<0 else rh
  if hd is not None:
   w_=hd.get('w',1.);q=glove(1+(hd.get('c',1.)-1)*w_)
   if 'zz' in hd:
    z1=unit(arr(hd['zz'],float));k1=arr(hd['kx'],float);k1=unit(k1-z1*(k1@z1))
    # the kit's glove is mirrored between hands; keep the closed one's handedness sign
    A0=arr([kx,yy,zz]);A1=arr([k1,np.cross(z1,k1)*(1 if np.cross(zz,kx)@yy>0 else -1),z1])
    if A1[1]@fa<0 and hd.get('flip',True):A1[1]*=-1
    if w_<1:
     k_=unit(kx+(k1-kx)*w_);z_=zz+(z1-zz)*w_;z_=unit(z_-k_*(z_@k_));y_=np.cross(z_,k_);A1=arr([k_,y_*(1 if y_@A1[1]>0 else -1),z_])
    kx,yy,zz=A1
  put(q,grip,arr([kx,yy,zz]));arms+=[(sh,el,.098),(el,w,.085)];legs+=[(hip+(knee-hip)*.2,knee,.112),(knee,ankle,.095),(knee+(hip-knee)*.12,knee+(ankle-knee)*.10,.122)]
 put(PAUL,p[11]+.03*(p[12]-p[11]),M)
 sword=basis(sdir,unit(L-sdir*(L@sdir)));put(HILT,guard,sword)
 # ---- cloth, in the walk frame B around the root
 loc_=lambda q:(q-root)@B.T
 lc=lambda c:[(loc_(a_),loc_(b_),r_) for a_,b_,r_ in c]
 # mantle rides the chest, slides off the arms, hem lifts a little with the step
 P,C,tri,fl=MANT;P=P.copy();P[...,2]+=fl*(.010*sin(6.1*t+1)*np.cos(P[...,0]*9));P[...,0]+=fl*.008*np.sin(6.1*t+P[...,2]*8)
 P=P@M+chest;P=_clear(P,[(arms[0][0],arms[0][1],.103),(arms[2][0],arms[2][1],.112)]);cloth(P,C,tri)
 # tabard: hangs from the belt, lifted by whichever leg is forward
 x=TU*(.108+.022*TV)+.012*TV*sin(3.27*t+.6)+.008*TV*np.sin(TV*6-3.27*t);y=.028-TV*.70+.075*TJ*sm(TV,.6,1.)
 z=.178-.02*TV+.006*np.sin(TU*5+1.2*np.sin(TV*3))*(.3+TV)+.012*TV**1.5*np.sin(5*t-TV*4)-.045*TV**2*TU**2
 if mode=='sit':                                             # laid over the lap, then hanging past the knees
  kl=(loc_(p[9])+loc_(p[15]))/2;o=arr([0,.035,.17]);k_=kl+arr([0,.045,-.02]);d=k_-o;Lk=np.linalg.norm(d);s=TV*.72
  g_=np.clip(s/Lk,0,1);ov=np.maximum(s-Lk,0);x=TU*(.135+.02*TV)+.006*np.sin(TV*9)
  xt=.114+(abs(p[9]-p[15])@abs(S)/2-.114)*g_;lift=np.sqrt(np.maximum(.112**2-(abs(x)-xt)**2,0))*sm(g_,.02,.3)
  y=o[1]+d[1]*g_+lift*(1-sm(ov,0,.1))+.015-np.maximum(ov-.03,0)*.97;z=o[2]+d[2]*g_+.07*sm(ov,0,.07)+lift*.5*sm(ov,0,.05)+.006*np.sin(TU*6+TV*5)
 elif mode=='kneel':
  x=TU*.10+.045;z=_tent(z,x,y,lc(legs[:3]),1,.62)
 else:
  z=_tent(z,x,y,lc(legs),1,.62);z+=.007*np.sin(TU*6.5+1.5*TV)*TV
 if floor is not None:
  fy=floor-root[1]+.012;b_=np.maximum(fy-y,0);y=np.maximum(y,fy+.004*np.sin(TU*7));z=z+b_*.6
 P=np.stack([x,y,z],-1)@B+root;cloth(P,TC,TTRI)
 # cape: off-white outside, dark lining, falls from the shoulders over the scabbard
 q=CV**1.5;ang=CU*1.42;tw=.255*np.sin(ang);bw=CU*(.40-.025*np.cos(3*CU))
 x=tw*(1-sm(CV,0,.75))+bw*sm(CV,0,.75);y=.455-.05*abs(CU)**3-CV*1.12+.085*CJ*sm(CV,.7,1.)
 z=-(.095*np.cos(ang)+.02)*(1-q)-q*(.20+.10*np.cos(CU*1.5));d=CV**1.5
 z+=d*(.028*np.cos(CU*15+1.5*np.sin(CV*2))+.018*np.cos(CU*27+1))-d*(.10+.035*np.sin(4*t+CV*5)+.02*np.sin(5*t+CU*4))
 x=x+d*(.030*np.sin(3.27*t+CV*3)+.012*np.sin(CU*15));y=y+.02*d*np.sin(4*t+CV*5)
 ch=loc_(chest);k_=1-sm(CV,.05,.62);z=z+k_*min(0,ch[2]-.0);x=x+k_*ch[0]          # hangs from where the shoulders really are
 sc=(guard+sdir*.05,guard+sdir*.90,.05)
 if mode=='sit':x=x*(1-.42*sm(CV,.15,.5))+.0
 z=lerp(z[...,None],_tent(z,x,y,lc((legs if mode!='sit' else [])+arms+([sc] if mode in('walk','stand') else [])),-1,.05)[...,None],sm(CV,.22,.46))[...,0]
 fc=capefloor
 if fc is not None:                                         # the hem pools on the boards / the bank
  fy=fc-root[1]+.012;b_=np.maximum(fy-y,0);y=np.where(b_>0,fy+.012*np.sin(CU*14+b_*20)*np.clip(b_*8,0,1)+.012,y);z=z-b_*.72
 ca,cb=loc_(chest+up*.02),loc_(root+up*.12);h_=np.clip((y-cb[1])/(ca[1]-cb[1]),0,1);cz=cb[2]+(ca[2]-cb[2])*h_;cx=cb[0]+(ca[0]-cb[0])*h_      # never through his back
 bk=cz-.015-.175*np.sqrt(np.maximum(0,1-((x-cx)/.25)**2))-.35*np.maximum(0,abs(x-cx)-.25)*0;z=np.where((abs(x-cx)<.25)&(y>cb[1]-.02),np.minimum(z,bk),z)
 P=np.stack([x,y,z],-1);N=vnorm(P,CTRI).reshape(P.shape);N*=np.where(N[...,2:]>0,1,-1)
 cloth(P@B+root,CC,CTRI);cloth((P+N*.006)@B+root,CI,CTRI)
 for obj in extras[first:]:obj[:,:,:3]+=loc
 return dict(rhand=p[19]+loc,lhand=p[13]+loc,relbow=p[18]+loc,root=root+loc,chest=chest+loc,head=head+loc,
             H=H,M=M,guard=guard+loc,sdir=sdir,lknee=p[9]+loc,reach=np.linalg.norm(p[19]-p[17]),rknee=p[15]+loc,rhip=p[14]+loc,S=S,f=f,L=L,lankle=p[10]+loc,rankle=p[16]+loc)
def _len(R,k):R=R.copy();R[1]*=k;return R
