"""
Unit tests for scripts/ci_checks.py: each check passes on a small
made-up project and fails when one thing in it is broken. They are the
proof that the gate CI runs is a gate: a later edit that leaves a check
passing whatever it is shown fails here.

The made-up project is written into a temporary folder: two season pages
built from a ten-line template, their pitch files, seasons.js, the two
redirects, a README with two links. Four checks are pointed at copies
of real committed files instead, because what they guard is in them:
step 20 and the frozen 2026 prediction file (frozen), step 29 and the
challenger file (challenger), step 17 (rules),
card_surfaces.js (surface) and the workflows in ci/ (workflows). No
data/ is read. The cases that parse JavaScript are skipped without Node,
the two about untracked files without git.

Run with:  .venv/bin/python -m unittest tests.test_ci_checks -v
"""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import ci_checks as ci  # noqa: E402
from card_site import SITE_URL  # noqa: E402

NODE = shutil.which("node")
GIT = shutil.which("git")

TEMPLATE = """<!doctype html>
<title>cards</title>
<link href="https://fonts.example/css2?family=Made+Up" rel="stylesheet">
<a href="#roster">Roster</a>
<script src="../seasons.js"></script>
<script>/*__CARD_MATH__*/</script>
<script type="application/json" id="card-data">/*__DATA__*/</script>
<script>
const D = JSON.parse(document.getElementById("card-data").textContent);
fetch(D.pitchFile);
</script>
"""
MATH_JS = "const CardMath = { BANDWIDTH: 0.28 };\n"
SEASONS = (2025, 2026)
RECORD = 9
PLAYERS = (("First Hitter", 3), ("Second Hitter", 2))


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def edit(path, old, new, count=1):
    """Replace old with new in a file; the test is wrong if nothing changed."""

    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} is not in {path.name}"
    write(path, text.replace(old, new, count))


def redirect(target):
    return (f'<!doctype html>\n<script>location.replace("{target}" + location.search + location.hash);</script>\n'
            f'<meta http-equiv="refresh" content="0; url={target}">\n<a href="{target}">the newest season</a>\n')


class MadeUpProject(unittest.TestCase):
    """A project folder with everything the checks read, and ci_checks
    pointed at it for the length of a test."""

    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.root = Path(self._folder.name).resolve()
        self.cards = self.root / "results" / "xchase" / "player_cards"
        self.templates = self.root / "scripts" / "templates"
        write(self.templates / "player_cards.html", TEMPLATE)
        write(self.templates / "card_surfaces.js", MATH_JS)
        for season in SEASONS:
            self.build_page(season)
        write(self.cards / "seasons.js", f"window.CHASE_SEASONS = {json.dumps(list(SEASONS))};\n")
        write(self.root / "index.html", redirect(f"results/xchase/player_cards/{SEASONS[-1]}/index.html"))
        write(self.cards / "index.html", redirect(f"{SEASONS[-1]}/index.html"))
        write(self.root / ".nojekyll", "")
        write(self.root / "results" / "figure.png", "not a real picture\n")
        write(self.root / "README.md", "# Made up\n\n![a figure](results/figure.png)\n\n"
              f"[the cards](results/xchase/player_cards/{SEASONS[-1]}/index.html#roster) and "
              "[elsewhere](https://example.com/page).\n")
        ci.use(self.root)

    def tearDown(self):
        ci.use(REPO)
        self._folder.cleanup()

    def build_page(self, season, players=PLAYERS):
        """A season's page and pitch file, built the way step 17 builds them."""

        at, rows = 0, []
        for name, n in players:
            rows.append({"name": name, "slug": name.lower().replace(" ", "_"), "teams": ["NYY"],
                         "off": at, "n": n, "plan_items": []})
            at += n
        data = {"season": season, "seasons": list(SEASONS), "pitchFile": "pitches.bin", "recordBytes": RECORD,
                "players": rows}
        template = (self.templates / "player_cards.html").read_text(encoding="utf-8")
        math_js = (self.templates / "card_surfaces.js").read_text(encoding="utf-8")
        text = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
        write(self.cards / str(season) / "index.html",
              template.replace("/*__CARD_MATH__*/", math_js).replace("/*__DATA__*/", text))
        (self.cards / str(season) / "pitches.bin").write_bytes(bytes(at * RECORD))
        ci.use(self.root)                              # forget the page it read before

    def fails(self, check, *said):
        """The check fails, and its message has each of these in it."""

        with self.assertRaises(ci.Failed) as caught:
            check()
        for words in said:
            self.assertIn(words, str(caught.exception))
        return str(caught.exception)

    def git_add_all(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True, capture_output=True)
        ci.use(self.root)                              # forget "not a checkout"


class TestPagesAndTemplate(MadeUpProject):
    def test_the_made_up_project_passes(self):
        self.assertEqual(ci.check_pages_exist(), "seasons 2025, 2026")
        self.assertIn("2 pages are the committed template", ci.check_template())
        self.assertIn("10 pitches in 2 files", ci.check_pitch_files())
        self.assertIn("agree on 2025-2026", ci.check_site())
        self.assertIn("2 linked files", ci.check_readme_links())

    def test_no_page_at_all_fails(self):
        shutil.rmtree(self.cards)
        self.fails(ci.check_pages_exist, "no season page")

    def test_a_template_edit_without_a_rebuild_fails_every_season(self):
        edit(self.templates / "player_cards.html", "<title>", "<title> ")
        self.fails(ci.check_template, "2025, 2026", "22_build_season_pages.py")
        for season in SEASONS:
            self.build_page(season)
        self.assertIn("2 pages", ci.check_template())

    def test_a_script_edit_without_a_rebuild_fails(self):
        edit(self.templates / "card_surfaces.js", "0.28", "0.30")
        self.fails(ci.check_template, "2025, 2026")

    def test_one_stale_page_is_named(self):
        edit(self.cards / "2025" / "index.html", "<title>cards</title>", "<title>Cards</title>")
        message = self.fails(ci.check_template, "2025")
        self.assertNotIn("2026", message.split("Run scripts")[0])

    def test_a_new_slot_filled_on_every_page_passes(self):
        edit(self.templates / "player_cards.html", "<title>cards</title>", "<title>cards</title><!--/*__BUILD__*/-->")
        for season in SEASONS:
            edit(self.cards / str(season) / "index.html", "<title>cards</title>", "<title>cards</title><!--built today-->")
        self.assertIn("2 pages", ci.check_template())

    def test_a_page_with_no_players_fails_plans_and_pitches(self):
        self.build_page(2025, players=())
        self.fails(ci.check_plans, "2025: the page has no players")
        self.fails(ci.check_pitch_files, "2025/index.html has no players")


