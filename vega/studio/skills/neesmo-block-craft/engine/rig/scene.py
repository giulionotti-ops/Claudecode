# Bendable block-craft rig (reference for every character): knees + elbows, swappable face expressions, walk -> crouch -> pick up sword -> talk. Grey studio.
import bpy as b,os,json
from math import sin,cos,pi,acos
from mathutils import Vector as V,Matrix as M,Euler
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=int(os.environ.get('SAMPLES','24'));sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE';sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=int(os.environ.get('PCT','100'))
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.render.fps=24
sc.render.film_transparent=True;sc.cycles.max_bounces=6
FPS=24;DUR=8.0;sc.frame_start=1;sc.frame_end=int(DUR*FPS)
PF='scene_parts.py' if os.path.exists('scene_parts.py') else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','parts.py')
src=open(PF).read().split('#---');exec(src[0])
W={};T={}
exec('def tbox'+src[1].split('def tbox',1)[1])
P=.9375/16
PARTS={'head':(0,0,8,8,8),'hat':(32,0,8,8,8),'body':(16,16,8,12,4),'jacket':(16,32,8,12,4),'rarm':(40,16,4,12,4),'rsleeve':(40,32,4,12,4),
 'larm':(32,48,4,12,4),'lsleeve':(48,48,4,12,4),'rleg':(0,16,4,12,4),'rpants':(0,32,4,12,4),'lleg':(16,48,4,12,4),'lpants':(0,48,4,12,4)}
def uvrects(u,v,w,h,d,r0=0,rh=None):
 rh=rh or h
 return {'top':(u+d,v,w,d),'bottom':(u+d+w,v,w,d),'right':(u,v+d+r0,d,rh),'front':(u+d,v+d+r0,w,rh),'left':(u+d+w,v+d+r0,d,rh),'back':(u+2*d+w,v+d+r0,w,rh)}
def segbox(name,par,part,center,inf,m,seg):
 u,v,w,h,d=PARTS[part];r=uvrects(u,v,w,h,d,0 if seg==0 else 6,6)
 if seg==0:r.pop('bottom')
 else:r['top']=(u+d,v+d+6,w,1)
 return tbox(name,par,tuple(c*P for c in center),(w+2*inf,d+2*inf,6+2*inf),m,r,pxsize=P,tex=64)
def bendlimb(name,par,pos,base_part,over_part,mb,mo,top_off,pivot_y):
 """two segments of 6 px; joint pivot at front (knee, pivot_y=-2) or back (elbow, +2) edge"""
 up=obj(name,None,par,pos)
 segbox(name+' up',up,base_part,(0,0,top_off-3),0,mb,0);segbox(name+' up o',up,over_part,(0,0,top_off-3),.25,mo,0)
 lo=obj(name+' joint',None,up,(0,pivot_y*P,(top_off-6)*P))
 segbox(name+' lo',lo,base_part,(0,-pivot_y,-3),0,mb,1);segbox(name+' lo o',lo,over_part,(0,-pivot_y,-3),.25,mo,1)
 return up,lo
def skinbox(name,par,part,center,inflate,m):
 u,v,w,h,d=PARTS[part]
 return tbox(name,par,tuple(c*P for c in center),(w+2*inflate,d+2*inflate,h+2*inflate),m,uvrects(u,v,w,h,d),pxsize=P,tex=64)
base=texmat('wren','skins/wren.png',rough=.7);over=texmat('wren o','skins/wren.png',alpha=True,rough=.7)
leather=colmat('Leather',(.07,.035,.018,1),rough=.6);gold=colmat('Gold',(.75,.5,.15,1),rough=.35)
root=obj('Wren');torso=obj('torso',None,root,(0,0,12*P))
skinbox('Body',torso,'body',(0,0,6),0,base);skinbox('Jacket',torso,'jacket',(0,0,6),.25,over)
head=obj('head',None,torso,(0,0,12*P))
skinbox('Head',head,'head',(0,0,4),0,base);skinbox('Hat',head,'hat',(0,0,4),.5,over)
# face expressions: one plane per expression just in front of the face, only one renders per frame
EX=[f[:-4] for f in sorted(os.listdir('faces')) if f.endswith('.png') and 'sheet' not in f]
FACE={}
for n in EX:
 o=tbox('Face '+n,head,(0,-4*P-.0012,4*P),(8,.01,8),texmat('face '+n,'faces/'+n+'.png',alpha=True,rough=.6),{'front':(0,0,16,16)},pxsize=P,tex=16)
 FACE[n]=o
