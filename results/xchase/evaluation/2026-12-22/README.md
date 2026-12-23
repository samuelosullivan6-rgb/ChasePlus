# Shrinkage targets, 2026-12-22

The question: can xChase+ be estimated better, measured on games and
seasons the fit did not see? The weak point picked is the one METHODS.md
lists under "One shrink factor doesn't know chase rate": today's number
pulls every hitter toward one league target, so it is too kind to the
heaviest chasers and too harsh on the most selective. Five targets were
tried beside today's and scored by step 27's own harness and rule. Nothing
in the pipeline, `results/` outside this folder, the pages or the frozen
files was changed.

## The answer in one paragraph

Within one season, nothing beats today's number on all three of step 27's
gates. The two-part number already saved beside the headline is still the
best one-season alternative: 8.8% lower squared error on held-out games,
but no better on next season. A target on this season's own chase rate
overcorrects. Every target that clears all three gates uses the season
before: a line on last season's chase rate, or better, on last season's
runs saved (10.0% lower error on held-out games, 5.0% on next season,
interval excluding zero). That is the information step 30 already uses,
and step 30 says the headline uses one season and nothing else, so taking
one of these would change what the headline is, not just how it is
estimated. These targets were tried after the rule was set and after the
first ones failed, on the same six seasons, so the ADOPT verdicts below
are a screen, not a decision. 2027 is the clean test.

## What was tried

Each is a shrinkage of the season total (runs saved per 600 PA). The
target moves; the spread is DerSimonian-Laird's, refit with the target's
covariates (method of moments for a meta-regression). With no covariates
each row is today's number exactly, and every call checks that.

| Row | Target |
|---|---|
| `total` | Today's: one target, the 1/SE² weighted mean |
| `two_part` | Step 04's two-part number (choices and contact shrunk together), for reference |
| `cr_line` | A line on the hitter's chase rate in the games the fit sees |
| `cr_line_re` | The same, the line weighted by 1/(SE² + tau²) |
| `prev_cr_line` | A line on the hitter's chase rate last season |
| `two_part_prev_cr` | The two-part number with its prior means on a line in last season's chase rate |
| `prev_runs_line` | A line on the hitter's raw runs saved last season |

"Last season" counts when the hitter saw at least 300 pitches out of the
zone in it; hitters without one get the mean of those with one and a level
of their own. The pitch file starts in 2021, so in 2021 the last-season
rows are today's number and the two-part number.

## xChase+

Change in squared error against today's number, in percent, with the 95%
interval (hitter bootstrap) and the seasons or pairs where it is lower.
Today's squared error: 48.12 on split halves, 58.67 on halves by date,
33.57 next season and 35.57 next season at 100 PA (runs per 600 PA,
squared).

| Row | Split halves | Halves by date | Next season | Next season, 100 PA | Verdict |
|---|---|---|---|---|---|
| `two_part` | -8.8 (-11.4 to -6.5), 6/6 | -5.7 (-7.6 to -3.7), 6/6 | -0.9 (-3.8 to +1.9), 2/5 | -1.0 (-3.7 to +1.5), 3/5 | KEEP BESIDE (A2 fails) |
| `cr_line` | -7.4 (-11.1 to -3.8), 6/6 | -1.5 (-4.8 to +1.7), 5/6 | +2.0 (-2.7 to +6.6), 2/5 | +0.9 (-3.1 to +5.1), 3/5 | KEEP BESIDE (A2, A3 fail) |
| `prev_cr_line` | -7.6 (-9.6 to -5.7), 5/6 | -7.7 (-9.4 to -6.2), 5/6 | -3.5 (-6.0 to -1.0), 4/5 | -4.2 (-6.4 to -1.9), 4/5 | ADOPT |
| `two_part_prev_cr` | -11.1 (-13.7 to -8.6), 6/6 | -9.3 (-11.3 to -7.3), 6/6 | -2.6 (-5.9 to +0.6), 3/5 | -3.0 (-6.0 to -0.1), 3/5 | KEEP BESIDE (A2 fails) |
| `prev_runs_line` | -10.0 (-12.4 to -7.9), 5/6 | -9.7 (-11.4 to -7.9), 5/6 | -5.0 (-7.8 to -2.4), 4/5 | -5.2 (-7.7 to -2.7), 4/5 | ADOPT |

