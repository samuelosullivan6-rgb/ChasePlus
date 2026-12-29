"""
Tests for step 32, the findings page.

The committed page must be what a rebuild from the committed results
gives, so a rerun of a step that changes a number, without a rerun of
step 32, fails here. The template must hold no figure of its own, so
every number a reader sees came from a file. And the step must stop, not
write, when a file is missing or from another run, or when a sentence
says in words what the numbers no longer do. Those cases run on a copy
of the committed results with one thing changed.

No data/ needed.

Run with:  .venv/bin/python -m unittest tests.test_findings_page -v
"""

import ast
import html
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "scripts"))

spec = importlib.util.spec_from_file_location("step_32", PROJECT_DIR / "scripts" / "32_build_findings_page.py")
step = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step)

INPUTS = [
    "xchase/chase_cost_by_count.csv", "xchase/chase_plus_league_scale.csv",
    "xchase/chase_cost_leaderboard_by_season.csv", "xchase/xchase_reliability.csv",
    "xchase/chase_value_reliability.csv", "xchase/survivorship.csv", "xchase/offense_next_season.csv",
    "xchase/what_it_adds/what_it_adds.csv",
    "xchase/coaching/leak_backtest_summary.csv", "xchase/coaching/leak_backtest_pairs.csv",
]
REBUILD = "run scripts/32_build_findings_page.py and commit results/xchase/findings/index.html"


def visible(page):
    """What a reader sees or hears: the text, the described charts, the
    title and the description. Not the style sheet, the script or an
    address."""

    page = re.sub(r"<(style|script)>.*?</\1>", " ", page, flags=re.S)
    spoken = re.findall(r'(?:aria-label|data-name|content)="([^"]*)"', re.sub(r'<meta name="(viewport|color-scheme)"[^>]*>', "", page))
    return html.unescape(re.sub(r"<[^>]+>", " ", page) + " " + " ".join(spoken))


class TestTheCommittedPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = step.OUTPUT_FILE.read_text(encoding="utf-8")
        cls.template = step.TEMPLATE_FILE.read_text(encoding="utf-8")

    def test_the_page_is_what_a_rebuild_gives(self):
        self.assertTrue(self.page == step.build(), "the findings page is stale: " + REBUILD)

    def test_the_page_is_the_same_whichever_cpu_code_numpy_runs(self):
        """numpy picks its code by CPU, and its sorts can put equal values in
        either order. On Dec 25, 2026 a GitHub runner without AVX-512 drew two
        2026 hitters with the same chase rate the other way round, and this
        page looked stale there. Each level this CPU has must give the page."""
        try:
            from numpy._core._multiarray_umath import __cpu_features__ as features
        except ImportError:
            self.skipTest("this numpy does not say which CPU code it runs")
        levels = [level for level in ("X86_V2", "X86_V3", "X86_V4") if features.get(level)]
        if len(levels) < 2:
            self.skipTest("numpy has one level of CPU code here")
        env = {k: v for k, v in os.environ.items() if k != "NPY_DISABLE_CPU_FEATURES"}
        for level in levels:
            run = subprocess.run([sys.executable, str(PROJECT_DIR / "scripts" / "32_build_findings_page.py"), "--check"],
                                 env={**env, "NPY_ENABLE_CPU_FEATURES": level}, capture_output=True, text=True,
                                 timeout=300)
            self.assertEqual(run.returncode, 0, f"numpy held to {level}: {(run.stdout + run.stderr)[-400:]}")

    def test_the_template_holds_no_number(self):
        words = visible(step.SLOT.sub(" ", self.template))
        self.assertEqual(re.findall(r"\S*\d\S*", words), [], "a number typed into the template cannot follow the results")

    def test_two_names_a_side_as_the_caption_says(self):
        self.assertIn("the two farthest above it and the two farthest below", re.sub(r"\s+", " ", self.template))
        self.assertEqual(step.NAMED, 2)

    def test_the_page_asks_for_nothing_but_itself(self):
        self.assertEqual(re.findall(r"<(?:link|img|iframe|source|object|embed)\b|<script [^>]*src|@import|url\(|fetch\(", self.page), [])
        for address in re.findall(r'https?://[^"\s<)]+', self.page):
            self.assertRegex(address, r"^https://(github\.com/samuelosullivan6-rgb/ChasePlus|www\.linkedin\.com/in/SamuelOttoSullivan)")

    def test_every_chart_has_both_drawings_a_description_and_a_table(self):
        plots = re.findall(r'<div class="plot" data-name="[^"]+">(.*?)</div>\s*<details>(.*?)</details>', self.page, re.S)
        self.assertEqual(len(plots), 4)
        for drawings, rows in plots:
            self.assertEqual(re.findall(r'<svg class="(\w+)"[^>]* role="img" aria-label="[^"]{40,}"', drawings), ["wide", "narrow"])
            self.assertIn('<th scope="row">', rows)

    def test_the_wording_rules(self):
        words = visible(self.page)
        self.assertNotIn("—", words)
        self.assertEqual(re.findall(r"\b(?:he|him|his|she|her|hers)\b", words, re.I), [])


