"""RIVER LOOK: emerald forest with a stream, warm light shafts, mirror water. CPU only (llvmpipe), 1440x600.

 python forest.py          -> forest-0.jpg, forest-1.jpg, forest-2.jpg (first, middle, last frame of the demo shot)
 python forest.py full     -> frames/f000.jpg ... 6 s at 24 fps
In code, one copy of this file per shot:
  from forest import *;  draw a character;  fireflies(t);done();  im=shoot(t,eye,target,zoom,rings)
Metres, Y up. Water plane y=0. Everything static is baked once below; characters and props are drawn again each frame.
"""
from light import *                        # the renderer: shadows, shafts, water, colour
faces.clear();look('forest');rng.seed(44)
for i in range(54):r(-3,6.8);r(.15,.31)                    # keeps the random numbers, and so the forest, as approved
def land(x,z):
 d=abs(x-.45*sin(z*1.25))
 return min(.27,(d-2.22)*.29)+min(1,abs(z)*.44)*(.09*sin(x*3+z)+.26*max(0,d-2.6)*(.65+.4*cos(x+z*.7)))
def pt(x,z):return arr([x,land(x,z),z])
for x in np.arange(-14,14,.32):
 for z in np.arange(-20,6,.32):
  a,b,c,d=[pt(x+i,z+j) for i,j in [(0,0),(.32,0),(.32,.32),(0,.32)]]
  col=arr([.28,.32,.11] if abs(z)>.55 and a[1]>.08 else [.38,.258,.146])*r(.84,1.15)
  faces.extend([(a,d,b,col),(b,d,c,col)])
for i in range(153):
 x=r(-14,14);z=r(-19,-2) if i>7 else r(1,4)
 if abs(x)<(3.2 if z>-6 else .08) or (z>0 and abs(x)<5.4):continue
 b=pt(x,z);w=r(.14,.55);top=b+arr([r(-1,1),r(6,11),r(-1,1)])
 bark=arr([.185,.104,.073])*r(.58,1.3)
 limb(b-Y*.29,top,w,bark,.42)
 for j in range(6):
  u=cos(j+i)*X+sin(j+i)*Z
  limb(b+w*Y,b+u*w*2.7-Y*.17,w*.57,bark,.09)
  a=b+(top-b)*r(.29,.64);end=a+u*r(.9,2.5)+Y*r(.5,1.9)
  limb(a,end,w*.42,bark,.17)
  for k in range(4):
   p=end+arr([r(-.76,.76),r(-.39,.39),r(-.74,.74)])
   ring(p,[r(.48,1.29),r(.38,.96),.93],arr([.235,.42,.089])*r(.45,1.5),6,.55,j)
for i in range(570):
 z=r(-11,4.6);x=r(-7,7)
 if abs(z)<.58:continue
 if i<220:x=(-1)**i*r(1.7,2.8)+.45*sin(z*1.25)
 w=r(.09,.87) if i%5==0 else r(.038,.24)
 p=pt(x,z);h=w*r(.58,1.31);col=arr([.27,.28,.26])*r(.56,1.28)
 ring(p,[w,h,w*.83],col,6,.65,i,Rotation.from_euler('z',.29*sin(i)).as_matrix())
 if p[1]>.01:ring(p+.45*h*Y,[w*.68,h*.24,w*.54],(.25,.36,.065),6,.76,i)
for i in range(5600):
 x=r(-8,8);z=r(-9,4.3);b=pt(x,z)
 if b[1]<.015 or abs(z)<.47:continue
 h=r(.077,.39)*(.87+.36*sin(x*4+z));col=arr([.38,.57,.11])*r(.47,1.42)
 for j in range(7):
  u=cos(j)*X+sin(j)*Z;p=b+u*r(.02,.16)-.048*Y
  tip=p+h*(Y*r(.66,1.37)+u*.54);m=(tip+p)*.5+Y*h*.11;l=np.cross(Y,u)*.023
  faces.extend([(p-l,p+l,m+l,col),(p-l,m+l,m-l,col),(m-l,m+l,tip,col*1.28)])
 if i%14==0:ring(b+h*Y,[.043,.05,.043],(1,.66,.17),5,1.2)
for j in range(50):
 x=r(-13,13);z=r(-19,-11);ring([x,0,z],[r(1,3),r(2,6),2],(.084,.19,.133),7,.27,j)
ground=lambda x,z:max(-.126,land(x,z))      # what feet stand on: the bank, or the stream bed
scene=stage()
import light;light.land=land;light.dry=lambda x,z:(1.,arr([.60,.47,.33])) if abs(z)<.62 else (.35,arr([.50,.45,.30]))      # for effects.py: dusty path, grass
box(0,-.013,-6,32,.026,26,(.1,.2,.3));water=stage(water=True)
if __name__=='__main__':
 import knight as K
 X0=3.6;V=1.25                                      # start, metres per second along -X
 f=-X;S=np.cross(f,Y);B=arr([-S,Y,f])
 def where(t):x=X0-V*t;return X*x+Y*max(-.126,land(x,0)),V*t/K.STRIDE
 def contacts(T):
  ev=[];prev=None
  for i in range(-48,int(T*48)+1):
   t=i/48;loc,c=where(t);W=K.walk(c%1.);q=[W['feet'][s][3]@B for s in 'lr']
   if prev:
    for a,b in zip(prev,q):
     if a[1]>.024>=b[1]:ev.append((loc[0]+b[0],loc[2]+b[2],t,1.))
   prev=q
  return ev
 SEC=6;EV=contacts(SEC)
 def frame(t):
  loc,c=where(t);K.draw(K.walk(c),loc,f,t,swing=.05+.09*sin(4*pi*c));fireflies(t);done()
  eye=arr([loc[0]*.64-1.65,1.37+.66*cos(t*.85),6.09+.54*cos(t)]);return shoot(t,eye,loc*.81+Y*.91,1.,[e for e in EV if e[2]<=t])
 if sys.argv[1:]==['full']:
  film(frame,SEC)
 else:
  for i,t in enumerate((0,3,5.5)):frame(t).save('forest-%d.jpg'%i,quality=95)
