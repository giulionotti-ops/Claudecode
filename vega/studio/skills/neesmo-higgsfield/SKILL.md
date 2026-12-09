---
name: neesmo-higgsfield
description: Neesmo's cinematic studio looks rendered in Higgsfield (stills, then Seedance 2.0 motion). Use when the chosen style id starts with hf-. Needs the owner's own Higgsfield account.
---

# Neesmo Higgsfield studios

20 Neesmo studio looks made for Higgsfield. Each look has its own file in `styles/<id>.md`
(the style id without the `hf-` prefix) holding four parts: still image prompt, negative prompt,
animation prompt (Seedance 2.0) and model route.

## How to use a look

1. Open `styles/<id>.md` for the chosen style.
2. Still image: copy the style paragraph as is. Rewrite ONLY the `SUBJECT BLOCK` for each shot
   (who/what, action, place). Keep the `CAMERA BLOCK` wording as the house framing and change it only
   when the shot plan needs a different angle, in the same voice. Never touch the `FINISH BLOCK`.
3. Always send the negative prompt with the still.
4. Follow the model route in order (style-lock model first, then the edit model for the same
   characters across shots, then Seedance 2.0 for motion).
5. Motion: give Seedance 2.0 the finished still plus the animation prompt, with one line on what
   moves in this shot. Keep the SFX line as a sound note for the mix.
6. Keep the same character tag (e.g. `@courier`) across every shot so the edit model keeps them on model.

## Account

Renders run on the owner's own Higgsfield plan. If no Higgsfield access is set up, tell the owner
in one line and offer the closest free built-in studio instead (no silent fallback).
