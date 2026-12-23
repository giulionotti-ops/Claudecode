"""Morel, Thornfall mushroom swordsman. Coordinates in reference pixels (x right, y down), depth positive toward viewer.
An original creature inspired by a mushroom-warrior sketch: wide striped cap, teal tunic, cross straps, wrapped greatsword on the back."""
import numpy as np,json,struct
from math import sin,cos,pi,asin
A=lambda x:np.asarray(x,float)
def unit(x):return x/max(1e-8,np.linalg.norm(x))
O=A([625,1690,0]);S=.00135   # origin between the feet, metres per pixel
bones=[];nodes=[];verts=[];faces=[];weights=[];colors=[]
def bone(name,p,parent=None):
 i=len(bones);bones.append(A(p));nodes.append(dict(name=name))
 if parent!=None:nodes[parent].setdefault('children',[]).append(i)
 nodes[i]['translation']=((A(p)-(bones[parent] if parent!=None else O))*[S,-S,S]).tolist()
 return i
def vertex(p,b,c):
 verts.append(A(p));weights.append([(b,1)] if type(b)==int else b);colors.append(c);return len(verts)-1
def quad(a,b,c,d):faces.extend([(a,b,c),(a,c,d)])
def blend(i,j,u=.5):return [(i,1-u),(j,u)]
# palette
cap='8da85e';capdk='75904c';capli='a9be76';gillbed='bdb88f';gill='4c3934';skin='9db46e';skindk='86a05c';ink='231f24'
teal='3e7266';tealdk='2e574e';tealli='538a7c';strap='6c4431';strapdk='4b2e22';silver='b9bec7';steel='9ea8b5'
wrap='b3b298';wrapdk='a2a389';grip='4a2f25';cork='a37c52';glass='cfdad8';thorn='c9b77e'
def tube(path,b,c=skin,n=12,axis=(0,0,1),cols=None):
 P=A([r[:3] for r in path]);rings=[]
 for i,r in enumerate(path):
  t=unit(P[min(i+1,len(P)-1)]-P[max(0,i-1)])
  h=unit(np.cross(axis,t));w=np.cross(t,h);row=[]
  for j in range(n):
   a=2*pi*j/n;v=P[i]+h*r[3]*cos(a)+w*r[-1]*sin(a)
   row.append(vertex(v,b[i] if isinstance(b,list) and not isinstance(b[0],tuple) else b,cols[i] if cols else c))
  if i:
   for j in range(n):quad(prev[j-1],prev[j],row[j],row[j-1])
  prev=row;rings.append(row)
 for row in (rings[0][::-1],prev):
  for j in range(2,n):faces.append((row[0],row[j-1],row[j]))
 return rings
def oval(p,r,b,c=skin,n=10):
 x,y,z=p;l,h,w=r
 tube([(x+l*sin(a),y,z,max(.1,h*cos(a)),max(.1,w*cos(a))) for a in np.linspace(-1.54,1.54,7)],b,c,n)
def line(points,b,c,r=3,n=6):
 d=unit(A(points[-1])-A(points[0]))
 tube([(*p,r) for p in points],b,c,n,axis=(0,0,1) if abs(d[2])<.9 else (1,0,0))
def ribbon(pts,nrm,half,th,b,c,c2=None):
 """flat strap: box section following pts, lying on surfaces with normals nrm"""
 P=A(pts);rows=[]
 for i in range(len(P)):
  t=unit(P[min(i+1,len(P)-1)]-P[max(0,i-1)]);n=unit(A(nrm[i]));s=unit(np.cross(n,t));n=unit(np.cross(t,s))
  bb=b[i] if isinstance(b,list) and not isinstance(b[0],tuple) else b
  rows.append([vertex(P[i]+s*u*half+n*v*th,bb,c if v>0 else (c2 or c)) for u,v in [(-1,1),(1,1),(1,-1),(-1,-1)]])
 for a,q in zip(rows,rows[1:]):
  for j in range(4):quad(a[j-1],a[j],q[j],q[j-1])
 for r in (rows[0][::-1],rows[-1]):quad(*r)
 return rows

