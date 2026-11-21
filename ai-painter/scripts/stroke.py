"""Draw one continuous stroke in Paint through a path of canvas points.

Paint only paints when it sees the mouse really move with the left button
held; teleporting the cursor gives a single dot. So this uses SendInput:
LEFTDOWN, a stream of small MOVE|ABSOLUTE|VIRTUALDESK moves a few ms apart,
then LEFTUP. Coordinates are normalised over the whole virtual desktop
(Paint may be on a secondary monitor, with negative coordinates).

Points are canvas pixels: (0, 0) is the canvas top-left, at Paint's current
zoom as reported by find_paint. Every point must sit inside the visible
canvas with a margin -- a stroke starting on the edge grabs a resize handle.
Uses whatever tool/colour/size is active (see pencil.py).

Usage:  python scripts/stroke.py x1,y1 x2,y2 [x3,y3 ...]
Import: from stroke import stroke, canvas_size
"""

import ctypes
import math
import sys
import time
from ctypes import wintypes

from find_paint import find_paint  # importing pywinauto makes us DPI-aware

MARGIN = 12  # px kept clear of the visible canvas edge
STEP = 3  # px between interpolated moves
DELAY = 0.004  # s between moves

INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000
SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN = 76, 77
SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN = 78, 79


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
    ]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("_pad", ctypes.c_byte * 32)]

    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)


def _send(flags, x=0, y=0):
    inp = INPUT(type=INPUT_MOUSE)
    inp.mi = MOUSEINPUT(x, y, 0, flags, 0, None)
    if _user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)) != 1:
        raise ctypes.WinError(ctypes.get_last_error())


class _Desktop:
    def __init__(self):
        m = _user32.GetSystemMetrics
        self.x, self.y = m(SM_XVIRTUALSCREEN), m(SM_YVIRTUALSCREEN)
        self.w, self.h = m(SM_CXVIRTUALSCREEN), m(SM_CYVIRTUALSCREEN)

    def move(self, sx, sy, extra=0):
        nx = round((sx - self.x) * 65535 / (self.w - 1))
        ny = round((sy - self.y) * 65535 / (self.h - 1))
        _send(
            MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK | extra,
            nx,
            ny,
        )


def _densify(points, step):
    """Interpolate so consecutive points are at most `step` px apart."""
    out = [points[0]]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / step))
        out += [
            (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)
        ]
    return out


def canvas_size():
    """(width, height) of the visible canvas in canvas pixels."""
    v = find_paint(focus=False)["canvas_visible"]
    return v["width"], v["height"]


def stroke(points, info=None, step=STEP, delay=DELAY, settle=0.05):
    """Draw one stroke through canvas-relative points. Returns screen points used.

    step:   interpolate to at most this many px between moves; None sends the
            points as given (Paint joins consecutive moves with straight lines,
            so straight runs need only their ends).
    delay:  pause between moves. settle: pause around button down/up.
    """
    if len(points) < 2:
        raise ValueError("A stroke needs at least two points.")
    info = info or find_paint()  # also brings Paint to the front
    canvas, vis = info["canvas"], info["canvas_visible"]

    screen = []
    for x, y in points:
        sx, sy = canvas["left"] + x, canvas["top"] + y
        if not (
            vis["left"] + MARGIN <= sx <= vis["left"] + vis["width"] - 1 - MARGIN
            and vis["top"] + MARGIN <= sy <= vis["top"] + vis["height"] - 1 - MARGIN
        ):
            raise ValueError(
                f"Point ({x}, {y}) is outside the visible canvas "
                f"(keep {MARGIN} px clear of the edge)."
            )
        screen.append((sx, sy))

    desk = _Desktop()
    path = _densify(screen, step) if step else screen
    desk.move(*path[0])
    time.sleep(settle)
    _send(MOUSEEVENTF_LEFTDOWN)
    try:
        time.sleep(settle * 0.6)
        for p in path[1:]:
            desk.move(*p)
            time.sleep(delay)
    finally:
        time.sleep(settle * 0.6)
        _send(MOUSEEVENTF_LEFTUP)  # never leave the button held
    time.sleep(settle)
    return screen


if __name__ == "__main__":
    try:
        pts = [tuple(float(v) for v in a.split(",")) for a in sys.argv[1:]]
        stroke(pts)
        print(f"Drew stroke through {len(pts)} points.")
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
