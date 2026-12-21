"""
Unit tests for scripts/29_freeze_leak_challenger.py on made-up pairs: the
forms, the folds, the choice, the frozen file's check and the 2027 rule.
No data/ needed.

Run with:  .venv/bin/python -m unittest tests.test_leak_challenger -v
"""

import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
_spec = importlib.util.spec_from_file_location("leak_challenger", REPO / "scripts" / "29_freeze_leak_challenger.py")
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)


def made_up_pairs(hitters=120, seasons=(2021, 2022, 2023, 2024, 2025), noise=0.05, seed=0):
    """Pairs that follow the empirical Bayes form with k = 40."""

    rng = np.random.default_rng(seed)
    rows = pd.DataFrame({"batter": np.tile(np.arange(hitters), len(seasons)),
                         "season": np.repeat(seasons, hitters)})
    n = len(rows)
    rows["excess"] = rng.normal(0.15, 0.08, n)
    rows["pitches"] = rng.integers(12, 200, n)
    rows["far_off"] = rng.normal(0, 0.05, n)
    rows["pitches_next"] = rng.integers(10, 200, n)
    w = rows["pitches"] / (rows["pitches"] + 40)
    rows["target"] = -0.03 + w * rows["excess"] + (1 - w) * 0.8 * rows["far_off"] + rng.normal(0, noise, n)
    rows["next_rate"] = 0.5
    return rows


def incumbent_file():
    """Step 19's file with two hitters with leaks and one without."""

    row = lambda batter, row, leaks=np.nan, cell=(np.nan,) * 3, pitches=np.nan, excess=np.nan, pred=np.nan: {
        "season": 2026, "rank_2026": batter, "player": f"Hitter {batter}", "batter": batter, "row": row,
        "leaks": leaks, "count_group": cell[0], "pitch_group": cell[1], "region": cell[2],
        "pitches_2026": pitches, "league_rate_2026": 0.4, "excess_2026": excess, "predicted_excess_2027": pred,
        "line_intercept": -0.04, "line_slope": 0.7}
    return pd.DataFrame([
        row(1, "hitter", 2, pitches=100, excess=0.2, pred=0.10), row(1, "leak 1", cell=("two", "breaking", "down")),
        row(1, "leak 2", cell=("two", "fastball", "up")),
        row(2, "hitter", 1, pitches=20, excess=0.3, pred=0.17), row(2, "leak 1", cell=("even", "offspeed", "down")),
        row(3, "hitter", 0)])


OWN = pd.Series({(2026, 1): 0.18, (2026, 2): 0.30, (2026, 3): 0.2})
LEAGUE = pd.Series({2026: 0.22})
MODEL = {"form": "empirical_bayes", "k": 30.0, "beta": [-0.0346, 0.8684], "v0": 0.0034, "v1": 0.25}


class TestForms(unittest.TestCase):
    def test_the_line_is_step_16s_fit(self):
        p = made_up_pairs()
        slope, intercept = np.polyfit(p["excess"], p["target"], 1)
        np.testing.assert_allclose(lc.fit("line", p)["beta"], [intercept, slope])

    def test_a_known_form_is_recovered(self):
        m = lc.fit("empirical_bayes", made_up_pairs(noise=0))
        self.assertEqual(m["k"], 40)
        np.testing.assert_allclose(m["beta"], [-0.03, 0.8], atol=1e-9)

    def test_empirical_bayes_leans_on_the_far_off_rate_when_pitches_are_few(self):
        rows = pd.DataFrame({"excess": [0.2, 0.2], "pitches": [10, 10000], "far_off": [0.1, 0.1]})
        few, many = lc.predict({**MODEL, "beta": [0.0, 1.0]}, rows)
        self.assertAlmostEqual(few, 0.25 * 0.2 + 0.75 * 0.1)
        self.assertAlmostEqual(many, 0.2, places=3)

    def test_a_gap_or_an_empty_row_stops(self):
        p = made_up_pairs()
        p.loc[3, "far_off"] = np.nan
        with self.assertRaises(SystemExit):
            lc.fit("line", p)
        with self.assertRaises(SystemExit):
            lc.predict(MODEL, pd.DataFrame({"excess": [0.1], "pitches": [0], "far_off": [0.0]}))

    def test_every_form_fits_and_predicts(self):
        p = made_up_pairs()
        for form in lc.FORMS:
            self.assertTrue(np.isfinite(lc.predict(lc.fit(form, p), p)).all(), form)

    def test_the_interval_covers_about_80_percent(self):
        rng = np.random.default_rng(1)
        n = rng.integers(12, 200, 20000).astype(float)
        miss = rng.normal(0, np.sqrt(0.004 + 0.25 / n))
        v0, v1 = lc.spread(miss, n, 3)
        self.assertAlmostEqual(v0, 0.004, delta=0.0006)
        half = lc.half_width({"v0": v0, "v1": v1}, pd.DataFrame({"pitches": n}))
        self.assertAlmostEqual(lc.coverage(miss, 0, half), 0.80, delta=0.015)

    def test_the_spread_is_never_negative(self):
        n = np.array([10.0, 20, 50, 100, 200] * 4)
        for miss in (np.sqrt(n) / 100, 1 / n):
            v0, v1 = lc.spread(miss, n, 2)
            self.assertGreaterEqual(min(v0, v1), 0)


