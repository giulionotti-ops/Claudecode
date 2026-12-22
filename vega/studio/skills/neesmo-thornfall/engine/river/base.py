"""Small helpers shared by the river characters: icosphere, basis, cord, swinging prop on a cord."""
from woods2 import *
CORD=(.05,.13,.42)
def basis(y,z):
 y=unit(y);x=unit(np.cross(y,z));return arr([x,y,np.cross(x,y)])
def _sphere(n=2):
 t=(1+5**.5)/2
 V=[unit(arr(v)) for v in [(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]]
 F=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
 for _ in range(n):
  cache={};NF=[]
  def mid(a,b):
   k=(min(a,b),max(a,b))
   if k not in cache:cache[k]=len(V);V.append(unit((V[a]+V[b])/2))
   return cache[k]
  for a,b,c in F:
   ab,bc,ca=mid(a,b),mid(b,c),mid(c,a);NF+=[(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)]
  F=NF
 return arr(V),F
def cord(a,b,sag=.03,n=5,col=CORD):
 pts=[a+(b-a)*u-Y*sag*sin(pi*u) for u in np.linspace(0,1,n)]
 for p0,p1 in zip(pts,pts[1:]):limb(p0,p1,.0085,col,1)

class Rope:
 """helmet as a point mass on a cord from the belt hook; collides with the right thigh and hip"""
 def __init__(s,hook,L=.27):
  s.L=L;s.p=hook-Y*L;s.q=s.p.copy();s.events=[]
 def step(s,hook,thigh,hipc,dt,t):
  vel=(s.p-s.q)*.985;s.q=s.p.copy();s.p=s.p+vel-Y*9.8*dt*dt
  for _ in range(3):
   d=s.p-hook;n=np.linalg.norm(d);s.p=hook+d/n*min(n,s.L) if n>s.L else s.p
   for a,b,rad in [thigh,hipc]:
    ab=b-a;u=np.clip((s.p-a)@ab/(ab@ab),0,1);c=a+ab*u;d=s.p-c;n=np.linalg.norm(d)
    if n<rad:
     sp=np.linalg.norm((s.p-s.q))/dt
     if sp>.35 and (not s.events or t-s.events[-1][0]>.25):s.events.append((t,sp))
     s.p=c+d/max(n,1e-6)*rad
  return s.p
