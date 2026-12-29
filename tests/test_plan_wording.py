"""
Unit tests for the plan wording in scripts/17_build_player_cards.py: the
sentences step 17 writes on a card, pinned on synthetic leaks, and the
whole wording written again for every card on the committed pages.

Step 17 is a script and needs the season's data to run, so its wording
functions are loaded without running it (wording_fixtures.step17). The
committed pages carry every card's leaks, count table and target beside
its sentences, so TestBuiltPages can say in about a second, with no
data/, what the ten-minute scripts/22_build_season_pages.py run says:

  test_regenerated_wording_passes_the_checks
      would plan_checks.py stop the build on the wording as it is now?
  test_pages_carry_the_current_wording
      has the wording changed since the pages were built? It fails after
      any change to a sentence, by design, until step 22 has been run:
      its message counts the cards that would change and shows the first.
      So whoever edits a sentence in step 17 edits the pinned string here
      in the same commit, and rebuilds the pages before the tests are
      judged.

The words are pinned sentence by sentence, and so are the numbers that
choose between them: TestThresholds reads the card exactly on each
threshold and the card just off it (wording_fixtures.BOUNDARY_CARDS).

One thing these tests cannot see from the page. Step 17 decides a few
things on unrounded values (a count group at -COSTLY_COUNT_RUNS, a leak
left off at NEXT_MIN_RATIO, the spread line's two limits, is_video's
depth, a tie in plan_order) and the page stores four decimals, so a value
inside 0.00005 of such a limit regenerates differently from the page
straight after a clean build. No card is there today (0 of 1,594, and
none in 150 redraws of every stored number inside its rounding window);
for the count-group limit alone, 96 of the 6,376 stored values are within
0.05 of it, about a 5% chance per six-season rebuild that one lands in
the window. The stale-page message says so when three cards or fewer
differ; the fix then is stored() at the comparison in step 17.

Run with:  .venv/bin/python -m unittest tests.test_plan_wording -v
"""

import sys
import tempfile
import unittest
from itertools import zip_longest
from pathlib import Path
from unittest import mock

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wording_fixtures as wf  # noqa: E402
from wording_fixtures import item, leak, one_take, pitch_items, table, target  # noqa: E402

import coach_notes  # noqa: E402
import plan_checks as pc  # noqa: E402

w = wf.step17()
MINUS = "−"


def words(p):
    """Everything on a card that step 17 writes as words: the plan, the
    target sentence and its parts, the Target column, the start line, the
    leak names, and the web card's lines on the chase rates and the
    strikes."""

    parts, strikes = p.get("target_parts") or {}, p.get("strikes") or {}
    return ([it["text"] for it in p["plan_items"]] + [p["target_text"], p["target_beat"], p["start_with"]]
            + [lk["phrase"] for view in p["leaks"].values() for lk in view]
            + [p.get("chase_note"), strikes.get("line"), p.get("strike_caution"),
               parts.get("headline"), parts.get("plain")] + parts.get("notes", []))


def reads_differently(cards):
    """(season, name, (as the page has it, as step 17 writes it now)) for
    each (season, card) whose wording, written again from its own stored
    numbers, is not what the card carries."""

    changed = []
    for season, p in cards:
        before, after = words(p), words(wf.regenerate(p))
        if before != after:
            changed.append((season, p["name"], next(pair for pair in zip_longest(before, after)
                                                    if pair[0] != pair[1])))
    return changed


FOUR_DECIMAL_EDGE = ("If the pages were just rebuilt, this is a value on a four-decimal edge instead: step 17 "
                     "decided on the unrounded number and the page stores four decimals. The fix is stored() "
                     "at the comparison in step 17, not a rebuild: a rebuild without it writes the same page. "
                     "With it, the card changes, so then rebuild that season's page.")
EDGE_CARDS = 3          # this many cards or fewer reading differently looks like an edge, not a rewording


def stale_message(changed, n_cards):
    """What test_pages_carry_the_current_wording says when cards differ."""

    season, name, (page, now) = changed[0]
    message = (f"{len(changed)} of {n_cards} cards would read differently (seasons "
               f"{sorted({s for s, _, _ in changed})}): the wording has changed since the pages were "
               "built. Run scripts/22_build_season_pages.py before committing.")
    if len(changed) <= EDGE_CARDS:
        message += "\n" + FOUR_DECIMAL_EDGE
    return message + f"\nFirst: {name}, {season}\n  page: {page}\n  now:  {now}"


class TestLoader(unittest.TestCase):

    def test_only_functions_and_constants_are_loaded(self):
        for name in ("plan_items", "pitch_line", "next_line", "keep_line", "target_text", "start_with",
                     "leak_phrase", "PLAN_LINES", "COUNT_PHRASES", "ABS_TARGET_NOTE"):
            self.assertTrue(hasattr(w, name), name)
        for name in ("args", "parser", "df", "board", "players", "SEASON", "COUNTS", "PRED_FILE"):
            self.assertFalse(hasattr(w, name), f"{name}: step 17's script body ran")

    def test_the_wording_reads_nothing_the_loader_lacks(self):
        """The rule for step 17's wording functions (wording_fixtures' docstring)."""
        reached, missing = wf.wording_reads()
        self.assertGreaterEqual(len(reached), 40)
        self.assertEqual(missing, {}, "a wording function reads a name that is not a top-level literal "
                                      "constant, a function, or math / re / textwrap / np")
        skipped = [name for name, _ in w.SKIPPED if name in reached]
        self.assertEqual(skipped, [], "a default argument or decorator of a wording function needs step 17's data")

    def test_a_drawing_function_that_needs_the_data_does_not_stop_the_load(self):
        script = ("import argparse\n"
                  "args = argparse.ArgumentParser().parse_args()\n"
                  "THEMES = {'light': 1}\n"
                  "LIMIT: int = 5\n"
                  "LOADED = len(args.__dict__)\n"
                  "def over(v):\n    return v > LIMIT\n"
                  "def draw(card, theme=args.theme):\n    return theme\n")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "step.py"
            path.write_text(script, encoding="utf-8")
            m = wf.step17(path)
        self.assertTrue(m.over(6))                              # an annotated constant is kept
        self.assertEqual(m.CONSTANTS, {"THEMES", "LIMIT"})      # LOADED is computed: left out
        self.assertFalse(hasattr(m, "args"))
        self.assertEqual([name for name, _ in m.SKIPPED], ["draw"])

    def test_no_constant_the_wording_reads_is_filled_in_by_the_script(self):
        """The loader keeps a constant as step 17 first writes it. TARGETS = {} is filled from the frozen
        predictions by the script's body, which does not run here: a wording function that read it would
        find it empty in these tests and full in step 17."""
        self.assertEqual(wf.wording_reads_filled(), {},
                         "a wording function reads a constant that step 17's body changes after its literal "
                         f"(lines {w.FILLED}): pass the value in as an argument instead")

    def test_a_constant_the_script_fills_in_is_seen(self):
        script = ("import json\n"                               # line 1
                  "TARGETS = {}\n"
                  "NAMES = []\n"
                  "SEEN = {'w'}\n"
                  "TOTAL = 0\n"                                 # 5
                  "LIMIT = 5\n"
                  "LABELS = {'a': 'A'}\n"
                  "KEPT = {'a': 1}\n"
                  "for k in ('x', 'y'):\n"
                  "    TARGETS[k] = {'excess': 0.1}\n"          # 10: stored into, in a loop
                  "    if k == 'y':\n"
                  "        TARGETS[k]['actual'] = 0.2\n"        # 12: and one level down
                  "    NAMES.append(k)\n"                       # 13: a method that changes it
                  "    TOTAL += 1\n"                            # 14: added to
                  "SEEN.update(NAMES)\n"                        # 15
                  "LIMIT = json.loads('7')\n"                   # 16: bound again to a computed value
                  "del LABELS['a']\n"                           # 17
                  "for key, value in KEPT.items():\n"           # read by the body: not a change
                  "    print(KEPT.get(key), LIMIT)\n"
                  "def fill():\n    KEPT['b'] = 2\n"           # inside a function: not the script's body
                  "def target(k):\n    return TARGETS.get(k)\n"
                  "def label(k):\n    return KEPT[k]\n")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "step.py"
            path.write_text(script, encoding="utf-8")
            m = wf.step17(path)
            reads = wf.wording_reads_filled(("target", "label"), path)
        self.assertEqual(m.FILLED, {"TARGETS": [10, 12], "NAMES": [13], "TOTAL": [14], "SEEN": [15],
                                    "LIMIT": [16], "LABELS": [17]})
        self.assertEqual(m.TARGETS, {})                         # the literal is what the loader carries
        self.assertEqual(m.LIMIT, 5)
        self.assertEqual(reads, {"TARGETS": ["target"]})        # label reads KEPT, which nothing fills

    def test_the_two_copies_of_count_pays_agree(self):
        runs = (-2.0, -1.0, -0.06, -0.05, -0.00004, 0.0, 0.00004, 0.05, 1.0, 1.99996, 2.0)
        for choices in runs:
            for contact in runs:
                row = {"choices": choices, "contact": contact}
                self.assertEqual(w.count_pays(row), pc.count_pays(row), row)
        self.assertFalse(w.count_pays({"choices": 0.0, "contact": 0.0}))    # nothing hit has paid for nothing

    def test_plan_checks_rules_are_step_17s(self):
        # step 17 stops on this at build time (after its data has loaded)
        self.assertEqual(pc.RULES, {k: getattr(w, k) for k in pc.RULES})
        self.assertEqual((pc.CLEARLY_OFF_IN, pc.COUNT_PHRASES), (w.CLEARLY_OFF_IN, w.COUNT_PHRASES))

    def test_the_three_copies_of_the_page_rounding_agree(self):
        for pitches in range(12, 61):
            for chases in range(pitches + 1):
                v = chases / pitches
                self.assertEqual(w.page_pct(v), pc.page_whole(v, 100))
                self.assertEqual(w.page_pct(v), coach_notes.page_pct(v))
        for tenth_of_tenth in range(-1200, 1201):
            v = tenth_of_tenth / 100
            self.assertEqual(w.fmt_runs(v), pc.fmt_runs(v))
            self.assertEqual(w.whole_runs(v), pc.whole_runs(v))

    def test_spot_names_agree_with_plan_checks(self):
        for count_group in w.COUNT_GROUPS:
            for pitch_group in w.PITCH_GROUPS:
                for region in w.LEAK_REGION:
                    cell = (count_group, pitch_group, region)
                    self.assertEqual(w.frozen_spots([cell]), pc.spot_name(cell))

    def test_a_plan_line_names_its_count_as_the_coachs_note_must(self):
        # coach_notes.first_sentence_names looks for these words in the line
        for group, words in coach_notes.COUNT_KEYS.items():
            for hand in (None, "R"):
                line = w.pitch_line(leak(group, hand=hand, share_rhp=0.9)).lower()
                self.assertIn(words, line)


