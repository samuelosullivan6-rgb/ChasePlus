"""
Step 33 (xChase+ beside Savant's swing/take run values and O-Contact%),
on small made-up tables. No data/ and no network: the Savant reader is
given a file written here.

Run with:  .venv/bin/python -m unittest tests.test_public_measures -v
"""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "scripts"))
_spec = importlib.util.spec_from_file_location(
    "compare_public_measures", PROJECT_DIR / "scripts" / "33_compare_public_measures.py")
step = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(step)


def joined(seasons=(2030, 2031, 2032), hitters=80, habit=0.8, seed=1):
    """Hitter-seasons where every measure is one lasting habit plus noise."""

    rng = np.random.default_rng(seed)
    skill = rng.normal(size=hitters)
    rows = []
    for season in seasons:
        noise = rng.normal(size=(4, hitters))
        rows.append(pd.DataFrame({
            "batter": np.arange(hitters),
            "game_year": season,
            "xchase_plus": 100 + 15 * (habit * skill + 0.4 * noise[0]),
            "chase_plus": 100 + 15 * (habit * skill + 0.7 * noise[1]),
            "savant_chase_waste_per_600_pa": 3 * (habit * skill + 0.6 * noise[2]),
            "savant_runs_per_600_pa": rng.normal(size=hitters),
            "chase_rate": 0.3 - 0.05 * (habit * skill + 0.3 * noise[3]),
            "whiff_per_chase": 0.4 + 0.05 * rng.normal(size=hitters),
        }))
    return pd.concat(rows, ignore_index=True)


class TestSavantFile(unittest.TestCase):

    def test_rates_are_per_600_pa_and_chase_plus_waste(self):
        table = step.with_savant_rates(pd.DataFrame({
            "pa": [300, 600], "runs_all": [3.0, -6.0], "runs_chase": [1.0, 2.0], "runs_waste": [0.5, -1.0]}))
        self.assertEqual(table["savant_runs_per_600_pa"].tolist(), [6.0, -6.0])
        self.assertEqual(table["savant_chase_waste_per_600_pa"].tolist(), [3.0, 1.0])

    def test_reads_savant_csv_with_its_byte_order_mark(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "savant.csv"
            path.write_text('\ufeff"year","last_name, first_name","player_id","team_id","pa","pitches",'
                            '"runs_all","runs_heart","runs_shadow","runs_chase","runs_waste"\n'
                            '"2030","Doe, Jo","1","108","600","2400",6,1,-2,4,3\n', encoding="utf-8")
            table = step.read_savant(path, 2030)
        self.assertEqual(table.loc[0, "batter"], 1)
        self.assertEqual(table.loc[0, "game_year"], 2030)
        self.assertAlmostEqual(table.loc[0, "savant_chase_waste_per_600_pa"], 7.0)

    def test_a_changed_savant_file_stops_with_a_message(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "savant.csv"
            path.write_text("player_id,pa,runs_all\n1,600,6\n", encoding="utf-8")
            with self.assertRaises(SystemExit) as stop:
                step.read_savant(path, 2030)
        self.assertIn("runs_chase", str(stop.exception))


class TestNumbers(unittest.TestCase):

    def test_r_squared_matches_a_squared_correlation_for_one_column(self):
        rng = np.random.default_rng(0)
        x = rng.normal(size=200)
        y = 2 * x + rng.normal(size=200)
        self.assertAlmostEqual(step.r_squared(y, [x]), np.corrcoef(x, y)[0, 1] ** 2, places=10)

    def test_a_second_column_never_lowers_r_squared(self):
        rng = np.random.default_rng(0)
        x, z = rng.normal(size=(2, 200))
        y = x + 0.5 * z + rng.normal(size=200)
        self.assertGreaterEqual(step.r_squared(y, [x, z]), step.r_squared(y, [x]))

    def test_one_row_per_season_and_per_pair(self):
        frame = joined()
        seasons = step.season_rows(frame)
        self.assertEqual(seasons["game_year"].tolist(), [2030, 2031, 2032])
        self.assertTrue((seasons["hitters"] == 80).all())
        repeat = step.repeat_rows(step.season_pairs(frame))
        self.assertEqual(repeat["first_season"].tolist(), [2030, 2031])
        self.assertEqual(repeat["second_season"].tolist(), [2031, 2032])

    def test_pairs_need_two_seasons_in_a_row(self):
        frame = joined(seasons=(2030, 2032))
        self.assertEqual(len(step.season_pairs(frame)), 0)

    def test_pairs_follow_the_same_hitter(self):
        frame = joined()
        frame = frame[~((frame["game_year"] == 2031) & (frame["batter"] < 10))]
        pairs = step.season_pairs(frame)
        self.assertEqual((pairs["first_season"] == 2030).sum(), 70)
        self.assertTrue((pairs["xchase_plus_next"].notna()).all())

    def test_a_noisier_measure_repeats_less(self):
        repeat = step.repeat_rows(step.season_pairs(joined(hitters=400)))
        self.assertGreater(repeat["r_xchase_plus"].mean(), repeat["r_chase_plus"].mean())
        self.assertGreater(repeat["r_chase_rate"].mean(), repeat["r_xchase_plus"].mean())

    def test_the_interval_holds_the_gap_and_repeats_with_its_seed(self):
        pairs = step.season_pairs(joined(hitters=150))
        first = step.repeat_gap_interval(pairs, resamples=200)
        again = step.repeat_gap_interval(pairs, resamples=200)
        self.assertEqual(first, again)
        observed, low, high = first
        self.assertLess(low, observed)
        self.assertLess(observed, high)


class TestReport(unittest.TestCase):

    def test_tables_print_whole_numbers_whole(self):
        text = step.table(pd.DataFrame({"game_year": [2030], "hitters": [251], "r": [0.8123]}),
                          {"game_year": "Season", "hitters": "Hitters", "r": "r"})
        self.assertEqual(text.splitlines()[2], "| 2030 | 251 | 0.81 |")

    def test_spans(self):
        self.assertEqual(step.span([0.771, 0.829]), "0.77 to 0.83")
        self.assertEqual(step.span([0.80, 0.801]), "0.80")
        self.assertEqual(step.percent_span([0.571, 0.712]), "57-71%")

    def test_report_names_each_measure(self):
        frame = joined()
        seasons = step.season_rows(frame)
        pairs = step.season_pairs(frame)
        text = step.report(seasons, step.repeat_rows(pairs), step.repeat_gap_interval(pairs, resamples=50))
        for words in ("Savant's swing/take run values", "O-Contact%", "## By season", "## By pair of seasons",
                      "2030-2032 (240 in all)"):
            self.assertIn(words, text)


if __name__ == "__main__":
    unittest.main()
