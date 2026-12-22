"""Armour smithing tools for Rowan. A part = (V, N, tri, C) triangle soup in bind space (T-pose metres,
x = his left, y up, z front). Everything is numpy; no Blender, no GPU."""
import numpy as np
from math import pi,sin,cos,radians
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.spatial import cKDTree,Delaunay,ConvexHull
import shapely,shapely.geometry as G
arr=np.array;X,Y,Z=np.eye(3)
def unit(v):v=np.asarray(v,float);return v/np.maximum(1e-9,np.linalg.norm(v,axis=-1,keepdims=True))
_rs=np.random.RandomState(5);_LAT=_rs.rand(32,32,32)
def noise(p,s):
 q=np.asarray(p,float)*s+100.;i=np.floor(q).astype(int);f=q-i;f=f*f*(3-2*f);r=0
 for a in (0,1):
  for b in (0,1):
   for c in (0,1):
    w=(f[...,0] if a else 1-f[...,0])*(f[...,1] if b else 1-f[...,1])*(f[...,2] if c else 1-f[...,2])
    r=r+w*_LAT[(i[...,0]+a)%32,(i[...,1]+b)%32,(i[...,2]+c)%32]
 return r
def sm(x,a,b):u=np.clip((x-a)/(b-a),0,1);return u*u*(3-2*u)
def lerp(a,b,w):return a+(b-a)*np.asarray(w)[...,None]
def bump(x,c,w):return np.exp(-((x-c)/w)**2)
def paint(P,base,wear=.5):
 """brushy metal: broad value patches, bright scuffs, dark pits"""
 n=noise(P,13);m=noise(P*[1,.45,1],48);k=noise(P,120);base=np.asarray(base,float)
 c=base*(.58+.66*n+.26*m)[...,None]
 c=lerp(c,np.minimum(base*2.3+.05,.62),wear*sm(n*.6+m*.4,.60,.74))
 return c*(1-.42*sm(k,.72,.86))[...,None]
def crease(V,tri,C,cosang=.8):
 q=V[tri];fn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);ar=np.linalg.norm(fn,axis=1);ok=ar>1e-10
 q=q[ok];fn=fn[ok]/ar[ok,None];C=C[tri][ok]
 key=np.ascontiguousarray(np.round(q.reshape(-1,3)*2e4).astype('i4')).view('V12').ravel()
 _,idx=np.unique(key,return_inverse=True);idx=idx.ravel();rep=np.repeat(fn,3,0)
 N=np.stack([np.bincount(idx,rep[:,k]) for k in range(3)],1);N/=np.maximum(1e-9,np.linalg.norm(N,axis=1))[:,None]
 s=N[idx];n=np.where(((s*rep).sum(1)>cosang)[:,None],s,rep)
 V=q.reshape(-1,3);return V,n,np.arange(len(V)).reshape(-1,3),C.reshape(-1,3)
def vnorm(V,tri):
 fn=np.cross(V[tri[:,1]]-V[tri[:,0]],V[tri[:,2]]-V[tri[:,0]])
 return unit(np.stack([np.bincount(tri.ravel(),np.repeat(fn[:,k],3),len(V)) for k in range(3)],1))
def ticks(n,e=.03):return np.concatenate([[0,e],np.linspace(e,1-e,n)[1:-1],[1-e,1]])
def quads(nv,nu,wrap=False):
 a=np.arange(nv*nu).reshape(nv,nu);b=np.roll(a,-1,1) if wrap else a[:,1:];a_=a if wrap else a[:,:-1]
 A,B,C,D=a_[:-1],b[:-1],b[1:],a_[1:]
 return np.concatenate([np.stack([A,B,C],-1).reshape(-1,3),np.stack([A,C,D],-1).reshape(-1,3)])