class TestPitchFiles(MadeUpProject):
    def test_a_short_pitch_file_fails(self):
        (self.cards / "2026" / "pitches.bin").write_bytes(bytes(4 * RECORD))
        self.fails(ci.check_pitch_files, "2026/pitches.bin is 36 bytes", "different builds")

    def test_a_page_from_another_build_fails(self):
        page = self.cards / "2026" / "index.html"
        edit(page, '"off":3,"n":2', '"off":4,"n":2')
        ci.use(self.root)
        self.fails(ci.check_pitch_files, "Second Hitter's pitches start at 4, expected 3")

    def test_a_missing_pitch_file_fails(self):
        (self.cards / "2025" / "pitches.bin").unlink()
        self.fails(ci.check_pitch_files, "2025/pitches.bin is missing")

    def test_a_git_lfs_pointer_fails(self):
        pointer = b"version https://git-lfs.github.com/spec/v1\noid sha256:0\nsize 45\n"
        (self.cards / "2026" / "pitches.bin").write_bytes(pointer)
        self.fails(ci.check_pitch_files, "Git LFS pointer")
        self.fails(ci.check_site, "Git LFS pointer")

    def test_a_page_in_the_wrong_folder_fails(self):
        shutil.copy(self.cards / "2025" / "index.html", self.cards / "2026" / "index.html")
        ci.use(self.root)
        self.fails(ci.check_pitch_files, "2026/index.html says it is season 2025")


class TestSite(MadeUpProject):
    def test_a_season_missing_from_seasons_js_fails(self):
        write(self.cards / "seasons.js", "window.CHASE_SEASONS = [2025];\n")
        self.fails(ci.check_site, "seasons.js lists [2025]")

    def test_a_stale_redirect_fails(self):
        write(self.root / "index.html", redirect("results/xchase/player_cards/2025/index.html"))
        self.fails(ci.check_site, "index.html does not send to results/xchase/player_cards/2026/index.html")
        write(self.root / "index.html", redirect("results/xchase/player_cards/2026/index.html"))
        write(self.cards / "index.html", redirect("2025/index.html"))
        self.fails(ci.check_site, "does not send to 2026/index.html")

    def test_the_newest_page_must_list_every_season(self):
        edit(self.cards / "2026" / "index.html", '"seasons":[2025,2026]', '"seasons":[2026]')
        ci.use(self.root)
        self.fails(ci.check_site, "the 2026 page lists seasons [2026]")

    def test_jekyll_and_lfs_are_refused(self):
        (self.root / ".nojekyll").unlink()
        self.fails(ci.check_site, ".nojekyll")
        write(self.root / ".nojekyll", "")
        write(self.root / ".gitattributes", "*.bin filter=lfs diff=lfs merge=lfs -text\n")
        self.fails(ci.check_site, "Git LFS")

    def test_a_script_the_template_loads_must_be_beside_the_pages(self):
        """What a build stamp shown in the footer adds: a second script tag. The check
        reads the template, so it asks for build.js without being told."""

        edit(self.templates / "player_cards.html", '<script src="../seasons.js"></script>',
             '<script src="../seasons.js"></script>\n<script src="../build.js"></script>')
        for season in SEASONS:
            self.build_page(season)
        self.fails(ci.check_site, "results/xchase/player_cards/build.js", "the template's ../build.js")
        write(self.cards / "build.js", "window.CHASE_BUILD = {};\n")
        self.assertIn("agree on 2025-2026", ci.check_site())

    def test_a_single_quoted_script_tag_is_asked_for_too(self):
        edit(self.templates / "player_cards.html", '<script src="../seasons.js"></script>',
             "<script src='../seasons.js'></script>\n<script src='../build.js'></script>")
        for season in SEASONS:
            self.build_page(season)
        self.fails(ci.check_site, "results/xchase/player_cards/build.js", "the template's ../build.js")
        (self.cards / "seasons.js").rename(self.cards / "build.js")
        self.fails(ci.check_site, "seasons.js")

    def test_links_built_in_code_and_other_sites_are_not_asked_for(self):
        edit(self.templates / "player_cards.html", "fetch(D.pitchFile);",
             "fetch(D.pitchFile);\nconst a = '<a href=\"' + D.repo + '/commit/' + D.commit + '\">';\n"
             "const b = `<img src=\"${D.picture}\">`;\n"
             "const c = \"<a href='\" + D.repo + \"/blob/main/README.md'>\" + `<img src='${D.picture}'>`;")
        for season in SEASONS:
            self.build_page(season)
        self.assertIn("agree on 2025-2026", ci.check_site())

    @unittest.skipUnless(GIT, "git not found")
    def test_a_fetched_file_git_does_not_track_fails(self):
        (self.cards / "seasons.js").rename(self.root / "kept_aside.js")
        self.git_add_all()
        (self.root / "kept_aside.js").rename(self.cards / "seasons.js")
        self.fails(ci.check_site, "results/xchase/player_cards/seasons.js", "not tracked by git")
        self.git_add_all()
        self.assertIn("files the site fetches are tracked", ci.check_site())