class TestPitchLine(unittest.TestCase):

    def test_a_take(self):
        self.assertEqual(w.pitch_line(leak()),
                         "With two strikes, let breaking balls below the zone go. You swung at 60% of them; "
                         "hitters on average swing at 40%. The ones you swung at were typically 7 inches off "
                         "the zone.")

    def test_a_video_item_is_not_a_take(self):
        self.assertEqual(w.pitch_line(leak("even", "fastball", "up", depth_in=3.9)),
                         "At 0-1 or 1-1, fastballs above the zone are one to go over on video with your "
                         "coaches, not a take rule. You swung at 60% of them; hitters on average swing at "
                         "40%. The ones you swung at were typically under 4 inches off the zone, too close "
                         "for a take rule.")

    def test_four_inches_is_a_take(self):
        self.assertFalse(w.is_video(leak(depth_in=4.0)))
        self.assertTrue(w.is_video(leak(depth_in=3.99)))

    def test_small_sample_says_so(self):
        line = w.pitch_line(leak("ahead", "offspeed", "down-away", pitches=19, chases=12))
        self.assertTrue(line.startswith("When you're ahead in the count, let changeups and splitters down "
                                        "and away go."))
        self.assertTrue(line.endswith("Only 19 of these pitches so far, a small sample: go over them on "
                                      "video with your coaches before you make it a rule."))
        self.assertNotIn("small sample", w.pitch_line(leak(pitches=20, chases=12)))

    def test_hand_is_mostly_unless_it_threw_them_all(self):
        self.assertTrue(w.pitch_line(leak("ahead", hand="R", share_rhp=0.85)).startswith(
            "When you're ahead, mostly against right-handers, let breaking balls below the zone go."))
        self.assertTrue(w.pitch_line(leak(hand="L", share_rhp=0.0)).startswith(
            "With two strikes against left-handers, let breaking balls below the zone go."))

    def test_at_the_leagues_rate_it_says_where_the_cost_is(self):
        lk = leak(chases=17, choices=-4.04, excess_counts=["0-2", "1-2"])        # 43% against 40%
        self.assertIn("You swung at these about as often as other hitters do, but more of yours came at "
                      "0-2 and 1-2, and over a season they cost you 4.0 runs.", w.pitch_line(lk))
        lk["excess_counts"] = []
        self.assertIn("more of yours came on the costlier pitches", w.pitch_line(lk))

    def test_rates_are_quoted_from_five_printed_points_apart(self):
        self.assertIn("You swung at 45% of them", w.pitch_line(leak(chases=18)))       # 45 against 40
        self.assertIn("about as often", w.pitch_line(leak(pitches=50, chases=22)))     # 44 against 40

    def test_leak_names(self):
        lk = leak("even", "offspeed", "down-away", hand="R", share_rhp=0.9)
        self.assertEqual(w.leak_phrase(lk), "0-1 or 1-1, mostly vs RHP, changeups / splitters down and away")
        self.assertEqual(w.leak_phrase(leak(hand="L", share_rhp=0.0), short=True),
                         "Two strikes vs LHP, breaking balls below the zone")


class TestOrder(unittest.TestCase):
    """plan_order and plan_pitch_items: which leaks make the plan, in what order."""

    def numbers(self, leaks, start=None):
        return [n for n, _ in w.plan_pitch_items(leaks, start)]

    def test_two_lines_at_most(self):
        self.assertEqual(w.PLAN_LINES, 2)
        self.assertEqual(self.numbers([leak(choices=-3), leak("two", "offspeed", choices=-2),
                                       leak("two", "fastball", "up", choices=-1)]), [1, 2])

    def test_a_take_before_two_strikes_goes_first_on_20_pitches(self):
        early = leak("ahead", pitches=20, chases=13, choices=-1.0)
        self.assertEqual(self.numbers([leak(choices=-3), early]), [2, 1])
        early = leak("ahead", pitches=19, chases=13, choices=-1.0)
        self.assertEqual(self.numbers([leak(choices=-3), early]), [1, 2])

    def test_a_real_gap_goes_ahead_of_the_leagues_rate(self):
        self.assertEqual(self.numbers([leak(**wf.AT_RATE, choices=-4), leak("two", "offspeed", choices=-2)]), [2, 1])

    def test_only_a_leak_clear_of_noise_is_on_the_plan(self):
        noise = leak("even", chases=17, choices=-4)                 # 43% against 40% on 40 pitches
        self.assertEqual(self.numbers([noise, leak(choices=-2)]), [2])
        self.assertEqual(self.numbers([noise]), [])
        self.assertEqual(self.numbers([noise], start=("even", "breaking", "down")), [])
        self.assertEqual(self.numbers([noise, leak(depth_in=2, choices=-2)]), [2])     # a clear video item leads
        self.assertEqual(self.numbers([leak(choices=-0.94)]), [])                       # under a run
        self.assertEqual(self.numbers([leak(choices=-0.96)]), [1])

    def test_a_video_item_never_leads_a_take(self):
        self.assertEqual(self.numbers([leak(depth_in=2, choices=-5), leak("two", "offspeed", choices=-1)]), [2, 1])

    def test_the_notes_leak_leads_the_takes(self):
        leaks = [leak(choices=-3), leak("two", "offspeed", choices=-2), leak("two", "fastball", "up", choices=-1)]
        self.assertEqual(self.numbers(leaks, start=("two", "fastball", "up")), [3, 1])
        video = [leak(choices=-3), leak("two", "fastball", "up", choices=-1, depth_in=2)]
        self.assertEqual(self.numbers(video, start=("two", "fastball", "up")), [1, 2])

    def test_items_carry_step_number_cell_and_video(self):
        first, second = pitch_items(wf.league_rate_leak())
        self.assertEqual((first["step"], first["n"], tuple(first["cell"]), first["video"]),
                         (1, 2, ("two", "offspeed", "down"), False))
        self.assertEqual((second["step"], second["n"]), (2, 1))


