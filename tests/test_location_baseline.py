"""
Unit tests for scripts/31_check_location_baseline.py on synthetic seasons:
the region baseline and its thin-cell fallback, the leave-out version, the
league staying at 100, the shrinkage, the yardsticks, the within-hitter
slope, the pitched-to-the-habit test and the rule. The committed files are
held to the rule and to the leaderboard. No data/ needed.

Run with:  .venv/bin/python -m unittest tests.test_location_baseline -v
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

_spec = importlib.util.spec_from_file_location(
    "check_location_baseline", SCRIPTS / "31_check_location_baseline.py")
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

COST = 0.1      # every synthetic chase costs this many runs


def synthetic(seasons=(2030, 2031), hitters=60, per_season=1200, seed=0, habit=0.0, follow=0.0,
              ignores_region=False):
    """
    Off-zone pitches in one count and distance bucket, all chases costing
    COST. The league chases low pitches at 45% and high ones at 15%; each
    hitter has an overall level and an own share of low pitches, which
    also differs between odd and even games.

    habit   SD of the hitter's extra chasing on low pitches
    follow  extra share of low pitches per unit of that habit (pitchers
            going where the hitter chases)
    ignores_region  True when low pitches are no harder than high ones
    """

    rng = np.random.default_rng(seed)
    level = rng.normal(0, 0.03, hitters)
    own = rng.normal(0, 1, hitters) * habit
    lean = rng.normal(0, 0.05, hitters)
    frames = []
    for season in seasons:
        for batter in range(hitters):
            game = rng.integers(0, 100, per_season)
            odd = game % 2 == 1
            shift = rng.normal(0, 0.10)
            share = np.clip(0.5 + lean[batter] + follow * own[batter]
                            + np.where(odd, shift, -shift), 0.05, 0.95)
            low = rng.random(per_season) < share
            base = np.full(per_season, 0.30) if ignores_region else np.where(low, 0.45, 0.15)
            chance = np.clip(base + level[batter] + np.where(low, own[batter], 0), 0.01, 0.99)
            frames.append(pd.DataFrame({
                "batter": batter, "game_year": season, "game_pk": game, "balls": 0,
                "strikes": 0, "distance_bucket": "near", "stand": "R" if batter % 2 else "L",
                "plate_x_batter": 0.0, "plate_z_normalized": np.where(low, -0.2, 1.2),
                "is_chase": (rng.random(per_season) < chance).astype(int)}))
    pitches = pd.concat(frames, ignore_index=True)
    pitches["chase_cost"] = COST * pitches["is_chase"]
    return check.add_region(pitches)


def tables(pitches):
    """add_baselines and the hitter table, with a leaderboard made to fit."""

    pitches = check.add_baselines(pitches, 100)
    appearances = pitches.groupby(check.SEASON + ["half"]).size()
    board = appearances.groupby(level=check.SEASON).sum().rename("plate_appearances").reset_index()
    board["player"] = "Hitter " + board["batter"].astype(str)
    board["league_chase_cost_per_600_pa"] = 20.0
    board["shrinkage_factor"] = 0.2
    board["xchase_plus_se"] = 9.0
    board["xchase_plus_posterior_sd"] = 8.0
    board["xchase_plus"] = board["xchase_plus_raw"] = 100.0
    rng = np.random.default_rng(1)
    offense = pd.DataFrame(rng.normal(0.32, 0.03, (len(board), 4)),
                           columns=["xwoba", "xwoba_clean", "xwoba_odd", "xwoba_even"],
                           index=pd.MultiIndex.from_frame(board[check.SEASON]))
    return check.hitter_table(pitches, appearances, offense, board)


class Baseline(unittest.TestCase):

    def small(self):
        """Two regions: ten low pitches costing 1 on average, two high ones."""

        return pd.DataFrame({
            "game_year": 2030, "balls": 0, "strikes": 0, "distance_bucket": "near",
            "region": ["down"] * 10 + ["up"] * 2, "stand": "R",
            "batter": [1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 1, 2],
            "chase_cost": [2.0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0.0, 3.0]})

    def test_cell_mean_and_fallback(self):
        rows = self.small()
        found = check.cell_baseline(rows, check.BASELINES["region"], 5)
        self.assertEqual(found["level"].tolist(), [0] * 10 + [1] * 2)
        # low: 1.0 a pitch; high falls back to the parent's 13/12, whose
        # two pitches really cost 1.5, so the whole parent moves up
        constant = (13 - (10 * 1.0 + 2 * 13 / 12)) / 12
        self.assertAlmostEqual(found["expected"].iloc[0], 1.0 + constant)
        self.assertAlmostEqual(found["expected"].iloc[-1], 13 / 12 + constant)
        self.assertAlmostEqual(found["expected"].sum(), rows["chase_cost"].sum())

    def test_leave_out_drops_exactly_own_pitches(self):
        rows = self.small()
        found = check.cell_baseline(rows, check.BASELINES["region"], 5)
        constant = found["expected"].iloc[0] - 1.0
        self.assertAlmostEqual(found["expected_without"].iloc[0], 8 / 8 + constant)
        self.assertAlmostEqual(found["expected_without"].iloc[5], 5 / 5 + constant)
        # hitter 2's high pitch, priced in the parent: 13 less 1+1+1+3, over 8
        self.assertAlmostEqual(found["expected_without"].iloc[-1], 7 / 8 + constant)

    def test_last_level_never_falls_back(self):
        found = check.cell_baseline(self.small(), check.BASELINES["headline"], 10 ** 6)
        self.assertTrue((found["level"] == 0).all())
        self.assertAlmostEqual(found["expected"].iloc[0], 13 / 12)

    def test_a_cell_only_one_hitter_saw_stops(self):
        rows = self.small().assign(batter=1)
        with self.assertRaises(SystemExit):
            check.cell_baseline(rows, check.BASELINES["region"], 5)

    def test_league_is_100_in_every_headline_cell(self):
        pitches = check.add_baselines(synthetic(per_season=300), 100)
        check.check_league(pitches)
        pitches["expected_region"] += 0.001
        with self.assertRaises(SystemExit):
            check.check_league(pitches)

    def test_regions_follow_the_batter_and_strays_stop(self):
        rows = pd.DataFrame({
            "plate_x_batter": [0, 0, -1.2, 1.2, 1.2], "plate_z_normalized": [1.1, -0.1, 0.5, 0.5, -0.1],
            "stand": "R", "distance_bucket": "near", "game_pk": [1, 2, 3, 4, 5]})
        found = check.add_region(rows.copy())
        self.assertEqual(found["region"].astype(str).tolist(),
                         ["up", "down", "in", "away", "down-away"])
        self.assertEqual(found["half"].tolist(), ["odd", "even", "odd", "even", "odd"])
        rows["plate_z_normalized"], rows["plate_x_batter"] = 0.5, 0.0
        with self.assertRaises(SystemExit):
            check.add_region(rows)


class Hitters(unittest.TestCase):

    def test_shrink_pulls_to_the_weighted_mean(self):
        got = check.shrink_like_headline([90.0, 120.0], [1.0, 2.0], [0.5, 1.0],
                                         np.array([2030, 2030]))
        mean = (90 + 120 / 4) / 1.25
        self.assertAlmostEqual(got[0], 90 - 0.5 * (90 - mean))
        self.assertAlmostEqual(got[1], mean)

    def test_halves_and_leave_out_view(self):
        h = tables(synthetic(hitters=30, per_season=600))
        self.assertEqual(len(h), 60)
        self.assertGreater(check.correlation(h["raw_region"], h["raw_headline"]), 0.7)
        view = check.leave_out_view(h)
        np.testing.assert_allclose(view["odd_region"], h["odd_without_region"])
        # both versions subtract the same actual cost, so with equal halves
        # of plate appearances the season is between its two halves
        low = np.minimum(h["odd_region"], h["even_region"])
        high = np.maximum(h["odd_region"], h["even_region"])
        self.assertTrue(((h["raw_region"] >= low - 1e-9) & (h["raw_region"] <= high + 1e-9)).all())

    def test_plate_appearances_must_match(self):
        pitches = check.add_baselines(synthetic(hitters=20, per_season=300), 100)
        appearances = pitches.groupby(check.SEASON + ["half"]).size()
        with self.assertRaises(SystemExit):
            check.points(pitches, appearances[appearances.index.get_level_values(0) != 3],
                         pd.Series({2030: 20.0, 2031: 20.0}), check.SEASON + ["half"])

    def test_batting_side(self):
        pitches = pd.DataFrame({"batter": [1] * 10 + [2] * 10 + [3] * 10, "game_year": 2030,
                                "stand": ["L"] * 10 + ["R"] * 10 + ["L", "R"] * 5})
        hitters = pd.DataFrame({"batter": [3, 1, 2], "game_year": 2030})
        self.assertEqual(check.batting_side(pitches, hitters).tolist(), ["S", "L", "R"])

    def test_side_level_share(self):
        h = pd.DataFrame({"game_year": 2030, "bats": ["L", "L", "R", "R"]})
        self.assertAlmostEqual(check.side_level_share(h, [-2.0, -2, 2, 2]), 1.0)
        self.assertAlmostEqual(check.side_level_share(h, [-2.0, 2, -2, 2]), 0.0)


class WhoseDoing(unittest.TestCase):

    TARGETED = "location-adjusted score r with exposure in the other games"

    def run_on(self, **kwargs):
        pitches = synthetic(**kwargs)
        h = tables(pitches)
        frames = {"hitters": h, "pairs": check.consecutive(h),
                  "regions": check.region_pairs(pitches, h)}
        return check.whose_doing({k: check.plain(f) for k, f in frames.items()})

    def test_nuisance_reads_minus_one_within_hitters(self):
        out = self.run_on(hitters=150, per_season=2000)
        self.assertAlmostEqual(out[("slope within hitters", "region")], -1.0, delta=0.12)
        self.assertLess(abs(out[("pitched to the habit, r", "region")]), 0.15)
        self.assertLess(abs(out[(self.TARGETED, "region")]), 0.2)

    def test_random_splits_read_the_same_nuisance(self):
        pitches = synthetic(hitters=80, per_season=1500)
        h = tables(pitches)
        per_game = pitches.groupby(check.SEASON + ["game_pk"]).size()
        out = check.within_over_splits(
            check.add_baselines(pitches, 100), per_game, h, splits=8, draws=100)
        self.assertLess(out["low"], out["value"])
        self.assertLess(out["value"], out["high"])
        self.assertLessEqual(out["smallest"], out["largest"])
        self.assertAlmostEqual(out["value"], -1.0, delta=0.25)

    def test_plate_appearances_by_half(self):
        index = pd.MultiIndex.from_tuples([(1, 2030, 4), (1, 2030, 5), (1, 2030, 7)],
                                          names=check.SEASON + ["game_pk"])
        found = check.by_half(pd.Series([4, 3, 5], index=index))
        self.assertEqual(found[(1, 2030, "odd")], 8)
        self.assertEqual(found[(1, 2030, "even")], 4)

    def test_spots_that_do_not_matter_give_no_exposure_to_correct(self):
        h = tables(synthetic(hitters=80, per_season=1500, ignores_region=True))
        real = tables(synthetic(hitters=80, per_season=1500))
        self.assertLess(np.std(check.exposure(h, "region")),
                        0.2 * np.std(check.exposure(real, "region")))

    def test_targeting_is_seen(self):
        out = self.run_on(hitters=150, per_season=2000, habit=0.08, follow=1.0)
        self.assertGreater(out[("pitched to the habit, r", "region")], 0.25)
        self.assertLess(out[(self.TARGETED, "region")], -0.3)
        # hitters who chase low pitches are shown more of them: across
        # hitters the slope is steeper than the spots' own price
        self.assertLess(out[("slope across hitters", "region")],
                        out[("slope within hitters", "region")] - 0.3)

    def test_interval_table(self):
        pitches = synthetic(hitters=40, per_season=600)
        h = tables(pitches)
        numeric = h.drop(columns="player")
        table = check.whose_doing_table(numeric, check.consecutive(numeric),
                                        check.region_pairs(pitches, h), draws=40)
        self.assertTrue((table["low"] <= table["high"]).all())
        self.assertFalse(table.duplicated(["statistic", "version"]).any())


class Yardsticks(unittest.TestCase):

    def test_table_is_paired_and_complete(self):
        h = tables(synthetic(hitters=40, per_season=600)).drop(columns="player")
        table = check.yardstick_table(h, check.consecutive(h), draws=40)
        self.assertEqual(set(table["statistic"]), set(check.STATISTICS))
        head = table[table["version"] == "headline"]
        self.assertTrue((head[["difference", "difference_low", "difference_high"]] == 0).all().all())
        one = table[(table["statistic"] == "year to year r") & (table["season"] == "all")]
        self.assertEqual(one["n"].tolist(), [40] * 3)

    def test_year_to_year_is_the_plain_correlation(self):
        h = tables(synthetic(hitters=40, per_season=600))
        p = check.consecutive(h)
        found = check.yardsticks({"hitters": check.plain(h), "pairs": check.plain(p)})
        self.assertAlmostEqual(found[("year to year r", "region", 2030)],
                               np.corrcoef(p["raw_region"], p["raw_region_next"])[0, 1])

    def test_left_over_is_orthogonal(self):
        rng = np.random.default_rng(0)
        x, y = rng.normal(size=50), rng.normal(size=50)
        rest = check.left_over(y + 3 * x, [x])
        self.assertAlmostEqual(float(rest @ x), 0.0)
        self.assertAlmostEqual(float(rest.sum()), 0.0)


def evidence(**changes):
    """Evidence on which every condition for ADOPT holds."""

    out = {"shift_sd": 2.0, "slope_within": (-1.0, -1.4, -0.6),
           "repeats": {k: (0.0, -0.01, 0.01) for k in check.REPEAT_TESTS},
           "offense": {k: (0.02, 0.01, 0.03) for k in check.OFFENSE_TESTS},
           "beyond_what_is_known": (0.1, 0.02, 0.18)}
    out.update(changes)
    return out


class Rule(unittest.TestCase):

    def test_adopt(self):
        self.assertEqual(check.decide(evidence())[0], "ADOPT")

    def test_each_adopt_condition_is_needed(self):
        loss = {**evidence()["repeats"], check.REPEAT_TESTS[1]: (-0.02, -0.03, -0.01)}
        weak = {**evidence()["offense"], check.OFFENSE_TESTS[1]: (0.01, -0.01, 0.03)}
        for change in ({"repeats": loss}, {"offense": weak},
                       {"beyond_what_is_known": (0.02, -0.04, 0.08)}):
            verdict, reasons = check.decide(evidence(**change))
            self.assertEqual(verdict, "KEEP BESIDE", change)
            self.assertEqual(len(reasons), 1)

    def test_drop(self):
        loss = {k: (-0.02, -0.03, -0.01) for k in check.REPEAT_TESTS}
        none = {k: (0.0, -0.01, 0.01) for k in check.OFFENSE_TESTS}
        for change in ({"shift_sd": 0.9}, {"slope_within": (-0.3, -0.7, 0.1)},
                       {"repeats": loss, "offense": none}):
            self.assertEqual(check.decide(evidence(**change))[0], "DROP", change)

    def test_boundaries(self):
        self.assertNotEqual(check.decide(evidence(shift_sd=check.TRIVIAL_MOVE_SD))[0], "DROP")
        self.assertEqual(check.decide(evidence(slope_within=(-0.5, -1.0, 0.0)))[0], "DROP")
        self.assertEqual(
            check.decide(evidence(beyond_what_is_known=(0.05, 0.0, 0.1)))[0], "KEEP BESIDE")

    def test_missing_evidence_is_not_a_pass(self):
        with self.assertRaises(ValueError):
            check.decide(evidence(slope_within=(np.nan, np.nan, np.nan)))
        with self.assertRaises(ValueError):
            check.decide(evidence(repeats={}))

    def test_words(self):
        self.assertEqual(check.interval((0.0281, 0.015, 0.041)), "+0.028 (+0.015 to +0.041)")
        self.assertEqual(check.signed(-0.0001), "0.000")
        self.assertEqual(check.shown(-0.02, -0.01), "a loss is shown")
        self.assertEqual(check.shown(-0.02, 0.01), "no change is shown")
        with self.assertRaises(SystemExit):
            check.claim(False, "anything")


class CommittedFiles(unittest.TestCase):
    """What is on disk says what the rule and the leaderboard say."""

    @classmethod
    def setUpClass(cls):
        cls.summary = pd.read_csv(check.OUTPUT_SUMMARY, dtype={"season": str})
        cls.by_season = pd.read_csv(check.OUTPUT_BY_SEASON)
        cls.text = check.OUTPUT_MD.read_text(encoding="utf-8")

    def test_files_come_from_the_current_run_of_step_04(self):
        step_04 = check.current_stamp().split("+")[0]
        for table in (self.summary, self.by_season):
            stamps = set(table["run_fingerprint"])
            self.assertEqual(len(stamps), 1)
            self.assertEqual(stamps.pop().split("+")[0], step_04)

    def test_verdict_follows_the_rule(self):
        saved = self.summary.loc[self.summary["statistic"] == "verdict", "note"].item()
        numbers = check.Summary(self.summary[self.summary["statistic"] != "verdict"])
        self.assertEqual(check.decide(check.evidence_from(numbers))[0], saved)
        self.assertIn(f"**{saved}.**", self.text)

    def test_headline_is_the_leaderboards(self):
        self.assertEqual(self.by_season.columns[:6].tolist(), [
            "batter", "player", "game_year", "xchase_plus", "xchase_plus_location",
            "location_shift"])
        board = pd.read_csv(check.BOARD_FILE)[check.SEASON + ["xchase_plus"]]
        both = self.by_season.merge(board, on=check.SEASON, suffixes=("", "_board"))
        self.assertEqual(len(both), len(board))
        np.testing.assert_allclose(both["xchase_plus"], both["xchase_plus_board"], atol=1e-9)
        np.testing.assert_allclose(both["xchase_plus_location"] - both["xchase_plus"],
                                   both["location_shift"], atol=1e-9)


if __name__ == "__main__":
    unittest.main()
