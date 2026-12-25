"""THE CHARACTER LIBRARY: every ready Thornfall character, drawn the same way in any scene.

 python characters.py              -> cast.jpg (everybody in the meadow), people.jpg (the dressed people), bases.jpg (the plain bodies), orcs.jpg (the three orcs walking), creatures.jpg (red knight, Morel, Reed, dragon walking), champions.jpg (dark, wrath, king and lion knight, Ragecleaver)
In a shot (your copy of forest.py, meadow.py or your own set):
  import characters as L
  L.put('orc_fur','walk',t,[x,y,z],f)      # f = facing. Draws him and hands him to the renderer (calls done() itself)
  loc = start + f*L.speed('orc_fur','walk')*t      # feet do not slide
Actions: 'stand' for all; 'walk' for all but the children; for the dragon also 'look', 'roar', 'fire' (each plays once from t=0, flames included; keep loc and f still) and 'fly' (on the spot: move loc yourself, loc = the air under his paws; way=function of t in degrees flies him round, head first, and replaces f: loc=dragon.along(way,t)); 'run' for Rowan, the orcs and the people (motion.py); 'leap' for orc_warrior (leap.py); any Quaternius clip name for Rowan, the orcs and the people.
"""
from light import *
from functools import lru_cache
import importlib
CAST={                                   # name: (metres to the top, who)
 'knight':(1.9,'plate, torn tabard, cape, sheathed sword, second helmet on his belt'),
 'rowan':(2.24,'Rowan, plain body, no clothes: a base to dress'),
 'rowan_armor':(2.3,'Rowan in spiked horned armour with fur; sword=True puts the slab greatsword in his hand'),
 'girl':(1.2,'girl in a linen dress and apron, braid'),
 'boy':(1.25,'boy in a tunic with a belt'),
 'man':(1.85,'man, plain body, no clothes: a base to dress'),
 'woman':(1.71,'woman, plain body: a base to dress'),
 'vera':(1.91,'Vera, tall woman, plain body: a base to dress'),
 'fat_man':(1.9,'big heavy man, round belly, thick arms and legs, plain body: a base to dress'),
 'fat_woman':(1.9,'big full-figured woman in heels, plain body: a base to dress'),
 'man_dressed':(1.85,'the man in tunic, belt, trousers and boots; no face or hair'),
 'woman_dressed':(1.71,'the woman, same clothes'),
 'vera_dressed':(1.91,'Vera, same clothes, red tunic'),
 'teen_girl':(1.45,'teen girl, same clothes'),
 'teen_boy':(1.54,'teen boy, same clothes'),
 'orc_warrior':(2.25,'orc warrior'),
 'orc_fur':(2.28,'orc warrior in fur'),
 'orc_spiked':(2.26,'orc warrior in spiked armour'),
 'red_knight':(1.9,'pale steel plate, slotted great helm, small ruby shield and thorn-leaf plates on one shoulder, red shoulder cloth, tabard and cape, two-handed sword'),
 'dark_knight':(2.1,'tall thin dark knight: crown of black thorns, spiked shoulders, torn purple robes; long thorn axe in his left hand'),
 'lion_knight':(2.2,'huge bare-armed warrior: pale skin, blank face plate, stone-coloured apron, sandals; greatsword in his left hand'),
 'wrath_knight':(2.1,'broad knight in worn green-grey plate: red skull helmet with one horn, skull on one shoulder, long torn skirt; burning sword and long red kite shield'),
 'king_knight':(2.12,'broad king in dark red plate: crowned helm with two small eyes, one huge shoulder plate, spiked collar; flail with a burning head in his left hand'),
 'horned_knight':(2.1,'yellow knight: bone skull face with pointed cheekbones, long horns arched back; long axe in his right hand, shield on his left arm'),
 'furnace_knight':(2.1,'grey steel skull with small amber eyes, short ridged horns, yellow barrel filters, amber cape; long double axe in his left hand'),
 'ragecleaver':(1.8,'horned demon woman: red and gold skin, long dark red hair, bone and iron armour, spiked tail that swings; great glowing blade in her left hand, across the shoulders when she stands'),
 'morel':(1.24,'mushroom wanderer: big mossy cap, green tunic, sword on his back'),
 'reed':(2.05,'frog wanderer: long legs, wrapped arms, skirt of leaves, glowing staff'),
 'dragon':(5.,'blue-grey dragon, 7.7 m long, wings; roars, breathes fire, flies'),
}
PEOPLE=('man','woman','vera','fat_man','fat_woman','man_dressed','woman_dressed','vera_dressed','teen_girl','teen_boy')
KNIGHTS=('knight','red_knight')
CHAMPIONS=('dark_knight','lion_knight','wrath_knight','king_knight','ragecleaver','horned_knight','furnace_knight')      # champions.py: weapon in the fist, stand and walk
BEASTS=dict(morel=('creatures','Morel'),reed=('creatures','Reed'),dragon=('dragon','Dragon'))      # own bones and own moves
DRAGON=('fly','look','roar','fire')
_mod=lru_cache(None)(importlib.import_module)
@lru_cache(None)
def beast(name):return getattr(_mod(BEASTS[name][0]),BEASTS[name][1])()
def _orc(name):return _mod('orcs').load(name[4:])
def _body(name):
 if name in PEOPLE:return _mod('people').load(name)
 if name.startswith('orc_'):return _orc(name)
 if name in CHAMPIONS:return _mod('champions').load(name)
 return _mod('rowan').BODY
