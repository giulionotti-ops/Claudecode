"""The film script (film_script.md): check its shape, hand the producer one shot, give the supervisor a checklist.

The owner's bar is a shooting script a VFX team could build from (see
skills/neesmo-director/references/film-script.md). No tokens; plain text parsing.

  python3 -m studio.filmscript check videos/<NNN> [--owner]   # problems or "ok"; writes film_script.json
  python3 -m studio.filmscript shot videos/<NNN> 7             # the full block of SHOT 7 (what the producer builds)
  python3 -m studio.filmscript checklist videos/<NNN>          # every checkable line, per shot (supervisor)
  python3 -m studio.filmscript adopt videos/<NNN> <file.md>    # an owner's own script becomes the video's film script

--owner: the owner wrote it. Only the structure is enforced (shots, times, no gaps); what the owner left out
(lighting on a shot, lens ...) the director adds in shotlist.json, never by rewriting the owner's words.
"""
import json
import re
import sys
from pathlib import Path

DASH = r"\s*[—–-]+\s*"
SHOT = re.compile(rf"^[#\s*]*SHOT\s+(\d+[A-Za-z]?){DASH}(.+?)\s*\(\s*(\d+:\d\d(?:\.\d+)?){DASH}(\d+:\d\d(?:\.\d+)?)\s*\)[\s*]*$",
                  re.M)
SCENE = re.compile(r"^[#\s*]*SCENE\s+(\d+)\b(.*)$", re.M)
NOTES = re.compile(r"^[#\s*]*(VFX|ART DIRECTION|EXECUTION NOTES|PRODUCTION NOTES)\b[^:\n]*$", re.M | re.I)  # a heading, not "VFX: ..." inside a shot
EXIT = re.compile(r"\b(cut|cuts|smash|match cut|hard cut|fade|dissolve|black)\b", re.I)
AT = re.compile(r"(?:at|around|approximately at)\s+(?:approximately\s+)?(\d+:\d\d(?:\.\d+)?)", re.I)
DIALOGUE = re.compile(r"^\*{0,2}([A-Z][A-Z'’ .]+?)(?:\s*\(([^)]*)\))?:\*{0,2}\s*(?:\\)?\s*$|"
                      r"^\*{0,2}([A-Z][A-Z'’ .]+?)(?:\s*\(([^)]*)\))?:\*{0,2}\s*[\"“](.+?)[\"”]\s*$", re.M)
MIN_WORDS = 40


def _sec(t: str) -> float:
    m, s = t.split(":")
    return int(m) * 60 + float(s)


