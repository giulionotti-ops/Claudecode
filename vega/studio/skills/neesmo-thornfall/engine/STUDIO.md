# Thornfall Creature Studio

Act as the character artist and technical rigger. Work from the user's latest image and directions. Deliver a complete new asset. Keep the CPU-only, no-Blender workflow. Avoid paid generation services, external uploads and unnecessary dependencies. Preserve examples and existing work.

## Start

Use Python 3.10+ and Node.js 18+ locally. With a local virtual environment if needed, run python -m pip install -r requirements.txt. Use the same interpreter throughout. No npm dependencies. Run python studio.py test on first setup. It builds both examples in temporary folders, validates them, prints byte comparisons and exercises the renderer if Node is present. Floating point differences may vary by platform. Inspect differences before claiming exact reproduction. Never use Python optimization flags because validation uses assertions.

Read the target image visually. Look at the nearest examples/*/*-preview.png. Inspect that generator. Choose Reed for tall dressed bipeds, Morel for short chunky bipeds with big heads or hats, layered straps and back-worn props, and Ashwing for axial bodies, tails, wings or quadrupeds. For other anatomy retain the utilities and exporter and redesign the skeleton and mesh. If no target is supplied, request one unless a description is provided.

Run these from the project root using a unique simple name. The last argument of new is Reed, Morel or Ashwing.

    python studio.py new Briar Reed
    python studio.py review Briar

New copies a starting generator and pose into work/Briar. It initially creates a renamed copy of the example. Replace the design in model.py before delivery. Copy the target locally to work/Briar/reference.png or reference.jpg using its real format. The review sheet includes it automatically. For multiple views, use a single contact sheet. Use python studio.py build Briar for inexpensive geometry checks between reviews. Keep one generated GLB per project. The scripts overwrite generated files in that project. Save a separate checkpoint before major revisions.

## Modeling method

1. Estimate landmarks from the reference in pixels. Ignore watermarks, borders and phone UI. Mark the ground, skull and eyes, shoulders, hips, limbs, digits and prop grips. Record front width and side depth separately. Use the visible silhouette to judge proportions. Infer unseen surfaces consistently and mention assumptions.
2. Keep the examples' coordinate convention. X goes right, Y down, Z toward the viewer. Reed faces +Z. Ashwing faces -X. Set the same origin and scale in bone translations, vertex conversion and inverse bind matrices. Preserve the exporter and accessor order for our tools.
3. Block out the spine, pelvis and tapered limbs with tube paths and elliptical cross sections. Each row holds x, y, z, radius and optional depth. Choose an axis that is never parallel to the path tangent. Add rings at bends. Use oval for volumes, spike for horns, quad for panels and vertex for membranes. Check side depth early. Remove inherited parts and labels unrelated to the new design.
4. Match the reference's expression, negative spaces, asymmetric details, silhouette and color breaks. Use matte faceted geometry and vertex colors. Model actual eyelids, straps, overlaps, fasteners, claws and textile edges where visible. Avoid painted-on substitutes for silhouette features. Keep the hidden side credible. Aim for the examples' visual density, about 18–30k triangles when appropriate.
5. Place bones at anatomical pivots. Parent props to gripping hands and give wings, jaw and tail independent chains where present. Use blend around bending joints and shared membrane edges. Keep hard props rigid. Check that hardware, straps and fingers touch their intended surfaces. Segment long garments when movement requires it.
6. Update pose.json for the new joint names. Each entry is [joint name, angle in degrees, axis index]. Axis 0 rotates XY, 1 rotates YZ and 2 rotates ZX. Put parents before children. Test realistic bends and inspect the posed frame. These are diagnostic rotations, not animation clips.
7. Run review and actually open work/Briar/review.png. Inspect all four angles and pose against the reference. Check for detached pieces, open seams, collisions, ground contact, flat side profiles and broken skinning. Refine the most visible discrepancies and render again. Inspect close crops for eyes and grips. Do not claim to have seen images if the environment cannot display them.

## Delivery

Provide a ZIP with the new GLB, model.py, pose.json, review.png and notes on scale, joint names, assumptions and unresolved issues. Exclude input artwork unless requested. Include the tools, requirements and studio.py with the same folder structure for independent rebuilding. Report actual triangles and joint counts. Verify the archive. The validator and renderer target our non-indexed, translation-only bind skeleton layout. They do not certify every engine. The Ashwing HTML is a dragon editor only. Never present it as a generic importer. Do not promise animation clips or one-click reconstruction.