def _solid(V,tri,C,th,inner,edge_col,out=None):
 """give a surface thickness: front, back and rim. out = point the outside faces away from"""
 N=vnorm(V,tri);ref=V-(V.mean(0) if out is None else arr(out,float))
 if (ref*N).sum()<0:tri=tri[:,::-1];N=-N
 k=len(V);I=V-N*(th if np.ndim(th)==0 else np.asarray(th)[:,None])
 e=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]);h=e[:,0].astype(np.int64)*k+e[:,1];r=e[:,1].astype(np.int64)*k+e[:,0]
 b=e[~np.isin(h,r)];m=len(b);o=2*k
 VV=np.concatenate([V,I,V[b[:,0]],V[b[:,1]],I[b[:,0]],I[b[:,1]]])
 rc=np.minimum(C*1.15,.8) if edge_col is None else np.broadcast_to(edge_col,C.shape)
 CC=np.concatenate([C,np.broadcast_to(arr(inner),V.shape),rc[b[:,0]],rc[b[:,1]],rc[b[:,0]]*.7,rc[b[:,1]]*.7])
 i=np.arange(m);a,b_,c,d=o+i,o+m+i,o+2*m+i,o+3*m+i
 T=np.concatenate([tri,tri[:,::-1]+k,np.stack([a,c,b_],1),np.stack([b_,c,d],1)])
 return VV,T,CC
INNER=(.018,.018,.02)
def sheet(P,base,lip=None,th=.006,wrap=False,wear=.5,col=None,inner=INNER,ang=.8,out=None):
 """grid (nv,nu,3) -> thick plate; first/last rows and columns are the worn lip"""
 nv,nu=P.shape[:2];c=paint(P,base,wear) if col is None else np.array(col,float)
 if lip is not None:
  l=arr(lip)*(.55+.8*noise(P,38))[...,None]
  for s in (np.s_[:2],np.s_[-2:]):c[s]=l[s]
  if not wrap:c[:,:2]=l[:,:2];c[:,-2:]=l[:,-2:]
 return crease(*_solid(P.reshape(-1,3),quads(nv,nu,wrap),c.reshape(-1,3),th,inner,None,out),ang)
def cut(outline,f,base,holes=(),th=.005,step=.012,lip=None,lipw=.007,bev=0.,wear=.5,colf=None,inner=INNER,ang=.8,out=None,edge=None,extra=None):
 """any 2D outline with holes -> surface through f(uv, d) -> thick plate. d = distance to the edge; bev lowers the edge"""
 pg=G.Polygon(outline,holes).buffer(0)
 if pg.geom_type!='Polygon':pg=max(pg.geoms,key=lambda g:g.area)
 def ring(g,st):
  out_=[]
  for r in ([g] if g.geom_type=='Polygon' else list(getattr(g,'geoms',[]))):
   if r.is_empty:continue
   for ln in [r.exterior,*r.interiors]:
    c=arr(ln.coords)
    for a,b in zip(c[:-1],c[1:]):
     n=max(1,int(np.ceil(np.linalg.norm(b-a)/st)));out_.append(a+(b-a)*np.arange(n)[:,None]/n)
  return np.concatenate(out_) if out_ else np.zeros((0,2))
 B=ring(pg,step*.6);R=[B]
 if lip is not None or bev:R.append(ring(pg.buffer(-lipw,join_style=2),step*.75))
 x0,y0,x1,y1=pg.bounds;gx,gy=np.meshgrid(np.arange(x0,x1,step),np.arange(y0,y1,step*.87));gx=gx+(np.arange(gx.shape[0])%2)[:,None]*step*.5
 g=np.stack([gx.ravel(),gy.ravel()],1);inn=pg.buffer(-(lipw*1.5 if len(R)>1 else step*.45))
 if not inn.is_empty:g=g[shapely.contains_xy(inn,g[:,0],g[:,1])];R.append(g)
 if extra is not None:
  if len(R)>1:t_=cKDTree(extra).query(R[-1])[0]>step*.6;R[-1]=R[-1][t_]
  R.append(extra[shapely.contains_xy(pg.buffer(-step*.3),extra[:,0],extra[:,1])])
 uv=np.concatenate(R);uv=uv[np.unique(np.round(uv,5),axis=0,return_index=True)[1]]
 t=Delaunay(uv).simplices;cn=uv[t].mean(1);a=uv[t];ar=np.abs(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]))
 t=t[shapely.contains_xy(pg,cn[:,0],cn[:,1])&(ar>1e-9)]
 a=uv[t];s=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])<0;t[s]=t[s][:,::-1]
 d=shapely.distance(pg.boundary,shapely.points(uv));V=np.asarray(f(uv,d),float)
 if bev:V=V-vnorm(V,t)*(bev*(1-sm(d,0,lipw)))[:,None]*np.sign(((V-(V.mean(0) if out is None else arr(out)))*vnorm(V,t)).sum() or 1)
 c=paint(V,base,wear) if colf is None else colf(V,uv,d)
 if lip is not None:c=lerp(c,arr(lip)*(.55+.8*noise(V,38))[:,None],1-sm(d,lipw*.6,lipw*1.05))
 return crease(*_solid(V,t,c,th(uv,d) if callable(th) else th,inner,edge,out),ang)
