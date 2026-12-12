"""Render a trusted Python scene with the drawing-timelapse skill."""

import argparse, bisect, runpy, shutil, subprocess, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from painting import art, plot, names, k, path, color, sin, cos, pi

cv2.setNumThreads(2)
S = 1080
sampling = k.SamplingOptions(k.FilterMode.kLinear)


def clamp(x):
    return min(max(x, 0), 1)


def ease(x):
    v = clamp(x)
    return v * v * (3 - 2 * v)


def alpha(a):
    return k.Paint(Alphaf=clamp(a), AntiAlias=False)


def rgb(c):
    return k.Paint(Color=color(c), AntiAlias=True)


def stroke(c, w):
    p = rgb(c)
    p.setStrokeWidth(w)
    p.setStyle(k.Paint.kStroke_Style)
    p.setStrokeCap(k.Paint.kRound_Cap)
    p.setStrokeJoin(k.Paint.kRound_Join)
    return p


def rect(x, y, w, h):
    return k.Rect.MakeXYWH(x, y, w, h)


fonts = {}


def font(h, w=0):
    if (h, w) not in fonts:
        style = k.FontStyle.Bold() if w == 1 else k.FontStyle.Normal()
        manager = k.FontMgr.RefDefault()
        for family in (
            ["Consolas", "DejaVu Sans Mono", "Menlo"]
            if w == 2
            else ["Segoe UI", "DejaVu Sans", "Arial", "Liberation Sans"]
        ):
            f = manager.matchFamilyStyle(family, style)
            if f:
                break
        if f is None:
            raise RuntimeError("Install DejaVu Sans and DejaVu Sans Mono")
        fonts[h, w] = k.Font(f, h)
    return fonts[h, w]


def text(cv, s, x, y, h, c="eff3fa", w=0):
    cv.drawString(s, x, y, font(h, w), rgb(c))


def box(cv, x, y, w, h, c, r=0):
    cv.drawRoundRect(rect(x, y, w, h), r, r, rgb(c))


def mark(cv, d, c, w):
    cv.drawPath(path(d), stroke(c, w))


def blit(cv, im, x, y, w, h, a=1):
    cv.drawImageRect(im, rect(x, y, w, h), sampling, alpha(a))


def center(i):
    return 166 + int(69.6 * (12 - i))


small = {}


def thumbnail(i, im):
    if i in small and allims[i] == im:
        return small[i]
    a = cv2.resize(
        im.toarray(
            colorType=k.ColorType.kBGRA_8888_ColorType,
            alphaType=k.AlphaType.kPremul_AlphaType,
        ),
        (48, 48),
        interpolation=cv2.INTER_AREA,
    )
    if i in (1, 2, 10, 11, 12):
        a = np.clip(a.astype(np.float32) * 6, 0, 255).astype(np.uint8)
    out = k.Image.fromarray(
        a,
        colorType=k.ColorType.kBGRA_8888_ColorType,
        alphaType=k.AlphaType.kPremul_AlphaType,
    )
    if allims[i] == im:
        small[i] = out
    return out


