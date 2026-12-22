# Morel • Thornfall mushroom swordsman
Original creature, inspired by a mushroom-warrior sketch by Marlena Podlasek-Krasowska (artwork not included).

- Morel.glb: Y-up, +Z facing skinned mesh, vertex colours, no textures. About 1.20 m tall (cap top to soles); the cap is 1.13 m wide; the greatsword is about 1.5 m long.
- 27,279 triangles, 16 joints: Hips, Spine, Chest, Head, Cap, UpperArm/Forearm/Hand .L/.R, Thigh/Foot .L/.R, Sword.
- Sword is rigid on its own joint (child of Chest), worn diagonally across the back, hilt up to the character's left.
- Tunic, belt, pouch and vials are bound to Hips/Spine/Chest; big leg swings can clip the hem.
- The bind pose is the reference stance. No animation clips.

Assumptions: back of tunic, back straps, gills, the thorn stitching on the hem and the tinted vials are interpretations.
Rebuild: `python model.py` here, or `python studio.py new <Name> Morel` to start a new creature from this one.
Reference artwork is not included (artist's work); see work/Morel locally.