class TestFindingsPage(MadeUpProject):
    PAGE = ('<!doctype html>\n<a href="../player_cards/2026/index.html">the roster</a>\n'
            '<a href="../player_cards/2026/index.html#first_hitter">First Hitter</a>\n'
            '<script>\nconst a = 1;\n</script>\n')

    def setUp(self):
        super().setUp()
        self.page = self.root / "results" / "xchase" / "findings" / "index.html"
        write(self.page, self.PAGE)

    def test_a_good_page_passes_and_is_counted(self):
        with_it = ci.check_site()
        self.page.unlink()
        self.assertNotEqual(with_it, ci.check_site())

    def test_a_missing_page_fails_once_the_step_is_there(self):
        self.page.unlink()
        ci.check_site()
        write(self.root / "scripts" / "32_build_findings_page.py", "")
        self.fails(ci.check_site, "results/xchase/findings/index.html", "not there")

    def test_a_page_that_links_to_an_older_season_fails(self):
        edit(self.page, "../player_cards/2026/index.html", "../player_cards/2025/index.html")
        self.fails(ci.check_site, "links to the cards of 2025", "32_build_findings_page.py")

    def test_a_page_that_links_to_no_card_or_a_hitter_without_one_fails(self):
        edit(self.page, "#first_hitter", "#third_hitter")
        self.fails(ci.check_site, "no 2026 card: third_hitter")
        write(self.page, "<p>No links.</p>\n<script></script>\n")
        self.fails(ci.check_site, "does not link to the roster")

    def test_a_page_that_loads_a_file_fails(self):
        for load in ('<link rel="stylesheet" href="https://fonts.example/css">', '<script src="x.js"></script>',
                     '<img alt="" src="chart.png">', "<style>@import 'x.css';</style>"):
            with self.subTest(load):
                write(self.page, self.PAGE + load)
                self.fails(ci.check_site, "should be self-contained")

    @unittest.skipUnless(NODE, "node not found")
    def test_its_script_is_parsed(self):
        ci.check_javascript()
        edit(self.page, "const a = 1;", "const a = (1;")
        self.fails(ci.check_javascript, "results/xchase/findings/index.html do not parse")