# ---------------- skeleton
X=625
hips=bone('Hips',(X,1560,0));spine=bone('Spine',(X,1430,0),hips);chest=bone('Chest',(X,1240,0),spine)
head=bone('Head',(X,1100,0),chest);capb=bone('Cap',(X,995,0),head)

# ---------------- cap: flat, slightly upturned lathe with wavy rim; bands painted in vertex colour; gills underneath
def capr(a):return 1+.018*sin(5*a+.7)+.012*sin(9*a+2)+.008*sin(14*a)
RIM=419
def topy(r):return 812+128*(r/RIM)**1.7
def undery(r):return 1002-40*(max(0,r-80)/(RIM-80))**.8
def band(r,a):
 v=sin(r/23+1.6*sin(2*a+.4)+.8*sin(5*a))
 return capli if v>.55 else (capdk if v<-.8 else cap)
prof=[(r,topy(r),'t') for r in np.linspace(0,RIM-6,30)]+[(RIM,topy(RIM)+6,'r'),(RIM-2,topy(RIM)+20,'r'),(RIM-14,undery(RIM-14)+2,'u')]+[(r,undery(r),'u') for r in np.linspace(RIM-40,70,12)]
N=96;rings=[]
for k,(r,y,kind) in enumerate(prof):
 row=[]
 for j in range(N):
  a=2*pi*j/N;q=min(1,r/200);rr=r*(1+(capr(a)-1)*q);yy=y+5*sin(3*a+1)*r/RIM
  c=band(r,a) if kind=='t' else (capdk if kind=='r' else gillbed)
  if kind=='t' and r<30:c=capli
  row.append(vertex((X+rr*sin(a),yy,rr*cos(a)),capb,c))
 if rings:
  for j in range(N):quad(rings[-1][j-1],rings[-1][j],row[j],row[j-1])
 rings.append(row)
for j in range(2,N):faces.append((rings[0][0],rings[0][j],rings[0][j-1]))
rng=np.random.default_rng(7)
# gills: thin radial fins hanging under the cap
for j in range(120):
 a=2*pi*(j+.5)/120;L=1 if j%2 else .7
 pts=[]
 for u in np.linspace(0,1,6):
  r=82+u*(RIM*L-30-82);rr=r*(1+(capr(a)-1)*min(1,r/200))
  pts.append((X+rr*sin(a),undery(r)+5,rr*cos(a),1.7,3+6*sin(pi*u)**.6))
 tube(pts,capb,gill,4,axis=(0,1,0))

# ---------------- head and neck (skin), face
hrows=[(980,62,56),(1000,80,70),(1030,94,82),(1065,102,88),(1100,106,90),(1125,98,84)]
tube([(X,y,0,w,d) for y,w,d in hrows],[capb,head,head,head,blend(head,chest),chest],skin,28)
def headz(x,y):
 w=np.interp(y,[r[0] for r in hrows],[r[1] for r in hrows]);d=np.interp(y,[r[0] for r in hrows],[r[2] for r in hrows])
 return d*np.sqrt(max(0,1-((x-X)/w)**2))
for s in (-1,1):
 ex=X+s*55;ez=headz(ex,1036)
 oval((ex,1036,ez-3),(10,12,7),head,ink,10)
 oval((ex-4,1031,ez+3),(3,3,2),head,'f2efe4',6)
 line([(ex-12,1019,headz(ex-12,1019)+1),(ex,1016,headz(ex,1016)+1.5),(ex+12,1019,headz(ex+12,1019)+1)],head,skindk,2.2,5)  # brow crease
 oval((X+s*70,1056,headz(X+s*70,1056)-2),(12,7,5),head,'b9c98a',8)  # cheek
line([(X-9,1052,headz(X-9,1052)),(X,1054,headz(X,1054)+.5),(X+9,1052,headz(X+9,1052))],head,ink,2.6,6)