def merge(L):
 L=list(L);return tuple(np.concatenate([p[i] for p in L]) for i in (0,1))+(np.arange(sum(len(p[0]) for p in L)).reshape(-1,3),np.concatenate([p[3] for p in L]))
def move(p,R=None,o=(0,0,0)):
 v,n,t,c=p
 if R is not None:v=v@R.T;n=unit(n@np.linalg.inv(R))
 return v+arr(o,float),n,t,c
def flip(p):
 v,n,t,c=p;s=arr([-1.,1,1]);return v*s,n*s,t[:,[0,2,1]],c
def rot(ax,deg):
 from scipy.spatial.transform import Rotation as R;return R.from_rotvec(arr(ax,float)*radians(deg)).as_matrix()
def lumps(V,F,col,ang=.75):return crease(arr(V,float),arr(F,int),np.broadcast_to(arr(col,float),(len(V),3)) if np.ndim(col)==1 else col,ang)
def block(sx,sy,sz,col,b=.22):
 V=[];h=arr([sx,sy,sz],float);m=h.min()*b*2
 for ax in range(3):
  for s in (-1,1):
   for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
    p=np.zeros(3);p[ax]=s*h[ax];p[(ax+1)%3]=i*(h[(ax+1)%3]-m);p[(ax+2)%3]=j*(h[(ax+2)%3]-m);V.append(p)
 return hull(V,col,.97)
def hull(V,col,ang=.85):
 V=arr(V,float);H=ConvexHull(V);F=[]
 for s,e in zip(H.simplices,H.equations):
  a,b_,c=V[s];F.append(s if np.cross(b_-a,c-a)@e[:3]>0 else s[::-1])
 return lumps(V,F,col if np.ndim(col)==1 else col,ang)
def tube(path,rad,base,k=8,wear=.4,flat=1.,up=Y,col=None,cap=True):
 """swept tube along a path (n,3); rad scalar or (n,)"""
 path=arr(path,float);n=len(path);t=unit(np.gradient(path,axis=0));rad=np.broadcast_to(rad,(n,))
 s=unit(np.cross(t,np.broadcast_to(up,t.shape)+1e-4));u=np.cross(s,t);a=np.arange(k)*2*pi/k
 P=path[:,None]+rad[:,None,None]*(np.cos(a)[None,:,None]*s[:,None]+flat*np.sin(a)[None,:,None]*u[:,None])
 V=P.reshape(-1,3);T=quads(n,k,True);c=(paint(P,base,wear) if col is None else np.broadcast_to(col,P.shape)).reshape(-1,3)
 if cap:
  m=len(V);V=np.concatenate([V,path[:1],path[-1:]]);c=np.concatenate([c,c[:1],c[-1:]]);i=np.arange(k);j=(i+1)%k
  T=np.concatenate([T,np.stack([j,i,np.full(k,m)],1),np.stack([i+(n-1)*k,j+(n-1)*k,np.full(k,m+1)],1)])
 N=vnorm(V,T)
 if ((V[:n*k]-np.repeat(path,k,0))*N[:n*k]).sum()<0:T=T[:,::-1]
 return crease(V,T,c,.7)
def horn(a,b,r,base,bend=(0,0,0),k=7,n=9,tip=None,tipw=.55):
 """curved iron spike from a to b, base radius r; tip = colour of the last part"""
 a=arr(a,float);b=arr(b,float);t=np.linspace(0,1,n)[:,None];p=a+(b-a)*t+arr(bend,float)*4*t*(1-t)
 rad=r*(1-t[:,0])+.0008;ax=unit(b-a);up=Y if abs(ax[1])<.85 else Z
 d=unit(np.gradient(p,axis=0));s=unit(np.cross(d,np.broadcast_to(up,d.shape)));u=np.cross(s,d);an=np.arange(k)*2*pi/k
 P=p[:,None]+rad[:,None,None]*(np.cos(an)[None,:,None]*s[:,None]+np.sin(an)[None,:,None]*u[:,None])
 c=paint(P,base,.6)*(.75+.7*t)[:,None]
 if tip is not None:c=lerp(c,arr(tip,float)*(.6+.7*noise(P,50))[...,None],np.repeat(sm(t[:,0],tipw,tipw+.22)[:,None],k,1))
 V=P.reshape(-1,3);T=quads(n,k,True);N=vnorm(V,T)
 if ((V-np.repeat(p,k,0))*N).sum()<0:T=T[:,::-1]
 return crease(V,T,c.reshape(-1,3),.72)
