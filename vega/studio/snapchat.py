"""Snapchat Spotlight for channel agents.

Snapchat only opens Spotlight posting through an API to Snap-approved partners (Public Profile API), so
there is no public upload endpoint to call. Until the owner has partner access, publish() takes the
"ready-to-post" path: it copies the video and its caption into ~/neesmo-to-post/snapchat/<date>-<id>/ and
returns "manual:<folder>"; the tick then tells the owner to post it from the Snapchat app.

<conf>/studio/snapchat.json = {"token"} is kept for that future partner access.

TODO(partner API): when Snap grants Public Profile API access, upload the video inside publish()
(authenticate with the stored token, create the Spotlight post, return its id) and fall back to the
manual path only when no token is saved or the upload fails.
"""
import json
import shutil
from pathlib import Path

from . import state

CONF = state.DIR / "snapchat.json"
OUT = Path.home() / "neesmo-to-post" / "snapchat"


def connected() -> bool:
    try:
        return bool(json.loads(CONF.read_text()).get("token"))
    except Exception:
        return False


def save_token(token: str) -> dict:
    token = token.strip()
    if not token:
        raise ValueError("empty token")
    CONF.parent.mkdir(parents=True, exist_ok=True)
    CONF.write_text(json.dumps({"token": token}))
    CONF.chmod(0o600)
    return {"saved": True}


def publish(v: dict) -> str:
    """Prepare the video for manual posting. Returns "manual:<folder>"."""
    day = state.now().strftime("%Y-%m-%d")
    folder = OUT / f"{day}-{v['id']}"
    folder.mkdir(parents=True, exist_ok=True)
    src = Path(v["video"])
    shutil.copy2(src, folder / src.name)
    text = (v.get("description") or v.get("title") or "")[:250]
    (folder / "caption.txt").write_text(text + "\n")
    return f"manual:{folder}"


def stats(ids: list[str]) -> dict[str, dict]:
    return {}
