# usage: python3 cfimg.py out.png "prompt"
# Cloudflare Workers AI flux-1-schnell: prompt + steps only (it REJECTS width/height/seed). Output is 1024x1024. ~58 neurons.
import sys,json,base64,urllib.request,urllib.error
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
body={"prompt":sys.argv[2],"steps":4}
req=urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-1-schnell",data=json.dumps(body).encode(),headers={"Authorization":"Bearer "+tok,"Content-Type":"application/json"})
try: r=json.load(urllib.request.urlopen(req,timeout=120))
except urllib.error.HTTPError as e: print(e.code,e.read()[:300]); sys.exit(1)
open(sys.argv[1],'wb').write(base64.b64decode(r['result']['image']))
from PIL import Image; print(sys.argv[1],Image.open(sys.argv[1]).size)
