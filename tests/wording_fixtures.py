"""
Shared by the wording tests (test_plan_checks, test_plan_wording,
test_coach_notes): step 17's wording functions without running step 17,
the committed card pages as fixtures, and a synthetic card.

Not a test file (unittest discovery only collects test*.py).

STEP 17 WITHOUT ITS DATA
  scripts/17_build_player_cards.py is a script: importing it parses the
  command line and loads the season's pitches. Its plan wording is plain
  functions over dicts, so step17() reads the file with ast, keeps every
  top-level function and every top-level CONSTANT whose value is made of
  literals and constants already kept (no call, attribute, subscript or
  comprehension), and executes only those. Nothing else in the script
  runs. Step 07 reads chase_model.py's settings the same way.

  What that asks of step 17, for the functions the wording uses
  (wording_reads() lists them, and test_plan_wording.TestLoader holds
  step 17 to it):
    - a constant a wording function reads stays a top-level literal (an
      f-string of other constants is fine); one that becomes a computed
      value is not loaded and the tests fail naming it
    - and the script's body does not fill it in afterwards: a constant
      that starts as a literal and is then stored into (X[k] = v), given
      to a method that changes it (X.update, X.append), added to (X += )
      or bound again to a computed value has a different value here than
      in step 17, although the name exists. module.FILLED lists those
      (TARGETS = {} today, filled from the frozen predictions), and the
      tests fail if a wording function reads one. What ast cannot see: a
      constant changed through another name, or inside a function the
      script calls
    - a wording function reads only its arguments, those constants, the
      other functions, and math, re, textwrap and np; one that starts
      reading the script's data, or lr., cs. or pd., runs in step 17 and
      raises NameError here
    - a default argument or decorator that needs the script's data keeps
      that function out (module.SKIPPED); for a drawing function that is
      harmless, for a wording function the tests fail

THE COMMITTED PAGES AS FIXTURES
  Each results/xchase/player_cards/<season>/index.html carries every
  hitter's summary as JSON (step 17's build_page stores the whole summary
  dict, floats to four decimals): the leaks, the count table, the header
  numbers and the target the wording is written from, beside the wording
  itself. built_pages() loads them, so the wording can be regenerated and
  checked on every real card in about a second with no data/. A page that
  cannot be read (step 22 caught mid-write) is left out and named by
  unreadable_pages(), so one page test fails with its name and the tests
  that read no page still run.

A SYNTHETIC CARD, AND THE CARDS ON THE THRESHOLDS
  card() builds a card from chosen numbers and has step 17's functions
  write its sentences. BOUNDARY_CARDS holds, for each threshold that
  chooses between two sentences, the card exactly on it and the card just
  off it. All of them are in CLEAN_CARDS, so plan_checks.py has to accept
  what step 17 writes on the edge itself: the 62% / 63% bug of 2026-10-18
  was a generator and a checker that disagreed only there.
"""

import ast
import builtins
import copy
import functools
import math
import re
import sys
import textwrap
import types
from pathlib import Path

import numpy as np

PROJECT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT_DIR / "scripts"
CARDS_DIR = PROJECT_DIR / "results" / "xchase" / "player_cards"
STEP_17 = SCRIPTS / "17_build_player_cards.py"

sys.path.insert(0, str(SCRIPTS))

import plan_checks  # noqa: E402

_NOT_A_CONSTANT = (ast.Call, ast.Attribute, ast.Subscript, ast.Lambda, ast.ListComp, ast.DictComp,
                   ast.SetComp, ast.GeneratorExp)


# methods that change a list, dict or set in place
_FILLS = frozenset({"append", "extend", "insert", "remove", "pop", "clear", "sort", "reverse",
                    "update", "setdefault", "popitem", "add", "discard", "difference_update",
                    "intersection_update", "symmetric_difference_update", "__setitem__", "__delitem__"})


