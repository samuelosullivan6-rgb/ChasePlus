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


def day_of_game(game, games):
    """The synthetic calendar: game number -> day of the season. A
    permutation, so game_pk (season * 1000 + game number) is deliberately
    NOT in date order, as in the real 2022, 2024 and 2026 files."""

    return (game * 7) % games


def synthetic_seasons(seasons, hitters=60, games=40, pitches_per_game=12, seed=0, games_in=None):
    """
    Priced pitches with a known structure: every hitter has his own chase
    rate (the choices) and his own contact quality on chases, negatively
    related as in the real data, the same in every season. Returns the
    pitch table, plate appearances per game (with each game's date) and
    the leaderboard stub (every hitter-season qualifies).

    games_in: {season: games played}, for a season that is not finished.
    """

    season_games = {season: games for season in seasons}
    season_games.update(games_in or {})

    rng = np.random.default_rng(seed)
    chase_rate = np.clip(rng.normal(0.28, 0.06, hitters), 0.08, 0.6)
    contact_skill = -0.25 * (chase_rate - 0.28) / 0.06 * 0.02 + rng.normal(0, 0.02, hitters)

    frames, appearances = [], []

    for season in seasons:
        games = season_games[season]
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
                "game_date": (
                    pd.Timestamp(year=season, month=4, day=1)
                    + pd.to_timedelta(day_of_game(np.arange(games), games), unit="D")
                ).strftime("%Y-%m-%d"),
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

    def test_the_date_split_follows_the_date_and_not_game_pk(self):
        fold_of_game = check.by_date(self.data)
        games = np.arange(40)
        for season in (2021, 2022):
            fold = fold_of_game(season * 1000 + games, np.full(40, season))
            # 40 days, one game a day: the median date is day 19
            self.assertTrue(np.array_equal(fold, (day_of_game(games, 40) > 19).astype(int)))
            self.assertEqual(int(fold.sum()), 20)
            # a split at the median game_pk would be a different split
            self.assertFalse(np.array_equal(fold, (games > 19).astype(int)))

    def test_the_date_split_needs_dates(self):
        data = check.PricedPitches(self.pitches, self.appearances.drop(columns="game_date"), self.board)
        self.assertIsNone(data.after_median_date)
        with self.assertRaises(SystemExit):
            check.by_date(data)

    def test_the_clustered_standard_error(self):
        # every pitch its own cluster: the clustered error is the independent one
        alone = self.data._clustered_ratio(np.arange(len(self.data.group)))
        self.assertTrue(np.allclose(alone, 1.0))
        # by game, against the textbook formula for one hitter-season
        group = 11
        rows = self.data.group == group
        total = self.data.parts[rows].sum(axis=1)
        residual = total - total.mean()
        by_game = pd.Series(residual).groupby(self.data.game_pk[rows]).sum()
        clusters, pitches = len(by_game), rows.sum()
        expected = np.sqrt(
            ((by_game ** 2).sum() * clusters / (clusters - 1))
            / ((residual ** 2).sum() * pitches / (pitches - 1))
        )
        self.assertAlmostEqual(self.data.clustered_error_ratio["game"][group], expected)
        # the synthetic pitches are independent, so the ratio is near 1
        self.assertLess(abs(np.median(self.data.clustered_error_ratio["game"]) - 1), 0.1)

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

    def test_the_plain_target_row_moves_only_the_target(self):
        gap = self.estimates["total_plain_target"] - self.estimates["total"]
        factor = 1 - self.details["posterior_variance"]["total"] / self.details["variance"]
        shift = self.parts.sum(axis=1).mean() - self.details["target"]
        self.assertTrue(np.allclose(gap, factor * shift))

    def test_the_fitted_mean_two_part_row_keeps_the_same_spread(self):
        parts, covariance = check.project(self.parts, self.covariance, check.MECHANISM)
        fitted_mean, prior = cm.fit_component_prior(parts, covariance)
        posterior, _, weights = cm.shrink_components(parts, covariance, fitted_mean, prior)
        self.assertTrue(np.allclose(self.estimates["two_part_fitted_mean"], posterior.sum(axis=1)))
        self.assertTrue(np.allclose(self.details["fitted_mean"], fitted_mean))
        # against the saved two-part number it differs by the prior means only
        shift = fitted_mean - self.details["prior_mean"]
        gap = self.estimates["two_part_fitted_mean"] - self.estimates["two_part"]
        expected = np.einsum("nij,j->n", np.eye(2)[None] - weights, shift)
        self.assertTrue(np.allclose(gap, expected))
        # and the two have the same posterior variance
        self.assertTrue(np.allclose(
            self.details["posterior_variance"]["two_part_fitted_mean"],
            self.details["posterior_variance"]["two_part"],
        ))

    def test_two_part_is_step_04s_shrinkage_toward_the_plain_means(self):
        parts, covariance = check.project(self.parts, self.covariance, check.MECHANISM)
        mean, fitted_mean, prior = cm.two_part_prior(parts, covariance)
        posterior, _, _ = cm.shrink_components(parts, covariance, mean, prior)
        self.assertTrue(np.allclose(self.estimates["two_part"], posterior.sum(axis=1)))
        self.assertTrue(np.allclose(self.details["prior_mean"], parts.mean(axis=0)))
        self.assertTrue(np.allclose(self.details["prior"], prior))
        self.assertTrue(np.allclose(self.details["fitted_mean"], fitted_mean))
        # the projection keeps the total and its variance
        self.assertTrue(np.allclose(parts.sum(axis=1), self.parts.sum(axis=1)))
        self.assertTrue(np.allclose(covariance.sum(axis=(1, 2)), self.covariance.sum(axis=(1, 2))))

    def test_the_two_part_levels(self):
        # shrunk toward the fitted mean, the hitters' average sits exactly
        # on it; toward the plain mean, the level is mean_i(W_i) times the
        # gap, which for the total is each part's gap times the share of
        # that part kept (column sums of W_i), added up
        parts, covariance = check.project(self.parts, self.covariance, check.MECHANISM)
        mean, fitted_mean, prior = cm.two_part_prior(parts, covariance)
        _, _, weights = cm.shrink_components(parts, covariance, mean, prior)
        raw = self.estimates["raw"].to_numpy()
        self.assertAlmostEqual(
            np.mean(raw - self.estimates["two_part_fitted_mean"]), (mean - fitted_mean).sum(), places=9
        )
        self.assertAlmostEqual(
            np.mean(raw - self.estimates["two_part"]),
            (weights.mean(axis=0) @ (mean - fitted_mean)).sum(), places=9
        )
        kept = weights.sum(axis=1).mean(axis=0)
        self.assertAlmostEqual(
            np.mean(raw - self.estimates["two_part"]), (kept * (mean - fitted_mean)).sum(), places=9
        )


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
        self.assertEqual(check.OUT_OF_SAMPLE_FULL_SEASON_SHARE, 0.95)
        self.assertEqual(check.RULE_SEASONS, [2021, 2022, 2023, 2024, 2025, 2026])

    def test_one_pair_is_read_from_its_interval_not_its_sign(self):
        read = check.read_next_season
        better = self.row()                                   # interval below zero
        sign_only = self.row(ci_high=0.3)                     # lower, interval spans zero
        worse = self.row(difference=0.8, ci_low=0.2, ci_high=1.5)
        self.assertEqual(read(better, better), "for")
        self.assertEqual(read(sign_only, better), "inconclusive")
        # the qualified-in-both sample has to point the same way
        self.assertEqual(read(better, worse), "inconclusive")
        self.assertEqual(read(worse, worse), "against")
        self.assertEqual(read(worse, better), "inconclusive")

    def test_the_fold_has_three_readings(self):
        split = self.row()
        self.assertEqual(check.decide_fold(split, True, "for")[0], "SUPPORTS")
        # a lower error next season with an interval through zero settles nothing
        verdict, why = check.decide_fold(split, True, "inconclusive")
        self.assertEqual(verdict, "INCONCLUSIVE")
        self.assertIn("next-season interval spans zero", why)
        self.assertEqual(check.decide_fold(split, False, "for")[0], "INCONCLUSIVE")
        self.assertEqual(check.decide_fold(self.row(ci_high=0.2), True, "for")[0], "INCONCLUSIVE")
        self.assertEqual(check.decide_fold(split, True, "against")[0], "AGAINST")
        worse_halves = self.row(difference=0.8, ci_low=0.2, ci_high=1.5)
        self.assertEqual(check.decide_fold(worse_halves, True, "for")[0], "AGAINST")


