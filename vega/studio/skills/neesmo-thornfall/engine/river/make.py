"""MAKE: the steps around a clip, one command each. Look at the pictures it writes; it cannot judge them.

 python make.py clip x.glb shot.json out.mp4     all in one: check, preview sheet, render, file check, contact strip
 python make.py check x.glb [shot.json]          height, feet on the ground, loose parts (rest pose and every key of the shot)
 python make.py sheet x.glb out.jpg [shot.json]  8 pictures: 4 sides at rest, 4 moments of the shot
 python make.py sheet knight out.jpg [walk]      the same for a ready character (names: characters.py)
 python make.py compare old.jpg new.jpg out.jpg  before above after (old and new can also be mp4: middle frame)
 python make.py strip x.mp4 out.jpg [12]         frames of a finished video in one picture
clip stops when a part is loose; add --force when it is meant to fly free. Set TF_SHARE=/folder to get a copy of the results there.
"""
import os,sys,json,subprocess,shutil,tempfile
FORCE='--force' in sys.argv;ARGV=[a for a in sys.argv[1:] if a!='--force']
HERE=os.path.dirname(os.path.abspath(__file__))
isfile=lambda a:'.' in os.path.basename(a)
def loose(v,tol):
 """v = corners (n*3,3). Parts whose surface is further than tol from everything that hangs on the biggest part: [(gap, centre, size)]"""
 import numpy as np
 from scipy.spatial import cKDTree
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components as cc
 def key(x,step):                                             # one number per small cube of space
  q=np.round((x-x.min(0))/step).astype(np.int64);m=q.max(0)+1;return (q[:,0]*m[1]+q[:,1])*m[2]+q[:,2]
 i=np.unique(key(v,tol*.02),return_inverse=True)[1];f=i.reshape(-1,3);n=i.max()+1
 lab=cc(coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),(n,n)),False)[1][f[:,0]]
 P,L=[],[];tri=v.reshape(-1,3,3);edge=np.linalg.norm(tri-np.roll(tri,1,1),axis=2).max(1);k=np.clip(np.ceil(edge/(tol*.7)),1,40).astype(int)
 for m in np.unique(k):                                       # points all over the surface, closer together than tol
  q=tri[k==m];a,b=np.meshgrid(np.arange(m+1),np.arange(m+1));o=a+b<=m;a,b=a[o]/m,b[o]/m;w=np.stack([1-a-b,a,b],1)
  P.append(np.einsum('kc,ncj->nkj',w,q).reshape(-1,3));L.append(np.repeat(lab[k==m],len(w)))
 P,L=np.concatenate(P),np.concatenate(L);c=lab.max()+1;j=np.unique(key(P,tol*.5)*c+L,return_index=True)[1];P,L=P[j],L[j]
 pr=cKDTree(P).query_pairs(tol,output_type='ndarray');pr=pr[L[pr[:,0]]!=L[pr[:,1]]] if len(pr) else np.zeros((0,2),int)
 g=cc(coo_matrix((np.ones(len(pr)),(L[pr[:,0]],L[pr[:,1]])),(c,c)),False)[1][L];main=np.bincount(g).argmax();T=cKDTree(P[g==main])
 return sorted([(T.query(P[g==x])[0].min(),P[g==x].mean(0),np.ptp(P[g==x],0).max()) for x in np.unique(g) if x!=main],key=lambda r:-r[0])
