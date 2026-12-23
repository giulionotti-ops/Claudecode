"""MEADOW: open field under a clear sky, the example of a set without a river. Copy it for any new place.

 python meadow.py [look]        -> meadow.jpg (look: meadow, dusk, night, winter ...; see light.py)
In code:  from meadow import *;  import characters as L;  L.put(name,'walk',t,[x,ground(x,z),z],f);  done(matte=True);  im=shoot(t,eye,target,zoom)
"""
from light import *
faces.clear();look('meadow')
rng.seed(7)
def ground(x,z):return .05*sin(x*.6)*cos(z*.5)+.035*max(0,-z-4)+.5*max(0,-z-11)*(.16+.06*sin(x*.35))
def _pt(x,z):return arr([x,ground(x,z),z])
def build(grass=(.27,.33,.13),flowers=((1,.80,.25),(.93,.90,.82),(.74,.34,.42)),w=16,near=12):
 for x in np.arange(-w-8,w+8,.5):
  for z in np.arange(-26,near,.5):
   a,b,c,d=[_pt(x+i,z+j) for i,j in ((0,0),(.5,0),(.5,.5),(0,.5))];col=arr(grass)*r(.62,.80);faces.extend([(a,d,b,col),(b,d,c,col)])
 for i in range(6500):                                             # grass, thinner where people stand
  x=r(-w,w);z=r(-14,near-2)
  if -1.2<z<3.2 and i%4:continue
  b=_pt(x,z);h=r(.06,.24)*(.5 if -1.2<z<3.2 else 1);col=arr(grass)*r(.75,1.35)
  for j in range(5):
   u=cos(j*1.3)*X+sin(j*1.3)*Z;p=b+u*r(.02,.14)-.03*Y;tip=p+h*(Y*r(.7,1.3)+u*.5);m=(tip+p)*.5+Y*h*.1;l=np.cross(Y,u)*.02
   faces.extend([(p-l,p+l,m+l,col),(p-l,m+l,m-l,col),(m-l,m+l,tip,col*1.2)])
  if i%17==0:ring(b+h*1.1*Y,[.035,.04,.035],flowers[i%len(flowers)],5,1.2)
 for i in range(60):                                               # stones
  x=r(-w,w);z=r(-13,-2.2);s=r(.06,.45);p=_pt(x,z);ring(p,[s,s*r(.7,1.2),s*.8],arr([.40,.40,.37])*r(.75,1.2),6,.62,i,Rotation.from_euler('z',.25*sin(i)).as_matrix())
 for i in range(70):                                               # trees at the edge of the field
  x=r(-w-7,w+7);z=r(-25,-12);p=_pt(x,z);h=r(3.,6.5);tr=arr([.20,.13,.09])*r(.8,1.2);limb(p-Y*.2,p+Y*h*.5,h*.045,tr,.6)
  if i%2:
   for k in range(4):ring(p+Y*h*(.30+.19*k),[h*(.24-.05*k),h*.26,h*(.24-.05*k)],arr([.10,.24,.13])*r(.85,1.25),7,.12,k)
  else:
   for k in range(5):ring(p+Y*h*r(.5,.85)+X*r(-.16,.16)*h+Z*r(-.12,.12)*h,[h*r(.13,.2),h*r(.18,.28),h*.16],arr([.27,.33,.11])*r(.75,1.25),7,.6,k)
 for i in range(16):                                               # far hills
  x=-44+i*5.8;ring([x,r(-1.5,0),-38-6*(i%2)],[r(6,9),r(6,11),6],arr([.22,.34,.26])*r(.85,1.15),7,.35,i)
build();stage()
import light;light.land=ground;light.dry=lambda x,z:(.35,arr([.50,.45,.30]))      # for effects.py: grass holds the dust down
if __name__=='__main__':
 import characters as L
 if len(sys.argv)>1:look(sys.argv[1])
 for n,x,a in (('orc_warrior',-1.3,'stand'),('vera_dressed',.1,'walk'),('teen_boy',1.25,'stand')):L.put(n,a,.4,[x,ground(x,0),0],unit(arr([-.1*x,0,1.])))
 done(matte=True);shoot(1.,[.4,1.35,6.2],[0,1.05,0],1.2).save('meadow.jpg',quality=95)
