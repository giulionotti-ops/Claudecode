"""ROWAN in his spiked fur-and-iron armour, with the slab greatsword.

 python rowan_armor.py sheet  -> rowan_armor.jpg      python rowan_armor.py glb -> rowan-armored.glb (rigged, idle + walk) and slab-sword.glb
In code:  import rowan_armor as R;  W=R.stand(t) or R.walk(c);  parts=R.dress(W, sword='hand'|'beside'|None)   -> V,N,C,K
"""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from armor import *
from sword import build_sword
from scipy.spatial.transform import Rotation as R
A=build();V0,N0,C0,J0,W0,K0=A;SWORD=build_sword()
CL=np.where((K0==CLO)&(V0[:,1]<1.30))[0]                               # the skirt
_,CID=np.unique(np.round(V0[CL]*2e4).astype('i4'),axis=0,return_inverse=True);CID=CID.ravel();_n=CID.max()+1
_cp=np.zeros((_n,3));_cp[CID]=V0[CL];_nb=cKDTree(_cp).query(_cp,k=14)[1]
_out=unit(np.stack([_cp[:,0],0*_cp[:,0],_cp[:,2]+.02],1))
def _clear(v,W):
 """skirt: push outwards past thighs, knees and shins"""
 pel=W[ix('pelvis')][:3,:3]@np.linalg.inv(BODY.T[ix('pelvis')][:3,:3]);p=np.zeros((_n,3));p[CID]=v[CL];o=_out@pel.T;t=np.zeros(_n)
 for s in 'lr':
  h,k,a=[W[ix(n+s)][:3,3] for n in ('thigh_','calf_','foot_')];kd=W[ix('calf_'+s)][:3,:3]@np.linalg.inv(BODY.T[ix('calf_'+s)][:3,:3])
  for A_,B_,ra,rb in ((h,k,.166,.168),(k,a,.168,.120)):
   d=B_-A_;L=np.linalg.norm(d);d=d/L;q=p-A_-kd[:,2]*(.0 if A_ is h else -.02);u=(q@d)/L;r=np.interp(u,[-.02,.12,1,1.03],[0,ra,rb,0])
   qp=q-(q@d)[:,None]*d;op=o-(o@d)[:,None]*d;a2=(op**2).sum(1)+1e-6;b=(qp*op).sum(1);c=(qp**2).sum(1)-r*r;D=b*b-a2*c;ok=(D>0)&(r>0)&(a2>.12)
   t=np.maximum(t,np.where(ok,np.clip((-b+np.sqrt(np.maximum(D,0)))/a2,0,.34),0))
 w=t.copy()
 for _ in range(10):w=np.maximum(w[_nb].mean(1),t*.98)
 for _ in range(3):w=w[_nb].mean(1)
 p=p+o*w[:,None];v[CL]=p[CID];return v
def _smooth_normals(v):
 T=np.arange(len(CL)).reshape(-1,3);q=v[CL][T];f=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);f=np.repeat(f,3,0);return f
HAND=1.2;HEAD=.85                            # heavy gauntlets
def bighands(W):
 W=W.copy()
 for s in 'lr':
  h=ix('hand_'+s);D=W[h]@np.diag([HAND]*3+[1.])@np.linalg.inv(W[h])
  for j in BODY.subtree(h):W[j]=D@W[j]
 h=ix('Head');D=W[h]@np.diag([HEAD]*3+[1.])@np.linalg.inv(W[h])
 for j in BODY.subtree(h):W[j]=D@W[j]
 return W