def check(glb,shot=None,tol=.006):
 """tol: gap that counts as loose, as a part of his height"""
 import clip as C
 S=json.load(open(shot)) if shot else {};c=C.Creature(glb,S.get('height',1.8));ok=True;h=c.height
 print('%s: %.2f m tall in the clip, %d triangles, joints: %s'%(os.path.basename(glb),h,len(c.v)//3,', '.join(c.names)));floor=c.v[:,1].min()*c.k
 for t in [None]+sorted({k['t'] for k in S.get('keys',[]) if k.get('pose')}):
  v=c.pose(C.sample(S,t)[0] if t is not None else {})*c.k;name='rest' if t is None else '%.1f s'%t;bad=loose(v,tol*h);y=v[:,1].min()-floor
  if abs(y)>.02*h:print('  %s: lowest point is %+.0f cm from the ground'%(name,y*100))
  for d,p,size in bad:ok=False;print('  %s: LOOSE part, %.1f cm away, %.0f cm big, at x %.2f y %.2f z %.2f'%(name,d*100,size*100,*p))
 print('  nothing loose' if ok else '  fix these in model.py: move the part in, or give it something to hang on');return ok
def sheet(what,out,extra=None):
 import light as G
 from light import np,arr,Image,radians,sin,cos,X,Z
 from PIL import ImageDraw
 w,h=560,800;W=Image.new('RGB',(w*4,h*2));D=ImageDraw.Draw(W)
 if isfile(what):
  import clip as C
  S=dict(json.load(open(extra)) if extra else dict(keys=[dict(t=0)]));end=S['keys'][-1]['t'];S.update(w=w,h=h,ss=1.5);cells=[(None,a) for a in (0,45,90,180)]+[(end*k,S['keys'][0].get('yaw',0)+a) for k,a in((.2,0),(.45,90),(.7,180),(.95,-45))]
  for i,(t,a) in enumerate(cells):
   s=dict(S)
   if t is None:s.update(keys=[dict(t=0,yaw=a)],loops=[])
   else:s['keys']=[dict(k,yaw=a,zoom=1) for k in S['keys']]
   W.paste(C.scene(what,s)(t or 0.).resize((w,h),Image.Resampling.LANCZOS),(i%4*w,i//4*h));D.text((i%4*w+12,i//4*h+10),'rest %d'%a if t is None else '%.1f s'%t,fill='white',font_size=22)
 else:
  import characters as K
  if what not in K.CAST:sys.exit('no such character: %s. Ready ones: %s'%(what,', '.join(K.CAST)))
  act=extra or 'walk';act='stand' if what in('girl','boy') else act;H=K.CAST[what][0];wide=dict(dragon=1.45 if act in('walk','stand') else 2.1,red_knight=1.3).get(what,1.)            # room for wings and a raised blade
  for i,(a,ac) in enumerate([(x,y) for y in('stand',act) for x in(0,45,90,180)]):
   G.size(w*3//2//2*2,h*3//2//2*2);G.look('studio',reach=H*1.4*wide,centre=(0,H/2,0));R=60.;low=(.17,.18,.19);K.faces.clear()
   G.faces.extend([(arr([-R,0.,-R]),arr([-R,0,R]),arr([R,0,-R]),low),(arr([R,0,-R]),arr([-R,0,R]),arr([R,0,R]),low)]);G.stage(backdrop=True);u=radians(a)
   K.put(what,ac,1. if ac=='stand' else (1.2,2.2,3.2,4.4)[i-4] if ac in('roar','fire','look') else .3+.25*i,[0,0,0],Z*cos(u)+X*sin(u));d=2.004*H*1.35*wide;W.paste(G.shoot(1.,[0,H*.5+.1*d,d],[0,H*.5,0]).resize((w,h),Image.Resampling.LANCZOS),(i%4*w,i//4*h));D.text((i%4*w+12,i//4*h+10),f'{ac} {a}',fill='white',font_size=22)
 W.save(out,quality=92);print('look at',out)
def info(f):
 j=json.loads(subprocess.run(['ffprobe','-v','error','-count_packets','-show_entries','stream=codec_type,width,height,nb_read_packets,r_frame_rate:format=duration','-of','json',f],check=True,capture_output=True,text=True).stdout)
 v=[s for s in j['streams'] if s['codec_type']=='video'][0];return v['width'],v['height'],int(v['nb_read_packets']),float(j['format']['duration']),any(s['codec_type']=='audio' for s in j['streams'])
def grab(f,t):
 import io
 from PIL import Image
 return Image.open(io.BytesIO(subprocess.run(['ffmpeg','-v','error','-ss','%.3f'%t,'-i',f,'-frames:v','1','-f','image2pipe','-c:v','png','-'],check=True,capture_output=True).stdout)).convert('RGB')
def strip(f,out,n=12):
 from PIL import Image,ImageDraw
 n=int(n);w,h,_,sec,_=info(f);c=6 if h>w else 4;q=(330 if h>w else 560);s=q/w;hh=round(h*s);W=Image.new('RGB',(q*c,hh*-(-n//c)));D=ImageDraw.Draw(W)
 for i in range(n):t=(i+.5)*sec/n;x,y=i%c*q,i//c*hh;W.paste(grab(f,t).resize((q,hh)),(x,y));D.text((x+8,y+6),'%.1f s'%t,fill='white',font_size=20)
 W.save(out,quality=90);print('look at',out)
def compare(a,b,out):
 from PIL import Image,ImageDraw
 A,B=[grab(f,info(f)[3]/2) if f.lower().endswith(('.mp4','.mov','.webm')) else Image.open(f).convert('RGB') for f in(a,b)];tall=A.height>A.width*1.2
 B=B.resize((round(B.width*A.height/B.height),A.height) if tall else (A.width,round(B.height*A.width/B.width)),Image.Resampling.LANCZOS)
 W=Image.new('RGB',(A.width+B.width,A.height) if tall else (A.width,A.height+B.height));p=(A.width,0) if tall else (0,A.height);W.paste(A,(0,0));W.paste(B,p);D=ImageDraw.Draw(W);s=max(18,W.width//45)
 for (x,y),n in(((0,0),'BEFORE'),(p,'AFTER')):D.text((x+s//2,y+s//2),n,fill='white',stroke_width=2,stroke_fill='black',font_size=s)
 W.save(out,quality=93);print('look at',out)
def share(*files):
 d=os.environ.get('TF_SHARE')
 if d:
  for f in files:shutil.copy(f,d);print('copied to',os.path.join(d,os.path.basename(f)))
def clip(glb,shot,out):
 S=json.load(open(shot))
 if not check(glb,shot) and not FORCE:sys.exit('stopped: loose parts (--force renders anyway)')
 b=os.path.splitext(out)[0];sheet(glb,b+'-sheet.jpg',shot);subprocess.run([sys.executable,os.path.join(HERE,'clip.py'),glb,shot,out],check=True)
 w,h,n,sec,_=info(out);want=(S['w'],S['h'],round(S.get('seconds',5)*S.get('fps',24)))
 if (w,h,n)!=want:sys.exit(f'{out} is {w}x{h}, {n} frames; the shot asks for {want}')
 print('%s: %dx%d, %d frames, %.2f s, %.1f MB'%(out,w,h,n,sec,os.path.getsize(out)/1e6));strip(out,b+'-strip.jpg');share(out)
JOBS=dict(clip=(clip,3,3),check=(check,1,2),sheet=(sheet,2,3),compare=(compare,3,3),strip=(strip,2,3))
if __name__=='__main__':
 if not ARGV or ARGV[0] not in JOBS or not JOBS[ARGV[0]][1]<=len(ARGV)-1<=JOBS[ARGV[0]][2]:sys.exit(__doc__)
 fn=JOBS[ARGV[0]][0];a=[os.path.abspath(x) if isfile(x) else x for x in ARGV[1:]]      # light.py moves to its own folder
 for x in a[:2 if fn in(clip,compare) else 1]:
  if isfile(x) and not os.path.exists(x):sys.exit('not found: '+x)
 sys.exit(0 if fn(*a) is not False else 1)