class TestRun(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pitches, cls.appearances, cls.board = synthetic_seasons([2025, 2026, 2027])
        before = (cls.pitches["game_year"] < 2027).to_numpy()
        cls.waiting = check.run(
            cls.pitches[before].reset_index(drop=True),
            cls.appearances[cls.appearances["game_year"] < 2027].reset_index(drop=True),
            cls.board[cls.board["game_year"] < 2027].reset_index(drop=True),
            None, seasons=[2025, 2026], level_resamples=40,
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

    def test_the_date_split_is_one_of_the_tests(self):
        summary = self.waiting["summary"]
        self.assertIn("halves_by_date", set(summary["test"]))
        self.assertNotIn("chronological_halves", set(summary["test"]))
        data = self.waiting["data"]
        rows = check.fold_rows(data, "halves_by_date", [2025], check.by_date(data), 2, score_one_fold=False)
        one = rows[rows["fold"] == 0].iloc[0]
        mine = (
            (self.pitches["batter"] == one["batter"]) & (self.pitches["game_year"] == 2025)
        ).to_numpy()
        early = (day_of_game(self.pitches["game_pk"].to_numpy() % 1000, 40) <= 19)
        scale = mine.sum() / (40 * 4) * 600
        # fold 0 is fit on the games up to the median date and scored on the later ones
        self.assertAlmostEqual(
            one["prediction_raw"], self.pitches.loc[mine & early, "runs_saved"].mean() * scale, places=9
        )
        self.assertAlmostEqual(
            one["target"], self.pitches.loc[mine & ~early, "runs_saved"].mean() * scale, places=9
        )

    def test_the_level_is_reported_beside_the_verdict(self):
        rule = self.waiting["rule"].set_index("method")
        summary = self.waiting["summary"].set_index(["test", "method"])
        self.assertAlmostEqual(
            rule.loc["two_part", "mean_miss"], summary.loc[("split_half", "two_part"), "mean_miss"]
        )
        data = self.waiting["data"]
        rows = check.fold_rows(data, "split_half", [2025, 2026], check.parity(2), 2, score_one_fold=False)
        self.assertAlmostEqual(
            summary.loc[("split_half", "two_part"), "mean_miss"],
            np.mean(rows["target"] - rows["prediction_two_part"]),
        )
        positive = (
            (rows["target"] - rows["prediction_two_part"]).groupby([rows["season"], rows["fold"]]).mean() > 0
        ).sum()
        self.assertEqual(summary.loc[("split_half", "two_part"), "folds_with_positive_mean_miss"], positive)
        sentence = check.level_sentence(self.waiting["level"])
        self.assertIn("not a gate", sentence)
        self.assertIn("on full seasons, which are the columns step 04 saves", sentence)

    def test_the_split_half_mean_miss_is_the_level_of_the_fit_halves(self):
        # with both directions of a season scored, the mean of (held-out
        # raw minus the number) is the mean of (raw minus the number) on
        # the fit halves: an identity, not a second test of the level
        summary = self.waiting["summary"].set_index(["test", "method"])
        level = self.waiting["level"].set_index(["test", "method"])
        for design in ("split_half", "halves_by_date"):
            for method in check.METHODS:
                self.assertAlmostEqual(
                    summary.loc[(design, method), "mean_miss"],
                    level.loc[(f"level_{design}", method), "raw_minus_number"], places=9,
                )
            self.assertAlmostEqual(summary.loc[(design, "raw"), "mean_miss"], 0.0, places=9)
            self.assertAlmostEqual(level.loc[(f"level_{design}", "raw"), "raw_minus_number"], 0.0)
            self.assertEqual(level.loc[(f"level_{design}", "total"), "fit_share"], 0.5)

    def test_the_full_season_level_is_read_on_the_numbers_step_04_saves(self):
        level = self.waiting["level"].set_index(["test", "method"])
        described = self.waiting["described"]
        data = self.waiting["data"]
        fits, _ = check.full_season_fits(data, [2025, 2026])
        rows = check.full_season_rows(fits)
        self.assertEqual(len(rows), sum(len(estimates) for estimates, _ in fits.values()))
        for method in ("total", "two_part", "two_part_fitted_mean"):
            gap = pd.concat([
                estimates["raw"] - estimates[method] for estimates, _ in fits.values()
            ]).to_numpy()
            row = level.loc[("level_full_season", method)]
            self.assertAlmostEqual(row["raw_minus_number"], gap.mean(), places=12)
            self.assertEqual(row["fit_share"], 1.0)
            self.assertEqual(row["rows"], len(gap))
            # the per-season figures in the detail file average to it, weighted by hitters
            mine = described[described["method"] == method]
            self.assertAlmostEqual(
                np.average(mine["mean_raw_minus_number_runs"], weights=mine["hitters"]),
                row["raw_minus_number"], places=12,
            )
            # and it is the points figure with the sign turned, season by season
            for season, (estimates, details) in fits.items():
                one = mine[mine["season"] == season].iloc[0]
                self.assertAlmostEqual(
                    one["mean_minus_raw_mean_points"],
                    -np.mean((estimates["raw"] - estimates[method]).to_numpy() * details["points_per_run"]),
                    places=9,
                )
        # the saved number's level per season is its two part terms added up
        mine = described[described["method"] == "two_part"]
        self.assertTrue(np.allclose(
            mine["level_term_choices"] + mine["level_term_contact"],
            mine["mean_raw_minus_number_runs"], atol=1e-9,
        ))
        self.assertTrue(np.isfinite(mine[["weight_kept_choices", "weight_kept_contact"]].to_numpy()).all())

    def test_the_level_resamples_whole_hitters(self):
        rows = pd.DataFrame({
            "season": [2025, 2025, 2026, 2026],
            "batter": [1, 2, 1, 2],
            "points_per_run": [2.0, 2.0, 4.0, 4.0],
            "prediction_raw": [1.0, 3.0, 1.0, 3.0],
        })
        for method in check.METHODS:
            rows[f"prediction_{method}"] = rows["prediction_raw"]
        # one hitter half a run under raw in both seasons, the other at raw
        rows["prediction_two_part"] = [0.5, 3.0, 0.5, 3.0]
        rows["prediction_total"] = rows["prediction_raw"] + 0.25
        level = check.level_against_raw(rows, "full_season").set_index("method")
        self.assertAlmostEqual(level.loc["two_part", "raw_minus_number"], 0.25)
        self.assertAlmostEqual(level.loc["two_part", "raw_minus_number_points"], 0.75)
        self.assertEqual(level.loc["two_part", "seasons_with_number_below_raw"], 2)
        self.assertEqual(level.loc["two_part", "seasons_same_sign"], 2)
        self.assertEqual(level.loc["two_part", "hitters"], 2)
        # with no refit given, the SE holds the fits fixed and says so
        self.assertTrue((level["se_basis"] == check.SE_FITS_FIXED).all())
        self.assertTrue(np.isnan(check.level_errors(level.loc["two_part"])))
        # two hitters drawn whole: the mean is 0, 0.25 or 0.5, so the SE is near 0.25 / sqrt(2)
        self.assertAlmostEqual(level.loc["two_part", "raw_minus_number_se"], 0.25 / np.sqrt(2), delta=0.01)
        self.assertEqual(level.loc["two_part", "raw_minus_number_se"],
                         level.loc["two_part", "raw_minus_number_se_fits_fixed"])
        # both seasons sit at 0.25: no season-to-season spread
        self.assertAlmostEqual(level.loc["two_part", "raw_minus_number_season_se"], 0.0)
        # a number that is off by the same amount for everyone has no resampling error
        self.assertAlmostEqual(level.loc["total", "raw_minus_number"], -0.25)
        self.assertAlmostEqual(level.loc["total", "raw_minus_number_se"], 0.0)
        self.assertEqual(level.loc["total", "seasons_with_number_below_raw"], 0)
        self.assertEqual(level.loc["total", "seasons_same_sign"], 2)
        self.assertEqual(level.loc["raw", "raw_minus_number"], 0.0)
        # a refit frame replaces the SE for the methods it carries, and only those
        refit = pd.DataFrame({
            "se": [0.01], "points_se": [0.03], "ci_low": [0.23], "ci_high": [0.27],
            "resamples_same_sign": [1.0], "resamples": [300], "em_iterations": [150], "em_check": [0.0],
        }, index=["two_part"])
        level = check.level_against_raw(rows, "full_season", refit=refit).set_index("method")
        self.assertEqual(level.loc["two_part", "se_basis"], check.SE_REFIT)
        self.assertEqual(level.loc["two_part", "raw_minus_number_se"], 0.01)
        self.assertAlmostEqual(level.loc["two_part", "raw_minus_number_se_fits_fixed"],
                               0.25 / np.sqrt(2), delta=0.01)
        self.assertAlmostEqual(check.level_errors(level.loc["two_part"]), 25.0)
        self.assertEqual(level.loc["total", "se_basis"], check.SE_FITS_FIXED)

    def test_the_refit_se_moves_the_fit_with_the_hitters(self):
        data = self.waiting["data"]
        fits, full = check.full_season_fits(data, [2025, 2026])
        inputs = check.season_inputs(data, full, [2025, 2026])
        # on every hitter once, the refit reproduces the fits the level is read on
        once = check.refit_levels(inputs, np.arange(len(inputs["season"])), cm.SHRINKAGE_EM_ITERATIONS)
        fixed = check.level_against_raw(check.full_season_rows(fits), "full_season").set_index("method")
        for method in ("total", "two_part", "two_part_fitted_mean", "independent_parts"):
            self.assertAlmostEqual(once[method][0], fixed.loc[method, "raw_minus_number"], places=9)
        self.assertNotIn("joint_count", once)
        refit = check.level_refit(inputs, resamples=60)
        # the same seed gives the same figures
        again = check.level_refit(inputs, resamples=60)
        self.assertTrue(np.allclose(refit["se"].astype(float), again["se"].astype(float)))
        self.assertLess(refit.loc["two_part", "em_check"], check.LEVEL_REFIT_EM_TOLERANCE)
        # the unshrunk number is raw itself: no level and no error
        self.assertEqual(refit.loc["raw", "se"], 0.0)
        for method in (check.TODAY, "two_part"):
            se = refit.loc[method, "se"]
            # a finite, nonzero error, smaller than the fits-held-fixed one: the
            # pull differs between hitters far more than the fitted level moves
            self.assertGreater(se, 0.0)
            self.assertLess(se, fixed.loc[method, "raw_minus_number_se_fits_fixed"])
            self.assertLessEqual(refit.loc[method, "ci_low"], fixed.loc[method, "raw_minus_number"])
            self.assertGreaterEqual(refit.loc[method, "ci_high"], fixed.loc[method, "raw_minus_number"])
        # in the run, the full seasons carry the refit SE and the part-season designs do not
        level = self.waiting["level"].set_index(["test", "method"])
        self.assertEqual(level.loc[("level_full_season", "two_part"), "se_basis"], check.SE_REFIT)
        self.assertEqual(level.loc[("level_full_season", check.TODAY), "se_basis"], check.SE_REFIT)
        self.assertEqual(level.loc[("level_full_season", "joint_count"), "se_basis"], check.SE_FITS_FIXED)
        for design in ("split_half", "two_thirds", "three_quarters", "halves_by_date"):
            self.assertEqual(level.loc[(f"level_{design}", "two_part"), "se_basis"], check.SE_FITS_FIXED)

    def test_what_is_said_of_the_saved_column_comes_from_full_seasons(self):
        def level(full_today, full_two, half_two, full_error=0.02, basis=check.SE_REFIT):
            rows = []
            for test, method, value, error, kind in (
                ("level_full_season", "total", full_today, 0.03, basis),
                ("level_full_season", "two_part", full_two, full_error, basis),
                ("level_split_half", "total", -0.4, 0.12, check.SE_FITS_FIXED),
                ("level_split_half", "two_part", half_two, 0.12, check.SE_FITS_FIXED),
            ):
                rows.append({"test": test, "method": method, "raw_minus_number": value,
                             "raw_minus_number_se": error, "raw_minus_number_points": 2.7 * value,
                             "raw_minus_number_points_se": 2.7 * error, "se_basis": kind,
                             "raw_minus_number_ci_low": value - 2 * error,
                             "raw_minus_number_ci_high": value + 2 * error,
                             "seasons": 6, "seasons_same_sign": 6})
            return pd.DataFrame(rows)

        # far off on half a season, 0.12 on the full one with a refit SE of 0.02: a small
        # bias, detected, and the size quoted is the full-season one
        sentence = check.saved_column_sentence(level(-0.30, 0.12, 0.34), "xchase_plus_two_part")
        self.assertIn("is biased low by about 0.12 runs (0.3 points), small but detectable", sentence)
        self.assertIn("refit on each hitter resample", sentence)
        self.assertIn("low in 6 of 6 seasons", sentence)
        self.assertIn("today's number is off by about 2.5 times as much, the other way", sentence)
        self.assertIn("the half-season figure is not the level of the saved column", sentence)
        self.assertNotIn("not a detectable bias", sentence)
        self.assertNotIn("about as far off", sentence)
        # the same level with a refit SE of 0.08: within 2 SE, not called a bias
        sentence = check.saved_column_sentence(level(-0.30, 0.12, 0.34, full_error=0.08),
                                               "xchase_plus_two_part")
        self.assertIn("within 2 standard errors of zero", sentence)
        self.assertIn("so not a detectable bias", sentence)
        # an SE that holds the fits fixed draws no conclusion either way
        sentence = check.saved_column_sentence(level(-0.30, 0.12, 0.34, basis=check.SE_FITS_FIXED),
                                               "xchase_plus_two_part")
        self.assertIn("nothing is said here on whether that is a detectable bias", sentence)
        self.assertNotIn("biased low by", sentence)
        # further off than today's: a detectable bias, not a small one
        sentence = check.saved_column_sentence(level(-0.30, 0.48, 1.02, full_error=0.03),
                                               "chase_plus_two_part")
        self.assertIn("is biased low by about 0.48 runs (1.3 points), a detectable bias", sentence)
        self.assertIn("about 1.6 times as far off as today's number is the other way", sentence)
        self.assertNotIn("small but", sentence)
        self.assertNotIn("1.02 runs", sentence.split("Fit on less")[0])
        # a half-season figure within its own SE of the full-season one is
        # not called further off, though the point is larger
        sentence = check.saved_column_sentence(level(-0.30, 0.035, 0.048), "xchase_plus_two_part")
        self.assertNotIn("further off", sentence)
        self.assertIn("Fit on less of a season its level is about the same (+0.05 on half a season, "
                      "+0.04 on a full season; the half-season figure is within its own SE of 0.12",
                      sentence)
        self.assertFalse(check.level_grows_on_fewer_games(level(-0.30, 0.035, 0.048)))
        self.assertTrue(check.level_grows_on_fewer_games(level(-0.30, 0.12, 0.34)))

    def test_the_full_season_reading_takes_out_only_the_two_part_numbers_own_level(self):
        described = pd.DataFrame([
            {"test": "full_season", "method": "total", "heavy_decile_applied_shrink_runs": 2.6,
             "heavy_decile_applied_shrink_points": 7.0, "selective_decile_applied_shrink_runs": -1.9,
             "selective_decile_applied_shrink_points": -5.2, "heavy_decile_move_points": 0.0,
             "selective_decile_move_points": 0.0, "move_mean_points": 0.0,
             "mean_minus_raw_mean_points": 0.8},
            {"test": "full_season", "method": "two_part", "heavy_decile_applied_shrink_runs": 0.2,
             "heavy_decile_applied_shrink_points": 0.5, "selective_decile_applied_shrink_runs": -1.5,
             "selective_decile_applied_shrink_points": -4.1, "heavy_decile_move_points": -6.5,
             "selective_decile_move_points": 1.1, "move_mean_points": -1.1,
             "mean_minus_raw_mean_points": -0.3},
        ])
        ends = {row["end"]: row for row in check.full_season_ends(described, [
            {"test": "none", "end": "heaviest-chasing tenth"},
        ])}
        heavy, selective = ends["heaviest-chasing tenth"], ends["most selective tenth"]
        # today's level error (0.8 of the 1.1) is part of today's miss and stays in
        self.assertAlmostEqual(heavy["two_part_move_less_own_level_points"], -6.2)
        self.assertAlmostEqual(selective["two_part_move_less_own_level_points"], 1.4)
        self.assertAlmostEqual(heavy["two_part_own_level_points"], -0.3)
        self.assertNotIn("two_part_move_beyond_level_points", heavy)

    def test_each_pair_is_read_on_its_own(self):
        pairs = self.waiting["one_pair"]
        self.assertEqual(len(pairs), len(check.METHODS) - 1)        # one pair, 2025 -> 2026
        self.assertEqual(set(pairs["season"]), {2025})
        self.assertTrue(pairs["next_season_reading"].isin(["for", "against", "inconclusive"]).all())
        summary = self.waiting["summary"].set_index(["test", "method"])
        self.assertAlmostEqual(
            pairs.set_index("method").loc["two_part", "difference_pct"],
            summary.loc[("next_season_100_pa", "two_part"), "difference_pct"],
        )

    def test_it_waits_for_2027_until_the_season_exists(self):
        self.assertEqual(self.waiting["fold_status"], "waiting for 2027")
        self.assertEqual(len(self.waiting["fold_rule"]), 0)

    def test_it_waits_for_2027_to_finish(self):
        pitches, appearances, board = synthetic_seasons([2025, 2026, 2027], games_in={2027: 30})
        data = check.PricedPitches(pitches, appearances, board)
        status, summary, reading = check.out_of_sample_fold(data)
        # 30 of 40 games: every hitter qualifies on the stub board, and it still is not scored
        self.assertTrue(status.startswith("waiting for 2027 to finish (75%"))
        self.assertEqual(len(summary), 0)
        self.assertEqual(len(reading), 0)

    def test_the_2027_fold_is_scored_once_the_season_exists(self):
        data = check.PricedPitches(self.pitches, self.appearances, self.board)
        status, summary, rule = check.out_of_sample_fold(data)
        self.assertTrue(status.startswith("scored on 2027"))
        self.assertEqual(
            set(summary["test"]),
            {"2027_split_half", "2027_next_season", "2027_next_season_100_pa"}
        )
        self.assertEqual(set(rule["method"]), set(check.METHODS) - {"total"})
        self.assertTrue((rule["test"] == "reading_of_the_2027_fold").all())
        self.assertTrue(rule["verdict"].isin(["SUPPORTS", "AGAINST", "INCONCLUSIVE"]).all())
        self.assertTrue(rule["next_season_reading"].isin(["for", "against", "inconclusive"]).all())
        # the reading is the interval's, not the sign's
        by = summary.set_index(["test", "method"])
        for _, row in rule.iterrows():
            wide = by.loc[("2027_next_season_100_pa", row["method"])]
            if row["next_season_reading"] == "for":
                self.assertLess(wide["ci_high"], 0)
            if row["verdict"] == "SUPPORTS":
                self.assertEqual(row["next_season_reading"], "for")
        self.assertEqual(rule.set_index("method").loc["raw", "verdict"], "AGAINST")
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
                    out["level"], out["reproduction"], *fold, out["seasons"], out["one_pair"],
                )
                text = path.read_text(encoding="utf-8")
                self.assertIn("## The verdict", text)
                self.assertIn("not a pre-registration", text)
                self.assertIn(f"**Status: {fold[0]}.**", text)
                self.assertIn("The level (not a gate)", text)
                self.assertIn("as step 04 saves it", text)
                self.assertIn("Full season (as saved)", text)
                self.assertIn("not an out-of-sample test of the level", text)
                self.assertNotIn("biased the other way", text)
                self.assertIn("fits held fixed", text)
                self.assertIn("every number refit on each hitter resample", text)
                self.assertNotIn("within 2 standard errors of zero and not a detectable bias", text)

                self.assertNotIn("beyond the level", text)
                self.assertIn("## The shrink target and the level", text)
                # the saved column is the plain-mean version, and the report says when and why
                self.assertIn("Since 2026-12-06 step 04 saves the two-part number shrunk toward the "
                              "plain means", text)
                self.assertIn("are not a test of it; the 2027 fold is the clean test", text)
                self.assertIn(check.METHODS["two_part_fitted_mean"], text)
                self.assertNotIn("step 04 saves the fitted-mean version", text)
                self.assertNotIn("average weight", text)
                self.assertIn("Level term, choices", text)
                self.assertIn("Changed 2026-12-06, before any 2027 pitch: the two-part column the "
                              "fold tests became the plain-mean version", text)
                self.assertIn("each about its fitted prior mean", text)
                self.assertNotIn("not a tested proposal", text)
                self.assertIn("Halves by date", text)
                self.assertNotIn("hronological", text)
                self.assertIn("INCONCLUSIVE", text)
                self.assertNotIn("The same gates", text)
                self.assertNotIn("—", text)       # no em dashes, as the README


if __name__ == "__main__":
    unittest.main()
