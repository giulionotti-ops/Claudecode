# Thornfall Creature Studio 01 — Ashwing

Build Ashwing.glb, then run build.py to make CreatureStudio.html and open it in a desktop browser. It contains the complete mesh and CPU rasterizer. No server, network, GPU, subscription or Python required to edit. For local files on iOS, a file preview may block JavaScript. Use a desktop browser if the controls are inactive.

Drag to orbit, wheel to zoom, or use the camera buttons. Adjust proportions and colors, then choose Export GLB. Skeleton shows joint origins and hierarchy. Jaw, wing and tail sliders are inspection poses only. The lower right preview shows a variant with enlarged wings and a test pose.

The dragon design is modeled from the supplied views. The optional sheet importer measures dark silhouette bounds in the upper two quadrants of a square sheet on white, estimating wingspan and tail length only. Use tightly framed views at matching scales with no captions. Reset before fitting another sheet. It cannot infer arbitrary anatomy or train on images. Head and build are manual. The original drawing is not required.

## Asset

Ashwing.glb uses Y up, faces negative X, and assumes 100 drawing pixels per meter. It has vertex colors, double-sided matte material, flat normals, 49 joints and 18,232 triangles. The model uses overlapping parts and thin membranes for rendering. It is not a watertight print mesh. Extreme edits or rotations may expose intersections or gaps. No animation clips, UV textures, IK, Ozz runtime or motion library included. Retargeting and conversion are separate steps. Pose wings at WingL/R, open Jaw around local Z, distribute bends across Tail00 through Tail11. Check extreme poses in your target renderer.

## Rebuild from source

In this folder with Python 3 and NumPy installed run

    python forge.py
    python build.py
    python validate.py Ashwing.glb

The first two commands replace the local default GLB and HTML. Edit forge.py for mesh paths, anatomical landmarks, colors and skinning. Coordinates are side-view x, downward y and signed depth. Keep the rig names, order and accessor layout in sync with studio.in. The validator checks binary headers, attributes, weights and inverse bind translations. It does not certify external engine compatibility.
