"""Painting operations. A scene builds one ordered list per RGBA layer."""

from dataclasses import dataclass
import dataclasses
import math
import random
import numpy as np
import skia as k
from fontTools.svgLib.path import parse_path
from math import sin, cos, pi


class Pen:
    def __init__(self):
        self.p = k.Path()

    def moveTo(self, p):
        self.p.moveTo(*p)

    def lineTo(self, p):
        self.p.lineTo(*p)

    def curveTo(self, a, b, c):
        self.p.cubicTo(*a, *b, *c)

    def qCurveTo(self, a, b):
        self.p.quadTo(*a, *b)

    def closePath(self):
        self.p.close()

    def endPath(self):
        pass


def path(d):
    if not isinstance(d, str):
        return d
    p = Pen()
    parse_path(d, p)
    return p.p


def oval(x, y, a, b=None, ang=0):
    b = b or a
    p = k.Path.Oval(k.Rect.MakeLTRB(x - a, y - b, x + a, y + b))
    if ang:
        p.transform(k.Matrix.RotateDeg(ang, (x, y)))
    return p


def star(x, y, r, t=0.24, ang=0):
    return k.Path.Polygon(
        [
            (
                x + r * (t if i % 2 else 0.74) * sin(pi * i / 4 + ang),
                y - r * (t if i % 2 else 1) * cos(pi * i / 4 + ang),
            )
            for i in range(8)
        ],
        True,
    )


def tr(p, x=0, y=0, a=1, b=None):
    q = k.Path(path(p))
    q.transform(k.Matrix.Scale(a, a if b is None else b))
    q.offset(x, y)
    return q


def G(y, h, *cols):
    return ((0, y), (0, h), cols)


def R(x, y, r, *cols):
    return ((x, y), r, cols)


ink = "331e39"


@dataclass
class Op:
    p: object
    c: object
    w: float
    clip: object
    z: int
    pr: int
    cut: object = None


def color(c):
    return int((c[6:] if len(c) > 6 else "ff") + c[:6], 16)


def draw(cv, o, frac=1):
    p = o.p
    paint = k.Paint(AntiAlias=True)
    if isinstance(o.c, tuple):
        a, b, col = o.c
        cc = [color(t) for t in col]
        paint.setShader(
            k.GradientShader.MakeLinear([a, b], cc)
            if isinstance(b, tuple)
            else k.GradientShader.MakeRadial(a, b, cc)
        )
    else:
        paint.setColor(color(o.c))
    if o.w:
        paint.setStyle(k.Paint.kStroke_Style)
        paint.setStrokeWidth(o.w)
        paint.setStrokeCap(k.Paint.kRound_Cap)
        paint.setStrokeJoin(k.Paint.kRound_Join)
    cv.save()
    if o.cut is not None:
        cv.clipPath(o.cut, k.ClipOp.kDifference, True)
    if o.clip is not None:
        cv.clipPath(o.clip, True)
    cv.drawPath(p, paint)
    cv.restore()


seed = random.Random(1592)
U = seed.uniform
art = [[] for i in range(13)]
names = [
    "Paper",
    "Construction",
    "Rough sketch",
    "Twin tails",
    "Skin",
    "Costume",
    "Fringe",
    "Headset",
    "Eyes & lips",
    "Glazes",
    "Line art",
    "Highlights",
    "Glints",
]


def ptseq(p, step=5):
    m = k.PathMeasure(path(p), False)
    n = m.getLength()
    if n <= 0:
        return None
    return np.array(
        [
            tuple(m.getPosTan(float(v))[0])
            for v in np.linspace(0, n, max(8, int(n / step) + 1))
        ]
    )


def bounds(p):
    return (p.left(), p.top(), p.width(), p.height())


def opacity(c, a):
    def one(col):
        return col[:6] + (
            "%02x" % min(255, round((int(col[6:], 16) if len(col) > 6 else 255) * a))
        )

    if isinstance(c, str):
        return one(c)
    return c[0], c[1], [one(v) for v in c[2]]


def push(i, p, c, w=0, clip=None, cut=None, weight=None):
    o = Op(path(p), c, w, path(clip), 0, 0, path(cut))
    o.weight = weight or max(2, k.PathMeasure(o.p, False).getLength() ** 0.74)
    art[i].append(o)
    return o


