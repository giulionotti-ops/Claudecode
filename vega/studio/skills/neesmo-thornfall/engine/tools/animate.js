// Animate a Thornfall GLB from keyed joint rotations and write raw RGBA frames to stdout (pipe into ffmpeg).
// node animate.js creature.glb shot.json | ffmpeg -f rawvideo -pix_fmt rgba -s WxH -r FPS -i - out.mp4
// shot.json: {w,h,fps,seconds,ss, bg:[top,bottom], keys:[{t,yaw,zoom,lift,pose:[[joint,deg,axis],..]}], loops:[[joint,amp,axis,period,phase],..]}
// Axis like pose.json: 0 rotates XY, 1 YZ, 2 ZX. Joints missing from a key are at 0. Keys ease with smoothstep.
const fs=require('fs'),bytes=Uint8Array.from(fs.readFileSync(process.argv[2])),dv=new DataView(bytes.buffer),size=dv.getUint32(12,true)
const g=JSON.parse(new TextDecoder().decode(bytes.slice(20,20+size))),off=28+size
function arr(i){let a=g.bufferViews[i],T=i===3?Uint8Array:Float32Array;return new T(bytes.buffer,off+a.byteOffset,a.byteLength/T.BYTES_PER_ELEMENT)}
const shot=JSON.parse(fs.readFileSync(process.argv[3]||'shot.json','utf8'))
const ss=shot.ss||2,W=shot.w*ss,H=shot.h*ss,fps=shot.fps||24,N=Math.round((shot.seconds||5)*fps)
const rest=arr(0),C=arr(2),J=arr(3),Wt=arr(4),M=arr(5),P=new Float32Array(rest.length),Q=new Float32Array(rest.length)
const idx={};g.nodes.forEach((n,i)=>idx[n.name]=i)
const sub={};for(const n in idx){const s=new Set();(function add(i){s.add(i);for(const j of g.nodes[i].children||[])add(j)})(idx[n]);sub[n]=s}
// fixed framing from the rest pose
let minY=Infinity,maxY=-Infinity;for(let i=1;i<rest.length;i+=3){minY=Math.min(minY,rest[i]);maxY=Math.max(maxY,rest[i])}
let minX=Infinity,maxX=-Infinity;for(let i=0;i<rest.length;i+=3){const r=Math.hypot(rest[i],rest[i+2]);minX=Math.min(minX,-r);maxX=Math.max(maxX,r)}
const base=Math.min((H*.6)/(maxY-minY),(W*.86)/(shot.widthM||(maxX-minX)))
const ease=u=>u*u*(3-2*u)
function sample(t){
 const K=shot.keys;let a=K[0],b=K[K.length-1]
 for(let i=0;i+1<K.length;i++)if(t>=K[i].t&&t<=K[i+1].t){a=K[i];b=K[i+1];break}
 const u=b.t>a.t?ease(Math.min(1,Math.max(0,(t-a.t)/(b.t-a.t)))):0,mix=(x,y)=>x+(y-x)*u
 const ang={},put=(p,s)=>{for(const [n,d,ax] of p){const k=n+'|'+ax;ang[k]=(ang[k]||0)+d*s}}
 const keysA={},keysB={};for(const [n,d,ax] of a.pose||[])keysA[n+'|'+ax]=d;for(const [n,d,ax] of b.pose||[])keysB[n+'|'+ax]=d
 for(const k of new Set([...Object.keys(keysA),...Object.keys(keysB)]))ang[k]=mix(keysA[k]||0,keysB[k]||0)
 for(const [n,amp,ax,per,ph] of shot.loops||[]){const k=n+'|'+ax;ang[k]=(ang[k]||0)+amp*Math.sin(2*Math.PI*(t/per+(ph||0)))}
 return {ang,yaw:mix(a.yaw||0,b.yaw||0),zoom:mix(a.zoom||1,b.zoom||1),lift:mix(a.lift||0,b.lift||0)}
}
// joint order: parents before children (node order of the skin)
const order=g.skins[0].joints.map(j=>g.nodes[j].name)
const D=new Uint8ClampedArray(W*H*4),depth=new Float32Array(W*H),bgc=(shot.bg||['3a4658','1c222c']).map(h=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)))
const out=new Uint8ClampedArray(shot.w*shot.h*4)
for(let f=0;f<N;f++){
 const {ang,yaw,zoom,lift}=sample(f/fps),motions=[]
 for(const name of order)for(let ax=0;ax<3;ax++){const d=ang[name+'|'+ax];if(!d)continue
  const b=idx[name],aff=sub[name],u=d*Math.PI/180,ca=Math.cos(u),sa=Math.sin(u),k=ax,l=(ax+1)%3
  motions.unshift((v,j)=>{if(!aff.has(j))return;let x=v[k]+M[b*16+12+k],y=v[l]+M[b*16+12+l];v[k]+=x*(ca-1)-y*sa;v[l]+=x*sa+y*(ca-1)})}
 P.fill(0)
 for(let i=0,m=0;i<P.length;i+=3,m+=4)for(let a=m;a<m+4;a++)if(Wt[a]){const v=[rest[i],rest[i+1],rest[i+2]];for(const fn of motions)fn(v,J[a]);for(let j=0;j<3;j++)P[i+j]+=Wt[a]*v[j]}
 const A=Math.cos(yaw*Math.PI/180),B=Math.sin(yaw*Math.PI/180),s=base*zoom,cy=H*.80+lift*H
 for(let i=0;i<P.length;i+=3){const x=P[i],z=P[i+2];Q[i]=W/2+s*(x*A+z*B);Q[i+1]=cy-s*P[i+1];Q[i+2]=z*A-x*B}
 // background gradient and a soft ground shadow
 for(let y=0;y<H;y++){const t=y/H,c=bgc[0].map((v,i)=>v+(bgc[1][i]-v)*t);for(let x=0;x<W;x++){let k=(y*W+x)*4,e=((x-W/2)/(s*.55))**2+((y-cy)/(s*.09))**2,sh=e<1?1-.45*(1-e):1;D[k]=c[0]*sh;D[k+1]=c[1]*sh;D[k+2]=c[2]*sh;D[k+3]=255}}
 depth.fill(-Infinity)
 for(let i=0;i<Q.length;i+=9){
  let x=Q[i],y=Q[i+1],z=Q[i+2],b=Q[i+3],e=Q[i+4],l=Q[i+5]-z,f2=Q[i+6],g2=Q[i+7],r=Q[i+8]-z,U=b-x,V=e-y,Hh=f2-x,K=g2-y,det=U*K-V*Hh
  if(Math.abs(det)<.001)continue
  let nx=s*(V*r-l*K)/det,ny=s*(l*Hh-U*r)/det,len=Math.hypot(nx,ny,1)
  let light=.34+1.25*Math.max(0,(-.46*nx-.79*ny+.41)/len)+.54*Math.max(0,(nx-.5*ny)/len)
  let color=[0,1,2].map(j=>Math.min(255,255*Math.pow(light*(C[i+j]+C[i+3+j]+C[i+6+j])/3,1/2.2)+10*(1-1/len)))
  let xmax=Math.min(W-1,Math.max(x,b,f2)),ymax=Math.min(H-1,Math.max(y,e,g2)),xmin=Math.max(0,Math.ceil(Math.min(x,b,f2)))
  for(let Y=Math.max(0,Math.ceil(Math.min(y,e,g2)));Y<=ymax;Y++)for(let X=xmin;X<=xmax;X++){
   let a=((X-x)*K-(Y-y)*Hh)/det,b1=((Y-y)*U-(X-x)*V)/det
   if(a<-.00001||b1<-.00001||a+b1>1.00001)continue
   let k=Y*W+X,Z=z+a*l+b1*r;if(depth[k]>=Z)continue
   depth[k]=Z;D[k*4]=color[0];D[k*4+1]=color[1];D[k*4+2]=color[2]}}
 // box downsample
 for(let y=0;y<shot.h;y++)for(let x=0;x<shot.w;x++)for(let c=0;c<4;c++){let t=0;for(let j=0;j<ss;j++)for(let i=0;i<ss;i++)t+=D[((y*ss+j)*W+x*ss+i)*4+c];out[(y*shot.w+x)*4+c]=t/(ss*ss)}
 process.stdout.write(Buffer.from(out))
}
