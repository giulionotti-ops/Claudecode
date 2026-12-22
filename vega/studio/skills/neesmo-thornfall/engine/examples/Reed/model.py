"""Thornfall frog. Coordinates in reference pixels, depth positive toward viewer."""
import numpy as np, json,struct,math
from math import sin,cos,pi
A=lambda x:np.asarray(x,float)
def unit(x):return x/max(1e-8,np.linalg.norm(x))
bones=[];nodes=[];verts=[];faces=[];weights=[];colors=[]
def bone(name,p,parent=None):
 i=len(bones);bones.append(A(p));nodes.append(dict(name=name))
 if parent!=None:nodes[parent].setdefault('children',[]).append(i)
 nodes[i]['translation']=((A(p)-(bones[parent] if parent!=None else A([321,1344,0])))*[.00165,-.00165,.00165]).tolist()
 return i
def vertex(p,b,c):
 verts.append(p);weights.append([(b,1)] if type(b)==int else b);colors.append(c);return len(verts)-1
def quad(a,b,c,d):faces.extend([(a,b,c),(a,c,d)])
dark='303343';scale='444859';silver='575b6d';black='181923';cream='c2b5a7';horn='292931';wing='505c70'
def tube(path,b,c=dark,n=10,belly=0,power=1,axis=(0,0,1)):
 P=A([r[:3] for r in path]);rings=[]
 for i,r in enumerate(path):
  t=unit(P[min(i+1,len(P)-1)]-P[max(0,i-1)])
  h=unit(np.cross(axis,t));w=np.cross(t,h)
  row=[]
  for j in range(n):
   a=2*pi*j/n
   f=lambda u:np.sign(u)*abs(u)**power
   v=P[i]+h*r[3]*f(cos(a))+w*r[-1]*f(sin(a))
   col=cream if belly and cos(a)>belly else c
   row.append(vertex(v,b[i] if isinstance(b,list) and not isinstance(b[0],tuple) else b,col))
  if i:
   for j in range(n):quad(prev[j-1],prev[j],row[j],row[j-1])
  prev=row;rings.append(row)
 for row in (rings[0][::-1],prev):
  for j in range(2,n):faces.append((row[0],row[j-1],row[j]))
 return rings
def spike(p,q,r,b,c=scale,bend=0):
 p=A(p);q=A(q);m=.45*p+.55*q+[0,bend,0]
 tube([(*p,r),(*m,r*.58),(*q,.35)],b,c,7)
def oval(p,r,b,c=scale,n=10):
 x,y,z=p;l,h,w=r
 tube([(x+l*sin(a),y,z,max(.1,h*cos(a)),max(.1,w*cos(a))) for a in np.linspace(-1.54,1.54,7)],b,c,n)
def blend(i,j,u=.5):return [(i,1-u),(j,u)]
jade='409d85';mint='75be96';pine='215c51';ink='231c28';sand='e4c28d';linen='f3e7d2';shade='b9ad9e';hide='845338';red='68362a';gold='f6c552';moss='587445'
def line(points,b,c,r=3):
 tube([(*p,r) for p in points],b,c,6,axis=(0,0,1) if abs(unit(A(points[-1])-A(points[0]))[2])<.95 else (1,0,0))
def stack(rows,b,c,n=18):
 return tube([(321,y,z,x,d) for y,z,x,d in rows],b,c,n)
def spiral(x,y,z,r,b,c):
 line([(x+r*t*cos(t*9),y+r*t*sin(t*9),z) for t in np.linspace(.08,1,25)],b,c,2.4)
hips=bone('Hips',(321,684,0));sp=bone('Spine',(321,624,0),hips);ch=bone('Chest',(321,510,0),sp);ne=bone('Neck',(321,401,0),ch);head=bone('Head',(321,337,18),ne);jaw=bone('Jaw',(321,309,20),head)
stack([(375,0,43,42),(396,0,83,56),(431,0,116,76),(482,0,109,78),(560,0,89,65),(623,0,73,60),(689,0,90,68),(746,0,87,68)],[ne,ch,ch,ch,sp,sp,hips,hips],jade)
stack([(319,15,62,54),(353,7,53,50),(379,0,47,45),(419,0,72,57)],[head,ne,ne,ch],jade)
stack([(314,39,65,56),(352,32,49,39),(387,28,40,34),(420,30,62,43),(464,35,80,48),(510,32,37,48)],[head,ne,ne,ch,ch,ch],sand)
stack([(225,7,25,32),(234,10,57,51),(260,21,76,68),(289,27,83,80),(307,27,84,81),(312,25,79,73)],head,jade,24)
oval((321,304,21),(79,21,72),head,pine,20)
stack([(304,26,82,82),(314,27,81,80),(333,25,59,65),(345,20,43,42)],jaw,sand,24)
# mouth, lip and nostrils
for y,c,r in [(302,ink,6),(303,'974e4e',3.6)]:
 line([(321+80*sin(t),y+7*sin(t)**2,(28 if r==6 else 31)+82*cos(t)) for t in np.linspace(-1.36,1.36,23)],head,c,r)
