# Original 64x64 player skins: two samurai in kabuto with menpo face masks (standard layout, classic 4px arms).
from PIL import Image
import random
R=random.Random(11)
def hx(c):return tuple(int(c[i:i+2],16) for i in (0,2,4))
def faces(u,v,w,h,d):
 return {'top':(u+d,v,w,d),'bottom':(u+d+w,v,w,d),'right':(u,v+d,d,h),'front':(u+d,v+d,w,h),'left':(u+d+w,v+d,d,h),'back':(u+2*d+w,v+d,w,h)}
PARTS={'head':(0,0,8,8,8),'hat':(32,0,8,8,8),'body':(16,16,8,12,4),'jacket':(16,32,8,12,4),
 'rarm':(40,16,4,12,4),'rsleeve':(40,32,4,12,4),'larm':(32,48,4,12,4),'lsleeve':(48,48,4,12,4),
 'rleg':(0,16,4,12,4),'rpants':(0,32,4,12,4),'lleg':(16,48,4,12,4),'lpants':(0,48,4,12,4)}
class Skin:
 def __init__(s):s.im=Image.new('RGBA',(64,64),(0,0,0,0))
 def paint(s,part,fn):
  for face,(x0,y0,w,h) in faces(*PARTS[part]).items():
   for y in range(h):
    for x in range(w):
     c=fn(face,x,y,w,h)
     if c:k=1+R.uniform(-.05,.05);s.im.putpixel((x0+x,y0+y),tuple(max(0,min(255,int(a*k))) for a in hx(c))+(255,))
def lam(x,y,lq,lace):
 # lamellar armour: lacquer plates on even rows, coloured lacing on odd rows with knots
 if y%2==0:return lq if x%3 else lace
 return lace
def samurai(name,lq,lace,gold,mask,cloth,teeth='e9e2cf'):
 s=Skin()
 def head(f,x,y,w,h):
  if f=='top':return gold if x in (3,4) or y in (3,4) and x%2 else lq
  if f=='bottom':return '141214'
  if f=='front':
   if y==0:return lq
   if y==1:return gold
   if y==2:return '2a2628'
   if y==3:return '0b0a0c' if x not in (3,4) else mask
   if y==4:return mask
   if y==5:return 'd8d2c4' if x in (1,2,5,6) else mask
   if y==6:return ('0e0c0d' if x in (2,4) else teeth) if 2<=x<=5 else mask
   return mask if 1<=x<=6 else lq
  if y<3:return lq if y else gold
  return lam(x,y,lq,lace)
 s.paint('head',head)
 # hat layer: turned-back flaps at the brow and a flared neck guard
 s.paint('hat',lambda f,x,y,w,h:(lq if f=='front' and x in (0,7) and 1<=y<=3 else None) if f=='front' else
  (lam(x,y,lq,lace) if f in ('left','right','back') and y>=4 else None))
 def body(f,x,y,w,h):
  if f=='top':return lq
  if f=='bottom':return cloth
  if y<2:return lq if not (f=='front' and x in (3,4) and y==1) else gold
  if y==8:return '2c2420' if f!='front' or x not in (3,4) else gold
  if y>8:return lam(x,y,lq,lace)
  return lam(x,y,lq,lace)
 s.paint('body',body)
 def arm(f,x,y,w,h):
  if f=='top':return lq
  if f=='bottom':return '2e221b'
  if y>=10:return '2e221b'
  if y>=5:return ('6d7178' if (x+y)%3==0 else cloth)
  return cloth
 for p in ('rarm','larm'):s.paint(p,arm)
 # sode shoulder plates on the sleeve layer
 for p in ('rsleeve','lsleeve'):s.paint(p,lambda f,x,y,w,h:(lq if f=='top' else lam(x,y,lq,lace) if f!='bottom' and y<5 else None))
 def leg(f,x,y,w,h):
  if f=='top':return cloth
  if f=='bottom':return 'b9a56d'
  if y==11:return 'e8e2d4' if x%3 else 'b9a56d'
  if y>=7:return ('3a3c40' if x%2 else lq)
  return cloth
 for p in ('rleg','lleg'):s.paint(p,leg)
 # kusazuri skirt plates on the pants layer
 for p in ('rpants','lpants'):s.paint(p,lambda f,x,y,w,h:(lam(x,y,lq,lace) if f not in ('top','bottom') and y<5 else None))
 s.im.save('skins/'+name+'.png')
samurai('Tetsu','3a3430','2d4a7a','c4c7cc','1e1c20','2f3d2c')

# ---- Kage: detailed samurai (dark steel lamellar, gold trim, oni menpo, red torn cape), all overlay layers used ----
ST,SM,SD,BK,CL,CL2='8d929a','5e636b','33363c','17171b','222227','2e2e34'
G,GD,GL='d6aa45','8f6a22','f2d27a';RD,RDD,RDL='a3201e','6b1312','c8382f';OR,OR2,TE='ffb347','ff6a1a','e6dfcc'
def lam2(x,y):return (SD if x%3==1 else ST) if y%2==0 else SM
def OUT(part):return 'right' if part.startswith('r') else 'left'
k=Skin()
FACE=[[SD]*8,[BK]*8,[SM,BK,BK,SM,SM,BK,BK,SM],[SD,OR2,OR,SD,SD,OR,OR2,SD],[SD,SM,SM,ST,ST,SM,SM,SD],
 [SD,SM,BK,BK,BK,BK,SM,SD],[SD,BK,TE,BK,TE,TE,BK,SD],[SD,SM,SD,TE,BK,SD,SM,SD]]
