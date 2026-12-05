"""
Unit tests for scripts/called_zone.py and for the decision rule in
scripts/25_compare_zone_definitions.py, on a synthetic season whose
takes are called against a known box.

Run with:  .venv/bin/python -m unittest tests.test_called_zone -v
(no pytest needed; pytest also finds them. No data/ needed.)
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import called_zone as cz  # noqa: E402
import chase_model as cm  # noqa: E402
import college_method as method  # noqa: E402


def load_step_25():
    """The script's name starts with a digit, so it is loaded by path."""

    spec = importlib.util.spec_from_file_location(
        "compare_zone_definitions", SCRIPTS / "25_compare_zone_definitions.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


# The box the synthetic umpire calls: a little above the recorded top
# for an average hitter, less so for a tall recorded zone, the recorded
# bottom, and side edges that differ by hand.
TRUE_BOX = {
    "top_offset": 0.05, "top_slope": -0.5,
    "bottom_offset": cm.BALL_RADIUS, "bottom_slope": 0.0,
    "away_edge_R": 0.93, "inside_edge_R": 0.87,
    "away_edge_L": 0.90, "inside_edge_L": cm.HALF_PLATE_PLUS_BALL,
}


def synthetic_season(n=120000, seed=0, box=TRUE_BOX, sharpness=30.0, season=2030):
    """
    One season of analyzable pitches, three in four of them takes. A take
    is a called strike with a chance that falls through 50% exactly on
    the true box's edge (log-odds = -sharpness x feet outside it, the
    nearest edge deciding). Statcast's flag is its own rule.
    """

    rng = np.random.default_rng(seed)

    frame = pd.DataFrame({
        "game_pk": rng.integers(1, 2000, n),
        "game_year": season,
        "stand": rng.choice(["R", "L"], n, p=[0.57, 0.43]),
        "plate_x_batter": rng.uniform(-1.7, 1.7, n),
        "plate_z": rng.uniform(0.6, 4.4, n),
        "sz_top": rng.normal(3.40, 0.12, n),
        "sz_bot": rng.normal(1.60, 0.07, n),
        "balls": rng.integers(0, 4, n),
        "strikes": rng.integers(0, 3, n),
        "is_analyzable": 1,
        "is_swing": (rng.random(n) < 0.25).astype(int),
    })

    height = (frame["sz_top"] - frame["sz_bot"])
    centred = height - height.mean()
    right = frame["stand"] == "R"

    top = frame["sz_top"] + box["top_offset"] + box["top_slope"] * centred
    bottom = frame["sz_bot"] - box["bottom_offset"] - box["bottom_slope"] * centred
    away = np.where(right, box["away_edge_R"], box["away_edge_L"])
    inside = np.where(right, box["inside_edge_R"], box["inside_edge_L"])

    outside_by = np.max(
        [
            frame["plate_x_batter"] - away,
            -frame["plate_x_batter"] - inside,
            frame["plate_z"] - top,
            bottom - frame["plate_z"],
        ],
        axis=0,
    )
    strike = rng.random(n) < 1 / (1 + np.exp(sharpness * outside_by))

    frame["description"] = np.where(
        frame["is_swing"] == 1, "foul", np.where(strike, "called_strike", "ball")
    )
    frame["is_outside_zone"] = cz.recorded_rule_out(frame).astype(int)
    frame["is_in_zone"] = 1 - frame["is_outside_zone"]
    frame["is_chase"] = ((frame["is_outside_zone"] == 1) & (frame["is_swing"] == 1)).astype(int)
    frame["distance_outside_zone"] = np.hypot(
        (frame["plate_x_batter"].abs() - cm.HALF_PLATE_PLUS_BALL).clip(lower=0),
        (frame["plate_z"] - frame["sz_top"]).clip(lower=0)
        + (frame["sz_bot"] - frame["plate_z"]).clip(lower=0),
    )

    return frame


def probes(**columns):
    """A few hand-placed pitches against a 3.5 / 1.5 recorded zone."""

    n = len(next(iter(columns.values())))
    frame = pd.DataFrame({
        "game_year": 2030, "stand": "R", "sz_top": 3.5, "sz_bot": 1.5,
        "is_swing": 0, "is_analyzable": 1, **columns,
    }, index=range(n))
    frame["is_outside_zone"] = cz.recorded_rule_out(frame).astype(int)
    frame["is_in_zone"] = 1 - frame["is_outside_zone"]

    return frame


def one_box(**edges):
    box = cz.recorded_box([2030], {2030: 2.0})
    for name, value in edges.items():
        box[name] = value
    return box


class TestFit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.season = synthetic_season()
        cls.box = cz.fit_called_box(cls.season, check=False)

    def test_recovers_a_known_box(self):
        fitted = self.box.iloc[0]
        for edge in ["top_offset", "bottom_offset", "away_edge_R", "inside_edge_R",
                     "away_edge_L", "inside_edge_L"]:
            self.assertAlmostEqual(fitted[edge], TRUE_BOX[edge], delta=0.02, msg=edge)
        self.assertAlmostEqual(fitted["top_slope"], TRUE_BOX["top_slope"], delta=0.15)
        self.assertAlmostEqual(fitted["bottom_slope"], 0.0, delta=0.15)

    def test_an_edge_moves_only_when_the_calls_clear_two_standard_errors(self):
        fitted = self.box.iloc[0]
        self.assertTrue(fitted["moved_top"])
        self.assertTrue(fitted["moved_away_R"])
        for edge in cz.EDGES:
            name = edge.replace("_edge", "")
            if fitted[f"moved_{name}"]:
                self.assertGreaterEqual(
                    fitted[f"calls_gained_{name}"],
                    cz.CALLED_ZONE_MINIMUM_GAIN_SE * np.sqrt(fitted[f"takes_changed_{name}"]),
                )
            else:
                # Not moved: exactly the recorded edge, nothing changed.
                self.assertEqual(fitted[f"takes_changed_{name}"], 0)
                column = f"{name}_offset" if name in ("top", "bottom") else edge
                recorded = cm.BALL_RADIUS if name in ("top", "bottom") else cm.HALF_PLATE_PLUS_BALL
                self.assertEqual(fitted[column], recorded)

    def test_agrees_with_more_of_its_own_takes_than_the_flag(self):
        fitted = self.box.iloc[0]
        self.assertGreater(fitted["agreement_in_sample"], fitted["agreement_in_sample_recorded"])

    def test_only_called_takes_are_used(self):
        takes = self.season[self.season["is_swing"] == 0]
        again = cz.fit_called_box(takes, check=False)
        for edge in cz.BOX_COLUMNS:
            self.assertEqual(again.iloc[0][edge], self.box.iloc[0][edge], msg=edge)
        self.assertEqual(int(self.box.iloc[0]["takes"]), len(takes))

    def test_without_the_height_slope(self):
        flat = cz.fit_called_box(self.season, height_slope=False, check=False).iloc[0]
        self.assertEqual(flat["top_slope"], 0.0)
        self.assertEqual(flat["bottom_slope"], 0.0)
        self.assertAlmostEqual(flat["away_edge_R"], TRUE_BOX["away_edge_R"], delta=0.02)

    def test_too_few_takes_refuses(self):
        with self.assertRaises(ValueError):
            cz.fit_called_box(self.season.head(400), check=False)

    def test_a_box_called_as_recorded_does_not_move(self):
        recorded = {**TRUE_BOX, "top_offset": cm.BALL_RADIUS, "top_slope": 0.0,
                    "away_edge_R": cm.HALF_PLATE_PLUS_BALL, "inside_edge_R": cm.HALF_PLATE_PLUS_BALL,
                    "away_edge_L": cm.HALF_PLATE_PLUS_BALL}
        season = synthetic_season(n=60000, seed=3, box=recorded)
        fitted = cz.fit_called_box(season, check=False).iloc[0]
        moved = [edge for edge in cz.EDGES if fitted[f"moved_{edge.replace('_edge', '')}"]]
        # Each edge has about a 1 in 40 chance of clearing 2 standard errors by luck.
        self.assertLessEqual(len(moved), 1, msg=moved)
        for edge in ["top_offset", "bottom_offset"]:
            self.assertAlmostEqual(fitted[edge], cm.BALL_RADIUS, delta=0.02)


class TestApply(unittest.TestCase):

    def test_a_box_on_the_recorded_edges_is_statcasts_flag(self):
        season = synthetic_season(n=20000, seed=1)
        # Statcast's flag is off its own rule on a few edge pitches; the
        # called box must keep those too.
        rng = np.random.default_rng(5)
        on_edge = rng.choice(len(season), 60, replace=False)
        season.loc[season.index[on_edge], "is_outside_zone"] = 1
        season.loc[season.index[on_edge], "is_in_zone"] = 0
        labels = cz.apply_called_box(season, cz.recorded_box([2030]))
        self.assertTrue((labels["is_outside_called_zone"] == season["is_outside_zone"]).all())
        self.assertTrue((labels["is_in_called_zone"] == season["is_in_zone"]).all())

    def test_sides_and_distance(self):
        box = one_box(top_offset=0.20, bottom_offset=0.10, away_edge_R=0.95, inside_edge_R=0.85)
        frame = probes(
            plate_x_batter=[0.0, 0.0, 0.0, 1.25, -1.05, 1.25, 0.90, -0.84, 0.0],
            plate_z=[2.5, 4.0, 1.0, 2.5, 2.5, 4.1, 2.5, 2.5, 3.65],
        )
        labels = cz.apply_called_box(frame, box)
        self.assertEqual(
            list(labels["called_miss_direction"]),
            ["in the zone", "above", "below", "away", "inside", "corner",
             "in the zone", "in the zone", "in the zone"],
        )
        self.assertEqual(
            list(labels["called_zone_side"].fillna("-")),
            ["-", "above", "below", "side", "side", "corner", "-", "-", "-"],
        )
        distance = labels["distance_outside_called_zone"].to_numpy()
        np.testing.assert_allclose(
            distance, [0, 0.30, 0.40, 0.30, 0.20, np.hypot(0.30, 0.40), 0, 0, 0], atol=1e-9
        )
        # Out of the zone exactly when the distance is above zero.
        self.assertTrue(((distance > 0) == (labels["is_outside_called_zone"] == 1)).all())
        self.assertTrue(((distance == 0) == (labels["is_in_called_zone"] == 1)).all())
        # 0.90 ft away and 3.65 ft up are outside Statcast's flag and inside this box.
        self.assertEqual(list(frame["is_outside_zone"].iloc[[6, 8]]), [1, 1])
        np.testing.assert_allclose(labels["called_top"], 3.70)
        np.testing.assert_allclose(labels["called_bot"], 1.40)

    def test_each_hand_has_its_own_edges(self):
        box = one_box(away_edge_R=0.95, away_edge_L=0.86, inside_edge_L=0.80)
        frame = probes(plate_x_batter=[0.90, 0.90, -0.82, -0.82], plate_z=[2.5] * 4)
        frame["stand"] = ["R", "L", "R", "L"]
        labels = cz.apply_called_box(frame, box)
        self.assertEqual(
            list(labels["called_miss_direction"]),
            ["in the zone", "away", "in the zone", "inside"],
        )

    def test_the_height_slope_moves_the_top(self):
        box = one_box(top_offset=0.10, top_slope=-0.5)
        frame = probes(plate_x_batter=[0.0, 0.0], plate_z=[3.55, 3.55])
        frame["sz_top"] = [3.4, 3.6]          # zone heights 1.9 and 2.1 against a mean of 2.0
        labels = cz.apply_called_box(frame, box)
        np.testing.assert_allclose(labels["called_top"], [3.55, 3.65])

    def test_a_flagged_pitch_on_the_edge_is_priced_with_the_side(self):
        frame = probes(plate_x_batter=[0.83], plate_z=[2.5])
        frame["is_outside_zone"] = 1          # Statcast's unrounded coordinate was past the edge
        frame["is_in_zone"] = 0
        labels = cz.apply_called_box(frame, one_box())
        self.assertEqual(labels["called_miss_direction"].iloc[0], "on the edge")
        self.assertEqual(labels["called_zone_side"].iloc[0], "side")
        self.assertEqual(labels["is_outside_called_zone"].iloc[0], 1)

    def test_no_location_is_neither_in_nor_out(self):
        frame = probes(plate_x_batter=[np.nan], plate_z=[2.5])
        frame["is_outside_zone"] = 0
        frame["is_in_zone"] = 0
        labels = cz.apply_called_box(frame, one_box(away_edge_R=0.95))
        self.assertEqual(labels["is_outside_called_zone"].iloc[0], 0)
        self.assertEqual(labels["is_in_called_zone"].iloc[0], 0)
        self.assertEqual(labels["called_miss_direction"].iloc[0], "unknown")

    def test_a_season_without_a_box_refuses(self):
        frame = probes(plate_x_batter=[0.0], plate_z=[2.5])
        frame["game_year"] = 2031
        with self.assertRaises(ValueError):
            cz.apply_called_box(frame, one_box())

    def test_as_headline_columns(self):
        season = synthetic_season(n=5000, seed=2)
        box = one_box(top_offset=0.20, away_edge_R=0.95, away_edge_L=0.95)
        labels = cz.apply_called_box(season, box)
        swapped = cz.as_headline_columns(season, labels)
        # Locations, the recorded zone and the row order are untouched.
        for column in ["plate_x_batter", "plate_z", "sz_top", "sz_bot", "game_pk"]:
            pd.testing.assert_series_equal(swapped[column], season[column])
        pd.testing.assert_series_equal(
            swapped["is_outside_zone_recorded"], season["is_outside_zone"], check_names=False
        )
        self.assertTrue((swapped["is_outside_zone"] == labels["is_outside_called_zone"]).all())
        self.assertTrue(
            (swapped["is_chase"] == ((swapped["is_outside_zone"] == 1) & (season["is_swing"] == 1))).all()
        )
        self.assertLess(swapped["is_outside_zone"].sum(), season["is_outside_zone"].sum())
        out = swapped["is_outside_zone"] == 1
        self.assertTrue(swapped.loc[out, "zone_side"].isin(cm.ZONE_SIDES).all())
        self.assertNotIn("is_outside_zone_recorded", season.columns)


class TestItsOwnDefinition(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.season = synthetic_season()
        cls.labels, cls.boxes = cz.held_out_labels(cls.season)
        cls.seasons, cls.sides = cz.check_called_box(cls.season, labels=cls.labels)

    def test_every_pitch_is_labelled_by_a_box_that_did_not_see_its_game(self):
        self.assertEqual(len(self.labels), len(self.season))
        self.assertTrue(self.labels.index.equals(self.season.index))
        for fitted_on in (0, 1):
            scored = self.season[self.season["game_pk"] % 2 != fitted_on]
            again = cz.apply_called_box(scored, self.boxes[fitted_on])
            pd.testing.assert_frame_equal(self.labels.loc[scored.index], again)

    def test_a_well_fitted_box_passes(self):
        self.assertEqual(cz.failures(self.seasons, self.sides), [])
        cz.require_passing(self.seasons, self.sides)
        row = self.seasons.iloc[0]
        self.assertGreater(row["held_out_calls_gained"], 0)
        self.assertGreater(row["held_out_agreement_called_box"], row["held_out_agreement_recorded"])
        moved_in = self.sides[self.sides["direction"] == "out to in"].set_index("side")
        self.assertGreater(moved_in.loc["away", "held_out_called_strike_rate"], 50)

    def test_fit_with_the_check_returns_the_same_box(self):
        checked = cz.fit_called_box(self.season)
        pd.testing.assert_frame_equal(checked, cz.fit_called_box(self.season, check=False))

    def test_a_box_that_puts_balls_in_the_zone_fails(self):
        # A top 0.3 ft above where the synthetic umpire stops calling strikes.
        wrong = one_box(top_offset=0.35, away_edge_R=0.93, away_edge_L=0.90)
        wrong["mean_zone_height"] = float((self.season["sz_top"] - self.season["sz_bot"]).mean())
        labels = cz.apply_called_box(self.season, wrong)
        seasons, sides = cz.check_called_box(self.season, labels=labels)
        above = sides[(sides["direction"] == "out to in") & (sides["side"] == "above")].iloc[0]
        self.assertLess(above["held_out_called_strike_rate"], 50)
        self.assertEqual(above["test"], "fail")
        found = cz.failures(seasons, sides)
        self.assertTrue(any("above" in sentence for sentence in found))
        with self.assertRaises(cz.CalledBoxFailsItsDefinition):
            cz.require_passing(seasons, sides)

    def test_a_box_that_agrees_with_fewer_calls_than_the_flag_fails(self):
        wrong = one_box(away_edge_R=1.20, away_edge_L=1.20, inside_edge_R=1.20, inside_edge_L=1.20)
        labels = cz.apply_called_box(self.season, wrong)
        seasons, sides = cz.check_called_box(self.season, labels=labels)
        self.assertEqual(seasons.iloc[0]["agreement_test"], "fail")
        self.assertLess(seasons.iloc[0]["held_out_calls_gained_high"], 0)

    def test_a_side_with_few_flipped_takes_is_not_tested(self):
        flips = pd.DataFrame({
            "game_year": 2030, "direction": "out to in", "side": "corner",
            "called_strike": [0] * (cz.CALLED_ZONE_MINIMUM_FLIPPED_TAKES - 1),
        })
        self.assertEqual(cz.flip_test_rows(flips, "side").iloc[0]["test"], "too few")
        flips = pd.concat([flips, flips.head(1)], ignore_index=True)
        self.assertEqual(cz.flip_test_rows(flips, "side").iloc[0]["test"], "fail")
        moved_out = flips.assign(direction="in to out")
        self.assertEqual(cz.flip_test_rows(moved_out, "side").iloc[0]["test"], "pass")

    def test_the_wrong_side_of_half_fails_only_beyond_noise(self):
        def moved_in(strikes, takes):
            flips = pd.DataFrame({
                "game_year": 2030, "direction": "out to in", "side": "above",
                "called_strike": [1] * strikes + [0] * (takes - strikes),
            })
            return flips

        # 46% of 200 could be an edge sitting right on 50%; 40% of 2,000 could not.
        self.assertEqual(cz.flip_test_rows(moved_in(92, 200), "side").iloc[0]["test"], "within noise")
        self.assertEqual(cz.flip_test_rows(moved_in(800, 2000), "side").iloc[0]["test"], "fail")
        self.assertEqual(cz.flip_test_rows(moved_in(101, 200), "side").iloc[0]["test"], "pass")
        moved_out = moved_in(108, 200).assign(direction="in to out")
        self.assertEqual(cz.flip_test_rows(moved_out, "side").iloc[0]["test"], "within noise")
        moved_out = moved_in(1200, 2000).assign(direction="in to out")
        self.assertEqual(cz.flip_test_rows(moved_out, "side").iloc[0]["test"], "fail")

    def test_flipped_takes_name_the_side_they_crossed(self):
        flips = cz.flipped_takes(self.season, self.labels)
        self.assertTrue(set(flips["side"]) <= set(cz.FLIP_SIDES))
        self.assertTrue(set(flips["direction"]) <= {"out to in", "in to out"})
        takes = cz.called_takes(self.season)
        changed = (
            (self.season["is_outside_zone"] == 1) != (self.labels["is_outside_called_zone"] == 1)
        )
        self.assertEqual(len(flips), int((takes & changed).sum()))

    def test_wilson_interval(self):
        low, high = cz.wilson_interval(50, 100)
        self.assertAlmostEqual(low, 0.404, places=3)
        self.assertAlmostEqual(high, 0.596, places=3)
        self.assertTrue(all(np.isnan(cz.wilson_interval(0, 0))))


def priceable_season(n=6000, seed=4):
    """
    The synthetic season with what college_method.price() needs on top:
    one pitch per plate appearance, swings that miss, foul or go in play,
    and step 03's three run-value tables made up to match.
    """

    rng = np.random.default_rng(seed)
    pitches = synthetic_season(n=n, seed=seed, season=2030)
    pitches["at_bat_number"] = np.arange(n)
    pitches["pitch_number"] = 1
    pitches["plate_x"] = np.where(pitches["stand"] == "R", 1, -1) * pitches["plate_x_batter"]
    swung = pitches["is_swing"] == 1
    pitches.loc[swung, "description"] = rng.choice(
        ["swinging_strike", "foul", "hit_into_play"], int(swung.sum())
    )
    in_play = pitches["description"] == "hit_into_play"
    pitches["events"] = np.where(
        in_play, rng.choice(["single", "field_out"], n, p=[0.3, 0.7]), None
    )

    counts = pd.DataFrame(
        [(2030, balls, strikes, 0.03 * balls - 0.04 * strikes)
         for balls in range(4) for strikes in range(3)],
        columns=["game_year", "balls", "strikes", "run_value"],
    )
    events = pd.DataFrame({
        "game_year": 2030,
        "event": ["walk", "strikeout", "single", "field_out"],
        "run_value": [0.31, -0.27, 0.45, -0.25],
    })
    plate_appearances = pd.DataFrame({
        "game_pk": pitches["game_pk"],
        "at_bat_number": pitches["at_bat_number"],
        "run_value": rng.normal(0, 0.3, n),
    })

    return pitches, {"counts": counts, "events": events, "plate_appearances": plate_appearances}


class TestPricingHook(unittest.TestCase):
    """college_method.price() takes its zone from the settings, never
    from which columns a frame happens to carry."""

    @classmethod
    def setUpClass(cls):
        cls.pitches, cls.run_values = priceable_season()
        cls.default, _ = method.price(
            cls.pitches, cls.run_values, method.MLB_SETTINGS, expected_contact=False
        )

    def test_the_default_is_the_recorded_zone(self):
        self.assertNotIn("zone_definition", method.MLB_SETTINGS)
        stated, _ = method.price(
            self.pitches, self.run_values,
            {**method.MLB_SETTINGS, "zone_definition": "recorded"}, expected_contact=False,
        )
        pd.testing.assert_frame_equal(stated, self.default)
        direction, side = cm.label_zone_side(self.default)
        self.assertEqual(list(self.default["zone_side"].fillna("-")), list(side.fillna("-")))
        self.assertEqual(int(len(self.default)),
                         int(((self.pitches["is_outside_zone"] == 1)).sum()))

    def test_stray_side_columns_change_nothing_under_the_recorded_zone(self):
        stray = self.pitches.assign(zone_side="corner", miss_direction="corner")
        priced, _ = method.price(stray, self.run_values, method.MLB_SETTINGS, expected_contact=False)
        # The same values in every column; the stray ones only sit elsewhere in the frame.
        pd.testing.assert_frame_equal(priced[self.default.columns], self.default)

    def test_the_called_zone_needs_its_columns(self):
        with self.assertRaises(SystemExit):
            method.price(
                self.pitches, self.run_values,
                {**method.MLB_SETTINGS, "zone_definition": "called"}, expected_contact=False,
            )

    def test_an_unknown_zone_refuses(self):
        with self.assertRaises(SystemExit):
            method.price(
                self.pitches, self.run_values,
                {**method.MLB_SETTINGS, "zone_definition": "abs"}, expected_contact=False,
            )

    def test_the_called_zone_prices_the_callers_pitches(self):
        box = one_box(top_offset=0.05, away_edge_R=0.93, away_edge_L=0.90, inside_edge_R=0.87)
        labels = cz.apply_called_box(self.pitches, box)
        called = cz.as_headline_columns(self.pitches, labels)
        priced, _ = method.price(
            called, self.run_values,
            {**method.MLB_SETTINGS, "zone_definition": "called"}, expected_contact=False,
        )
        self.assertEqual(len(priced), int(labels["is_outside_called_zone"].sum()))
        self.assertNotEqual(len(priced), len(self.default))
        keys = ["game_pk", "at_bat_number", "pitch_number"]
        merged = priced.merge(called[keys + ["zone_side", "distance_outside_zone"]],
                              on=keys, suffixes=("", "_given"))
        self.assertTrue((merged["zone_side"] == merged["zone_side_given"]).all())
        self.assertTrue((merged["distance_outside_zone"] == merged["distance_outside_zone_given"]).all())
        # Every baseline cell still averages out: runs saved sum to zero.
        self.assertAlmostEqual(float(priced["runs_saved"].sum()), 0.0, places=8)


class TestTheRule(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.step = load_step_25()

    def evidence(self, **changes):
        base = {
            "box_failures": [],
            "box_beats_flag": True,
            "comparisons": {
                "repeatability": (0.020, 0.005, 0.035),
                "what_it_adds": (0.040, 0.010, 0.070),
                "across_definitions": (0.015, 0.002, 0.028),
                "offense_same_season": (0.004, -0.006, 0.014),
                "offense_next_season": (-0.002, -0.016, 0.012),
            },
            "invariant_failures": [],
            "largest_move_sd": 2.4,
            "scored_2027": True,
        }
        comparisons = {**base["comparisons"], **changes.pop("comparisons", {})}
        return {**base, **changes, "comparisons": comparisons}

    def test_a_small_number_is_not_printed_as_minus_zero(self):
        self.assertEqual(self.step.signed(0.0093), "+0.009")
        self.assertEqual(self.step.signed(-0.0004), "-0.0004")
        self.assertEqual(self.step.signed(0.0), "+0.000")

    def test_the_write_up_stops_when_its_wording_no_longer_holds(self):
        self.step.claim(True, "holds")
        with self.assertRaises(SystemExit):
            self.step.claim(False, "the box beats the flag")

    def test_the_rule_is_95_percent_intervals(self):
        self.assertEqual(self.step.INTERVAL_PERCENTILES, [2.5, 97.5])
        self.assertEqual(len(self.step.COMPARISONS), 5)

    def test_a_failing_box_is_league_tables_only(self):
        verdict, scope, reasons = self.step.decide({"box_failures": ["2026: above"]})
        self.assertEqual((verdict, scope), ("KEEP BESIDE", "league tables only"))
        self.assertIn("2026: above", reasons)

    def test_adopt_needs_everything(self):
        self.assertEqual(self.step.decide(self.evidence())[0], "ADOPT")

    def test_not_before_2027_is_scored(self):
        verdict, scope, reasons = self.step.decide(self.evidence(scored_2027=False))
        self.assertEqual(verdict, "KEEP BESIDE")
        self.assertIn("per-hitter", scope)
        self.assertTrue(any("2027" in reason for reason in reasons))

    def test_repeatability_alone_does_not_adopt(self):
        # The design's first box: repeatability up, what the stat adds flat.
        verdict, _, reasons = self.step.decide(self.evidence(comparisons={
            "what_it_adds": (-0.002, -0.028, 0.025),
            "across_definitions": (0.000, -0.010, 0.010),
        }))
        self.assertEqual(verdict, "KEEP BESIDE")
        self.assertTrue(any("what it adds" in reason for reason in reasons))

    def test_a_loss_with_no_gain_in_what_it_adds_drops(self):
        verdict, scope, _ = self.step.decide(self.evidence(comparisons={
            "what_it_adds": (-0.002, -0.028, 0.025),
            "across_definitions": (0.000, -0.010, 0.010),
            "offense_same_season": (-0.012, -0.022, -0.002),
        }))
        self.assertEqual(verdict, "DROP")
        self.assertIn("league tables stay", scope)

    def test_a_loss_beside_a_gain_in_what_it_adds_is_kept_beside(self):
        verdict, _, _ = self.step.decide(self.evidence(comparisons={
            "offense_same_season": (-0.012, -0.022, -0.002),
        }))
        self.assertEqual(verdict, "KEEP BESIDE")

    def test_an_interval_that_touches_zero_shows_nothing(self):
        verdict, _, _ = self.step.decide(self.evidence(comparisons={
            "repeatability": (0.014, -0.001, 0.027),
        }))
        self.assertEqual(verdict, "KEEP BESIDE")

    def test_a_broken_invariant_drops(self):
        verdict, _, reasons = self.step.decide(self.evidence(invariant_failures=["2024: runs saved"]))
        self.assertEqual(verdict, "DROP")
        self.assertIn("2024: runs saved", reasons)

    def test_a_trivial_move_drops(self):
        self.assertEqual(self.step.decide(self.evidence(largest_move_sd=0.6))[0], "DROP")

    def test_the_box_must_beat_the_flag_to_adopt(self):
        self.assertEqual(self.step.decide(self.evidence(box_beats_flag=False))[0], "KEEP BESIDE")

    def test_missing_evidence_refuses(self):
        evidence = self.evidence()
        del evidence["comparisons"]["what_it_adds"]
        with self.assertRaises(ValueError):
            self.step.decide(evidence)


if __name__ == "__main__":
    unittest.main()