for s in (-1,1):
 x=321+s*57
 oval((x,250,42),(27,30,36),head,pine,14)
 oval((x,250,59),(24,26,26),head,ink,16)
 eye=bone('Eye.'+str(s),(x,250,62),head)
 oval((x,248,67),(21,21,20),eye,gold,16)
 oval((x,245,86),(14,6,3),eye,ink,14)
 oval((x-6,241,89),(3,3,2),eye,linen,8)
 line([(x-s*12,269,75),(x-s*7,281,73),(x-s*3,294,84)],head,pine,2.3)
 oval((321+s*11,269,97),(3,4,3),head,pine,8)
 for j in range(4):oval((321+s*(8+j*6),234+j*4,61+j*6),(3,4,3),head,pine,6)
spiral(345,355,69,13,ne,pine)
spiral(352,452,84,17,ch,red);spiral(375,429,69,19,ch,red)
# linen layers
for i in range(8):
 y=472+i*23;r=111-i*5;d=84-i*3
 b=ch if i<3 else sp
 stack([(y,0,r,d),(y+28,0,r-2,d-1)],b,shade)
 for side in (-1,1):
  pts=[]
  for t in np.linspace(-pi,pi,33):
   pts.append((321+(r+1)*sin(t),y+12+side*17*sin(t), (d+1)*cos(t)))
  tube([(*p,11,4) for p in pts],b,linen if side==1 else 'd8cfc0',6)
# shoulder bridge
tube([(248,409,-44,23,9),(246,393,0,23,9),(245,409,44,23,9)],ch,'985635',8,axis=(0,1,0))
# baldric
for back in (1,-1):
 path=[(245,405,38),(261,444,66),(288,479,92),(326,516,95),(368,551,80),(391,588,43),(399,611,12)]
 for delta,c,r in [(0,ink,25),(5,'9f5737',20)]:
  tube([(x,y,back*(z+delta),r,7) for x,y,z in path],[ch]*4+[sp]*3,c,8)
 for j in range(14):
  t=j/14*5;i=int(t);x,y,z=A(path[i])*(1-t+i)+A(path[i+1])*(t-i)
  line([(x-11,y+3,back*(z+11)),(x-3,y+10,back*(z+13))],ch if j<9 else sp,'d89b60',2)
# skirt panels
stack([(665,0,76,61),(731,0,104,75),(845,0,117,84),(965,0,121,88),(1010,0,109,76)],hips,'374434')
def panel(theta,y,r,d,half,L,c,b):
 rows=[]
 for t in [0,.38,.76,1]:
  row=[]
  for u in [-1,0,1]:
   a=theta+u*half*(1-.94*t**3)-.34*t
   row.append(vertex((321+(r+32*t)*sin(a),y+t*L-abs(u)*10,(d+23*t)*cos(a)),b,c if u else ''.join('%02x'%min(255,v+19) for v in bytes.fromhex(c))))
  if rows:
   for j in range(2):quad(rows[-1][j],row[j],row[j+1],rows[-1][j+1])
  rows.append(row)
 return rows
for j in range(24):
 a=j*pi/12;L=365+51*sin(j*4)+19*cos(j*2)
 rows=panel(a,711,111,88,.235,L,[moss,'394e32','718549'][j%3],hips)
 line([verts[row[1]] for row in rows],hips,'30462e',2)
for j in range(8):
 a=(j-.5)*pi/4;L=330+47*cos(j*3)
 rows=panel(a,699,119,99,.405,L,['866347','926f50'][j%2],hips)
 v=[A(verts[row[1]])+[sin(a)*3,0,cos(a)*3] for row in rows]
 line(v,hips,'5b3929',1.8)
 for k in range(8):
  t=k/8*2.7;i=int(t);p=v[i]*(1-t+i)+v[i+1]*(t-i)
  q=A([cos(a)*7,4*(-1)**k,-sin(a)*7]);line([p-q,p+q],hips,'432e24',1.9)
