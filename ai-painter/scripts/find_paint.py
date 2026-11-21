"""Find the Microsoft Paint window, bring it to the front, and report geometry.

Reports (all in physical screen pixels; pywinauto makes the process DPI-aware):
  - window:   the Paint top-level window rectangle
  - viewport: the scrollable area that hosts the canvas (what you can see)
  - canvas:   the drawing surface itself (UIA element automation_id="image")
  - canvas_visible: canvas clipped to the viewport (the safe area to draw in)
Each rect also has a window-relative form (offset from the window's top-left).

Usage:  python scripts/find_paint.py          # prints JSON
Import: from find_paint import find_paint     # returns the same dict
"""

import json
import sys

from pywinauto import Application


def _rect(r):
    return {"left": r.left, "top": r.top, "width": r.width(), "height": r.height()}


def _relative(rect, origin):
    return {
        **rect,
        "left": rect["left"] - origin["left"],
        "top": rect["top"] - origin["top"],
    }


def _intersect(a, b):
    left, top = max(a["left"], b["left"]), max(a["top"], b["top"])
    right = min(a["left"] + a["width"], b["left"] + b["width"])
    bottom = min(a["top"] + a["height"], b["top"] + b["height"])
    return {
        "left": left,
        "top": top,
        "width": max(0, right - left),
        "height": max(0, bottom - top),
    }


def find_paint(focus=True):
    """Locate Paint, optionally bring it to front, and return its geometry."""
    try:
        app = Application(backend="uia").connect(path="mspaint.exe", timeout=5)
    except Exception as e:
        raise RuntimeError(f"No Paint window found. Is mspaint running? ({e})")
    win = app.top_window()
    pid = win.element_info.process_id

    if focus:
        if win.is_minimized():
            win.restore()
        win.set_focus()

    window = _rect(win.rectangle())
    canvas_el = win.child_window(auto_id="image", control_type="Group")
    viewport_el = win.child_window(auto_id="scrollViewer")
    canvas = _rect(canvas_el.rectangle())
    viewport = _rect(viewport_el.rectangle())
    visible = _intersect(canvas, viewport)

    return {
        "title": win.window_text(),
        "pid": pid,
        "handle": win.handle,
        "canvas_label": canvas_el.window_text(),
        "window": window,
        "viewport": viewport,
        "canvas": canvas,
        "canvas_visible": visible,
        "relative_to_window": {
            "viewport": _relative(viewport, window),
            "canvas": _relative(canvas, window),
            "canvas_visible": _relative(visible, window),
        },
    }


if __name__ == "__main__":
    try:
        print(json.dumps(find_paint(), indent=2))
    except RuntimeError as e:
        print(e, file=sys.stderr)
        sys.exit(1)
