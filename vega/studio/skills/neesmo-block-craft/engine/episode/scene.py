# Preceptory: a Templar hall built on a true block grid (1 block = 1 m, 16 px per face),
# with standard 64x64 player-model characters.
import bpy as b, os, json, random
from math import *
from mathutils import Vector as V
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=3;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2;sc.cycles.use_animated_seed=False
sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_prefilter='FAST';sc.cycles.transparent_max_bounces=6
sc.render.resolution_x=960;sc.render.resolution_y=540;sc.render.resolution_percentage=100;sc.view_settings.exposure=-.44;sc.render.use_persistent_data=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=8
sc.world=b.data.worlds.new('Night');sc.world.color=(.03,.025,.06);sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
random.seed(13)
F=24;sc.render.fps=F;sc.frame_end=round(json.load(open('episode.json'))['seconds']*F)
def obj(name,data=None,parent=None,pos=(0,0,0)):
 o=b.data.objects.new(name,data);sc.collection.objects.link(o);o.parent=parent;o.location=pos;return o
def key(o,prop,f):o.keyframe_insert(data_path=prop,frame=f)
def ease(x):
 x=min(1,max(0,x));return x*x*(3-2*x)
def curve(t,*p):
 v=p[0][1]
 for (a,x),(c,y) in zip(p,p[1:]):v+=(y-x)*ease((t-a)/(c-a))
 return v