stack([(631,0,81,69),(645,0,92,76),(693,0,103,84),(708,0,101,80)],hips,red)
for y in [641,694]:stack([(y,0,93+(y-641)*.21,78+(y-641)*.16),(y+7,0,94+(y-641)*.21,79+(y-641)*.16)],hips,'482624')
for r,z,c in [(32,92,ink),(28,98,gold),(19,103,hide),(13,109,'ffde87')]:oval((321,673,z),(r,r,8),hips,c,14)
for x,y,z in [(215,691,56),(242,704,78),(207,736,66),(434,730,40),(451,753,49)]:
 line([(x, y-20,z),(230 if x<300 else 413,669,44),(255 if x<300 else 389,652,28)],hips,hide,4)
 oval((x,y,z),(21,25,20),hips,'c88350')
 oval((x,y-24,z),(7,6,6),hips,red,7)
for i in range(5):oval((402+6*i,619+i*23,36),(19,26,24),sp if i<2 else hips,red if i%2 else hide)
def wraps(P,Q,r,R,b,count):
 P=A(P);Q=A(Q);v=Q-P;h=unit(np.cross(v,[0,0,1]))
 for i in range(count):
  t=i/count;u=(i+1.14)/count;p=P+t*v;q=P+u*v;w=r+t*(R-r);z=r+u*(R-r)
  tube([(*p,w),(*q,z)],b,linen if i%2 else 'd7cbb9',10)
  line([p-h*w*.85+[0,0,w*.5],(p+q)/2+[0,0,w],q+h*z*.8+[0,0,z*.55]],b,'988778',1.8)
for s,name in [(-1,'R'),(1,'L')]:
 x=321+s*65
 thigh=bone('Thigh.'+name,(x,704,0),hips);knee=bone('Shin.'+name,(x,1037,19),thigh);ankle=bone('Foot.'+name,(x,1241,0),knee)
 tube([(x,719,0,45),(x+s*17,888,0,43),(x,1037,19,30),(x,1117,0,23),(x,1207,-7,15),(x,1257,0,22),(x+s*9,1286,19,40,47)],[thigh,thigh,blend(thigh,knee),knee,knee,ankle,ankle],jade,12)
 if s<0:wraps((x,1116,0),(x,1205,-6),24,17,knee,6)
 oval((x+s*11,1286,32),(47,26,60),ankle,jade)
 toes=bone('Toes.'+name,(x,1300,62),ankle)
 for j in range(3):
  X=x+s*(12+j*52);Z=150-19*j*j
  tube([(x+s*(j*17-11),1285,37,22),(X-s*15,1316,Z-26,15),(X,1326,Z,13)],toes,jade,10,axis=(0,1,0))
  oval((X,1327,Z),(22,16,24),toes,gold,10)
  if j:
   a=vertex((x+s*13,1286,42),toes,jade);b=vertex((X,1326,Z),toes,jade);c=vertex((X-s*29,1328,Z+j*16-15),toes,mint);d=vertex((X-s*52,1326,150-19*(j-1)**2),toes,jade);quad(a,b,c,d)
 right=s<0
 U=(213,489,0) if right else (424,439,0);E=(166,618,5) if right else (536,490,7);Wrist=(131,754,27) if right else (580,385,67)
 upper=bone('UpperArm.'+name,U,ch);lower=bone('Forearm.'+name,E,upper);hand=bone('Hand.'+name,Wrist,lower)
 mid=(A(E)+A(U))/2;mid2=(A(E)+A(Wrist))/2
 tube([(*U,43),(*mid,28),(*E,18),(*mid2,24),(*Wrist,13)],[upper,upper,blend(upper,lower),lower,hand],jade,12)
 oval(U,(43,47,45),upper,jade)
 wraps(mid,E,29,20,upper,4);wraps(E,A(Wrist)*.88+A(E)*.12,23,16,lower,7)
 spiral(U[0],U[1],46,19,upper,pine)
 if right:
  tube([(*Wrist,14),(121,802,38,21),(120,835,43,26,15)],hand,jade)
  for j in range(3):
   X=101+19*j;Y=912-10*j
   finger=bone('Finger'+str(j),[X,829,42],hand)
   tube([(X,824,43,10),(X-4,870-j*8,52,7),(X+5,Y,62,7)],finger,jade,8)
   oval((X+6,Y,62),(8,13,9),finger,gold,8)
  tube([(134,804,40,13),(152,830,47,8),(149,859,52,5)],hand,mint)
  oval((149,860,52),(6,10,6),hand,gold)
 else:
  tube([(*Wrist,15),(579,345,74,25),(562,303,79,22),(555,284,83,13)],hand,mint)
  for j in range(3):
   y=282+j*16
   tube([(562,y+9,84,10),(546,y,105,9),(529,y+11,102,7),(527,y+18,90,6)],hand,mint,8)
   oval((527,y+19,90),(7,8,7),hand,gold,8)
  staff=bone('Staff',(544,310,86),hand)
