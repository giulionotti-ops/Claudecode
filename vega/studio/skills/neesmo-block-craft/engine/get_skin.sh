#!/usr/bin/env bash
# Fetch reference skins (64x64 PNG) from open sources into <out dir>/ref_skins.
#   bash get_skin.sh <out dir> name <player name> [more names...]   # any player's current skin (Mojang API)
#   bash get_skin.sh <out dir> mineskin <count>                     # latest public uploads from MineSkin's gallery API
#   bash get_skin.sh <out dir> texture <texture hash> [...]         # a skin by its textures.minecraft.net hash
# Sites with a human check (laby.net, NameMC, the Skindex, Planet Minecraft, NovaSkin) are not scraped:
# the owner browses those and passes player names, or drops the PNGs in.
set -euo pipefail
OUT="$1/ref_skins"; MODE="$2"; shift 2; mkdir -p "$OUT"
tex(){ curl -fsSL -m 30 "https://textures.minecraft.net/texture/$1" -o "$OUT/$2.png" && echo "saved $OUT/$2.png"; }
case "$MODE" in
 name)
  for n in "$@"; do
   id=$(curl -fsSL -m 20 "https://api.mojang.com/users/profiles/minecraft/$n" | python3 -I -c "import json,sys;print(json.load(sys.stdin)['id'])") || { echo "no player: $n"; continue; }
   h=$(curl -fsSL -m 20 "https://sessionserver.mojang.com/session/minecraft/profile/$id" | python3 -I -c "
import json,sys,base64
p=json.load(sys.stdin)['properties'][0]['value'];t=json.loads(base64.b64decode(p))['textures']['SKIN']['url'];print(t.rsplit('/',1)[1])")
   tex "$h" "$n"
  done;;
 mineskin)
  curl -fsSL -m 20 "https://api.mineskin.org/v2/skins?size=${1:-12}" | python3 -I -c "
import json,sys
for s in json.load(sys.stdin)['skins']:print(s['texture'],s['shortId'])" | while read h id; do tex "$h" "mineskin_$id"; done;;
 texture)
  for h in "$@"; do tex "$h" "tex_${h:0:10}"; done;;
 *) echo "mode: name | mineskin | texture"; exit 1;;
esac
