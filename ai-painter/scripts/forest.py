"""A seeded forest of fast-style trees with depth.

Trees sit in depth bands. Further bands are smaller, higher on the canvas and
hazed toward pale blue; nearer bands are bigger, lower and full colour. Each
band has its own ground strip, drawn just before that band's trees, and the
bands are drawn back to front so near trees overlap far ones. Within a band,
strokes are grouped by colour, so each colour is picked once per band.

Every tree is planned first, measured with tree.bbox, and shifted (or shrunk)
until it lies inside the canvas with a margin.

Usage:  python scripts/forest.py [seed] [--preview out.png] [--save name.png]
Import: from forest import plan_forest
"""

import argparse
import math
import random
import time

from tree import L_GROUND, Stroke, bbox, draw, hazed, plan_tree, preview

CANVAS = (1000, 760)
MARGIN = 16  # tree outlines (incl. pen) stay this far inside the canvas
L_LAND = L_GROUND - 1  # ground strip: before the trees' own shadows

# (name, depth, tree count, size, base y, haze, ground top y, ground colour)
BANDS = [
    ("far", 2, 5, 200, 375, 0.55, 352, "#6E9A45"),
    ("mid", 1, 3, 310, 515, 0.28, 488, "#62913B"),
    ("near", 0, 2, 440, 715, 0.0, 668, "#558632"),
]


def _ground(rng, top, colour, depth, canvas, pen=64):
    """One stroke filling from a gently rolling top edge to the canvas bottom."""
    w, h = canvas
    left, right, bottom = 24, w - 24, h - 14
    phase, amp = rng.uniform(0, 2 * math.pi), rng.uniform(6, 14)
    wave = [
        (x, top + pen / 2 + amp * math.sin(phase + x / 140))
        for x in range(left, right + 1, 40)
    ]
    pts, y, go_left = list(wave), max(p[1] for p in wave) + pen * 0.8, True
    while y < bottom:
        row = [(right, y), (left, y)] if go_left else [(left, y), (right, y)]
        pts += row
        y, go_left = y + pen * 0.8, not go_left
    pts += (
        [(left, bottom), (right, bottom)]
        if go_left
        else [(right, bottom), (left, bottom)]
    )
    return Stroke(colour, pen, pts, L_LAND, depth, dense=False)


def _fit(x, y, size, seed, depth, haze, canvas):
    """Plan a tree; shift it sideways (or shrink it) until it fits the canvas."""
    w, h = canvas
    for _ in range(8):
        strokes = plan_tree(x, y, size, seed, depth=depth, haze=haze)
        l, t, r, b = bbox(strokes)
        if r - l > w - 2 * MARGIN or t < MARGIN or b > h - MARGIN:
            size *= 0.9
            continue
        if l < MARGIN:
            x += MARGIN - l
        elif r > w - MARGIN:
            x -= r - (w - MARGIN)
        else:
            return strokes, (x, y, size)
    raise ValueError(f"Tree seed {seed} will not fit the canvas.")


def plan_forest(seed=1, canvas=CANVAS):
    """Strokes for the whole forest, plus a layout list for reporting."""
    rng = random.Random(seed)
    w, _ = canvas
    strokes, layout = [], []
    for name, depth, count, size, base_y, haze, ground_top, ground in BANDS:
        strokes.append(_ground(rng, ground_top, hazed(ground, haze), depth, canvas))
        slot = (w - 2 * MARGIN) / count
        offset = rng.uniform(-0.25, 0.25)  # bands do not line up with each other
        for i in range(count):
            x = MARGIN + slot * (i + 0.5 + offset + rng.uniform(-0.15, 0.15))
            y = base_y + rng.uniform(-12, 12)
            s = size * rng.uniform(0.88, 1.1)
            tree_seed = rng.randrange(1, 10**6)
            tree, (fx, fy, fs) = _fit(x, y, s, tree_seed, depth, haze, canvas)
            strokes += tree
            layout.append(
                dict(
                    band=name,
                    seed=tree_seed,
                    x=round(fx),
                    y=round(fy),
                    size=round(fs),
                    bbox=tuple(round(v) for v in bbox(tree)),
                )
            )
    return strokes, layout


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Draw a seeded forest in Paint.")
    ap.add_argument("seed", type=int, nargs="?", default=1)
    ap.add_argument(
        "--preview", metavar="PNG", help="render offline instead of in Paint"
    )
    ap.add_argument("--save", metavar="NAME", help="save into output/ after drawing")
    a = ap.parse_args()
    strokes, layout = plan_forest(a.seed)
    for t in layout:
        print(t)
    print(f"{len(strokes)} strokes")
    if a.preview:
        preview(strokes, a.preview, CANVAS)
        print(f"preview -> {a.preview}")
    else:
        from new_canvas import new_canvas
        from save_paint import save_paint

        new_canvas()
        t0 = time.monotonic()
        stats = draw(strokes, progress=None)
        print(f"{stats}, drawn in {time.monotonic() - t0:.1f}s")
        if a.save:
            print(save_paint(a.save))
