---
name: neesmo-higgsfield
description: Neesmo's cinematic paid-model studio looks (a still, then image-to-video motion). Use when the chosen style id starts with hf-. Works with any paid AI image/video model the owner has (Higgsfield, Kling, Veo, Runway, Sora, Seedance, fal, ...).
---

# Neesmo paid-model studios

20 Neesmo studio looks for paid AI video models. They were tuned on Higgsfield, but any paid image + image-to-video model works. Each look has its own file in `styles/<id>.md`
(the style id without the `hf-` prefix) holding four parts: still image prompt, negative prompt,
animation prompt (Seedance 2.0) and model route.

## How to use a look

1. Open `styles/<id>.md` for the chosen style.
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

## Account

Renders run on the owner's own paid plan, on whichever AI video service they use (Higgsfield, Kling,
Veo, Runway, Sora, fal, ...). Check which one is set up (a CLI, an MCP connector or an API key) and use it.
If none is set up, tell the owner in one line and offer the closest free built-in studio instead
(no silent fallback).
