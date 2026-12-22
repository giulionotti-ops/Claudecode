"""Thornfall dragon. Coordinates in reference pixels, depth positive toward viewer."""
import numpy as np, json,struct,math
from math import sin,cos,pi
A=lambda x:np.asarray(x,float)
def unit(x):return x/max(1e-8,np.linalg.norm(x))
bones=[];nodes=[];verts=[];faces=[];weights=[];colors=[]
def bone(name,p,parent=None):
 i=len(bones);bones.append(A(p));nodes.append(dict(name=name))
 if parent!=None:nodes[parent].setdefault('children',[]).append(i)
 nodes[i]['translation']=((A(p)-(bones[parent] if parent!=None else A([820,530,0])))*[.01,-.01,.01]).tolist()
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
root=bone('Root',[840,400,0]);ch=bone('Chest',[798,381,0],root)
neck=[(732,338,0,72,62),(725,305,0,58,50),(741,266,0,43,38),(760,228,0,34,32),(759,198,0,34,32),(742,176,0,34,34),(720,164,0,29,33)]
N=[ch]
for i,r in enumerate(neck[1:-1]):N.append(bone('Neck'+str(i),r[:3],N[-1]))
head=bone('Skull',[731,165,0],N[-1]);N.append(head)
jaw=bone('Jaw',[727,175,0],head)
# continuous axial mesh from snout base through tail
body=neck[::-1]+[(759,367,0,66,72),(802,388,0,49,60),(845,399,0,46,65),(880,413,0,43,58)]
B=N[::-1]+[ch,blend(ch,root),root,root]
tail=[(909,435,39),(942,455,33),(976,472,27),(1010,484,22),(1045,493,18),(1080,498,15),(1112,499,13),(1143,498,11),(1175,496,9),(1204,496,7),(1230,501,5),(1250,509,.4)]
for i,(x,y,r) in enumerate(tail):
 body.append((x,y,0,r,r*1.13));B.append(bone('Tail%02d'%i,[x-17,y-8,0],B[-1]))
def smooth(P,B):
 out=[];bs=[]
 for i in range(len(P)-1):
  a,b,c,d=[A(P[max(0,min(len(P)-1,k))]) for k in (i-1,i,i+1,i+2)]
  out.extend([b,(9*(b+c)-a-d)/16]);bs.extend([B[i],blend(B[i],B[i+1]) if type(B[i])==type(B[i+1])==int else B[i]])
 return out+[P[-1]],bs+[B[-1]]
P,W=smooth(body,B)
tube(P,W,dark,20,.78)
# articulated ventral scutes and dorsal ridges
for i in range(2,len(P)-1):
 p=A(P[i]);t=unit(A(P[i+1][:3])-A(P[i-1][:3]));h=np.cross([0,0,1],t)
 if i<24:
  rows=[]
  for k in (i-1,i,i):
   q=A(P[k]);row=[]
   for j in range(-3,4):
    a=j*.245;v=q[:3]+h*(q[3]+(1 if k<i else 4 if len(rows)==1 else .5))*cos(a)+[0,0,q[4]*sin(a)]+t*(1-abs(j)/3)*min(13,q[3]*.24)
    row.append(vertex(v,W[k],cream if k<i else 'b2a399' if len(rows)==1 else '665958'))
   rows.append(row)
  for a,b in zip(rows,rows[1:]):
   for j in range(6):quad(a[j],b[j],b[j+1],a[j+1])
 if i%2==0:
  v=p[:3]-h*p[3]*.86;r=min(14,p[3]*.42)
  spike(v,v+t*r*2.35-h*r*1.45,r,W[i],scale,-2)
  for s in (-1,1):
   v=p[:3]-h*p[3]*.65+[0,0,s*p[4]*.6]
   spike(v,v+t*r*1.9-h*r*.65+[0,0,s*r*.55],r*.85,W[i],scale)