def dress(W,sword=None,hand='r'):
 W=bighands(W);M=W@BODY.ibm;Q=np.zeros((len(V0),3,4))
 for k in range(4):Q+=M[J0[:,k],:3]*W0[:,k,None,None]
 v=np.einsum('nij,nj->ni',Q[:,:,:3],V0)+Q[:,:,3];n=unit(np.einsum('nij,nj->ni',Q[:,:,:3],N0));v=_clear(v,W)
 # cloth normals follow the pushed shape (faces of the sheet's two sides stay apart by their old facing)
 f=unit(_smooth_normals(v));old=n[CL];sg=np.sign((f*old).sum(1));f=f*np.where(sg==0,1,sg)[:,None];key=CID*2+((old*(_out[CID])).sum(1)>0);m=np.zeros((key.max()+1,3));np.add.at(m,key,f);n[CL]=unit(m[key])
 P=[v,n,C0,K0]
 if sword:
  sv,sn,sc,sk=SWORD
  if sword=='beside':B=np.eye(3);o=arr([.98,1.905,.02])
  else:
   h=W[ix('hand_'+hand)];i,q=[W[ix(f'{f}_01_{hand}')][:3,3] for f in ('index','pinky')];m=W[ix('middle_02_'+hand)][:3,3];ax=unit(i-q);out=unit(np.cross(ax,m-h[:3,3]))
   # the grip runs little finger -> index finger; the curved, chipped cutting edge (+x) follows the knuckles, so it faces down
   kn=(i+q)/2-h[:3,3];kn=unit(kn-ax*(kn@ax));B=np.stack([kn,-ax,np.cross(kn,-ax)],1);o=GRIP(W,hand)
  P=[np.concatenate([a,b]) for a,b in zip(P,(sv@B.T+o,sn@B.T,sc,sk))]
 return P
def GRIP(W,s):
 """middle of the closed fist"""
 return np.mean([W[ix(f'{f}_0{k}_{s}')][:3,3] for f in ('index','middle','ring','pinky') for k in (1,2,3)]+[W[ix(f'{f}_leaf_{s}' if f'{f}_leaf_{s}' in BODY.names else f'{f}_03_{s}')][:3,3] for f in ('index','middle','ring','pinky')],0)
def mirror(W):
 o=W.copy();S=np.diag([-1.,1,1]);T=BODY.T
 for i,n in enumerate(BODY.names):
  j=ix(n[:-2]+('_r' if n.endswith('_l') else '_l')) if n[-2:] in('_l','_r') else i
  D=W[j][:3,:3]@np.linalg.inv(T[j][:3,:3]);o[i][:3,:3]=S@D@S@T[i][:3,:3];o[i][:3,3]=S@W[j][:3,3]
 return o
def _bulk(W,deg=9,back=(4,4,-3,-9)):
 """room for the armour: arms off the ribs, chest up"""
 for s,sg in (('l',1),('r',-1)):BODY.rotate(W,ix('upperarm_'+s),R.from_rotvec([0,0,sg*radians(deg)]).as_matrix())
 for j,a in zip(('spine_01','spine_02','neck_01','Head'),back):BODY.rotate(W,ix(j),R.from_rotvec([-radians(a),0,0]).as_matrix())
 return W
def fist(W,s,t=0.):
 """fingers taken from the idle fist"""
 H=BODY.retarget('Idle_Loop',0.);h=ix('hand_'+s);G_=W[h]@np.linalg.inv(H[h])
 for j in BODY.subtree(h):
  if j!=h:W[j]=G_@H[j]
 return W
def floor(W):
 """lowest boot sole on the ground"""
 lo=min((W[ix(b+s)]@BODY.ibm[ix(b+s)]@arr([sg*x,.0,z,1]))[1] for s,sg in (('_l',1),('_r',-1)) for b,x,z in (('foot',.158,-.215),('ball',.158,.29),('ball',.24,.1),('ball',.08,.1)))
 W[:,1,3]-=lo;return W
def stand(t=0.):return floor(_bulk(mirror(BODY.retarget('Idle_Loop',t%libs()[0].length('Idle_Loop')))))
def walk(c):
 L=libs()[0].length('Walk_Loop');W=_bulk(BODY.retarget('Walk_Loop',(c%1.)*L),8)
 for s in 'lr':fist(W,s)
 return floor(W)
def run(c):
 """the run of motion.py. The boots are thicker than the feet: he is lifted by the same amount all the time, so the bounce stays"""
 import motion
 def pose(c):
  W=_bulk(motion.run(BODY,c),8)
  for s in 'lr':fist(W,s)
  return W
 global _lift
 if _lift is None:_lift=max(pose(i/24)[ix('pelvis'),1,3]-floor(pose(i/24))[ix('pelvis'),1,3] for i in range(24))
 W=pose(c);W[:,1,3]-=min(0.,_lift);return W