def ball(r,col,sq=(1,1,1)):
 u=np.linspace(0,pi,7);v=np.arange(9)*2*pi/9;P=np.stack([np.sin(u)[:,None]*np.cos(v),np.cos(u)[:,None]*np.ones(9),np.sin(u)[:,None]*np.sin(v)],-1)*r*arr(sq)
 T=quads(7,9,True);V=P.reshape(-1,3);N=vnorm(V,T)
 if (V*N).sum()<0:T=T[:,::-1]
 return lumps(V,T,col,.3)
def studs(pts,r,col,nrm=None):return [move(ball(r,col),o=p) for p in pts]

# ---------------------------------------------------------------- fur
def fur(P,N,D,L,Wd,dark,light,tip=None,tipmask=None,seed=0,seg=4,curl=.16,chunk=True,soft=.78):
 """pointed locks: roots P, surface normals N, lie directions D, lengths L, widths Wd. Flat-diamond section, dark root, pale tip"""
 r=np.random.RandomState(seed)
 if chunk:q=r.rand(len(P))<.40;P,N,D,L,Wd=P[q],N[q],D[q],L[q]*.95,Wd[q]*2.1;tipmask=None if tipmask is None else tipmask[q]
 n=len(P);D=unit(D+r.normal(0,.16,(n,3)));N=unit(N)
 side=unit(np.cross(D,N)+r.normal(0,.1,(n,3)));up=np.cross(side,D)
 t=np.linspace(0,1,seg+1);prof=arr([.80,1.,.86,.50,0]) if seg==4 else np.interp(t,[0,.3,.6,1],[.6,1,.75,0])
 sw=r.normal(0,1,n)*curl
 ctr=P[:,None]+D[:,None]*(L[:,None]*t)[...,None]+up[:,None]*(L[:,None]*(.30*np.sin(t*pi*.8)-.22*t**2))[...,None]+side[:,None]*(L*sw)[:,None,None]*(t**2)[None,:,None]
 w=Wd[:,None]*prof
 ring=np.stack([ctr+side[:,None]*w[...,None],ctr+up[:,None]*(w*.34)[...,None],ctr-side[:,None]*w[...,None]],2)
 g=(.80+.30*r.rand(n))[:,None,None,None]
 c=lerp(np.broadcast_to(arr(dark,float),(n,seg+1,3,3)),arr(light,float),np.broadcast_to(sm(t,-.15,.50)[None,:,None],(n,seg+1,3)))*g
 c=c*arr([.93,1.05,.95])[None,None,:,None]
 if tip is not None:
  c=lerp(c,arr(tip,float),np.asarray(tipmask,float)[:,None,None]*sm(t,.5,.8)[None,:,None]*np.ones((1,1,3)))
 k=(seg+1)*3;q=quads(seg+1,3,True);T=(q[None]+np.arange(n)[:,None,None]*k).reshape(-1,3);V=ring.reshape(-1,3)
 N_=vnorm(V,T);o=np.repeat(ctr.reshape(-1,3),3,0)
 if ((V-o)*N_).sum()<0:T=T[:,::-1]
 q=V[T];fn=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1);T=T[fn>1e-10]
 N_=vnorm(V,T);u_=np.repeat(N,k,0);N_=unit(N_*(1-soft)+u_*soft);V2=V[T].reshape(-1,3)      # locks shade as one soft mass; only the outline is jagged
 return V2,N_[T].reshape(-1,3),np.arange(len(V2)).reshape(-1,3),c.reshape(-1,3)[T].reshape(-1,3)