# ---------------- tunic shell
trows=[(1088,94,80),(1110,112,90),(1140,132,102),(1175,148,112),(1230,158,118),(1300,160,121),(1360,163,122),(1410,163,122),(1470,160,119),(1530,157,115),(1580,155,112),(1602,154,110)]
TY=[r[0] for r in trows]
def tw(y):return np.interp(y,TY,[r[1] for r in trows])
def td(y):return np.interp(y,TY,[r[2] for r in trows])
def tb(y):
 if y<1200:return chest
 if y<1300:return blend(chest,spine,(y-1200)/100)
 if y<1440:return spine if y<1370 else blend(spine,hips,(y-1370)/70)
 return hips
tcols=[teal]*(len(trows)-2)+[tealdk,tealdk]
tube([(X,y,0,w,d) for y,w,d in trows],[tb(y) for y,_,_ in trows],teal,40,cols=tcols)
def onshell(a,y,off=0):
 w=tw(y)+off;d=td(y)+off
 return A([X+w*sin(a),y,d*cos(a)]),unit(A([sin(a)/max(w,1)*d,0,cos(a)]))
# skin V at the neck opening and a folded collar
for k in range(5):
 y0=1092+k*13;hw=34*(1-k/5)
 a=asin(hw/tw(y0));p,n=onshell(-a,y0,1.2);q,_=onshell(a,y0,1.2);r,_=onshell(0,y0+13,1.2);p2,_=onshell(-asin(34*(1-(k+1)/5)/tw(y0+13)),y0+13,1.2);q2,_=onshell(asin(34*(1-(k+1)/5)/tw(y0+13)),y0+13,1.2)
 i=[vertex(v,chest,skin) for v in (p,q,q2,p2)];quad(*i)
for s in (-1,1):
 pts=[];nr=[]
 for a in np.linspace(s*.02,s*pi,24):
  y=1094+62*max(0,cos(a))**6 if abs(a)>.3 else 1094+62*max(0,cos(.3))**6+(.3-abs(a))*60
  p,n=onshell(a,y,4);pts.append(p);nr.append(n+A([0,-.6,0]))
 ribbon(pts,nr,9,4,chest,tealli,tealdk)
# hem trim, side slits and thorn stitching
ribbon([onshell(a,1594,3)[0] for a in np.linspace(-pi,pi,61)],[onshell(a,1594)[1] for a in np.linspace(-pi,pi,61)],7,2.5,hips,tealdk)
for a0 in (0,pi/2,-pi/2):
 line([onshell(a0,1560,2)[0],onshell(a0,1602,2)[0]],hips,'223f39',2.4,5)
for k in range(28):
 a=-pi+2*pi*(k+.5)/28;p,n=onshell(a,1578,2.5);s=A([cos(a),0,-sin(a)])
 line([p-s*6+[0,6,0],p+[0,-6,0],p+s*6+[0,6,0]],hips,thorn,1.7,4)
for s in (-1,1):  # small leaf stitch on the chest
 p,_=onshell(s*.55,1250,2);line([p+[0,-14,0],p+[s*7,0,0],p+[0,14,0]],chest,'6b9c8c',1.8,4)

# ---------------- straps crossing chest and back, belt, buckles
def cross(sgn,back):
 pts=[];nr=[];bb=[]
 for u in np.linspace(0,1,26):
  a=sgn*(-.75+1.45*u);y=1420-300*u+40*u*u
  if back:a=pi-a
  p,n=onshell(a,y,5);pts.append(p);nr.append(n);bb.append(tb(y))
 return pts,nr,bb
for sgn in (1,-1):  # one unbroken strap: belt, chest, over the shoulder, back, belt
 P,NR,BB=cross(sgn,0);sp,sn=[],[]
 for t in np.linspace(0,1,17)[1:-1]:
  a=sgn*(.7+(pi-1.4)*t);p,n=onshell(a,1160-50*sin(pi*t),6);sp.append(p);sn.append(n+A([0,-.7*sin(pi*t),0]))
 q,m,bb=cross(sgn,1)
 ribbon(P+sp+q[::-1],NR+sn+m[::-1],10,3,BB+[chest]*len(sp)+bb[::-1],strap,strapdk)
