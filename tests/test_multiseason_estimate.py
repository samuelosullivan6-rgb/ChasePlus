"""
Unit tests for scripts/30_build_multiseason_estimate.py on synthetic
hitter-seasons: the filter against direct Gaussian conditioning, the fit,
what each season's estimate is allowed to see, the comparisons, the 2027
fold and the report's wording. No data/ needed.

Run with:  .venv/bin/python -m unittest tests.test_multiseason_estimate -v
"""

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
from scipy import stats

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import chase_model as cm  # noqa: E402

_spec = importlib.util.spec_from_file_location("multiseason", SCRIPTS / "30_build_multiseason_estimate.py")
ms = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ms)

LEAGUE = 40.0


def synthetic_table(seasons=range(2021, 2027), hitters=160, spread=20.0, carry=0.9, se=9.0, seed=0,
                    missing=0.15, unqualified=0.15, share=None):
    """
    Hitter-seasons drawn from the model itself, in the shape load() gives.
    Everybody's talent follows the AR(1); some seasons are missing and
    some are short (100-250 PA, not qualified, noisier).
    """

    rng = np.random.default_rng(seed)
    seasons = list(seasons)
    talent = rng.normal(0, spread, hitters)
    rows = []

    for season in seasons:
        if season != seasons[0]:
            talent = carry * talent + rng.normal(0, spread * np.sqrt(1 - carry ** 2), hitters)
        kind = rng.random(hitters)
        for hitter in range(hitters):
            if kind[hitter] < missing:
                continue
            short = kind[hitter] < missing + unqualified
            pa = int(rng.integers(100, 250)) if short else int(rng.integers(350, 700))
            error = se * np.sqrt(500 / pa)
            rows.append({
                "batter": 1000 + hitter, "player": f"Hitter {hitter}", "game_year": season,
                "plate_appearances": pa, "opportunities": 2 * pa, "qualified": not short,
                "season_share": (share or {}).get(season, 1.0),
                "plus_raw": 102 + talent[hitter] + rng.normal(0, error), "plus_se": error,
                "chase_rate": 30 - 0.2 * talent[hitter] + rng.normal(0, 1),
            })

    table = pd.DataFrame(rows)
    return add_board_columns(table)


def add_board_columns(table):
    """Runs, and a one-season headline shrunk as step 04 does it."""

    table = table.copy()
    table["league_chase_cost_per_600_pa"] = LEAGUE
    table["runs_saved_per_600_pa"] = (table["plus_raw"] - 100) * LEAGUE / 100
    table["standard_error_per_600_pa"] = table["plus_se"] * LEAGUE / 100
    for column in ("headline", "two_part", "headline_sd", "plus", "plus_posterior_sd"):
        table[column] = np.nan
    for _, one in table[table["qualified"]].groupby("game_year"):
        tau2, toward, _ = cm.estimate_between_hitter_variance(one["runs_saved_per_600_pa"],
                                                              one["standard_error_per_600_pa"])
        shrunk, factor = cm.shrink(one["runs_saved_per_600_pa"], one["standard_error_per_600_pa"], tau2, toward)
        table.loc[one.index, "headline"] = shrunk
        table.loc[one.index, "two_part"] = shrunk + 0.1
        table.loc[one.index, "headline_sd"] = np.sqrt((1 - factor)) * one["standard_error_per_600_pa"]
    table["plus"] = 100 + table["headline"] * 100 / LEAGUE
    table["plus_posterior_sd"] = table["headline_sd"] * 100 / LEAGUE
    return table


