# Ronin: two samurai in a half-ruined house at night. Fire in the irori, moonlight through the broken roof.
# Stills only. Same block grid (1 block = 1 m, 16 px per face) and standard 64x64 player model as Preceptory.
import bpy as b, os, random, sys
from math import *
from mathutils import Vector as V
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=int(os.environ.get('SAMPLES','48'));sc.cycles.use_denoising=True
sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=3;sc.cycles.volume_bounces=1;sc.cycles.transparent_max_bounces=8
sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.volume_step_rate=4
sc.render.resolution_x=1600;sc.render.resolution_y=900;sc.render.resolution_percentage=int(os.environ.get('PCT','100'))
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.2
sc.render.image_settings.file_format='PNG'
wd=b.data.worlds.new('Night');sc.world=wd;wd.color=(.006,.008,.02)
random.seed(21)
PF='scene_parts.py' if os.path.exists('scene_parts.py') else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','parts.py')
parts=open(PF).read().split('#---')
exec(parts[0])
GRASS=(.3,.48,.22,1);LEAF=(.22,.4,.18,1)
# ---------------- voxel world ----------------
W={}
def put(i,j,k,t):W[(i,j,k)]=t
def fill(i0,i1,j0,j1,k0,k1,t):
 for i in range(i0,i1+1):
  for j in range(j0,j1+1):
   for k in range(k0,k1+1):put(i,j,k,t)
T={'tatami':('planks_big_oak','tatami','planks_big_oak'),'dark':('planks_big_oak',)*3,'post':('log_big_oak','log_big_oak_top','log_big_oak_top'),
 'shoji':('shoji',)*3,'torn':('shoji_torn',)*3,'cobble':('cobblestone',)*3,'moss':('cobblestone_mossy',)*3,'ash':('coarse_dirt',)*3,
 'grass':('grass_side_carried','grass_top','dirt'),'dirt':('dirt',)*3,'gravel':('gravel',)*3,'leaves':('leaves_oak_opaque',)*3,
 'log':('log_spruce','log_spruce_top','log_spruce_top'),'roof':('planks_spruce',)*3}
ALPHA={'shoji','shoji_torn'}
# room interior x -4..3, y -3..4; walls i=-5, i=4, j=-4, j=5; ceiling k=4
fill(-5,4,-4,5,-1,-1,'cobble')
fill(-4,3,-3,4,-1,-1,'tatami')
fill(-2,1,-1,2,-1,-1,'cobble')        # stone surround of the hearth
fill(-1,0,0,1,-1,-1,'ash')            # the ash bed
for i in range(-5,5):
 for j in (-4,5):
  put(i,j,0,'dark');put(i,j,1,'shoji');put(i,j,2,'shoji');put(i,j,3,'post')
for j in range(-4,6):
 for i in (-5,4):
  put(i,j,0,'dark');put(i,j,1,'shoji');put(i,j,2,'shoji');put(i,j,3,'post')
for i in (-5,-2,1,4):
 for j in (-4,5):fill(i,i,j,j,0,3,'post')
for j in (-1,2):
 for i in (-5,4):fill(i,i,j,j,0,3,'post')
for (i,j,k) in list(W):
 if W[(i,j,k)]=='shoji' and random.random()<.3:W[(i,j,k)]='torn'
fill(-5,4,-4,5,4,4,'roof')
for j in (-1,2):fill(-5,4,j,j,4,4,'post')
# the ruin: back wall caved in between the posts at x 1..3, roof torn open above the hearth and the back
for (i,k) in [(2,1),(2,2),(3,2),(3,1),(2,3),(3,3)]:W.pop((i,5,k),None)
W.pop((1,5,3),None)
for (i,j) in [(0,3),(1,3),(2,3),(1,4),(2,4),(3,4),(0,4),(-1,4),(3,3),(1,2),(2,2),(-1,3),(3,5),(2,5),(1,5)]:W.pop((i,j,4),None)
W.pop((-2,5,4),None)
put(3,4,-1,'cobble');put(2,4,-1,'moss');put(3,3,-1,'dark')   # floor smashed where the roof came down
# outside: grass, a gravel path, oak trees
for i in range(-16,17):
 for j in range(6,24):put(i,j,-1,'gravel' if j==8 else 'grass')
for i in range(-16,17):
 for j in range(-12,-4):put(i,j,-1,'grass')
