"""
The numbered scripts: one script per number, a retired number stays
retired, and every numbered script has a row in the README's table and a
line in its run order.

Two scripts shared number 22 from 2026-11-12 until the pitch-mix check
was renamed to step 23, and the README never listed the second one. The
rules here are general (they read whatever scripts/NN_*.py exist, not a
fixed list), so the next numbered script is held to them too: it needs
its own number, a table row and a run line in the same commit.

No data/ needed: the tests read file names and README.md. The same rules
are also run on throwaway folders that break each one, so a rule that
stops catching its case fails here as well.

Run with:  .venv/bin/python -m unittest tests.test_script_numbers -v
(no pytest needed; pytest also finds them.)
"""

from collections import defaultdict
from pathlib import Path
import re
import tempfile
import unittest

PROJECT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT_DIR / "scripts"
README = PROJECT_DIR / "README.md"

# Step 21 built the separate team page until it was folded into step 17's
# roster view (a57e964, 2026-10-17). The dated evaluations still say
# "step 21" and mean that script, so the number is not handed out again.
RETIRED = {21}

# Steps the README keeps out of the run order on purpose, and why. Each
# still has a table row like every other script. A new step goes here
# only if running it top to bottom with the rest would be wrong.
NOT_IN_RUN_ORDER = {
    17: "step 22 runs it, once per season",
    19: "run once, before 2027; its file is frozen",
    20: "scores the frozen file once the 2027 season is in",
}

# | 23 | `scripts/23_check_pitch_mix_confound.py` | What it does |
TABLE_ROW = re.compile(r"^\|\s*(\d+)\s*\|\s*`?scripts/(\d\d_\w+\.py)`?\s*\|", re.M)
# python scripts/23_check_pitch_mix_confound.py [--flags]
RUN_LINE = re.compile(r"^\s*python scripts/(\d\d_\w+\.py)(?=\s|$)")


def numbered_scripts(scripts_dir):
    """{number: [file names]} for scripts/NN_*.py."""

    found = defaultdict(list)
    for path in sorted(Path(scripts_dir).glob("[0-9][0-9]_*.py")):
        found[int(path.name[:2])].append(path.name)
    return dict(found)


def table_rows(readme_text):
    """[(number in the Step column, file name)] for the README's table."""

    return sorted((int(step), name) for step, name in TABLE_ROW.findall(readme_text))


def run_lines(readme_text):
    """File names on the `python scripts/NN_...py` lines inside the README's code fences."""

    named = set()
    in_fence = False
    for line in readme_text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            match = RUN_LINE.match(line)
            if match:
                named.add(match.group(1))
    return named


def shared_numbers(scripts_dir):
    """{number: [file names]} wherever more than one script has the number."""

    return {n: names for n, names in numbered_scripts(scripts_dir).items() if len(names) > 1}


def retired_in_use(scripts_dir, retired=RETIRED):
    return sorted(set(retired) & set(numbered_scripts(scripts_dir)))


def table_disagreements(scripts_dir, readme_text):
    """
    What the table and the folder disagree on: scripts with no row (or a
    row under the wrong number), and rows naming no script.
    """

    on_disk = sorted(
        (n, name) for n, names in numbered_scripts(scripts_dir).items() for name in names
    )
    rows = table_rows(readme_text)
    return {
        "no table row": [pair for pair in on_disk if pair not in rows],
        "row without a script": [pair for pair in rows if pair not in on_disk],
        "listed twice": sorted({pair for pair in rows if rows.count(pair) > 1}),
    }


def run_order_disagreements(scripts_dir, readme_text, let_off=NOT_IN_RUN_ORDER):
    """
    Numbered scripts with no run line (the steps in NOT_IN_RUN_ORDER are
    let off), and run lines naming a file that is not there.
    """

    numbered = numbered_scripts(scripts_dir)
    named = run_lines(readme_text)
    on_disk = {name for names in numbered.values() for name in names}
    expected = {name for n, names in numbered.items() if n not in let_off for name in names}
    return {
        "no run line": sorted(expected - named),
        "run line without a script": sorted(named - on_disk),
    }