for (a,y),c in [((-.42,1165),silver),((.05,1232),silver)]:  # buckle and ring where the straps cross
 p,n=onshell(a,y,8)
 pts=[p+[13*cos(t),15*sin(t),0] for t in np.linspace(0,2*pi,17)];line(pts,chest,c,3.2,6)
 line([p+[-11,0,1],p+[11,0,1]],chest,c,2.4,5)
bel=[(1393,1),(1429,1)]
tube([(X,y,0,tw(y)+4,td(y)+4) for y,_ in bel],[spine,hips],strap,40)
tube([(X,y,0,tw(y)+5,td(y)+5) for y in (1396,1426)],[spine,hips],strapdk,40)
tube([(X,y,0,tw(y)+5.5,td(y)+5.5) for y in (1399,1423)],[spine,hips],strap,40)
p,_=onshell(-.05,1411,8)
line([p+[22*cos(t),17*sin(t),0] for t in np.linspace(0,2*pi,21)],hips,silver,4.5,6)
line([p+[0,-15,2],p+[0,15,2]],hips,silver,3,5)
for k,a in enumerate(np.linspace(-pi*.8,pi*.8,7)):
 if abs(a)>.3:q,_=onshell(a,1411,7);oval(q,(4,4,2),hips,silver,6)
# pouch on the right hip, three vials on the left
pp,pn=onshell(-.62,1470,18)
oval(pp,(36,40,22),hips,'6e4533',12);oval(pp+[0,-26,6],(37,16,24),hips,strapdk,12)
oval(pp+[0,-14,24],(6,6,3),hips,silver,6);line([pp+[0,-45,-10],pp+[0,-30,4]],hips,strapdk,5,5)
for k in range(3):
 vp,_=onshell(.32+.16*k,1428,13)
 line([vp+[0,2,0],vp+[0,40,0]],hips,['c8d6d4','b8cfc9','d3d8cf'][k],9,8)
 line([vp+[0,30,0],vp+[0,52,0]],hips,['7fb7a4','b9a46a','9c7fb0'][k],8.4,8)  # tinted contents
 oval(vp+[0,-2,0],(7,6,7),hips,cork,8)
 line([vp+[0,-10,-2],vp+[0,6,2]],hips,strapdk,3.5,5)

# ---------------- arms: short sleeves, bandaged forearms, mitten hands
def wraps(P,Q,r,R,b,count,c1=wrap,c2=wrapdk):
 P=A(P);Q=A(Q);v=Q-P;h=unit(np.cross(v,[0,0,1]))
 for i in range(count):
  t=i/count;u=(i+1.15)/count;p=P+t*v;q=P+u*v;w=r+(R-r)*abs(sin(pi*t))**.7;z=r+(R-r)*abs(sin(pi*min(u,1)))**.7
  tube([(*p,w),(*q,z)],b,c2 if i%2 else c1,12)
  line([p-h*w*.9+[0,0,w*.45],(p+q)/2+[0,0,w*1.02],q+h*z*.9+[0,0,z*.4]],b,'7f806b',1.6,4)
