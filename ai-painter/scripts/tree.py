"""A seeded pencil tree for Paint.

Two stages, so a forest can reuse them:
  plan_tree(x, y, size, seed) -> list[Stroke]   pure geometry, no Paint
  draw(strokes)                                 renders with pencil.py + stroke.py

(x, y) is where the trunk meets the ground, in canvas pixels; size is the
tree's total height. The seed changes the tree's shape, never its kind:
trunk lean and bend, number and angle of branches, crown shape and fullness.
Same seed, same tree.

Every Stroke carries a `layer` (back to front) so draw() can group strokes by
colour and pen size within a layer -- each colour change costs a trip through
Paint's Edit colours dialog, so a forest should plan all its trees first and
draw them together (see draw's docstring).

Usage:  python scripts/tree.py x y size seed            draw in Paint
        python scripts/tree.py x y size seed --preview out.png [--canvas WxH]
"""

import argparse
import math
import random
from dataclasses import dataclass, field

# --- palette (light comes from the upper left) -------------------------------
BARK_LIGHT = "#8B5E34"
BARK_MID = "#6B4423"
BARK_DARK = "#3E2716"
LEAF_DARK = "#1F4A1C"
LEAF_MID = "#2F7A2C"
LEAF_LIGHT = "#6FAF3C"
LEAF_DEEP = "#143212"  # texture on the shadow side
LEAF_HI = "#A2D163"  # texture on the lit side
GRASS = "#4F6B2A"
HAZE = "#BFD3E2"  # pale sky blue that distant colours fade toward

# Draw order, back to front. Each layer uses its own colour(s), so planning
# by layer means each colour is picked once per depth band.
(
    L_GROUND,
    L_LEAF_BACK,
    L_WOOD,
    L_WOOD_SHADE,
    L_LEAF_MID,
    L_LEAF_TEX,
    L_LEAF_LIGHT,
    L_LEAF_HI,
) = range(8)


@dataclass
class Stroke:
    colour: str
    pen: int  # px
    points: list = field(default_factory=list)
    layer: int = 0
    depth: float = 0.0  # for forests: larger = further back, drawn first
    dense: bool = True  # True: interpolate every few px; False: send points as given


# --- geometry helpers ---------------------------------------------------------
def _bezier(p0, p1, p2, n):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        out.append(
            (a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1])
        )
    return out


def _normal(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dy) or 1.0
    return -dy / d, dx / d  # right-hand normal (points right when going up)


def _offset(path, widths, s):
    """Shift each point sideways by s * width/2 (s in -1..1, +1 = right side)."""
    out = []
    for i, p in enumerate(path):
        q = path[min(i + 1, len(path) - 1)] if i < len(path) - 1 else p
        o = path[i - 1] if i == len(path) - 1 else p
        nx, ny = _normal(o, q) if q != o else (1.0, 0.0)
        out.append((p[0] + nx * s * widths[i] / 2, p[1] + ny * s * widths[i] / 2))
    return out


def _pen(w):
    return max(1, int(round(w)))


