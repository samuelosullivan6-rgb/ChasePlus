"""Keep a redraw that changed nothing from rewriting the images.

A PNG's bytes depend on more than the picture: matplotlib writes its
version into every file and Pillow's zlib decides the compressed stream,
so an upgrade of either would rewrite every committed card and figure
(about 37 MB that git cannot delta) with nothing to see. save_png
writes the file only when its pixels changed. Steps 06, 08, 10, 16, 17
and 18 save through it.

The cards and figures are set in fonts that ship with macOS (Avenir Next
in steps 16, 17 and 18, Helvetica Neue in steps 08 and 10). On a machine
without them matplotlib falls down the font list, the text sets and wraps
differently, and every image comes out changed. font_missing is the test
those five steps make before drawing; no_font_line is the one line they
print when they skip it.
"""

import io
from pathlib import Path

import numpy as np
from PIL import Image


def save_png(fig, path, **savefig_kwargs):
    """fig.savefig(path, format="png", ...), except that a file already
    there with the same pixels is left alone. Returns True when written."""
    path = Path(path)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", **savefig_kwargs)
    data = buf.getvalue()
    if path.exists():
        try:
            with Image.open(path) as old, Image.open(io.BytesIO(data)) as new:
                if (old.size == new.size and old.mode == new.mode
                        and np.array_equal(np.asarray(old), np.asarray(new))):
                    return False
        except OSError:
            pass          # not a readable PNG: write over it
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def font_missing(name):
    """True when matplotlib cannot find this font family on this machine."""
    from matplotlib import font_manager
    try:
        font_manager.findfont(name, fallback_to_default=False)
    except ValueError:
        return True
    return False


def no_font_line(name, skipped):
    """What a step prints when it skips its drawing for want of a font."""
    return (f"{name} is not installed here: {skipped}. The committed pictures are set in it "
            "and another font would change every one (--any-font draws them anyway).")