_lift=None
from qchar import libs
def _frame(P,st,az,**k):return st.shot(*P[:3],P[3],az,**k)
def sheet(path='rowan_armor.jpg'):
 from studio import Studio;from PIL import Image
 st=Studio(760,1080,2);W_=stand();im=Image.new('RGB',(760*4,1080*3));p=dress(W_)
 for i,a in enumerate((0,-40,-90,180)):im.paste(_frame(p,st,a,foc=5.4,target=(0,1.17,0)),(760*i,0))
 for i,(c,a) in enumerate(((.0,-35),(.25,0),(.5,40),(.75,180))):im.paste(_frame(dress(walk(c)),st,a,foc=5.4,target=(0,1.17,0)),(760*i,1080))
 big=Studio(1520,1080,2);im.paste(_frame(dress(W_,'beside'),big,0,foc=5.0,target=(.42,1.17,0)),(0,2160));p=dress(W_,'hand')
 for i,a in enumerate((-25,-70)):im.paste(_frame(p,st,a,foc=3.9,target=(-.15,1.17,.85)),(760*(2+i),2160))
 im.save(os.path.join(HERE,path),quality=92)
def baked_skirt():
 """bind-pose skirt already pushed clear of the legs for the idle, so plain skinning in any app looks right"""
 V=V0.copy()
 for W in [stand(0.)]:
  M=W@BODY.ibm;Q=np.zeros((len(CL),4,4))
  for k in range(4):Q+=M[J0[CL,k]]*W0[CL,k,None,None]
  v=np.zeros_like(V);v[CL]=np.einsum('nij,nj->ni',Q[:,:3,:3],V[CL])+Q[:,:3,3];v=_clear(v,W)
  V[CL]=np.einsum('nij,nj->ni',np.linalg.inv(Q)[:,:3],np.c_[v[CL],np.ones(len(CL))])
 return V
def _write(path,js,blobs):
 import json,struct
 raw=b'';views=[]
 for b in blobs:
  raw+=b'\0'*(-len(raw)%4);views.append(dict(buffer=0,byteOffset=len(raw),byteLength=len(b)));raw+=b
 raw+=b'\0'*(-len(raw)%4);js['bufferViews']=views;js['buffers']=[dict(byteLength=len(raw))]
 j=json.dumps(js,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 open(path,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(raw))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(raw),b'BIN\0')+raw)
def _mesh(acc,V,N,C,K,J=None,Wt=None):
 """one primitive per material, equal corners welded"""
 prims=[]
 for k in range(5):
  m=np.repeat((K.reshape(-1,3)==k).all(1),3)
  if k==0:m=np.repeat(~np.any([(K.reshape(-1,3)==q).all(1) for q in range(1,5)],0),3)
  if not m.any():continue
  col=np.uint8(np.c_[np.clip(C[m],0,1),np.ones(m.sum())]*255+.5);key=np.c_[np.round(V[m]*2e4),np.round(N[m]*60),col[:,:3]].astype('i4')
  _,i,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();t=inv.reshape(-1,3);t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
  a=dict(POSITION=acc(V[m][i],'VEC3',mm=True),NORMAL=acc(unit(N[m][i]),'VEC3'),COLOR_0=acc(col[i],'VEC4',norm=True))
  if J is not None:
   w=Wt[m][i].astype('f8');w/=w.sum(1,keepdims=True);a['JOINTS_0']=acc(np.where(w>0,J[m][i],0).astype('u1'),'VEC4');a['WEIGHTS_0']=acc(w,'VEC4')
  prims.append(dict(attributes=a,indices=acc(t.ravel().astype('u4'),'SCALAR'),material=k))
 return dict(primitives=prims)
