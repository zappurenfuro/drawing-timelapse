# Scene API

The renderer takes a trusted Python program. Create one in the user's workspace. It runs once in a fresh process. Use absolute paths when the skill and scene live in different folders. The renderer makes the `painting` module available to the scene.

## Coordinates and timeline

Define `SIZE = (1080, 1440)` or another integer pair between 100 and 8192 with width/height from 0.5 through 1.0. Coordinates are pixels with the origin at the upper left. Use roughly 1000–1800 units of height for the supplied brush defaults. Still images and ORA use this size. The video adds a 408-unit panel at a video height of 1080. For a 3:4 drawing the frame is 1218×1080. Scale the combined frame with `--height`.

Set `LAYERS` to a list of 13 short labels in stacking order. The tools require a visible mark on every layer. Index 0 is the opaque paper. Construction and sketch remain in the ORA with visibility off. Set `CREDIT` to an optional short attribution in the panel. `GRAIN` ranges from 0 to 1, default 1.

| Index | Default use | Timing at 39 seconds |
|---|---|---|
|0|Paper|Always visible|
|1|Construction|0–1.16|
|2|Rough sketch|1.16–3.27|
|10|Line art|3.27–6.91|
|4|Skin or main soft form|6.91–12.45|
|3|Back hair or rear forms|12.45–17.25|
|6|Fringe or foreground|17.25–21.20|
|5|Costume or body|21.20–24.10|
|7|Headset or accessories|24.10–25.30|
|8|Eyes and lips or focal details|25.30–27.70|
|9|Glazes|27.70–30.40|
|11|Highlights|30.40–32.50|
|12|Glints|32.50–33.20|

The final 5.8 seconds hold, separate and reassemble the layers. Set `TIMES` to 13 positive relative weights in **table order excluding paper**, followed by the ending. Example for more hair time, `TIMES = [1, 2, 4, 5, 6, 6, 3, 1, 2, 3, 2, 1, 6]`. `--duration` scales the full timeline. Marks on the same layer play in insertion order.

## Primitives

Import what you use from `painting`. Supply SVG path strings or Skia paths. Use one continuous path per gesture. Colors are six or eight hex digits without a hash, with alpha last. The following fragment demonstrates the visible-skin rule. Complete the remaining layers before rendering.

```python
from painting import path, oval, cut, push, pool, brush, grad

SIZE = (1080, 1440)
push(0, "M0 0H1080V1440H0Z", "fffcf5")
jaw = path("M240 412 Q250 733 518 834 Q795 721 815 425 Q568 181 240 412Z")
bangs = path("M210 311 Q301 625 460 410 L491 513 Q613 401 821 486 L837 185 H201Z")
eye = oval(420, 556, 58, 40, -8)
region = cut(jaw, bangs, eye)
push(10, jaw, "6a3f4a", 3, cut=bangs)
skin = grad(370, 400, 490, 790, "f6ae9c", "ffedda", "efb8a6")
pool(region, skin, 85, "M285 566 Q416 684 710 540|M689 555 Q553 794 310 620")
brush(11, "M478 693 Q505 706 536 691", "fff1de", 5, clip=region)
```

- `path(d)`, `oval(x,y,a,b=None,ang=0)`, `star(x,y,r,t=.24,ang=0)`, `tr(p,x=0,y=0,a=1,b=None)`. Oval radii are a and b. Oval angles are degrees, star angles radians. Transform scales first, then translates.
- `cut(region,*occluders)` subtracts the union of the supplied silhouettes. `union(p,*parts)` combines shapes. Use closed contours for paint regions. Test very narrow joins and crossing curves in the proof.
- `G(y0,y1,*colors)` makes a vertical gradient, `grad(x0,y0,x1,y1,*colors)` a directional gradient, and `R(x,y,r,*colors)` a radial gradient. Choose at least two colors.
- `push(i,p,c,w=0,clip=None,cut=None,weight=None)` creates a small fill or, with positive width, an animated round stroke. `clip` limits the mark to a region, `cut` excludes a region. Higher positive weight gives this operation more time.
- `brush(i,d,c,w,clip=None,taper=.9,cut=None,dry=0,pace=1)` creates one pressure-sensitive ribbon. Increase dry toward 1 for fine bristles. Increase pace to give the mark more time. Use long curves and vary pressure around form changes.
- `pool(region,c,rad,strokes,alpha=.49,t=1,layer=4)` paints along one or more curved paths separated by |. Use an opaque solid color or linear gradient. Give each gesture a starting point. Use radii of 30–85 for a 1080-wide portrait. Follow jaw, temples and limbs with overlapping passes. Inspect the unpainted spaces, add shorter strokes near the edges and build blush with lower alpha. A wash only covers the area reached by its dabs.
- `lay(i,p,c,sz=0,slant=0,cut=None,clip=None,slow=1)` blocks in a closed shape with bristled strokes and fills residual pinholes behind it. Pass a pre-cut region. Reserve this for fabric, hair bases and hard surfaces. Add hand-directed marks for folds and locks.
- `pencil(scale=1,color="3c597ec4")` builds rough lines on layer 2 from existing layer 10 contours. Define the ink first. Construction lines go on layer 1.

For a short video check use `--film --fps 12 --duration 12 --height 540`. Use the default 60 fps and 1080 height for final delivery unless requested otherwise. A render targets a new or empty directory.
