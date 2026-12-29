"""
Checks that need no data/: everything about the committed code and the
committed built pages that can be tested on a clean checkout.

data/ is not in the repository, so the numbered steps cannot run on
GitHub. What can: the generated plans on every committed page against
the numbers beside them (plan_checks.check, the check step 17 stops on),
the page's scripts in Node (the parse step 17 does), and the facts that
tie the committed files to each other: the page is the committed
template with its data filled in, pitches.bin has the pitches the page
indexes, seasons.js and the redirects name the seasons that have a page,
everything the site fetches and every README link is a file git tracks
(and every README link to a card on the site names a hitter on a
tracked season page), the findings page loads nothing from elsewhere
and links to the newest season's cards, the page's JavaScript smoother
matches the Python one, and the frozen 2026 prediction file and step
20's pre-registered criterion are what they were on the day they were
written, and so are the challenger frozen beside them (step 29) and the
rule 2027 will judge it by.

What it cannot tell: whether the committed leaderboards were written by
the committed step 04. Step 07's fingerprint answers that, and it hashes
the data files with the code, so it needs data/.

    python scripts/ci_checks.py            run every check, exit 1 if any fails
    python scripts/ci_checks.py --list     name the checks
    python scripts/ci_checks.py plans js   run the named ones

A line starts ok, skip (the check has nothing to run on yet), warn (a
problem that does not fail the run) or FAIL. GitHub runs this after the
unit tests (ci/tests/action.yml, started by ci/tests.yml once it is
pasted into .github/workflows/; ci/README.md). Nothing here writes into
the project. Standard library plus numpy; Node for the script checks.
"""

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import unquote

# The pre-registered 2027 prediction (step 19, frozen 2026-10-14, commit
# 6075312) and step 20's pass criterion (written 2026-11-12). Neither may
# change before 2027 is scored, so a change to either fails here. The
# criterion is pinned in four pieces: the constants by value, and the
# sha256 of three stretches of scripts/20_score_leak_predictions.py with
# all whitespace removed: the docstring paragraph that states the rule,
# the block of code that applies it (from the comment "The
# pre-registered criterion, on every scored hitter" through the
# record("pre-registered: verdict", ...) call), and the lines that print
# it (from print("Pre-registered criterion ...") through the print of
# the verdict). Reformatting passes; any other edit, a comment included,
# fails. Each constant and each name the block sets must also be set
# nowhere else in the script, so a value cannot be changed in place
# between its definition and its use. What is NOT pinned: the code above
# the block that computes the numbers the rule reads (the summary rows
# and the payoff); a change there is a change to the method, which the
# unit tests and the review of the diff are for. Do not change these
# lines to make a red run green: restore the file instead.
FROZEN_SHA256 = "91f46ba404bd72c9ee4e974d12fce80c54f9595a0488af9413b0187bc7d272f8"
CRITERION_CONSTANTS = {"LEVEL_TOLERANCE": 0.015, "SLOPE_BAND": (0.8, 1.2), "MIN_NEXT_PITCHES": 10}
CRITERION_DOC_SHA256 = "cfffdfc31be1347cd326b12c942a9fd7bef17051942147515fe1d67ed29713de"
CRITERION_CODE_SHA256 = "29af7a08f608fc90a027b3982ef1ab66113d14b9a5caa294c02f51612eca5c8f"
CRITERION_PRINT_SHA256 = "d2bf4ba22307a675feeb9679c6363f37fc862bd7681167a2c669467e6b8409f1"
CRITERION_DOC_STARTS = "PRE-REGISTERED PASS CRITERION"
CRITERION_CODE_STARTS = "# The pre-registered criterion, on every scored hitter"
CRITERION_CODE_ENDS = "pre-registered: verdict"       # the record(...) call that names it
CRITERION_PRINT_STARTS = "\nPre-registered criterion"   # how the first print(...) of the report's verdict begins
CRITERION_PRINT_ENDS = "  verdict:"                    # and the last
CRITERION_RECORDS = 4                                  # record("pre-registered: ...") calls in step 20

# The challenger to the target line (step 29, frozen 2026-12-21) and the
# rule that decides between the two on 2027: the file, the rule's
# constants, its docstring section ("THE 2027 RULE" up to "MODES") and the
# verdict() function that applies it, whitespace aside. The functions
# verdict() calls (gain, error) are not pinned; tests/test_leak_challenger.py
# covers them. This is separate from the criterion above and can't change it.
CHALLENGER_SHA256 = "9aa41101de1345412b912287522add66d753f5bfb8e1ff45dd337c64a55f20c5"
CHALLENGER_CONSTANTS = {"RULE_INTERVAL": 0.80, "RULE_DRAWS": 10000, "RULE_SEED": 2027}
CHALLENGER_DOC_SHA256 = "79a641af3d735c0a5408a63b55695418b2704b2a37f80c87f0d87f6ae3c8f28b"
CHALLENGER_CODE_SHA256 = "abbda6a84130abf3ffefb71008bf5ccf48d0626bf7e9443dc860426a9cef319c"

NODE_PARSE = "new (require('vm').Script)(require('fs').readFileSync(0, 'utf8'))"   # step 17's
SURFACE_TOLERANCE = 1e-9                                                           # step 17's
LINK = re.compile(r"""(?:src|srcset|href)=(?:"([^"]+)"|'([^']+)')|\]\(([^)\s]+)\)""")
SEASON_PAGE = re.compile(r"results/xchase/player_cards/(\d{4})/(?:index\.html)?")   # after the site's address
LFS_POINTER = b"version https://git-lfs"


