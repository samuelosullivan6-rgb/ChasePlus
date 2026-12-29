"""
Unit tests for scripts/plan_checks.py: does each check fire on a card
built to break it, and stay quiet on a clean one?

Every card here is synthetic (tests/wording_fixtures.py): the numbers are
chosen, the sentences are written by step 17's own functions, and one
thing is then changed. So a test fails when a check stops firing, and
also when step 17's wording moves away from the words a check looks for.

A check that turns on a number is also tested with the number exactly on
its threshold: the cards step 17 writes on each edge are clean
(wording_fixtures.BOUNDARY_CARDS, all of them in CLEAN_CARDS), and where
a check must fire exactly on the edge a test here says so.

Run with:  .venv/bin/python -m unittest tests.test_plan_checks -v
(no data/ needed; about a second.)
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wording_fixtures as wf  # noqa: E402
from wording_fixtures import (cut, item, kinds, leak, one_take, pitch_items, sub, sub_target,  # noqa: E402
                              table, target)

import plan_checks as pc  # noqa: E402


class TestRounding(unittest.TestCase):
    """The page prints with JavaScript's Math.round on four stored decimals."""

    def test_a_half_rounds_up_where_python_rounds_to_even(self):
        self.assertEqual(pc.page_whole(30 / 48, 100), 63)       # 62.5: round() gives 62
        self.assertEqual(round(30 / 48 * 100), 62)
        self.assertEqual(pc.page_whole(0.615, 100), 62)
        self.assertEqual(pc.printed(0.625, 100), {63})

    def test_runs_print_to_one_decimal_from_the_stored_value(self):
        self.assertEqual(pc.stored(1.23456), 1.2346)
        self.assertEqual(pc.shown(0.04996), 0.1)                # stored 0.05, prints +0.1
        self.assertEqual(pc.shown(0.04994), 0.0)
        self.assertEqual(pc.shown(-0.05), 0.0)                  # Math.round(-0.5) is 0
        self.assertEqual(pc.shown(-0.06), -0.1)

    def test_fmt_runs_signs(self):
        self.assertEqual(pc.fmt_runs(2.04), "+2.0")
        self.assertEqual(pc.fmt_runs(-9.2), "−9.2")        # a minus sign, not a hyphen
        self.assertEqual(pc.fmt_runs(-0.04), "0.0")
        self.assertEqual(pc.fmt_runs(0), "0.0")

    def test_whole_runs_come_from_the_one_decimal_print(self):
        self.assertEqual(pc.whole_runs(-4.1), 4)
        self.assertEqual(pc.whole_runs(0.45), 1)                # prints 0.5, half up
        self.assertEqual(pc.whole_runs(0.44), 0)
        self.assertEqual(pc.whole_runs(-2.5), 3)

    def test_card_gap_pools_the_leaks_as_their_rows_print(self):
        one = [leak(pitches=40, chases=24, league=0.40)]
        self.assertEqual(pc.card_gap(one), {20})
        two = one + [leak(**wf.SECOND)]
        self.assertEqual(pc.card_gap(two), {19})                # 42 of 70 against 40.9%

    def test_spot_and_leak_names(self):
        self.assertEqual(pc.spot_name(("even", "offspeed", "down-away")),
                         "0-1 or 1-1, changeups / splitters down and away")
        self.assertEqual([pc.leaks_named(n) for n in (1, 2, 3)], ["leak 1", "leaks 1 and 2", "leaks 1 to 3"])


class TestCleanCards(unittest.TestCase):

    def test_every_fixture_card_is_clean(self):
        for build in wf.CLEAN_CARDS:
            with self.subTest(card=build.__name__):
                self.assertEqual(pc.problems(build()), [])

    def test_check_returns_the_number_of_plans(self):
        self.assertEqual(pc.check([build() for build in wf.CLEAN_CARDS]), len(wf.CLEAN_CARDS))

    def test_every_kind_has_a_test_here(self):
        """A kind added to KINDS needs a card that breaks it."""
        covered = {kind for case in (TestFirstLine, TestCardAgreesWithPlan, TestQuotedNumbers, TestOrder,
                                     TestPayingCount, TestTarget, TestLabelsAndHands, TestWebCardLines)
                   for kind in case.KINDS}
        self.assertEqual(covered, set(pc.KINDS))


class Fires(unittest.TestCase):
    """assertFires(card, kind): exactly that kind, unless more are named."""

    KINDS = ()

    def assertFires(self, player, kind, also=()):
        self.assertIn(kind, self.KINDS, "list the kind in this class's KINDS")
        self.assertEqual(kinds(player), sorted({kind, *also}))


