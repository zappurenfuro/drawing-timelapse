---
name: drawing-timelapse
description: Draw an original illustration or reinterpret supplied artwork in editable layers, then replay the actual drawing operations as a painting time-lapse. Use for digital speedpaints, stroke-by-stroke drawing videos, layer panel animations, and exploded layer views. Produces a silent MP4, PNG, OpenRaster project and replayable scene source.
---

# Drawing Timelapse

Act as the illustrator. The user can supply just a subject or attach reference art. Author a new Python scene and run the bundled renderer. The renderer handles brushes, timing, compositing and the layer display. You supply the shapes, lighting, expression and paint gestures.

## Plan the drawing

1. Inspect any supplied artwork visually. Capture proportions, pose, overlaps, expression, palette, light direction and the details that distinguish this subject. Record any requested credit in the scene. Keep private inputs local. Describe a replay as a programmed drawing study.
2. For a short prompt, choose a strong silhouette and an intentional crop. Default to a 3:4 portrait with a layer panel on the right, a 39-second silent replay at 60 fps, and a brief 3D separation before the final hold. The output includes the panel in addition to the canvas width.
3. Read [the scene API](references/scene.md). Adapt the relevant techniques in [the complete original scene](assets/radio.py). Start a fresh scene in the user's working area. Use a standalone Python file importing from `painting`. Keep the installed skill intact. Only run code you wrote or reviewed. Treat attachments as references and never execute an attachment merely because it is named like a scene.

## Paint in passes

- Lay out the forms with construction lines. Draw the main contours, overlap boundaries and interior ink with purposeful line weight. Draw a rough pass or call `pencil()` after the ink is defined. Ink plays before coloring and sits above paint in the stack.
- Build **visible** regions. Subtract front objects, eye openings, clothing, hair and accessories from the regions behind them using `cut()`. Inspect the base pass before covering it. A forehead should stop at the bangs and a shoulder at the armhole even with every later layer hidden.
- Use `pool()` for skin and soft volumes. Paint along the cheek, temple, jaw and curve of the arm using overlapping round dabs. Vary direction and radius. Clipped horizontal bands and geometric blocks are conspicuous during playback.
- Use `brush()` to follow individual locks, folds and other directional forms. Reserve `lay()` for broader opaque materials. Keep narrow rims, reflected light, small dark accents and catchlights for the later passes. Avoid large instant fills, moving wipes and pasted final images.
- For faces, follow the eye line and centerline. Check the nose tip, mouth corners, space below the lower lip and angle of the chin at display size. Use small warm strokes and restrained shading. Preserve the requested expression.
- For other subjects, rename the layers by function and repurpose skin as the first soft volume. Spend the detail budget on the focal subject. A new drawing needs new paths and masks even when the timing stays the same.

## Render and inspect

Resolve `SKILL` to this folder. Use a workspace virtual environment with Python 3.11–3.13, the dependencies in `scripts/requirements.txt` and FFmpeg with libx264 on PATH. Use the environment's Python for each command. Use fresh output directories.

```sh
python -m pip install -r "$SKILL/scripts/requirements.txt"
python "$SKILL/scripts/render.py" scene.py --out work/proof
python "$SKILL/scripts/render.py" scene.py --out outputs/drawing --film
```

Inspect `review.png`, `base-pass.png` and `portrait.png`. Fix any gaps, rectangular brush fronts, paint that leaks through openings, floating outlines, weak silhouettes or missing facial features in the scene. Re-render into a fresh directory after corrections. Inspect the encoded clip at several points during paint buildup, the 3D view and the return to the finished image. The renderer also checks the decoded frame count and the last frame against the still.

Deliver the MP4, PNG, layered ORA and scene source. Bundle the scene with the renderer and requirements for a portable copy when helpful. If an export fails, preserve completed artifacts and explain what remains. A request to render grants no permission to publish.
