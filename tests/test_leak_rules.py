"""
Unit tests for scripts/leak_rules.py on synthetic pitches: the labels a
card's leaks are built on, the leak rule, the count check and the
backtest's tools, which steps 14-17, 19 and 20 and the college path share.

Run with:  .venv/bin/python -m unittest tests.test_leak_rules -v
(no data/ needed.)
"""

import sys
import unittest
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import chase_model as cm  # noqa: E402
import leak_rules as lr  # noqa: E402


def cell_pitches(n, chases, expected, choices, contact, count_group="two", pitch_group="breaking",
                 region="down"):
    """n pitches of one hitter in one leak cell: `chases` of them chased,
    the league expected to chase each with chance `expected`, and the
    cell's choices and contact runs spread evenly over the pitches."""

    return pd.DataFrame({
        "count_group": count_group, "pitch_group": pitch_group, "region": region,
        "is_chase": [1] * chases + [0] * (n - chases),
        "e": expected, "choices": choices / n, "contact": contact / n,
    })


def synthetic_through(n_hitters=80, pa=500, seed=0, two_skill_sd=0.04):
    """through_counts() for a league with a known law: every hitter has an
    overall level, a two-strike skill of his own, and no skill of his own
    when ahead. A plate appearance that reaches two strikes is worth 80
    points less."""

    rng = np.random.default_rng(seed)
    level = rng.normal(0, 0.030, n_hitters)
    two_skill = rng.normal(0, two_skill_sd, n_hitters)
    rows = []
    for h in range(n_hitters):
        two = rng.random(pa) < 0.5
        ahead = rng.random(pa) < 0.4
        even = rng.random(pa) < 0.5
        x = rng.normal(0.36 + level[h] + two * (two_skill[h] - 0.08), 0.45)
        for group, passed in (("first", np.ones(pa, bool)), ("ahead", ahead), ("even", even), ("two", two)):
            rows.append(pd.DataFrame({"batter": h, "count_group": group, "x": x[passed], "w": x[passed]}))
    through = pd.concat(rows, ignore_index=True)
    through["on_base"] = (through["x"] > 0.5).astype(int)
    through["bases"] = through["on_base"]
    through["obp_denom"] = 1
    through["at_bat"] = 1
    return through, level, two_skill


class TestLabels(unittest.TestCase):

    def test_count_groups_cover_the_twelve_counts(self):
        groups = {(b, s): str(lr.count_group([b], [s])[0]) for b in range(4) for s in range(3)}
        self.assertEqual(groups[(0, 0)], "first")
        self.assertEqual({c for c, g in groups.items() if g == "ahead"}, {(1, 0), (2, 0), (3, 0), (2, 1), (3, 1)})
        self.assertEqual({c for c, g in groups.items() if g == "even"}, {(0, 1), (1, 1)})
        self.assertEqual({c for c, g in groups.items() if g == "two"}, {(b, 2) for b in range(4)})
        self.assertEqual(lr.COUNT_GROUPS, ["first", "ahead", "even", "two"])

    def test_pitch_groups_are_chase_models(self):
        for group, types in (("fastball", cm.FASTBALLS), ("breaking", cm.BREAKING), ("offspeed", cm.OFFSPEED)):
            self.assertEqual(set(lr.pitch_group(types)), {group})

    def test_an_unknown_pitch_type_counts_as_offspeed(self):
        # chase_model.pitch_group calls these "other"; the cards have three
        # groups, so the leak labels put them with the changeups
        self.assertEqual(list(lr.pitch_group(["PO", "SC", None])), ["offspeed"] * 3)
        self.assertEqual(list(cm.pitch_group(pd.Series(["PO", "SC", None]))), ["other"] * 3)

    def test_add_labels_measures_the_region_on_the_seasons_zone_height(self):
        edge = cm.HALF_PLATE_PLUS_BALL
        df = pd.DataFrame({
            "balls": [0, 3, 1, 0, 2, 0], "strikes": [0, 1, 1, 2, 2, 0],
            "pitch_type": ["FF", "SL", "CH", "ST", "SI", "FF"],
            "plate_x_batter": [0.0, 0.0, -(edge + 0.1), edge + 0.1, edge + 0.1, 0.0],
            "plate_z_normalized": [1.1, -0.1, 0.5, 0.5, 1.1, 0.5],     # in zone heights from its bottom
        })
        out = lr.add_labels(df, zone_height=1.9)
        self.assertIs(out, df)                                         # in place
        self.assertEqual(list(df["count_group"]), ["first", "ahead", "even", "two", "two", "first"])
        self.assertEqual(list(df["pitch_group"]), ["fastball", "breaking", "offspeed", "breaking", "fastball",
                                                   "fastball"])
        self.assertEqual(list(df["region"]), ["up", "down", "in", "away", "up-away", "edge"])