class TestFirstLine(Fires):
    """The first printed line is the first thing to do (plan_problems)."""

    KINDS = ("contact first", "frame first", "numbers backwards", "numbers skip",
             "video only, nobody named", "biggest, but not", "plan line could be noise", "noise unsaid",
             "noise, then a start", "chance blamed for a real leak")

    def test_a_plan_line_on_a_leak_that_could_be_noise(self):
        # leak 2 is clear and leak 1, 17 of 40 against 40%, is not
        p = wf.card([leak(chases=17), leak(**wf.SECOND)], wf.table(), order=[1, 2], goal=wf.target(0.10, 0.05))
        self.assertFires(p, "plan line could be noise", also=["league rate ahead of a real gap"])

    def test_a_card_of_noise_that_does_not_open_by_saying_so(self):
        p = wf.all_noise()
        self.assertEqual(p["plan_items"][0]["kind"], "noise")
        p["plan_items"].append(p["plan_items"].pop(0))
        self.assertFires(p, "noise unsaid")
        p["plan_items"].pop()
        self.assertFires(p, "noise unsaid")

    def test_no_clear_leak_and_then_a_place_to_start(self):
        p = wf.all_noise()
        p["plan_items"][-1]["text"] += " Start with two strikes, where it costs the most."
        self.assertFires(p, "noise, then a start")

    def test_a_real_leak_put_down_to_chance(self):
        p = wf.card([leak(), leak("even", choices=-0.8)], wf.table(even=(-1.5, 0)))
        text = wf.item(p, "next")
        self.assertIn("where leak 2 is more than chance but costs under a run", text["text"])
        text["text"] = text["text"].replace("is more than chance but costs under a run", "could be noise")
        self.assertFires(p, "chance blamed for a real leak")
        # a card that lists it alone must not open on chance either
        p = wf.all_noise(leak(choices=-0.8))
        self.assertTrue(p["plan_items"][0]["text"].startswith("No spot is both clear of noise and worth a run"))
        p["plan_items"][0]["text"] = "No spot stands clear of noise on this card."
        self.assertFires(p, "noise unsaid")

    def test_noise_said_of_a_card_with_a_clear_leak(self):
        p = wf.two_takes()
        p["plan_items"].insert(0, {"kind": "noise", "n": None, "cell": None,
                                   "text": "No spot stands clear of noise on this card."})
        self.assertFires(p, "noise unsaid")

    def test_contact_line_ahead_of_a_take(self):
        p = wf.two_takes()
        p["plan_items"].insert(0, {"kind": "contact", "n": None, "cell": None, "text": "Watch the ball."})
        self.assertFires(p, "contact first")

    def test_contact_line_may_lead_a_plan_with_no_take(self):
        p = wf.contact_no_take()
        self.assertEqual(p["plan_items"][0]["kind"], "contact")
        self.assertEqual(kinds(p), [])

    def test_frame_ahead_of_a_take(self):
        p = wf.zero_header()
        p["plan_items"].insert(0, p["plan_items"].pop(2))
        self.assertFires(p, "frame first")

    def test_numbers_backwards(self):
        p = wf.two_takes()
        first, second = pitch_items(p)
        first["step"], second["step"] = 2, 1
        self.assertFires(p, "numbers backwards")

    def test_numbers_skip(self):
        p = wf.two_takes()
        pitch_items(p)[1]["step"] = 3
        self.assertFires(p, "numbers skip")

    def test_video_only_plan_names_the_staff(self):
        p = wf.video_only()
        item(p, "keep")["text"] = "Keep swinging at strikes. The pitch above is one to watch."
        self.assertFires(p, "video only, nobody named")

    def test_biggest_pieces_said_of_leaks_2_and_3(self):
        p = wf.three_leaks()
        self.assertEqual([it["n"] for it in pitch_items(p)], [2, 3])
        p["plan_items"].insert(3, {"kind": "frame", "n": None, "cell": None, "text":
                                   "Your chase choices cost 9 runs a season, across every count; the two "
                                   "pitches above are its biggest single pieces, and the rest is spread thin."})
        self.assertFires(p, "biggest, but not")


