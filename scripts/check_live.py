"""
Is the live site serving what local main has?

    python scripts/check_live.py              the answer, in a few seconds
    python scripts/check_live.py --full       compare every file by content (about 30 MB)
    python scripts/check_live.py --wait 900   after a push: ask again every 30 s, for up to
                                              900 seconds, until the answer is yes
    python scripts/check_live.py --local      no network: only check the build stamp in
                                              the commit against the commit

GitHub Pages serves the main branch as it is, so every file the site
serves is a file in a commit, and git already knows each one's id (the
SHA-1 of its bytes). This script lists the site's files in the commit
(the root index.html, .nojekyll, and every .html, .js and .bin under
results/xchase/player_cards/), fetches them from the live site and
compares: the small ones by content, the season pages and pitch files by
size (by content with --full). It compares the COMMIT main, not the
working folder, so uncommitted files are named but not compared.

The build stamp (results/xchase/player_cards/build.js, written by step
17) is asked for first. It carries the id of every season's page and
pitch file, so a site serving another build serves another stamp, and
then nothing else is asked for: the answer is already no, and a file
that is new in this commit must not be requested before the site has it
(the CDN keeps a "not found" answer, for longer than the ten minutes it
keeps a file: at least 29 minutes, measured 2026-12-05). When the site
has no stamp at all, only the files that were in the commit before the
stamp existed are compared. A commit that is not pushed is not looked
for on the site at all.

The stamp in the commit is also checked against the commit: that each
season's entry describes the page and pitches committed beside it, and
that the source the pages were built from is the source in the commit.
--local does only this. What it does not prove: the fingerprint covers
the scripts and the two templates, not the result files step 17 reads
(steps 13, 15, 16, 19 and 20 write them), so a rerun of one of those
committed without step 22 leaves stale pages and a stamp that still
matches.

Exit codes: 0 the live site is serving the commit; 1 it is not (not
pushed, not published yet, or an old build); 2 the check could not be
made (no network, an answer that was neither a file nor "not found", no
git, no such commit). --strict also returns 1 when the site matches but
the stamp does not match the commit. --local returns 0 when the stamp
matches the commit and 1 when it does not or there is none. The last
line printed is the answer in one sentence, starting OK, DIFFERENT,
STAMP or COULD NOT CHECK.

With --wait, a look that could not be made is tried again like one that
said no, and the exit code is the last look's. Waiting ends at once on a
commit that is not pushed. With --wait and --full together, the files
are compared the quick way until that says yes and then all by content.

The commit compared is the branch main, or HEAD where there is no such
branch (--ref names another; --ref HEAD is the checked-out commit).

Standard library only (certifi's certificates are used when it happens
to be installed). The requests are plain GET and HEAD to the site's own
address with a generic User-Agent: no cookies, no query string, no
token. A query string would not get past the CDN's copy anyway (it
ignores them; measured 2026-12-05), so after a push the answer can lag
by ten minutes or more: that is what --wait is for. The quick comparison
cannot see a changed pitches.bin by itself (9 bytes a pitch, so a
season's file keeps its size); the stamp, compared by content, does.
One `git ls-remote origin` asks GitHub where main is (--no-remote skips
it). Nothing is written, here or there.
"""

import argparse
import http.client
import os
import ssl
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_site  # noqa: E402

SITE_PATHS = ("index.html", ".nojekyll", "results/xchase/player_cards")
WEB_SUFFIXES = (".html", ".js", ".bin")
CARDS_PATH = "results/xchase/player_cards"
STAMP_PATH = f"{CARDS_PATH}/{card_site.BUILD_JS}"
SMALL = 64 * 1024            # files up to this size are compared by content without --full
USER_AGENT = "site-check/1.0"
RETRY_SECONDS = 30
CDN_SECONDS = 600            # the site's Cache-Control: max-age on a file it has
NOT_FOUND_MINUTES = 29       # how long the CDN was seen answering "not found" for a file asked for too early

NO_STAMP = f"the commit has no build stamp ({STAMP_PATH}): step 22 writes it"

OK, DIFFERENT, COULD_NOT = 0, 1, 2


class CouldNotCheck(Exception):
    """The look could not be made. again: whether asking later could go better."""

    def __init__(self, message, again=True):
        super().__init__(message)
        self.again = again


def say(line):
    print(line, flush=True)


def git(*args):
    return card_site.git(*args)


