"""Instagram for channel agents: publish Reels and read insights through the official Instagram API (free).

The owner makes a free Meta developer app with "Instagram API with Instagram Login" (the setup guide walks
them through it) and pastes the long-lived token; <agent folder>/neesmo/connect/instagram.json = {"token", "user_id"}.
Instagram's API cannot schedule, so Neesmo's tick publishes at the slot time itself.
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from . import state


API = "https://graph.instagram.com/v21.0"
RUPLOAD = "https://rupload.facebook.com/ig-api-upload/v21.0"


def _path(aid: str | None) -> Path:
    return state.cred_path(aid, "instagram")


def connected(aid: str | None = None) -> bool:
    return _path(aid).exists()


def _own(aid: str | None) -> Path:
    """Where a new login is saved: this agent's own file (no agent: the old global one)."""
    return state.connect_dir(aid) / "instagram.json" if aid else state.LEGACY_CRED["instagram"]


def _conf(aid: str | None) -> dict:
    return json.loads(_path(aid).read_text())


def _call(method: str, url: str, params: dict | None = None, data: bytes | None = None, headers: dict | None = None) -> dict:
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data if data is not None else (b"" if method == "POST" else None),
                                 method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read() or b"{}")


def save_token(aid: str | None, token: str) -> dict:
    me = _call("GET", f"{API}/me", {"fields": "user_id,username", "access_token": token.strip()})
    p = _own(aid)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"token": token.strip(), "user_id": me.get("user_id") or me.get("id"),
                             "username": me.get("username")}))
    p.chmod(0o600)
    return {"username": me.get("username")}


def refresh_token(aid: str | None = None) -> None:
    """Long-lived tokens last 60 days; refresh weekly from the tick."""
    c = _conf(aid)
    r = _call("GET", f"{API.rsplit('/', 1)[0]}/refresh_access_token",
              {"grant_type": "ig_refresh_token", "access_token": c["token"]})
    if r.get("access_token"):
        c["token"] = r["access_token"]
        _path(aid).write_text(json.dumps(c))


def publish(aid: str | None, v: dict) -> str:
    """Upload the local video as a Reel and publish it now. Returns the media id."""
    c = _conf(aid)
    tok, uid = c["token"], c["user_id"]
    caption = (v.get("description") or v.get("title") or "")[:2200]
    params = {"media_type": "REELS", "upload_type": "resumable", "caption": caption, "access_token": tok}
    if v.get("trial", c.get("trial_reels", True)):
        # Trial reel: shown to non-followers first; Instagram shares it to followers by itself if it does well.
        params["trial_params"] = json.dumps({"graduation_strategy": "SS_PERFORMANCE"})
    else:
        params["share_to_feed"] = "true"
    try:
        box = _call("POST", f"{API}/{uid}/media", params)["id"]
    except Exception:
        if "trial_params" not in params:
            raise
        # Account can't post trial reels yet: post a normal reel instead.
        params.pop("trial_params")
        params["share_to_feed"] = "true"
        box = _call("POST", f"{API}/{uid}/media", params)["id"]
    data = Path(v["video"]).read_bytes()
    _call("POST", f"{RUPLOAD}/{box}", data=data,
          headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(data))})
    for _ in range(60):
        st = _call("GET", f"{API}/{box}", {"fields": "status_code,status", "access_token": tok})
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram could not process the video: {st.get('status')}")
        time.sleep(10)
    mid = _call("POST", f"{API}/{uid}/media_publish", {"creation_id": box, "access_token": tok})["id"]
    if v.get("pinned"):
        try:
            _call("POST", f"{API}/{mid}/comments", {"message": v["pinned"][:2200], "access_token": tok})
        except Exception:
            pass
    return mid


def stats(aid: str | None, ids: list[str]) -> dict[str, dict]:
    tok = _conf(aid)["token"]
    out: dict[str, dict] = {}
    for mid in ids:
        try:
            r = _call("GET", f"{API}/{mid}/insights", {"metric": "views,reach,likes,comments,shares,saved,ig_reels_avg_watch_time",
                                                      "access_token": tok})
            m = {x["name"]: (x.get("values") or [{}])[0].get("value") for x in r.get("data", [])}
            out[mid] = {"views": m.get("views"), "likes": m.get("likes"), "comments": m.get("comments"),
                        "shares": m.get("shares"), "saves": m.get("saved"), "reach": m.get("reach"),
                        "avg_seconds": (m.get("ig_reels_avg_watch_time") or 0) / 1000}
        except Exception:
            continue
    return out