class TestCardAgreesWithPlan(Fires):
    """The sentences beside the plan do not argue with it."""

    KINDS = ("fastball strength over a fastball line", "fastball strength beside a fastball leak",
             "keep line miscounts", "good chooser unframed", "framing misquoted", "header 0.0 unexplained",
             "plus count, no why", "plus count misquoted", "contact miss rate misstated",
             "contact sentence off the contact flag", "nothing to change misquoted", "loss called average",
             "ascii minus")
    STRENGTH = ("Keep swinging at strikes.", "Keep swinging at strikes; your fastball decisions are a strength.")

    def test_fastball_strength_over_a_fastball_line(self):
        p = wf.fastball_line()
        sub(item(p, "keep"), *self.STRENGTH)
        self.assertFires(p, "fastball strength over a fastball line")

    def test_fastball_strength_beside_a_fastball_leak_on_a_hand_tab(self):
        p = one_take(hand_leaks={"R": [leak("even", "fastball", "up", 20, 10, 0.3, -1.0, 0.0, share_rhp=1.0)]})
        sub(item(p, "keep"), *self.STRENGTH)
        self.assertFires(p, "fastball strength beside a fastball leak")

    def test_fastball_strength_is_fine_with_no_fastball_leak(self):
        p = one_take()
        sub(item(p, "keep"), *self.STRENGTH)
        self.assertEqual(kinds(p), [])

    def test_keep_line_says_one_pitch_over_two(self):
        p = wf.two_takes()
        item(p, "keep")["text"] = "Keep swinging at strikes. The only change on this card is the pitch above."
        self.assertFires(p, "keep line miscounts")

    def test_good_chooser_with_no_framing_line(self):
        p = wf.good_chooser()
        p["plan_items"].remove(item(p, "frame"))
        self.assertFires(p, "good chooser unframed")

    def test_framing_line_quotes_another_number(self):
        p = wf.good_chooser()
        p["choices"] = 3.4                                      # the line says +2.7
        self.assertFires(p, "framing misquoted")

    def test_nothing_net_said_over_a_header_that_is_not_zero(self):
        p = wf.zero_header()
        p["runs_at_stake"] = 1.2
        self.assertFires(p, "framing misquoted")

    def test_header_zero_with_no_word_of_it(self):
        p = wf.zero_header()
        p["plan_items"].remove(item(p, "frame"))
        self.assertFires(p, "header 0.0 unexplained")

    def test_line_in_a_plus_count_does_not_say_why(self):
        p = wf.good_chooser()
        cut(pitch_items(p)[0], r" In this count your choices .*")
        self.assertFires(p, "plus count, no why")

    def test_a_count_printing_exactly_nothing_needs_its_why_too(self):
        p = wf.count_choices(0.0)
        cut(pitch_items(p)[0], r" In this count your choices come out about even \(0\.0 .*")
        self.assertFires(p, "plus count, no why")

    def test_plus_count_sentence_off_the_count_table(self):
        p = wf.good_chooser()
        p["tables"]["all"][3]["choices"] = 1.5                  # the line says about even, +0.5
        self.assertFires(p, "plus count misquoted")

    def test_miss_rate_off_the_hitters_on_the_contact_line(self):
        p = wf.contact_no_take()
        p["whiff"] = 0.45                                       # the line says 50%
        self.assertFires(p, "contact miss rate misstated")

    def test_miss_more_said_of_rates_under_five_points_apart(self):
        p = wf.contact_no_take()
        p["whiff_league"] = 0.47
        self.assertFires(p, "contact miss rate misstated")

    def test_about_as_often_said_of_rates_exactly_five_points_apart(self):
        for whiff in (0.40, 0.30):                              # against the league's 35%
            p = wf.miss_gap(4)
            self.assertIn("You miss about as often as other hitters do", pitch_items(p)[0]["text"])
            p["whiff"] = whiff
            self.assertFires(p, "contact miss rate misstated")

    def test_miss_rate_off_the_hitters_on_a_take_line(self):
        # On a take line the clause opens the sentence ("You miss on 50% ..."),
        # which plan_checks.py lines 328-330 matched in lower case only until
        # R3: 267 of the 350 contact cards on the six built pages went unread.
        p = wf.contact_card()
        self.assertIn("You miss on 50% of your chases, against 35%", pitch_items(p)[0]["text"])
        p["whiff"] = 0.45
        self.assertFires(p, "contact miss rate misstated")

    def test_contact_flag_without_its_sentence_and_the_reverse(self):
        p = wf.two_takes()
        p["contact_led"] = True
        self.assertFires(p, "contact sentence off the contact flag")
        p = wf.contact_card()
        p["contact_led"] = False
        self.assertFires(p, "contact sentence off the contact flag")

    def test_nothing_to_change_quotes_runs_the_count_did_not_produce(self):
        p = wf.nothing_to_change()
        p["tables"]["all"][3]["contact"] = 4.2                  # the line says 3 runs
        self.assertFires(p, "nothing to change misquoted")

    def test_nothing_to_change_in_a_count_that_does_not_pay(self):
        p = wf.nothing_to_change()
        p["tables"]["all"][3]["contact"] = 1.6                  # against choices of -2.0
        self.assertFires(p, "nothing to change misquoted")

    def test_a_loss_of_a_run_called_about_average(self):
        p = wf.fallback_average()
        p["tables"]["all"][4]["choices"] = -1.5
        self.assertFires(p, "loss called average")

    def test_a_loss_of_exactly_a_run_called_about_average(self):
        p = wf.no_leak_costly_count(-0.9)
        self.assertIn("about average overall (−0.9 runs a season)", p["plan_items"][0]["text"])
        p["tables"]["all"][4]["choices"] = -1.0
        self.assertFires(p, "loss called average")

    def test_ascii_minus_in_a_plan_line_the_target_or_the_note(self):
        p = wf.fallback_average()
        sub(p["plan_items"][0], "−0.4", "-0.4")
        self.assertFires(p, "ascii minus")
        p = wf.two_takes()
        p["coach_note"] = "His early chasing costs about -4 runs."
        self.assertFires(p, "ascii minus")
        p = wf.two_takes()
        p["coach_note"] = "A two-strike take; 0-1 and 1-1 come next."      # hyphens in counts are fine
        self.assertEqual(kinds(p), [])