class TestChoicesContact(unittest.TestCase):

    def pitches(self):
        df = pd.DataFrame({
            "balls": [0, 0, 0, 0, 1, 1], "strikes": [2, 2, 2, 2, 0, 0],
            "distance_bucket": ["clearly off"] * 6,
            "is_chase": [1, 1, 0, 0, 0, 0],
            "chase_cost": [0.10, 0.02, 0.0, 0.0, 0.0, 0.0],
            "expected_cost_per_pitch": [0.03] * 4 + [0.01] * 2,
        })
        df["runs_saved"] = df["expected_cost_per_pitch"] - df["is_chase"] * df["chase_cost"]
        return df

    def test_the_two_parts_add_up_to_runs_saved(self):
        df = lr.add_choices_contact(self.pitches())
        np.testing.assert_allclose(df["choices"] + df["contact"], df["runs_saved"])
        # the league's cost per chase in the cell is the mean of its chases: 0.06
        np.testing.assert_allclose(df["league_cost_per_chase"], [0.06] * 4 + [0.0] * 2)
        np.testing.assert_allclose(df["choices"], [-0.03, -0.03, 0.03, 0.03, 0.01, 0.01])
        # a chase that cost less than the league's is a contact gain, and the reverse
        np.testing.assert_allclose(df["contact"], [-0.04, 0.04, 0, 0, 0, 0], atol=1e-12)

    def test_a_cell_nobody_chased_in_costs_nothing_per_chase(self):
        df = lr.add_choices_contact(self.pitches())
        self.assertEqual(df.loc[df["balls"] == 1, "league_cost_per_chase"].tolist(), [0.0, 0.0])

    def test_an_old_league_cost_column_is_replaced(self):
        df = self.pitches().assign(league_cost_per_chase=9.0)
        self.assertAlmostEqual(lr.add_choices_contact(df)["league_cost_per_chase"].max(), 0.06)

    def test_stops_when_runs_saved_is_not_reproduced(self):
        df = self.pitches()
        df.loc[0, "runs_saved"] += 0.01
        with self.assertRaises(SystemExit):
            lr.add_choices_contact(df)


class TestLeakRule(unittest.TestCase):

    def test_the_rules_settings(self):
        self.assertEqual((lr.LEAK_MIN_PITCHES, lr.LEAK_MIN_RUNS, lr.LEAK_TOP), (12, 0.75, 3))
        self.assertEqual(lr.LEAK_CELL, ["count_group", "pitch_group", "region"])

    def test_the_frozen_predictions_league_cell(self):
        # results/xchase/leak_predictions_2026.csv is frozen on this scale and
        # step 20 scores 2027 on it: it must not move
        self.assertEqual(lr.BACKTEST_LEAGUE_CELL,
                         ["game_year", "count_state", "distance_bucket", "pitch_group", "region"])

    def leaks(self, frame, scale=1.0):
        return lr.leak_cells(frame, scale, "e")

    def test_a_cell_that_passes(self):
        t = self.leaks(cell_pitches(12, 8, 0.40, choices=-0.75, contact=0.2))
        self.assertEqual(len(t), 1)
        row = t.iloc[0]
        self.assertEqual((row["count_group"], row["pitch_group"], row["region"]), ("two", "breaking", "down"))
        self.assertEqual((row["pitches"], row["chases"]), (12, 8))
        self.assertAlmostEqual(row["rate"], 8 / 12)
        self.assertAlmostEqual(row["league"], 0.40)
        self.assertAlmostEqual(row["extra_chases"], 8 - 0.40 * 12)
        self.assertAlmostEqual(row["choices"], -0.75)
        self.assertAlmostEqual(row["contact"], 0.2)

    def test_each_condition_alone_keeps_a_cell_off_the_list(self):
        cases = {
            "eleven pitches": cell_pitches(11, 8, 0.40, -2.0, 0.0),
            "under 0.75 runs": cell_pitches(12, 8, 0.40, -0.74, 0.0),
            "fewer chases than the league": cell_pitches(12, 4, 0.40, -2.0, 0.0),
            "exactly the league's chases": cell_pitches(12, 6, 0.50, -2.0, 0.0),
            "contact covers the choices": cell_pitches(12, 8, 0.40, -2.0, 2.0),
            "on the edge": cell_pitches(12, 8, 0.40, -2.0, 0.0, region="edge"),
        }
        for why, frame in cases.items():
            with self.subTest(why=why):
                self.assertEqual(len(self.leaks(frame)), 0)

    def test_runs_are_per_600_through_the_scale(self):
        frame = cell_pitches(12, 8, 0.40, -0.5, 0.0)
        self.assertEqual(len(self.leaks(frame, scale=1.0)), 0)
        t = self.leaks(frame, scale=2.0)
        self.assertAlmostEqual(t.iloc[0]["choices"], -1.0)

    def test_costliest_first(self):
        frame = pd.concat([
            cell_pitches(20, 12, 0.40, -1.0, 0.0),
            cell_pitches(20, 12, 0.40, -3.0, 0.0, count_group="even", pitch_group="fastball", region="up"),
            cell_pitches(20, 12, 0.40, -2.0, 0.0, count_group="ahead", pitch_group="offspeed"),
            cell_pitches(20, 12, 0.40, -0.1, 0.0, count_group="first"),
        ])
        t = self.leaks(frame)
        self.assertEqual(list(t["count_group"]), ["even", "ahead", "two"])
        self.assertEqual(list(t.columns), lr.LEAK_CELL + ["pitches", "chases", "rate", "league",
                                                          "extra_chases", "choices", "contact"])

    def test_no_pitches_off_the_edge_gives_an_empty_table_with_its_columns(self):
        t = self.leaks(cell_pitches(20, 12, 0.40, -3.0, 0.0, region="edge"))
        self.assertTrue(t.empty)
        self.assertEqual(list(t.columns), lr.LEAK_CELL + ["pitches", "chases", "rate", "league",
                                                          "extra_chases", "choices", "contact"])