class TestTheFilter(unittest.TestCase):

    def test_one_season_is_ordinary_shrinkage(self):
        values, errors = np.array([10.0, -4.0, 1.0]), np.array([3.0, 5.0, 8.0])
        mean, variance, weight, _ = ms.filter_hitters(values[:, None], errors[:, None], 7.0, 0.9)
        expected, factor = cm.shrink(values, errors, 49.0, 0.0)
        np.testing.assert_allclose(mean, expected)
        np.testing.assert_allclose(weight, 1 - factor)
        np.testing.assert_allclose(variance, 49.0 * factor)

    def test_matches_direct_conditioning_with_seasons_missing(self):
        # The whole history is one multivariate normal: talent covariance
        # spread^2 carry^|gap|, noise on the diagonal. The last season is
        # missing for one hitter and a middle one for another.
        spread, carry = 7.0, 0.8
        values = np.array([[5.0, np.nan, 9.0, 2.0], [np.nan, -3.0, -6.0, np.nan], [np.nan, np.nan, np.nan, 4.0]])
        errors = np.array([[3.0, np.nan, 4.0, 5.0], [np.nan, 6.0, 3.0, np.nan], [np.nan, np.nan, np.nan, 2.0]])
        mean, variance, _, likelihood = ms.filter_hitters(values, errors, spread, carry)
        years = np.arange(4)
        for hitter in range(3):
            seen = ~np.isnan(values[hitter])
            talent = spread ** 2 * carry ** np.abs(years[seen][:, None] - years[seen][None])
            total = talent + np.diag(errors[hitter][seen] ** 2)
            now = spread ** 2 * carry ** np.abs(years[seen] - 3)
            gain = np.linalg.solve(total, now)
            self.assertAlmostEqual(mean[hitter], gain @ values[hitter][seen])
            self.assertAlmostEqual(variance[hitter], spread ** 2 - gain @ now)
            self.assertAlmostEqual(
                likelihood[hitter],
                stats.multivariate_normal(np.zeros(seen.sum()), total).logpdf(values[hitter][seen]))

    def test_no_change_is_a_precision_weighted_mean(self):
        values, errors = np.array([[4.0, 10.0]]), np.array([[2.0, 4.0]])
        mean, *_ = ms.filter_hitters(values, errors, 5.0, 1.0)
        weights = 1 / np.array([2.0, 4.0]) ** 2
        self.assertAlmostEqual(mean[0], (weights @ values[0]) / (weights.sum() + 1 / 25))

    def test_a_value_without_an_error_stops(self):
        for bad in (np.nan, 0.0):
            with self.assertRaises(ValueError):
                ms.filter_hitters(np.array([[1.0]]), np.array([[bad]]), 5.0, 0.9)


class TestTheFit(unittest.TestCase):

    def test_recovers_spread_and_carry(self):
        table = synthetic_table(hitters=1500, spread=20.0, carry=0.9, seed=3)
        _, deviations, errors, _, _ = ms.panel_through(table, 2026)
        spread, carry = ms.fit_model(deviations, errors)
        self.assertAlmostEqual(spread, 20.0, delta=1.0)
        self.assertAlmostEqual(carry, 0.9, delta=0.015)

    def test_one_season_has_no_carry(self):
        _, deviations, errors, _, _ = ms.panel_through(synthetic_table(), 2021)
        spread, carry = ms.fit_model(deviations, errors)
        self.assertGreater(spread, 0)
        self.assertTrue(np.isnan(carry))

    def test_weights_are_repeats(self):
        _, deviations, errors, _, _ = ms.panel_through(synthetic_table(hitters=60), 2024)
        times = np.random.default_rng(0).integers(0, 3, len(deviations))
        weighted = ms.fit_model(deviations, errors, hitter_weights=times)
        repeated = ms.fit_model(np.repeat(deviations, times, axis=0), np.repeat(errors, times, axis=0))
        np.testing.assert_allclose(weighted, repeated, atol=2e-3)

    def test_finds_a_step_that_reshuffled_hitters_and_not_one_that_did_not(self):
        table = synthetic_table(hitters=400, seed=5)
        _, deviations, errors, _, _ = ms.panel_through(table, 2026)
        self.assertLess(ms.step_change(deviations, errors, 5)["likelihood_ratio"], 7)
        shaken = deviations.copy()
        shaken[:, 5] += np.random.default_rng(1).normal(0, 15, len(shaken))
        found = ms.step_change(shaken, errors, 5)
        self.assertGreater(found["likelihood_ratio"], 20)
        self.assertAlmostEqual(found["extra_sd"], 15, delta=4)