# skull
tube([(633,164,0,8,13),(641,163,0,10,19),(663,161,0,11,20),(687,155,0,15,26),(711,150,0,23,35),(735,152,0,27,36),(754,157,0,23,29),(766,160,0,9,16)],head,dark,14,0,.68)
tube([(640,175,0,2,13),(669,171,0,4,20),(709,168,0,6,30),(734,164,0,5,29)],head,black)
tube([(641,178,0,4,12),(652,179,0,7,17),(685,175,0,6,21),(716,174,0,9,29),(734,170,0,7,27)],jaw,cream,12,0,.7)
for s in (-1,1):
 def pt(x,y,z):return (x,y,z*s)
 def thorn(p,q,r,b=head,c=scale,k=0):spike(pt(*p),pt(*q),r,b,c,k)
 oval(pt(645,159,18),(5,3,2),head,black)
 oval(pt(699,149,30),(12,6,3),head,black)
 oval(pt(698,148,34),(6,2.8,1.6),head,'e2f6ff')
 oval(pt(697,148,35.6),(1,2.3,.5),head,black,6)
 thorn((687,147,29),(742,122,40),6,head,silver,1)
 thorn((704,160,31),(771,147,52),9)
 thorn((716,171,28),(757,187,46),8)
 for j in range(4):
  thorn((733+j*6,144+j*12,24),(805+j*7-j*j*3,153+j*23,47-j*3),13,head,scale if j%2==0 else dark,-7)
 for j in range(6):
  x=649+j*10;thorn((x,171-j*.7,15+j*2),(x+1,193-j*.8 if j==0 else 178-j,16+j*2),4 if j==0 else 2.6,head,'efe2c7')
 tube([(*pt(x,y,z),r) for x,y,z,r in [(719,141,23,13),(748,134,30,14),(781,129,38,10),(804,119,43,6),(820,105,44,.3)]],head,horn,9)
 thorn((681,145,13),(711,122,23),6)
