#!/usr/bin/env bash
# Download the vanilla block textures a scene needs into <dir>/blocks (not stored in this repo).
# Usage: bash get_blocks.sh <episode dir> [extra texture names...]
# Source: Mojang's public bedrock-samples repo. Our own painted blocks come from custom_blocks/.
set -euo pipefail
D="$1/blocks"; shift || true; mkdir -p "$D"
HERE="$(cd "$(dirname "$0")" && pwd)"
URL=https://raw.githubusercontent.com/Mojang/bedrock-samples/main/resource_pack/textures/blocks
NAMES="planks_oak planks_spruce planks_big_oak log_oak log_oak_top log_spruce log_spruce_top log_big_oak log_big_oak_top
 stone cobblestone cobblestone_mossy stonebrick stonebrick_mossy stonebrick_cracked dirt coarse_dirt gravel
 grass_side_carried grass_top leaves_oak_opaque leaves_spruce_opaque leaves_big_oak_opaque
 wool_colored_white wool_colored_red wool_colored_black bookshelf iron_bars lantern torch_on chain1
 chest_front chest_side chest_top barrel_side barrel_top door_spruce_lower door_spruce_upper
 campfire campfire_log campfire_log_lit fire_0 hay_block_side hay_block_top bamboo_stem bamboo_leaf
 spruce_trapdoor dark_oak_trapdoor jungle_trapdoor $*"
for n in $NAMES; do
 [ -s "$D/$n.png" ] && continue
 curl -fsSL -m 30 "$URL/$n.png" -o "$D/$n.png" || { rm -f "$D/$n.png"; echo "missing: $n"; }
done
cp --update=none "$HERE"/custom_blocks/*.png "$D"/
# animated strips (campfire, fire, lit logs): keep the first 16x16 frame as <name>_f.png
python3 -I - "$D" <<'EOF'
import sys,os
from PIL import Image
d=sys.argv[1]
for n in ('campfire','campfire_log_lit','fire_0'):
 p=os.path.join(d,n+'.png')
 if os.path.exists(p):
  im=Image.open(p).convert('RGBA');w=im.width;im.crop((0,0,w,w)).save(os.path.join(d,n+'_f.png'))
EOF
echo "blocks ready in $D"
