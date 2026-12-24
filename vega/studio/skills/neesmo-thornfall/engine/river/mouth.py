"""MOUTH of the dragon: his model is one closed skin, so the jaw is cut loose along the lip line when he loads.
Adds two joints, `jaw` (opens round the corner of the mouth) and `tongue`, plus palate, floor of the mouth, tongue and teeth.
Closed, he looks exactly as before: everything new lies inside the head. Lengths in U (see dragon.py)."""
import numpy as np
LIP=np.array([[.3117,.6143],[.3338,.6131],[.3417,.6108],[.3564,.6083],[.3713,.6061],[.3917,.6050],[.4021,.6038],[.4124,.6016],[.4177,.5993],[.4229,.5954],[.4284,.5909],[.4344,.5879],[.445,.5865]])      # lip line from the corner of the mouth to the nose: z, y
HINGE=np.array([0,.6143,.3117]);TONGUE=np.array([0,.598,.355]);Z0,Z1=.3135,.438;WEB=.396
lip=lambda z:np.interp(z,LIP[:,0],LIP[:,1])
st=lambda x,a,b:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
def share(p):
 """how much a point below the lip line goes with the jaw"""
 y,z=p[...,1],p[...,2];return st(z,.276,.336)*np.maximum(st(z,.340,.360),st(y,.548,.578))
def cut_(P,A,f):
 """split triangles where f changes sign. P (n,3,3), A: what each corner carries (n,3,m) -> pieces, True = below"""
 out=[]
 for t,a in zip(P,A):
  d=f(t)
  for s in (1,-1):
   q=[]
   for i in range(3):
    j=(i+1)%3;di,dj=d[i]*s,d[j]*s
    if di>=0:q.append((t[i],a[i]))
    if (di>0 and dj<0) or (di<0 and dj>0):u=di/(di-dj);q.append((t[i]+(t[j]-t[i])*u,a[i]+(a[j]-a[i])*u))
   for k in range(1,len(q)-1):out.append((np.array([q[0][0],q[k][0],q[k+1][0]]),np.array([q[0][1],q[k][1],q[k+1][1]]),s<0))
 return out
