"""CPU scene passes for the Open Channel renderer. World coordinates are Y-up."""
import numpy as np
from scipy.ndimage import gaussian_filter
def materials(ctx,prog,blocks,lamps):
 z,x=np.mgrid[-6:6:384j,-5:13:576j]
 image=np.zeros((*x.shape,4));image[:,:,3]=1
 for a,b,w,d in blocks:
  dist=np.hypot(np.maximum(abs(x-a)-w/2,0),np.maximum(abs(z-b)-d/2,0))
  image[:,:,3]*=1-.86*np.exp(-dist*7)
 for a,b,color in lamps:
  image[:,:,:3]+=np.exp(-((x-a)**2+(z-b)**2)*.74)[:,:,None]*np.array(color)
 tex=ctx.texture((576,384),4,np.uint8(255*image.clip(0,1)).tobytes())
 tex.repeat_x=tex.repeat_y=False
 rng=np.random.default_rng(774)
 grain=rng.normal(size=(512,512))
 def octave(w):
  v=gaussian_filter(grain,w,mode='wrap')
  return v/v.std()
 atlas=np.stack([grain,octave((.8,14)),octave(4),octave(22)],-1)
 noise=ctx.texture((512,512),4,np.uint8(np.clip(128+43*atlas,0,255)).tobytes())
 noise.build_mipmaps()
 mirror=ctx.texture((448,252),3);mirror.repeat_x=mirror.repeat_y=False
 target=ctx.framebuffer([mirror],ctx.depth_renderbuffer(mirror.size))
 for name,i in [('grainMap',2)]:prog[name].value=i
 return target,tex,noise,mirror

def draw(prog,maps,shadow,depth,fb,stage,actor):
 target,tex,noise,mirror=maps
 tex.use(1);noise.use(2)
 for mode,buffer in [(1,shadow),(0,fb)]:
  buffer.use();buffer.clear(.29,.44,.39);prog['passID'].value=mode
  if mode!=1:depth.use(0)
  if mode==0:mirror.use(3)
  else:noise.use(3)
  for kind,obj in enumerate((stage,actor)):
   prog['moving'].value=kind
   obj.render()
 actor.release()

def scatter(count,limits,gap,seed):
 rng=np.random.default_rng(seed);points=[]
 for _ in range(count*24):
  p=rng.uniform(*limits)
  if all((p-q)@(p-q)>gap**2 for q in points):points.append(p)
  if len(points)==count:break
 return points