class TestOnACopy(unittest.TestCase):
    """The committed inputs, copied, with one thing changed."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.results = Path(folder.name) / "results"
        real = step.RESULTS_DIR
        files = [real / name for name in INPUTS]
        files += [p for kind in ("predictions", "scores", "scores_summary") for p in (real / "xchase" / "coaching").glob(f"leak_{kind}_[0-9]*.csv")]
        for path in files:
            target = self.results / path.relative_to(real)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, target)
        self.newest = step.newest_card_season(real)
        # the season whose targets wait to be scored: the newest card page's until a
        # season is under way, whose page exists months before its own frozen file
        self.waiting = max(int(p.stem[-4:]) for p in (real / "xchase" / "coaching").glob("leak_predictions_[0-9]*.csv"))
        self.card_page(self.newest)

    def card_page(self, season):
        page = self.results / "xchase" / "player_cards" / str(season) / "index.html"
        page.parent.mkdir(parents=True)
        page.write_text("a page", encoding="utf-8")

    def change(self, name, edit):
        """edit(table) returns the table to write back."""
        path = self.results / name
        edit(pd.read_csv(path)).to_csv(path, index=False)

    def set_summary(self, value, se=None, **where):
        def edit(data):
            rows = pd.Series(True, index=data.index)
            for key, wanted in where.items():
                rows &= data[key] == wanted
            self.assertEqual(rows.sum(), 1)
            data.loc[rows, "value"] = value
            if se is not None:
                data.loc[rows, "se"] = se
            return data
        self.change("xchase/coaching/leak_backtest_summary.csv", edit)

    def stops(self, *said):
        with self.assertRaises(SystemExit) as caught:
            step.values(self.results)
        for words in said:
            self.assertIn(words, str(caught.exception))

    def test_the_copy_gives_the_same_numbers(self):
        copied, real = step.values(self.results), step.values()
        self.assertEqual((copied.pop("strikes_taken"), bool(real.pop("strikes_taken"))), ("", True))   # not copied
        self.assertEqual(copied, real)

    def test_a_changed_result_changes_the_page(self):
        before = step.values(self.results)
        self.assertNotEqual(before["season_payoff"], step.big((2.6, 0.47)))
        self.set_summary(2.6, pair_kind="season", measure="offense_runs", test="per 10-pt cut beyond expected")
        after = step.values(self.results)
        self.assertTrue(after["season_payoff"].startswith("+2.6"))
        self.assertEqual({k for k in after if after[k] != before[k]}, {"season_payoff", "table_payoff"})

    def test_a_missing_file_stops(self):
        (self.results / "xchase" / "offense_next_season.csv").unlink()
        self.stops("offense_next_season.csv is missing")

    def test_costs_from_another_run_stop(self):
        self.change("xchase/chase_plus_league_scale.csv",
                    lambda d: d.assign(league_cost_per_chase=d["league_cost_per_chase"] * 1.001))
        self.stops("chase_cost_by_count.csv is from another run")

    def test_a_blank_payoff_stops(self):
        self.set_summary(float("nan"), pair_kind="half", measure="offense_runs", test="per 10-pt cut beyond expected")
        self.stops("expected one row with a value")

    def test_reliability_files_that_disagree_stop(self):
        self.change("xchase/xchase_reliability.csv", lambda d: d.assign(xchase_plus_r=d["xchase_plus_r"] + 0.01))
        self.stops("disagree on xChase+")

    def test_a_card_page_newer_than_the_results_stops(self):
        self.card_page(self.newest + 1)
        self.stops(f"the newest card page is {self.newest + 1}")

    def test_words_that_outlive_their_numbers_stop(self):
        more, cut = "group vs as expected: chased more than expected", "group vs as expected: cut more than expected"
        slope = "per 10-pt cut beyond expected"
        season = {"pair_kind": "season", "measure": "offense_runs"}
        half = {"pair_kind": "half", "measure": "offense_runs"}
        season_woba = {"pair_kind": "season", "measure": "woba_runs"}
        cases = [   # each sentence, and changes that leave every claim before it standing
            ("Hitters who chased more than predicted hit worse", [(-0.4, None, {**season, "test": more})]),
            ("Hitters who chased more than predicted hit worse", [(-0.4, None, {**half, "test": more})]),
            ("Cutting more went with better offense within a season", [(0.5, None, {**half, "test": cut})]),
            ("but not from one season to the next", [(1.45, None, {**season, "test": cut})]),
            ("runs of offense from one season to the next", [(0.6, None, {**season, "test": slope})]),
            ("season to season, it is mostly runs not lost",
             [(2.0, 3.0, {**season, "test": cut})]),
            ("By actual results (wOBA) it is weaker", [(2.0, None, {**season_woba, "test": slope})]),
            ("only the half-to-half loss for chasing more clears two standard errors",
             [(-3.0, None, {**season_woba, "test": more})]),
            ("Leaks about halve on their own", [(0.12, None, {"pair_kind": "season", "measure": "leak_excess", "test": "second period mean"})]),
        ]
        path = self.results / "xchase" / "coaching" / "leak_backtest_summary.csv"
        kept = path.read_bytes()
        for sentence, changes in cases:
            with self.subTest(sentence, changes=changes):
                for value, se, where in changes:
                    self.set_summary(value, se=se, **where)
                self.stops(f"the page says {sentence!r}", "Rewrite that sentence")   # this claim, not one inside it
                path.write_bytes(kept)

    def test_each_claim_names_words_the_page_prints(self):
        # a claim() guards a sentence on the page; its label must be that sentence, or part of it
        source = Path(step.__file__).read_text(encoding="utf-8")
        page = html.unescape(re.sub(r"<[^>]+>", " ", step.build(self.results)))
        page = " ".join(page.split()).lower()
        labels = [node.args[1].value for node in ast.walk(ast.parse(source))
                  if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "claim"]
        self.assertGreater(len(labels), 10)
        for label in labels:
            with self.subTest(label):
                self.assertIn(" ".join(label.split()).lower(), page)

    def test_luck_that_repeats_stops(self):
        self.change("xchase/xchase_reliability.csv", lambda d: d.assign(luck_r=0.4))
        self.stops("Luck does not")

    def test_scored_targets_stop(self):
        scores = self.results / "xchase" / "coaching"
        shutil.copy(scores / f"leak_scores_{self.waiting}.csv", scores / f"leak_scores_{self.waiting + 1}.csv")
        self.stops("Its forecasts have not been tested on a new season yet")

    def test_the_frozen_count_is_the_hitters_with_a_prediction(self):
        name = f"xchase/coaching/leak_predictions_{self.waiting}.csv"
        frozen = pd.read_csv(self.results / name)
        column = f"predicted_excess_{self.waiting + 1}"
        self.assertEqual(step.values(self.results)["frozen_hitters"],
                         frozen.loc[frozen[column].notna(), "batter"].nunique())

    def test_the_earlier_seasons_verdicts_are_counted(self):
        name = f"xchase/coaching/leak_scores_summary_{self.waiting}.csv"
        before = step.values(self.results)
        def flip(data):
            rows = data["test"] == "pre-registered: verdict"
            data.loc[rows, "value"] = 1 - data.loc[rows, "value"]
            return data
        self.change(name, flip)
        after = step.values(self.results)
        self.assertEqual(after["retro_seasons"], before["retro_seasons"])
        self.assertEqual(abs(after["retro_passed"] - before["retro_passed"]), 1)
        (self.results / name).unlink()
        self.stops("have a verdict", "rerun step 20")

    def test_strikes_taken_points_to_step_28_only_when_it_is_there(self):
        self.assertEqual(step.values(self.results)["strikes_taken"], "")
        report = self.results / "xchase" / "strike_decisions" / "strike_decisions.md"
        report.parent.mkdir(parents=True)
        report.write_text("a report", encoding="utf-8")
        self.assertIn("results/xchase/strike_decisions/strike_decisions.md", step.values(self.results)["strikes_taken"])

    def test_a_season_scored_out_of_sample_stops(self):
        path = self.results / "xchase" / "coaching" / f"leak_scores_summary_{self.waiting}.csv"
        pd.read_csv(path).assign(out_of_sample="yes").to_csv(path, index=False)
        self.stops("Its forecasts have not been tested on a new season yet")

    def test_what_pricing_adds_coming_from_elsewhere_stops(self):
        self.change("xchase/chase_cost_leaderboard_by_season.csv",
                    lambda d: d.assign(contact_per_600_pa=d["contact_per_600_pa"].sample(frac=1, random_state=1).to_numpy()))
        self.stops("no longer")


class TestThePieces(unittest.TestCase):
    def test_numbers_as_text(self):
        self.assertEqual([step.signed(v) for v in (1.44, -3.01, 0.04, -0.04)], ["+1.4", "−3.0", "0.0", "0.0"])
        self.assertEqual([step.minus(v) for v in (0.494, -0.07, -0.001)], ["0.49", "−0.07", "0.00"])
        self.assertEqual([step.n(v) for v in (10, 10.04, -0.04, 0.26)], ["10", "10", "0", "0.3"])
        self.assertEqual(step.long_date("2026-10-04"), "October 4, 2026")

    def test_a_slot_without_a_value_or_a_value_without_a_slot_stops(self):
        self.assertEqual(step.fill("<p>{{a}} runs</p>", {"a": 3}), "<p>3 runs</p>")
        for values in ({}, {"a": 3, "b": 4}, {"a": float("nan")}):
            with self.assertRaises(SystemExit):
                step.fill("<p>{{a}} runs</p>", values)

    def test_labels_keep_off_each_other_and_inside_the_plot(self):
        wanted = [(50, 50, "First Hitter"), (58, 50, "Second Hitter"), (390, 90, "Third Hitter")]
        placed = step.place_labels(wanted, [(x, y) for x, y, _ in wanted], 400, 200, 13)
        boxes = [p[-1] for p in placed]
        for i, a in enumerate(boxes):
            self.assertTrue(0 <= a[0] and a[2] <= 400 and 0 <= a[1] and a[3] <= 200, a)
            for b in boxes[i + 1:]:
                self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (a, b))

    def test_names_are_escaped(self):
        self.assertIn("O&#x27;Neill", step.hitter_link("Tyler O'Neill", 2026))
        self.assertIn("#salvador_perez", step.hitter_link("Salvador Pérez", 2026))


if __name__ == "__main__":
    unittest.main()