def use(project_dir):
    """Point every path at a project folder. The command line uses the
    folder this file is in; tests/test_ci_checks.py uses made-up ones.
    The modules some checks import (plan_checks, card_surfaces) are
    always the ones beside this file."""

    global PROJECT_DIR, SCRIPT_DIR, TEMPLATE_DIR, XCHASE, CARDS_DIR, STEP_17, STEP_20, STEP_29, FROZEN_FILE, \
        CHALLENGER_FILE, FINDINGS, STEP_32
    PROJECT_DIR = Path(project_dir).resolve()
    SCRIPT_DIR = PROJECT_DIR / "scripts"
    TEMPLATE_DIR = SCRIPT_DIR / "templates"
    XCHASE = PROJECT_DIR / "results" / "xchase"
    CARDS_DIR = XCHASE / "player_cards"
    STEP_17 = SCRIPT_DIR / "17_build_player_cards.py"
    STEP_20 = SCRIPT_DIR / "20_score_leak_predictions.py"
    STEP_29 = SCRIPT_DIR / "29_freeze_leak_challenger.py"
    FROZEN_FILE = XCHASE / "coaching" / "leak_predictions_2026.csv"
    CHALLENGER_FILE = XCHASE / "coaching" / "leak_challenger_2026.csv"
    FINDINGS = XCHASE / "findings" / "index.html"
    STEP_32 = SCRIPT_DIR / "32_build_findings_page.py"
    _payloads.clear()
    _tracked.clear()


_payloads = {}
_tracked = {}
use(Path(__file__).resolve().parents[1])
sys.path.insert(0, str(Path(__file__).resolve().parent))


class Failed(Exception):
    pass


class Warned(Exception):
    """A problem that is reported and does not fail the run."""


class Skipped(Exception):
    """The check has nothing to run on yet."""


def need(ok, message):
    if not ok:
        raise Failed(message)


def rel(path):
    return Path(path).relative_to(PROJECT_DIR).as_posix()


def read(path):
    return Path(path).read_text(encoding="utf-8")


def run(command, text_in=None):
    return subprocess.run(command, input=text_in, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=PROJECT_DIR)


def season_pages():
    """{season: its index.html}, for every season folder with a page."""

    return {int(p.parent.name): p for p in sorted(CARDS_DIR.glob("[0-9][0-9][0-9][0-9]/index.html"))}


def has_findings():
    """Whether the project has a findings page to check: the page, or the
    step that writes it (then a missing page is a failure)."""

    return FINDINGS.exists() or STEP_32.exists()


def payload(season):
    """The page's data, read the way the browser reads it."""

    if season not in _payloads:
        m = re.search(r'<script type="application/json" id="card-data">(.*?)</script>',
                      read(season_pages()[season]), re.S)
        need(m, f"{season}/index.html has no card-data block")
        _payloads[season] = json.loads(m.group(1).replace("<\\/", "</"))
    return _payloads[season]


def literals(path, names):
    """Top-level NAME = literal assignments in a script, read without running it
    (the way step 07 reads step 04's settings)."""

    found = {}
    for node in ast.parse(read(path)).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in names:
                try:
                    found[node.targets[0].id] = ast.literal_eval(node.value)
                except ValueError:                     # computed, not a literal: reported as missing
                    found.pop(node.targets[0].id, None)
    missing = sorted(set(names) - set(found))
    need(not missing, f"{path.name} no longer sets {', '.join(missing)} as a top-level literal")
    return found


def node_bin():
    node = shutil.which("node")
    need(node, "node not found (CI installs it; locally: brew install node)")
    return node


def tracked_files():
    """The paths git tracks, or None where the folder is not a checkout (a
    downloaded zip, a test's made-up project). Locally a file can sit in
    the folder without being in git (ignored, or never added) and GitHub
    will not have it; on GitHub's checkout every file is tracked, so
    there the question is only whether it exists."""

    if "files" not in _tracked:
        _tracked["files"] = None
        if (PROJECT_DIR / ".git").exists():
            need(shutil.which("git"), "git not found, so tracked files cannot be told from untracked ones")
            listed = subprocess.run(["git", "-C", str(PROJECT_DIR), "ls-files", "-z"], capture_output=True)
            need(listed.returncode == 0, "git ls-files failed: " + listed.stderr.decode("utf-8", "replace").strip())
            _tracked["files"] = set(listed.stdout.decode("utf-8").split("\0")) - {""}
    return _tracked["files"]


def unpublished(path, why):
    """Why GitHub would not serve or show this file, or None when it would:
    it must exist, be tracked by git, and not be a Git LFS pointer."""

    path = Path(os.path.normpath(path))
    try:
        name = rel(path)
    except ValueError:
        return f"{path} ({why}): outside the project"
    tracked = tracked_files()
    if path.is_dir():
        if tracked is not None and not any(t.startswith(name + "/") for t in tracked):
            return f"{name}/ ({why}): no tracked file inside"
        return None
    if not path.exists():
        return f"{name} ({why}): not there"
    if tracked is not None and name not in tracked:
        return f"{name} ({why}): in the folder but not tracked by git, so GitHub will not have it"
    with path.open("rb") as f:
        if f.read(len(LFS_POINTER)) == LFS_POINTER:
            return f"{name} ({why}): a Git LFS pointer, which GitHub Pages does not serve"
    return None


