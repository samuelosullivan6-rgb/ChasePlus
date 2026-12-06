"""
Unit tests for scripts/called_strike_variants.py on synthetic seasons: the
called-strike model with free columns, its solver, the pricing of a
supplied chance through college_method, the chase-weighted take residual
and the rule 26_check_called_strike_variants.py judges a variant by.

Run with:  .venv/bin/python -m unittest tests.test_called_strike_variants -v
(no data needed; pytest also finds them.)
"""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import called_strike_variants as variants  # noqa: E402
import chase_model as cm  # noqa: E402
import college_method as method  # noqa: E402


def synthetic_takes(n=40000, seed=0, breaking_below=0.5, other_share=0.05):
    """
    Out-of-zone takes with a known called-strike law: log-odds fall
    linearly with distance at a rate that depends on the side, 0-2 is
    called tighter, and a breaking ball below the zone is called a strike
    more often by `breaking_below` log-odds.
    """

    rng = np.random.default_rng(seed)
    distance = rng.exponential(0.25, n)
    side = rng.choice(cm.ZONE_SIDES, n, p=[0.35, 0.2, 0.35, 0.1])
    balls = rng.integers(0, 4, n)
    strikes = rng.integers(0, 3, n)

    rest = 1 - other_share
    group = rng.choice(
        cm.PITCH_GROUPS + ["other"], n,
        p=[0.5 * rest, 0.35 * rest, 0.15 * rest, other_share]
    )

    side_slope = {"side": -9.0, "above": -6.0, "below": -7.0, "corner": -15.0}
    side_level = {"side": 0.0, "above": 0.6, "below": 0.2, "corner": -0.8}

    logit = (
        0.3
        + np.array([side_level[s] for s in side])
        + np.array([side_slope[s] for s in side]) * distance
        + np.where((balls == 0) & (strikes == 2), -1.0, 0.0)
        + breaking_below * ((group == "breaking") & (side == "below"))
    )
    called = rng.random(n) < 1 / (1 + np.exp(-logit))

    return pd.DataFrame({
        "distance_outside_zone": distance,
        "zone_side": side,
        "balls": balls,
        "strikes": strikes,
        "pitch_group": group,
        "was_called_strike": called.astype(int),
    })


def synthetic_pitches(n=6000, seed=0):
    """
    A small season college_method.price() can price: one pitch per plate
    appearance, every pitch outside a 2 ft tall zone, takes called by
    distance, swings whiffed, fouled or put in play. Returns the pitches
    and the run-value tables.
    """

    rng = np.random.default_rng(seed)

    top, bottom = 3.5, 1.5
    sideways = np.where(rng.random(n) < 0.6, rng.exponential(0.3, n), 0.0)
    vertical = np.where(sideways == 0, rng.exponential(0.3, n) + 0.01,
                        np.where(rng.random(n) < 0.2, rng.exponential(0.3, n), 0.0))
    above = rng.random(n) < 0.5

    plate_x = np.where(sideways > 0, (cm.HALF_PLATE_PLUS_BALL + sideways)
                       * rng.choice([-1, 1], n), rng.uniform(-0.6, 0.6, n))
    plate_z = np.where(vertical > 0, np.where(above, top + vertical, bottom - vertical),
                       rng.uniform(bottom + 0.1, top - 0.1, n))
    distance = np.hypot(sideways, vertical)

    balls = rng.integers(0, 4, n)
    strikes = rng.integers(0, 3, n)
    swing = rng.random(n) < np.clip(0.55 - 0.9 * distance, 0.05, 0.6)
    called = rng.random(n) < 1 / (1 + np.exp(-(0.2 - 9.0 * distance)))

    kind = rng.choice(["swinging_strike", "foul", "hit_into_play"], n, p=[0.4, 0.35, 0.25])
    description = np.where(swing, kind, np.where(called, "called_strike", "ball"))
    in_play = description == "hit_into_play"
    events = np.where(in_play, rng.choice(["single", "field_out"], n, p=[0.3, 0.7]), None)

    pitches = pd.DataFrame({
        "game_pk": rng.integers(1, 40, n),
        "at_bat_number": np.arange(n),
        "pitch_number": 1,
        "batter": rng.integers(1, 30, n),
        "game_year": 2030,
        "balls": balls,
        "strikes": strikes,
        "is_analyzable": 1,
        "is_outside_zone": 1,
        "is_swing": swing.astype(int),
        "is_chase": swing.astype(int),
        "distance_outside_zone": distance,
        "plate_x": plate_x,
        "plate_z": plate_z,
        "sz_top": top,
        "sz_bot": bottom,
        "description": description,
        "events": events,
        "estimated_woba_using_speedangle": np.nan,
    })

    counts = pd.DataFrame([
        {"game_year": 2030, "balls": b, "strikes": s, "run_value": 0.03 * b - 0.04 * s}
        for b, s in cm.COUNTS_IN_ORDER
    ])
    events_table = pd.DataFrame({
        "game_year": 2030,
        "event": ["walk", "strikeout"],
        "run_value": [0.32, -0.27],
    })
    plate_appearances = pd.DataFrame({
        "game_pk": pitches["game_pk"],
        "at_bat_number": pitches["at_bat_number"],
        "run_value": np.where(events == "single", 0.45, -0.25) + rng.normal(0, 0.05, n),
    })

    return pitches, {
        "counts": counts, "events": events_table, "plate_appearances": plate_appearances,
    }


