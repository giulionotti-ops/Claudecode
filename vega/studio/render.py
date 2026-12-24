"""How a cinematic (hf-) studio gets filmed: only through the owner's AI video plan (e.g. Higgsfield).

  python -m studio.render show <aid>     the agent's saved choice

Music and sound effects come from the channel's music/SFX skills (neesmo-music, the sound-effects skill) or the
provider; there is no local GPU or rented-GPU route.
"""
import re
import sys

from . import channel

MODES = ("provider",)

PROVIDERS = ["Higgsfield", "Kling", "Veo", "Runway", "Sora", "fal", "Other"]


def options() -> dict:
    return {"providers": PROVIDERS}


ASPECTS = {"9:16": ("1080x1920", "540x960", (720, 1280)), "16:9": ("1920x1080", "960x540", (1280, 720))}


def aspect(style: dict) -> str:
    """The channel's frame: render.aspect, else from its size (default vertical 9:16)."""
    a = (style.get("render") or {}).get("aspect")
    if a in ASPECTS:
        return a
    w, _, h = str(style.get("size", "1080x1920")).partition("x")
    return "16:9" if w.isdigit() and h.isdigit() and int(w) > int(h) else "9:16"


def draft_size(style: dict) -> str:
    return ASPECTS[aspect(style)][1]


def choose(aid: str, mode: str = "provider", provider: str | None = None, frame: str | None = None) -> dict:
    """Save how this agent films its cinematic studio (style.json `render`) and tell the crew on the board."""
    if mode not in MODES:
        raise ValueError("Cinematic studios film through the owner's AI video plan only.")
    r = {"mode": "provider", "provider": provider if provider in PROVIDERS else "Other"}
    p = channel.paths(aid)
    st = channel.read_json(p["style"], {})
    r["aspect"] = frame if frame in ASPECTS else aspect(st)
    st["size"] = ASPECTS[r["aspect"]][0]
    st["render"] = r
    channel.write_json(p["style"], st)
    channel.board_post(aid, "owner", "@producer Cinematic render route: " + describe(r))
    return r


def pending(aid: str) -> bool:
    """A cinematic studio whose filming route was never saved: the owner still has to finish the picker."""
    st = channel.read_json(channel.paths(aid)["style"], {})
    return st.get("engine") == "neesmo-higgsfield" and not st.get("render")


def describe(r: dict) -> str:
    """Old channels may still say mode local/runpod: they are treated as the AI video plan."""
    if not r:
        return "not chosen yet (ask the owner)."
    return f"the owner's AI video plan ({r.get('provider') or 'Other'}); frame {r.get('aspect', '9:16')}."


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "show":
        print(describe(channel.read_json(channel.paths(argv[1])["style"], {}).get("render") or {}))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