def local_links(text, static_only=False):
    """The relative links and pictures in a README or a page: no scheme,
    no bare #anchor, fragment and query dropped. With static_only, only
    targets that are plain paths (a template also builds links in code)."""

    found = set()
    for m in LINK.finditer(text):
        target = unquote(next(g for g in m.groups() if g).split("#")[0].split("?")[0])
        if not target or re.match(r"[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("//"):
            continue
        if static_only and not re.fullmatch(r"[\w./~-]+", target):
            continue
        found.add(target)
    return sorted(found)


def site_card_links(text):
    """The links in a README to a season's page on the hosted site
    (card_site.SITE_URL + results/xchase/player_cards/<season>/, with or
    without index.html, over https or http), as (season, the fragment
    after # or ""), one per link in the order written. A link to the
    player_cards/ redirect or to any other address is not one of them."""

    from card_site import SITE_URL

    site = SITE_URL.split("://", 1)[1]
    found = []
    for m in LINK.finditer(text):
        target = next(g for g in m.groups() if g)
        scheme, sep, rest = target.partition("://")
        if not sep or scheme.lower() not in ("http", "https") or not rest.startswith(site):
            continue
        address, _, fragment = rest[len(site):].partition("#")
        page = SEASON_PAGE.fullmatch(address.split("?")[0])
        if page:
            found.append((int(page.group(1)), unquote(fragment)))
    return found


def slug_key(text):
    """The page's slugKey: accents dropped, lower case, letters and digits
    only. A #fragment opens the card whose slug has the same key, so
    #Salvador_Perez opens salvador_perez."""
    plain = "".join(c for c in unicodedata.normalize("NFD", text) if not "\u0300" <= c <= "\u036f")
    return re.sub(r"[^a-z0-9]", "", plain.lower())


def without_fenced_code(text):
    """Markdown with its fenced code blocks (``` or ~~~) taken out: a link
    shown as code is not a link GitHub draws. A block left open runs to
    the end, as GitHub reads it."""

    kept, fence = [], None
    for line in text.splitlines(keepends=True):
        m = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if fence is None:
            if m and not (m.group(1)[0] == "`" and "`" in line[m.end():]):
                fence = m.group(1)
            else:
                kept.append(line)
        elif m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not line[m.end():].strip():
            fence = None
    return "".join(kept)


# --------------------------------------------------
# THE CHECKS
# --------------------------------------------------

def check_pages_exist():
    """There is a page for at least one season."""

    pages = season_pages()
    need(pages, "no season page under results/xchase/player_cards/<season>/index.html")
    return "seasons " + ", ".join(map(str, pages))


def check_plans():
    """plan_checks.check on every committed page: what step 17 stops on."""

    import plan_checks
    total, failed = 0, []
    for season in season_pages():
        players = payload(season)["players"]
        if not players:
            failed.append(f"{season}: the page has no players")
            continue
        try:
            total += plan_checks.check(players)
        except SystemExit as stop:
            failed.append(f"{season}: {stop}")
        except Exception as e:                         # a page plan_checks cannot read is a failed page
            failed.append(f"{season}: plan_checks could not read the page ({type(e).__name__}: {e})")
    need(not failed, "\n".join(failed))
    need(total, "no plan was checked")
    return f"{total} plans on {len(season_pages())} pages, no contradictions"


def check_rules():
    """plan_checks.py carries a copy of step 17's rules; step 17 compares
    them when it runs, this compares them without running it."""

    import plan_checks
    names = ["CLEARLY_OFF_IN", "COUNT_PHRASES"] + list(plan_checks.RULES)
    step = literals(STEP_17, names)
    need(step["CLEARLY_OFF_IN"] == plan_checks.CLEARLY_OFF_IN and step["COUNT_PHRASES"] == plan_checks.COUNT_PHRASES,
         "plan_checks.py's CLEARLY_OFF_IN or COUNT_PHRASES differ from step 17's")
    off = {k: (v, step[k]) for k, v in plan_checks.RULES.items() if step[k] != v}
    need(not off, f"plan_checks.RULES differ from step 17's constants (plan_checks, step 17): {off}")
    return f"{len(names)} constants agree"


def check_javascript():
    """Every plain <script> block of every committed page and redirect, and
    every .js file beside the pages and in the templates, parses in Node
    (step 17's check, on what is committed)."""

    node = node_bin()
    pages = list(season_pages().values()) + [PROJECT_DIR / "index.html"]
    pages += sorted(CARDS_DIR.glob("*.html")) + sorted(CARDS_DIR.glob("[0-9][0-9][0-9][0-9]/teams.html"))
    pages += [FINDINGS] if has_findings() else []
    blocks = 0
    for path in pages:
        need(path.exists(), f"{rel(path)} is missing")
        found = [m.group(1) for m in re.finditer(r"<script>(.*?)</script>", read(path), re.S)]
        need(found, f"{rel(path)} has no script block")
        blocks += len(found)
        parse = run([node, "-e", NODE_PARSE], "\n;\n".join(found))
        need(parse.returncode == 0, f"the scripts in {rel(path)} do not parse:\n{parse.stderr[-800:]}")
    files = sorted(CARDS_DIR.glob("*.js")) + sorted(TEMPLATE_DIR.glob("*.js"))
    need(files, "no .js file beside the pages or in scripts/templates/")
    for path in files:
        parse = run([node, "-e", NODE_PARSE], read(path))
        need(parse.returncode == 0, f"{rel(path)} does not parse:\n{parse.stderr[-800:]}")
    return f"{blocks} script blocks on {len(pages)} pages and {len(files)} script files parse"


def check_template():
    """Each committed page is the committed template with card_surfaces.js
    and its data filled in: a template or script edit that was pushed
    without rebuilding the pages (step 22) fails here."""

    template = read(TEMPLATE_DIR / "player_cards.html")
    math_js = read(TEMPLATE_DIR / "card_surfaces.js")
    need(template.count("/*__CARD_MATH__*/") == 1 and template.count("/*__DATA__*/") == 1,
         "the template should hold each placeholder once")
    # the fixed text around every other /*__NAME__*/ slot step 17 fills (the data, and any added later)
    fixed = re.split(r"/\*__[A-Z_]+__\*/", template.replace("/*__CARD_MATH__*/", math_js))
    stale = []
    for season, path in season_pages().items():
        page = read(path)
        ok, at = page.startswith(fixed[0]) and page.endswith(fixed[-1]), len(fixed[0])
        for piece in fixed[1:-1]:
            found = page.find(piece, at) if ok else -1
            ok, at = found >= 0, found + len(piece)
        if not (ok and at <= len(page) - len(fixed[-1])):
            stale.append(str(season))
    need(not stale, "pages not built from the committed template and card_surfaces.js: "
         + ", ".join(stale) + ". Run scripts/22_build_season_pages.py and commit the pages.")
    return f"{len(season_pages())} pages are the committed template with their data"


def check_pitch_files():
    """pitches.bin is the file the page indexes: every hitter's slice
    follows the one before it and the file ends where the last one does."""

    total = 0
    for season, path in season_pages().items():
        data = payload(season)
        need(data["season"] == season, f"{season}/index.html says it is season {data['season']}")
        need(data["players"], f"{season}/index.html has no players")
        need(not Path(data["pitchFile"]).is_absolute() and "/" not in data["pitchFile"],
             f"{season}: pitchFile should sit beside the page")
        pitch_file = path.parent / data["pitchFile"]
        need(pitch_file.exists(), f"{season}/{data['pitchFile']} is missing")
        with pitch_file.open("rb") as f:
            need(f.read(len(LFS_POINTER)) != LFS_POINTER,
                 f"{season}/{data['pitchFile']} is a Git LFS pointer; GitHub Pages does not serve LFS files")
        at = 0
        for p in data["players"]:
            need(p["off"] == at, f"{season}: {p['name']}'s pitches start at {p['off']}, expected {at}")
            at += p["n"]
        size = pitch_file.stat().st_size
        need(size == at * data["recordBytes"],
             f"{season}/{data['pitchFile']} is {size:,} bytes; the page indexes {at:,} pitches of "
             f"{data['recordBytes']} bytes ({at * data['recordBytes']:,}). The page and the pitch file "
             "are from different builds.")
        total += at
    return f"{total:,} pitches in {len(season_pages())} files, each the size its page indexes"


def check_findings(page, newest):
    """What the findings page promises: it asks for nothing but itself,
    every card it links to is the newest season's, and each hitter it
    links to is on that season's page. tests/test_findings_page.py holds
    its numbers to the committed results."""

    outside = re.findall(r"""<(?:link|script|img|iframe|source)\b[^>]*\b(?:src|srcset|href)\s*=|@import|url\(""", page)
    need(not outside, f"the findings page loads a file ({outside[0]}...); it should be self-contained"
         if outside else "")
    linked = re.findall(r'href="\.\./player_cards/(\d{4})/index\.html(?:#([^"]*))?"', page)
    need(linked, "the findings page does not link to the roster")
    old = sorted({season for season, _ in linked if int(season) != newest})
    need(not old, f"the findings page links to the cards of {', '.join(old)}; the newest are {newest}. "
         "Run scripts/32_build_findings_page.py")
    slugs = {slug_key(p["slug"]) for p in payload(newest)["players"]}
    lost = sorted({hitter for _, hitter in linked if hitter and slug_key(hitter) not in slugs})
    need(not lost, f"the findings page links to hitters with no {newest} card: {', '.join(lost)}")


def check_site():
    """seasons.js, the newest page's own list and the redirects name the
    seasons that have a page; every file the site fetches is there, is
    tracked by git and is not a Git LFS pointer; the findings page loads
    nothing from elsewhere and links to the newest season; Jekyll is off."""

    seasons = sorted(season_pages())
    need(seasons, "no season page")
    need((CARDS_DIR / "seasons.js").exists(), "results/xchase/player_cards/seasons.js is missing")
    listed = re.search(r"window\.CHASE_SEASONS\s*=\s*(\[[^\]]*\])", read(CARDS_DIR / "seasons.js"))
    need(listed and json.loads(listed.group(1)) == seasons,
         f"seasons.js lists {listed.group(1) if listed else 'nothing'}; the folders with a page are {seasons}")
    newest = payload(seasons[-1])
    need(newest["seasons"] == seasons, f"the {seasons[-1]} page lists seasons {newest['seasons']}, not {seasons}")
    for path, target in ((PROJECT_DIR / "index.html", f"results/xchase/player_cards/{seasons[-1]}/index.html"),
                         (CARDS_DIR / "index.html", f"{seasons[-1]}/index.html")):
        need(path.exists(), f"{rel(path)} is missing")
        text = read(path)
        need(f'location.replace("{target}"' in text and f'url={target}"' in text,
             f"{rel(path)} does not send to {target}")

    # What a browser asks GitHub Pages for. The page's own loads are the
    # static src= and href= attributes of the template (today
    # ../seasons.js), read from the template so a script tag added there
    # is covered without a change here; the pitch file is named in each
    # page's data; the redirect pages link to the season pages.
    needed = {}

    def needs(path, why):
        needed.setdefault(Path(os.path.normpath(path)), why)

    needs(PROJECT_DIR / ".nojekyll", "Pages serves the folder as it is only with this file")
    loads = local_links(read(TEMPLATE_DIR / "player_cards.html"), static_only=True)
    for season, page in season_pages().items():
        needs(page, "season page")
        needs(page.parent / payload(season)["pitchFile"], f"fetched by the {season} page")
        for target in loads:
            needs(page.parent / target, f"loaded by the {season} page (the template's {target})")
    redirects = [PROJECT_DIR / "index.html"] + sorted(CARDS_DIR.glob("*.html"))
    redirects += sorted(CARDS_DIR.glob("[0-9][0-9][0-9][0-9]/teams.html"))
    for page in redirects:
        needs(page, "redirect page")
        for target in local_links(read(page)):
            needs(page.parent / target, f"linked from {rel(page)}")
    if has_findings():
        needs(FINDINGS, "the findings page, written by step 32")
        if FINDINGS.exists():
            check_findings(read(FINDINGS), seasons[-1])
            for target in local_links(read(FINDINGS), static_only=True):
                needs(FINDINGS.parent / target, "linked from the findings page")
    problems = [p for p in (unpublished(path, why) for path, why in needed.items()) if p]
    need(not problems, "files the site needs that GitHub would not serve: " + "; ".join(problems))
    attributes = PROJECT_DIR / ".gitattributes"
    need(not attributes.exists() or "filter=lfs" not in read(attributes),
         ".gitattributes sends files to Git LFS; GitHub Pages does not serve LFS files")
    return (f"seasons.js, the newest page and both redirects agree on {seasons[0]}-{seasons[-1]}; "
            f"{len(needed)} files the site fetches are " + ("tracked" if tracked_files() is not None else "there"))


def check_surface():
    """The page's JavaScript smoother (card_surfaces.js) against the Python
    one (card_surfaces.py) on a made-up hitter. Step 17 makes the same
    comparison on a real one."""

    import numpy as np
    import card_surfaces as cs
    node = node_bin()
    rng = np.random.default_rng(17)
    n = 400
    xs, zs = cs.grid()
    inputs = {"x": np.round(rng.normal(0, 0.9, n), 2).tolist(), "z": np.round(rng.normal(2.4, 0.9, n), 2).tolist(),
              "y": (rng.random(n) < 0.3).astype(float).tolist(),
              "e": (np.round(rng.random(n) * 255) / 255).tolist(), "xs": xs.tolist(), "zs": zs.tolist()}
    script = (
        "const M = require(process.argv[1]); const d = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "const s = M.surface(d.x, d.z, d.y, d.e, d.xs, d.zs);"
        "process.stdout.write(JSON.stringify({gap: Array.from(s.gap), evidence: Array.from(s.evidence),"
        " noise: Array.from(s.noise), shown: Array.from(M.shownGap(s.gap, s.noise)),"
        " outline: Array.from(M.outlineGap(s.gap, s.noise))}));"
    )
    js_run = run([node, "-e", script, str(TEMPLATE_DIR / "card_surfaces.js")], json.dumps(inputs))
    need(js_run.returncode == 0, f"card_surfaces.js failed:\n{js_run.stderr[-800:]}")
    js = json.loads(js_run.stdout)
    py = cs.surface(inputs["x"], inputs["z"], inputs["y"], inputs["e"], xs, zs)
    py["shown"] = cs.shown_gap(py["gap"], py["noise"])
    py["outline"] = cs.outline_gap(py["gap"], py["noise"])
    # where no pitch reaches there is no noise to divide by, and neither side draws anything
    worst = max(np.nanmax(np.abs(np.array(js[k], float).reshape(py[k].shape) - py[k]))
                for k in ("gap", "evidence", "noise", "shown", "outline"))
    need(worst <= SURFACE_TOLERANCE, f"JavaScript and Python surfaces disagree by {worst:.2e}")
    return f"JavaScript matches Python on {n} made-up pitches (largest difference {worst:.1e})"


def printed_first(node):
    """The text a top-level print("...") or print(f"...") statement starts
    with, or None for any other statement."""

    if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and node.value.args
            and isinstance(node.value.func, ast.Name) and node.value.func.id == "print"):
        return None
    first = node.value.args[0]
    if isinstance(first, ast.JoinedStr) and first.values:
        first = first.values[0]
    return first.value if isinstance(first, ast.Constant) and isinstance(first.value, str) else None


