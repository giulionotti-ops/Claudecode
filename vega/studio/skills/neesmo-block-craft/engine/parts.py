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

#---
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

#---
# player model, bendable: arms and legs are two 6 px segments. Knees pivot on the front edge (bend = +x),
# elbows on the back edge (bend = -x), so joints never open a gap. Optional animated face: faces/<skin>/<expr>.png
# (16x16, transparent, drawn over a plain-skin face) -> one plane per expression, show one per frame with setface().
import os
from math import sin,cos,acos,pi
P=.9375/16
PARTS={'head':(0,0,8,8,8),'hat':(32,0,8,8,8),'body':(16,16,8,12,4),'jacket':(16,32,8,12,4),'rarm':(40,16,4,12,4),'rsleeve':(40,32,4,12,4),
 'larm':(32,48,4,12,4),'lsleeve':(48,48,4,12,4),'rleg':(0,16,4,12,4),'rpants':(0,32,4,12,4),'lleg':(16,48,4,12,4),'lpants':(0,48,4,12,4)}
def uvrects(u,v,w,h,d,r0=0,rh=None):
 rh=rh or h
 return {'top':(u+d,v,w,d),'bottom':(u+d+w,v,w,d),'right':(u,v+d+r0,d,rh),'front':(u+d,v+d+r0,w,rh),'left':(u+d+w,v+d+r0,d,rh),'back':(u+2*d+w,v+d+r0,w,rh)}
def skinbox(name,par,part,center,inflate,m,slim=False):
 u,v,w,h,d=PARTS[part]
 if slim and ('arm' in part or 'sleeve' in part):w=3
 return tbox(name,par,tuple(c*P for c in center),(w+2*inflate,d+2*inflate,h+2*inflate),m,uvrects(u,v,w,h,d),pxsize=P,tex=64)
def segbox(name,par,part,center,inf,m,seg,slim=False):
 u,v,w,h,d=PARTS[part]
 if slim and ('arm' in part or 'sleeve' in part):w=3
 r=uvrects(u,v,w,h,d,0 if seg==0 else 6,6)
 if seg==0:r.pop('bottom')
 else:r['top']=(u+d,v+d+6,w,1)
 return tbox(name,par,tuple(c*P for c in center),(w+2*inf,d+2*inf,6+2*inf),m,r,pxsize=P,tex=64)
def bendlimb(name,par,pos,bp,op,mb,mo,top,piv,slim=False):
 up=obj(name,None,par,pos)
 segbox(name+' up',up,bp,(0,0,top-3),0,mb,0,slim);segbox(name+' up o',up,op,(0,0,top-3),.25,mo,0,slim)
 lo=obj(name+' joint',None,up,(0,piv*P,(top-6)*P))
 segbox(name+' lo',lo,bp,(0,-piv,-3),0,mb,1,slim);segbox(name+' lo o',lo,op,(0,-piv,-3),.25,mo,1,slim)
 return up,lo
def player(name,skin,slim=False):
 """root, torso, head, arms (upper arms), elbows, legs (thighs), knees, hands (grip empties on the forearms), faces"""
 base=texmat(skin,'skins/'+skin+'.png',rough=.7);over=texmat(skin+' overlay','skins/'+skin+'.png',alpha=True,rough=.7)
 root=obj(name);torso=obj(name+' torso',None,root,(0,0,12*P))
 skinbox('Body',torso,'body',(0,0,6),0,base);skinbox('Jacket',torso,'jacket',(0,0,6),.25,over)
 head=obj(name+' head',None,torso,(0,0,12*P))
 skinbox('Head',head,'head',(0,0,4),0,base);skinbox('Hat',head,'hat',(0,0,4),.5,over)
 aw=3 if slim else 4;arms=[];elbows=[];hands=[]
 for s,a,sl in[(-1,'rarm','rsleeve'),(1,'larm','lsleeve')]:
  up,lo=bendlimb(name+' arm'+str(s),torso,(s*(4+aw/2)*P,0,10*P),a,sl,base,over,2,2,slim)
  arms.append(up);elbows.append(lo);hands.append(obj(name+' hand'+str(s),None,lo,(0,-2*P,-5.2*P)))
 legs=[];knees=[]
 for s,l,pn in[(-1,'rleg','rpants'),(1,'lleg','lpants')]:
  up,lo=bendlimb(name+' leg'+str(s),root,(s*2*P,0,12*P),l,pn,base,over,0,-2);legs.append(up);knees.append(lo)
 faces={};fd=os.path.join('faces',skin)
 if os.path.isdir(fd):
  for f in sorted(os.listdir(fd)):
   if f.endswith('.png'):
    n=f[:-4];faces[n]=tbox(name+' face '+n,head,(0,-4*P-.0012,4*P),(8,.01,8),texmat(skin+' face '+n,os.path.join(fd,f),alpha=True,rough=.6),{'front':(0,0,16,16)},pxsize=P,tex=16)
 R=dict(root=root,torso=torso,head=head,arms=arms,elbows=elbows,legs=legs,knees=knees,hands=hands,faces=faces)
 if faces:setface(R,'neutral' if 'neutral' in faces else next(iter(faces)),None)
 return R
def setface(R,n,f):
 """show expression n, hide the rest; f = frame to key (None = just set)"""
 for k,o in R['faces'].items():
  o.hide_render=(k!=n)
  if f is not None:o.keyframe_insert('hide_render',frame=f)
RHUBARB={'A':'talk_closed','B':'talk_mid','C':'talk_open','D':'talk_wide','E':'talk_o','F':'talk_o','G':'talk_mid','H':'talk_open','X':'talk_closed'}
def walkpose(R,ph,amp,arm_amp=.45,arms=True):
 """walk cycle at phase ph (one cycle = two steps = 2*pi), amp 0..1: thigh swing, swing-knee bend, arm swing with soft elbows.
 Returns the hip drop (m, <=0) to add to root z so the stance foot stays on the floor."""
 sw=sin(ph)
 for i,sg in enumerate((-1,1)):
  q=ph+(0 if i==0 else pi)
  R['legs'][i].rotation_euler.x=sg*.5*sw*amp
  R['knees'][i].rotation_euler.x=(.05+.85*max(0,cos(q))**1.5)*amp
  if arms:
   R['arms'][i].rotation_euler.x=-sg*arm_amp*sw*amp
   R['elbows'][i].rotation_euler.x=-(.2+.15*max(0,-sg*sw))*amp
 return -12*P*(1-cos(.5*sw*amp))
def crouch(H):
 """two-bone leg IK, hip height H (m), foot under the hip -> (thigh x, knee x)"""
 a=acos(max(-1,min(1,H/(12*P))));return -a,2*a
def keyrig(R,f):
 for o in R['arms']+R['elbows']+R['legs']+R['knees']+[R['head'],R['torso'],R['root']]:key(o,'rotation_euler',f)
 key(R['root'],'location',f);key(R['torso'],'location',f)