def parse(text: str) -> dict:
    title = next((re.sub(r"[#*]", "", ln).strip() for ln in text.splitlines() if ln.strip()), "")
    title = re.sub(r"^(SHORT FILM|EXPLAINER|FILM)\s*:\s*", "", title, flags=re.I).strip()
    notes_at = min([m.start() for m in NOTES.finditer(text)
                    if not SHOT.match(text, m.start())] or [len(text)])
    heads = [m for m in SHOT.finditer(text) if m.start() < notes_at]
    scenes = [(m.start(), m.group(1), m.group(2).strip(" —–-*#")) for m in SCENE.finditer(text)]
    shots = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else notes_at
        nxt = [s for s, _, _ in scenes if m.end() < s < end]
        block = text[m.end():min(nxt) if nxt else end].strip()
        scene = next((f"{n} {name}".strip() for s, n, name in reversed(scenes) if s < m.start()), "")
        lines = [ln.strip() for ln in block.splitlines()]
        dia = []
        for j, ln in enumerate(lines):
            bare = re.match(r'^\*{0,2}["“](.+?)["”]\*{0,2}$', ln)
            if bare and j and any(x.endswith(":") for x in lines[max(0, j - 2):j] if x):
                dia.append({"who": "VOICE", "how": next(x for x in lines[max(0, j - 2):j] if x.endswith(":")),
                            "line": bare.group(1)})
                continue
            d = DIALOGUE.match(ln)
            if not d:
                continue
            if d.group(5):
                dia.append({"who": d.group(3).strip(), "how": d.group(4) or "", "line": d.group(5)})
            else:
                q = next((x for x in lines[j + 1:j + 3] if x), "")
                if q[:1] in "\"“":
                    dia.append({"who": d.group(1).strip(), "how": d.group(2) or "", "line": q.strip("\"“”")})
        shots.append({"id": m.group(1), "title": m.group(2).strip(), "scene": scene,
                      "start": _sec(m.group(3)), "end": _sec(m.group(4)), "text": block,
                      "words": len(re.findall(r"[A-Za-z']+", block)),
                      "moments": [{"t": _sec(t), "what": _sentence(block, t)} for t in AT.findall(block)],
                      "dialogue": dia,
                      "lighting": bool(re.search(r"\blight|\bshadow|\bdark|\bglow|\bflash", block, re.I)),
                      "camera": bool(re.search(r"\bcamera\b", block, re.I)),
                      "sound": bool(re.search(r"\bsound\b|\(O\.S\.|silent|silence|we hear|noise", block, re.I)),
                      "exit": bool(EXIT.search("\n".join([x for x in block.splitlines() if x.strip()][-4:])))})
    return {"title": title, "shots": shots, "notes": text[notes_at:].strip() if notes_at < len(text) else "",
            "duration": max([s["end"] for s in shots] or [0])}


def _sentence(block: str, t: str) -> str:
    i = block.find(t)
    j = block.find("\n\n", i)
    return re.sub(r"\s+", " ", block[i:j if j > 0 else i + 200]).strip()[:200]


def check(vdir: Path, owner: bool = False) -> list[str]:
    f = vdir / "film_script.md"
    if not f.exists():
        return ["film_script.md is missing: write the film script first (references/film-script.md)"]
    text = f.read_text(errors="replace")
    fs = parse(text)
    shots = fs["shots"]
    errs = []
    if len(shots) < 3:
        errs.append(f"only {len(shots)} shots found; write every shot as '**SHOT <n> — <SIZE> (mm:ss–mm:ss)**'")
    ids = [s["id"] for s in shots]
    if len(set(ids)) != len(ids):
        errs.append(f"shot numbers repeat: {ids}")
    t = 0.0
    for s in shots:
        if s["end"] <= s["start"]:
            errs.append(f"SHOT {s['id']}: ends before it starts")
        if abs(s["start"] - t) > 0.05 and not (owner and s["start"] > t):   # an owner's gap is a hold the director fills
            errs.append(f"SHOT {s['id']}: starts at {s['start']:g} s but the shot before ends at {t:g} s (no gaps, no overlaps)")
        t = s["end"]
        for mo in s["moments"]:
            if not s["start"] - 0.05 <= mo["t"] <= s["end"] + 0.05:
                errs.append(f"SHOT {s['id']}: the moment at {mo['t']:g} s is outside the shot ({s['start']:g}-{s['end']:g} s)")
        if owner:
            continue
        if s["words"] < MIN_WORDS:
            errs.append(f"SHOT {s['id']}: {s['words']} words; build the set, the people, the light ({MIN_WORDS}+ words)")
        for k, what in (("lighting", "a Lighting line"), ("camera", "a Camera movement line"), ("sound", "a Sound line"),
                        ("exit", "an exit line (Cut. / Cut to black ... / Hard cut ...)")):
            if not s[k]:
                errs.append(f"SHOT {s['id']}: needs {what}")
    if not owner:
        head = text[:text.find("SHOT")] if "SHOT" in text else text
        for pat, what in ((r"creative direction", "**Creative direction:**"), (r"premise", "**The premise:**"),
                          (r"most important", "**The most important thing:**")):
            if not re.search(pat, head, re.I):
                errs.append(f"the header needs {what}")
        n = fs["notes"]
        if not n:
            errs.append("the closing '# VFX ARTIST — EXECUTION NOTES' section is missing")
        else:
            for pat, what in ((r"colou?r", "a Colour grading section with a named palette"),
                              (r"\|\s*\d+.*\|", "an Editing rhythm table (| Time | Editing |)"),
                              (r"final creative instruction|directing detail", "**One final creative instruction:**")):
                if not re.search(pat, n, re.I):
                    errs.append(f"execution notes need {what}")
    errs += _vs_shotlist(vdir, shots)
    if not errs:
        (vdir / "film_script.json").write_text(json.dumps(fs, indent=1, ensure_ascii=False))
    return errs