class TestOtherLines(unittest.TestCase):

    def kinds_of(self, p):
        return [it["kind"] for it in p["plan_items"]]

    def test_item_order_pitch_next_frame_keep(self):
        p = wf.card([leak(choices=-4.0), leak("ahead", "breaking", "down", 30, 15, 0.30, -2.0, -0.2),
                     leak("even", "offspeed", "down", 30, 15, 0.30, -1.5, -0.2)],
                    table(first=(1.0, 0), ahead=(0.5, 0), even=(0.5, 0), two=(-1.5, 0)))
        self.assertEqual(self.kinds_of(p), ["pitch", "pitch", "next", "frame", "keep"])

    def test_keep_line_forms(self):
        self.assertEqual(item(wf.two_takes(), "keep")["text"],
                         "Keep swinging at strikes. The only changes on this card are the pitches above.")
        self.assertEqual(item(one_take(), "keep")["text"],
                         "Keep swinging at strikes. The only change on this card is the pitch above.")
        self.assertEqual(item(wf.costly_count_left(), "keep")["text"],
                         "Keep swinging at strikes. The changes to start with are the pitches above.")
        self.assertEqual(item(wf.video_only(), "keep")["text"],
                         "Keep swinging at strikes. The pitch above is not a take rule yet: the staff takes "
                         "it to video with you first.")
        mixed = wf.card([leak(), leak("two", "offspeed", depth_in=2.0, choices=-2.0)], table(), goal=None)
        self.assertEqual(item(mixed, "keep")["text"],
                         "Keep swinging at strikes. The only take on this card is the first pitch above; "
                         "the staff takes the second to video with you first.")

    def test_fastball_strength_only_with_no_fastball_leak_on_any_tab(self):
        self.assertTrue(item(one_take(fastball_choices=1.0), "keep")["text"].startswith(
            "Keep swinging at strikes; your fastball decisions are a strength."))
        self.assertNotIn("strength", item(one_take(fastball_choices=0.9), "keep")["text"])
        on_plan = one_take(leak(pitch_group="fastball", region="up"), fastball_choices=2.0)
        self.assertNotIn("strength", item(on_plan, "keep")["text"])
        on_tab = one_take(fastball_choices=2.0,
                          hand_leaks={"L": [leak("even", "fastball", "up", share_rhp=0.0)]})
        self.assertNotIn("strength", item(on_tab, "keep")["text"])

    def test_next_line_take_first_rule(self):
        self.assertEqual(item(wf.three_leaks(), "next")["text"],
                         "Leak 1 (two strikes, breaking balls below the zone) costs more than both lines "
                         "above, but a take before two strikes costs you no strikeouts, so they go first.")

    def test_next_line_league_rate_and_video_and_plain(self):
        third = leak("two", "fastball", "up", choices=-1.5)
        at_rate = wf.card([leak(**wf.AT_RATE, choices=-4.0), leak(**wf.SECOND), third], table())
        self.assertEqual(item(at_rate, "next")["text"],
                         "Leak 1 (two strikes, breaking balls below the zone) costs more than both lines "
                         "above, but you swing at those about as often as other hitters do, and the lines "
                         "above are where you chase more than they do.")
        video = wf.card([leak(depth_in=2.0, choices=-4.0), leak(**wf.SECOND), third], table())
        self.assertEqual(item(video, "next")["text"],
                         "Leak 1 (two strikes, breaking balls below the zone) costs more than both lines "
                         "above, but the ones you swung at were typically under 4 inches off the zone: one to "
                         "go over on video with your coaches.")
        noted = wf.card([leak(choices=-4.0), leak(**wf.SECOND), third], table(),
                        note_start=("two", "fastball", "up"))
        self.assertEqual([it["n"] for it in pitch_items(noted)], [3, 1])
        self.assertEqual(item(noted, "next")["text"],
                         "Leak 2 (two strikes, changeups / splitters below the zone) costs more than line 1 "
                         "and comes next, after the line the analyst's note starts with.")

    def test_next_line_when_one_line_of_the_two_is_the_reason(self):
        big = "Leak 1 (two strikes, breaking balls below the zone) costs more than both lines above, but "
        # line 1 is the real gap; line 2, an early take, is chased at the league's rate like leak 1
        p = wf.card([leak(**wf.AT_RATE, choices=-4.0), leak("ahead", **wf.AT_RATE, choices=-3.0),
                     leak("two", "offspeed", choices=-1.0)], table())
        self.assertEqual([it["n"] for it in pitch_items(p)], [3, 2])
        self.assertEqual(item(p, "next")["text"],
                         big + "you swing at those about as often as other hitters do, and line 1 is where "
                               "you chase more than they do.")
        # line 2 is the take before two strikes; line 1 is a real gap with two strikes
        p = wf.card([leak(**wf.AT_RATE, choices=-4.0), leak("two", "offspeed", choices=-2.0),
                     leak("ahead", **wf.AT_RATE, choices=-1.5)], table())
        self.assertEqual([it["n"] for it in pitch_items(p)], [2, 3])
        self.assertEqual(item(p, "next")["text"],
                         big + "a take before two strikes costs you no strikeouts, so line 2 goes first.")

    def test_next_line_names_the_bigger_leaks_that_could_be_noise(self):
        p = wf.one_clear()
        self.assertEqual([it["n"] for it in pitch_items(p)], [3])
        self.assertEqual(item(p, "next")["text"],
                         "Leak 1 (two strikes, breaking balls below the zone) costs more than line 1, but one "
                         "season's chance could explain it, so it is one to watch. Leak 2 (ahead in the count, "
                         "breaking balls below the zone) costs more too, and chance could explain it as well.")
        # a costly count that holds only a smaller leak inside the noise
        p = wf.card([leak(), leak("even", chases=17, choices=-1.2)], table(even=(-1.5, 0)))
        self.assertEqual(item(p, "next")["text"],
                         "Your choices also cost about 2 runs a season at 0-1 or 1-1, where leak 2 could be noise.")

    def test_a_card_whose_every_leak_could_be_noise(self):
        p = wf.all_noise()
        self.assertEqual(self.kinds_of(p), ["noise", "frame"])
        self.assertEqual(p["plan"],
                         ["No spot stands clear of noise on this card. One season's chance could explain each of "
                          "the 2 leaks listed below, so they are ones to watch, not changes to make.",
                          "Your chase choices cost 5 runs a season, the most with two strikes; the count table "
                          "shows where."])
        self.assertEqual(p["start_with"], w.NOTHING_CLEAR)
        one = wf.all_noise(leak(chases=17), rows=table(first=(1.0, 0), ahead=(0.5, 0), even=(0.2, 0), two=(0.3, 0)))
        self.assertEqual(one["plan"],
                         ["No spot stands clear of noise on this card. One season's chance could explain the leak "
                          "listed below, so it is one to watch, not a change to make.",
                          "Your chase choices are better than average (+2.0 runs a season), and no count costs "
                          "you a full run."])
        # a leak past chance that cost under a run is called small, not noise
        small = leak(choices=-0.8)
        self.assertEqual([w.leak_tag(lk) for lk in (small, leak(), leak(chases=17))], ["under a run", "", "could be noise"])
        for leaks_, says in (([small], "On the leak listed below you do chase more than chance usually explains, but it "
                              "costs you under a run a season, so it is one to watch, not the place to start."),
                             ([leak(chases=17), leak("even", choices=-0.8)], "On leak 2 you do chase more than chance "
                              "usually explains, but it costs you under a run a season. One season's chance could "
                              "explain the other. They are ones to watch, not changes to make."),
                             ([small, leak("even", choices=-0.8)], "On leaks 1 and 2 you do chase more than chance "
                              "usually explains, but each costs you under a run a season. They are ones to watch, "
                              "not changes to make.")):
            q = wf.all_noise(*leaks_)
            self.assertEqual(q["plan"][0], f"{w.NOTHING_BIG} on this card. {says}")
            self.assertEqual(q["start_with"], w.NOTHING_BIG)
            self.assertEqual(pc.problems(q), [])
        contact = wf.all_noise(contact_led=True, whiff=0.50, rows=table(two=(-3.5, -4.0), total=(-4.5, -5.0)))
        self.assertEqual(self.kinds_of(contact)[:2], ["noise", "contact"])

    def test_next_line_with_a_second_leak_left_off(self):
        # four leaks (the leak rule lists three; the function takes any number): leak 1 is
        # named as the bigger one, and leak 4 as what the costly 0-1 / 1-1 count holds
        p = wf.card([leak(choices=-4.0), leak("ahead", "breaking", "down", 30, 15, 0.30, -2.0, -0.2),
                     leak("first", "offspeed", "down", 30, 15, 0.30, -1.5, -0.2),
                     leak("even", "fastball", "up", 30, 15, 0.30, -1.0, -0.2)],
                    table(first=(-2.0, 0), ahead=(-2.5, -0.2), even=(-1.5, -0.2), two=(-4.5, -0.5)))
        self.assertEqual([it["n"] for it in pitch_items(p)], [2, 3])
        self.assertEqual(item(p, "next")["text"],
                         "Leak 1 (two strikes, breaking balls below the zone) costs more than both lines "
                         "above, but a take before two strikes costs you no strikeouts, so they go first. "
                         "Your choices also cost about 2 runs a season at 0-1 or 1-1, where leak 4 is next "
                         "after these.")
        self.assertEqual(pc.problems(p), [])

    def test_next_line_names_a_costly_count_with_no_line(self):
        self.assertEqual(item(wf.costly_count_left(), "next")["text"],
                         "Your choices also cost about 2 runs a season at 0-1 or 1-1, spread over many "
                         "pitches rather than one take.")
        paid = wf.card([leak(), leak(**wf.SECOND)], table(even=(-1.5, 2.0)))
        self.assertEqual(item(paid, "next")["text"],
                         "At 0-1 or 1-1 your choices cost about 2 runs a season, but what you hit on those "
                         "chases pays for them.")

    def test_framing_line_for_a_good_chooser(self):
        self.assertEqual(item(wf.good_chooser(), "frame")["text"],
                         "Overall your chase choices are better than average (+2.7 runs a season): the pitch "
                         "above is one spot to tighten, not a new approach.")

    def test_framing_line_for_a_zero_header(self):
        self.assertEqual(item(wf.zero_header(), "frame")["text"],
                         "Overall your chase choices cost you 7 runs a season, but on far-off pitches as a "
                         "whole they cost you nothing net (the 0.0 under Where the runs go): the pitches above are "
                         "among the spots that cost the most.")

    def test_spread_line_when_the_plan_covers_under_a_quarter(self):
        p = one_take(leak(choices=-1.0, contact=-0.1),
                     rows=table(first=(-1.2, 0), ahead=(-1.4, 0), even=(-1.6, 0), two=(-1.8, 0)))
        self.assertEqual(item(p, "frame")["text"],
                         "Your chase choices cost 6 runs a season, across every count; the pitch above is "
                         "its biggest single piece, and the rest is spread thin.")
        self.assertEqual(self.kinds_of(p), ["pitch", "frame", "keep"])       # the spread line names the counts

    def test_spread_line_forms_no_built_page_carries(self):
        # under a run in every count, over four in all; and a spread loss under a 0.0 header
        thin = table(first=(-0.94, 0), ahead=(-0.94, 0), even=(-0.94, 0), two=(-0.94, 0), total=(-4.0, 0))
        p = one_take(leak(choices=-0.96, contact=-0.1), rows=thin)
        self.assertEqual(item(p, "frame")["text"],
                         "Your chase choices cost 4 runs a season, spread thin across the counts; the pitch "
                         "above is its biggest single piece, and the rest is spread thin.")
        self.assertEqual(pc.problems(p), [])
        p = one_take(leak(choices=-0.96, contact=-0.1), rows=thin, runs_at_stake=0.0)
        self.assertTrue(item(p, "frame")["text"].endswith(
            "and the rest is spread thin. On far-off pitches as a whole they cost you nothing net (the 0.0 "
            "under Where the runs go)."))
        self.assertEqual(pc.problems(p), [])

    def test_no_leak_and_a_spread_loss(self):
        (it,) = wf.card([], table(first=(-1.2, 0), ahead=(-0.4, 0), even=(-0.4, 0), two=(-1.8, 0)))["plan_items"]
        self.assertEqual((it["kind"], it["text"]),
                         ("frame", "No single pitch here is a clear take. Your chase choices cost 4 runs a "
                                   "season, the most on the first pitch and with two strikes; the count table "
                                   "shows where. Start with two strikes, where it costs the most."))

    def test_strength_clause_levels(self):
        rows = {r["group"]: r for r in table(two=(1.0, 0))}
        self.assertEqual(w.strength_clause(rows, leak()),
                         "In this count your choices are a plus overall (+1.0 runs in the count table); this "
                         "pitch is where they give some back.")
        rows["two"]["choices"] = 0.0
        self.assertIn("come out about even (0.0 runs", w.strength_clause(rows, leak()))
        rows["two"]["choices"] = -0.1
        self.assertIsNone(w.strength_clause(rows, leak()))

    def test_contact_reason_follows_the_miss_rates_as_they_print(self):
        cost = "over a season your chases cost you 5 runs more than an average hitter's would"
        self.assertEqual(w.contact_why({"whiff": 0.50, "whiff_league": 0.45, "contact": -5.0}),
                         "you miss on 50% of your chases, against 45% for other hitters on the same pitches")
        self.assertEqual(w.contact_why({"whiff": 0.40, "whiff_league": 0.45, "contact": -5.0}),
                         "you miss less often than other hitters (40% of your chases against 45%), but what "
                         f"you hit on a chase does little ({cost})")
        self.assertEqual(w.contact_why({"whiff": 0.44, "whiff_league": 0.40, "contact": -5.0}),
                         "you miss about as often as other hitters do, but what you hit on a chase goes "
                         f"nowhere ({cost})")

    def test_contact_reason_is_folded_into_the_first_take(self):
        p = wf.contact_card()
        self.assertEqual(self.kinds_of(p), ["pitch", "keep"])
        self.assertTrue(pitch_items(p)[0]["text"].endswith(
            "You miss on 50% of your chases, against 35% for other hitters on the same pitches: contact is "
            "your bigger cost, so this one is a take even when you could reach it."))

    def test_contact_line_leads_only_a_plan_with_no_take(self):
        p = wf.contact_no_take()
        self.assertEqual(self.kinds_of(p), ["contact", "pitch", "keep"])
        self.assertEqual(p["plan_items"][0]["text"],
                         "Your bigger issue is contact: you miss on 50% of your chases, against 35% for other "
                         "hitters on the same pitches. So a pitch that is clearly off is a take even when you "
                         "could reach it.")

    def test_fallback_forms(self):
        def only(rows):
            (it,) = wf.card([], rows)["plan_items"]
            return it["kind"], it["text"]

        self.assertEqual(only(table(first=(0.5, 0), ahead=(0.5, 0), even=(0.3, 0), two=(0.2, 0))),
                         ("fallback", "Nothing stands out: your chase choices are better than average (+1.5 "
                                      "runs a season), and no count costs you a full run."))
        self.assertEqual(only(table(first=(0.1, 0), ahead=(0.1, 0), even=(0.1, 0), two=(-0.9, 0))),
                         ("fallback", "Nothing stands out. No count costs you a full run, and your chase "
                                      f"choices are about league average overall ({MINUS}0.6 runs a season)."))
        self.assertEqual(only(table(first=(-0.2, 0), ahead=(-0.2, 0), even=(-0.2, 0), two=(-1.4, -0.5))),
                         ("fallback", "No single pitch stands out. Your chase choices cost you 2 runs a "
                                      "season, spread across many pitches; the most, about 1 run, with two "
                                      "strikes."))
        self.assertEqual(wf.fallback_average()["plan_items"][0]["text"],
                         f"No single pitch stands out. Your chase choices are about average overall ({MINUS}0.4 "
                         "runs a season); you give back about 1 run a season with two strikes.")

    def test_nothing_to_change_quotes_the_counts_own_runs(self):
        (it,) = wf.nothing_to_change()["plan_items"]
        self.assertEqual(it["text"],
                         "Nothing to change. You chase more than most hitters with two strikes (30% against "
                         "28%), but those swings have paid: 3 runs more than an average hitter's chases "
                         "there, more than the extra swings cost.")
        # a hitter who chases no more than most there: the cost, not the rates
        p = wf.card([], table(two=(-2.0, 3.0), chase=0.25))
        self.assertEqual(p["plan_items"][0]["text"],
                         "Nothing to change. Your chase choices cost 2 runs a season with two strikes, but "
                         "those swings have paid: 3 runs more than an average hitter's chases there, more "
                         "than the extra swings cost.")
        self.assertEqual(pc.problems(p), [])

    def test_start_line(self):
        self.assertEqual(wf.two_takes()["start_with"],
                         "With two strikes, let breaking balls below the zone go (60% vs 40%, 40 pitches, "
                         f"{MINUS}3.0 runs)")
        # 9 of 15 against 40%, and 17 of 40 against 40%: chance does that, so no spot is named
        self.assertEqual(one_take(leak(pitches=15, chases=9))["start_with"], w.NOTHING_CLEAR)
        self.assertEqual(one_take(leak(chases=17, choices=-4.0))["start_with"], w.NOTHING_CLEAR)
        self.assertEqual(one_take(leak(pitches=4000, chases=1760, choices=-4.0))["start_with"],
                         "With two strikes, let breaking balls below the zone go (about as often as other "
                         f"hitters, 4000 pitches, {MINUS}4.0 runs)")
        self.assertEqual(wf.video_only()["start_with"],
                         "With two strikes, breaking balls below the zone are one to go over on video with "
                         f"your coaches, not a take rule (60% vs 40%, 40 pitches, {MINUS}3.0 runs)")
        # a leak inside the noise is passed over for one that is not
        p = wf.card([leak(), leak("even", "offspeed", "down", 25, 13, 0.40, -2.0, -0.2)], table(even=(-2.5, 0)))
        self.assertEqual([it["n"] for it in pitch_items(p)], [1])
        self.assertTrue(p["start_with"].startswith("With two strikes, let breaking balls"))
        self.assertEqual(wf.nothing_to_change()["start_with"], "")


