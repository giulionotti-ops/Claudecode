"""Quaternius characters for clip 1: load a skinned 65-joint glb, retarget Universal Animation Library
clips (world-rotation deltas, same method as Atelier rig/skin.py), skin on CPU (LBS)."""
import json,struct,numpy as np,os
from scipy.spatial.transform import Rotation as R,Slerp
HERE=os.path.dirname(os.path.abspath(__file__))
def _glb(path):
 raw=open(path,'rb').read();n=struct.unpack('<I',raw[12:16])[0];g=json.loads(raw[20:20+n]);b=raw[20+n+8:]
 def read(i,dt=None):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
  t={5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4'}[a['componentType']]
  x=np.frombuffer(b,t,count=a['count']*c,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],c)
  if a.get('normalized') and t!='<f4':x=x/{'u1':255.,'<u2':65535.}[t]
  return x
 return g,read
def _local(n):
 M=np.eye(4);M[:3,:3]=R.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()*np.array(n.get('scale',[1,1,1]));M[:3,3]=n.get('translation',[0,0,0]);return M
class Library:
 def __init__(s,path):
  s.g,s.read=_glb(path);s.names=[n['name'] for n in s.g['nodes']]
  s.par={c:i for i,n in enumerate(s.g['nodes']) for c in n.get('children',[])}
  s.clips={a['name'].split('|')[-1]:a for a in s.g['animations']}
  s.cache={};s.rest=s.world(s.local('A_TPose',0))
 def length(s,clip):
  a=s.clips[clip];return max(float(s.read(a['samplers'][c['sampler']]['input']).max()) for c in a['channels'])
 def _keys(s,clip):
  """the clip's channels, unpacked once and kept in memory"""
  if clip not in s.cache:
   a=s.clips[clip];rot=[];mov=[]
   for c in a['channels']:
    sp=a['samplers'][c['sampler']];T,V=s.read(sp['input'])[:,0].copy(),s.read(sp['output']).astype(float);n=c['target']['node'];p=c['target']['path']
    if p=='rotation':rot.append((n,T,V/np.linalg.norm(V,axis=1)[:,None]))
    elif p=='translation':mov.append((n,T,V))
   s.cache[clip]=rot,mov
  return s.cache[clip]
 def local(s,clip,t):
  N=s.g['nodes'];q=np.array([n.get('rotation',[0,0,0,1]) for n in N],float);M=np.zeros((len(N),4,4));M[:,3,3]=1;M[:,:3,3]=[n.get('translation',[0,0,0]) for n in N]
  rot,mov=s._keys(clip)
  if rot:                                                        # shortest way round between the two keys, every joint at once
   A,B,w=[],[],[]
   for _,T,V in rot:
    tt=min(max(t,T[0]),T[-1]);k=min(max(int(np.searchsorted(T,tt,'right'))-1,0),max(len(T)-2,0));A.append(V[k]);B.append(V[min(k+1,len(V)-1)]);w.append((tt-T[k])/(T[k+1]-T[k]) if len(T)>1 else 0.)
   A,B,w=np.array(A),np.array(B),np.array(w,float)[:,None];d=(A*B).sum(1)[:,None];B=np.where(d<0,-B,B);d=np.minimum(abs(d),1.);h=np.arccos(d);z=np.sin(h);near=z<1e-6;z=np.where(near,1.,z)
   q[[n for n,_,_ in rot]]=np.where(near,A*(1-w)+B*w,(np.sin((1-w)*h)*A+np.sin(w*h)*B)/z)
  for n,T,V in mov:tt=min(max(t,T[0]),T[-1]);M[n,:3,3]=[np.interp(tt,T,V[:,k]) for k in range(3)]
  M[:,:3,:3]=R.from_quat(q).as_matrix();return dict(enumerate(M))
 def world(s,L):
  W={}
  def w(i):
   if i not in W:W[i]=(w(s.par[i]) if i in s.par else np.eye(4))@L[i]
   return W[i]
  return {s.names[i]:w(i) for i in L}
_LIBS=None
def libs():
 global _LIBS
 if _LIBS is None:_LIBS=[Library(os.path.join(HERE,'ual',f)) for f in ('UAL1_Standard.glb','UAL2_Standard.glb')]
 return _LIBS
def lib_for(clip):
 for L in libs():
  if clip in L.clips:return L
 raise KeyError(clip)
