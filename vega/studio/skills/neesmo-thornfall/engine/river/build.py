"""BUILD: ready-made pieces for any set, every one grown from noise and a seed, so no two are alike. All faceted, all with a real surface (pbr).

 from light import *;  import build as B
 faces.clear();look('night')
 ground=B.hills(amount=.3)                          any function (x,z)->y does; this one is noise
 B.terrain(ground,colour=(.16,.20,.09))             the ground itself
 B.rock([2,0,-1],.6,seed=4);  B.tree([-3,0,-5],6,'pine',seed=2);  B.lantern([1,0,0]) ...
 stage();  import light;  light.land=ground
Same seed = same piece. Positions are where the piece stands (its foot). Metres.
Pieces: terrain rock cliff tree(pine, oak, birch, dead) bush grass fern log mushroom crystal wall column arch slabs steps lantern torch firewood
scatter(n,area,fn,keep=...) puts many of them down."""
from light import *
from light import _lamps
import light as _l
# ---- noise
def _hash(i,j,k,s):
 h=(i*374761393+j*668265263+k*2147483647+s*1274126177)&0xffffffff;h=((h^(h>>13))*1274126177)&0xffffffff;return ((h^(h>>16))&0xffffff)/0xffffff
def noise(p,seed=0):
 """smooth noise 0-1 at points p (...,3)"""
 p=np.asarray(p,float);i=np.floor(p).astype(np.int64);f=p-i;f=f*f*f*(f*(f*6-15)+10);o=0.
 for a in (0,1):
  for b in (0,1):
   for c in (0,1):o=o+_hash(i[...,0]+a,i[...,1]+b,i[...,2]+c,seed)*np.abs(1-a-f[...,0])*np.abs(1-b-f[...,1])*np.abs(1-c-f[...,2])
 return o
def fbm(p,octaves=4,seed=0):
 """noise of several sizes on top of each other, about -1..1"""
 p=np.asarray(p,float);return sum((noise(p*2.03**i+17.3*i,seed+i)-.5)*.5**i for i in range(octaves))*2.1
def ridge(p,octaves=4,seed=0):
 """sharp crests, 0-1: mountains, bark, cracks"""
 p=np.asarray(p,float);return sum((1-np.abs(noise(p*2.03**i+9.1*i,seed+i)*2-1))**2*.5**i for i in range(octaves))/1.9
def push(v,amount=.1,size=.5,seed=0,crest=False):
 """noise displacement: moves points (...,3) out along their own direction of noise. size = metres of one bump"""
 v=np.asarray(v,float);q=v/size
 if crest:c=v-v.reshape(-1,3).mean(0);return v+c/np.maximum(1e-6,np.linalg.norm(c,axis=-1)[...,None])*(amount*(ridge(q,3,seed)-.5))[...,None]
 return v+amount*np.stack([fbm(q+k*31.7,3,seed+7*k) for k in range(3)],-1)
def hills(amount=.3,size=6.,flat=2.5,seed=1,rough=.04):
 """a ground function: level in the middle (within `flat` metres, room to act), rolling further out"""
 def g(x,z):
  x=np.asarray(x,float);z=np.asarray(z,float);p=np.stack(np.broadcast_arrays(x,0.,z),-1);d=np.hypot(x,z);k=np.clip((d-flat)/5.,0,1);k=k*k*(3-2*k)
  y=amount*k*(fbm(p/size,4,seed)+.35)+rough*(.25+.75*k)*fbm(p/.9,2,seed+5);return float(y) if y.ndim==0 else y
 return g
# ---- facets
def tri(T,c):
 """flat facets: T (n,3,3), colour one or (n,3)"""
 T=np.asarray(T,float).reshape(-1,3,3);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-12;T,n=T[k],n[k]/l[k][:,None]
 c=np.broadcast_to(np.asarray(c,float),(len(k),3))[k];mesh(T.reshape(-1,3),np.repeat(n,3,0),np.arange(len(T)*3).reshape(-1,3),np.repeat(c,3,0));return n
def _normal(T):n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);return n/np.maximum(1e-12,np.linalg.norm(n,axis=1))[:,None]
def _vary(c,n,rg,k=.12):return np.asarray(c,float)*(1+k*(2*rg.random((n,1))-1))
from base import _sphere
_BALL={n:(lambda q:(q[0],arr(q[1])))(_sphere(n)) for n in (1,2,3)}
def _grid(P):
 """rows x columns of points -> triangles"""
 a,b,c,d=P[:-1,:-1],P[:-1,1:],P[1:,1:],P[1:,:-1];return np.concatenate([np.stack([a,d,b],2).reshape(-1,3,3),np.stack([b,d,c],2).reshape(-1,3,3)])
