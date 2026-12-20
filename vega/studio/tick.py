"""The channel agents' clock. The server calls `tick()` every few minutes (in a thread). Plain Python: no tokens.

Each tick:
  - warm-up: when the 10 days are over, say so once and unlock content creation
  - per channel (not paused): post approved videos into the next free slot, send new videos for review,
    keep a small buffer of videos by starting `studio.pipeline make` in the background,
    ask once after the trial week whether Neesmo may schedule by itself, pull stats daily and
    start the analyst when there is enough data, and run the owner's automation scripts that are due.
The server passes `notify(kind, title, body, data)` and `review(aid, video)` so notes reach the phone.
"""
import datetime as dt
import subprocess
import sys
from pathlib import Path

from . import channel, pipeline, stage, state, stats

LOG = state.DIR / "pipeline.log"


def spawn(*args: str) -> None:
    """Run `python -m studio.pipeline <args>` detached; it survives server restarts."""
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as log:
        subprocess.Popen([sys.executable, "-m", "studio.pipeline", *args], cwd=state.APP, stdout=log,
                         stderr=subprocess.STDOUT, start_new_session=True)


def _channels() -> list[str]:
    import agents
    return [a["id"] for a in agents.load() if channel.is_channel(a)]


def _when(v: dict) -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(v["publish_at"]) if v.get("publish_at") else None
    except ValueError:
        return None


def _post(aid: str, notify) -> None:
    """Approved -> scheduled (YouTube: uploaded private with publishAt; Instagram: published at the slot).
    Each agent posts to its own accounts (neesmo/connect). The director edition does both for every video and keeps each post id in platform_ids."""
    plats = state.channel_platforms(aid)
    c = state.channel(aid)
    q = channel.queue(aid)
    taken = [w for v in q if (w := _when(v))]
    for v in q:
        try:
            ids = dict(v.get("platform_ids") or {})
            if v.get("platform_id") and not ids:
                ids[plats[0]] = v["platform_id"]
            if v.get("status") == "approved":
                from .youtube import next_slot
                times, days = state.cadence_slots(c)
                when = next_slot(times, taken, c.get("timezone", ""), days)
                taken.append(when)
                if c.get("manual_post"):   # the owner posts by hand: get it ready and tell them when
                    channel.update_video(aid, v["id"], status="to_post", publish_at=when.isoformat())
                    channel.event(aid, "to_post", f"Video {v['id']} is ready for you to post ({when:%a %d %b %H:%M} is a good time)", video=v["id"])
                    notify("important", "Ready for you to post",
                           f"Video {v['id']} is ready. Open it in Neesmo to download it and copy the title, description and tags. "
                           f"Good time to post: {when:%a %d %b %H:%M}.", {"agent": aid})
                    continue
                if "youtube" in plats:
                    from . import youtube
                    if not youtube.connected(aid):
                        return
                    from . import ytseo
                    ids["youtube"] = youtube.upload(aid, ytseo.with_defaults(aid, state.with_tag(aid, v)), when)
                channel.update_video(aid, v["id"], status="scheduled", platform_ids=ids,
                                     platform_id=ids.get(plats[0]), publish_at=when.isoformat())
                channel.event(aid, "scheduled", f"Video {v['id']} scheduled for {when:%a %d %b %H:%M}", video=v["id"])
            elif v.get("status") == "scheduled":
                w = _when(v)
                if not (w and w <= state.now()):
                    continue
                def _saved(plat, pid):   # store each id right away, so a retry never posts twice
                    ids[plat] = pid
                    channel.update_video(aid, v["id"], platform_ids=ids)

                def _failed(plat, e):    # extra platforms must not block the others; tell the owner once
                    channel.event(aid, "error", f"{plat} failed: {str(e)[:160]}", video=v["id"])
                    notify("important", f"{plat} upload problem", f"Video {v['id']} was not posted on {plat}: {str(e)[:160]}", {"agent": aid})

                if "instagram" in plats and not ids.get("instagram"):
                    from . import instagram
                    _saved("instagram", instagram.publish(aid, state.with_tag(aid, v)))
                    channel.event(aid, "posted", f"Video {v['id']} is live on Instagram", video=v["id"])
                if "instagram" in plats and not ids.get("facebook"):
                    from . import facebook
                    if facebook.connected(aid):
                        try:
                            _saved("facebook", facebook.publish(aid, state.with_tag(aid, v)))
                            channel.event(aid, "posted", f"Video {v['id']} is live on Facebook Reels", video=v["id"])
                        except Exception as e:
                            _failed("Facebook Reels", e)
                channel.update_video(aid, v["id"], status="posted", platform_ids=ids, platform_id=ids.get(plats[0]))
                try:
                    from . import automations
                    automations.on(aid, "after_post", v["id"])
                except Exception as e:
                    channel.event(aid, "error", f"Automations after posting failed: {str(e)[:160]}", video=v["id"])
        except Exception as e:   # one bad upload must not stop the others; tell the owner once
            if not v.get("post_error"):
                channel.update_video(aid, v["id"], post_error=str(e)[:300])
                notify("important", "Upload problem", f"Video {v['id']} could not be posted: {str(e)[:160]}", {"agent": aid})


