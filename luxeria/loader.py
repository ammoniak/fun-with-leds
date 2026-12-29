"""Reads the background animations: every .py file in a directory is one background."""
import importlib.util
import os
import re
import sys


def load_backgrounds(directory):
    """Return the render functions of all backgrounds in the directory, sorted by file name.

    Each file defines render(d, t, levels, into), and SHOW_TEXT = False if the scrolling text
    should not be drawn on top; that ends up as render.show_text. A file can also define ready(),
    which says whether it has something to show; otherwise its turn is skipped. Files whose name starts with
    "_" or "." are left out, and so is a file that fails to load, so one broken animation does
    not stop the rest.
    """
    # The animations import their helpers from the luxeria package next to this file's directory.
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.insert(0, root)
    backgrounds, names = [], []
    for filename in sorted(os.listdir(directory)):
        if not filename.endswith(".py") or filename.startswith(("_", ".")):
            continue
        name = re.sub(r"^\d+_", "", filename[:-3])  # "10_rainbow.py" -> "rainbow"
        try:
            spec = importlib.util.spec_from_file_location(f"background_{name}", os.path.join(directory, filename))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            if not callable(getattr(module, "render", None)):
                raise AttributeError("it has no render(d, t, levels, into) function")
        except Exception as e:  # whatever is wrong with the file, the others still run
            print(f"Background {filename} left out: {e!r}", flush=True)
            continue
        module.render.show_text = bool(getattr(module, "SHOW_TEXT", True))
        module.render.background_name = name
        module.render.ready = getattr(module, "ready", None)
        backgrounds.append(module.render)
        names.append(name)
    if not backgrounds:
        raise RuntimeError(f"no usable background in {directory}")
    print(f"Backgrounds: {', '.join(names)}", flush=True)
    return backgrounds
