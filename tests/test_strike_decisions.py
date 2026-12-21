"""
Unit tests for scripts/strike_decisions.py (step 28) on synthetic
strikes: the zone cells, the pricing, the league's cells, the choices,
the shrinkage and the caution flag. No data/ needed.

The last class reads the committed files only: it holds step 28's table
to the leaderboard it sits beside and to the rule as written, so a rerun
of step 04 that is not followed by step 28 is noticed.

Run with:  .venv/bin/python -m unittest tests.test_strike_decisions -v
"""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "scripts"))

import strike_decisions as sd  # noqa: E402

COUNT_VALUES = pd.DataFrame([
    {"game_year": 2030, "balls": b, "strikes": s, "run_value": 0.04 * b - 0.05 * s}
    for b in range(4) for s in range(3)])
EVENT_VALUES = pd.DataFrame({"game_year": 2030, "event": ["walk", "strikeout"],
                             "run_value": [0.33, -0.27]})
OUTCOMES = pd.Series(
    [-0.25, 0.45, 0.75, 1.05, 1.40],
    index=pd.MultiIndex.from_product(
        [[2030], ["out", "single", "double", "triple", "home_run"]]))
RESULTS = ["swinging_strike", "foul", "foul_tip", "hit_into_play"]


def synthetic_strikes(n=12000, hitters=30, seed=0):
    """In-zone pitches of one season, as step 28 hands them over."""

    rng = np.random.default_rng(seed)
    frame = pd.DataFrame({
        "game_year": 2030, "batter": rng.integers(0, hitters, n),
        "game_pk": rng.integers(0, 80, n),
        "balls": rng.integers(0, 4, n), "strikes": rng.integers(0, 3, n),
        "zone_cell": rng.integers(1, 10, n),
        "pitch_group": rng.choice(["fastball", "breaking", "offspeed"], n, p=[.55, .3, .15]),
        "plate_x": rng.uniform(-0.83, 0.83, n), "plate_z": rng.uniform(1.5, 3.5, n),
        "sz_top": 3.5, "sz_bot": 1.5,
    })
    frame[list(sd.DEPTHS)] = sd.edge_depths(frame)
    appetite = 0.45 + 0.4 * frame["batter"] / hitters
    frame["is_swing"] = (rng.random(n) < appetite).astype(int)
    swung = frame["is_swing"] == 1
    depth = frame[list(sd.DEPTHS)].min(axis=1)
    called = rng.random(n) < 1 / (1 + np.exp(-(0.5 + 12 * depth)))
    frame["description"] = np.where(
        swung, rng.choice(RESULTS, n, p=[.2, .35, .05, .4]),
        np.where(called, "called_strike", "ball"))
    in_play = frame["description"] == "hit_into_play"
    frame["estimated_woba_using_speedangle"] = np.where(in_play, rng.gamma(2, 0.18, n), np.nan)
    hit = in_play & (rng.random(n) < frame["estimated_woba_using_speedangle"].fillna(0))
    frame["events"] = np.where(hit, rng.choice(["single", "double", "home_run"], n, p=[.7, .2, .1]),
                               np.where(in_play, "field_out", None))
    return frame


def priced(frame=None):
    counts = sd.CountValues(COUNT_VALUES, EVENT_VALUES)
    return sd.price_strikes(synthetic_strikes() if frame is None else frame, counts, OUTCOMES,
                            minimum=100)


class TestWhereThePitchWas(unittest.TestCase):

    def test_left_handed_hitters_are_mirrored_and_right_handed_are_not(self):
        zones = list(range(1, 10))
        self.assertEqual(sd.zone_cell(zones, ["R"] * 9).tolist(), zones)
        self.assertEqual(sd.zone_cell(zones, ["L"] * 9).tolist(), [3, 2, 1, 6, 5, 4, 9, 8, 7])

    def test_a_ball_or_an_unknown_side_stops(self):
        with self.assertRaises(ValueError):
            sd.zone_cell([11], ["R"])
        with self.assertRaises(ValueError):
            sd.zone_cell([5], [None])


