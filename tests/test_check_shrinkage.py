"""
Unit tests for scripts/27_check_shrinkage.py on synthetic seasons: the
per-hitter statistics, the estimators, the scoring on held-out games, the
decision rule and the 2027 fold. No data/ needed.

Run with:  .venv/bin/python -m unittest tests.test_check_shrinkage -v
"""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import chase_model as cm  # noqa: E402

_spec = importlib.util.spec_from_file_location("check_shrinkage", SCRIPTS / "27_check_shrinkage.py")
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)


def synthetic_seasons(seasons, hitters=60, games=40, pitches_per_game=12, seed=0):
    """
    Priced pitches with a known structure: every hitter has his own chase
    rate (the choices) and his own contact quality on chases, negatively
    related as in the real data, the same in every season. Returns the
    pitch table, plate appearances per game and the leaderboard stub (every
    hitter-season qualifies).
    """

    rng = np.random.default_rng(seed)
    chase_rate = np.clip(rng.normal(0.28, 0.06, hitters), 0.08, 0.6)
    contact_skill = -0.25 * (chase_rate - 0.28) / 0.06 * 0.02 + rng.normal(0, 0.02, hitters)

    frames, appearances = [], []

    for season in seasons:
        for hitter in range(hitters):
            n = games * pitches_per_game
            game = np.repeat(np.arange(games), pitches_per_game)
            is_chase = (rng.random(n) < chase_rate[hitter]).astype(int)
            frames.append(pd.DataFrame({
                "game_pk": season * 1000 + game,
                "batter": 500000 + hitter,
                "game_year": season,
                "balls": rng.integers(0, 4, n),
                "strikes": rng.integers(0, 3, n),
                "distance_bucket": rng.choice(["just off", "clearly off"], n),
                "is_chase": is_chase,
                "chase_cost": np.where(
                    is_chase == 1, rng.normal(0.12 - contact_skill[hitter], 0.25, n), 0.0
                ),
            }))
            appearances.append(pd.DataFrame({
                "batter": 500000 + hitter,
                "game_year": season,
                "game_pk": season * 1000 + np.arange(games),
                "plate_appearances": 4,
            }))

    pitches = pd.concat(frames, ignore_index=True)
    cell = ["game_year", "balls", "strikes", "distance_bucket"]
    pitches["expected_cost_per_pitch"] = pitches.groupby(cell)["chase_cost"].transform("mean")
    pitches["runs_saved"] = pitches["expected_cost_per_pitch"] - pitches["chase_cost"]

    board = pitches[["batter", "game_year"]].drop_duplicates().reset_index(drop=True)

    return pitches, pd.concat(appearances, ignore_index=True), board


