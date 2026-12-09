import numpy as np, cv2, os
from PIL import Image, ImageFilter, ImageDraw
from scipy import ndimage as ndi
R=np.random.RandomState(7)
P=os.path.join(os.getcwd(),'free_photos')+'/'
OUT=os.path.join(os.getcwd(),'assets')+'/'
W=1080
GX=-60;GY=300;PX=130;CA=(0,300);CB=(0,100);CC=(0,0)
def load(p): return np.asarray(Image.open(P+p).convert('RGB')).astype(np.float32)/255
def up(a,w,h,blur=0):
    r=cv2.resize(a,(w,h),interpolation=cv2.INTER_LANCZOS4)
    if blur: r=cv2.GaussianBlur(r,(0,0),blur)
    return np.clip(r,0,1)
def hexc(h): return np.array([int(h[i:i+2],16)/255 for i in (1,3,5)],np.float32)
STOPS=[(0,'#7A2A44'),(0.28,'#C5586A'),(0.55,'#EE8E86'),(0.8,'#F8BDB4'),(1,'#FFE6DE')]
def gmap(a):
    lum=(a@np.array([.3,.59,.11],np.float32))
    lum=np.clip((lum-lum.min())/(np.percentile(lum,99.5)-lum.min()+1e-6),0,1)
    xs=[s[0] for s in STOPS]
    out=np.stack([np.interp(lum,xs,[hexc(s[1])[c] for s in STOPS]) for c in range(3)],-1).astype(np.float32)
    return out
def grade(a,k=.55,lift=0.0):
    g=gmap(a); o=a*(1-k)+g*k
    o=o+lift*(hexc('#FFD9D2')-o)*0.5
    return np.clip(o,0,1)
def bloom(a,thr=.72,s=28,amt=.55):
    b=np.clip((a-thr)/(1-thr),0,1); b=cv2.GaussianBlur(b,(0,0),s)
    return 1-(1-a)*(1-b*amt)
def grad_v(h,stops):
    t=np.linspace(0,1,h)[:,None]
    xs=[s[0] for s in stops]
    return np.stack([np.interp(t[:,0],xs,[s[1][c] for s in stops]) for c in range(3)],-1)[:,None,:]*np.ones((1,W,1))
def noise(h,w,scale,seed):
    r=np.random.RandomState(seed); n=r.rand(h//scale+2,w//scale+2).astype(np.float32)
    return cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC)
def save(a,n,alpha=None):
    a=np.clip(a,0,1)
    if alpha is None: Image.fromarray((a*255).astype(np.uint8)).save(OUT+n,quality=94) if n.endswith('jpg') else Image.fromarray((a*255).astype(np.uint8)).save(OUT+n)
    else:
        rgba=np.dstack([a,np.clip(alpha,0,1)[...,None]]); Image.fromarray((rgba*255).astype(np.uint8),'RGBA').save(OUT+n)

