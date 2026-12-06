"""
Tests for the noted hitters' write-up step 17 writes
(results/xchase/noted_players/README.md): each hitter links to that hitter's card
on the season's page, only README_EXAMPLE's card is drawn into it, and
the pictures it shows are the WebP files.

Step 17's functions are loaded without running step 17
(wording_fixtures.step17), and write_noted_report is run on the
committed 2026 page's player data into a temporary folder. The one
input the page does not carry, the backtest paragraph EVIDENCE_DETAIL,
is read back from the committed write-up. No data/ is read.

Run with:  .venv/bin/python -m unittest tests.test_noted_report -v
"""

import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(REPO / "scripts"))

import card_site  # noqa: E402
import ci_checks  # noqa: E402
import wording_fixtures  # noqa: E402

SEASON = 2026
PAGE = REPO / "results" / "xchase" / "player_cards" / str(SEASON) / "index.html"
NOTED_README = REPO / "results" / "xchase" / "noted_players" / "README.md"
PICTURE = re.compile(r"<picture>.*?</picture>", re.S)


class TestLinks(unittest.TestCase):

    def setUp(self):
        # step 17's functions; card_site is the one module these read that
        # the loader does not carry
        self.w = wording_fixtures.step17()
        patch = mock.patch.dict(self.w.__dict__, {"card_site": card_site})
        patch.start()
        self.addCleanup(patch.stop)

    def test_the_link_names_the_season_page_and_the_slug(self):
        self.assertEqual(self.w.card_link(2026, "Salvador Pérez"),
                         card_site.SITE_URL + "results/xchase/player_cards/2026/index.html#salvador_perez")
        self.assertTrue(self.w.card_link(2026, "José Caballero").endswith("#jose_caballero"))

    def test_the_link_stays_on_its_season(self):
        # not the player_cards/ redirect, which moves to the newest season
        self.assertIn("/player_cards/2026/index.html#", self.w.card_link(2026, "Zach Neto"))
        self.assertIn("/player_cards/2027/index.html#", self.w.card_link(2027, "Zach Neto"))

    def test_the_line_has_the_card_and_the_printable_card(self):
        line = self.w.noted_links(2026, "Andrés Giménez")
        self.assertEqual(line, f"[Card on the site]({self.w.card_link(2026, 'Andrés Giménez')}) · "
                               "[Printable card, two pages (PDF)](print/andres_gimenez.pdf)")


@unittest.skipUnless(PAGE.exists() and NOTED_README.exists(), "no committed 2026 page or noted write-up")
class TestTheWriteUp(unittest.TestCase):
    """write_noted_report on the committed 2026 page."""

    @classmethod
    def setUpClass(cls):
        cls.committed = NOTED_README.read_text(encoding="utf-8")
        evidence = re.search(r"^\*\*Does fixing a leak pay\?\*\* (.*)$", cls.committed, re.M)
        assert evidence, "the committed write-up has no evidence paragraph"
        cls.evidence = evidence.group(1)
        cls.players = ci_checks.payload(SEASON)["players"]
        cls.w = wording_fixtures.step17()
        cls.text = cls.write_up(card_site)
        cls.noted = [p for p in cls.players if p["noted"]]

    @classmethod
    def write_up(cls, site):
        """The write-up step 17 writes, with site standing in for card_site."""
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.dict(cls.w.__dict__, {
                    "card_site": site, "EVIDENCE_DETAIL": cls.evidence, "SEASON": SEASON,
                    "NOTED_DIR": Path(folder), "players": cls.players}):
                with mock.patch("builtins.print"):
                    cls.w.write_noted_report()
            return (Path(folder) / "README.md").read_text(encoding="utf-8")

    def test_every_noted_hitter_links_to_their_card(self):
        self.assertEqual(len(self.noted), 17)
        links = re.findall(r"^\[Card on the site\]\((\S+)\) · \[Printable card, two pages \(PDF\)\]"
                           r"\(print/(\w+)\.pdf\)$", self.text, re.M)
        self.assertEqual(len(links), len(self.noted))
        on_page = {p["slug"] for p in self.players}
        for url, pdf in links:
            self.assertEqual(url, card_site.SITE_URL + f"results/xchase/player_cards/{SEASON}/index.html#{pdf}")
            self.assertIn(pdf, on_page)
        self.assertEqual(sorted(pdf for _, pdf in links), sorted(p["slug"] for p in self.noted))

    def test_the_readme_check_accepts_every_link(self):
        found = ci_checks.site_card_links(self.text)
        self.assertEqual(len(found), len(self.noted) + 1)          # and the page itself, in the intro
        self.assertEqual({season for season, _ in found}, {SEASON})

    def test_only_the_example_and_the_average_hitter_are_pictures(self):
        pictures = PICTURE.findall(self.text)
        self.assertEqual(len(pictures), 2)
        self.assertIn("../player_cards/2026/reference/average_rhb_light.webp", pictures[0])
        self.assertIn("../player_cards/2026/reference/average_rhb_dark.webp", pictures[0])
        example = self.w.slug(self.w.README_EXAMPLE)
        self.assertEqual(example, "salvador_perez")
        self.assertIn(f'srcset="cards/{example}_dark.webp"', pictures[1])
        self.assertIn(f'src="cards/{example}_light.webp"', pictures[1])
        self.assertNotIn(".png", self.text)
        section = self.text.split(f"### {self.w.README_EXAMPLE}\n", 1)[1].split("\n### ", 1)[0]
        self.assertIn(pictures[1], section)

    def test_the_site_address_comes_from_card_site(self):
        # another address in card_site: the intro and every link line follow
        # it, and no github.io address is left written into step 17
        other = "https://example.test/site/"
        text = self.write_up(types.SimpleNamespace(SITE_URL=other))
        self.assertNotIn("github.io", text)
        page = f"{other}results/xchase/player_cards/{SEASON}/index.html"
        self.assertIn(f"[example.test/site]({page}),", text.split("\n## ", 1)[0])
        links = re.findall(r"^\[Card on the site\]\((\S+)\)", text, re.M)
        self.assertEqual(len(links), len(self.noted))
        self.assertTrue(all(url.startswith(page + "#") for url in links), links)

    def test_the_intro_says_where_the_leak_numbers_are(self):
        intro = self.text.split("\n## ", 1)[0]
        self.assertIn("The leak numbers in each plan are the ones on that card", intro)

    def test_the_targets_point_at_the_card_not_rows_above(self):
        # the card's target says "on the rows above"; in the write-up most
        # sections have no card picture above, so it names the linked card
        targets = re.findall(r"^\*\*Target\.\*\* .*$", self.text, re.M)
        self.assertTrue(targets)
        self.assertFalse([t for t in targets if "on the rows above" in t])
        self.assertTrue(any("on the leak rows of the card linked above;" in t for t in targets))

    def test_the_rest_of_each_section_is_as_committed(self):
        # the numbers, the plan, the count check, the target and the note
        def sections(text):
            body = PICTURE.sub("", text.split("\n## ", 1)[1])
            kept = [line for line in body.splitlines()
                    if not line.startswith(("[Printable card", "[Card on the site"))]
            text = re.sub(r"\n{2,}", "\n\n", "\n".join(kept))
            return text.replace(" on the leak rows of the card linked above;", " on the rows above;")

        self.assertEqual(sections(self.text), sections(self.committed))


if __name__ == "__main__":
    unittest.main()