for (ti,tj,th) in [(-9,12,5),(8,14,6),(13,10,4),(-4,19,6),(-13,16,4)]:
 fill(ti,ti,tj,tj,0,th-1,'log')
 for k in range(th-2,th+2):
  r=2 if k<th else 1
  for di in range(-r,r+1):
   for dj in range(-r,r+1):
    if (abs(di)+abs(dj)<=r+1) and (ti+di,tj+dj,k) not in W and random.random()<.92:put(ti+di,tj+dj,k,'leaves')
exec(parts[1].replace("blk(tex)","blk(tex,alpha=tex in ALPHA)"))
# ---------------- props ----------------
def lit(name,col,glow,alpha=None):
 return texmat(name+'*','blocks/'+name+'.png',glow=glow,alpha=alpha or False)
# campfire in the irori: four crossed logs and the flame sprite, plus a fire sprite above
cx,cy=0.0,1.0
clog=blk('campfire_log');ember=lit('campfire_log_lit_f',None,2.5);llit=texmat('loglit','blocks/campfire_log_lit_f.png',glow=1.2)
fire=obj('Campfire',None,None,(cx,cy,0))
for (x,y,rot) in [(0,-5/16,0),(0,5/16,0),(-5/16,0,pi/2),(5/16,0,pi/2)]:
 z=2/16 if rot==0 else 5/16
 o=tbox('Log',fire,(x,y,z),(16,4,4),clog,{'side':(0,0,16,4),'right':(0,4,4,4),'left':(0,4,4,4)});o.rotation_euler.z=rot
 tbox('Log glow',o,(0,0,2.05/16),(15.6,3.6,.1),llit,{'top':(0,4,16,4)})
tbox('Embers',fire,(0,0,.5/16),(14,14,1),ember,{'top':(0,8,16,8),'side':(0,8,16,1)})
def flamemat(name,path,k):
 m=b.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 tx=nt.nodes.new('ShaderNodeTexImage');tx.image=b.data.images.load(os.path.abspath(path));tx.interpolation='Closest'
 em=nt.nodes.new('ShaderNodeEmission');em.inputs[1].default_value=k;tr=nt.nodes.new('ShaderNodeBsdfTransparent');mx=nt.nodes.new('ShaderNodeMixShader');out=nt.nodes.new('ShaderNodeOutputMaterial')
 nt.links.new(tx.outputs[0],em.inputs[0]);nt.links.new(tx.outputs[1],mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(em.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],out.inputs[0]);return m
flm=flamemat('flame','blocks/campfire_f.png',float(os.environ.get('FLAME','1.5')))
fl2=texmat('fire','blocks/fire_0_f.png',alpha=True,glow=1.6)
for a in (pi/4,-pi/4):
 o=tbox('Flame',fire,(0,0,.82),(16,0,16),flm,{'front':(0,0,16,16),'back':(16,0,-16,16)});o.rotation_euler.z=a;o.visible_shadow=False
 if 0:o=tbox('Fire',fire,(0,0,.78),(13,0,13),fl2,{'front':(0,0,16,16),'back':(16,0,-16,16)});pass
# kettle hanging on a hook over the fire
iron=colmat('Iron',(.08,.08,.09,1),rough=.45);iron.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
if 0:tbox('Kettle',None,(cx,cy,1.72),(7,7,6),iron,{'side':(0,0,1,1)},tex=1)
if 0:tbox('Hook',None,(cx,cy,2.95),(1,1,34),colmat('Rope',(.25,.18,.11,1)),{'side':(0,0,1,1)},tex=1)
# fallen roof beam and debris
beam=tbox('Fallen beam',None,(3.3,3.4,1.55),(16,16,64),blk('log_spruce'),{'side':(0,0,16,16),'top':(0,0,16,16)});beam.scale=(.55,.55,1);beam.rotation_euler=(.95,0,.08)
for (x,y,z,r) in [(2.7,4.3,.06,.3),(1.6,3.9,.06,1.2),(3.2,2.6,.06,2.1)]:
 o=tbox('Plank',None,(x,y,z),(16,6,2),blk('planks_spruce'),{'side':(0,0,16,6)});o.rotation_euler=(0,.08,r)
sh=tbox('Fallen shoji',None,(-3.4,3.7,.35),(16,1,16),blk('shoji_torn',alpha=True),{'front':(0,0,16,16),'back':(0,0,16,16)});sh.rotation_euler=(1.25,0,.2)
# outside sky, moon and stars
sky=colmat('Sky',(.08,.08,.22,1),1.0);tbox('Sky',None,(0,45,5),(1800,1,700),sky,{'front':(0,0,1,1)},tex=1)
tbox('Sky back',None,(0,-30,5),(1800,1,700),sky,{'back':(0,0,1,1)},tex=1)
MD=V((.32,-.62,-.72)).normalized()
moonpos=V((0,1,1))-MD*42;moonpos.y=min(moonpos.y,44)
tbox('Moon',None,tuple(moonpos),(64,1,64),colmat('Moon',(1,.96,.86,1),14),{'front':(0,0,1,1)},tex=1)
star=colmat('Star',(1,1,1,1),6)
for _ in range(90):
 tbox('Star',None,(random.uniform(-50,50),44.5,random.uniform(4,40)),(3,1,3),star,{'front':(0,0,1,1)},tex=1)
