import json,numpy as np,subprocess,wave
SR=44100;TM=json.load(open('timing.json'));N=int((TM['end']+.3)*SR);t=np.arange(N)/SR
def rd(f):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','s16le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
    return np.frombuffer(r,np.int16)/32768.
out=np.zeros(N);rng=np.random.default_rng(3)
def add(sig,at,g=1.):
    i=int(at*SR);sig=sig[:max(0,N-i)];out[i:i+len(sig)]+=sig*g
# music: 140bpm D-minor tense pulse
bpm=140;beat=60/bpm;mus=np.zeros(N)
roots=[73.42,73.42,58.27,65.41]  # D D Bb C
for k in range(int(TM['end']/(beat/2))+1):
    st=k*beat/2;f=roots[(k//8)%4];n=int(beat/2*SR);tt=np.arange(n)/SR
    env=np.exp(-tt*9);note=(np.sign(np.sin(2*np.pi*f*tt))*.5+np.sin(2*np.pi*f*2*tt)*.4)*env
    i=int(st*SR);note=note[:N-i];mus[i:i+len(note)]+=note*.18
    if k%2==0:  # kick
        kt=np.arange(int(.18*SR))/SR;kick=np.sin(2*np.pi*(50+90*np.exp(-kt*30))*kt)*np.exp(-kt*16);mus[i:i+len(kick)][:N-i]+=kick[:N-i]*.5
    if k%4==2:  # snare
        sn=rng.normal(0,1,int(.12*SR))*np.exp(-np.arange(int(.12*SR))/SR*30);mus[i:i+len(sn)][:N-i]+=sn[:N-i]*.15
pad=sum(np.sin(2*np.pi*f*t+np.sin(t*.7)) for f in (293.66,349.23,440.))*.03
mus+=pad
# duck under voice
duck=np.ones(N)
for a,b in TM['lines']:
    duck[int(a*SR):int(b*SR)]=.45
duck=np.convolve(duck,np.ones(2000)/2000,'same')
out+=mus*duck
# voice
for i,(a,b) in enumerate(TM['lines']): add(rd(f'voice/f{i+1}.wav'),a,1.0)
# sfx
def whoosh(d=.35):
    n=int(d*SR);x=rng.normal(0,1,n);x=np.convolve(x,np.ones(30)/30,'same');return x*np.sin(np.linspace(0,np.pi,n))**2*.5
def boom(d=1.4):
    n=int(d*SR);tt=np.arange(n)/SR;return (np.sin(2*np.pi*(40+40*np.exp(-tt*4))*tt)*.9+np.convolve(rng.normal(0,1,n),np.ones(80)/80,'same')*2)*np.exp(-tt*2.5)*.6
def splashs(d=1.0):
    n=int(d*SR);tt=np.arange(n)/SR;x=rng.normal(0,1,n);x=x-np.convolve(x,np.ones(8)/8,'same');return x*np.exp(-tt*4)*.5
def ding(f=880,d=.3):
    tt=np.arange(int(d*SR))/SR;return (np.sin(2*np.pi*f*tt)+.5*np.sin(2*np.pi*f*2*tt))*np.exp(-tt*12)*.3
ST=TM['starts']
for s in ST[1:]: add(whoosh(),s-.15,.6)
add(boom(),ST[2]+.05,.9);add(splashs(),ST[2]+.1,.8)
add(splashs(.6),ST[3]+1.5,.5)
add(whoosh(.5),ST[4]+.95,.7);add(boom(.5),ST[4]+1.5,.5)  # ember
add(splashs(),ST[5]+.4,.9);add(boom(.8),ST[5]+.4,.7)
for k in range(6): add(ding(1400,.08),ST[5]+.45+k*.12,.4)  # low-hp beeps
for k in range(4): add(ding([660,780,880,1100][k]),ST[6]+.35+k*.55 if k<3 else ST[6]+2.2,.8)
out=out/np.max(np.abs(out))*.89
w=wave.open('mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((out*32767).astype(np.int16).tobytes());w.close()
print('ok',N/SR)
