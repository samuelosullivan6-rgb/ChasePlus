# Review, 2026-12-23

The aim was for a team analyst who digs in to find nothing wrong and to
understand the project quickly. Five checks ran: an independent rebuild of
the numbers from `data/raw/`, a code review for bugs and leaks, an audit of
every figure in README.md and METHODS.md against `results/`, a check of the
site on phone and desktop, and a five-minute read as a hiring analyst. The
2027 test, its frozen files and its rules were left alone, and nothing was
searched for a better xChase+ on 2021-2026.

**Later the same day:** the review branch was merged into `main`, and the
page patch was applied and every page rebuilt from the 2026-12-22 pull on
the branch `rebuild-2026-12-23`, which is not published. What that moved
is in [rebuild.md](rebuild.md). A pass over the "Left for later" list below, on
the branch `improve-2026-12-23` (also not published), is in
[improve.md](improve.md).

Everything below was done on the branch `review-2026-12-23`, merged into
`main` the same day.
**No commit on the branch changes a published number:** xChase+, Chase+,
ranks, plans, targets and every table and chart are as they were. Step 33
adds new numbers (a comparison with Savant) and changes none. Changes that
would move numbers are listed at the end as proposals, not made.

## What the checks found

- **The numbers hold up.** Rebuilt from the raw pitches by code written
  without reading the project's, 2021-2023 match the committed
  leaderboards to 0.016 points with every rank the same; a chain
  independent from the run values up correlates 0.9998 or better with
  the project.
  2024-2026 differ by up to 1.7 points because Savant has revised its
  records since the pages were built (see "Rebuilding the pages").
  No later season leaks into any next-season test, backtest, frozen
  prediction or multi-season estimate.
- **Two bugs.** Step 13 had a misspelt name on an error path (fixed). A
  card's team list counts spring-training and postseason games, which
  gave Moisés Ballesteros 2026 the wrong primary team and put 18
  hitter-seasons in the roster filter of a team they played for only in
  spring (fixed in the page patch below; no number moves).
- **Four rules the documents did not state**, now in METHODS.md: what the
  shrink target is, that the last half inning of a walk-off or called
  game is dropped, what "PA" counts, and that bunts put in play count as
  chases. Two of these are worth changing later (proposals 1 and 2).
- **Six figures in the documents were wrong** in the second decimal or a
  range end, and one was stated more strongly than its source (commit
  332cbba). Every other figure checked out.
- **The site works**: no overflow at any width tried, contrast passes,
  184 links resolve, and the live site is byte-identical to the checkout.
  The problems were a direct card link that shows nothing for 14 s on a
  slow phone, search that misses hyphens and initials, menus clipped on
  phones, and a root address with no preview text or image (all in the
  page patch).
- **What a reader missed most**: how xChase+ relates to Savant's
  swing/take run values and O-Contact% (now step 33), what the number is
  in plain units before any result, and how the run figures on a card
  relate to the leaderboard's.

## The commits on the branch

Each says before, after and why in its message; in short:

| Commit | What | Numbers |
|---|---|---|
| 332cbba | Six figures and two phrasings corrected in README and METHODS (e.g. a strikeout half-split -0.3 → -0.2; the ± range "7-10" → "about 7 to 11 for nine hitters in ten"; luck outliers 1.4 and 2.1 SE, not "1.4-1.9"; the boards against lefties rest on 27-30% of PA, not "a quarter") | none |
| f53d400 | The findings page printed white on near-black from a dark-mode browser; it now prints light | none |
| 613cbdc | Step 13's NameError; a test that fails on any name a script reads and never sets | none |
| 8f487c4 | Step 33, xChase+ beside Savant's swing/take run values and O-Contact%, with a METHODS section and tests | adds new ones |
| dd5c0af | METHODS: definitions (zone, distance, PA, dropped innings), the shrink target named correctly, three limitations, what a fresh pull moves | none |
| 75bc386 | README: the number defined before the results, the Savant comparison, 130 in runs, the run figures reconciled, the retro test and TrackMan path stated in full | none |
| 059515d | Findings page: "luck" kept for Chase+ minus xChase+ only | none |

What step 33 found, in one line each:

- Within a season xChase+ and Savant's chase-and-waste runs correlate at
  0.77-0.82; both are mostly chase rate (-0.78 to -0.83).
- On the same hitters, xChase+ repeats at 0.73, Savant's number at 0.68,
  Chase+ at 0.65: xChase+ is higher in all five pairs (by 0.041, 95%
  interval 0.004 to 0.081). The gain is the xwOBA pricing; Chase+, which
  prices a ball in play by its result as Savant does, repeats less than
  Savant's number.
- Chase rate plus misses per chase (one minus O-Contact%) explain 75-82%
  of xChase+.

## The page patch: apply at the next rebuild

[`page_fixes.patch`](page_fixes.patch) changes files the build stamp
covers (step 17, `card_site.py` and the card template), so committing it
without rebuilding all six season pages would fail CI's stamp check. It is
here to apply when the pages are next rebuilt:

```
git apply results/xchase/evaluation/2026-12-23/page_fixes.patch
python scripts/22_build_season_pages.py
```