class TestReadmeLinks(MadeUpProject):
    def test_a_link_to_a_file_that_is_not_there_fails(self):
        edit(self.root / "README.md", "results/figure.png", "results/figures.png")
        self.fails(ci.check_readme_links, "results/figures.png (linked from README.md): not there")

    def test_a_readme_with_no_links_fails(self):
        write(self.root / "README.md", "# Made up\n\nNo links here, only [a site](https://example.com).\n")
        self.fails(ci.check_readme_links, "no relative link")

    def test_write_ups_under_results_are_read_and_the_reviews_are_not(self):
        write(self.root / "results" / "xchase" / "noted_players" / "README.md", '<img src="cards/gone.png" width="400">\n')
        write(self.root / "results" / "xchase" / "evaluation" / "2026-10-18" / "README.md", "![shot](screenshots/1.png)\n")
        self.fails(ci.check_readme_links, "results/xchase/noted_players/cards/gone.png", "noted_players/README.md")
        write(self.root / "results" / "xchase" / "noted_players" / "cards" / "gone.png", "back\n")
        self.assertIn("3 linked files in README.md and 1 write-ups", ci.check_readme_links())

    def test_a_link_with_an_escaped_space_and_a_link_to_a_folder(self):
        write(self.root / "results" / "two words.png", "x\n")
        write(self.root / "README.md", "![x](results/two%20words.png) [the results](results/)\n")
        self.assertIn("2 linked files", ci.check_readme_links())

    def test_a_link_inside_a_fenced_code_block_is_not_followed(self):
        write(self.root / "README.md",
              "![x](results/figure.png)\n\n```markdown\n![gone](results/gone.png)\n```\n\n"
              "~~~~\n[also gone](results/also_gone.md)\n~~~\nstill code\n~~~~\n")
        self.assertIn("1 linked files", ci.check_readme_links())
        edit(self.root / "README.md", "~~~~\n[also", "~~~~\n\n~~~~\n[also")
        self.fails(ci.check_readme_links, "results/also_gone.md")

    def site(self, season, fragment):
        return f"{SITE_URL}results/xchase/player_cards/{season}/index.html#{fragment}"

    def test_a_link_to_a_card_on_the_site_passes(self):
        write(self.root / "results" / "xchase" / "noted_players" / "README.md",
              f"[Card on the site]({self.site(2026, 'first_hitter')}) · "
              f'<a href="{self.site(2025, "second_hitter")}">x</a> '
              f"[roster]({self.site(2026, 'roster/NYY')}) "
              f"[the redirect]({SITE_URL}results/xchase/player_cards/index.html#nobody)\n")
        said = ci.check_readme_links()
        self.assertIn("3 site links to a season page checked", said)
        self.assertIn("are there", said)

    def test_a_link_to_a_hitter_not_on_the_page_fails(self):
        write(self.root / "results" / "xchase" / "noted_players" / "README.md",
              f"[Card on the site]({self.site(2026, 'first_hitter')})\n"
              f"[Card on the site]({self.site(2026, 'third_hitter')})\n")
        self.fails(ci.check_readme_links, "noted_players/README.md links 2026/index.html#third_hitter",
                   "no hitter on that page has the slug third_hitter")

    def test_a_link_to_a_season_with_no_page_fails(self):
        write(self.root / "README.md", "![a figure](results/figure.png)\n"
              f"[Card on the site]({self.site(2024, 'first_hitter')})\n")
        self.fails(ci.check_readme_links, "results/xchase/player_cards/2024/index.html",
                   "its card on the site is linked from README.md", "not there")

    def test_every_form_the_page_opens_is_read_and_counted(self):
        # the folder without index.html, http, the slug in another case and
        # with an accent (the page matches them all), and the same card twice
        folder = f"{SITE_URL}results/xchase/player_cards/2026/#first_hitter"
        plain = self.site(2026, "first_hitter").replace("https://", "http://")
        write(self.root / "results" / "xchase" / "noted_players" / "README.md",
              f"[a]({folder}) [b]({plain}) [c]({self.site(2026, 'First_Hitter')}) "
              f"[d]({self.site(2026, 'first_h%C3%ADtter')}) [e]({self.site(2026, 'first_hitter')})\n")
        self.assertIn("5 site links to a season page checked", ci.check_readme_links())

    def test_the_folder_form_is_checked_too(self):
        folder = f"{SITE_URL}results/xchase/player_cards/2026/#nobody"
        write(self.root / "results" / "xchase" / "noted_players" / "README.md", f"[a]({folder})\n")
        self.fails(ci.check_readme_links, "no hitter on that page has the slug nobody")

    def test_a_roster_link_to_a_team_not_on_the_page_fails(self):
        write(self.root / "results" / "xchase" / "noted_players" / "README.md",
              f"[roster]({self.site(2026, 'roster/ZZZ')})\n")
        self.fails(ci.check_readme_links, "#roster/ZZZ", "no hitter on that page plays for ZZZ")

    def test_site_links_come_back_one_per_link(self):
        text = (f"[a]({self.site(2026, 'x')}) [b]({self.site(2026, 'x')}) "
                f"[c](https://example.test/results/xchase/player_cards/2026/index.html#x)")
        self.assertEqual(ci.site_card_links(text), [(2026, "x"), (2026, "x")])

    def test_slug_key_is_the_pages(self):
        self.assertEqual(ci.slug_key("Salvador_Pérez"), ci.slug_key("salvador_perez"))
        self.assertEqual(ci.slug_key("Salvador_Pérez"), "salvadorperez")

    @unittest.skipUnless(GIT, "git not found")
    def test_a_link_to_a_card_on_an_untracked_season_page_fails(self):
        write(self.root / ".gitignore", "results/xchase/player_cards/2025/\n")
        self.git_add_all()
        write(self.root / "README.md", "![a figure](results/figure.png)\n"
              f"[Card on the site]({self.site(2025, 'first_hitter')})\n")
        self.fails(ci.check_readme_links, "player_cards/2025/index.html", "not tracked by git")

    @unittest.skipUnless(GIT, "git not found")
    def test_a_picture_in_the_folder_that_git_ignores_fails(self):
        """The case that passes on the Mac and is a broken picture on GitHub."""

        write(self.root / ".gitignore", "results/local/\n")
        write(self.root / "results" / "local" / "shot.png", "x\n")
        self.git_add_all()
        self.assertIn("are tracked", ci.check_readme_links())
        edit(self.root / "README.md", "results/figure.png", "results/local/shot.png")
        self.fails(ci.check_readme_links, "results/local/shot.png", "not tracked by git")