mats={}
def texmat(name,path,tint=None,alpha=False,glow=0,rough=.85):
 if name in mats:return mats[name]
 m=b.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;p=nt.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=rough
 tx=nt.nodes.new('ShaderNodeTexImage');tx.image=b.data.images.load(os.path.abspath(path),check_existing=True);tx.interpolation='Closest'
 col=tx.outputs[0]
 if tint:
  mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1
  nt.links.new(col,mx.inputs[6]);mx.inputs[7].default_value=tint;col=mx.outputs[2]
 nt.links.new(col,p.inputs['Base Color'])
 if alpha:nt.links.new(tx.outputs['Alpha'],p.inputs['Alpha'])
 if glow:nt.links.new(col,p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=glow
 mats[name]=m;return m
def colmat(name,c,glow=0,rough=.8):
 m=b.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=c;p.inputs['Roughness'].default_value=rough
 if glow:p.inputs['Emission Color'].default_value=c;p.inputs['Emission Strength'].default_value=glow
 return m
def blk(n,**k):return texmat(n+str(k.get('tint','')),'blocks/'+n+'.png',**k)
GRASS=(.36,.55,.25,1);LEAF=(.25,.42,.22,1)
# ---------------- voxel world ----------------
W={}
def put(i,j,k,t):W[(i,j,k)]=t
def fill(i0,i1,j0,j1,k0,k1,t):
 for i in range(i0,i1+1):
  for j in range(j0,j1+1):
   for k in range(k0,k1+1):put(i,j,k,t)
# block type -> (side, top, bottom)
T={'stone':('stonebrick',)*3,'moss':('stonebrick_mossy',)*3,'crack':('stonebrick_cracked',)*3,'spruce':('planks_spruce',)*3,'dark':('planks_big_oak',)*3,
 'log':('log_oak','log_oak_top','log_oak_top'),'slog':('log_spruce','log_spruce_top','log_spruce_top'),'shelf':('bookshelf','planks_oak','planks_oak'),
 'barrel':('barrel_side','barrel_top','barrel_top'),'grass':('grass_side_carried','grass_top','dirt'),'dirt':('dirt',)*3,'gravel':('gravel',)*3,
 'leaves':('leaves_spruce_opaque',)*3,'cobble':('cobblestone',)*3}
# floor, walls, ceiling
fill(-6,5,-4,5,-1,-1,'spruce')
for i in range(-6,6):
 for j in range(-4,6):
  if i in (-6,5) or j==-4:put(i,j,-1,'stone')
fill(-6,5,6,6,0,4,'stone');fill(-6,-6,-4,6,0,4,'stone');fill(5,5,-4,6,0,4,'stone')
for (i,j,k) in list(W):
 if W[(i,j,k)]=='stone' and k>=0 and random.random()<.22:W[(i,j,k)]=random.choice(['moss','crack'])
fill(-6,5,-4,6,5,5,'dark')
for x in (-6,-1,5):fill(x,x,6,6,0,4,'log')
for j in (-4,1):
 fill(-6,-6,j,j,0,4,'log');fill(5,5,j,j,0,4,'log')
for j in (-1,3):fill(-5,4,j,j,4,4,'slog')
# openings: door (x -3..-2), window (x 1..3, z 1..3)
for k in (0,1):W.pop((-3,6,k))
for i in (1,2):
 for k in (1,2):W.pop((i,6,k))
# furniture
fill(-5,-5,2,4,0,1,'shelf');put(-5,-2,0,'barrel');put(-5,-3,0,'barrel');put(-5,-2,1,'barrel');put(4,3,0,'barrel');put(4,4,0,'barrel');put(4,4,1,'barrel')
# outside: grass yard, gravel path, spruce silhouettes
for i in range(-14,15):
 for j in range(7,22):put(i,j,-1,'gravel' if (-4<=i<=-2 and j<=9) or (j==8 and -4<=i<=8) else 'grass')
for (ti,tj,th) in [(-9,13,5),(6,15,6),(11,11,4),(-3,18,6),(2,20,5),(-12,17,4),(9,19,5)]:
 fill(ti,ti,tj,tj,0,th-1,'slog')
 for k in range(2,th+2):
  r=max(0,(th+1-k)//2)
  for di in range(-r,r+1):
   for dj in range(-r,r+1):
    if abs(di)+abs(dj)<=r+ (1 if k<th else 0) and (di,dj)!=(0,0) or k>=th:
     if (ti+di,tj+dj,k) not in W:put(ti+di,tj+dj,k,'leaves')
# faces: direction -> (normal, four corners as (TL,BL,BR,TR) seen from outside)
D={( 0,-1,0):[(0,0,1),(0,0,0),(1,0,0),(1,0,1)],(0,1,0):[(1,1,1),(1,1,0),(0,1,0),(0,1,1)],(-1,0,0):[(0,1,1),(0,1,0),(0,0,0),(0,0,1)],
 (1,0,0):[(1,0,1),(1,0,0),(1,1,0),(1,1,1)],(0,0,1):[(0,1,1),(0,0,1),(1,0,1),(1,1,1)],(0,0,-1):[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]}
UVQ=[(0,1),(0,0),(1,0),(1,1)]
groups={}
for (i,j,k),t in W.items():
 for d,cs in D.items():
  if (i+d[0],j+d[1],k+d[2]) in W:continue
  tex=T[t][1] if d==(0,0,1) else T[t][2] if d==(0,0,-1) else T[t][0]
  g=groups.setdefault(tex,([],[],[]));n=len(g[0])
  g[0].extend((i+c[0],j+c[1],k+c[2]) for c in cs);g[1].append((n,n+1,n+2,n+3));g[2].extend(UVQ)
for tex,(vs,fs,uvs) in groups.items():
 me=b.data.meshes.new(tex);me.from_pydata(vs,[],fs);uv=me.uv_layers.new()
 for l in me.loops:uv.data[l.index].uv=uvs[l.vertex_index]
 tint=GRASS if tex=='grass_top' else LEAF if tex.startswith('leaves') else None
 me.materials.append(blk(tex,tint=tint) if tint else blk(tex));obj('World '+tex,me)
# ---------------- generic textured box (px units, per-face uv rects in a 16x16 texture) ----------------
def tbox(name,par,pos,size,m,rects,pxsize=1/16,tex=16):
 """size in px; rects: face->(x0,y0,w,h) in texture px; faces missing use 'side'"""
 x1,y1,z1=[s*pxsize/2 for s in size];x0,y0,z0=-x1,-y1,-z1
 C={'front':[(x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1)],'back':[(x1,y1,z1),(x1,y1,z0),(x0,y1,z0),(x0,y1,z1)],
  'right':[(x0,y1,z1),(x0,y1,z0),(x0,y0,z0),(x0,y0,z1)],'left':[(x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1)],
  'top':[(x0,y1,z1),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1)],'bottom':[(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)]}
 vs,fs,uvs=[],[],[]
 for f,cs in C.items():
  r=rects.get(f,rects.get('side'))
  if r is None:continue
  u0,v0,w,h=r;n=len(vs);vs+=cs;fs.append((n,n+1,n+2,n+3))
  uvs+=[(u0/tex,1-v0/tex),(u0/tex,1-(v0+h)/tex),((u0+w)/tex,1-(v0+h)/tex),((u0+w)/tex,1-v0/tex)]
 me=b.data.meshes.new(name);me.from_pydata(vs,[],fs);uv=me.uv_layers.new()
 for l in me.loops:uv.data[l.index].uv=uvs[l.vertex_index]
 me.materials.append(m);return obj(name,me,par,pos)
# door: two spruce door halves, 3 px thick, hinged at x=-3 on the inside face of the wall
door=obj('Door hinge',None,None,(-3,6.0+1.5/16,0))
for z,n in [(.5,'door_spruce_lower'),(1.5,'door_spruce_upper')]:
 m=blk(n,alpha=True);tbox('Door',door,(.5,0,z),(16,3,16),m,{'front':(0,0,16,16),'back':(16,0,-16,16),'side':(0,0,3,16),'top':(0,0,16,3),'bottom':(0,0,16,3)})
# iron bars in the window
bars=blk('iron_bars',alpha=True)
for i in (1,2):
 for k in (1,2):tbox('Bars',None,(i+.5,6.5,k+.5),(16,1,16),bars,{'front':(0,0,16,16),'back':(0,0,16,16)})
# wall torches: stick from the torch texture, tilted off the wall, with a flame light
torch=blk('torch_on');flame=colmat('Flame',(1,.55,.16,1),9)
lights=[]
def light(pos,col,power,size,target=None,name='Light'):
 if isinstance(target,str):name,target=target,None
 d=b.data.lights.new(name,'AREA' if target else 'POINT');o=obj(name,d,None,pos);d.energy=power;d.color=col
 if target:o.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler();d.size=size
 else:d.shadow_soft_size=size
 return o
def walltorch(pos,out,power=26):
 p=obj('Torch',None,None,pos);ang=atan2(out[1],out[0])
 p.rotation_euler=(0,0,ang-pi/2)
 s=tbox('Torch stick',p,(0,0,0),(2,2,10),torch,{'side':(7,6,2,10),'top':(7,6,2,2),'bottom':(7,14,2,2)});s.rotation_euler.x=-.39
 fl=tbox('Torch flame',s,(0,0,.36),(2.2,2.2,2.2),flame,{'side':(0,0,1,1)})
 L=light((pos[0]+out[0]*.32,pos[1]+out[1]*.32,pos[2]+.42),(1,.45,.12),power,.12,'Torch light');lights.append(L);return p
walltorch((-4.5,5.93,2.4),(0,-1));walltorch((.5,5.93,2.4),(0,-1));walltorch((-4.93,-.5,2.3),(1,0));walltorch((4.93,1.5,2.3),(-1,0),22)
# banners: 20x40 px cloth, 1 px thick, on a small oak bar
for nm,x in [('Beauceant',-1.0),('Cross',4.0)]:
 m=texmat('banner '+nm,'blocks/banner_'+nm+'.png')
 tbox('Banner',None,(x,5.95,3.62-1.25),(20,1,40),m,{'side':(0,0,1,1)},tex=1)
oak=blk('planks_oak')
for x in (-1.0,4.0):tbox('Banner bar',None,(x,5.93,3.68),(22,2,2),oak,{'side':(0,0,16,2)})
# red carpet under the chest
carpet=blk('wool_colored_red')
for i in (-1,0):
 for j in (0,1):tbox('Carpet',None,(i+.5,j+.5,.5/16),(16,16,1),carpet,{'top':(0,0,16,16),'side':(0,0,16,1)})
# the chest: legacy 16 px chest, body rows 5-16, lid rows 0-5
CH=(-.0,1.0)
cf,cs,ct=blk('chest_front'),blk('chest_side'),blk('chest_top')
body=obj('Chest',None,None,(CH[0],CH[1],0))
def cpart(par,pos,h,v0,name):
 parts=[]
 for m,face in [(cf,'front'),(cs,'back'),(cs,'right'),(cs,'left')]:parts.append(tbox(name,par,pos,(16,16,h),m,{face:(0,v0,16,h)}))
 return parts
cpart(body,(0,0,11/32),11,5,'Chest body');tbox('Chest bottom',body,(0,0,11/32),(16,16,11),ct,{'bottom':(0,0,16,16)})
hinge=obj('Chest hinge',None,body,(0,.5,11/16))
cpart(hinge,(0,-.5,5/32),5,0,'Chest lid');tbox('Chest lid top',hinge,(0,-.5,5/32),(16,16,5),ct,{'top':(0,0,16,16),'bottom':(0,0,16,16)})
glowm=colmat('Treasure glow',(.05,.8,1,1),5)
tbox('Treasure',body,(0,0,10.6/16),(14,14,.4),glowm,{'top':(0,0,1,1)})
seam=tbox('Seam',body,(0,-.5-.2/16,11/16),(13,.3,.25),glowm,{'front':(0,0,1,1)})
cl=light((CH[0],CH[1]-.15,1.35),(.05,.72,1),0,.3,'Chest light');sl=light((CH[0],CH[1]-.75,.75),(.05,.72,1),0,.08,'Seam light')
keyl=light((-.6,-1.6,3.3),(1,.62,.34),55,1.6,(0,1.5,1.3),'Warm key');fill=light((2.6,-1.0,2.4),(1,.5,.25),22,1.2,(0,1.5,1.4),'Warm fill')
# ---------------- player model ----------------
P=.9375/16
PARTS={'head':(0,0,8,8,8),'hat':(32,0,8,8,8),'body':(16,16,8,12,4),'jacket':(16,32,8,12,4),'rarm':(40,16,4,12,4),'rsleeve':(40,32,4,12,4),
 'larm':(32,48,4,12,4),'lsleeve':(48,48,4,12,4),'rleg':(0,16,4,12,4),'rpants':(0,32,4,12,4),'lleg':(16,48,4,12,4),'lpants':(0,48,4,12,4)}
def uvrects(u,v,w,h,d):
 return {'top':(u+d,v,w,d),'bottom':(u+d+w,v,w,d),'right':(u,v+d,d,h),'front':(u+d,v+d,w,h),'left':(u+d+w,v+d,d,h),'back':(u+2*d+w,v+d,w,h)}
def skinbox(name,par,part,center,inflate,m,slim=False):
 u,v,w,h,d=PARTS[part]
 if slim and 'arm' in part or slim and 'sleeve' in part:w=3
 r=uvrects(u,v,w,h,d)
 o=tbox(name,par,tuple(c*P for c in center),(w+2*inflate,d+2*inflate,h+2*inflate),m,r,pxsize=P,tex=64);return o
def player(name,skin,slim=False):
 base=texmat(skin,'skins/'+skin+'.png',rough=.7);over=texmat(skin+' overlay','skins/'+skin+'.png',alpha=True,rough=.7)
 root=obj(name);torso=obj(name+' torso',None,root,(0,0,12*P))
 skinbox('Body',torso,'body',(0,0,6),0,base);skinbox('Jacket',torso,'jacket',(0,0,6),.25,over)
 head=obj(name+' head',None,torso,(0,0,12*P))
 skinbox('Head',head,'head',(0,0,4),0,base);skinbox('Hat',head,'hat',(0,0,4),.5,over)
 aw=3 if slim else 4;arms=[]
 for s,a,sl in [(-1,'rarm','rsleeve'),(1,'larm','lsleeve')]:
  arm=obj(name+' arm',None,torso,(s*(4+aw/2)*P,0,10*P))
  skinbox('Arm',arm,a,(0,0,-4),0,base,slim);skinbox('Sleeve',arm,sl,(0,0,-4),.25,over,slim);arms.append(arm)
 legs=[]
 for s,l,pn in [(-1,'rleg','rpants'),(1,'lleg','lpants')]:
  leg=obj(name+' leg',None,root,(s*2*P,0,12*P))
  skinbox('Leg',leg,l,(0,0,-6),0,base);skinbox('Pants',leg,pn,(0,0,-6),.25,over);legs.append(leg)
 return dict(root=root,torso=torso,head=head,arms=arms,legs=legs)
A=player('Aldric','Aldric');TO=player('Tomas','Tomas')
soldiers=[player('Soldier'+str(i),'Soldier') for i in range(3)]
# soldiers carry torches in the right hand
for i,s in enumerate(soldiers):
 h=obj('Held torch',None,s['arms'][0],(0,-.0,-10.5*P))
 st=tbox('Torch stick',h,(0,0,0),(2,2,10),torch,{'side':(7,6,2,10),'top':(7,6,2,2)})
 st.rotation_euler.x=1.05;st.location=(0,-.12,.1)
 tbox('Torch flame',st,(0,0,.36),(2.2,2.2,2.2),flame,{'side':(0,0,1,1)})
 L=light((0,0,0),(1,.45,.12),0,.15,'Soldier torch light');L.parent=h;L.location=(0,-.6,.15);s['light']=L
# ---------------- lights ----------------
light((-2.5,-4.5,3.6),(.75,.78,1),60,4,(0,2,1.4),'Front fill')
light((3.6,-1.5,3.9),(.5,.6,1),40,2.5,(0,2,1.2),'Side fill')
moon=light((2,12,9),(.55,.6,1),900,4,(1.5,6,1),'Moonlight')
light((0,3,4.6),(1,.6,.35),35,3,(0,2,0),'Ceiling bounce')
sky=colmat('Sky',(.2,.13,.42,1),1.4)
skyo=tbox('Sky',None,(0,40,6),(1600,1,500),sky,{'front':(0,0,1,1)},pxsize=1/16)
moonm=colmat('Moon',(1,.97,.85,1),6);tbox('Moon',None,(-9,39,14),(48,1,48),moonm,{'front':(0,0,1,1)})
# ---------------- performance ----------------
dialog=json.load(open('dialog.json'))
cues=[(a,n,json.load(open(str(a)+'.json'))['mouthCues']) for a,n,_ in dialog]
def talking(n,t):
 for a,s,seq in cues:
  if s==n:
   for c in seq:
    if c['start']<=t-a<c['end'] and c['value'] not in 'XA':return 1
 return 0
KNOCKS=[20.32,20.6,20.88,28.55,28.85];CLOSE=(24.95,25.6)
AP=(-1.35,1.75);TP=(1.15,1.3)
def animate(f,t):
 # Aldric
 R=A;amp=0;ph=0
 if t<1.3:p=V((-2.5,7.3-2.4*ease(t/1.3)*0-2.4*min(1,t/1.3),0));yaw=0;ph=t/.42;amp=.62
 elif t<2.5:p=V((-2.5,4.9,0));yaw=curve(t,(1.3,0),(1.62,pi),(2.5,pi))
 elif t<3.7:
  u=min(1,(t-2.75)/.95) if t>2.75 else 0;p=V((-2.5,4.9,0)).lerp(V((AP[0],AP[1],0)),u)
  yaw=curve(t,(2.5,pi),(2.75,.35),(3.4,.35),(3.7,1.0));ph=(t-2.75)/.42;amp=.62 if t>2.75 else 0
 else:
  p=V((AP[0],AP[1],0));yaw=curve(t,(3.7,1.0),(20.4,1.0),(20.75,2.1),(24.0,2.1),(24.4,1.0))
 R['root'].location=p;R['root'].rotation_euler.z=yaw
 sw=amp*sin(pi*ph)
 R['legs'][0].rotation_euler.x=sw;R['legs'][1].rotation_euler.x=-sw
 reach=curve(t,(1.55,0),(1.75,1),(2.2,1),(2.45,0))
 g=talking(0,t);gest=curve(t,(0,0),(7.3,0),(7.5,.5),(8.4,.4),(8.7,0),(13.3,0),(13.55,.7),(14.5,.55),(14.8,0),(24.4,0),(24.6,.8),(25.4,.6),(25.8,0))
 R['arms'][0].rotation_euler=(-sw*.8-1.35*reach-.2*startle(t),.05,0)
 R['arms'][1].rotation_euler=(sw*.8-1.0*gest-.2*startle(t),-.05-.2*gest,0)
 look=curve(t,(0,0),(3.6,0),(4.0,.38),(10.6,.38),(10.9,0),(13.0,0),(13.3,.38),(20.3,.38),(20.6,.45),(24.0,.45),(24.4,.38),(24.6,0),(26,0),(26.3,.38))
 pitch=curve(t,(0,0),(3.6,0),(4,-.05),(10.7,-.05),(10.95,.55),(13.0,.55),(13.3,-.05),(20.3,-.05),(20.6,-.15),(24,-.15),(24.4,.2),(25.7,.2),(26.1,-.05),(28,.3))
 R['head'].rotation_euler=(pitch+.06*g*sin(t*17),0,look)
 R['torso'].rotation_euler=(.03*g*sin(t*5),0,0);R['torso'].location.z=12*P+.006*sin(t*1.6)
 # Tomas
 R=TO;R['root'].location=V((TP[0],TP[1],0))
 yaw=curve(t,(0,-1.05),(20.42,-1.05),(20.8,-2.2),(24.0,-2.2),(24.5,-1.05))
 lean=curve(t,(24.7,0),(25.0,.25),(25.6,.25),(26.0,0))
 R['root'].rotation_euler.z=yaw;R['torso'].rotation_euler=(lean+.03*talking(1,t)*sin(t*5),0,0);R['torso'].location.z=12*P+.006*sin(t*1.6+1)
 g=talking(1,t);gest=curve(t,(0,0),(4.0,0),(4.3,.6),(5.6,.45),(6.0,0),(9.2,0),(9.45,.7),(10.3,.55),(10.6,0),(15.6,0),(15.85,.8),(16.8,.6),(17.2,0))
 close=curve(t,(24.6,0),(24.95,1.35),(25.6,1.2),(26.1,0))
 R['arms'][1].rotation_euler=(-1.0*gest-close-.2*startle(t),.2*gest,0)
 R['arms'][0].rotation_euler=(-close*.6-.2*startle(t),.05,0)
 for L in R['legs']:L.rotation_euler.x=0
 look=curve(t,(0,-.5),(3.6,-.5),(4.0,-.65),(10.6,-.65),(10.9,-.1),(13.0,-.1),(13.3,-.65),(20.4,-.65),(20.7,-.6),(24.0,-.6),(24.4,-.65),(24.7,0),(26.0,0),(26.3,-.65))
 pitch=curve(t,(0,-.05),(10.6,-.05),(10.9,.5),(13.0,.5),(13.3,-.05),(20.4,-.05),(20.7,-.12),(24,-.12),(24.6,.45),(25.9,.45),(26.3,-.05),(28,.3))
 R['head'].rotation_euler=(pitch+.06*g*sin(t*17+1),0,look)
 # soldiers outside: one goes to the door and knocks, two pass the window
 for i,S in enumerate(soldiers):
  if i==0:t0,t1,x0,x1,y=16.6,20.15,8.0,-2.5,7.45
  else:t0,t1,x0,x1,y=19.3+.55*i,25.6+.55*i,9.0+.5*i,-3.0,8.3+.8*i
  u=(t-t0)/(t1-t0);x=x0+(x1-x0)*min(1,max(0,u))
  moving=0<u<1;ph=(t-t0)/.42
  S['root'].location=V((x,y,0));S['root'].rotation_euler.z=-pi/2 if i or t<t1 else curve(t,(t1,-pi/2),(t1+.25,-pi))
  sw=.62*sin(pi*ph) if moving else 0
  S['legs'][0].rotation_euler.x=sw;S['legs'][1].rotation_euler.x=-sw
  knock=sum(max(0,1-abs(t-k+.08)/.1) for k in KNOCKS) if i==0 else 0
  S['arms'][0].rotation_euler=(-1.05-.03*sin(pi*ph),0,0)
  S['arms'][1].rotation_euler=(sw*.8-1.2*knock,0,0)
  S['head'].rotation_euler=(0,0,.25*sin(t*.9+i) if i else 0)
  S['light'].data.energy=(45*(1+.12*sin(t*19+i)+.07*sin(t*43+i))) if t0-.5<t<t1+12 else 0
  for o in (S['root'],S['legs'][0],S['legs'][1],S['arms'][0],S['arms'][1],S['head']):key(o,'location' if o is S['root'] else 'rotation_euler',f)
  key(S['root'],'rotation_euler',f);key(S['light'].data,'energy',f)
 for R in (A,TO):
  for o in [R['root']]:key(o,'location',f);key(o,'rotation_euler',f)
  for o in R['arms']+R['legs']+[R['head'],R['torso']]:key(o,'rotation_euler',f)
  key(R['torso'],'location',f)
def startle(t):return curve(t,(0,0),(20.3,0),(20.5,1),(23.9,.6),(24.5,0))
def shot(t):
 return next(a for end,a in [
 (3.6,((1.3-.1*t,-5.2+.25*t,2.7),(-1.6,4.2-.6*t,1.25),22)),
 (6.9,((-1.15,-1.15,1.8),(TP[0],TP[1],1.62),58)),
 (8.9,((1.0,-1.2,1.8),(AP[0],AP[1],1.62),58)),
 (10.9,((-.95,-1.3,1.75),(TP[0],TP[1],1.6),60)),
 (13.1,((1.2-.03*(t-10.9),-1.4+.08*(t-10.9),1.7),(CH[0],CH[1],.5),35)),
 (15.3,((1.05,-1.25+.05*(t-13.1),1.8),(AP[0],AP[1],1.62),60)),
 (17.7,((-1.0,-1.25+.05*(t-15.3),1.78),(TP[0],TP[1],1.62),60)),
 (21.4,((-.9,-4.6+.08*(t-17.7),1.45),(1.0,6,1.7),26)),
 (24.0,((2.0,3.55+.05*(t-21.4),1.8),(1.9,9,1.55),24)),
 (28.05,((.1,-3.3,2.35),(0,1.5,1.15),30)),
 (31,((.9-.03*(t-28.05),-1.6+.12*(t-28.05),1.3),(CH[0],CH[1],.5),40))] if t<end)
cam=obj('Lens',b.data.cameras.new('Lens'));sc.camera=cam;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=2.2
for f in range(1,sc.frame_end+1):
 t=(f-1)/F
 door.rotation_euler.z=curve(t,(0,-1.55),(1.7,-1.55),(2.2,0),(2.27,-.03),(2.34,0))-sum(.02*max(0,1-abs(t-k-.03)/.06) for k in KNOCKS)
 key(door,'rotation_euler',f)
 animate(f,t)
 op=1-ease((t-CLOSE[0])/(CLOSE[1]-CLOSE[0]))
 hinge.rotation_euler.x=-1.75*op+.03*max(0,1-abs(t-CLOSE[1]-.05)/.1);key(hinge,'rotation_euler',f)
 cl.data.energy=11*op*(1+.08*sin(t*5.1));key(cl.data,'energy',f)
 sl.data.energy=(1-op)*(2.2+.6*sin(t*3.3));key(sl.data,'energy',f)
 for i,L in enumerate(lights):L.data.energy=24*(1+.1*sin(t*17+i*2)+.06*sin(t*41+i));key(L.data,'energy',f)
 eye,look,lens=shot(t);cam.location=eye;cam.rotation_euler=(V(look)-V(eye)).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=lens;cam.data.dof.focus_distance=(V(look)-V(eye)).length
 key(cam,'location',f);key(cam,'rotation_euler',f);key(cam.data,'lens',f);key(cam.data.dof,'focus_distance',f)
sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers');g=nt.nodes.new('CompositorNodeGlare');g.glare_type='FOG_GLOW';g.quality='LOW';g.threshold=1.45;g.size=6;g.mix=-.79;out=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl.outputs[0],g.inputs[0]);nt.links.new(g.outputs[0],out.inputs[0])
b.ops.file.pack_all();b.ops.wm.save_as_mainfile(filepath=os.path.abspath('episode.blend'))
