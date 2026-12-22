"""Run from the package root. Python 3.10+, NumPy and Pillow. Node for previews."""
import sys,subprocess as sp,shutil,tempfile,re
from pathlib import Path
base=Path(__file__).resolve().parent
def run(folder,*args):
 sp.run(args,cwd=folder,check=True)
def build(folder):
 run(folder,sys.executable,'model.py')
 glb,=folder.glob('*.glb')
 run(folder,sys.executable,base/'tools/validate.py',glb)
 return glb
def preview(folder,glb):
 from PIL import Image,ImageDraw
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td)
  shutil.copy(folder/'pose.json',tmp)
  run(tmp,'node',base/'tools/preview.js',glb)
  out=Image.new('RGB',(2040,1600),'#18212b')
  for i,name in enumerate(['0 degrees','Three-quarter','90 degrees','Reverse','Rig test']):
   img=Image.frombytes('RGBA',(680,760),(tmp/f'{i}.raw').read_bytes())
   x,y=i%3*680,i//3*800
   out.paste(img,(x,y))
   ImageDraw.Draw(out).text((x+22,y+768),name,fill='#edc38a',font_size=18)
  ref=next(folder.glob("reference.*"),None)
  if ref:
   from PIL import ImageOps
   im=ImageOps.exif_transpose(Image.open(ref)).convert("RGB")
   im.thumbnail((680,760))
   out.paste(im,(1360+(680-im.width)//2,800+(760-im.height)//2))
   ImageDraw.Draw(out).text((1382,1568),"Reference",fill="#edc38a",font_size=18)
  out.save(folder/'review.png')
def init(kind,dest,name):
 assert kind in ('Reed','Ashwing','Morel')
 src=base/'examples'/kind
 dest.mkdir(parents=True,exist_ok=False)
 code=(src/('forge.py' if kind=='Ashwing' else 'model.py')).read_text()
 (dest/'model.py').write_text(code.replace(kind,name))
 shutil.copy(src/'pose.json',dest)
def main(cmd='test',name='',kind=''):
 if cmd=='test':
  for k in ['Reed','Ashwing','Morel']:
   with tempfile.TemporaryDirectory() as td:
    dest=Path(td)/k
    init(k,dest,k)
    glb=build(dest)
    ref=base/'examples'/k/glb.name
    print(k,'byte match',glb.read_bytes()==ref.read_bytes() if ref.exists() else 'n/a (no stored GLB)',flush=True)
    if shutil.which('node'):preview(dest,glb)
    else:print('Node missing, skipped rendering')
  return
 if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',name):raise ValueError('Use a simple character name')
 dest=base/'work'/name
 if cmd=='new':init(kind,dest,name)
 elif cmd in ('build','review'):
  glb=build(dest)
  if cmd=='review':preview(dest,glb)
 else:raise ValueError(cmd)
if __name__=='__main__':main(*sys.argv[1:])
