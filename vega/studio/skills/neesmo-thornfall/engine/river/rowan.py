"""ROWAN, the plain body without armour. The armoured version is rowan_armor.py.

 python rowan.py            -> rowan.jpg (stand, walk)
In code:  import rowan as R;  W=R.stand(t) or R.walk(c) or R.BODY.retarget('<UAL clip>',t);  V,N,C,K=R.parts(W)
"""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import numpy as np
from qchar import Character,libs
BODY=Character(os.path.join(HERE,'cast','Rowan.glb'))
def floor(W):
 """lowest point of the skin on the ground"""
 W=W.copy();W[:,1,3]-=BODY.skin(W)[0][:,1].min();return W
def stand(t=0.):return floor(BODY.retarget('Idle_Loop',t%libs()[0].length('Idle_Loop')))
def walk(c):return floor(BODY.retarget('Walk_Loop',(c%1.)*libs()[0].length('Walk_Loop')))     # c = phase in cycles
def parts(W,color=(.42,.40,.38)):
 """triangle soup: positions, normals, colours, material kind (0 = matte)"""
 v,n=BODY.skin(W);f=BODY.F.ravel();return v[f],n[f],np.tile(np.array(color,float),(len(f),1)),np.zeros(len(f))
def sheet(path='rowan.jpg'):
 from studio import Studio;from PIL import Image
 st=Studio(600,860,2);im=Image.new('RGB',(2400,1720))
 for j,fn in enumerate((lambda i:stand(),lambda i:walk(i/4))):
  for i,a in enumerate((0,-40,-90,180)):im.paste(st.shot(*parts(fn(i)),a,foc=5.4,target=(0,1.0,0)),(600*i,860*j))
 im.save(os.path.join(HERE,path),quality=90)
if __name__=='__main__':sheet()
