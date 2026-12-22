"""THE ORCS: warrior, fur, spiked. Eyes at 2.05 m.

 python orcs.py            -> warriors-turnaround.jpg, warriors-lineup.jpg (with Rowan)
In code:  import orcs as O;  o=O.load('fur')
 W=o.stand(t) or o.walk(c) or o.run(c) or o.floor(o.retarget('<UAL clip>',t));  V,N,C,K=o.parts(W)
In a river scene use characters.py: put('orc_fur',...).
"""
import os,sys,io
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as R,Slerp
import qchar
from qchar import Character,libs
WARRIORS=dict(warrior='Orc-Warrior.glb',fur='Orc-Warrior-Fur.glb',spiked='Orc-Warrior-Spiked.glb')
UAL=dict(Hips='pelvis',Spine='spine_01',Spine1='spine_02',Spine2='spine_03',Neck='neck_01',Head='Head')
for a,s in (('Left','l'),('Right','r')):
 for k,v in dict(Shoulder='clavicle',Arm='upperarm',ForeArm='lowerarm',Hand='hand',UpLeg='thigh',Leg='calf',Foot='foot',ToeBase='ball').items():UAL[a+k]=f'{v}_{s}'
class Orc(Character):
 def __init__(s,path):
  super().__init__(path);g,read=qchar._glb(path);s.read=read
  s.names=[UAL.get(n.split(':')[-1],n) for n in s.names]
  p=g['meshes'][0]['primitives'][0];s.uv=read(p['attributes']['TEXCOORD_0']).astype(float)
  raw=open(path,'rb').read();n=int.from_bytes(raw[12:16],'little');m=g['materials'][p.get('material',0)]
  def img(t):
   if t is None:return None
   v=g['bufferViews'][g['images'][g['textures'][t['index']]['source']]['bufferView']]
   return np.asarray(Image.open(io.BytesIO(raw[28+n+v.get('byteOffset',0):][:v['byteLength']])).convert('RGB'))/255.
  s.nmap=img(m.get('normalTexture'));s.cmap=img(m.get('pbrMetallicRoughness',{}).get('baseColorTexture'))
  if s.nmap is not None:s.nmap=s.nmap*2-1
  s._align()
 def _align(s):
  """turn the arms and legs of the bind pose onto the clip library's rest pose"""
  rest=libs()[0].rest;s.align=[np.eye(3) for _ in s.names]
  for sd in 'lr':
   for ch in (['upperarm_','lowerarm_','hand_'],['thigh_','calf_','foot_']):
    for a,b in zip(ch,ch[1:]):
     i,j=s.ix(a+sd),s.ix(b+sd);P=s.align[s.parent[i]] if a!=ch[0] else np.eye(3)
     u=P@(s.T[j][:3,3]-s.T[i][:3,3]);v=rest[b+sd][:3,3]-rest[a+sd][:3,3];u/=np.linalg.norm(u);v=v/np.linalg.norm(v)
     c=np.cross(u,v);n=np.linalg.norm(c);Q=(R.from_rotvec(c/n*np.arctan2(n,u@v)).as_matrix() if n>1e-9 else np.eye(3))@P
     for k in s.subtree(i):s.align[k]=Q
   f=s.ix('foot_'+sd)
   for k in s.subtree(f):s.align[k]=np.eye(3)          # feet are flat on the ground in both
 def floor(s,W):
  W=W.copy();W[:,1,3]-=s.skin(W)[0][:,1].min();return W
 def stand(s,t=0.):return s.floor(s.retarget('Idle_Loop',t%libs()[0].length('Idle_Loop')))
 def walk(s,c):return s.floor(s.retarget('Walk_Loop',(c%1.)*libs()[0].length('Walk_Loop')))   # c = phase in cycles
 def run(s,c):
  """the clip that came inside the file"""
  g=s.g;a=g['animations'][0];nodes=g['nodes'];P=[[np.array(n.get('translation',[0,0,0]),float),np.array(n.get('rotation',[0,0,0,1]),float),np.array(n.get('scale',[1,1,1]),float)] for n in nodes]
  end=max(float(s.read(q['input']).max()) for q in a['samplers']);t=(c%1.)*end
  for ch in a['channels']:
   q=a['samplers'][ch['sampler']];T=s.read(q['input'])[:,0];V=s.read(q['output']).astype(float);x=np.clip(t,T[0],T[-1]);k=['translation','rotation','scale'].index(ch['target']['path'])
   P[ch['target']['node']][k]=V[0] if len(T)<2 else Slerp(T,R.from_quat(V))(x).as_quat() if k==1 else np.array([np.interp(x,T,V[:,i]) for i in range(3)])
  par={c:i for i,n in enumerate(nodes) for c in n.get('children',[])};G={}
  def w(i):
   if i not in G:
    M=np.eye(4);M[:3,:3]=R.from_quat(P[i][1]).as_matrix()*P[i][2];M[:3,3]=P[i][0];G[i]=w(par[i])@M if i in par else M
   return G[i]
  return np.array([w(i) for i in s.joints])
 def parts(s,W,color=None,detail=None):
  """triangle soup for studio.py: positions, normals, colours, kind. color = one flat colour instead of the texture.
  detail = times each triangle is split to show the texture or normal map (0 = plain)"""
  if detail is None:detail=3 if s.cmap is not None else 2
  un=lambda x:x/(np.linalg.norm(x,axis=-1,keepdims=True)+1e-12)
  v,n=s.skin(W);f=s.F;p,n,u=v[f],n[f],s.uv[f]
  e1,e2=p[:,1]-p[:,0],p[:,2]-p[:,0];d1,d2=u[:,1]-u[:,0],u[:,2]-u[:,0];r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1];r=np.where(abs(r)<1e-12,1e-12,r)[:,None]
  T=(e1*d2[:,1:]-e2*d1[:,1:])/r;B=-(e2*d1[:,:1]-e1*d2[:,:1])/r          # glTF: v runs down, green points up
  def split(x):
   a,b,c=x[:,0],x[:,1],x[:,2];ab,bc,ac=(a+b)/2,(b+c)/2,(a+c)/2
   return np.concatenate([np.stack(q,1) for q in ((a,ab,ac),(ab,b,bc),(ac,bc,c),(ab,bc,ac))])
  for _ in range(detail):p,n,u=split(p),split(n),split(u);T,B=np.tile(T,(4,1)),np.tile(B,(4,1))
  def tex(m):h,w=m.shape[:2];return m[(u[...,1]%1*h).astype(int)%h,(u[...,0]%1*w).astype(int)%w]
  n=un(n)
  if s.nmap is not None and detail:
   m=tex(s.nmap);t=un(T[:,None]-n*(T[:,None]*n).sum(-1,keepdims=True));b=np.cross(n,t);b*=np.sign((b*B[:,None]).sum(-1,keepdims=True))
   n=un(t*m[...,:1]+b*m[...,1:2]+n*m[...,2:])
  p,n=p.reshape(-1,3),n.reshape(-1,3)
  C=np.tile(np.array(color or (.40,.41,.38),float),(len(p),1)) if color or s.cmap is None else tex(s.cmap).reshape(-1,3)**2.2
  return p,n,C,np.zeros(len(p))