class TestQuotedNumbers(Fires):
    """A sentence that quotes a number quotes the one beside it."""

    KINDS = ("rates misquoted", "inches misquoted", "hand overstated", "video item off the 4-inch rule",
             "small sample unflagged", "start line off the clear leak", "start line quotes near-identical rates")

    def test_rate_off_the_leak_row(self):
        p = wf.two_takes()
        sub(pitch_items(p)[0], "60% of them", "61% of them")
        self.assertFires(p, "rates misquoted")

    def test_rates_follow_the_page_rounding_at_a_half(self):
        p = one_take(leak(pitches=48, chases=30))               # 62.5%: the row prints 63
        self.assertIn("You swung at 63% of them", pitch_items(p)[0]["text"])
        self.assertEqual(kinds(p), [])
        sub(pitch_items(p)[0], "63% of them", "62% of them")
        self.assertFires(p, "rates misquoted")

    def test_line_on_another_cell_than_its_leak(self):
        p = wf.two_takes()
        pitch_items(p)[0]["cell"] = ["two", "fastball", "up"]
        self.assertFires(p, "rates misquoted")

    def test_inches_off_the_leak(self):
        p = wf.two_takes()
        sub(pitch_items(p)[0], "typically 7 inches", "typically 8 inches")
        self.assertFires(p, "inches misquoted")

    def test_a_take_marked_as_a_video_item(self):
        p = wf.two_takes()
        pitch_items(p)[0]["video"] = True
        self.assertFires(p, "inches misquoted", also=["video item off the 4-inch rule"])

    def test_video_line_without_the_four_inch_reason(self):
        p = wf.video_only()
        sub(pitch_items(p)[0], "typically under 4 inches off the zone", "close to the zone")
        self.assertFires(p, "video item off the 4-inch rule")

    def test_hand_without_mostly_in_the_line_and_in_the_leak_name(self):
        p = wf.hand_named()
        sub(pitch_items(p)[0], ", mostly against right-handers", " against right-handers")
        self.assertFires(p, "hand overstated", also=["start line off the clear leak"])
        p = wf.hand_named()
        p["leaks"]["all"][0]["phrase"] = "Two strikes vs RHP, breaking balls below the zone"
        self.assertFires(p, "hand overstated")

    def test_hand_alone_is_right_when_it_threw_every_pitch(self):
        p = one_take(leak(hand="R", share_rhp=1.0))
        self.assertIn("With two strikes against right-handers, let", pitch_items(p)[0]["text"])
        self.assertEqual(kinds(p), [])

    def test_small_sample_with_no_word_of_it(self):
        p = wf.small_sample()
        cut(pitch_items(p)[0], r" Only 15 of these pitches so far.*")
        self.assertFires(p, "small sample unflagged")

    def test_start_line_with_rates_a_point_apart(self):
        p = wf.two_takes()
        p["start_with"] = p["start_with"].replace("60%", "41%")
        self.assertFires(p, "start line quotes near-identical rates")

    def test_start_line_off_the_clear_leak(self):
        p = wf.two_takes()
        p["start_with"] = "No spot stands clear of noise"
        self.assertFires(p, "start line off the clear leak")
        p = one_take(leak(pitches=15, chases=9))                # could be noise: no spot to name
        p["start_with"] = "With two strikes, let breaking balls below the zone go (60% vs 40%, 15 pitches, \u22123.0 runs)"
        self.assertFires(p, "start line off the clear leak")


class TestOrder(Fires):
    """Which pitch leads, and what the plan leaves for later (order_problems)."""

    KINDS = ("small take leads", "league rate ahead of a real gap", "bigger leak left out unnamed",
             "costly count unaddressed", "only changes, with more left")

    def test_step_17_puts_the_small_early_take_second(self):
        self.assertEqual([it["n"] for it in pitch_items(wf.early_small())], [1, 2])

    def test_small_early_take_leads(self):
        self.assertFires(wf.early_small(order=[2, 1]), "small take leads")

    def test_small_early_take_four_inches_off_is_a_take_and_may_not_lead(self):
        self.assertFires(wf.early_small(order=[2, 1], depth_in=4.0), "small take leads")

    def test_small_early_take_may_lead_a_take_that_costs_the_same(self):
        # the check is for a costlier take left behind it; step 17 itself keeps the list's order here
        self.assertEqual([it["n"] for it in pitch_items(wf.early_small(first=-2.0))], [1, 2])
        self.assertEqual(kinds(wf.early_small(order=[2, 1], first=-2.0)), [])

    def test_small_early_take_may_lead_when_the_note_starts_there(self):
        p = wf.early_small(order=[2, 1], note_start=("ahead", "breaking", "down"))
        self.assertEqual(kinds(p), [])

    def test_step_17_puts_the_real_gap_first(self):
        self.assertEqual([it["n"] for it in pitch_items(wf.league_rate_leak())], [2, 1])

    def test_league_rate_take_ahead_of_a_real_gap(self):
        self.assertFires(wf.league_rate_leak(order=[1, 2]), "league rate ahead of a real gap")

    def test_league_rate_take_ahead_of_a_gap_of_exactly_five_points(self):
        five = dict(pitches=500, chases=235)                    # 47% against 42%
        self.assertEqual([it["n"] for it in pitch_items(wf.league_rate_leak(**five))], [2, 1])
        self.assertFires(wf.league_rate_leak(order=[1, 2], **five), "league rate ahead of a real gap")

    def test_leak_on_20_pitches_at_exactly_the_ratio_left_off_unnamed(self):
        p = wf.left_off()                                       # 20 pitches, 2.5 runs against a line's 2.0
        p["plan_items"].remove(item(p, "next"))
        self.assertFires(p, "bigger leak left out unnamed", also=["costly count unaddressed"])
        for off_the_edge in (wf.left_off_on(19), wf.left_off_costing(-2.49)):
            sub(item(off_the_edge, "next"), "with two strikes, where leak 1 is next after these", "elsewhere")
            self.assertFires(off_the_edge, "costly count unaddressed")

    def test_count_costing_exactly_a_run_with_no_line_and_no_sentence(self):
        p = wf.costly_count_left(-1.0)
        p["plan_items"].remove(item(p, "next"))
        self.assertFires(p, "costly count unaddressed")

    def test_bigger_leak_left_off_with_no_line_naming_it(self):
        p = wf.three_leaks()
        self.assertIn("Leak 1 (two strikes, breaking balls below the zone) costs more than both lines above",
                      item(p, "next")["text"])
        p["plan_items"].remove(item(p, "next"))
        self.assertFires(p, "bigger leak left out unnamed", also=["costly count unaddressed"])

    def test_costly_count_with_no_line_and_no_sentence(self):
        p = wf.costly_count_left()
        p["plan_items"].remove(item(p, "next"))
        self.assertFires(p, "costly count unaddressed")

    def test_only_changes_said_with_a_count_or_a_leak_left(self):
        for build in (wf.costly_count_left, wf.three_leaks):
            p = build()
            sub(item(p, "keep"), "The changes to start with are", "The only changes on this card are")
            self.assertFires(p, "only changes, with more left")


