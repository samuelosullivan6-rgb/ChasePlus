"""
Unit tests for scripts/survivorship.py on synthetic data: the pieces the
survivorship check (step 24) is built from. No data/ needed.

The last class reads committed result files only: it holds the survivor
rows of results/xchase/survivorship.csv to the files they mirror, so a
rerun of step 09, 14 or 16 that is not followed by step 24 is noticed,
and it holds every recorded verdict of the rule, at every floor, to the
rule as survivorship.py states it.

Run with:  .venv/bin/python -m unittest tests.test_survivorship -v
"""

import ast
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "scripts"))

import survivorship as sv  # noqa: E402


def synthetic_pitches(hitters=60, seasons=(2021, 2022), seed=0):
    """Priced off-zone pitches for a small league, and its plate appearances."""

    rng = np.random.default_rng(seed)
    pitches, appearances = [], []
    for season in seasons:
        games = 40 if season == seasons[0] else 30          # a shorter second season
        for batter in range(hitters):
            pa = int(rng.integers(5, 400))
            n = max(2, int(pa * rng.uniform(1.6, 2.4)))
            rate = rng.uniform(0.15, 0.45)
            chase = (rng.random(n) < rate).astype(int)
            cost = chase * rng.gamma(2.0, 0.05, n)
            expected = np.full(n, 0.03)
            pitches.append(pd.DataFrame({
                "batter": batter, "game_year": season, "game_pk": rng.integers(0, games, n) + season * 1000,
                "is_chase": chase, "chase_cost": cost, "runs_saved": expected - cost}))
            appearances.append({"batter": batter, "game_year": season, "plate_appearances": pa})
    return pd.concat(pitches, ignore_index=True), pd.DataFrame(appearances)


