# Wren: original test adventurer (64x64 layered skin), 16x16 face expression sheets drawn over the plain 8x8 face, and a pixel sword sprite.
# Copy this pattern per character: base head front stays plain skin (no eyes/mouth); faces/<expr>.png carry the features.
from PIL import Image
import random,itertools,json,os
os.makedirs("skins",exist_ok=True);os.makedirs("faces/wren",exist_ok=True)
R=random.Random(5)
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
SK,SKD='c99467','a87650';HA,HAH,HAD='4a2f1d','6e4529','33200f'
TU,TUD,TUH='3f6b3a','2c4e2a','5f8f4f';LI='ddd2b6';LE,LED,LEH='6b4426','4a2e1a','8a5a34';GO='d4a640'
TR,TRD='5a4632','45352a';BO,BOD='3b2a1e','2a1d14'
s=Skin()
def head(f,x,y,w,h):
 if f=='top':return HA if (x+y)%3 else HAD
 if f=='bottom':return SKD
 if f=='front':return HA if y==0 or (y==1 and x%3!=1) else SK
 if f=='back':return HA if y<7 or (y==7 and x%2) else SK
 return HA if y<3 or (y==3 and x%2) else SKD if (y==4 and x in (3,4)) else SK
def hat(f,x,y,w,h):
 if f=='top':return HAH if (x*3+y*5)%7==0 else None
 if f=='front':return (HAH if x%3==0 else HA) if y==0 and x not in (2,6) else None
 if f=='back':return (HAH if (x+y)%4==0 else HA) if y<5 and (x+y)%3 else HAD if y==5 and x%2 else None
 if f in('left','right'):return (HA if (x+y)%2 else HAH) if y<2 else HA if y==2 and x%3==0 else None
def body(f,x,y,w,h):
 if f=='top':return TU
 if f=='bottom':return TR
 if y in(8,9):return GO if f=='front' and x in(3,4) else LE
 if f=='front' and y<3 and x in(3,4) and y<=2-abs(x-3.5)+1.5:return LI
 return TUD if y>=10 else TU
def jacket(f,x,y,w,h):
 if f in('top','bottom'):return None
 if y==8:return GO if f=='front' and x in(3,4) else LEH
 if y==9:return GO if f=='front' and x in(3,4) else LED
 if y==11 and x%2==0:return TUD
 if f=='front':
  if x+y==7:return LEH
  if x+y==8:return LED
  if y==0 and x in(2,5):return LI
 if f=='back':
  if x==y:return LE
  if x==y+1:return LED
 return None
def arm(f,x,y,w,h):
 if f=='top':return TU
 if f=='bottom':return SKD
 if y<4:return TUD if y==3 else TU
 if y<6:return LI
 if 8<=y<=10:return LE
 return SKD if y==11 else SK
def sleeve(f,x,y,w,h):
 if f in('top','bottom'):return None
 if y==0:return TUH if (x+(f=='back'))%2 else None
 if y==4:return LI if x%2==0 else 'efe6cf'
 if y==5:return 'bfb497' if x%2 else None
 if y==8:return LEH
 if y==10:return LED
 if y==9 and f=='front' and x in(1,2):return GO
 return None
def leg(f,x,y,w,h):
 if f=='top':return TR
 if f=='bottom':return BOD
 if y<8:return TRD if (y==7) else TR
 return BOD if y==11 else BO
def pants(f,x,y,w,h):
 if f in('top','bottom'):return None
 if y==7:return LEH if x%2==0 else LE
 if y==8:return LE if x%2 else None
 if f=='front' and y in(5,6) and x in(1,2):return '6e5a42'
 if y==0 and x%3==0:return TUD
 return None
