"""All the Pinterest searches for one video in one command. The director decides WHAT needs a reference
(judgment) and writes it in videos/NNN/refs_wanted.json; this script does the searching (no judgment).

refs_wanted.json: ["abandoned cabin interior", {"thing": "moss-covered house", "style": "dark fantasy painting"}, ...]
python3 -m studio.refplan videos/NNN [--style "post-apocalyptic illustration"] [--n 12]
Each thing gets two searches: "<thing>" and "<thing> <style>". Already fetched ones are skipped.
Writes refs_plan.md (thing -> sheet paths) for the director and producer.
"""
import json
import sys
from pathlib import Path

from . import pinterest


def wanted(vdir: Path) -> list[dict]:
    try:
        raw = json.loads((vdir / "refs_wanted.json").read_text())
    except (OSError, ValueError):
        return []
    out = []
    for x in raw if isinstance(raw, list) else []:
        if isinstance(x, str) and x.strip():
            out.append({"thing": x.strip()})
        elif isinstance(x, dict) and (x.get("thing") or "").strip():
            out.append({"thing": x["thing"].strip(), "style": (x.get("style") or "").strip()})
    return out


def queries(item: dict, style: str) -> list[str]:
    st = item.get("style") or style
    qs = [item["thing"]]   # the script's own words first (a named city or object as it really looks)
    if st:
        qs.append(f"{item['thing']} {st}")
    return qs


def run(vdir: Path, style: str = "", n: int = 12) -> dict:
    vdir = Path(vdir)
    items = wanted(vdir)
    if not pinterest.connected():
        return {"ok": False, "error": "Pinterest is not connected", "items": len(items)}
    rows, fetched, failed = [], 0, []
    for it in items:
        sheets = []
        for q in queries(it, style):
            d = vdir / "refs" / f"pinterest-{pinterest._slug(q)}"
            if (d / "sheet.jpg").exists():
                sheets.append(str((d / "sheet.jpg").relative_to(vdir)))
                continue
            r = pinterest.refs(vdir, q, n)
            if r.get("ok"):
                fetched += 1
                sheets.append(str(Path(r["sheet"]).relative_to(vdir)))
            else:
                failed.append(f"{q}: {r.get('error')}")
        rows.append(f"- {it['thing']}: " + (", ".join(sheets) or "nothing found (try artrefs)"))
    (vdir / "refs_plan.md").write_text("# Pinterest references per scene and prop (reference only, never copy)\n"
                                       + "\n".join(rows) + "\n")
    return {"ok": True, "items": len(items), "fetched": fetched, "failed": failed}


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    style, n = "", 12
    if "--style" in argv:
        i = argv.index("--style")
        style = argv[i + 1]
        del argv[i:i + 2]
    if "--n" in argv:
        i = argv.index("--n")
        n = int(argv[i + 1])
        del argv[i:i + 2]
    r = run(Path(argv[0]), style, n)
    print(json.dumps(r, ensure_ascii=False))
    if r.get("ok"):
        print((Path(argv[0]) / "refs_plan.md").read_text())
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