for j in range(3):spike((681+19*j,146-6*j,0),(705+j*24,127-9*j,0),7,head,silver)
for s,label in [(-1,'L'),(1,'R')]:
 for hind in (False,True):
  z=78 if hind else 48;name=('Rear' if hind else 'Fore')+label
  path=[(864,395,56,31),(859,406,67,44),(844,420,75,43),(828,435,80,31),(843,450,82,24),(868,468,81,20),(877,478,80,17),(871,496,79,15),(865,515,78,19)] if hind else [(734,336,47,24),(741,357,52,36),(740,386,55,31),(754,414,53,22),(744,434,51,26),(736,451,49,22),(730,470,48,17),(728,492,48,15),(724,514,48,19)]
  path=[(x,y,s*w,r) for x,y,w,r in path]
  a=bone(name+'Upper',path[0][:3],root if hind else ch);b=bone(name+'Lower',path[3][:3],a);d=bone(name+'Hock',path[6][:3],b);e=bone(name+'Foot',path[-1][:3],d)
  tube(path,[a,a,a,blend(a,b),b,b,blend(b,d),d,e],dark,12)
  x=path[-1][0]
  oval((x-8,518,s*z),(28,12,24),e,dark)
  for j in (-1,0,1):
   u=x-28+abs(j)*5;w=s*(z+j*16)
   oval((u,520,w),(17,10,9),e,scale,8)
   spike((u-8,520,w),(u-24,530,w+j*3),7,e,horn,-6)
  spike((x+12,508,s*z),(x+26,522,s*z),6,e,horn,-5)
  if not hind:
   oval((733,364,s*63),(27,37,23),a,dark)
   for j in range(3):
    for k in range(2):
     X=719+j*12;Y=347+k*16+abs(j-1)*5
     spike((X,Y,80*s),(X+4,Y+20,87*s),8,a,scale)
  for j in (1,2,4,5,7):
   X,Y,Z,R=path[j];spike((X-3,Y-6,Z+s*R*.75),(X+R*.5,Y+R*.6,Z+s*R*1.1),R*.33,a if j<3 else b if j<6 else d,scale)
  if not hind:spike((763,420,55*s),(785,391,58*s),10,b,silver,4)
 def V(x,y,z):return A([x,y,s*z])
 start=V(755,322,46);elbow=V(914,262,142);wrist=V(866,94,156)
 arm=bone('Wing'+label,start,ch);fore=bone('Elbow'+label,elbow,arm);hand=bone('Wrist'+label,wrist,fore)
 tube([(*start,22),(*V(826,291,111),17),(*elbow,16),(*V(902,192,149),12),(*wrist,12)],[arm,arm,blend(arm,fore),fore,hand],dark,10)
 oval(wrist,(21,19,17),hand,dark)
 for path in [[(866,94,156,12),(853,70,160,9),(861,53,174,6),(879,47,193,3),(892,51,201,.3)],[(872,96,162,10),(893,86,186,9),(912,91,209,5),(923,104,219,.4)]]:
  tube([(*V(x,y,z),r) for x,y,z,r in path],hand,horn,8)
 tips=[V(788,370,50),V(971,390,155),V(1069,448,216),V(1103,298,284)]
 ctrl=[elbow,V(952,228,166),V(1035,202,249),V(1109,184,316)]
 fingers=[fore]+[bone('Ray'+label+str(i),wrist,hand) for i in range(1,4)]
 def ray(j,t):
  if j==0:return wrist+(elbow-wrist)*t/.6 if t<=.6 else elbow+(tips[0]-elbow)*(t-.6)/.4
  return wrist*(1-t)**2+2*t*(1-t)*ctrl[j]+t*t*tips[j]
 def joint(j,t):return (arm if t<.76 else ch) if j==0 and t>.6 else fingers[j]
 for j in range(1,4):
  tube([(*ray(j,k/20),9*(1-k/20)+.6) for k in range(21)],fingers[j],dark,8)
  for k in range(21):
   t=k/20;row=[]
   for l in range(13):
    u=l/12;v=ray(j-1,t)*(1-u)+ray(j,t)*u
    v+=V(-9*t, -[74,65,112][j-1]*t**4,13*sin(pi*t))*sin(pi*u)**.65
    row.append(vertex(v,blend(joint(j-1,t),joint(j,t),u),wing))
   if k:
    for l in range(12):quad(prev[l],row[l],row[l+1],prev[l+1])
   prev=row
 # inner web
 for k in range(11):
  t=k/10;row=[]
  for l in range(11):
   u=l/10;v=(1-u)*(elbow*(1-t)+tips[0]*t)+u*(start*(1-t)+tips[0]*t)
   row.append(vertex(v,blend(arm,ch,t),wing))
  if k:
   for l in range(10):quad(prev[l],row[l],row[l+1],prev[l+1])
  prev=row
# flat normals, double-sided membranes, normalized skinning
p=(A(verts)-[820,530,0])*[.01,-.01,.01];F=np.array(faces);tri=p[F]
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
M=np.tile(np.eye(4),(len(bones),1,1));M[:,3,:3]=-(A(bones)-[820,530,0])*[.01,-.01,.01]
skin=dict(joints=list(range(len(bones))),skeleton=0,inverseBindMatrices=add(M,'MAT4'))
nodes.append(dict(name='Ashwing',mesh=0,skin=0))
g=dict(asset=dict(version='2.0',generator='Thornfall Creature Studio'),scene=0,scenes=[dict(nodes=[0,len(bones)])],nodes=nodes,meshes=[dict(primitives=[dict(attributes=attrs,material=0)])],materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.85))],skins=[skin],buffers=[dict(byteLength=len(buf))],bufferViews=views,accessors=acc)
js=json.dumps(g).encode();js+=b' '*(-len(js)%4)
open('Ashwing.glb','wb').write(struct.pack('<4s4I',b'glTF',2,28+len(js)+len(buf),len(js),0x4e4f534a)+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
print(len(F),'triangles',len(bones),'joints')
