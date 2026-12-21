"""
Unit tests for scripts/figure_rules.py (the "season in progress" rule and the
plain mean of correlations used by steps 08 and 10) and for the leader-line
ordering in step 08. Synthetic numbers only; no data/ needed.

Run with:  .venv/bin/python -m unittest tests.test_figure_rules -v
"""

import ast
import sys
import unittest
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import figure_rules as fr  # noqa: E402


def load_functions(script, names):
    """Compile only the named top-level functions of a numbered script, so
    the script itself (which draws charts on import) is not run."""

    tree = ast.parse((SCRIPTS / script).read_text())
    wanted = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    module = ast.Module(body=wanted, type_ignores=[])
    scope = {"np": np, "itertools": __import__("itertools")}
    exec(compile(module, script, "exec"), scope)
    return scope


class SeasonProgress(unittest.TestCase):

    FULL = {2024: 2429, 2025: 2430, 2026: 2429}

    def test_complete_season_is_not_partial(self):
        self.assertFalse(fr.season_is_partial(2026, self.FULL))

    def test_few_postponed_games_is_not_partial(self):
        self.assertFalse(fr.season_is_partial(2026, {2025: 2430, 2026: 2400}))

    def test_season_with_far_fewer_games_is_partial(self):
        self.assertTrue(fr.season_is_partial(2026, {2025: 2430, 2026: 1200}))

    def test_line_is_98_percent_of_fullest(self):
        self.assertFalse(fr.season_is_partial(2026, {2025: 1000, 2026: 980}))
        self.assertTrue(fr.season_is_partial(2026, {2025: 1000, 2026: 979}))

    def test_unknown_season_fails(self):
        with self.assertRaises(ValueError):
            fr.season_is_partial(2027, self.FULL)

    def test_empty_fails(self):
        with self.assertRaises(ValueError):
            fr.season_games_share({})

    def test_step_08_uses_it_and_never_says_in_progress_unconditionally(self):
        source = (SCRIPTS / "08_make_figures.py").read_text()
        self.assertIn("season_is_partial", source)
        self.assertNotIn("== latest_season else", source)


class PlainMean(unittest.TestCase):

    def test_plain_mean_not_fisher(self):
        values = [0.2, 0.9]
        self.assertAlmostEqual(fr.plain_mean_correlation(values), 0.55)
        fisher = np.tanh(np.mean(np.arctanh(values)))
        self.assertGreater(abs(fisher - 0.55), 0.05)

    def test_rejects_empty_and_nan(self):
        for bad in ([], [0.5, float("nan")]):
            with self.assertRaises(ValueError):
                fr.plain_mean_correlation(bad)

    def test_step_10_has_no_fisher_average(self):
        source = (SCRIPTS / "10_make_xchase_figures.py").read_text()
        self.assertNotIn("arctanh", source)
        self.assertIn("plain_mean_correlation", source)


class LeaderLines(unittest.TestCase):
    """Step 08 orders each column of names by dot height. For the 2026
    xChase+ group (Steer, McMahon, Cronenworth, Soler; names left of the
    dots) that order gives leader lines that do not cross, though two dots
    sit about 10 pixels apart so the lines look as if they do."""

    def test_height_order_has_no_crossing_on_the_2026_group(self):
        scope = load_functions("08_make_figures.py", {"stacked_label_heights"})
        rates = np.array([21.58, 26.43, 28.08, 28.59, 27.84])
        estimates = np.array([103.42, 91.84, 91.35, 90.00, 89.55])
        heights = scope["stacked_label_heights"](estimates, 4.2)
        self.assertEqual(list(np.argsort(heights)), list(np.argsort(estimates)))

        dots = [(r, e) for r, e in zip(rates, estimates)]
        ends = [(19.38, h) for h in heights]

        def side(a, b, c):
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

        crossings = 0
        for i in range(5):
            for j in range(i + 1, 5):
                a, b, c, d = dots[i], ends[i], dots[j], ends[j]
                if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                    crossings += 1
        self.assertEqual(crossings, 0)


if __name__ == "__main__":
    unittest.main()
