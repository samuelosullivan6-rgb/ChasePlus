"""
Unit tests for scripts/card_site.py: the list of seasons every page's
switcher reads, and the redirects that keep old addresses working.

Every test writes into a temporary folder: card_site's two folders are
swapped for the length of a test, so nothing under results/ or the
project's index.html is touched. Every file is read and written as
UTF-8, as card_site writes it: the front page carries a middle dot, and
the project is also built on a Windows PC, where the default is cp1252.

Run with:  .venv/bin/python -m unittest tests.test_card_site -v
(no data/ needed; the redirect scripts are also run in Node when it is
installed, the way step 17 checks the page's JavaScript.)
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "scripts"))

import card_site  # noqa: E402

NODE = shutil.which("node")
REAL_CARDS = PROJECT_DIR / "results" / "xchase" / "player_cards"


def script_of(html):
    return re.search(r"<script>(.*?)</script>", html, re.S).group(1)


def follow(html, search="", hash_=""):
    """Run a redirect page's script in Node with a stand-in for the
    browser's location; returns the address it replaces the page with."""

    code = ("const location = {search: process.argv[1], hash: process.argv[2], "
            "replace(u) { process.stdout.write(u); }};\n" + script_of(html))
    return subprocess.run([NODE, "-e", code, search, hash_], capture_output=True, encoding="utf-8",
                          check=True).stdout