def _pose(name,action,c,t):
 """bone matrices. c = phase in cycles, t = seconds"""
 if name in BEASTS:
  ok=('stand','walk')+(DRAGON if name=='dragon' else ())
  if action not in ok:raise ValueError(f"{name}: choose from {', '.join(ok)}")
  b=beast(name);return b.walk(c) if action=='walk' else getattr(b,{'look':'look_'}.get(action,action))(t)
 if name in CHAMPIONS and action not in('stand','walk'):raise ValueError(name+": 'stand' or 'walk'")
 o=_body(name) if name.startswith('orc_') or name in PEOPLE+CHAMPIONS else _mod(name)
 if action=='stand':return o.stand(t)
 if action=='walk':return o.walk(c)
 if action=='leap':
  if name!='orc_warrior':raise ValueError("'leap' is only made for orc_warrior")
  return _mod('leap').matrices(t)
 if action=='run':return o.run(c) if name=='rowan_armor' else _mod('motion').run(_body(name),c)      # motion.py: straight legs, push-off, bounce
 return o.floor(_body(name).retarget(action,t%_mod('qchar').lib_for(action).length(action)))
def _length(name,action):
 if name=='red_knight':return _mod(name).CYCLE
 if name in BEASTS:return beast(name).CYCLE
 if name=='knight':name='rowan'
 if action=='run':return _mod('motion').period(_body(name))
 clip={'walk':'Walk_Loop'}.get(action,action);return _mod('qchar').lib_for(clip).length(clip)
@lru_cache(None)
def speed(name,action='walk'):
 """metres per second, measured from the foot that is on the ground"""
 if action not in('walk','run') or name in('girl','boy'):return 0.
 if name in BEASTS or name in KNIGHTS:
  if action!='walk':raise ValueError(name+" only walks, he has no 'run'")
  return (beast(name).stride if name in BEASTS else _mod(name).STRIDE)/_length(name,action)
 b=_body(name)
 if action=='run':return _mod('motion').speed(b)
 T=_length(name,action);n=60;v=[]
 P=[_pose(name,action,i/n,i/n*T) for i in range(n)]
 for s in 'lr':
  z=arr([W[b.ix('ball_'+s)][:3,3] for W in P]);low=z[:,1]<z[:,1].min()+.02
  v+=[(z[i,2]-z[(i+1)%n,2])*n/T for i in range(n) if low[i] and low[(i+1)%n]]
 return float(np.median(v))
@lru_cache(None)
def _paint(name):
 """one flat colour per facet, averaged from the orc's texture: the painted-facet look of the style"""
 o=_orc(name);u=o.uv[o.F];h,w=o.cmap.shape[:2];C=0
 B=[(1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6),(.46,.46,.08),(.46,.08,.46),(.08,.46,.46)]
 for q in B:
  p=np.einsum('k,nkj->nj',arr(q),u);C=C+o.cmap[(p[:,1]%1*h).astype(int)%h,(p[:,0]%1*w).astype(int)%w]**2.2
 C=C/len(B);l=C@arr([.21,.72,.07])[:,None]+1e-4       # dark leather, fur and hair are lifted most, or they turn black in the full light
 return np.repeat(np.minimum(C*1.27*l**-.32,.8),3,0)
def _soup(v,n,c,loc,f):
 R=np.stack([np.cross(Y,f),Y,f],1);v=v@R.T+loc;mesh(v,n@R.T,np.arange(len(v)).reshape(-1,3),c)
def _ground(x,z):
 """height of the ground in the set that is loaded"""
 for m in ('road','forest','meadow'):
  if m in sys.modules:return sys.modules[m].ground(x,z)
 return 0.
