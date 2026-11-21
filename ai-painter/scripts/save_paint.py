"""Save the current Paint picture as a PNG into this project's output/ folder.

Drives Paint through UI Automation (menu invoke + dialog controls, no mouse):
  File > Save as > PNG picture  ->  type the FULL path  ->  Save.
If Paint asks to replace an existing file, answers No, cancels, and reports it.
Never overwrites.

Usage:  python scripts/save_paint.py <name>[.png]
Exit codes: 0 saved, 1 error, 2 refused (file already exists)
Import: from save_paint import save_paint   # returns Path, raises on failure
"""

import sys
import time
from pathlib import Path

from pywinauto import Application

from find_paint import find_paint

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class AlreadyExists(Exception):
    """Paint asked to replace an existing file; we said No."""


def _target_path(name):
    if Path(name).name != name or not name.strip():
        raise ValueError(f"Give a plain file name, not a path: {name!r}")
    if not name.lower().endswith(".png"):
        name += ".png"
    return OUTPUT_DIR / name


def _wait_for(predicate, timeout, interval=0.2):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = predicate()
        if result:
            return result
        time.sleep(interval)
    return None


def save_paint(name, timeout=15):
    target = _target_path(name)
    OUTPUT_DIR.mkdir(exist_ok=True)
    before = target.stat().st_mtime_ns if target.exists() else None

    info = find_paint()
    win = (
        Application(backend="uia")
        .connect(process=info["pid"])
        .window(handle=info["handle"])
    )

    # File > Save as > PNG picture
    win.child_window(title="File", control_type="MenuItem").expand()
    win.child_window(auto_id="FileSaveAs", control_type="MenuItem").expand()
    win.child_window(title="PNG picture", control_type="MenuItem").invoke()

    # Both dialogs are class #32770; tell them apart by title.
    dlg = win.child_window(title="Save as", class_name="#32770")
    confirm = win.child_window(title="Confirm Save As", class_name="#32770")
    if not dlg.exists(timeout=timeout):
        raise RuntimeError("Save As dialog did not open.")

    # Full path, so Paint's last-used folder is irrelevant.
    name_box = dlg.child_window(auto_id="1001", control_type="Edit")
    name_box.set_edit_text(str(target))
    if name_box.get_value() != str(target):
        dlg.child_window(auto_id="2", control_type="Button").invoke()
        raise RuntimeError("Could not type the path into Save As.")
    dlg.child_window(auto_id="1", control_type="Button").invoke()

    # Either the dialog closes (saved) or a replace prompt appears.
    def outcome():
        if confirm.exists(timeout=0):
            return "confirm"
        if not dlg.exists(timeout=0):
            return "closed"
        return None

    result = _wait_for(outcome, timeout)
    if result is None:
        raise RuntimeError("Save As did not finish; dialog still open.")
    if result == "confirm":
        confirm.child_window(title="No", control_type="Button").invoke()
        dlg.child_window(auto_id="2", control_type="Button").invoke()
        raise AlreadyExists(f"{target} already exists; answered No, not overwritten.")

    # Paint writes asynchronously; wait for a real PNG to land.
    def written():
        if not target.exists() or target.stat().st_size == 0:
            return False
        if before is not None and target.stat().st_mtime_ns == before:
            return False
        with target.open("rb") as f:
            return f.read(8) == PNG_SIGNATURE

    if not _wait_for(written, timeout):
        raise RuntimeError(f"Paint reported done but no valid PNG at {target}.")
    return target


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python scripts/save_paint.py <name>[.png]", file=sys.stderr)
        sys.exit(1)
    try:
        path = save_paint(sys.argv[1])
        print(f"Saved {path} ({path.stat().st_size} bytes)")
    except AlreadyExists as e:
        print(f"Refused: {e}", file=sys.stderr)
        sys.exit(2)
    except (RuntimeError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
