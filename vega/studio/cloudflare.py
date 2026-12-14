"""Cloudflare Workers AI login for the Pixel Zoom style (images made by FLUX on the owner's own free Cloudflare account).

Saved in ~/.env (mode 600) as CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_AI_TOKEN, and put in os.environ so role
sessions started later inherit it. The token is never returned or logged.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

KEYS = ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_AI_TOKEN")


def _env_file() -> Path:
    return Path.home() / ".env"


def _file_vals() -> dict:
    f, out = _env_file(), {}
    if f.exists():
        for l in f.read_text().splitlines():
            k, _, v = l.strip().removeprefix("export ").partition("=")
            if k in KEYS and v.strip().strip("'\""):
                out[k] = v.strip().strip("'\"")
    return out


def connected() -> bool:
    vals = {**_file_vals(), **{k: os.environ[k] for k in KEYS if os.environ.get(k)}}
    return all(vals.get(k) for k in KEYS)


def _check(account: str, token: str) -> None:
    """Ask Cloudflare whether the token is valid. Network trouble is not treated as a bad token."""
    for url in (f"https://api.cloudflare.com/client/v4/accounts/{account}/tokens/verify",
                "https://api.cloudflare.com/client/v4/user/tokens/verify"):
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                if json.load(r).get("success"):
                    return
        except urllib.error.HTTPError:
            continue
        except (urllib.error.URLError, TimeoutError, ValueError):
            return
    raise ValueError("Cloudflare did not accept that token. Check the account ID and that the token has Workers AI access.")


def save(account: str, token: str) -> None:
    account, token = account.strip(), token.strip()
    if not re.fullmatch(r"[0-9a-f]{32}", account):
        raise ValueError("The account ID is 32 letters and numbers (Cloudflare dashboard, right side of the Overview page).")
    if not re.fullmatch(r"[A-Za-z0-9_\-]{30,}", token):
        raise ValueError("That does not look like a Cloudflare API token.")
    _check(account, token)
    f = _env_file()
    lines = [l for l in (f.read_text().splitlines() if f.exists() else [])
             if l.strip().removeprefix("export ").partition("=")[0] not in KEYS]
    lines += [f"CLOUDFLARE_ACCOUNT_ID={account}", f"CLOUDFLARE_AI_TOKEN={token}"]
    f.write_text("\n".join(lines) + "\n")
    f.chmod(0o600)
    os.environ["CLOUDFLARE_ACCOUNT_ID"], os.environ["CLOUDFLARE_AI_TOKEN"] = account, token


def forget() -> None:
    f = _env_file()
    if f.exists():
        f.write_text("".join(l + "\n" for l in f.read_text().splitlines()
                             if l.strip().removeprefix("export ").partition("=")[0] not in KEYS))
    for k in KEYS:
        os.environ.pop(k, None)