class TestWhatASeasonMaySee(unittest.TestCase):

    def test_later_seasons_change_nothing(self):
        table = synthetic_table()
        changed = table.copy()
        later = changed["game_year"] > 2023
        changed.loc[later, "plus_raw"] += 50 * np.sin(np.arange(later.sum()))
        for before, after in zip(ms.estimate_season(table, 2023), ms.estimate_season(changed, 2023)):
            if isinstance(before, dict):
                self.assertEqual(before, after)
            else:
                pd.testing.assert_frame_equal(before, after)

    def test_only_qualified_hitters_are_printed_and_short_seasons_are_used(self):
        table = synthetic_table()
        estimates, _ = ms.estimate_season(table, 2024)
        qualified = table[(table["game_year"] == 2024) & table["qualified"]]
        self.assertEqual(set(estimates["batter"]), set(qualified["batter"]))
        strict, _ = ms.estimate_season(table, 2024, floor_pa=None)
        self.assertGreater(estimates["seasons_used"].sum(), strict["seasons_used"].sum())

    def test_the_floor(self):
        table = synthetic_table()
        two = table[table["qualified"] & table["game_year"].isin([2022])]["batter"]
        hitter = next(b for b in two if len(table[(table["batter"] == b) & (table["game_year"] == 2021)]))
        row = (table["batter"] == hitter) & (table["game_year"] == 2021)
        for appearances, used in ((99, 1), (100, 2)):
            table.loc[row, ["qualified", "plate_appearances", "opportunities"]] = [False, appearances, 400]
            estimates, _ = ms.estimate_season(table, 2022)
            self.assertEqual(estimates.set_index("batter").loc[hitter, "seasons_used"], used)

    def test_level_is_the_plain_mean_of_the_qualified(self):
        table = synthetic_table()
        _, _, _, levels, _ = ms.panel_through(table, 2026)
        one = table[(table["game_year"] == 2025) & table["qualified"]]
        self.assertAlmostEqual(levels[2025], one["plus_raw"].mean())

    def test_earlier_seasons_pull_the_estimate_their_way(self):
        table = synthetic_table()
        full, _ = ms.estimate_season(table, 2026)
        alone, _ = ms.estimate_season(table, 2026, hide_past=True)
        self.assertTrue((alone["seasons_used"] == 1).all())
        self.assertLess(full["estimate_sd"].mean(), alone["estimate_sd"].mean())
        rookies = full["seasons_used"] == 1
        np.testing.assert_allclose(full.loc[rookies, "estimate"], alone.loc[rookies, "estimate"])
        # the forecast is closer to the level and less sure
        self.assertTrue(((full["forecast"] - full["level"]).abs()
                         <= (full["estimate"] - full["level"]).abs() + 1e-12).all())
        self.assertTrue((full["forecast_sd"] > full["estimate_sd"]).all())

    def test_runs_and_points_agree_when_the_scale_never_moves(self):
        table = synthetic_table()
        points, _ = ms.estimate_season(table, 2026)
        runs, _ = ms.estimate_season(table, 2026, unit=ms.RUNS)
        np.testing.assert_allclose(points["estimate"], runs["estimate"], atol=1e-2)

    def test_gaps_in_the_data_stop_the_run(self):
        table = synthetic_table()
        with self.assertRaises(SystemExit):
            ms.panel_through(pd.concat([table, table.iloc[:1]]), 2026)
        with self.assertRaises(SystemExit):
            ms.panel_through(table[table["game_year"] != 2023], 2026)
        broken = table.copy()
        broken.loc[broken.index[broken["qualified"]][0], "plus_se"] = np.nan
        with self.assertRaises(SystemExit):
            ms.panel_through(broken, 2026)


