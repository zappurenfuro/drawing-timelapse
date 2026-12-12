# Drawing Timelapse

A Codex skill for drawing an illustration in 13 editable layers and replaying the strokes as a time-lapse. The panel follows the active layer as the drawing develops. Near the end, the layers spread apart in 3D and settle back into the finished picture.

![An original red-haired radio host drawn from construction lines through ink, paint, highlights and the separated layers](preview/radio.gif)

The preview shows a shortened render of [Radio Star](skills/drawing-timelapse/assets/radio.py), an original example. The default export runs for 39 seconds at 60 fps.

## Install in Codex

Ask Codex to install the skill from this repository.

```text
Use $skill-installer to install skills/drawing-timelapse from zappurenfuro/drawing-timelapse on GitHub.
```

Start a fresh Codex session after installation. You can also copy [the skill directory](skills/drawing-timelapse) into your personal skills folder. Try a new subject or attach artwork you want to adapt.

```text
Use $drawing-timelapse to draw an original night-shift radio host with
a copper bob and blue headphones. Give her soft cheek shading and a
quiet smile. Show the layers, then separate them in 3D. Include the
editable painting and the scene source.
```

```text
Use $drawing-timelapse with the attached reference. Keep the pose
and expression. Inspect the skin layer before painting the hair and
clothes. Give the brushwork a little longer, about 45 seconds total.
```

Codex studies the prompt or reference and writes a new drawing program. The renderer turns that program into a video. You can revise the pose, masks, brush paths, palette and timing in the scene file. It takes a new scene to draw a new subject. The standalone renderer reads Python scenes and has no photo-to-drawing model. Only run scene files you trust.

## Run the included drawing

Use Python 3.11–3.13 in a virtual environment, FFmpeg with libx264 on PATH and a system font family such as DejaVu Sans or Segoe UI. From the repository root, with the environment activated, run

```sh
python -m pip install -r skills/drawing-timelapse/scripts/requirements.txt
python skills/drawing-timelapse/scripts/render.py skills/drawing-timelapse/assets/radio.py --out proof
python skills/drawing-timelapse/scripts/render.py skills/drawing-timelapse/assets/radio.py --out film --film
```

Use a new or empty output directory for each render. For a quick video test append `--duration 12 --fps 12 --height 540` to the film command. Run `python -m unittest test_render` to check video decoding, the skin boundaries and the layered composite.

| File | Contents |
| --- | --- |
| `timelapse.mp4` | Silent H.264 replay with the layer panel, when rendered with `--film` |
| `portrait.png` | Full-size painting without the panel |
| `layers.ora` | OpenRaster document for Krita, including hidden construction and sketch layers |
| `base-pass.png` | Paper, soft base colors and ink for checking the visible edges |
| `review.png` | Twelve frames spanning the replay |

The renderer supports square and portrait canvases from 1:1 to 1:2. The panel adds width to the video. OpenRaster preserves the individual paint layers as pixels. Keep the Python scene to edit the stroke paths or timing.

Read [the brush and scene guide](skills/drawing-timelapse/references/scene.md) for the layer order, timing and an example of painting around a foreground object. The painting and video rendering run locally without an image or video generation service.
