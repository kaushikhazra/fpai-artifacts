"""Select Paint's Pencil tool and set its colour and size.

Colour: any hex colour (#RRGGBB or RRGGBB), set through Edit colours, so it
        is not limited to the palette swatches. Lands in Colour 1 (what the
        pencil draws with on a left-button drag).
Size:   in pixels. Paint's size slider is non-linear (1..248 px with gaps above
        23 px), so the slider is searched for the closest size Paint offers;
        the size actually set is reported.

!! Edit colours is a modal dialog. While it is open, walking Paint's UI
!! Automation tree (pywinauto descendants()/child_window()) freezes Paint.
!! So the colour is set with the keyboard only, no UIA while the dialog is
!! open (see _set_colour), and Paint is kept maximised.

Usage:  python scripts/pencil.py <colour> <size_px>    e.g. pencil.py "#FF0000" 10
Import: from pencil import pencil       # returns the verified state as a dict
"""

import json
import re
import sys
import time

import win32con
import win32gui
from PIL import ImageGrab
from pywinauto import keyboard
from pywinauto.controls.uiawrapper import UIAWrapper
from pywinauto.uia_defines import IUIA
from pywinauto.uia_element_info import UIAElementInfo

from find_paint import find_paint


def _parse_hex(colour):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", colour.strip())
    if not m:
        raise ValueError(f"Colour must be #RRGGBB, got {colour!r}")
    h = m.group(1).upper()
    return "#" + h, tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _wait_for(predicate, timeout, interval=0.2):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = predicate()
        if result:
            return result
        time.sleep(interval)
    return None


class _Finder:
    """Single filtered UIA lookups under one window -- safe while a modal is open."""

    def __init__(self, handle):
        self.u = IUIA()
        self.root = self.u.iuia.ElementFromHandle(handle)

    def first(self, **props):
        ids = {
            "auto_id": self.u.UIA_dll.UIA_AutomationIdPropertyId,
            "name": self.u.UIA_dll.UIA_NamePropertyId,
            "control_type": self.u.UIA_dll.UIA_ControlTypePropertyId,
        }
        conds = [
            self.u.iuia.CreatePropertyCondition(ids[k], v) for k, v in props.items()
        ]
        cond = conds[0]
        for c in conds[1:]:
            cond = self.u.iuia.CreateAndCondition(cond, c)
        el = self.root.FindFirst(self.u.tree_scope["descendants"], cond)
        return UIAWrapper(UIAElementInfo(el)) if el else None


def _front_maximised(handle):
    """Bring Paint to the front, maximised, without UI Automation.
    Maximised matters: in a small window the ribbon folds and the Alt key tips
    lead somewhere else (Alt, E opened the Colours group instead)."""
    win32gui.ShowWindow(handle, win32con.SW_MAXIMIZE)
    win32gui.SetForegroundWindow(handle)
    time.sleep(0.5)


def _set_colour(colour1, edit_button, handle, hex_code, timeout=10):
    """Set Colour 1 to hex_code through Edit colours, with the keyboard only.

    !! Any UI Automation question while Edit colours is open can time out and
    !! freeze Paint (21 Nov 2026: FindFirst for OK threw COMError -2146233083,
    !! then Paint hung, and it never hangs for a person using it by hand). So
    !! this uses only keys, his route: Alt, E, C opens the dialog; Tab twice
    !! reaches the hex box; type; Enter is OK. Whether the colour landed is
    !! checked by the caller from the Colour 1 swatch pixel, not through UIA.
    """
    colour1.select()  # Edit colours edits the active slot (no dialog open yet)
    _front_maximised(handle)
    keyboard.send_keys("{VK_MENU}")
    time.sleep(0.5)
    keyboard.send_keys("e")
    time.sleep(0.5)
    keyboard.send_keys("c")
    time.sleep(1.0)  # dialog opens
    keyboard.send_keys("{TAB}{TAB}")
    time.sleep(0.6)  # typing too soon after the tabs is lost
    keyboard.send_keys("^a")
    time.sleep(0.2)
    keyboard.send_keys(hex_code.lstrip("#").lower(), pause=0.03)
    time.sleep(0.4)
    keyboard.send_keys("{ENTER}")
    time.sleep(0.6)