class TestScriptNumbers(unittest.TestCase):
    """The rules on the repository as it is."""

    @classmethod
    def setUpClass(cls):
        cls.readme = README.read_text(encoding="utf-8")

    def test_there_are_numbered_scripts(self):
        self.assertGreaterEqual(len(numbered_scripts(SCRIPTS)), 20)

    def test_one_script_per_number(self):
        self.assertEqual(shared_numbers(SCRIPTS), {}, "two scripts share a step number")

    def test_retired_numbers_stay_retired(self):
        self.assertEqual(retired_in_use(SCRIPTS), [], "a retired step number is in use again")

    def test_readme_table_lists_every_numbered_script(self):
        self.assertEqual(
            table_disagreements(SCRIPTS, self.readme),
            {"no table row": [], "row without a script": [], "listed twice": []},
            "README.md's 'What each script does' table and scripts/ disagree: every "
            "scripts/NN_*.py needs the row | NN | `scripts/NN_name.py` | ... |",
        )

    def test_readme_run_order_lists_every_numbered_script(self):
        self.assertEqual(
            run_order_disagreements(SCRIPTS, self.readme),
            {"no run line": [], "run line without a script": []},
            "README.md's run order and scripts/ disagree: every scripts/NN_*.py needs a "
            "`python scripts/NN_name.py` line in a code fence (or a place, with its reason, "
            "in NOT_IN_RUN_ORDER)",
        )

    def test_steps_let_off_the_run_order_exist(self):
        missing = sorted(set(NOT_IN_RUN_ORDER) - set(numbered_scripts(SCRIPTS)))
        self.assertEqual(missing, [], "NOT_IN_RUN_ORDER names a step that has no script")


