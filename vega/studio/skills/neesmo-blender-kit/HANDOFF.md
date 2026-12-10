# Handoff: add the Blender video style to neesmo

You are adding an approved video style to neesmo. Everything is in this folder (`blender-video-kit`).
Read this note, then `RECIPE.md`, then `README.md`.

## What this is, and what it is not
- **It is a rendering style:** how a video looks and how it is built in Blender. It is a new choice of
  style for neesmo's videos, next to whatever neesmo already renders with.
- **It is not a writing style.** neesmo keeps writing its stories, scripts, captions and titles exactly as
  it does now. This style only takes over once the story is decided: it turns that story into the
  Blender video.
- **Adapt it to neesmo as it is today.** Fit it into neesmo's existing pipeline, settings, file layout,
  queue and posting flow rather than bolting the kit on beside them. Keep the kit's scripts and rules;
  change how they are called so they feel native to neesmo.

## What was approved
- **The look:** `reference/street.mp4`, a city street built up on camera in 8 stages (Blockout, Detail,
  Color, Texture, Materials, Sky, Sun, Air), ending on an old gold sun (energy 9, colour 1.0/0.66/0.36),
  strong saturated paint (CONSTANT colour ramps, never pastel), matte surfaces, a sky that lights
  nothing, light haze near the ground. Every rule that made it work is in `RECIPE.md`, each one a mistake
  the user rejected. Do not relax them.
- **A story clip in that look:** `reference/guardian.mp4` (5 s, `scenes/guardian.py`): a temple lion made
  from a character sheet, rigged in the script, roars in a courtyard built in code, with a Sculta stone
  lantern and Poly Haven plants. Final videos are story clips like this; the build videos (street, and
  the user's pagoda reference `assets/reference_pagoda.mp4`) show the method.

## The whole style, in tools
| Part | Tool | Command |
|---|---|---|
| Architecture, sets, materials, light | Blender in Python (bpy), by `RECIPE.md` | scene scripts in `scenes/` |
| Hard-surface props (lanterns, furniture, machines, carved stone) | **Sculta** (prop creator) | `kit.py prop <name>` |
| Plants, rocks, trees, organic things | **every library: the server's own and Poly Haven** | `kit.py asset find/get` |
| Creatures and characters | ChatGPT character sheet → Hunyuan3D (free) | `kit.py model <name>` |
| Checking stills against the user's target image | **critic step** (blender-critic subagent) | `kit.py critic` |
| Rendering, video, checking | Blender Eevee, H.264, contact sheet | `kit.py stills/render/sheet` |

- **Sculta** (github.com/wrong-nebula/sculta): write `props/<name>.sculta` in its short language
  (`kit.py prop --spec`), run `kit.py prop <name>`, look at the preview PNG, import
  `assets/props/<name>.glb` and give it the scene's materials in Blender. It needs Node; it installs
  itself (pinned 0.4.6) on first use. A prop is ~1.5 KB of Sculta instead of a long bpy script.
- **Assets: use all the libraries, Poly Haven included.** Search every model library the server has and
  Poly Haven together and take the best fit, wherever it is; one library may lack what another has.
  `kit.py asset find <word>` searches the folders in `ASSET_LIBRARIES` and Poly Haven at once. If a
  library is an online service rather than a folder, search it the way neesmo already does and save what
  you take into a folder under `ASSET_LIBRARIES`. Check the licence of anything that is not Poly Haven
  or the user's own. Place assets as collection instances (stored once).
- **Creatures:** `kit.py model <name> --sheet <png> --box front=... --box left=... --box back=...` →
  `assets/<name>.blend`. Rig in the scene script (see `scenes/guardian.py`), animate **blocking first**
  (`--blocking` renders the key poses stepped in grey), look, then spline. Without a Hugging Face login
  the face must stay within ~30 degrees of a side view (three-quarter profile).
- **Critic step** (`CRITIC.md`, the idea from github.com/achimala/dream-loop, kept small): when the user
  gives a target image of the shot (they make it with ChatGPT), `kit.py critic <still> --target <image>
  --round N` makes a side by side and a numbers file, and the `blender-critic` subagent (cheap model, read
  only) lists up to 5 changes. At most 3 rounds, then the stills go to the user. Do not install
  dream-loop itself: its full loop starts fresh builder agents every round and costs far more tokens.
- **Rigging, later:** UniRig (github.com/VAST-AI-Research/UniRig, MIT) rigs any creature automatically
  (skeleton and weights), replacing the hand-placed bones. It needs an NVIDIA GPU (CUDA), and its free
  Hugging Face page was broken when checked. If this server has an NVIDIA GPU, try it (or its successor
  SkinTokens) on the lion and compare with the kit's rig; otherwise keep the kit's rigging.
- **No subscriptions.** The user pays for ChatGPT (it draws the character sheets) and wants nothing else
  paid. Ask before anything that costs money.

## Automate it
Anything that can be automated becomes a Python script, not steps an agent repeats by hand: setting up,
building props, fetching assets, making creatures, rendering stills, rendering, contact sheets, checks.
The kit already does most of this (`kit.py`); extend it the same way for whatever neesmo needs (for
example, a script that turns a neesmo story into a scene's arguments, or one that renders the stills for
approval). Agents write the scene, the props and the story beats; scripts do the rest.

## When the user picks this style in neesmo
Ask them for their Hugging Face login, so Hunyuan3D paints creatures itself (faces included) instead of
the weaker projected paint. Say plainly: it is a free Hugging Face account (no subscription), about one
textured creature a day. They create the account and a **Read** access token themselves (huggingface.co,
Settings, Access Tokens) and save it in `.env` as `HF_TOKEN=...` on the server. Never ask them to paste
the token in chat, never repeat it, never commit `.env`. If they say no, the style still works.

## How the user works
- **Stills before renders.** Run the critic step if there is a target image, then show draft stills of
  the key moments; render the full video only
  after they say yes to the stills. When a look is in question, give them options to choose between.
- **Approval before posting.** For neesmo's first 7 days, neesmo asks the user to approve each short
  before it is posted. Keep that for shorts made in this style.
- Look at your own frames (contact sheet) before calling anything done.

## Set it up
One command does all of the steps below (run it from where the kit will stay):

    python3 setup_server.py --neesmo /path/to/neesmo --libraries /models/a:/models/b --test

It stops and says what is missing if a tool is not installed. The manual steps, for reference:
1. Blender 5.x (`blender` on PATH, or `BLENDER=`), Python 3.11+, git, Node. `python3 kit.py doctor`
   checks. On Linux the macOS fonts in the scenes are missing: use Noto fonts (Noto Sans CJK for the
   kanji signs) or text falls back to Blender's font.
2. Put the kit somewhere stable (e.g. `~/blender-video-kit`), then `cp .env.example .env` and set
   `ASSET_LIBRARIES` to the server's model folders (`HF_TOKEN` comes from the user, above).
3. `python3 kit.py install-skills --project /path/to/neesmo`: the Blender skills go into
   `neesmo/.claude/blender-skills/` and the subagents into `neesmo/.claude/agents/` (`blender-video.md`,
   and `blender-critic.md` for the critic step; only blender-video reads the skills). It records the kit's path, so run it from where the kit stays.
4. Prove it: `python3 kit.py prop stone_lantern`, `python3 kit.py stills street --frames 10,118,236`,
   `python3 kit.py render guardian --sheet`, and compare with `reference/`.