ground=_ground
def _done(matte):faces.append((arr([0,-9.,0]),arr([.001,-9,0]),arr([0,-9.001,0]),(0,0,0)));done(matte=matte)
@lru_cache(8)
def _breath(loc,f):b=beast('dragon');return b.breath(lambda t:(b.fire(t),loc,f),floor=loc[1])
def _dragon(action,t,loc,f,way=None,**k):
 b=beast('dragon');D=_mod('dragon')
 if action!='fly':
  if k or way:raise ValueError("dragon: way= and the flight settings only go with 'fly'")
  t=min(max(t,0),dict(look=D.LOOKT,roar=D.ROAR,fire=D.FIRE)[action]);M=_pose('dragon',action,0,t)
 elif way:M,f=b.steer(t,way,**k)
 else:M=b.fly(t,**k)
 b.show(M,loc,f)
 if action=='fire':_breath(tuple(map(float,loc)),tuple(map(float,f))).draw(t)
 _done(True)
def put(name,action,t,loc,f,sword=False,phase=0.,**k):
 """draw one character at time t. loc = the ground under him, f = facing (level). k goes to knight.draw / red_knight.draw / girl / boy / the dragon's fly (glide, bank, climb, look, jaw, way)"""
 if name not in CAST:raise KeyError(f'{name}: choose from {", ".join(CAST)}')
 loc=arr(loc,float);f=unit(arr([f[0],0,f[2]],float))
 if name in('girl','boy'):
  if action!='stand':raise ValueError(name+" only has 'stand' (with hands that reach: rh=, lh=)")
  getattr(_mod('kid' if name=='girl' else 'boy'),name)(loc,f,t=t+phase,breath=sin(t*4.2),**k);return done(matte=True)
 if name=='knight':
  K=_mod('knight')
  if action not in('walk','stand'):raise ValueError("knight: 'walk' or 'stand'; for kneel and sit see knight.py")
  K.draw(K.walk(t/_length('rowan','walk')+phase) if action=='walk' else K.stand(t),loc,f,t,**k);return done()
 if name=='red_knight':                   # hands himself over in two groups, steel and cloth
  K=_mod(name)
  if action not in('walk','stand'):raise ValueError("red_knight: 'walk' or 'stand'; for kneel and sit see red_knight.py")
  K.draw(K.walk(t/K.CYCLE+phase) if action=='walk' else K.stand(t+phase),loc,f,t,**(dict(sword=sword) if sword else {}),**k);return
 if name=='dragon' and action in DRAGON:return _dragon(action,t+phase,loc,f,**k)
 c=t/_length(name,action)+phase if action in('walk','run') else 0.
 W=_pose(name,action,c,t+phase)
 if name in BEASTS:beast(name).show(W,loc,f);return _done(True)
 if name.startswith('orc_'):
  o=_orc(name);v=o.skin(W)[0][o.F];n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
  _soup(v.reshape(-1,3),np.repeat(n,3,0),_paint(name),loc,f);return _done(True)
 if name in CHAMPIONS:
  _soup(*_body(name).soup(W),loc,f);return _done(True)
 if name in PEOPLE:
  o=_body(name);v=o.skin(W)[0][o.F];n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
  _soup(v.reshape(-1,3),np.repeat(n,3,0),np.repeat(o.paint,3,0),loc,f);return _done(True)
 if name=='rowan':
  v,n,c_,_=_mod('rowan').parts(W);_soup(v,n,c_,loc,f);return _done(True)
 v,n,c_,kind=_mod('rowan_armor').dress(W,'hand' if sword else None);m=(kind==1)|(kind==4)     # steel and gold shine, fur and cloth do not
 w=(kind==2)|(kind==3);c_=np.array(c_,float);c_[w]=pbr(c_[w],.95)                             # fur and cloth say so themselves, or they gleam like steel
 for q,matte in((m,False),(~m,True)):_soup(v[q],n[q],c_[q],loc,f);_done(matte)
def cast_picture(more=(),w=3400,h=1080):
 """everybody but the dragon (too big, see creatures_picture) in one row in the meadow. more = extra [name, draw(loc,f)] to stand beside the knight"""
 from meadow import ground
 row=['orc_spiked','orc_warrior','orc_fur','rowan_armor','knight','red_knight','dark_knight','lion_knight','wrath_knight','king_knight','ragecleaver','horned_knight','furnace_knight',*more,'reed','morel','teen_girl','teen_boy','rowan','vera','man','woman','fat_man','fat_woman']
 gap=dict(orc_spiked=1.35,orc_warrior=1.35,orc_fur=1.3,rowan_armor=1.3,knight=1.05,red_knight=1.2,dark_knight=1.7,lion_knight=1.7,wrath_knight=2.1,king_knight=1.75,ragecleaver=1.9,horned_knight=2.,furnace_knight=1.9,reed=1.05,morel=1.3,teen_girl=.72,teen_boy=.8,rowan=1.1,vera=.85,man=.9,woman=.8,fat_man=1.35,fat_woman=1.)
 W=[gap[n] if isinstance(n,str) else 1.1 for n in row];x=-sum(W)/2
 size(w,h);look('meadow',reach=9.,shafts=0.,mist=.012)
 for n,g in zip(row,W):
  x+=g/2;p=[x,ground(x,0.),0.];f=unit(arr([-.05*x,0,1.]))
  put(n,'stand',1.,p,f) if isinstance(n,str) else n[1](arr(p),f)
  x+=g/2
 d=sum(W)/2+.25;return shoot(1.,[0,1.5,d*4.008*h/w*2.2],[0,1.13,0],2.2).crop((0,0,w,int(h*.66)))   # the row is wider than the meadow is deep: cut the edge of the set
