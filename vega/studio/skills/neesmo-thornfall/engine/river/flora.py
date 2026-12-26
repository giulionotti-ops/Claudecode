"""PLANTS IN DETAIL, the plants of the Thornfall style: many small facets, dark inside, light tips, mixed colours, wind that comes in gusts.
 pine(pos,height,seed)            boughs of folded, pointed lobes in clear tiers           (build.tree 'pine' draws this)
 leafy(pos,height,kind,seed)      birch / oak: a dark core with real folded leaves on it    (build.tree 'birch', 'oak')
 leafball(pos,(rx,ry,rz),colour)  one ball of leaves: bushes, crowns of hand-made trees
 tufts(ground,eye,keep)           broad creased blades, thick near the camera at `eye` (looking along -Z), thinner far away
 tufts(ground,area=(x0,x1,z0,z1)) the same blades spread evenly, for a camera that goes anywhere          (build.grass draws this)
 spikes(ground,patches)           flower spikes with chunky petals, patches = (x,z,radius,colour,how many)
For a hero meadow: tall tufts over a short thick layer, on a dark ground:
 tufts(ground,EYE,k,much=170);  tufts(ground,EYE,k,much=330,seed=21,Bn=6,tall=(.07,.17))
No pictures and no alpha masks: every jagged edge is real geometry, so each lobe catches light and casts shadow.
Thin blades shimmer when small: draw 9:16 at size(1080,1920) and shrink to 720x1280."""
from base import *
from light import pbr
import build as B
unitv=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def _put(T,C,soft=None,k=.45,rough=.68,w=0.):
 """T (n,3,3) facets, C (n,3,3) colour per corner, soft = round normals mixed in by k"""
 N=unitv(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]))[:,None]*np.ones((1,3,1))
 if soft is not None:N=np.where((N*soft).sum(-1,keepdims=True)<0,-N,N);N=unitv(N*(1-k)+soft*k)
 w=np.broadcast_to(w,T.shape[:2]).reshape(-1) if np.ndim(w) else w
 mesh(T.reshape(-1,3),N.reshape(-1,3),np.arange(len(T)*3).reshape(-1,3),pbr(np.clip(C,.002,.98).reshape(-1,3),rough,w,sway=True))
