"""
Unit tests for scripts/coach_notes.py: the tolerances a quoted number is
held to, the 17 notes themselves, the rule that a note's first sentence
names the plan's first line, and what check() stops the build on.

The claims that read pitches (coach_notes.Data loads data/cleaned) are
not run here; step 17 runs them. Everything below needs no data/: the
noted hitters' cards are read from the committed 2026 page.

Run with:  .venv/bin/python -m unittest tests.test_coach_notes -v
"""

import copy
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wording_fixtures as wf  # noqa: E402
from wording_fixtures import leak, one_take  # noqa: E402

import coach_notes as cn  # noqa: E402
import leak_rules as lr  # noqa: E402

w = wf.step17()
NOTED_SEASON = w.NOTED_SEASON


def synthetic_noted():
    """Seventeen cards, one per note, each leading with its note's leak."""
    players = []
    for name, (_, _, start) in cn.NOTED.items():
        p = one_take(leak(*start), name=name)
        p["pa"] = 500
        players.append(p)
    return players


class TestTolerances(unittest.TestCase):

    def test_a_percentage_within_three_quarters_of_a_point(self):
        self.assertEqual(cn.pct(0.4474, 44), (True, "44.7%"))
        self.assertEqual(cn.pct(0.4476, 44), (False, "44.8%"))
        self.assertEqual(cn.pct(0.4326, 44), (True, "43.3%"))

    def test_about_n_runs_within_three_quarters_of_a_run(self):
        self.assertEqual(cn.about(-4.74, -4), (True, "-4.74"))
        self.assertEqual(cn.about(-4.76, -4), (False, "-4.76"))
        self.assertEqual(cn.about(109.4, 109, 0.5), (True, "+109.40"))
        self.assertFalse(cn.about(109.6, 109, 0.5)[0])

    def test_an_xwoba_to_the_third_decimal(self):
        self.assertEqual(cn.xwoba(0.1734, 0.173), (True, "0.1734"))
        self.assertFalse(cn.xwoba(0.1746, 0.173)[0])

    def test_page_pct_rounds_as_the_page_does(self):
        self.assertEqual(cn.page_pct(30 / 48), 63)             # 62.5: half up, not to even
        self.assertEqual(cn.page_pct(0.8095), 81)
        self.assertEqual(cn.page_pct(0.34996), 35)             # stored as 0.35

    def test_holds_returns_a_plain_bool(self):
        ok, shown = cn.holds(pd.Series([True]).all(), "x")
        self.assertIs(ok, True)
        self.assertEqual(shown, "x")


class TestNotes(unittest.TestCase):
    """The 17 notes as written, with no data."""

    def test_seventeen_notes_nine_easiest_eight_biggest(self):
        groups = [group for group, _, _ in cn.NOTED.values()]
        self.assertEqual((len(groups), groups.count("easiest"), groups.count("biggest")), (17, 9, 8))

    def test_every_starting_leak_is_a_cell_the_cards_can_carry(self):
        for name, (_, _, start) in cn.NOTED.items():
            with self.subTest(name=name):
                count_group, pitch_group, region = start
                self.assertIn(count_group, lr.COUNT_GROUPS)
                self.assertIn(pitch_group, w.PITCH_GROUPS)
                self.assertIn(region, w.LEAK_REGION)

    def test_every_first_sentence_names_its_leaks_count_pitch_and_side(self):
        # the plan line's own words for the cell (step 17's), with no hand
        for name, (_, note, start) in cn.NOTED.items():
            with self.subTest(name=name):
                sentence = note.split(". ")[0].lower()
                self.assertIn(cn.COUNT_KEYS[start[0]], sentence)
                self.assertIn(f"{w.PITCH_WORDS[start[1]]} {w.REGION_WORDS[start[2]]}", sentence)

    def test_no_note_prints_a_hyphen_for_a_minus(self):
        for name, (_, note, _) in cn.NOTED.items():
            self.assertIsNone(re.search(r"[(\s]-\d", note), name)       # plan_checks' "ascii minus"

    def test_the_count_and_hand_words_cover_every_label(self):
        self.assertEqual(set(cn.COUNT_KEYS), set(lr.COUNT_GROUPS))
        self.assertEqual(set(cn.HAND_KEYS), {"R", "L"})