def criterion_text(source):
    """Step 20's three statements of the pre-registered rule, each with its
    first and last line number: the docstring paragraph, the code from the
    criterion comment through the record(...) call that writes the
    verdict, and the print(...) calls that report it."""

    tree = ast.parse(source)
    lines = source.splitlines()
    doc = re.search(r"^" + re.escape(CRITERION_DOC_STARTS) + r".*?(?=\n[ \t]*\n)",
                    ast.get_docstring(tree, clean=False) or "", re.S | re.M)
    need(doc, f'step 20\'s docstring no longer has the paragraph that starts "{CRITERION_DOC_STARTS}"')
    starts = [i for i, line in enumerate(lines) if line.strip() == CRITERION_CODE_STARTS]
    ends = [node.end_lineno for node in tree.body
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and node.value.args
            and isinstance(node.value.args[0], ast.Constant) and node.value.args[0].value == CRITERION_CODE_ENDS]
    need(len(starts) == 1 and len(ends) == 1 and starts[0] < ends[0],
         f'step 20 should hold the comment "{CRITERION_CODE_STARTS}" once and, after it, one top-level '
         f'record("{CRITERION_CODE_ENDS}", ...) call')
    prints = [(printed_first(node) or "", node) for node in tree.body]
    first = [node.lineno for text, node in prints if text.startswith(CRITERION_PRINT_STARTS)]
    last = [node.end_lineno for text, node in prints if text.startswith(CRITERION_PRINT_ENDS)]
    need(len(first) == 1 and len(last) == 1 and ends[0] < first[0] <= last[0],
         f"step 20 should print the criterion once, after the block that applies it: one top-level print "
         f"that starts {CRITERION_PRINT_STARTS.strip()!r} and, after it, one that starts {CRITERION_PRINT_ENDS.strip()!r}")
    doc_line = next(i for i, line in enumerate(lines) if line.startswith(CRITERION_DOC_STARTS)) + 1
    return {"doc": (doc.group(0), doc_line, doc_line + doc.group(0).count("\n")),
            "code": ("\n".join(lines[starts[0]:ends[0]]), starts[0] + 1, ends[0]),
            "print": ("\n".join(lines[first[0] - 1:last[0]]), first[0], last[0])}


