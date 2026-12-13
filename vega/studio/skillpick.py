"""Pick the producer's skills for this video from what the script asks for (no tokens, plain text matching).

Reads film_script.md (or shotlist.json / script.json), style.json and the skills linked for the producer, and
ranks every skill by how much of the script needs it: which words hit, in which shots. The picks become
required: the audit sends the producer back if a picked skill was not really used.

  python3 -m studio.skillpick videos/<NNN> [--skills-dir .claude/skills]   # prints the plan, writes skills_plan.json/.md
"""
import json
import re
import sys
from pathlib import Path

# skill -> (what it is for, words in a script that call for it). Skills not listed here are matched on the
# words of their own SKILL.md description, with a lower weight.
CATALOG = {
    "neesmo-3d": ("real 3D footage look: sets, objects, creatures, real light", r"real|photoreal|3d|footage|forest|"
                  r"road|vehicle|creature|house|room|object|machine|engine|lock|close-up|macro|wide|set|terrain"),
    "threejs-fundamentals": ("scene, camera, fog, renderer, tone mapping", r"camera|dolly|lens|fog|mist|haze|"
                             r"rotation|orbit|zoom|focus|depth|atmospher"),
    "threejs-lighting": ("motivated light, shadows, HDRI, volumetric rays, flashes", r"light|shadow|dark|sun|"
                         r"daylight|overcast|moon|lamp|torch|flash|muzzle|ray|volumetric|glow|silhouette|night|dusk"),
    "threejs-materials": ("PBR surfaces: wet, rust, skin, metal, glass", r"wet|rust|metal|skin|glass|moss|wood|"
                          r"leather|fabric|canvas|cloth|stone|asphalt|specular|reflect|shiny|rough|fung|mud"),
    "threejs-textures": ("scanned wear maps, decals, dirt, blood on lens", r"texture|moss|bark|crack|dirt|stain|"
                         r"weathered|worn|decal|blood|rust|asphalt|grime|scratch"),
    "threejs-geometry": ("forests, instancing, terrain, debris, roots", r"tree|forest|leaves|roots|branch|grass|"
                         r"weed|debris|crowd|rock|terrain|instanc|particle|puddle|vegetation"),
    "threejs-animation": ("characters and creatures that move: walk, turn, lunge", r"walk|step|turn|move|lunge|"
                          r"jerk|tilt|crouch|run|breath|head|hand|finger|struggl|fall|character|man|woman|creature"),
    "threejs-shaders": ("custom effects: fog layers, spores, drops, grain, heat", r"fog|spore|particle|drop|"
                        r"droplet|filament|grain|heat|water|rain|dust|smoke|fire|distort|noise"),
    "threejs-postprocessing": ("bloom, depth of field, grade, grain, flash frames", r"bloom|out of focus|"
                               r"depth of field|bokeh|grain|grad|palette|colou?r|flash|blur|vignette|contrast|desatur"),
    "ffmpeg-captions-subtitles": ("captions and on-screen dialogue", r"dialogue|caption|subtitle|says|whisper|"
                                  r"voice|\(O\.S\.|\"[^\"]{2,}\"|text on screen|title card"),
    "ffmpeg": ("the final mix: picture, sound, captions, cuts", r"cut|sound|audio|music|silence|mix|black|frames"),
    "bang-motion": ("kinetic typography, titles, promo openers", r"kinetic|typograph|title sequence|logo|promo|"
                    r"opener|lower third|text animation"),
    "huashu-art-motion": ("illustrated / art-style animation, explainer grammars", r"illustrat|painted|art style|"
                          r"animated diagram|2d|cartoon|motion graphic"),
    "claude-drawing-skill": ("hand-drawn: chalk, papercut, flat", r"chalk|hand-drawn|papercut|sketch|doodle|flat"),
    "vox-explainer-skill": ("maps, archive collage, data, diagrams", r"map|archive|collage|chart|data|diagram|"
                            r"timeline|newspaper|document"),
    "seedance-2-5-prompter": ("reference-driven AI video prompt (Blender blockout, anchors)", r"seedance|blockout|"
                              r"reference video|camera path|ai video|character sheet"),
    "neesmo-blocky-3d": ("blocky 3D toy style (the reels look), preferred for any 3D animation",
                         r"3d|three\.?js|animat|blocky|toy|low.?poly|reel|character|prop|cartoon|room|city|park|kid|dog|cat"),
    "neesmo-cel-cartoon": ("cartoon style: old hand-inked cel, preferred for stories about characters",
                           r"cartoon|cel|story|fable|legend|folk ?tale|tale|character|bishop|king|villain|hero|mice|mouse"),
    "sound-effects": ("designed sound effects on the impact frames", r"sfx|sound effect|whoosh|thud|splash|clang|squeak|"
                      r"impact|hit|crash|footstep|door|explosion"),
    "neesmo-music": ("original music cue: sampled instruments, CPU only", r"music|score|soundtrack|melody|"
                     r"orchestra|drums|silence|build|swell|theme"),
    "lemo-opuscar": ("a short film made in code in a set film style", r"film style|short film|noir|anime|"
                     r"stop-motion|claymation|vhs|retro film"),
    "nano-banana-pro": ("AI stills: character sheets, anchor frames, key art", r"still|anchor|character sheet|"
                        r"key art|portrait|reference image|thumbnail"),
    "video-editing": ("cutting and structuring real footage", r"footage|interview|talking head|b-roll|cutaway"),
    "short-editing": ("editing real clips into a short", r"clip|montage|b-roll|stock footage|edit"),
    "clips": ("cutting clips from real footage", r"clip|footage|stream|vod"),
    "voicestudio": ("spoken voice and character voices", r"voice-?over|narrat|speak|voice acting"),
    "moneyprinterturbo-video": ("stock-footage videos", r"stock footage|stock video"),
}
ALWAYS = ["neesmo-viral-rules", "neesmo-director"]
# 3D animation defaults to the blocky toy style; the photoreal engine only when the script asks for realism.
PHOTOREAL = re.compile(r"photo.?real|realistic|real footage|live.?action|hyper.?real|documentary|cinematic realism", re.I)   # the look and the shot grammar, every video
STOP = set("the a an and or of to in on for with from by is are be as at it its this that use when video videos "
           "make making create using into your you any all can not no more".split())


