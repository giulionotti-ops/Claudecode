#!/usr/bin/env python3
"""Refine the creature's paint views (front/back/left/right PNGs) with a free Hugging Face Space (img2img).

python3 tools/hf_texture.py VIEWS_DIR OUT_DIR [--strength 0.3] [--steps 4] [--seed 100] [--prompt "..."]

Needs `gradio_client` (kit.py keeps it in <work>/.venv) and HF_TOKEN in the environment (read-only role is
enough; never printed or written). Uses the public ZeroGPU Space Akjava/flux1-schnell-img2img (Space code MIT,
model FLUX.1-schnell Apache-2.0: free, commercial use allowed). It runs on the Space's free GPU quota: no money.
Low strength (0.2-0.35) keeps the design and only cleans the paint; high strength repaints it.
The views come back the same size. Measured on the lion: 4 views in ~30 s, the design (jade medallion, collar) stays.
Then paint the mesh: blender -b --factory-startup -P tools/project_texture.py -- --mesh creature.blend
  --front OUT/front.png --back OUT/back.png --left OUT/left.png --right OUT/right.png --out creature.blend --head +x
"""
import os, sys, shutil, argparse
from gradio_client import Client, handle_file

SPACE = "Akjava/flux1-schnell-img2img"
ap = argparse.ArgumentParser()
ap.add_argument("views"); ap.add_argument("out")
ap.add_argument("--strength", type=float, default=0.3)
ap.add_argument("--steps", type=int, default=4)
ap.add_argument("--seed", type=int, default=100)
ap.add_argument("--prompt", default="ornate guardian lion statue, dark red lacquer and aged bronze, carved fur, "
                                    "jade medallion, sharp detailed texture, even light")
A = ap.parse_args()
os.makedirs(A.out, exist_ok=True)
tok = os.environ.get("HF_TOKEN") or None
try:
    c = Client(SPACE, token=tok, verbose=False)
except TypeError:
    c = Client(SPACE, hf_token=tok, verbose=False)
for v in ("front", "back", "left", "right"):
    src = os.path.join(A.views, v + ".png")
    try:
        r = c.predict(handle_file(src), A.prompt, A.strength, A.seed, A.steps, api_name="/process_images")
        shutil.copy(r if isinstance(r, str) else r["path"], os.path.join(A.out, v + ".png"))
        print("refined", v)
    except Exception as e:                 # quota used up or Space asleep: keep the original view
        print(f"{v}: Space failed ({str(e)[:120]}), keeping the original view")
        shutil.copy(src, os.path.join(A.out, v + ".png"))
