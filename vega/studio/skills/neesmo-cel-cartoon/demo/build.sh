#!/usr/bin/env bash
# Rebuild the demo: design sheet, contact sheet, frames, SFX, final mp4.
# Needs: python3 (numpy scipy pillow), librsvg, ffmpeg, the sound-effects skill.
set -euo pipefail
cd "$(dirname "$0")"
SFX="${SFX_SKILL:-$(dirname "$0")/../../sound-effects}/scripts/sfx.py"
python3 sheet.py
python3 render.py contact
python3 render.py all
python3 "$SFX" render sfx/project.json --output sfx/render --no-page
python3 mix.py
ffmpeg -loglevel error -y -i out/mouse_tower_silent.mp4 -i out/sfx_bed.wav -c:v copy -c:a aac -b:a 192k -shortest out/mouse_tower.mp4
ffmpeg -loglevel error -y -i out/mouse_tower.mp4 -c:v libx264 -crf 24 -preset slow -c:a copy out/mouse_tower_web.mp4
echo out/mouse_tower.mp4