# --- planning -----------------------------------------------------------------
def _plan_unit(rng):
    """Plan a tree with its base at (0, 0), growing up (negative y), height ~1.

    Returns (wood, leaves, grass) in unit coordinates, plus the crown envelope.
    wood:   list of (path, widths)  -- trunk and branches as centre lines
    leaves: list of (cx, cy, r, light_score)
    """
    wood, tips = [], []

    # Trunk: quadratic curve with lean and bend; root flare at the base.
    trunk_h = rng.uniform(0.38, 0.5)
    lean = rng.uniform(-0.12, 0.12) * trunk_h
    bend = rng.uniform(-0.09, 0.09) * trunk_h
    top = (lean, -trunk_h)
    trunk = _bezier((0, 0), (lean / 2 + bend, -trunk_h / 2), top, 24)
    w0 = rng.uniform(0.055, 0.075)
    widths = []
    for i in range(len(trunk)):
        t = i / (len(trunk) - 1)
        flare = 1 + 0.45 * max(0.0, 1 - t / 0.1) ** 2
        widths.append(w0 * (1 - 0.45 * t) * flare)
    wood.append((trunk, widths))
    spread = rng.uniform(0.6, 1.15)  # <1 tall oval crown, >1 broad crown

    def grow(p, ang, length, w, depth):
        # Branches curve slightly upward and wobble a little.
        end = (p[0] + length * math.sin(ang) * spread, p[1] - length * math.cos(ang))
        mid = ((p[0] + end[0]) / 2, (p[1] + end[1]) / 2)
        sag = rng.uniform(-0.12, 0.12) * length
        ctrl = (
            mid[0] + sag * math.cos(ang),
            mid[1] + sag * math.sin(ang) - 0.08 * length,
        )
        path = _bezier(p, ctrl, end, max(4, int(length * 60)))
        ws = [w * (1 - 0.5 * i / (len(path) - 1)) for i in range(len(path))]
        wood.append((path, ws))
        if depth == 0 or length < 0.05:
            tips.append(end)
            return
        for _ in range(rng.randint(2, 3)):
            j = rng.randint(len(path) // 2, len(path) - 1)
            grow(
                path[j],
                ang + rng.choice((-1, 1)) * math.radians(rng.uniform(15, 40)),
                length * rng.uniform(0.55, 0.75),
                ws[j] * 0.65,
                depth - 1,
            )

    # Leader continues the trunk; main branches alternate sides up the trunk.
    lean_ang = math.atan2(lean, trunk_h)
    grow(
        top,
        lean_ang + math.radians(rng.uniform(-8, 8)),
        trunk_h * rng.uniform(0.45, 0.8),
        widths[-1] * 0.8,
        2,
    )
    n_main = rng.randint(3, 6)
    side = rng.choice((-1, 1))
    for k in range(n_main):
        j = int(len(trunk) * rng.uniform(0.55, 0.97))
        j = min(j, len(trunk) - 1)
        ang = lean_ang + side * math.radians(rng.uniform(22, 55))
        side = -side
        grow(
            trunk[j],
            ang,
            trunk_h * rng.uniform(0.45, 0.75),
            widths[j] * 0.55,
            rng.randint(1, 2),
        )

    # Crown envelope around the branch tips.
    xs, ys = [t[0] for t in tips], [t[1] for t in tips]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    rx = (max(xs) - min(xs)) / 2 + 0.08
    ry = (max(ys) - min(ys)) / 2 + 0.08
    fullness = rng.uniform(0.55, 1.0)
    holes = [
        (cx + rng.uniform(-0.7, 0.7) * rx, cy + rng.uniform(-0.6, 0.6) * ry)
        for _ in range(rng.randint(1, 4))
    ]
    hole_r = 0.05 + 0.08 * (1 - fullness)

    centres = []
    for tx, ty in tips:  # foliage hugs the branch tips...
        for _ in range(2):
            centres.append((tx + rng.gauss(0, 0.03), ty + rng.gauss(0, 0.03)))
    want = int(30 + 50 * fullness)  # ...and fills the crown body
    tries = 0
    while want and tries < 2000:
        tries += 1
        u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
        if u * u + v * v <= 1:
            centres.append((cx + u * rx * 0.9, cy + v * ry * 0.9))
            want -= 1
    leaves = []
    for x, y in centres:
        if any(math.hypot(x - hx, y - hy) < hole_r for hx, hy in holes):
            continue
        light = -0.6 * (x - cx) / rx - 0.8 * (y - cy) / ry + rng.gauss(0, 0.3)
        leaves.append((x, y, rng.uniform(0.035, 0.06), light))

    grass = [
        (rng.uniform(-2.2, 2.2) * w0, rng.uniform(0.01, 0.035), rng.uniform(-0.4, 0.4))
        for _ in range(rng.randint(8, 14))
    ]
    return wood, leaves, grass, w0


def _scribble(rng, cx, cy, r, step):
    """Loopy pencil foliage: small loops riding a wandering centre."""
    pts = []
    qx, qy = cx + rng.uniform(-0.3, 0.3) * r, cy + rng.uniform(-0.3, 0.3) * r
    theta = rng.uniform(0, 2 * math.pi)
    rho = r * rng.uniform(0.3, 0.45)
    heading = rng.uniform(0, 2 * math.pi)
    n = int(rng.uniform(5, 8) * 2 * math.pi * rho / step)
    for _ in range(max(n, 12)):
        theta += step / rho
        heading += rng.uniform(-0.6, 0.6)
        qx += math.cos(heading) * step * 0.35
        qy += math.sin(heading) * step * 0.35
        if math.hypot(qx - cx, qy - cy) > 0.6 * r:  # steer back toward the middle
            heading = math.atan2(cy - qy, cx - qx)
        pts.append((qx + rho * math.cos(theta), qy + rho * math.sin(theta)))
    return pts


PENS = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64)