# thornwood staff
path=[(557,1342,24),(545,1298,25),(568,1171,27),(558,1093,32),(573,1060,36),(550,1012,40),(570,951,45),(553,878,48),(561,795,52),(545,721,58),(557,663,62),(548,589,65),(535,483,74),(551,420,78),(531,360,81),(547,298,86),(550,241,88)]
tube([(*p,22 if i==0 else 13+3*sin(i)) for i,p in enumerate(path)],staff,'81502e',9)
for i in range(3):
 line([(x+10*sin(j*2+i*2),y,z+10*cos(j*2+i*2)) for j,(x,y,z) in enumerate(path)],staff,['ba7941','593424','a46031'][i],3)
for i in range(7,11): wraps(path[i],path[i+1],18,19,staff,4)
for j in range(2):
 tube([(549,679,74,12,4),(494+27*j,782,68,10,4),(479+33*j,850,64,9,3),(499+23*j,919,63,5,3),(505+7*j,945+j*52,65,.4)],staff,'cfb988',6)
for x,y,z in path[2:7]:spike((x,y,z),(x+18,y-25,z),9,staff,hide)
tube([(551,263,85,11),(538,230,90,26),(542,193,85,39),(513,126,76,6)],staff,'c38c38',6)
tube([(543,218,87,14),(573,185,83,19),(592,142,78,1)],staff,'f3bf52',5)
line([(513,131,82),(530,185,123),(547,210,118),(541,237,112),(553,253,90)],staff,red,4)
for i in range(3):oval((549,251+i*9,88),(21-i,6,20),staff,hide)
# flat normals, double-sided membranes, normalized skinning
p=(A(verts)-[321,1344,0])*[.00165,-.00165,.00165];F=np.array(faces);tri=p[F]
n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(n,axis=1)
ok=length>1e-10;F=F[ok];n=n[ok]/length[ok,None];idx=F.flatten()
J=np.zeros((len(p),4),'u1');W=np.zeros_like(J,float)
for i,ww in enumerate(weights):
 for j,(b,w) in enumerate(ww):J[i,j]=b;W[i,j]=w
assert np.allclose(W.sum(1),1)
C=(A([list(bytes.fromhex(c)) for c in colors])/255)**2.2
buf=bytearray();views=[];acc=[]
def add(x,typ='VEC3',byte=False):
 x=np.array(x,'u1' if byte else '<f4');i=len(acc)
 views.append(dict(buffer=0,byteOffset=len(buf),byteLength=x.nbytes));buf.extend(x.tobytes())
 a=dict(bufferView=i,componentType=5121 if byte else 5126,count=len(x),type=typ)
 if i==0:a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
 acc.append(a);return i
attrs=dict(POSITION=add(p[idx]),NORMAL=add(n.repeat(3,0)),COLOR_0=add(C[idx]),JOINTS_0=add(J[idx],'VEC4',True),WEIGHTS_0=add(W[idx],'VEC4'))
M=np.tile(np.eye(4),(len(bones),1,1));M[:,3,:3]=-(A(bones)-[321,1344,0])*[.00165,-.00165,.00165]
skin=dict(joints=list(range(len(bones))),skeleton=0,inverseBindMatrices=add(M,'MAT4'))
nodes.append(dict(name='Reed',mesh=0,skin=0))
g=dict(asset=dict(version='2.0',generator='Thornfall Creature Studio'),scene=0,scenes=[dict(nodes=[0,len(bones)])],nodes=nodes,meshes=[dict(primitives=[dict(attributes=attrs,material=0)])],materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.85))],skins=[skin],buffers=[dict(byteLength=len(buf))],bufferViews=views,accessors=acc)
js=json.dumps(g).encode();js+=b' '*(-len(js)%4)
open('Reed.glb','wb').write(struct.pack('<4s4I',b'glTF',2,28+len(js)+len(buf),len(js),0x4e4f534a)+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
print(len(F),'triangles',len(bones),'joints')