def open_up(d):
 """d: a loaded Dragon, changed in place"""
 U=d.U;n=len(d.names);J,T=n,n+1;hd,nk=d.names.index('head'),d.names.index('neck_10')
 P=d.v.reshape(-1,3,3)/U;C=d.c.reshape(-1,3,3);W=np.zeros((len(d.v),n+2),np.float32);np.add.at(W,(np.arange(len(d.v))[:,None],d.j),d.w);W=W.reshape(-1,3,n+2)
 snout=(P[...,2].max(1)>.255)&(P[...,1].min(1)>.54)&(P[...,1].max(1)<.67);f=lambda p:p[:,1]-lip(p[:,2])
 cz=P[...,2];s=f(P.reshape(-1,3)).reshape(-1,3);cross=snout&(cz.max(1)>Z0)&(s.min(1)<0)&(s.max(1)>0)
 pieces=cut_(P[cross],np.concatenate([W,C],2)[cross],f);keep=~cross
 low=snout&(s.max(1)<=0)&keep                                              # whole triangles below the line
 def give(w,p):k=share(p)[...,None];w=w*(1-k);w[...,J]+=k[...,0];return w
 Wk=W[keep].copy();l=low[keep];Wk[l]=give(Wk[l],P[keep][l])
 pp=np.array([x[0] for x in pieces]);aa=np.array([x[1] for x in pieces]);b=np.array([x[2] for x in pieces]);pw=aa[...,:n+2].copy();pw[b]=give(pw[b],pp[b])
 VP,VW,VC=[P[keep],pp],[Wk,pw],[C[keep],np.repeat(aa[...,n+2:].mean(1,keepdims=True),3,1)]
 # width of the mouth along the cut
 e=np.concatenate([x[0] for x in pieces]);e=e[np.abs(f(e))<1e-7];zend=min(Z1,np.percentile(e[:,2],99.5)-.005);zs=np.linspace(Z0,zend,25);hw=np.interp(zs,(.294,.30,.33,.35,.37,.40,.43),(.060,.058,.049,.043,.037,.026,.013))*.93;wide=lambda z:np.interp(z,zs,hw)
 def add(tri,col,to):                                                      # to: 'head','jaw' or function giving the tongue's share
  tri=np.asarray(tri,float);w=np.zeros((len(tri),3,n+2),np.float32);w[...,hd]=w[...,nk]=.5
  if to!='head':w=give(w,np.stack([tri[...,0],np.minimum(tri[...,1],lip(tri[...,2])),tri[...,2]],-1))
  if to=='tongue':k=st(tri[...,2],TONGUE[2]-.012,TONGUE[2]+.03);w=w*(1-k[...,None]);w[...,T]+=k
  VP.append(tri);VW.append(w);VC.append(np.broadcast_to(np.asarray(col,float).reshape(-1,1,3),(len(tri),3,3)))
 def sheet_(y,xs,z,col,to,up):
  g=np.stack([xs,y,z],-1);a,b_,c,e_=g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1];t=np.concatenate([np.stack([a,b_,c],2).reshape(-1,3,3),np.stack([a,c,e_],2).reshape(-1,3,3)])
  nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1];t[nn*up<0]=t[nn*up<0][:,[0,2,1]];m=t.mean(1);add(t,col(m),to)
 rnd=np.random.default_rng(4);S,Zg=np.meshgrid(np.linspace(-1,1,9),zs)
 flesh=lambda m:(lambda e_,k:(np.array([.50,.15,.16])*(1-e_)+np.array([.72,.36,.34])*e_)*(.62+.38*k)*rnd.uniform(.9,1.1,(len(m),1))*(1-.72*st(np.abs(m[:,0])/np.maximum(wide(m[:,2]),1e-3),.84,.97)[:,None]))(st(np.abs(m[:,0])/np.maximum(wide(m[:,2]),1e-3),.6,1.)[:,None],st(m[:,2],Z0,.36)[:,None])
 X_=S*wide(Zg);ridge=.0012*(np.arange(len(zs))%2)[:,None]
 sheet_(lip(Zg)+(.011*(1-S**2)-ridge*(1-S**2))*st(Zg,Z0,Z0+.026),X_,Zg,flesh,'head',-1);sheet_(lip(Zg)-.007*(1-S**2)*st(Zg,Z0,Z0+.026),X_,Zg,flesh,'jaw',1)
 # gums: from every bit of the cut edge to the palate and to the floor, so no gap shows
 near0=np.abs(f(pp.reshape(-1,3)).reshape(-1,3))<1e-7;pick=b&(near0.sum(1)==2);seg=np.array([t_[m_][:2] for t_,m_ in zip(pp[pick],near0[pick])]);cs=aa[pick][...,n+2:].mean(1);tooth_=(cs.max(1)>.45)&(seg[...,2].mean(1)>.383)       # the big front teeth cross the line: their cut is ivory, not gum
 inn=seg.copy();inn[...,2]=np.clip(seg[...,2],Z0,zend);inn[...,0]=np.sign(seg.mean(1)[:,None,0])*np.minimum(np.abs(seg[...,0]),wide(inn[...,2])*.9);inn[...,1]=lip(inn[...,2])
 for to,up in (('head',-1),('jaw',1)):
  g=inn.copy();g[...,1]-=up*.0012*st(g[...,2],Z0,Z0+.026)*-1;t=np.concatenate([np.stack([seg[:,0],seg[:,1],g[:,1]],1),np.stack([seg[:,0],g[:,1],g[:,0]],1)]);nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1];t[nn*up<0]=t[nn*up<0][:,[0,2,1]];keep_=np.abs(nn)>1e-10;t=t[keep_]
  add(t,np.where(np.r_[tooth_,tooth_][keep_][:,None],cs.max()*np.array([.95,.90,.78]),np.array([.30,.085,.095]))*rnd.uniform(.85,1.1,(len(t),1)),to)
 # cheeks and throat: skin that stretches between the two jaws, top held by the head, bottom by the jaw
 def skin_(e_,col,outer=None):
  for flip in (0,1):
   top=e_[:,::-1] if flip else e_;A=np.stack([top[:,0],top[:,1],top[:,1]],1);B=np.stack([top[:,0],top[:,1],top[:,0]],1)
   for t,jw in ((A,(0,0,1)),(B,(0,1,1))):
    w=np.zeros((len(t),3,n+2),np.float32);w[...,hd]=w[...,nk]=.5;g=give(w.copy(),np.stack([t[...,0],np.minimum(t[...,1],lip(t[...,2])),t[...,2]],-1));m_=np.array(jw,bool);w[:,m_]=g[:,m_];k_=np.broadcast_to(np.array(col,float),(len(t),3)).copy()
    if outer is not None:                                                  # seen from outside it is his own skin: which way does it face once the jaw drops?
     z_=t.copy();z_[:,m_,1]-=.01;o_=np.cross(z_[:,1]-z_[:,0],z_[:,2]-z_[:,0])[:,0]*t[...,0].mean(1)>0;k_[o_]=outer[o_];t=t.copy();t[~o_,:,0]*=.96
    VP.append(t.copy());VW.append(w);VC.append(np.broadcast_to((k_*rnd.uniform(.9,1.06,(len(t),1)))[:,None],(len(t),3,3)))
 # the red web in the corners of the mouth: stretched between the jaws, its front edge a hollow curve
 ns,nv=9,9;sv,vv=np.meshgrid(np.linspace(0,1,ns),np.linspace(0,1,nv),indexing='ij');zw=Z0-.001+(WEB-Z0)*sv*(1-.42*np.sin(np.pi*vv)**.8);xw=.96*np.interp(zw,zs,hw/.93);fold=1-.05*np.sin(np.pi*vv)*(1+np.cos(6*np.pi*sv)*.5)
 for sd in (-1,1):
  g=np.stack([sd*xw*fold,lip(zw),zw],-1);w=np.zeros((ns,nv,n+2),np.float32);w[...,hd]=w[...,nk]=.5;w=w*(1-vv[...,None]);wj=np.zeros_like(w);wj[...,hd]=wj[...,nk]=.5;w+=give(wj,g)*vv[...,None]
  cw=np.stack([.40+.0*sv,.125+.0*sv,.12+.0*sv],-1)*(.62+.38*sv)[...,None];k=np.clip((sv-.74)/.2,0,1)[...,None];cw=cw*(1-k)+np.array([.66,.33,.29])*k          # paler where it is stretched thin
  for tri in (((0,0),(1,0),(1,1)),((0,0),(1,1),(0,1))):
   I,K=np.meshgrid(np.arange(ns-1),np.arange(nv-1),indexing='ij');pk=lambda A:np.stack([A[I+i,K+k] for i,k in tri],2).reshape(-1,3,A.shape[-1]);t,wt,ct=pk(g),pk(w),pk(cw).mean(1)*rnd.uniform(.86,1.10,((ns-1)*(nv-1),1))
   for o in ([0,1,2],[0,2,1]):q_=t[:,o].copy();q_[...,0]*=1 if o[1]==1 else .985;VP.append(q_);VW.append(wt[:,o]);VC.append(np.broadcast_to(ct[:,None],(len(t),3,3)))
 xb=np.linspace(-1,1,9)*wide(Z0);bk=np.stack([xb,0*xb+lip(Z0+.003),0*xb+Z0+.003],1);skin_(np.stack([bk[:-1],bk[1:]],1),(.20,.045,.055))
 # tongue: a tapering body with a groove, tip forked a little
 zt=np.linspace(.320,.414,13);a=np.linspace(0,2*np.pi,9);ZT,A_=np.meshgrid(zt,a,indexing='ij');q=(ZT-.320)/.094;r=.52*wide(ZT)*np.sqrt(np.clip(1-q**5,0,1))*(.75+.25*np.cos(q*2));h=.0052*(1-.55*q)
 g=np.stack([r*np.cos(A_),lip(ZT)-.0045+h*np.sin(A_)-.0022*(np.abs(np.cos(A_))<.3)*(np.sin(A_)>0),ZT],-1);a0,b0,c0,d0=g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1];t=np.concatenate([np.stack([a0,c0,b0],2).reshape(-1,3,3),np.stack([a0,d0,c0],2).reshape(-1,3,3)])
 mid=np.stack([0*t[:,0,0],lip(t.mean(1)[:,2])-.0045,t.mean(1)[:,2]],1);o=(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])*(t.mean(1)-mid)).sum(1)<0;t[o]=t[o][:,[0,2,1]];add(t,np.array([.80,.34,.36])*rnd.uniform(.88,1.08,(len(t),1)),'tongue')
 # teeth: five-sided, a little hooked backwards
 def tooth(z,side,L,up,to):
  x=side*wide(z)*.90;base=np.array([x,lip(z)-up*.0015,z]);r=.0017+.13*L;ang=np.arange(5)*2*np.pi/5+.3;ring=base+np.stack([.8*r*np.cos(ang),0*ang,r*np.sin(ang)],1);kn=base+np.array([-side*.0006,up*L*.55,-.05*L]);r2=ring*.58+(base*.42);r2=r2-base+kn;tip=base+np.array([-side*.0016,up*L,-.26*L]);t=[]
  for i in range(5):k=(i+1)%5;t+=[[ring[i],ring[k],r2[k]],[ring[i],r2[k],r2[i]],[r2[i],r2[k],tip]]
  t=np.array(t);c=(base+tip)/2;o=(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])*(t.mean(1)-c)).sum(1)<0;t[o]=t[o][:,[0,2,1]];add(t,np.array([.93,.89,.78])*rnd.uniform(.86,1.04,(len(t),1)),to)
 for sd in (-1,1):
  for z,L in ((.434,.009),(.427,.012),(.416,.021),(.403,.011),(.392,.013),(.381,.011),(.370,.012),(.359,.010),(.348,.009),(.338,.006)):tooth(z,sd,L,-1,'head')
  for z,L in ((.430,.008),(.4215,.017),(.4095,.012),(.3975,.010),(.3865,.011),(.3755,.009),(.3645,.009),(.3535,.008),(.3425,.006)):tooth(z,sd,L,1,'jaw')
 P,W,C=np.concatenate(VP),np.concatenate(VW).reshape(-1,n+2),np.concatenate(VC);o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1).astype(float)
 d.inner=np.arange(len(P)*3)>=(len(VP[0])+len(VP[1]))*3                    # everything inside the mouth
 d.v=P.reshape(-1,3)*U;d.c=C.reshape(-1,3);d.j=o;d.w=w/w.sum(1)[:,None];d.names=d.names+['jaw','tongue'];d.pivot=np.r_[d.pivot,[HINGE*U],[TONGUE*U]];d.above=d.above+[d.above[hd]|{J},d.above[hd]|{J,T}]
def tuck(d,M):
 """closed, the inside of the mouth is drawn in behind the lips; it comes out within the first few degrees"""
 j,h=d.i['jaw'],d.i['head'];A=M[h,:,:3]+M[d.i['neck_10'],:,:3];q=np.linalg.solve(A/2,M[j,:,:3]);g=np.degrees(np.arctan2(q[2,1],q[1,1]));o=st(abs(g),1.,6.);v=d.v.copy();v[d.inner,0]*=.80+.20*o;z=v[d.inner,2]/d.U;v[d.inner,2]=(z-(1-o)*.012*st(z,.40,.44))*d.U;return v
