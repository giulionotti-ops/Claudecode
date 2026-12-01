"""The little of Stripe we need: read a Checkout Session, verify a webhook signature."""
import hashlib
import hmac
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("STRIPE_API_BASE", "https://api.stripe.com")   # overridable for tests only
_SID = re.compile(r"^cs_[A-Za-z0-9_]{8,200}$")


def secret(name: str) -> str:
    """NAME from env, else the file named by NAME_FILE. Empty if neither."""
    v = os.environ.get(name, "").strip()
    if v:
        return v
    f = os.environ.get(name + "_FILE", "")
    try:
        return open(f).read().strip() if f else ""
    except OSError:
        return ""


def valid_session_id(s: str) -> bool:
    return bool(_SID.match(s or ""))


def fetch_session(session_id: str) -> dict:
    """The Checkout Session with line items. ValueError if Stripe refuses it, OSError on trouble reaching Stripe."""
    if not valid_session_id(session_id):
        raise ValueError("bad session id")
    key = secret("STRIPE_SECRET_KEY")
    if not key:
        raise OSError("STRIPE_SECRET_KEY is not set")
    url = f"{API}/v1/checkout/sessions/{urllib.parse.quote(session_id)}?expand[]=line_items"
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):
            raise ValueError("unknown session")
        raise OSError(f"stripe answered {e.code}")
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise OSError(f"could not reach stripe: {e}")


def edition_for(session: dict, config: dict) -> str | None:
    """Map the session's payment link / price to an edition via config['editions'][name]['payment_links'|'prices']."""
    link = session.get("payment_link")
    link = link.get("id") if isinstance(link, dict) else link
    prices = {((i.get("price") or {}).get("id")) for i in ((session.get("line_items") or {}).get("data") or [])}
    for name, e in config.get("editions", {}).items():
        if link and link in e.get("payment_links", []):
            return name
        if prices & set(e.get("prices", [])):
            return name
    return None


def paid(session: dict) -> bool:
    return session.get("payment_status") == "paid" and session.get("status", "complete") == "complete"


def customer(session: dict) -> str:
    d = session.get("customer_details") or {}
    return d.get("name") or d.get("email") or session.get("customer_email") or ""


def email(session: dict) -> str:
    return (session.get("customer_details") or {}).get("email") or session.get("customer_email") or ""


def verify_webhook(payload: bytes, header: str, secret_: str, tolerance: int = 300, now: float | None = None) -> dict:
    """The event dict, or ValueError. Stripe-Signature: t=<ts>,v1=<hmac sha256 of 't.payload'>[,v1=...]"""
    if not secret_:
        raise ValueError("webhook secret not set")
    parts = [p.split("=", 1) for p in (header or "").split(",") if "=" in p]
    ts = next((v for k, v in parts if k == "t"), "")
    sigs = [v for k, v in parts if k == "v1"]
    if not ts.isdigit() or not sigs:
        raise ValueError("bad signature header")
    if abs((now or time.time()) - int(ts)) > tolerance:
        raise ValueError("signature too old")
    want = hmac.new(secret_.encode(), ts.encode() + b"." + payload, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(want, s) for s in sigs):
        raise ValueError("signature mismatch")
    return json.loads(payload)