class TestTheSimpleRule(unittest.TestCase):

    def test_543_by_hand(self):
        table = synthetic_table()
        rule = ms.weighted_seasons(table, 2024).set_index("batter")["estimate"]
        batters, deviations, errors, levels, now = ms.panel_through(table, 2024)
        spread, _ = ms.fit_model(deviations, errors)
        row = next(i for i in np.flatnonzero(now) if not np.isnan(deviations[i]).any())
        top = bottom = 0.0
        for column, weight in ((3, 1.0), (2, 0.8), (1, 0.6)):      # 2021 is out of reach
            top += weight * deviations[row, column] / errors[row, column] ** 2
            bottom += weight / errors[row, column] ** 2
        points = levels[2024] + top / (bottom + 1 / spread ** 2)
        self.assertAlmostEqual(rule[batters[row]], (points - 100) * LEAGUE / 100)

    def test_the_wording_follows_the_intervals(self):
        def rows(high):
            return pd.DataFrame([{"against": rule, "group": group, "sample": sample, "difference": -1.0,
                                  "ci_low": -2.0, "ci_high": high} for rule in ms.SIMPLE_RULES
                                 for group in ("everyone", "last_qualified") for sample in ms.SAMPLES])
        self.assertIn("clearly lower than each of them", ms.simple_rules_words(rows(-0.1)))
        self.assertNotIn("not that this model is needed", ms.simple_rules_words(rows(-0.1)))
        self.assertIn("not clearly better than any", ms.simple_rules_words(rows(0.1)))
        self.assertIn("not that this model is needed", ms.simple_rules_words(rows(0.1)))
        one = rows(-0.1)
        one.loc[(one["against"] == "fixed_60_40") & (one["group"] == "last_qualified"), "ci_high"] = 0.1
        self.assertIn("not clearly better than 1 of the 3", ms.simple_rules_words(one))

    def test_against_simple_uses_the_pairs_each_rule_has(self):
        rng = np.random.default_rng(0)
        pairs = pd.DataFrame({"batter": range(60), "season_1": np.repeat([2022, 2023, 2024], 20), "weight": 1.0,
                              "outcome": rng.normal(size=60), "outcome_se": 1.0, "seasons_used": 2})
        for method in ("headline", "multi", *ms.SIMPLE_RULES):
            pairs[method] = rng.normal(size=60)
        pairs["last_headline"] = np.where(np.arange(60) % 2, 1.0, np.nan)
        pairs.loc[pairs["season_1"] == 2022, "fixed_fitted"] = np.nan
        out = ms.against_simple({"qualified both": pairs}).set_index(["against", "group"])
        self.assertEqual(out.loc[("fixed_fitted", "everyone"), "pairs"], 40)
        self.assertEqual(out.loc[("fixed_60_40", "last_qualified"), "pairs"], 30)
        gap = (pairs["outcome"] - pairs["multi"]) ** 2 - (pairs["outcome"] - pairs["weights_543"]) ** 2
        self.assertAlmostEqual(out.loc[("weights_543", "everyone"), "difference"], gap.mean())


class TestTheUnit(unittest.TestCase):

    def test_a_stretched_season_shows_in_runs_and_not_in_points(self):
        table = synthetic_table(hitters=600, carry=0.99)
        stretched = table["game_year"] == 2026
        for column in ("runs_saved_per_600_pa", "standard_error_per_600_pa"):
            table.loc[stretched, column] *= 1.2
        out = ms.unit_spreads(table, 2026, resamples=200)
        self.assertAlmostEqual(out["spread_ratio_in_runs"], 1.2 * out["spread_ratio_in_points"])
        self.assertLess(out["spread_ratio_in_points_low"], 1)
        self.assertGreater(out["spread_ratio_in_points_high"], 1)
        self.assertGreater(out["spread_ratio_in_runs_low"], 1)