def _reviews(aid: str, review, notify) -> None:
    for v in channel.queue(aid):
        if v.get("status") in ("ready_for_review", "needs_owner", "stills_review", "stage_review") and not v.get("review_sent"):
            if v.get("status") not in ("stills_review", "stage_review") and not state.channel(aid).get("learn_note_sent"):   # tell the owner once, on the first video they see
                state.save_channel(aid, learn_note_sent=True)
                from . import voicepick
                voice = ""
                try:
                    if voicepick.on_first_video(aid, v):
                        voice = (" Pick this channel's voice too: a few voices from your ElevenLabs library read its "
                                 "hook on the video page. The one you pick speaks every next video.")
                except Exception as e:   # samples are a nice extra: never block the review
                    channel.event(aid, "error", f"Voice samples failed: {str(e)[:160]}")
                notify("important", "Your first video is ready",
                       "From now on I learn from what you ask. Every time you approve a video, ask for changes or "
                       "reject one, those notes shape the next script - so while you are still approving each video "
                       "in the first week, the videos keep getting closer to what you want." + voice, {"agent": aid})
            review(aid, v)
            channel.update_video(aid, v["id"], review_sent=state.now().isoformat(timespec="seconds"))


def _buffer(aid: str) -> None:
    if stage.start_block(aid):   # GATE: story prompt + style + render method first; until then nothing is made
        return
    c = state.channel(aid)
    if pipeline.busy(aid):
        return
    q = channel.queue(aid)
    pend = [v for v in q if v.get("rewrite_note")]
    if pend:   # the owner asked for script changes while another video was running
        spawn("rewrite", aid, pend[0]["id"])
        return
    now = state.now()
    waiting = [v for v in q if v.get("status") in ("making", "stills_review", "stage_review", "ready_for_review", "needs_owner", "approved")
               or (v.get("status") in ("scheduled", "to_post") and (_when(v) or now) > now)]
    made_today = [v for v in q if (v.get("created") or "")[:10] == now.date().isoformat()]
    cad = state.cadence(c)
    per_day = cad["n"] if cad["per"] == "day" else 1
    monday = (now.date() - dt.timedelta(days=now.weekday())).isoformat()
    week_full = cad["per"] == "week" and len([v for v in q if (v.get("created") or "")[:10] >= monday]) >= cad["n"]
    # in the trial week keep at most one waiting for review, so the owner is never flooded
    cap = 1 if state.needs_approval(aid) else per_day * 2
    stuck = [v for v in waiting if v.get("status") == "making"]
    if stuck:   # a crashed run left "making": mark it failed so the buffer moves on
        for v in stuck:
            channel.update_video(aid, v["id"], status="failed", summary="The run stopped before it finished.")
        return
    if len(waiting) < cap and len(made_today) < per_day + 1 and not week_full:
        channel.event(aid, "start", "The Director started a new video")
        spawn("make", aid)


def _trial(aid: str, notify) -> None:
    c = state.channel(aid)
    if c.get("trial_start") and not state.in_trial(aid) and not c.get("auto_schedule") and not c.get("auto_schedule_asked"):
        state.save_channel(aid, auto_schedule_asked=True)
        notify("auto_schedule", "First week done",
               "The first week went well. Can I schedule new videos by myself from now on? You can change this any time.",
               {"agent": aid})


def _daily(aid: str) -> None:
    n = channel.paths(aid)["n"] / "daily.json"
    d = channel.read_json(n, {})
    today = dt.date.today().isoformat()
    if d.get("stats") == today:
        return
    d["stats"] = today
    channel.write_json(n, d)
    try:
        stats.pull(aid)
    except Exception as e:
        channel.event(aid, "stats_failed", f"Could not read the numbers: {str(e)[:160]}")
        return
    try:
        from . import director_learn
        director_learn.learn(aid)   # the director's playbook follows the new numbers
    except Exception as e:
        channel.event(aid, "error", f"Director playbook not updated: {str(e)[:160]}")
    if stats.mature(aid) >= 3 and not pipeline.busy(aid):
        spawn("analyse", aid)


def _automations(aid: str) -> None:
    """The owner's automations: plain Python scripts in neesmo/automations, run on their schedule (no tokens)."""
    from . import automations
    try:
        automations.due(aid)
    except Exception as e:
        channel.event(aid, "error", f"Automations problem: {str(e)[:160]}")