def _q(w):
    """Snap a pen width to the few sizes we use (log-nearest), so the slider
    cache stays small and strokes share pencil changes."""
    w = max(1.0, w)
    return min(PENS, key=lambda p: abs(math.log(p / w)))


def _ring(cx, cy, r, a0=0.0, spacing=10):
    n = max(8, math.ceil(2 * math.pi * r / spacing))
    return [
        (
            cx + r * math.cos(a0 + 2 * math.pi * i / n),
            cy + r * math.sin(a0 + 2 * math.pi * i / n),
        )
        for i in range(n + 1)
    ]


def _disc(cx, cy, R, pen):
    """One stroke that fills a disc of radius R with a round pen: rings inward."""
    pts, r = [], R - pen / 2
    while r > pen * 0.25:
        pts += _ring(cx, cy, r)
        r -= pen * 0.9
    pts.append((cx, cy))
    return pts if len(pts) > 1 else [(cx, cy), (cx + 0.5, cy)]


def _loops(rng, cx, cy, r, turns=1.5, spacing=4):
    """A short curly leaf mark: small loops drifting a little."""
    pts, a = [], rng.uniform(0, 2 * math.pi)
    rho = r * rng.uniform(0.5, 0.8)
    n = max(8, int(turns * 2 * math.pi * rho / spacing))
    drift = rng.uniform(0, 2 * math.pi)
    for i in range(n + 1):
        t = i / n
        a += turns * 2 * math.pi / n
        ox, oy = math.cos(drift) * r * t * 0.8, math.sin(drift) * r * t * 0.8
        pts.append((cx + ox + rho * math.cos(a), cy + oy + rho * math.sin(a)))
    return pts


def _sparse(path, n):
    """Keep about n points of a smooth path (always its ends)."""
    if len(path) <= n:
        return list(path)
    idx = sorted({round(i * (len(path) - 1) / (n - 1)) for i in range(n)})
    return [path[i] for i in idx]