class TestFeatures(unittest.TestCase):

    def test_variants_add_the_sized_number_of_columns(self):
        self.assertEqual(variants.free_columns("side"), [])
        self.assertEqual(len(variants.free_columns("side_pitch_group")), 9)
        everything = variants.free_columns("everything")
        self.assertEqual(len(everything), 33)
        self.assertEqual(len(everything), len(set(everything)))

    def test_distance_and_side_are_the_frames_own(self):
        # No plate location and no recorded zone in the frame at all: the
        # pitch-group features are built from the frame's distance, side,
        # count and pitch group and nothing else.
        takes = synthetic_takes(n=500)
        features = variants.variant_features(takes)
        self.assertEqual(list(features["distance_outside_zone"]),
                         list(takes["distance_outside_zone"]))
        below = (takes["zone_side"] == "below").to_numpy()
        breaking = (takes["pitch_group"] == "breaking").to_numpy()
        self.assertEqual(list(features["side_below"]), list(below.astype(float)))
        self.assertEqual(list(features["group_breaking_below"]),
                         list((below & breaking).astype(float)))
        self.assertEqual(list(features["group_other"]),
                         list((takes["pitch_group"] == "other").astype(float)))

    def test_unknown_pitch_groups_are_other(self):
        groups = variants.known_pitch_group(["fastball", "breaking", None, "knuckle"])
        self.assertEqual(list(groups), ["fastball", "breaking", "other", "other"])

    def test_edge_position_runs_from_minus_one_to_one(self):
        frame = pd.DataFrame({"plate_z_normalized": [0.0, 0.5, 1.0, 1.4],
                              "plate_x_batter": [-0.83, 0.0, 0.415, 2.0]})
        height, across = variants.edge_position(frame)
        np.testing.assert_allclose(height, [-1.0, 0.0, 1.0, 1.0])
        np.testing.assert_allclose(across, [-1.0, 0.0, 0.5, 1.0])


