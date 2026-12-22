"""THE KNIGHT: ready character for the river look (Quaternius man inside, procedural plate, tabard and cape).

 python knight.py sheet            -> knight.jpg (walk, stand, kneel, sit x front/3-4/side/back)
 python knight.py glb              -> knight-stand.glb, knight-walk.glb (still poses, painted vertices)

In a scene:  import knight as K
 out=K.draw(K.walk(cycles),loc,f,t)   then bake() and render as usual; importing changes the working directory to this folder.
"""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import woods2
from base import *
from base import _sphere
import templar as T,manrig as MR
STRIDE=MR.STR                      # metres covered by one walk cycle: move loc by f*STRIDE*cycles or the feet slide
def walk(c):return MR.walk(c)      # c = phase in cycles
def stand(t):return MR.stand(t)
# second helmet: a twin of his own, dented, with a white daisy on the brow
_x,_HN,_HT,_HC=T.HELM[:4];_HX=arr(_x,float).reshape(-1,3).copy();_HN=arr(_HN,float).reshape(-1,3);_HC=arr(_HC,float).reshape(-1,3)
_mid=arr([0,(_HX[:,1].max()+_HX[:,1].min())/2,0]);_HX-=_mid
_d=arr([.09,.09,.06]);_HX-=unit(_d)*(.022*np.exp(-(np.linalg.norm(_HX-_d,axis=1)/.05)**2))[:,None]
_TOP=_HX[:,1].max();_m=(abs(_HX[:,0])<.03)&(_HX[:,1]>.03)&(_HX[:,1]<.09);_BROW=_HX[np.argmax(np.where(_m,_HX[:,2],-9))]
def helmet(center,R):
 """R columns: x, y=up, z=front(visor). center = middle of the helm"""
 mesh(center+_HX@R.T,_HN@R.T,_HT,_HC);bc=_BROW+arr([0,0,.008]);n=unit(arr([0,.25,1]));tv=unit(np.cross(n,X));W=lambda p:center+R@p
 for i in range(8):
  d=cos(pi*i/4)*X+sin(pi*i/4)*tv;c0=bc+n*.002;s=np.cross(n,d)*.0065;w=(.85,.83,.74)
  faces.extend([(W(c0),W(c0+d*.012+s),W(c0+d*.024),w),(W(c0),W(c0+d*.024),W(c0+d*.012-s),w)])
 e=[bc+n*.004+(cos(2*pi*i/5)*X+sin(2*pi*i/5)*tv)*.008 for i in range(5)]
 for i in range(5):faces.append((W(bc+n*.004),W(e[i]),W(e[(i+1)%5]),(.9,.62,.12)))
def spare_helmet(out,f,swing=.05):
 """a second helmet on the belt, right side, on its blue cord; swing = angle forward in radians"""
 S=out['S'];hook=out['root']+S*.25+f*.12+Y*.13
 d=unit(-Y*cos(swing)+f*sin(swing)+S*.08);loop=hook+d*.07;up=unit(-d);fr=unit(f-up*(f@up))
 R=np.stack([np.cross(up,fr),up,fr],1)
 helmet(loop-R@arr([0,_TOP,0]),R);cord(hook,loop,.02)
 a=out['root']+S*.150+f*.125+Y*.065;limb(a,hook,.014,(.075,.05,.034),1);limb(hook-S*.012,hook+S*.012,.019,(.42,.41,.39),1)
def draw(body,loc,f,t,P=None,spare=True,swing=.05,**k):
 """body = walk()/stand(); or body=None with P=dict(root,up,mode='kneel'|'sit'|'stand',ank,pole,...) for an authored pose.
 k: rh, lh (hand targets), pitch, look, sword: see templar.pose_knight"""
 out=T.pose_knight(body,arr(loc,float),f,t,P=P,**k) if P is not None else T.pose_knight(body,arr(loc,float),f,t,None,**k)
 if spare:spare_helmet(out,f,swing)
 return out