def creatures_picture(t=1.):
 from meadow import ground
 size(1800,1000);look('meadow',reach=9.,shafts=0.);f=unit(arr([-.75,0,1.]))
 for name,x,z,p in (('red_knight',-2.9,2.6,0.),('morel',-1.5,3.4,.2),('dragon',1.4,-1.4,.1),('reed',3.4,2.8,.4)):put(name,'walk',t,[x,ground(x,z),z],f,phase=p)
 return shoot(t,[-1.2,1.9,13.4],[.35,2.15,0],1.12)
def champions_picture(t=1.):
 from meadow import ground
 size(2200,900);look('meadow',reach=9.,shafts=0.);f=unit(arr([-.35,0,1.]))
 for name,x,z,a in (('dark_knight',-4.05,.2,'stand'),('wrath_knight',-1.85,.7,'walk'),('lion_knight',.2,.2,'stand'),('king_knight',1.95,.2,'stand'),('ragecleaver',3.65,.5,'stand'),('horned_knight',-6.35,.5,'stand'),('furnace_knight',5.75,.3,'stand')):put(name,a,t,[x,ground(x,z),z],unit(arr([-1.,0,1.])) if name=='wrath_knight' else unit(arr([.4,0,1.])) if name=='horned_knight' else f)      # turned, so his shield shows; the horned knight the other way, or his shield hides him
 return shoot(t,[-.2,1.7,15.6],[-.2,1.45,.3],1.2)
def people_picture(t=1.):
 from forest import ground
 F=unit(arr([.12,0,1.]))
 for name,x,z in (('vera_dressed',-1.5,.8),('man_dressed',-.65,.7),('woman_dressed',.15,.8),('teen_boy',.9,.9),('teen_girl',1.6,1.)):put(name,'stand',t,[x,ground(x,z),z],F)
 fireflies(t);done(matte=True);return shoot(t,[.0,1.4,6.6],[-.05,.95,.8],1.2)
def bases_picture(t=1.):
 from forest import ground
 F=unit(arr([.12,0,1.]))
 for name,x,z in (('rowan',-2.3,.6),('man',-1.3,.8),('fat_man',-.15,.6),('fat_woman',.95,.7),('vera',1.75,.8),('woman',2.5,.9)):put(name,'stand',t,[x,ground(x,z),z],F)
 fireflies(t);done(matte=True);return shoot(t,[.0,1.5,9.4],[.05,1.05,.8],1.35)
def people_walk(t=1.):
 from forest import ground
 f=unit(arr([-1,0,.55]))
 for name,x,z,p in (('vera_dressed',-1.7,.9,0.),('man_dressed',-.8,.2,.3),('teen_girl',.0,.9,.55),('woman_dressed',.8,.1,.8),('teen_boy',1.7,.7,.15)):put(name,'walk',t,[x,ground(x,z),z],f,phase=p)
 fireflies(t);done(matte=True);return shoot(t,[-1.2,1.3,6.2],[.0,.95,.4],1.2)
def orcs_picture(t=1.):
 from forest import ground
 f=unit(arr([-1,0,.55]))
 for name,x,z,p in (('orc_warrior',-1.35,.75,0.),('orc_spiked',.2,-.1,.4),('orc_fur',1.75,.55,.7)):put(name,'walk',t,[x,ground(x,z),z],f,phase=p)
 fireflies(t);done(matte=True);return shoot(t,[-1.5,1.35,6.2],[.1,1.12,.2],1.12)
if __name__=='__main__':
 for n in CAST:print(n,'walk %.2f m/s'%speed(n),*(['run %.2f m/s'%speed(n,'run')] if n.startswith(('orc_','rowan')) or n in PEOPLE else []),flush=True)
 creatures_picture().save('creatures.jpg',quality=95);champions_picture().save('champions.jpg',quality=95);cast_picture().save('cast.jpg',quality=95);size();look('forest')          # the meadow pictures first: the forest set takes its place
 orcs_picture().save('orcs.jpg',quality=95);people_picture().save('people.jpg',quality=95);bases_picture().save('bases.jpg',quality=95)
