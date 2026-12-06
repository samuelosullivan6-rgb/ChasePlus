# CI: the workflows GitHub runs

GitHub only runs a workflow that sits in `.github/workflows/`, and the git
token this project is pushed with is not allowed to create or change files
there (GitHub rejects the whole push). So the workflows are kept here, where
they are committed like any other file, and copied across by hand in the
browser.

To keep that copying rare, each workflow is split in two:

| Pasted by hand | Pushed normally | Runs | What it does |
|---|---|---|---|
| `ci/tests.yml`, as `.github/workflows/tests.yml` | `ci/tests/action.yml` | every push, pull requests from forks, by hand | Installs the four packages in `ci/requirements.txt` at the versions `requirements.txt` pins, runs `python -m unittest discover tests`, then `python scripts/ci_checks.py`: the checks that need no `data/`. About a minute and a half on GitHub (1m 25s and 1m 39s on its first two runs, 2026-12-06), most of it the unit tests |
| `ci/live.yml`, as `.github/workflows/live.yml` | `ci/live/action.yml` | every push to `main`, daily at 11:17 UTC, by hand | `python scripts/check_live.py --wait 900 --full`: waits up to 15 minutes for GitHub Pages, then checks that the hosted pages are the ones in the commit. Passes with a notice while `scripts/check_live.py` is not in the commit |

The pasted file holds only what GitHub reads from a workflow: the name, the
triggers, the permissions, when the job runs (in `tests.yml` the `if:` that
skips the second run of a pull request from this repository's own branch;
in `live.yml` the `concurrency` group that lets a newer push replace an
older wait), the timeout and the checkout, then one line, `uses: ./ci/tests`
(or `./ci/live`). The steps are in the `action.yml` beside it (a composite
action), which GitHub reads from the commit it is testing. So a new Python
or Node version, an action tag, the install line or a new step is an
ordinary push. Only a change to one of the things listed above (a trigger,
the daily time, the permissions, the `if:`, the `concurrency` group, a
timeout) needs a paste. What a run checks is in `scripts/ci_checks.py` and
`tests/`, which also push normally.

## Installing a workflow (once each)

1. Commit and push from the Mac or the PC first, so nothing is uncommitted.
2. On github.com open `ci/tests.yml`, press "Copy raw file". Then Add file >
   Create new file, type `.github/workflows/tests.yml` as the name, paste, and
   commit to `main`. That commit starts the first run of `tests`, and only of
   `tests`.
3. Do the same with `ci/live.yml` as `.github/workflows/live.yml`, which
   starts `live site`, but not straight after the push that first adds
   `results/xchase/player_cards/build.js`. First let GitHub Pages publish
   that push: the Actions tab lists a run named `pages build and deployment`
   for it (40 seconds on 2026-12-05). When that run is green, run
   `python scripts/check_live.py` on the Mac, and paste once it ends with
   `OK`. The reason: the first thing `live site` asks the site for is
   `build.js`, and when a file is asked for before the site has it, Pages
   goes on answering "not found" for that file for half an hour or more (at
   least 29 minutes, measured 2026-12-05), which is longer than the 15
   minutes the run waits. The same goes for `check_live.py` run by hand
   before the Pages run is green. If `live.yml` was pasted too early and its
   first run is red for that reason, rerun it from the Actions tab half an
   hour later. This is about the first publish of `build.js` only: once the
   site has the file, a later push changes it and Pages serves the new one
   within ten minutes.
4. Back on the Mac: `git pull --rebase` before the next push. It stops when
   tracked files have uncommitted changes: commit first, or use
   `git pull --rebase --autostash`.
5. `python scripts/ci_checks.py workflows` should then print
   `2 of 2 workflows in ci/ are pasted and identical`.

## The first runs

Both workflows were pasted on 2026-12-06 and their first runs passed:
`tests` ran the unit tests and all 14 checks in about a minute and a
half, and `live site` found the hosted site serving the commit (24 of 24
files) in 15 seconds. So GitHub accepts the composite actions as laid
out here. What these first runs did not show, and what to check if a run
looks wrong:

- The job has a step named `Run ./ci/tests` (or `./ci/live`) and inside it
  the Python and Node set-up, the install, `Ran ... tests` with `OK`, and the
  `ci_checks.py` lines. The run's summary page has the table of checks.
- If the job stops at that step with "Can't find 'action.yml'", the path in
  the pasted file does not match the folder here. If it says a step needs
  `shell`, the fault is in `action.yml`. Both are fixed by a normal push
  (`ci_checks.py workflows` tests both before the push).
- The unit tests pass on macOS and on GitHub's Ubuntu runner (first runs
  2026-12-06). A test that later fails on Linux by
  a rounding difference is fixed by its tolerance in `tests/`.
