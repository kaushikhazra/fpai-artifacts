"""Start a new, blank Paint canvas (Ctrl+N).

If Paint asks "Do you want to save your work?", the default is to keep the
work: Cancel, and raise UnsavedWork. Pass discard=True (CLI: --discard) to
answer "Don't save" instead. The prompt is a modal, so only filtered UIA
lookups are made while it may be open (a full tree walk freezes Paint).

Usage:  python scripts/new_canvas.py [--discard]
Import: from new_canvas import new_canvas    # returns find_paint() info
"""

import sys
import time

from PIL import ImageGrab
from pywinauto import keyboard

from find_paint import find_paint
from pencil import _Finder, _wait_for
from stroke import _Desktop

PROMPT = "Do you want to save your work?"


class UnsavedWork(Exception):
    """Paint has unsaved changes and discard was not requested."""


def _prompt(find):
    u = find.u.UIA_dll
    el = find.first(name=PROMPT, control_type=u.UIA_WindowControlTypeId)
    return el


def _button(find, name):
    return find.first(name=name, control_type=find.u.UIA_dll.UIA_ButtonControlTypeId)


def new_canvas(discard=False, timeout=5):
    info = find_paint()
    time.sleep(0.2)
    keyboard.send_keys("^n")
    find = _Finder(info["handle"])
    prompt = _wait_for(lambda: _prompt(find), 1.5, 0.1)
    if prompt:
        if not discard:
            _button(find, "Cancel").click_input()
            raise UnsavedWork("Paint has unsaved changes; kept them (Cancel).")
        _button(find, "Don’t save").click_input()
        if not _wait_for(lambda: _prompt(find) is None, timeout):
            raise RuntimeError("Save prompt did not close.")

    # Park the pointer on the title bar: over the canvas, Paint draws a
    # brush-preview dot under it, which would read as ink.
    # A real input move (SendInput), not SetCursorPos: Paint only clears the
    # preview dot when it sees the pointer leave.
    w = info["window"]
    _Desktop().move(w["left"] + w["width"] // 2, w["top"] + 8)

    def blank():
        i = find_paint(focus=False)
        v = i["canvas_visible"]
        # Skip column 0: the viewport border covers the canvas's first column.
        img = ImageGrab.grab(
            bbox=(
                v["left"] + 1,
                v["top"],
                v["left"] + v["width"],
                v["top"] + v["height"],
            ),
            all_screens=True,
        ).convert("RGB")
        return i if img.getextrema() == ((255, 255), (255, 255), (255, 255)) else None

    info = _wait_for(blank, timeout)
    if not info:
        raise RuntimeError("Canvas is not blank after New.")
    return info


if __name__ == "__main__":
    try:
        i = new_canvas(discard="--discard" in sys.argv[1:])
        print(
            f"New canvas: {i['title']}, {i['canvas']['width']}x{i['canvas']['height']}"
        )
    except (UnsavedWork, RuntimeError) as e:
        print(e, file=sys.stderr)
        sys.exit(2 if isinstance(e, UnsavedWork) else 1)