def hazed(colour, haze):
    """Atmospheric perspective: mix a colour toward pale sky blue (0..1)."""
    if not haze:
        return colour
    a = [int(colour[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(HAZE[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (q - p) * haze):02X}" for p, q in zip(a, b))


def plan_tree(x, y, size, seed, depth=0.0, style="fast", haze=0.0):
    """Strokes for one tree: base at canvas (x, y), total height `size` px.

    style="fast" (default): big marks for masses, sparse points, few pen sizes.
    style="scribble": the original all-loops look (slow: ~12 min per tree).
    Both share the same seeded skeleton, so the same seed is the same tree.
    haze: 0 = full colour (near), toward 1 = paler and bluer (far away).
    """
    strokes = _plan_tree(x, y, size, seed, depth, style)
    for s in strokes:
        s.colour = hazed(s.colour, haze)
    return strokes


def _plan_tree(x, y, size, seed, depth, style):
    rng = random.Random(seed)
    wood, leaves, grass, w0 = _plan_unit(rng)

    # Scale so the tree's real height (incl. foliage) is `size`.
    top = min(
        min(p[1] for path, _ in wood for p in path), min(l[1] - l[2] for l in leaves)
    )
    k = size / -top
    render = _fast if style == "fast" else _scribble_style
    return render(rng, wood, leaves, grass, w0, k, x, y, size, depth)


def _clump(rng, cx, cy, R, pen):
    """One stroke for a leaf clump of radius R: a zigzag rim (a thick round pen
    turns each outer vertex into a leafy lobe), then rings inward to fill."""
    pts = []
    lobes = max(5, round(2 * math.pi * R / (pen * 1.4)))
    a0 = rng.uniform(0, 2 * math.pi)
    for i in range(2 * lobes + 1):
        a = a0 + math.pi * i / lobes
        r = R - pen / 2 if i % 2 == 0 else R - pen * rng.uniform(0.9, 1.3)
        r *= rng.uniform(0.93, 1.0) if i % 2 == 0 else 1.0
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    r = R - pen * 1.6
    while r > pen * 0.3:
        pts += _ring(cx, cy, r, a0)
        r -= pen * 0.9
    pts.append((cx, cy))
    return pts


def _ellipse(cx, cy, rx, ry, pen):
    """One stroke filling a flat ellipse (ry small): its ring plus a centre line."""
    ax, ay = max(0.5, rx - pen / 2), max(0.0, ry - pen / 2)
    n = max(12, math.ceil(2 * math.pi * ax / 12))
    ring = [
        (
            cx + ax * math.cos(2 * math.pi * i / n),
            cy + ay * math.sin(2 * math.pi * i / n),
        )
        for i in range(n + 1)
    ]
    return ring + [(cx - ax, cy), (cx + ax, cy)]


def _fast(rng, wood, leaves, grass, w0, k, x, y, size, depth):
    strokes = []

    def tx(p):
        return (x + p[0] * k, y + p[1] * k)

    def add(colour, pen, pts, layer, canvas=False):
        pts = pts if canvas else [tx(p) for p in pts]
        strokes.append(Stroke(colour, _q(pen), pts, layer, depth, dense=False))

    def at(c, a, d):
        return (c[0] + math.cos(a) * d, c[1] + math.sin(a) * d)

    # Ground: a filled flat shadow ellipse, a few grass blades.
    pen = _q(size / 80)
    add(
        GRASS,
        pen,
        _ellipse(x + w0 * 0.5 * k, y + 0.004 * k, w0 * 2.6 * k, 0.012 * k, pen),
        L_GROUND,
        True,
    )
    for bx, h, slant in grass:
        add(GRASS, 2, [(bx, 0.005), (bx + slant * h, -h)], L_GROUND)

    # Back leaf mass: dark lobed clumps, shifted down-right (the shadow side).
    back_pen = _q(size / 40)
    for cx, cy, r, light in leaves:
        c = tx((cx + r * 0.2, cy + r * 0.2))
        add(
            LEAF_DARK,
            back_pen,
            _clump(rng, c[0], c[1], r * 1.25 * k, back_pen),
            L_LEAF_BACK,
            True,
        )

    # Trunk: three thick body strokes, flared roots, one lit and one shade line.
    trunk, ws = wood[0]
    tr, tw = _sparse(trunk, 7), _sparse(ws, 7)
    body = _q(w0 * k / 2.2)
    for s in (-0.5, 0.0, 0.5):
        add(BARK_MID, body, _offset(tr, tw, s), L_WOOD)
    for s in (-1, 1):
        add(BARK_MID, body * 0.7, [(s * w0 * 0.25, -0.05), (s * w0 * 0.7, 0.0)], L_WOOD)
    line = _q(w0 * k / 5)
    add(BARK_LIGHT, line, _offset(tr[:-1], tw[:-1], -0.55), L_WOOD)
    add(BARK_DARK, line, _offset(tr, tw, 0.6), L_WOOD_SHADE)
    for _ in range(rng.randint(3, 5)):  # bark marks
        s = rng.uniform(-0.3, 0.5)
        a = rng.randint(0, len(trunk) - 8)
        add(
            BARK_DARK,
            2,
            _offset(_sparse(trunk[a : a + 7], 3), _sparse(ws[a : a + 7], 3), s),
            L_WOOD_SHADE,
        )

    # Branches: one stroke each, a shade line on the thick ones.
    for path, bws in wood[1:]:
        pen = _q(max(bws) * k)
        pts = _sparse(path, 5)
        add(BARK_MID, pen, pts, L_WOOD)
        if pen >= 8:
            add(BARK_DARK, pen / 3, _offset(pts, _sparse(bws, 5), 0.45), L_WOOD_SHADE)

    # Mid leaf mass where light reaches; a few deep-green leaf arcs on its shadow rim.
    mid_pen, tex_pen = _q(size / 55), _q(size / 320)
    for cx, cy, r, light in leaves:
        if light > -0.1:
            c = tx((cx, cy))
            add(
                LEAF_MID,
                mid_pen,
                _clump(rng, c[0], c[1], r * 0.9 * k, mid_pen),
                L_LEAF_MID,
                True,
            )
            for _ in range(rng.randint(1, 2)):
                p = at(c, math.radians(rng.uniform(0, 110)), r * 0.65 * k)
                add(
                    LEAF_DEEP,
                    tex_pen,
                    _loops(rng, p[0], p[1], r * 0.18 * k, turns=0.7),
                    L_LEAF_TEX,
                    True,
                )

    # Lit tops: small light clumps on the upper left, a highlight arc on each.
    light_pen = _q(size / 80)
    for cx, cy, r, light in leaves:
        if light > 0.6:
            c = tx((cx - r * 0.2, cy - r * 0.2))
            add(
                LEAF_LIGHT,
                light_pen,
                _clump(rng, c[0], c[1], r * 0.55 * k, light_pen),
                L_LEAF_LIGHT,
                True,
            )
            p = at(c, math.radians(rng.uniform(200, 250)), r * 0.3 * k)
            add(
                LEAF_HI,
                tex_pen,
                _loops(rng, p[0], p[1], r * 0.15 * k, turns=0.7),
                L_LEAF_HI,
                True,
            )
    return strokes


def _scribble_style(rng, wood, leaves, grass, w0, k, x, y, size, depth):
    def tx(p):
        return (x + p[0] * k, y + p[1] * k)

    strokes = []
    add = lambda colour, pen, pts, layer: strokes.append(
        Stroke(colour, _pen(pen), [tx(p) for p in pts], layer, depth)
    )

    # Ground: a flat shadow hatched under the trunk, plus a few grass blades.
    shadow_rx, shadow_ry = w0 * 2.6, 0.012
    hatch = []
    for i in range(9):
        v = -1 + 2 * i / 8
        half = shadow_rx * math.sqrt(1 - v * v) + 1e-6
        row = [(-half, v * shadow_ry), (half, v * shadow_ry)]
        hatch += row if i % 2 == 0 else row[::-1]
    add(GRASS, size / 200, [(px + w0 * 0.6, py) for px, py in hatch], L_GROUND)
    for gx, h, slant in grass:
        add(GRASS, size / 300, [(gx, 0.005), (gx + slant * h, -h)], L_GROUND)

    # Wood: lit left side, mid body, shaded right side, bark lines on the trunk.
    leaf_pen = size / 120
    for n, (path, ws) in enumerate(wood):
        w_px = max(ws) * k
        if w_px < 3:
            add(BARK_MID, max(1, w_px), path, L_WOOD)
            continue
        strands = max(2, math.ceil(w_px / max(3, w_px / 4)))
        pen = w_px / strands * 1.6
        for i in range(strands):
            s = -1 + (2 * i + 1) / strands  # -1 left .. +1 right
            colour = BARK_LIGHT if s < -0.3 else BARK_DARK if s > 0.4 else BARK_MID
            layer = L_WOOD_SHADE if colour == BARK_DARK else L_WOOD
            add(colour, pen, _offset(path, ws, s * 0.75), layer)
        if n == 0:  # bark texture on the trunk
            for _ in range(rng.randint(4, 7)):
                s = rng.uniform(-0.5, 0.6)
                a = rng.randint(0, len(path) // 2)
                b = min(len(path), a + rng.randint(4, 9))
                add(
                    BARK_DARK,
                    max(1, size / 400),
                    _offset(path[a:b], ws[a:b], s),
                    L_WOOD_SHADE,
                )

    # Foliage: dark mass behind (shifted down-right), then mid, then lit tops.
    step = 3 / k  # ~3 canvas px between scribble points
    for cx, cy, r, light in leaves:
        add(
            LEAF_DARK,
            leaf_pen * 1.3,
            _scribble(rng, cx + r * 0.2, cy + r * 0.2, r * 1.25, step),
            L_LEAF_BACK,
        )
    # Shadow side (lower right) stays dark green; light only reaches the top-left.
    for cx, cy, r, light in leaves:
        if light > -0.1:
            add(LEAF_MID, leaf_pen, _scribble(rng, cx, cy, r * 0.85, step), L_LEAF_MID)
        if light > 0.6:
            add(
                LEAF_LIGHT,
                leaf_pen * 0.8,
                _scribble(rng, cx - r * 0.2, cy - r * 0.2, r * 0.6, step),
                L_LEAF_LIGHT,
            )
    return strokes


def bbox(strokes):
    """(left, top, right, bottom) including pen width."""
    xs = [p[0] - s.pen / 2 for s in strokes for p in s.points] + [
        p[0] + s.pen / 2 for s in strokes for p in s.points
    ]
    ys = [p[1] - s.pen / 2 for s in strokes for p in s.points] + [
        p[1] + s.pen / 2 for s in strokes for p in s.points
    ]
    return min(xs), min(ys), max(xs), max(ys)


# --- rendering ----------------------------------------------------------------
def order(strokes):
    """Back to front: depth (far first), then layer; grouped by colour and pen
    inside each (depth, layer) so the pencil changes as rarely as possible.
    A forest can pass strokes from many trees; give trees in the same depth
    band the same depth and they share pencil changes."""
    return sorted(strokes, key=lambda s: (-s.depth, s.layer, s.colour, s.pen))


def draw(strokes, progress=print):
    """Draw strokes in Paint with the Pencil.

    Returns {"colour_picks", "size_changes", "strokes"}. Pass every tree of a
    forest in one call so ordering can share pencil changes across trees.
    """
    from find_paint import find_paint
    from pencil import Pencil
    from stroke import STEP, stroke

    info = find_paint()
    pen = Pencil(info)
    sizes = 0
    seq = order(strokes)
    for i, s in enumerate(seq):
        if (s.colour, s.pen) != (pen.colour, pen.size):
            sizes += s.pen != pen.size
            pen.set(s.colour, s.pen)
            if progress:
                progress(f"[{i}/{len(seq)}] pencil {s.colour} {s.pen}px")
        if s.dense:
            stroke(s.points, info, step=STEP, delay=0.004, settle=0.05)
        else:
            stroke(s.points, info, step=None, delay=0.001, settle=0.01)
    return {"colour_picks": pen.dialogs, "size_changes": sizes, "strokes": len(seq)}


def preview(strokes, path, canvas=(1000, 760)):
    """Render strokes offline (round pen, like Paint's pencil) to a PNG."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", canvas, "white")
    d = ImageDraw.Draw(img)
    for s in order(strokes):
        pts = [(round(x), round(y)) for x, y in s.points]
        d.line(pts, fill=s.colour, width=s.pen, joint="curve")
        r = s.pen / 2
        for x, y in (pts[0], pts[-1]):
            d.ellipse((x - r, y - r, x + r, y + r), fill=s.colour)
    img.save(path)
    return img


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Draw a seeded pencil tree in Paint.")
    ap.add_argument("x", type=float, help="trunk base x (canvas px)")
    ap.add_argument("y", type=float, help="trunk base y (canvas px)")
    ap.add_argument("size", type=float, help="tree height (px)")
    ap.add_argument("seed", type=int)
    ap.add_argument(
        "--preview", metavar="PNG", help="render offline instead of in Paint"
    )
    ap.add_argument("--canvas", default="1000x760", help="preview canvas WxH")
    a = ap.parse_args()
    strokes = plan_tree(a.x, a.y, a.size, a.seed)
    print(f"{len(strokes)} strokes, bbox {tuple(round(v) for v in bbox(strokes))}")
    if a.preview:
        w, h = (int(v) for v in a.canvas.split("x"))
        preview(strokes, a.preview, (w, h))
        print(f"preview -> {a.preview}")
    else:
        print(draw(strokes))