def panel(cv, images, active, vis, dep, t):
    cv.save()
    cv.translate(B, 0)
    box(cv, 0, 0, W - B, S, "191e26")
    box(cv, 0, 0, W - B, 65, "151a21")
    mark(cv, "M21 31 l16 -8 16 8 -16 8Z M21 38 l16 8 16 -8", "76eadb", 2)
    text(cv, "Layers", 68, 43, 26, "f3f5f9", 1)
    for y in (27, 34, 41):
        cv.drawLine(361, y, 382, y, stroke("bac2ca", 2))
    if credit:
        text(cv, credit, 18, 1066, 17, "b5c4d0")
    if dep > 0:
        text(cv, "3D VIEW", 249, 40, 18, "6af4dd", 1)
    box(cv, 16, 78, 197, 39, "252d37", 6)
    text(cv, "Normal", 28, 104, 19)
    mark(cv, "M187 95l6 6 6 -6", "a1adbb", 1.8)
    text(cv, "Opacity", 229, 104, 18, "b8c1cf")
    box(cv, 302, 78, 90, 39, "252d37", 6)
    text(cv, str(round(vis[active] * 100)) + "%", 315, 104, 19)
    for i in reversed(range(13)):
        y = center(i)
        a = i == active
        on = vis[i] > 0
        if a:
            box(cv, 0, y - 34, 408, 69, "274856")
            box(cv, 0, y - 34, 4, 69, "6bf2de")
        else:
            cv.drawLine(16, y + 34, 395, y + 34, stroke("292e37", 1))
        cv.save()
        cv.translate(32, y)
        eye = "d3e1ed" if on else "6c7682"
        mark(cv, "M-12 0 Q0 -15 12 0 Q0 15 -12 0Z", eye, 1.65)
        cv.drawCircle(0, 0, 3.5, rgb(eye))
        if not on:
            mark(cv, "M-11 -10L11 10", eye, 2)
        cv.restore()
        box(cv, 60, y - 24, 48, 48, "3b4552", 2)
        for row in range(6):
            for col in range(row % 2, 6, 2):
                box(cv, 60 + col * 8, y - 24 + row * 8, 8, 8, "4a5662")
        if images[i] is not None:
            if i in (1, 2, 10):
                box(cv, 60, y - 24, 48, 48, "e0e6eb", 2)
            blit(cv, thumbnail(i, images[i]), 60, y - 24, 48, 48)
        if a:
            cv.drawRoundRect(rect(59, y - 25, 50, 50), 3, 3, stroke("8cf8e8", 1.8))
        text(
            cv,
            names[i],
            126,
            y + 7,
            21,
            "f8ffff" if a else ("d4dbe3" if on else "7c8795"),
            int(a),
        )
        text(cv, f"{i + 1:02}", 357, y + 6, 18, "86f8e5" if a else "8592a3", 2)
        if a:
            cv.save()
            cv.translate(318, y)
            mark(cv, "M-9 9 l2 -7 12 -12 5 5 -12 12Z M2 -7l5 5", "95f6e4", 1.9)
            cv.restore()
        if i == 0:
            mark(
                cv,
                f"M311 {y + 7} v-10 h14 v10Z M314 {y - 3}v-4 a4 4 0 0 1 8 0 v4",
                "aab4c3",
                1.65,
            )
    cv.restore()


def project(cv, images, dep, t, sel):
    # Rotate the stack in 3D with an orthographic camera.
    ang = dep * (1.237 + 0.032 * sin((t - 15) * 1.4))
    yaw = dep * (-0.29 + 0.42 * ease((t - 15) / 3.6))
    Rz = np.array([[cos(yaw), -sin(yaw), 0], [sin(yaw), cos(yaw), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, cos(ang), -sin(ang)], [0, sin(ang), cos(ang)]])
    m = Rx @ Rz
    cv.clear(color("111b2a"))
    p = rgb("121a27")
    p.setShader(
        k.GradientShader.MakeRadial((489, 469), 780, [color("24475a"), color("101723")])
    )
    cv.drawRect(rect(0, 0, S, S), p)
    for j in range(0, S, 54):
        cv.drawLine(j, 0, j, S, stroke("7bcdd609", 1))
        cv.drawLine(0, j, S, j, stroke("7bcdd609", 1))
    size = 1 - (1 - min(0.56, 0.62 * B / 810)) * dep - 0.18 * sin(pi * dep)

    def pos(i):
        dx = B / 2 - 76 * dep
        dy = 540
        M = m @ np.array(
            [
                [size, 0, -B * 0.5 * size],
                [0, size, -540 * size],
                [0, 0, (i - 6) * 55 * dep],
            ]
        )
        M[0, 2] += dx
        M[1, 2] += dy
        M[2] = [0, 0, 1]
        return k.Matrix.MakeAll(*M.flatten())

    for i, im in enumerate(images):
        mat = pos(i)
        cv.save()
        cv.concat(mat)
        box(cv, 0, 0, B, S, "a1eafd" + ("%02x" % round(12 * dep)))
        blit(cv, im, 0, 0, B, S, ease((dep - 0.4) / 0.6) if i in [1, 2] else 1)
        cv.drawRect(
            rect(0, 0, B, S),
            stroke(
                ("82f6e8" if i == sel else "adf4ff")
                + ("%02x" % round((248 if i == sel else 133) * dep)),
                2.2 if i == sel else 1.2,
            ),
        )
        cv.restore()
    for i in range(13):
        v = ease((dep - 0.84) / 0.16)
        if v < 0.01:
            continue
        x, y = pos(i).mapXY(B, S * 0.47)
        e = center(i)
        c = ("68f7db" if sel == i else "8eafc2") + (
            "%02x" % int(v * (255 if sel == i else 156))
        )
        mark(
            cv,
            f"M{x} {y} L{B - 201} {y} L{B - 94} {e} H{B}",
            c,
            2.5 if i == sel else 1.15,
        )
        cv.drawCircle(x, y, 4, rgb(c))
        cv.drawCircle(
            B - 64,
            e,
            17,
            rgb(("74ebd9" if sel == i else "1b3041") + "%02x" % int(255 * v)),
        )
        cv.drawCircle(B - 64, e, 17, stroke(c, 1.4))
        text(
            cv,
            f"{i + 1:02}",
            B - 74,
            e + 6,
            18,
            ("0f2e39" if sel == i else "d6ebf1") + ("%02x" % int(255 * v)),
            2,
        )


