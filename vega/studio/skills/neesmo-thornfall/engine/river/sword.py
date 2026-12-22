"""The slab: a 2.1 m greatsword traced from the drawing. Own space: grip centre at the origin, blade down -y, width x, thickness z."""
from armor import *
q=lambda *p:[((x-392)*.00067,(420-y)*.00067) for x,y in p]              # drawing pixels -> metres
# outlines, clockwise from the top left
LEFT=q((255,880),(247,1500),(246,2120),(241,2560),(240,2760),(228,2880),(215,2980),(190,3110),(168,3205))
TIP=q((168,3205),(250,3188),(335,3170),(398,3140),(450,3110),(446,3070),(462,3100),(530,3030),(560,2970),(578,2900),(588,2888),(580,2872),(600,2820),(612,2800),(610,2770),(625,2745),(625,2706))
NOTCH=q((625,2706),(560,2699),(530,2688),(556,2676),(626,2655))
BLADE=LEFT[:-1]+TIP+NOTCH[1:]+q((612,2650),(612,900),(400,860))
DARK=q((330,800),(330,2100),(326,2780),(316,2920),(300,3070),(380,3008),(450,2950),(480,2890),(500,2840),(512,2775),(514,2745),(440,2730),(470,2716),(512,2712),(514,800))
STRIP=q((518,800),(545,778),(570,742),(592,752),(622,758),(632,792),(629,925),(600,928),(622,965),(630,1090),(632,1700),(632,2350),(604,2392),(590,2396),(612,2408),(631,2440),(631,2640),(610,2650),(545,2676),(520,2712),(514,2600),(518,2400),(512,2000),(518,1400))
NECK=q((350,596),(432,596),(436,618),(452,644),(482,668),(537,676),(540,686),(524,694),(521,800),(516,880),(516,1500),(262,1500),(262,900),(214,860),(222,742),(240,690),(217,646),(246,662),(275,669),(306,656),(332,634),(347,612))
EYE=q((296,704),(316,768),(279,752),(283,722))
def build_sword():
 L=[];w=lambda p,k=STL:L.append((p,k));S=lambda c:shapely.points(c)
 def faces(o,z,base,holes=(),kind=STL,step=.012,lip=LIP,lipw=.004,bev=.002,colf=None,th=None,extra=None,wear=.5,ang=.8):
  """same outline on both flats; z = height above the middle plane"""
  for s in (1,-1):w(cut(o,lambda u,d,s=s:np.stack([u[:,0],u[:,1],s*(z(u,d) if callable(z) else z+0*d)],1),base,holes,th or ((lambda u,d:z(u,d)*.98) if callable(z) else z*.98),step,lip,lipw,bev,colf=colf,out=(0,0,-s*9.),extra=extra,wear=wear,ang=ang),kind)
 # grip: one leather tape wound down the tang, each turn lapping the last
 n=170;t=np.linspace(0,1,n);a=np.linspace(0,2*pi,33)[:-1];T_,A=np.meshgrid(t,a,indexing='ij');u=T_*6.5+A/(2*pi)+.10*np.sin(A);f=u-np.floor(u)
 r=1+.075*(1-f)*sm(f,0,.05);P=np.stack([.0265*r*np.cos(A),.124-.246*T_+0*A,.0200*r*np.sin(A)],-1);c=paint(P,LEATH*1.35,.4)*(.35+.65*sm(f,.0,.10))[...,None];c=lerp(c,LLIP*1.1,.6*bump(f,.13,.06))
 w(sheet(P,LEATH,None,.003,wrap=True,col=c,out=(0,0,0),ang=.4),LEA)
 # pommel: square iron head, bright worn cap, a small point on each side
 w(move(block(.0365,.022,.031,STEEL*.95,.20),None,(0,.233,0)));w(move(block(.034,.003,.028,LIP*1.5,.3),None,(0,.2545,0)));w(move(block(.0325,.045,.028,STEEL*.85,.20),None,(0,.169,0)));w(move(block(.0345,.007,.030,DSTEEL,.3),None,(0,.126,0)))
 for s,y in ((-1,.177),(1,.172)):w(horn([s*.028,y,0],[s*.055,y,0],.016,STEEL*.9,tip=LIP,k=4,n=5))
 # neck: forged shoulders with a hooked prong and an eye
 faces(NECK,.0195,DSTEEL,[EYE],lip=LIP*.8)
 # blade: bright ground edge all round a dark flat
 dk=G.Polygon(DARK);outer=G.LineString(LEFT+TIP[1:])
 def sd(u):p=S(u);return np.where(shapely.contains_xy(dk,u[:,0],u[:,1]),-1,1)*shapely.distance(dk.exterior,p)
 def right(u):return sm(u[:,0],.070,.088)*sm(u[:,1],-1.545,-1.530)
 def zb(u,d):
  s=sd(u);e=shapely.distance(outer,S(u));k=np.where(s<=0,1.,e/(e+np.maximum(s,0)+1e-6));k=np.maximum(k,right(u));return .0018+.0142*k-.0016*sm(-np.abs(s+.002),-.004,0)
 def cb(V,u,d):
  s=sd(u);e=shapely.distance(outer,S(u));n=noise(V,9);st=noise(V*[1,.10,1],70);glare=sm(noise(V*[.6,1,1]+5,5),.56,.62)
  br=arr([.130,.132,.136])*(.78+.30*n+.18*st+1.5*glare)[:,None];da=arr([.045,.046,.049])*(.75+.35*n+.20*st)[:,None]
  c=lerp(da,br,sm(s,-.0015,.0015));c=c*(1-.75*bump(s,0,.0022))[:,None]
  c=c*(1-.55*bump(u[:,0],(368-392)*.00067,.0016)*(s<0)*(u[:,1]>-1.05))[:,None]                    # the scored line beside the edge
  for a_,b_ in GASH:g=shapely.distance(G.LineString([a_,b_]),S(u));c=c*(1-.8*np.exp(-(g/.0016)**2))[:,None]
  return lerp(c,arr([.36,.36,.355]),.7*(1-sm(e,.001,.007)))
 GASH=[q((365,1845),(440,1818)),q((350,2352),(412,2305)),q((370,2632),(432,2525)),q((432,2525),(402,2482)),q((385,2610),(448,2570)),q((470,2450),(510,2415)),q((258,2750),(286,2868))]
 ex=[]
 for k in (-.0045,-.0018,0,.0018,.0045):
  g=dk.buffer(k,join_style=2).exterior.segmentize(.006);ex.append(arr(g.coords))
 for a_,b_ in GASH:
  a_,b_=arr(a_),arr(b_);nn=arr([b_[1]-a_[1],a_[0]-b_[0]]);nn=nn/np.linalg.norm(nn);tt=np.linspace(0,1,14)[:,None]
  for k in (-.003,0,.003):ex.append(a_+(b_-a_)*tt+nn*k)
 x0=(368-392)*.00067;yy=np.arange(-1.05,-.6,.006)
 for k in (-.003,0,.003):ex.append(np.stack([x0+k+0*yy,yy],1))
 ex=np.concatenate(ex);faces(BLADE,zb,STEEL,colf=cb,lip=None,lipw=.004,bev=.0003,step=.011,extra=ex,ang=.7)
 # the pale plate down the back
 def cs(V,u,d):
  n=noise(V+7,8);st=noise(V*[1,.10,1],70);g=sm(noise(V*[.6,1,1]+2,5),.56,.62);c=arr([.118,.120,.124])*(.75+.35*n+.2*st+1.4*g)[:,None];return c*(1-.35*sm(u[:,0],.140,.146)*sm(noise(V,7),.45,.5))[:,None]
 faces(STRIP,.0200,STEEL,colf=cs,lip=arr([.30,.30,.30]),lipw=.004,bev=.0025)
 # straps: flat bands lapped over both flats and closed round the edges
 def strap_(o,z,base,k=LEA,seed=0):
  x=arr(o)[:,0];lo,hi=x.min(),x.max()
  def zf(u,d):
   b=np.ones(len(u))
   if lo<-.085:b=np.minimum(b,np.clip((u[:,0]-lo)/.020,0,1))
   if hi>.155:b=np.minimum(b,np.clip((hi-u[:,0])/.012,0,1))
   return .002+z*np.sqrt(np.clip(1-(1-b)**2,0,1))+.0012*np.sin(u[:,1]*330+u[:,0]*60+seed)
  def cf_(V,u,d):
   n=noise(V+seed,14);st=noise(V*[.35,2.2,1]+seed,70);c=arr(base)*(.60+.45*n+.35*st)[:,None];return lerp(c,arr(base)*1.9,.6*(1-sm(d,.0015,.005)))
  faces(o,zf,base,kind=k,step=.009,lip=None,colf=cf_,th=lambda u,d:np.minimum(.004,zf(u,d)*.9),bev=.0003,ang=.5)
 BR=arr([.070,.036,.0135]);DK=arr([.036,.036,.038])
 strap_(q((210,838),(204,890),(246,902),(268,925),(330,962),(400,935),(475,895),(525,872),(470,874),(380,850),(300,832),(262,852)),.0250,BR*.92,seed=1)
 strap_(q((212,1018),(290,965),(400,925),(520,876),(655,888),(600,925),(530,960),(410,1015),(300,1045),(240,1062)),.0285,BR,seed=2)
 strap_(q((625,1105),(520,1090),(430,1092),(430,1120),(520,1140),(600,1145)),.0235,BR*.45,seed=9)
 strap_(q((212,1018),(262,1000),(410,1013),(520,1035),(646,1082),(620,1118),(520,1108),(430,1096),(320,1120),(248,1088)),.0265,BR*1.06,seed=3)
 strap_(q((204,1140),(320,1120),(430,1096),(520,1128),(622,1138),(626,1160),(560,1185),(430,1225),(330,1262),(290,1245),(232,1276),(246,1220),(224,1190),(228,1160)),.0300,BR*1.02,seed=4)
 strap_(q((320,1362),(400,1350),(512,1358),(517,1425),(640,1500),(642,1556),(604,1568),(540,1530),(420,1470),(360,1440),(332,1430)),.0262,DK*.95,seed=5)
 strap_(q((500,1392),(645,1436),(626,1492),(517,1428)),.0235,DK*1.1,seed=6)
 strap_(q((412,1692),(520,1640),(634,1568),(642,1626),(526,1676),(418,1728)),.0245,DK*1.1,seed=7)
 # two iron barbs, flat blades driven through under the straps
 for o,z in ((q((38,805),(110,768),(190,733),(260,750),(330,770),(430,790),(517,802),(516,862),(470,882),(420,858),(300,838),(205,842),(120,820)),.0232),(q((110,1335),(200,1290),(291,1246),(340,1268),(480,1284),(630,1290),(644,1362),(520,1356),(460,1362),(330,1376),(250,1366),(180,1348)),.0290)):
  zt=lambda u,d,z=z:.0015+(z-.0015)*sm(u[:,0],-.235,-.105)*np.where(u[:,0]>.155,np.sqrt(np.clip((.1692-u[:,0])/.0142,0,1)),1)
  faces(o,zt,DSTEEL*.95,lip=LIP*.8,lipw=.004,bev=.0,step=.010)
 V,N,C,K=[],[],[],[]
 for p,k in L:V.append(p[0]);N.append(p[1]);C.append(p[3]);K.append(np.full(len(p[0]),k))
 return [np.concatenate(x) for x in (V,N,C,K)]