def _shots(text: str) -> list[tuple[str, str]]:
    """(shot id, block) pairs from a film script; the whole text as one block if it has no SHOT headings."""
    try:
        from .filmscript import parse
    except ImportError:
        from filmscript import parse
    fs = parse(text)
    return [(s["id"], s["title"] + "\n" + s["text"]) for s in fs["shots"]] or [("all", text)]


def _source(vdir: Path) -> tuple[str, list[tuple[str, str]]]:
    f = vdir / "film_script.md"
    if f.exists():
        text = f.read_text(errors="replace")
        return "film_script.md", _shots(text) + [("notes", text[text.upper().rfind("EXECUTION NOTES"):])
                                                 if "EXECUTION NOTES" in text.upper() else ("notes", "")]
    for name in ("shotlist.json", "script.json"):
        try:
            j = json.loads((vdir / name).read_text())
        except (OSError, ValueError):
            continue
        rows = j.get("shots") or j.get("beats") or []
        if rows:
            return name, [(str(r.get("id") or i + 1), json.dumps(r, ensure_ascii=False)) for i, r in enumerate(rows)
                          if isinstance(r, dict)]
        return name, [("all", json.dumps(j, ensure_ascii=False))]
    return "", []


def _desc(d: Path) -> str:
    try:
        m = re.search(r"^description:\s*(.+?)(?=^\w[\w-]*:|\Z|^---)", (d / "SKILL.md").read_text(errors="replace"),
                      re.M | re.S)
        return re.sub(r"\s+", " ", m.group(1)).strip(" |>\"'") if m else ""
    except OSError:
        return ""