class TestStatistics(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pitches, cls.appearances, cls.board = synthetic_seasons([2021, 2022])
        cls.data = check.PricedPitches(cls.pitches, cls.appearances, cls.board)

    def test_the_four_parts_add_up_to_runs_saved(self):
        self.assertTrue(np.allclose(self.data.parts.sum(axis=1), self.pitches["runs_saved"]))
        two_strikes = (self.pitches["strikes"] == 2).to_numpy()
        self.assertTrue(np.all(self.data.parts[two_strikes, :2] == 0))
        self.assertTrue(np.all(self.data.parts[~two_strikes, 2:] == 0))

    def test_full_season_statistics_are_step_04s_arithmetic(self):
        full = self.data.statistics()
        grouped = self.pitches.groupby(["batter", "game_year"])["runs_saved"]
        plate_appearances = self.appearances.groupby(["batter", "game_year"])["plate_appearances"].sum()
        scale = grouped.size() / plate_appearances * 600
        expected = (grouped.mean() * scale).sort_index()
        expected_se = (grouped.std() / np.sqrt(grouped.size()) * scale).sort_index()

        order = np.lexsort((self.data.season, self.data.batter))
        self.assertTrue(np.allclose(full["parts"].sum(axis=1)[order], expected.to_numpy()))
        self.assertTrue(np.allclose(
            np.sqrt(full["covariance"].sum(axis=(1, 2)))[order], expected_se.to_numpy()
        ))

    def test_the_covariance_is_the_sample_covariance(self):
        full = self.data.statistics()
        group = 7
        rows = self.data.group == group
        scale = full["scale"][group]
        expected = np.cov(self.data.parts[rows].T) / rows.sum() * scale ** 2
        self.assertTrue(np.allclose(full["covariance"][group], expected))

    def test_a_fold_on_its_own_scale_uses_its_own_plate_appearances(self):
        even = self.data.game_pk % 2 == 0
        even_games = self.data.pa_game % 2 == 0
        own = self.data.statistics(even, even_games)
        # half the games, half the pitches, half the plate appearances: the same scale
        self.assertTrue(np.allclose(own["scale"], self.data.statistics()["scale"]))
        self.assertTrue(np.allclose(own["plate_appearances"] * 2, self.data.plate_appearances))

    def test_the_league_scale_is_cost_per_600_plate_appearances(self):
        for season in (2021, 2022):
            cost = self.pitches.loc[self.pitches["game_year"] == season, "chase_cost"].sum()
            plate_appearances = self.appearances.loc[
                self.appearances["game_year"] == season, "plate_appearances"
            ].sum()
            here = self.data.season == season
            self.assertTrue(np.allclose(self.data.league_cost[here], cost / plate_appearances * 600))


class TestEstimators(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        pitches, appearances, board = synthetic_seasons([2021])
        data = check.PricedPitches(pitches, appearances, board)
        full = data.statistics()
        cls.parts, cls.covariance = full["parts"], full["covariance"]
        cls.estimates, cls.details = check.shrink_every_way(cls.parts, cls.covariance)

    def test_every_method_is_there(self):
        self.assertEqual(list(self.estimates.columns), list(check.METHODS))
        self.assertFalse(self.estimates.isna().any().any())

    def test_today_is_chase_models_shrink(self):
        total = self.parts.sum(axis=1)
        error = np.sqrt(self.covariance.sum(axis=(1, 2)))
        tau_squared, target, _ = cm.estimate_between_hitter_variance(total, error)
        expected, _ = cm.shrink(total, error, tau_squared, target)
        self.assertTrue(np.allclose(self.estimates["raw"], total))
        self.assertTrue(np.allclose(self.estimates["total"], expected))
        self.assertAlmostEqual(self.details["target"], target)

    def test_the_re_target_row_moves_only_the_target(self):
        gap = self.estimates["total_re_target"] - self.estimates["total"]
        factor = 1 - self.details["posterior_variance"]["total"] / self.details["variance"]
        shift = self.details["random_effects_mean"] - self.details["target"]
        self.assertTrue(np.allclose(gap, factor * shift))

    def test_two_part_is_chase_models_joint_shrinkage(self):
        parts, covariance = check.project(self.parts, self.covariance, check.MECHANISM)
        mean, prior = cm.fit_component_prior(parts, covariance)
        posterior, _, _ = cm.shrink_components(parts, covariance, mean, prior)
        self.assertTrue(np.allclose(self.estimates["two_part"], posterior.sum(axis=1)))
        # the projection keeps the total and its variance
        self.assertTrue(np.allclose(parts.sum(axis=1), self.parts.sum(axis=1)))
        self.assertTrue(np.allclose(covariance.sum(axis=(1, 2)), self.covariance.sum(axis=(1, 2))))


class TestRule(unittest.TestCase):

    def row(self, **changes):
        row = {
            "difference": -1.0, "ci_low": -2.0, "ci_high": -0.5, "seasons_better": 6,
            "sum_of_squared_misses": 4.0, "sum_of_squared_misses_today": 12.0,
        }
        for place in check.PLACES:
            row[f"{place}_worse_than_today"] = -0.5
            row[f"{place}_worse_than_today_se"] = 0.4
        row.update(changes)
        return pd.Series(row)

    def test_a1(self):
        self.assertTrue(check.gate_a1(self.row(), 5))
        self.assertFalse(check.gate_a1(self.row(ci_high=0.1), 5))          # interval spans zero
        self.assertFalse(check.gate_a1(self.row(seasons_better=4), 5))     # too few seasons
        self.assertTrue(check.gate_a1(self.row(seasons_better=1), None))   # a single-season fold

    def test_a2(self):
        self.assertTrue(check.gate_a2(self.row(), 4))
        # interval spans zero: enough pairs still carries it
        self.assertTrue(check.gate_a2(self.row(ci_high=0.3, seasons_better=4), 4))
        self.assertFalse(check.gate_a2(self.row(ci_high=0.3, seasons_better=2), 4))
        self.assertFalse(check.gate_a2(self.row(difference=0.2), 4))
        self.assertTrue(check.gate_a2(self.row(ci_high=0.3, seasons_better=0), None))

    def test_a3_is_a_comparison_with_todays_number(self):
        self.assertTrue(check.gate_a3(self.row()))
        # worse at one place, but within two standard errors of the difference
        self.assertTrue(check.gate_a3(self.row(own_bottom15_worse_than_today=0.7)))
        self.assertFalse(check.gate_a3(self.row(own_bottom15_worse_than_today=0.9)))
        # better everywhere but no lower in total: fails
        self.assertFalse(check.gate_a3(self.row(sum_of_squared_misses=13.0)))

    def test_verdicts(self):
        self.assertEqual(check.decide(True, True, True)[0], "ADOPT")
        self.assertEqual(check.decide(True, False, True)[0], "KEEP BESIDE")
        self.assertEqual(check.decide(True, True, False)[0], "KEEP BESIDE")
        self.assertEqual(check.decide(False, True, True)[0], "DROP")
        self.assertIn("A2", check.decide(True, False, True)[1])
        self.assertIn("A3", check.decide(True, False, False)[1])

    def test_the_2027_fold_is_written_as_literals(self):
        self.assertEqual(check.OUT_OF_SAMPLE_FIT_SEASON, 2026)
        self.assertEqual(check.OUT_OF_SAMPLE_SCORE_SEASON, 2027)
        self.assertEqual(check.RULE_SEASONS, [2021, 2022, 2023, 2024, 2025, 2026])


class TestRun(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pitches, cls.appearances, cls.board = synthetic_seasons([2025, 2026, 2027])
        before = (cls.pitches["game_year"] < 2027).to_numpy()
        cls.waiting = check.run(
            cls.pitches[before].reset_index(drop=True),
            cls.appearances[cls.appearances["game_year"] < 2027].reset_index(drop=True),
            cls.board[cls.board["game_year"] < 2027].reset_index(drop=True),
            None, seasons=[2025, 2026],
        )

    def test_split_halves_score_the_other_half(self):
        data = self.waiting["data"]
        rows = check.fold_rows(data, "split_half", [2025], check.parity(2), 2, score_one_fold=False)
        self.assertEqual(len(rows), 2 * 60)

        one = rows[(rows["fold"] == 0)].iloc[0]
        mine = (
            (self.pitches["batter"] == one["batter"]) & (self.pitches["game_year"] == 2025)
        ).to_numpy()
        odd = (self.pitches["game_pk"] % 2 == 1).to_numpy()
        scale = mine.sum() / (40 * 4) * 600
        self.assertAlmostEqual(
            one["target"], self.pitches.loc[mine & odd, "runs_saved"].mean() * scale, places=9
        )
        self.assertAlmostEqual(
            one["prediction_raw"], self.pitches.loc[mine & ~odd, "runs_saved"].mean() * scale, places=9
        )

    def test_summary_is_the_error_against_todays(self):
        summary = self.waiting["summary"].set_index(["test", "method"])
        data = self.waiting["data"]
        rows = check.fold_rows(data, "split_half", [2025, 2026], check.parity(2), 2, score_one_fold=False)

        raw = np.mean((rows["target"] - rows["prediction_raw"]) ** 2)
        today = np.mean((rows["target"] - rows["prediction_total"]) ** 2)
        self.assertAlmostEqual(summary.loc[("split_half", "raw"), "mse"], raw)
        self.assertAlmostEqual(summary.loc[("split_half", "raw"), "difference"], raw - today)
        self.assertEqual(summary.loc[("split_half", "total"), "difference"], 0.0)
        self.assertEqual(summary.loc[("split_half", "raw"), "hitters"], 60)
        # the interval is around the difference it describes
        row = summary.loc[("split_half", "raw")]
        self.assertLess(row["ci_low"], row["difference"])
        self.assertGreater(row["ci_high"], row["difference"])

    def test_next_season_samples(self):
        summary = self.waiting["summary"].set_index(["test", "method"])
        # every synthetic hitter plays every season, so the two samples hold the same pairs
        self.assertEqual(summary.loc[("next_season", "total"), "rows"], 60)
        self.assertEqual(summary.loc[("next_season_100_pa", "total"), "rows"], 60)
        self.assertEqual(summary.loc[("next_season", "total"), "seasons"], 1)

    def test_every_challenger_gets_a_verdict(self):
        rule = self.waiting["rule"]
        self.assertEqual(set(rule["method"]), set(check.METHODS) - {"total"})
        self.assertTrue(rule["verdict"].isin(["ADOPT", "KEEP BESIDE", "DROP"]).all())
        self.assertEqual(rule.set_index("method").loc["raw", "verdict"], "DROP")

    def test_it_waits_for_2027_until_the_season_exists(self):
        self.assertEqual(self.waiting["fold_status"], "waiting for 2027")
        self.assertEqual(len(self.waiting["fold_rule"]), 0)

    def test_the_2027_fold_is_scored_once_the_season_exists(self):
        data = check.PricedPitches(self.pitches, self.appearances, self.board)
        status, summary, rule = check.out_of_sample_fold(data)
        self.assertTrue(status.startswith("scored on 2027"))
        self.assertEqual(
            set(summary["test"]),
            {"2027_split_half", "2027_next_season", "2027_next_season_100_pa"}
        )
        self.assertEqual(set(rule["method"]), set(check.METHODS) - {"total"})
        self.assertTrue((rule["test"] == "decision_rule_2027_fold").all())
        # only 2027's halves and the 2026 -> 2027 pair are in it
        self.assertEqual(summary.set_index(["test", "method"]).loc[("2027_split_half", "total"), "rows"], 120)

    def test_the_report_is_written_both_ways(self):
        data = check.PricedPitches(self.pitches, self.appearances, self.board)
        status, fold_summary, fold_rule = check.out_of_sample_fold(data)
        out = self.waiting

        with tempfile.TemporaryDirectory() as folder:
            for name, fold in (("waiting.md", (out["fold_status"], out["fold_summary"], out["fold_rule"])),
                               ("scored.md", (status, fold_summary, fold_rule))):
                path = Path(folder) / name
                check.write_report(
                    path, "xChase+", out["summary"], out["rule"], out["ends"], out["described"],
                    out["reproduction"], *fold, out["seasons"],
                )
                text = path.read_text(encoding="utf-8")
                self.assertIn("## The verdict", text)
                self.assertIn("not a pre-registration", text)
                self.assertIn(f"**Status: {fold[0]}.**", text)
                self.assertNotIn("—", text)       # no em dashes, as the README


if __name__ == "__main__":
    unittest.main()