class TestPayingCount(Fires):
    """A count whose chases pay for themselves (paying_problems)."""

    KINDS = ("paying count unsaid", "take on a pitch that pays")

    def test_the_two_lines_say_it_as_mangums_card_does(self):
        first, second = pitch_items(wf.paying_count())
        self.assertIn("In this count your chases pay for themselves overall (contact +11.3 against choices "
                      "−9.2 in the count table); this pitch is where they don't: you get back about 3 of "
                      "the 4 runs it costs.", first["text"])
        self.assertIn("This pitch doesn't pay for itself either: you get back about 1 of the 2 runs it costs.",
                      second["text"])

    def test_first_line_in_a_paying_count_says_nothing(self):
        p = wf.paying_count()
        cut(pitch_items(p)[0], r" In this count your chases pay .*")
        self.assertFires(p, "paying count unsaid")

    def test_second_line_in_a_paying_count_says_nothing(self):
        p = wf.paying_count()
        cut(pitch_items(p)[1], r" This pitch doesn't pay for itself either.*")
        self.assertFires(p, "paying count unsaid")

    def test_count_table_runs_misquoted(self):
        p = wf.paying_count()
        sub(pitch_items(p)[0], "contact +11.3", "contact +10.3")
        self.assertFires(p, "paying count unsaid")

    def test_what_the_pitch_gets_back_misquoted(self):
        p = wf.paying_count()
        sub(pitch_items(p)[0], "about 3 of the 4", "about 2 of the 4")
        self.assertFires(p, "paying count unsaid")

    def test_said_of_a_count_that_does_not_pay(self):
        p = wf.paying_count()
        p["tables"]["all"][3]["contact"] = 2.0
        self.assertFires(p, "paying count unsaid")

    def test_a_count_costing_under_a_run_still_says_it(self):
        # Realmuto's shape: -0.8 against +5.1
        p = one_take(leak(choices=-1.5, contact=0.6), rows=table(two=(-0.8, 5.1)))
        self.assertIn("contact +5.1 against choices −0.8", pitch_items(p)[0]["text"])
        self.assertEqual(kinds(p), [])

    def test_gets_back_forms(self):
        cases = [((-4.1, 3.2), "you get back about 3 of the 4 runs it costs"),
                 ((-1.4, 0.6), "you get back 0.6 of the 1.4 runs it costs"),
                 ((-1.44, 1.42), "you get back nearly all of the 1.4 runs it costs, but not all"),
                 ((-3.0, 0.0), "it costs about 3 runs, and what you hit on these chases gets none of it back"),
                 ((-3.0, -2.2), "it costs about 3 runs, and what you hit on these chases loses about 2 more"),
                 ((-3.0, -0.3), "it costs about 3 runs, and what you hit on these chases loses a little more")]
        for (choices, contact), words in cases:
            with self.subTest(words=words):
                lk = leak(choices=choices, contact=contact)
                self.assertEqual(wf.step17().gets_back(lk), words)
                self.assertTrue(pc.gets_back_holds(words, lk))
                self.assertFalse(pc.gets_back_holds(words, leak(choices=choices - 2, contact=contact)))
        self.assertFalse(pc.gets_back_holds("This pitch pays for itself.", leak()))

    def test_gets_back_never_says_none_of_it_or_all_of_it_in_whole_runs(self):
        self.assertFalse(pc.gets_back_holds("you get back about 0 of the 3 runs it costs",
                                            leak(choices=-3.0, contact=0.0)))
        self.assertFalse(pc.gets_back_holds("you get back about 3 of the 3 runs it costs",
                                            leak(choices=-3.4, contact=3.0)))
        self.assertFalse(pc.gets_back_holds("it costs about 3 runs, and what you hit on these chases loses a "
                                            "little more", leak(choices=-3.0, contact=0.0)))

    def test_a_count_where_nothing_was_hit_does_not_pay(self):
        self.assertFalse(pc.count_pays({"choices": 0.0, "contact": 0.0}))
        self.assertTrue(pc.count_pays({"choices": -2.0, "contact": 2.0}))
        self.assertFalse(pc.count_pays({"choices": -2.0, "contact": 1.99}))

    def test_take_on_a_pitch_whose_own_chases_pay(self):
        p = wf.two_takes()
        p["leaks"]["all"][0]["contact"] = 3.0                   # against choices of -3.0
        self.assertFires(p, "take on a pitch that pays")