def canvas(size):
    f = k.Surface(round(size * aspect), size)
    cv = f.getCanvas()
    cv.clear(0)
    cv.scale(f.width() / width, size / H)
    return f


grains = {}


def grain(f, i):
    if i in (0, 1, 2, 10) or strength == 0:
        return f.makeImageSnapshot()
    h = f.height()
    w = f.width()
    if h not in grains:
        gen = np.random.default_rng(14)

        def noise(q):
            return cv2.resize(
                gen.normal(0, 1, (h // q, w // q)).astype("float32"),
                (w, h),
                interpolation=cv2.INTER_CUBIC,
            )

        val = noise(1) * 6 + noise(4) * 3.6 + noise(15) * 3.5 + noise(59) * 3
        a = np.empty((h, w, 4), np.uint8)
        a[:, :, :3] = np.where(val[:, :, None] > 0, 255, 0)
        a[:, :, 3] = np.clip(abs(val) * 1.74, 0, 54)
        grains[h] = k.Image.fromarray(a, colorType=k.ColorType.kRGBA_8888_ColorType)
    cv = f.getCanvas()
    cv.save()
    cv.resetMatrix()
    cv.drawImage(
        grains[h],
        0,
        0,
        sampling,
        k.Paint(
            BlendMode=k.BlendMode.kSrcATop, Alphaf=strength * (0.49 if i == 4 else 0.89)
        ),
    )
    cv.restore()
    return f.makeImageSnapshot()


def snapshot(i, h):
    f = canvas(h)
    for o in art[i]:
        plot(f.getCanvas(), o)
    return grain(f, i)


def build(h):
    return [snapshot(i, h) for i in range(13)]


def stack(images, h):
    f = canvas(h)
    cv = f.getCanvas()
    cv.resetMatrix()
    for i, im in enumerate(images):
        if i not in [1, 2]:
            cv.drawImage(im, 0, 0)
    return f.makeImageSnapshot()


def png(im):
    return bytes(im.encodeToData(k.kPNG, 100))


def save(h):
    a = build(h)
    merged = stack(a, h)
    xml = ET.Element(
        "image",
        {"w": str(merged.width()), "h": str(h), "version": "0.0.3", "name": name},
    )
    group = ET.SubElement(xml, "stack")
    with zipfile.ZipFile(dest / "layers.ora", "w") as z:
        z.writestr("mimetype", "image/openraster")
        for i, im in enumerate(a):
            src = f"data/{i:02}.png"
            z.writestr(src, png(im))
            group.insert(
                0,
                ET.Element(
                    "layer",
                    {
                        "name": names[i],
                        "src": src,
                        "x": "0",
                        "y": "0",
                        "opacity": "1.0",
                        "visibility": "hidden" if i in (1, 2) else "visible",
                        "composite-op": "svg:src-over",
                    },
                ),
            )
        z.writestr(
            "stack.xml", ET.tostring(xml, encoding="utf-8", xml_declaration=True)
        )
        z.writestr("mergedimage.png", png(merged))
        t = k.Surface(round(256 * aspect), 256)
        blit(t.getCanvas(), merged, 0, 0, t.width(), 256)
        z.writestr("Thumbnails/thumbnail.png", png(t.makeImageSnapshot()))
    (dest / "portrait.png").write_bytes(png(merged))


def activepaint(i, t):
    global part, lastidx, ix
    if lastidx != i or t < 0 or t < weights[i][ix]:
        part = canvas(S)
        lastidx = i
        ix = 0
    v = weights[i]
    j = min(len(v) - 2, bisect.bisect_right(v, t) - 1)
    while ix < j:
        plot(part.getCanvas(), art[i][ix])
        ix += 1
    o = art[i][ix]
    u = (t - v[ix]) / (v[ix + 1] - v[ix])
    r = 0.4 * u + 0.6 * ease(u)
    f = canvas(S)
    cv = f.getCanvas()
    cv.save()
    cv.resetMatrix()
    cv.drawImage(part.makeImageSnapshot(), 0, 0)
    cv.restore()
    plot(cv, o, r)
    return grain(f, i)


def frame(t):
    f = k.Surface(video_width, video_height)
    cv = f.getCanvas()
    cv.scale(video_width / W, video_height / S)
    images = [None] * 13
    vis = [1] * 13
    vis[1] = (
        1
        - ease((t - stops[1]) / (stops[1] * 0.28)) * 0.69
        - 0.31 * ease((t - stops[2]) / (stops[2] * 0.09))
    )
    vis[2] = (
        1
        - ease((t - stops[2]) / (stops[2] * 0.08)) * 0.76
        - 0.24 * ease((t - stops[3] * 0.96) / (stops[3] * 0.04))
    )
    u = (t - finish) / end_time * 5.8 + 14.3
    dep = ease((u - 14.98) / 0.93) * ease((18.96 - u) / 0.94)
    if dep > 0:
        active = 12 - min(12, int(clamp((u - 15.95) / 2.04) * 13))
        vis[1] = vis[2] = dep
        project(cv, allims, dep, u, active)
        images = allims
    else:
        images[0] = allims[0]
        active = 12
        for i, a, b in steps:
            if t >= b:
                images[i] = allims[i]
            elif t >= a:
                active = i
                images[i] = activepaint(i, (t - a) / (b - a))
                break
        for i, im in enumerate(images):
            if im is not None and vis[i] > 0.001:
                cv.drawImage(im, 0, 0, sampling, alpha(vis[i]))
    panel(cv, images, active, vis, dep, t)
    return f.makeImageSnapshot()


ORDER = (1, 2, 10, 4, 3, 6, 5, 7, 8, 9, 11, 12)


def main():
    global \
        dest, \
        credit, \
        name, \
        aspect, \
        width, \
        H, \
        B, \
        W, \
        video_height, \
        video_width, \
        strength, \
        allims, \
        stops, \
        steps, \
        weights, \
        lastidx, \
        finish, \
        end_time
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scene", type=Path, help="Trusted local drawing program")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--film", action="store_true", help="Include H.264 video")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--height", type=int, default=1080, help="Video height")
    ap.add_argument("--duration", type=float, default=39)
    args = ap.parse_args()
    if not (
        1 <= args.fps <= 120
        and 240 <= args.height <= 2160
        and args.height % 2 == 0
        and 5 <= args.duration <= 300
    ):
        ap.error("Choose 1–120 fps, an even height of 240–2160 and 5–300 seconds")
    if args.film and not shutil.which("ffmpeg"):
        ap.error("Install FFmpeg with libx264 on PATH")
    dest = args.out
    if dest.exists() and any(dest.iterdir()):
        ap.error("Use a fresh output directory")
    scene = runpy.run_path(str(args.scene.resolve()))
    width, H = scene["SIZE"]
    aspect = width / H
    if not 0.50 <= aspect <= 1 or max(width, H) > 8192 or min(width, H) < 100:
        ap.error("Use a square or portrait SIZE between 1:2 and 1:1")
    name = args.scene.stem
    names[:] = scene.get("LAYERS", names)
    if len(names) != 13 or any(not isinstance(n, str) or not n.strip() for n in names):
        ap.error("Supply 13 layer names")
    credit = scene.get("CREDIT", "")
    strength = scene.get("GRAIN", 1)
    if not 0 <= strength <= 1:
        ap.error("GRAIN must be in [0,1]")
    for i, ar in enumerate(art):
        if not ar or any(not np.isfinite(o.weight) or o.weight <= 0 for o in ar):
            ap.error(f"Layer {i} needs marks of positive duration")
    B = round(aspect * S)
    W = B + 408
    video_height = args.height
    video_width = 2 * round(W * video_height / S / 2)
    times = np.array(
        scene.get(
            "TIMES",
            [1.16, 2.11, 3.64, 5.54, 4.8, 3.95, 2.9, 1.2, 2.4, 2.7, 2.1, 0.7, 5.8],
        ),
        float,
    )
    if len(times) != 13 or not np.isfinite(times).all() or min(times) <= 0:
        ap.error("TIMES needs 13 positive weights")
    stops = np.cumsum([0, *times]) * args.duration / sum(times)
    steps = list(zip(ORDER, stops, stops[1:]))
    finish = stops[-2]
    end_time = stops[-1] - finish
    weights = {}
    lastidx = -1
    for i, ar in enumerate(art):
        v = np.cumsum([0] + [o.weight for o in ar])
        weights[i] = v / v[-1]
    dest.mkdir(exist_ok=True, parents=True)

    def setup():
        global allims
        allims = build(S)
        for i, im in enumerate(allims):
            if not im.toarray()[:, :, 3].any():
                raise ValueError(f"Empty layer {i} ({names[i]})")

    setup()
    save(H)
    print(f"{sum(map(len, art))} operations, {len(art)} layers", flush=True)
    rows = [
        (1, 0.95),
        (2, 0.95),
        (3, 0.95),
        (4, 0.24),
        (4, 0.61),
        (4, 0.999),
        (6, 0.75),
        (8, 0.98),
        (10, 0.96),
        (12, 0.93),
        (13, 0.51),
        (13, 0.996),
    ]
    cw = round(300 * W / S)
    sheet = Image.new("RGB", (cw * 3, 1200))
    for j, (stage, u) in enumerate(rows):
        t = stops[stage - 1] * (1 - u) + stops[stage] * u
        shot = Image.fromarray(
            frame(t).toarray(colorType=k.ColorType.kRGBA_8888_ColorType)
        )
        sheet.paste(
            shot.resize((cw, 300), Image.Resampling.LANCZOS),
            ((j % 3) * cw, (j // 3) * 300),
        )
    sheet.save(dest / "review.png")
    paper = canvas(H)
    cv = paper.getCanvas()
    cv.resetMatrix()
    for i in (0, 4, 10):
        cv.drawImage(snapshot(i, H), 0, 0)
    (dest / "base-pass.png").write_bytes(png(paper.makeImageSnapshot()))
    if not args.film:
        return
    lastidx = -1
    target = dest / "timelapse.mp4"
    total = round(args.duration * args.fps)
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-n",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        f"{video_width}x{video_height}",
        "-r",
        str(args.fps),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(target),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for j in range(total):
            if j % (args.fps * 5) == 0:
                print(f"{j}/{total}", flush=True)
            im = frame(j / args.fps)
            encoder.stdin.write(
                memoryview(
                    im.toarray(
                        colorType=k.ColorType.kBGRA_8888_ColorType,
                        alphaType=k.AlphaType.kPremul_AlphaType,
                    )
                )
            )
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    check = cv2.VideoCapture(str(target))
    count = 0
    while check.grab():
        count += 1
        if count == total:
            ok, final = check.retrieve()
    check.release()
    if count != total or not ok:
        raise RuntimeError(f"Decoded {count}/{total} frames")
    still = cv2.imread(str(dest / "portrait.png"))
    crop = final[:, : round(video_width * B / W)]

    def reduce(im):
        return cv2.resize(im, (120, 160), interpolation=cv2.INTER_AREA)

    err = cv2.absdiff(reduce(still), reduce(crop)).mean()
    if err > 10:
        raise RuntimeError(f"Check last frame (mean error {err:.2f})")
    print(f"Checked {count} frames. Final image error {err:.2f}/255.")


if __name__ == "__main__":
    main()
