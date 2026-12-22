import json,struct,numpy as np,sys
for path in sys.argv[1:]:
 data=open(path,'rb').read()
 magic,v,length,size,kind=struct.unpack_from('<4s4I',data)
 assert magic==b'glTF' and v==2 and length==len(data) and kind==0x4e4f534a
 g=json.loads(data[20:20+size])
 def a(i):
  ac=g['accessors'][i];bv=g['bufferViews'][ac['bufferView']]
  return np.frombuffer(data[28+size+bv['byteOffset']:][:bv['byteLength']],dtype='u1' if ac['componentType']==5121 else '<f4').reshape(ac['count'],-1)
 P,N,C,J,W,M=map(a,range(6))
 assert np.isfinite(P).all() and len(P)%3==0 and np.allclose(np.linalg.norm(N,axis=1),1,atol=.0002)
 assert J.max()<len(M) and np.allclose(W.sum(1),1) and W.min()>=0 and C.min()>=0 and C.max()<=1
 def walk(i,parent):
  node=g['nodes'][i];p=parent+node['translation']
  assert np.allclose(p,-M[i,12:15],atol=1e-5)
  for j in node.get('children',[]):walk(j,p)
 walk(0,np.zeros(3))
 print(path,len(P)//3,'triangles,',len(M),'bind transforms verified')