class TestComparisons(unittest.TestCase):

    def test_the_fixed_weight_uses_finished_pairs_only(self):
        pairs = pd.DataFrame({"season_1": [2022, 2022, 2023], "headline": [10.0, 0.0, 5.0],
                              "last_headline": [0.0, 10.0, 1.0], "outcome": [7.0, 3.0, 100.0]})
        self.assertTrue(np.isnan(ms.fit_fixed_weight(pairs, 2022)))
        self.assertAlmostEqual(ms.fit_fixed_weight(pairs, 2023), 0.7)
        self.assertEqual(ms.fit_fixed_weight(pairs, 2024), 1.0)

    def test_last_season_means_the_season_before(self):
        table = synthetic_table()
        columns = ms.last_season_columns(table).set_index(["batter", "game_year"])
        board = table[table["qualified"]].set_index(["batter", "game_year"])["headline"]
        for (batter, season), row in columns.iterrows():
            if (batter, season - 1) in board.index:
                self.assertEqual(row["last_headline"], board[(batter, season - 1)])
            else:
                self.assertTrue(np.isnan(row["last_headline"]))

    def test_resampling_moves_whole_hitters(self):
        # Two rows of one hitter cancel, so no resample can see a spread.
        draws = ms.resampled_mean([1.0, -1.0, 2.0, -2.0], np.ones(4), [1, 1, 2, 2], resamples=50)
        np.testing.assert_allclose(draws, 0)
        draws = ms.resampled_mean([1.0, 1.0, 2.0, 2.0], np.ones(4), [1, 1, 2, 2], resamples=200)
        self.assertEqual(set(np.round(draws[:, 0], 6)), {1.0, 1.5, 2.0})

    def test_share_of_move(self):
        pairs = pd.DataFrame({"batter": range(6), "headline": 0.0, "multi": [1, -1, 2, -2, 3, -3],
                              "outcome": [0.5, -0.5, 1, -1, 1.5, -1.5], "weight": 1.0})
        self.assertAlmostEqual(ms.share_of_move(pairs, "multi", resamples=20)[0], 0.5)

    def test_one_pair_readings(self):
        def row(low, high, difference=0.0):
            return {"ci_low": low, "ci_high": high, "difference": difference}
        self.assertEqual(ms.read_pair(row(-3, -1), row(0, 0, -1)), "SUPPORTS")
        self.assertEqual(ms.read_pair(row(-3, -1), row(0, 0, 1)), "INCONCLUSIVE")
        self.assertEqual(ms.read_pair(row(-3, 1), row(0, 0, -1)), "INCONCLUSIVE")
        self.assertEqual(ms.read_pair(row(1, 3), row(0, 0, 1)), "AGAINST")

    def test_coverage_reading(self):
        outcome = np.r_[np.zeros(80), np.full(20, 10.0)]
        pairs = pd.DataFrame({"batter": range(100), "outcome": outcome, "outcome_se": 0.6,
                              "multi_next": 0.0, "multi_next_sd": 0.8})
        self.assertEqual(ms.read_coverage(pairs), (0.8, True))
        self.assertFalse(ms.read_coverage(pairs.assign(outcome=0.0))[1])


