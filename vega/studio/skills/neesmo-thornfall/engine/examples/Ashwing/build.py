import base64
open('CreatureStudio.html','w').write(open('studio.in').read().replace('DATAHERE',base64.b64encode(open('Ashwing.glb','rb').read()).decode()))
