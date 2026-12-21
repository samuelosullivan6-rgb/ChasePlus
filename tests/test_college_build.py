"""
The college build runs copies of the MLB steps with a few pieces swapped
by exact text (scripts/college_build.py). A rewording in step 17 that
misses its twin there stops the next college build, which nothing else
here would notice. These tests read both files; no data/ needed.

Run with:  .venv/bin/python -m unittest tests.test_college_build -v
"""

from pathlib import Path
import re
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import college_build as cb  # noqa: E402

SOURCE = (SCRIPTS / "17_build_player_cards.py").read_text(encoding="utf-8")


class TestStep17IsStillWhatTheCollegeBuildSwaps(unittest.TestCase):
    def test_each_swapped_text_is_there_once(self):
        for text in (cb.MLB_EVIDENCE, 'f"xChase+ 1.1 · Statcast {SEASON} · '):
            self.assertEqual(SOURCE.count(text), 1, text)

    def test_each_setting_is_assigned_once(self):
        for name in ("NOTED_SEASON", "ABS_TOP_SHARE", "STRIKE_NUMBERS", "HOME_FINDINGS"):
            self.assertEqual(len(re.findall(rf"^{name}\s*=", SOURCE, re.M)), 1, name)

    def test_the_college_line_says_whose_finding_it_is(self):
        self.assertIn("In MLB", cb.COLLEGE_EVIDENCE)
        self.assertNotIn("In MLB", cb.MLB_EVIDENCE)


if __name__ == "__main__":
    unittest.main()