def _wood(pos,height,kind,seed,leaf=None,bark=None):
 """trunk, bark and branches of build.tree; hands back the leaf shapes instead of drawing them"""
 got=[];old=B.tri;n=[0]
 def grab(T,c,*a,**k):
  T=np.asarray(T,float);q=np.asarray(c,float).reshape(-1,3)[0]
  if (int(q[1]//8))>15:got.append(T)
  else:old(T,c,*a,**k)
 B.tri=grab
 try:B._tree(pos,height,kind,seed,leaf,bark)
 finally:B.tri=old
 return got
NEEDLES=arr([[.036,.128,.074],[.055,.160,.064],[.092,.180,.056],[.036,.112,.088]]);FRESH=arr([.24,.36,.10]);DEAD=arr([.17,.12,.07])
def _tint(pal,leaf):
 """the palette moved to another leaf colour"""
 return pal if leaf is None else np.clip(pal*np.asarray(leaf,float)/pal.mean(0),0,.95)
def pine(pos,height=7,seed=0,pairs=6,leaf=None,bark=None):
 NEEDLE=_tint(NEEDLES,leaf)
 rg=np.random.default_rng([seed,31]);h=height;tiers=_wood(pos,height,'pine',seed,None,bark);TT=[];CC=[];SS=[];own=.85+.35*rg.random();hue=rg.random()
 for i,T in enumerate(tiers):                                                             # the old tier, smaller and dark, is the core
  m=T.mean((0,1));q=m+(T-m)*[.74,.86,.74];_put(q,np.ones((len(q),3,1))*NEEDLE[0]*.50)
 y0,y1=pos[1]+h*.225,pos[1]+h*1.0;n=int(5+h*.72);ax=arr([t.mean((0,1)) for t in tiers])
 for i in range(n):
  s=i/(n-1);y=y0+(y1-y0)*s**.94;c0=arr([np.interp(y,ax[:,1],ax[:,0]),y,np.interp(y,ax[:,1],ax[:,2])]);R=h*(.245*(1-s)**.86+.014)*(.88+.24*rg.random());k=int(7+7*(1-s));a0=rg.random()*6
  for j in range(k):
   a=a0+(j+.55*rg.random())*2*pi/k;o=arr([cos(a),0,sin(a)]);sd=arr([-sin(a),0,cos(a)]);L=R*(.72+.48*rg.random());dr=(.46+.30*rg.random())*(1.1-.5*s);u=np.linspace(0,1,pairs+1)
   P=c0+o*(L*u)[:,None]+Y*(h*.060*(1-.55*s)-L*(.42*u+dr*1.05*u**2-dr*.62*u**3))[:,None]+Y*h*.020*(rg.random()-.5)+sd*(L*.10*(rg.random()-.5)*u*u)[:,None]
   W=L*(.40*np.sin(pi*(.20+.74*u))+.02)*(.85+.3*rg.random());old=s<.16 and rg.random()<0
   mix=np.clip(hue+.55*(rg.random()-.5),0,1);c=(NEEDLE[0]*(1-mix)+NEEDLE[1]*mix) if rg.random()<.75 else NEEDLE[rg.integers(2,4)];c=(DEAD if old else c*1.18)*own*(.80+.45*rg.random())*(.85+.35*s)
   for g in (-1,1):
    x=np.arange(pairs);r0=P[np.maximum(x-1,0)]*.55+P[x]*.45;r1=P[x+1];w=(W[:-1]*(.80+.40*rg.random(pairs)))[:,None]
    tip=(P[x]+r1)/2+g*sd*w+o*w*(.62+.3*rg.random((pairs,1)))-Y*w*(.38+.22*rg.random((pairs,1)));mid=(r0+r1)/2+(tip-(r0+r1)/2)*.45+Y*w*.13
    t=np.stack([np.stack([r0,mid,r1],1),np.stack([r0,tip,mid],1),np.stack([mid,tip,r1],1)],1).reshape(-1,3,3);TT.append(t)
    lt=(.26+.62*u[:-1])[:,None];cr=c*lt;cm=c*(lt*1.35);ct=c*(lt*1.8)+(0 if old else 1)*FRESH*.30*u[1:,None]**2
    CC.append(np.stack([np.stack([cr,cm,cr],1),np.stack([cr,ct,cm],1)*.86,np.stack([cm,ct,cr],1)*1.12],1).reshape(-1,3,3));SS.append(np.broadcast_to(unitv(o*.80+Y*.60+g*sd*.35),t.shape))
   e=P[-1]+o*W.max()*.75-Y*W.max()*.25;b=P[-2];t=arr([[b-sd*W[-2]*.35,e,b+Y*W.max()*.10],[b+Y*W.max()*.10,e,b+sd*W[-2]*.35]]);TT.append(t);CC.append(np.stack([[c,c*1.8+(0 if old else 1)*FRESH*.35,c]]*2));SS.append(np.broadcast_to(unitv(o*.6+Y*.8),t.shape))
 p=arr(tiers[-1]).reshape(-1,3);top=p[p[:,1].argmax()];yl=pos[1]+h*.90;lo=arr([np.interp(yl,ax[:,1],ax[:,0]),yl,np.interp(yl,ax[:,1],ax[:,2])])      # the leader: one slim closed spike to the top
 for a in np.arange(6)*2*pi/6:q=arr([cos(a),0,sin(a)])*h*.017;v=arr([cos(a+pi/3),0,sin(a+pi/3)])*h*.017;TT.append(arr([[lo+q,top,lo+v]]));CC.append(np.stack([[NEEDLE[1]*.7,NEEDLE[1]*1.7,NEEDLE[1]*.7]]));SS.append(np.broadcast_to(unitv(q+Y*.01),(1,3,3)))
 _put(np.concatenate(TT),np.concatenate(CC),np.concatenate(SS),.42);return sum(len(t) for t in TT)
LEAVES=dict(birch=arr([[.33,.43,.08],[.42,.47,.09],[.56,.48,.11],[.25,.37,.08]]),oak=arr([[.18,.35,.07],[.25,.41,.08],[.35,.43,.09],[.13,.28,.07]]))
def cover(T,pal,rg,n=280,own=1.):
 """leaves on a closed ball of facets T, dark inside"""
 m=T.mean((0,1));S=np.linalg.norm(T-m,axis=2).mean();_put(m+(T-m)*.90,np.ones((len(T),3,1))*pal[3]*.62)
 f=rg.integers(0,len(T),n);b=rg.dirichlet((1,1,1),n);p=(T[f]*b[...,None]).sum(1);p=m+(p-m)*(.90+.16*rg.random((n,1)));out=unitv(p-m);tg=np.cross(out,rg.normal(size=(n,3)));d=unitv(unitv(tg)*.55+out*.42-Y*.55);sd=unitv(np.cross(d,out+rg.normal(size=(n,3))*.25));up=np.cross(sd,d);up*=np.sign((up*out).sum(1,keepdims=True)+1e-9)
 l=S*(.24+.16*rg.random((n,1)))*(280/n)**.35;w=l*.36;tip=p+d*l;q=p+d*l*.45;A=q+sd*w-up*w*.25;Z=q-sd*w-up*w*.25;C=q+up*w*.12
 t=np.stack([np.stack([p,A,C],1),np.stack([A,tip,C],1),np.stack([p,C,Z],1),np.stack([C,tip,Z],1)],1).reshape(-1,3,3)
 hi=(.70+.75*np.clip(.5+.5*out[:,1:2],0,1))*np.clip(np.linalg.norm(p-m,axis=1)[:,None]/S,.6,1.15);c=pal[rg.choice(4,n,p=(.42,.28,.10,.20))]*own*hi*(.8+.4*rg.random((n,1)))
 cc=np.stack([np.stack([c*.6,c,c*.9],1),np.stack([c,c*1.25,c],1),np.stack([c*.6,c*.9,c],1)*.82,np.stack([c,c*1.25,c],1)*.82],1).reshape(-1,3,3)
 _put(t,cc,np.repeat(out,4,0)[:,None]*np.ones((1,3,1)),.50);return len(t)
def leafy(pos,height=6,kind='birch',seed=0,n=280,leaf=None,bark=None):
 rg=np.random.default_rng([seed,32]);pal=_tint(LEAVES[kind],leaf);own=.85+.3*rg.random();return sum(cover(T,pal,rg,n,own) for T in _wood(pos,height,kind,seed,None,bark))
def leafball(pos,size,colour=(.17,.27,.07),seed=0,n=120):
 rg=np.random.default_rng([seed,35]);v,f=B._BALL[1 if n<100 else 2];T=(B.push(v,.26,.55,seed)*np.asarray(size,float)+pos)[f];return cover(T,_tint(LEAVES['oak'],colour),rg,n)
GREENS=arr([[.17,.29,.055],[.25,.35,.07],[.33,.38,.09],[.13,.25,.075]]);STRAW=arr([[.50,.41,.16],[.44,.31,.12]])
def _gpts(ground,eye,much,far,seed,keep):
 """places on the hill in view, thick near the eye; clumped by noise"""
 rg=np.random.default_rng([seed,33]);n0=260000;u=rg.random(n0);z=eye[2]-.35-u**1.5*far;d=eye[2]-z;half=1.2+.50*d;x=eye[0]+(2*rg.random(n0)-1)*half
 pdf=1/(far*1.5*np.maximum((d-.35)/far,1e-4)**(1/3))/(2*half);q=np.stack([x,0*x,z],1);cl=B.noise(q*1.9,seed)*.6+B.noise(q*.6,seed+1)*.4
 k=rg.random(n0)<much/(1+(d/3.4)**2)/(pdf*n0)*np.clip(.30+2.1*(cl-.28),.12,1)*keep(x,z);return rg,x[k],z[k],d[k],cl[k]
def _apts(area,much,seed,keep):
 """places spread evenly over area, clumped by noise"""
 rg=np.random.default_rng([seed,33]);n=int(much*(area[1]-area[0])*(area[3]-area[2]));x=area[0]+(area[1]-area[0])*rg.random(n);z=area[2]+(area[3]-area[2])*rg.random(n);q=np.stack([x,0*x,z],1);cl=B.noise(q*1.9,seed)*.6+B.noise(q*.6,seed+1)*.4
 k=rg.random(n)<np.clip(.30+2.1*(cl-.28),.12,1)*keep(x,z);return rg,x[k],z[k],0*x[k],cl[k]
def tufts(ground,eye=None,keep=lambda x,z:1.,much=150,far=21,seed=5,Bn=8,tall=(.15,.40),top=.62,area=None,colour=None):
 """much = tufts per square metre (near the eye, or everywhere in area), Bn = blades in one, keep(x,z) = 0..1 how much grows there"""
 keep=np.vectorize(keep,otypes=[float]);ground=np.vectorize(ground,otypes=[float]);GREEN=_tint(GREENS,colour)
 rg,x,z,d,cl=_apts(area,much,seed,keep) if area is not None else _gpts(ground,eye,much,far,seed,keep)
 if not len(x):return 0
 n=len(x);q=np.stack([x,0*x,z],1);b=np.stack([x,ground(x,z)-.03,z],1);big=np.maximum(1,d/6)**.45
 h=(tall[0]+(tall[1]-tall[0])*rg.random(n)**1.3)*(.55+.9*cl)*(1+.0*d)*(.45+.55*np.clip(keep(x,z),0,1))
 a=rg.random((n,Bn))*2*pi;o=np.stack([np.cos(a),0*a,np.sin(a)],-1);p=b[:,None]+o*(.012+.075*rg.random((n,Bn,1)));H=(h[:,None]*(.50+.75*rg.random((n,Bn))))[...,None];le=o*(.18+.55*rg.random((n,Bn,1)))
 yaw=a+(rg.random((n,Bn))-.5)*1.6;sd=np.stack([-np.sin(yaw),0*yaw,np.cos(yaw)],-1);w=(.011+.013*rg.random((n,Bn,1)))*big[:,None,None]*np.clip(H/.22,.6,1.25)
 m=p+H*(Y*.46+le*.22);tip=p+H*(Y*(1-.25*(le**2).sum(-1,keepdims=True))+le);A,Z=m-sd*w,m+sd*w;C=m+unitv(o)*w*.42+Y*w*.1;r0,r1=p-sd*w*.55,p+sd*w*.55
 T=np.stack([np.stack([r0,A,C],2),np.stack([r0,C,r1],2),np.stack([r1,C,Z],2),np.stack([A,tip,C],2),np.stack([C,tip,Z],2)],2)
 pt=B.noise(q*.45,seed+4);c=GREEN[rg.integers(0,4,n)]*(1-.5*pt[:,None])+.5*pt[:,None]*GREEN[2];c=c[:,None]*(.78+.44*rg.random((n,Bn,1)));dry=rg.random((n,Bn))<(.05+.30*np.clip((B.noise(q*.7,seed+6)-.48)*3,0,1))[:,None]
 c=np.where(dry[...,None],STRAW[rg.integers(0,2,(n,Bn))]*(.8+.4*rg.random((n,Bn,1))),c);R_,M_,T_=c*.13,c*.80,c*1.30
 K=np.stack([np.stack([R_,M_,M_],2),np.stack([R_,M_*.92,R_],2),np.stack([R_,M_,M_],2)*.80,np.stack([M_,T_,M_],2)*1.08,np.stack([M_,T_,M_],2)*.80],2)
 T=T.reshape(-1,3,3);wt=np.maximum(1/15,np.round(15*np.clip((T[...,1]-np.repeat(p[...,1].ravel(),5)[:,None])/top,0,1))/15);so=np.repeat((o*.35+Y).reshape(-1,3),5,0);_put(T,K.reshape(-1,3,3),unitv(so)[:,None]*np.ones((1,3,1)),.40,.6,wt);return n*Bn
def spikes(ground,patches,seed=9,top=.62,tall=.5):
 """patches = (x,z,radius,colour,how many). A leafy foot, a stem, whorls of chunky two-facet petals"""
 rg=np.random.default_rng([seed,34]);TT=[];CC=[];WW=[]
 for cx,cz,r_,col,m in patches:
  for _ in range(m):
   x,z=cx+r_*rg.normal()*.55,cz+r_*rg.normal()*.55;h=tall*(.80+.44*rg.random());b=arr([x,float(ground(x,z))-.02,z]);le=arr([rg.normal(),0,rg.normal()])*.05;p=lambda k:b+Y*h*k+le*k*k;s=unit(arr([1,0,.3]))*.006;g=arr([.15,.24,.07])
   TT+=[[p(0)-s,p(0)+s,p(.5)+s*.8],[p(0)-s,p(.5)+s*.8,p(.5)-s*.8],[p(.5)-s*.8,p(.5)+s*.8,p(1)]];CC+=[[g*.2,g*.2,g],[g*.2,g,g],[g,g,g*1.2]];WW+=[[0,0,.3],[0,.3,.3],[.3,.3,.55]]
   v=(.8+.35*rg.random())
   for i in range(7):
    k=.46+.54*i/6;r=.104*tall*(1.14-(k-.46)/.54)*(.9+.2*rg.random());q=p(k)
    for j in range(5):
     a=i*.63+j*1.2566+.2*rg.random();o=arr([cos(a),0,sin(a)]);e=arr([-sin(a),0,cos(a)]);t=q+o*r+Y*r*.25;M=q+o*r*.55+Y*r*.62;c=arr(col)*v*(.72+.45*rg.random())*(1.12-.35*(k-.46))
     TT+=[[q-Y*r*.2,q+o*r*.5+e*r*.42,M],[q+o*r*.5+e*r*.42,t,M],[q-Y*r*.2,M,q+o*r*.5-e*r*.42],[M,t,q+o*r*.5-e*r*.42]];CC+=[[c*.5,c*.95,c],[c*.95,c*1.15,c],[c*.42,c*.85,c*.8],[c*.85,c,c*.8]];WW+=[[k*.55]*3]*4
 T=arr(TT);_put(T,arr(CC),np.ones_like(T)*Y,.35,.7,np.round(15*arr(WW))/15)
