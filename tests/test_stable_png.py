"""Tests for scripts/stable_png.py: a figure saved twice is written once,
a changed picture is written again, and the font test tells an installed
family from a missing one.

The font test's own logic, the line a step prints and the module's
import are tested with the standard library and numpy alone (matplotlib
is stood in for), so they run wherever the other tests run. The cases
that draw need matplotlib and Pillow, which the rest of tests/ does not;
without them those cases are skipped, not failed.

    python -m unittest tests/test_stable_png.py
"""

import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import stable_png  # noqa: E402

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image, PngImagePlugin
    HAVE_DRAWING = True
except ImportError:
    HAVE_DRAWING = False


def stand_in_matplotlib(findfont):
    """sys.modules entries that make "from matplotlib import font_manager"
    give a module with this findfont, whether or not matplotlib is
    installed."""
    package = types.ModuleType("matplotlib")
    manager = types.ModuleType("matplotlib.font_manager")
    manager.findfont = findfont
    package.font_manager = manager
    return {"matplotlib": package, "matplotlib.font_manager": manager}


def figure(label="same"):
    fig = plt.figure(figsize=(2, 1), dpi=50)
    # the font matplotlib carries with it, so the picture is the same on
    # every machine
    fig.text(0.5, 0.5, label, ha="center", va="center", family="DejaVu Sans")
    return fig


@unittest.skipUnless(HAVE_DRAWING, "matplotlib and Pillow are not installed")
class TestSavePng(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.addCleanup(plt.close, "all")
        self.path = Path(self.folder.name) / "deep" / "card.png"

    def test_first_save_writes_and_makes_the_folder(self):
        self.assertTrue(stable_png.save_png(figure(), self.path, dpi=50))
        with Image.open(self.path) as picture:
            self.assertEqual(picture.size, (100, 50))

    def test_same_pixels_are_left_alone(self):
        stable_png.save_png(figure(), self.path, dpi=50)
        before = self.path.read_bytes()
        os.utime(self.path, (1, 1))
        self.assertFalse(stable_png.save_png(figure(), self.path, dpi=50))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.path.stat().st_mtime, 1)

    def test_other_bytes_same_pixels_are_left_alone(self):
        # what a matplotlib or Pillow upgrade does: another version string
        # and another compressed stream around the same picture
        stable_png.save_png(figure(), self.path, dpi=50)
        fresh = self.path.read_bytes()
        info = PngImagePlugin.PngInfo()
        info.add_text("Software", "an older matplotlib")
        with Image.open(self.path) as picture:
            picture.save(self.path, pnginfo=info, compress_level=1)
        old = self.path.read_bytes()
        self.assertNotEqual(old, fresh)
        self.assertFalse(stable_png.save_png(figure(), self.path, dpi=50))
        self.assertEqual(self.path.read_bytes(), old)

    def test_changed_picture_is_written(self):
        stable_png.save_png(figure(), self.path, dpi=50)
        before = self.path.read_bytes()
        self.assertTrue(stable_png.save_png(figure("other"), self.path, dpi=50))
        self.assertNotEqual(self.path.read_bytes(), before)

    def test_changed_size_is_written(self):
        stable_png.save_png(figure(), self.path, dpi=50)
        self.assertTrue(stable_png.save_png(figure(), self.path, dpi=60))
        with Image.open(self.path) as picture:
            self.assertEqual(picture.size, (120, 60))

    def test_changed_background_is_written(self):
        stable_png.save_png(figure(), self.path, dpi=50, facecolor="#fcfcfb")
        self.assertTrue(stable_png.save_png(figure(), self.path, dpi=50, facecolor="#1a1a19"))
        self.assertFalse(stable_png.save_png(figure(), self.path, dpi=50, facecolor="#1a1a19"))

    def test_unreadable_file_is_replaced(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"not a picture")
        self.assertTrue(stable_png.save_png(figure(), self.path, dpi=50))
        with Image.open(self.path) as picture:
            self.assertEqual(picture.format, "PNG")

    def test_path_as_text_and_tight_box(self):
        path = str(self.path)
        self.assertTrue(stable_png.save_png(figure(), path, dpi=50, bbox_inches="tight"))
        self.assertFalse(stable_png.save_png(figure(), path, dpi=50, bbox_inches="tight"))

    def test_the_tally_counts_written_and_unchanged_then_starts_again(self):
        stable_png.png_tally()
        stable_png.save_png(figure(), self.path, dpi=50)
        stable_png.save_png(figure(), self.path, dpi=50)
        stable_png.save_png(figure(), self.path, dpi=50)
        self.assertEqual(stable_png.png_tally(), "1 file written, 2 unchanged and left alone")
        self.assertEqual(stable_png.png_tally(), "0 files written, 0 unchanged and left alone")


@unittest.skipUnless(HAVE_DRAWING, "matplotlib and Pillow are not installed")
class TestFontMissingWithMatplotlib(unittest.TestCase):

    def test_bundled_font_is_found(self):
        self.assertFalse(stable_png.font_missing("DejaVu Sans"))

    def test_unknown_font_is_missing(self):
        self.assertTrue(stable_png.font_missing("No Such Font 7f3a"))


class TestFontGuard(unittest.TestCase):
    """Runs without matplotlib or Pillow."""

    def test_a_font_matplotlib_finds_is_not_missing(self):
        asked = []

        def findfont(name, **options):
            asked.append((name, options))
            return "/somewhere/AvenirNext.ttc"

        with mock.patch.dict(sys.modules, stand_in_matplotlib(findfont)):
            self.assertFalse(stable_png.font_missing("Avenir Next"))
        # the default font must not be accepted in its place
        self.assertEqual(asked, [("Avenir Next", {"fallback_to_default": False})])

    def test_a_font_matplotlib_cannot_find_is_missing(self):
        def findfont(name, **options):
            raise ValueError(f"Failed to find font {name}")

        with mock.patch.dict(sys.modules, stand_in_matplotlib(findfont)):
            self.assertTrue(stable_png.font_missing("Avenir Next"))

    def test_another_error_is_not_read_as_a_missing_font(self):
        def findfont(name, **options):
            raise RuntimeError("the font cache could not be read")

        with mock.patch.dict(sys.modules, stand_in_matplotlib(findfont)):
            with self.assertRaises(RuntimeError):
                stable_png.font_missing("Avenir Next")

    def test_the_line_names_the_font_and_the_way_round(self):
        line = stable_png.no_font_line("Avenir Next", "no terrain figures")
        self.assertTrue(line.startswith("Avenir Next is not installed here: no terrain figures"))
        self.assertIn("--any-font", line)
        self.assertNotIn("\n", line)

    def test_the_module_loads_without_matplotlib_or_pillow(self):
        # the font test and the tally are asked by steps and checks on a
        # machine with neither; only save_png needs Pillow
        code = (
            "import sys\n"
            "sys.modules['PIL'] = None\n"
            "sys.modules['matplotlib'] = None\n"
            f"sys.path.insert(0, {str(SCRIPTS)!r})\n"
            "import stable_png\n"
            "print(stable_png.png_tally())\n"
        )
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), "0 files written, 0 unchanged and left alone")


if __name__ == "__main__":
    unittest.main()
