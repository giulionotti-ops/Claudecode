# usage: python3 cfedit.py out.png "prompt" [w h] [in1.png in2.png ...]
# Cloudflare Workers AI flux-2-klein-4b (multipart). Inputs optional: none = text-to-image, with inputs = edit (input_image_0..).
# Any w/h (default 576x1024, ~60 neurons). Use for the base character and for expression/pose edits of it.
import sys,json,base64,uuid,urllib.request,urllib.error
import os
def _creds():
    tok,acc=os.environ.get('CLOUDFLARE_AI_TOKEN'),os.environ.get('CLOUDFLARE_ACCOUNT_ID')
    if not (tok and acc) and os.path.exists(os.path.expanduser('~/.env')):
        for l in open(os.path.expanduser('~/.env')):
            if '=' in l and not l.startswith('#'):
                k,v=l.strip().removeprefix('export ').split('=',1)
                if k=='CLOUDFLARE_AI_TOKEN' and not tok: tok=v.strip('"\'')
                if k=='CLOUDFLARE_ACCOUNT_ID' and not acc: acc=v.strip('"\'')
    if not (tok and acc): raise SystemExit('set CLOUDFLARE_AI_TOKEN and CLOUDFLARE_ACCOUNT_ID (env or ~/.env)')
    return tok,acc
tok,acc=_creds()
a=sys.argv; out,prompt=a[1],a[2]; w,h=(a[3],a[4]) if len(a)>4 else ('576','1024'); ins=a[5:]
b=uuid.uuid4().hex; parts=[]
for k,v in {"prompt":prompt,"width":w,"height":h}.items():
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
for i,p in enumerate(ins):
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="input_image_{i}"; filename="i{i}.png"\r\nContent-Type: image/png\r\n\r\n'.encode()+open(p,'rb').read()+b'\r\n')
body=b''.join(parts)+f'--{b}--\r\n'.encode()
req=urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-2-klein-4b",data=body,headers={"Authorization":"Bearer "+tok,"Content-Type":"multipart/form-data; boundary="+b})
try: r=json.load(urllib.request.urlopen(req,timeout=180))
except urllib.error.HTTPError as e: print(e.code,e.read()[:300]); sys.exit(1)
open(out,'wb').write(base64.b64decode(r['result']['image']))
from PIL import Image; print(out,Image.open(out).size)
