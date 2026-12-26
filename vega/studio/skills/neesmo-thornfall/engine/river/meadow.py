"""MEADOW: open field under a clear sky, the example of a set without a river. Copy it for any new place.

 python meadow.py [look]        -> meadow.jpg (look: meadow, dusk, night, winter ...; see light.py)
In code:  from meadow import *;  import characters as L;  L.put(name,'walk',t,[x,ground(x,z),z],f);  done(matte=True);  im=shoot(t,eye,target,zoom)
"""
from light import *
import build as B,flora as F
faces.clear();look('meadow')
rng.seed(7)
def ground(x,z):return .05*sin(x*.6)*cos(z*.5)+.035*max(0,-z-4)+.5*max(0,-z-11)*(.16+.06*sin(x*.35))
def _pt(x,z):return arr([x,ground(x,z),z])
def build(grass=(.27,.33,.13),flowers=((1,.80,.25),(.93,.90,.82),(.74,.34,.42)),w=16,near=12):
 for x in np.arange(-w-8,w+8,.5):
  for z in np.arange(-26,near,.5):
   a,b,c,d=[_pt(x+i,z+j) for i,j in ((0,0),(.5,0),(.5,.5),(0,.5))];col=arr(grass)*r(.62,.80);faces.extend([(a,d,b,col),(b,d,c,col)])
 low=lambda x,z:-1.2<z<3.2                                        # shorter and thinner where people stand
 F.tufts(ground,None,lambda x,z:0. if low(x,z) else 1.,70,area=(-w,w,-9,near-2),colour=grass)
 F.tufts(ground,None,lambda x,z:1.,22,seed=8,area=(-w,w,-15,-9),Bn=6,tall=(.18,.42),colour=grass)
 F.tufts(ground,None,lambda x,z:.8 if low(x,z) else 0.,170,seed=21,Bn=6,tall=(.05,.13),area=(-w,w,-1.2,3.2),colour=grass)
 F.spikes(ground,[(r(-9,9),-r(1.6,8),r(.4,.9),flowers[i%len(flowers)],9) for i in range(14)],tall=.34)
 for i in range(60):                                               # stones
  x=r(-w,w);z=r(-13,-2.2);s=r(.06,.45);p=_pt(x,z);ring(p,[s,s*r(.7,1.2),s*.8],arr([.40,.40,.37])*r(.75,1.2),6,.62,i,Rotation.from_euler('z',.25*sin(i)).as_matrix())
 for i in range(70):                                               # trees at the edge of the field
  x=r(-w-7,w+7);z=r(-25,-12);B.tree(_pt(x,z)-.1*Y,r(3.4,6.8),'pine' if i%2 else 'oak',i,n=110)
 for i in range(16):                                               # far hills
  x=-44+i*5.8;ring([x,r(-1.5,0),-38-6*(i%2)],[r(6,9),r(6,11),6],arr([.22,.34,.26])*r(.85,1.15),7,.35,i)
build();stage()
import light;light.land=ground;light.dry=lambda x,z:(.35,arr([.50,.45,.30]))      # for effects.py: grass holds the dust down
if __name__=='__main__':
 import characters as L
 if len(sys.argv)>1:look(sys.argv[1])
 for n,x,a in (('orc_warrior',-1.3,'stand'),('vera_dressed',.1,'walk'),('teen_boy',1.25,'stand')):L.put(n,a,.4,[x,ground(x,0),0],unit(arr([-.1*x,0,1.])))
 done(matte=True);shoot(1.,[.4,1.35,6.2],[0,1.05,0],1.2).save('meadow.jpg',quality=95)