# ---------------- samurai ----------------
exec(parts[2])
K=player('Kage','Kage');S=player('Tetsu','Tetsu')
gold=colmat('Gold',(.9,.66,.25,1),rough=.3);gold.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
silver=colmat('Silver',(.8,.82,.86,1),rough=.3);silver.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
steel=colmat('Steel',(.85,.86,.9,1),rough=.16);steel.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
lacq=colmat('Lacquer',(.02,.018,.02,1),rough=.22);wrap=colmat('Wrap',(.75,.72,.65,1))
def crest(R,m,moon_crest=False):
 h=R['head']
 if moon_crest:
  for a in (-.9,-.45,0,.45,.9):
   o=tbox('Crest',h,(sin(a)*3.6*P,-4.6*P,(8.4+cos(a)*1.6)*P),(1.2,.6,2.4),m,{'side':(0,0,1,1)},pxsize=P,tex=1);o.rotation_euler.y=a
 else:
  for s in (-1,1):
   o=tbox('Crest',h,(s*1.8*P,-4.7*P,10.2*P),(1,.6,7),m,{'side':(0,0,1,1)},pxsize=P,tex=1);o.rotation_euler.y=s*.42
  tbox('Crest disc',h,(0,-4.6*P,7.6*P),(2,.6,2),m,{'side':(0,0,1,1)},pxsize=P,tex=1)
crest(S,silver,True)
# Kage: tall curved gold kuwagata, gold mon, torn red cape, drawn katana held low
for sg in (-1,1):
 p=V((sg*1.6*P,-4.7*P,8.4*P));a=sg*.5
 for i,(ln,da) in enumerate([(3,0),(2.5,-sg*.55),(2,-sg*.6)]):
  a+=da;d=V((sin(a),0,cos(a)))
  o=tbox('Kuwagata',K['head'],tuple(p+d*ln/2*P),(1.3,.7,ln+.4),gold,{'side':(0,0,1,1)},pxsize=P,tex=1);o.rotation_euler.y=a;p=p+d*ln*P
tbox('Mon',K['head'],(0,-4.8*P,8.2*P),(2.4,.7,2.4),gold,{'side':(0,0,1,1)},pxsize=P,tex=1)
sodem=texmat('sode','skins/kage_sode.png',rough=.45)
for arm,sg in zip(K['arms'],(-1,1)):
 pv=obj('Sode pivot',None,arm,(sg*2.9*P,0,2.3*P));pv.rotation_euler.y=sg*.2
 tbox('Sode',pv,(0,0,-3.5*P),(1.5,5.6,7),sodem,{'right':(0,0,6,7),'left':(0,0,6,7),'front':(0,0,1,7),'back':(0,0,1,7),'top':(0,8,1,6),'bottom':(0,6,1,1)},pxsize=P,tex=16)
capem=texmat('cape','skins/cape.png',alpha=True,rough=.85)
cp=obj('Cape pivot',None,K['torso'],(0,3.0*P,12*P));cp.rotation_euler=(.2,0,.06)
tbox('Cape',cp,(0,0,-10*P),(10,1,20),capem,{'front':(1,1,10,20),'back':(12,1,10,20),'right':(0,1,1,20),'left':(11,1,1,20),'top':(1,0,10,1),'bottom':(11,0,10,1)},pxsize=P,tex=32)
def sword(par,pos,rot,drawn):
 g=obj('Sword',None,par,pos);g.rotation_euler=rot
 tbox('Hilt',g,(0,0,-3*P),(1.1,1.3,6),wrap,{'side':(0,0,1,1)},pxsize=P,tex=1)
 tbox('Tsuba',g,(0,0,.2*P),(3,3,.5),gold,{'side':(0,0,1,1)},pxsize=P,tex=1)
 if drawn:
  bl=tbox('Blade',g,(0,0,8.7*P),(.35,1.1,17),steel,{'side':(0,0,1,1)},pxsize=P,tex=1);bl.rotation_euler.x=-.04
 else:tbox('Scabbard',g,(0,0,9*P),(1.2,1.6,17),lacq,{'side':(0,0,1,1)},pxsize=P,tex=1)
 return g
