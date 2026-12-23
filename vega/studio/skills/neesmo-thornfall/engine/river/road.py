"""DUSTY ROAD: a dry dirt road through the forest, same light as the river look. No water.

 from road import *;  import characters as L, effects as E
 L.put('orc_fur','run',t,where(t),f);  rings=E.steps('orc_fur','run',t,where(0),f);  shoot(...)
The road runs along X at z=0, 3 m wide, y about 0.3 (road.ground(x,z)). Trees stand behind it (z<-3.4); film from the front, z 4 to 7.
"""
import light
from light import *
faces.clear();look('forest');rng.seed(44)
W=1.5
def ground(x,z):
 e=max(0,abs(z)-W);return .30-.035*max(0,1-((abs(z)-.62)/.28)**2)+.012*sin(x*2.1+z*3)+min(.5,e*.30)*(.55+.3*sin(x*.8+z*.5))+.02*max(0,-z-5)*(1+sin(x*.45))
def dry(x,z):return (1.7,arr([.66,.52,.36])) if abs(z)<W+.15 else (.35,arr([.50,.45,.30]))
def build():
 gp=lambda x,z:arr([x,ground(x,z),z])
 for x in np.arange(-15,15,.3):
  for z in np.arange(-20,8,.3):
   a,b,c,d=[gp(x+i,z+j) for i,j in ((0,0),(.3,0),(.3,.3),(0,.3))];k=abs(z+.15)
   col=(arr([.50,.375,.235])*(.88 if .35<k<.9 else 1) if k<W-.1 else arr([.42,.34,.18]) if k<W+.35 else arr([.29,.32,.12]))*r(.9,1.1);faces.extend([(a,d,b,col),(b,d,c,col)])
 for i in range(120):                                       # trees
  x=r(-15,15);z=r(-19,-3.4);b=gp(x,z);w=r(.16,.5);top=b+arr([r(-1,1),r(6,11),r(-1,1)]);bark=arr([.185,.104,.073])*r(.6,1.3);limb(b-Y*.3,top,w,bark,.42)
  for j in range(5):
   u=cos(j*1.3+i)*X+sin(j*1.3+i)*Z;limb(b+w*Y,b+u*w*2.6-Y*.2,w*.55,bark,.09);a=b+(top-b)*r(.35,.66);end=a+u*r(.9,2.4)+Y*r(.5,1.8);limb(a,end,w*.4,bark,.17)
   for k in range(4):ring(end+arr([r(-.76,.76),r(-.39,.39),r(-.74,.74)]),[r(.48,1.29),r(.38,.96),.93],arr([.235,.42,.089])*r(.5,1.5),6,.55,j)
 for i in range(330):                                       # stones: few and small on the road, bigger beside it
  x=r(-9,9);on=i%4==0;z=r(-1.4,1.4) if on else r(1.7,4.5)*(1 if i%3 else -1.6);w=r(.012,.035) if on else r(.04,.30) if i%5 else r(.2,.5)
  if z>1.6:w=min(w,.07)
  p=gp(x,z);ring(p,[w,w*r(.6,1.2),w*.83],arr([.34,.32,.28])*r(.6,1.25),6,.65,i,Rotation.from_euler('z',.29*sin(i)).as_matrix())
 for i in range(5200):                                      # grass, thin near the road, low in front
  x=r(-10,10);z=r(-9,5.2);e=abs(z)-W
  if e<.12 or r(0,1)>(min(1,.12+e*.75) if z<0 else .22):continue
  b=gp(x,z);h=r(.07,.34)*(.36 if z>0 else 1);col=arr([.40,.54,.13])*r(.5,1.4)
  for j in range(6):
   u=cos(j)*X+sin(j)*Z;p=b+u*r(.02,.14)-.04*Y;tip=p+h*(Y*r(.66,1.37)+u*.54);m=(tip+p)*.5+Y*h*.11;l=np.cross(Y,u)*.021
   faces.extend([(p-l,p+l,m+l,col),(p-l,m+l,m-l,col),(m-l,m+l,tip,col*1.28)])
 for j in range(45):ring([r(-14,14),0,r(-19,-12)],[r(1,3),r(2,6),2],(.084,.19,.133),7,.27,j)
build();stage();light.land=ground;light.dry=dry
