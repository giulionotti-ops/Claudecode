"""python -m scripts.seller serve|revoke|list   (run from the repo root)"""
import argparse
import json
import os
import sys
from pathlib import Path

from .app import Service, serve

ap = argparse.ArgumentParser(prog="python -m scripts.seller")
ap.add_argument("--config", default=os.environ.get("NEESMO_SELLER_CONFIG", "scripts/seller/config.json"))
ap.add_argument("--data", default=os.environ.get("NEESMO_SELLER_DATA", str(Path.home() / ".config" / "neesmo-seller" / "data")))
sub = ap.add_subparsers(dest="cmd", required=True)
s = sub.add_parser("serve"); s.add_argument("--host", default="127.0.0.1"); s.add_argument("--port", type=int, default=8090)
r = sub.add_parser("revoke", help="refund: revoke a key, key id or checkout session id"); r.add_argument("ident")
sub.add_parser("list")
a = ap.parse_args()
if a.cmd == "serve":
    serve(a.config, a.data, a.host, a.port)
else:
    svc = Service(json.loads(Path(a.config).read_text()) if Path(a.config).exists() else {}, a.data)
    if a.cmd == "revoke":
        n = svc.store.revoke(a.ident.strip())
        if not n:
            sys.exit("nothing matched")
        print(f"revoked {n} key(s)")
    else:
        for row in svc.store.all():
            print(row["key_id"], row["edition"], "REVOKED" if row["revoked"] else "ok", row["email"], row["session_id"])