class TestHandCounts(unittest.TestCase):
    """hand_counts: a plan line's pitches from one pitcher hand."""

    def pitches(self):
        rows = [("two", "breaking", "down", 1, 0.40, -0.10), ("two", "breaking", "down", 0, 0.30, 0.00),
                ("two", "breaking", "down", 1, 0.50, -0.20), ("two", "breaking", "away", 1, 0.90, -1.00),
                ("two", "offspeed", "down", 1, 0.90, -1.00), ("even", "breaking", "down", 1, 0.90, -1.00)]
        return pd.DataFrame(rows, columns=["count_group", "pitch_group", "region", "is_chase", "e_match",
                                           "choices"])

    def test_only_the_lines_cell_is_counted(self):
        got = w.hand_counts(self.pitches(), ("two", "breaking", "down"), 2.0)
        self.assertEqual((got["pitches"], got["chases"]), (3, 2))
        self.assertAlmostEqual(got["rate"], 2 / 3)
        self.assertAlmostEqual(got["league"], 0.40)
        self.assertAlmostEqual(got["choices"], -0.60)           # the cell's -0.30, scaled

    def test_no_pitch_from_that_hand(self):
        got = w.hand_counts(self.pitches(), ("first", "fastball", "up"), 2.0)
        self.assertEqual(got, {"pitches": 0, "chases": 0, "rate": None, "league": None, "choices": 0.0})