# 3D extras: belt pouch, left pauldron
tbox('Pouch',torso,(-3.2*P,-2.6*P,2.6*P),(2.4,1.6,2.4),leather,{'side':(0,0,1,1)})
tbox('Pouch flap',torso,(-3.2*P,-3.45*P,3.4*P),(2.6,.3,1.1),colmat('Flap',(.26,.14,.07,1)),{'side':(0,0,1,1)})
arms=[];legs=[]
for s,a,sl in[(-1,'rarm','rsleeve'),(1,'larm','lsleeve')]:
 arms.append(bendlimb('arm'+str(s),torso,(s*6*P,0,10*P),a,sl,base,over,2,2))
for s,l,pn in[(-1,'rleg','rpants'),(1,'lleg','lpants')]:
 legs.append(bendlimb('leg'+str(s),root,(s*2*P,0,12*P),l,pn,base,over,0,-2))
tbox('Pauldron',arms[1][0],(.3*P,0,2.2*P),(5.2,5.2,1.6),leather,{'side':(0,0,1,1)})
tbox('Pauldron rim',arms[1][0],(.3*P,0,1.2*P),(5.6,5.6,.6),gold,{'side':(0,0,1,1)})
# sword: sprite extruded 1 px, blade along +z, grip centre at origin
img=b.data.images.load(os.path.abspath('skins/sword.png'));IW,IH=img.size;px=list(img.pixels)
def A(x,y):
 if not(0<=x<IW and 0<=y<IH):return 0
 return px[((IH-1-y)*IW+x)*4+3]>.5
vs,fs,uvs=[],[],[];gy=14.5  # grip centre row
for y in range(IH):
 for x in range(IW):
  if not A(x,y):continue
  cx,cz=(x-3)*P,(gy-y)*P;h=P/2;uc=((x+.5)/IW,1-(y+.5)/IH)
  quads=[((0,-1,0),[(-h,-h,h),(-h,-h,-h),(h,-h,-h),(h,-h,h)],True),((0,1,0),[(h,h,h),(h,h,-h),(-h,h,-h),(-h,h,h)],True),
   ((-1,0,0),[(-h,h,h),(-h,h,-h),(-h,-h,-h),(-h,-h,h)],not A(x-1,y)),((1,0,0),[(h,-h,h),(h,-h,-h),(h,h,-h),(h,h,h)],not A(x+1,y)),
   ((0,0,1),[(-h,h,h),(-h,-h,h),(h,-h,h),(h,h,h)],not A(x,y-1)),((0,0,-1),[(-h,-h,-h),(-h,h,-h),(h,h,-h),(h,-h,-h)],not A(x,y+1))]
  for n,cs,ok in quads:
   if not ok:continue
   k=len(vs);vs+=[(cx+a,c2,cz+c) for a,c2,c in cs];fs.append((k,k+1,k+2,k+3));uvs+=[uc]*4
me=b.data.meshes.new('Sword');me.from_pydata(vs,[],fs);uv=me.uv_layers.new()
for l in me.loops:uv.data[l.index].uv=uvs[l.vertex_index]
me.materials.append(texmat('sword','skins/sword.png',rough=.3));sword=obj('Sword',me)
mt=sword.active_material.node_tree.nodes['Principled BSDF'];mt.inputs['Metallic'].default_value=.6
# ---------------- studio: grey sweep via shadow catcher + flat grey composite ----------------
fl=b.data.meshes.new('Floor');fl.from_pydata([(-30,-30,0),(30,-30,0),(30,30,0),(-30,30,0)],[],[(0,1,2,3)]);floor=obj('Floor',fl)
floor.is_shadow_catcher=True;floor.data.materials.append(colmat('Floor',(.5,.5,.5,1)))
wd=b.data.worlds.new('W');sc.world=wd;wd.use_nodes=True;wd.node_tree.nodes['Background'].inputs[0].default_value=(.45,.45,.47,1);wd.node_tree.nodes['Background'].inputs[1].default_value=.6
def area(loc,look,e,size,c=(1,1,1)):
 L=obj('L',b.data.lights.new('L','AREA'),None,loc);L.data.energy=e;L.data.size=size;L.data.color=c
 L.rotation_euler=(V(look)-V(loc)).to_track_quat('-Z','Y').to_euler();return L