class TestFolds(unittest.TestCase):
    def test_forward_folds_train_only_on_earlier_seasons(self):
        p = made_up_pairs()
        got = lc.folds(p, "forward")
        self.assertEqual(len(got), 4)
        for train, test in got:
            self.assertLess(p["season"][train].max(), p["season"][test].min())

    def test_no_scored_row_is_in_its_own_fit(self):
        p = made_up_pairs()
        for scheme in ("forward", "left out"):
            before, _ = lc.out_of_fold("line", p, scheme)
            changed = p.copy()
            changed.loc[changed["season"] == 2025, "target"] += 5
            after, _ = lc.out_of_fold("line", changed, scheme)
            last = (p["season"] == 2025).to_numpy()
            np.testing.assert_allclose(before[last], after[last])

    def test_gain_is_zero_against_itself_and_signed(self):
        p = made_up_pairs()
        t, w = p["target"].to_numpy(), p["pitches_next"].to_numpy()
        self.assertEqual(lc.gain(t, t * 0, t * 0, w, p["batter"], draws=50), (0.0, 0.0, 0.0))
        v, low, high = lc.gain(t, t, t * 0, w, p["batter"], draws=200)
        self.assertTrue(low <= v <= high < 0)

    def test_the_interval_resamples_hitters_not_rows(self):
        p = made_up_pairs(hitters=30)
        t = np.random.default_rng(3).normal(0, 0.1, 30)[p["batter"]]     # the same miss in all five seasons
        one = p["season"] == 2021
        new, line = t * 0, t * 0 + 0.02
        whole = lc.gain(t, new, line, np.ones(len(t)), p["batter"])
        single = lc.gain(t[one], new[one], line[one], np.ones(30), p["batter"][one])
        np.testing.assert_allclose(whole, single)


class TestChoice(unittest.TestCase):
    NAMES = [f"{a} {b}" for a, b in lc.SCORES]

    def scores(self, **forms):
        return {f: dict(zip(self.NAMES, [(v, v - 1, v + width)] + [(v, v - 1, v + 1)] * 3))
                for f, (v, width) in forms.items()}

    def test_none_clear_of_zero_keeps_the_line(self):
        self.assertEqual(lc.choose(self.scores(reliability=(-2, 3)), lambda f, b: True), ("line", []))

    def test_one_worse_score_rules_a_form_out(self):
        s = self.scores(reliability=(-2, 1))
        s["reliability"]["left out unweighted"] = (0.1, -1, 1)
        self.assertEqual(lc.choose(s, lambda f, b: True)[0], "line")

    def test_the_simplest_within_noise_wins_and_error_breaks_a_tie(self):
        s = self.scores(reliability=(-3, 1), reliability_far=(-5, 1), empirical_bayes=(-4, 1))
        self.assertEqual(lc.choose(s, lambda f, b: True)[0], "empirical_bayes")
        self.assertEqual(lc.choose(s, lambda f, b: False)[0], "reliability_far")