class TestThresholds(unittest.TestCase):
    """The numbers that choose between two sentences, read from both sides:
    the card exactly on each threshold and the card just off it
    (wording_fixtures.BOUNDARY_CARDS). plan_checks.py has to accept every
    one of them too (test_plan_checks.TestCleanCards)."""

    def frame(self, p):
        return item(p, "frame")["text"]

    def only(self, p):
        (it,) = p["plan_items"]
        return it["kind"], it["text"]

    def kinds_of(self, p):
        return [it["kind"] for it in p["plan_items"]]

    def test_each_threshold_changes_what_the_card_says(self):
        for build, edges in wf.BOUNDARY_CARDS.items():
            for on, off in edges:
                with self.subTest(card=build.__name__, on=on, off=off):
                    self.assertNotEqual(words(build(on)), words(build(off)))

    def test_better_than_average_from_a_run_up(self):
        self.assertEqual(self.frame(wf.overall(1.0)),
                         "Overall your chase choices are better than average (+1.0 runs a season): the pitch "
                         "above is one spot to tighten, not a new approach.")
        self.assertEqual(self.frame(wf.overall(0.9)),
                         "Overall your chase choices are about average (+0.9 runs a season): the pitch above "
                         "is one spot to tighten, not a new approach.")

    def test_no_framing_line_at_exactly_nothing(self):
        self.assertEqual(self.kinds_of(wf.overall(0.0)), ["pitch", "keep"])
        self.assertEqual(self.frame(wf.overall(0.1)),
                         "Overall your chase choices are about average (+0.1 runs a season): the pitch above "
                         "is one spot to tighten, not a new approach.")

    def test_under_a_zero_header_a_loss_is_a_cost_from_a_run(self):
        self.assertEqual(self.frame(wf.zero_header_overall(-1.0)),
                         "Overall your chase choices cost you 1 run a season, but on far-off pitches as a "
                         "whole they cost you nothing net (the 0.0 under Where the runs go): the pitches above are "
                         "among the spots that cost the most.")
        self.assertEqual(self.frame(wf.zero_header_overall(-0.9)),
                         f"Overall your chase choices are about average ({MINUS}0.9 runs a season), and on "
                         "far-off pitches as a whole they cost you nothing net (the 0.0 under Where the runs go): the "
                         "pitch above is one spot to tighten, not a new approach.")

    def test_fallback_levels_with_no_costly_count(self):
        better = ("fallback", "Nothing stands out: your chase choices are better than average (+1.0 runs a "
                              "season), and no count costs you a full run.")
        or_better = ("fallback", "Nothing stands out. No count costs you a full run, and your chase choices "
                                 "are about league average or better.")
        self.assertEqual(self.only(wf.no_leak(1.0)), better)
        self.assertEqual(self.only(wf.no_leak(0.9)), or_better)
        self.assertEqual(self.only(wf.no_leak(0.0)), or_better)
        self.assertEqual(self.only(wf.no_leak(-0.1)),
                         ("fallback", "Nothing stands out. No count costs you a full run, and your chase "
                                      f"choices are about league average overall ({MINUS}0.1 runs a season)."))

    def test_fallback_levels_with_a_costly_count(self):
        gives_back = "you give back about 1 run a season with two strikes."
        self.assertEqual(self.only(wf.no_leak_costly_count(-1.0)),
                         ("fallback", "No single pitch stands out. Your chase choices cost you 1 run a season, "
                                      "spread across many pitches; the most, about 1 run, with two strikes."))
        self.assertEqual(self.only(wf.no_leak_costly_count(-0.9)),
                         ("fallback", "No single pitch stands out. Your chase choices are about average "
                                      f"overall ({MINUS}0.9 runs a season); {gives_back}"))
        self.assertEqual(self.only(wf.no_leak_costly_count(1.0)),
                         ("fallback", "No single pitch stands out. Your chase choices are better than average "
                                      f"overall (+1.0 runs a season); {gives_back}"))
        self.assertEqual(self.only(wf.no_leak_costly_count(0.9)),
                         ("fallback", "No single pitch stands out. Your chase choices are about average "
                                      f"overall (+0.9 runs a season); {gives_back}"))

    PAID = ("fallback", "Nothing to change. You chase more than most hitters with two strikes (30% against "
                        "28%), but those swings have paid: 2 runs more than an average hitter's chases there, "
                        "more than the extra swings cost.")
    NOT_PAID = ("fallback", "No single pitch stands out. Your chase choices cost you 2 runs a season, spread "
                            "across many pitches; the most, about 2 runs, with two strikes.")

    def test_a_count_has_paid_when_its_contact_covers_its_cost_exactly(self):
        self.assertEqual(self.only(wf.two_strikes_paid(2.0)), self.PAID)
        self.assertEqual(self.only(wf.two_strikes_paid(1.99)), self.NOT_PAID)

    def test_nothing_has_paid_when_the_seasons_contact_is_exactly_nothing(self):
        self.assertEqual(self.only(wf.two_strikes_paid_season_contact(0.0)), self.NOT_PAID)
        self.assertEqual(self.only(wf.two_strikes_paid_season_contact(0.1)), self.PAID)

    def test_chases_more_from_a_point_over_the_league(self):
        paid = ("but those swings have paid: 3 runs more than an average hitter's chases there, more than "
                "the extra swings cost.")
        self.assertEqual(0.26, 0.25 + 0.01)                      # the league's 25% and exactly a point
        self.assertEqual(self.only(wf.chases_a_point_more(0.26)),
                         ("fallback", "Nothing to change. You chase more than most hitters with two strikes "
                                      f"(26% against 25%), {paid}"))
        self.assertEqual(self.only(wf.chases_a_point_more(0.2599)),
                         ("fallback", "Nothing to change. Your chase choices cost 2 runs a season with two "
                                      f"strikes, {paid}"))

    def test_the_spread_line_from_a_loss_of_three_runs(self):
        # two strikes costs exactly a run, so it is named among "the most" (and as a costly count)
        self.assertEqual(self.only(wf.spread_loss(3.0)),
                         ("frame", "No single pitch here is a clear take. Your chase choices cost 3 runs a "
                                   "season, the most on the first pitch and with two strikes; the count table "
                                   "shows where. Start on the first pitch, where it costs the most."))
        self.assertEqual(self.only(wf.spread_loss(2.99)),
                         ("fallback", "No single pitch stands out. Your chase choices cost you 3 runs a "
                                      "season, spread across many pitches; the most, about 2 runs, on the "
                                      "first pitch and with two strikes."))

    def test_the_spread_line_when_the_take_covers_under_a_quarter(self):
        self.assertEqual(self.kinds_of(wf.spread_share(-1.0)), ["pitch", "keep"])       # 1.0 of 4.0
        self.assertEqual(self.kinds_of(wf.spread_share(-0.99)), ["pitch", "frame", "keep"])
        self.assertEqual(self.frame(wf.spread_share(-0.99)),
                         "Your chase choices cost 4 runs a season, the most with two strikes; the pitch above "
                         "is its biggest single piece, and the rest is spread thin.")

    def test_a_count_is_costly_from_exactly_a_run(self):
        p = wf.costly_count_left(-1.0)
        self.assertEqual(item(p, "next")["text"],
                         "Your choices also cost about 1 run a season at 0-1 or 1-1, spread over many pitches "
                         "rather than one take.")
        self.assertTrue(item(p, "keep")["text"].endswith("The changes to start with are the pitches above."))
        p = wf.costly_count_left(-0.99)
        self.assertEqual(self.kinds_of(p), ["pitch", "pitch", "keep"])
        self.assertTrue(item(p, "keep")["text"].endswith("The only changes on this card are the pitches above."))

    NAMED = ("Leak 1 (two strikes, breaking balls below the zone) costs more than line 2, but a take before "
             "two strikes costs you no strikeouts, so they go first.")
    IN_ITS_COUNT = ("Your choices also cost about 3 runs a season with two strikes, where leak 1 is next after "
                    "these.")

    def test_a_leak_left_off_is_named_from_20_pitches(self):
        self.assertEqual([it["n"] for it in pitch_items(wf.left_off())], [2, 3])
        self.assertEqual(item(wf.left_off_on(20), "next")["text"], self.NAMED)
        self.assertEqual(item(wf.left_off_on(19), "next")["text"], self.IN_ITS_COUNT)

    def test_a_leak_left_off_is_named_from_exactly_the_ratio(self):
        self.assertEqual(-2.5, w.NEXT_MIN_RATIO * -2.0)          # leak 1 against leak 3, the smaller plan line
        self.assertEqual(item(wf.left_off_costing(-2.5), "next")["text"], self.NAMED)
        self.assertEqual(item(wf.left_off_costing(-2.49), "next")["text"], self.IN_ITS_COUNT)

    def test_a_leak_left_off_costs_more_only_than_a_line_it_out_costs(self):
        # leak 2 (line 1) costs exactly what leak 1 does: "line 2", not "both lines above"
        p = wf.left_off()
        self.assertEqual([lk["choices"] for lk in p["leaks"]["all"]], [-2.5, -2.5, -2.0])
        self.assertIn("costs more than line 2,", item(p, "next")["text"])

    def test_contact_not_choices_from_exactly_no_loss(self):
        self.assertTrue(wf.contact_no_take_overall(0.0)["plan_items"][0]["text"].startswith(
            "Your issue is contact, not choices: you miss on 50% of your chases"))
        self.assertTrue(wf.contact_no_take_overall(-0.01)["plan_items"][0]["text"].startswith(
            "Your bigger issue is contact: you miss on 50% of your chases"))

    def test_a_count_pays_when_its_contact_covers_its_choices_exactly(self):
        self.assertTrue(pitch_items(wf.count_contact(2.0))[0]["text"].endswith(
            f"In this count your chases pay for themselves overall (contact +2.0 against choices {MINUS}2.0 in "
            "the count table); this pitch is where they don't: you get back about 1 of the 2 runs it costs."))
        self.assertTrue(pitch_items(wf.count_contact(1.99))[0]["text"].endswith(
            "The ones you swung at were typically 7 inches off the zone."))

    def test_a_count_is_a_plus_from_a_run_and_about_even_down_to_nothing(self):
        why = "runs in the count table); this pitch is where they give some back."
        self.assertTrue(pitch_items(wf.count_choices(1.0))[0]["text"].endswith(
            f"In this count your choices are a plus overall (+1.0 {why}"))
        self.assertTrue(pitch_items(wf.count_choices(0.9))[0]["text"].endswith(
            f"In this count your choices come out about even (+0.9 {why}"))
        zero = pitch_items(wf.count_choices(0.0))[0]["text"]
        self.assertTrue(zero.endswith(f"In this count your choices come out about even (0.0 {why}"))
        self.assertNotIn("pay for themselves", zero)             # a 0.0 is not a loss to pay for
        loss = pitch_items(wf.count_choices(-0.1))[0]["text"]
        self.assertNotIn("In this count your choices", loss)
        self.assertIn(f"In this count your chases pay for themselves overall (contact +0.1 against choices "
                      f"{MINUS}0.1 in the count table)", loss)

    def test_four_inches_is_a_take_with_a_number_to_beat(self):
        p = wf.depth(4.0)
        self.assertIn("let breaking balls below the zone go.", pitch_items(p)[0]["text"])
        self.assertIn("typically 4 inches off the zone.", pitch_items(p)[0]["text"])
        self.assertEqual(p["target_beat"], "about 10 (was 20)")
        self.assertTrue(p["start_with"].endswith("(60% vs 40%, 40 pitches, \u22123.0 runs)"))
        p = wf.depth(3.99)
        self.assertTrue(pitch_items(p)[0]["video"])
        self.assertEqual(p["target_beat"], "video only")
        self.assertTrue(p["start_with"].endswith("(60% vs 40%, 40 pitches, \u22123.0 runs)"))

    def test_a_printed_gap_of_five_is_a_real_gap(self):
        p = wf.rate_gap(5)
        self.assertEqual([it["n"] for it in pitch_items(p)], [1, 2])     # both real gaps: by their runs
        self.assertIn("You swung at 45% of them; hitters on average swing at 40%.", pitch_items(p)[0]["text"])
        p = wf.rate_gap(4)
        self.assertEqual([it["n"] for it in pitch_items(p)], [2, 1])     # the real gap first
        self.assertIn("You swung at these about as often as other hitters do", pitch_items(p)[1]["text"])

    def test_a_leak_is_clear_from_two_standard_errors_and_one_run(self):
        # 100 pitches at the league's 50%: a standard error is 5 chases
        self.assertTrue(w.is_clear(leak(pitches=100, chases=60, league=0.5, choices=-1.0)))
        self.assertFalse(w.is_clear(leak(pitches=100, chases=59, league=0.5, choices=-1.0)))
        self.assertTrue(w.is_clear(leak(pitches=100, chases=60, league=0.5, choices=-0.96)))    # prints 1.0
        self.assertFalse(w.is_clear(leak(pitches=100, chases=60, league=0.5, choices=-0.94)))

    def test_the_rank_range_counts_every_hitters_error(self):
        self.assertEqual(w.rank_range([140, 120, 100, 80, 60], [0.01] * 5, 2), [3, 3])
        low, high = w.rank_range([140, 120, 100, 80, 60], [15.0] * 5, 2)
        self.assertEqual((low, high), (2, 4))
        self.assertEqual(low + high, 6)                      # the middle hitter's range is symmetric

    def test_the_miss_rate_is_quoted_from_five_points_either_way(self):
        def clause(points):
            return pitch_items(wf.miss_gap(points))[0]["text"].split("off the zone. ")[1].split(":")[0]

        cost = "(over a season your chases cost you 5 runs more than an average hitter's would)"
        about = f"You miss about as often as other hitters do, but what you hit on a chase goes nowhere {cost}"
        self.assertEqual(clause(5), "You miss on 40% of your chases, against 35% for other hitters on the "
                                    "same pitches")
        self.assertEqual(clause(4), about)
        self.assertEqual(clause(-4), about)
        self.assertEqual(clause(-5), "You miss less often than other hitters (30% of your chases against "
                                     f"35%), but what you hit on a chase does little {cost}")

    def test_an_early_take_leads_from_20_pitches_and_is_a_small_sample_under(self):
        p = wf.early_take_on(20)
        self.assertEqual([it["n"] for it in pitch_items(p)], [2, 1])
        self.assertNotIn("small sample", pitch_items(p)[0]["text"])
        p = wf.early_take_on(19)
        self.assertEqual([it["n"] for it in pitch_items(p)], [1, 2])
        self.assertIn("Only 19 of these pitches so far, a small sample", pitch_items(p)[1]["text"])

    def test_a_result_is_outside_the_usual_miss_past_nine_points(self):
        self.assertTrue(wf.retrospective_at(0.179)["target_text"].endswith(
            "You were at 18, inside the usual miss of about 9."))
        self.assertTrue(wf.retrospective_at(0.181)["target_text"].endswith(
            "You were at 18, over it by more than the usual miss of about 9."))

    def test_a_forecast_of_exactly_two_points_either_side_of_the_league(self):
        self.assertIn("with no change should be about at it in 2027.", wf.no_target_forecast(-0.02)["target_text"])
        self.assertIn("with no change should be at or under it in 2027.",
                      wf.no_target_forecast(-0.03)["target_text"])
        self.assertEqual(wf.no_target_forecast(0.02)["target_beat"], "about average")
        self.assertEqual(wf.no_target_forecast(0.03)["target_beat"], "about 3 (was 19)")
        self.assertIn("should be about at it in 2027.", wf.frozen_no_target_forecast(-0.02)["target_text"])
        self.assertIn("should be at or under it in 2027.", wf.frozen_no_target_forecast(-0.03)["target_text"])

    def test_the_other_scale_is_said_from_three_points_apart(self):
        rows = "were 19 points above the league's chase rate in 2026"
        self.assertIn(f"{rows} (16 on the target's own league rate), and",
                      wf.no_target_scale(0.16)["target_text"])
        self.assertIn(f"{rows}, and", wf.no_target_scale(0.17)["target_text"])
        self.assertIn(f"{rows} (at or under it on the target's own league rate), and",
                      wf.no_target_scale(0.0)["target_text"])
        self.assertIn(f"{rows} (1 on the target's own league rate), and",
                      wf.no_target_scale(0.01)["target_text"])
        self.assertIn("you chased 16 points above the league's chase rate in 2026 (19 on the rows above; the "
                      "target is scored on its own league rate).",
                      wf.forecast_scale(0.16)["target_text"])
        self.assertIn("you chased 17 points above the league's chase rate in 2026. Those spots",
                      wf.forecast_scale(0.17)["target_text"])

    def test_a_leak_printing_the_leagues_rate_is_about_at_it(self):
        self.assertTrue(wf.no_target_at_the_league(0)["target_text"].startswith(
            "Nothing to expect above the league in 2027: leak 1 was about at the league's chase rate in 2026, and"))
        self.assertTrue(wf.no_target_at_the_league(1)["target_text"].startswith(
            "Nothing to expect above the league in 2027: leak 1 was 1 point above the league's chase rate in 2026, and"))


