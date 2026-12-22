"""Look at the two children in the river look: python kids.py -> kids.jpg. Shows how to place and pose them."""
from forest import *
from kid2 import girl2
from kid import girl
from boy import boy
g=lambda x,z:max(-.126,land(x,z))
def frame(t=1.):
 F=unit(arr([.35,0,1.]))
 girl(arr([-.55,g(-.55,1.9),1.9]),F,t=t,breath=sin(t*4.2));boy(arr([.35,g(.35,1.9),1.9]),F,t=t,breath=sin(t*4.))
 fireflies(t);done(matte=True);return shoot(t,[.4,1.3,5.6],[-.1,.85,1.9],1.25)
if __name__=='__main__':frame().save('kids.jpg',quality=95)