class TestPlateAppearances(unittest.TestCase):

    def pitches(self):
        rows = [
            # at_bat, events, description, estimated xwOBA, wOBA value, in wOBA denominator
            (1, None, "ball", np.nan, np.nan, np.nan),
            (1, "single", "hit_into_play", 0.450, 0.9, 1),
            (2, "strikeout", "swinging_strike", np.nan, 0.0, 1),
            (3, "walk", "ball", np.nan, 0.7, 1),
            (4, "intent_walk", "ball", np.nan, 0.7, 0),
            (5, "sac_bunt", "hit_into_play", 0.100, 0.0, 0),
            (6, "truncated_pa", "ball", np.nan, np.nan, np.nan),
            (7, "home_run", "hit_into_play", np.nan, 2.0, 1),       # not tracked: no expected value
            (8, "hit_by_pitch", "hit_by_pitch", np.nan, 0.7, 1),
            (9, "sac_fly", "hit_into_play", 0.300, 0.0, 1),
        ]
        df = pd.DataFrame(rows, columns=["at_bat_number", "events", "description",
                                         "estimated_woba_using_speedangle", "woba_value", "woba_denom"])
        return df.assign(game_pk=1, batter=7, game_year=2026)

    def test_one_row_per_finished_plate_appearance(self):
        pas = lr.plate_appearances(self.pitches()).set_index("at_bat_number")
        self.assertEqual(sorted(pas.index), [1, 2, 3, 4, 5, 7, 8, 9])        # no truncated PA
        self.assertEqual(list(pas.columns), ["game_pk", "batter", "game_year", "x", "w", "in_woba", "bases",
                                             "hit", "on_base", "obp_denom", "at_bat", "strikeout", "walk"])

    def test_xwoba_is_the_expected_value_in_play_and_the_actual_otherwise(self):
        pas = lr.plate_appearances(self.pitches()).set_index("at_bat_number")
        self.assertEqual(pas.loc[1, "x"], 0.450)
        self.assertEqual(pas.loc[1, "w"], 0.9)
        self.assertEqual(pas.loc[3, "x"], 0.7)
        self.assertEqual(pas.loc[7, "x"], 2.0)          # a ball in play with no expected value keeps its own
        self.assertEqual(pas.loc[9, "x"], 0.300)

    def test_denominators(self):
        pas = lr.plate_appearances(self.pitches()).set_index("at_bat_number")
        self.assertEqual(pas["in_woba"].to_dict(), {1: True, 2: True, 3: True, 4: False, 5: False, 7: True,
                                                    8: True, 9: True})
        self.assertEqual(pas["at_bat"].to_dict(), {1: 1, 2: 1, 3: 0, 4: 0, 5: 0, 7: 1, 8: 0, 9: 0})
        self.assertEqual(pas["obp_denom"].to_dict(), {1: 1, 2: 1, 3: 1, 4: 1, 5: 0, 7: 1, 8: 1, 9: 1})
        self.assertEqual(pas["on_base"].to_dict(), {1: 1, 2: 0, 3: 1, 4: 1, 5: 0, 7: 1, 8: 1, 9: 0})
        self.assertEqual(pas["bases"].to_dict(), {1: 1, 2: 0, 3: 0, 4: 0, 5: 0, 7: 4, 8: 0, 9: 0})
        self.assertEqual((pas["strikeout"].sum(), pas["walk"].sum()), (1, 1))  # an intentional walk is no walk

    def test_through_counts_one_row_a_count_group_passed(self):
        pitches = pd.DataFrame({
            "game_pk": 1, "at_bat_number": [1, 1, 1, 1, 2, 2, 3],
            "balls": [0, 0, 0, 1, 0, 1, 0], "strikes": [0, 1, 2, 2, 0, 0, 0],
        })
        pas = pd.DataFrame({"game_pk": 1, "at_bat_number": [1, 2, 3], "batter": 7, "x": [0.0, 0.7, 0.7],
                            "in_woba": [True, True, False]})
        through = lr.through_counts(pitches, pas)
        got = sorted(zip(through["at_bat_number"], through["count_group"]))
        self.assertEqual(got, [(1, "even"), (1, "first"), (1, "two"), (2, "ahead"), (2, "first")])
        self.assertEqual(set(through.loc[through["at_bat_number"] == 1, "x"]), {0.0})

    def test_ops(self):
        frame = pd.DataFrame({"g": ["a", "a", "b"], "on_base": [1, 0, 0], "obp_denom": [1, 1, 0],
                              "bases": [2, 0, 0], "at_bat": [1, 1, 0]})
        ops = lr.ops(frame, ["g"])
        self.assertAlmostEqual(ops["a"], 0.5 + 1.0)
        self.assertTrue(np.isnan(ops["b"]))             # no at-bats: no OPS, not a division error