class TestModel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.takes = synthetic_takes(n=200000)
        cls.features = variants.variant_features(cls.takes)
        cls.model = variants.new_variant_model("side_pitch_group").fit(
            cls.features, cls.takes["was_called_strike"]
        )

    def test_no_free_columns_is_todays_model(self):
        takes = synthetic_takes()
        features = cm.called_strike_features(takes)
        today = cm.new_called_strike_model().fit(features, takes["was_called_strike"])
        newton = variants.new_variant_model("side").fit(features, takes["was_called_strike"])
        self.assertTrue(newton.converged_)
        self.assertEqual(newton.feature_names_, today.feature_names_)
        self.assertLess(newton.n_iter_, 100)
        gap = np.abs(newton.predict_proba(features)[:, 1] - today.predict_proba(features)[:, 1])
        self.assertLess(gap.max(), 1e-4)

    def test_design_is_the_parents_columns_then_the_free_ones(self):
        parent = cm.new_called_strike_model()
        design, names, is_curve = self.model._design(self.features.iloc[:200])
        parent_design, parent_names, parent_curve = parent._design(
            cm.called_strike_features(self.takes.iloc[:200])
        )
        self.assertEqual(design.shape[1], 56)
        self.assertEqual(names[:47], parent_names)
        self.assertEqual(names[47:], variants.free_columns("side_pitch_group"))
        self.assertEqual(is_curve[:47], parent_curve)
        self.assertFalse(any(is_curve[47:]))
        np.testing.assert_array_equal(design[:, :47].toarray(), parent_design.toarray())

    def test_recovers_a_pitch_group_level(self):
        self.assertTrue(self.model.converged_)
        self.assertAlmostEqual(self.model.coefficient("group_breaking_below"), 0.5, delta=0.1)
        self.assertAlmostEqual(self.model.coefficient("group_breaking"), 0.0, delta=0.1)
        self.assertAlmostEqual(self.model.coefficient("group_offspeed_below"), 0.0, delta=0.1)

    def test_chance_never_rises_with_distance(self):
        for side in cm.ZONE_SIDES:
            for group in cm.PITCH_GROUPS + ["other"]:
                self.assertTrue(
                    variants.variant_curve_never_rises(self.model, side, group),
                    f"{side} / {group}"
                )

    def test_solver_keeps_the_bounds_and_reaches_the_optimum(self):
        curve = np.array(self.model.is_curve_)
        self.assertTrue((self.model.coef_[curve] >= 0).all())
        self.assertLess(self.model.projected_gradient_, 1e-6)

    def test_a_season_with_no_other_pitches_still_fits(self):
        takes = synthetic_takes(other_share=0.0)
        self.assertNotIn("other", set(takes["pitch_group"]))
        model = variants.new_variant_model("side_pitch_group").fit(
            variants.variant_features(takes), takes["was_called_strike"]
        )
        self.assertTrue(model.converged_)
        self.assertEqual(model.coefficient("group_other"), 0.0)

    def test_out_of_fold_keeps_games_apart(self):
        rows = 600
        games = np.repeat(np.arange(60), 10)
        seen = np.zeros(rows, dtype=int)

        def fit_and_predict(train, test):
            self.assertFalse(set(games[train]) & set(games[test]))
            seen[test] += 1
            return np.full(len(test), 0.5)

        out = variants.out_of_fold(fit_and_predict, rows, np.zeros(rows), games, 5, 0)
        self.assertTrue((seen == 1).all())
        self.assertFalse(np.isnan(out).any())

    def test_boosted_models_leave_out_a_column_with_no_value(self):
        # Without the raw trajectory files the approach angles are missing
        # on every row, and the trees cannot bin a column like that. A
        # column that is missing on some rows stays.
        rng = np.random.default_rng(0)
        rows = 2000
        frame = pd.DataFrame({
            "distance_outside_zone": rng.exponential(0.25, rows),
            "zone_side": rng.choice(cm.ZONE_SIDES, rows),
            "balls": rng.integers(0, 4, rows),
            "strikes": rng.integers(0, 3, rows),
            "pitch_group": rng.choice(cm.PITCH_GROUPS, rows),
            "pfx_x_arm": rng.normal(0, 0.8, rows),
            "pfx_z": rng.normal(0.5, 0.7, rows),
            "vaa": np.nan,
            "haa": np.nan,
            "release_speed": rng.normal(89, 5, rows),
            "stand": rng.choice(["L", "R"], rows),
            "p_throws": rng.choice(["L", "R"], rows),
            "edge_height": rng.uniform(-1, 1, rows),
            "edge_across": rng.uniform(-1, 1, rows),
        })
        frame.loc[::7, "pfx_z"] = np.nan

        inputs = variants.boosted_inputs(frame)
        columns = variants.columns_with_values(inputs, variants.BOOSTED_ALL_INPUTS)

        self.assertEqual(
            columns,
            [c for c in variants.BOOSTED_ALL_INPUTS if c not in ("vaa", "haa")]
        )
        self.assertEqual(
            variants.columns_with_values(
                inputs.assign(vaa=6.0, haa=1.0), variants.BOOSTED_ALL_INPUTS
            ),
            variants.BOOSTED_ALL_INPUTS,
        )

        called = rng.random(rows) < 1 / (1 + np.exp(-(0.2 - 9.0 * inputs["distance"])))
        model = variants.boosted_model(columns, monotone_in_distance=True).fit(
            inputs[columns], called
        )
        chance = model.predict_proba(inputs[columns])[:, 1]
        self.assertTrue(np.isfinite(chance).all())


