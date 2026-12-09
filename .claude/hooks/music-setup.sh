#!/usr/bin/env bash
# One-shot setup for the music-production skill (lite banks, ~4 GB, several minutes).
# Run by hand when a session needs music: bash .claude/hooks/music-setup.sh
set -e
S="$(cd "$(dirname "$0")/.." && pwd)/skill-library/music-production"
M="$HOME/.music-skill"
apt-get install -y fluidsynth libarchive-tools ffmpeg >/dev/null
[ -x "$M/venv/bin/python" ] || python3 -m venv "$M/venv"
"$M/venv/bin/pip" install -q -r "$S/requirements.txt"
"$M/venv/bin/python" "$S/scripts/bootstrap.py" --system --runtime "$M/.runtime" --config "$M/local-config.json"
"$M/venv/bin/python" "$S/scripts/fetch_soundbanks.py" --tier lite --config "$M/local-config.json" --runtime "$M/.runtime" --output "$M/local-config.studio.json"
