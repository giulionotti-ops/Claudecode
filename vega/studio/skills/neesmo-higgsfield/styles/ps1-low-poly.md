# Low-Poly PS1

### Still image prompt

Real-time 3D graphics rendered on late-1990s home console hardware and captured from a CRT. Geometry: extremely low polygon count, roughly 300 to 800 triangles for a full character, faceted silhouettes with visible flat-shaded facets, hands modelled as solid mitten blocks with no fingers, faces built from fewer than 100 triangles with the features painted into the texture rather than modelled. Textures are 64x64 or 128x128 pixel maps, heavily dithered, with obvious affine texture warping that makes surfaces swim and skew as they angle away from the camera - no perspective-correct texture mapping. Vertex snapping causes geometry to jitter onto a coarse pixel grid. Lighting is baked entirely into vertex colours: no dynamic lights, no shadows, no specular. Fog is a hard distance cutoff, with geometry beyond a fixed range fading to a flat colour and popping in and out. Palette: murky and low-bit, dark greens and browns with dithered gradients. 

SUBJECT BLOCK / ONLY EDIT SUBJECT: @courier — a lone courier in a long coat, satchel strapped diagonally across the chest, standing at the edge of a rooftop parapet, wind pulling the coat out to one side. 

CAMERA BLOCK / LOCKED CAMERA: Fixed low camera, 4:3 aspect, no camera movement at all, subject at mid-distance, tank-control framing with the environment boxing the shot. 

FINISH BLOCK / LOCKED FINISH: 320x240 internal resolution upscaled, visible scanlines, CRT phosphor bloom, slight barrel distortion, interlace shimmer, composite colour bleed.

### Negative prompt

NEGATIVE: smooth geometry, high poly count, dynamic shadows, specular highlights, modern anti-aliasing, high resolution textures, ray tracing, clean edges

### Animation prompt (Seedance 2.0)

Locked fixed camera with no move whatsoever. Character animation at roughly 12 to 15fps with visible pose snapping and no easing. Vertex jitter constant on every surface. The fog boundary pops geometry in and out as the figure moves. SFX: compressed 8-bit foley, looping ambient track.

### Model route

Seedream 5 or GPT Image 2 -> Nano Banana Pro for edits -> Seedance 2.0 with pose snapping requested