class TestTarget(unittest.TestCase):
    ABS = " These rates are measured against the ABS box set from your height, not the zone of the seasons before."

    def test_a_forecast(self):
        p = wf.two_takes()
        self.assertEqual(p["target_text"],
                         "Leaks 1 and 2 together: you chased 19 points above the league's chase rate in 2026. "
                         "Those spots get better on their own, so with no change you'd be about 9 points "
                         "above it in 2027, give or take 9. Landing under 9 is not proof "
                         "of a fix: 38 to 51% of hitters did in past seasons with no plan." + self.ABS)
        self.assertEqual(p["target_beat"], "about 9 (was 19)")

    def test_the_abs_note_starts_in_2026(self):
        self.assertTrue(wf.two_takes(goal=target(season=2025))["target_text"].endswith("with no plan."))

    def test_no_target_from_a_forecast_of_two_points_or_less(self):
        p = wf.two_takes(goal=target(0.19, 0.024))
        self.assertEqual(p["target_text"],
                         "Nothing to expect above the league in 2027: leaks 1 and 2 together were 19 points "
                         "above the league's chase rate in 2026, and with no change should be about at it in 2027." + self.ABS)
        self.assertEqual(p["target_beat"], "about average")
        self.assertTrue(wf.two_takes(goal=target(0.19, 0.026))["target_text"].startswith("Leaks 1 and 2"))
        self.assertIn("should be at or under it in 2027", wf.two_takes(goal=target(0.19, -0.03))["target_text"])

    def test_no_target_points_are_the_cards_own_rows(self):
        p = wf.two_takes(goal=target(0.12, 0.01))
        self.assertIn("were 19 points above the league's chase rate in 2026 (12 on the target's own league "
                      "rate)", p["target_text"])

    def test_a_contact_card_with_no_target(self):
        p = wf.contact_card(goal=target(0.20, 0.01))
        self.assertTrue(p["target_text"].startswith("Nothing to expect above the league in 2027: leak 1 was 20 points above"))
        self.assertIn("The number to move is contact on chases.", p["target_text"])

    def test_a_video_only_card_prints_no_number(self):
        p = wf.video_only()
        self.assertEqual(p["target_text"], "No number for 2027: the one leak on this card was typically under 4 "
                                           "inches off the zone, one for video, not a take rule.")
        self.assertEqual(p["target_beat"], "video only")

    def test_set_afterward_says_so_and_how_it_came_out(self):
        head = ("Leaks 1 and 2 together: you chased 19 points above the league's chase rate in 2024. Set "
                "afterward from seasons through 2024, the line put 2025 at about 9 points above it with no "
                "change.")
        goal = lambda actual: target(0.19, 0.09, season=2024, out_of_sample="no", actual=actual)  # noqa: E731
        for actual, said in ((0.05, "5, inside the usual miss of about 9."), (0.13, "13, inside the usual miss of about 9."),
                             (-0.02, f"{MINUS}2, under it by more than the usual miss of about 9."),
                             (0.20, "20, over it by more than the usual miss of about 9.")):
            self.assertEqual(wf.two_takes(goal=goal(actual))["target_text"], head + " You were at " + said)
        self.assertEqual(wf.two_takes(goal=goal(None))["target_text"],
                         head + " Not scored in 2025: too few of these pitches, or not qualified.")

    def test_frozen_spots_are_named_with_the_freeze_date(self):
        self.assertTrue(wf.frozen_spots()["target_text"].startswith(
            "Frozen on 2026-10-23 for spots the re-ranked leaks above no longer all cover (two strikes, "
            "breaking balls below the zone; 0-1 or 1-1, fastballs above the zone): you chased 19 points above "
            "the league's chase rate there in 2026."))

    def test_no_target_without_a_frozen_file(self):
        p = wf.two_takes(goal=None)
        self.assertIsNone(p["target_text"])
        self.assertEqual(p["target_beat"], "")