# Kage (left) faces +x, hand on his sheathed sword; Tetsu (right) faces -x, blade drawn in chudan
K['root'].location=(-2.25,1.15,0);K['root'].rotation_euler.z=pi/2+.12
S['root'].location=(2.2,.85,0);S['root'].rotation_euler.z=-pi/2+.1
sword(K['torso'],(4.8*P,-.5*P,1.5*P),(-1.9,0,.25),False)
sword(K['torso'],(4.6*P,.6*P,2.2*P),(-1.75,0,.2),False).scale=(1,1,.62)
K['arms'][1].rotation_euler=(-.2,0,.12);K['arms'][0].rotation_euler=(-.35,0,-.28)
sword(K['arms'][0],(0,-.4*P,-10.6*P),(2.6,0,-.25),True)
K['head'].rotation_euler=(-.04,0,.1);K['torso'].rotation_euler=(0,0,.05)
K['legs'][0].rotation_euler.x=.18;K['legs'][1].rotation_euler.x=-.22
S['arms'][0].rotation_euler=(-1.05,0,-.32);S['arms'][1].rotation_euler=(-1.05,0,.32)
sword(S['arms'][0],(.8*P,-.6*P,-10.6*P),(pi/2+.75,0,-.15),True)
S['head'].rotation_euler=(.05,0,-.05)
S['legs'][0].rotation_euler.x=-.3;S['legs'][1].rotation_euler.x=.25
# ---------------- light ----------------
def plight(pos,col,power,size,name):
 d=b.data.lights.new(name,'POINT');d.energy=power;d.color=col;d.shadow_soft_size=size;o=obj(name,d,None,pos);o.visible_volume_scatter=False;return o
plight((cx,cy,.95),(1,.45,.14),int(os.environ.get('FIRE','420')),.3,'Fire light')
plight((cx,cy,.25),(1,.33,.08),140,.4,'Ember light')
wf=b.data.lights.new('Warm fill','AREA');wf.energy=70;wf.color=(1,.52,.24);wf.size=2.5;obj('Warm fill',wf,None,(cx,cy,3.7)).visible_volume_scatter=False
sd=b.data.lights.new('Moon','SUN');sd.energy=float(os.environ.get('MOON','14'));sd.color=(.55,.66,1);sd.angle=radians(.8)
mo=obj('Moon light',sd);mo.rotation_euler=MD.to_track_quat('-Z','Y').to_euler()
# moon haze: a thin volume over the whole set so the shafts through the roof show up
vm=b.data.materials.new('Haze');vm.use_nodes=True;nt=vm.node_tree;nt.nodes.clear()
pv=nt.nodes.new('ShaderNodeVolumePrincipled');pv.inputs['Density'].default_value=float(os.environ.get('HAZE','.06'));pv.inputs['Color'].default_value=(.85,.9,1,1);pv.inputs['Anisotropy'].default_value=.45
mo_=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(pv.outputs[0],mo_.inputs['Volume'])
hz=tbox('Haze',None,(0,3,4),(16*30,16*26,16*9),vm,{'side':(0,0,1,1),'top':(0,0,1,1),'bottom':(0,0,1,1)},tex=1)
# ---------------- cameras ----------------
SHOTS={'1_wide':((-.6,-2.85,2.7),(0.2,2.4,.9),17),
 '2_fire':((.25,-1.85,.62),(0,1.3,1.25),24),
 '3_kage':((-.65,.75,1.6),(-2.25,1.2,1.6),40),
 '6_kage_full':((0,-.9,1.45),(-2.25,1.15,1.12),25),
 '4_blade':((3.3,-1.9,1.3),(-1.2,1.6,1.3),32),
 '5_roof':((2.6,6.2,5.6),(0,1.0,.4),22)}
cam=obj('Lens',b.data.cameras.new('Lens'));sc.camera=cam;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=2.8
sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers');g=nt.nodes.new('CompositorNodeGlare');g.glare_type='FOG_GLOW';g.quality='MEDIUM';g.threshold=1.2;g.size=7;g.mix=-.72;out=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl.outputs[0],g.inputs[0]);nt.links.new(g.outputs[0],out.inputs[0])
want=os.environ.get('SHOT','').split(',') if os.environ.get('SHOT') else list(SHOTS)
for n in want:
 eye,look,lens=SHOTS[n];cam.location=eye;cam.rotation_euler=(V(look)-V(eye)).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
 cam.data.dof.focus_distance=(V(look)-V(eye)).length
 sc.render.filepath=os.path.abspath('stills/'+n+'.png');b.ops.render.render(write_still=True)