# ---------------------------------------------------------------- fitting to the body
class Section:
 """outer radius of a set of surface points about an axis: r(s, th). cen(s) -> (…,2) centre in the two other axes"""
 def __init__(s,pts,axis,cen,s0,s1,ds=.012,nt=48,smooth=(1.,1.)):
  o=[a for a in (0,1,2) if a!=axis];S=pts[:,axis];m=(S>s0-.03)&(S<s1+.03);p=pts[m];S=S[m];c=cen(S)
  a=p[:,o[0]]-c[...,0];b=p[:,o[1]]-c[...,1];th=np.arctan2(a,b);r=np.hypot(a,b)
  ns=int((s1-s0)/ds)+1;i=np.clip(np.round((S-s0)/ds).astype(int),0,ns-1);j=np.round((th%(2*pi))/(2*pi)*nt).astype(int)%nt
  T=np.zeros((ns,nt));np.maximum.at(T,(i,j),r)
  for _ in range(40):
   e=T==0
   if not e.any():break
   n=np.stack([np.roll(T,1,1),np.roll(T,-1,1),np.vstack([T[:1],T[:-1]]),np.vstack([T[1:],T[-1:]])]);T=np.where(e,n.max(0),T)
  s.T=gaussian_filter(T,smooth,mode=('nearest','wrap'));s.s0,s.ds,s.nt=s0,ds,nt;s.cen=cen;s.axis=axis;s.o=o
 def r(s,S,th):
  S,th=np.broadcast_arrays(S,th);return map_coordinates(s.T,[(S-s.s0)/s.ds,((th%(2*pi))/(2*pi)*s.nt)],order=1,mode='grid-wrap') if 0 else s._r(S,th)
 def _r(s,S,th):
  i=np.clip((S-s.s0)/s.ds,0,s.T.shape[0]-1.001);j=(th%(2*pi))/(2*pi)*s.nt;i0=i.astype(int);j0=j.astype(int);a=i-i0;b=j-j0;T=s.T;n=s.nt
  return (1-a)*((1-b)*T[i0,j0%n]+b*T[i0,(j0+1)%n])+a*((1-b)*T[i0+1,j0%n]+b*T[i0+1,(j0+1)%n])
 def at(s,S,th,off=0.,r=None):
  """point on the body at (s, th) pushed out by off (or at absolute radius r)"""
  S,th=np.broadcast_arrays(np.asarray(S,float),np.asarray(th,float));R=(s._r(S,th) if r is None else r)+off;c=s.cen(S)
  P=np.zeros(S.shape+(3,));P[...,s.axis]=S;P[...,s.o[0]]=c[...,0]+R*np.sin(th);P[...,s.o[1]]=c[...,1]+R*np.cos(th);return P
def loop(pts,C,n,up=None,tol=.012,off=0.,m=120):
 """taut strap: convex hull of the body section through C with normal n -> closed path (m,3) and outward directions"""
 C=arr(C,float);n=unit(n);q=pts[np.abs((pts-C)@n)<tol];e1=unit(np.cross(n,Z if abs(n[2])<.8 else X));e2=np.cross(n,e1)
 a=np.stack([(q-C)@e1,(q-C)@e2],1);h=G.MultiPoint(a).convex_hull.buffer(off+.02).buffer(-.02);c=arr(h.exterior.coords)[:-1]
 ln=G.LinearRing(c);p=arr([ln.interpolate(i/m,normalized=True).coords[0] for i in range(m)])
 for _ in range(2):p=(np.roll(p,1,0)+2*p+np.roll(p,-1,0))/4
 t=np.roll(p,-1,0)-np.roll(p,1,0);o=np.stack([t[:,1],-t[:,0]],1);o/=np.linalg.norm(o,axis=1)[:,None]
 if (o*(p-p.mean(0))).sum()<0:o=-o
 return C+p[:,:1]*e1+p[:,1:]*e2,o[:,:1]*e1+o[:,1:]*e2
def strap(path,outd,n,w,base,lip,th=.007,off=.004,wear=.45,stitch=True):
 """leather strap along a closed loop, width w along n"""
 v=arr([0,.05,.13,.17,.5,.83,.87,.95,1.]);b=arr([0,.004,.0045,.0025,.0045,.0025,.0045,.004,0])
 P=path[None]+(outd*off)[None]+unit(n)*(w*(v-.5))[:,None,None]+outd[None]*b[:,None,None]
 c=paint(P,base,wear);l=arr(lip)*(.5+.9*noise(P,30))[...,None];c[:1]=l[:1];c[-1:]=l[-1:]
 if stitch:c[[3,5]]*=.45
 return sheet(P,base,None,th,wrap=True,col=c,ang=.6)