class TestTargetParts(unittest.TestCase):
    """The web card's target: one bold line, one sentence, and notes folded under them."""

    ABS = "These rates are measured against the ABS box set from your height, not the zone of the seasons before."
    OWN = ("Chasing in a hitter's leaks comes down on its own the next season. The miss is one standard deviation: "
           "about a third of hitters land farther off than that.")

    def parts(self, p):
        self.assertEqual(wf.plan_checks.problems(p), [])
        t = p["target_parts"]
        return t["headline"], t["plain"], t["notes"]

    def test_a_forecast(self):
        self.assertEqual(self.parts(wf.two_takes()), (
            "Expected with no change: about 9, give or take 9.",
            "That is points above the league's chase rate on leaks 1 and 2 together: you were at 19 in 2026, and "
            "with no change you'd be at about 9 in 2027. Landing under it is not proof of a fix: 38 to 51% of hitters did "
            "in past seasons with no plan.", [self.OWN, self.ABS]))

    def test_one_leak(self):
        head, plain, _ = self.parts(wf.one_take())
        self.assertEqual(head, "Expected with no change: about 10, give or take 9.")
        self.assertIn("chase rate on leak 1: you were at 20 in 2026", plain)

    def test_the_other_scale_is_a_note(self):
        _, plain, notes = self.parts(wf.two_takes(goal=target(0.12, 0.06)))
        self.assertIn("you were at 12 in 2026", plain)
        self.assertIn("The leak list above adds up to 19 points, not 12, which is on the target's own league rate: "
                      "the league's chase rate for the same pitch group, count, side of the zone and band of "
                      "distance off it, over both batter sides and pitcher hands. The leak list's is the league's "
                      "chase rate around each pitch's spot in its count, adjusted for batter side and pitcher hand, "
                      "over all pitch types.", notes)

    def test_no_target(self):
        self.assertEqual(self.parts(wf.no_target()), (
            "Expected with no change: about average.",
            "Leaks 1 and 2 together were 19 points above the league's chase rate in 2026, and with no change should "
            "be about at it in 2027.", [self.ABS]))
        _, _, notes = self.parts(wf.no_target(excess=0.12))
        self.assertEqual(notes[0], "The forecast starts from the target's own league rate: the league's chase rate "
                                   "for the same pitch group, count, side of the zone and band of distance off it, "
                                   "over both batter sides and pitcher hands. The leak list's is the league's chase "
                                   "rate around each pitch's spot in its count, adjusted for batter side and pitcher "
                                   "hand, over all pitch types. On the target's rate the 2026 number is 12 points above the league, "
                                   "not 19 points above.")
        _, _, notes = self.parts(wf.no_target(excess=-0.01))
        self.assertIn("the 2026 number is at or under the league, not 19 points above.", notes[0])
        # rows at the league's rate: "about at", so there are no points above for the note to deny
        p = wf.one_take(wf.leak(pitches=100, chases=40), goal=target(-0.04, -0.05))
        _, plain, notes = self.parts(p)
        self.assertIn("Leak 1 was about at the league's chase rate", plain)
        self.assertTrue(notes[0].endswith("On the target's rate the 2026 number is at or under the league."), notes[0])

    def test_no_target_for_a_contact_hitter(self):
        head, _, _ = self.parts(wf.contact_card(goal=target(0.20, 0.01)))
        self.assertEqual(head, "Expected with no change: about average. The number to move is contact.")

    def test_video_only(self):
        self.assertEqual(self.parts(wf.video_only()), (
            "No number for 2027.",
            "The one leak on this card was typically under 4 inches off the zone: one for video, not a take rule.",
            []))

    def test_set_afterward_with_its_outcome(self):
        head, plain, notes = self.parts(wf.retrospective())
        self.assertEqual(head, "Expected in 2025 with no change: about 9. You were at 5, inside the usual miss of about 9.")
        self.assertEqual(plain, "That is points above the league's chase rate on leaks 1 and 2 together: you were at "
                                "19 in 2024, and a line fit afterward on seasons through 2024 put 2025 at about 9 "
                                "with no change.")
        self.assertEqual(notes, [])
        for actual, said in ((0.13, "You were at 13, inside the usual miss of about 9."),
                             (-0.02, f"You were at {MINUS}2, under it by more than the usual miss of about 9."),
                             (0.20, "You were at 20, over it by more than the usual miss of about 9."),
                             (None, "Not scored.")):
            head, _, notes = self.parts(wf.retrospective(actual=actual))
            self.assertEqual(head, "Expected in 2025 with no change: about 9. " + said)
            self.assertEqual(len(notes), actual is None)

    def test_no_target_set_afterward(self):
        for actual, said in ((0.08, "; you came out 8 points above it."), (-0.01, "; you came out 1 point below it."),
                             (0.0, "; you came out right at it."), (None, ".")):
            p = wf.two_takes(goal=target(0.19, 0.01, season=2024, out_of_sample="no", actual=actual))
            _, plain, _ = self.parts(p)
            self.assertTrue(plain.endswith("a line fit afterward on seasons through 2024 put 2025 about at the "
                                           "league's rate" + said), plain)

    def test_frozen_spots_are_named_in_the_notes(self):
        _, plain, notes = self.parts(wf.frozen_spots())
        self.assertIn("on the spots this target was frozen on: you were at 19", plain)
        self.assertTrue(notes[0].startswith("Frozen on 2026-10-23 for two strikes, breaking balls below the zone; "
                                            "0-1 or 1-1, fastballs above the zone. The leaks above were re-ranked"))
        p = wf.card([], table(), goal=target(0.02, -0.03, frozen_cells=[["two", "breaking", "down"]]))
        _, plain, notes = self.parts(p)
        self.assertTrue(plain.startswith("The spot this target was frozen on was 2 points above"), plain)
        self.assertIn("this card lists none", notes[0])
        p = wf.card([], table(), goal=target(-0.01, -0.03, frozen_cells=[["two", "breaking", "down"]]))
        self.assertIn("frozen on was about at the league's chase rate in 2026", self.parts(p)[1])

    def test_none_without_a_target(self):
        self.assertIsNone(wf.two_takes(goal=None)["target_parts"])