class TestTarget(Fires):
    """The target sentence (target_problems)."""

    KINDS = ("no target says already", "target without unit or leaks", "retrospective target as a forecast",
             "number on a video-only card", "target result called a fix", "target result misquoted", "frozen spots misnamed",
             "no target off the card's rows", "no target 'about at' a forecast below",
             "target scale or unit unsaid")

    def assertFires(self, player, kind, also=()):
        """These cards break the paragraph (target_text) by changing it or the target under it; the web
        card's parts are written again from that target, so only the paragraph is off."""
        player["target_parts"] = wf.step17().target_parts(player)
        super().assertFires(player, kind, also)

    def test_no_target_says_already(self):
        p = wf.no_target()
        sub_target(p, "should be about at it", "you are already about at it")
        self.assertFires(p, "no target says already")

    def test_no_unit(self):
        p = wf.two_takes()
        sub_target(p, "above the league's chase rate", "above the league")
        self.assertFires(p, "target without unit or leaks")

    def test_leaks_not_named(self):
        p = wf.two_takes()
        sub_target(p, "Leaks 1 and 2 together", "Your leaks")
        self.assertFires(p, "target without unit or leaks")

    def test_retrospective_target_worded_as_a_forecast(self):
        p = wf.two_takes()
        p["target"]["out_of_sample"] = "no"
        self.assertFires(p, "retrospective target as a forecast")

    def test_number_on_a_video_only_card(self):
        p = wf.video_only()
        self.assertTrue(p["target_text"].startswith("No number for 2027"))
        p["target_text"] = wf.two_takes()["target_text"]
        self.assertFires(p, "number on a video-only card")

    def test_a_result_called_a_fix(self):
        for words in ("Under 9 is a fix.", "You were at 5: a fix."):
            p = wf.two_takes()
            p["target_text"] += " " + words
            self.assertFires(p, "target result called a fix")

    def test_next_seasons_number_off_step_20s(self):
        p = wf.retrospective()
        self.assertIn("You were at 5, inside the usual miss of about 9.", p["target_text"])
        p["target"]["actual"] = 0.08
        self.assertFires(p, "target result misquoted")

    def test_frozen_spots_that_are_the_cards_own_leaks(self):
        p = wf.two_takes()
        p["target"]["frozen_cells"] = [["two", "breaking", "down"], ["two", "offspeed", "down"]]
        self.assertFires(p, "frozen spots misnamed", also=["target without unit or leaks"])

    def test_a_frozen_spot_not_named(self):
        p = wf.frozen_spots()
        sub_target(p, "0-1 or 1-1, fastballs above the zone", "0-1 or 1-1, fastballs up")
        self.assertFires(p, "frozen spots misnamed")

    def test_re_ranked_said_with_no_frozen_spots(self):
        p = wf.frozen_spots()
        p["target"]["frozen_cells"] = None
        self.assertFires(p, "frozen spots misnamed", also=["target without unit or leaks"])

    def test_no_target_points_off_the_leak_rows(self):
        p = wf.no_target()
        sub_target(p, "19 points", "12 points")
        self.assertFires(p, "no target off the card's rows")

    def test_no_target_says_below_the_league(self):
        p = wf.no_target()
        sub_target(p, "19 points above the league's chase rate", "3 points below the league's chase rate")
        self.assertFires(p, "no target off the card's rows", also=["target without unit or leaks"])

    def test_about_at_said_of_a_forecast_well_under_the_league(self):
        p = wf.no_target()
        p["target"]["predicted"] = -0.05
        self.assertFires(p, "no target 'about at' a forecast below")

    def test_forecast_without_its_unit(self):
        for build in (wf.two_takes, wf.frozen_spots):
            p = build()
            sub_target(p, "about 9 points above it", "about 9 above it")
            self.assertFires(p, "target scale or unit unsaid")

    def test_frozen_spots_with_no_target(self):
        p = wf.frozen_spots(predicted=0.01)
        self.assertTrue(p["target_text"].startswith("Nothing to expect above the league in 2027: Frozen on 2026-10-23 for spots"))
        self.assertEqual(kinds(p), [])
        p["target"]["predicted"] = -0.05
        self.assertFires(p, "no target 'about at' a forecast below")

    def test_number_to_beat_far_from_the_rows_with_no_word_of_it(self):
        for build in (wf.two_takes, wf.no_target):
            p = build()
            p["target"]["excess"] = 0.12                        # the rows add up to 19
            self.assertFires(p, "target scale or unit unsaid")

    def test_number_to_beat_exactly_three_points_from_the_rows_with_no_word_of_it(self):
        for build in (wf.two_takes, wf.no_target):
            p = build()
            p["target"]["excess"] = 0.16                        # the rows add up to 19
            self.assertFires(p, "target scale or unit unsaid")
            p = build()
            p["target"]["excess"] = 0.17
            p["target_parts"] = wf.step17().target_parts(p)
            self.assertEqual(kinds(p), [])

    def test_step_17_says_so_when_the_scales_differ(self):
        p = wf.two_takes(goal=target(0.12, 0.06))
        self.assertIn("(19 on the rows above; the target is scored on its own league rate)", p["target_text"])
        self.assertEqual(kinds(p), [])