def brush(i, d, c, w, clip=None, taper=0.9, cut=None, dry=0, pace=1):
    clip = path(clip)
    cut = path(cut)
    pts = ptseq(d, max(1.8, w * 0.09))
    if pts is None:
        return
    n = len(pts)
    v = np.linspace(0, 1, n)
    l = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
    norm = np.gradient(pts, axis=0)[:, ::-1] * [-1, 1]
    norm /= np.maximum(np.linalg.norm(norm, axis=1)[:, None], 0.01)
    r = (1 - taper + taper * np.maximum(0, np.sin(np.pi * v)) ** U(0.4, 0.86)) * (
        0.95 + 0.07 * np.sin(v * 8 + U(0, 6)) + 0.06 * np.cos(v * 17)
    )
    r += np.array([U(-0.035, 0.035) * dry for _ in v])
    side = norm * (w * 0.5 * r[:, None])
    edge = pts + side
    back = pts - side

    def poly(a, b):
        return polyline(np.vstack((a, b[::-1])).tolist(), True)

    o = push(i, poly(edge, back), c, 0, clip, cut, (2.5 + min(l, 740) ** 0.7) * pace)
    o.axis = pts
    o.sides = (edge, back)
    o.r = abs(w * 0.5 * r)
    o.br = []
    if dry and w >= 5:
        for j in range(min(14, int(w * 0.25) + 3)):
            t = U(-1.1, 1.1)
            a = int(U(0, 0.32) * n)
            b = max(a + 2, int(U(0.6, 1) * n))
            points = (pts + side * t)[a:b]
            col = opacity(seed.choice(["f2fffa", "183b66", c, c]), U(0.04, 0.18) * dry)
            o.br.append(
                (
                    points,
                    Op(
                        polyline(points.tolist(), False),
                        col,
                        U(0.4, max(0.6, min(2.7, w * 0.052))),
                        clip,
                        0,
                        0,
                        cut,
                    ),
                    a,
                )
            )
    return o


def lay(i, p, c, sz=0, slant=0, cut=None, clip=None, slow=1):
    if sz < 0:
        raise ValueError("Brush size must be positive")
    # Staggered overlapping paint strokes clipped to this contour.
    p = path(p)
    cut = path(cut)
    if clip is not None:
        p = k.Op(p, path(clip), k.PathOp.kIntersect_PathOp)
    b = p.computeTightBounds()
    x, y, w, h = bounds(b)
    if min(w, h) < 0.02:
        return
    if max(w, h) < 22 or min(w, h) < 3.4:
        push(i, p, c, 0, None, cut, slow * (3 + max(w, h) ** 0.6))
        return
    swap = w > h * 1.34
    if swap:
        x, y, w, h = y, x, h, w

    def point(a, b):
        return f"{b} {a}" if swap else f"{a} {b}"

    if slant == 0:
        slant = U(-0.36, 0.36) * w
    s = sz or min(94, max(8, w * 0.28, h * 0.142))

    def sw(a, b):
        return point(x + a + (b / h - 0.5) * slant, y + b)

    # rows are painted in short individual gestures. Interval test skips blank spans.
    def valid(ax, ay):
        ax += x + (ay / h - 0.5) * slant
        ay += y
        return p.contains(ay, ax) if swap else p.contains(ax, ay)

    a = 0.14 * s - abs(slant) * 0.54
    while a < w + s * 0.38 + abs(slant) * 0.54:
        width = s * U(1.19, 1.57)
        intervals = np.linspace(0, h, max(16, int(h / s * 6)))
        hits = [
            v
            for v in intervals
            if any(valid(a + offset * s, v) for offset in (-0.57, -0.3, 0, 0.3, 0.57))
        ]
        if hits:
            start = max(0, min(hits) - s * 0.53) - width * U(0.25, 0.56)
            end = min(h, max(hits) + s * 0.53) + width * U(0.25, 0.56)
            pos = start
            segs = []
            while pos < end:
                stop = min(end, pos + U(2.6, 5.1) * s)
                if end - stop < s:
                    stop = end
                segs.append((pos, stop))
                pos = stop - 0.52 * s
                if stop == end:
                    break
            for aa, bb in segs:
                if U(0, 1) < 0.31:
                    aa, bb = bb, aa
                r = U(-0.27, 0.27) * s
                u = U(-0.14, 0.14) * s
                d = f"M{sw(a + u, aa)} C{sw(a + r, aa * 0.62 + bb * 0.38)} {sw(a + r * 0.6, aa * 0.35 + bb * 0.65)} {sw(a - u, bb)}"
                brush(
                    i,
                    d,
                    opacity(c, U(0.86, 0.98)),
                    width,
                    p,
                    0.28,
                    cut,
                    0.55 if sz else 0.8,
                    slow,
                )
        a += U(0.54, 0.71) * s
    # Secondary binder pass preserves crisp contour edges beneath the translucent brush.
    if art[i]:
        o = push(i, p, opacity(c, 0.97), 0, None, cut, 1.0)
        o.under = True