| Change | Before | After |
|---|---|---|
| Card teams | Spring and postseason games counted | Regular season only, like the rest of the card; `tests/test_card_teams.py` |
| Opening a card | Nothing until the 2.3-2.5 MB pitch file is in (13.9 s at 1.6 Mbps) | Header, plan, leaks, target and counts at once; the pictures and the numbers table when the pitches arrive |
| Search | "kiner falefa", "crow armstrong", "aj ewing" found nothing | Hyphens, periods, apostrophes and spaced initials fold away |
| Phone menus | Season menu clipped "2026"; sort menu clipped | Team and season share a row, sort gets its own |
| Root address | No description, preview image or icon; "one-pitch plan" | All three; "one-page plan" |
| Roster lede | "scaled so 100 is average" | Says what it is compared with, and why the list starts with Runs lost |
| "How it works" link | METHODS.md | The README, which links METHODS |
| Runs lost column | "4+ inches off"; "Runs lost to choices..." | "4+ in off, per 600 PA"; says what it would take to get them back and what 0.0 means |
| "Does fixing a leak pay?" | Folded inside "What the numbers mean" | Under the plan, as on the printed card |

Tested on a copy of the branch: the 2021 page rebuilt with and without the
patch gives the same card CSV except Rougned Odor's team list (spring TEX
removed); 2022-2025 build (see below); the unit tests pass (883); and in a
browser, a card with the pitch file held back 6 s shows its name and plan
in half a second and its pictures once the file is in, with no script
errors, switches pressed before the file arrives work, the search finds
the names above, and nothing overflows at 360 or 390 px.

## Rebuilding the pages

Savant revises its records, so a fresh pull does not give the committed
numbers: on the 2026-12-22 pull 2021-2023 rebuild within 0.02 points and
2024-2026 move by up to 1.7 (Chase+ by up to 3.1, one re-scored play). A
2026 rebuild from that pull also stops, with or without the patch, on five
claims in the hand-written coach's notes (`coach_notes.py`) that the
revised data no longer supports: Ernie Clement's 44% (now 43.2%) and .173
xwOBA (now .1765), Zach Neto's 290 (now 289), and two of Jeremy Peña's
lines (his card now has two take lines). Rebuilding from the data the live
pages were built from, if a copy is kept, changes only the team lists.
Which data to rebuild from is your call.

With the patch and the 2026-12-22 pull, 2021-2025 build and pass every
plan check. The team lists that change are the bug's: Rougned Odor 2021
(TEX); Isaac Paredes (DET), Víctor Caratini (SD), AJ Pollock (LAD), Jose
Trevino (TEX) and Randal Grichuk (TOR) 2022; Zach McKinstry 2023 (CHC);
Emmanuel Rivera (AZ), Dominic Smith (CHC), Santiago Espinal (TOR), Otto
Lopez (SF), Ben Rortvedt (NYY) and Jake Cave (PHI) 2024; Tyler Freeman
(CLE), Nolan Jones (COL) and Mickey Moniak (LAA) 2025, each a team that
hitter played for only in spring training. 2026 adds Ballesteros, Curtis
Mead (CWS) and Jorbit Vivas (NYY) once its coach's notes are updated.

## Proposals that would change numbers (not done)

Each is a method change, so each moves published numbers. The 2027 test's
rules were frozen on today's method, so the simplest course is to change
none of them before 2027 is scored, then take them together as a new
version. Sizes are from the review's rebuilds, not from the pipeline.

1. **Price the pitches in unfinished half innings.** They are dropped
   because step 03 gives their plate appearances no run value, but the
   prices do not need a finished inning. They are not a random 0.4%: a
   walk-off inning ends because the batting team scored, so the chases in
   play dropped are 56% hits against 28% (5.2% home runs against 1.8%).
   Pricing them moves 15-29 qualified hitters a season by a point or
   more, at most about 4, most of them up.
2. **Leave bunts out**, as fouled and missed bunts already are. 827
   out-of-zone sacrifice bunts are priced as chases that made outs.
   Average move 0.2 points; Tony Kemp 2021 -5.2, Martín Maldonado 2023
   -4.9, David Hamilton 2026 -4.5. It also takes the share of chases in
   play with no xwOBA from 0.9-1.4% to 0.3-0.6%.
3. **Shrink toward the random-effects mean** (weights 1/(SE² + τ²)), the
   usual DerSimonian-Laird target, instead of the 1/SE² mean. Every
   hitter falls 0.1 to 1.0 points; ranks move by at most 5; the target
   moves to 0.3-0.6 points above the plain mean, which all but removes the
   limitation "the shrink target sits above the plain mean".
4. **Add a ball's radius above and below the zone**, as at the sides, so
   "4 inches off" means the same all round. The league's far-off chase rate
   falls 2.0 to 2.7 points; xChase+ moves by an SD of 0.6-1.0 points (step 25's
   "flag as a box" rows already measure this).
5. **Count every plate appearance** in the PA total, intentional walks
   included. At most 1.25 points (Juan Soto 2021); Billy McKinney 2021
   would qualify.

Smaller, left as they are: position players pitching are priced like any
pitcher (a hitter's raw xChase+ moves 0.3 points on average from them, at
most 7.7 before shrinking, Jake Burger 2025); 53 catcher's-interference
plays are priced as outs; a plate appearance with a mid-PA pinch hitter
goes to the last batter.

## Left for later

From the site check: 3D axis titles cut off on phones; a few labels under
12 px; tap targets and a 1.8:1 border contrast; the 3D fold scrolls only
until its top shows; plotly loads without an integrity hash. From the
analyst read: a "Where the runs go" line on each card tying Choices and
Contact to the shrunk total; the target note's "simpler league rate"
(plan checks pin it); the findings headline on leak chasing, which leans
on the side the season-to-season data shows least; one name for the
project (Chase Value, ChasePlus and xChase+ are all used).

Dependabot alert #103 (Pillow 13.0.0, an ImageMath divide crash) has no
patched release yet; the project never calls ImageMath.
