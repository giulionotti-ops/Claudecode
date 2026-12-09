# glitch frames (port of registry glitch block shader: row displacement, block scramble, RGB split, scanlines, posterize)
import numpy as np, cv2, subprocess, os, glob, shutil
V=os.getcwd()+'/'
d='/tmp/pd_frames_free'; shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
subprocess.run(['ffmpeg','-v','error','-i',V+'silent_free.mp4','-start_number','0',d+'/f%04d.png'],check=True)
def rand(a): return (np.sin(a*12.9898+78.233)*43758.5453)%1
def glitch(img,k,inten):
    h,w=img.shape[:2]; rng=np.random.RandomState(k*7+3); out=img.copy()
    # row displacement
    for y0 in range(0,h,32):
        if rng.rand()<.55*inten: out[y0:y0+32]=np.roll(out[y0:y0+32],int((rng.rand()-.5)*.22*w*inten),axis=1)
    # block scramble
    for _ in range(int(14*inten)):
        bw,bh=int(w*rng.uniform(.1,.5)),int(h*rng.uniform(.01,.05)); x=rng.randint(0,w-bw);y=rng.randint(0,h-bh); dx=int((rng.rand()-.5)*.4*w)
        blk=np.roll(img[y:y+bh,x:x+bw],0,axis=1); xs=np.clip(x+dx,0,w-bw); out[y:y+bh,xs:xs+bw]=blk
    s=int(.035*w*inten)
    o=out.copy(); o[...,0]=np.roll(out[...,0],s,axis=1); o[...,2]=np.roll(out[...,2],-s,axis=1)  # BGR: ch0=B
    o[::4]=(o[::4]*.9).astype(np.uint8)
    lv=max(8,int(256-248*inten*.5)); o=(o//(256//lv))*(256//lv)
    return o
for k,fr in enumerate([132,133,134]):
    p=f'{d}/f{fr:04d}.png'; im=cv2.imread(p); inten=[.8,1.0,.9][k]; cv2.imwrite(p,glitch(im,k,inten))
subprocess.run(['ffmpeg','-v','error','-y','-framerate','30','-i',d+'/f%04d.png','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-r','30','-t','5.0','-an',V+'pink_dream_free_video.mp4'],check=True)
