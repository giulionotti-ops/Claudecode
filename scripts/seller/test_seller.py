"""Run from the repo root: python -m unittest scripts.seller.test_seller. Throwaway keys only; fake Stripe on localhost."""
import base64
import hashlib
import hmac
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

SESSIONS = {}


class FakeStripe(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        sid = self.path.split("/v1/checkout/sessions/")[1].split("?")[0]
        if self.headers.get("Authorization") != "Bearer sk_test_fake" or sid not in SESSIONS:
            self.send_response(404); self.end_headers(); return
        b = json.dumps(SESSIONS[sid]).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="seller-test-"))
        priv = Ed25519PrivateKey.generate()
        (cls.tmp / "priv.pem").write_bytes(priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        pub = base64.b64encode(priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
        cls.fs = HTTPServer(("127.0.0.1", 0), FakeStripe)
        threading.Thread(target=cls.fs.serve_forever, daemon=True).start()
        os.environ.update(NEESMO_SELLER_KEY=str(cls.tmp / "priv.pem"), STRIPE_SECRET_KEY="sk_test_fake", STRIPE_WEBHOOK_SECRET="whsec_test",
                          STRIPE_API_BASE=f"http://127.0.0.1:{cls.fs.server_port}", NEESMO_DIR=str(cls.tmp / "app"), NEESMO_EDITION="youtube")
        from vega import license
        from scripts.seller import app, stripe
        cls.license, cls.stripe = license, stripe
        license.PUBLIC_KEY = pub
        stripe.API = os.environ["STRIPE_API_BASE"]
        (cls.tmp / "yt.zip").write_bytes(b"PKzipdata")
        cfg = {"editions": {"youtube": {"payment_links": ["plink_yt"], "zip": str(cls.tmp / "yt.zip")},
                            "instagram": {"payment_links": ["plink_ig"]}}}
        cls.svc = app.Service(cfg, str(cls.tmp / "data"))
        cls.srv = HTTPServer(("127.0.0.1", 0), app.make_handler(cls.svc))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}"
        SESSIONS.update({
            "cs_paid_yt_0001": {"id": "cs_paid_yt_0001", "payment_status": "paid", "status": "complete", "payment_link": "plink_yt",
                                "customer_details": {"name": "Ann", "email": "a@x.com"}},
            "cs_paid_ig_0001": {"id": "cs_paid_ig_0001", "payment_status": "paid", "status": "complete", "payment_link": "plink_ig",
                                "customer_details": {"email": "b@x.com"}},
            "cs_refund_0001": {"id": "cs_refund_0001", "payment_status": "paid", "status": "complete", "payment_link": "plink_yt",
                               "customer_details": {"email": "r@x.com"}},
            "cs_unpaid_0001": {"id": "cs_unpaid_0001", "payment_status": "unpaid", "status": "open", "payment_link": "plink_yt"},
            "cs_other_00001": {"id": "cs_other_00001", "payment_status": "paid", "status": "complete", "payment_link": "plink_zzz"}})

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.fs.shutdown(); shutil.rmtree(cls.tmp, ignore_errors=True)

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path) as r:
                return r.status, r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(errors="replace")

    def key_of(self, body):
        return body.split("<textarea id=k readonly>")[1].split("</textarea>")[0]

    def test_paid_issues_valid_key_for_edition_and_is_idempotent(self):
        c, b = self.get("/thanks?session_id=cs_paid_yt_0001")
        self.assertEqual(c, 200)
        k = self.key_of(b)
        p = self.license.verify(k)
        self.assertEqual((p["edition"], p["to"]), ("youtube", "Ann"))
        self.assertEqual(self.key_of(self.get("/thanks?session_id=cs_paid_yt_0001")[1]), k)
        self.license.FILE = self.tmp / "license.json"
        self.license.DIR = self.tmp
        self.license.activate(k)
        self.assertEqual(self.license.status()["state"], "licensed")

    def test_other_edition_key_refused_by_app(self):
        k = self.key_of(self.get("/thanks?session_id=cs_paid_ig_0001")[1])
        with self.assertRaises(ValueError):
            self.license.verify(k)
        os.environ["NEESMO_EDITION"] = "instagram"
        try:
            self.assertEqual(self.license.verify(k)["edition"], "instagram")
        finally:
            os.environ["NEESMO_EDITION"] = "youtube"

    def test_unpaid_unknown_and_unmapped_refused(self):
        self.assertEqual(self.get("/thanks?session_id=cs_unpaid_0001")[0], 402)
        self.assertEqual(self.get("/thanks?session_id=cs_nope_000001")[0], 400)
        self.assertEqual(self.get("/thanks?session_id=cs_other_00001")[0], 400)
        self.assertEqual(self.get("/thanks?session_id=../etc")[0], 400)
        self.assertIsNone(self.svc.store.get("cs_unpaid_0001"))

    def test_download_and_revoke(self):
        b = self.get("/thanks?session_id=cs_refund_0001")[1]
        link = b.split('href="/download?t=')[1].split('"')[0]
        self.assertEqual(self.get("/download?t=" + link), (200, "PKzipdata"))
        self.assertEqual(self.get("/download?t=" + link[:-2] + "00")[0], 403)
        self.assertEqual(self.get("/download")[0], 403)
        self.assertTrue(self.svc.store.revoke("cs_refund_0001"))
        self.assertEqual(self.get("/download?t=" + link)[0], 403)
        self.assertEqual(self.get("/thanks?session_id=cs_refund_0001")[0], 403)
        kid = self.svc.store.get("cs_refund_0001")["key_id"]
        self.assertIn(kid, json.loads(self.get("/revoked.json")[1])["revoked"])

    def test_style_packs_need_a_valid_key(self):
        d = self.tmp / "updates"
        d.mkdir()
        (d / "neesmo-x-0123456789abcdef.tar.gz").write_bytes(b"pack")
        (self.tmp / "outside.tar.gz").write_bytes(b"no")
        self.svc.config["updates_dir"] = str(d)
        k = self.key_of(self.get("/thanks?session_id=cs_paid_yt_0001")[1])

        def code(name, key=""):
            try:
                return urllib.request.urlopen(urllib.request.Request(f"{self.base}/updates/{name}", headers={"X-Neesmo-License": key})).status
            except urllib.error.HTTPError as e:
                return e.code
        self.assertEqual(code("neesmo-x-0123456789abcdef.tar.gz", k), 200)
        self.assertEqual(code("neesmo-x-0123456789abcdef.tar.gz"), 403)
        self.assertEqual(code("neesmo-x-0123456789abcdef.tar.gz", k[:-4] + "AAAA"), 403)
        self.assertEqual(code("../outside.tar.gz", k), 404)

    def hook(self, payload, ts=None, secret="whsec_test"):
        ts = str(int(ts or time.time()))
        sig = hmac.new(secret.encode(), ts.encode() + b"." + payload, hashlib.sha256).hexdigest()
        req = urllib.request.Request(self.base + "/stripe/webhook", payload, {"Stripe-Signature": f"t={ts},v1={sig}"})
        try:
            return urllib.request.urlopen(req).status
        except urllib.error.HTTPError as e:
            return e.code

    def test_webhook(self):
        ev = json.dumps({"type": "checkout.session.completed", "data": {"object": {"id": "cs_hook_000001"}}}).encode()
        SESSIONS["cs_hook_000001"] = {"id": "cs_hook_000001", "payment_status": "paid", "status": "complete", "payment_link": "plink_ig",
                                      "customer_details": {"email": "h@x.com"}}
        self.assertEqual(self.hook(ev, secret="wrong"), 400)
        self.assertEqual(self.hook(ev, ts=time.time() - 3600), 400)
        self.assertIsNone(self.svc.store.get("cs_hook_000001"))
        self.assertEqual(self.hook(ev), 200)
        self.assertEqual(self.svc.store.get("cs_hook_000001")["edition"], "instagram")
        k = self.svc.store.get("cs_hook_000001")["key"]
        self.assertEqual(self.key_of(self.get("/thanks?session_id=cs_hook_000001")[1]), k)


if __name__ == "__main__":
    unittest.main()