for s,name in [(-1,'R'),(1,'L')]:
 U=A([X+s*150,1192,0]);E=A([X+s*196,1330,6]);Wr=A([X+s*206,1532,14])
 ua=bone('UpperArm.'+name,U,chest);fa=bone('Forearm.'+name,E,ua);hd=bone('Hand.'+name,Wr,fa)
 # sleeve
 tube([(*U+[-s*62,-44,0],24,30),(*U+[-s*42,-38,0],44,50),(*U+[-s*15,-25,0],56,60),(*U+[s*10,30,0],60,62),(*U*.25+E*.75,58,60),(*E+[0,-8,0],51,54)],[chest,blend(chest,ua,.4),blend(chest,ua,.7),ua,ua,ua],teal,20,axis=(0,0,1))
 tube([(*E+[0,-14,0],54,57),(*E+[0,0,0],52,55)],ua,tealdk,20)
 # forearm swelling toward the wrist, bandaged
 tube([(*E+[0,-10,0],38,38),(*E*.5+Wr*.5,48,46),(*Wr,40,38)],[blend(ua,fa,.7),fa,blend(fa,hd,.4)],skin,16)
 wraps(E+[0,8,0],Wr+[0,-4,0],42,53,fa,11)
 # mitten hand: palm, three stubby fingers, thumb forward
 tube([(*Wr,36,34),(*Wr+[s*2,30,6],42,36),(*Wr+[s*3,62,10],36,30)],hd,skin,16)
 for k in range(3):
  oval(Wr+[s*(-18+18*k)*.9,78-abs(k-1)*6,10+(1-abs(k-1))*6],(13,16,15),hd,skin,10)
 oval(Wr+[-s*24,46,30],(12,20,13),hd,skindk,10)

# ---------------- legs: stubby, flat-soled
for s,name in [(-1,'R'),(1,'L')]:
 x=X+s*64
 th=bone('Thigh.'+name,(x,1570,0),hips);ft=bone('Foot.'+name,(x,1660,4),th)
 tube([(x,1555,0,50,48),(x,1600,0,52,50),(x+s*2,1640,2,54,52),(x+s*3,1670,6,58,58),(x+s*3,1690,8,57,60)],[blend(hips,th,.6),th,blend(th,ft),ft,ft],skin,20,cols=[skin,skin,skin,skindk,skindk])
 for k in range(3):oval((x+s*(-24+24*k)*.8,1682,58),(14,8,12),ft,skindk,8)  # toe nubs

# ---------------- greatsword on the back (rigid on its own joint)
sw=bone('Sword',(X,1230,-140),chest)
Hc=A([830,1172,-146]);tipP=A([40,1332,-146]);d=unit(tipP-Hc);perp=A([-d[1],d[0],0])
L=np.linalg.norm(tipP-Hc)
bl=lambda u,w,t:(*(Hc+d*u*L),w,t)
tube([bl(.0,40,8),bl(.1,42,8),bl(.6,40,8),bl(.82,38,7),bl(.88,34,6)],sw,steel,6)
# steel tip with a hooked notch
tp=[Hc+d*.88*L+perp*34,Hc+d*.97*L+perp*28,tipP+perp*8,tipP-perp*10,Hc+d*.955*L-perp*26,Hc+d*.93*L-perp*14,Hc+d*.9*L-perp*28,Hc+d*.88*L-perp*34]
for zz,sg in ((6,1),(-6,-1)):
 c=vertex(Hc+d*.92*L+[0,0,zz],sw,'c6ccd6');ring=[vertex(q+[0,0,zz*.25],sw,steel) for q in tp]
 for i in range(len(ring)-1):faces.append((c,ring[i],ring[i+1]) if sg>0 else (c,ring[i+1],ring[i]))
line([Hc+d*.9*L,tipP-perp*2],sw,'dfe4ea',1.6,4)
# cloth wraps along the blade
for i in range(17):
 u0=.04+i*.047;u1=u0+.05;w=45 if i%3 else 48
 tube([bl(u0,w,12),bl(u1,w-1,12)],sw,[wrap,wrapdk,'a9a98f'][i%3],8)
 a=Hc+d*u0*L;b=Hc+d*u1*L
 line([a+perp*w+[0,0,13],(a+b)/2+[0,0,13.5],b-perp*w+[0,0,13]],sw,'7f806b',1.8,4)
 line([a+perp*w+[0,0,-13],(a+b)/2+[0,0,-13.5],b-perp*w+[0,0,-13]],sw,'7f806b',1.8,4)
