"""
The card site's season folders. Step 17 writes one page per season into
results/xchase/player_cards/<season>/ and uses three small things:

  built_seasons(page)        the seasons that already have that page
  write_seasons_js()         player_cards/seasons.js, the list every
                             season's page reads for its season switcher
  write_redirect(page)       player_cards/<page>, which sends the old
                             address to the newest season's page, keeping
                             the hitter in the URL hash and any query
  write_roster_redirect()    the roster's old page, teams.html, sent into
                             the page's roster view with its ?team= kept
  write_root_redirect()      the project's index.html, the site's front
                             door, sent to the newest season's page, which
                             opens on the roster
  write_build_js(season)     player_cards/build.js, the build stamp: what
                             each season's page was built from, read by
                             the page's footer and by check_live.py
"""

import ast
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
CARDS_DIR = PROJECT_DIR / "results" / "xchase" / "player_cards"
SEASON_RE = re.compile(r"^\d{4}$")


def built_seasons(page):
    """Seasons with player_cards/<season>/<page> on disk, oldest first."""
    return sorted(int(d.name) for d in CARDS_DIR.iterdir()
                  if d.is_dir() and SEASON_RE.match(d.name) and (d / page).exists())


def write_seasons_js(*extra):
    """Every season with a cards page, plus any given (the one being
    built, whose page may not be written yet)."""
    seasons = sorted(set(built_seasons("index.html")) | set(extra))
    (CARDS_DIR / "seasons.js").write_text(
        "// Written by step 17: the seasons with a page in this folder.\n"
        f"window.CHASE_SEASONS = {seasons};\n", encoding="utf-8")
    return seasons


def write_redirect(page, season, title):
    """player_cards/<page> -> <season>/<page>, hash and query kept."""
    target = f"{season}/{page}"
    (CARDS_DIR / page).write_text(encoding="utf-8", data=f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<title>{title}</title>
<script>location.replace("{target}" + location.search + location.hash);</script>
<meta http-equiv="refresh" content="0; url={target}">
<p style="font-family: system-ui, sans-serif; padding: 24px">One page per season now.
The newest is <a href="{target}">{target}</a>; the season switcher is on the page.</p>
</html>
""")


def write_root_redirect(season):
    """The project root's index.html (GitHub Pages serves it at the site's
    address) -> the newest season's page, hash and query kept; the page
    opens on the roster, the front page, so a reader lands on every
    hitter without a click. Without JavaScript, the links."""
    target = f"results/xchase/player_cards/{season}/index.html"
    (PROJECT_DIR / "index.html").write_text(encoding="utf-8", data=f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Chase Value: xChase+ and the decision cards</title>
<meta name="description" content="Every chase priced in runs, a score for every qualified MLB hitter since 2021, and a one-page plan for each.">
<meta property="og:title" content="Chase Value: xChase+ and the decision cards">
<meta property="og:description" content="Every chase priced in runs, a score for every qualified MLB hitter since 2021, and a one-page plan for each.">
<meta property="og:type" content="website">
<meta property="og:image" content="https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/figures/chase_plus_vs_chase_rate.png">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='8' cy='8' r='7' fill='%23c0392b'/%3E%3C/svg%3E">
<script>location.replace("{target}" + location.search + location.hash);</script>
<meta http-equiv="refresh" content="0; url={target}">
<style>
body {{ margin: 0; padding: 40px 16px; font-family: "Avenir Next", "Nunito Sans", system-ui, -apple-system, "Segoe UI", sans-serif; line-height: 1.5; }}
main {{ max-width: 720px; margin: 0 auto; display: grid; gap: 14px; }}
h1 {{ margin: 0; font-size: 26px; }}
p {{ margin: 0; }}
</style>
<main>
  <h1>Chase Value: xChase+ and the decision cards</h1>
  <p>By Samuel Sullivan · <a href="https://www.linkedin.com/in/SamuelOttoSullivan">LinkedIn</a></p>
  <p>Chase rate counts how often a hitter swings at pitches outside the zone and treats every one as the same mistake. This project prices every chase in runs with Statcast data, ranks every qualified hitter, and turns the number into a one-page plan a coach can hand to a player.</p>
  <p>Opening <a href="{target}">the roster and the decision cards, {season}</a> (every season since 2021 is on the page's season switcher). Also: <a href="https://github.com/samuelosullivan6-rgb/ChasePlus#readme">the method and the evidence</a> and <a href="https://github.com/samuelosullivan6-rgb/ChasePlus/blob/main/results/xchase/noted_players/README.md">the noted hitters' printable cards</a>.</p>
</main>
</html>
""")