class TestPricing(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pitches, cls.run_values = synthetic_pitches()
        cls.priced, _ = method.price(
            cls.pitches, cls.run_values, method.MLB_SETTINGS, expected_contact=False
        )
        cls.rate = cls.priced.set_index(variants.KEYS)["called_strike_rate"]

    def test_the_saved_chance_reprices_to_the_saved_prices(self):
        again = variants.price_with_rate(
            self.pitches, self.run_values, self.rate, expected_contact=False
        )
        self.assertEqual(len(again), len(self.priced))
        for column in ("value_if_taken", "chase_cost", "expected_cost_per_pitch", "runs_saved"):
            np.testing.assert_allclose(again[column], self.priced[column], atol=1e-12)

    def test_the_model_factory_is_put_back(self):
        before = method.new_called_strike_model
        variants.price_with_rate(self.pitches, self.run_values, self.rate,
                                 expected_contact=False)
        self.assertIs(method.new_called_strike_model, before)
        with self.assertRaises(RuntimeError):
            variants.price_with_rate(self.pitches, self.run_values, self.rate.iloc[:-5],
                                     expected_contact=False)
        self.assertIs(method.new_called_strike_model, before)

    def test_a_higher_chance_moves_only_the_value_of_taking(self):
        higher = (self.rate + 0.1).clip(upper=1.0)
        again = variants.price_with_rate(
            self.pitches, self.run_values, higher, expected_contact=False
        )
        counts = self.run_values["counts"].set_index(["balls", "strikes"])["run_value"]
        events = self.run_values["events"].set_index("event")["run_value"]

        def value_at(balls, strikes):
            if balls >= 4:
                return events["walk"]
            if strikes >= 3:
                return events["strikeout"]
            return counts[(balls, strikes)]

        strike_minus_ball = np.array([
            value_at(b, s + 1) - value_at(b + 1, s)
            for b, s in zip(again["balls"], again["strikes"])
        ])
        moved = (again["called_strike_rate"] - self.priced["called_strike_rate"]).to_numpy()
        chase = (again["is_chase"] == 1).to_numpy()

        np.testing.assert_allclose(again["value_if_swung"], self.priced["value_if_swung"])
        np.testing.assert_allclose(
            (again["chase_cost"] - self.priced["chase_cost"]).to_numpy()[chase],
            (moved * strike_minus_ball)[chase], atol=1e-12
        )
        self.assertTrue((again.loc[~chase, "chase_cost"] == 0).all())

    def test_pitch_group_baseline_uses_thick_cells_only(self):
        priced = self.priced.copy()
        rng = np.random.default_rng(1)
        priced["pitch_group"] = rng.choice(["fastball", "breaking", "other"], len(priced),
                                           p=[0.6, 0.3, 0.1])
        out = variants.with_pitch_group_baseline(priced, minimum=40)
        self.assertEqual(len(out), len(priced))
        np.testing.assert_allclose(out["runs_saved"],
                                   out["expected_cost_per_pitch"] - out["chase_cost"])

        cell = ["game_year", "balls", "strikes", "distance_bucket", "pitch_group"]
        size = out.groupby(cell)["chase_cost"].transform("size")
        mean = out.groupby(cell)["chase_cost"].transform("mean")
        thick = ((size >= 40) & out["pitch_group"].isin(cm.PITCH_GROUPS)).to_numpy()
        self.assertTrue(thick.any() and (~thick).any())

        merged = out.merge(priced[variants.KEYS + ["expected_cost_per_pitch"]],
                           on=variants.KEYS, suffixes=("", "_main"))
        np.testing.assert_allclose(out["expected_cost_per_pitch"].to_numpy()[thick],
                                   mean.to_numpy()[thick])
        np.testing.assert_allclose(merged["expected_cost_per_pitch"].to_numpy()[~thick],
                                   merged["expected_cost_per_pitch_main"].to_numpy()[~thick])


class TestChaseWeightedResidual(unittest.TestCase):

    def setUp(self):
        rng = np.random.default_rng(0)
        n = 200000
        propensity = rng.random(n)
        swung = rng.random(n) < propensity
        # The model says 30% everywhere; takes that look like swings are
        # really called strikes 35% of the time.
        swing_like = propensity > 0.5
        called = rng.random(n) < np.where(swing_like, 0.35, 0.30)
        self.near = pd.DataFrame({
            "is_chase": swung.astype(int),
            "was_called_strike": np.where(swung, 0, called.astype(int)),
            "distance_bucket": rng.choice(variants.NEAR_BUCKETS, n),
            "swing_propensity": propensity,
            "rate": 0.30,
        })
        chases = self.near[self.near["is_chase"] == 1]
        self.expected = 0.05 * (chases["swing_propensity"] > 0.5).mean()

    def test_weights_the_take_residual_by_the_chases(self):
        result = variants.chase_weighted_residual(self.near, "rate", bins=10)
        residual, error, takes = result["near"]
        self.assertEqual(takes, int((self.near["is_chase"] == 0).sum()))
        self.assertGreater(error, 0)
        self.assertLess(abs(residual - self.expected), 3 * error)
        self.assertEqual(result["uncovered"], 0.0)

        # The plain take residual is well under it: most takes are in the
        # bins where few chases are.
        plain = self.near[self.near["is_chase"] == 0]
        self.assertLess(plain["was_called_strike"].mean() - 0.30, 0.7 * residual)

        for bucket in variants.NEAR_BUCKETS:
            self.assertLess(abs(result[bucket][0] - self.expected), 4 * result[bucket][1])

    def test_a_calibrated_model_has_no_residual(self):
        near = self.near.copy()
        near["rate"] = np.where(near["swing_propensity"] > 0.5, 0.35, 0.30)
        residual, error, _ = variants.chase_weighted_residual(near, "rate")["near"]
        self.assertLess(abs(residual), 3 * error)

    def test_recalibration_slope_has_the_right_sign(self):
        takes = self.near[self.near["is_chase"] == 0]
        _, slope, error = variants.recalibration_slope(takes, "rate")
        self.assertGreater(slope, 2 * error)


class TestRule(unittest.TestCase):

    def seasons(self, log_loss, residual, outside=(5, 5, 5)):
        today_loss = [0.1276, 0.1101, 0.0975]
        today_residual = [-0.35, -0.43, 0.88]
        return [
            {"game_year": year, "log_loss": loss, "log_loss_today": base,
             "residual": mine, "residual_se": 0.23, "residual_today": theirs,
             "outside_cells": cells, "outside_cells_today": 5}
            for year, loss, base, mine, theirs, cells in zip(
                (2024, 2025, 2026), log_loss, today_loss, residual, today_residual, outside)
        ]

    def harm(self, main, pitch_group):
        return [
            {"yardstick": "year-to-year r", "baseline": "main", "difference": main, "se": 0.002},
            {"yardstick": "year-to-year r", "baseline": "pitch group",
             "difference": pitch_group, "se": 0.002},
        ]

    def test_a_small_gain_on_takes_is_kept_beside(self):
        label, reasons = variants.verdict(
            self.seasons([0.1274, 0.1099, 0.0969], [-0.22, -0.28, 0.48]),
            self.harm(-0.0011, -0.0003)
        )
        self.assertEqual(label, "keep beside")
        self.assertTrue(any("under the 1% bar" in reason for reason in reasons))

    def test_farther_off_where_chases_live_is_dropped(self):
        label, reasons = variants.verdict(
            self.seasons([0.1190, 0.1036, 0.0905], [-0.90, -1.01, -0.84]),
            self.harm(-0.0057, -0.0054)
        )
        self.assertEqual(label, "drop")
        self.assertEqual(len(reasons), 1)
        self.assertIn("2024, 2025", reasons[0])
        self.assertNotIn("2026", reasons[0])

    def test_a_worse_fit_in_one_season_is_dropped(self):
        label, reasons = variants.verdict(
            self.seasons([0.1190, 0.1102, 0.0905], [-0.1, -0.1, 0.1]),
            self.harm(0.0, 0.0)
        )
        self.assertEqual(label, "drop")
        self.assertIn("2025", reasons[0])

    def test_adopt_needs_every_condition(self):
        better = self.seasons([0.1250, 0.1080, 0.0950], [-0.10, -0.12, 0.30], (2, 3, 2))
        self.assertEqual(variants.verdict(better, self.harm(-0.001, 0.0))[0], "adopt")

        # no fewer cells off the variant's own margins
        same_cells = self.seasons([0.1250, 0.1080, 0.0950], [-0.10, -0.12, 0.30])
        self.assertEqual(variants.verdict(same_cells, self.harm(0.0, 0.0))[0], "keep beside")

        # beyond 3 SE of zero in a season (0.23 x 3 = 0.69)
        off_zero = self.seasons([0.1250, 0.1080, 0.0950], [-0.10, -0.12, 0.75], (2, 3, 2))
        self.assertEqual(variants.verdict(off_zero, self.harm(0.0, 0.0))[0], "keep beside")

    def test_hitter_level_harm_blocks_adoption_only_under_both_baselines(self):
        better = self.seasons([0.1250, 0.1080, 0.0950], [-0.10, -0.12, 0.30], (2, 3, 2))
        self.assertEqual(variants.verdict(better, self.harm(-0.008, -0.001))[0], "adopt")
        label, reasons = variants.verdict(better, self.harm(-0.008, -0.007))
        self.assertEqual(label, "keep beside")
        self.assertTrue(any("both baseline cells" in reason for reason in reasons))

    def test_no_season_pair_cannot_adopt(self):
        better = self.seasons([0.1250, 0.1080, 0.0950], [-0.10, -0.12, 0.30], (2, 3, 2))
        label, reasons = variants.verdict(better, [])
        self.assertEqual(label, "keep beside")
        self.assertTrue(any("no season pair" in reason for reason in reasons))

    def test_harm_never_drops_a_variant(self):
        # The hitter-level correlations are do-no-harm guards on adoption;
        # a fall in r is not evidence that a take is priced worse.
        label, _ = variants.verdict(
            self.seasons([0.1274, 0.1099, 0.0969], [-0.22, -0.28, 0.48]),
            self.harm(-0.05, -0.05)
        )
        self.assertEqual(label, "keep beside")


class TestStamp(unittest.TestCase):

    def test_line_endings_do_not_change_the_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            unix = Path(folder) / "unix.py"
            windows = Path(folder) / "windows.py"
            other = Path(folder) / "other.py"
            unix.write_bytes(b"a = 1\nb = 2\n")
            windows.write_bytes(b"a = 1\r\nb = 2\r\n")
            other.write_bytes(b"a = 1\nb = 3\n")
            self.assertEqual(variants.hash_of([unix]), variants.hash_of([windows]))
            self.assertNotEqual(variants.hash_of([unix]), variants.hash_of([other]))
            self.assertEqual(len(variants.hash_of([unix, other])), 16)


if __name__ == "__main__":
    unittest.main()