def _authored(mode):
 f=-X;S=np.cross(f,Y)
 if mode=='kneel':return dict(root=arr([0,.55,0]),up=unit(Y+f*.22),mode='kneel',floor=0.,capefloor=0.,ank=[f*.36-S*.13+Y*.09,-f*.36+S*.13+Y*.11],pole=[f+Y*.4,f-Y*.6])
 return dict(root=arr([0,.55,0]),up=unit(Y+f*.05),mode='sit',floor=0.,capefloor=.45,ank=[f*.42-S*.15+Y*.09,f*.42+S*.15+Y*.09],pole=[f+Y*.5,f+Y*.5])
POSES=dict(walk=lambda:draw(walk(.1),arr([0,0,0]),-X,.1,swing=.16),stand=lambda:draw(stand(0.),arr([0,0,0]),-X,0.),
 kneel=lambda:draw(None,arr([0.,0,0]),-X,0.,P=_authored('kneel'),spare=False),sit=lambda:draw(None,arr([0.,0,0]),-X,0.,P=_authored('sit'),spare=False))
def _render(actor,ground,empty,eye,target,zoom=1.):
 front=unit(target-eye);right=unit(np.cross(front,Y));up=np.cross(right,front)
 for k,v in (('eye',eye),('right',right),('up',up),('front',front)):prog[k].value=tuple(v)
 prog['time'].value=1.;prog['light'].value=0;prog['zoom'].value=zoom
 R=np.zeros((12,4),'f4');R[:,2]=-99;prog['rings'].write(R.tobytes());maps[2].use(2);depth.use(0)
 for mode,buf in ((1,shadow),(2,maps[0]),(0,fb)):
  buf.use();buf.clear(.59,.71,.64);prog['passID'].value=mode;(maps[3] if mode==0 else maps[2]).use(3)
  for k,o in ((0,ground),(1,actor)):prog['moving'].value=k;o.render()
 return Image.frombytes('RGB',fb.size,fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def sheet(path='knight.jpg'):
 faces.clear()
 for x in np.arange(-6,6,.5):
  for z in np.arange(-6,6,.5):
   q=[arr([x+i,0,z+j]) for i,j in ((0,0),(.5,0),(.5,.5),(0,.5))]
   if x==-6 or 1:faces.extend([(q[0],q[3],q[1],(.3,.3,.3)),(q[1],q[3],q[2],(.3,.3,.3))])
 ground=bake();W=Image.new('RGB',(2400,600*len(POSES)))
 for j,(n,fn) in enumerate(POSES.items()):
  faces.clear();faces.append((arr([0,-5,0]),arr([.01,-5,0]),arr([0,-5.01,0]),(0,0,0)));fn();a=bake();tg=arr([0,1.02,0])
  for i,an in enumerate((0,40,90,180)):
   r=radians(an);W.paste(_render(a,ground,None,tg+arr([-cos(r),.06,sin(r)])*4.4,tg).crop((420,0,1020,600)),(600*i,600*j))
 W.save(path,quality=92)
def glb(name,path):
 """freeze one pose as a glb (vertex colours): catch the vertices on their way to the graphics card"""
 import trimesh
 class Catch:
  def buffer(s,b):return b
  def simple_vertex_array(s,p,b,*k):return b
 faces.clear();faces.append((arr([0,0,0]),arr([0,0,0]),arr([0,0,0]),(0,0,0)))
 POSES[name]();g=woods2.bake.__globals__;c=g['ctx'];g['ctx']=Catch()
 try:d=np.frombuffer(woods2.bake(),'f4').reshape(-1,9)[3:]
 finally:g['ctx']=c
 v,inv=np.unique(np.round(d,5),axis=0,return_inverse=True);tri=inv.reshape(-1,3)
 tri=tri[(tri[:,0]!=tri[:,1])&(tri[:,1]!=tri[:,2])&(tri[:,0]!=tri[:,2])]
 col=np.c_[np.clip(v[:,6:9],0,1),np.ones(len(v))]
 m=trimesh.Trimesh(v[:,:3],tri,vertex_normals=v[:,3:6],vertex_colors=np.uint8(col*255),process=False);m.export(path);print(path,len(tri),'triangles, height %.2f'%np.ptp(v[:,1]))
if __name__=='__main__':
 if sys.argv[1:]==['glb']:
  for n in ('stand','walk'):glb(n,f'knight-{n}.glb')
 else:sheet()