def bound_at(tree):
    """{name: the lines where the script gives it a value}: assignments of
    every kind (=, +=, :=, for, with ... as, del), imports, and def and
    class statements, at any depth."""

    lines = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            lines.setdefault(node.id, []).append(node.lineno)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                lines.setdefault((alias.asname or alias.name).split(".")[0], []).append(node.lineno)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            lines.setdefault(node.name, []).append(node.lineno)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            for name in node.names:
                lines.setdefault(name, []).append(node.lineno)
    return {name: sorted(at) for name, at in lines.items()}


def squeezed_sha256(text):
    return hashlib.sha256(re.sub(r"\s+", "", text).encode("utf-8")).hexdigest()


def file_sha256(path):
    """Line endings aside: a Windows checkout with core.autocrlf writes CRLF into the working copy."""

    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def check_frozen():
    """The 2026 prediction file and step 20's pre-registered criterion (its
    constants, the docstring paragraph that states it, the block of code
    that applies it and the lines that print it) are unchanged, and no
    other line of step 20 sets a name the criterion is made of."""

    need(FROZEN_FILE.exists(), f"{rel(FROZEN_FILE)} is missing")
    digest = file_sha256(FROZEN_FILE)
    need(digest == FROZEN_SHA256,
         f"{rel(FROZEN_FILE)} has changed since it was frozen (sha256 {digest[:12]}..., "
         f"frozen {FROZEN_SHA256[:12]}...). It is the pre-registered 2027 prediction and must not be edited.")
    found = literals(STEP_20, CRITERION_CONSTANTS)
    need(found == CRITERION_CONSTANTS,
         f"step 20's pre-registered constants have changed: {found}, registered {CRITERION_CONSTANTS}")
    source = read(STEP_20)
    parts = criterion_text(source)
    changed = [f"{what} (from line {line}, sha256 {squeezed_sha256(text)[:12]}..., registered {registered[:12]}...)"
               for what, registered, (text, line, _) in (
                   ("the docstring's criterion paragraph", CRITERION_DOC_SHA256, parts["doc"]),
                   ("the criterion block", CRITERION_CODE_SHA256, parts["code"]),
                   ("the printed criterion", CRITERION_PRINT_SHA256, parts["print"]))
               if squeezed_sha256(text) != registered]
    need(not changed, f"{rel(STEP_20)}: the pre-registered criterion has changed: " + "; ".join(changed)
         + ". It was fixed on 2026-11-12 so 2027 cannot be judged by a rule chosen after seeing it: restore it.")
    records = len(re.findall(r"""record\(\s*["']pre-registered:""", source))
    need(records == CRITERION_RECORDS,
         f'step 20 has {records} record("pre-registered: ...") calls; the criterion block holds all {CRITERION_RECORDS}')
    # A value changed in place: "LEVEL_TOLERANCE *= 4" above the block, or
    # "level_pass = True" between the block and the lines that print it.
    # The hashes cannot see either, so each constant and each name the
    # block sets may be given a value on one line only: its own.
    tree = ast.parse(source)
    bound = bound_at(tree)
    _, first, last = parts["code"]
    block_names = sorted({name for name, at in bound.items() if any(first <= line <= last for line in at)})
    need(block_names, "the criterion block sets no name: the check has stopped reading it")
    home = {node.targets[0].id: node.lineno for node in tree.body
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in CRITERION_CONSTANTS}
    again = []
    for name in list(CRITERION_CONSTANTS) + block_names:
        at = bound.get(name, [])
        own = home.get(name) if name in CRITERION_CONSTANTS else next(line for line in at if first <= line <= last)
        others = sorted(at)
        others.remove(own)
        if others:
            again.append(f"{name} on line {', '.join(map(str, others))}")
    need(not again, f"{rel(STEP_20)} sets a name of the pre-registered criterion a second time: " + "; ".join(again)
         + ". Each is set once (the constants at the top, the rest in the criterion block): remove the other line.")
    return (f"leak_predictions_2026.csv is the frozen file ({FROZEN_SHA256[:12]}) and step 20's criterion "
            f"(3 constants, the docstring paragraph, the block that applies it, the lines that print it; "
            f"{len(CRITERION_CONSTANTS) + len(block_names)} names each set once) is as registered")