`cr_line_re` gets the same verdict as `cr_line`. Two thirds and three
quarters are in `xchase_summary.csv`. The gains there are smaller, and on
three quarters `prev_cr_line` (-3.1%) trails `two_part` (-3.9%) and
`cr_line` (-4.0%). The rule compares each row with today's number only,
never one alternative with another.

At the four places step 27 checks, on split halves (held-out minus the
number, runs per 600 PA; positive means the number is too low):

| Row | Most selective tenth | Heaviest-chasing tenth | Own top 15 | Own bottom 15 | Sum of squares |
|---|---|---|---|---|---|
| `total` | +1.77 | -2.85 | -0.53 | +0.89 | 12.33 |
| `two_part` | +0.79 | +0.48 | -0.06 | +1.36 | 2.71 |
| `cr_line` | -0.52 | +3.62 | -0.10 | +3.84 | 28.14 |
| `prev_cr_line` | +1.13 | -0.68 | -0.57 | +1.15 | 3.39 |
| `two_part_prev_cr` | +0.89 | +0.69 | -0.14 | +1.08 | 2.46 |
| `prev_runs_line` | +1.35 | -1.74 | -0.65 | +0.97 | 6.21 |

What each would do to the full-season numbers, 2022-2026 (each season's
average, largest over all five):

| Row | Moves hitters by (SD, points) | Largest move | Hitters moved 5+ points a season | Heaviest-chasing tenth | Chase rate's share of the variance | r with offense, same season / next |
|---|---|---|---|---|---|---|
| `total` | | | | | 0.63 | 0.28 / 0.25 |
| `two_part` | 3.8 | 27.5 | 43 | -5.9 | 0.78 | 0.26 / 0.24 |
| `cr_line` | 6.2 | 35.5 | 99 | -10.7 | 0.89 | 0.26 / 0.24 |
| `prev_cr_line` | 3.8 | 18.2 | 41 | -4.4 | 0.73 | 0.28 / 0.25 |
| `two_part_prev_cr` | 4.3 | 28.8 | 52 | -6.4 | 0.79 | 0.27 / 0.24 |
| `prev_runs_line` | 4.1 | 18.1 | 59 | -2.1 | 0.65 | 0.29 / 0.25 |

Offense is step 27's: runs per 600 PA with chased balls in play left out.
None of the rows goes with it any better. Year-to-year correlations are
left out on purpose: a target built from last season ties next season's
number to this one's, so its repeatability is partly built in.

## Why the line on this season's chase rate fails

A hitter whose chase rate comes out high by chance in the games the fit
sees also loses runs by chance in them, so a line on that chase rate
follows the noise instead of pulling against it. It overcorrects: the
heaviest-chasing tenth goes from 2.85 runs too kind to 3.62 too harsh, its
own bottom 15 are 3.84 runs too harsh, and next season it is worse than
today's. Last season's chase rate has no such link to this season's
noise. Shuffled among the same season's hitters it gains nothing (+0.19%
on split halves, +0.10% next season), so the gain is the hitter's own
history and not the fit having more terms.

## Chase+

The same rows on Chase+ (`chase_summary.csv`, `chase_rule.csv`) point the
same way. There the two-part number passes all three gates already, as
step 27's committed report says; so do `prev_cr_line`, `two_part_prev_cr`
and `prev_runs_line`. `cr_line` fails A2 and A3 again. Next season:
two-part -4.7%, `prev_cr_line` -5.3%, `two_part_prev_cr` -6.0%,
`prev_runs_line` -7.5%.

## Checks of the code

A second, independent review of the script found no leakage and no error:
last season's chase rate matches a separate count from the raw pitches on
all 1,594 qualified hitter-seasons; tau² matches an explicit projection
calculation (on 2024, REML gives 1.7% more and ML 0.1% less); every row
is scored on the same hitters and targets; the two-part line prior with no
covariates is step 04's two-part number to the last digit. With the
previous-season floor at 100, 300, 600 and 1,000 pitches `prev_cr_line`
gets ADOPT every time, with its next-season gain falling from -4.5% to
-1.9% and its interval's upper end at -0.4% and -0.1% for the two
highest floors.