# ---------- SKY (world y 0..1500) ----------
SKY_H=1500
c=load('sky_pink_cumulus.jpg'); c=c[:, (c.shape[1]-int(c.shape[0]*2/3))//2:][:, :int(c.shape[0]*2/3)]  # free pink cumulus, crop 2:3
sky=up(c,W,1620)[:SKY_H]
sky=grade(sky,.97,.14)
top=hexc('#F4EEF4'); sky[:420]=sky[:420]*(1-np.linspace(.55,0,420)[:,None,None])+top*np.linspace(.55,0,420)[:,None,None]
hz=hexc('#F8C9C0'); t=np.clip((np.arange(SKY_H)-980)/520,0,1)[:,None,None]**1.3
sky=sky*(1-t)+hz*t
# sun-ish glow at horizon centre
yy,xx=np.mgrid[0:SKY_H,0:W].astype(np.float32)
glow=np.exp(-(((xx-W*.5)/520)**2+((yy-1440)/330)**2)); sky=1-(1-sky)*(1-glow[...,None]*hexc('#FFD9C8')*.55)
# rainbow halo arc behind centre
rr=np.sqrt((xx-W*.5)**2+((yy-1560)/0.82)**2)
bands=[('#FF9FB8',0),('#FFD59A',22),('#FFF3B8',44),('#B8F0D0',66),('#A8D8FF',88),('#C8B4FF',110)]
rb=np.zeros((SKY_H,W,3),np.float32)
for h,o in bands:
    rb+=hexc(h)*np.exp(-((rr-(760-o))/16)**2)[...,None]
env=np.clip(1-np.abs(yy-1100)/700,0,1)
rb=cv2.GaussianBlur(rb,(0,0),9)
sky=1-(1-sky)*(1-np.clip(rb*.55,0,1))
sky=bloom(sky,.7,30,.5)
save(sky,'sky.jpg')

# ---------- FAR HILLS (alpha png 1080x420, placed above horizon) ----------
hh=520
hills=np.zeros((hh,W,3),np.float32); al=np.zeros((hh,W),np.float32)
for i,(base,amp,col,haze) in enumerate([(300,70,'#F0A9A6',.62),(360,60,'#E8938F',.45),(420,50,'#DC7C7C',.25)]):
    x=np.arange(W); prof=base-amp*(noise(1,W,200+i*60,i+3)[0]*1.6+ .5*noise(1,W,60,i+11)[0])
    prof=cv2.GaussianBlur(prof.reshape(1,-1),(0,0),14).ravel()
    m=(np.arange(hh)[:,None]>prof[None,:]).astype(np.float32); m=cv2.GaussianBlur(m,(0,0),2.2)
    texn=noise(hh,W,6,20+i)*.12
    col=hexc(col)*(1-haze)+hexc('#FBD6CB')*haze; layer=np.clip(col[None,None,:]+texn[...,None]-.06,0,1)*np.ones((hh,W,1))
    hills=hills*(1-m[...,None])+layer*m[...,None]; al=np.maximum(al,m)
hills=np.clip(hills/np.maximum(al[...,None],1e-3),0,1)
save(hills,'hills.png',np.clip(al*1.0,0,1))

# ---------- GROUND: river photo (world y 1500..2500) ----------
r=load('ground_lane_meadow.jpg')[GY:]; cw=int(r.shape[0]*1080/1010); x0=(r.shape[1]-cw)//2+GX; r=r[:, x0:x0+cw]
ground=up(r,W,1010,1.4)
ground=grade(ground,.97,.2)
fz=cv2.GaussianBlur(R.randn(1010,W).astype(np.float32),(0,0),sigmaX=1.0,sigmaY=5.0); fz/=fz.std(); ground=np.clip(ground*(1+fz[...,None]*.07)+0.0,0,1)
ground=np.clip((ground-ground.mean())*1.18+ground.mean(),0,1)
ground=ground*np.array([1.06,.98,.98])+.03
# water brighten: reflect sky (lighten centre)
ground=bloom(np.clip(ground,0,1),.55,22,.5)
# haze at top fade to horizon
mask=np.clip(np.arange(1010)/150,0,1)[:,None]**1.2
hzc=hexc('#F6C4BB')
tt=np.clip(1-np.arange(1010)/260,0,1)[:,None,None]**1.6
ground=ground*(1-tt*.6)+hzc*tt*.6
save(ground,'ground.png',np.repeat(mask,W,1))

# ---------- PAMPAS fur foreground (world y ~2330..2800) ----------
p=load('fur_pampas.jpg')   # CC0 pampas plumes on blue sky -> cut sky out, scatter copies into a field
bl=p[...,2]-p[...,0]; al_p=np.clip(1-(bl-.05)*5,0,1); al_p=cv2.GaussianBlur(al_p,(0,0),1.2)
cl_=p[:, 150:], al_p[:, 150:]
FH=780; fr=np.random.RandomState(11)
field=np.zeros((FH,W,3),np.float32); field[:]=np.linspace(.78,.45,FH)[:,None,None]*np.array([.95,.78,.8],np.float32)
for k in range(46):
    sc=fr.uniform(.55,1.15)*(0.6+0.8*k/46); cw_=int(cl_[0].shape[1]*sc); ch_=int(cl_[0].shape[0]*sc)
    im=cv2.resize(cl_[0],(cw_,ch_)); am=cv2.resize(cl_[1],(cw_,ch_))
    if fr.rand()<.5: im=im[:,::-1]; am=am[:,::-1]
    x=int(fr.uniform(-cw_*.5,W-cw_*.5)); y=int(FH*(0.05+0.95*k/46)-ch_*fr.uniform(.35,.75)); 
    xs0,xs1=max(x,0),min(x+cw_,W); ys0,ys1=max(y,0),min(y+ch_,FH)
    if xs1<=xs0 or ys1<=ys0: continue
    sub=im[ys0-y:ys1-y,xs0-x:xs1-x]; sa=am[ys0-y:ys1-y,xs0-x:xs1-x,None]
    field[ys0:ys1,xs0:xs1]=field[ys0:ys1,xs0:xs1]*(1-sa)+sub*sa
pf=up(field,W,780,0.6)
pf=grade(pf,.7,.1); pf=pf*np.array([1.04,.97,.97])
pf=bloom(pf,.65,18,.4)
h=pf.shape[0]
edge=(np.arange(h)[:,None]/(h*.38)).clip(0,1)
nz=noise(h,W,22,5)*.5+noise(h,W,7,6)*.5
am=np.clip((edge*1.6-1.0+ nz*.9-.15)*2.4,0,1)
am=cv2.GaussianBlur(am,(0,0),1.6)
save(pf,'fur.png',am)

# ---------- procedural tufts (front, alpha) ----------
def tufts(w,h,n,seed,lenr,thick,cols,blurv=0,clumps=None,sharp=1.0):
    img=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(img); r=np.random.RandomState(seed)
    for k in range(n):
        if clumps: cx,cy,sp=clumps[r.randint(len(clumps))]; x=cx+r.randn()*sp; y0=cy+abs(r.randn())*sp*0.5
        else: x=r.rand()*w; y0=h*(.35+.65*r.rand())
        L=r.uniform(*lenr)*(0.5+ (y0/h)); ang=np.deg2rad(r.randn()*17-90+ (x-w/2)/w*14)
        x1=x+np.cos(ang)*L; y1=y0+np.sin(ang)*L; bend=r.randn()*L*.25
        col=cols[r.randint(len(cols))]; col=tuple(int(max(0,min(255,v+r.randn()*10))) for v in col)
        pts=[(x+ (x1-x)*t+bend*np.sin(np.pi*t)*t, y0+(y1-y0)*t) for t in np.linspace(0,1,7)]
        d.line(pts,fill=col+(int(235*sharp),),width=max(1,int(thick*r.uniform(.6,1.4))),joint='curve')
    if blurv: img=img.filter(ImageFilter.GaussianBlur(blurv))
    return np.asarray(img).astype(np.float32)/255
dark=[(184,71,74),(200,86,88)];mid=[(232,133,127),(242,169,164),(226,120,120)];hi=[(255,217,210),(250,190,185)]
a=np.zeros((800,W,4),np.float32)
def over(a,b):
    ao=b[...,3:]+a[...,3:]*(1-b[...,3:]); c=(b[...,:3]*b[...,3:]+a[...,:3]*a[...,3:]*(1-b[...,3:]))/np.maximum(ao,1e-5); return np.dstack([c,ao])
cl=[(60,780,230),(1020,790,240),(540,800,420),(300,800,200),(820,800,220)]
for blurv,n,lenr,th,cols,seed in [(0,5200,(90,230),3,dark,1),(0,6000,(90,250),3,mid,2),(0,2400,(80,200),2,hi,3)]:
    a=over(a,tufts(W,800,n,seed,lenr,th,cols,blurv,cl))
a[...,:3]=bloom(a[...,:3],.7,10,.3)
save(a[...,:3],'tufts_mid.png',a[...,3])
# front: huge blurred strokes
b=tufts(W,800,1300,9,(220,520),9,mid+hi+dark,10,[(0,820,150),(1080,830,170),(250,830,120),(860,830,140)])
b[...,:3]=np.clip(b[...,:3]*1.05,0,1)
save(b[...,:3],'tufts_front.png',b[...,3])

# ---------- CLOUD sprites ----------
def cloud_sprite(path,box,out,size,seed,tint=None):
    a=load(path); H,Wd=a.shape[:2]; tw=min(Wd,int(H*size[0]/size[1])); th=int(tw*size[1]/size[0]); ox,oy=box if box else (0,0); a=a[oy:oy+th,ox:ox+tw]; a=up(a,size[0],size[1],1.0)
    a=grade(a,.85,.15)
    # blueish-lilac shadows, white highlights
    lum=a@np.array([.3,.59,.11],np.float32); sh=np.clip((0.88-lum)*3,0,1)[...,None]
    a=a*(1-sh*.55)+hexc('#B9B6D8')*sh*.55
    a=np.clip(a*1.08+.04,0,1)
    h,w=size[1],size[0]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    e=np.clip(1-(((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2),0,1)**.8
    e=e*(.55+.9*noise(h,w,40,seed))
    e=cv2.GaussianBlur(np.clip(e*1.5,0,1),(0,0),14)
    save(a,out,e)
cloud_sprite('cloud_a_src.jpg',CA,'cloud_a.png',(1000,800),31)
cloud_sprite('cloud_b_src.jpg',CB,'cloud_b.png',(1000,800),32)
cloud_sprite('cloud_c_src.jpg',CC,'cloud_c.png',(900,740),33)

# ---------- 3D star sprite ----------
def star(n,c1,c2,seed):
    S=512; im=Image.new('L',(S*4,S*4),0); d=ImageDraw.Draw(im); cx=cy=S*2
    pts=[]
    for i in range(4):
        ang=np.deg2rad(i*90-90); a2=ang+np.deg2rad(45)
        pts.append((cx+np.cos(ang)*S*1.72,cy+np.sin(ang)*S*1.72))
        for k in range(1,9):
            pass
        # concave curve to next tip via inner control point
    # build smooth concave star via parametric curve
    t=np.linspace(0,2*np.pi,720,endpoint=False)
    q=.8; rad=S*1.62/(np.abs(np.cos(t))**q+np.abs(np.sin(t))**q)**(1/q)
    pts=[(cx+np.cos(a)*r,cy+np.sin(a)*r) for a,r in zip(t,rad)]
    d.polygon(pts,fill=255); m=np.asarray(im.resize((S*2,S*2),Image.LANCZOS)).astype(np.float32)/255
    m=cv2.resize(m,(S,S),interpolation=cv2.INTER_AREA)
    dist=ndi.distance_transform_edt(m>.5).astype(np.float32); h=np.sqrt(np.clip(dist/ dist.max(),0,1))*1.0
    h=cv2.GaussianBlur(h,(0,0),3)
    gy,gx=np.gradient(h*60); nx,ny=-gx,-gy; nz=np.ones_like(nx); L=np.sqrt(nx**2+ny**2+nz**2); nx,ny,nz=nx/L,ny/L,nz/L
    lx,ly,lz=-0.5,-0.6,0.62; ln=np.sqrt(lx*lx+ly*ly+lz*lz); lx,ly,lz=lx/ln,ly/ln,lz/ln
    diff=np.clip(nx*lx+ny*ly+nz*lz,0,1)
    hv=np.array([0,0,1.]); hx,hy,hz_=lx,ly,lz+1; hn=np.sqrt(hx*hx+hy*hy+hz_*hz_); spec=np.clip((nx*hx+ny*hy+nz*hz_)/hn,0,1)**40
    # iridescent env (angle based)
    ir=.5+.5*np.cos(6.28*(nx*.9+ny*.6+np.array([0,.33,.66])[None,None,:]*1.0)) if False else None
    base=hexc(c1)[None,None,:]*(1-diff[...,None])+hexc(c2)[None,None,:]*diff[...,None]
    hue=.5+.5*np.cos(6.28318*((nx*.7+ny*.5)[...,None]+np.array([0,.33,.67])[None,None,:]))
    col=base*.78+hue*.22*np.array([1,.55,.9])[None,None,:]
    col=col*(.55+.6*diff[...,None])+spec[...,None]*.9
    rim=np.clip(1-nz,0,1)**2; col+=rim[...,None]*hexc('#FFD0F0')*.35
    save(np.clip(col,0,1),n,cv2.GaussianBlur(m,(0,0),.7))
star('star1.png','#7A1458','#FF6FC0',1)
star('star2.png','#A01A6A','#FFB0E0',2)

# ---------- bubble sprite ----------
def bubble(n,S=400,seed=0):
    yy,xx=np.mgrid[0:S,0:S].astype(np.float32); cx=cy=S/2; r=np.sqrt((xx-cx)**2+(yy-cy)**2)/(S/2*.94)
    th=np.arctan2(yy-cy,xx-cx)
    film=np.clip(r,0,1)**3.2; ph=film*5.0+0.4*np.cos(th*2+seed)+ .5
    col=.5+.5*np.cos(6.28318*(ph[...,None]+np.array([0,.33,.67])[None,None,:]))
    col=np.clip(col*np.array([1,.85,1.0])*.8+.2,0,1)
    alpha=(film*.75+np.clip(1-r,0,1)**.5*.05)*(r<1)*np.clip((1-r)*40,0,1)
    # secondary reflection arc bottom-right
    sp=np.exp(-(((xx-S*.30)/(S*.07))**2+((yy-S*.27)/(S*.045))**2)); sp2=np.exp(-(((xx-S*.70)/(S*.09))**2+((yy-S*.75)/(S*.03))**2))*.6
    col=col+ (sp+sp2)[...,None]*.9; alpha=np.maximum(alpha,np.clip(sp*1.2+sp2,0,1)*(r<1))
    save(np.clip(col,0,1),n,np.clip(alpha,0,1))
bubble('bubble1.png',400,0); bubble('bubble2.png',400,2.5)

# ---------- grain tile ----------
g=np.clip(.5+R.randn(960,540)*.22,0,1); Image.fromarray((np.dstack([g,g,g,np.full_like(g,1)])*255).astype(np.uint8)).save(OUT+'grain.png')
# ---------- composed world preview ----------
print('done')
