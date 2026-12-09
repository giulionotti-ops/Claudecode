# PS2 Game Cinematic

### Still image prompt

Pre-rendered in-engine cutscene from a sixth-generation console game. Geometry is denser than the previous generation but still visibly limited: characters at roughly 4,000 to 8,000 triangles, hands with separated but blocky fingers, faces with a modelled brow and nose but a mouth animated on a simple hinge. Textures are 256x256 with hand-painted detail - painted-in fabric folds, painted specular, painted dirt - rather than photo-sourced. Shading is simple per-vertex or early per-pixel lighting: one dynamic light plus flat ambient, with a blob shadow or a hard low-resolution shadow map under the feet. Materials read plasticky, with a uniform specular across skin and cloth alike, no roughness variation and no subsurface scattering. Hair is a solid modelled shape with an alpha-tested fringe. 

SUBJECT BLOCK / ONLY EDIT SUBJECT: @courier — a lone courier in a long coat, satchel strapped diagonally across the chest, standing at the edge of a rooftop parapet, wind pulling the coat out to one side. 

CAMERA BLOCK / LOCKED CAMERA: Letterboxed 2.35:1 with hard black bars, slow scripted dolly, shallow depth of field faked with a blurred backdrop plate, subject in a medium three-quarter. 

FINISH BLOCK / LOCKED FINISH: 480p output, mild per-object motion blur, compression banding visible in the gradients, crushed blacks, a strong single colour wash over the whole scene, era-accurate rather than modern.

### Negative prompt

NEGATIVE: modern PBR materials, ray tracing, subsurface scattering, 4K textures, photoreal skin, physically based roughness, global illumination

### Animation prompt (Seedance 2.0)

A slow scripted dolly and a single cut to a reverse angle. Animation runs at 30fps but facial motion is limited - the jaw hinges open and shut, the eyes blink on a fixed timer. The blob shadow slides under the feet. SFX: compressed dialogue, orchestral stab.

### Model route

Seedream 5 or GPT Image 2 -> Cinema Studio for the dolly -> Seedance 2.0