def challenger_rule_text(source):
    """Step 29's two statements of the 2027 rule: the docstring section and
    the function that applies it."""

    tree = ast.parse(source)
    doc = re.search(r"^THE 2027 RULE.*?(?=^MODES)", ast.get_docstring(tree, clean=False) or "", re.S | re.M)
    code = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "verdict"]
    need(doc and len(code) == 1, 'step 29 should hold the docstring section "THE 2027 RULE" (up to "MODES") and '
         "one function named verdict")
    return doc.group(0), ast.get_source_segment(source, code[0])


def check_challenger():
    """The challenger to the target line (step 29's frozen 2026 file) and
    the rule 2027 will judge it by (its constants, the docstring section
    that states it and the function that applies it) are unchanged."""

    need(CHALLENGER_FILE.exists(), f"{rel(CHALLENGER_FILE)} is missing")
    digest = file_sha256(CHALLENGER_FILE)
    need(digest == CHALLENGER_SHA256,
         f"{rel(CHALLENGER_FILE)} has changed since it was frozen (sha256 {digest[:12]}..., "
         f"frozen {CHALLENGER_SHA256[:12]}...). It was written before any 2027 pitch and must not be edited.")
    found = literals(STEP_29, CHALLENGER_CONSTANTS)
    need(found == CHALLENGER_CONSTANTS,
         f"step 29's 2027 rule has other constants: {found}, registered {CHALLENGER_CONSTANTS}")
    source = read(STEP_29)
    doc, code = challenger_rule_text(source)
    changed = [what for what, registered, text in (("the docstring section", CHALLENGER_DOC_SHA256, doc),
                                                   ("the verdict function", CHALLENGER_CODE_SHA256, code))
               if squeezed_sha256(text) != registered]
    need(not changed, f"{rel(STEP_29)}: the 2027 rule has changed: {', '.join(changed)}. It was fixed on "
         "2026-12-21 so 2027 cannot be judged by a rule chosen after seeing it: restore it.")
    bound = bound_at(ast.parse(source))
    again = [name for name in [*CHALLENGER_CONSTANTS, "verdict"] if len(bound.get(name, [])) != 1]
    need(not again, f"{rel(STEP_29)} sets {', '.join(again)} more than once")
    return (f"leak_challenger_2026.csv is the frozen file ({CHALLENGER_SHA256[:12]}) and step 29's 2027 rule is "
            "as registered")


def check_syntax():
    """Every script and test compiles on this Python (nothing is run)."""

    files = sorted(SCRIPT_DIR.glob("*.py")) + sorted((PROJECT_DIR / "tests").glob("*.py"))
    need(files, "no Python file under scripts/ or tests/")
    bad = []
    for path in files:
        try:
            compile(read(path), str(path), "exec")
        except SyntaxError as e:
            bad.append(f"{path.name}:{e.lineno}: {e.msg}")
    need(not bad, "; ".join(bad))
    return f"{len(files)} Python files compile on {sys.version.split()[0]}"


IMPORT_EACH = r"""
import importlib, json, sys
sys.path.insert(0, sys.argv[1])
out = {}
for name in sys.argv[2:]:
    try:
        importlib.import_module(name)
        out[name] = ["ok", "", ""]
    except ModuleNotFoundError as e:
        out[name] = ["missing", f"{type(e).__name__}: {e}", (e.name or "").split(".")[0]]
    except BaseException as e:
        out[name] = ["broken", f"{type(e).__name__}: {e}", ""]
sys.stdout.write("\n@@" + json.dumps(out))
"""
# Packages requirements.txt pins under a name that is not the one imported.
IMPORT_NAMES = {"pillow": "pil", "scikit_learn": "sklearn", "pyyaml": "yaml", "beautifulsoup4": "bs4",
                "python_dateutil": "dateutil", "attrs": "attr"}


