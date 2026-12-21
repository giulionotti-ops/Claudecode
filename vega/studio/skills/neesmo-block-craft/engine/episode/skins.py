# Original 64x64 player skins (standard layout, classic 4px arms) for the Preceptory episode.
from PIL import Image
import os;os.makedirs("skins",exist_ok=True)
import random
R=random.Random(7)
def hx(c):return tuple(int(c[i:i+2],16) for i in (0,2,4))
def faces(u,v,w,h,d):
 return {'top':(u+d,v,w,d),'bottom':(u+d+w,v,w,d),'right':(u,v+d,d,h),'front':(u+d,v+d,w,h),'left':(u+d+w,v+d,d,h),'back':(u+2*d+w,v+d,w,h)}
PARTS={'head':(0,0,8,8,8),'hat':(32,0,8,8,8),'body':(16,16,8,12,4),'jacket':(16,32,8,12,4),
 'rarm':(40,16,4,12,4),'rsleeve':(40,32,4,12,4),'larm':(32,48,4,12,4),'lsleeve':(48,48,4,12,4),
 'rleg':(0,16,4,12,4),'rpants':(0,32,4,12,4),'lleg':(16,48,4,12,4),'lpants':(0,48,4,12,4)}
class Skin:
 def __init__(s):s.im=Image.new('RGBA',(64,64),(0,0,0,0))
 def px(s,x,y,c,j=.05,a=255):
  if c is None:return
  k=1+R.uniform(-j,j);s.im.putpixel((x,y),tuple(max(0,min(255,int(ch*k))) for ch in hx(c))+(a,))
 def paint(s,part,fn,only=None):
  for face,(x0,y0,w,h) in faces(*PARTS[part]).items():
   if only and face not in only:continue
   for y in range(h):
    for x in range(w):
     c=fn(face,x,y,w,h)
     if c:s.px(x0+x,y0+y,*(c if isinstance(c,tuple) else (c,)))
 def save(s,n):s.im.save('skins/'+n+'.png')
def mail(x,y,base='8f949b',dark='5d6168'):return dark if (x+2*y)%4==0 or (x+y)%2==0 and y%2 else base
def helm(face,x,y,w,h,iron,trim,slit='14131a',cross=None):
 edge=x in (0,w-1) and face in ('front','back','left','right')
 c=iron
 if face=='top':
  if x in (0,w-1) or y in (0,h-1):c=trim
  return c
 if y==h-1:return trim
 if face=='front':
  if cross and x in (3,4) and y<7:return cross
  if y==3 and x not in (3,4):return slit
  if y==2 and x not in (3,4):return '5a5e66'
  if y in (5,6) and x in (1,6):return slit
  if y==5 and x in (2,5):return slit
 if face in ('left','right') and y in (4,5) and x in (2,4):return '3f4249'
 if y==0:return trim
 return ('d0d3d8' if edge and y<3 else c)
def surcoat(face,x,y,w,h,cloth,cross,belt='5a3a22',buckle='c9a040'):
 if face=='top':return mail(x,y)
 if face=='bottom':return cloth
 if y==8:return buckle if face=='front' and x in (3,4) else belt
 if face in ('front','back') and cross:
  if x in (3,4) and 1<=y<=7 or y in (3,4) and 1<=x<=6:return cross
 if y==0 and face in ('front','back'):return mail(x,y)
 return cloth
def arm(face,x,y,w,h,top,mid,glove):
 if face=='top':return top
 if face=='bottom':return glove
 if y<3:return top
 if y>=10:return glove
 return mail(x,y)
def leg(face,x,y,w,h,cloth,boot):
 if face=='top':return cloth
 if face=='bottom':return '2a1d16'
 if y<4:return cloth
 if y>=10:return boot
 return mail(x,y)
def knight(name,cloth,cross,iron,trim,arm_top,cross_on_helm=None,boot='3a2a20'):
 s=Skin()
 s.paint('head',lambda f,x,y,w,h:helm(f,x,y,w,h,iron,trim,cross=cross_on_helm))
 # hat layer: flared rim and a crest ridge
 s.paint('hat',lambda f,x,y,w,h:trim if (f!='top' and f!='bottom' and y==7) else (trim if f=='top' and x in (3,4) else None))
 s.paint('body',lambda f,x,y,w,h:surcoat(f,x,y,w,h,cloth,cross))
 for p in ('rarm','larm'):s.paint(p,lambda f,x,y,w,h:arm(f,x,y,w,h,arm_top,None,'4a3324'))
 for p in ('rleg','lleg'):s.paint(p,lambda f,x,y,w,h:leg(f,x,y,w,h,cloth,boot))
 # surcoat skirt flares over the thighs on the pants layer
 for p in ('rpants','lpants'):s.paint(p,lambda f,x,y,w,h:(cloth if y<4 and f not in ('top','bottom') else None))
 # mantle drape over the shoulders on the sleeve layer
 for p in ('rsleeve','lsleeve'):s.paint(p,lambda f,x,y,w,h:(arm_top if (y<2 and f not in ('bottom',)) or f=='top' else None))
 s.save(name)
knight('Aldric','e9e4d8','b3262a','a4a8af','c9a040','e9e4d8',cross_on_helm='c9a040')
knight('Tomas','2f2a28','b3262a','7b8088','545961','3a3330')
# the king's soldier: open kettle helm, face showing, blue tabard with gold
s=Skin()
def shead(f,x,y,w,h):
 if f=='top':return '8a8e95'
 if f=='bottom':return '8f949b'
 if y<3:return '9a9ea5' if y else 'c4c7cc'
 if f=='front':
  if y==3:return '7a4b33' if x in (1,2,5,6) else 'c08a68'
  if y==4:return ('ffffff' if x in (1,5) else '2a1d18' if x in (2,6) else 'c08a68')
  if y==5:return 'b07a5a' if x in (3,4) else 'c08a68'
  if y==6:return '6a3d2a' if 2<=x<=5 else 'c08a68'
  return mail(x,y)
 if y<6 and f in ('left','right') and 2<=x<=5:return '4a2e20'
 return mail(x,y)
s.paint('head',shead)
s.paint('hat',lambda f,x,y,w,h:('8a8e95' if y==2 and f not in ('top','bottom') else None))
def tabard(f,x,y,w,h):
 if f=='top':return mail(x,y)
 if y==8:return '3b2618'
 if f in ('front','back') and (x,y) in [(3,2),(4,2),(2,3),(5,3),(3,4),(4,4),(3,5),(4,5)]:return 'e0b84a'
 return '27407f'
s.paint('body',tabard)
for p in ('rarm','larm'):s.paint(p,lambda f,x,y,w,h:('b39a72' if y<10 else '4a3324') if f not in ('top','bottom') else 'b39a72')
for p in ('rleg','lleg'):s.paint(p,lambda f,x,y,w,h:('5b3a28' if y<10 else '2c1f17') if f!='bottom' else '2a1d16')
s.save('Soldier')

# banners (20x40)
import random
for nm,draw in [('Beauceant',lambda x,y:(20,18,18) if y<20 else (235,230,220)),('Cross',lambda x,y:(180,32,38) if (8<=x<=11 and 4<=y<=33) or (12<=y<=15 and 3<=x<=16) else (232,228,216))]:
 im=Image.new('RGB',(20,40))
 for x in range(20):
  for y in range(40):
   c=draw(x,y);k=random.uniform(.94,1.05);im.putpixel((x,y),tuple(min(255,int(a*k)) for a in c))
 im.save('blocks/banner_'+nm+'.png')