class SiteCase(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.cards = self.root / "results" / "xchase" / "player_cards"
        self.cards.mkdir(parents=True)
        for name, value in (("PROJECT_DIR", self.root), ("CARDS_DIR", self.cards)):
            patch = mock.patch.object(card_site, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def season(self, name, page="index.html"):
        (self.cards / name).mkdir()
        if page:
            (self.cards / name / page).write_text("page", encoding="utf-8")


class TestSeasons(SiteCase):

    def test_built_seasons_are_the_year_folders_holding_the_page(self):
        self.season("2025")
        self.season("2021")
        self.season("2024", page=None)              # a folder with no page yet
        self.season("2023", page="teams.html")      # another page only
        self.season("terrain")                      # step 18's folder
        self.season("20266")
        (self.cards / "2022").write_text("a file, not a folder", encoding="utf-8")
        self.assertEqual(card_site.built_seasons("index.html"), [2021, 2025])
        self.assertEqual(card_site.built_seasons("teams.html"), [2023])

    def test_seasons_js_lists_the_built_seasons_and_the_one_being_built(self):
        self.season("2025")
        self.season("2024")
        self.assertEqual(card_site.write_seasons_js(2026), [2024, 2025, 2026])
        self.assertEqual((self.cards / "seasons.js").read_text(encoding="utf-8"),
                         "// Written by step 17: the seasons with a page in this folder.\n"
                         "window.CHASE_SEASONS = [2024, 2025, 2026];\n")

    def test_a_season_already_built_is_listed_once(self):
        self.season("2025")
        self.assertEqual(card_site.write_seasons_js(2025, 2025), [2025])
        self.assertEqual(card_site.write_seasons_js(), [2025])

    @unittest.skipUnless(NODE, "node not installed")
    def test_seasons_js_runs_and_sets_the_list(self):
        self.season("2025")
        card_site.write_seasons_js(2026)
        code = "var window = {};\n" + (self.cards / "seasons.js").read_text(encoding="utf-8") + \
               "\nprocess.stdout.write(JSON.stringify(window.CHASE_SEASONS));"
        out = subprocess.run([NODE, "-e", code], capture_output=True, encoding="utf-8", check=True).stdout
        self.assertEqual(json.loads(out), [2025, 2026])


class TestRedirects(SiteCase):

    def test_the_old_cards_address_goes_to_the_newest_season(self):
        card_site.write_redirect("index.html", 2026, "Chase Decision Cards")
        html = (self.cards / "index.html").read_text(encoding="utf-8")
        self.assertIn('location.replace("2026/index.html" + location.search + location.hash);', html)
        self.assertIn('<meta http-equiv="refresh" content="0; url=2026/index.html">', html)
        self.assertIn("<title>Chase Decision Cards</title>", html)
        self.assertIn('<meta name="robots" content="noindex">', html)
        self.assertIn('<a href="2026/index.html">', html)             # without JavaScript, the link

    def test_the_front_door_goes_to_the_newest_seasons_page(self):
        card_site.write_root_redirect(2026)
        html = (self.root / "index.html").read_text(encoding="utf-8")
        target = "results/xchase/player_cards/2026/index.html"
        self.assertIn(f'location.replace("{target}" + location.search + location.hash);', html)
        self.assertIn(f'<meta http-equiv="refresh" content="0; url={target}">', html)
        self.assertIn(f'<a href="{target}">the roster and the decision cards, 2026</a>', html)
        self.assertNotIn("noindex", html)                              # the site's address is indexed
        self.assertEqual(html.count("{"), html.count("}"))             # the f-string's doubled braces
        self.assertIn("body { margin: 0;", html)

    def test_every_address_is_relative(self):
        # GitHub Pages serves the project under /ChasePlus/: a leading slash would leave it
        card_site.write_redirect("index.html", 2026, "t")
        card_site.write_root_redirect(2026)
        card_site.write_roster_redirect(self.cards / "teams.html", "2026/index.html")
        for page in (self.cards / "index.html", self.root / "index.html", self.cards / "teams.html"):
            for address in re.findall(r'(?:href|url)="?=?([^"> ]+)', page.read_text(encoding="utf-8")):
                if not address.startswith("https://"):
                    self.assertFalse(address.startswith("/"), f"{page.name}: {address}")

    def test_the_old_roster_page_goes_into_the_roster_view(self):
        card_site.write_roster_redirect(self.cards / "teams.html", "2026/index.html")
        html = (self.cards / "teams.html").read_text(encoding="utf-8")
        self.assertIn('location.replace("2026/index.html#roster" + (team ? "/" + '
                      'encodeURIComponent(team.trim().toUpperCase()) : ""));', html)
        self.assertIn('<meta http-equiv="refresh" content="0; url=2026/index.html#roster">', html)
        self.assertIn('<meta name="robots" content="noindex">', html)

    @unittest.skipUnless(NODE, "node not installed")
    def test_the_hitter_and_the_query_are_kept(self):
        card_site.write_redirect("index.html", 2026, "t")
        html = (self.cards / "index.html").read_text(encoding="utf-8")
        self.assertEqual(follow(html), "2026/index.html")
        self.assertEqual(follow(html, "?hand=R", "#salvador-perez"), "2026/index.html?hand=R#salvador-perez")
        card_site.write_root_redirect(2026)
        html = (self.root / "index.html").read_text(encoding="utf-8")
        self.assertEqual(follow(html, "", "#roster/NYY"), "results/xchase/player_cards/2026/index.html#roster/NYY")

    @unittest.skipUnless(NODE, "node not installed")
    def test_the_team_filter_is_kept_upper_cased(self):
        card_site.write_roster_redirect(self.cards / "teams.html", "index.html")
        html = (self.cards / "teams.html").read_text(encoding="utf-8")
        self.assertEqual(follow(html), "index.html#roster")
        self.assertEqual(follow(html, "?team=nyy"), "index.html#roster/NYY")
        self.assertEqual(follow(html, "?team=%20sd%20&x=1"), "index.html#roster/SD")


@unittest.skipUnless((REAL_CARDS / "seasons.js").exists(), "no built card site")
class TestCommittedSite(SiteCase):
    """The committed redirects and season list are what card_site writes now."""

    def setUp(self):
        super().setUp()
        self.newest = max(int(d.name) for d in REAL_CARDS.iterdir()
                          if card_site.SEASON_RE.match(d.name) and (d / "index.html").exists())
        for d in REAL_CARDS.iterdir():
            if card_site.SEASON_RE.match(d.name) and (d / "index.html").exists():
                self.season(d.name)

    def test_seasons_js(self):
        card_site.write_seasons_js()
        self.assertEqual((self.cards / "seasons.js").read_text(encoding="utf-8"),
                         (REAL_CARDS / "seasons.js").read_text(encoding="utf-8"))

    def test_the_redirects(self):
        card_site.write_redirect("index.html", self.newest, "Chase Decision Cards")
        card_site.write_root_redirect(self.newest)
        card_site.write_roster_redirect(self.cards / "teams.html", f"{self.newest}/index.html")
        card_site.write_roster_redirect(self.cards / str(self.newest) / "teams.html", "index.html")
        for written, committed in ((self.cards / "index.html", REAL_CARDS / "index.html"),
                                   (self.root / "index.html", PROJECT_DIR / "index.html"),
                                   (self.cards / "teams.html", REAL_CARDS / "teams.html"),
                                   (self.cards / str(self.newest) / "teams.html",
                                    REAL_CARDS / str(self.newest) / "teams.html")):
            with self.subTest(page=str(committed.relative_to(PROJECT_DIR))):
                self.assertEqual(written.read_text(encoding="utf-8"), committed.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
