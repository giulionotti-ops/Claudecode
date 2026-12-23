"""Drawing tools: rings, boxes, limbs and the mesh list every character and set is built from. The renderer is light.py."""
import moderngl as gl,numpy as np,random,sys
from math import *
from PIL import Image,ImageFilter
from scipy.spatial.transform import Rotation
ctx=gl.create_standalone_context(backend='egl')
arr=np.array
rng=random.Random(44);r=rng.uniform
def unit(x):return x/np.linalg.norm(x)
extras=[]
texs=[]
def mesh(v,n,f,c):
 extras.append(np.hstack((v,n,c)).astype('f')[f])
faces=[]
def ring(pos,size,col,k=8,tip=1,angle=0,rot=None):
 a=np.arange(k)*2*pi/k+angle
 base=np.stack([np.cos(a)*size[0],np.zeros(k),np.sin(a)*size[2]],1)
 low=base-[0,size[1]/2,0];high=base*tip+[0,size[1]/2,0]
 if rot is not None: low=low@rot.T;high=high@rot.T
 low+=pos;high+=pos
 for a,b,c,d in zip(low,np.roll(low,-1,0),high,np.roll(high,-1,0)):
  faces.extend([(a,c,b,col),(b,c,d,col),(high[0],d,c,col),(low[0],a,b,col)])
def box(x,y,z,w,h,d,c,tilt=0):
 ring([x,y,z],[w*.7071,h,d*.7071],c,4,1,pi/4,Rotation.from_euler('z',tilt).as_matrix())
def limb(a,b,width,c,tip=.86):
 v=arr(b)-a
 axis=np.cross([0,1,0],v)
 rot=Rotation.from_rotvec(unit(axis)*acos(v[1]/np.linalg.norm(v))).as_matrix() if np.linalg.norm(axis)>0 else None
 ring((arr(a)+b)/2,[width,np.linalg.norm(v),width],c,8,tip,rot=rot)
def soup():
 """everything drawn so far as one array: position, normal, colour per corner. Empties the list"""
 if not faces:
  d=[e.reshape(-1,9) for e in extras] or [np.zeros((3,9))];extras.clear();return np.concatenate(d).astype('f4')
 a,b,c,colors=map(arr,zip(*faces));faces.clear()
 n=np.cross(b-a,c-a);n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
 verts=np.stack([a,b,c],1)
 normals=np.repeat(n[:,None,:],3,1)
 if len(verts)<70000:
  keys=np.ascontiguousarray(np.round(verts*50000).astype('i4')).reshape(-1,3).view('V12').ravel()
  _,idx=np.unique(keys,return_inverse=True)
  mean=np.stack([np.bincount(idx,weights=k) for k in normals.reshape(-1,3).T],1)
  mean/=np.maximum(1e-8,np.linalg.norm(mean,axis=1)[:,None])
  shared=mean[idx].reshape(normals.shape)
  normals=np.where((np.sum(normals*shared,2)>.35)[:,:,None],.94*shared+.06*normals,normals)
 data=np.concatenate([verts,normals,np.repeat(colors[:,None,:],3,1)],2)
 if extras:data=np.concatenate([data.astype('f'),*extras]);extras.clear()
 return data.astype('f4').reshape(-1,9)
class Batch:
 """triangles on the graphics side; every render pass reads the same buffer"""
 def __init__(s,data):s.buf=ctx.buffer(data.tobytes());s.vertices=len(data);s.va={}
 def array(s,p):
  if p.glo not in s.va:
   u=[(n,'3f') if n in p else (None,'12x') for n in 'pnc'];s.va[p.glo]=ctx.vertex_array(p,[(s.buf,' '.join(f for _,f in u),*[n for n,_ in u if n])])
 def render(s,p):s.array(p);s.va[p.glo].render(vertices=s.vertices)
 def release(s):
  for v in s.va.values():v.release()
  s.buf.release()
def bake():return Batch(soup())
wood=(.27,.19,.14);black=(.055,.065,.069);pine=(.055,.147,.128)
import numpy as np,ctypes
from math import *
A=np.array
def ease(t,a,b):
 v=min(1,max(0,(t-a)/(b-a)))
 return v*v*(3-2*v)
def pulse(t,a,pre=.25,post=.36):return ease(t,a-pre,a)*(1-ease(t,a,a+post))
def joint(a,b,pole,length):
 d=b-a
 axis=d/(np.linalg.norm(d)+1e-8)
 u=pole-np.dot(pole,axis)*axis
 return (a+b)/2+u/(np.linalg.norm(u)+1e-7)*sqrt(max(.001,length**2-np.dot(d,d)/4))
X,Y,Z=np.eye(3)
pink=(2,0,0);cyan=(0,0,2);gold=(4,0,0)
steel=(.18,.19,.23);ink=(.032,.034,.048)