def khead(f,x,y,w,h):
 if f=='front':return FACE[y][x]
 if f=='top':return SD
 if f=='bottom':return BK
 return SD if y<2 else lam2(x,y)
k.paint('head',khead)
def khat(f,x,y,w,h):
 # helmet shell: sparse like library skins - bowl rim, visor, flared shikoro with jagged hem
 if f=='bottom':return None
 if f=='top':return G if 3<=x<=4 and 2<=y<=5 else GL if x in (3,4) else None if (x in (0,7) and y in (0,7)) else (ST if (x+y)%2==0 else SM)
 if f=='front':
  if y==0:return GL if x in (3,4) else ST if 1<=x<=6 else None
  if y==1:return GL if x in (1,6) else G
  if x in (0,7) and 2<=y<=4:return G if y==2 else SM
  return None
 front_col=(f=='right' and x==7) or (f=='left' and x==0)
 if y==0:return GL if x%3==0 else ST
 if y==1:return G
 if front_col:return G if y<=3 else None
 if y==7:return GD if (x+(f=='back'))%2==0 else None   # jagged hem
 if y==6:return G
 return lam2(x,y)
k.paint('hat',khat)
def kbody(f,x,y,w,h):
 if f=='top':return CL if x in (3,4) else RD
 if f=='bottom':return CL
 if y==8:return GL if (x+(f=='back'))%2==0 else GD
 if y==11:return G
 if f=='front':
  if y==0:return [RD,RD,CL,G,G,CL,RD,RD][x]
  if y==1:return [RD,G,ST,ST,ST,ST,G,RD][x]
  if y==2:return [RDD,G,G,G,G,G,G,RDD][x]
  if y in (3,4) and x in (2,5):return RD
  return lam2(x,y)
 if y==0:return RD
 if y in (1,2):return G if y==2 else ST
 return lam2(x,y)
k.paint('body',kbody)
def kjacket(f,x,y,w,h):
 # raised do (chest plate), tassels and kusazuri skirt with a ragged hem; empty elsewhere
 if f in ('top','bottom'):return None
 if f=='front':
  if y==1 and 1<=x<=6:return GL if x in (1,6) else ST
  if y==2 and 1<=x<=6:return G
  if 3<=y<=6 and 1<=x<=6 and x not in (2,5):return GL if x in (1,6) and y==3 else lam2(x,y)
  if 3<=y<=7 and x in (2,5):return RDL if y==3 else RD if y<7 else RDD
  if y==8:return GL if x%2==0 else GD
 if f=='back' and y<=7:return None
 if y==8:return GL if x%2==0 else GD
 if 9<=y<=10:return GL if y==9 and x%2==0 else lam2(x,y)
 if y==11:return G if (x+(f in ('left','right')))%2==0 else None
 return None
k.paint('jacket',kjacket)
def karm(f,x,y,w,h):
 if f=='top':return CL
 if f=='bottom':return SD
 if y<5:return SD if (x+y)%2==0 else CL
 if y in (5,9):return G
 if y<9:return ST if x%2==0 else SM
 return SM if y==10 and x%2==0 else SD
for p in ('rarm','larm'):k.paint(p,karm)
for p in ('rsleeve','lsleeve'):
 def ks(f,x,y,w,h,o=OUT(p),inner=('left' if p[0]=='r' else 'right')):
  # kote: raised bands and a ragged plate edge at the wrist only; sode is the separate 3D plate
  if f in ('bottom','top') or f==inner:return None
  if y==0:return GL if x%2==0 else G
  if y in (5,9):return G
  if 6<=y<=8 and f in ('front',o) and x%2==1:return ST
  if y==10:return SM if x%2==0 else None
  return None
 k.paint(p,ks)
def kleg(f,x,y,w,h):
 if f=='top':return CL
 if f=='bottom':return BK
 if y<6:return BK if x%3==0 else CL2
 if y==6:return G if x in (0,3) else ST
 if y==7:return SM
 if y in (8,10):return G
 if y==9:return ST if x%2==0 else SM
 return GD if x in (1,2) and f=='front' else BK
for p in ('rleg','lleg'):k.paint(p,kleg)
def kpants(f,x,y,w,h):
 # haidate thigh plates with a jagged hem, raised knee and suneate shin plate
 if f in ('top','bottom'):return None
 if y<=3:return GL if y==0 and x%2==0 else lam2(x,y)
 if y==4:return G if (x+(f=='back'))%2==0 else None
 if f=='front':
  if y==6:return GL if x in (1,2) else G
  if 7<=y<=10 and x in (1,2):return ST if y%2 else SM
 return None
for p in ('rpants','lpants'):k.paint(p,kpants)
k.im.save('skins/Kage.png')
# torn red cape, 32x32 texture laid out like the Minecraft cape (front 1,1 / back 12,1, 10x20, 1 px sides)
c=Image.new('RGBA',(32,32),(0,0,0,0))
torn=[R.randint(13,20) for _ in range(10)]
for x in range(10):
 for y in range(20):
  if y>torn[x]:continue
  col=RDD if x in (2,6) else RDL if x in (0,4,8) and y<12 else RD
  if y==torn[x] and R.random()<.5:col=RDD
  k_=1+R.uniform(-.06,.06);px=tuple(max(0,min(255,int(a*k_))) for a in hx(col))+(255,)
  c.putpixel((1+x,1+y),px);c.putpixel((12+x,1+y),px)
for y in range(20):
 for (x0,xi) in ((0,0),(11,9)):
  if y<=torn[xi]:c.putpixel((x0,1+y),hx(RDD)+(255,))
for x in range(10):c.putpixel((1+x,0),hx(RD)+(255,));c.putpixel((11+x,0),hx(RDD)+(255,))
c.save('skins/cape.png')