def _root_name(node):
    """X for X, X[k], X[k].a and so on; None for anything not rooted at a name."""

    while isinstance(node, (ast.Subscript, ast.Attribute, ast.Starred)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _script_body(statements):
    """Every node of the statements that run when the script runs: into
    loops, ifs and withs, not into a def, a class or a lambda."""

    todo = list(statements)
    while todo:
        node = todo.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        yield node
        todo.extend(ast.iter_child_nodes(node))


def _filled(statements, known):
    """{constant: lines} for each kept constant the rest of the script's
    body changes: stored into, deleted from, bound again, or given to a
    method that changes it in place."""

    out = {}
    for node in _script_body(statements):
        name = None
        if isinstance(node, (ast.Name, ast.Subscript, ast.Attribute)) and isinstance(node.ctx, (ast.Store, ast.Del)):
            name = _root_name(node)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in _FILLS:
            name = _root_name(node.func.value)
        if name in known:
            out.setdefault(name, set()).add(node.lineno)
    return {name: sorted(lines) for name, lines in out.items()}


def _is_constant(value, known):
    for node in ast.walk(value):
        if isinstance(node, _NOT_A_CONSTANT):
            return False
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in known:
            return False
    return True


def step17(path=STEP_17):
    """Step 17's functions and literal constants as a module; none of its
    script body (argparse, the data, the build) runs."""

    return _load(Path(path))                # one module per file, however it is asked for


@functools.lru_cache(maxsize=None)
def _load(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    keep, known, rest = [], set(), []
    for statement in tree.body:
        node = statement
        if isinstance(node, ast.AnnAssign) and node.value is not None:
            # X: int = 5 is kept as X = 5 (the annotation is not evaluated)
            node = ast.copy_location(ast.Assign(targets=[node.target], value=node.value), node)
        if isinstance(node, ast.FunctionDef):
            keep.append(node)
            continue
        if isinstance(node, ast.Assign):
            names = [n.id for target in node.targets for n in ast.walk(target) if isinstance(n, ast.Name)]
            if names and all(n == n.upper() for n in names) and _is_constant(node.value, known):
                keep.append(node)
                known.update(names)
                continue
        rest.append(statement)              # the script's body, which does not run here
    module = types.ModuleType("step17_wording")
    module.__file__ = str(path)             # tracebacks and coverage point at step 17's own lines
    module.__dict__.update(math=math, re=re, textwrap=textwrap, np=np)
    skipped = []
    for node in keep:
        try:
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), module.__dict__)
        except NameError as error:          # a default or decorator that needs the script's data
            skipped.append((getattr(node, "name", None) or ast.unparse(node.targets[0]), str(error)))
    module.CONSTANTS = frozenset(known)
    module.FILLED = _filled(rest, known)    # kept as first written; step 17 changes them later
    module.SKIPPED = skipped
    module.FUNCTION_NODES = {node.name: node for node in keep if isinstance(node, ast.FunctionDef)}
    return module


# The step 17 functions the tests call. Everything these reach is "the
# wording"; the rest of step 17's functions (the drawing, the page) are
# loaded too but nothing here depends on them.
WORDING = ("plan_items", "plan_lines", "leak_phrase", "start_with", "target_text", "target_beat",
           "frozen_spots", "hand_counts", "strength_clause", "contact_why", "gets_back", "count_pays",
           "to_json_safe", "target_parts", "chase_note", "choices_split", "strike_line", "strike_caution")


