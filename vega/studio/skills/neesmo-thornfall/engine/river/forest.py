"""RIVER LOOK: emerald forest with a stream, warm light shafts, mirror water. CPU only (llvmpipe), 1440x600.

 python forest.py          -> forest-0.jpg, forest-1.jpg, forest-2.jpg (first, middle, last frame of the demo shot)
 python forest.py full     -> frames/f000.jpg ... 6 s at 24 fps
In code, one copy of this file per shot:
  from forest import *;  draw a character;  fireflies(t);done();  im=shoot(t,eye,target,zoom,rings)
Metres, Y up. Water plane y=0. Everything static is baked once below; characters and props are drawn again each frame.
"""
import os
os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from base import *
from PIL import ImageChops
FPS=24;faces.clear()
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
scene=bake()
box(0,-.013,-6,32,.026,26,(.1,.2,.3));water=bake()
prog['mirrorMap'].value=3;prog['depthTex'].value=0
_actor=[]
def done(matte=False):
 """hand everything drawn so far to the renderer. Metal gets the armour shine; matte=True for skin, cloth and props.
 Call it once per group, e.g. knight then done(), child then done(matte=True)"""
 _actor.append((0 if matte else 1,bake()))
def fireflies(t):
 for j in range(220):
  p=arr([6*sin(j*77+t*.098),1.52+1.49*sin(j*3.23+t*.49),3.7*cos(j*22.3)]);faces.append((p,p+X*.012,p+Y*.014,(4,1,0)))
def shoot(t,eye,target,zoom=1.,rings=()):
 """rings: boot contacts (x,z,time,strength) already in the past; the last 12 are shown as ripples"""
 eye=arr(eye,float);target=arr(target,float);front=unit(target-eye);right=unit(np.cross(front,Y));up=np.cross(right,front)
 for k,v in (('eye',eye),('right',right),('up',up),('front',front)):prog[k].value=tuple(v)
 prog['time'].value=t;prog['light'].value=0;prog['zoom'].value=zoom
 G=np.zeros((12,4),'f4');G[:,2]=-99
 for i,e in enumerate(list(rings)[-12:]):G[i]=e
 prog['rings'].write(G.tobytes());maps[2].use(2);depth.use(0)
 for mode,buf in ((1,shadow),(2,maps[0]),(0,fb)):
  buf.use();buf.clear(.59,.71,.64);prog['passID'].value=mode;(maps[3] if mode==0 else maps[2]).use(3)
  for k,o in [(0,scene)]+_actor+([(2,water)] if mode==0 else []):prog['moving'].value=k;o.render()
 for _,a in _actor:a.release()
 _actor.clear()
 im=Image.frombytes('RGB',fb.size,fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 return ImageChops.screen(im,im.resize((360,150)).point([max(0,i-142) for i in range(256)]*3).filter(ImageFilter.GaussianBlur(3)).resize(im.size))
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
 SEC=6;EV=contacts(SEC);print(ctx.info['GL_RENDERER'],len(EV),'steps',flush=True)
 def frame(t):
  loc,c=where(t);K.draw(K.walk(c),loc,f,t,swing=.05+.09*sin(4*pi*c));fireflies(t);done()
  eye=arr([loc[0]*.64-1.65,1.37+.66*cos(t*.85),6.09+.54*cos(t)]);return shoot(t,eye,loc*.81+Y*.91,1.,[e for e in EV if e[2]<=t])
 if sys.argv[1:]==['full']:
  os.makedirs('frames',exist_ok=True)
  for i in range(SEC*FPS):frame(i/FPS).save('frames/f%03d.jpg'%i,quality=96)
 else:
  for i,t in enumerate((0,3,5.5)):frame(t).save('forest-%d.jpg'%i,quality=95)