class Character:
 def __init__(s,path):
  g,read=_glb(path);s.g=g
  nodes=g['nodes'];skin=g['skins'][0];s.joints=skin['joints'];s.names=[nodes[j]['name'] for j in s.joints]
  par={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
  jix={j:k for k,j in enumerate(s.joints)};s.parent=np.array([jix.get(par.get(j,-1),-1) for j in s.joints])
  s.ibm=read(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).copy()
  s.T=np.linalg.inv(s.ibm)                      # bind worlds (T-pose)
  order=[];seen=set()
  def visit(i):
   if i in seen:return
   if s.parent[i]>=0:visit(s.parent[i])
   seen.add(i);order.append(i)
  for i in range(len(s.joints)):visit(i)
  s.order=order
  s.offs=np.array([np.linalg.inv(s.T[s.parent[i]])@s.T[i] if s.parent[i]>=0 else s.T[i] for i in range(len(s.joints))])
  V=[];N=[];J=[];W=[];F=[];M=[];off=0
  for k,p in enumerate(g['meshes'][0]['primitives']):
   a=p['attributes'];v=read(a['POSITION']).astype(float);V.append(v);N.append(read(a['NORMAL']).astype(float))
   J.append(read(a['JOINTS_0']).astype(int));W.append(read(a['WEIGHTS_0']).astype(float))
   F.append(read(p['indices']).reshape(-1,3).astype(int)+off);M.append(np.full(len(v),p.get('material',k)));off+=len(v)
  s.V,s.N,s.J,s.W,s.F,s.M=[np.concatenate(x) for x in (V,N,J,W,F,M)]
  s.W/=s.W.sum(1,keepdims=True)
  s.mats=[m.get('name') for m in g['materials']]
 def ix(s,n):return s.names.index(n)
 def retarget(s,clip,t):
  """joint worlds (bind-relative) for a UAL clip at time t"""
  L=lib_for(clip);Wd=L.world(L.local(clip,t));rest=L.rest
  out=np.zeros((len(s.names),4,4));D=np.zeros((len(s.names),3,3))
  rs=s.T[s.ix('pelvis')][1,3]/rest['pelvis'][1,3]
  for i in s.order:
   n=s.names[i]
   if n in Wd and n!='root':D[i]=Wd[n][:3,:3]@np.linalg.inv(rest[n][:3,:3])
   else:D[i]=D[s.parent[i]] if s.parent[i]>=0 else np.eye(3)
   al=getattr(s,'align',None);A=al[i] if al is not None and n in Wd and n!='root' else None
   if s.parent[i]<0:p=s.T[i][:3,3]
   elif n=='pelvis':p=s.T[i][:3,3]+(Wd['pelvis'][:3,3]-rest['pelvis'][:3,3])*rs
   else:p=out[s.parent[i]][:3,3]+out[s.parent[i]][:3,:3]@s.offs[i][:3,3]
   if A is not None:D[i]=D[i]@A
   out[i][:3,:3]=D[i]@s.T[i][:3,:3];out[i][:3,3]=p;out[i][3,3]=1
  return out
 def fit_apose(s):
  """for bodies bound with the arms down (Vera; the others are T-pose): per-joint rotation from their arm bind to the UAL T-pose"""
  rest=libs()[0].rest;s.align=[np.eye(3) for _ in s.names]
  for sd in 'lr':
   ch=['upperarm_','lowerarm_','hand_','middle_01_']
   for a,b in zip(ch,ch[1:]):
    i,j=s.ix(a+sd),s.ix(b+sd);u=s.T[j][:3,3]-s.T[i][:3,3];v=rest[b+sd][:3,3]-rest[a+sd][:3,3]
    P=s.align[s.parent[i]] if a!='upperarm_' else np.eye(3)
    u=P@u;u/=np.linalg.norm(u);v=v/np.linalg.norm(v);c=np.cross(u,v);n=np.linalg.norm(c)
    Q=(R.from_rotvec(c/n*np.arctan2(n,u@v)).as_matrix() if n>1e-9 else np.eye(3))@P
    for k in s.subtree(i):s.align[k]=Q
  return s
 def bind(s):return s.T.copy()
 def subtree(s,i):
  out=[i];k=0
  while k<len(out):
   out+=[j for j in range(len(s.names)) if s.parent[j]==out[k]];k+=1
  return out
 def rotate(s,Wt,i,Rm,pivot=None):
  """rotate joint i and its subtree by world rotation Rm about pivot (default joint i)"""
  c=Wt[i][:3,3].copy() if pivot is None else pivot
  for j in s.subtree(i):
   Wt[j][:3,:3]=Rm@Wt[j][:3,:3];Wt[j][:3,3]=c+Rm@(Wt[j][:3,3]-c)
 def skin(s,Wt,V=None,N=None):
  V=s.V if V is None else V;N=s.N if N is None else N
  K=Wt@s.ibm                                   # (J,4,4)
  A=np.einsum('vk,vkij->vij',s.W,K[s.J])       # per-vertex blended matrix
  v=np.einsum('vij,vj->vi',A[:,:3,:3],V)+A[:,:3,3]
  n=np.einsum('vij,vj->vi',A[:,:3,:3],N);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
  return v,n