area((-2.5,-4,4.5),(0,0,.9),900,3,(1,.96,.9))
area((3.5,3,3),(0,0,1.1),500,2,(.85,.9,1))
area((4,-3,1.5),(0,0,.9),200,4)
# ---------------- animation ----------------
LEG=12*P
def ik(H):
 a=acos(max(-1,min(1,H/LEG)));return -a,2*a  # thigh forward, knee back
GRAB=4.35
def pose(t):
 """returns dict of channel values"""
 o={}
 # walk phase/amplitude
 amp=curve(t,(0,0),(.25,1),(2.35,1),(2.75,0))
 o['amp']=amp
 # crouch amount
 c=curve(t,(0,0),(3.35,0),(4.25,1),(4.65,1),(5.45,0))
 o['c']=c
 # yaw: face +x while walking, turn to camera after pickup
 o['yaw']=curve(t,(0,pi/2),(4.7,pi/2),(5.6,.25),(8,.25))
 return o
def face_at(t):
 seq=[(0,'neutral'),(.9,'blink'),(1.02,'neutral'),(1.55,'look_down'),(2.6,'surprise'),(3.25,'focus'),(3.9,'focus_blink'),(4.0,'focus'),
  (4.65,'grin'),(5.5,'smile'),(5.75,'smile_blink'),(5.87,'proud'),(6.15,'talk_open')]
 talk='talk_open talk_mid talk_wide talk_closed talk_o talk_open talk_mid talk_closed talk_wide talk_open talk_mid talk_closed'.split()
 for i,n in enumerate(talk):seq.append((6.15+i*.11,n))
 seq+=[(7.47,'smile'),(7.7,'smile_blink'),(7.82,'smile')]
 cur='neutral'
 for a,n in seq:
  if t>=a:cur=n
 return cur
x=-3.4;ph=0;prev=None
(ru,rl),(lu,ll)=arms;(Ru,Rl),(Lu,Ll)=legs
for f in range(1,sc.frame_end+1):
 t=(f-1)/FPS;o=pose(t);amp=o['amp'];c=o['c']
 PER=.9;ph+=2*pi/PER/FPS*(amp>0.001)
 x+=amp*(2*2*LEG*sin(.5))/PER/FPS*.92
 sw=sin(ph)
 kr=.05+.85*max(0,cos(ph))**1.5;kl=.05+.85*max(0,cos(ph+pi))**1.5
 thr=-.5*sw*amp;thl=.5*sw*amp;kr*=amp;kl*=amp
 H=LEG*(1-.04*amp*(1-cos(2*ph))/2*8)  # bob: hips drop when legs spread
 # crouch blend
 Hc=3.4*P;a,k=ik(Hc)
 hip=H*(1-c)+Hc*c
 lean=.08*amp+.68*c
 thr=thr*(1-c)+a*c+lean*0;thl=thl*(1-c)+(a+.25)*c;kr=kr*(1-c)+k*c;kl=kl*(1-c)+(k-.45)*c
 # crouch: thighs measured in root space; torso leans forward
 root.location=(x,0,hip-LEG);root.rotation_euler=(0,0,o['yaw'])
 # legs are parented to root at hip height LEG -> shift root down so hips sit at 'hip'
 Ru.rotation_euler=(thr,0,0);Rl.rotation_euler=(kr,0,0);Lu.rotation_euler=(thl,0,0);Ll.rotation_euler=(kl,0,0)
 torso.rotation_euler=(lean,0,0)
 # arms: swing while walking, right arm reaches to the ground, then raises the sword
 reach=curve(t,(0,0),(3.4,0),(4.25,1),(4.6,1),(5.3,0))
 raise_=curve(t,(0,0),(4.9,0),(5.7,1),(8,1))
 asw=.45*sw*amp
 rx=(asw)*(1-reach)+(-lean-.12)*reach
 rx=rx*(1-raise_)+(-.5)*raise_
 relb=(-.25*amp)*(1-reach)+(-.05)*reach;relb=relb*(1-raise_)+(-1.1)*raise_
 rz=.12*raise_
 ru.rotation_euler=(rx,.15*raise_,-.65*raise_);rl.rotation_euler=(relb,0,0)
 gest=curve(t,(0,0),(6.1,0),(6.4,1),(7.2,.8),(7.6,0))
 lx=(-asw)*(1-c)+(-lean*.6+.15)*c-.9*gest;lelb=-.25*amp-.3*c-1.0*gest
 lu.rotation_euler=(lx,0,-.1*c-.25*gest);ll.rotation_euler=(lelb,0,0)
 look=curve(t,(0,0),(1.5,0),(1.8,.45),(2.6,.45),(2.8,.2),(3.3,.55),(4.3,.6),(4.7,.1),(5.6,-.05),(8,-.05))
 turn=curve(t,(0,0),(5.6,0),(5.75,.15),(6.2,0),(8,0))
 head.rotation_euler=(look-lean*.75+.04*sin(t*9)*(6.15<t<7.45),0,turn+.05*sin(t*1.3))
 torso.location.z=12*P+.004*sin(t*1.7)
 for ob in(root,):key(ob,'location',f);key(ob,'rotation_euler',f)
 for ob in(torso,head,ru,rl,lu,ll,Ru,Rl,Lu,Ll):key(ob,'rotation_euler',f)
 key(torso,'location',f)
 cur=face_at(t)
 for n,fo in FACE.items():
  fo.hide_render=(n!=cur);fo.keyframe_insert('hide_render',frame=f)