class TestFrozen(MadeUpProject):
    """On copies of the real step 20 and the real frozen file."""

    def setUp(self):
        super().setUp()
        self.step_20 = self.root / "scripts" / "20_score_leak_predictions.py"
        self.frozen = self.root / "results" / "xchase" / "coaching" / "leak_predictions_2026.csv"
        self.frozen.parent.mkdir(parents=True)
        shutil.copy(REPO / "scripts" / self.step_20.name, self.step_20)
        shutil.copy(REPO / "results" / "xchase" / "coaching" / self.frozen.name, self.frozen)

    def test_the_committed_files_are_the_registered_ones(self):
        self.assertIn("as registered", ci.check_frozen())

    def test_one_changed_digit_in_the_frozen_file_fails(self):
        data = self.frozen.read_bytes()
        at = max(i for i in range(len(data)) if data[i:i + 1].isdigit())
        digit = b"1" if data[at:at + 1] != b"1" else b"2"
        self.frozen.write_bytes(data[:at] + digit + data[at + 1:])
        self.fails(ci.check_frozen, "has changed since it was frozen")

    def test_windows_line_endings_in_the_working_copy_pass(self):
        self.frozen.write_bytes(self.frozen.read_bytes().replace(b"\n", b"\r\n"))
        self.assertIn("as registered", ci.check_frozen())

    def test_a_missing_frozen_file_fails(self):
        self.frozen.unlink()
        self.fails(ci.check_frozen, "leak_predictions_2026.csv is missing")

    def test_a_loosened_tolerance_fails(self):
        edit(self.step_20, "LEVEL_TOLERANCE = 0.015", "LEVEL_TOLERANCE = 0.025")
        self.fails(ci.check_frozen, "constants have changed", "0.025")

    def test_a_changed_scoring_floor_fails(self):
        edit(self.step_20, "MIN_NEXT_PITCHES = 10", "MIN_NEXT_PITCHES = 25")
        self.fails(ci.check_frozen, "constants have changed")

    def test_a_changed_test_fails(self):
        edit(self.step_20, '_slope["value"] + _slope["se"] >= SLOPE_BAND[0]',
             '_slope["value"] + 2 * _slope["se"] >= SLOPE_BAND[0]')
        self.fails(ci.check_frozen, "the criterion block")

    def test_a_verdict_that_needs_only_one_test_fails(self):
        """The edit the first draft of this check let through."""

        edit(self.step_20, "level_pass and slope_pass and payoff_pass", "level_pass or slope_pass or payoff_pass")
        self.fails(ci.check_frozen, "the criterion block", "restore it")

    def test_a_criterion_read_on_another_group_fails(self):
        edit(self.step_20, '_rows.loc[("all", "leak_excess", "actual minus predicted")]',
             '_rows.loc[("noted", "leak_excess", "actual minus predicted")]')
        self.fails(ci.check_frozen, "the criterion block")

    def test_a_reworded_docstring_rule_fails(self):
        edit(self.step_20, "or within 2 SE of 0;", "or within 3 SE of 0;")
        message = self.fails(ci.check_frozen, "the docstring's criterion paragraph")
        self.assertNotIn("the criterion block", message)

    def test_a_second_verdict_after_the_block_fails(self):
        edit(self.step_20, "# --------------------------------------------------\n# WRITE",
             'record("pre-registered: verdict", "all", 1.0, np.nan, len(scored))\n'
             "# --------------------------------------------------\n# WRITE")
        self.fails(ci.check_frozen, "pre-registered")

    def test_a_printed_verdict_that_needs_only_one_test_fails(self):
        """The file's rows and the console must say the same thing: the second
        "level_pass and slope_pass and payoff_pass" is in the report's last line."""

        text = self.step_20.read_text(encoding="utf-8")
        at = text.rindex("level_pass and slope_pass and payoff_pass")
        self.assertGreater(at, text.index('record("pre-registered: verdict"'))
        write(self.step_20, text[:at] + "level_pass or slope_pass or payoff_pass" + text[at + 41:])
        message = self.fails(ci.check_frozen, "the printed criterion", "restore it")
        self.assertNotIn("the criterion block", message)

    def test_a_printed_test_that_always_passes_fails(self):
        edit(self.step_20, "{'PASS' if slope_pass else 'FAIL'}", "{'PASS' if slope_pass else 'PASS'}")
        self.fails(ci.check_frozen, "the printed criterion")

    def test_a_deleted_or_doubled_verdict_line_fails(self):
        text = self.step_20.read_text(encoding="utf-8")
        line = next(row for row in text.splitlines() if row.startswith('print(f"  verdict:'))
        edit(self.step_20, line + "\n", "")
        self.fails(ci.check_frozen, "should print the criterion once")
        write(self.step_20, text.replace(line + "\n", line + "\n" + line.replace("'FAIL'", "'PASS'") + "\n"))
        self.fails(ci.check_frozen, "should print the criterion once")

    def test_a_constant_changed_in_place_fails(self):
        """The top-level literal still reads 0.015, and no pinned line moved."""

        for line in ("LEVEL_TOLERANCE *= 4", "SLOPE_BAND += (9.9,)", "MIN_NEXT_PITCHES: int = 1",
                     "for LEVEL_TOLERANCE in (1.0,): pass", "from math import inf as LEVEL_TOLERANCE",
                     "globals().update(x=(LEVEL_TOLERANCE := 1.0))"):
            with self.subTest(line=line):
                shutil.copy(REPO / "scripts" / self.step_20.name, self.step_20)
                edit(self.step_20, "# The pre-registered criterion, on every scored hitter",
                     line + "\n# The pre-registered criterion, on every scored hitter")
                name = re.search(r"LEVEL_TOLERANCE|SLOPE_BAND|MIN_NEXT_PITCHES", line).group(0)
                self.fails(ci.check_frozen, "a second time", name + " on line ")

    def test_a_constant_given_a_second_value_fails(self):
        edit(self.step_20, "# The pre-registered criterion, on every scored hitter",
             "SLOPE_BAND = (0.0, 9.9)\n# The pre-registered criterion, on every scored hitter")
        self.fails(ci.check_frozen, "constants have changed", "(0.0, 9.9)")
        edit(self.step_20, "SLOPE_BAND = (0.0, 9.9)", "SLOPE_BAND = tuple(SLOPE_BAND)")
        self.fails(ci.check_frozen, "no longer sets SLOPE_BAND as a top-level literal")

    def test_a_result_overwritten_after_the_block_fails(self):
        """Between the block that applies the rule and the lines that print it."""

        for line in ("level_pass = True", "payoff_pass |= True", "_level = _slope"):
            with self.subTest(line=line):
                shutil.copy(REPO / "scripts" / self.step_20.name, self.step_20)
                edit(self.step_20, "# --------------------------------------------------\n# WRITE",
                     line + "\n# --------------------------------------------------\n# WRITE")
                self.fails(ci.check_frozen, "a second time", line.split()[0] + " on line ")

    def test_reformatting_the_printed_lines_passes(self):
        edit(self.step_20, "f\"{'PASS' if slope_pass else 'FAIL'}\")", "f\"{'PASS' if slope_pass else 'FAIL'}\"\n      )")
        self.assertIn("9 names each set once", ci.check_frozen())

    def test_the_names_a_script_sets_are_all_found(self):
        import ast
        bound = ci.bound_at(ast.parse("a = 1\na += 1\nb: int = 2\nfor c in (): pass\nimport os.path as d\n"
                                      "def e():\n    global f\n    f = (g := 3)\nclass h: pass\n"
                                      "with open(i) as j: pass\ndel a\nk[0] = l.m = n"))
        self.assertEqual({name: len(at) for name, at in bound.items()},
                         {"a": 3, "b": 1, "c": 1, "d": 1, "e": 1, "f": 2, "g": 1, "h": 1, "j": 1})

    def test_a_moved_or_deleted_block_fails(self):
        edit(self.step_20, "# The pre-registered criterion, on every scored hitter", "# The criterion")
        self.fails(ci.check_frozen, "should hold the comment")

    def test_reformatting_the_block_passes(self):
        edit(self.step_20, "float(level_pass and slope_pass and payoff_pass), np.nan,\n       len(scored))",
             "float(level_pass and slope_pass\n             and payoff_pass),\n       np.nan, len(scored))")
        edit(self.step_20, "level_pass = (abs(", "level_pass  =  (abs(")
        self.assertIn("as registered", ci.check_frozen())

    def test_an_edit_elsewhere_in_step_20_passes(self):
        edit(self.step_20, "PA_SCALE = 600", "PA_SCALE = 600  # per 600 plate appearances")
        self.assertIn("as registered", ci.check_frozen())