class TestLabelsAndHands(Fires):
    """The hand and side a leak is named for, and the pitcher-hand tabs."""

    KINDS = ("hand named without its extra chases", "switch leak on the quieter side",
             "hand note does not add up", "hand leak misnumbered", "two plans")

    def test_hand_named_without_most_of_the_extra_chases(self):
        p = wf.hand_named()
        p["leaks"]["all"][0]["extra_rhp"] = 0.4
        self.assertFires(p, "hand named without its extra chases")

    def test_hand_named_with_exactly_half_of_the_extra_chases(self):
        p = wf.hand_named()
        p["leaks"]["all"][0]["extra_rhp"] = pc.RULES["HAND_CARRY_SHARE"]       # more than half is the rule
        self.assertFires(p, "hand named without its extra chases")
        p["leaks"]["all"][0]["extra_rhp"] = pc.RULES["HAND_CARRY_SHARE"] + 0.01
        self.assertEqual(kinds(p), [])

    def test_switch_hitters_leak_drawn_on_the_quieter_side(self):
        p = wf.switch_hitter()
        p["leaks"]["all"][0]["side"] = "R"
        self.assertFires(p, "switch leak on the quieter side")

    def test_hand_note_does_not_add_up(self):
        p = wf.two_takes()
        pitch_items(p)[0]["by_hand"]["R"]["pitches"] += 1
        self.assertFires(p, "hand note does not add up")
        p = wf.two_takes()
        del pitch_items(p)[0]["by_hand"]
        self.assertFires(p, "hand note does not add up")

    def test_hand_tab_leak_numbers(self):
        p = wf.hand_tabs()
        self.assertEqual((p["leaks"]["R"][0]["all_n"], p["leaks"]["L"][0]["all_n"]), (1, None))
        p["leaks"]["R"][0]["all_n"] = 2
        self.assertFires(p, "hand leak misnumbered")
        p = wf.hand_tabs()
        del p["leaks"]["L"][0]["all_n"]
        self.assertFires(p, "hand leak misnumbered")

    def test_a_second_plan_for_a_hand_tab(self):
        p = wf.two_takes()
        p["plan_items_by_hand"] = {"R": p["plan_items"]}
        self.assertFires(p, "two plans")