class TestCountCheck(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.through, cls.level, cls.two_skill = synthetic_through()
        cls.hitters = set(range(80))
        cls.check = lr.count_check(cls.through, cls.hitters)

    def rows(self, group):
        return self.check[self.check["count_group"] == group].set_index("batter").sort_index()

    def test_one_row_per_hitter_and_count_group(self):
        self.assertEqual(len(self.check), 80 * 4)
        self.assertEqual(list(self.check.columns),
                         ["batter", "count_group", "pa", "x", "lg_x", "x_shrunk", "gap", "status", "level",
                          "extra", "level_weight", "extra_weight", "w", "lg_w", "ops", "lg_ops"])

    def test_the_league_is_lower_after_two_strikes(self):
        self.assertAlmostEqual(self.rows("first")["lg_x"].iloc[0], 0.36 - 0.04, delta=0.01)
        self.assertAlmostEqual(self.rows("two")["lg_x"].iloc[0], 0.36 - 0.08, delta=0.01)

    def test_the_estimate_is_the_league_plus_the_two_shrunk_parts(self):
        c = self.check
        np.testing.assert_allclose(c["x_shrunk"], c["lg_x"] + c["level"] + c["extra"])
        np.testing.assert_allclose(c["gap"], c["x_shrunk"] - c["lg_x"])
        self.assertTrue((self.rows("first")["extra"] == 0).all())

    def test_the_overall_level_is_shrunk_and_tracks_the_truth(self):
        first = self.rows("first")
        raw = first["x"] - first["lg_x"]
        self.assertTrue(((first["level_weight"] > 0.5) & (first["level_weight"] < 0.9)).all())   # 0.73
        self.assertLess(first["level"].std(), raw.std())
        self.assertGreater(np.corrcoef(first["level"], self.level)[0, 1], 0.6)                    # 0.74

    def test_a_real_two_strike_skill_survives_and_being_ahead_does_not(self):
        two, ahead = self.rows("two"), self.rows("ahead")
        self.assertGreater(two["extra_weight"].mean(), 0.3)                                       # 0.47
        self.assertGreater(np.corrcoef(two["extra"], self.two_skill)[0, 1], 0.5)                  # 0.66
        self.assertLess(ahead["extra_weight"].mean(), two["extra_weight"].mean() / 2)             # 0.00
        self.assertLess(ahead["extra"].abs().max(), 0.02)

    def test_status_is_ten_points_either_side_of_the_league(self):
        self.assertEqual(lr.COUNT_MARGIN, 0.010)
        c = self.check
        self.assertTrue((c.loc[c["gap"] <= -0.010, "status"] == "struggling").all())
        self.assertTrue((c.loc[c["gap"] >= 0.010, "status"] == "productive").all())
        self.assertTrue((c.loc[c["gap"].abs() < 0.010, "status"] == "average").all())
        self.assertEqual(set(c["status"]), {"struggling", "average", "productive"})

    def test_the_league_is_everyone_the_shrinkage_only_the_hitters_asked_for(self):
        some = lr.count_check(self.through, set(range(40)))
        self.assertEqual(set(some["batter"]), set(range(40)))
        np.testing.assert_allclose(some.groupby("count_group")["lg_x"].first(),
                                   self.check.groupby("count_group")["lg_x"].first())


class TestDerSimonianLaird(unittest.TestCase):

    def test_agrees_with_chase_models(self):
        rng = np.random.default_rng(3)
        se = rng.uniform(0.01, 0.04, 300)
        y = rng.normal(0.01, 0.03, 300) + rng.normal(0, se)
        mu, tau2 = lr.dersimonian_laird(y, se ** 2)
        tau2_cm, mean_cm, _ = cm.estimate_between_hitter_variance(y, se)
        self.assertAlmostEqual(mu, mean_cm)
        self.assertAlmostEqual(tau2, tau2_cm)
        self.assertAlmostEqual(np.sqrt(tau2), 0.03, delta=0.005)

    def test_floored_at_zero_and_safe_with_one_unit(self):
        rng = np.random.default_rng(4)
        _, tau2 = lr.dersimonian_laird(rng.normal(0, 0.001, 200), np.full(200, 0.02 ** 2))
        self.assertEqual(tau2, 0.0)
        with warnings.catch_warnings():
            warnings.simplefilter("error")                      # no 0 / 0 on the way to the answer
            self.assertEqual(lr.dersimonian_laird([0.3], [0.01]), (0.3, 0.0))


class TestBacktestTools(unittest.TestCase):

    def test_woba_scale_recovers_a_known_scale(self):
        # run values above an out exactly weight / 1.2: the scale is 1.2
        rows = [{"game_year": 2026, "event": e, "run_value": -0.25, "occurrences": 1000} for e in lr.OUT_EVENTS[:3]]
        rows += [{"game_year": 2026, "event": e, "run_value": -0.25 + weight / 1.2, "occurrences": 100 + 10 * i}
                 for i, (e, weight) in enumerate(lr.WOBA_WEIGHTS.items())]
        rows += [dict(r, game_year=2025, run_value=-0.25 + (r["run_value"] + 0.25) * 1.2 / 1.25) for r in rows]
        scale = lr.woba_scale(pd.DataFrame(rows))
        self.assertAlmostEqual(scale[2026], 1.2)
        self.assertAlmostEqual(scale[2025], 1.25)

    def test_ols_recovers_coefficients_intercept_first(self):
        rng = np.random.default_rng(5)
        a, b = rng.normal(size=400), rng.normal(size=400)
        cluster = np.repeat(np.arange(100), 4)
        y = 1.5 + 2.0 * a - 0.5 * b + rng.normal(0, 0.1, 400)
        beta, se = lr.ols(y, [a, b], cluster)
        np.testing.assert_allclose(beta, [1.5, 2.0, -0.5], atol=0.03)
        self.assertEqual(se.shape, (3,))
        self.assertTrue((se > 0).all() and (se < 0.03).all())

    def test_clustering_widens_the_error_when_rows_repeat_within_a_cluster(self):
        rng = np.random.default_rng(6)
        a = np.repeat(rng.normal(size=100), 4)                  # one draw a cluster, four copies
        noise = np.repeat(rng.normal(size=100), 4)
        y = 1.0 + a + noise
        _, by_cluster = lr.ols(y, [a], np.repeat(np.arange(100), 4))
        _, by_row = lr.ols(y, [a], np.arange(400))
        self.assertGreater(by_cluster[1], 1.7 * by_row[1])      # about twice: four copies

    def test_a_weight_of_two_is_the_row_twice(self):
        rng = np.random.default_rng(7)
        a = rng.normal(size=50)
        y = 0.3 + 0.8 * a + rng.normal(0, 0.5, 50)
        weights = np.where(np.arange(50) < 10, 2.0, 1.0)
        weighted, _ = lr.ols(y, [a], np.arange(50), weights=weights)
        doubled, _ = lr.ols(np.concatenate([y, y[:10]]), [np.concatenate([a, a[:10]])], np.arange(60))
        np.testing.assert_allclose(weighted, doubled)


if __name__ == "__main__":
    unittest.main()
