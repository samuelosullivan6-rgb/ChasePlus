"""
Unit tests for the build stamp (scripts/card_site.py) and the live check
(scripts/check_live.py), on a throwaway project folder: no data, no
network, nothing read from or written into this project's results.

Run with:  .venv/bin/python -m unittest tests.test_build_stamp -v
(standard library only; the cases that need git or Node are skipped
without them. The footer case reads scripts/templates/player_cards.html.)
"""

import argparse
import contextlib
import datetime
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import card_site  # noqa: E402
import check_live  # noqa: E402

SOURCE = ["scripts/17_build_player_cards.py", "scripts/templates/player_cards.html"]
STAMP = "results/xchase/player_cards/build.js"
DAY1, DAY2 = datetime.date(2027, 1, 1), datetime.date(2027, 1, 2)


class Project(unittest.TestCase):
    """A throwaway project: two source files and two seasons' pages."""

    def setUp(self):
        self.saved = (card_site.PROJECT_DIR, card_site.CARDS_DIR, card_site.SCRIPTS_DIR)
        self.root = Path(tempfile.mkdtemp()).resolve()
        card_site.PROJECT_DIR = self.root
        card_site.CARDS_DIR = self.root / "results" / "xchase" / "player_cards"
        card_site.SCRIPTS_DIR = self.root / "scripts"
        self.put("scripts/17_build_player_cards.py", "print('cards')\n")
        self.put("scripts/templates/player_cards.html", "<html>/*__DATA__*/</html>\n")
        self.put("index.html", "<html>redirect</html>\n")
        self.put(".nojekyll", "")
        for season in (2025, 2026):
            self.put(f"results/xchase/player_cards/{season}/index.html", f"<html>{season}</html>\n")
            self.put(f"results/xchase/player_cards/{season}/pitches.bin", bytes([season % 256]) * 9)
        self.put("results/xchase/player_cards/seasons.js", "window.CHASE_SEASONS = [2025, 2026];\n")

    def tearDown(self):
        card_site.PROJECT_DIR, card_site.CARDS_DIR, card_site.SCRIPTS_DIR = self.saved
        shutil.rmtree(self.root, ignore_errors=True)

    kept = None     # (a copy of the project as `build` left it, what `build` returned), per class

    def build_once(self, build):
        """Run `build` in this project for the class's first test and give
        the later ones a copy of what it left (its commits included), so
        twenty tests do not each make the same three commits."""
        cls = type(self)
        if cls.kept is None:
            result = build()
            keep = Path(tempfile.mkdtemp())
            shutil.copytree(self.root, keep / "project")
            cls.kept = (keep, result)
        else:
            shutil.rmtree(self.root)
            shutil.copytree(cls.kept[0] / "project", self.root)
        return cls.kept[1]

    @classmethod
    def tearDownClass(cls):
        if cls.kept is not None:
            shutil.rmtree(cls.kept[0], ignore_errors=True)
            cls.kept = None

    def put(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def stamp(self, season=2026, today=DAY1, run="abc"):
        return card_site.write_build_js(season, model_run=run, paths=SOURCE, today=today)

    def stamp_bytes(self):
        return (card_site.CARDS_DIR / card_site.BUILD_JS).read_bytes()

    def edit_stamp(self, old, new):
        """Change the stamp by hand, as nothing in the project does."""
        text = self.stamp_bytes().decode("utf-8")
        self.assertIn(old, text)
        self.put(STAMP, text.replace(old, new))

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                               "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                              cwd=self.root, check=True, capture_output=True, encoding="utf-8").stdout

    def commit_all(self):
        self.git("add", "-A")
        self.git("commit", "-m", "a commit")
        return card_site.git("rev-parse", "HEAD").strip()


class TestHashes(unittest.TestCase):

    def test_blob_sha_is_gits_blob_id(self):
        self.assertEqual(card_site.blob_sha(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(card_site.blob_sha(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_text_files_hash_as_git_stores_them(self):
        self.assertEqual(card_site.blob_sha(b"a\r\nb\r\n", text=True), card_site.blob_sha(b"a\nb\n"))
        self.assertNotEqual(card_site.blob_sha(b"a\r\nb\r\n"), card_site.blob_sha(b"a\nb\n"))

    def test_fingerprint_depends_on_content_and_names_not_order(self):
        one = card_site.fingerprint({"a.py": "1" * 40, "b.py": "2" * 40})
        self.assertEqual(one, card_site.fingerprint({"b.py": "2" * 40, "a.py": "1" * 40}))
        self.assertNotEqual(one, card_site.fingerprint({"a.py": "1" * 40, "b.py": "3" * 40}))
        self.assertNotEqual(one, card_site.fingerprint({"a.py": "1" * 40, "c.py": "2" * 40}))
        self.assertEqual(len(one), 16)


class TestStampWithoutGit(Project):
    """A download without .git, and the college workspace."""

    def test_entry_names_no_commit_and_the_file_reads_back(self):
        entry = self.stamp()
        self.assertEqual((entry["built"], entry["commit"], entry["clean"], entry["model_run"]),
                         ("2027-01-01", None, None, "abc"))
        self.assertEqual(entry["page"], card_site.blob_sha(b"<html>2026</html>\n"))
        self.assertEqual(entry["pitches"], card_site.blob_sha(bytes([2026 % 256]) * 9))
        text = self.stamp_bytes().decode("utf-8")
        self.assertTrue(text.startswith("//"))
        self.assertNotIn("\r", text)
        stamp = card_site.read_build_js()
        self.assertEqual(stamp, card_site.read_build_js(text))
        self.assertEqual(stamp["seasons"], {"2026": entry})
        self.assertIsNone(stamp["repo"])
        self.assertEqual(stamp["source_files"], SOURCE)

    def test_the_default_day_is_todays_in_utc(self):
        entry = card_site.write_build_js(2026, paths=SOURCE)
        now = datetime.datetime.now(datetime.timezone.utc).date()
        self.assertIn(entry["built"], {now.isoformat(), (now - datetime.timedelta(days=1)).isoformat()})

    def test_a_rebuild_that_changes_nothing_leaves_the_file_as_it_was(self):
        self.stamp(2025)
        self.stamp(2026)
        before = self.stamp_bytes()
        self.stamp(2025, today=DAY2)
        self.stamp(2026, today=DAY2)
        self.assertEqual(self.stamp_bytes(), before)

    def test_a_changed_page_source_or_model_run_is_a_new_entry(self):
        first = self.stamp()
        self.put("results/xchase/player_cards/2026/index.html", "<html>2026, reworded</html>\n")
        second = self.stamp(today=DAY2)
        self.assertEqual(second["built"], "2027-01-02")
        self.assertNotEqual(second["page"], first["page"])
        self.assertEqual(second["source"], first["source"])
        self.put("scripts/17_build_player_cards.py", "print('cards, changed')\n")
        self.assertNotEqual(self.stamp()["source"], first["source"])
        self.assertEqual(self.stamp(run="other")["model_run"], "other")
        self.put("results/xchase/player_cards/2026/pitches.bin", b"\x01" * 9)
        self.assertNotEqual(self.stamp()["pitches"], first["pitches"])

    def test_a_page_written_with_crlf_has_the_id_of_the_same_page_with_lf(self):
        # no git here, so the id is computed with LF line endings (in a checkout git is asked)
        lf = self.stamp()["page"]
        self.put("results/xchase/player_cards/2026/index.html", "<html>2026</html>\r\n")
        self.assertEqual(self.stamp()["page"], lf)

    def test_one_season_rebuilt_leaves_the_other_entry_alone(self):
        old = self.stamp(2025)
        self.stamp(2026, today=DAY2)
        self.assertEqual(card_site.read_build_js()["seasons"]["2025"], old)

    def test_a_season_whose_page_is_gone_leaves_the_stamp(self):
        self.stamp(2025)
        shutil.rmtree(card_site.CARDS_DIR / "2025")
        self.stamp(2026)
        self.assertEqual(list(card_site.read_build_js()["seasons"]), ["2026"])

    def test_an_unreadable_stamp_reads_as_none_and_is_replaced(self):
        self.assertEqual(card_site.read_build_js("window.CHASE_BUILD = {oops};"), {})
        self.assertEqual(card_site.read_build_js("window.CHASE_BUILD = {\"seasons\": 3};"), {})
        self.assertEqual(card_site.read_build_js("nothing here"), {})
        self.put(STAMP, "window.CHASE_BUILD = {oops};")
        self.stamp()
        self.assertEqual(list(card_site.read_build_js()["seasons"]), ["2026"])

    def test_describe_build(self):
        entry = {"built": "2026-12-05", "commit": "dad5021" + "0" * 33, "clean": True, "source": "0c95bd40d8bf418e"}
        self.assertEqual(card_site.describe_build(entry),
                         "built 2026-12-05 from commit dad5021 (source 0c95bd40d8bf418e)")
        self.assertEqual(card_site.describe_build(dict(entry, clean=False)),
                         "built 2026-12-05 from commit dad5021 plus uncommitted source (source 0c95bd40d8bf418e)")
        self.assertEqual(card_site.describe_build(dict(entry, commit=None, clean=None)),
                         "built 2026-12-05 (source 0c95bd40d8bf418e)")


class TestSourceFiles(Project):
    """What counts as the source of a page: found, not listed by hand."""

    def setUp(self):
        super().setUp()
        self.script = self.root / "scripts" / "17_build_player_cards.py"
        self.put("scripts/17_build_player_cards.py",
                 "import json\nimport helper\nfrom styles import THEMES\n\n"
                 "def draw():\n    import lazy_helper\n    import contourpy\n")
        self.put("scripts/helper.py", "import deep\nimport numpy\n")
        self.put("scripts/deep.py", "import helper\n")          # a cycle must not loop
        self.put("scripts/styles.py", "THEMES = ()\n")
        self.put("scripts/lazy_helper.py", "")
        self.put("scripts/unrelated.py", "")                     # nobody imports it
        self.put("scripts/templates/card_surfaces.js", "// math\n")

    def test_the_step_what_it_imports_and_the_two_templates(self):
        self.assertEqual(card_site.source_files(self.script), [
            "scripts/17_build_player_cards.py", "scripts/deep.py", "scripts/helper.py", "scripts/lazy_helper.py",
            "scripts/styles.py", "scripts/templates/card_surfaces.js", "scripts/templates/player_cards.html"])

    def test_a_stray_file_in_templates_is_not_source(self):
        self.put("scripts/templates/.DS_Store", b"\x00\x00\x00\x01Bud1")       # Finder opened the folder
        self.put("scripts/templates/notes.txt", "not a template\n")
        listed = card_site.source_files(self.script)
        self.assertNotIn("scripts/templates/.DS_Store", listed)
        self.assertNotIn("scripts/templates/notes.txt", listed)
        self.assertEqual(len(listed), 7)

    def test_a_module_loaded_from_scripts_is_source(self):
        # loaded some way the import statements do not show
        self.put("scripts/loaded_by_name.py", "VALUE = 1\n")
        spec = importlib.util.spec_from_file_location("loaded_by_name", self.root / "scripts" / "loaded_by_name.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertNotIn("scripts/loaded_by_name.py", card_site.source_files(self.script))
        sys.modules["loaded_by_name"] = module
        try:
            self.assertIn("scripts/loaded_by_name.py", card_site.source_files(self.script))
        finally:
            del sys.modules["loaded_by_name"]

    def test_the_stamp_uses_this_list_when_none_is_given(self):
        saved = sys.modules["__main__"]
        sys.modules["__main__"] = argparse.Namespace(__file__=str(self.script))    # as if step 17 were running
        try:
            card_site.write_build_js(2026, today=DAY1)
        finally:
            sys.modules["__main__"] = saved
        self.assertEqual(card_site.read_build_js()["source_files"], card_site.source_files(self.script))

    @unittest.skipUnless(shutil.which("git"), "git is not installed")
    def test_a_finder_file_does_not_make_the_build_unclean(self):
        # the critique's case: with every file in templates/ taken as source, this build read
        # "uncommitted source" and --local failed for good, and no rebuild cured it
        self.put(".gitignore", ".DS_Store\n")
        self.git("init", "-q")
        head = self.commit_all()
        self.put("scripts/templates/.DS_Store", b"\x00\x00\x00\x01Bud1")
        for season in (2025, 2026):
            entry = card_site.write_build_js(season, paths=card_site.source_files(self.script), today=DAY1)
        self.assertEqual((entry["commit"], entry["clean"]), (head, True))
        new = self.commit_all()
        self.assertEqual(check_live.stamp_report("HEAD", new, check_live.site_files(new))[1], [])

    @unittest.skipUnless(shutil.which("git"), "git is not installed")
    def test_a_module_git_ignores_is_not_source(self):
        self.put(".gitignore", "scripts/lazy_helper.py\n")
        self.git("init", "-q")
        self.commit_all()
        listed = card_site.source_files(self.script)
        self.assertNotIn("scripts/lazy_helper.py", listed)
        self.assertIn("scripts/helper.py", listed)


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class TestStampInACheckout(Project):

    def setUp(self):
        super().setUp()
        self.git("init", "-q")
        self.head = self.commit_all()

    def report(self, commit):
        return check_live.stamp_report("HEAD", commit, check_live.site_files(commit))

    def test_built_from_a_commit(self):
        entry = self.stamp()
        self.assertEqual((entry["commit"], entry["clean"]), (self.head, True))
        self.assertEqual(entry["page"], card_site.blob_sha(b"<html>2026</html>\n"))
        self.assertEqual(card_site.read_build_js()["repo"], card_site.REPO_URL)

    def test_built_from_uncommitted_source_then_committed_with_it(self):
        self.put("scripts/templates/player_cards.html", "<html><!-- new footer -->/*__DATA__*/</html>\n")
        self.stamp(2025)
        entry = self.stamp()
        self.assertEqual((entry["commit"], entry["clean"]), (self.head, False))
        new_head = self.commit_all()          # the source, the pages and the stamp in one commit
        lines, problems = self.report(new_head)
        self.assertEqual(problems, [])
        self.assertEqual(lines, [f"stamp: 2025, 2026 built 2027-01-01 from commit {self.head[:7]} "
                                 f"plus uncommitted source (source {entry['source']})"])
        # a later rebuild from that commit, changing no page, changes nothing: the entry keeps
        # the day its bytes were built and the commit that build started from
        before = self.stamp_bytes()
        self.assertEqual(self.stamp(2025, today=DAY2), card_site.read_build_js()["seasons"]["2025"])
        self.assertEqual(self.stamp(today=DAY2), entry)
        self.assertEqual(self.stamp_bytes(), before)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_source_committed_without_a_rebuild_is_reported(self):
        self.stamp(2025)
        self.stamp(2026)
        self.commit_all()
        self.put("scripts/17_build_player_cards.py", "print('cards, changed')\n")
        head = self.commit_all()
        _, problems = self.report(head)
        self.assertEqual(len(problems), 2)
        self.assertIn("was not built from the source in HEAD", problems[0])

    def test_a_source_file_gone_from_the_commit_is_reported(self):
        self.stamp(2025)
        self.stamp(2026)
        self.commit_all()
        (self.root / "scripts" / "templates" / "player_cards.html").unlink()
        head = self.commit_all()
        _, problems = self.report(head)
        self.assertEqual(problems, ["the stamp lists source that is not in HEAD "
                                    "(scripts/templates/player_cards.html): run step 22"])

    def test_a_page_committed_without_its_stamp_is_reported(self):
        self.stamp(2025)
        self.stamp(2026)
        self.commit_all()
        self.put("results/xchase/player_cards/2026/index.html", "<html>2026, reworded</html>\n")
        head = self.commit_all()
        _, problems = self.report(head)
        self.assertEqual(len(problems), 1)
        self.assertIn("2026 stamp does not describe the committed index.html", problems[0])

    def test_a_season_without_a_stamp_is_reported(self):
        self.stamp(2026)
        head = self.commit_all()
        _, problems = self.report(head)
        self.assertEqual(problems, ["the 2025 page has no stamp: run step 22"])

    def test_a_stamp_that_lists_no_source_is_reported(self):
        # without the list nothing can be said about the source, and that is not "built from the commit's source"
        self.stamp(2025)
        self.stamp(2026)
        for emptied in ("[]", "null", '"scripts"', "[3]"):
            self.edit_stamp(json.dumps(SOURCE), emptied)
            self.put("scripts/17_build_player_cards.py", f"print('cards, changed for {emptied}')\n")
            _, problems = self.report(self.commit_all())
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("the stamp lists no source files", problems[0])
            self.edit_stamp(f'"source_files": {emptied}', f'"source_files": {json.dumps(SOURCE)}')

    def test_a_season_entry_that_is_not_an_entry_is_reported(self):
        self.stamp(2025)
        self.stamp(2026)
        self.edit_stamp('"2025": {', '"2024": 3,\n"2025": {')
        lines, problems = self.report(self.commit_all())
        self.assertEqual(problems, ["the 2024 stamp is unreadable: run step 22"])
        self.assertEqual(len(lines), 1)                 # the two readable entries, described together
        self.assertIn("stamp: 2025, 2026 built", lines[0])
        # and a commit id that is not text is described, not a crash
        self.assertEqual(card_site.describe_build({"built": "2027-01-01", "commit": 1234567890, "clean": True,
                                                   "source": "ab"}), "built 2027-01-01 from commit 1234567 (source ab)")

    def test_a_folder_inside_the_checkout_is_not_the_checkout(self):
        # the college workspace is college/<name>/ inside this repository
        card_site.PROJECT_DIR = self.root / "results"
        self.assertIsNone(card_site.head_commit())

    def test_in_a_checkout_the_ids_are_the_ones_git_would_commit(self):
        # a clone that stores LF and checks out CRLF (the Windows PC with core.autocrlf)
        self.git("config", "core.autocrlf", "true")
        self.put("results/xchase/player_cards/2026/index.html", "<html>2026</html>\r\n")
        entry = self.stamp()
        self.assertEqual(entry["page"], card_site.blob_sha(b"<html>2026</html>\n"))
        self.assertEqual(entry["pitches"], card_site.blob_sha(bytes([2026 % 256]) * 9))


class Pretend(check_live.Site):
    """A site that serves a commit's files from a throwaway repository."""

    def __init__(self, root, commit, missing=(), status=None):
        super().__init__("https://example.invalid/site/")
        self.root, self.commit, self.missing, self.status = root, commit, missing, status
        self.asked = []

    def ask(self, method, path):
        self.asked.append((method, path))
        if self.status:
            raise check_live.CouldNotCheck(f"{method} {path}: HTTP {self.status}")
        run = subprocess.run(["git", "show", f"{self.commit}:{path}"], cwd=self.root, capture_output=True)
        if run.returncode or path in self.missing:
            return 404, (b"" if method == "GET" else None), None
        return 200, (run.stdout if method == "GET" else None), len(run.stdout)


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class TestLiveComparison(Project):
    """check_live against a pretend site that serves a commit's files."""

    def setUp(self):
        super().setUp()
        self.old, self.new = self.build_once(self.two_commits)

    def two_commits(self):
        self.git("init", "-q")
        self.stamp(2025)
        self.stamp(2026)
        old = self.commit_all()
        self.put("results/xchase/player_cards/2026/index.html", "<html>2026, reworded and longer</html>\n")
        self.stamp(2026, today=DAY2)
        return old, self.commit_all()

    def site_serving(self, commit, missing=()):
        return Pretend(self.root, commit, missing)

    def test_the_site_files_are_the_web_files(self):
        files = check_live.site_files(self.new)
        self.assertIn("index.html", files)
        self.assertIn(".nojekyll", files)
        self.assertIn(STAMP, files)
        self.assertIn("results/xchase/player_cards/2026/pitches.bin", files)
        self.assertNotIn("scripts/17_build_player_cards.py", files)

    def test_the_findings_page_is_a_site_file(self):
        page = "results/xchase/findings/index.html"
        self.put(page, "<html>findings</html>\n")
        self.put("results/xchase/findings.csv", "not served as a page\n")
        commit = self.commit_all()
        self.assertEqual(set(check_live.site_files(commit)) - set(check_live.site_files(self.new)), {page})
        differences, _, _ = check_live.compare(self.site_serving(self.new), check_live.site_files(commit), full=False)
        self.assertEqual([path for path, _ in differences], [page])

    def test_a_site_serving_the_commit_matches(self):
        differences, live, (by_content, by_size) = check_live.compare(
            self.site_serving(self.new), check_live.site_files(self.new), full=False)
        self.assertEqual(differences, [])
        self.assertEqual((by_content, by_size), (len(live), 0))     # every file here is small

    def test_a_site_serving_an_older_commit_differs_and_is_placed(self):
        files = check_live.site_files(self.new)
        differences, live, _ = check_live.compare(self.site_serving(self.old), files, full=False)
        self.assertEqual([path for path, _ in differences], ["results/xchase/player_cards/2026/index.html", STAMP])
        self.assertEqual(check_live.commit_live_matches(self.new, live)[1], 1)

    def test_large_files_are_compared_by_size_unless_full(self):
        files = check_live.site_files(self.new)
        saved, check_live.SMALL = check_live.SMALL, 20
        try:
            site = self.site_serving(self.old)
            differences, live, (by_content, by_size) = check_live.compare(site, files, full=False)
            self.assertIn(("HEAD", "results/xchase/player_cards/2026/index.html"), site.asked)
            self.assertIn("size differs", dict(differences)["results/xchase/player_cards/2026/index.html"])
            self.assertGreater(by_size, 0)
            self.assertEqual(check_live.commit_live_matches(self.new, live)[1], 1)
            site = self.site_serving(self.old)
            differences, _, (by_content, by_size) = check_live.compare(site, files, full=True)
            self.assertEqual(by_size, 0)
            self.assertNotIn("HEAD", [method for method, _ in site.asked])
            self.assertIn("content differs", dict(differences)["results/xchase/player_cards/2026/index.html"])
        finally:
            check_live.SMALL = saved

    def test_a_missing_file_is_a_difference(self):
        files = check_live.site_files(self.new)
        differences, live, _ = check_live.compare(self.site_serving(self.new, missing=(".nojekyll",)), files, full=False)
        self.assertEqual(differences, [(".nojekyll", "not found on the live site (HTTP 404)")])
        self.assertIsNone(live[".nojekyll"])

    def test_a_size_answer_without_a_length_falls_back_to_the_content(self):
        files = check_live.site_files(self.new)
        saved, check_live.SMALL = check_live.SMALL, 20

        class NoLength(Pretend):
            def ask(self, method, path):
                status, body, _ = super().ask(method, path)
                return status, body, None

        try:
            site = NoLength(self.root, self.new)
            differences, _, (by_content, by_size) = check_live.compare(site, files, full=False)
            self.assertEqual((differences, by_size), ([], 0))
            self.assertEqual(by_content, len(files))
        finally:
            check_live.SMALL = saved


class Connection:
    """An http.client connection that answers every request the same way."""

    def __init__(self, status, headers=None, body=b""):
        self.status, self.headers, self.body = status, headers or {}, body

    def request(self, method, target, headers=None):
        self.sent = (method, target, headers)

    def getresponse(self):
        return self

    def read(self):
        return self.body

    def getheader(self, name):
        return self.headers.get(name)


class TestSiteAnswers(unittest.TestCase):
    """Only 'here it is' and 'not found' are answers about a file."""

    def site(self, status, headers=None, body=b""):
        site = check_live.Site("https://example.invalid/site/")
        site.conn = Connection(status, headers, body)
        return site

    def test_a_file_and_a_missing_file(self):
        site = self.site(200, {"Content-Length": "5", "Age": "12", "Last-Modified": "then"}, b"hello")
        self.assertEqual(site.ask("GET", "a b.js"), (200, b"hello", 5))
        self.assertEqual(site.conn.sent[:2], ("GET", "/site/a%20b.js"))
        self.assertEqual(sorted(site.conn.sent[2]), ["Accept", "User-Agent"])      # no cookie, no token, no encoding
        self.assertEqual((site.deployed, site.age), ("then", 12))
        self.assertEqual(self.site(200, {"Content-Length": "9"}).ask("HEAD", "pitches.bin"), (200, None, 9))
        self.assertEqual(self.site(404).ask("GET", "new.js"), (404, b"", None))

    def test_any_other_answer_could_not_be_checked(self):
        for status in (301, 304, 403, 429, 500, 503):
            with self.assertRaises(check_live.CouldNotCheck, msg=status):
                self.site(status).ask("GET", "index.html")

    def test_a_site_that_is_not_https_could_not_be_checked(self):
        with self.assertRaises(check_live.CouldNotCheck) as raised:
            check_live.Site("http://example.invalid/")
        self.assertFalse(raised.exception.again)


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class TestExitCodes(Project):
    """check_live.run() from the command line's arguments to the exit code
    and the last line printed, with a pretend site and no real waiting.
    Three commits: `first` has no stamp, `old` and `new` have one each."""

    def setUp(self):
        super().setUp()
        self.first, self.old, self.new = self.build_once(self.three_commits)
        self.sites, self.lines, self.sleeps = [], [], []

    def three_commits(self):
        self.git("init", "-q", "-b", "main")
        first = self.commit_all()
        self.stamp(2025)
        self.stamp(2026)
        old = self.commit_all()
        self.put("results/xchase/player_cards/2026/index.html", "<html>2026, reworded and longer</html>\n")
        self.put("results/xchase/player_cards/2026/teams.html", "<html>roster</html>\n")    # a new small file
        self.stamp(2026, today=DAY2)
        return first, old, self.commit_all()

    def run_check(self, *argv, serving=None, sites=None):
        """Exit code of `check_live.py --no-remote <argv>`. serving: the
        commit the pretend site serves; sites: one pretend site per look."""
        parser_args = check_live.parse_args(["--no-remote", *argv])
        queue = list(sites) if sites else None

        def site_class(url):
            site = queue.pop(0) if queue else Pretend(self.root, serving or self.new)
            self.sites.append(site)
            return site

        self.clock = 0.0

        def sleep(seconds):
            self.sleeps.append(seconds)
            self.clock += seconds

        return check_live.run(parser_args, out=self.lines.append, site_class=site_class,
                              sleep=sleep, clock=lambda: self.clock)

    def asked(self):
        return [request for site in self.sites for request in site.asked]

    # --- the live site ---

    def test_the_site_serves_the_commit(self):
        self.assertEqual(self.run_check(), check_live.OK)
        self.assertEqual(self.lines[-1], f"OK: the live site is serving main ({self.new[:7]})")
        self.assertEqual(self.asked()[0], ("GET", STAMP))                       # the stamp is asked for first
        self.assertEqual(len(self.asked()), len(check_live.site_files(self.new)))
        self.assertEqual(self.sleeps, [])

    def test_the_site_serves_an_older_build(self):
        self.assertEqual(self.run_check(serving=self.old), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith("DIFFERENT: the live site is serving another build"), self.lines[-1])
        self.assertEqual(self.asked(), [("GET", STAMP)])                        # and nothing else is asked for
        text = "\n".join(self.lines)
        self.assertIn(f"live stamp: 2025, 2026 built 2027-01-01 from commit {self.first[:7]}", text)
        self.assertIn(f"the live site matches main as of {self.old[:7]}", text)
        self.assertIn("1 site commit(s) back", text)

    def test_the_site_is_older_than_the_stamp(self):
        self.assertEqual(self.run_check(serving=self.first), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith("DIFFERENT: the live site is not serving main"), self.lines[-1])
        self.assertIn("2 site commit(s) back", "\n".join(self.lines))
        # only files the site had before the stamp existed were asked for: not the new teams.html
        older = set(check_live.site_files(self.first))
        self.assertEqual({path for _, path in self.asked()} - {STAMP}, older)
        self.assertNotIn("results/xchase/player_cards/2026/teams.html", older)

    def test_the_cdn_still_answers_not_found_for_the_new_stamp(self):
        site = Pretend(self.root, self.new, missing=(STAMP, "results/xchase/player_cards/2026/teams.html"))
        self.assertEqual(self.run_check(sites=[site]), check_live.DIFFERENT)
        self.assertEqual(self.lines[-1], f"DIFFERENT: the live site serves main ({self.new[:7]}) except the build stamp "
                                         f"({STAMP}), which it answers 'not found' for; 1 other new file(s) were not "
                                         "asked for")
        text = "\n".join(self.lines)
        # 2026/index.html is older than the stamp, this build changed it, and it is served as the commit has it
        self.assertIn("1 of them changed by this build, so the deploy has happened", text)
        self.assertIn("goes on answering 'not found'", text)
        self.assertNotIn("Pages is not publishing", text)
        self.assertNotIn(("GET", "results/xchase/player_cards/2026/teams.html"), site.asked)

    def test_no_stamp_and_older_files_the_build_did_not_change_do_not_show_a_deploy(self):
        # `old` added the stamp and changed no older file: a site still serving `first` looks the same
        self.assertEqual(self.run_check("--ref", self.old, serving=self.first), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith(f"DIFFERENT: the live site has no build stamp ({STAMP}: not found), "
                                                  f"so it is not serving {self.old[:7]}; the 7 older files are"),
                        self.lines[-1])
        text = "\n".join(self.lines)
        self.assertNotIn("the deploy has happened", text)
        self.assertIn(f"the live site matches {self.old[:7]} as of {self.first[:7]}", text)
        self.assertIn("Pages is not publishing", text)

    def first_stamped_build(self):
        """A commit on `first` that adds the stamp and rewords a page, as
        the first push of the stamp does (the template gains the footer's
        lines). Returns (it, the page)."""
        self.git("checkout", "-q", "-b", "stamped", self.first)
        page = "results/xchase/player_cards/2026/index.html"
        self.put(page, "<html>2026, with a footer</html>\n")
        self.stamp(2025)
        self.stamp(2026)
        return self.commit_all(), page

    def test_the_first_stamp_is_not_asked_for_before_the_site_has_the_build(self):
        build, page = self.first_stamped_build()
        self.assertEqual(self.run_check("--ref", build, "--wait", "60", serving=self.first), check_live.DIFFERENT)
        self.assertEqual(self.sleeps, [30, 30])
        self.assertEqual(self.sites[0].asked, [("GET", page)])                  # a waiting look is one request
        self.assertNotIn(("GET", STAMP), self.asked())                          # never the stamp, in three looks
        self.assertNotIn("results/xchase/player_cards/build.js: not found", "\n".join(self.lines))
        self.assertEqual(self.lines[-1], f"DIFFERENT: the live site is not serving {build[:7]}: {page} is not the "
                                         "commit's (the build stamp, new in this build, was not asked for)")
        text = "\n".join(self.lines)
        self.assertIn(f"the live site matches {build[:7]} as of {self.first[:7]} (", text)
        self.assertIn("), 1 site commit(s) back", text)
        self.assertIn("Pages is not publishing", text)

    def test_the_first_stamp_is_asked_for_once_an_older_file_is_the_builds(self):
        build, page = self.first_stamped_build()
        self.assertEqual(self.run_check("--ref", build, serving=build), check_live.OK)
        self.assertEqual(self.asked()[:2], [("GET", page), ("GET", STAMP)])
        self.lines.clear()
        # and when the CDN then answers "not found" for it, that is what is said
        site = Pretend(self.root, build, missing=(STAMP,))
        self.assertEqual(self.run_check("--ref", build, sites=[site]), check_live.DIFFERENT)
        self.assertEqual(self.lines[-1], f"DIFFERENT: the live site serves {build[:7]} except the build stamp "
                                         f"({STAMP}), which it answers 'not found' for")
        self.assertIn("so the deploy has happened", "\n".join(self.lines))

    def test_a_stamp_the_build_did_not_change_does_not_show_a_deploy(self):
        # a commit that changes only a site file the stamp does not cover: the site serving the
        # build before it already serves this commit's stamp
        self.put("results/xchase/player_cards/seasons.js", "window.CHASE_SEASONS = [2025, 2026, 2027];\n")
        head = self.commit_all()
        self.assertEqual(self.run_check(serving=self.new), check_live.DIFFERENT)
        self.assertEqual(self.lines[-1], f"DIFFERENT: 1 of 9 files on the live site are not the ones in main ({head[:7]})")
        text = "\n".join(self.lines)
        self.assertNotIn("the deploy has happened", text)
        self.assertIn(f"the live site matches main as of {self.new[:7]} (", text)
        self.assertIn("), 1 site commit(s) back", text)
        self.assertIn("Pages is not publishing", text)

    def test_the_stamp_is_served_but_a_file_is_still_the_old_copy(self):
        class Mixed(Pretend):
            def ask(inner, method, path):
                inner.commit = self.old if path.endswith("2026/index.html") else self.new
                return super().ask(method, path)

        self.assertEqual(self.run_check(sites=[Mixed(self.root, self.new)]), check_live.DIFFERENT)
        self.assertEqual(self.lines[-1], f"DIFFERENT: 1 of 9 files on the live site are not the ones in main ({self.new[:7]})")
        self.assertIn("so the deploy has happened", "\n".join(self.lines))

    def test_a_commit_without_a_stamp_is_compared_file_by_file(self):
        self.assertEqual(self.run_check("--ref", self.first, serving=self.first), check_live.OK)
        self.assertTrue(self.lines[-1].startswith("OK: the live site is serving"))
        self.assertIn("NOTE:", "\n".join(self.lines))
        self.lines.clear()
        self.assertEqual(self.run_check("--ref", self.first, "--strict", serving=self.first), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith("STAMP: the live site is serving"), self.lines[-1])

    def test_the_site_could_not_be_read(self):
        self.assertEqual(self.run_check(sites=[Pretend(self.root, self.new, status=503)]), check_live.COULD_NOT)
        self.assertTrue(self.lines[-1].startswith("COULD NOT CHECK: "), self.lines[-1])
        self.assertIn("HTTP 503", self.lines[-1])

    def test_no_such_commit_could_not_be_checked_and_waiting_does_not_help(self):
        self.assertEqual(self.run_check("--ref", "nowhere", "--wait", "900"), check_live.COULD_NOT)
        self.assertTrue(self.lines[-1].startswith("COULD NOT CHECK: no commit 'nowhere'"), self.lines[-1])
        self.assertEqual((self.sleeps, self.sites), ([], []))

    def test_an_error_nobody_foresaw_still_ends_on_an_answer(self):
        def broken(*args):
            raise AttributeError("'int' object has no attribute 'get'")

        saved, check_live.stamp_report = check_live.stamp_report, broken
        try:
            with contextlib.redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(self.run_check("--local", "--ref", "HEAD", "--wait", "900"), check_live.COULD_NOT)
        finally:
            check_live.stamp_report = saved
        self.assertTrue(self.lines[-1].startswith("COULD NOT CHECK: the check itself failed (AttributeError"), self.lines[-1])
        self.assertIn("Traceback", stderr.getvalue())
        self.assertEqual(self.sleeps, [])                                       # --local: asking again changes nothing

    def test_a_commit_origin_has_moved_past_is_looked_for_once(self):
        self.git("update-ref", "refs/remotes/origin/main", self.new)
        self.assertEqual(self.run_check("--ref", self.old, "--wait", "900", serving=self.new), check_live.DIFFERENT)
        self.assertEqual((self.sleeps, len(self.sites)), ([], 1))               # one look, no waiting
        self.assertIn("the live site will not come to serve", "\n".join(self.lines))
        self.assertTrue(self.lines[-1].startswith("DIFFERENT: the live site is serving another build"), self.lines[-1])

    def test_a_commit_origin_is_past_with_the_same_site_files_is_waited_for(self):
        self.put("README.md", "not a site file\n")
        self.git("update-ref", "refs/remotes/origin/main", self.commit_all())
        sites = [Pretend(self.root, self.old), Pretend(self.root, self.new)]
        self.assertEqual(self.run_check("--ref", self.new, "--wait", "900", sites=sites), check_live.OK)
        self.assertEqual(self.sleeps, [30])
        self.assertIn("1 commit(s) ahead of", "\n".join(self.lines))
        self.assertNotIn("will not come to serve", "\n".join(self.lines))

    def test_a_commit_that_is_not_pushed_is_not_looked_for(self):
        self.git("update-ref", "refs/remotes/origin/main", self.old)
        self.assertEqual(self.run_check("--wait", "900"), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith(f"DIFFERENT: main ({self.new[:7]}) is not pushed"), self.lines[-1])
        self.assertIn("1 commit(s) NOT PUSHED", "\n".join(self.lines))
        self.assertEqual((self.sleeps, self.sites), ([], []))                   # no request, no waiting

    def test_the_default_commit_is_main_and_ref_names_another(self):
        self.git("checkout", "-q", "-b", "work")
        self.put("results/xchase/player_cards/2025/index.html", "<html>2025, on a branch</html>\n")
        work = self.commit_all()
        self.assertEqual(self.run_check("--local"), check_live.OK)
        self.assertIn(f"main ({self.new[:7]})", self.lines[-1])
        self.assertEqual(self.run_check("--local", "--ref", "HEAD"), check_live.DIFFERENT)
        self.assertIn(f"HEAD ({work[:7]})", self.lines[-1])

    # --- --local ---

    def test_local_with_a_good_stamp(self):
        self.assertEqual(self.run_check("--local", "--ref", "HEAD"), check_live.OK)
        self.assertEqual(self.lines[-1], f"OK: the build stamp describes HEAD ({self.new[:7]}): every page is the "
                                         "one committed, built from the commit's source")
        self.assertEqual(self.sites, [])

    def test_local_with_source_committed_without_a_rebuild(self):
        self.put("scripts/17_build_player_cards.py", "print('cards')  # a comment\n")
        head = self.commit_all()
        self.assertEqual(self.run_check("--local", "--ref", "HEAD"), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith(f"STAMP: the build stamp does not describe HEAD ({head[:7]}): "
                                                  "the 2025 page was not built from the source in HEAD"), self.lines[-1])
        self.assertTrue(self.lines[-1].endswith("run step 22 (and 1 more)"), self.lines[-1])
        self.assertEqual(self.sites, [])

    def test_local_with_a_stamp_that_lists_no_source(self):
        # the reviewer's case: the list emptied by hand, the source changed and committed without a rebuild
        self.edit_stamp(json.dumps(SOURCE), "[]")
        self.put("scripts/17_build_player_cards.py", "print('changed')\n")
        head = self.commit_all()
        self.assertEqual(self.run_check("--local", "--ref", "HEAD"), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith(f"STAMP: the build stamp does not describe HEAD ({head[:7]}): "
                                                  "the stamp lists no source files"), self.lines[-1])

    def test_local_with_a_season_entry_that_is_not_an_entry(self):
        self.edit_stamp('"2025": {', '"2024": 3,\n"2025": {')
        head = self.commit_all()
        self.assertEqual(self.run_check("--local", "--ref", "HEAD"), check_live.DIFFERENT)
        self.assertEqual(self.lines[-1], f"STAMP: the build stamp does not describe HEAD ({head[:7]}): "
                                         "the 2024 stamp is unreadable: run step 22")

    def test_local_without_a_stamp(self):
        self.assertEqual(self.run_check("--local", "--ref", self.first), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith("STAMP: "), self.lines[-1])
        self.assertIn("has no build stamp", self.lines[-1])

    def test_strict_fails_a_live_site_whose_stamp_does_not_describe_the_commit(self):
        self.put("scripts/17_build_player_cards.py", "print('cards')  # a comment\n")
        head = self.commit_all()
        self.assertEqual(self.run_check(serving=head), check_live.OK)           # the question is about the live site
        self.assertTrue(self.lines[-1].startswith("OK: "))
        self.assertEqual(self.run_check("--strict", serving=head), check_live.DIFFERENT)
        self.assertTrue(self.lines[-1].startswith(f"STAMP: the live site is serving main ({head[:7]}), but"), self.lines[-1])

    # --- --wait ---

    def test_wait_returns_yes_when_a_later_look_matches(self):
        sites = [Pretend(self.root, self.old), Pretend(self.root, self.old), Pretend(self.root, self.new)]
        self.assertEqual(self.run_check("--wait", "900", sites=sites), check_live.OK)
        self.assertEqual(self.sleeps, [30, 30])
        self.assertTrue(self.lines[-1].startswith("OK: "))
        self.assertEqual([site.asked for site in sites[:2]], [[("GET", STAMP)]] * 2)    # a waiting look is one request
        self.assertNotIn("Pages is not publishing", "\n".join(self.lines))

    def test_wait_survives_a_look_that_could_not_be_made(self):
        sites = [Pretend(self.root, self.old), Pretend(self.root, self.new, status=503), Pretend(self.root, self.new)]
        self.assertEqual(self.run_check("--wait", "900", sites=sites), check_live.OK)
        self.assertEqual(self.sleeps, [30, 30])
        self.assertIn("COULD NOT CHECK", "\n".join(self.lines))
        self.assertTrue(self.lines[-1].startswith("OK: "))

    def test_wait_runs_out(self):
        self.assertEqual(self.run_check("--wait", "90", serving=self.old), check_live.DIFFERENT)
        self.assertEqual(self.sleeps, [30, 30, 30])                             # looks at 0, 30, 60 and 90 s
        self.assertTrue(self.lines[-1].startswith("DIFFERENT: "))
        self.assertIn("Pages is not publishing", "\n".join(self.lines))          # the last look says what to do
        self.lines.clear()
        self.sleeps.clear()
        sites = [Pretend(self.root, self.old)] + [Pretend(self.root, self.new, status=503)] * 3
        self.assertEqual(self.run_check("--wait", "90", sites=sites), check_live.COULD_NOT)
        self.assertTrue(self.lines[-1].startswith("COULD NOT CHECK: "))

    def test_wait_with_full_compares_by_content_only_once_the_quick_way_says_yes(self):
        saved, check_live.SMALL = check_live.SMALL, 20
        try:
            self.assertEqual(self.run_check("--wait", "900", "--full"), check_live.OK)
            methods = [method for method, _ in self.asked()]
            self.assertIn("HEAD", methods)
            last_head = len(methods) - 1 - methods[::-1].index("HEAD")
            self.assertEqual(set(methods[last_head + 1:]), {"GET"})
            # each file that was only asked about is then fetched; the small ones were compared by content already
            self.assertEqual(len(methods[last_head + 1:]), methods.count("HEAD"))
            self.assertIn("compared 9 files: 9 by content, 0 by size", "\n".join(self.lines))
        finally:
            check_live.SMALL = saved

    def test_wait_with_full_does_not_fetch_again_what_already_matched(self):
        seasons, page = "results/xchase/player_cards/seasons.js", "results/xchase/player_cards/2026/index.html"

        class StaleCopy(Pretend):       # the CDN's copy of seasons.js: the same size, other bytes
            def ask(inner, method, path):
                status, body, length = super().ask(method, path)
                return status, (body.replace(b"2025", b"1925") if body and path == seasons else body), length

        saved, check_live.SMALL = check_live.SMALL, 20
        try:
            sites = [StaleCopy(self.root, self.new), Pretend(self.root, self.new)]
            self.assertEqual(self.run_check("--wait", "900", "--full", sites=sites), check_live.OK)
            self.assertEqual(self.sleeps, [30])
            first, second = ([path for method, path in site.asked if method == "GET"] for site in sites)
            self.assertIn(page, first)
            self.assertIn(seasons, second)              # the one that differed is fetched again
            self.assertNotIn(page, second)              # the ones that matched are only asked about
            self.assertNotIn("index.html", second)
            self.assertIn(("HEAD", page), sites[1].asked)
            self.assertIn("compared 9 files: 9 by content, 0 by size (2 of them by content in an earlier look, "
                          "the same size now)", "\n".join(self.lines))
        finally:
            check_live.SMALL = saved

    def test_a_shallow_clone_does_not_say_which_commit_the_site_matches(self):
        clone = Path(tempfile.mkdtemp()).resolve()
        try:
            subprocess.run(["git", "clone", "-q", "--depth", "1", self.root.as_uri(), str(clone)],
                           check=True, capture_output=True)
            site = Pretend(self.root, self.old)
            card_site.PROJECT_DIR = clone
            self.assertEqual(self.run_check(sites=[site]), check_live.DIFFERENT)
            text = "\n".join(self.lines)
            self.assertNotIn("matches no commit", text)
            self.assertNotIn("site commit(s) back", text)
            self.assertTrue(self.lines[-1].startswith("DIFFERENT: "))
        finally:
            shutil.rmtree(clone, ignore_errors=True)


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class TestFooter(unittest.TestCase):
    """The footer lines of the page template, run in Node against a stub page."""

    DRIVER = r"""
const fs = require("fs"), vm = require("vm");
const page = fs.readFileSync(process.argv[1], "utf8"), stamps = JSON.parse(fs.readFileSync(0, "utf8"));
const start = page.indexOf("  // the build stamp:"), end = page.indexOf("  // the reading guide is on the average hitter's card");
if (start < 0 || end < start) throw new Error("the stamp lines are not where the test looks for them");
const helper = page.slice(page.indexOf("  const el = (tag, attrs, ...kids) => {"), page.indexOf("  const ordinal = "));
const node = (tag) => ({ tag, attrs: {}, kids: [], append(...xs) { this.kids.push(...xs); },
                         setAttribute(k, v) { this.attrs[k] = v; } });
const show = (x) => (typeof x === "string" ? x : `[${x.textContent}](${x.attrs.href})`);
const out = stamps.map((stamp) => {
  const span = node("span");
  vm.runInNewContext(helper + page.slice(start, end), {
    window: stamp === null ? {} : { CHASE_BUILD: stamp }, D: { season: 2026 }, String, Object,
    document: { getElementById: (id) => { if (id !== "build") throw new Error(id); return span; }, createElement: node } });
  return span.kids.map(show).join("");
});
process.stdout.write(JSON.stringify(out));
"""

    def test_what_the_footer_says(self):
        template = SCRIPTS / "templates" / "player_cards.html"
        page = template.read_text(encoding="utf-8")
        self.assertIn('<span id="build"></span></p>', page)
        self.assertIn('<script src="../build.js"></script>', page)
        commit = "dad502162f23208d31e5cb5682e90b65f46d9950"
        entry = {"built": "2026-12-05", "commit": commit, "clean": True, "source": "0c95bd40d8bf418e"}
        repo = "https://github.com/OWNER/REPO"
        stamps = [
            {"repo": repo, "seasons": {"2026": entry}},                                       # built from a commit
            {"repo": repo, "seasons": {"2026": dict(entry, clean=False)}},                    # the usual case
            {"repo": None, "seasons": {"2026": dict(entry, commit=None, clean=None)}},        # no git: college
            {"repo": repo, "seasons": {"2025": entry}},                                       # another season only
            None,                                                                             # no build.js
        ]
        run = subprocess.run(["node", "-e", self.DRIVER, str(template)], input=json.dumps(stamps),
                             capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), [
            f" · Built 2026-12-05 from commit [dad5021]({repo}/commit/{commit})",
            f" · Built 2026-12-05 from commit [dad5021]({repo}/commit/{commit}) plus uncommitted source 0c95bd40",
            " · Built 2026-12-05",
            "",
            "",
        ])


if __name__ == "__main__":
    unittest.main()