def _tube(path,rad,k=7,twist=0.,cap=True,wob=0.,rg=None):
 """round body along a path, radius per point"""
 path=np.asarray(path,float);d=np.gradient(path,axis=0);R=[];x=None
 for i,(p,t) in enumerate(zip(path,d)):
  t=unit(t);x=unit(np.cross(t,[.13,.31,.94])) if x is None else unit(x-t*(x@t));y=np.cross(t,x);a=np.arange(k+1)*2*pi/k+twist*i
  q=rad[i]*(1+(wob*(2*np.r_[(w:=rg.random(k)),w[:1]]-1) if wob else 0));R.append(p+np.outer(np.cos(a)*q,x)+np.outer(np.sin(a)*q,y))
 R=arr(R);T=[_grid(R)[:,::-1]]
 if cap:
  for i,s in ((0,1),(-1,-1)):c=path[i];T.append(np.stack([np.broadcast_to(c,R[i][1:].shape),R[i][1:],R[i][:-1]],1)[:,::s])
 return np.concatenate(T)
def _moss(T,c,seed,moss=(.17,.25,.06),much=.5,size=.4):
 """green on the facets that look up"""
 n=_normal(T);k=np.clip((n[:,1]-.45)*3,0,1)*np.clip((noise(T.mean(1)/size,seed+3)-(1-much))*6+.5,0,1);return c*(1-k[:,None])+np.asarray(moss)*(1+.3*(noise(T.mean(1)*9,seed)-.5))[:,None]*k[:,None],k
# ---- nature
STONE=(.30,.30,.29);BARK=(.17,.105,.07);LEAF=(.17,.27,.07)
def terrain(ground,x=(-16,16),z=(-22,9),step=.4,colour=(.20,.24,.10),second=(.21,.155,.10),mix=.5,rough=.9,seed=3,relief=.0):
 """the ground as facets. second = colour of the bare patches, mix = how much of them. relief = extra small bumps (looks only)"""
 X_,Z_=np.meshgrid(np.arange(x[0],x[1]+step,step),np.arange(z[0],z[1]+step,step));rg=np.random.default_rng(seed);j=(rg.random(X_.shape+(2,))-.5)*step*.5
 X_=X_+j[...,0];Z_=Z_+j[...,1];H=np.vectorize(ground,otypes=[float])(X_,Z_)
 if relief:H=H+relief*fbm(np.stack([X_,H*0,Z_],-1)/.7,3,seed)
 T=_grid(np.stack([X_,H,Z_],-1));m=T.mean(1);k=np.clip((noise(m*[.55,0,.55],seed)+.35*(noise(m*[2.1,0,2.1],seed+1)-.5)-(1-mix))*7+.5,0,1)[:,None]
 tri(T,pbr((np.asarray(colour)*(1-k)+np.asarray(second)*k)*(.86+.28*rg.random((len(T),1))),rough-.12*k[:,0]))
def rock(pos,size=.5,seed=0,colour=STONE,moss=.5,flat=.75,rough=.78,detail=None):
 """a stone: ball, cut by random planes, then pushed by noise"""
 rg=np.random.default_rng([seed,11]);v,f=_BALL[detail or (3 if size>.8 else 2 if size>.16 else 1)];v=v.copy()
 for i in range(9):
  n=unit(rg.normal(size=3));d=.56+.30*rg.random();v=v-n*np.maximum(0,v@n-d)[:,None]*.94
 v=push(v,.10,.55,seed)*(1+.3*(rg.random(3)-.5))*[1,flat,1];v=v@Rotation.from_euler('y',rg.random()*6).as_matrix().T*size;T=v[f]+pos+[0,size*flat*.35,0]
 c,k=_moss(T,_vary(colour,len(T),rg)*(.8+.4*rg.random()),seed,much=moss,size=size*.7);tri(T,pbr(c,rough+.15*k))
