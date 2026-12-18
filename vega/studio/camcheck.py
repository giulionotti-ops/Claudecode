"""Camera motion check (owner's rule: don't overdo camera motion). No judgment, just counting.

python3 -m studio.camcheck videos/NNN
Calm beats are STATIC (vary the angle: eye level, over-the-shoulder, worm's-eye, POV...). Dynamic moves (dolly,
crane, whip pan, handheld, orbit, tracking, zoom...) only for strong emotion: about 1 shot in 3 at most, never more
than two moving shots in a row, never the same move twice in a row. Each shot's `camera` names its angle and move.
"""
import json
import re
import sys
from pathlib import Path

# Order matters: the first match names the move ("dolly zoom" before "dolly", "whip pan" before "pan").
MOVES = [("dolly zoom", r"dolly[ -]?zoom|vertigo"), ("dolly in", r"dolly[ -]?in|push[ -]?in"),
         ("dolly out", r"dolly[ -]?out|pull[ -]?(back|out)"), ("crane", r"crane|jib|boom"),
         ("whip pan", r"whip"), ("orbit", r"orbit|arc(s|ing)? around"), ("handheld", r"hand[ -]?held|shaky"),
         ("tracking", r"track(ing)?|truck(ing)?|follow(s|ing)? (him|her|them)|steadicam"),
         ("zoom", r"\bzoom|snap[ -]?zoom|crash zoom"), ("tilt", r"\btilt"), ("pan", r"\bpan(s|ning)?\b"),
         ("dolly", r"\bdolly")]
STATIC = r"locked[ -]?off|static|still camera|no move|tripod|fixed|holds?\b"
MAX_SHARE = 0.4          # about 1 in 3, a little slack for short lists


def move(camera: str) -> str | None:
    """The dynamic move a camera line names, or None for a static shot (a 'slow drift' counts as static)."""
    c = (camera or "").lower()
    if re.search(STATIC, c) and not re.search(r"\bthen\b", c):
        return None
    for name, rx in MOVES:
        if re.search(rx, c):
            return name
    return None


def _groups(shots: list[dict]) -> list[tuple[str, str | None]]:
    """Parts of one film-script shot (1A, 1B...) are one camera set-up: one entry, its first dynamic move."""
    out: list[tuple[str, str | None]] = []
    for s in shots:
        sid = str(s.get("id", ""))
        base = (re.match(r"\d+", sid) or [sid])[0]
        m = move(str(s.get("camera", "")))
        if out and out[-1][0] == base:
            out[-1] = (base, out[-1][1] or m)
        else:
            out.append((base, m))
    return out


def problems(sl: dict) -> list[str]:
    shots = [s for s in sl.get("shots") or [] if isinstance(s, dict)]
    if not shots:
        return []
    errs = []
    for s in shots:
        if not str(s.get("camera", "")).strip() or not str(s.get("angle", "")).strip():
            errs.append(f"shot {s.get('id')}: name the angle and the camera (move or locked off)")
    g = _groups(shots)
    shots = [{"id": b} for b, _ in g]
    mv = [m for _, m in g]
    n = sum(1 for m in mv if m)
    if len(shots) >= 4 and n / len(shots) > MAX_SHARE:
        errs.append(f"camera moves in {n} of {len(shots)} shots; keep calm beats static (vary the angle instead) and "
                    f"move only on strong emotion, at most about 1 in 3")
    for i in range(1, len(shots)):
        if mv[i] and mv[i] == mv[i - 1]:
            errs.append(f"shots {shots[i - 1].get('id')}-{shots[i].get('id')}: the same move ({mv[i]}) twice in a row")
        if i >= 2 and mv[i] and mv[i - 1] and mv[i - 2]:
            errs.append(f"shots {shots[i - 2].get('id')}-{shots[i].get('id')}: three moving shots in a row; lock one off")
    return errs


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    sl = json.loads((Path(argv[0]) / "shotlist.json").read_text())
    errs = problems(sl)
    mv = [m for _, m in _groups([s for s in sl.get("shots") or [] if isinstance(s, dict)])]
    print(f"moving set-ups (film-script shots): {sum(1 for m in mv if m)}/{len(mv)}")
    print("\n".join(errs) or "ok")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
