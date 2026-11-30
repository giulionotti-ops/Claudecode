"""Facebook Page Reels for channel agents, through the official Graph API (free).

Uses the same free Meta developer app as Instagram. The owner pastes a Page access token with the
pages_manage_posts, pages_read_engagement and publish_video permissions; <conf>/studio/facebook.json =
{"token", "page_id", "name"}. Like Instagram, Neesmo's tick publishes at the slot time itself.
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from . import state


API = "https://graph.facebook.com/v21.0"
RUPLOAD = "https://rupload.facebook.com/video-upload/v21.0"


def _path(aid: str | None) -> Path:
    return state.cred_path(aid, "facebook")


def connected(aid: str | None = None) -> bool:
    return _path(aid).exists()


def _own(aid: str | None) -> Path:
    """Where a new login is saved: this agent's own file (no agent: the old global one)."""
    return state.connect_dir(aid) / "facebook.json" if aid else state.LEGACY_CRED["facebook"]


def _conf(aid: str | None) -> dict:
    return json.loads(_path(aid).read_text())


def _call(method: str, url: str, params: dict | None = None, data: bytes | None = None, headers: dict | None = None) -> dict:
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data if data is not None else (b"" if method == "POST" else None),
                                 method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read() or b"{}")


def save_token(aid: str | None, token: str, page_id: str | None = None) -> dict:
    """Check a Page access token (GET /me returns the Page itself for a Page token) and store it."""
    token = token.strip()
    me = _call("GET", f"{API}/me", {"fields": "id,name", "access_token": token})
    pid = (page_id or "").strip() or me.get("id")
    p = _own(aid)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"token": token, "page_id": pid, "name": me.get("name")}))
    p.chmod(0o600)
    return {"name": me.get("name"), "page_id": pid}


def publish(aid: str | None, v: dict) -> str:
    """Upload the local video as a Page Reel and publish it now. Returns the video id."""
    c = _conf(aid)
    tok, pid = c["token"], c["page_id"]
    caption = (v.get("description") or v.get("title") or "")[:2200]
    vid = _call("POST", f"{API}/{pid}/video_reels", {"upload_phase": "start", "access_token": tok})["video_id"]
    data = Path(v["video"]).read_bytes()
    _call("POST", f"{RUPLOAD}/{vid}", data=data,
          headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(data))})
    _call("POST", f"{API}/{pid}/video_reels", {"upload_phase": "finish", "video_id": vid,
                                               "video_state": "PUBLISHED", "description": caption,
                                               "access_token": tok})
    for _ in range(60):
        st = (_call("GET", f"{API}/{vid}", {"fields": "status", "access_token": tok}).get("status") or {})
        phases = [st.get(k, {}).get("status") for k in ("uploading_phase", "processing_phase", "publishing_phase")]
        if st.get("video_status") in ("ready", "published") or (st.get("publishing_phase") or {}).get("status") == "complete":
            break
        if st.get("video_status") == "error" or "error" in phases:
            raise RuntimeError(f"Facebook could not process the video: {json.dumps(st)[:200]}")
        time.sleep(10)
    return vid


def stats(aid: str | None, ids: list[str]) -> dict[str, dict]:
    """Best effort: Page Reel insights; anything Facebook refuses is skipped."""
    tok = _conf(aid)["token"]
    out: dict[str, dict] = {}
    for vid in ids:
        try:
            r = _call("GET", f"{API}/{vid}/video_insights", {"access_token": tok})
            m = {x["name"]: (x.get("values") or [{}])[0].get("value") for x in r.get("data", [])}
            views = m.get("blue_reels_play_count") or m.get("post_video_views") or m.get("total_video_views")
            out[vid] = {"views": views, "reach": m.get("post_impressions_unique"),
                        "avg_seconds": (m.get("post_video_avg_time_watched") or 0) / 1000}
        except Exception:
            continue
    return out
