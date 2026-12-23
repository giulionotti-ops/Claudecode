"""CLIP: a rigged creature from picture-to-creature (its GLB) in the full Thornfall light.

 python clip.py creature.glb shot.json out.mp4      the clip
 python clip.py creature.glb shot.json out.jpg [t]  one frame at t seconds
shot.json: {w,h,fps,seconds,bg:[top,bottom],look,set,height,widthM, keys:[{t,yaw,zoom,lift,pose:[[joint,deg,axis],..]}], loops:[[joint,amp,axis,period,phase],..]}
 axis 0 turns XY, 1 YZ, 2 ZX. Joints missing from a key go back to rest, keys ease in and out. lift = move him down, in picture heights.
 set: 'studio' (default, backdrop in the bg colours) or 'meadow'. look: a light from light.py (studio, meadow, dusk, night, winter ...).
 height: how tall he stands in metres (default 1.8). ss: drawn this many times larger, then made smaller (default 1.5).
In your own scene:  import clip;  c=clip.Creature('x.glb',height=1.2);  c.draw(pose,loc,facing);  done(matte=True)
"""
import os,sys,json,tempfile
_ARG=[os.path.abspath(a) if i<3 else a for i,a in enumerate(sys.argv[1:])]      # light.py moves to its own folder
import light as G
from light import *
class Creature:
 def __init__(s,path,height=1.8):
  raw=open(path,'rb').read();n=int.from_bytes(raw[12:16],'little');g=json.loads(raw[20:20+n]);A=g['accessors'];p=g['meshes'][0]['primitives'][0];at=p['attributes'];skin=g['skins'][0]
  def read(i):
   a=A[i];v=g['bufferViews'][a['bufferView']];d={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
   if v.get('byteStride',0) not in(0,k*np.dtype(d).itemsize):raise ValueError('interleaved GLB: export it with studio.py')
   x=np.frombuffer(raw,d,a['count']*k,28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k);return x/np.iinfo(d).max if a.get('normalized') else x
  pick=read(p['indices'])[:,0].astype(int) if 'indices' in p else slice(None)
  s.v=read(at['POSITION'])[pick].astype(float);s.c=np.clip(read(at['COLOR_0'])[pick][:,:3].astype(float),0,None)**(1/2.2)
  s.w=read(at['WEIGHTS_0'])[pick].astype(float);s.j=read(at['JOINTS_0'])[pick].astype(int)
  s.names=[g['nodes'][k]['name'] for k in skin['joints']];s.pivot=-read(skin['inverseBindMatrices']).reshape(-1,4,4)[:,3,:3].astype(float)
  par={c:i for i,q in enumerate(g['nodes']) for c in q.get('children',[])};at_={k:i for i,k in enumerate(skin['joints'])}
  def up(k):
   out={at_[k]}
   while k in par:
    k=par[k]
    if k in at_:out.add(at_[k])
   return out
  s.above=[up(k) for k in skin['joints']];lo,hi=s.v[:,1].min(),s.v[:,1].max();s.k=height/(hi-lo);s.height=height;s.radius=np.hypot(s.v[:,0],s.v[:,2]).max()*s.k
 def pose(s,ang):
  """corners after the turns {(joint,axis):degrees}: children first, then parents"""
  for n,_ in ang:
   if n not in s.names:raise KeyError(f'{n}: this creature has {", ".join(s.names)}')
  M=np.tile(np.eye(4),(len(s.names),1,1))
  for i in range(len(s.names))[::-1]:
   for a in (2,1,0):
    d=ang.get((s.names[i],a),0)
    if not d:continue
    k,l=a,(a+1)%3;T=np.eye(4);u=radians(d);T[k,k]=T[l,l]=cos(u);T[k,l]=-sin(u);T[l,k]=sin(u);o=s.pivot[i];T[:3,3]=o-T[:3,:3]@o
    for j in range(len(s.names)):
     if i in s.above[j]:M[j]=T@M[j]
  v=np.c_[s.v,np.ones(len(s.v))];return sum(s.w[:,k,None]*np.einsum('nij,nj->ni',M[s.j[:,k],:3],v) for k in range(4))
 def draw(s,ang,loc=(0,0,0),f=(0,0,1.)):
  """ang = {(joint,axis):degrees}, f = where he looks. Call done(matte=True) after it"""
  f=unit(arr(f,float));v=s.pose(ang)*s.k;v=v[:,:1]*np.cross(Y,f)+v[:,1:2]*Y+v[:,2:]*f+arr(loc,float)
  q=v.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
  mesh(v,np.repeat(n,3,0),np.arange(len(v)).reshape(-1,3),np.repeat(s.c.reshape(-1,3,3).mean(1),3,0))
def sample(shot,t):
 K=shot['keys'];a,b=K[0],K[-1]
 for p,q in zip(K,K[1:]):
  if p['t']<=t<=q['t']:a,b=p,q;break
 u=min(1,max(0,(t-a['t'])/(b['t']-a['t']))) if b['t']>a['t'] else 0;u=u*u*(3-2*u);mix=lambda x,y:x+(y-x)*u
 A,B=[{(n,x):d for n,d,x in k.get('pose',[])} for k in (a,b)];ang={k:mix(A.get(k,0),B.get(k,0)) for k in {**A,**B}}
 for n,amp,x,per,*ph in shot.get('loops',[]):ang[n,x]=ang.get((n,x),0)+amp*sin(2*pi*(t/per+(ph[0] if ph else 0)))
 return ang,mix(a.get('yaw',0),b.get('yaw',0)),mix(a.get('zoom',1),b.get('zoom',1)),mix(a.get('lift',0),b.get('lift',0))
def scene(path,shot):
 """builds the set, gives back frame(t)"""
 ss=shot.get('ss',1.5);w,h=shot['w'],shot['h'];size(*[int(round(x*ss/2))*2 for x in (w,h)]);c=Creature(path,shot.get('height',1.8));place=shot.get('set','studio');ground=lambda x,z:0.
 if place=='studio':
  top,low=[arr([int(x.strip('#')[i:i+2],16)/255 for i in (0,2,4)]) for x in shot.get('bg',['4a5a64','2a3036'])];faces.clear();R=60.
  look(shot.get('look','studio'),gold=(.86,.78,.66),amb=(.52,.54,.58),sky=(top,low),reach=max(2.5,c.radius*1.6,c.height*1.3),centre=(0,c.height/2,0))
  faces.extend([(arr([-R,0.,-R]),arr([-R,0,R]),arr([R,0,-R]),low),(arr([R,0,-R]),arr([-R,0,R]),arr([R,0,R]),low)]);stage(backdrop=True)
 elif place=='meadow':
  import meadow;ground=meadow.ground;look(shot.get('look','meadow'))
 else:raise KeyError("set: 'studio' or 'meadow' (for the river: draw him with Creature in your copy of forest.py)")
 y0=ground(0,0);H=max(c.height/.6,shot['widthM']*c.k*h/w/.86 if shot.get('widthM') else 2*c.radius*h/w/.86);d=2.004*H     # H = metres from bottom to top of the picture
 def frame(t):
  ang,yaw,zoom,lift=sample(shot,t);a=radians(yaw);c.draw(ang,(0,y0,0),(sin(a),0,cos(a)));done(matte=True)
  y=y0+H*(.3+lift)/zoom;return shoot(t,[0,y+.10*d,d],[0,y,0],zoom)
 return frame
if __name__=='__main__':
 glb,shot,out=_ARG[:3];shot=json.load(open(shot));fps=shot.get('fps',24);sec=shot.get('seconds',5);frame=scene(glb,shot)
 if out.endswith('.jpg'):frame(float(_ARG[3]) if len(_ARG)>3 else 0.).resize((shot['w'],shot['h']),Image.Resampling.LANCZOS).save(out,quality=95)
 else:
  tmp=os.environ.get('TF_CLIP') or tempfile.mkdtemp();os.environ['TF_CLIP']=tmp;film(frame,sec,tmp,fps)
  subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(fps),'-i',tmp+'/f%03d.jpg','-vf',f"scale={shot['w']}:{shot['h']}:flags=lanczos",'-c:v','libx264','-pix_fmt','yuv420p','-crf','17',out],check=True)
  import shutil;shutil.rmtree(tmp)