_L={}
def load(name):
 if name not in _L:_L[name]=Orc(os.path.join(HERE,'cast',WARRIORS[name]))
 return _L[name]
def sheet(names=WARRIORS,path='warriors-turnaround.jpg'):
 from studio import Studio
 st=Studio(560,860,2);im=Image.new('RGB',(560*6,860*3))
 for j,k in enumerate(names):
  o=load(k)
  for i,(W,a) in enumerate([(o.stand(),0),(o.stand(),-40),(o.stand(),-90),(o.stand(),180),(o.walk(.1),-50),(o.run(.25),-50)]):im.paste(st.shot(*o.parts(W),a,foc=4.7,target=(0,1.12,0)),(560*i,860*j))
 im.save(os.path.join(HERE,path),quality=90)
def lineup(names=WARRIORS,path='warriors-lineup.jpg',line=2.05):
 import rowan
 from studio import Studio
 V,N,C,K=[list(x) for x in zip(rowan.parts(rowan.BODY.bind()),*[load(k).parts(load(k).bind()) for k in names])]   # straight pose, the one heights are measured in
 for i,v in enumerate(V):V[i]=v+[(i-1.5)*1.75,0,0]
 for y in (1.,line):                                   # red lines behind them
  q=np.array([[-3.6,y-.004,-.7],[3.6,y-.004,-.7],[3.6,y+.004,-.7],[-3.6,y-.004,-.7],[3.6,y+.004,-.7],[-3.6,y+.004,-.7]]);V.append(q);N.append(np.tile([0,0,1.],(6,1)));C.append(np.tile([.8,.05,.03],(6,1)));K.append(np.zeros(6))
 Studio(2100,800,2).shot(*[np.concatenate(x) for x in (V,N,C,K)],0,el=0,dist=27,target=(0,1.1,0),foc=17).save(os.path.join(HERE,path),quality=92)
if __name__=='__main__':sheet();lineup()