class TestFirstSentence(unittest.TestCase):
    """first_sentence_names: the note opens where the plan does, in its words."""

    def names(self, sentence, lk):
        return cn.first_sentence_names(sentence + ". More.", one_take(lk))

    def test_count_pitch_and_side_named(self):
        self.assertEqual(self.names("With two strikes, breaking balls below the zone: the plan's first line", leak()),
                         (True, "two strikes; breaking balls below the zone"))

    def test_a_video_line_is_read_too(self):
        ok, shown = self.names("At 0-1 or 1-1, fastballs above the zone: a video item",
                               leak("even", "fastball", "up", depth_in=2.0))
        self.assertEqual((ok, shown), (True, "0-1 or 1-1; fastballs above the zone"))

    def test_another_count_or_pitch_is_missing(self):
        ok, shown = self.names("When he is ahead, breaking balls below the zone", leak())
        self.assertEqual((ok, shown), (False, "missing: two strikes"))
        ok, shown = self.names("With two strikes, fastballs above the zone", leak())
        self.assertEqual((ok, shown), (False, "missing: breaking balls below the zone"))

    def test_the_lines_hand_must_be_in_the_note_with_mostly(self):
        mostly = leak(hand="R", share_rhp=0.9)
        self.assertTrue(self.names("With two strikes, mostly against right-handers, breaking balls below the "
                                   "zone", mostly)[0])
        self.assertEqual(self.names("With two strikes, breaking balls below the zone", mostly),
                         (False, "missing: right-handers, mostly (the line says the hand threw most, not all, "
                                 "of these)"))
        ok, shown = self.names("With two strikes against right-handers, breaking balls below the zone", mostly)
        self.assertFalse(ok)
        self.assertIn("mostly", shown)

    def test_a_hand_that_threw_them_all_needs_no_mostly(self):
        every = leak(hand="L", share_rhp=0.0)
        self.assertTrue(self.names("With two strikes against left-handers, breaking balls below the zone", every)[0])

    def test_the_note_names_no_hand_when_the_line_names_none(self):
        self.assertEqual(self.names("With two strikes against right-handers, breaking balls below the zone", leak()),
                         (False, "missing: no hand (the line names none)"))


class TestEveryCount(unittest.TestCase):

    def frame(self, gaps):
        rows = [{"count_group": g, "is_chase": chase, "e": 0.5 - gap}
                for g, gap in gaps.items() for chase in (1, 0)]
        return pd.DataFrame(rows)

    def test_above_the_league_in_all_four(self):
        ok, shown = cn.every_count(self.frame({"first": 0.1, "ahead": 0.2, "even": 0.1, "two": 0.3}))
        self.assertIs(ok, True)
        self.assertEqual(shown, "ahead +0.20 even +0.10 first +0.10 two +0.30")

    def test_one_count_below_or_missing_fails(self):
        self.assertFalse(cn.every_count(self.frame({"first": 0.1, "ahead": -0.01, "even": 0.1, "two": 0.3}))[0])
        self.assertFalse(cn.every_count(self.frame({"first": 0.1, "ahead": 0.2, "two": 0.3}))[0])


