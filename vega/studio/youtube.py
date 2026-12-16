"""YouTube for channel agents: sign-in, scheduled uploads, banner, stats. Plain API calls, no tokens.

The owner uses their own free Google Cloud "Desktop app" OAuth client (the setup guide walks them through it);
its JSON goes to <conf>/studio/youtube_client.json (one Google Cloud app can sign in many channels, so it is shared).
Each channel agent has its own sign-in token: <agent folder>/neesmo/connect/youtube.json (agents made before that
keep using <conf>/studio/youtube_token.json). Videos go up private with publishAt, so YouTube itself publishes them.

  python3 -m studio.youtube auth-url <aid> | auth-finish <aid> '<url>' | check <aid>
"""
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

from . import state

SECRET = state.DIR / "youtube_client.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl",
          "https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics.readonly"]
REDIRECT = "http://localhost:8765/"
LEAD = dt.timedelta(minutes=90)


_FOUND: dict = {}


def find_client() -> str | None:
    """A Google OAuth client file already on this computer (e.g. from an older uploader or a download), so the
    owner does not have to make a new one. Looks in the home folder up to three folders deep (no hidden folders)."""
    import glob
    now = time.time()
    if now - _FOUND.get("t", 0) < 120:
        return _FOUND.get("p")
    home, hit = str(state.HOME), None
    for depth in range(4):
        for f in sorted(glob.glob(f"{home}/{'*/' * depth}client_secret*.json"))[:20]:
            try:
                j = json.loads(Path(f).read_text()[:200_000])
                if "installed" in j or "web" in j:
                    hit = f
                    break
            except (OSError, ValueError):
                continue
        if hit:
            break
    _FOUND.update(t=now, p=hit)
    return hit


def use_found_client() -> bool:
    f = find_client()
    if not f:
        return False
    SECRET.parent.mkdir(parents=True, exist_ok=True)
    SECRET.write_bytes(Path(f).read_bytes())
    SECRET.chmod(0o600)
    return True


def _token(aid: str | None):
    return state.cred_path(aid, "youtube")


def _auth(aid: str | None) -> Path:
    return (state.connect_dir(aid) if aid else state.DIR) / "youtube_auth.json"


def connected(aid: str | None = None) -> bool:
    return _token(aid).exists()


def _flow():
    from google_auth_oauthlib.flow import Flow
    if not SECRET.exists():
        raise RuntimeError("Add your Google OAuth client file first (setup step: YouTube).")
    return Flow.from_client_secrets_file(str(SECRET), SCOPES, redirect_uri=REDIRECT)


def auth_url(aid: str | None = None) -> str:
    f = _flow()
    url, st = f.authorization_url(prompt="consent", access_type="offline")
    a = _auth(aid)
    a.parent.mkdir(parents=True, exist_ok=True)
    a.write_text(json.dumps({"state": st, "code_verifier": getattr(f, "code_verifier", None)}))
    os.chmod(a, 0o600)
    return url


def auth_finish(aid: str | None, resp: str) -> dict:
    st = json.loads(_auth(aid).read_text())
    f = _flow()
    f.code_verifier = st.get("code_verifier")
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"   # localhost redirect; the code goes to Google over https
    f.fetch_token(authorization_response=resp.strip(), state=st["state"])
    tok = state.connect_dir(aid) / "youtube.json" if aid else state.DIR / "youtube_token.json"
    tok.parent.mkdir(parents=True, exist_ok=True)
    tok.write_text(f.credentials.to_json())
    os.chmod(tok, 0o600)
    _auth(aid).unlink(missing_ok=True)
    return me(aid)


def _creds(aid: str | None = None):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    tok = _token(aid)
    creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
    if not creds.valid:
        creds.refresh(Request())
        tok.write_text(creds.to_json())
    return creds


def _yt(aid: str | None = None):
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=_creds(aid), cache_discovery=False)


def me(aid: str | None = None) -> dict:
    c = _yt(aid).channels().list(part="snippet,statistics", mine=True).execute()["items"][0]
    return {"id": c["id"], "title": c["snippet"]["title"], "subscribers": c["statistics"].get("subscriberCount")}


def next_slot(times: list[str], taken: list[dt.datetime], tz: str = "", days: list[int] | None = None) -> dt.datetime:
    """First free posting slot after now + LEAD and after every slot already used (keeps order)."""
    zone = ZoneInfo(tz) if tz else dt.datetime.now().astimezone().tzinfo
    after = max([dt.datetime.now(zone) + LEAD] + [t.astimezone(zone) for t in taken])
    day = after.date()
    times = sorted(times or ["13:30", "19:30"])
    while True:
        for s in times if not days or day.weekday() in days else []:
            t = dt.datetime.combine(day, dt.time(*map(int, s.split(":"))), zone)
            if t > after:
                return t
        day += dt.timedelta(days=1)