class TestChallenger(MadeUpProject):
    """On copies of the real step 29 and the real challenger file."""

    def setUp(self):
        super().setUp()
        self.step_29 = self.root / "scripts" / "29_freeze_leak_challenger.py"
        self.frozen = self.root / "results" / "xchase" / "coaching" / "leak_challenger_2026.csv"
        self.frozen.parent.mkdir(parents=True)
        shutil.copy(REPO / "scripts" / self.step_29.name, self.step_29)
        shutil.copy(REPO / "results" / "xchase" / "coaching" / self.frozen.name, self.frozen)

    def test_the_committed_files_are_the_registered_ones(self):
        self.assertIn("as registered", ci.check_challenger())
        self.frozen.write_bytes(self.frozen.read_bytes().replace(b"\n", b"\r\n"))
        self.assertIn("as registered", ci.check_challenger())

    def test_an_edited_or_missing_file_fails(self):
        edit(self.frozen, "2026-12-21", "2026-12-22")
        self.fails(ci.check_challenger, "has changed since it was frozen")
        self.frozen.unlink()
        self.fails(ci.check_challenger, "leak_challenger_2026.csv is missing")

    def test_a_changed_constant_fails(self):
        edit(self.step_29, "RULE_INTERVAL = 0.80", "RULE_INTERVAL = 0.50")
        self.fails(ci.check_challenger, "other constants", "0.5")

    def test_a_constant_set_twice_fails(self):
        edit(self.step_29, "STAMPS = [", "RULE_INTERVAL -= 0.3\nSTAMPS = [")
        self.fails(ci.check_challenger, "RULE_INTERVAL more than once")

    def test_a_softer_rule_fails(self):
        edit(self.step_29, "value < 0 and high < 0 and plain < 0", "value < 0")
        self.fails(ci.check_challenger, "the verdict function", "restore it")

    def test_a_reworded_rule_fails(self):
        edit(self.step_29, "Otherwise it is dropped, a near miss included", "Otherwise it is looked at again")
        self.fails(ci.check_challenger, "the docstring section")

    def test_a_rule_taken_out_fails(self):
        edit(self.step_29, "THE 2027 RULE (written", "A RULE (written")
        self.fails(ci.check_challenger, "should hold the docstring section")


class TestWorkflows(MadeUpProject):
    """On copies of the real workflows and actions in ci/."""

    def setUp(self):
        super().setUp()
        shutil.copytree(REPO / "ci", self.root / "ci")
        self.names = sorted(p.name for p in (self.root / "ci").glob("*.yml"))
        self.pasted = self.root / ".github" / "workflows"

    def paste(self, change=lambda text: text):
        for name in self.names:
            write(self.pasted / name, change((self.root / "ci" / name).read_text(encoding="utf-8")))

    def test_not_pasted_yet_is_reported_not_failed(self):
        said = ci.check_workflows()
        self.assertIn(f"0 of {len(self.names)} workflows", said)
        self.assertIn("not pasted yet: " + ", ".join(self.names), said)

    def test_identical_copies_pass(self):
        self.paste()
        self.assertIn(f"{len(self.names)} of {len(self.names)} workflows in ci/ are pasted and identical",
                      ci.check_workflows())

    def test_line_endings_trailing_spaces_and_the_last_newline_do_not_count(self):
        self.paste(lambda text: text.rstrip("\n").replace("\n", "   \r\n"))
        self.assertNotIn("not pasted", ci.check_workflows())

    def test_a_pasted_copy_that_differs_fails_and_is_named(self):
        self.paste()
        edit(self.pasted / self.names[0], "ubuntu-latest", "ubuntu-24.04")
        message = self.fails(ci.check_workflows, self.names[0], "ci/README.md")
        self.assertNotIn(self.names[-1], message)

    def test_every_workflow_runs_an_action_kept_in_ci(self):
        for name in self.names:
            self.assertRegex((self.root / "ci" / name).read_text(encoding="utf-8"), r"uses: \./ci/\w+")
        self.assertIn(f"{len(self.names)} actions they run are in ci/", ci.check_workflows())

    def test_a_workflow_that_runs_a_missing_action_fails(self):
        shutil.rmtree(self.root / "ci" / "tests")
        self.fails(ci.check_workflows, "ci/tests/action.yml is not there")

    def test_a_run_step_without_a_shell_fails(self):
        action = self.root / "ci" / "tests" / "action.yml"
        text = action.read_text(encoding="utf-8")
        self.assertGreaterEqual(text.count("      shell: bash\n"), 2)
        write(action, text.replace("      shell: bash\n", "", 1))
        self.fails(ci.check_workflows, "run steps without a shell", "name: Install")

    def test_the_checks_run_when_the_unit_tests_fail(self):
        """One push shows both: the ci_checks.py step runs after a failed
        unit-test step (a failed step still fails the job)."""

        text = (self.root / "ci" / "tests" / "action.yml").read_text(encoding="utf-8")
        unit = re.search(r"(?ms)^    - name: Unit tests.*?(?=^    - |\Z)", text).group(0)
        checks = re.search(r"(?ms)^    - name: Checks.*?(?=^    - |\Z)", text).group(0)
        step_id = re.search(r"^      id: (\S+)$", unit, re.M).group(1)
        self.assertRegex(checks, r"(?m)^      if: \$\{\{ !cancelled\(\) && steps\." + re.escape(step_id)
                         + r"\.outcome != 'skipped' \}\}$")
        self.assertIn("run: python scripts/ci_checks.py", checks)

    def test_no_workflow_in_ci_fails(self):
        for name in self.names:
            (self.root / "ci" / name).unlink()
        self.fails(ci.check_workflows, "no workflow in ci/")

    def test_the_workflows_ask_for_nothing_but_a_read(self):
        """They run on pull requests from forks, so: read-only, no secrets,
        and the checkout does not keep its token."""

        for name in self.names:
            text = (self.root / "ci" / name).read_text(encoding="utf-8")
            self.assertRegex(text, r"(?m)^permissions:\n  contents: read\n(?!  )")
            self.assertIn("persist-credentials: false", text)
            self.assertNotIn("secrets.", text)
            self.assertNotIn("pull_request_target", text)


