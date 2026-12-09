# Composites the two Off-Trend photos from CC0/PDM sources (all in free_photos/_dl). usage: python3 -I make_free_photos.py
import numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageEnhance
D='free_photos/_dl/'; W,H=736,1104
ld=lambda p:Image.open(D+p).convert('RGB')
# ---- hill: sky (cand_d/c10) + meadow (cand_d/c21) + generic beige computer (cand_c/c02), green pixel heart on screen
sky=ld('cand_d/c10.jpg'); sky=sky.crop((0,0,455,683)).resize((W,H),Image.LANCZOS)
sky=ImageEnhance.Color(sky).enhance(1.15)
im=sky.copy()
mea=ld('cand_d/c21.jpg').crop((0,500,1024,768)); mea=mea.resize((int(1024*2.1),int(268*2.1)),Image.LANCZOS).crop((300,0,300+W,563))
mea=ImageEnhance.Color(mea).enhance(1.35); mea=ImageEnhance.Brightness(mea).enhance(1.12)
# hill mask: dome rising to the right of centre
yy,xx=np.mgrid[0:H,0:W]; top=720-130*np.exp(-((xx-380)/330.0)**2)+0.12*(xx-380)*(xx>380)*0.0
hm=(yy>top).astype(np.float32); hm=np.array(Image.fromarray((hm*255).astype('uint8')).filter(ImageFilter.GaussianBlur(2)))/255.
gr=Image.new('RGB',(W,H)); 
gr.paste(mea.resize((W,H-560+60)),(0,560-60)) if False else None
g=mea.resize((W,H-int(top.min())),Image.LANCZOS); gl=Image.new('RGB',(W,H)); gl.paste(g,(0,int(top.min())))
# darker/greener toward bottom for depth
a=np.array(gl).astype(np.float32); t=np.clip((yy-top.min())/(H-top.min()),0,1)[...,None]
a=a*(1-.25*t)+np.array([20,70,25])*(.25*t)
im=Image.composite(Image.fromarray(a.clip(0,255).astype('uint8')),im,Image.fromarray((hm*255).astype('uint8')))
# computer sprite: key out the near-white backdrop + floor shadow
c=ld('cand_c/c02.jpg'); ca=np.array(c).astype(np.float32)
bg=np.array([ca[5,5],ca[5,-5],ca[-5,5]]).mean(0); dist=np.abs(ca-bg).sum(2)
al=np.clip((dist-22)/18,0,1); 
# drop the soft grey floor shadow: it is low-saturation and light, but the machine body is darker/beige; keep only strong parts
sat=ca.max(2)-ca.min(2); lum=ca.mean(2); body=((lum<225)|(sat>25))&(dist>40)
from scipy import ndimage as ndi
lab,n=ndi.label(body); big=np.argmax(ndi.sum(body,lab,range(1,n+1)))+1; body=ndi.binary_fill_holes(lab==big)
body=ndi.binary_erosion(body,iterations=1); al=np.array(Image.fromarray((body*255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.2)))/255.
ys,xs=np.where(body); box=(xs.min(),ys.min(),xs.max()+1,ys.max()+1)
spr=Image.fromarray(np.dstack([ca.astype('uint8'),(al*255).astype('uint8')])).crop(box)
# draw green pixel heart on the screen (screen is the pale cyan area)
sa=np.array(spr).copy(); scr=(sa[...,2]>200)&(sa[...,0]<215)&(sa[...,2]-sa[...,0]>25)&(sa[...,3]>200)
l2,n2=ndi.label(scr); 
if n2:
    k=np.argmax(ndi.sum(scr,l2,range(1,n2+1)))+1; sm=l2==k; sa[sm,:3]=(28,34,30)
    y0,y1=np.where(sm.any(1))[0][[0,-1]]; x0,x1=np.where(sm.any(0))[0][[0,-1]]
    pix=["0110110","1111111","1111111","0111110","0011100","0001000"]; cs=int((x1-x0)*.5/7); ox=(x0+x1)//2-cs*7//2; oy=(y0+y1)//2-cs*3
    for r,row in enumerate(pix):
        for q,ch in enumerate(row):
            if ch=='1': sa[oy+r*cs:oy+(r+1)*cs-1,ox+q*cs:ox+(q+1)*cs-1,:3]=(170,235,60)
spr=Image.fromarray(sa); sw=300; spr=spr.resize((sw,int(sw*spr.height/spr.width)),Image.LANCZOS)
px,py=250,700-spr.height+40
sh=Image.new('RGBA',im.size,(0,0,0,0)); ImageDraw.Draw(sh).ellipse((px-20,py+spr.height-35,px+sw+40,py+spr.height+25),fill=(10,40,10,120)); sh=sh.filter(ImageFilter.GaussianBlur(10))
im=Image.alpha_composite(im.convert('RGBA'),sh); im.alpha_composite(spr,(px,py)); im=im.convert('RGB')
im.save('free_photos/hill_computer_free.jpg',quality=93)
# ---- room: warm dark backdrop + CC0 bokeh string lights (cand_e/c04) + lamp glow
bo=ld('cand_e/c04.jpg'); bo=bo.crop((0,60,1024,600)).rotate(-8,expand=True,resample=Image.BICUBIC).resize((int(W*1.9),int(W*1.9*.62)),Image.LANCZOS)
base=np.zeros((H,W,3),np.float32); t=(yy/H)[...,None]; base[:]=np.array([34,20,12])*(1-.7*t)+np.array([12,8,5])*.7*t
lamp=np.exp(-(((xx-560)/190.)**2+((yy-690)/150.)**2))[...,None]*np.array([190,100,30])
base+=lamp
r=Image.fromarray(base.clip(0,255).astype('uint8'))
lay=Image.new('RGB',(W,H)); lay.paste(bo,(-230,40))
r=Image.fromarray(np.maximum(np.array(r),(np.array(lay).astype(np.float32)*1.1).clip(0,255)).astype('uint8'))
b2=bo.resize((int(bo.width*.8),int(bo.height*.8))).transpose(Image.FLIP_LEFT_RIGHT); l2_=Image.new('RGB',(W,H)); l2_.paste(b2,(-300,560))
r=Image.fromarray(np.maximum(np.array(r),(np.array(l2_).astype(np.float32)*.55).clip(0,255)).astype('uint8'))
r.save('free_photos/room_bokeh_free.jpg',quality=93)