class TestCheck(unittest.TestCase):
    """check(): what stops the build before and after the data is read."""

    def run_check(self, players, results=None):
        with mock.patch.object(cn, "Data", lambda players: None), \
                mock.patch.object(cn, "claims", lambda data: results or [("Zach Neto", "a claim", True, "ok")]):
            return cn.check(players)

    def test_all_claims_hold(self):
        results = [("Zach Neto", "one", True, "ok"), ("Zach Neto", "two", True, "ok"),
                   ("Jarren Duran", "three", True, "ok")]
        self.assertEqual(self.run_check(synthetic_noted(), results), (3 + 17, 2))

    def test_a_noted_hitter_missing_from_the_cards(self):
        players = [p for p in synthetic_noted() if p["name"] != "Zach Neto"]
        with self.assertRaises(SystemExit) as stop:
            self.run_check(players)
        self.assertIn("Noted hitters missing from the cards: ['Zach Neto']", str(stop.exception))

    def test_the_notes_leak_is_not_on_the_card(self):
        players = synthetic_noted()
        neto = next(p for p in players if p["name"] == "Zach Neto")
        neto["leaks"]["all"][0]["region"] = "away"
        with self.assertRaises(SystemExit) as stop:
            self.run_check(players)
        self.assertIn("Zach Neto: the note's starting leak ('two', 'breaking', 'down') is not among the card's "
                      "leaks", str(stop.exception))

    def test_the_plan_does_not_lead_with_the_notes_leak(self):
        players = [copy.deepcopy(p) for p in synthetic_noted()]
        i = next(i for i, p in enumerate(players) if p["name"] == "Zach Neto")
        players[i] = dict(wf.card([leak("two", "offspeed", "down"), leak(choices=-2.0)], wf.table()),
                          name="Zach Neto")
        with self.assertRaises(SystemExit) as stop:
            self.run_check(players)
        self.assertIn("Zach Neto: the plan's first pitch line is", str(stop.exception))
        self.assertIn("not the note's ('two', 'breaking', 'down')", str(stop.exception))

    def test_a_card_with_no_pitch_line(self):
        players = synthetic_noted()
        neto = next(p for p in players if p["name"] == "Zach Neto")
        neto["plan_items"] = [it for it in neto["plan_items"] if it["kind"] != "pitch"]
        with self.assertRaises(SystemExit) as stop:
            self.run_check(players)
        self.assertIn("Zach Neto: the plan's first pitch line is None", str(stop.exception))

    def test_a_claim_that_no_longer_holds_is_listed_with_what_the_data_says(self):
        results = [("Zach Neto", "up from 184)", False, "190"), ("Zach Neto", "fine", True, "ok")]
        with self.assertRaises(SystemExit) as stop:
            self.run_check(synthetic_noted(), results)
        message = str(stop.exception)
        self.assertIn("1 of 2 claims in the coach's notes no longer hold (scripts/coach_notes.py)", message)
        self.assertIn('Zach Neto: "up from 184)" -> data says 190', message)


@unittest.skipUnless(NOTED_SEASON in wf.page_files(), f"no built {NOTED_SEASON} page")
class TestNotedCardsOnThePage(unittest.TestCase):
    """The 17 notes against the cards the committed page shows."""

    @classmethod
    def setUpClass(cls):
        if NOTED_SEASON in wf.unreadable_pages():      # caught mid-write by a running step 22
            raise AssertionError(f"the {NOTED_SEASON} page cannot be read: {wf.unreadable_pages()[NOTED_SEASON]}")
        cls.players = wf.built_pages()[NOTED_SEASON]
        cls.by_name = {p["name"]: p for p in cls.players}

    def test_the_page_prints_each_note_as_written(self):
        for name, (group, note, start) in cn.NOTED.items():
            with self.subTest(name=name):
                p = self.by_name[name]
                self.assertEqual((p["noted"], p["coach_note"], tuple(p["note_start"])), (group, note, tuple(start)))
        self.assertEqual(sum(1 for p in self.players if p["noted"]), 17)

    def test_each_note_opens_on_its_cards_first_line(self):
        for name, (_, note, _) in cn.NOTED.items():
            with self.subTest(name=name):
                ok, shown = cn.first_sentence_names(note, self.by_name[name])
                self.assertTrue(ok, shown)

    def test_each_note_opens_on_the_first_line_as_step_17_writes_it_now(self):
        # after a change to pitch_line's wording, before the pages are rebuilt
        for name, (_, note, _) in cn.NOTED.items():
            with self.subTest(name=name):
                ok, shown = cn.first_sentence_names(note, wf.regenerate(self.by_name[name]))
                self.assertTrue(ok, shown)

    def test_the_checks_before_the_data_pass(self):
        with mock.patch.object(cn, "Data", lambda players: None), \
                mock.patch.object(cn, "claims", lambda data: []):
            self.assertEqual(cn.check(self.players), (17, 0))


if __name__ == "__main__":
    unittest.main()
