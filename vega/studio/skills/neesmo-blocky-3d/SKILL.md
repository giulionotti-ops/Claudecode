---
name: neesmo-blocky-3d
description: "Blocky 3D style (soft toy cartoon in Three.js): rounded-box people with big canvas faces, bright flat colours, one-word pop captions, punch-in cuts. The style of the Instagram reels. The PREFERRED style for any 3D animation (characters, props, scenes) unless the brief asks for photoreal footage (then neesmo-3d). Includes the full reel engine, a kit of characters/creatures/props and a design-sheet tool, so new cast and props come out at the same detail level. Use for '3d', '3d animation', 'blocky', 'toy', 'low poly', 'reel in 3d'."
---

# Blocky 3D style (the Instagram reels look)

Slug `blocky-3d`. Read `STYLE.md` in full before building anything. Everything is drawn by code
(Three.js boxes + canvas textures); no AI images, no stock, no models from the web.

**Preferred for 3D animation.** When a video, short or reel should be 3D, offer this style first.
Use `neesmo-3d` (photoreal, PBR, HDRI) only when the brief says realistic / real footage / photoreal.

## Files
| Path | What |
|---|---|
| `STYLE.md` | the invariants: look, proportions, palette, captions, motion, camera, sound, gotchas |
| `style.json` | style card |
| `demo/engine/kit.js` | base kit: `box` (rounded toy bevel), `mat`, `person()` rig + 7 faces, sofa, tree, coin, phone, card, badge, calendar, city texture, `lights()` |
| `demo/engine/kit_more.js` | more cast and props in the same look: `kid`, `elder`, `critter` (dog/cat/fox… with `walk`/`sit`), table, chair, lamp, crate, cup, plant, bed, door, car, house, sign. Rules for new builders at the top |
| `demo/engine/scenes.js` | 21 ready scene types (city, room, park, phone, screen, end, desk, shop, street, …) |
| `demo/engine/overlay.js` | pop captions, badges, end card, note (top bar only if `brand.adLabel` is set) |
| `demo/engine/main.js` | loads `episodes/<ep>/script.json`, word-cued timeline, cuts, flash, punch-in |
| `demo/engine/sheet.js` | design sheet (cast 3/4, lead's faces, props, palette) |
| `demo/tools/` | `render.mjs` (mp4 / `--preview` contact sheet), `still.mjs`, `sheet.mjs`, `mix.py` (synth music + sfx, −14 LUFS), `voice.py` (ElevenLabs, optional), `make.sh`, `serve.mjs` |
| `demo/episodes/demo-lost-key/` | a neutral 4-scene example script |
| `examples/` | design sheet, contact sheet, style frame |

First use: `cd demo && npm ci` (three 0.170 + Baloo/Nunito fonts). Playwright Chromium is preinstalled.

## Workflow (wait for the user's yes at each step unless told to auto-approve)
1. **Script.** `episodes/<ep>/script.json`: one line = one sentence; a line with `scene` starts a shot.
   Cue times are words (`"@key"`, `"@key#2"`, `"@key+0.3"`). See the reels README rules in STYLE.md §11.
2. **Cast + props sheet.** New original cast every project (never real people, never other IPs).
   Write `episodes/<ep>/sheet.js` exporting `SHEET = {title, cast:[{name, make}], props:[{name, make}], palette}`
   using `kit.js` / `kit_more.js` (or new builders that follow the rules in `kit_more.js`), then
   `node tools/sheet.mjs episodes/<ep>/out/sheet.png --sheet episodes/<ep>/sheet.js`. Show it.
   Design the story's own cast AND its own scenes (backgrounds) too: put story builders and scene
   types in `episodes/<ep>/cast.js` (export `SCENES`) and set `"module": "cast.js"` in script.json.
   If the user names a copyrighted character, make an original one in the same genre/mood instead.
   Example: `episodes/survivor-ruins/` (survivor, spore-infected, ruined street).
   Full 10 s example: `episodes/everrot-day412/` (three story scenes, a lead with his own faces, an
   infected variant, end title in `overlay2d`, minor `chords`/`bpm` for a darker bed, hand timing in
   `timeline.json` because it has no voice). Preview: `examples/everrot_day412.mp4`, `examples/everrot_contact_sheet.jpg`.
   Style preview (same picture as neesmo.eu and the app's style picker): `examples/blocky-3d-preview.webp`.
3. **New scene types** go in `scenes.js` (`make(p, ctx) → {scene, camera, update(t), overlay2d?}`) and the `SCENES` map.
4. **Contact sheet.** `node tools/render.mjs <ep> --preview` → `build/preview.jpg`. Show it.
5. **Voice** (the owner chooses with or without voice in setup): the owner's pick in `neesmo/style.json` decides: `"voice": "elevenlabs"` = their ElevenLabs voice (`voice_id`, `/with-timestamps` endpoint for word timings), `"clone"` or a stock voice = Voice Studio (the `voicestudio` skill; `clone` speaks with the owner's cloned voice from `voice_ref`), `"none"` = no voiceover. With voice, write the word
   timings to `build/timeline.json`. Without voice, hand-time the episode in its own `timeline.json` (see the
   everrot example) and let music and sound carry it.
6. **Render + mix.** `bash tools/make.sh <ep>` (or `render.mjs <ep>` then `mix.py`). Sound effects can also be
   designed with the `sound-effects` skill.
7. **Deliver** the mp4 (and post text if it is a reel).