class TestTheWholeRun(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.table = synthetic_table(hitters=220, seed=11)
        cls.out = ms.run(cls.table, parameter_resamples=4)
        cls.text = ms.report(cls.out)

    def pooled(self, out, method, sample="qualified both"):
        summary = out["summary"]
        return summary[(summary["sample"] == sample) & (summary["group"] == "everyone")
                       & (summary["span"] == "pooled") & (summary["method"] == method)].iloc[0]

    def test_earlier_seasons_help_when_talent_lasts(self):
        self.assertLess(self.pooled(self.out, "multi")["ci_high"], 0)
        self.assertIn("Earlier seasons help.", self.text)
        self.assertNotIn("NOT clear", self.text)

    def test_intervals_hold_when_the_model_is_true(self):
        covered = self.out["coverage"]
        row = covered[(covered["method"] == "multi_next") & (covered["level"] == 0.8)].iloc[0]
        self.assertAlmostEqual(row["share_inside"], 0.8, delta=0.05)

    def test_the_report_changes_its_words_when_the_past_is_useless(self):
        table = synthetic_table(hitters=220, carry=0.05, seed=12)
        out = ms.run(table, parameter_resamples=4)
        # nothing carries over, so the model leans on this season alone
        now = out["estimates"][out["estimates"]["game_year"] == 2026]
        one_season = 20.0 ** 2 / (20.0 ** 2 + 9.0 ** 2)
        self.assertAlmostEqual(now["weight_this_season"].median(), one_season, delta=0.06)
        text = ms.report(out)
        self.assertIn("NOT clear in both samples", text)
        self.assertNotIn("Earlier seasons help.", text)

    def test_the_output_table(self):
        estimates = self.out["estimates"]
        self.assertEqual(len(estimates), int(self.table["qualified"].sum()))
        self.assertFalse(estimates.duplicated(["batter", "game_year"]).any())
        np.testing.assert_allclose(estimates["multi_shift"],
                                   estimates["xchase_plus_multi"] - estimates["xchase_plus"])
        np.testing.assert_allclose(estimates["runs_saved_multi"] * 100 / LEAGUE + 100,
                                   estimates["xchase_plus_multi"])
        first = estimates["game_year"] == 2021
        self.assertTrue(estimates.loc[first, "xchase_plus_next"].isna().all())
        self.assertTrue(estimates.loc[~first, "xchase_plus_next"].notna().all())
        # the headline comes through untouched
        board = self.table[self.table["qualified"]].set_index(["batter", "game_year"])["plus"]
        mine = estimates.set_index(["batter", "game_year"])["xchase_plus"]
        pd.testing.assert_series_equal(mine.sort_index(), board.sort_index(), check_names=False)

    def test_waiting_for_2027(self):
        self.assertEqual(self.out["fold_status"], "waiting for 2027")
        self.assertIsNone(self.out["fold"])
        self.assertIn("**waiting for 2027**", self.text)
        summary = ms.summary_file(self.out)
        self.assertIn("waiting for 2027", summary.loc[summary["test"] == "2027_fold", "reading"].tolist())

    def test_a_drifted_2026_fit_is_said_out_loud(self):
        # The synthetic fit is not the recorded one, so the report says so.
        self.assertTrue(self.out["recorded_drift"])
        self.assertIn("THIS RUN NO LONGER GIVES IT", self.text)

    def test_the_2027_fold(self):
        seasons = range(2021, 2028)
        unfinished = synthetic_table(seasons, hitters=120, seed=11, share={2027: 0.5})
        ready, words = ms.fold_status(unfinished)
        self.assertFalse(ready)
        self.assertIn("50%", words)

        table = synthetic_table(seasons, hitters=120, seed=11)
        with self.assertRaises(SystemExit):
            ms.run(table, parameter_resamples=2)

        _, fit = ms.estimate_season(table, 2026)
        recorded = {name: fit[name] for name in ("spread", "carry", "level")}
        with mock.patch.object(ms, "RECORDED_2026", recorded):
            out = ms.run(table, parameter_resamples=2)
            text = ms.report(out)
        self.assertIn(out["fold"]["reading"], ("SUPPORTS", "INCONCLUSIVE", "AGAINST"))
        self.assertIn(f"Reading: **{out['fold']['reading']}**", text)
        self.assertNotIn("NO LONGER GIVES IT", text)
        # 2027 stays out of the seasons the design was chosen on.
        self.assertEqual(out["tested"], [2022, 2023, 2024, 2025])


if __name__ == "__main__":
    unittest.main()
