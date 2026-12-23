"""
A card's teams come from regular-season games only.

Step 17 gives each hitter his teams from the raw monthly files, which
also hold spring training and the postseason. Until 2026-12-23 it read
them without game_type, so a spring plate appearance counted toward a
team: Moises Ballesteros 2026 showed as CHC (175 regular-season PA, 13
in spring) when his most were for LAA (178), and 18 hitter-seasons were
listed under a team they played for only in spring, which put them in
that team's roster filter. Everything else on a card was already
regular season only (step 02 keeps game_type "R").

No data/ needed: the test reads step 17's source.

Run with:  .venv/bin/python -m unittest tests.test_card_teams -v
"""

import ast
import unittest
from pathlib import Path

STEP_17 = Path(__file__).resolve().parents[1] / "scripts" / "17_build_player_cards.py"


def raw_reads_that_set_teams(source):
    """The read_parquet calls in the statement that builds `raw`, the frame
    the team lists come from: the first top-level assignment to `raw`
    after `raw_files` is set."""

    tree = ast.parse(source)
    after_files = False
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "raw_files" for t in node.targets):
            after_files = True
        elif after_files and isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "raw" for t in node.targets):
            return node, [c for c in ast.walk(node) if isinstance(c, ast.Call)
                          and getattr(c.func, "attr", "") == "read_parquet"]
    return None, []


class TestStep17ReadsTheRegularSeasonOnly(unittest.TestCase):

    def test_the_team_read_loads_game_type_and_keeps_only_r(self):
        source = STEP_17.read_text(encoding="utf-8")
        node, reads = raw_reads_that_set_teams(source)
        self.assertIsNotNone(node, "step 17 no longer builds `raw` after `raw_files`: update this test")
        self.assertTrue(reads, "the team read has no read_parquet call: update this test")
        columns = set()
        for call in reads:
            for kw in call.keywords:
                if kw.arg == "columns" and isinstance(kw.value, (ast.List, ast.Tuple)):
                    columns |= {e.value for e in kw.value.elts if isinstance(e, ast.Constant)}
        self.assertIn("game_type", columns,
                      "step 17 reads the raw files for teams without game_type, so spring and "
                      "postseason plate appearances count toward a hitter's teams")
        team_block = source[source.index("raw_files = "):source.index("TEAMS = ")]
        self.assertRegex(team_block, r"""\[\s*["']game_type["']\s*\]\s*==\s*["']R["']""",
                         "step 17 should keep game_type == 'R' before counting plate appearances by team")


if __name__ == "__main__":
    unittest.main()