def write_roster_redirect(path, target):
    """<path> -> <target>#roster, or #roster/<TEAM> when the old address
    carried ?team=<team>. The roster was its own page, teams.html, until
    October 2026; it is a view of the cards page now."""
    path.write_text(encoding="utf-8", data=f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<title>xChase+</title>
<script>
var team = new URLSearchParams(location.search).get("team");
location.replace("{target}#roster" + (team ? "/" + encodeURIComponent(team.trim().toUpperCase()) : ""));
</script>
<meta http-equiv="refresh" content="0; url={target}#roster">
<p style="font-family: system-ui, sans-serif; padding: 24px">The roster is a view of the cards page now:
<a href="{target}#roster">{target}#roster</a>. The team filter and the season switcher are on the page.</p>
</html>
""")


# --------------------------------------------------
# THE BUILD STAMP
# --------------------------------------------------
# player_cards/build.js says what each season's page was built from. It is
# one small file beside seasons.js, so a rebuild that changes nothing in a
# page leaves the 2.6 MB page byte for byte as it was, and leaves the stamp
# byte for byte too. The page footer reads it (<script src="../build.js">)
# and scripts/check_live.py reads it from the commit and from the live site.
#
# A page is committed after it is built, so the stamp cannot name the
# commit that contains it. It names the commit the build started from
# ("commit"), says whether the source it ran was that commit's ("clean"),
# and carries a fingerprint of that source ("source"), which check_live.py
# recomputes from any commit: when a commit's own source has the stamp's
# fingerprint, its pages were built from its source.
#
# The fingerprint covers the scripts and the two templates, not the inputs
# step 17 reads from results/ (steps 13, 15, 16, 19 and 20 write them): a
# rerun of one of those committed without step 22 is not seen here.

REPO_URL = "https://github.com/samuelosullivan6-rgb/ChasePlus"
SITE_URL = "https://samuelosullivan6-rgb.github.io/ChasePlus/"
SCRIPTS_DIR = Path(__file__).resolve().parent
TEMPLATES = ("player_cards.html", "card_surfaces.js")     # what step 17 reads from scripts/templates/
BUILD_JS = "build.js"
BUILD_RE = re.compile(r"window\.CHASE_BUILD\s*=\s*(\{.*\})\s*;", re.S)
SAME_BUILD = ("source", "model_run", "page", "pitches")   # equal in two entries: the same build


def blob_sha(data, text=False):
    """The id git gives these bytes as a blob (what `git ls-tree` prints).
    text=True drops carriage returns first: git stores a text file checked
    out with CRLF line endings (Windows, core.autocrlf) with LF."""
    if text:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def fingerprint(blobs):
    """{path: blob id} -> 16 hex characters."""
    lines = "".join(f"{sha} {path}\n" for path, sha in sorted(blobs.items()))
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()[:16]


def git(*args):
    """A git command's output in this project, or None when git, the
    repository or the thing asked for is not there."""
    try:
        run = subprocess.run(["git", *args], cwd=PROJECT_DIR, capture_output=True,
                             encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return run.stdout if run.returncode == 0 else None


def tree_blobs(ref, paths):
    """{path: (blob id, size)} for these files or folders in a commit."""
    out = git("ls-tree", "-r", "-l", "-z", ref, "--", *paths) if paths else None
    blobs = {}
    for record in (out or "").split("\0"):
        if "\t" in record:
            meta, path = record.split("\t", 1)
            _, kind, sha, size = meta.split()
            if kind == "blob":
                blobs[path] = (sha, int(size))
    return blobs


def head_commit():
    """HEAD of the checkout this project folder is the top of. None in a
    download without .git and in a college workspace, which sits inside
    this repository (college/<name>/) but is not it."""
    top = (git("rev-parse", "--show-toplevel") or "").strip()
    if not top or not os.path.samefile(top, PROJECT_DIR):
        return None
    return (git("rev-parse", "HEAD") or "").strip() or None


def file_ids(files, in_checkout):
    """{path: blob id} for files on disk, given as {path: is it text}. In a
    checkout git is asked, so the id is the one a commit of the file would
    carry whatever this machine's line-ending settings are; elsewhere it
    is computed here, a text file's with LF line endings."""
    paths = list(files)
    if in_checkout and paths:
        ids = (git("hash-object", "--", *paths) or "").split()
        if len(ids) == len(paths):
            return dict(zip(paths, ids))
    return {p: blob_sha((PROJECT_DIR / p).read_bytes(), text=files[p]) for p in paths}


def local_imports(path):
    """The names a script imports, anywhere in it (an import inside a
    function counts: it is source whether or not this run reached it)."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return set()
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.add(node.module.split(".")[0])
    return names


def source_files(script=None):
    """The files a page is built from, relative to the project: the step
    that is running (or `script`), every module in scripts/ it imports,
    directly or through another, every module loaded from scripts/ by now,
    and the two page templates by name. Nothing is listed by hand, so a
    module step 17 starts importing is covered the day it is imported, and
    a stray file in scripts/templates/ (.DS_Store) is not source. A file
    git ignores is not source either. Only scripts/<name>.py is followed:
    a package (a folder of modules under scripts/) would not be found, and
    there is none."""
    if script is None:
        script = getattr(sys.modules.get("__main__"), "__file__", None)
    waiting = [Path(script).resolve()] if script else []
    for module in list(sys.modules.values()):
        file = getattr(module, "__file__", None)
        if file and file.endswith(".py"):
            waiting.append(Path(file).resolve())
    found = set()
    while waiting:
        path = waiting.pop()
        if path in found or path.parent != SCRIPTS_DIR or not path.is_file():
            continue
        found.add(path)
        waiting.extend(SCRIPTS_DIR / f"{name}.py" for name in local_imports(path))
    found.update(p for p in (SCRIPTS_DIR / "templates" / name for name in TEMPLATES) if p.is_file())
    paths = sorted(p.relative_to(PROJECT_DIR).as_posix() for p in found)
    if paths and head_commit():
        ignored = set((git("check-ignore", "--", *paths) or "").splitlines())
        paths = [p for p in paths if p not in ignored]
    return paths


def read_build_js(text=None):
    """The stamp as a dict ({} when the file is missing or unreadable).
    text: the file's text from somewhere else (a commit, the live site)."""
    if text is None:
        path = CARDS_DIR / BUILD_JS
        text = path.read_text(encoding="utf-8") if path.exists() else ""
    found = BUILD_RE.search(text)
    try:
        stamp = json.loads(found.group(1)) if found else {}
    except ValueError:
        stamp = {}
    return stamp if isinstance(stamp, dict) and isinstance(stamp.get("seasons", {}), dict) else {}


def write_build_js(season, model_run=None, paths=None, today=None):
    """Stamp one season's page, which must be written already. Returns the
    season's entry. An entry is kept as it is, date and commit included,
    when the rebuild changed nothing (same source, same model run, same
    page and pitches): it goes on naming the build that produced these
    bytes, so a rebuild that changes no page changes no file."""
    paths = source_files() if paths is None else list(paths)
    commit = head_commit()
    blobs = file_ids({p: True for p in paths}, commit)
    clean = None
    if commit:
        clean = blobs == {p: sha for p, (sha, _) in tree_blobs(commit, paths).items()}
    page = f"{(CARDS_DIR / str(season)).relative_to(PROJECT_DIR).as_posix()}/index.html"
    pitches = page.replace("index.html", "pitches.bin")
    built = file_ids({page: True, pitches: False}, commit)
    entry = {
        "built": (today or datetime.datetime.now(datetime.timezone.utc).date()).isoformat(),
        "commit": commit,
        "clean": clean,
        "source": fingerprint(blobs),
        "model_run": model_run,
        "page": built[page],
        "pitches": built[pitches],
    }
    seasons = read_build_js().get("seasons", {})
    old = seasons.get(str(season))
    if isinstance(old, dict) and all(old.get(k) == entry[k] for k in SAME_BUILD):
        entry = old
    seasons[str(season)] = entry
    seasons = {s: seasons[s] for s in sorted(seasons) if (CARDS_DIR / s / "index.html").exists()}
    dump = lambda value: json.dumps(value, ensure_ascii=False)  # noqa: E731
    body = ",\n".join(f"{dump(s)}: {dump(e)}" for s, e in seasons.items())
    with open(CARDS_DIR / BUILD_JS, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(
            "// Written by step 17 (card_site.write_build_js): what each season's page was built from.\n"
            "// The page footer and scripts/check_live.py read it.\n"
            "window.CHASE_BUILD = {\n"
            f'"repo": {dump(REPO_URL if commit else None)},\n'
            f'"source_files": {dump(paths)},\n'
            '"seasons": {\n' + body + "\n}\n};\n")
    return entry


def describe_build(entry):
    """One line for a build log: 'built 2026-12-05 from commit dad5021 plus
    uncommitted source (source 3fa2c81b9d0e4f17)'."""
    line = f"built {entry.get('built')}"
    if entry.get("commit"):
        line += f" from commit {str(entry['commit'])[:7]}"
        if not entry.get("clean"):
            line += " plus uncommitted source"
    return f"{line} (source {entry.get('source')})"