class TestFrozenFile(unittest.TestCase):
    def rows(self):
        return lc.frozen_rows(incumbent_file(), OWN, LEAGUE, MODEL).reset_index(drop=True)

    def test_one_row_per_hitter_with_leaks_and_the_arithmetic(self):
        r = self.rows()
        self.assertEqual(list(r["batter"]), [1, 2])
        self.assertEqual(r["leak_cells"][0], "two / breaking / down; two / fastball / up")
        self.assertEqual(list(r["line_predicted_excess_2027"]), [0.10, 0.17])
        w = 20 / 50
        self.assertAlmostEqual(r["challenger_predicted_excess_2027"][1],
                               -0.0346 + w * 0.3 + (1 - w) * 0.8684 * 0.08)
        half = 1.2816 * np.sqrt(0.0034 + 0.25 / 20)
        self.assertAlmostEqual(r["high_80"][1] - r["low_80"][1], 2 * half)

    def test_a_line_that_is_not_its_own_prediction_stops(self):
        f = incumbent_file()
        f.loc[0, "predicted_excess_2027"] = 0.2
        with self.assertRaises(SystemExit):
            lc.frozen_rows(f, OWN, LEAGUE, MODEL)

    def test_a_hitter_with_no_far_off_rate_stops(self):
        with self.assertRaises(SystemExit):
            lc.frozen_rows(incumbent_file(), OWN.drop((2026, 2)), LEAGUE, MODEL)

    def test_the_check_passes_after_a_refit_and_catches_an_edit(self):
        frozen = self.rows()
        refit = lc.frozen_rows(incumbent_file(), OWN, LEAGUE, {**MODEL, "beta": [-0.05, 0.5]}).reset_index(drop=True)
        self.assertEqual(lc.frozen_problems(frozen, refit), [])
        for column, value in (("challenger_predicted_excess_2027", 0.5), ("excess_2026", 0.5),
                              ("far_off_chase_rate_2026", 0.5), ("high_80", 0.9), ("intercept", 0.0),
                              ("leak_cells", "two / breaking / up"), ("batter", 9)):
            edited = frozen.copy()
            edited.loc[1, column] = value
            self.assertTrue(lc.frozen_problems(edited, refit), column)