def cliff(a,b,height=4,seed=0,colour=STONE,depth=1.2,step=.35,moss=.4):
 """rock face from a to b (x,y,z), looking to the left of the way a->b. Layers and crests from noise"""
 a=arr(a,float);b=arr(b,float);L=np.linalg.norm(b-a);d=(b-a)/L;out=np.cross(Y,d);u=np.linspace(0,1,int(L/step)+2);w=np.linspace(-.05,1,int(height/step)+2);rg=np.random.default_rng([seed,12])
 U,W=np.meshgrid(u,w);U=U+(rg.random(U.shape)-.5)*.8/len(u);W=W+(rg.random(U.shape)-.5)*.7/len(w);P=a+U[...,None]*(b-a)+(W*height)[...,None]*Y;layer=np.floor(W*height/.55+1.5*noise(P*.5,seed))
 o=depth*1.5*(ridge(P*[.45,.16,.45],4,seed)-.4)+.45*(_hash(layer.astype(np.int64),0*layer.astype(np.int64),(U*L/1.1).astype(np.int64),seed)-.5)-.35*W*height/3;P=P+out*o[...,None]+Y*(.5*noise(P*.8,seed+4)*W)[...,None]
 back=P[-1]-out*depth*2.5;P=np.concatenate([P,back[None]]);T=_grid(P);T=T if (_normal(T)@out).sum()>0 else T[:,::-1];band=.80+.4*_hash(np.floor(T.mean(1)[:,1]/.55+1.5*noise(T.mean(1)*.5,seed)).astype(np.int64),3,5,seed)[:,None];c,k=_moss(T,_vary(np.asarray(colour)*band,len(T),rg),seed,much=moss);tri(T,pbr(c,.8+.12*k))
def tree(pos,height=6,kind='pine',seed=0,leaf=None,bark=None):
 """kind: pine, oak, birch, dead"""
 rg=np.random.default_rng([seed,13]);pos=arr(pos,float);h=height;w=h*(.030 if kind in('pine','birch') else .045);lean=(rg.random(3)-.5)*[h*.10,0,h*.10]
 u=np.linspace(0,1,8);path=pos+u[:,None]*(Y*h*(.94 if kind=='pine' else .62)+lean)+.025*h*np.stack([fbm(np.stack([u*2+seed,0*u,0*u],1)),0*u,fbm(np.stack([u*2,0*u+seed,0*u],1))],1)*u[:,None]
 rad=w*(1.55*np.exp(-u*14)+1-.78*u);T=_tube(path,rad,8,wob=.16,rg=rg);bk=np.asarray(bark or ((.62,.60,.55) if kind=='birch' else BARK),float);c=_vary(bk,len(T),rg,.22)
 c,_=_moss(T,c,seed,much=.25);tri(T,pbr(c,.86))
 if kind=='birch':
  for i in range(int(h*7)):
   s=.04+.9*rg.random();p=pos+(path[-1]-pos)*s;q=np.interp(s,u,rad);a=rg.random()*6;l=.25+.5*rg.random();e=arr([[cos(a+g),0,sin(a+g)] for g in (-l,0,l)])*q*1.06;p=arr([np.interp(p[1],path[:,1],path[:,k]) for k in range(3)]);z=Y*(.008+.022*rg.random())*h/5
   tri([[p+e[0],p+e[1]+z,p+e[1]-z],[p+e[1]-z,p+e[1]+z,p+e[2]]],pbr((.06,.05,.045),.9))
 for i in range(5):                                                                           # roots
  a=i*1.26+rg.random();q=arr([cos(a),0,sin(a)]);tri(_tube([pos+Y*h*.05+q*w*.6,pos+q*w*2.0+Y*w*.25,pos+q*w*(3.2+rg.random())-Y*w*.6],[w*.55,w*.38,w*.08],5,cap=False),pbr(bk*.85,.88))
 if kind=='pine':
  lf=np.asarray(leaf or (.055,.15,.085),float)*(.8+.4*rg.random());n=int(5+h*.55)
  for i in range(n):
   s=i/(n-1);y=.20+.80*s;c0=pos+lean*y+Y*h*y;R0=h*(.235*(1-s)**.85+.018);k=9;a=np.arange(k)*2*pi/k+rg.random()*6;rr=R0*(.72+.5*rg.random(k));top=c0+Y*h*(.15*(1-s*.45))
   e=c0+np.stack([np.cos(a)*rr,-R0*(.28+.22*rg.random(k)),np.sin(a)*rr],1);m=c0+np.stack([np.cos(a+pi/k),0*a,np.sin(a+pi/k)],1)*R0*.55*[1,0,1]-Y*R0*.03;e2=np.roll(e,-1,0);t_=np.broadcast_to(top,e.shape);i_=np.broadcast_to(c0+Y*R0*.10,e.shape)
   T=np.concatenate([np.stack([t_,m,e],1),np.stack([t_,e2,m],1),np.stack([i_,e,m],1),np.stack([i_,m,e2],1)]);tri(T,pbr(_vary(lf*(.85+.35*s),len(T),rg,.16),.7,sway=True))
 else:
  tips=[]
  for i in range(7 if kind=='oak' else 6):                                                     # branches that fork once
   s=.45+.55*(i+rg.random()*.6)/7;p=pos+(path[-1]-pos)*s;a=i*2.4+rg.random();q=unit(arr([cos(a),.55+.5*rg.random(),sin(a)]));l=h*(.30-.10*s)*(.8+.4*rg.random());m=p+q*l*.5+Y*l*.05;e=p+q*l+Y*l*.18;w1=w*(.62-.3*s)
   tri(_tube([p-q*w*.3,m,e],[w1,w1*.6,w1*.22],6),pbr(_vary(bk,1,rg,.15),.86))
   for j in (-1,1):e2=m+unit(q+.75*j*np.cross(q,Y)+Y*.25)*l*.55;tri(_tube([m,(m+e2)/2+Y*l*.04,e2],[w1*.5,w1*.3,w1*.08],5),pbr(_vary(bk,1,rg,.15),.86));tips.append(e2)
   tips.append(e)
  if kind!='dead':
   lf=np.asarray(leaf or ((.30,.36,.08) if kind=='birch' else LEAF),float)*(.85+.3*rg.random());tips.append(path[-1]+Y*h*.12)
   for i,p in enumerate(tips):
    v,f=_BALL[2];S=h*(.075+.055*rg.random())*(1.25 if kind=='oak' else .9);q=push(v*[1.15,.78,1.15],.26,.55,seed+i)*S+p;T=q[f];n=_normal(T);tri(T,pbr(_vary(lf*(.9+.22*rg.random()),len(T),rg,.15)*(1+.18*n[:,1:2]),.68,sway=True))
