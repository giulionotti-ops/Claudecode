"""Which Claude model does which job. Creative video work (directing, building and animating scenes) starts on the
best animator; everything easier starts cheap and climbs one step only when a run fails.

  NEESMO_VIDEO_MODEL   the model for video work (default below)
  NEESMO_ROLE_MODEL    pins one model for every role (no ladder)
"""
import os
import re

LADDER = ("haiku", "sonnet", "opus")     # cheapest first; a failed run climbs one step
VIDEO = os.environ.get("NEESMO_VIDEO_MODEL") or "claude-opus-5-6"
START = {"producer": "video", "director": "video"}     # every other brief starts on haiku

_TEXT = re.compile(r"\b(titles?|descriptions?|tags?|hashtags?|pinned)\b", re.I)
_PICTURE = re.compile(r"\b(scenes?|shots?|animat\w*|mov(?:e|es|ing|ement)|motion|cameras?|characters?|walk\w*|render\w*|"
                      r"looks?|colou?rs?|light\w*|pictures?|images?|backgrounds?|style|3d|title ?card|on ?screen)\b", re.I)


def steps(start: str) -> list[str]:
    """The models to try, in order. "video" = the video model, then plain opus if the account cannot use it."""
    pinned = os.environ.get("NEESMO_ROLE_MODEL")
    if pinned:
        return [pinned]
    if start == "video":
        return list(dict.fromkeys([VIDEO, "opus"]))
    return list(LADDER[LADDER.index(start):])


def chat_start(text: str) -> str:
    """An owner's change in the video chat: post text only (title, tags...) is easy, anything else is video work."""
    return "haiku" if _TEXT.search(text) and not _PICTURE.search(text) else "video"