class Pencil:
    """A pencil you change many times, fast.

    Paint's controls are looked up once with native filtered UIA searches
    (pywinauto's child_window walks the whole tree on every call, ~1 s each),
    the slider position for each width is cached for the process lifetime,
    and anything already in the requested state is not touched again.
    """

    _slider_for_px = {}  # px -> slider value, shared by all instances

    def __init__(self, info=None):
        self.info = info or find_paint()
        self.handle = self.info["handle"]
        self.find = _Finder(self.handle)
        ct = self.find.u.UIA_dll
        self.button = self.find.first(auto_id="PencilTool")
        self.slider = self.find.first(
            name="Size", control_type=ct.UIA_SliderControlTypeId
        )
        self.edit = self.find.first(
            name="Edit colours", control_type=ct.UIA_ButtonControlTypeId
        )
        self.canvas = self.find.first(auto_id="image")
        radios = self.find.root.FindAll(
            self.find.u.tree_scope["descendants"],
            self.find.u.iuia.CreatePropertyCondition(
                ct.UIA_ControlTypePropertyId, ct.UIA_RadioButtonControlTypeId
            ),
        )
        self.colour1 = next(
            UIAWrapper(UIAElementInfo(radios.GetElement(i)))
            for i in range(radios.Length)
            if radios.GetElement(i).CurrentName.startswith("Colour 1")
        )
        self.colour = None
        self.size = None
        self.dialogs = 0

    def _swatch(self):
        r = self.colour1.rectangle()
        cx, cy = (r.left + r.right) // 2, (r.top + r.bottom) // 2
        return ImageGrab.grab(bbox=(cx, cy, cx + 1, cy + 1), all_screens=True).getpixel(
            (0, 0)
        )[:3]

    def _ensure_tool(self):
        if self.button.get_toggle_state() == 0:
            self.button.toggle()
            if not _wait_for(lambda: "Pencil" in self.canvas.window_text(), 5):
                raise RuntimeError("Pencil not selected.")
            self.size = None  # each tool keeps its own size

    def _px(self):
        return int(self.slider.iface_value.CurrentValue.split()[0])

    def _set_size(self, target):
        cache = Pencil._slider_for_px
        if target in cache:
            self.slider.set_value(cache[target])
            if self._px() == target:
                return target
        rv = self.slider.iface_range_value
        lo, hi = int(rv.CurrentMinimum), int(rv.CurrentMaximum)
        seen = {}

        def px_at(v):
            if v not in seen:
                self.slider.set_value(v)
                seen[v] = self._px()
                cache.setdefault(seen[v], v)
            return seen[v]

        a, b = lo, hi
        while a < b:
            mid = (a + b) // 2
            if px_at(mid) < target:
                a = mid + 1
            else:
                b = mid
        best = min({a, max(lo, a - 1)}, key=lambda v: (abs(px_at(v) - target), v))
        self.slider.set_value(best)
        cache[target] = best  # nearest available, so the next request is one call
        return self._px()

    def set(self, colour, size_px):
        """Pick colour (any #RRGGBB) and size; returns the size Paint actually set."""
        hex_code, rgb = _parse_hex(colour)
        if size_px < 1:
            raise ValueError("Size must be at least 1 px.")
        self._ensure_tool()
        if hex_code != self.colour:
            self.colour1.select()
            for attempt in range(2):
                if self._swatch() == rgb:
                    break
                _set_colour(self.colour1, self.edit, self.handle, hex_code)
                self.dialogs += 1
                if _wait_for(lambda: self._swatch() == rgb, 3, 0.05):
                    break
                keyboard.send_keys(
                    "{ESC}"
                )  # a dialog left open; close it, try once more
                time.sleep(0.5)
            else:
                raise RuntimeError(f"Colour 1 is {self._swatch()}, wanted {rgb}.")
            self.colour = hex_code
        if size_px != self.size:
            self.size = size_px
            self.actual = self._set_size(size_px)
        return self.actual


def pencil(colour, size_px):
    hex_code, rgb = _parse_hex(colour)
    if size_px < 1:
        raise ValueError("Size must be at least 1 px.")

    p = Pencil()
    actual_size = p.set(colour, size_px)

    # Verify from Paint's own controls.
    state = {
        "tool": p.canvas.window_text(),
        "pencil_pressed": p.button.get_toggle_state() == 1,
        "colour_requested": hex_code,
        "colour1_label": p.colour1.window_text(),
        "colour1_swatch_rgb": p._swatch(),
        "size_requested_px": size_px,
        "size_slider": p.slider.iface_value.CurrentValue,
    }
    problems = []
    if not state["pencil_pressed"] or "Pencil" not in state["tool"]:
        problems.append("pencil not active")
    if state["colour1_swatch_rgb"] != rgb:
        problems.append(f"swatch is {state['colour1_swatch_rgb']}, wanted {rgb}")
    if actual_size != size_px:
        state["size_note"] = f"Paint has no {size_px} px; nearest is {actual_size} px"
    if problems:
        raise RuntimeError("; ".join(problems) + f" -- {state}")
    return state


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print('Usage: python scripts/pencil.py "#RRGGBB" <size_px>', file=sys.stderr)
        sys.exit(1)
    try:
        print(json.dumps(pencil(sys.argv[1], int(sys.argv[2])), indent=2))
    except (RuntimeError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