for p,fn in[('head',head),('hat',hat),('body',body),('jacket',jacket),('rleg',leg),('lleg',leg),('rpants',pants),('lpants',pants)]:s.paint(p,fn)
for p in('rarm','larm'):s.paint(p,arm)
for p in('rsleeve','lsleeve'):s.paint(p,sleeve)
s.im.save('skins/wren.png')
s.im.resize((512,512),Image.NEAREST).save('skins/wren_x8.png')
# ---- face sheets: 16x16, transparent, drawn over the plain skin face ----
EW,PU,LA,BR,MO,TE,NO='f4f1e8','2a1b12','1c120c','3a2414','5e2a22','f1ebdd','b78457'
def face(eyes='open',look=(0,0),brows='mid',mouth='closed'):
 im=Image.new('RGBA',(16,16),(0,0,0,0));P=lambda x,y,c:im.putpixel((x,y),hx(c)+(255,))
 for x in(7,8):P(x,11,NO)
 dx,dy=look
 for i,ex in enumerate((2,10)):
  inner=3 if i==0 else 0
  if eyes=='closed':
   for x in range(ex,ex+4):P(x,9,LA)
   P(ex+(0 if i==0 else 3),10,LA)
  else:
   top={'wide':7,'open':8,'half':9}[eyes]
   for y in range(top,10):
    for x in range(ex,ex+4):P(x,y,EW)
   px=ex+1+dx;py=9 if eyes=='half' or dy>0 else top if eyes=='wide' and dy<0 else 8
   for y in range(max(top,py),min(10,py+2)):
    for x in(px,px+1):P(x,y,PU)
   if eyes=='wide':P(px+1,8,'ffffff')
   for x in range(ex,ex+4):P(x,top-1,LA)
  for k in range(4):
   d=abs(k-inner);y={'mid':5,'up':4,'down':6}.get(brows,5)
   if eyes=='wide':y=min(y,top-2) if eyes!='closed' else y
   if brows=='angry':y=5+(1 if d<=1 else 0)
   if brows=='sad':y=5-(1 if d<=1 else 0)
   P(ex+k,y,BR)
 m={'closed':[(6,12),(7,12),(8,12),(9,12)],
    'smile':[(5,11),(10,11),(6,12),(7,12),(8,12),(9,12)],
    'grin':[(5,11),(10,11)]+[(x,y) for x in range(6,10) for y in(12,13)],
    'o':[(x,y) for x in range(6,10) for y in(12,13,14)],
    'open':[(x,y) for x in range(6,10) for y in(12,13)],
    'wide':[(x,y) for x in range(5,11) for y in(12,13)],
    'mid':[(x,12) for x in range(6,10)]+[(7,13),(8,13)],
    'tight':[(6,12),(7,12),(8,12),(9,12),(10,11)],
    'sad':[(5,13),(10,13),(6,12),(7,12),(8,12),(9,12)]}[mouth]
 for x,y in m:P(x,y,MO)
 if mouth in('grin','wide','open'):
  for x in range(6 if mouth!='wide' else 5,10 if mouth!='wide' else 11):P(x,12,TE)
 if mouth=='o':
  for x,y in((6,12),(9,12),(6,14),(9,14)):im.putpixel((x,y),(0,0,0,0))
  P(7,13,'3a1712');P(8,13,'3a1712')
 return im
EXPR={'neutral':('open',(0,0),'mid','closed'),'blink':('closed',(0,0),'mid','closed'),'look_side':('open',(1,0),'mid','closed'),
 'look_down':('half',(0,1),'mid','closed'),'surprise':('wide',(0,0),'up','o'),'focus':('half',(0,1),'angry','tight'),
 'focus_blink':('closed',(0,0),'angry','tight'),'grin':('open',(0,0),'up','grin'),'smile':('open',(0,0),'mid','smile'),
 'smile_blink':('closed',(0,0),'mid','smile'),'talk_open':('open',(0,0),'up','open'),'talk_wide':('open',(0,0),'up','wide'),
 'talk_mid':('open',(0,0),'mid','mid'),'talk_o':('open',(0,0),'mid','o'),'talk_closed':('open',(0,0),'mid','closed'),
 'proud':('open',(-1,0),'up','smile'),'sad':('open',(0,1),'sad','sad')}
sheet=Image.new('RGBA',(16*len(EXPR),16),hx(SK)+(255,))
for i,(n,a) in enumerate(EXPR.items()):
 im=face(*a);im.save('faces/wren/'+n+'.png');sheet.alpha_composite(im,(16*i,0))
sheet.resize((sheet.width*10,160),Image.NEAREST).save('faces/sheet_x10.png')
json.dump({},open('faces/.ok','w'))
# ---- sword sprite 16 tall: blade up (y=0 tip), grip at bottom ----
SW=Image.new('RGBA',(7,18),(0,0,0,0));Q=lambda x,y,c:SW.putpixel((x,y),hx(c)+(255,))
Q(3,0,'e8eef2')
for y in range(1,11):Q(2,y,'9aa6b0');Q(3,y,'e8eef2');Q(4,y,'6d7882')
Q(3,11,'c7d0d6')
for x in range(7):Q(x,12,GO if x in(0,6) else 'b8892e' if x%2 else GO)
Q(3,11,'b8892e')
for y in(13,14,15):Q(3,y,LED if y%2 else LE)
Q(3,16,'b02a2a');Q(2,16,GO);Q(4,16,GO);Q(3,17,GO)
SW.save('skins/sword.png');SW.resize((70,180),Image.NEAREST).save('skins/sword_x10.png')