def _global_reads(fn):
    """The names a function reads that are not its own: arguments, anything
    it assigns, and builtins are left out."""

    local = {a.arg for a in ast.walk(fn) if isinstance(a, ast.arg)}
    local |= {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    local |= {n.name for n in ast.walk(fn) if isinstance(n, ast.FunctionDef) and n is not fn}
    reads = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    return reads - local - set(dir(builtins))


def wording_reads(entry=WORDING, path=STEP_17):
    """(the step 17 functions reachable from `entry`, {a name one of them
    reads that the loader does not carry: the functions reading it})."""

    w = step17(path)
    seen, todo, missing = set(), [name for name in entry], {}
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        if name not in w.FUNCTION_NODES:
            missing.setdefault(name, set()).add("(asked for by the tests)")
            continue
        for read in _global_reads(w.FUNCTION_NODES[name]):
            if read in w.FUNCTION_NODES:
                todo.append(read)
            elif not hasattr(w, read):
                missing.setdefault(read, set()).add(name)
    return seen & set(w.FUNCTION_NODES), {name: sorted(by) for name, by in missing.items()}


def wording_reads_filled(entry=WORDING, path=STEP_17):
    """{a constant the script's body fills in after its literal (module
    .FILLED): the wording functions that read it}. The loader carries the
    literal, so such a function would not see here what it sees in step 17."""

    w = step17(path)
    reached, _ = wording_reads(entry, path)
    out = {}
    for name in sorted(reached):
        for read in _global_reads(w.FUNCTION_NODES[name]) & set(w.FILLED):
            out.setdefault(read, []).append(name)
    return out


def page_files():
    """{season: path} for every season page on disk."""

    return {int(page.parent.name): page for page in sorted(CARDS_DIR.glob("[0-9][0-9][0-9][0-9]/index.html"))}


@functools.lru_cache(maxsize=None)
def _read_pages():
    pages, unreadable = {}, {}
    for season, page in page_files().items():
        try:
            pages[season] = plan_checks.load_page(page)
        except (OSError, ValueError, AttributeError, KeyError, TypeError) as error:
            # half-written (step 22 is running), or not a card page at all
            unreadable[season] = f"{page.relative_to(PROJECT_DIR)}: {type(error).__name__}: {error}"
    return pages, unreadable


def built_pages():
    """{season: players} for every committed season page that reads."""

    return _read_pages()[0]


def unreadable_pages():
    """{season: why} for a season page on disk that could not be read."""

    return _read_pages()[1]


def as_stored(o):
    """A card as the page stores it: every float to four decimals (step
    17's to_json_safe), tuples as lists."""

    return step17().to_json_safe(o)


def regenerate(player):
    """A page's card with its wording written again by the current step 17
    functions, from the card's own stored leaks, table and target."""

    w = step17()
    p = copy.deepcopy(player)
    items = w.plan_items(p["leaks"]["all"], p, p["tables"]["all"], start=p["note_start"])
    old = {tuple(it["cell"]): it.get("by_hand") for it in p["plan_items"] if it["kind"] == "pitch"}
    for it in items:
        if it["kind"] == "pitch":
            it["cell"] = list(it["cell"])
            # The per-hand counts under a line are data, not wording, and the
            # page holds them only for the lines it printed: a line new to the
            # plan gets a stand-in that adds up, so the hand-note check is
            # neither failed nor tested on it.
            lk = p["leaks"]["all"][it["n"] - 1]
            it["by_hand"] = old.get(tuple(it["cell"])) or {
                "R": {"pitches": lk["pitches"], "chases": lk["chases"]}, "L": {"pitches": 0, "chases": 0}}
    for view in p["leaks"].values():
        for lk in view:
            lk["phrase"] = w.leak_phrase(lk)
    p["plan_items"] = items
    p["plan"] = [it["text"] for it in items]
    p["start_with"] = w.start_with(items, p["leaks"]["all"])
    p["target_text"] = w.target_text(p)
    p["target_beat"] = w.target_beat(p)
    p["target_parts"] = w.target_parts(p)
    if "choices_split" in p:                # numbers, not wording: pages from before 2026-12-21 have none
        p["chase_note"] = w.chase_note(p)
        if p["strikes"]:
            p["strikes"]["line"] = w.strike_line(p["strikes"])
        p["strike_caution"] = w.strike_caution(p)
    return p


# --------------------------------------------------
# A SYNTHETIC CARD
# --------------------------------------------------

def leak(count_group="two", pitch_group="breaking", region="down", pitches=40, chases=24,
         league=0.40, choices=-3.0, contact=-0.4, depth_in=7.0, hand=None, share_rhp=0.7, **more):
    """One leak as step 17's leaks() returns it (the fields the wording
    and the checks read)."""

    extra = chases - league * pitches
    lk = {"count_group": count_group, "pitch_group": pitch_group, "region": region,
          "pitches": pitches, "chases": chases, "rate": chases / pitches, "league": league,
          "extra_chases": extra, "choices": choices, "contact": contact,
          "share_rhp": share_rhp, "hand": hand, "excess_counts": [],
          "extra_rhp": share_rhp, "cost_rhp": share_rhp, "side": "R", "side_extra": {"R": extra},
          "depth_in": depth_in}
    lk.update(more)
    return lk


def table(first=(-0.2, 0.1), ahead=(-0.3, 0.0), even=(-0.5, -0.1), two=(-5.5, -1.0), total=None,
          chase=0.30, chase_league=0.28):
    """The count table: (choices, contact) per count group; the total row
    is their sum unless given."""

    groups = {"first": first, "ahead": ahead, "even": even, "two": two}
    if total is None:
        total = (sum(v[0] for v in groups.values()), sum(v[1] for v in groups.values()))
    return [{"group": g, "choices": c, "contact": k, "chase": chase, "chase_league": chase_league,
             "status": None} for g, (c, k) in list(groups.items()) + [("total", total)]]


def target(excess=0.19, predicted=0.09, season=2026, out_of_sample="yes", actual=None, frozen_cells=None):
    return {"season": season, "next_season": season + 1, "excess": excess, "predicted": predicted,
            "out_of_sample": out_of_sample, "actual": actual, "freeze_date": "2026-10-23",
            "frozen_cells": frozen_cells}


def strikes(runs=0.5, rate=68.0, league=67.0, too_many=False):
    """Step 28's row for one hitter, as step 17 carries it."""

    return {"runs": runs, "rate": rate, "league": league, "too_many": too_many}


def card(leaks_all, rows, *, name="Test Hitter", bats="R", runs_at_stake=2.5, whiff=0.40,
         whiff_league=0.38, contact_led=False, fastball_choices=0.0, note_start=None, goal=None,
         hand_leaks=None, order=None, chase=None, chase_league=0.30, split=None, strike=None, split_by=None):
    """A card as the page stores it, its wording written by step 17's
    functions. order: the plan's leak numbers, to put pitch lines in an
    order step 17 would not choose (each line still written by step 17).
    chase: the header's rate, on the side of the league's that the choices
    are on unless given. split: the choices' price part (the rest is the
    rate part), and split_by which of the count and the distance it is put
    down to (both, half each, unless given). strike: step 28's row (strikes()), or none."""

    w = step17()
    total = {r["group"]: r for r in rows}["total"]
    p = {"name": name, "bats": bats, "choices": total["choices"], "contact": total["contact"],
         "runs_at_stake": runs_at_stake, "whiff": whiff, "whiff_league": whiff_league,
         "contact_led": contact_led, "fastball_choices": fastball_choices,
         "note_start": note_start, "coach_note": None,
         "leaks": {"all": leaks_all, "R": (hand_leaks or {}).get("R", []), "L": (hand_leaks or {}).get("L", [])},
         "tables": {"all": rows}, "strikes": dict(strike, line=w.strike_line(strike)) if strike else None}
    cells = [w.leak_cell(lk) for lk in leaks_all]
    for h, view in p["leaks"].items():
        for lk in view:
            lk["phrase"] = w.leak_phrase(lk)
            if h != "all":
                lk["all_n"] = cells.index(w.leak_cell(lk)) + 1 if w.leak_cell(lk) in cells else None
    if order:
        real = w.plan_pitch_items
        w.plan_pitch_items = lambda leak_list, start=None: [(n, leak_list[n - 1]) for n in order]
        try:
            items = w.plan_items(leaks_all, p, rows, start=note_start)
        finally:
            w.plan_pitch_items = real
    else:
        items = w.plan_items(leaks_all, p, rows, start=note_start)
    for it in items:
        if it["kind"] == "pitch":
            lk = leaks_all[it["n"] - 1]
            r, rc = round(lk["pitches"] * lk["share_rhp"]), round(lk["chases"] * lk["share_rhp"])
            it["by_hand"] = {"R": {"pitches": r, "chases": rc},
                             "L": {"pitches": lk["pitches"] - r, "chases": lk["chases"] - rc}}
    p["plan_items"] = items
    p["plan"] = [it["text"] for it in items]
    p["start_with"] = w.start_with(items, leaks_all)
    p["target"] = goal
    p["target_text"] = w.target_text(p)
    p["target_beat"] = w.target_beat(p)
    p["target_parts"] = w.target_parts(p)
    p["chase"] = chase if chase is not None else chase_league + (0.02 if total["choices"] < 0 else -0.02)
    p["chase_league"] = chase_league
    price = split if split is not None else 0.0
    p["choices_split"] = {"rate": total["choices"] - price, "price": price}
    p["choices_split"].update(split_by or {"count": price / 2, "distance": price / 2})
    p["chase_note"] = w.chase_note(p)
    p["strike_caution"] = w.strike_caution(p)
    return p


# The cards the tests start from. Every one is clean (test_plan_checks
# asserts it), and each exists for the checks named beside it.

# Every leak here stands clear of noise unless its card is about one that doesn't: a plan names no other.
SECOND = dict(pitch_group="offspeed", pitches=40, chases=24, league=0.42, choices=-2.0, contact=-0.2,
              depth_in=6.0)


def two_takes(**kw):
    """The plain card: two takes with two strikes, well above the league,
    nothing left for later, a number for next season."""

    return card([leak(), leak(**SECOND)], table(), goal=kw.pop("goal", target()), **kw)


def one_take(lk=None, **kw):
    return card([lk or leak()], kw.pop("rows", table(two=(-3.5, -0.5))),
                goal=kw.pop("goal", target(0.20, 0.10)), **kw)


def video_only():
    """One leak under 4 inches off: a video item, no number for next season."""
    return one_take(leak(depth_in=2.0))


def good_chooser():
    """Choices a plus overall (+2.7), the one take in a count at +0.5."""
    return one_take(leak(choices=-1.5, contact=-0.2),
                    rows=table(first=(1.0, 0.0), ahead=(0.8, 0.0), even=(0.4, 0.0), two=(0.5, 0.1)))


def zero_header():
    """Choices cost runs, the header's far-off cost prints 0.0."""
    return two_takes(runs_at_stake=0.0)


def fastball_line():
    return one_take(leak(pitch_group="fastball", region="up"))


def small_sample():
    return one_take(leak(pitches=15, chases=10))


def hand_named():
    """Nine in ten of the leak's pitches from right-handers: 'mostly'."""
    return one_take(leak(hand="R", share_rhp=0.9))


def contact_card(**kw):
    """Contact is the subject (-5.0 against choices -4.5), with a take."""
    return one_take(kw.pop("lk", None), rows=table(two=(-3.5, -4.0), total=(-4.5, -5.0)),
                    whiff=kw.pop("whiff", 0.50), whiff_league=0.35, contact_led=True, **kw)


def contact_no_take():
    """The same hitter with a video item only: the contact line leads."""
    return contact_card(lk=leak(depth_in=2.0))


def nothing_to_change():
    """No leak; two strikes costs 2 runs and the chases there pay 3."""
    return card([], table(two=(-2.0, 3.0)))


def fallback_average():
    """No leak; about average overall, a run given back with two strikes."""
    return card([], table(first=(0.3, 0), ahead=(0.3, 0), even=(0.2, 0), two=(-1.2, -0.5)))


def three_leaks():
    """The biggest leak (two strikes) left for later by the take-first order."""
    return card([leak(choices=-4.0), leak("ahead", "breaking", "down", 30, 15, 0.30, -2.0, -0.2),
                 leak("even", "offspeed", "down", 30, 15, 0.30, -1.5, -0.2)],
                table(first=(-0.2, 0), ahead=(-2.5, -0.2), even=(-2.0, -0.2), two=(-4.5, -0.5)),
                goal=target(0.20, 0.10))


def costly_count_left(even=-1.5):
    """0-1 / 1-1 costs 1.5 runs with no pitch line in it."""
    return card([leak(), leak(**SECOND)], table(even=(even, -0.1)), goal=target())


def paying_count():
    """Mangum's shape: two-strike choices -9.2, contact +11.3."""
    return card([leak(choices=-4.1, contact=3.2), leak(**dict(SECOND, contact=0.5))],
                table(two=(-9.2, 11.3)), goal=target())


# leak 1 at 43% against 40%, on so many pitches that chance doesn't explain it
AT_RATE = dict(pitches=1200, chases=516)
LEAGUE_RATE = [dict(AT_RATE, choices=-4.0), SECOND]


def all_noise(*leaks, **kw):
    """Every leak could be noise (17 of 40 against 40%): the card names no place to start."""
    return card(list(leaks) or [leak(chases=17), leak("even", "offspeed", chases=17, choices=-1.0)],
                kw.pop("rows", table(two=(-3.5, -0.5))), goal=kw.pop("goal", target(0.03, 0.01)), **kw)


def one_clear():
    """Leaks 1 and 2 cost more than leak 3 and could be noise; only leak 3 is clear."""
    return card([leak(chases=17, choices=-4.0), leak("ahead", chases=17, choices=-3.0),
                 leak("two", "fastball", "up", choices=-1.0)], table(ahead=(-3.2, 0)), goal=target(0.10, 0.05))


def league_rate_leak(order=None, **second):
    """Leak 1 costs more but is chased at the league's rate; leak 2 is a real gap."""
    return card([leak(**LEAGUE_RATE[0]), leak(**dict(LEAGUE_RATE[1], **second))], table(),
                goal=target(0.08, 0.04), order=order)


def early_small(order=None, note_start=None, pitches=15, first=-3.0, **second):
    """Leak 2 is a take before two strikes on 15 pitches."""
    early = dict(count_group="ahead", pitches=pitches, chases=round(0.6 * pitches), league=0.30, choices=-2.0,
                 contact=-0.2)
    return card([leak(choices=first), leak(**dict(early, **second))],
                table(ahead=(-2.5, -0.2)), goal=target(0.25, 0.12), order=order, note_start=note_start)


def no_target(predicted=0.01, excess=0.19):
    """The forecast rounds to 1 point: no number for next season."""
    return two_takes(goal=target(excess, predicted))


def retrospective(actual=0.05):
    """A 2024 target set afterward, scored in 2025 at 5 points."""
    return two_takes(goal=target(0.19, 0.09, season=2024, out_of_sample="no", actual=actual))


FROZEN = [["two", "breaking", "down"], ["even", "fastball", "up"]]


def frozen_spots(predicted=0.09):
    """A target frozen on spots the card no longer lists all of."""
    return two_takes(goal=target(0.19, predicted, frozen_cells=[list(c) for c in FROZEN]))


def switch_hitter():
    return one_take(leak(side="L", side_extra={"L": 5.0, "R": 3.0}), bats="S")


def hand_tabs():
    """vs RHP lists the card's leak (number 1); vs LHP one the card does not list."""
    return one_take(hand_leaks={"R": [leak(pitches=28, chases=17, share_rhp=1.0)],
                                "L": [leak("even", "fastball", "up", 20, 10, 0.3, -1.0, 0.0, share_rhp=0.0)]})


def rates_against_runs(lost=True, price=True, split_by=None):
    """Oneil Cruz's shape in 2026: chases less than the league at the same
    spots (30% against 32%) and the choices cost runs. lost=False: the
    other way round. price: which part of the choices is the larger."""

    if lost:
        return one_take(chase=0.30, chase_league=0.32, split=-3.0 if price else -1.0,
                        split_by=split_by)      # choices -4.5
    return one_take(leak(choices=-1.5, contact=-0.2), chase=0.32, chase_league=0.30, split=2.0 if price else 0.5,
                    split_by=split_by,
                    rows=table(first=(1.0, 0.0), ahead=(0.8, 0.0), even=(0.4, 0.0), two=(0.5, 0.1)))


TOO_MANY = dict(runs=-8.2, rate=57.3, league=67.4, too_many=True)


def takes_strikes(build=None, **kw):
    """A hitter step 28 marks as taking too many strikes."""

    return (build or two_takes)(strike=strikes(**dict(TOO_MANY, **kw)))


def takes_strikes_one_pitch():
    return takes_strikes(one_take)


def takes_strikes_video_only():
    """No take on the plan, so no caution."""

    return card([leak(depth_in=2.0)], table(two=(-3.5, -0.5)), goal=target(0.20, 0.10), strike=strikes(**TOO_MANY))


def swings_where_it_pays(runs=1.9):
    """Swings at fewer strikes than the league, and gains runs on them."""

    return two_takes(strike=strikes(runs=runs, rate=66.0, league=68.0))


# --------------------------------------------------
# THE CARDS ON THE THRESHOLDS
# --------------------------------------------------
# One builder per threshold that chooses between two sentences, taking
# the number the threshold is on. BOUNDARY_CARDS lists each with the value
# exactly on the edge and one just off it; test_plan_wording.TestThresholds
# pins the sentence on each side, and every card on either side is in
# CLEAN_CARDS.

def overall(choices, runs_at_stake=2.5):
    """One take; the hitter's choices come to `choices` runs overall, with
    no count costing a run. The framing line turns on it: better than
    average from +1.0, about average above 0.0, and under a 0.0 header
    'cost you' from -1.0."""

    each = round((choices - 0.1) / 3, 4)
    return one_take(leak(choices=-1.5, contact=-0.2), runs_at_stake=runs_at_stake,
                    rows=table(first=(each, 0), ahead=(each, 0), even=(each, 0), two=(0.1, 0.1),
                               total=(choices, 0.1)))


def zero_header_overall(choices):
    return overall(choices, runs_at_stake=0.0)


def no_leak(choices):
    """No leak and no count costing a run: the fallback line's level."""

    each = round((choices - 0.1) / 3, 4)
    return card([], table(first=(each, 0), ahead=(each, 0), even=(each, 0), two=(0.1, 0), total=(choices, 0)))


def no_leak_costly_count(choices):
    """No leak, two strikes costing 1.2 runs: the fallback line's level
    with a count to name."""

    each = round((choices + 1.2) / 3, 4)
    return card([], table(first=(each, 0), ahead=(each, 0), even=(each, 0), two=(-1.2, -0.5),
                          total=(choices, -0.5)))


def two_strikes_paid(contact=2.0, total_contact=None, chase=0.30, chase_league=0.28):
    """No leak; two strikes costs exactly 2 runs and the chases there
    brought back `contact`. 'Nothing to change' needs the count's contact
    to cover its cost and the season's contact to be above zero; it quotes
    the two chase rates when the hitter's is a point over the league's."""

    return card([], table(first=(0.0, 0.0 if total_contact is None else total_contact - contact),
                          ahead=(0, 0), even=(0, 0), two=(-2.0, contact),
                          total=(-2.0, contact if total_contact is None else total_contact),
                          chase=chase, chase_league=chase_league))


def two_strikes_paid_season_contact(total_contact):
    return two_strikes_paid(total_contact=total_contact)


def chases_a_point_more(chase):
    """Against a league rate of 25%. (0.25 + 0.01 is 0.26 in floating
    point; 0.28 + 0.01 is a hair over 0.29, so a hitter stored at 0.29
    against 0.28 is not 'a point over' when the page is read back.)"""

    return two_strikes_paid(contact=3.0, chase=chase, chase_league=0.25)


def spread_loss(loss):
    """No leak; the choices cost `loss` runs, 1.2 on the first pitch and
    exactly 1.0 with two strikes. From SPREAD_MIN_RUNS the plan is the
    spread line, under it the fallback."""

    return card([], table(first=(-1.2, 0), ahead=(-0.4, 0), even=(-0.4, 0), two=(-1.0, 0), total=(-loss, 0)))


def spread_share(leak_runs):
    """A 4-run loss and one take: the spread line is written when the take
    covers under SPREAD_SHARE (a quarter) of it."""

    return one_take(leak(choices=leak_runs, contact=-0.1),
                    rows=table(first=(-0.5, 0), ahead=(-0.5, 0), even=(-0.5, 0), two=(-2.5, 0),
                               total=(-4.0, 0)))


def left_off(pitches=20, runs=-2.5):
    """Leak 1 (two strikes) is left off by the take-first order. It is
    named in the next line when it rests on PLAN_LEAD_MIN_PITCHES pitches
    and costs NEXT_MIN_RATIO times a plan line (here 1.25 x leak 3's 2.0).
    Leak 2 costs exactly what leak 1 does, so leak 1 'costs more than'
    line 2 only."""

    return card([leak(pitches=pitches, chases=round(0.65 * pitches), choices=runs),
                 leak("ahead", "breaking", "down", 30, 15, 0.30, -2.5, -0.2),
                 leak("even", "offspeed", "down", 30, 15, 0.30, -2.0, -0.2)],
                table(first=(-0.2, 0), ahead=(-3.0, -0.2), even=(-2.5, -0.2), two=(-3.0, -0.5)),
                goal=target(0.20, 0.10))


def left_off_on(pitches):
    return left_off(pitches=pitches)


def left_off_costing(runs):
    return left_off(runs=runs)


def contact_no_take_overall(choices):
    """A contact card with a video item only, the choices `choices`
    overall: 'not choices' from 0.0, 'bigger issue' under it."""

    return one_take(leak(depth_in=2.0), whiff=0.50, whiff_league=0.35, contact_led=True,
                    rows=table(first=(1.0, 0), ahead=(1.0, 0), even=(1.5, 0), two=(-3.5, -4.0),
                               total=(choices, -5.0)))


def count_contact(contact):
    """One take with two strikes, where the choices cost exactly 2 runs:
    the count pays when its contact covers that."""

    return one_take(leak(choices=-1.5, contact=0.6), rows=table(two=(-2.0, contact)))


def count_choices(runs):
    """One take with two strikes, the count's choices `runs`: a plus from
    +1.0, about even down to 0.0, and under that a loss (which here the
    count's contact, +0.1, pays for)."""

    return one_take(leak(choices=-1.5, contact=-0.2), rows=table(two=(runs, 0.1)))


def depth(inches):
    """One leak chased typically `inches` off: a take from 4.0."""

    return one_take(leak(depth_in=inches))


def rate_gap(points):
    """Leak 1 costs more and is chased `points` over the league's 40%
    (of 2,000 pitches, so chance doesn't explain it); leak 2 is a real gap. From RATE_GAP_MIN_PTS leak 1
    is a real gap too and leads on its runs."""

    return card([leak(pitches=2000, chases=800 + 20 * points, choices=-4.0), leak(**SECOND)], table(),
                goal=target(0.08, 0.04))


def miss_gap(points):
    """A contact card with a take, missing `points` more than the league's
    35%: 'you miss on' from +5, 'less often' from -5, 'about as often'
    between."""

    return contact_card(whiff=(35 + points) / 100)


def early_take_on(pitches):
    """Leak 2, a take before two strikes, on `pitches` pitches: it leads
    from PLAN_LEAD_MIN_PITCHES, and under it carries the small-sample
    sentence."""

    return early_small(pitches=pitches)


def retrospective_at(actual):
    return retrospective(actual=actual)


def no_target_forecast(predicted):
    return no_target(predicted=predicted)


def frozen_no_target_forecast(predicted):
    return frozen_spots(predicted=predicted)


def no_target_scale(excess):
    """No target; the rows add up to 19 points and step 19's scale says
    `excess`: TARGET_SCALE_NOTE_PTS apart, the sentence says so."""

    return no_target(excess=excess)


def forecast_scale(excess):
    return two_takes(goal=target(excess, 0.09))


def no_target_at_the_league(points):
    """No target, and the one leak `points` over the league's 40% as its
    row prints: none is 'about at the league's chase rate'."""

    return one_take(leak(pitches=100, chases=40 + points), goal=target(0.02, 0.01))


def fewer_chases(points):
    """`points` under the league's 32% as the rates print, and choices of
    -4.5 runs."""

    return one_take(chase=0.32 - points / 100, chase_league=0.32, split=-3.0)


def chases_less_and_loses(runs):
    """Two points under the league, and choices of `runs`."""

    return one_take(leak(choices=-0.9, contact=-0.1), chase=0.30, chase_league=0.32, split=runs,
                    rows=table(first=(0, 0), ahead=(0, 0), even=(0, 0), two=(runs, -0.1)))


# builder: (the value on the threshold, a value just off it)
BOUNDARY_CARDS = {
    overall: [(1.0, 0.9), (0.0, 0.1)],
    zero_header_overall: [(-1.0, -0.9)],
    no_leak: [(1.0, 0.9), (0.0, -0.1)],
    no_leak_costly_count: [(-1.0, -0.9), (1.0, 0.9)],
    two_strikes_paid: [(2.0, 1.99)],
    two_strikes_paid_season_contact: [(0.0, 0.1)],
    chases_a_point_more: [(0.26, 0.2599)],
    spread_loss: [(3.0, 2.99)],
    spread_share: [(-1.0, -0.99)],
    costly_count_left: [(-1.0, -0.99)],
    left_off_on: [(20, 19)],
    left_off_costing: [(-2.5, -2.49)],
    contact_no_take_overall: [(0.0, -0.01)],
    count_contact: [(2.0, 1.99)],
    count_choices: [(1.0, 0.9), (0.0, -0.1)],
    depth: [(4.0, 3.99)],
    rate_gap: [(5, 4)],
    miss_gap: [(5, 4), (-5, -4)],
    early_take_on: [(20, 19)],
    retrospective_at: [(0.179, 0.181)],
    no_target_forecast: [(-0.02, -0.03), (0.02, 0.03)],
    frozen_no_target_forecast: [(-0.02, -0.03)],
    no_target_scale: [(0.16, 0.17), (0.0, 0.01)],
    forecast_scale: [(0.16, 0.17)],
    no_target_at_the_league: [(0, 1)],
    fewer_chases: [(1, 0)],
    chases_less_and_loses: [(-1.0, -0.9)],
    swings_where_it_pays: [(1.0, 0.9)],
}


def _at(build, value):
    def built():
        return build(value)
    built.__name__ = f"{build.__name__}({value!r})"
    return built


CLEAN_CARDS = [two_takes, one_take, video_only, good_chooser, zero_header, fastball_line, small_sample,
               hand_named, contact_card, contact_no_take, nothing_to_change, fallback_average,
               three_leaks, costly_count_left, paying_count, league_rate_leak, early_small, no_target,
               retrospective, frozen_spots, switch_hitter, hand_tabs, rates_against_runs,
               all_noise, one_clear, takes_strikes, takes_strikes_one_pitch, takes_strikes_video_only, swings_where_it_pays]
CLEAN_CARDS += [_at(build, value) for build, edges in BOUNDARY_CARDS.items() for pair in edges for value in pair]


def kinds(player):
    return sorted({kind for kind, _ in plan_checks.problems(player)})


def pitch_items(player):
    return [it for it in player["plan_items"] if it["kind"] == "pitch"]


def item(player, kind):
    return next(it for it in player["plan_items"] if it["kind"] == kind)


def sub(it, old, new):
    """Replace words in one plan item; fails when the words are not there,
    so a test cannot pass because step 17's wording moved."""

    if old not in it["text"]:
        raise AssertionError(f"{old!r} is not in {it['text']!r}")
    it["text"] = it["text"].replace(old, new, 1)


def cut(it, pattern):
    """Remove the sentence matching `pattern` from one plan item."""

    new = re.sub(pattern, "", it["text"])
    if new == it["text"]:
        raise AssertionError(f"{pattern!r} matches nothing in {it['text']!r}")
    it["text"] = new


def sub_target(player, old, new):
    if old not in player["target_text"]:
        raise AssertionError(f"{old!r} is not in {player['target_text']!r}")
    player["target_text"] = player["target_text"].replace(old, new, 1)