def plot(cv, o, frac=1):
    if hasattr(o, "dabs"):
        cv.save()
        cv.clipPath(o.clip, True)
        steps = len(o.dabs) * frac
        for j, (x, y, r, c) in enumerate(o.dabs):
            if j >= steps:
                break
            pig = k.Paint(AntiAlias=True)
            pig.setShader(
                k.GradientShader.MakeRadial(
                    (x, y),
                    r,
                    [
                        color(opacity(c, f * min(1, steps - j)))
                        for f in (1, 0.96, 0.68, 0.21, 0)
                    ],
                    [0, 0.33, 0.62, 0.85, 1],
                )
            )
            cv.drawCircle(x, y, r, pig)
        cv.restore()
        return
    if hasattr(o, "under"):
        cv.saveLayer(None, k.Paint(BlendMode=k.BlendMode.kDstOver))
        draw(cv, o)
        cv.restore()
        return
    if not hasattr(o, "axis"):
        if frac < 1 and o.w:
            m = k.PathMeasure(o.p, False)
            q = k.Path()
            lengths = [m.getLength()]
            while m.nextContour():
                lengths.append(m.getLength())
            amount = sum(lengths) * frac
            m.setPath(o.p, False)
            for length in lengths:
                m.getSegment(0, min(length, amount), q, True)
                amount -= length
                if amount <= 0:
                    break
                m.nextContour()
            draw(cv, dataclasses.replace(o, p=q))
        elif frac < 1:
            draw(cv, dataclasses.replace(o, c=opacity(o.c, frac)))
        else:
            draw(cv, o)
        return
    n = len(o.axis)
    j = min(n, max(2, int(n * frac + 0.9)))
    if j == n:
        draw(cv, o)
    else:
        a, b = o.sides
        v = o.axis[j - 1]
        t = v - o.axis[j - 2]
        t /= max(np.linalg.norm(t), 0.01)
        theta = np.linspace(0, np.pi, 11)
        tip = (
            v
            + (a[j - 1] - v) * np.cos(theta)[:, None]
            + t * o.r[j - 1] * 0.66 * np.sin(theta)[:, None]
        )
        p = polyline(np.vstack((a[:j], tip, b[:j][::-1])).tolist(), True)
        draw(cv, dataclasses.replace(o, p=p))
    for points, b, a in o.br:
        if j <= a + 1:
            continue
        if j < a + len(points):
            draw(
                cv, dataclasses.replace(b, p=polyline(points[: j - a].tolist(), False))
            )
        else:
            draw(cv, b)


def polyline(p, closed):
    return k.Path.Polygon(list(map(tuple, p)), closed)


def pool(region, c, rad, strokes, alpha=0.49, t=1, layer=4):
    region = path(region)
    if rad <= 0:
        raise ValueError("Radius must be positive")
    for d in strokes.split("|"):
        q = ptseq("M" + d.lstrip().removeprefix("M"), rad * 0.165)
        if q is None:
            raise ValueError("Empty wash gesture")
        n = len(q)
        phase = U(0, 6)
        dist = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
        o = push(layer, region, c, 0, region, weight=(dist**0.69 + 2) * t)
        o.dabs = []
        for j, (xc, yc) in enumerate(q):
            v = j / (n - 1)
            pr = 0.6 + 0.4 * math.sin(v * pi) ** 0.59
            r = rad * pr * (1 + 0.065 * math.cos(phase + v * 6.6))
            if isinstance(c, str):
                pig = c
            else:
                a, b, cols = c
                vec = np.array(b) - a
                z = np.clip(
                    np.dot([xc - a[0], yc - a[1]], vec) / np.dot(vec, vec), 0, 1
                ) * (len(cols) - 1)
                lo = min(len(cols) - 2, int(z))
                w = z - lo
                pig = "".join(
                    "%02x"
                    % round(
                        (1 - w) * int(cols[lo][u : u + 2], 16)
                        + w * int(cols[lo + 1][u : u + 2], 16)
                    )
                    for u in [0, 2, 4]
                )
            o.dabs.append((float(xc), float(yc), r, opacity(pig, pr * alpha)))


def grad(x, y, u, v, *colors):
    return ((x, y), (u, v), colors)


def cut(p, *holes):
    p = path(p)
    if holes:
        p = k.Op(p, union(*holes), k.PathOp.kDifference_PathOp)
    return p


def union(p, *parts):
    p = path(p)
    for piece in parts:
        p = k.Op(p, path(piece), k.PathOp.kUnion_PathOp)
    return p


def pencil(scale=1.0, color="3c597ec4"):
    # Independent sketch paths survive hiding the ink.
    for o in art[10]:
        if not o.w and not hasattr(o, "axis"):
            continue
        pts = o.axis if hasattr(o, "axis") else ptseq(o.p, 5 * scale)
        if pts is None:
            continue
        for _ in range(1 + (len(pts) > 36)):
            offset = np.array([U(-2.4, 2.4), U(-2, 2)]) * scale
            q = pts + offset + np.array([[U(-1, 1), U(-1, 1)] for p in pts]) * scale
            push(2, polyline(q, False), color, U(1, 1.9) * scale, o.clip, o.cut)