def pinned_packages():
    """The import names of the packages requirements.txt pins, lower case."""

    names = set()
    for line in read(PROJECT_DIR / "requirements.txt").splitlines():
        m = re.match(r"\s*([A-Za-z0-9._-]+)\s*==", line)
        if m:
            name = m.group(1).lower().replace("-", "_").replace(".", "_")
            names.add(IMPORT_NAMES.get(name, name))
    return names


def check_imports():
    """Every module under scripts/ that another script or a test imports
    can itself be imported: a name moved or dropped in a shared module
    (from chase_model import X) fails here, in scripts the unit tests
    never load. A module that needs a package requirements.txt pins and
    this Python does not have (CI installs only ci/requirements.txt) is
    counted apart, not failed."""

    own = {p.stem for p in SCRIPT_DIR.glob("*.py") if p.stem.isidentifier()}
    wanted = set()
    for path in sorted(SCRIPT_DIR.glob("*.py")) + sorted((PROJECT_DIR / "tests").glob("*.py")):
        try:
            tree = ast.parse(read(path))
        except SyntaxError:
            continue                                   # the syntax check names it
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                wanted |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                wanted.add(node.module.split(".")[0])
    wanted = sorted(wanted & own)
    need(wanted, "no script imports another: nothing to check")
    done = run([sys.executable, "-c", IMPORT_EACH, str(SCRIPT_DIR), *wanted])
    need("\n@@" in done.stdout, f"the import run stopped early:\n{(done.stdout + done.stderr)[-800:]}")
    result = json.loads(done.stdout.rsplit("\n@@", 1)[1])
    pinned = pinned_packages()
    broken, absent = [], []
    for name, (state, why, missing) in result.items():
        if state == "missing" and missing not in own and missing.lower() in pinned:
            absent.append(f"{name} ({missing})")
        elif state != "ok":
            broken.append(f"{name}: {why}")
    need(not broken, "modules that no longer import: " + "; ".join(broken))
    return (f"{len(wanted) - len(absent)} shared modules import"
            + (f"; not tried, a pinned package is not installed here: {', '.join(absent)}" if absent else ""))


def check_readme_links():
    """Every relative link and picture in README.md, the two METHODS files,
    NEXT_VERSION.md and the write-ups under
    results/ (the dated reviews aside: they cite local screenshots by
    name) points at a file that is there and that git tracks. Fenced code
    blocks are left out: GitHub draws no link there.

    The same documents' links to a card on the hosted site
    (<SITE_URL>results/xchase/player_cards/<season>/index.html#<slug>, as
    the noted hitters' write-up has for each hitter; see site_card_links
    for the forms read) must name a season page that git tracks and a
    hitter in that page's player data, matched as the page matches them
    (slug_key). A wrong slug would open the page on the average hitter
    with a "no card" notice. #roster is the roster view, and
    #roster/<team> must name a team on that page."""

    tracked = tracked_files()
    if tracked is None:
        notes = sorted(p for p in (PROJECT_DIR / "results").rglob("*.md")) if (PROJECT_DIR / "results").exists() else []
    else:
        notes = sorted(PROJECT_DIR / t for t in tracked if t.startswith("results/") and t.endswith(".md"))
    notes = [p for p in notes if "evaluation" not in p.relative_to(PROJECT_DIR).parts and p.exists()]
    readme = PROJECT_DIR / "README.md"
    need(readme.exists(), "README.md is missing")
    fronts = [readme] + [p for p in [PROJECT_DIR / "METHODS.md", PROJECT_DIR / "METHODS_DETAIL.md",
                          PROJECT_DIR / "NEXT_VERSION.md"] if p.exists()]
    count, site_count, problems = 0, 0, []
    for doc in fronts + notes:
        text = without_fenced_code(read(doc))
        links = local_links(text)
        need(links or doc != readme, "README.md has no relative link or picture: the link pattern has stopped matching")
        count += len(links)
        problems += [p for p in (unpublished(doc.parent / t, f"linked from {rel(doc)}") for t in links) if p]
        for season, fragment in site_card_links(text):
            site_count += 1
            page = CARDS_DIR / str(season) / "index.html"
            missing = unpublished(page, f"its card on the site is linked from {rel(doc)}")
            if missing:
                problems.append(missing)
            elif fragment.startswith("roster/"):
                team = fragment[len("roster/"):].strip().upper()
                teams = {t for p in payload(season)["players"] for t in p.get("teams") or []}
                if team and team not in teams:
                    problems.append(f"{rel(doc)} links {season}/index.html#{fragment} on the site, "
                                    f"and no hitter on that page plays for {team}")
            elif fragment and fragment != "roster":
                data = payload(season)      # the average hitters' cards are in the references
                keys = {slug_key(p.get("slug") or "") for p in data["players"] + (data.get("references") or [])}
                if slug_key(fragment) not in keys:
                    problems.append(f"{rel(doc)} links {season}/index.html#{fragment} on the site, "
                                    f"and no hitter on that page has the slug {fragment}")
    need(not problems, "links GitHub would show broken: " + "; ".join(problems))
    return (f"{count} linked files in {' and '.join(p.name for p in fronts)} and {len(notes)} write-ups under results/ are "
            + ("tracked" if tracked is not None else "there")
            + f"; {site_count} site link{'' if site_count == 1 else 's'} to a season page checked "
            "against the tracked pages and their hitters' slugs")


