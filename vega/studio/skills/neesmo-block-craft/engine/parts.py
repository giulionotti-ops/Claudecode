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