class TestRatesAndStrikes(unittest.TestCase):
    """The web card's lines on the header's numbers and on step 28's strikes."""

    def test_rates_against_runs_names_the_larger_part(self):
        less, more = "Fewer chases than average at the same spots, yet the choices cost runs: ", \
            "More chases than average at the same spots, yet the choices gained runs: "
        price = "they came more often in the counts and at the distances off the zone where a chase costs "
        rate = ("the runs compare only by count and distance off the zone, and on those alone the chases were "
                "{} than average.")
        for lost, by_price, said in ((True, True, less + price + "more."), (True, False, less + rate.format("more")),
                                     (False, True, more + price + "less."),
                                     (False, False, more + rate.format("fewer"))):
            self.assertEqual(wf.rates_against_runs(lost, by_price)["chase_note"], said)

    def test_the_price_reason_names_only_what_points_its_way(self):
        # the price part is -3.0 runs, so a reason needs 0.75 of a run or more
        for count, distance, where in ((-0.75, -0.75, "in the counts and at the distances off the zone where"),
                                       (0.1, -0.75, "more often at the distances off the zone where"),
                                       (-0.75, -0.74, "more often in the counts where"),
                                       (-0.74, 0.5, "at the pairings of count and distance where")):
            note = wf.rates_against_runs(split_by={"count": count, "distance": distance})["chase_note"]
            self.assertIn(where + " a chase costs more.", note)

    def test_the_thresholds(self):
        self.assertIsNotNone(wf.fewer_chases(1)["chase_note"])
        self.assertIsNone(wf.fewer_chases(0)["chase_note"])
        self.assertIsNotNone(wf.chases_less_and_loses(-1.0)["chase_note"])
        self.assertIsNone(wf.chases_less_and_loses(-0.9)["chase_note"])
        self.assertIsNone(wf.two_takes()["chase_note"])                 # chases more and loses runs

    def test_choices_split_adds_up_and_separates_rate_from_price(self):
        def pitches(*rows):
            f = pd.DataFrame(rows, columns=["is_chase", "league_cell_chase", "league_cost_per_chase"])
            f["balls"], f["strikes"] = (f["league_cost_per_chase"] > 0.1) * 3, 0      # the dear pitches are at 3-0
            f["distance_bucket"] = "far"                                              # and all at one distance
            f["choices"] = (f["league_cell_chase"] - f["is_chase"]) * f["league_cost_per_chase"]
            return f
        cheap, dear = (0.25, 0.05), (0.25, 0.20)
        # one chase in four at both prices, as the league: nothing in either part
        even = w.choices_split(pitches((1, *cheap), *[(0, *cheap)] * 3, (1, *dear), *[(0, *dear)] * 3), 1.0)
        self.assertAlmostEqual(even["rate"], 0)
        self.assertAlmostEqual(even["price"], 0)
        # the league's rate overall, both chases on the dear pitches: price only
        p = pitches(*[(0, *cheap)] * 4, *[(1, *dear)] * 2, *[(0, *dear)] * 2)
        got = w.choices_split(p, 2.0)
        self.assertAlmostEqual(got["rate"], 0)
        self.assertAlmostEqual(got["price"], -0.3)
        self.assertAlmostEqual(got["count"], -0.3)
        self.assertAlmostEqual(got["distance"], 0)
        self.assertAlmostEqual(got["rate"] + got["price"], p["choices"].sum() * 2.0)
        # one chase too many at the league's mix of prices: rate only
        p = pitches(*[(1, 0.25, 0.1)] * 2, *[(0, 0.25, 0.1)] * 2)
        got = w.choices_split(p, 1.0)
        self.assertAlmostEqual(got["rate"], -0.1)
        self.assertAlmostEqual(got["price"], 0)

    def test_strike_line(self):
        line = lambda **kw: w.strike_line(wf.strikes(**kw))  # noqa: E731
        self.assertEqual(line(runs=-8.2, rate=57.3, league=67.4),
                         "Swings at 57% of strikes; hitters on average swing at 67% of the same pitches.")
        self.assertTrue(line(runs=1.0, rate=66, league=67).endswith(
            "of the same pitches, but the swings came more where a swing is worth more."))
        self.assertTrue(line(runs=-1.0, rate=68, league=67).endswith(
            "of the same pitches, but the takes came more where a take costs more."))
        self.assertTrue(line(runs=0.9, rate=66, league=67).endswith("of the same pitches."))
        self.assertTrue(line(runs=2.0, rate=66.6, league=67.4).endswith("of the same pitches."))   # 67% and 67%

    def test_strike_caution(self):
        self.assertEqual(wf.takes_strikes()["strike_caution"],
                         "The plan is no reason to take more strikes. You already let more go by: you swing at 57% of "
                         "them, and other hitters swing at 67% of the same pitches.")
        self.assertIsNotNone(wf.takes_strikes_one_pitch()["strike_caution"])
        # the closing line drops its "keep" only where the caution is written
        self.assertEqual(item(wf.takes_strikes(), "keep")["text"], "The only changes on this card are the pitches above.")
        self.assertEqual(item(wf.takes_strikes_video_only(), "keep")["text"][:24], "Keep swinging at strikes")
        self.assertEqual(item(wf.takes_strikes(too_many=False), "keep")["text"][:24], "Keep swinging at strikes")
        self.assertIsNone(wf.takes_strikes_video_only()["strike_caution"])
        self.assertIsNone(wf.takes_strikes(too_many=False)["strike_caution"])
        self.assertIsNone(wf.two_takes()["strike_caution"])             # a page with no strikes
        self.assertIsNone(wf.card([], table(), strike=wf.strikes(**wf.TOO_MANY))["strike_caution"])   # no plan line
        self.assertNotIn("%", wf.takes_strikes(rate=67.0, league=67.3)["strike_caution"])   # both print 67%


class TestPageReading(unittest.TestCase):
    """wording_fixtures reads the season pages for three test files."""

    PAGE = ('<html><script type="application/json" id="card-data">{"season":%d,"players":[{"name":"A"}]}'
            '</script></html>')

    def test_a_half_written_page_is_named_and_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            cards = Path(folder)
            for season, html in ((2025, self.PAGE % 2025), (2026, (self.PAGE % 2026)[:70]), (2027, "")):
                (cards / str(season)).mkdir()
                (cards / str(season) / "index.html").write_text(html, encoding="utf-8")
            (cards / "terrain").mkdir()
            with mock.patch.object(wf, "CARDS_DIR", cards), mock.patch.object(wf, "PROJECT_DIR", cards):
                self.assertEqual(sorted(wf.page_files()), [2025, 2026, 2027])
                pages, unreadable = wf._read_pages.__wrapped__()
        self.assertEqual(pages, {2025: [{"name": "A"}]})
        self.assertEqual(sorted(unreadable), [2026, 2027])
        self.assertIn("index.html", unreadable[2026])
        self.assertIn("2026", unreadable[2026])


class TestStalePageMessage(unittest.TestCase):
    """What the stale-page test says, and the one case where it would be
    wrong to rebuild: a value on a four-decimal edge."""

    def test_many_cards_mean_the_wording_changed(self):
        changed = [(2026, f"Hitter {i}", ("old", "new")) for i in range(EDGE_CARDS + 1)]
        message = stale_message(changed, 1594)
        self.assertTrue(message.startswith("4 of 1594 cards would read differently (seasons [2026]): the "
                                           "wording has changed since the pages were built. Run "
                                           "scripts/22_build_season_pages.py before committing."))
        self.assertNotIn("four-decimal edge", message)
        self.assertTrue(message.endswith("First: Hitter 0, 2026\n  page: old\n  now:  new"))

    def test_three_cards_or_fewer_may_be_a_four_decimal_edge(self):
        message = stale_message([(2025, "A", ("old", "new")), (2026, "B", ("old", "new"))], 1594)
        self.assertIn("2 of 1594 cards would read differently (seasons [2025, 2026])", message)
        self.assertIn(FOUR_DECIMAL_EDGE, message)
        self.assertIn("not a rebuild", message)
        self.assertIn("then rebuild that season's page", message)   # the page built before the fix still differs

    def test_a_count_a_hair_under_a_run_reads_differently_once_stored(self):
        # Step 17 writes the card from -0.99996 (not a costly count); the page
        # stores -1.0, and written again from that the count is costly. This
        # pins step 17 as it is: with stored() at that comparison the card is
        # built costly, this test changes in the same commit, and a page built
        # before it still differs until its season is rebuilt.
        built = wf.costly_count_left(-0.99996)
        self.assertEqual([it["kind"] for it in built["plan_items"]], ["pitch", "pitch", "keep"])
        page = wf.as_stored(built)
        self.assertEqual({r["group"]: r["choices"] for r in page["tables"]["all"]}["even"], -1.0)
        changed = reads_differently([(2026, page)])
        self.assertEqual(len(changed), 1)
        self.assertEqual(changed[0][2], (item(built, "keep")["text"],
                                         "Your choices also cost about 1 run a season at 0-1 or 1-1, spread "
                                         "over many pitches rather than one take."))
        self.assertIn(FOUR_DECIMAL_EDGE, stale_message(changed, 1))

    def test_a_card_stored_and_written_again_reads_the_same(self):
        for build in wf.CLEAN_CARDS:
            with self.subTest(card=build.__name__):
                self.assertEqual(reads_differently([(2026, wf.as_stored(build()))]), [])


@unittest.skipUnless(wf.page_files(), "no built page under results/xchase/player_cards/<season>/")
class TestBuiltPages(unittest.TestCase):
    """Every card on the committed pages, written again from its own numbers."""

    def cards(self):
        return [(season, p) for season, players in wf.built_pages().items() for p in players]

    def test_every_page_on_disk_reads(self):
        self.assertEqual(wf.unreadable_pages(), {}, "a season page has no card data that parses (is step 22 "
                                                    "running?); the page tests below left it out")

    def test_pages_pass_the_checks(self):
        failed = [(season, p["name"], kind) for season, p in self.cards() for kind, _ in pc.problems(p)]
        edge = "\n" + FOUR_DECIMAL_EDGE if len({f[:2] for f in failed}) <= EDGE_CARDS else ""
        self.assertEqual(failed, [], f"{len(failed)} problems on the built pages{edge}")

    def test_regenerated_wording_passes_the_checks(self):
        failed = [(season, p["name"], kind, detail) for season, p in self.cards()
                  for kind, detail in pc.problems(wf.regenerate(p))]
        self.assertEqual(failed[:10], [], f"plan_checks.py would stop step 17: {len(failed)} contradictions")

    def test_pages_carry_the_current_wording(self):
        cards = self.cards()
        changed = reads_differently(cards)
        if changed:
            self.fail(stale_message(changed, len(cards)))

    def test_every_form_of_sentence_is_on_some_page(self):
        """The pages cover the cases: a form that no card carries is tested only on synthetic cards."""
        kinds = {it["kind"] for _, p in self.cards() for it in p["plan_items"]}
        self.assertEqual(kinds, {"pitch", "next", "frame", "contact", "keep", "fallback", "noise"})


if __name__ == "__main__":
    unittest.main()
