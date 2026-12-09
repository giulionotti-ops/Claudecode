---
name: neesmo-pink-dream
description: "Pink Dream style: dreamy pastel pink photo world (meadow, stream, hills, cumulus clouds, faint rainbow halo) with frosted-glass UI cards and glass keys, a glowing orange sparkle orb, iridescent bubbles, glossy 3D pink stars, mixed type (heavy condensed dark sans, red italic serif in a design-tool selection box, red script payoff, mono pill, white boxed caption) and a hard glitch cut to black with scribble strokes. A HyperFrames composition (HTML + gsap, Apache-2.0, runs locally) over free CC0 photos graded to pink. Use for social media tips, apps and AI, lifestyle, beauty, dreamy 'what if' hooks."
---

# Pink Dream

Vertical 1080x1920, 30 fps, 5 s, no voice. Worked example: `examples/what-if-ai-posted-reels/` ("What if AI posted your reels?"): `index.html` (the scene), `SCRIPT.md` (full beat script), `free_photos/` + `CREDITS.md` (CC0), `assets/` (graded layers built from the photos; tools live in `engine/tools/`), `audio.m4a` (its finished sound), `preview.mp4`, `contact.jpg`. `engine/` is the same composition as a template (`engine/index.html`, header comment lists what to keep and swap) with the generic pink-world assets.

## Look
- World: soft almost-photoreal pastel meadow in coral #E8857F / rose #F2A9A4 / highlight #FFD9D2 with crimson #B8474A gaps; a still stream; low hills fading to peach haze; sky from lilac-white #F4EEF4 to peach-pink #F8C9C0, big cumulus clouds, faint rainbow halo. Bloom and film grain everywhere. Never flat vector.
- Glass UI: frosted cards (white 35-45 %, 28-30 px radius, 1 px white rim, soft pink shadow, backdrop blur), pale-pink glass keys with rose #D9596A letters, a round coral send button.
- Icons: glowing orange orb (#FF7A45 to #FFB08A) with a white 4-point sparkle; iridescent bubbles (clear centre, pink-violet-cyan rim, white dot); chunky glossy magenta 3D stars, lit top-left.
- Motion: expo/back easing, words pop one by one (scale 0.85, 1.04, 1; blur 8 px to 0), constant drift of bubbles and stars, slow camera push.

## Type rules (key to the style)
- Heavy condensed dark sans #2A1E2A (Inter Tight 800, tracking -4.5 %) for most words.
- ONE red italic serif word (Instrument Serif italic, #F0444F) inside a red selection rectangle (3 px outline, 25 % fill, round handle dots on two corners).
- ONE red script payoff word (Kaushan Script / Yellowtail), big, right-aligned, with a small ink-splash bounce.
- Mono (JetBrains Mono) for the pill ("✦ Posting...", with a shimmer sweep), prompt text and reply card; the number in the reply counts up in red italic serif.
- White boxed caption (pure white rect, black sans, four small square handles) for the closing line.
- Fonts bundled in `engine/assets/fonts/` (all OFL). Original text only.

## Timeline grammar (5 s)
1. Hook 0 to 1.7 s: meadow, slow push, orb top-centre; "What if" / "[AI]" in the selection box / "posted your" / "reels" script; the pill; two bubbles drift up.
2. Prompt 1.7 to 3.7 s: camera tilts up into the sky, clouds sweep in from both sides, title blurs away; glass prompt card types the prompt letter by letter with a caret; a cartoon hand taps the glass keys (key sinks 6 px + sparkle ring); send button squashes with a ripple; reply card rises with the big number counting up; pink 3D stars at the edges.
3. Payoff 3.7 to 5.0 s: white boxed caption pops (0.9, 1.05, 1.0); stars and a bubble drift; at 4.4 s 3-frame glitch (RGB split, slice offsets) and smash cut to near-black #141012 with a red glow at the bottom; white and red scribble strokes streak in and a white box shows one word ("and...") that invites the loop.
Swap topic and words; keep the beats, glass cards and type mix.

## Sound
Use the `sound-effects` skill (`../sound-effects/SKILL.md`) for the SFX: airy pad swell + sparkle chime per word, tick when the rect draws, glassy key clicks, send whoosh-pop, rising twinkle on the count-up, glitch crunch then deep sub hit + tape-stop on the cut. Music: a soft dreamy bed made with the music-production skill (kept out of this folder). Master with `engine/tools/master.sh in.wav out.wav` (-16 LUFS, true peak under -1 dBTP). `examples/*/audio.m4a` is the example's finished mix.

## Render steps
HyperFrames is Apache-2.0 and runs locally; no cloud or Pro features. Work in a copy of an example folder (or `engine/`):
1. Photos: free/CC0 only, in `free_photos/` with a `CREDITS.md` (author, licence, source). Needed: a pink-ish sky, three cloud photos, a meadow lane, a grass/pampas close-up.
2. Build the graded layers: `python3 -I <skill>/engine/tools/build_assets_free.py` (run in the video folder; reads `free_photos/`, writes `assets/`). For the same photos you can skip this and keep the shipped `assets/`.
3. Edit `index.html` (words, timings). Check it: `DO_NOT_TRACK=1 npx --yes hyperframes@0.10.25 check`.
4. Render silent: `bash <skill>/engine/tools/render_free.sh` (`--quality looks --crf 14`; for a quick test use `--quality draft`). Needs a Chromium; `npx` fetches hyperframes on first run.
5. Glitch cut: `python3 -I <skill>/engine/tools/post_free.py` (reads `silent_free.mp4`, writes `pink_dream_free_video.mp4` with the 3 glitch frames at 132-134), then mux the audio with ffmpeg.
Keep the folder layout so `assets/` and `free_photos/` sit next to `index.html`.

## Rules
- Every topic gets its own words, prompt and numbers; no copies of existing apps' UI or branding (the Instagram-style chrome is not part of this style).
- Keep it rich: layered grass depth (blurred foreground, mid detail, hazy hills), real cloud volume, glow, grain.