def _vs_shotlist(vdir: Path, shots: list[dict]) -> list[str]:
    """Every film-script cut must be a cut in shotlist.json (the shot list may split a shot, never merge two)."""
    try:
        sl = json.loads((vdir / "shotlist.json").read_text()).get("shots") or []
        starts = [float(x.get("start") or 0) for x in sl if isinstance(x, dict)]
    except (OSError, ValueError, TypeError, AttributeError):
        return []
    miss = [s["id"] for s in shots[1:] if not any(abs(s["start"] - a) <= 0.1 for a in starts)]
    return [f"shotlist.json merges film-script shots: no cut at the start of SHOT {', '.join(miss)} "
            "(one or more shotlist shots per film-script shot, cut where the script cuts)"] if miss else []


def checklist(fs: dict) -> str:
    out = [f"# Checklist: {fs['title']} (score each shot 0-10 in adherence.json)"]
    for s in fs["shots"]:
        out.append(f"\n## SHOT {s['id']} — {s['title']} ({s['start']:g}-{s['end']:g} s)")
        sent = [x.strip(" -*") for x in re.split(r"(?<=[.!?])\s+|\n+", s["text"]) if len(x.split()) >= 3]
        for i, x in enumerate(sent, 1):
            out.append(f"{i}. {x}")
    return "\n".join(out)


def adopt(vdir: Path, src: Path) -> list[str]:
    text = src.read_text(errors="replace")
    (vdir / "film_script.md").write_text(text)
    (vdir / "owner_script.txt").write_text("the owner wrote film_script.md; never rewrite its words\n")
    return check(vdir, owner=True)


def main(argv: list[str]) -> int:
    owner = "--owner" in argv
    argv = [a for a in argv if a != "--owner"]
    if len(argv) < 2 or argv[0] not in ("check", "shot", "checklist", "adopt"):
        print(__doc__)
        return 2
    vdir = Path(argv[1])
    owner = owner or (vdir / "owner_script.txt").exists()
    if argv[0] == "adopt":
        if len(argv) != 3 or not Path(argv[2]).exists():
            print("usage: adopt videos/<NNN> <file.md>")
            return 2
        errs = adopt(vdir, Path(argv[2]))
    elif argv[0] == "check":
        errs = check(vdir, owner)
    else:
        f = vdir / "film_script.md"
        if not f.exists():
            print("film_script.md is missing")
            return 1
        fs = parse(f.read_text(errors="replace"))
        if argv[0] == "checklist":
            print(checklist(fs))
            return 0
        s = next((x for x in fs["shots"] if len(argv) > 2 and x["id"].lower() == argv[2].lower()), None)
        if not s:
            print(f"no SHOT {argv[2] if len(argv) > 2 else '?'}; shots: {', '.join(x['id'] for x in fs['shots'])}")
            return 1
        print(f"SHOT {s['id']} — {s['title']} ({s['start']:g}-{s['end']:g} s), scene {s['scene']}\n\n{s['text']}")
        return 0
    if errs:
        print("FILM SCRIPT NOT OK:\n- " + "\n- ".join(errs))
        return 1
    fs = json.loads((vdir / "film_script.json").read_text())
    print(f"ok: {len(fs['shots'])} shots, {fs['duration']:g} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