class TestTheRulesCatchTheirCases(unittest.TestCase):
    """Each rule on a throwaway folder that breaks it, and on one that does not."""

    GOOD_README = "\n".join([
        "| Step | Script | What it does |",
        "|---|---|---|",
        "| 1 | `scripts/01_download.py` | Downloads |",
        "| | `scripts/shared_model.py` | Shared, no number |",
        "| 2 | `scripts/02_build.py` | Builds (needs step 1) |",
        "| 19 | `scripts/19_freeze.py` | Run once |",
        "| 22 | `scripts/22_build_pages.py` | The pages |",
        "",
        "```",
        "python scripts/01_download.py",
        "",
        "python scripts/02_build.py",
        "python scripts/02_build.py --expected-contact",
        "python scripts/22_build_pages.py",
        "```",
        "",
        "Step 19 was run once.",
        "",
        "```",
        "python -m unittest discover tests",
        "python scripts/shared_tool.py --wait 900",
        "```",
    ])
    GOOD_SCRIPTS = (
        "01_download.py", "02_build.py", "19_freeze.py", "22_build_pages.py",
        "shared_model.py", "shared_tool.py",
    )

    def folder(self, names):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name in names:
            (Path(tmp.name) / name).write_text("", encoding="utf-8")
        return Path(tmp.name)

    def check(self, scripts_dir, readme_text):
        return {
            "shared": shared_numbers(scripts_dir),
            "retired": retired_in_use(scripts_dir),
            **table_disagreements(scripts_dir, readme_text),
            **run_order_disagreements(scripts_dir, readme_text),
        }

    CLEAN = {
        "shared": {}, "retired": [], "no table row": [], "row without a script": [],
        "listed twice": [], "no run line": [], "run line without a script": [],
    }

    def test_a_consistent_folder_passes(self):
        self.assertEqual(self.check(self.folder(self.GOOD_SCRIPTS), self.GOOD_README), self.CLEAN)

    def test_two_scripts_on_one_number(self):
        # The layout from 2026-11-12: a second script on 22, in neither
        # the table nor the run order.
        scripts = self.folder(self.GOOD_SCRIPTS + ("22_check_mix.py",))
        found = self.check(scripts, self.GOOD_README)
        self.assertEqual(found["shared"], {22: ["22_build_pages.py", "22_check_mix.py"]})
        self.assertEqual(found["no table row"], [(22, "22_check_mix.py")])
        self.assertEqual(found["no run line"], ["22_check_mix.py"])

    def test_a_retired_number_comes_back(self):
        scripts = self.folder(self.GOOD_SCRIPTS + ("21_team_page.py",))
        self.assertEqual(self.check(scripts, self.GOOD_README)["retired"], [21])

    def test_a_new_script_with_no_readme_lines(self):
        scripts = self.folder(self.GOOD_SCRIPTS + ("23_check_mix.py",))
        found = self.check(scripts, self.GOOD_README)
        self.assertEqual(found["shared"], {})
        self.assertEqual(found["no table row"], [(23, "23_check_mix.py")])
        self.assertEqual(found["no run line"], ["23_check_mix.py"])

        readme = self.GOOD_README.replace(
            "| 22 | `scripts/22_build_pages.py` | The pages |",
            "| 22 | `scripts/22_build_pages.py` | The pages |\n"
            "| 23 | `scripts/23_check_mix.py` | A diagnostic |",
        ).replace(
            "python scripts/22_build_pages.py",
            "python scripts/22_build_pages.py\npython scripts/23_check_mix.py --flag",
        )
        self.assertEqual(self.check(scripts, readme), self.CLEAN)

    def test_a_row_under_the_wrong_number(self):
        readme = self.GOOD_README.replace("| 22 | `scripts/22_build", "| 23 | `scripts/22_build")
        found = self.check(self.folder(self.GOOD_SCRIPTS), readme)
        self.assertEqual(found["no table row"], [(22, "22_build_pages.py")])
        self.assertEqual(found["row without a script"], [(23, "22_build_pages.py")])

    def test_a_renamed_script_leaves_stale_readme_lines(self):
        names = tuple(n for n in self.GOOD_SCRIPTS if n != "02_build.py") + ("02_clean.py",)
        found = self.check(self.folder(names), self.GOOD_README)
        self.assertEqual(found["row without a script"], [(2, "02_build.py")])
        self.assertEqual(found["run line without a script"], ["02_build.py"])
        self.assertEqual(found["no table row"], [(2, "02_clean.py")])
        self.assertEqual(found["no run line"], ["02_clean.py"])

    def test_a_script_listed_twice(self):
        readme = self.GOOD_README.replace(
            "| 2 | `scripts/02_build.py` | Builds (needs step 1) |",
            "| 2 | `scripts/02_build.py` | Builds |\n| 2 | `scripts/02_build.py` | Builds again |",
        )
        found = self.check(self.folder(self.GOOD_SCRIPTS), readme)
        self.assertEqual(found["listed twice"], [(2, "02_build.py")])

    def test_a_run_line_outside_a_code_fence_does_not_count(self):
        readme = self.GOOD_README.replace(
            "```\npython scripts/01_download.py", "python scripts/01_download.py\n```", 1
        )
        found = self.check(self.folder(self.GOOD_SCRIPTS), readme)
        self.assertEqual(found["no run line"], ["01_download.py"])

    def test_steps_let_off_the_run_order_still_need_a_row(self):
        found = self.check(self.folder(self.GOOD_SCRIPTS), self.GOOD_README)
        self.assertEqual(found["no run line"], [])
        readme = self.GOOD_README.replace("| 19 | `scripts/19_freeze.py` | Run once |\n", "")
        found = self.check(self.folder(self.GOOD_SCRIPTS), readme)
        self.assertEqual(found["no table row"], [(19, "19_freeze.py")])


if __name__ == "__main__":
    unittest.main()