def plan(vdir: Path, skills_dir: Path, style: dict) -> dict:
    src, shots = _source(vdir)
    available = sorted(p.name for p in skills_dir.iterdir() if (p / "SKILL.md").exists()) if skills_dir.is_dir() else []
    engine = str(style.get("engine") or "")
    voiceless = str(style.get("voice") or "none").lower() == "none" or (vdir / "draft.json").exists()
    rows = []
    for sk in available:
        if sk in CATALOG:
            why, pat, weight = CATALOG[sk][0], re.compile(CATALOG[sk][1], re.I), 1.0
        else:   # unknown skill: its own description's English words, half weight
            words = [w for w in re.findall(r"[a-z]{4,}", _desc(skills_dir / sk).lower()) if w not in STOP][:25]
            if not words:
                continue
            why, pat, weight = _desc(skills_dir / sk)[:90], re.compile(r"\b(" + "|".join(map(re.escape, words)) + r")", re.I), 0.5
        hits, where = {}, []
        for sid, block in shots:
            found = {m.group(0).lower() for m in pat.finditer(block)}
            if found:
                where.append(sid)
                for w in found:
                    hits[w] = hits.get(w, 0) + 1
        n = len([s for s in shots if s[0] != "notes"]) or 1
        score = round(weight * (len([w for w in where if w != "notes"]) / n * 6 + min(len(hits), 8) / 2), 1)
        rows.append({"skill": sk, "score": score, "for": why, "shots": [w for w in where if w != "notes"][:20],
                     "words": sorted(hits, key=lambda w: -hits[w])[:8]})
    rows.sort(key=lambda r: -r["score"])
    use = list(ALWAYS)
    if engine and engine in available and engine not in use:
        use.append(engine)   # the channel's engine always
    for r in rows:
        sk = r["skill"]
        if sk in use or (voiceless and sk == "voicestudio"):
            continue
        # another engine's skills only win if the script clearly asks for that look
        other_engine = sk in ("bang-motion", "huashu-art-motion", "claude-drawing-skill") and sk != engine
        need = 6 if other_engine else 3
        if r["score"] >= need:
            use.append(sk)
    all_text = " ".join(b for _, b in shots)
    if "neesmo-blocky-3d" in available and engine != "neesmo-3d" and not PHOTOREAL.search(all_text):
        if "neesmo-3d" in use and "neesmo-blocky-3d" not in use:
            use[use.index("neesmo-3d")] = "neesmo-blocky-3d"
        elif "neesmo-3d" in use:
            use.remove("neesmo-3d")
    for r in rows:
        r["use"] = r["skill"] in use
    return {"source": src, "engine": engine, "use": use, "ranked": rows}


def _md(p: dict) -> str:
    out = [f"# Skills plan (from {p['source'] or 'nothing: no script found'})",
           "Use every skill in **use** with the Skill tool before you build the shots it covers; the audit checks.",
           "", "**use:** " + ", ".join(p["use"]), "", "| skill | score | for | shots | words |", "|---|---|---|---|---|"]
    for r in p["ranked"]:
        out.append(f"| {'**' + r['skill'] + '**' if r['use'] else r['skill']} | {r['score']:g} | {r['for']} | "
                   f"{', '.join(r['shots'][:10])} | {', '.join(r['words'][:6])} |")
    return "\n".join(out) + "\n"


def write(vdir: Path, skills_dir: Path, style: dict) -> dict:
    p = plan(vdir, skills_dir, style)
    (vdir / "skills_plan.json").write_text(json.dumps(p, indent=1, ensure_ascii=False))
    (vdir / "skills_plan.md").write_text(_md(p))
    return p


def main(argv: list[str]) -> int:
    sd = Path(".claude/skills")
    if "--skills-dir" in argv:
        i = argv.index("--skills-dir")
        sd = Path(argv[i + 1]) if i + 1 < len(argv) else sd
        del argv[i:i + 2]
    if len(argv) != 1 or not Path(argv[0]).is_dir():
        print(__doc__)
        return 2
    vdir = Path(argv[0])
    style = {}
    for f in (Path("neesmo/style.json"), vdir.parent.parent / "neesmo" / "style.json"):
        try:
            style = json.loads(f.read_text())
            break
        except (OSError, ValueError):
            continue
    print(_md(write(vdir, sd, style)), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