# sword follows the hand from GRAB; before that it lies on the floor where the hand will grab it
OFF=M.Translation((0,-2*P,-5.2*P))@M.Rotation(pi/2,4,'X')
GF=int(GRAB*FPS)+1
sc.frame_set(GF);g=rl.matrix_world@OFF
loc,rot,_=g.decompose();e=rot.to_euler()
print('HAND Z AT GRAB',loc.z,'tilt',e)
ground=M.Translation((loc.x,loc.y,P/2))@M.Rotation(rot.to_euler().z,4,'Z')@M.Rotation(-pi/2,4,'X')
prev=None
for f in range(1,sc.frame_end+1):
 if f<GF-5:mw=ground
 elif f<GF:
  sc.frame_set(GF);gm=rl.matrix_world@OFF;u=ease((f-(GF-5))/5)
  l0,r0,_=ground.decompose();l1,r1,_=gm.decompose();mw=M.Translation(l0.lerp(l1,u))@r0.slerp(r1,u).to_matrix().to_4x4()
 else:sc.frame_set(f);mw=rl.matrix_world@OFF
 l,r,_=mw.decompose();eu=r.to_euler('XYZ',prev) if prev else r.to_euler('XYZ');prev=eu
 sword.location=l;sword.rotation_euler=eu;key(sword,'location',f);key(sword,'rotation_euler',f)
for ob in b.data.objects:
 if ob.animation_data and ob.animation_data.action:
  for fc in ob.animation_data.action.fcurves:
   for kp in fc.keyframe_points:kp.interpolation='LINEAR' if 'hide' not in fc.data_path else 'CONSTANT'
# camera: wide 3/4 on the walk, push in for the face
cam=obj('Cam',b.data.cameras.new('Cam'));sc.camera=cam;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=4
CS=os.environ.get('CAMSIDE')
for f in range(1,sc.frame_end+1):
 t=(f-1)/FPS;sc.frame_set(f);hp=torso.matrix_world.translation.copy()
 w=curve(t,(0,0),(4.7,0),(6.0,1),(8,1.08))
 if CS:eye=hp+V((0,-3.2,.1));look=hp;lens=45
 else:
  eye=V((hp.x+1.1,-4.1,1.0)).lerp(V((hp.x-.35,-2.8,1.45)),w)
  look=V((hp.x+.25,0,.92)).lerp(V((hp.x-.05,0,1.42)),w);lens=30+10*w
 cam.location=eye;cam.rotation_euler=(look-eye).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
 cam.data.dof.focus_distance=(look-eye).length
 key(cam,'location',f);key(cam,'rotation_euler',f);key(cam.data,'lens',f);key(cam.data.dof,'focus_distance',f)
# composite over flat grey
sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear();rl_=nt.nodes.new('CompositorNodeRLayers')
ao=nt.nodes.new('CompositorNodeAlphaOver');ao.inputs[1].default_value=(.36,.36,.37,1)
out=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl_.outputs[0],ao.inputs[2]);nt.links.new(ao.outputs[0],out.inputs[0])
SH=os.environ.get('STILLS')
if SH:os.makedirs('test',exist_ok=True)
if SH:
 for tt in SH.split(','):
  sc.frame_set(int(float(tt)*FPS)+1);sc.render.filepath=os.path.abspath('test/t_'+tt+'.png');b.ops.render.render(write_still=True)
else:
 b.ops.wm.save_as_mainfile(filepath=os.path.abspath('rig.blend'))