def check_workflows():
    """A workflow lives in ci/ (this machine's token cannot push under
    .github/workflows/) and is pasted into .github/workflows/ on GitHub.
    The pasted copy must be the committed one, the action a workflow
    runs must be in ci/, and each of an action's run steps names a shell."""

    source = sorted((PROJECT_DIR / "ci").glob("*.yml"))
    need(source, "no workflow in ci/")
    clean = lambda p: "\n".join(line.rstrip() for line in read(p).splitlines()).strip()  # noqa: E731
    differ, waiting, actions = [], [], set()
    for path in source:
        used = re.findall(r"^\s*-?\s*uses:\s*\./(\S+)", read(path), re.M)
        for folder in used:
            action = PROJECT_DIR / folder / "action.yml"
            need(action.exists(), f"ci/{path.name} runs ./{folder}, and {folder}/action.yml is not there")
            actions.add(action)
        pasted = PROJECT_DIR / ".github" / "workflows" / path.name
        if not pasted.exists():
            waiting.append(path.name)
        elif clean(pasted) != clean(path):
            differ.append(path.name)
    for action in sorted(actions):
        text = read(action)
        need(re.search(r"^\s*using:\s*[\"']?composite", text, re.M), f"{rel(action)} is not a composite action")
        # a composite action's run step without a shell is refused by GitHub when the job starts
        body = re.split(r"^[ \t]*steps:[ \t]*\n", text, maxsplit=1, flags=re.M)[-1]
        first = re.search(r"^([ \t]*)- ", body, re.M)
        need(first and body != text, f"{rel(action)} has no steps")
        steps = re.split(r"^" + first.group(1) + r"- ", body, flags=re.M)[1:]
        bare = [s.splitlines()[0].strip() for s in steps
                if re.search(r"^\s*(- )?run:", "- " + s, re.M) and not re.search(r"^\s*(- )?shell:", "- " + s, re.M)]
        need(not bare, f"{rel(action)}: run steps without a shell: " + "; ".join(bare))
    need(not differ, "ci/ and .github/workflows/ differ: " + ", ".join(differ)
         + ". Paste the ci/ copy over the one in .github/workflows/ with GitHub's editor (ci/README.md).")
    return (f"{len(source) - len(waiting)} of {len(source)} workflows in ci/ are pasted and identical"
            + (f"; not pasted yet: {', '.join(waiting)}" if waiting else "")
            + f"; {len(actions)} actions they run are in ci/")


def check_build_stamp():
    """The build stamp in the last commit describes that commit's pages and
    the source they were built from (scripts/check_live.py --local --ref
    HEAD). It reads the commit, not the folder: run it after committing
    and before pushing. Skipped while that script is not in the checkout;
    a warning, not a failure, on a pull request, where the pages cannot
    be rebuilt (a fork has no data/)."""

    script = SCRIPT_DIR / "check_live.py"
    if not script.exists():
        raise Skipped("scripts/check_live.py is not in this checkout, so no build stamp was compared")
    done = run([sys.executable, str(script), "--local", "--ref", "HEAD"])
    said = [line for line in done.stdout.strip().splitlines() if line.strip()]
    if done.returncode == 0:
        return said[-1] if said else "the build stamp describes the commit"
    message = ((said[-1] if said else "") + f" (check_live.py --local --ref HEAD, exit {done.returncode})\n"
               + (done.stdout + done.stderr).strip()[-800:]
               + "\nIf a script step 17 runs or a template changed, run scripts/22_build_season_pages.py and "
               "commit the pages and build.js with the change.").strip()
    if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
        raise Warned(message)
    raise Failed(message)


CHECKS = {
    "pages": check_pages_exist,
    "plans": check_plans,
    "rules": check_rules,
    "js": check_javascript,
    "template": check_template,
    "pitches": check_pitch_files,
    "site": check_site,
    "surface": check_surface,
    "frozen": check_frozen,
    "challenger": check_challenger,
    "syntax": check_syntax,
    "imports": check_imports,
    "readme": check_readme_links,
    "workflows": check_workflows,
    "stamp": check_build_stamp,
}
ANNOTATION = {"FAIL": "error", "warn": "warning", "skip": "notice"}


def main():
    parser = argparse.ArgumentParser(description="Checks that need no data/ (see the docstring).")
    parser.add_argument("names", nargs="*", help="checks to run (default: all)")
    parser.add_argument("--list", action="store_true", help="name the checks and stop")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):            # a hitter's name in a message, on a Windows console
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if args.list:
        for name, fn in CHECKS.items():
            print(f"{name:10s} {' '.join(fn.__doc__.split())}")
        return 0
    unknown = [n for n in args.names if n not in CHECKS]
    if unknown:
        parser.error(f"no check named {', '.join(unknown)}; --list names them")

    on_github = os.environ.get("GITHUB_ACTIONS") == "true"
    rows = []
    for name in args.names or CHECKS:
        started = time.time()
        try:
            detail, state = CHECKS[name](), "ok"
        except Failed as e:
            detail, state = str(e), "FAIL"
        except Warned as e:
            detail, state = str(e), "warn"
        except Skipped as e:
            detail, state = str(e), "skip"
        except Exception as e:                      # a check that crashes is a failed check
            detail, state = f"{type(e).__name__}: {e}", "FAIL"
        rows.append((name, state, detail))
        print(f"{state:4s}  {name:10s} {detail}   [{time.time() - started:.1f}s]", flush=True)
        if on_github and state in ANNOTATION:
            first = (detail.splitlines() or [""])[0].replace("%", "%25").replace("\r", "%0D")
            print(f"::{ANNOTATION[state]} title=ci_checks {name}::{first}", flush=True)

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("### Checks on the committed pages and files\n\n| | check | result |\n|---|---|---|\n")
            shown = {"ok": "pass", "FAIL": "**FAIL**", "warn": "**warning**", "skip": "skipped"}
            for name, state, detail in rows:
                cell = detail.replace("|", "\\|").replace("\n", "<br>")
                out.write(f"| {shown[state]} | `{name}` | {cell} |\n")
    tally = {state: [name for name, s, _ in rows if s == state] for state in ("ok", "FAIL", "warn", "skip")}
    print(f"\n{len(tally['ok'])} of {len(rows)} checks pass"
          + "".join(f"; {len(tally[state])} {word} ({', '.join(tally[state])})"
                    for state, word in (("FAIL", "FAILED"), ("warn", "warned"), ("skip", "skipped")) if tally[state]))
    return 1 if tally["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