def site_files(ref):
    """{path: (blob id, size)} for the files the site serves from a commit."""
    blobs = card_site.tree_blobs(ref, SITE_PATHS)
    return {p: v for p, v in blobs.items() if p.endswith(WEB_SUFFIXES) or p == ".nojekyll"}


# --------------------------------------------------
# THE COMMIT
# --------------------------------------------------

def describe_commit(ref):
    return (git("show", "-s", "--format=%h  %cs  %s", ref) or "").strip()[:100]


def is_shallow():
    """A clone without its history (CI's depth-1 checkout): nothing can be
    said there about which older commit the live site matches."""
    return (git("rev-parse", "--is-shallow-repository") or "").strip() == "true"


def remote_state(ref, sha, ask):
    """One line on where origin's main is, and True when `ref` is pushed."""
    remote = None
    if ask:
        try:
            run = subprocess.run(["git", "ls-remote", "origin", "refs/heads/main"], cwd=card_site.PROJECT_DIR,
                                 capture_output=True, encoding="utf-8", errors="replace", timeout=20,
                                 env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
            if run.returncode == 0 and run.stdout.strip():
                remote = run.stdout.split()[0]
        except (OSError, subprocess.TimeoutExpired):
            pass
    source = "origin"
    if remote is None:
        remote = (git("rev-parse", "--verify", "--quiet", "refs/remotes/origin/main") or "").strip() or None
        source = "origin (as of the last fetch)"
    if remote is None:
        return f"{source}: unknown", True
    if remote == sha:
        return f"{source}: {remote[:7]}, the same commit", True
    if git("cat-file", "-e", remote + "^{commit}") is None:
        return f"{source}: {remote[:7]}, a commit this checkout does not have (pull)", True
    ahead = (git("rev-list", "--count", f"{remote}..{sha}") or "0").strip()
    behind = (git("rev-list", "--count", f"{sha}..{remote}") or "0").strip()
    if ahead != "0":
        return f"{source}: {remote[:7]}; {ref} has {ahead} commit(s) NOT PUSHED", False
    return f"{source}: {remote[:7]}, {behind} commit(s) ahead of {ref} (pull)", True


def describe_stamp(seasons, label):
    """'stamp: 2025, 2026 built ...' lines, the seasons with the same build together."""
    groups = {}
    for season, entry in seasons.items():
        if isinstance(entry, dict):
            groups.setdefault(card_site.describe_build(entry), []).append(season)
    return [f"{label}: {', '.join(group)} {what}" for what, group in groups.items()]


def stamp_report(ref, sha, files):
    """Lines on the stamp in the commit, and the problems found in it."""
    text = git("show", f"{sha}:{STAMP_PATH}")
    stamp = card_site.read_build_js(text or "")
    seasons = stamp.get("seasons", {})
    if not seasons:
        return [], [NO_STAMP]
    problems = []
    listed = stamp.get("source_files") or []
    in_commit = {p: blob for p, (blob, _) in card_site.tree_blobs(sha, listed).items()}
    gone = sorted(set(listed) - set(in_commit))
    commit_source = card_site.fingerprint(in_commit) if listed and not gone else None
    if gone:
        problems.append(f"the stamp lists source that is not in {ref} ({', '.join(gone)}): run step 22")
    for season, entry in seasons.items():
        for key, name in (("page", "index.html"), ("pitches", "pitches.bin")):
            committed = files.get(f"{CARDS_PATH}/{season}/{name}", (None, 0))[0]
            if entry.get(key) != committed:
                problems.append(f"the {season} stamp does not describe the committed {name} "
                                "(one was committed without the other)")
        if commit_source and entry.get("source") != commit_source:
            problems.append(f"the {season} page was not built from the source in {ref} "
                            f"(stamp {entry.get('source')}, commit {commit_source}): run step 22")
    for season in sorted(p.split("/")[-2] for p in files
                         if p.startswith(CARDS_PATH + "/") and p.endswith("/index.html")
                         and p.count("/") == CARDS_PATH.count("/") + 2):
        if season not in seasons:
            problems.append(f"the {season} page has no stamp: run step 22")
    return describe_stamp(seasons, "stamp"), problems


def before_the_stamp(sha):
    """The commit before the one that first added the stamp, or None (no
    stamp in this history, or a clone too shallow to say)."""
    added = (git("log", "--diff-filter=A", "--format=%H", sha, "--", STAMP_PATH) or "").split()
    if not added:
        return None
    return (git("rev-parse", "--verify", "--quiet", added[-1] + "^") or "").strip() or None


# --------------------------------------------------
# THE LIVE SITE
# --------------------------------------------------

def certificates():
    """certifi's certificates when it is installed, else the system's. The
    project's .venv Python finds no system certificates on the Mac
    (CERTIFICATE_VERIFY_FAILED) and has certifi; a plain python3 and
    GitHub's runners have the system's."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


class Site:
    def __init__(self, url):
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or not parts.netloc:
            raise CouldNotCheck(f"not an https address: {url}", again=False)
        self.host, self.base = parts.netloc, parts.path.rstrip("/") + "/"
        self.conn = None
        self.deployed, self.age = None, 0

    def ask(self, method, path):
        """(status, body or None, content length or None), the status 200
        or 404; any other answer is CouldNotCheck. One connection,
        reopened once if it drops."""
        target = self.base + urllib.parse.quote(path)
        for attempt in (1, 2):
            try:
                if self.conn is None:
                    self.conn = http.client.HTTPSConnection(self.host, timeout=60, context=certificates())
                self.conn.request(method, target, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
                response = self.conn.getresponse()
                body = response.read()
                break
            except (OSError, http.client.HTTPException) as error:
                self.conn = None
                if attempt == 2:
                    raise CouldNotCheck(f"{method} {self.host}{target}: {error}")
        if response.status not in (200, 404):
            raise CouldNotCheck(f"{method} {self.host}{target}: HTTP {response.status}")
        if response.status == 200:
            self.deployed = self.deployed or response.getheader("Last-Modified")
            age = response.getheader("Age") or ""
            self.age = max(self.age, int(age) if age.isdigit() else 0)
        length = response.getheader("Content-Length") or ""
        return response.status, (body if method == "GET" else None), (int(length) if length.isdigit() else None)


def compare(site, files, full):
    """Fetch every file. Returns (differences, what the live site has, counts);
    what it has is {path: blob id} for a file fetched whole, {path: size}
    for one only asked about, and None for one that is not there."""
    differences, live, by_content, by_size = [], {}, 0, 0
    for path, (sha, size) in sorted(files.items(), key=lambda item: (item[1][1], item[0])):
        status, length = 200, None
        if not full and size > SMALL:
            status, _, length = site.ask("HEAD", path)
        if status == 200 and length is None:        # a small file, --full, or a HEAD answer without a length
            status, body, _ = site.ask("GET", path)
            by_content += 1
            if status == 200:
                live[path] = card_site.blob_sha(body)
                if live[path] != sha:
                    differences.append((path, f"content differs ({len(body):,} bytes live, {size:,} in the commit)"))
        elif status == 200:
            by_size += 1
            live[path] = length
            if length != size:
                differences.append((path, f"size differs ({length:,} bytes live, {size:,} in the commit)"))
        if status != 200:
            live[path] = None
            differences.append((path, "not found on the live site (HTTP 404)"))
    return sorted(differences), live, (by_content, by_size)


def commit_live_matches(ref, live):
    """The newest commit on `ref` whose site files are what the live site
    has (the same content where a file was fetched whole, the same size
    where it was only asked about, absent where it was not found), as
    (short id and date, site commits since), or None."""
    paths = sorted(live)
    if not paths:
        return None
    history = (git("rev-list", "-n", "400", ref, "--", *SITE_PATHS) or "").split()
    for behind, commit in enumerate(history):
        there = card_site.tree_blobs(commit, paths)
        if all(live[p] in there.get(p, (None, None)) if live[p] is not None else p not in there for p in paths):
            return (git("show", "-s", "--format=%h (%cs)", commit) or commit[:7]).strip(), behind
    return None


def placed(ref, sha, live, out):
    """Say which commit the live site matches, where the history can tell."""
    if is_shallow():
        return
    match = commit_live_matches(sha, live)
    if match and match[1]:
        out(f"the live site matches {ref} as of {match[0]}, {match[1]} site commit(s) back")
    elif not match:
        out(f"the live site matches no commit on {ref} (a newer commit pushed from elsewhere, "
            "or a half-finished deploy)")


def hints(out, not_found=False):
    out(f"-> pushed in the last few minutes? Pages takes a minute or two and the CDN keeps a copy for up to "
        f"{CDN_SECONDS // 60} minutes: run again with --wait 900")
    if not_found:
        out("-> a file that is new in the commit and was asked for before the site had it: the CDN goes on "
            f"answering 'not found' for longer than that (seen: at least {NOT_FOUND_MINUTES} minutes). Ask again later")
    out("-> otherwise Pages is not publishing: on GitHub, Settings > Pages, the source must be "
        "'Deploy from a branch', main, / (root). From 2026-10-23 to 2026-12-05 it was 'GitHub Actions' "
        "with no workflow, and nothing published")


# --------------------------------------------------
# THE ANSWER
# --------------------------------------------------

def check(args, full=False, out=say, site_class=None, diagnose=True):
    """One look. Returns (exit code, whether asking again later could
    change the answer); the last line it prints is the answer. diagnose:
    when the live site has another build's stamp or none, also say how far
    back it is and what to do (--wait leaves that to its last look, so a
    look before it is one request)."""
    if args.ref is None:
        args.ref = "main" if git("rev-parse", "--verify", "--quiet", "refs/heads/main") else "HEAD"
    ref = args.ref
    sha = (git("rev-parse", "--verify", "--quiet", ref + "^{commit}") or "").strip()
    if not sha:
        raise CouldNotCheck(f"no commit {ref!r} here (is this the project's git checkout, and is git installed?)",
                            again=False)
    files = site_files(sha)
    if not files:
        raise CouldNotCheck(f"{ref} has no site files", again=False)
    if sha.startswith(ref):         # --ref was a commit id: call it by its short id
        ref = sha[:7]
    name = ref if ref == sha[:7] else f"{ref} ({sha[:7]})"
    out(f"{ref}: {describe_commit(sha)}")
    stamp_lines, problems = stamp_report(ref, sha, files)
    more = f" (and {len(problems) - 1} more)" if len(problems) > 1 else ""

    if args.local:
        for line in stamp_lines:
            out(line)
        if problems == [NO_STAMP]:
            out(f"STAMP: {name} has no build stamp ({STAMP_PATH}): step 22 writes it")
            return DIFFERENT, False
        for problem in problems:
            out(f"  {problem}")
        if problems:
            out(f"STAMP: the build stamp does not describe {name}: {problems[0]}{more}")
            return DIFFERENT, False
        out(f"OK: the build stamp describes {name}: every page is the one committed, built from the commit's source")
        return OK, False

    remote_line, pushed = remote_state(ref, sha, not args.no_remote)
    out(remote_line)
    dirty = (git("status", "--porcelain", "--", *SITE_PATHS) or "").strip()
    if dirty:
        out(f"working folder: {len(dirty.splitlines())} site file(s) changed or new and not committed "
            f"(not compared: this checks the commit)")
    for line in stamp_lines:
        out(line)
    for problem in problems:
        out(f"  NOTE: {problem}")
    if not pushed:
        # nothing is asked of the site: it cannot have this commit, and asking for a file it
        # does not have yet makes the CDN keep the "not found"
        out(f"DIFFERENT: {name} is not pushed, so the live site cannot be serving it: git push origin main")
        return DIFFERENT, False

    site = (site_class or Site)(args.url)
    rest, asked_stamp = dict(files), False
    if STAMP_PATH in files:
        status, body, _ = site.ask("GET", STAMP_PATH)
        asked_stamp = True
        del rest[STAMP_PATH]
        if status == 200 and card_site.blob_sha(body) != files[STAMP_PATH][0]:
            # another build's stamp: say which, and ask for nothing else
            live_blob = card_site.blob_sha(body)
            live_stamp = card_site.read_build_js(body.decode("utf-8", errors="replace"))
            for line in describe_stamp(live_stamp.get("seasons", {}), "live stamp"):
                out(line)
            if diagnose:
                placed(ref, sha, {STAMP_PATH: live_blob}, out)
                hints(out)
            out(f"DIFFERENT: the live site is serving another build, not {name}: its build stamp is not the commit's")
            return DIFFERENT, True
        if status == 404:
            # no stamp on the live site: an older build than the first stamped one, or the CDN is
            # still answering "not found". Only files that were there before the stamp are safe to ask for.
            before = before_the_stamp(sha) if diagnose else None
            old = {p: v for p, v in rest.items() if p in site_files(before)} if before else {}
            new = len(files) - len(old)
            if not old:
                if diagnose:
                    hints(out, not_found=True)
                out(f"DIFFERENT: the live site has no build stamp ({STAMP_PATH}: not found), "
                    f"so it is not serving {name}")
                return DIFFERENT, True
            differences, live, _ = compare(site, old, full)
            out(f"live: {args.url} has no build stamp; compared the {len(old)} files older than the stamp")
            if not differences:
                out(f"-> every older file is the commit's, so the deploy has happened: the CDN goes on answering "
                    f"'not found' for a file that was asked for before the site had it, for longer than "
                    f"{CDN_SECONDS // 60} minutes (seen: at least {NOT_FOUND_MINUTES}). Ask again later")
                out(f"DIFFERENT: the live site serves {name} except {new} file(s) new since the stamp was added, "
                    f"which it answers 'not found' for ({STAMP_PATH} among them)")
                return DIFFERENT, True
            for path, why in differences:
                out(f"  {path}: {why}")
            placed(ref, sha, {**live, STAMP_PATH: None}, out)
            hints(out)
            out(f"DIFFERENT: the live site is not serving {name}: it has no build stamp and "
                f"{len(differences)} of the {len(old)} older files differ")
            return DIFFERENT, True

    # the stamp served is the commit's (or the commit has none): compare the rest
    quick_first = bool(full and args.wait)        # while waiting, all by content only once the quick way says yes
    differences, live, (by_content, by_size) = compare(site, rest, full and not quick_first)
    if quick_first and not differences:
        differences, live, (by_content, by_size) = compare(site, rest, True)
    by_content += asked_stamp
    out(f"live: {args.url} deployed {site.deployed or 'unknown'} (its Last-Modified); "
        f"the copy served was up to {site.age} s old")
    out(f"compared {len(files)} files: {by_content} by content, {by_size} by size"
        + ("" if not by_size else " (--full compares all by content)"))
    if not differences:
        if problems and args.strict:
            out(f"STAMP: the live site is serving {name}, but the build stamp does not describe the commit: "
                f"{problems[0]}{more}")
            return DIFFERENT, False
        out(f"OK: the live site is serving {name}")
        return OK, False
    for path, why in differences:
        out(f"  {path}: {why}")
    if asked_stamp:
        missing = sum("not found" in why for _, why in differences)
        out("-> the build stamp served is the commit's, so the deploy has happened; the CDN keeps its copy of each "
            f"file for up to {CDN_SECONDS // 60} minutes"
            + (f", and goes on answering 'not found' for a file asked for before the site had it for longer "
               f"(seen: at least {NOT_FOUND_MINUTES} minutes)" if missing else "")
            + ": run again with --wait 900")
    else:
        placed(ref, sha, live, out)
        hints(out)
    out(f"DIFFERENT: {len(differences)} of {len(files)} files on the live site are not the ones in {name}")
    return DIFFERENT, True


def run(args, out=say, site_class=None, sleep=time.sleep, clock=time.time):
    """The look, repeated while --wait has time left. Returns the exit code."""
    deadline = clock() + args.wait
    while True:
        last = clock() + RETRY_SECONDS > deadline
        try:
            code, again = check(args, args.full, out, site_class, diagnose=last)
        except CouldNotCheck as error:
            out(f"COULD NOT CHECK: {error}")
            code, again = COULD_NOT, error.again
        if last or not again:
            return code
        out(f"\n... asking again in {RETRY_SECONDS} s ({deadline - clock():.0f} s left)\n")
        sleep(RETRY_SECONDS)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Is the live site serving what local main has?")
    parser.add_argument("--full", action="store_true", help="compare every file by content (about 30 MB)")
    parser.add_argument("--wait", type=float, default=0, metavar="SECONDS",
                        help="ask again every 30 s for up to this long, until the answer is yes")
    parser.add_argument("--local", action="store_true",
                        help="no network: only check the build stamp in the commit against the commit")
    parser.add_argument("--ref", default=None,
                        help="the commit to compare with (default: main, or HEAD where there is no branch main)")
    parser.add_argument("--url", "--base-url", default=card_site.SITE_URL, help="the site's address")
    parser.add_argument("--no-remote", action="store_true", help="do not ask origin where main is")
    parser.add_argument("--strict", action="store_true",
                        help="exit 1 also when the stamp does not match the commit")
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(run(parse_args()))
