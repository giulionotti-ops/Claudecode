"""Neesmo seller service (stdlib only). Routes: /thanks, /download, /stripe/webhook, /revoked.json, /lost, /healthz."""
import base64
import hashlib
import hmac
import html
import json
import os
import secrets
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import keys, stripe
from .store import Store

SUPPORT = "assistance@neesmo.eu"
DL_TTL = 3600

_HITS: dict = {}            # ip -> [timestamps], a plain in-memory per-IP sliding window
RL_WINDOW = 60.0
RL_MAX = int(os.environ.get("NEESMO_SELLER_RL", "30"))   # requests/min per IP on the public pages


def _rate_ok(ip: str) -> bool:
    now = time.time()
    q = [t for t in _HITS.get(ip, ()) if now - t < RL_WINDOW]
    q.append(now)
    _HITS[ip] = q
    if len(_HITS) > 10000:   # bound memory: drop stale buckets
        for k in [k for k, v in _HITS.items() if now - v[-1] > RL_WINDOW]:
            _HITS.pop(k, None)
    return len(q) <= RL_MAX
STEPS = ["Download the zip below and unpack it.", "Start Neesmo (see README.md inside the zip).",
         "Open Settings, paste the key into License key, press Activate.", "The key works offline and needs no account."]


class Service:
    def __init__(self, config: dict, data_dir: str):
        self.config = config
        self.dir = Path(data_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.store = Store(str(self.dir / "keys.sqlite"))
        self.support = config.get("support_email", SUPPORT)
        f = self.dir / "download.secret"
        self.dl_secret = (os.environ.get("NEESMO_SELLER_DL_SECRET") or "").encode()
        if not self.dl_secret:
            if not f.exists():
                fd = os.open(f, os.O_WRONLY | os.O_CREAT, 0o600)
                with os.fdopen(fd, "w") as h:
                    h.write(secrets.token_hex(32))
            self.dl_secret = f.read_text().strip().encode()

    # --- updates: latest.json is public (signed manifest only); the zip and the style packs need a valid, unrevoked license key ---
    def updates_dir(self) -> Path:
        return Path(os.environ.get("NEESMO_SELLER_UPDATES") or self.config.get("updates_dir")
                    or Path(__file__).resolve().parents[2] / "dist" / "updates")

    def license_ok(self, key: str) -> bool:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives import serialization
        key = "".join((key or "").split())
        if not key.startswith("NEESMO-") or "." not in key:
            return False
        body, _, sig = key[7:].partition(".")
        try:
            dec = lambda t: base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))
            pub = serialization.load_pem_private_key(keys.private_key_path().read_bytes(), password=None).public_key()
            raw = dec(body)
            pub.verify(dec(sig), raw)
            data = json.loads(raw)
        except (InvalidSignature, ValueError, OSError):
            return False
        if data.get("expires") and data["expires"] < time.strftime("%Y-%m-%d"):
            return False
        return data.get("id") not in set(self.store.revoked_ids())

    # --- issuing ---
    def issue_for_session(self, session_id: str) -> dict:
        """The key row for a paid session. ValueError with a buyer-safe message if it cannot be issued; OSError on Stripe trouble."""
        row = self.store.get(session_id)
        if row:
            return row
        s = stripe.fetch_session(session_id)
        if not stripe.paid(s):
            raise ValueError("This payment is not complete yet.")
        edition = stripe.edition_for(s, self.config)
        if not edition:
            raise ValueError("This purchase is not a Neesmo edition.")
        return self.store.issue_once(session_id, edition, stripe.email(s),
                                     lambda: keys.sign(edition, stripe.customer(s)))

    # --- download tokens ---
    def dl_token(self, session_id: str) -> str:
        body = base64.urlsafe_b64encode(json.dumps([session_id, int(time.time()) + DL_TTL]).encode()).decode().rstrip("=")
        return body + "." + hmac.new(self.dl_secret, body.encode(), hashlib.sha256).hexdigest()

    def dl_check(self, token: str):
        """The store row the token grants a download for, or None."""
        body, _, mac = token.partition(".")
        if not hmac.compare_digest(mac, hmac.new(self.dl_secret, body.encode(), hashlib.sha256).hexdigest()):
            return None
        try:
            sid, exp = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        except ValueError:
            return None
        row = self.store.get(sid)
        return row if row and not row["revoked"] and exp >= time.time() else None

    def zip_for(self, edition: str):
        p = self.config.get("editions", {}).get(edition, {}).get("zip") or self.config.get("zip")
        return Path(p) if p and Path(p).is_file() else None


PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Neesmo</title>
<style>:root{--c:#ef8746;--bg:#d6cbc0;--err:#ff5f6d}body{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--bg) radial-gradient(ellipse at center,rgba(239,135,70,.13),var(--bg) 70%);
color:var(--c);font:14px/1.5 Geist,system-ui,sans-serif}main{max-width:560px;padding:28px}h1{font-weight:600;margin:0 0 12px}code,textarea{font:12px ui-monospace,Menlo,monospace}
textarea{width:100%;box-sizing:border-box;height:90px;background:transparent;color:var(--c);border:1px solid rgba(239,135,70,.5);border-radius:6px;padding:8px;word-break:break-all}
button,a.b{display:inline-block;margin:8px 8px 0 0;padding:7px 14px;background:var(--c);color:var(--bg);border:0;border-radius:6px;font-weight:600;text-decoration:none;cursor:pointer}ol{padding-left:20px}.err{color:var(--err)}</style><main>@@BODY@@</main>"""


def page(body: str) -> bytes:
    return PAGE.replace("@@BODY@@", body).encode()


def thanks_body(svc: Service, row: dict) -> str:
    esc = html.escape
    label = {"youtube": "YouTube Studio", "instagram": "Socials Studio", "director": "Director Studio"}.get(row["edition"], row["edition"])
    dl = ""
    if svc.zip_for(row["edition"]):
        dl = f'<a class=b href="/download?t={svc.dl_token(row["session_id"])}">Download Neesmo</a>'
    steps = "".join(f"<li>{esc(s)}</li>" for s in STEPS)
    return (f"<h1>Thank you. Neesmo {esc(label)} is yours.</h1><p>Your license key:</p><textarea id=k readonly>{esc(row['key'])}</textarea>"
            f"<button onclick=\"navigator.clipboard.writeText(document.getElementById('k').value);this.textContent='Copied'\">Copy key</button>{dl}"
            f"<ol>{steps}</ol><p>Keep this key. This page shows the same key if you reload it. Lost it? Email {esc(svc.support)}.</p>")


def make_handler(svc: Service):
    class H(BaseHTTPRequestHandler):
        server_version = "neesmo-seller"

        def log_message(self, fmt, *a):   # no query strings (session ids, tokens) in logs
            pass

        def send(self, code, body: bytes, ctype="text/html; charset=utf-8", extra=()):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            if self.headers.get("X-Forwarded-Proto") == "https":
                self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def msg(self, code, text, err=True):
            self.send(code, page(f"<h1>{'Hmm.' if err else 'Neesmo'}</h1><p class=err>{html.escape(text)}</p>"
                                 f"<p>Questions? Email {html.escape(svc.support)}.</p>"))

        def _ip(self) -> str:
            # Trust X-Forwarded-For only behind a proxy (NEESMO_TRUST_PROXY=1), and take the nearest
            # proxy's hop — the client's own forged first entry must never set the rate-limit key.
            if os.environ.get("NEESMO_TRUST_PROXY") == "1":
                fwd = self.headers.get("X-Forwarded-For", "")
                if fwd:
                    return fwd.split(",")[-1].strip()
            return self.client_address[0] if self.client_address else "?"

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            if u.path in ("/thanks", "/download") and not _rate_ok(self._ip()):
                return self.send(429, b"Slow down and reload in a minute.", "text/plain",
                                 extra=[("Retry-After", "30")])
            if u.path == "/thanks":
                try:
                    row = svc.issue_for_session((q.get("session_id") or [""])[0])
                except ValueError as e:
                    return self.msg(402 if "not complete" in str(e) else 400, str(e))
                except OSError:
                    return self.msg(503, "Could not confirm the payment right now. Reload this page in a minute.")
                if row["revoked"]:
                    return self.msg(403, "This purchase was refunded.")
                return self.send(200, page(thanks_body(svc, row)))
            if u.path == "/download":
                row = svc.dl_check((q.get("t") or [""])[0])
                z = row and svc.zip_for(row["edition"])
                if not z:
                    return self.msg(403, "This download link is not valid or has expired. Reload your thank-you page.")
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Length", str(z.stat().st_size))
                self.send_header("Content-Disposition", f'attachment; filename="{z.name}"')
                self.end_headers()
                with z.open("rb") as f:
                    while chunk := f.read(1 << 20):
                        self.wfile.write(chunk)
                return
            if u.path.startswith("/updates/"):
                name = u.path[len("/updates/"):]
                d = svc.updates_dir()
                if name == "latest.json":
                    f = d / name
                    if not f.is_file():
                        return self.msg(404, "No update published yet.")
                    return self.send(200, f.read_bytes(), "application/json")
                if not _rate_ok(self._ip()):
                    return self.send(429, b"Slow down.", "text/plain", extra=[("Retry-After", "30")])
                if "/" in name or not name.endswith((".zip", ".tar.gz")) or not (d / name).is_file():
                    return self.msg(404, "Not found.")
                if not svc.license_ok(self.headers.get("X-Neesmo-License", "")):
                    return self.msg(403, "Updates and styles need a valid Neesmo license key.")
                z = d / name
                self.send_response(200)
                self.send_header("Content-Type", "application/zip" if name.endswith(".zip") else "application/gzip")
                self.send_header("Content-Length", str(z.stat().st_size))
                self.end_headers()
                with z.open("rb") as f:
                    while chunk := f.read(1 << 20):
                        self.wfile.write(chunk)
                return
            if u.path == "/revoked.json":
                return self.send(200, json.dumps({"revoked": svc.store.revoked_ids()}).encode(), "application/json")
            if u.path == "/lost":
                return self.send(200, page(f"<h1>Lost your key?</h1><p>Email {html.escape(svc.support)} from the address you paid with and we will resend it.</p>"))
            if u.path == "/healthz":
                return self.send(200, b"ok", "text/plain")
            self.msg(404, "Not found.")

        def do_POST(self):
            if urllib.parse.urlparse(self.path).path != "/stripe/webhook":
                return self.msg(404, "Not found.")
            n = int(self.headers.get("Content-Length") or 0)
            if n > 1 << 20:
                return self.send(413, b"too big", "text/plain")
            payload = self.rfile.read(n)
            try:
                ev = stripe.verify_webhook(payload, self.headers.get("Stripe-Signature", ""), stripe.secret("STRIPE_WEBHOOK_SECRET"))
            except ValueError:
                return self.send(400, b"bad signature", "text/plain")
            if ev.get("type") in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
                sid = (ev.get("data") or {}).get("object", {}).get("id", "")
                try:
                    svc.issue_for_session(sid)
                except ValueError:
                    pass          # unpaid or not ours: nothing to retry
                except OSError:
                    return self.send(503, b"retry", "text/plain")   # Stripe retries
            self.send(200, b"ok", "text/plain")
    return H


def serve(config_path: str, data_dir: str, host: str, port: int):
    svc = Service(json.loads(Path(config_path).read_text()), data_dir)
    ThreadingHTTPServer((host, port), make_handler(svc)).serve_forever()
