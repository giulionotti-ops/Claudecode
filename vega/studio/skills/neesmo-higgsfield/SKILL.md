---
name: neesmo-higgsfield
description: Neesmo's cinematic paid-model studio looks (a still, then image-to-video motion). Use when the chosen style id starts with hf-. Works with any paid AI image/video model the owner has (Higgsfield, Kling, Veo, Runway, Sora, Seedance, fal, ...).
---

# Neesmo paid-model studios

18 Neesmo studio looks for paid AI video models. They were tuned on Higgsfield, but any paid image + image-to-video model works. Each look has its own file in `styles/<id>.md`
(the style id without the `hf-` prefix) holding four parts: still image prompt, negative prompt,
animation prompt (Seedance 2.0) and model route.

## How to use a look

1. Open `styles/<id>.md` for the chosen style. If `style.json` has `prompts: neesmo/style-prompt.md` (an `hf-own-` id: the owner's own style), open that file in the agent folder instead; it has the same four sections.
2. Still image: copy the style paragraph as is. Rewrite ONLY the `SUBJECT BLOCK` for each shot
   (who/what, action, place). Keep the `CAMERA BLOCK` wording as the house framing and change it only
   when the shot plan needs a different angle, in the same voice. Never touch the `FINISH BLOCK`.
3. Always send the negative prompt with the still.
4. Follow the model route in order (style-lock model first, then the edit model for the same
   characters across shots, then Seedance 2.0 for motion). The route names the models it was tuned on;
   if the owner has a different service, use its nearest equivalents (any style-lock or reference image
   model, any edit model that keeps characters, any image-to-video model such as Kling, Veo, Runway, Sora).
5. Motion: give the video model (Seedance 2.0 or the owner's own) the finished still plus the animation prompt, with one line on what
   moves in this shot. Keep the SFX line as a sound note for the mix.
6. Keep the same character tag (e.g. `@courier`) across every shot so the edit model keeps them on model.
7. Character sheets: if the owner uploaded any (`inspiration/characters/`, one sheet per character,
   file name = character), use that sheet as the reference image for every shot with that character,
   in the style-lock and edit steps. Match the character to the story by name or description; never
   redesign a character that has a sheet.

## Account

Renders run on the owner's own paid plan, on whichever AI video service they use (Higgsfield, Kling,
Veo, Runway, Sora, fal, ...). Check which one is set up (a CLI, an MCP connector or an API key) and use it.
If none is set up, tell the owner in one line and offer the closest free built-in studio instead
(no silent fallback).

## Cinematic pipeline (owner's rule)

Every cinematic video goes in this order. Never skip step 1.

1. **Storytelling blockout in C++ = the consistency guide.** Grey-box every shot with the `neesmo-3d` C++ blockout engine (`cpp/blk.h`, `python3 -m studio.cppblockout`), never three.js.
   Main goal: consistency, character motion and camera. The same proxy per character in every shot (size, colour,
   silhouette), the real motion paths and timing, the exact angle and move from the shot list (`camera-moves.md`:
   dolly in, crane, pan, zoom, worm's-eye, OTS, POV...). Placeholder props and sets too. Render
   `videos/<id>/draft/blockout.mp4`.
2. **Draft: feed everything.** `python3 -m studio.draftfeed videos/<id>` cuts the blockout clip per shot (the
   control video), each shot's character sheets, the full prompt (camera + fixed cast looks + action + style look) and one
   reference sheet (cast, props, places). Then film it through the owner's AI video plan (the blockout clip as the control/start video where the provider takes one, the sheets as references; AI input roles: blockout = skeleton, script = story, sheets = consistency, style prompt = look).
   Shots longer than one provider clip are filmed in pieces and joined with a short crossfade, so a long shot plays as one clip. Frame = the channel's 9:16 or 16:9 (`style.json` render.aspect, picked in the render settings). Shorts run about 60 s unless the owner asks for another length.
   NO keyframes, ever (owner's rule): the look comes from the owner's character sheets
   (inspiration/characters/) and scene art (inspiration/); only a missing sheet is made (`studio.castsheets`). Never just the clay frame as a start image. Higgsfield drafts are free: always use draft mode there; other providers: their cheapest draft setting. Cut `draft/draft.mp4` and a contact sheet
   `draft/draft_sheet.jpg`.
3. **Owner approval** (agent setting "Approve drafts first", on by default). Yes: go to step 4. Changes: make a
   new draft from the owner's note (step 2 again; step 1 too if the staging changes). Setting off: go straight on,
   quality may drop.
4. **Upscale.** Final shots at full quality on the same route, same seeds, refs and timing as the approved draft.

## Render route

`style.json` → `render` says how this agent films (`python3 -m studio.render show <aid>` prints it):

- `provider`: the owner's AI video plan (Higgsfield, Kling, Veo, Runway...). Their CLI, MCP or API key.

Cinematic studios film ONLY through the AI video plan; there is no local-GPU or rented-GPU route (an old `local`/`runpod` value counts as `provider`).
If the provider's model has no native audio: after the video, add the voice with the agent's chosen voice
(`style.json` voice: edge-tts, clone or ElevenLabs `voice_id`), SFX with the `sound-effects` skill and music with
the `neesmo-music` skill, or ElevenLabs for SFX and music (few credits).
If `render` is missing, ask the owner once (agent settings › Cinematic studio) and draft on the free route meanwhile.