def glb(what='armor',path=None):
 blobs=[];A_=[]
 def acc(x,ty,mm=False,norm=False):
  x=np.ascontiguousarray(x);x=x.astype('f4') if x.dtype.kind=='f' else x;blobs.append(x.tobytes());d=dict(bufferView=len(blobs)-1,componentType={'f4':5126,'u1':5121,'u4':5125}[x.dtype.str[1:]],count=len(x),type=ty)
  if norm:d['normalized']=True
  if mm:d['min']=np.atleast_1d(x.min(0)).tolist();d['max']=np.atleast_1d(x.max(0)).tolist()
  A_.append(d);return len(A_)-1
 mats=[dict(name=n,doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=m,roughnessFactor=r)) for n,m,r in (('leather',0.,.75),('steel',.6,.42),('fur',0.,.95),('cloth',0.,.9),('gold',.7,.35))]
 js=dict(asset=dict(version='2.0',generator='Thornfall Rowan'),scene=0,materials=mats,accessors=A_)
 if what=='sword':
  js.update(meshes=[_mesh(acc,*SWORD)],nodes=[dict(name='slab-sword',mesh=0)],scenes=[dict(nodes=[0])]);path=path or 'slab-sword.glb'
 else:
  n=len(BODY.names);par=np.full(n,-1)
  for i in range(n):
   for j in BODY.subtree(i):
    if j!=i and (par[j]<0 or len(BODY.subtree(i))<len(BODY.subtree(par[j]))):par[j]=i
  def local(W):return np.stack([W[i] if par[i]<0 else np.linalg.inv(W[par[i]])@W[i] for i in range(n)])
  rot=lambda M:R.from_matrix(M[...,:3,:3]).as_quat()
  L=local(stand(0.));q=rot(L);nodes=[dict(name=BODY.names[i],translation=L[i][:3,3].tolist(),rotation=q[i].tolist()) for i in range(n)]
  for i in range(n):
   c=[int(j) for j in np.where(par==i)[0]]
   if c:nodes[i]['children']=c
  for s in 'lr':nodes[ix('hand_'+s)]['scale']=[HAND]*3
  nodes[ix('Head')]['scale']=[HEAD]*3
  roots=[int(i) for i in np.where(par<0)[0]];nodes.append(dict(name='rowan-armored',mesh=0,skin=0))
  an=[]
  for name,fn,T in (('Idle',stand,libs()[0].length('Idle_Loop')),('Walk',lambda t:walk(t/libs()[0].length('Walk_Loop')),libs()[0].length('Walk_Loop'))):
   ts=np.linspace(0,T,int(round(T*30))+1);S=np.stack([local(fn(t if t<T-1e-6 else 0.)) for t in ts]);ta=acc(ts.astype('f4'),'SCALAR',mm=True);ch=[];sm_=[]
   for i in range(n):
    Q=rot(S[:,i])
    for f in range(1,len(Q)):
     if Q[f]@Q[f-1]<0:Q[f]*=-1
    for p,x,ty in (('rotation',Q,'VEC4'),('translation',S[:,i,:3,3],'VEC3')):
     if p=='translation' and np.ptp(x,0).max()<1e-5:x=None if np.abs(S[0,i,:3,3]-L[i][:3,3]).max()<1e-5 else x
     if x is None:continue
     sm_.append(dict(input=ta,output=acc(x,ty)));ch.append(dict(sampler=len(sm_)-1,target=dict(node=i,path=p)))
   an.append(dict(name=name,samplers=sm_,channels=ch))
  js.update(meshes=[_mesh(acc,baked_skirt(),N0,C0,K0,J0,W0)],nodes=nodes,animations=an,scenes=[dict(nodes=roots+[n])],skins=[dict(joints=list(range(n)),inverseBindMatrices=acc(np.stack(BODY.ibm).transpose(0,2,1).reshape(n,16),'MAT4'))]);path=path or 'rowan-armored.glb'
 _write(os.path.join(HERE,path),js,blobs);print(path,'%.1f MB'%(os.path.getsize(os.path.join(HERE,path))/1e6),sum(A_[p['indices']]['count']//3 for p in js['meshes'][0]['primitives']),'triangles')
if __name__=='__main__':
 if sys.argv[1:]==['glb']:glb();glb('sword')
 if sys.argv[1:]==['sheet']:sheet()