def tick(notify, review) -> None:
    s = state.load()
    left = state.warmup_left(None, s)
    if left == 0 and not s.get("warmup_done"):
        state.save(warmup_done=True, step="ready")
        notify("important", "Warm-up done", "Your 10 days are over. Neesmo can start making videos now.", {})
    for aid in _channels():
        try:
            if _warm(aid, notify):
                continue
            if state.channel(aid).get("paused"):
                continue
            _reviews(aid, review, notify)
            _post(aid, notify)
            _trial(aid, notify)
            _buffer(aid)
            _daily(aid)
            _automations(aid)
        except Exception as e:
            channel.event(aid, "error", f"Tick problem: {str(e)[:200]}")
    for aid in _channels():
        try:
            _empty_trash(aid)
        except Exception:
            pass
    d = channel.read_json(state.DIR / "ig_refresh.json", {})
    if d.get("week") != dt.date.today().isocalendar()[1]:
        for aid in _channels():
            try:
                from . import instagram
                if "instagram" in state.channel_platforms(aid) and instagram.connected(aid):
                    instagram.refresh_token(aid)
            except Exception:
                pass
        channel.write_json(state.DIR / "ig_refresh.json", {"week": dt.date.today().isocalendar()[1]})


TRASH_DAYS = 7


def _empty_trash(aid: str) -> None:
    """Owner: a deleted video stays in videos/.trash for a week, then it is gone for good.
    Folders are named <video>-<unix time of the delete>."""
    import shutil, time
    t = channel.paths(aid)["videos"] / ".trash"
    if not t.is_dir():
        return
    cut = time.time() - TRASH_DAYS * 86400
    for d in t.iterdir():
        stamp = d.name.rsplit("-", 1)[-1]
        if d.is_dir() and not d.is_symlink() and stamp.isdigit() and int(stamp) < cut:
            shutil.rmtree(d, ignore_errors=True)


def _warm(aid: str, notify) -> bool:
    """True while this agent is still in its own 10-day warm-up (it makes no videos yet)."""
    if not state.own_warmup(aid) and not state.load().get("warmup_start"):
        return False   # older agent and the global warm-up was never started: nothing to wait for
    if state.own_warmup(aid) and state.warmup_left(aid) == 0 and not state.warmup_done(aid):
        state.save_channel(aid, warmup_done=True)
        import agents
        name = next((a["name"] for a in agents.load() if a["id"] == aid), aid)
        notify("important", "Warm-up done", f"The 10 days are over for {name}. Tell Neesmo what it is about, so it can suggest a style. Videos start after you pick one.", {"agent": aid})
    return not state.warmup_done(aid)


def decide(aid: str, vid: str, decision: str, note: str = "") -> dict | None:
    """The owner's answer on a review: approve / changes / reject."""
    v = next((x for x in channel.queue(aid) if x["id"] == vid), None)
    if not v:
        return None
    if v.get("status") == "stage_review":   # one stage of the pipeline: approve = next stage, anything else = redo with the note
        vdir = Path(v["dir"])
        try:
            cur, nxt = stage.answer(vdir, "approve" if decision == "approve" else "redo", note)
        except ValueError:
            return v
        if nxt is None:
            return v
        channel.update_video(aid, vid, status="making", review_sent=None)
        channel.event(aid, "stage", (f"You approved the {stage.LABEL[cur]} of video {vid}" if decision == "approve"
                                     else f"You sent the {stage.LABEL[cur]} of video {vid} back: {note[:160] or 'redo'}"), video=vid)
        spawn("stage", aid, vid, nxt, note if decision != "approve" else "")
        return channel.update_video(aid, vid)
    if v.get("status") == "stills_review":   # Golden Blender: the answer on the stills, not the video
        if decision == "reject":
            v = channel.update_video(aid, vid, status="rejected")
            channel.event(aid, "rejected", f"You rejected the stills of video {vid}", video=vid)
        else:
            channel.update_video(aid, vid, status="making", review_sent=None)
            spawn("stills", aid, vid, "ok" if decision == "approve" else "redo", note or "")
        return v
    sj = stage.read(Path(v["dir"]))
    if sj and sj.get("current") == "final" and decision == "approve":
        stage.save(Path(v["dir"]), state="done", done=sj["order"])
    channel.remember_feedback(aid, vid, decision, note)   # the marketer learns from every owner verdict
    if decision == "approve":
        v = channel.update_video(aid, vid, status="approved", approved=state.now().isoformat(timespec="seconds"))
        st = channel.read_json(channel.paths(aid)["style"], {})
        st["template"] = str(Path(v["dir"]).relative_to(state.channel_dir(aid)))   # next video starts from this one
        channel.write_json(channel.paths(aid)["style"], st)
        channel.event(aid, "approved", f"You approved video {vid}", video=vid)
    elif decision == "changes":
        channel.update_video(aid, vid, review_sent=None)
        spawn("fix", aid, vid, note or "Make it better.")
    else:
        v = channel.update_video(aid, vid, status="rejected")
        channel.board_post(aid, "owner", f"@all {vid} rejected" + (f": {note}" if note else ""))
        channel.event(aid, "rejected", f"You rejected video {vid}", video=vid)
    return v


if __name__ == "__main__":   # cron fallback: python3 -m studio.tick
    tick(lambda *a: print("notify", *a), lambda aid, v: print("review", aid, v["id"]))
