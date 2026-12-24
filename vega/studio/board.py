"""Board posts by script (dated, signed, one line each). Roles call this instead of editing board.md by hand.

python3 -m studio.board post <role> "@producer 012: ..."      (aid from $NEESMO_CHANNEL, or --aid <aid>)
python3 -m studio.board verdict <aid> videos/NNN              (one line per supervisor issue, to that role)
"""
import os
import sys
from pathlib import Path

from . import channel, state


def post(aid: str, who: str, text: str) -> None:
    for ln in [x.strip() for x in text.splitlines() if x.strip()]:
        channel.board_post(aid, who, ln.lstrip("- "))


def verdict(aid: str, vdir: Path) -> int:
    """The supervisor's verdict.json issues -> board lines addressed to each role. Returns lines posted."""
    v = channel.read_json(vdir / "verdict.json", {})
    n = 0
    for it in v.get("issues") or []:
        role, fix = (it.get("role") or "producer").strip("@ "), (it.get("fix") or "").strip()
        if fix:
            channel.board_post(aid, "supervisor", f"@{role} {vdir.name}: {fix}")
            n += 1
    return n


def main(argv: list[str]) -> int:
    aid = os.environ.get("NEESMO_CHANNEL", "")
    if "--aid" in argv:
        i = argv.index("--aid")
        aid = argv[i + 1]
        del argv[i:i + 2]
    if len(argv) >= 3 and argv[0] == "post" and aid:
        post(aid, argv[1], " ".join(argv[2:]))
        return 0
    if len(argv) == 3 and argv[0] == "verdict":
        print(verdict(argv[1], state.channel_dir(argv[1]) / argv[2]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