class TestBuildStamp(MadeUpProject):
    """With a stand-in for scripts/check_live.py that answers as told."""

    def stand_in(self, code, verdict):
        write(self.root / "scripts" / "check_live.py",
              "import sys\n"
              "if sys.argv[1:] != ['--local', '--ref', 'HEAD']:\n"
              "    print('asked ' + ' '.join(sys.argv[1:])); sys.exit(3)\n"
              "print('stamp: 2025, 2026 built 2026-12-06 from commit dad5021')\n"
              f"print({verdict!r})\nsys.exit({code})\n")

    def test_skipped_while_the_script_is_not_there(self):
        with self.assertRaises(ci.Skipped):
            ci.check_build_stamp()

    def test_it_asks_about_the_last_commit_and_reports_the_verdict_line(self):
        self.stand_in(0, "stamp: every page is the one committed")
        self.assertEqual(ci.check_build_stamp(), "stamp: every page is the one committed")

    def test_a_stamp_that_does_not_describe_the_commit_fails_a_push(self):
        self.stand_in(1, "STAMP: the 2026 page was not built from the source in HEAD")
        with mock.patch.dict(os.environ, {"GITHUB_EVENT_NAME": "push"}):
            message = self.fails(ci.check_build_stamp, "not built from the source in HEAD", "exit 1",
                                 "22_build_season_pages.py")
        self.assertTrue(message.startswith("STAMP: the 2026 page"))

    def test_the_same_stamp_is_a_warning_on_a_pull_request(self):
        self.stand_in(1, "STAMP: the 2026 page was not built from the source in HEAD")
        with mock.patch.dict(os.environ, {"GITHUB_EVENT_NAME": "pull_request"}):
            with self.assertRaises(ci.Warned):
                ci.check_build_stamp()

    def test_a_check_that_could_not_run_fails(self):
        self.stand_in(2, "COULD NOT CHECK: git not found")
        with mock.patch.dict(os.environ, {"GITHUB_EVENT_NAME": "push"}):
            self.fails(ci.check_build_stamp, "exit 2")


class TestSyntaxAndImports(MadeUpProject):
    def setUp(self):
        super().setUp()
        scripts = self.root / "scripts"
        write(scripts / "shared_model.py", "SIDES = ('side', 'above')\n\n\ndef price(x):\n    return 2 * x\n")
        write(scripts / "04_build.py", "from shared_model import SIDES, price\nprint(price(len(SIDES)))\n")
        write(scripts / "college_path.py", "from shared_model import price\n")
        write(scripts / "09_college.py", "import college_path\n")
        write(self.root / "tests" / "test_shared.py", "import shared_model\n")
        write(self.root / "requirements.txt", "numpy==2.5.3\nnot-installed-anywhere==1.0\n")

    def test_scripts_that_compile_and_import_pass(self):
        self.assertIn("5 Python files compile", ci.check_syntax())
        self.assertEqual(ci.check_imports(), "2 shared modules import")

    def test_a_syntax_error_fails_and_names_the_line(self):
        write(self.root / "scripts" / "04_build.py", "import re(\n")
        self.fails(ci.check_syntax, "04_build.py:1")

    def test_a_name_dropped_from_a_shared_module_fails_in_the_script_no_test_loads(self):
        """How the college path went stale before the 2026-11-12 review."""

        edit(self.root / "scripts" / "shared_model.py", "def price(x):", "def price_in_runs(x):")
        self.fails(ci.check_imports, "college_path: ImportError", "price")

    def test_a_shared_module_that_stops_at_import_fails(self):
        write(self.root / "scripts" / "shared_model.py", "import sys\nsys.exit('needs data/')\n")
        self.fails(ci.check_imports, "shared_model: SystemExit")

    def test_a_pinned_package_that_is_not_installed_is_counted_apart(self):
        write(self.root / "scripts" / "college_path.py", "import not_installed_anywhere\n")
        self.assertEqual(ci.check_imports(), "1 shared modules import; not tried, a pinned package is not "
                         "installed here: college_path (not_installed_anywhere)")

    def test_a_missing_module_that_is_not_a_pinned_package_fails(self):
        write(self.root / "scripts" / "college_path.py", "import shared_modle\n")
        self.fails(ci.check_imports, "college_path: ModuleNotFoundError")