class TestTheRule(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(5)
        self.actual = rng.normal(0.05, 0.08, 160)
        self.n = rng.integers(10, 200, 160)
        self.ids = np.arange(160)

    def test_the_constants(self):
        self.assertEqual((lc.RULE_INTERVAL, lc.RULE_DRAWS, lc.RULE_SEED), (0.80, 10000, 2027))

    def test_a_clear_win_replaces_and_the_reverse_drops(self):
        close, far = self.actual + 0.01, self.actual + 0.08
        self.assertTrue(lc.verdict(self.actual, close, far, self.n, self.ids)["replace"])
        self.assertFalse(lc.verdict(self.actual, far, close, self.n, self.ids)["replace"])
        self.assertFalse(lc.verdict(self.actual, far, far, self.n, self.ids)["replace"])

    def test_a_win_within_noise_drops(self):
        rng = np.random.default_rng(6)
        a, b = self.actual + rng.normal(0, 0.05, 160), self.actual + rng.normal(0, 0.05, 160)
        v = lc.verdict(self.actual, a, b, self.n, self.ids)
        if v["weighted_gain"] > 0:
            v = lc.verdict(self.actual, b, a, self.n, self.ids)
        self.assertLess(v["weighted_gain"], 0)
        self.assertGreater(v["high"], 0)
        self.assertFalse(v["replace"])

    def test_a_weighted_win_that_loses_unweighted_drops(self):
        n = np.where(self.ids < 40, 400, 10)
        line = self.actual + 0.05
        new = np.where(self.ids < 40, self.actual, self.actual + 0.06)
        v = lc.verdict(self.actual, new, line, n, self.ids)
        self.assertLess(v["high"], 0)
        self.assertGreater(v["unweighted_gain"], 0)
        self.assertFalse(v["replace"])

    def test_no_true_gain_rarely_passes(self):
        rng = np.random.default_rng(8)
        s = pd.DataFrame({"actual": self.actual, "pitches_next": self.n,
                          "line": self.actual + rng.normal(0, 0.09, 160),
                          "challenger": self.actual + rng.normal(0, 0.08, 160)})
        self.assertLess(lc.pass_rate(s, true_gain=0.0, seasons=400, draws=200), 0.2)


class TestReport(unittest.TestCase):
    """The sentences follow the numbers: the same report on pairs that
    carry the form and on pairs where the line is all there is."""

    def setUp(self):
        for name, value in (("K_GRID", None), ("DRAWS", 1000), ("PASS_SEASONS", 50)):
            self.addCleanup(setattr, lc, name, getattr(lc, name))
            setattr(lc, name, value)
        lc.K_GRID = np.array([0.0, 20.0, 40.0, 80.0])

    def text(self, pairs):
        pairs = pairs.assign(player="x", far_off_rate=pairs["far_off"] + 0.2, season_next=pairs["season"] + 1)
        c = lc.compare(pairs)
        frozen = (lc.frozen_rows(incumbent_file(), OWN, LEAGUE, MODEL)
                  .assign(freeze_date="2026-12-21", made_from_commit="abc").reset_index(drop=True))
        retro = {}
        for season in (2024, 2025):
            now = pairs[pairs["season"] == season]
            before = pairs[pairs["season"] < season]
            new, line = lc.fit("empirical_bayes", before), lc.fit("line", before)
            s = pd.DataFrame({"batter": now["batter"], "actual": now["target"], "pitches_next": now["pitches_next"],
                              "challenger": lc.predict(new, now), "line": lc.predict(line, now),
                              "half": lc.half_width(new, now)})
            retro[season] = (s, lc.verdict(s["actual"], s["challenger"], s["line"], s["pitches_next"], s["batter"]))
        extra = lc.evidence(c, pairs, frozen, retro)
        self.assertFalse(lc.tidy(c, extra, retro)["value"].isna().any())
        return lc.report(c, extra, retro, frozen, MODEL, {**MODEL, "k": 35.0})

    def test_a_real_gain_is_claimed(self):
        text = self.text(made_up_pairs())
        self.assertIn(", clear of zero)", text)
        self.assertIn("It is also lower on the other three scores.", text)
        self.assertIn("The frozen numbers stand.", text)

    def test_no_gain_is_not_claimed(self):
        p = made_up_pairs(noise=0.08)
        rng = np.random.default_rng(9)
        p["target"] = -0.03 + 0.7 * p["excess"] + rng.normal(0, 0.08, len(p))
        text = self.text(p)
        self.assertNotIn(", clear of zero)", text)
        self.assertNotIn("It is also lower on the other three scores.", text)
        self.assertIn("not the frozen form; the frozen file stands", text)


class TestScoreMode(unittest.TestCase):
    """--score on a made-up folder with step 20's file for 2027 in it."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder, self.real = Path(tmp.name), lc.OUT
        lc.OUT = self.folder
        self.addCleanup(setattr, lc, "OUT", self.real)
        self.frozen = lc.frozen_rows(incumbent_file(), OWN, LEAGUE, MODEL).round(4)
        self.frozen.to_csv(self.folder / "leak_challenger_2026.csv", index=False)

    def step_20(self, **changes):
        s = pd.DataFrame({"batter": [2, 1], "season": 2026, "period": "full", "player": ["Hitter 2", "Hitter 1"],
                          "excess_2026": [0.3, 0.2], "pitches_2026": [20, 100], "pitches_2027": [30, 90],
                          "far_off_chase_rate_1": [0.3, 0.18], "predicted_excess_2027": [0.17, 0.10],
                          "actual_excess_2027": [0.12, 0.1]}).assign(**changes)
        s.to_csv(self.folder / "leak_scores_2027.csv", index=False)

    def score(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            lc.score(2026)
        return said.getvalue()

    def test_it_scores_step_20s_hitters_on_step_20s_excess(self):
        self.step_20()
        self.assertIn("THE RULE", self.score())
        out = pd.read_csv(self.folder / "leak_challenger_score_2027.csv").set_index("batter")
        self.assertEqual(out.loc[2, "actual"], 0.12)
        self.assertAlmostEqual(out.loc[2, "challenger"],
                               self.frozen.set_index("batter").loc[2, "challenger_predicted_excess_2027"], places=4)

    def test_it_stops_without_step_20_or_on_another_file(self):
        with self.assertRaisesRegex(SystemExit, "run step 20"):
            self.score()
        for changes, why in (({"period": "h1"}, "whole of 2027"), ({"predicted_excess_2027": 0.0}, "same line"),
                             ({"batter": [2, 7]}, "not in the frozen")):
            self.step_20(**changes)
            with self.assertRaisesRegex(SystemExit, why):
                self.score()


if __name__ == "__main__":
    unittest.main()
