"""Sign a Neesmo license key. Same format as vega/license.py issue(): NEESMO-<b64url payload>.<b64url Ed25519 signature>."""
import base64
import datetime
import json
import os
import secrets
from pathlib import Path


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def private_key_path() -> Path:
    return Path(os.environ.get("NEESMO_SELLER_KEY", Path.home() / ".config" / "neesmo-seller" / "license_private.pem"))


def sign(edition: str, to: str, plan: str = "pro", key_path: Path | None = None) -> tuple[str, str]:
    """(key, key id). Reads the private key from disk each call; never logs it."""
    from cryptography.hazmat.primitives import serialization
    k = serialization.load_pem_private_key((key_path or private_key_path()).read_bytes(), password=None)
    kid = secrets.token_hex(4)
    p = {"id": kid, "plan": plan, "to": to, "edition": edition, "issued": datetime.date.today().isoformat()}
    raw = json.dumps(p, separators=(",", ":")).encode()
    return "NEESMO-" + _b64e(raw) + "." + _b64e(k.sign(raw)), kid