## Cautions

- **Forking paths.** Five rows were tried here, and the review tried six
  more as checks (last season's runs saved first came from it). The rule was set on
  these seasons before this evaluation, and the rows were chosen after
  seeing the miss METHODS.md describes and after the first ones failed. An
  ADOPT here says a target is worth freezing for 2027, not that it is
  better.
- **A1 has no slack for the last-season rows.** 2021 cannot be won, since
  it has no previous season in the pitch file, so they need all five other
  seasons, and they get them. Leaving 2021 out makes their pooled gains
  larger, not smaller.
- **The data are a fresh pull.** Steps 01-05 were run on Statcast as
  Savant served it on 2026-12-22. Savant has revised some records since
  the pull the committed files were built from. 2021 and 2022 rebuild to
  within 0.002 points and 2023 to 0.02; in 2024-2026 the largest moves are
  1.1, 1.4 and 1.7 points, and in 2026, the most revised, 95% of hitters
  rebuild within 0.4 (2026 also has four plays re-scored from a fielder's
  choice out to a force out). Every row above was scored on that same pull, today's
  number included, so the comparisons stand, but the absolute errors are
  not quite the committed report's. Step 27's reproduction check passed on
  this pull (2e-13 points). Run against the committed leaderboards, the
  script stops at that check, as it should.

## What is left to decide

Whether the headline should borrow from last season at all. If it should,
`prev_runs_line` is the simplest candidate with the largest next-season
gain, and it barely moves chase rate's share (0.63 to 0.65). If it should
not, the one-season headline stays and the two-part number stays the
alternative, as now. The headline is not changed here; 2027 tests the
candidate first.

## The 2027 test (set 2026-12-23, before any 2027 pitch)

- **One candidate: `prev_runs_line`** on xChase+, as `shrinkage_targets.py`
  stands in this commit: last season counts at 300 or more pitches out of
  the zone, hitters without one get the mean and a level of their own,
  and the spread is the method-of-moments one. Do not edit the script once
  the 2027 season has started.
- **Read by step 27's own 2027 fold, unchanged**: fit on 2026 and score
  2027's raw value; fit on one half of 2027 and score the other; read as
  SUPPORTS, AGAINST or INCONCLUSIVE by the rule in
  `scripts/27_check_shrinkage.py`, once, when 2027 is finished. The script
  prints the reading for every row and writes `xchase_fold_reading.csv`.
  Every other row, and Chase+, is printed too and decides nothing.
- **What follows.** SUPPORTS: a target on last season's runs saved beat
  today's on a season none of this could have seen, which is the case for
  the headline borrowing from last season; whether it should is still a
  choice about what the number is for. AGAINST: drop it. INCONCLUSIVE: the
  headline stays as it is.
- **How likely a reading is.** The fold's next-season part, applied to each
  past pair on its own, read "for" `prev_runs_line` on 3 of 5 pairs (fit on
  2022, 2024 and 2025) and for the two-part number on 1 of 5. Run through
  step 27's fold code with 2025 as the fit season and 2026 as the score
  season, it reads SUPPORTS for `prev_runs_line` and INCONCLUSIVE for every
  other row. Those seasons are in sample, so this shows the code works, not
  that the candidate does.

## Running it

From the repository root, after steps 01-05 (steps 04 and 05 with
`--expected-contact` for xChase+), about three minutes each:

```
python results/xchase/evaluation/2026-12-22/shrinkage_targets.py --expected-contact --out <folder>
python results/xchase/evaluation/2026-12-22/shrinkage_targets.py --out <folder>
```

It writes the summary, rule, ends, level, description and one-pair tables
and step 27's report with the new rows into `<folder>`, prints the 2027
fold's status ("waiting for 2027" until that season is finished) and,
once the fold is scored, writes its summary and reading too.
`xchase_summary.csv`, `xchase_rule.csv`, `chase_summary.csv` and
`chase_rule.csv` here are those tables for the rows above.
