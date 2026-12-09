import numpy as np, wave
from scipy.signal import butter, sosfilt
SR=48000; D=5.0; n=int(SR*D); t=np.arange(n)/SR
rng=np.random.default_rng(4)
def sm(a,b,x):
    x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def lp(x,f): return sosfilt(butter(2,f,'low',fs=SR,output='sos'),x)
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def hp(x,f): return sosfilt(butter(2,f,'high',fs=SR,output='sos'),x)
# rpm curve (mirror of scene)
def rpm(tt):
    r=np.full_like(tt,10000.0)
    m=(tt>=1.4)&(tt<1.8); u=(tt[m]-1.4)/0.4; r[m]=np.exp(np.log(10000)+(np.log(312)-np.log(10000))*u**0.7)
    m=(tt>=1.8)&(tt<2.0); r[m]=312+(156-312)*(tt[m]-1.8)/0.2
    m=(tt>=2.0)&(tt<4.3); r[m]=156
    m=(tt>=4.3)&(tt<4.8); u=sm(0,1,(tt[m]-4.3)/0.5); r[m]=np.exp(np.log(156)+(np.log(10000)-np.log(156))*u)
    return r
f=np.clip(np.log(rpm(t)/156)/np.log(10000/156),0,1)  # 0 slow .. 1 real
# smooth
f=np.clip(lp(f,30),0,1)
# roar: noise with spectrum tied to speed
noise=rng.standard_normal(n)
lo=lp(noise,900); mid=bp(noise,600,3500); hi=hp(noise,4500)
roar=lo*(0.5+0.5*f)+mid*(0.15+0.9*f)+hi*0.5*f**2
# modulate cutoff effect: extra rumble
roar*= (0.25+0.75*f**0.7)
roar+=lp(noise,140)*(0.5+0.9*f)*(1+0.25*np.sin(2*np.pi*38*t))
roar=np.tanh(roar*1.6)*0.7
# whine pitch follows rpm
fw=400+5600*f**1.2
ph=2*np.pi*np.cumsum(fw)/SR
whine=(np.sin(ph)+0.4*np.sin(2*ph+0.3)+0.2*np.sin(3.01*ph))*(0.08+0.3*f**1.5)
# slow-mo blade-pass whooshes
pulse_rate=6.0
bpm=0.5+0.5*np.sin(2*np.pi*pulse_rate*t-1.6)
slow=(1-f)
sw=bp(noise*0.8,200,1800)*(bpm**2)*slow*0.9
sw+=lp(noise,300)*bpm*slow*0.8
# mechanical clicks in slow-mo
clk=np.zeros(n)
for i in range(int(1.9*SR),int(4.3*SR)):
    pass
for tc in np.arange(1.9,4.3,1/pulse_rate):
    i=int(tc*SR); L=int(0.012*SR)
    if i+L<n: clk[i:i+L]+=rng.standard_normal(L)*np.exp(-np.arange(L)/(0.003*SR))*0.35*(1.0)
clk=hp(clk,1500)
# pitch-down sweep at 1.4
sw1=np.zeros(n); i0=int(1.4*SR); L=int(0.5*SR); tt=np.arange(L)/SR
fs_=2400*np.exp(-tt/0.5*np.log(2400/120)); p=2*np.pi*np.cumsum(fs_)/SR
saw=((p/(2*np.pi))%1)*2-1
sw1[i0:i0+L]=(0.5*np.sign(np.sin(p))+0.3*saw)*np.sin(np.pi*tt/0.5)**0.5*0.35
# chip blips
def blip(t0,f0,f1=None,dur=0.07,amp=0.3):
    out=np.zeros(n); i=int(t0*SR); L=int(dur*SR)
    if i+L>=n: L=n-i-1
    tt=np.arange(L)/SR; fr=f0 if f1 is None else np.where(tt<dur/2,f0,f1)
    ph=2*np.pi*np.cumsum(np.full(L,1.0)*fr)/SR
    w=np.sign(np.sin(ph)); w=np.round(w*0.8*4)/4 if False else w
    out[i:i+L]=w*np.exp(-tt/(dur*0.6))*amp
    return out
blips=np.zeros(n)
stamps=[0.0,0.035,0.07,0.1,0.14,1.4,1.8,1.87,1.94,1.9,2.4,3.3,3.8,4.3,4.37]
for k,ts in enumerate(stamps):
    blips+=blip(ts+0.005,[880,1175,1568][k%3],[1320,1760,2093][k%3],0.07,0.22)
blips+=blip(0.55,440,880,0.12,0.2)+blip(4.5,440,880,0.12,0.2)
# BANG at 3.3
bang=np.zeros(n); i0=int(3.3*SR); L=int(1.0*SR); tt=np.arange(L)/SR
body=np.sin(2*np.pi*np.cumsum(35+90*np.exp(-tt/0.09))/SR)*np.exp(-tt/0.28)
crack=lp(rng.standard_normal(L),5000)*np.exp(-tt/0.12)
tail=lp(rng.standard_normal(L),2500)*np.exp(-tt/0.45)*0.6
sub=np.sin(2*np.pi*np.cumsum(28+110*np.exp(-tt/0.07))/SR)*np.exp(-tt/0.45)*1.4
bg=body*1.2+sub+crack*1.2+tail*0.7
# bitcrush the tail part
q=np.round(bg*6)/6; hold=np.repeat(q[::7],7)[:L]
mix=bg*np.exp(-tt/0.12)+hold*(1-np.exp(-tt/0.12))
bang[i0:i0+L]=np.tanh(mix*1.4)*1.0
# blast 3.8-4.3 swoosh and build
blast=hp(noise,300)*sm(3.8,4.0,t)*(1-sm(4.3,4.5,t))*0.55
blast+=lp(noise,1200)*sm(3.8,3.95,t)*(1-sm(4.3,4.6,t))*0.5
# thrust impact thump at 3.8
th=np.zeros(n); i0=int(3.8*SR); L=int(0.4*SR); tt=np.arange(L)/SR
th[i0:i0+L]=np.sin(2*np.pi*np.cumsum(60+50*np.exp(-tt/0.06))/SR)*np.exp(-tt/0.15)*0.6
duck=1-0.75*np.exp(-np.clip(t-3.3,0,9)/0.12)*(t>=3.3)
rise=hp(noise,800)*sm(2.95,3.3,t)*(t<3.3)*0.5
mixd=rise+roar*duck*0.55+whine*0.9+sw*0.55+clk*0.5+sw1+blips+bang+blast+th
# loop crossfade: end matches start (roar noise is stationary at real speed); short crossfade
cf=int(0.04*SR); mixd[:cf]=mixd[:cf]*np.linspace(0,1,cf)**0.5+ (mixd[-cf:]*0)
mixd[-cf:]*=np.linspace(1,0.0,cf)**0.5
mixd[-cf:]+=0
# gentle limiter
mixd=np.tanh(mixd*1.3)
mixd/=np.max(np.abs(mixd))/0.89
st=np.stack([mixd,mixd*0.98],1)
w=wave.open('/root/glazier-40k/ref-shorts/pixel-hud/v2/mix.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st*32767).astype('<i2').tobytes()); w.close()
print('ok',n/SR)