class TestPricing(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.counts = sd.CountValues(COUNT_VALUES, EVENT_VALUES)
        cls.pitches, cls.lines = priced()

    def test_the_fourth_ball_is_a_walk_and_the_third_strike_a_strikeout(self):
        at = self.counts.at([2030] * 4, [4, 1, 3, 0], [2, 3, 2, 0])
        np.testing.assert_allclose(at, [0.33, -0.27, 0.12 - 0.10, 0.0])

    def test_a_missing_count_or_season_stops(self):
        with self.assertRaises(RuntimeError):
            sd.CountValues(COUNT_VALUES.iloc[1:], EVENT_VALUES).at([2030], [0], [0])
        with self.assertRaises(RuntimeError):
            self.counts.at([2031], [0], [0])

    def test_whiffs_and_fouls(self):
        p = self.pitches
        whiff = p[p["description"].isin(sd.WHIFFS)]
        np.testing.assert_allclose(
            whiff["value_if_swung"],
            self.counts.at(whiff["game_year"], whiff["balls"], whiff["strikes"] + 1))
        foul = p[(p["description"] == "foul") & (p["strikes"] == 2)]
        np.testing.assert_allclose(          # the count stays where it was
            foul["value_if_swung"],
            self.counts.at(foul["game_year"], foul["balls"], foul["strikes"]))

    def test_the_xwoba_line_keeps_the_average_ball_in_play(self):
        p = self.pitches[self.pitches["description"] == "hit_into_play"]
        actual = OUTCOMES.loc[2030].reindex(sd.in_play_outcome(p["events"])).to_numpy()
        self.assertAlmostEqual(p["value_if_swung"].mean(), actual.mean(), places=10)
        intercept, slope = self.lines[2030]
        np.testing.assert_allclose(
            p["value_if_swung"], intercept + slope * p["estimated_woba_using_speedangle"])

    def test_a_ball_in_play_without_xwoba_keeps_its_outcome(self):
        frame = synthetic_strikes()
        row = frame.index[(frame["description"] == "hit_into_play") & (frame["events"] == "single")][0]
        frame.loc[row, "estimated_woba_using_speedangle"] = np.nan
        self.assertAlmostEqual(priced(frame)[0].loc[row, "value_if_swung"], 0.45)

    def test_a_take_costs_nothing_and_is_worth_a_strike_or_a_ball(self):
        takes = self.pitches[self.pitches["is_swing"] == 0]
        self.assertTrue((takes["swing_cost"] == 0).all())
        self.assertTrue(takes["value_if_swung"].isna().all())
        p = self.pitches
        ball = self.counts.at(p["game_year"], p["balls"] + 1, p["strikes"])
        strike = self.counts.at(p["game_year"], p["balls"], p["strikes"] + 1)
        self.assertTrue(((p["value_if_taken"] < ball) & (p["value_if_taken"] > strike)).all())

    def test_the_called_strike_chance_rises_with_depth_and_is_calibrated(self):
        takes = self.pitches[self.pitches["is_swing"] == 0]
        called = (takes["description"] == "called_strike").mean()
        self.assertAlmostEqual(takes["called_strike_rate"].mean(), called, delta=0.005)
        depth = self.pitches[list(sd.DEPTHS)].min(axis=1)
        self.assertGreater(self.pitches.loc[depth > 0.3, "called_strike_rate"].mean(),
                           self.pitches.loc[depth < 0.05, "called_strike_rate"].mean() + 0.1)

    def test_an_unknown_description_stops(self):
        for swing, name in ((1, "swinging_pitchout"), (0, "pitchout")):
            frame = synthetic_strikes()
            frame.loc[frame.index[frame["is_swing"] == swing][0], "description"] = name
            with self.assertRaises(RuntimeError):
                priced(frame)


class TestLeagueCells(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pitches, _ = priced()
        cls.cells = sd.league_cells(cls.pitches, minimum=10)
        cls.choices, cls.contact = sd.strike_choices(cls.pitches, cls.cells)

    def test_every_level_is_exercised(self):
        for minimum, levels in ((5, {0, 1}), (45, {1, 2})):
            self.assertEqual(
                set(sd.league_cells(self.pitches, minimum=minimum)["cell_level"]), levels)

    def test_choices_add_to_zero_over_the_league_at_any_cell_size(self):
        for minimum in (1, 5, 45, 10**6):
            cells = sd.league_cells(self.pitches, minimum=minimum)
            choices, contact = sd.strike_choices(self.pitches, cells)
            self.assertAlmostEqual(choices.sum(), 0, places=8)
            self.assertAlmostEqual(contact.sum(), 0, places=8)

    def test_the_two_parts_add_to_the_runs_against_the_cell(self):
        c = self.cells
        expected = c["league_swing_rate"] * c["league_swing_cost"]
        np.testing.assert_allclose(self.choices + self.contact, expected - self.pitches["swing_cost"])

    def test_choices_are_the_swing_gap_times_the_value_gap(self):
        np.testing.assert_allclose(
            self.choices,
            (self.pitches["is_swing"] - self.cells["league_swing_rate"])
            * -self.cells["league_swing_cost"])

    def small(self, sizes):
        """Pitches of one count; sizes is {(zone, group): (swings, takes)}."""

        rows = []
        for (zone, group), (swings, takes) in sizes.items():
            for swing, number in ((1, swings), (0, takes)):
                rows += [{"game_year": 2030, "balls": 0, "strikes": 0, "zone_cell": zone,
                          "pitch_group": group, "batter": i % 3, "is_swing": swing,
                          "swing_cost": -0.1 * swing} for i in range(number)]
        return pd.DataFrame(rows)

    def levels_of(self, frame, minimum):
        cells = sd.league_cells(frame, minimum=minimum)
        return frame.assign(level=cells["cell_level"], cell=cells["cell_id"]).groupby(
            ["zone_cell", "pitch_group"])[["level", "cell"]].first()

    def test_one_thin_pitch_group_keeps_the_zone_cell_whole(self):
        frame = self.small({(1, "fastball"): (20, 20), (1, "breaking"): (9, 20),
                            (2, "fastball"): (10, 10), (2, "breaking"): (10, 10)})
        got = self.levels_of(frame, 10)
        self.assertEqual(got["level"].tolist(), [1, 1, 0, 0])
        self.assertEqual(got.loc[1, "cell"].nunique(), 1)
        self.assertEqual(got.loc[2, "cell"].nunique(), 2)

    def test_only_the_zone_cells_still_too_thin_are_pooled_in_the_count(self):
        frame = self.small({(1, "fastball"): (30, 30), (2, "fastball"): (30, 9),
                            (3, "fastball"): (3, 30)})
        got = self.levels_of(frame, 10)
        self.assertEqual(got["level"].tolist(), [0, 2, 2])
        cells = sd.league_cells(frame, minimum=10)
        pooled = cells.loc[frame["zone_cell"] == 2, "league_swing_rate"].iloc[0]
        self.assertAlmostEqual(pooled, 33 / 72)

    def test_a_league_without_a_swing_has_no_price(self):
        with self.assertRaises(RuntimeError):
            sd.league_cells(self.small({(1, "fastball"): (0, 20)}), minimum=10)

    def test_leaving_the_hitter_out(self):
        frame = self.small({(1, "fastball"): (30, 30)})
        frame.loc[(frame["batter"] == 0) & (frame["is_swing"] == 1), "swing_cost"] = 0.5
        cells = sd.league_cells(frame, minimum=10, leave_hitter_out=True)
        mine = cells[frame["batter"] == 0]
        self.assertTrue((mine["league_swing_rate"] == 0.5).all())
        np.testing.assert_allclose(mine["league_swing_cost"], -0.1)
        other = cells[frame["batter"] == 1]
        np.testing.assert_allclose(other["league_swing_cost"], (10 * 0.5 - 10 * 0.1) / 20)

    def test_where_taking_is_worth_more_a_take_earns_runs(self):
        frame = self.small({(1, "fastball"): (20, 60)})
        frame["swing_cost"] = 0.04 * frame["is_swing"]
        choices, _ = sd.strike_choices(frame, sd.league_cells(frame, minimum=10))
        np.testing.assert_allclose(choices[frame["is_swing"] == 0], 0.25 * 0.04)
        np.testing.assert_allclose(choices[frame["is_swing"] == 1], -0.75 * 0.04)

    def test_what_a_hitters_own_swings_produced_is_not_in_it(self):
        better = self.pitches.copy()
        mine = better["batter"] == 7
        better.loc[mine & (better["is_swing"] == 1), "swing_cost"] -= 0.3
        for frame in (self.pitches, better):
            cells = sd.league_cells(frame, minimum=10, leave_hitter_out=True)
            frame["choices"] = sd.strike_choices(frame, cells)[0]
        np.testing.assert_allclose(self.pitches.loc[mine, "choices"], better.loc[mine, "choices"])


class TestHitters(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pitches, _ = priced()
        cls.cells = sd.league_cells(cls.pitches)
        cls.choices, _ = sd.strike_choices(cls.pitches, cls.cells)
        cls.pa = pd.DataFrame({"batter": range(30), "game_year": 2030,
                               "plate_appearances": np.arange(150, 180)})
        cls.table = sd.hitter_table(cls.pitches, cls.choices, cls.cells, cls.pa)

    def test_totals_rates_and_the_standard_error(self):
        mine = (self.pitches["batter"] == 4).to_numpy()
        row = self.table.set_index("batter").loc[4]
        self.assertEqual(row["strikes_seen"], mine.sum())
        self.assertAlmostEqual(row["zone_swing_rate"], 100 * self.pitches.loc[mine, "is_swing"].mean())
        self.assertAlmostEqual(row["league_zone_swing_rate_same_pitches"],
                               100 * self.cells.loc[mine, "league_swing_rate"].mean())
        self.assertAlmostEqual(row["strike_choices_per_600_pa"],
                               self.choices[mine].sum() / 154 * 600)
        self.assertAlmostEqual(row["strike_choices_se"],
                               self.choices[mine].std(ddof=1) * np.sqrt(mine.sum()) / 154 * 600)

    def test_the_hitters_who_swing_more_at_strikes_come_out_ahead(self):
        # a swing is worth more than a take in this made-up league
        self.assertGreater(sd.correlation(self.table["batter"],
                                          self.table["strike_choices_per_600_pa"]), 0.7)

    def test_shrinkage(self):
        shrunk, priors = sd.shrink_by_season(self.table)
        raw, error = self.table["strike_choices_per_600_pa"], self.table["strike_choices_se"]
        tau2, target = priors.loc[0, "tau"] ** 2, priors.loc[0, "target"]
        keep = tau2 / (tau2 + error ** 2)
        np.testing.assert_allclose(shrunk["strike_choices_shrunk"], target + keep * (raw - target))
        np.testing.assert_allclose(shrunk["strike_choices_posterior_sd"], np.sqrt(tau2 * (1 - keep)))

    def test_the_noise_in_the_leagues_prices(self):
        pitches = pd.DataFrame({"batter": 1, "game_year": 2030, "is_swing": [1, 1, 0, 0]})
        cells = pd.DataFrame({"cell_id": [0, 0, 0, 1], "league_swing_rate": 0.5,
                              "league_swing_cost_se": [0.02, 0.02, 0.02, 0.04]})
        pa = pd.DataFrame({"batter": [1], "game_year": [2030], "plate_appearances": [300]})
        # extra swings 0.5 in the first cell and -0.5 in the second
        self.assertAlmostEqual(sd.price_noise(pitches, cells, pa)["price_noise"].iloc[0],
                               np.hypot(0.5 * 0.02, 0.5 * 0.04) * 2)

    def test_the_flag_needs_all_three_conditions(self):
        table = pd.DataFrame({
            "strike_choices_shrunk": [-3.0, -2.99, -3.0, -3.0, -8.0, 5.0],
            "strike_choices_posterior_sd": [2.0, 1.0, 2.01, 1.0, 1.0, 1.0],
            "zone_swing_rate": [60.0, 60.0, 60.0, 66.0, 60.0, 60.0],
            "league_zone_swing_rate_same_pitches": 66.0,
        })
        self.assertEqual(sd.takes_too_many_strikes(table).tolist(),
                         [True, False, False, False, True, False])

    def test_correlation_and_interval(self):
        x = np.arange(10.0)
        self.assertAlmostEqual(sd.correlation(x, 3 - 2 * x), -1)
        self.assertEqual(sd.interval(np.arange(0, 1001)), (25.0, 975.0))

    def test_a_season_picked_for_being_odd_is_judged_against_the_oddest_of_all(self):
        noise = np.random.default_rng(3).normal(size=(4000, 6))
        # 2.5 SEs below the rest: 1% two-sided for one season named in
        # advance, about six times that when any of the six could be picked
        point = np.array([0, 0, 0, 0, 0, -2.5 * np.sqrt(1.2)])
        share = sd.share_as_far_out(point, point + noise, 5)
        self.assertGreater(share, 0.04)
        self.assertLess(share, 0.10)
        self.assertEqual(sd.share_as_far_out(10 * point, 10 * point + noise, 5), 0)


class TestCommittedFiles(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        folder = PROJECT_DIR / "results" / "xchase"
        cls.table = pd.read_csv(folder / "strike_decisions" / "strike_decisions_by_season.csv")
        cls.summary = pd.read_csv(folder / "strike_decisions" / "strike_decisions_summary.csv",
                                  dtype={"run_fingerprint": str})
        cls.report = (folder / "strike_decisions" / "strike_decisions.md").read_text(encoding="utf-8")
        cls.board = pd.read_csv(folder / "chase_cost_leaderboard_by_season.csv")
        cls.scale = pd.read_csv(folder / "chase_plus_league_scale.csv", dtype=str)

    def test_same_hitters_and_same_xchase_plus_as_the_leaderboard(self):
        both = self.board.merge(self.table, on=["batter", "game_year"], suffixes=("", "_mine"),
                                validate="one_to_one")
        self.assertEqual(len(both), len(self.board))
        self.assertEqual(len(both), len(self.table))
        for column in ("plate_appearances", "xchase_plus"):
            np.testing.assert_allclose(both[column], both[f"{column}_mine"], atol=1e-6)
        np.testing.assert_allclose(both["choices_per_600_pa"], both["chase_choices_per_600_pa"],
                                   atol=1e-6)

    def test_it_was_built_on_the_committed_step_04_run(self):
        prints = set(self.scale["run_fingerprint"])
        self.assertEqual(set(self.summary["run_fingerprint"]), prints)
        # step 28 leaves an old report in place when a sentence goes stale
        self.assertIn(f"`{'+'.join(sorted(prints))}`", self.report)

    def test_the_two_choices_add_up(self):
        np.testing.assert_allclose(
            self.table["all_choices_per_600_pa"],
            self.table["chase_choices_per_600_pa"] + self.table["strike_choices_per_600_pa"],
            atol=2e-6)

    def test_the_flag_is_the_rule(self):
        self.assertEqual(self.table["takes_too_many_strikes"].tolist(),
                         sd.takes_too_many_strikes(self.table).tolist())

    def test_nothing_is_blank(self):
        self.assertFalse(self.table.isna().any().any())


if __name__ == "__main__":
    unittest.main()
