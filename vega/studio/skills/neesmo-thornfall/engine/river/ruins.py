"""RUINS AT NIGHT: a made-from-noise set with lamps, fire, glowing mushrooms and mist. The example for build.py, particles.py, pbr, glow and lamp.

 python ruins.py [look]         -> ruins.jpg (night, dusk, winter, rain ...)
In code:  from ruins import *;  import characters as L;  L.put(name,'walk',t,[x,ground(x,z),z],f);  done(matte=True);  life(t);  im=shoot(t,eye,target,zoom)
Free floor to act on: x -2.6..2.6, z -2..3.2. The campfire is at FIRE.
"""
from light import *
import build as B,particles as Q
SET=dict(shadows=(-.004,.002,.012),lights=(.014,.006,-.006),contrast=1.05,sat=1.06,bloom=.16)
faces.clear();look('night',**SET)
ground=B.hills(.55,5.,flat=4.4,seed=5);FIRE=arr([-1.75,ground(-1.75,.35),.35])
def _g(x,z,y=0.):return arr([x,ground(x,z)+y,z])
def build():
 B.terrain(ground,(-17,17),(-24,10),.42,(.15,.20,.09),(.17,.135,.10),.42,seed=5)
 B.slabs((-2.5,2.7,-4.2,2.2),size=.82,seed=3,ground=ground,gone=.20)
 B.arch(_g(.35,-4.4),2.1,3.5,0,seed=4,broken=0.,thick=.55);B.wall(_g(1.95,-4.4),_g(6.4,-4.9),2.5,.45,5,broken=.75);B.wall(_g(-5.6,-4.7),_g(-1.25,-4.4),2.2,.45,8,broken=.7)
 for i,(x,z,h,b) in enumerate(((-3.3,-2.5,2.9,False),(-3.6,.3,1.5,True),(3.4,-2.6,2.1,True),(3.7,.4,3.0,False))):B.column(_g(x,z),h,.25,i+3,broken=b)
 B.log(_g(3.15,1.9),1.9,.17,.5,2);B.firewood(FIRE,.36,4);Q.firelight(FIRE,3.4)
 B.lantern(_g(1.75,-3.3),1.75,seed=3,strength=1.3);B.lantern(_g(4.6,1.5),1.6,seed=7,strength=1.1)
 for i in range(9):a=i*2.4;x,z=-4.6+.16*i*cos(a),1.35+.16*i*sin(a);B.mushroom(_g(x,z),.12+.05*(i*7%5),i,(.10,.72,.62),1.7)
 lamp(_g(-4.5,1.6,.45),(.18,.95,.80),1.1,stay=True)
 B.crystal(_g(5.4,-2.6),.8,3,(.30,.45,.95),1.3);lamp(_g(5.1,-2.2,.7),(.30,.45,1.),1.,stay=True)
 out=lambda x,z:not(-3.4<x<3.6 and -4.4<z<4.2)
 B.scatter(34,(-11,11,-11,4),lambda p,i,q:B.rock(p,.12+.55*q*q,i),out,1,ground);B.scatter(20,(-7,7,-6,3.6),lambda p,i,q:B.fern(p,.3+.35*q,i),out,2,ground)
 B.scatter(9,(-9,9,-9,2),lambda p,i,q:B.bush(p,.35+.3*q,i,(.11,.20,.08)),out,3,ground)
 B.scatter(46,(-17,17,-23,-6.6),lambda p,i,q:B.tree(p,5+4*q,('pine','pine','oak','dead')[i%4],i),None,4,ground)
 for i,(x,z,k) in enumerate(((-6.8,-2.2,'oak'),(7.4,-1.4,'dead'),(-7.6,1.6,'pine'),(8.2,1.8,'pine'))):B.tree(_g(x,z),6.2,k,i+60)
 B.grass(ground,4200,(-9,9,-8,6),(.06,.30),(.15,.23,.08),lambda x,z:1. if out(x,z) else .10,4)
build();stage()
import light;light.land=ground;light.dry=lambda x,z:(.4,arr([.42,.38,.33]))
def life(t,centre=(0,1,0)):
 """everything that moves by itself: call it every frame"""
 Q.campfire(t,FIRE,.36,.7);Q.fireflies(t,.8,(centre[0],1.,centre[2]-1));Q.mist(t,1.,(centre[0],.15,centre[2]-3.5),alpha=.07)
if __name__=='__main__':
 import characters as L
 k=sys.argv[1] if len(sys.argv)>1 else 'night'
 if k=='rain':look('night',wet=.85,**SET)
 elif k=='winter':look('winter',snow=.8)
 elif k!='night':look(k)
 for n,x,z,a in (('vera_dressed',-.55,.7,'stand'),('orc_warrior',.95,.2,'stand')):L.put(n,a,.4,[x,ground(x,z)+.03,z],unit(arr([-.25*x,0,1.])))
 done(matte=True);t=2.;life(t)
 if k=='rain':Q.rain(t)
 if k=='winter':Q.snow(t)
 im=shoot(t,[.5,1.75,7.4],[.05,1.25,-.5],1.15);im.save(f'ruins-{k}.jpg',quality=95)