class TestRulesAndSurface(MadeUpProject):
    """On copies of the real step 17 and the real card_surfaces.js."""

    def test_a_rule_that_drifts_from_step_17_fails(self):
        import plan_checks
        step_17 = self.root / "scripts" / "17_build_player_cards.py"
        shutil.copy(REPO / "scripts" / step_17.name, step_17)
        self.assertIn("constants agree", ci.check_rules())
        name = next(k for k, v in plan_checks.RULES.items() if isinstance(v, (int, float)))
        text = step_17.read_text(encoding="utf-8")
        changed = re.sub(rf"(?m)^{name} = [^#\n]+", f"{name} = 987654  ", text, count=1)
        self.assertNotEqual(changed, text)
        write(step_17, changed)
        self.fails(ci.check_rules, name, "987654")
        write(step_17, re.sub(rf"(?m)^{name} = [^#\n]+", f"{name} = some_function()  ", text, count=1))
        self.fails(ci.check_rules, "top-level literal")

    @unittest.skipUnless(NODE, "node not found")
    def test_a_smoother_changed_on_one_side_fails(self):
        real = (REPO / "scripts" / "templates" / "card_surfaces.js").read_text(encoding="utf-8")
        write(self.templates / "card_surfaces.js", real)
        self.assertIn("JavaScript matches Python", ci.check_surface())
        bandwidth = re.search(r"BANDWIDTH:\s*([0-9.]+)", real)
        if not bandwidth:
            self.skipTest("card_surfaces.js no longer sets BANDWIDTH this way")
        write(self.templates / "card_surfaces.js",
              real.replace(bandwidth.group(0), f"BANDWIDTH: {float(bandwidth.group(1)) + 0.02}", 1))
        self.fails(ci.check_surface, "disagree")


@unittest.skipUnless(NODE, "node not found")
class TestJavaScript(MadeUpProject):
    def test_pages_and_script_files_that_parse_pass(self):
        self.assertEqual(ci.check_javascript(), "6 script blocks on 4 pages and 2 script files parse")

    def test_a_bracket_out_of_place_in_a_page_fails_and_names_it(self):
        edit(self.cards / "2025" / "index.html", "JSON.parse(", "JSON.parse((")
        self.fails(ci.check_javascript, "results/xchase/player_cards/2025/index.html do not parse")

    def test_any_script_file_beside_the_pages_is_parsed(self):
        write(self.cards / "build.js", "window.CHASE_BUILD = {oops;\n")
        self.fails(ci.check_javascript, "results/xchase/player_cards/build.js does not parse")

    def test_a_redirect_with_a_broken_script_fails(self):
        write(self.cards / "2026" / "teams.html", '<script>location.replace("index.html#roster"</script>\n')
        self.fails(ci.check_javascript, "2026/teams.html do not parse")


class TestTheCommandLine(MadeUpProject):
    """What the workflow sees: the lines, the annotations and the exit code."""

    def run_main(self, *names, env=None):
        said = io.StringIO()
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
        with mock.patch.dict(os.environ, {**clean, **(env or {})}, clear=True), \
                mock.patch.object(sys, "argv", ["ci_checks.py", *names]), contextlib.redirect_stdout(said):
            code = ci.main()
        return code, said.getvalue()

    def test_passing_checks_exit_0_and_a_skip_does_not_fail(self):
        code, said = self.run_main("pages", "template", "stamp")
        self.assertEqual(code, 0)
        self.assertRegex(said, r"(?m)^ok    pages      seasons 2025, 2026")
        self.assertRegex(said, r"(?m)^skip  stamp ")
        self.assertIn("2 of 3 checks pass; 1 skipped (stamp)", said)

    def test_one_failing_check_exits_1_and_the_rest_still_run(self):
        edit(self.templates / "player_cards.html", "<title>", "<title> ")
        code, said = self.run_main("template", "pitches")
        self.assertEqual(code, 1)
        self.assertRegex(said, r"(?m)^FAIL  template ")
        self.assertRegex(said, r"(?m)^ok    pitches ")
        self.assertIn("1 of 2 checks pass; 1 FAILED (template)", said)

    def test_a_check_that_crashes_is_a_failed_check(self):
        write(self.cards / "seasons.js", "window.CHASE_SEASONS = [2025, oops];\n")
        code, said = self.run_main("site")
        self.assertEqual(code, 1)
        self.assertRegex(said, r"(?m)^FAIL  site ")

    def test_on_github_a_failure_is_annotated_and_the_summary_has_the_table(self):
        summary = self.root / "summary.md"
        (self.cards / "2026" / "pitches.bin").write_bytes(b"")
        code, said = self.run_main("pages", "pitches", env={"GITHUB_ACTIONS": "true",
                                                            "GITHUB_STEP_SUMMARY": str(summary)})
        self.assertEqual(code, 1)
        self.assertRegex(said, r"(?m)^::error title=ci_checks pitches::results|^::error title=ci_checks pitches::2026")
        table = summary.read_text(encoding="utf-8")
        self.assertIn("| pass | `pages` | seasons 2025, 2026 |", table)
        self.assertIn("| **FAIL** | `pitches` |", table)

    def test_a_stale_stamp_fails_a_push_and_only_warns_on_a_pull_request(self):
        write(self.root / "scripts" / "check_live.py", "import sys\nprint('STAMP: not built from HEAD')\nsys.exit(1)\n")
        code, said = self.run_main("stamp", env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "push"})
        self.assertEqual(code, 1)
        self.assertIn("::error title=ci_checks stamp::STAMP: not built from HEAD", said)
        code, said = self.run_main("stamp", env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "pull_request"})
        self.assertEqual(code, 0)
        self.assertIn("::warning title=ci_checks stamp::STAMP: not built from HEAD", said)
        self.assertIn("0 of 1 checks pass; 1 warned (stamp)", said)

    def test_an_unknown_name_is_refused_and_list_names_every_check(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.run_main("nonesuch")
        code, said = self.run_main("--list")
        self.assertEqual(code, 0)
        self.assertEqual([line.split()[0] for line in said.splitlines()], list(ci.CHECKS))


if __name__ == "__main__":
    unittest.main()
