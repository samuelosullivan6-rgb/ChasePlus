"""
Every name a script reads is given a value somewhere in that script (an
assignment, an import, a def or class, an argument, an except ... as) or
is a builtin. A misspelt name fails only on the line that reads it, and
when that line is an error path the script dies with a NameError instead
of its own message.

Found on 2026-12-23: step 13 read SHRINKAGE_FILE in the message for a
hitter-season listed twice, where the script defines only
SHRINKAGE_FILES.

No data/ needed: the test parses the scripts.

Run with:  .venv/bin/python -m unittest tests.test_script_names -v
"""

import ast
import builtins
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))

import ci_checks as ci  # noqa: E402

# Module attributes every script may read without setting them.
MODULE_NAMES = {"__file__", "__name__", "__doc__", "__spec__", "__builtins__"}


def unbound_names(source):
    """{name: [lines]} for every name read and never given a value."""

    tree = ast.parse(source)
    bound = set(ci.bound_at(tree)) | MODULE_NAMES
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            a = node.args
            for arg in a.posonlyargs + a.args + a.kwonlyargs + [x for x in (a.vararg, a.kwarg) if x]:
                bound.add(arg.arg)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            bound.add(node.name)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            bound.add(node.name)
    if any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) for n in ast.walk(tree)):
        return {}
    found = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
                and node.id not in bound and not hasattr(builtins, node.id)):
            found.setdefault(node.id, []).append(node.lineno)
    return found


class TestTheRuleItself(unittest.TestCase):

    def test_catches_a_misspelt_name_on_an_error_path(self):
        source = "FILES = []\nif not FILES:\n    raise SystemExit(FILE.name)\n"
        self.assertEqual(unbound_names(source), {"FILE": [3]})

    def test_arguments_imports_loops_and_handlers_are_bound(self):
        source = (
            "import os.path as p\nfrom math import sqrt\n"
            "def f(a, *b, c=1, **d):\n    return a, b, c, d, sqrt\n"
            "for i in range(3):\n    pass\n"
            "try:\n    pass\nexcept ValueError as e:\n    print(e)\n"
            "g = lambda x: x + i\nprint(p, f, g, __file__)\n"
        )
        self.assertEqual(unbound_names(source), {})


class TestEveryScript(unittest.TestCase):

    def test_no_script_reads_a_name_it_never_sets(self):
        scripts = sorted(SCRIPTS.glob("*.py"))
        self.assertTrue(scripts, f"no scripts in {SCRIPTS}")
        unbound = {}
        for path in scripts:
            names = unbound_names(path.read_text(encoding="utf-8"))
            if names:
                unbound[path.name] = names
        self.assertEqual(unbound, {}, "names read but never set (a NameError when the line runs)")


if __name__ == "__main__":
    unittest.main()