def bush(pos,size=.5,seed=0,leaf=LEAF,berries=None):
 rg=np.random.default_rng([seed,14]);v,f=_BALL[2]
 for i in range(4):
  p=arr(pos,float)+(rg.random(3)-.5)*[size*1.3,0,size*1.3]+Y*size*(.35+.2*rg.random());T=(push(v*[1,.8,1],.4,.45,seed+i)*size*(.42+.25*rg.random())+p)[f];tri(T,pbr(_vary(leaf,len(T),rg,.24),.7))
  if berries is not None:
   for t in T[rg.integers(0,len(T),7)]:tri(_BALL[1][0][_BALL[1][1]]*.022+t.mean(0),pbr(berries,.3))
def grass(ground,n=3000,area=(-8,8,-10,5),height=(.08,.32),colour=(.20,.30,.07),keep=None,seed=0,flowers=None):
 """tufts of blades, thicker where the noise wants it. keep(x,z) -> 0..1 how likely grass stands there. It sways by itself"""
 rg=np.random.default_rng([seed,15]);x=area[0]+(area[1]-area[0])*rg.random(n);z=area[2]+(area[3]-area[2])*rg.random(n);k=np.clip((noise(np.stack([x*.7,0*x,z*.7],1),seed)-.32)*3,0,1)
 if keep:k=k*np.vectorize(keep,otypes=[float])(x,z)
 q=rg.random(n)<k;x,z=x[q],z[q];n=len(x)
 if not n:return
 b=np.stack([x,np.vectorize(ground,otypes=[float])(x,z)-.03,z],1);h=(height[0]+(height[1]-height[0])*rg.random(n)**1.6)*(.6+.8*noise(b*.9,seed+2));B_=6;a=rg.random((n,B_))*2*pi;u=np.stack([np.cos(a),0*a,np.sin(a)],-1)
 p=b[:,None]+u*(.02+.11*rg.random((n,B_,1)));hh=(h[:,None]*(.55+.65*rg.random((n,B_))))[...,None];tip=p+hh*(Y+u*.5);m=(tip+p)/2+hh*Y*.12;l=np.cross(Y,u)*.017*(1+rg.random((n,B_,1)))
 c=(np.asarray(colour)*(.65+.7*rg.random((n,1)))*(1+[.5,.1,0]*noise(b*.4,seed+6)[:,None]))[:,None]*np.ones((1,B_,1));T=np.stack([np.stack([p-l,p+l,m+l],2),np.stack([p-l,m+l,m-l],2),np.stack([m-l,m+l,tip],2)],2);C_=np.stack([c*.75,c,c*1.25],2);tri(T.reshape(-1,3,3),pbr(C_.reshape(-1,3),.6,sway=True))
 if flowers is not None:
  for i in range(0,n,19):ring(b[i]+Y*(h[i]*1.15+.03),[.03,.035,.03],pbr(flowers[(i//19)%len(flowers)],.7),5,1.3)
def fern(pos,size=.5,seed=0,leaf=(.12,.26,.07)):
 rg=np.random.default_rng([seed,16]);pos=arr(pos,float);T=[]
 for i in range(9):
  a=i*.7+rg.random()*.4;q=arr([cos(a),0,sin(a)]);s=np.cross(Y,q);u=np.linspace(0,1,9);l=size*(.8+.4*rg.random());P=pos+q*(u*l)[:,None]+Y*(l*(1.15*u-1.05*u*u))[:,None]
  for j in range(8):
   w=l*.24*sin(pi*(u[j]*.82+.14))
   for g in (-1,1):T.append([P[j],P[j+1],P[j]+g*s*w+q*w*.45-Y*w*.25])
 T=arr(T);tri(T,pbr(_vary(leaf,len(T),rg,.25),.6,sway=True))
def log(pos,length=2.,radius=.16,angle=0.,seed=0,moss=.6):
 """a fallen trunk"""
 rg=np.random.default_rng([seed,17]);d=arr([cos(angle),0,sin(angle)]);u=np.linspace(-.5,.5,8);P=arr(pos,float)+d*(u*length)[:,None]+Y*radius*.85+.05*length*np.stack([0*u,fbm(np.stack([u*2+seed,u*0,u*0],1))*.4,0*u],1);T=_tube(P,radius*(1-.2*(u+.5)),9,wob=.13,rg=rg)
 c,k=_moss(T,_vary(BARK,len(T),rg,.25),seed,much=moss,size=.3);n=_normal(T);e=np.abs(n@d)>.9;c[e]=arr([.36,.25,.14])*(.85+.3*rg.random((e.sum(),1)));tri(T,pbr(c,.85));tri(_tube([P[3]+Y*radius*.6,P[3]+Y*radius*2.+d*radius],[radius*.3,radius*.15],6),pbr(BARK,.86))
def mushroom(pos,size=.2,seed=0,cap=(.50,.10,.06),shine=0.,spots=True):
 """shine > 0: the cap glows by itself (put a lamp() near a big group)"""
 rg=np.random.default_rng([seed,18]);pos=arr(pos,float);s=size;top=pos+Y*s+(rg.random(3)-.5)*[s*.4,0,s*.4];tri(_tube([pos-Y*s*.1,(pos+top)/2,top],[s*.16,s*.11,s*.10],7),pbr((.62,.55,.43),.75) if not shine else glow(arr([.62,.55,.43])*.5+arr(cap)*.3,max(.25,shine*.3)))
 a=np.arange(10)*2*pi/9;R=[(.02,.40),(.26,.35),(.44,.18),(.52,-.02),(.46,-.09),(.12,.02)];P=arr([[top+s*arr([cos(q)*x*(1+.08*sin(3*q+seed)),y,sin(q)*x]) for q in a] for x,y in R]);T=_grid(P)[:,::-1];under=np.repeat(np.tile(np.arange(5)>=4,1)[:,None],9,1).ravel();under=np.r_[under,under]
 c=_vary(cap,len(T),rg,.15)
 c[under]=arr([.66,.58,.45]) if not shine else np.asarray(cap)*1.0;tri(T,glow(c,shine*(1+.6*under)) if shine else pbr(c,.38+.3*under))
 for i in range(9 if spots else 0):
  a=i*2.4+rg.random();x=.06+.38*sqrt(i/9);y=np.interp(x,[.02,.26,.44,.52],[.40,.35,.18,-.02]);n_=unit(arr([cos(a)*x,.30,sin(a)*x]));x1=unit(np.cross(n_,[.3,.2,.9]));y1=np.cross(n_,x1);p=top+s*arr([cos(a)*x*.99,y,sin(a)*x*.99]);w=s*(.035+.04*rg.random());e=arr([p+w*(cos(k*pi/3)*x1+sin(k*pi/3)*y1) for k in range(7)])
  col=arr([.82,.77,.66]);col=glow(arr(cap)*.4+col*.6,shine*1.3) if shine else pbr(col,.7);tri([[p+n_*w*.55,e[k],e[k+1]] for k in range(6)],col)
def crystal(pos,size=.6,seed=0,colour=(.25,.70,.95),shine=0.,n=6):
 rg=np.random.default_rng([seed,19]);pos=arr(pos,float)
 for i in range(n):
  a=i*2.4+rg.random();t=(0 if i==0 else .25+.45*rg.random());d=unit(arr([cos(a)*t,1,sin(a)*t]));l=size*(1 if i==0 else .35+.4*rg.random());w=l*.15;P=pos+d*0+arr([cos(a),0,sin(a)])*size*.12*(i>0);T=_tube([P-d*l*.1,P+d*l*.72,P+d*l],[w,w*1.1,w*.02],6);n_=_normal(T)
  c=_vary(colour,len(T),rg,.2)*(.7+.5*np.abs(n_@unit(arr([.4,.5,.75]))))[:,None];tri(T,glow(c,shine) if shine else pbr(c,.08))
# ---- stonework
def _block(c,s,M,rg,colour,seed,moss,chip=.10):
 """one hewn stone: a box with worn corners"""
 v=arr([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)],float);k=2;P=[]
 for ax in range(3):
  for sg in (-1,1):
   u=np.linspace(-1,1,k+1);A_,B_=np.meshgrid(u,u);q=np.zeros((k+1,k+1,3));q[...,ax]=sg;q[...,(ax+1)%3]=A_*sg;q[...,(ax+2)%3]=B_;P.append(_grid(q)[:,::-1])
 T=np.concatenate(P);r_=np.sort(np.abs(T),-1);wear=1-chip*np.where(r_[...,1]>.99,.55+.9*noise(T*3.1+seed*1.7,seed),0)[...,None];T=T*wear;T=T*np.asarray(s)/2;T=T+.012*(noise(T*9+seed,seed)[...,None]-.5);T=T@M.T+c
 col,k=_moss(T,_vary(np.asarray(colour)*(.82+.36*rg.random()),len(T),rg,.07),seed,much=moss,size=.35);tri(T,pbr(col,.74+.18*k))
def wall(a,b,height=1.6,thick=.38,seed=0,colour=STONE,broken=.6,moss=.45,course=.27):
 """a wall of hewn stones from a to b. broken 0 = whole, 1 = mostly fallen: the top edge follows noise"""
 rg=np.random.default_rng([seed,20]);a=arr(a,float);b=arr(b,float);d=b-a;d[1]=0;L=np.linalg.norm(d);d=d/L;M=arr([d,Y,np.cross(d,Y)]).T;j=0
 for y in np.arange(0,height,course):
  x=-(.25 if j%2 else 0.);j+=1
  while x<L-.05:
   w=course*(1.3+1.1*rg.random());x0,x1=max(0,x),min(L,x+w);x+=w
   if x1-x0<.08:continue
   m=(x0+x1)/2;top=height*(1-broken*min(1.,1.5*noise([m*.8+seed,3.1,0],seed)))
   if y>top:continue
   _block(a+d*m+Y*(y+course/2),(x1-x0-.012,course-.01,thick*(.93+.12*rg.random())),M@Rotation.from_euler('y',.03*rg.normal()).as_matrix(),rg,colour,seed*97+j*31+int(m*50),moss*(1.4 if y+course>top else .5))
def column(pos,height=3.,radius=.26,seed=0,colour=(.38,.37,.34),broken=False,moss=.4):
 """a grooved column on a square foot"""
 rg=np.random.default_rng([seed,21]);pos=arr(pos,float);_block(pos+Y*.09,(radius*3.,.20,radius*3.),np.eye(3),rg,colour,seed,moss);_block(pos+Y*.25,(radius*2.5,.13,radius*2.5),np.eye(3),rg,colour,seed+1,moss);k=20;n=max(2,int(height/.5));y0=.31
 for i in range(n):                                                                           # drums
  h=(height-y0-(0 if broken else .25))/n;y=pos[1]+y0+i*h;a=np.arange(k+1)*2*pi/k+.02*rg.normal();s=radius*(1-.12*i/n);off=(rg.random(3)-.5)*[.02,0,.02];R=[]
  for v,q in ((0,.95),(.05,1),(.5,1),(.95,1),(1,.95)):
   yy=np.full(k+1,y+h*v)
   if broken and i==n-1:yy=y+h*v*(.25+.75*noise(np.stack([np.cos(a)*1.4+seed,0*a,np.sin(a)*1.4],1),seed))
   rr=s*q*(1-.07*(np.arange(k+1)%2));R.append(np.stack([pos[0]+off[0]+np.cos(a)*rr,yy,pos[2]+off[2]+np.sin(a)*rr],1))
  R=arr(R);R[:,-1]=R[:,0];c0=arr([pos[0],R[-1][:,1].mean(),pos[2]]);T=np.concatenate([_grid(R)[:,::-1],np.stack([np.broadcast_to(c0,R[-1][1:].shape),R[-1][1:],R[-1][:-1]],1)]);c,m=_moss(T,_vary(np.asarray(colour)*(.9+.2*rg.random()),len(T),rg,.08),seed+i,much=moss);tri(T,pbr(c,.72+.2*m))
 if not broken:_block(pos+Y*(height-.19),(radius*2.3,.14,radius*2.3),np.eye(3),rg,colour,seed+2,moss);_block(pos+Y*(height-.05),(radius*3.,.16,radius*3.),np.eye(3),rg,colour,seed+3,moss)
def arch(pos,width=2.,height=2.8,angle=0.,seed=0,colour=STONE,thick=.45,broken=0.,moss=.45):
 """stone gateway, opening `width`, standing across the way (angle 0 = opening looks to +z). broken 0-1 takes stones out of the crown"""
 rg=np.random.default_rng([seed,22]);pos=arr(pos,float);R0=Rotation.from_euler('y',angle).as_matrix();w=width/2;sp=height-w;b=.42
 for s in (-1,1):
  for i in range(int(sp/.36)):_block(pos+R0@arr([s*(w+b/2),(i+.5)*sp/int(sp/.36),0]),(b*(1+.12*rg.random()),sp/int(sp/.36)-.012,thick*(1+.08*rg.random())),R0,rg,colour,seed*7+i*2+s,moss)
 n=max(7,int(pi*w/.34)|1)
 for i in range(n):
  a=pi*(i+.5)/n
  if broken and i>=n*(1-broken):continue
  M=R0@Rotation.from_euler('z',a-pi/2).as_matrix();_block(pos+R0@arr([cos(a)*(w+b/2),sp+sin(a)*(w+b/2),0]),(pi*(w+b/2)/n*.99,b*(1.2 if i==n//2 else 1),thick*(1.1 if i==n//2 else 1)),M,rg,colour,seed*7+100+i,moss)
def slabs(area,y=0.,size=.8,seed=0,colour=(.30,.295,.28),ground=None,gone=.15,moss=.4,rough=None):
 """old paving, area=(x0,x1,z0,z1). Some slabs are missing or tilted. Its top is y+.03 (or ground+.03): use that for feet"""
 rg=np.random.default_rng([seed,23]);j=0
 for z in np.arange(area[2],area[3],size):
  x=area[0]-(size*.4 if j%2 else 0);j+=1
  while x<area[1]:
   w=size*(.8+.7*rg.random());m=(x+w/2,z+size/2);x+=w;edge=min(m[0]-area[0],area[1]-m[0],m[1]-area[2],area[3]-m[1])
   if rg.random()<gone*(2.2 if edge<size else .6):continue
   _block(arr([m[0],(ground(*m) if ground else y)-.03,m[1]]),(w-.03,.12,size-.03),Rotation.from_euler('xyz',rg.normal(size=3)*[.012,.02,.012]).as_matrix(),rg,colour,seed*13+int(x*91)+j*17,moss*.7,.05)
def steps(pos,width=1.6,n=4,rise=.17,tread=.34,angle=0.,seed=0,colour=STONE,moss=.35):
 """stairs going up away from the viewer (angle 0 = towards -z)"""
 rg=np.random.default_rng([seed,24]);R0=Rotation.from_euler('y',angle).as_matrix()
 for i in range(n):
  for k in (-1,0,1):_block(arr(pos,float)+R0@arr([k*width/3,(i+.5)*rise-.02*(i==0),-(i+.5)*tread-.1]),(width/3-.012,rise,tread+.22),R0,rg,colour,seed*5+i*3+k,moss,.07)
# ---- light
IRON=(.10,.10,.105)
def lantern(pos,height=1.7,colour=(1.,.62,.26),strength=1.,seed=0,post=True,light=True):
 """iron lantern on a crooked wooden post (post=False: only the lantern, pos = its hook). Brings its own lamp"""
 rg=np.random.default_rng([seed,25]);pos=arr(pos,float);iron=pbr(IRON,.45,1)
 if post:
  a=rg.random()*6;d=arr([cos(a),0,abs(sin(a))]);top=pos+Y*height;tri(_tube([pos-Y*.2,pos+Y*height*.5+d*.03,top],[.055,.045,.04],7,wob=.12,rg=rg),pbr(BARK,.8));hook=top+d*.30-Y*.02;tri(_tube([top-Y*.10,top-Y*.01+d*.12,hook],[.022,.02,.016],5),pbr(BARK,.8))
 else:hook=pos
 c=hook-Y*.25;limb(hook,hook-Y*.09,.006,iron,1);ring(c+Y*.13,[.085,.07,.085],iron,6,.25);ring(c-Y*.115,[.075,.03,.075],iron,6,1.1);ring(c,[.050,.17,.050],glow(colour,7*min(1.5,strength**.5)),6,.8)
 for i in range(6):q=arr([cos(i*pi/3),0,sin(i*pi/3)])*.071;limb(c-Y*.11+q,c+Y*.10+q,.0055,iron,1)
 if light:lamp(c,colour,1.*strength,flicker=.25,stay=True,size=.1)
 return c
def torch(pos,angle=0.,strength=1.3,light=True):
 """iron torch holder for a wall, returns the place of the flame: use particles.fire(t,place,.35) there"""
 d=arr([sin(angle),0,cos(angle)]);pos=arr(pos,float);iron=pbr(IRON,.45,1);tip=pos+d*.20+Y*.22;limb(pos,pos+d*.12-Y*.01,.016,iron,1);limb(pos+d*.10-Y*.12,tip,.022,pbr(BARK,.8),1.3);ring(tip,[.045,.07,.045],iron,7,1.25)
 if light:lamp(tip+Y*.14,(1.,.52,.18),strength,flicker=1.,stay=True)
 return tip+Y*.04
def firewood(pos,size=.5,seed=0,stones=True):
 """logs and a ring of stones. The fire itself: particles.campfire(t,pos)"""
 rg=np.random.default_rng([seed,26]);pos=arr(pos,float)
 for i in range(6):a=i*pi/3+.2*rg.random();q=arr([cos(a),0,sin(a)]);tri(_tube([pos+q*size*.62+Y*.03,pos+q*size*.05+Y*size*.42],[size*.085,size*.065],6),pbr(arr(BARK)*.5,.9))
 for i in range(10 if stones else 0):a=i*pi/5+.1*rg.random();rock(pos+arr([cos(a),-.02,sin(a)])*size*.98,size*(.16+.07*rg.random()),seed*11+i,moss=0,colour=(.2,.19,.18))
 for i in range(9):q=(rg.random(3)-.5)*[size,0,size];ring(pos+q*.7+Y*.02,[.035,.03,.035],glow((1.,.25,.05),2.),5,.6,i)
def scatter(n,area,fn,keep=None,seed=0,ground=None):
 """n places inside area=(x0,x1,z0,z1); fn(pos,i,rnd) draws one there. keep(x,z) -> True where it may stand"""
 rg=np.random.default_rng([seed,27])
 for i in range(n):
  x=area[0]+(area[1]-area[0])*rg.random();z=area[2]+(area[3]-area[2])*rg.random();q=rg.random()
  if keep is None or keep(x,z):fn(arr([x,ground(x,z) if ground else 0.,z]),i,q)
if __name__=='__main__':
 size(1600,900);faces.clear();look('meadow',reach=9.,shafts=0.,centre=(0,1,-1));g=hills(.15,flat=9.);terrain(g,x=(-14,14),z=(-14,8))
 for i,k in enumerate(('pine','oak','birch','dead')):tree([-6.2+4.1*i,0,-5.5],(6.,5.,5.4,4.6)[i],k,seed=i+2)
 for i in range(4):rock([-6+1.15*i,0,-1.4],(.25,.4,.55,.7)[i],i)
 cliff([9.5,0,-7.5],[4.5,0,-9.],3.2);bush([-1.2,0,-1.3],.6,1,berries=(.6,.05,.06));fern([.2,0,-1.2],.6);log([1.9,0,-1.6],1.8,.2,.3)
 for i in range(4):mushroom([-5.6+.42*i,0,1.2+.2*(i%2)],.18+.09*i,i)
 for i in range(4):mushroom([-3.6+.42*i,0,1.2+.2*(i%2)],.18+.09*i,i+9,cap=(.12,.75,.65),shine=1.6)
 crystal([-1.3,0,1.2],.7,1);crystal([-.2,0,1.2],.7,2,colour=(.65,.22,.95),shine=1.8)
 wall([3.6,0,-1.6],[6.4,0,-1.9],1.7,seed=3);column([3.2,0,.6],2.2,seed=1,broken=True);column([4.4,0,.4],2.4,seed=2);arch([6.4,0,.5],1.2,2.3,-.3,seed=1);steps([1.9,0,1.5],1.2,4);lantern([.9,0,.4],1.5,seed=2);firewood([.6,0,2.2],.35);grass(g,2600,(-9,9,-9,5),keep=lambda x,z:.8 if z<-2.3 else .12)
 print('triangles',sum(len(e) for e in extras)+len(faces));stage();shoot(1.,[0,2.6,10.5],[.1,1.35,0],1.12).save('build.jpg',quality=95)