def upload(aid: str | None, v: dict, when: dt.datetime | None) -> str:
    """Upload one queue item (absolute paths). Returns the YouTube video id."""
    from googleapiclient.http import MediaFileUpload
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False}
    if when:
        status["publishAt"] = when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = {"snippet": {"title": (v.get("title") or "")[:100], "description": (v.get("description") or "")[:5000],
                        "tags": v.get("tags") or [], "categoryId": v.get("category", "27")}, "status": status}
    yt = _yt(aid)
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(v["video"], mimetype="video/mp4", chunksize=8 << 20, resumable=True))
    resp, tries = None, 0
    while resp is None:
        try:
            _, resp = req.next_chunk()
        except Exception as e:   # transient: back off and resume; 4xx (quota) won't fix itself
            tries += 1
            if tries > 5 or 400 <= getattr(getattr(e, "resp", None), "status", 500) < 500:
                raise
            time.sleep(2 ** tries)
    vid = resp["id"]
    srt = Path(v["video"]).with_name("captions.srt")
    if srt.exists():
        try:
            yt.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": "en", "name": "English"}},
                                 media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream")).execute()
        except Exception:
            pass
    if v.get("pinned"):
        try:   # owner comment; pinning itself is not in the API, the owner pins it with one tap
            yt.commentThreads().insert(part="snippet", body={"snippet": {"videoId": vid, "topLevelComment": {
                "snippet": {"textOriginal": v["pinned"][:9000]}}}}).execute()
        except Exception:
            pass
    return vid


def set_banner(aid: str | None, path: str) -> bool:
    """Upload the chosen banner (2560x1440). The avatar has no API: the guide shows where to set it."""
    from googleapiclient.http import MediaFileUpload
    yt = _yt(aid)
    url = yt.channelBanners().insert(media_body=MediaFileUpload(path, mimetype="image/png" if str(path).lower().endswith(".png") else "image/jpeg")).execute()["url"]
    cid = me(aid)["id"]
    yt.channels().update(part="brandingSettings", body={"id": cid, "brandingSettings": {"image": {"bannerExternalUrl": url}}}).execute()
    return True


def set_keywords(aid: str | None, keywords: list[str]) -> bool:
    """Channel keywords (Studio > Settings > Channel > Keywords). The update replaces the whole channel block,
    so the current title, description and other fields are read first and sent back unchanged."""
    yt = _yt(aid)
    ch = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]
    block = dict((ch.get("brandingSettings") or {}).get("channel") or {})
    block["keywords"] = " ".join(f'"{k}"' if " " in k else k for k in keywords)[:500]
    yt.channels().update(part="brandingSettings", body={"id": ch["id"], "brandingSettings": {"channel": block}}).execute()
    return True


def stats(aid: str | None, ids: list[str]) -> dict[str, dict]:
    """Views/likes/comments from the Data API plus % viewed and subs from the Analytics API."""
    from googleapiclient.discovery import build
    out: dict[str, dict] = {}
    yt = _yt(aid)
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="statistics,snippet", id=",".join(ids[i:i + 50])).execute()
        for it in r.get("items", []):
            s = it["statistics"]
            out[it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                             "comments": int(s.get("commentCount", 0)), "published": it["snippet"].get("publishedAt")}
    try:
        ya = build("youtubeAnalytics", "v2", credentials=_creds(aid), cache_discovery=False)
        start = (dt.date.today() - dt.timedelta(days=90)).isoformat()
        for i in range(0, len(ids), 200):
            r = ya.reports().query(ids="channel==MINE", startDate=start, endDate=dt.date.today().isoformat(),
                                   metrics="views,averageViewPercentage,averageViewDuration,subscribersGained",
                                   dimensions="video", filters="video==" + ",".join(ids[i:i + 200])).execute()
            for row in r.get("rows", []):
                out.setdefault(row[0], {}).update(pct_viewed=row[2], avg_seconds=row[3], subs=row[4])
    except Exception:
        pass
    return out


def detail(aid: str | None, video_id: str, days: int = 28) -> dict:
    """Numbers for one video's detail page: totals, daily views/likes, traffic sources, search terms."""
    from googleapiclient.discovery import build
    ya = build("youtubeAnalytics", "v2", credentials=_creds(aid), cache_discovery=False)
    end = dt.date.today().isoformat()
    start = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    base = dict(ids="channel==MINE", startDate=start, endDate=end, filters=f"video=={video_id}")
    out: dict = {}
    m = "views,likes,dislikes,comments,shares,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained"
    r = ya.reports().query(metrics=m, **base).execute()
    if r.get("rows"):
        out["totals"] = dict(zip(m.split(","), r["rows"][0]))
    r = ya.reports().query(metrics="views,likes", dimensions="day", sort="day", **base).execute()
    out["daily"] = [{"d": d, "views": v, "likes": lk} for d, v, lk in r.get("rows", [])]
    try:
        r = ya.reports().query(metrics="views", dimensions="insightTrafficSourceType", sort="-views", maxResults=8, **base).execute()
        out["sources"] = [{"name": n.replace("_", " ").title(), "views": v} for n, v in r.get("rows", [])]
        r = ya.reports().query(metrics="views", dimensions="insightTrafficSourceDetail", sort="-views", maxResults=5,
                               ids=base["ids"], startDate=start, endDate=end,
                               filters=f"video=={video_id};insightTrafficSourceType==YT_SEARCH").execute()
        out["keywords"] = [{"name": n, "views": v} for n, v in r.get("rows", [])]
    except Exception:
        pass
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["auth-url"]:
        print(auth_url(a[1] if len(a) > 1 else None))
    elif a[:1] == ["auth-finish"]:
        print(auth_finish(a[1], a[2]))
    elif a[:1] == ["check"]:
        print(me(a[1] if len(a) > 1 else None))
    else:
        print(__doc__)