class TestHitterSeasons(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pitches, cls.appearances = synthetic_pitches()
        cls.table = sv.hitter_seasons_from_pitches(cls.pitches, cls.appearances)

    def test_one_row_per_hitter_season_for_every_hitter(self):
        self.assertEqual(len(self.table), 120)
        self.assertFalse(self.table.duplicated(["batter", "game_year"]).any())

    def test_league_averages_exactly_100_weighted_by_pa(self):
        # step 04's property: the baseline is built from the same pitches,
        # so here it holds once runs saved are centred on the league
        pitches = self.pitches.copy()
        for season, g in pitches.groupby("game_year"):
            pitches.loc[g.index, "runs_saved"] = g["chase_cost"].mean() - g["chase_cost"]
        table = sv.hitter_seasons_from_pitches(pitches, self.appearances)
        for _, g in table.groupby("game_year"):
            mean = np.average(g["plus_raw"], weights=g["plate_appearances"])
            self.assertAlmostEqual(mean, 100.0, places=9)

    def test_one_hitter_by_hand(self):
        row = self.table[(self.table["batter"] == 7) & (self.table["game_year"] == 2021)].iloc[0]
        mine = self.pitches[(self.pitches["batter"] == 7) & (self.pitches["game_year"] == 2021)]
        season = self.pitches[self.pitches["game_year"] == 2021]
        pa = self.appearances[self.appearances["game_year"] == 2021]
        league = season["chase_cost"].sum() / pa["plate_appearances"].sum() * 600
        scale = len(mine) / row["plate_appearances"] * 600
        self.assertAlmostEqual(row["league_chase_cost_per_600_pa"], league, places=10)
        self.assertAlmostEqual(row["plus_raw"],
                               100 + 100 * mine["runs_saved"].mean() * scale / league, places=9)
        self.assertAlmostEqual(row["plus_se"], 100 * mine["runs_saved"].std() / np.sqrt(len(mine))
                               * scale / league, places=9)
        self.assertAlmostEqual(row["chase_rate"], 100 * mine["is_chase"].mean(), places=10)
        rate = mine["is_chase"].mean()
        self.assertAlmostEqual(row["chase_rate_se"],
                               100 * np.sqrt(rate * (1 - rate) / len(mine)), places=10)
        covariance = np.cov(mine["runs_saved"], mine["is_chase"])[0, 1]
        self.assertAlmostEqual(row["cov_value_rate"],
                               100 * scale / league * 100 * covariance / len(mine), places=9)

    def test_season_share_is_games_over_the_longest_season(self):
        shares = self.table.groupby("game_year")["season_share"].first()
        self.assertEqual(shares[2021], 1.0)
        self.assertAlmostEqual(shares[2022], 30 / 40, places=10)

    def test_variant_columns_change_the_rate_and_the_league_scale(self):
        pitches = self.pitches.copy()
        pitches["chase_b"] = 1 - pitches["is_chase"]
        pitches["cost_b"] = 2 * pitches["chase_cost"]
        variant = sv.hitter_seasons_from_pitches(pitches, self.appearances, chase_column="chase_b",
                                                 chase_cost_column="cost_b")
        both = self.table.merge(variant, on=["batter", "game_year"], suffixes=("", "_b"))
        np.testing.assert_allclose(both["chase_rate_b"], 100 - both["chase_rate"])
        np.testing.assert_allclose(both["league_chase_cost_per_600_pa_b"],
                                   2 * both["league_chase_cost_per_600_pa"])


class TestBeyondChaseRate(unittest.TestCase):

    def setUp(self):
        rng = np.random.default_rng(1)
        n = 200
        rate = rng.normal(28, 6, n)
        self.table = pd.DataFrame({
            "game_year": np.repeat([2021, 2022], n // 2), "chase_rate": rate,
            "plus_raw": 100 - 3 * (rate - 28) + rng.normal(0, 10, n),
            "plus_se": 8.0, "chase_rate_se": 1.5, "cov_value_rate": -6.0,
            "qualified": rng.random(n) < 0.6})

    def test_residual_is_fit_on_qualified_hitters_and_given_to_everyone(self):
        out = sv.add_beyond_chase_rate(self.table)
        self.assertFalse(out["beyond"].isna().any())
        for _, season in out.groupby("game_year"):
            fit_on = season[season["qualified"]]
            self.assertAlmostEqual(fit_on["beyond"].mean(), 0.0, places=9)
            self.assertAlmostEqual(np.corrcoef(fit_on["beyond"], fit_on["chase_rate"])[0, 1], 0.0,
                                   places=9)

    def test_standard_error_of_the_residual(self):
        out = sv.add_beyond_chase_rate(self.table)
        for _, season in out.groupby("game_year"):
            fit_on = season[season["qualified"]]
            slope = np.polyfit(fit_on["chase_rate"], fit_on["plus_raw"], 1)[0]
            expected = np.sqrt(8.0 ** 2 + slope ** 2 * 1.5 ** 2 - 2 * slope * -6.0)
            np.testing.assert_allclose(season["beyond_se"], expected)


class TestFloors(unittest.TestCase):

    def setUp(self):
        self.table = pd.DataFrame({
            "batter": [1, 2, 3, 4, 5, 1, 2, 3, 4, 5],
            "game_year": [2021] * 5 + [2022] * 5,
            "plate_appearances": [400, 150, 100, 60, 99, 500, 120, 50, 49, 100],
            "opportunities": [900, 320, 199, 130, 400, 1000, 240, 100, 150, 99],
            "season_share": [1.0] * 5 + [0.5] * 5,
            "qualified": [True, False, False, False, False, True, True, False, False, False]})

    def test_none_is_exactly_the_qualified_rows(self):
        got = sv.second_seasons(self.table, 2022, None)
        self.assertEqual(sorted(got["batter"]), [1, 2])

    def test_floor_needs_pa_and_twice_that_in_pitches(self):
        got = sv.second_seasons(self.table, 2021, 100)
        # 3 has the PA but 199 pitches; 5 has the pitches but 99 PA
        self.assertEqual(sorted(got["batter"]), [1, 2])

    def test_floors_scale_with_the_season_share(self):
        # half a season: 100 PA means 50 PA and 100 pitches
        got = sv.second_seasons(self.table, 2022, 100)
        self.assertEqual(sorted(got["batter"]), [1, 2, 3])

    def test_pairs_keep_a_qualified_first_season_only(self):
        pairs = sv.pair_seasons(self.table, 20)
        self.assertEqual(list(pairs["batter"]), [1])
        self.assertEqual(list(pairs["season_1"]), [2021])
        self.assertIn("plate_appearances_2", pairs.columns)
        self.assertEqual(len(sv.pair_seasons(self.table, None)), 1)

    def test_labels(self):
        self.assertEqual(sv.floor_label(None), "qualified both")
        self.assertEqual(sv.floor_label(100), "100+ PA")
        self.assertEqual(sv.floor_label(100, pitch_floor=False), "100+ PA, no pitch floor")
        self.assertEqual(sv.floor_label(None, pitch_floor=False), "qualified both")

    def test_without_the_pitch_floor_plate_appearances_decide_alone(self):
        # 3 has 100 PA and 199 pitches: out with the pitch floor, in without
        got = sv.second_seasons(self.table, 2021, 100, pitch_floor=False)
        self.assertEqual(sorted(got["batter"]), [1, 2, 3])
        # the PA floor still scales with the season share (50 PA in half a season)
        got = sv.second_seasons(self.table, 2022, 100, pitch_floor=False)
        self.assertEqual(sorted(got["batter"]), [1, 2, 3, 5])
        # and qualification ignores the switch
        got = sv.second_seasons(self.table, 2022, None, pitch_floor=False)
        self.assertEqual(sorted(got["batter"]), [1, 2])

    def test_pairs_pass_the_pitch_floor_switch_on(self):
        table = self.table.copy()
        table.loc[(table["batter"] == 1) & (table["game_year"] == 2022),
                  ["opportunities", "qualified"]] = [60, False]
        self.assertEqual(len(sv.pair_seasons(table, 100)), 0)
        self.assertEqual(list(sv.pair_seasons(table, 100, pitch_floor=False)["batter"]), [1])


def two_seasons(n=2000, true_r=0.9, seed=0):
    """True rates correlated true_r across two seasons, each observed with
    a per-hitter noise SD."""

    rng = np.random.default_rng(seed)
    first = rng.normal(0, 20, n)
    second = true_r * first + np.sqrt(1 - true_r ** 2) * rng.normal(0, 20, n)
    se1, se2 = rng.uniform(6, 14, n), rng.uniform(6, 22, n)
    return (first, second, first + rng.normal(0, se1), second + rng.normal(0, se2), se1, se2)


class TestTrueScoreCorrelation(unittest.TestCase):

    def test_noise_lowers_r_and_the_correction_recovers_it(self):
        first, second, x1, x2, se1, se2 = two_seasons()
        out = sv.true_score_correlation(x1, x2, se1, se2)
        self.assertLess(out["r"], 0.8)
        self.assertAlmostEqual(out["r_true"], 0.9, delta=0.03)
        self.assertAlmostEqual(out["reliability_1"], first.var() / x1.var(), delta=0.03)
        self.assertAlmostEqual(out["reliability_2"], second.var() / x2.var(), delta=0.03)
        self.assertEqual(out["n"], 2000)

    def test_without_noise_r_true_is_r(self):
        first, second, *_ = two_seasons()
        zero = np.zeros(len(first))
        out = sv.true_score_correlation(first, second, zero, zero)
        self.assertAlmostEqual(out["r"], np.corrcoef(first, second)[0, 1], places=12)
        self.assertAlmostEqual(out["r_true"], out["r"], places=12)
        self.assertAlmostEqual(out["reliability_1"], 1.0, places=12)

    def test_mostly_noise_is_not_defined(self):
        rng = np.random.default_rng(3)
        n = 500
        x1, x2 = rng.normal(0, 10, n), rng.normal(0, 10, n)
        se = np.full(n, 9.7)                      # reliability about 0.06
        out = sv.true_score_correlation(x1, x2, se, se)
        self.assertLess(out["reliability_1"], sv.MIN_RELIABILITY)
        self.assertTrue(np.isnan(out["r_true"]))
        self.assertTrue(np.isfinite(out["r"]))

    def test_too_few_rows(self):
        out = sv.true_score_correlation([1.0, 2.0], [1.0, 2.0], [0.1, 0.1], [0.1, 0.1])
        self.assertTrue(np.isnan(out["r"]))

    def test_selection_on_an_outcome_unrelated_to_the_rate(self):
        # the case the real data is in: who is observed next season depends
        # on playing time and a noisy outcome, not on the rate itself
        first, second, x1, x2, se1, se2 = two_seasons(seed=5)
        rng = np.random.default_rng(6)
        playing_time = rng.normal(0, 1, len(first))
        outcome = 0.6 * playing_time + rng.normal(0, 1, len(first))
        kept = outcome > np.quantile(outcome, 0.3)
        se2 = se2 * np.where(playing_time < 0, 1.3, 1.0)      # less playing time, more noise
        x2 = second + rng.normal(0, se2)
        out = sv.true_score_correlation(x1[kept], x2[kept], se1[kept], se2[kept])
        self.assertAlmostEqual(out["r_true"], 0.9, delta=0.04)

    def test_weights(self):
        first, second, x1, x2, se1, se2 = two_seasons(seed=7)
        equal = sv.true_score_correlation(x1, x2, se1, se2, weights=np.ones(len(x1)))
        plain = sv.true_score_correlation(x1, x2, se1, se2)
        self.assertAlmostEqual(equal["r"], plain["r"], places=12)
        precise = sv.true_score_correlation(x1, x2, se1, se2, weights=1 / se2 ** 2)
        self.assertGreater(precise["r"], plain["r"])
        self.assertAlmostEqual(precise["r_true"], 0.9, delta=0.04)


class TestLogit(unittest.TestCase):

    def setUp(self):
        rng = np.random.default_rng(2)
        n = 3000
        self.X = np.column_stack([np.ones(n), rng.normal(size=n), rng.normal(size=n)])
        chance = 1 / (1 + np.exp(-(0.4 + 0.9 * self.X[:, 1] - 0.5 * self.X[:, 2])))
        self.y = (rng.random(n) < chance).astype(float)
        self.cluster = rng.integers(0, 800, n)

    def test_matches_scikit_learn(self):
        from sklearn.linear_model import LogisticRegression
        beta, se, fitted, pseudo = sv.fit_logit(self.X, self.y, self.cluster)
        reference = LogisticRegression(C=np.inf, tol=1e-10, max_iter=1000).fit(
            self.X[:, 1:], self.y)
        np.testing.assert_allclose(beta[1:], reference.coef_[0], atol=1e-4)
        self.assertAlmostEqual(beta[0], reference.intercept_[0], delta=1e-4)
        np.testing.assert_allclose(fitted, reference.predict_proba(self.X[:, 1:])[:, 1], atol=1e-4)
        self.assertTrue(0 < pseudo < 1)

    def test_recovers_the_coefficients_within_its_standard_errors(self):
        beta, se, _, _ = sv.fit_logit(self.X, self.y, self.cluster)
        for estimate, error, truth in zip(beta, se, (0.4, 0.9, -0.5)):
            self.assertLess(abs(estimate - truth), 4 * error)
            self.assertTrue(0.02 < error < 0.2)

    def test_auc_matches_scikit_learn(self):
        from sklearn.metrics import roc_auc_score
        _, _, fitted, _ = sv.fit_logit(self.X, self.y, self.cluster)
        self.assertAlmostEqual(sv.auc(self.y, fitted), roc_auc_score(self.y, fitted), places=12)
        tied = np.round(fitted, 1)
        self.assertAlmostEqual(sv.auc(self.y, tied), roc_auc_score(self.y, tied), places=12)


class TestLeeBounds(unittest.TestCase):

    def test_equal_shares_give_the_naive_gap(self):
        rng = np.random.default_rng(4)
        high, low = rng.normal(1, 1, 300), rng.normal(0, 1, 300)
        naive, lower, upper, trimmed = sv.lee_bounds(high, low, 0.8, 0.8)
        self.assertEqual(trimmed, 0)
        self.assertEqual(lower, naive)
        self.assertEqual(upper, naive)
        self.assertAlmostEqual(naive, high.mean() - low.mean(), places=12)

    def test_bounds_contain_the_truth_under_one_sided_selection(self):
        rng = np.random.default_rng(8)
        n = 20000
        high, low = rng.normal(0.5, 1, n), rng.normal(0.0, 1, n)       # true gap 0.5
        seen_low = low[low > np.quantile(low, 0.3)]                      # the low group loses its worst 30%
        naive, lower, upper, trimmed = sv.lee_bounds(high, seen_low, 1.0, 0.7)
        self.assertLess(naive, 0.5)                    # selection hides part of the gap
        self.assertLessEqual(lower, upper)
        self.assertLess(lower, 0.5)
        self.assertGreater(upper, 0.5)
        self.assertEqual(trimmed, round(n * 0.3))

    def test_trims_whichever_group_is_observed_more(self):
        high, low = np.arange(10.0), np.arange(10.0)
        naive, lower, upper, trimmed = sv.lee_bounds(high, low, 0.5, 1.0)
        self.assertEqual(trimmed, 5)
        self.assertEqual(lower, high.mean() - low[5:].mean())
        self.assertEqual(upper, high.mean() - low[:5].mean())


class TestBootstrap(unittest.TestCase):

    def setUp(self):
        rng = np.random.default_rng(9)
        wide = pd.DataFrame({"batter": np.repeat(np.arange(50), 3), "pair": np.tile([1, 2, 3], 50),
                             "x": rng.normal(size=150)})
        self.frames = {"wide": wide, "narrow": wide[wide["batter"] < 30].reset_index(drop=True)}

    @staticmethod
    def statistic(frames):
        return [frames["wide"]["x"].mean(), frames["narrow"]["x"].mean(), len(frames["wide"]["x"])]

    def test_reproducible_for_a_seed(self):
        a = sv.bootstrap_by_hitter(self.frames, self.statistic, draws=20, seed=3)
        b = sv.bootstrap_by_hitter(self.frames, self.statistic, draws=20, seed=3)
        c = sv.bootstrap_by_hitter(self.frames, self.statistic, draws=20, seed=4)
        np.testing.assert_array_equal(a, b)
        self.assertFalse(np.array_equal(a, c))
        self.assertEqual(a.shape, (20, 3))

    def test_a_hitters_pairs_stay_together_and_the_samples_stay_nested(self):
        seen = []

        def check(frames):
            wide = pd.Series(frames["wide"]["batter"]).value_counts()
            narrow = pd.Series(frames["narrow"]["batter"]).value_counts()
            seen.append(((wide % 3 == 0).all(), (narrow % 3 == 0).all(),
                         narrow.equals(wide[wide.index < 30].reindex(narrow.index)),
                         int(wide.sum())))
            return [0.0]

        sv.bootstrap_by_hitter(self.frames, check, draws=10, seed=0)
        self.assertEqual(len(seen), 10)
        for whole_wide, whole_narrow, nested, rows in seen:
            self.assertTrue(whole_wide)
            self.assertTrue(whole_narrow)
            self.assertTrue(nested)
            self.assertEqual(rows, 150)          # as many hitters drawn as there are

    def test_standard_error_of_a_mean(self):
        rng = np.random.default_rng(10)
        frame = pd.DataFrame({"batter": np.arange(400), "x": rng.normal(0, 2, 400)})
        draws = sv.bootstrap_by_hitter({"f": frame}, lambda f: [f["f"]["x"].mean()], draws=400)
        self.assertAlmostEqual(draws[:, 0].std(ddof=1), 2 / np.sqrt(400), delta=0.02)

    def test_as_arrays(self):
        arrays = sv.as_arrays(self.frames["wide"])
        self.assertEqual(sorted(arrays), ["batter", "pair", "x"])
        self.assertIsInstance(arrays["x"], np.ndarray)


class TestShrinkageScore(unittest.TestCase):

    def test_a_right_rule_beats_no_shrinkage_and_too_much(self):
        rng = np.random.default_rng(11)
        n = 20000
        truth = rng.normal(100, 20, n)
        raw_1 = truth + rng.normal(0, 15, n)
        raw_2 = truth + rng.normal(0, 15, n)
        keep = 20 ** 2 / (20 ** 2 + 15 ** 2)                 # the right weight on the raw value
        right = sv.shrinkage_score(100 + keep * (raw_1 - 100), raw_2)
        none = sv.shrinkage_score(raw_1, raw_2)
        heavy = sv.shrinkage_score(100 + 0.3 * (raw_1 - 100), raw_2)
        self.assertAlmostEqual(right["calibration_slope"], 1.0, delta=0.03)
        self.assertLess(none["calibration_slope"], 0.7)
        self.assertGreater(heavy["calibration_slope"], 1.5)
        self.assertLess(right["mean_squared_error"], none["mean_squared_error"])
        self.assertLess(right["mean_squared_error"], heavy["mean_squared_error"])
        self.assertAlmostEqual(right["calibration_intercept"], 0.0, delta=3.0)

    def test_weights(self):
        estimate = np.array([90.0, 100.0, 110.0, 120.0])
        raw = np.array([80.0, 100.0, 120.0, 0.0])
        out = sv.shrinkage_score(estimate, raw, weights=[1, 1, 1, 0])
        self.assertAlmostEqual(out["calibration_slope"], 2.0, places=10)
        self.assertAlmostEqual(out["mean_squared_error"], 200 / 3, places=10)


class TestTheRule(unittest.TestCase):

    def test_the_list_is_well_formed(self):
        names = [name for name, _ in sv.GOVERNED]
        self.assertEqual(len(names), len(set(names)))
        for name, tolerance in sv.GOVERNED:
            self.assertIn(name.split(":")[0], ("repeat", "payoff", "null"))
            self.assertGreater(tolerance, 0)
        # the frozen line is left out by rule, with its reason
        self.assertFalse(any("carried-over" in name or "line" in name for name in names))
        self.assertIn("step 16, the carried-over line", sv.NOT_GOVERNED)
        self.assertIn("step 19", sv.NOT_GOVERNED["step 16, the carried-over line"])
        self.assertIn("payoff: step 14, swings at strikes per 10-point cut in far-off chase rate",
                      names)
        # both of step 16's group contrasts the README quotes are governed
        self.assertIn("payoff: step 16, chased more than expected against as expected", names)
        self.assertIn("null: step 16, cut more than expected against as expected", names)
        self.assertEqual(len(names), 13)
        self.assertEqual(sv.RULE_BINDS_FROM, 2027)

    def test_repeat(self):
        stays = sv.apply_rule("repeat: xChase+", 0.03, 0.90, 0.91, 0.009)
        self.assertEqual(stays[0], sv.STAYS)
        by_se = sv.apply_rule("repeat: xChase+", 0.03, 0.90, 0.88, 0.009)
        self.assertEqual(by_se[0], sv.MOVES)
        by_size = sv.apply_rule("repeat: xChase+", 0.03, 0.90, 0.86, 0.05)
        self.assertEqual(by_size[0], sv.MOVES)
        self.assertIn("tolerance", by_size[1])

    def test_payoff(self):
        name = "payoff: step 16, offense runs (xwOBA) per 10-point cut beyond expected"
        self.assertEqual(sv.apply_rule(name, 0.25, 1.45, 1.70, 0.29, 0.47, 0.44)[0], sv.STAYS)
        # over 25% of the estimate
        self.assertEqual(sv.apply_rule(name, 0.25, 1.45, 1.90, 0.40, 0.47, 0.44)[0], sv.MOVES)
        # over 2 SE of the difference
        self.assertEqual(sv.apply_rule(name, 0.25, 1.45, 1.70, 0.10, 0.47, 0.44)[0], sv.MOVES)
        # clears 1 SE in one sample only
        self.assertEqual(sv.apply_rule(name, 0.25, 0.50, 0.45, 0.30, 0.47, 0.47)[0], sv.MOVES)

    def test_null(self):
        name = "null: step 09, next-season xwOBA per 10 points of xChase+"
        self.assertEqual(sv.apply_rule(name, 2.0, -0.97, -0.93, 0.5, 0.78, 0.76)[0], sv.STAYS)
        self.assertEqual(sv.apply_rule(name, 2.0, -0.97, -1.80, 0.5, 0.78, 0.76)[0], sv.MOVES)

    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            sv.apply_rule("slope: something", 0.1, 1.0, 1.0, 0.1)

    def test_a_missing_number_is_an_error_not_a_pass(self):
        # every comparison with NaN is False, so without this a failed
        # bootstrap or regression would read as "stays"
        nan = float("nan")
        repeat = "repeat: xChase+"
        payoff = "payoff: step 16, offense runs (xwOBA) per 10-point cut beyond expected"
        null = "null: step 09, next-season xwOBA per 10 points of xChase+"
        cases = [(repeat, 0.03, 0.90, 0.91, nan),                    # no bootstrap SE
                 (repeat, 0.03, nan, 0.91, 0.009),                   # no survivor value
                 (repeat, 0.03, 0.90, nan, 0.009),                   # no wider value
                 (payoff, 0.25, 1.45, 1.70, nan, 0.47, 0.44),
                 (payoff, 0.25, 1.45, 1.70, 0.29, nan, 0.44),
                 (payoff, 0.25, 1.45, 1.70, 0.29, 0.47, nan),
                 (payoff, 0.25, 1.45, 1.70, float("inf"), 0.47, 0.44),
                 (null, 2.0, -0.97, -0.93, 0.5, nan, 0.76),
                 (null, 2.0, -0.97, -0.93, 0.5, 0.78, nan),
                 (null, 2.0, nan, -0.93, 0.5, 0.78, 0.76)]
        for case in cases:
            with self.assertRaises(ValueError, msg=str(case)) as caught:
                sv.apply_rule(*case)
            self.assertIn("not finite", str(caught.exception))
        # what a kind does not use may be missing: a repeat needs no
        # per-sample SE, a null no SE of the difference
        self.assertEqual(sv.apply_rule(repeat, 0.03, 0.90, 0.91, 0.009)[0], sv.STAYS)
        self.assertEqual(sv.apply_rule(null, 2.0, -0.97, -0.93, nan, 0.78, 0.76)[0], sv.STAYS)

    def test_settings(self):
        self.assertIn(sv.REPORTED_FLOOR_PA, sv.SECOND_SEASON_FLOORS_PA)
        self.assertEqual(min(sv.SECOND_SEASON_FLOORS_PA), sv.MIN_PA_ANY)

    def test_step_16_keeps_the_same_floor(self):
        # step 16 writes the unqualified second seasons step 24 reads; it
        # carries its own constant so the card pipeline does not import this
        # module, and the two must agree
        source = (PROJECT_DIR / "scripts" / "16_backtest_leak_fixes.py").read_text(encoding="utf-8")
        values = {}
        for node in ast.parse(source).body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        values[target.id] = node.value.value
        self.assertEqual(values["MIN_PA_ANY"], sv.MIN_PA_ANY)
        self.assertNotIn("import survivorship", source)


class TestCommittedFilesAgree(unittest.TestCase):
    """The survivor rows of survivorship.csv against the committed files
    they mirror. Fails when step 09, 14 or 16 was rerun and step 24 was not."""

    @classmethod
    def setUpClass(cls):
        cls.results = PROJECT_DIR / "results" / "xchase"
        path = cls.results / "survivorship.csv"
        if not path.exists():
            raise unittest.SkipTest("results/xchase/survivorship.csv has not been written yet")
        table = pd.read_csv(path, encoding="utf-8")
        cls.everything = table
        cls.table = table[table["sample"] == "qualified both"]

    def rows(self, section, statistic):
        t = self.table
        return t[(t["section"] == section) & (t["statistic"] == statistic)]

    def test_repeat_correlations_match_step_09_and_step_06(self):
        reliability = pd.read_csv(self.results / "xchase_reliability.csv",
                                  encoding="utf-8").set_index("first_season")
        chase_rate = pd.read_csv(self.results.parent / "chase" / "chase_value_reliability.csv",
                                 encoding="utf-8").set_index("first_season")
        mine = self.rows("C repeat", "r").dropna(subset=["first_season"])
        columns = {"xchase_plus": reliability["xchase_plus_r"],
                   "chase_plus": reliability["chase_plus_r"], "luck": reliability["luck_r"],
                   "beyond_chase_rate": reliability["xchase_plus_beyond_chase_rate_r"],
                   "chase_rate": chase_rate["chase_rate_correlation"]}
        self.assertEqual(len(mine), len(columns) * len(reliability))
        for row in mine.itertuples():
            self.assertAlmostEqual(row.value, columns[row.measure].loc[int(row.first_season)],
                                   delta=1e-7, msg=f"{row.measure} {row.first_season}")

    def test_step_14_slopes_match(self):
        committed = pd.read_csv(self.results / "coaching" / "take_advice_summary.csv",
                                encoding="utf-8")
        committed = committed[committed["kind"] == "slope_per_10pt_cut"].set_index("measure")
        mine = self.rows("D step 14", "per 10-pt cut in far-off chase rate")
        self.assertEqual(sorted(mine["measure"]), ["bb_rate", "k_rate", "xwoba", "zone_swing_rate"])
        for row in mine.itertuples():
            self.assertAlmostEqual(row.value, committed.loc[row.measure, "value"], delta=1e-7)
            self.assertAlmostEqual(row.se, committed.loc[row.measure, "se_clustered"], delta=1e-7)
            self.assertEqual(int(row.n_pairs), int(committed.loc[row.measure, "n_pairs"]))

    def test_step_16_rows_match(self):
        committed = pd.read_csv(self.results / "coaching" / "leak_backtest_summary.csv",
                                encoding="utf-8")
        committed = committed[committed["pair_kind"] == "season"].set_index(["measure", "test"])
        mine = self.table[self.table["section"] == "E step 16"]
        mine = mine[[(m, t) in committed.index for m, t in zip(mine["measure"], mine["statistic"])]]
        self.assertGreaterEqual(len(mine), 15)
        for row in mine.itertuples():
            there = committed.loc[(row.measure, row.statistic)]
            self.assertAlmostEqual(row.value, there["value"], delta=sv.SUMMARY_TOLERANCE,
                                   msg=f"{row.measure} {row.statistic}")
            if np.isfinite(row.se):
                self.assertAlmostEqual(row.se, there["se"], delta=sv.SUMMARY_TOLERANCE)
            self.assertEqual(int(row.n_pairs), int(there["n_pairs"]))

    def test_step_09_next_season_matches(self):
        committed = pd.read_csv(self.results / "offense_next_season.csv", encoding="utf-8")
        committed = committed[(committed["seasons"] == "all pairs")
                              & (committed["stat"] == "xChase+")].iloc[0]
        mine = self.table[self.table["section"] == "F step 09"].set_index("statistic")["value"]
        self.assertAlmostEqual(
            mine["xwOBA points per 10 points of xChase+, beyond xwOBA and chase rate"],
            committed["next_xwoba_per_10_points"], delta=1e-7)
        self.assertAlmostEqual(mine["r with first-season xChase+"], committed["r_with_next_xwoba"],
                               delta=1e-7)

    def test_recorded_verdicts_are_the_rule_as_written(self):
        # every verdict in the file, at the reported floor and at the floors
        # read for information, is what apply_rule gives today on the values
        # recorded beside it: a change to GOVERNED or to the rule without a
        # rerun of step 24 is noticed, and so is a floor left out
        rule = self.everything[self.everything["section"] == "G rule"]
        tolerances = dict(sv.GOVERNED)
        self.assertEqual(set(rule["measure"]), set(tolerances))
        reported = sv.floor_label(sv.REPORTED_FLOOR_PA)
        floors = ([sv.floor_label(floor) for floor in sv.SECOND_SEASON_FLOORS_PA]
                  + [sv.floor_label(sv.REPORTED_FLOOR_PA, pitch_floor=False)])
        self.assertEqual(set(rule["sample"]), set(floors) | {"qualified both"})
        checked = 0
        for name, tolerance in sv.GOVERNED:
            mine = rule[rule["measure"] == name]
            survivor = mine[(mine["sample"] == "qualified both")
                            & (mine["statistic"] == "value")].iloc[0]
            for floor in floors:
                there = mine[mine["sample"] == floor].set_index("statistic")
                verdict = [s for s in there.index if "1 = " in s]
                self.assertEqual(len(verdict), 1, msg=f"{name} at {floor}")
                self.assertEqual(verdict[0].startswith("verdict"), floor == reported)
                wider = there.loc["value"]
                difference = there.loc["difference from the survivor value"]
                self.assertAlmostEqual(difference["value"], wider["value"] - survivor["value"],
                                       delta=2e-8)
                recorded = there.loc[verdict[0], "value"]
                try:
                    got, _ = sv.apply_rule(name, tolerance, survivor["value"], wider["value"],
                                           difference["se"], survivor["se"], wider["se"])
                except ValueError:
                    # a floor read for information may be recorded as not
                    # defined; the reported floor may not
                    self.assertNotEqual(floor, reported)
                    self.assertTrue(np.isnan(recorded), msg=f"{name} at {floor}")
                else:
                    self.assertEqual(recorded, float(got == sv.STAYS), msg=f"{name} at {floor}")
                checked += 1
        self.assertEqual(checked, len(sv.GOVERNED) * len(floors))


if __name__ == "__main__":
    unittest.main()
