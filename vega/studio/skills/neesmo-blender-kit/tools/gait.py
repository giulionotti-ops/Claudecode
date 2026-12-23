"""THE RUN, as numbers only (numpy, no engine). The same file is in neesmo-thornfall/engine/river and neesmo-blender-kit/tools: change both.

Approved by the owner 2026-12-23. The leg reaches out nearly straight just before it lands, gives under the weight, pushes off nearly
straight behind (that push sends the body forward), the heel kicks up and the knee drives through. The hips rise and fall twice per cycle.

 r=Run(stand,behind)  stand = height of the hip joint above the ground when the character stands straight, metres; behind = where the foot leaves the ground
 r.speed           metres per second the body must travel, or the feet slide       r.period = seconds per cycle (two steps)
 r.foot(u)         ball of the foot: metres ahead of the hip, metres above its rest height.  u=0 lands, u<STANCE is on the ground
 r.pitch(u)        foot, degrees, + = heel up          r.toes(u) = the same for the toes, which stay flat on the ground while the heel lifts
 r.bob(c)          metres added to the hip height. c = phase in cycles; the left foot lands at c=0, the right one at c=.5
"""
import numpy as np
STANCE=.33                                   # part of the cycle one foot is on the ground
AHEAD,BEHIND=.444,-.5                        # ball at landing and at push-off, in stand heights. Behind is fitted to each body
def _spline(x,y,d0,d1):
 """smooth curve through the points, with given slopes at both ends"""
 x,y=np.array(x,float),np.array(y,float);n=len(x);h=np.diff(x);A=np.zeros((n,n));b=np.zeros(n);A[0,0]=A[-1,-1]=1;b[0],b[-1]=d0,d1
 for i in range(1,n-1):A[i,i-1:i+2]=h[i],2*(h[i]+h[i-1]),h[i-1];b[i]=3*(h[i]*(y[i]-y[i-1])/h[i-1]+h[i-1]*(y[i+1]-y[i])/h[i])
 return x,y,np.linalg.solve(A,b)
def _monotone(x,y):
 """curve that never passes a key by itself"""
 x,y=np.array(x,float),np.array(y,float);h=np.diff(x);s=np.diff(y)/h;d=np.zeros(len(x))
 for i in range(1,len(x)-1):
  if s[i-1]*s[i]>0:a,b=2*h[i]+h[i-1],h[i]+2*h[i-1];d[i]=(a+b)/(a/s[i-1]+b/s[i])
 return x,y,d
def _at(c,t):
 x,y,d=c;i=int(np.clip(np.searchsorted(x,t,'right')-1,0,len(x)-2));h=x[i+1]-x[i];u=(t-x[i])/h
 return float((1+2*u)*(1-u)**2*y[i]+u*(1-u)**2*h*d[i]+u*u*(3-2*u)*y[i+1]+u*u*(u-1)*h*d[i+1])
_U=[STANCE,.43,.53,.63,.73,.83,.93,1.]
_Y=_spline(_U,[0,.231,.384,.427,.342,.222,.120,0],2.22,-1.28)
_P=_monotone([-.09,0,.05,.16,.25,STANCE,.43,.55,.73,.86,.91,1.],[-10,-14,0,4,28,58,84,78,30,0,-10,-14])
_T=_monotone([0,.05,.16,.25,STANCE,.43,.55,.73,.86,.91,1.],[-14,0,0,2,22,70,78,30,0,-10,-14])
class Run:
 def __init__(s,stand,behind=BEHIND):
  s.k=stand;s.period=.76*np.sqrt(stand/1.171);s.behind=behind;s.v=(behind-AHEAD)/STANCE;s.speed=-s.v*stand/s.period
  s.z=_spline(_U,[behind,behind-.060,behind-.017,behind*.4,.171,AHEAD+.009,AHEAD+.017,AHEAD],s.v,s.v)
 def foot(s,u):
  u%=1.;return (s.k*(AHEAD+s.v*u),0.) if u<STANCE else (s.k*_at(s.z,u),s.k*max(0.,_at(_Y,u)))
 def pitch(s,u):return _at(_P,u%1.)
 def toes(s,u):return _at(_T,u%1.)
 def bob(s,c):return .0273*s.k*float(np.cos(4*np.pi*(c-(STANCE+.5)/2)))     # highest in the middle of each flight