- "Post Run actions/setup-python" should save the pip cache, and the second
  run should restore it. If it does not, each run downloads 73 MB of wheels
  (about 20 seconds) and nothing else changes.
- Then prove a red run once: on a throwaway branch add a space after
  `<title>` in `scripts/templates/player_cards.html`, push, see `template`
  fail naming all six seasons, delete the branch.

If composite actions turn out not to work here, move the steps back into the
workflow: replace the `uses: ./ci/tests` line in the pasted file with the
steps of `ci/tests/action.yml` (without the `shell:` lines) and keep the two
copies the same.

## Changing a pasted workflow

Edit the copy here and push. That push shows one red run: the `workflows`
check fails and names the file, because the copy GitHub runs is now the old
one. Then open the copy under `.github/workflows/` on github.com, press the
pencil, select all, paste the new text and commit, and `git pull --rebase`
on the Mac. The two copies cannot drift apart unnoticed.

## The same checks by hand

From the project folder:

```
python -m unittest discover tests
python scripts/ci_checks.py
python scripts/check_live.py --wait 900
```

`ci_checks.py --list` names the checks, and `ci_checks.py plans js` runs the
named ones. Three of them read git, not the folder:

- `readme` and `site` ask `git ls-files` whether each linked or fetched file
  is tracked. A picture that is in the folder but ignored or never added
  fails here, as it would be missing on GitHub.
- `stamp` runs `scripts/check_live.py --local --ref HEAD`, which compares the
  build stamp in the last commit with that commit's pages and source. Run it
  after committing and before pushing. It is skipped while
  `scripts/check_live.py` is not in the checkout.

`check_live.py` without `--local` asks the hosted site, so run it after the
push. Pages keeps its copy of a file for ten minutes, which is what
`--wait 900` is for.

## The run GitHub will make, on the Mac

A test that imports a package beyond the four passes on the Mac, where
everything is installed, and fails on GitHub. To see what GitHub will see,
run the committed state in a clean copy with only the four packages (a few
minutes, most of it the unit tests; it takes about 430 MB, so delete both
folders afterwards):

```
git clone --depth 1 "file://$PWD" /tmp/chase_ci_try
python3.12 -m venv /tmp/chase_ci_venv
/tmp/chase_ci_venv/bin/python -m pip install -r ci/requirements.txt -c requirements.txt
cd /tmp/chase_ci_try
/tmp/chase_ci_venv/bin/python -m unittest discover tests
/tmp/chase_ci_venv/bin/python scripts/ci_checks.py
```

It clones the last commit of the branch you are on, so commit first. A test
that stops there with `ModuleNotFoundError` needs rewriting, or the package's
name added to `ci/requirements.txt`. The `imports` check may say a shared
module was `not tried` because a pinned package is not installed. That is a
pass: CI does not install matplotlib, and nothing it runs draws.

## What goes red, and what to do

- `template`: the template or `card_surfaces.js` was pushed without rebuilt
  pages. Run `python scripts/22_build_season_pages.py` and commit the pages.
- `stamp`: a script step 17 runs (step 17 itself, any module under
  `scripts/` it imports, the two templates) differs from the source the
  committed pages were built from, even by a comment. Run step 22 and commit
  the pages and `build.js` in the same push as the change. On a push this
  fails the run. On a pull request it is a warning, because a fork has no
  `data/` and cannot rebuild.
- `frozen`: `results/xchase/coaching/leak_predictions_2026.csv` or step 20's
  pre-registered criterion changed. Restore the file. The hashes in
  `scripts/ci_checks.py` are not the thing to edit. What is pinned in step
  20: the three constants by value, and by hash the docstring paragraph that
  states the rule, the block that applies it (from the criterion comment
  through the verdict row) and the lines that print it (level, slope, payoff,
  verdict). Each constant and each name the block sets may be set on one
  line only, so `LEVEL_TOLERANCE *= 4` or `level_pass = True` anywhere else
  fails too. What is not pinned: the code above the block that computes the
  numbers the rule reads (the summary rows and the payoff with its SE). A
  change there is a change to the method and shows in the diff of step 20,
  not in this check.
- `workflows`: see "Changing a pasted workflow".
- `live site`: the hosted pages are not the ones on `main` 15 minutes after
  a push, or at the daily check. Rerun it from the Actions tab once (after a
  red first run, half an hour later: "Installing a workflow", step 3). If it
  is still red, look at Settings > Pages: the source must be "Deploy from a
  branch", `main`, `/ (root)`.

GitHub switches a scheduled workflow off after 60 days without a commit. It
emails first, and one click on the Actions tab turns it back on.

## What CI cannot check

`data/` is not in the repository. So nothing here runs the numbered steps,
step 07's invariants or the coach's-note claims (`coach_notes.check`), and
nothing here can tell whether the committed leaderboards were written by the
committed step 04: step 07's fingerprint answers that, and it hashes the
data files with the code.
