const fs=require('fs'),bytes=Uint8Array.from(fs.readFileSync(process.argv[2])),dv=new DataView(bytes.buffer),size=dv.getUint32(12,true),g=JSON.parse(new TextDecoder().decode(bytes.slice(20,20+size))),off=28+size;
function arr(i){let a=g.bufferViews[i],T=i===3?Uint8Array:Float32Array;return new T(bytes.buffer,off+a.byteOffset,a.byteLength/T.BYTES_PER_ELEMENT)}
const P=arr(0),C=arr(2),w=680,h=760, pose=JSON.parse(fs.readFileSync('pose.json','utf8'))
for(let [frame,angle] of [0,-42,90,180,25].entries()){
let A=Math.cos(angle*Math.PI/180),B=Math.sin(angle*Math.PI/180),Q=P.slice(),D=new Uint8ClampedArray(w*h*4),depth=new Float32Array(w*h);depth.fill(-Infinity)
if(frame===4){
 const J=arr(3),W=arr(4),M=arr(5),rest=P.slice(),motions=[]
 for(let [name,degrees,axis] of pose){if(!g.nodes.some(o=>o.name===name))throw Error(name)
 let b=g.nodes.findIndex(o=>o.name===name),affected=new Set()
 function add(i){affected.add(i);for(let j of g.nodes[i].children||[])add(j)}add(b)
 let u=degrees*Math.PI/180, ca=Math.cos(u),sa=Math.sin(u),k=axis,l=(axis+1)%3
 motions.unshift((v,j)=>{if(!affected.has(j))return;let x=v[k]+M[b*16+12+k],y=v[l]+M[b*16+12+l];v[k]+=x*(ca-1)-y*sa;v[l]+=x*sa+y*(ca-1)})
 }
 P.fill(0)
 for(let i=0,m=0;i<P.length;i+=3,m+=4)for(let a=m;a<m+4;a++)if(W[a]){
 let v=rest.slice(i,i+3);for(let f of motions)f(v,J[a]);for(let j=0;j<3;j++)P[i+j]+=W[a]*v[j]
 }}
let l=Infinity,r=-Infinity,t=-Infinity,bottom=Infinity
for(let i=0;i<P.length;i+=3){let x=P[i],z=P[i+2];Q[i]=x*A+z*B;Q[i+2]=z*A-x*B;l=Math.min(l,Q[i]);r=Math.max(r,Q[i]);t=Math.max(t,P[i+1]);bottom=Math.min(bottom,P[i+1])}
let s=Math.min((w-55)/(r-l),(h-55)/(t-bottom))
for(let i=0;i<P.length;i+=3){Q[i]=w/2+s*(Q[i]-(l+r)/2);Q[i+1]=h/2-s*(P[i+1]-(t+bottom)/2)}
new Uint32Array(D.buffer).fill(0xff463d34)
 for(let i=0;i<Q.length;i+=9){
 let x=Q[i],y=Q[i+1],z=Q[i+2],b=Q[i+3],e=Q[i+4],l=Q[i+5]-z,f=Q[i+6],g=Q[i+7],r=Q[i+8]-z,U=b-x,V=e-y,H=f-x,K=g-y,det=U*K-V*H
 if(Math.abs(det)<.001)continue
 let nx=s*(V*r-l*K)/det,ny=s*(l*H-U*r)/det,len=Math.hypot(nx,ny,1)
 let light=.34+1.25*Math.max(0,(-.46*nx-.79*ny+.41)/len)+.54*Math.max(0,(nx-.5*ny)/len)
 let color=[0,1,2].map(j=>Math.min(255,255*Math.pow(light*(C[i+j]+C[i+3+j]+C[i+6+j])/3,1/2.2)+10*(1-1/len)))
 let xmax=Math.min(w-1,Math.max(x,b,f)),ymax=Math.min(h-1,Math.max(y,e,g)),xmin=Math.max(0,Math.ceil(Math.min(x,b,f)))
 for(let Y=Math.max(0,Math.ceil(Math.min(y,e,g)));Y<=ymax;Y++)for(let X=xmin;X<=xmax;X++){
 let a=((X-x)*K-(Y-y)*H)/det,b1=((Y-y)*U-(X-x)*V)/det
 if(a<-.00001||b1<-.00001||a+b1>1.00001)continue
 let k=Y*w+X,Z=z+a*l+b1*r;if(depth[k]>=Z)continue
 depth[k]=Z;D[k*4]=color[0];D[k*4+1]=color[1];D[k*4+2]=color[2]
 }}
fs.writeFileSync(frame+'.raw',D)}