tube([bl(.79,44,10),bl(.86,40,9)],sw,wrapdk,8)  # loose end
# crossguard, grip, pommel
cg=Hc+d*-.01*L
tube([(*cg+perp*92+d*6,9,11),(*cg+perp*40,12,13),(*cg-perp*40,12,13),(*cg-perp*92+d*6,9,11)],sw,silver,8)
for q in (cg+perp*92+d*6,cg-perp*92+d*6):oval(q,(11,11,11),sw,silver,8)
g0=cg-d*10;g1=cg-d*265
tube([(*g0,16),(*(g0*.5+g1*.5),14),(*g1,15)],sw,grip,10)
for k in range(12):
 a=g0+(g1-g0)*(k+.5)/12;line([a+perp*15+d*6,a+[0,0,16],a-perp*15-d*6],sw,'2f1d17',2.2,4)
pm=g1-d*28
tube([(*g1,14),(*(g1-d*12),24),(*pm,26),(*(pm-d*16),16),(*(pm-d*22),6)],sw,silver,12,axis=(0,0,1))
oval(pm+[0,0,22],(8,8,5),sw,'7c4a3a',8)
# two leather keepers: a closed loop round the blade, held on the back by a thick tab
for u in (.13,.36):
 c=Hc+d*u*L;loop=[c+perp*49+[0,0,-13],c+perp*49+[0,0,13],c+[0,0,17],c-perp*49+[0,0,13],c-perp*49+[0,0,-13],c+[0,0,-18]]
 for a,b in zip(loop,loop[1:]+loop[:1]):line([a,b],sw,strap,5,6)
 x=c[0]-X;z=-td(c[1])*np.sqrt(max(0,1-(x/tw(c[1]))**2))
 tube([(c[0],c[1],z+14,20,26),(c[0],c[1],c[2]+8,17,22)],[chest,sw],strapdk,8,axis=(0,1,0))

# ---------------- export: flat normals, normalized skinning
p=(A(verts)-O)*[S,-S,S];F=np.array(faces);tri=p[F]
n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(n,axis=1)
ok=length>1e-12;F=F[ok];n=n[ok]/length[ok,None];idx=F.flatten()
J=np.zeros((len(p),4),'u1');W=np.zeros_like(J,float)
for i,ww in enumerate(weights):
 for j,(b,w) in enumerate(ww):J[i,j]=b;W[i,j]=w
W/=W.sum(1,keepdims=True)
C=(A([list(bytes.fromhex(c)) for c in colors])/255)**2.2
buf=bytearray();views=[];acc=[]
def add(x,typ='VEC3',byte=False):
 x=np.array(x,'u1' if byte else '<f4');i=len(acc)
 views.append(dict(buffer=0,byteOffset=len(buf),byteLength=x.nbytes));buf.extend(x.tobytes())
 a=dict(bufferView=i,componentType=5121 if byte else 5126,count=len(x),type=typ)
 if i==0:a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
 acc.append(a);return i
attrs=dict(POSITION=add(p[idx]),NORMAL=add(n.repeat(3,0)),COLOR_0=add(C[idx]),JOINTS_0=add(J[idx],'VEC4',True),WEIGHTS_0=add(W[idx],'VEC4'))
M=np.tile(np.eye(4),(len(bones),1,1));M[:,3,:3]=-(A(bones)-O)*[S,-S,S]
skin_=dict(joints=list(range(len(bones))),skeleton=0,inverseBindMatrices=add(M,'MAT4'))
nodes.append(dict(name='Morel',mesh=0,skin=0))
g=dict(asset=dict(version='2.0',generator='Thornfall Creature Studio'),scene=0,scenes=[dict(nodes=[0,len(bones)])],nodes=nodes,meshes=[dict(primitives=[dict(attributes=attrs,material=0)])],materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.85))],skins=[skin_],buffers=[dict(byteLength=len(buf))],bufferViews=views,accessors=acc)
js=json.dumps(g).encode();js+=b' '*(-len(js)%4)
open('Morel.glb','wb').write(struct.pack('<4s4I',b'glTF',2,28+len(js)+len(buf),len(js),0x4e4f534a)+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
print(len(F),'triangles',len(bones),'joints')