class TestWebCardLines(Fires):
    """The target in parts, the header's rates against its runs, and the strikes."""

    KINDS = ("target parts off the target", "rates against runs", "strikes line misquoted", "strike caution", "keep swinging over a strikes caution",
             "keep line missing")

    def test_each_part_of_the_target_is_held_to_it(self):
        kind = "target parts off the target"
        for build, part, old, new in (
                (wf.two_takes, "headline", "9", "19"),
                (wf.two_takes, "plain", "at 19 in 2026", "at 9 in 2026"),
                (wf.two_takes, "plain", "about 9 in 2027", "about 10 in 2027"),
                (wf.two_takes, "plain", "leaks 1 and 2", "leak 1"),
                (wf.no_target, "headline", "about average", "about 1"),
                (wf.no_target, "plain", "19 points", "12 points"),
                (wf.no_target, "plain", "about at it", "at or under it"),
                (wf.retrospective, "headline", "about 9. You", "about 11. You"),
                (wf.retrospective, "headline", "at 5", "at 7"),
                (wf.retrospective, "headline", "inside the usual miss", "under it by more than the usual miss"),
                (wf.retrospective, "plain", "a line fit afterward on seasons through 2024", "the line"),
                (wf.video_only, "headline", "No number for 2027.", "About 3.")):
            with self.subTest(card=build.__name__, part=part, new=new):
                p = build()
                self.assertIn(old, p["target_parts"][part])
                p["target_parts"][part] = p["target_parts"][part].replace(old, new)
                self.assertFires(p, kind)

    def test_a_note_the_reader_needs_is_missing(self):
        for build, words in ((wf.two_takes, "ABS box"), (wf.frozen_spots, "Frozen on"),
                             (lambda: wf.two_takes(goal=target(0.12, 0.06)), "target's own league rate")):
            p = build()
            kept = [n for n in p["target_parts"]["notes"] if words not in n]
            self.assertEqual(len(kept), len(p["target_parts"]["notes"]) - 1, words)
            p["target_parts"]["notes"] = kept
            self.assertFires(p, "target parts off the target")

    def test_no_parts_beside_a_target(self):
        p = wf.two_takes()
        p["target_parts"] = None
        self.assertFires(p, "target parts off the target")

    def test_an_ascii_minus_in_the_parts(self):
        p = wf.retrospective(actual=-0.02)
        p["target_parts"]["headline"] = p["target_parts"]["headline"].replace("−", "-")
        self.assertIn("ascii minus", kinds(p))

    def test_rates_against_runs_with_no_word_of_it(self):
        for lost in (True, False):
            p = wf.rates_against_runs(lost)
            p["chase_note"] = None
            self.assertFires(p, "rates against runs")

    def test_the_reason_that_does_not_hold(self):
        for lost in (True, False):
            p, q = wf.rates_against_runs(lost, price=True), wf.rates_against_runs(lost, price=False)
            self.assertNotEqual(p["chase_note"], q["chase_note"])
            p["chase_note"], q["chase_note"] = q["chase_note"], p["chase_note"]
            self.assertFires(p, "rates against runs")
            self.assertFires(q, "rates against runs")

    def test_the_line_said_of_a_card_that_agrees(self):
        p = wf.two_takes()
        p["chase_note"] = wf.rates_against_runs()["chase_note"]
        self.assertFires(p, "rates against runs")

    def test_strikes_line_off_the_two_rates_or_without_its_reason(self):
        p = wf.takes_strikes()
        p["strikes"]["line"] = p["strikes"]["line"].replace("57%", "58%")
        self.assertFires(p, "strikes line misquoted")
        p = wf.swings_where_it_pays()
        p["strikes"]["line"] = p["strikes"]["line"].split(", but")[0] + "."
        self.assertFires(p, "strikes line misquoted")

    def test_caution_missing_misplaced_or_misquoted(self):
        p = wf.takes_strikes()
        p["strike_caution"] = None
        self.assertFires(p, "strike caution", ("keep line missing",))
        caution = wf.takes_strikes()["strike_caution"]
        clash = "keep swinging over a strikes caution"
        for build, also in ((wf.two_takes, ()), (wf.takes_strikes_video_only, (clash,)),
                            (wf.swings_where_it_pays, (clash,))):
            p = build()
            p["strike_caution"] = caution
            self.assertFires(p, "strike caution", also)
        for old, new in (("57%", "67%"), ("67%", "57%"), ("no reason to take more strikes", "about the pitches above")):
            p = wf.takes_strikes()
            p["strike_caution"] = caution.replace(old, new)
            self.assertFires(p, "strike caution")

    def test_keep_swinging_over_the_caution_and_no_keep_line_without_one(self):
        p = wf.takes_strikes()
        item(p, "keep")["text"] = "Keep swinging at strikes. " + item(p, "keep")["text"]
        self.assertFires(p, "keep swinging over a strikes caution")
        p = wf.two_takes()
        item(p, "keep")["text"] = item(p, "keep")["text"].replace("Keep swinging at strikes. ", "")
        self.assertFires(p, "keep line missing")

    def test_a_reason_the_count_or_the_distance_does_not_bear_out(self):
        for lost in (True, False):
            sign = -1 if lost else 1
            p = wf.rates_against_runs(lost, split_by={"count": sign * 2.0, "distance": sign * 2.0})
            p["choices_split"]["count"] = -sign * 0.1       # the counts point the other way: naming them is false
            self.assertFires(p, "rates against runs")


class TestReporting(unittest.TestCase):
    """check(), counts() and load_page()."""

    def broken(self, name, n_cards=1):
        cards = []
        for i in range(n_cards):
            p = wf.two_takes(name=f"{name} {i}")
            pitch_items(p)[1]["step"] = 3
            cards.append(p)
        return cards

    def test_check_stops_listing_the_kind_its_meaning_and_the_hitters(self):
        with self.assertRaises(SystemExit) as stop:
            pc.check([wf.two_takes()] + self.broken("Skips"))
        message = str(stop.exception)
        self.assertIn("1 contradictions in the plans (scripts/plan_checks.py)", message)
        self.assertIn("numbers skip: " + pc.KINDS["numbers skip"], message)
        self.assertIn("Skips 0 (1 then 3)", message)

    def test_check_lists_five_hitters_a_kind_then_dots(self):
        with self.assertRaises(SystemExit) as stop:
            pc.check(self.broken("Skips", 7))
        message = str(stop.exception)
        self.assertIn("7: ", message)
        self.assertIn("Skips 4", message)
        self.assertNotIn("Skips 5", message)
        self.assertTrue(message.rstrip().endswith("..."))

    def test_check_lists_exactly_five_hitters_with_no_dots(self):
        with self.assertRaises(SystemExit) as stop:
            pc.check(self.broken("Skips", 5))
        message = str(stop.exception)
        self.assertIn("Skips 4 (1 then 3)", message)
        self.assertFalse(message.rstrip().endswith("..."))

    def test_counts_leaves_out_the_hand_tab_problems(self):
        p = wf.two_takes()
        pitch_items(p)[0]["by_hand"]["R"]["pitches"] += 1       # detail starts "vs tabs"
        q = self.broken("Skips")[0]
        found = pc.counts([p, q])
        self.assertEqual(set(found), set(pc.KINDS))
        self.assertEqual(found["numbers skip"], ["Skips 0"])
        self.assertEqual(found["hand note does not add up"], [])

    def test_load_page_reads_the_card_data_and_undoes_the_script_escape(self):
        html = ('<html><script>var x = 1;</script>\n<script type="application/json" id="card-data">'
                '{"season":2026,"players":[{"name":"A <\\/b> Hitter","plan_items":[]}]}</script></html>')
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "index.html"
            page.write_text(html, encoding="utf-8")
            self.assertEqual(pc.load_page(page), [{"name": "A </b> Hitter", "plan_items": []}])


if __name__ == "__main__":
    unittest.main()
