"""Keep a redraw that changed nothing from rewriting the images.

A PNG's bytes depend on more than the picture: matplotlib writes its
version into every file and Pillow's zlib decides the compressed stream,
so an upgrade of either would rewrite every committed card and figure,
which git cannot delta, with nothing to see. save_png writes the file
only when its pixels changed, as long as the upgrade draws the same
pixels. Steps 06, 08, 10, 16, 17 and 18 save through it, and png_tally
gives them the count for the line they print, so a step does not say it
wrote a file it left alone.

The suffix of the path picks the format. A .png path is written as
matplotlib renders it. A .webp path (step 17's card images) is written
as lossless WebP: the same render, decoded, kept as RGB when every pixel
is opaque (RGBA otherwise), so it reads back with exactly the pixels
matplotlib drew. A lossless WebP of a card is about 60% of the PNG's
size. The picture is made RGB before it is saved because libwebp drops
an alpha channel that is opaque everywhere, so the file reads back as
RGB. The check compares the old file and the new picture as RGBA. An
opaque file reads back with alpha 255 whatever mode it was written in
(RGB here, RGBA by another encoder), so its pixels still match and it
is left alone, while a file whose transparency differs is rewritten.
The encoder settings are fixed, but another libwebp version may still
give other bytes; the pixel check leaves those files alone as it does
for PNG.

The cards and figures are set in fonts that ship with macOS (Avenir Next
in steps 16, 17 and 18, Helvetica Neue in steps 08 and 10). On a machine
without them matplotlib falls down the font list, the text sets and wraps
differently, and every image comes out changed. font_missing is the test
those five steps make before drawing; no_font_line is the one line they
print when they skip it.

Pillow is imported inside save_png, so the font test and the module
itself load where only numpy is installed (a machine that only runs
the tests).
"""

import io
from pathlib import Path

import numpy as np

_tally = {"written": 0, "unchanged": 0}


def save_png(fig, path, **savefig_kwargs):
    """fig.savefig(path, format="png", ...), except that a file already
    there with the same pixels is left alone. A path ending in .webp is
    written as lossless WebP instead (see the module docstring). Returns
    True when written."""
    from PIL import Image

    path = Path(path)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", **savefig_kwargs)
    data = buf.getvalue()
    if path.suffix.lower() == ".webp":
        return _save_webp(data, path)
    if path.exists():
        try:
            with Image.open(path) as old, Image.open(io.BytesIO(data)) as new:
                if (old.size == new.size and old.mode == new.mode
                        and np.array_equal(np.asarray(old), np.asarray(new))):
                    _tally["unchanged"] += 1
                    return False
        except OSError:
            pass          # not a readable PNG: write over it
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    _tally["written"] += 1
    return True


WEBP_OPTIONS = dict(lossless=True, quality=100, method=4)


def _save_webp(png_data, path):
    """Write the picture in png_data to path as lossless WebP, unless a
    WebP already there has the same size and the same pixels, alpha
    included."""
    from PIL import Image

    with Image.open(io.BytesIO(png_data)) as rendered:
        new = rendered.convert("RGBA") if rendered.mode != "RGB" else rendered.copy()
    if new.mode == "RGBA" and new.getextrema()[3][0] == 255:
        new = new.convert("RGB")      # opaque everywhere, as the cards are
    pixels = np.asarray(new.convert("RGBA"))
    if path.exists():
        try:
            with Image.open(path) as old:
                # the size test only saves decoding a file that cannot match
                if (old.format == "WEBP" and old.size == new.size
                        and np.array_equal(np.asarray(old.convert("RGBA")), pixels)):
                    _tally["unchanged"] += 1
                    return False
        except (OSError, ValueError):
            pass          # not a readable WebP: write over it
    out = io.BytesIO()
    new.save(out, "WEBP", exact=(new.mode == "RGBA"), **WEBP_OPTIONS)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out.getvalue())
    _tally["written"] += 1
    return True


def png_tally():
    """What save_png did since this was last asked, for a step's closing
    line: "2 files written, 36 unchanged and left alone". Starts the
    count again."""
    written, unchanged = _tally["written"], _tally["unchanged"]
    _tally["written"] = _tally["unchanged"] = 0
    return (f"{written} file{'' if written == 1 else 's'} written, "
            f"{unchanged} unchanged and left alone")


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
