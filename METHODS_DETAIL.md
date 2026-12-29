# Methods in detail

The full record behind [xChase+](README.md): the method, every test it
was put through, every limitation with its numbers, and how to run it.
[METHODS.md](METHODS.md) is the short version, and the place to start.

- [How it works](#how-it-works)
- [Reading the leaderboard](#reading-the-leaderboard)
- [Leaders and trailers, season by season](#leaders-and-trailers-season-by-season)
- [Does it repeat?](#does-it-repeat)
- [Beside the public measures](#beside-the-public-measures)
- [The decision cards](#the-decision-cards)
- [Checking the advice](#checking-the-advice)
- [Numbers beside the headline](#numbers-beside-the-headline)
- [Limitations](#limitations)
- [Running it](#running-it)
- [Checks](#checks)
- [TrackMan files: the college path](#trackman-files-the-college-path)
- [Appendix: Chase+ vs xChase+](#appendix-chase-vs-xchase)
- [Appendix: xChase+ by matchup](#appendix-xchase-by-matchup)
- [Version history](#version-history)

## How it works

1. **Price each chase.** Cost = the value of taking the pitch minus the
   value of what the swing produced, from that season's count run values
   (the average RE24 linear-weight value of every plate appearance that
   passed through each count).
   A per-season logistic called-strike model (distance, count, one curve
   per side of the zone) weighs ball against called strike, so no hitter
   is charged or credited for one umpire's call. A whiff or foul tip adds
   a strike; a foul adds one unless there are two. A ball in play is put
   in one of five classes (single, double, triple, home run, or out, with
   errors, fielder's choices, sacrifices and double plays counted as
   outs) and is worth its class's league-average value that season
   (Chase+), or a straight-line fit from xwOBA to those values (xChase+;
   the 1% of chases in play with no xwOBA, mostly bunts, keep their
   class's value). Neither depends on runners or outs.
2. **Compare to the league** on the same season, count and distance (four
   buckets, cut at 0.15, 0.35 and 0.70 ft off the zone). A
   second baseline that also knows the pitch group (fastball, breaking,
   offspeed) is carried beside it as `xchase_plus_pitch_group`, for
   comparison; see Limitations.
3. **Shrink small samples** toward the qualified hitters'
   inverse-variance-weighted mean (each hitter weighted by 1/SE²). How
   far each hitter is pulled, SE² / (SE² + τ²), uses the spread of true
   talent τ² from the DerSimonian-Laird estimator. That mean, the shrink
   target, sits at 103-105. Qualified hitters
   average 101-103 before shrinking, because part-timers who don't
   qualify chase worse. The other 1.7 to 3.3 points are the weights: heavy
   chasers have larger standard errors, so they count for less. A second
   number, `xchase_plus_two_part`, shrinks choices and contact as two
   parts toward their plain means and is carried beside the headline;
   see Limitations.
4. **Put it on a 100 scale:**
   `xchase_plus = 100 + 100 * runs_saved_shrunk / league_chase_cost_per_600_pa`
   So 130 means saving runs worth 30% of what the league's chases cost
   per 600 PA. That cost was 35-38 runs in 2021-2025 and 43 in 2026
   (`chase_plus_league_scale.csv`), so a point is about 0.37 runs, and
   0.43 in 2026.

**Definitions.**
- *Outside the zone* is Statcast's zones 11-14, so chase rate here is
  Statcast's (and Savant's). Regular-season games only. Pitchouts,
  intentional balls, hit-by-pitches and fouled or missed bunts are not
  decisions and are left out; a bunt put in play is priced like any
  other chase (see Limitations).
- *Distance off the zone* is measured from a box whose sides sit 0.83 ft
  from the middle of the plate (half the plate plus a ball's radius) and
  whose top and bottom are the hitter's recorded `sz_top` and `sz_bot`,
  with no ball radius. So the cards' "4 inches off" (0.35 ft, where under
  1% of takes are called strikes) is 4 inches past the ball touching the
  plate at the sides, and about 1.5 inches looser above and below.
- *PA* counts the plate appearances with at least one tracked,
  competitive pitch: intentional walks and plate appearances that end on
  a first-pitch hit-by-pitch are not counted. The PA column therefore
  runs a little under the official count (2.5 on average for qualified
  hitters, at most 33: Aaron Judge 2025 shows 646 against 679), and the
  300 PA floor is on this count.
- *Unfinished half innings.* A game's last half inning that did not end
  on its third out (walk-offs and called games) has no run value in step
  03, so its pitches are dropped, 0.4% of out-of-zone pitches. Those
  plate appearances still count in the PA total. See Limitations: these
  innings end because the batting team scored, so the pitches dropped are
  not a random 0.4%.

Every season is computed on its own; 2026 is the first under MLB's ABS
Challenge System.

## Reading the leaderboard

`runs_saved_shrunk` ranks within a season (runs per 600 PA), `xchase_plus`
puts it on the season's own 100 scale, `runs_saved_vs_anchor_shrunk` prices every
season against 2024. The 100 scale is not a fixed yardstick from season to
season: a point is about 0.37 runs in 2021 to 2025 and 0.43 in 2026, so 154
is 19.7 runs in 2025 and 23.3 in 2026. To compare hitters across seasons, use
`runs_saved_vs_anchor_shrunk`. ± is `xchase_plus_posterior_sd` (about 7 to 11 points for nine hitters in
ten, 8 to 9 in the middle).
`xchase_plus_two_part` is the same stat with choices and contact shrunk
as two parts (± `xchase_plus_two_part_posterior_sd`), and
`two_part_shift` is how far it sits from `xchase_plus`.
`choices_per_600_pa` and `contact_per_600_pa` are the two parts before
shrinking. They add up to `runs_saved_per_600_pa`, and they are step
13's `decision_per_600` and `execution_per_600`, the cards' Choices and
Contact. Rankings, cards and every later step still use `xchase_plus`.
`results/xchase/` holds everything for xChase+, including `matchups/`,
`coaching/`, `player_cards/<season>/` and `noted_players/`;
`results/chase/` has the same leaderboard, reliability and chart files
for Chase+. Qualifying: 600
out-of-zone pitches and 300 PA, prorated in-season.

## Leaders and trailers, season by season

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/xchase/figures/leaderboard_by_season_dark.png">
  <img alt="Top 5 and bottom 5 hitters by xChase+ for each season from 2021 to 2026, with uncertainty bars and each hitter's Chase+ marked as a hollow ring" src="results/xchase/figures/leaderboard_by_season.png" width="720">
</picture>

About 250-280 hitters qualify a season; 130 is about the top 7%. The
hollow ring is the hitter's Chase+, the line between them luck. Full
tables: `results/xchase/xchase_leaderboard_<season>.csv`.

<details>
<summary>Top 5 and bottom 5 as tables</summary>

**2021** (251 qualified hitters)

| Rank | Player | PA | Chase% | Runs saved / 600 PA | xChase+ ± 1 SD | Chase+ | Luck |
|---:|---|---:|---:|---:|---|---:|---:|
| 1 | Juan Soto | 635 | 12.2% | +24.4 | **167** ± 6 | 157 | -10 |
| 2 | Robbie Grossman | 668 | 15.7% | +20.1 | **155** ± 7 | 153 | -3 |
| 3 | Brandon Nimmo | 384 | 15.1% | +19.1 | **153** ± 8 | 146 | -7 |
| 4 | Brandon Belt | 378 | 19.0% | +17.3 | **148** ± 12 | 145 | -3 |
| 5 | Mookie Betts | 550 | 18.4% | +16.3 | **145** ± 8 | 142 | -3 |
| | ... | | | | | | |
| 247 | Kevin Pillar | 345 | 36.4% | -11.3 | **69** ± 10 | 87 | +18 |
| 248 | Adolis García | 622 | 35.8% | -11.9 | **67** ± 10 | 79 | +11 |
| 249 | James McCann | 412 | 32.1% | -12.2 | **66** ± 10 | 72 | +5 |
| 250 | Salvador Pérez | 660 | 45.3% | -15.5 | **57** ± 11 | 58 | +0 |
| 251 | Javier Báez | 547 | 44.7% | -16.8 | **54** ± 12 | 72 | +18 |

**2022** (267 qualified hitters)

| Rank | Player | PA | Chase% | Runs saved / 600 PA | xChase+ ± 1 SD | Chase+ | Luck |
|---:|---|---:|---:|---:|---|---:|---:|
| 1 | Juan Soto | 662 | 17.1% | +18.6 | **153** ± 9 | 140 | -13 |
| 2 | Steven Kwan | 635 | 20.3% | +15.8 | **145** ± 7 | 140 | -5 |
| 3 | Alex Bregman | 655 | 18.2% | +15.7 | **145** ± 7 | 141 | -4 |
| 4 | Max Muncy | 564 | 16.4% | +15.5 | **144** ± 8 | 139 | -6 |
| 5 | Jesse Winker | 546 | 18.6% | +15.5 | **144** ± 7 | 130 | -14 |
| | ... | | | | | | |
| 263 | Jorge Mateo | 532 | 36.8% | -10.9 | **69** ± 9 | 71 | +2 |
| 264 | Hunter Dozier | 500 | 33.0% | -11.3 | **68** ± 9 | 61 | -7 |
| 265 | Avisaíl García | 382 | 41.1% | -11.4 | **68** ± 11 | 67 | -1 |
| 266 | Jeremy Peña | 556 | 38.0% | -11.7 | **67** ± 8 | 72 | +5 |
| 267 | Javier Báez | 590 | 47.7% | -13.2 | **63** ± 11 | 68 | +6 |

**2023** (280 qualified hitters)

| Rank | Player | PA | Chase% | Runs saved / 600 PA | xChase+ ± 1 SD | Chase+ | Luck |
|---:|---|---:|---:|---:|---|---:|---:|
| 1 | Juan Soto | 706 | 16.6% | +20.4 | **154** ± 8 | 148 | -6 |
| 2 | Lars Nootbaar | 505 | 17.0% | +19.1 | **151** ± 9 | 148 | -3 |
| 3 | Ha-Seong Kim | 627 | 20.5% | +18.2 | **148** ± 7 | 155 | +7 |
| 4 | Alex Bregman | 721 | 18.7% | +17.9 | **148** ± 7 | 139 | -8 |
| 5 | Will Smith | 548 | 25.6% | +16.8 | **145** ± 9 | 144 | -1 |
| | ... | | | | | | |
| 276 | Jake Burger | 539 | 38.9% | -14.4 | **62** ± 9 | 59 | -3 |
| 277 | Mickey Moniak | 319 | 46.9% | -15.5 | **59** ± 12 | 65 | +6 |
| 278 | Christian Bethancourt | 333 | 45.3% | -16.8 | **55** ± 11 | 64 | +9 |
| 279 | Elehuris Montero | 306 | 43.7% | -16.9 | **55** ± 13 | 63 | +8 |
| 280 | Javier Báez | 542 | 44.4% | -20.2 | **46** ± 10 | 45 | -2 |

**2024** (269 qualified hitters)

| Rank | Player | PA | Chase% | Runs saved / 600 PA | xChase+ ± 1 SD | Chase+ | Luck |
|---:|---|---:|---:|---:|---|---:|---:|
| 1 | Juan Soto | 710 | 18.0% | +17.7 | **149** ± 8 | 149 | +0 |
| 2 | Mookie Betts | 516 | 21.2% | +17.1 | **148** ± 8 | 135 | -13 |
| 3 | Lars Nootbaar | 404 | 17.0% | +15.5 | **143** ± 8 | 139 | -4 |
| 4 | Ha-Seong Kim | 469 | 18.8% | +14.6 | **141** ± 8 | 131 | -10 |
| 5 | Steven Kwan | 543 | 19.2% | +14.1 | **139** ± 7 | 134 | -5 |
| | ... | | | | | | |
| 265 | Seth Brown | 401 | 30.1% | -11.6 | **68** ± 10 | 73 | +6 |
| 266 | Harrison Bader | 434 | 33.6% | -12.0 | **67** ± 9 | 70 | +3 |
| 267 | Ceddanne Rafaela | 569 | 46.7% | -15.4 | **57** ± 9 | 67 | +10 |
| 268 | Ezequiel Tovar | 695 | 43.8% | -15.5 | **57** ± 9 | 72 | +15 |
| 269 | Mickey Moniak | 418 | 39.1% | -16.6 | **54** ± 9 | 63 | +9 |

**2025** (266 qualified hitters)

| Rank | Player | PA | Chase% | Runs saved / 600 PA | xChase+ ± 1 SD | Chase+ | Luck |
|---:|---|---:|---:|---:|---|---:|---:|
| 1 | Gleyber Torres | 627 | 17.2% | +19.7 | **154** ± 7 | 148 | -5 |
| 2 | Juan Soto | 707 | 15.9% | +16.6 | **145** ± 8 | 139 | -6 |
| 3 | Geraldo Perdomo | 720 | 19.0% | +15.2 | **141** ± 7 | 141 | +0 |
| 4 | Bryson Stott | 563 | 23.4% | +15.0 | **141** ± 8 | 131 | -10 |
| 5 | Will Smith | 438 | 19.4% | +14.8 | **140** ± 9 | 136 | -4 |
| | ... | | | | | | |
| 262 | Pedro Pagés | 388 | 35.9% | -12.7 | **65** ± 10 | 74 | +8 |
| 263 | Jordan Walker | 394 | 34.1% | -13.7 | **63** ± 9 | 71 | +9 |
| 264 | Hunter Goodman | 577 | 36.9% | -14.3 | **61** ± 9 | 76 | +15 |
| 265 | Gabriel Arias | 470 | 39.0% | -14.4 | **61** ± 10 | 69 | +9 |
| 266 | Javier Báez | 435 | 46.2% | -15.7 | **57** ± 10 | 65 | +7 |

**2026** (261 qualified hitters)

| Rank | Player | PA | Chase% | Runs saved / 600 PA | xChase+ ± 1 SD | Chase+ | Luck |
|---:|---|---:|---:|---:|---|---:|---:|
| 1 | Taylor Ward | 606 | 15.0% | +23.3 | **154** ± 6 | 148 | -6 |
| 2 | Geraldo Perdomo | 681 | 20.6% | +21.1 | **149** ± 6 | 143 | -6 |
| 3 | Steven Kwan | 637 | 19.4% | +20.6 | **148** ± 6 | 147 | -1 |
| 4 | Gleyber Torres | 419 | 18.9% | +19.2 | **144** ± 8 | 137 | -7 |
| 5 | Miguel Vargas | 696 | 20.9% | +18.6 | **143** ± 7 | 140 | -3 |
| | ... | | | | | | |
| 257 | Colson Montgomery | 633 | 32.7% | -13.8 | **68** ± 7 | 67 | -1 |
| 258 | Jarren Duran | 607 | 34.5% | -14.1 | **67** ± 7 | 66 | -1 |
| 259 | Andrés Giménez | 503 | 44.1% | -14.2 | **67** ± 7 | 81 | +14 |
| 260 | Ezequiel Tovar | 508 | 43.7% | -14.9 | **66** ± 8 | 60 | -5 |
| 261 | Mickey Moniak | 435 | 44.1% | -20.1 | **54** ± 8 | 48 | -5 |

Luck is Chase+ minus xChase+. Hitters at the top of a list sorted by
xChase+ tend to have negative luck (and the bottom positive luck): that's
partly what put them at the extremes.

</details>

## Does it repeat?

Yes. Over five pairs of seasons (the 181-192 hitters qualified in both
seasons of each pair) xChase+ repeats at r = 0.73, Chase+ at 0.65, luck
at 0.03, so xChase+ is the main number. Chase rate repeats at
0.85 but only counts; the part of xChase+ it doesn't explain still
repeats at 0.49, and that part is what pricing adds.

Those pairs are survivors: 29% of a season's qualifiers don't qualify
the next year. With the ones who still came to the plate 100 times put
back (241 hitters a pair instead of 188), chase rate repeats at 0.84,
xChase+ at 0.72, the part chase rate doesn't explain at 0.50 (0.495 in
both samples), Chase+ at 0.64 and luck at 0.03 (step 24). One season
measures chase rate with reliability 0.94, xChase+ 0.80 and the part
pricing adds 0.54. With that sampling noise taken out, chase rate and
xChase+ each repeat at 0.90 to 0.91 and the part pricing adds at 0.92
to 0.96, whichever playing-time floor the second season is held to
(qualified, or anything from 200 PA down to 20). So the gap between
0.85, 0.73 and 0.49 is how well one season measures each, not how long
each lasts. Two cautions. Those figures are the persistence of whatever
the number measures, which includes the pitches a hitter keeps being
shown, not only his own habit. And for the part pricing adds the
interval runs from 0.84 to 1.03, so its second decimal is not known.

## Beside the public measures

Step 33 joins every qualified hitter-season to Baseball Savant's
swing/take run values, which price every pitch a hitter swung at or took
by what it produced and sum the runs by attack region. The chase and
waste regions are the nearest to the pitches xChase+ prices, so the
comparison uses those two, per 600 PA.

- Within a season xChase+ and Savant's chase-and-waste runs correlate at
  r = 0.77 to 0.82 (Chase+ 0.76 to 0.80). Chase rate alone correlates
  -0.78 to -0.83 with Savant's number: both are mostly chase rate.
- On the hitters qualified in two seasons in a row, xChase+ repeats at
  0.73 averaged over five pairs, Savant's chase-and-waste runs at 0.68,
  Chase+ at 0.65 and chase rate at 0.85. xChase+ is higher in all five
  pairs, by 0.042 on average (95% interval 0.004 to 0.082, resampling
  hitters).
- The gain is the xwOBA. Chase+ has everything xChase+ has except that
  it prices a ball in play by what happened, as Savant does, and it
  repeats a little less than Savant's number. Comparing each decision
  with the league in the same count and distance, and pricing a take by
  its chance of a called strike, do not by themselves make the number
  repeat better; what they buy is the fairer comparison and the cards.
- Is the part beyond chase rate just O-Contact%? Mostly. Chase rate alone
  explains 57-71% of xChase+ within a season; with misses per chase (one
  minus O-Contact%) added, the two explain 75-82%. The rest is which
  counts and distances a hitter chases in and what his contact produced.

Savant's per-hitter values stay in `data/raw/`, which is not committed;
the summaries are in `results/xchase/public_measures/`.

## The decision cards

xChase+ says how many runs a hitter loses; a card says where and what to
do. Every qualified hitter since 2021 has one on
[the interactive page](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/index.html),
which opens on the list of every hitter (also
[`#roster`](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/index.html#roster),
or `#roster/NYY`), with a season switcher.

Start with [the average right-handed hitter](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#average-right-handed-hitter):
the chase rate by spot, count and pitcher hand. Everyone chases more with two strikes. A player card shows the difference from that
baseline, red where the hitter swings more than average and blue where the hitter takes more. [Salvador Pérez](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#salvador_perez),
255th of 261, is the example below.

Top to bottom: the **header** gives the score with its error and the ranks
it could be (72 ± 9, 95% range 207th to 260th); **where to start** has one
line per pitch, each saying how many pitches it rests on and what it cost,
and names only leaks that stand clear of noise and cost a run (a card with
none says so); the **pictures** show where, around the hitter's own strike zone from the
catcher's view, with the pitches behind each; the **leaks** are ranked by
runs (Pérez's worst: two-strike breaking balls below the zone, chased 78%
against 49%); the **analyst's note** (17 hitters) says where to point the
camera, since a card says where, not why. The notes were written for this
project, with no club, coach or player involved; the **count table** says
how the hitter does in each count; **where the runs go** adds the score up
(Choices -23.0 plus Contact +7.2 is -15.8, pulled toward average to -12.0,
or 72); the **trend** says habit or slump; and **what to expect** is where
the leaks should land next season with no change, give or take 9 points.

**What counts as clear of noise.** A leak needs only 12 pitches, more
chases than the league and 0.75 runs, and step 34 shows how low that bar
is: a made-up hitter who chases with the league's own chance gets one 59
to 84% of the time (85 to 88% of real hitters do). A leak is marked clear
when the hitter chased two standard errors more than the league and it
cost 1.0 run or more. That passes 7 to 9% of average hitters and 52 to 59%
of real ones. The rest carry one of two marks: "could be noise", or "under
a run" when the hitter did chase past two standard errors and only the cost
is small. Since December 29, 2026 the plan names only clear leaks: 144
hitters in 2026 have one, and the other 85 are told there is none (71 where
every leak could be chance, 14 where at least one is real but small). The roster's
"Where to start" is the plan's first line. On the pictures a gap under two
standard errors is drawn fainter, and an outline needs 15 points and 3.3 standard errors: 8 to 12%
of average hitters get one, against 89 to 95% under the 15 points alone.
These are display rules. The leaks, their ranks and the frozen 2027
predictions are unchanged.

The list opens on the score, its two halves, the strikes and the clearest
spot, sorted by xChase+, with the rest behind "Show every column"
on a wide screen, and a folded list of what each one means. Each web card shows what the
hitter's choices on strikes were worth (step 28) on a line of its own
marked "Not part of xChase+", which prices pitches outside the zone only. When step 28
marks a hitter as taking too many strikes and the plan tells them to let
a pitch go, a caution
sits under the plan with the two swing rates, and the plan drops its
"Keep swinging at strikes"; that is 53 of 1,594 cards, 4 of them in 2026. On 57 of 1,594
cards the hitter chases less than average at the same spots but the
choices cost runs, or the reverse, and the card
says which of two reasons is larger: where the chases came (naming the
counts, the distances or both, whichever hold), or that runs are compared
by count and distance only. The cutoffs for that line (1 point and 1.0 run)
were picked after looking at 2021-2026 and only decide when the sentence
appears. The cost of taking strikes is probably overstated, because the
league's swing values come from strikes hitters chose to swing at.

### Using the cards

Start every session with the average hitter's card. Promise fewer wasted
counts, not a better line. Do not read one season's result as proof: 15
falling to 7 is regression, not the plan, and 38 to 51% of hitters landed
under their number in past seasons with no plan. The card says where,
not why. It is the far-off pitch, every time, because a two-strike take
of a borderline pitch is a called third strike. Start before two strikes.
The 17 noted hitters' plans and analyst's notes are in
[`results/xchase/noted_players/`](results/xchase/noted_players/README.md),
with a link from each hitter to that hitter's card on the site.

## Checking the advice

**In short.** The tests speak to chasing overall. They do not show that a card's
exact spots are the ones to fix. Step 16's payoff per 10-point leak cut
is +1.5 ± 0.5 runs from season to season. With the change in the hitter's
far-off chase rate overall held fixed it is +0.1 ± 0.6, and +0.5 ± 0.5
from the first half to the second (from +2.1 ± 0.4). A 3-point cut
in far-off chasing overall, about one standard deviation of what hitters
change by from year to year, went with +2.9 ± 0.4 runs. Split by
direction, a 3-point rise went with -4.2 ± 0.6 and a 3-point cut with
+1.0 ± 0.8. The loss holds in the other four versions (-3.8 to -4.5). The
gain does not settle: +2.4 ± 0.8 against that season's average change, +0.8 ± 0.9 in
pairs that end in 2023 to 2025, when the league's rate held steady, and
+2.9 ± 0.8 from the first half to the second. The loss is bigger than the
gain by 3.2 ± 1.2 runs as measured and by 1.4 ± 1.3 against the average
change, so whether the two differ is open too. These are runs of expected
offense (xwOBA). By actual results (wOBA) both are smaller: -2.4 to -3.7
for a rise and +0.1 to +2.3 for a cut. All from step 34
([what_it_adds.md](results/xchase/what_it_adds/what_it_adds.md)).

**Does taking more pay?** Across 941 back-to-back season pairs (369
hitters, each qualified in both seasons), holding each hitter's
first-season far-off chase rate and first-season level of the outcome
fixed, each 10 points cut from the far-off chase rate came with +3.1 points of walk
rate, −1.5 of strikeout rate, +.021 xwOBA and −2.7 points of swings at
strikes (standard errors clustered by hitter: 0.2, 0.3, .003 and 0.3): a
small cost next to the gain. No hitter has cut that much in a year: the
largest cut was 9.8 points and one standard deviation is 3.4, so read it
as about +.007 xwOBA for a 3-point cut. The group that cut (by 4.8 points
on average) gained .008. Without the 2025-2026 pair, which straddles
the ABS zone change, the figures are +3.5, −1.4, +.022 and −3.0 over 753
pairs. With the second season open to anyone with 100 PA (1,204 pairs)
the xwOBA gain is +.023 and the cost in swings at strikes −2.4 points.
The differences from the survivor figures are +.002 ± .002 (1.3
standard errors) and +0.3 ± 0.2 (1.6). The second depends on the floor
and grows as it drops: at 20 PA the cost is −2.1 points, 2.6 standard
errors from the survivor figure. Weighted by second-season PA, so that a
short season counts for less, it moves less: −2.6 at 100 PA and at 20
PA, against −2.8 for the survivors. So −2.7 may overstate the cost: at
the 20 PA floor by 0.6 points unweighted and 0.2 weighted, each set
against its own survivor figure (step 24).

**The count check (step 15)** looks at the count, not the pitch: a
hitter's xwOBA once a plate appearance reaches those counts, against the
league's in the same counts. Ahead-in-the-count performance beyond a
hitter's level barely repeats (r = 0.07); two-strike performance does
(0.53). Both are shrunk (DerSimonian-Laird), and ±10 points of xwOBA
marks *struggling* or *productive*.

**Does fixing a leak pay? (step 16)** For 754 season pairs and 1,196
half-season pairs, each hitter's card leaks are found in the first period
and watched in the next. Excess chasing in leaks halves on its own (15
points to 7), so everything is measured against that prediction, with the
first period's leak chasing and the first period's level of each outcome
held fixed. About half of a hitter's "cut beyond predicted" is sampling
noise (the median pair has 77 second-period pitches in its leak cells,
36 for halves), so the slopes are attenuated toward zero; a version
weighted by those pitches is shown beside the plain one. Per 10-point
cut beyond predicted:

| Change | Season to season | First half to second | Weighted by pitches (season / half) |
|---|---:|---:|---:|
| **Offense, runs per 600 PA (xwOBA)** | **+1.5 ± 0.5** | **+2.1 ± 0.4** | +1.7 ± 0.6 / +2.4 ± 0.5 |
| Offense, runs per 600 PA (wOBA) | +0.9 ± 0.6 | +1.3 ± 0.5 | +1.0 ± 0.7 / +1.6 ± 0.6 |
| Strikeout rate | -0.1 pts | -0.3 pts | +0.0 / -0.3 |
| Swing rate at strikes | -0.5 pts | -0.3 pts | -0.8 / -0.4 |
| *xChase+ (accounting)* | *+4.9 ± 0.6* | *+4.3 ± 0.5* | *+6.2 / +4.9* |
| *Walk rate (accounting)* | *+0.8 pts* | *+0.5 pts* | *+1.0 / +0.6* |

The first four rows are the test. The last two are accounting, not
evidence: xChase+, walk rate and the far-off chase rate are built from the
same swings as the fix, so a hitter who takes the pitches in his leak
cells gains xChase+ points by construction (2.61 ± 0.39 per run of leak
choices recovered, against a season scale of 2.7 points per run) and
walks more. They confirm the cells were priced consistently.

Each run of choices recovered came back as 0.75 ± 0.31 (seasons) and
1.25 ± 0.26 (halves) runs of xwOBA offense; 1 would mean the card's runs
are the runs a hitter gets back. The count check doesn't change the
payoff, so every leak stays in the plan.

**Limits.** Association, not an experiment, on hitters qualified in both
periods (with the season pairs opened to anyone with 100 PA the next
year, 965 pairs, the offense payoff is +1.8 ± 0.4 and each run of
choices recovered comes back as 0.87 ± 0.29: no smaller, and the
differences are within sampling error. At floors from 20 to 200 PA the
offense payoff runs from +1.5 to +1.8. The wOBA version depends on the
floor: +0.6 to +1.2, against +0.9 for the survivors; step 24). Season
to season most of the effect is hitters who chased
*more* than predicted losing offense (−3.2 ± 1.1 runs); those who cut
more gained xChase+ but about broke even (half to half both sides show
it: +3.5 ± 1.2 runs for those who cut more, −3.1 ± 1.1 for those who
chased more). Season to season, the first promise is fewer wasted counts,
not a better slash line.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/xchase/what_it_adds/leaks_or_chasing_less_dark.svg">
  <img alt="Runs of offense for a 10-point cut in leaks, as measured and with overall chasing held level" src="results/xchase/what_it_adds/leaks_or_chasing_less.svg" width="700">
</picture>

**Frozen before 2027 (step 19).**
[`leak_predictions_2026.csv`](results/xchase/coaching/leak_predictions_2026.csv)
is a stamped pre-season prediction for every 2026 card's leaks (next =
−3.8 + 0.72 × 2026), the same line as each card's number for next season; step 20
scores it after 2027 against a pass criterion written down on 2026-11-12,
before any 2027 pitch: the level holds (mean actual minus predicted
within 1.5 points or 2 standard errors of zero), the slope holds (its 1
SE band reaches 0.8-1.2), and the offense payoff per 10-point cut is
positive by at least 1 SE. Step 20 prints the verdict and records each
part as a row, so 2027 cannot be judged by a rule chosen after seeing it.

What a pass would show is limited. The level and the slope check that
leak chasing falls back toward the league, which it would with no card at
all. The offense part needs one standard error above zero: with past
seasons' error of about 1.1 runs it passes 16% of the time if leaks have
nothing to do with offense, and 64% of the time if step 16's payoff is
real. Chasing less overall would earn it too (step 34).

The test also needs the 2026 pitches it was frozen on. Step 20 counts the
frozen cells again and stops when the counts differ, and Savant revises
its records: on the pull of 2026-12-22, 19 frozen cells no longer
matched. So 2027 can be scored only with the 2026 raw and cleaned files
from before that pull, which are not in the repository. Running
`python scripts/19_freeze_leak_predictions.py` (it only checks) says
whether the files on disk still match.

**The loop, tested on four earlier pairs (step 20).** Each of 2022-2025
was frozen with a line fit only through that season and scored on the
next (`coaching/leak_predictions_<season>.csv`,
`leak_scores_<season>.csv`). These are out of sample in the data but not
in the design: the leak rules and the called-strike model were set with
all six seasons in hand, so they test the regression-to-the-mean line,
not the method. Held to the 2027 criterion, one of the four passes
(2025 scored on 2026: level −0.6 ± 0.7 points, slope 1.02 ± 0.12,
offense +3.6 ± 1.0 runs per 10-point cut). The slope held in all four
(0.78-1.14); the level missed in the two earliest (+2.1 and +2.3 ± 0.7
points: hitters chased a little more than the line predicted); offense
was positive in all four but clear of zero by 1 SE in only two (+2.1 ±
1.0, +0.1 ± 1.1, +1.1 ± 1.3, +3.6 ± 1.0). Scored on the first half of
2026 alone (`--period h1`) the 2025 file passes all three parts: a July
check for the spring's cards.

**A challenger, frozen beside the line (step 29).** The target line
misses in a pattern: it predicts too much for hitters with few leak
pitches (3.5 points in the lowest quarter) and too little for those who
chase far off the plate the most (3.5 points in the highest quarter).
[`leak_challenger_2026.csv`](results/xchase/coaching/leak_challenger_2026.csv)
holds a second prediction that leans on a hitter's overall far-off
chasing when few pitches stand behind the leak. Predicting each season
from earlier ones, it cuts pitch-weighted squared error from 64.7 to
60.4 square points (difference -4.3, 95% interval -7.8 to -0.8), but the
gain was close to nothing in the newest pair, 2025 to 2026 (-0.3, -7.7
to +8.2), and its form was chosen on these same seasons. The cards keep
the line's targets for 2027, and step 20's pass criterion is unchanged.
A rule written before 2027, and after seeing 2021 to 2026, decides once,
when the 2027 regular season is complete: the challenger takes over from
2028 only if its pitch-weighted squared error on 2027 is lower with an
80% interval clear of zero and its unweighted error is lower too;
otherwise it is dropped. That rule would have passed in one of the four
earlier seasons, so a drop would not prove the line is better. Only
hitters who qualified in both seasons can be scored (about 160 of the
229 to 241 with leaks in each earlier file), so this says nothing about
those who dropped out
([`leak_challenger.md`](results/xchase/coaching/leak_challenger.md)).

## Numbers beside the headline

None of these changes `xchase_plus`, the rankings or the plans.

### Several seasons (step 30)

The headline says what happened in one season. `xchase_plus_multi` (step
30) is a best guess of a hitter's level, made from every season up to
that one, and it is the better number for next season: scored on the
next season's raw runs saved, its squared error is 31.0 against the
headline's 34.1 (-3.1, 95% interval -4.4 to -1.8, 760 pairs of seasons),
and lower in all four pairs. It treats a hitter's seasons as talent that
changes a little each year (about 91% of the distance from average
carries over) plus sampling noise, and fits both on earlier seasons
only. Hitters with no earlier season gain nothing clear from it. The
gain comes from using the earlier seasons and not from this model in
particular: simple 5/4/3 weights on the last three seasons, each by its
precision, do about as well (the model's error is 0.2 lower, 95%
interval 0.8 lower to 0.3 higher), and against 0.6 this season and 0.4
last the edge is not clear on hitters who qualified in both of those
seasons (-0.5, -1.4 to +0.4). What the model adds is weights fit on past
seasons and an uncertainty for each estimate. It cannot tell a real
change from a lucky season, so 71 of the 261 hitters in 2026 move by 5
points or more without the number saying which season is right. The
design was chosen with 2021-2026 in view; the test it has not seen, on
2027, is written into the script and prints "waiting for 2027". Rankings
and cards still use `xchase_plus`. Details in
`results/xchase/multiseason/multiseason_estimate.md`.

### Strikes (step 28)

**xChase+ does not see strikes.** It looks only at pitches outside the
zone, so a hitter who rarely swings at anything looks good on it. Step
28 prices the strikes the same way (swing decisions only, runs per 600
PA) and carries the result beside xChase+, not in it. The habit repeats
(r = 0.75, 0.71 to 0.79) and runs against xChase+ (r = -0.40): hitters
who leave balls alone also tend to let strikes go. On its own it does
not go with xwOBA (r = +0.02, -0.06 to +0.09). Added to xChase+'s runs
it raises the same-season correlation from 0.325 to 0.362 (gain 0.006 to
0.067), but the plain zone swing rate carries that link and the pricing
adds nothing to it that can be told from zero. The next-season gain
could be nothing (+0.023, -0.021 to +0.070). In 2026 adding it lowered
the same-season correlation (-0.020, -0.069 to +0.030). 2026 is the
lowest of six seasons, and some season would land that far from the
others in 7% of resamples even if all were alike, so this is a warning
sign and not proof of a change. League swing values come from strikes
hitters chose to swing at, so the cost of taking them is probably
overstated by an amount this data cannot give. If every swing at a
strike were worth 0.02 runs less, the same-season gain would be +0.015
(-0.002 to +0.034). A caution, `takes_too_many_strikes`, marks 28
hitters in 2026, 20 of them with a card leak; its thresholds were picked
on 2021-2026, and it would mark 9 with the same 0.02 off. Details in
`results/xchase/strike_decisions/strike_decisions.md`.

## Limitations

- **xwOBA only knows exit velocity and launch angle**, not spray
  direction or sprint speed; luck didn't repeat in any of the five pairs
  of seasons, so there's no sign that hurts anyone.
- **The xwOBA line is fit on chases only** (implied wOBA scale 1.15-1.21,
  at or a little below the usual 1.2-1.25).
- **Chase+ treats every out the same.**
- **One shrink factor doesn't know chase rate.** Sorted by xChase+
  itself the shrinkage is about right. Sorted by chase rate it is too
  strong at both ends: fit on three quarters of a season and scored on
  the rest, the heaviest-chasing tenth did 2.6 runs (7 points) worse
  than its number and the most selective tenth 1.3 runs (3.6 points)
  better. For a full season three indirect readings put it at 5.5 to 6.2
  points at the heavy end and 1.4 to 2.8 at the selective end.
  `xchase_plus_two_part` shrinks choices and contact as two parts,
  toward the plain means of the two. It removes 83-95% of that miss at
  the heavy end and about half at the selective end, and its error
  variance is about a fifth lower (an eighth when one half of the
  calendar predicts the other). It is not the headline. It is no better
  at next season (0.9% lower squared error, interval through zero; next
  season sides with 0.56 of the move and break-even is 0.5). It
  overstates how bad its own bottom 15 are by 1.4 runs against 0.9. It
  follows chase rate more closely (72-85% of its variance against
  57-71%). And it sits about 0.03 runs (0.1 points) below the plain mean
  of the same hitters' raw numbers, about the same when fit on half a
  season (0.05): small but detectable, 0.00 to 0.06 runs a season. Until
  2026-12-06 it shrank toward the fitted means of the two parts, which
  put it 0.12 runs low; the plain means were chosen after that miss was
  seen on these seasons, so those seasons describe the choice and do not
  test it. On Chase+ the same rule prints adopt, for a number that sits
  about 0.16 runs (0.4 points) low, 0.11 to 0.20 a season and about the
  same on half a season (0.21); the headline is unchanged there too. The
  rule was set on these six seasons. The one test it could not shape, on
  2027, is written into `scripts/27_check_shrinkage.py` and prints
  "waiting for 2027" until that season is finished. The column it tests
  became the plain-mean version on 2026-12-06, before any 2027 pitch;
  the fitted-mean version is still scored there as its own row. The
  tables are in `shrinkage_check.md`. Targets that know chase rate are
  tried in [the 2026-12-22 evaluation](results/xchase/evaluation/2026-12-22/README.md):
  only those that borrow from the season before beat today's on all three
  gates, and the 2027 fold tests the best of them, a target on last
  season's runs saved.
- **The shrink target sits above the plain mean** (103-105 against
  101-103), so the headline sits 0.3 runs (0.8 points) above the plain
  mean of the same hitters' raw numbers. `shrinkage_comparison.csv`
  carries both each season. The target weights each hitter by 1/SE²; the
  random-effects mean, which weights by 1/(SE² + τ²), would sit at
  101.1-103.6, 0.3 to 0.6 points above the plain mean. Moving to it
  would lower every hitter by 0.1 to 0.9 points; it is left for after
  the 2027 test.
- **Unfinished half innings are dropped, and they are not a random
  sample.** A walk-off inning ends because the batting team scored, so of
  the 617 out-of-zone chases put in play in those innings 56% were hits
  and 5.2% home runs, against 28% and 1.8% of all others (2021-2026). The
  prices do not need a finished inning, so these pitches could be priced
  with the same tables; the 2026-12-23 review's rebuild put that at 15-29
  qualified hitters a season moving by a point or more (at most about 4),
  most of them up. Left for after the 2027 test.
- **Bunts put in play count as chases** (827 out-of-zone sacrifice bunts
  in 2021-2026, each priced as an out), while fouled and missed bunts are
  not decisions at all. The hitters who bunt most are charged a few
  points for it. Left for after the 2027 test.
- **The called-strike model knows the side of the zone but not the
  pitch**: no pitch type, catcher, umpire or challenge.
  `results/xchase/called_strike_variants.md` measures what the pitch
  would add. A version with a level for breaking and offspeed pitches on
  each side of the zone calls takes 0.1 to 0.5% better out of fold and
  removes its largest pitch-group miss, the breaking ball: one taken in
  the borderline bucket (0 to 0.15 ft off the zone) is a called strike
  16 to 31 times per 1,000 more often than today's model says, one in
  the just-off bucket 6 to 16. It does not make the model right by
  pitch. Inside the fastball group the four-seam is still called a
  strike 4 to 10 times per 1,000 less often than it says and the sinker
  6 to 16 more. The gain on takes is small (0.23% on average, under the
  1% the check's rule asks for) and no hitter's xChase+ moves by a point
  (SD 0.16, largest 0.7), so the simpler model stays. A version that
  also knows movement, handedness and where along the edge the pitch
  crossed calls takes 5 to 7% better, but on takes that look like the
  pitches hitters chase it is 0.8 to 1.0 points of strike chance too
  high in every season (SE 0.2), so it is not used either.
- **The model is fit on takes and applied to swings.** A pitch a hitter
  swung at may look more like a strike than one he took at the same
  distance. What he saw and Statcast did not record cannot be checked on
  takes. What can be checked is small: on takes that look like the
  pitches hitters chase (weighted by a league swing model), today's
  model is within half a point of strike chance of the calls in 2021 to
  2025 (0.1 to 0.4 too high, SE about 0.25 a season) and 0.9 too low in
  2026 (SE 0.23), the first season on the ABS box. One indirect check
  runs against the usual story: in 2021 to 2025 the more a hitter chased
  near the zone, the more his near-zone takes were called strikes beyond
  what the model says (about 0.1 points of strike chance per point of
  chase rate, 3 to 4 SE each season). Patient hitters' takes ran 0.6 to
  1.2 points under the model in all five seasons, free swingers' 0.7 to
  1.4 over it in 2022 to 2025. If that carried to their chases it would
  pull xChase+ toward the middle by SD 0.5 to 0.9 points, largest 2.9.
  It is gone in 2026. The chance matters most in the borderline bucket
  (0 to 0.15 ft off the zone): 12% of chase cost and 11% of the
  between-hitter spread in runs saved. Takes there are called strikes 26
  to 43% of the time, just-off takes (0.15 to 0.35 ft) 7 to 13% (8.6% in
  2026) and the two farther buckets under 1%. Details in
  `results/xchase/called_strike_variants.md`.
- **xChase+ is mostly chase rate.** Within a season chase rate explains
  57-71% of its variance (r = -0.76 to -0.84). The part pricing adds is
  real and repeats (0.49), but it is the smaller part, and most of it is
  what came of the chases: with chase rate taken out, xChase+ goes with
  the contact part at r = 0.83 to 0.85 a season (step 32 checks this),
  and only weakly with which counts and distances the chases came at.
- **The same-season link with offense counts some plate appearances
  twice.** xChase+ goes with xwOBA at r = 0.30 to 0.34 in a season, and
  chase rate at -0.23 to -0.30. In half a season xChase+ goes with xwOBA
  in the same games at 0.37 and in the other games at 0.20 (step 31), so
  a good part of any same-season figure is shared plate appearances, or a
  hitter's form in those weeks.
- **It does not see strikes.** Step 28 prices them beside it; see
  [Numbers beside the headline](#numbers-beside-the-headline).
- **Every year-to-year and next-season test is on survivors**: hitters
  qualified in both seasons (181-192 of 250-280). Hitters who chased
  more and lost playing time are not in those pairs, and step 24
  measures it (`results/xchase/survivorship.md`). The 29% who drop were
  0.3 SD lower in xChase+ and 0.7 SD lower in xwOBA to begin with, and
  in the season they lost the job the xChase+ of those who still batted
  (332 of 392) fell a further 5.5 ± 1.4 points while the stayers' held.
  In a logit for qualifying again, xChase+ on its own carries
  +0.32 ± 0.07 per SD: a low xChase+ does go with losing the job. With
  playing time and xwOBA in the model it carries +0.04 ± 0.07: it says
  nothing about who drops that those two don't. The second figure is
  not "chasing does not cost jobs", because xwOBA is downstream of swing
  decisions. 88% of the hitters who dropped batted again. With those at
  100 PA or more back in, the repeat correlations move by at most 0.014
  and the payoff tests (steps 14 and 16) are no smaller; the differences
  are within sampling error. The 100 PA floor is a convention, and at
  other floors from 20 to 200 PA some figures move further from the
  survivors'. With the noise out, the part pricing adds repeats more.
  Step 14's cost in swings at strikes is smaller. Step 16's payoff per
  run recovered is larger. Its wOBA payoff is larger at the high floors
  and smaller at the low ones (+0.6 at 20 PA against +0.9), the one case
  where the survivor number is the flattering one. The rule step 24 uses
  to decide which number is quoted first was set after these numbers
  were known, so it describes 2021-2026 and binds from 2027. The
  survivor numbers stay the headline because the wider sample is
  selected too: a season that ends at 100-199 PA was mostly cut short
  after a bad stretch (that group lost 25 points of xwOBA and 8.6 of
  xChase+ from the year before), so the 100 PA numbers are the other
  side of a bracket, not the unselected truth. 9% of first-season
  qualifiers had fewer than 100 PA the next season (10% are outside the
  sample once its pitch floor is applied, 5% at the 20 PA floor) and
  can't be checked, and nothing corrects for who reaches 300 PA in the
  first place. Not rerun with the leavers back: the count check's
  year-to-year correlations (step 15), the matchup boards (step 11),
  step 20's retrospective scores and step 16's half-season pairs.
- **The baseline does not know the pitch either.** Hitters shown more
  breaking balls off the zone score lower: the share of breaking and
  offspeed pitches a hitter saw correlates r = -0.36 with xChase+ and
  -0.26 with the part chase rate doesn't explain, and puts the 10th and
  90th percentile hitters in that share 16 points apart (every pitch-mix
  proxy at once: 22 points, adjusted R² 0.24). Most of that is targeting
  and hitter type rather than the pitches: within hitters (odd against
  even games) the same range is worth about 5 points, possibly 8 (-4.7 ±
  1.6, robust SE; 2026 alone about 8), an estimate rather than a bound
  since same-half and lagged targeting bias it in opposite directions.
  A baseline that also knows the pitch group is computed beside the main
  one (`xchase_plus_pitch_group` on every leaderboard,
  `pitch_group_baseline_comparison.csv` per season); it is not the
  headline because the mix a hitter sees is partly his own habit being
  targeted, so it also removes part of what the stat measures. Details
  in `results/xchase/pitch_mix_confound.md`.
- **The baseline does not know where the pitch missed.** At the same
  count and distance a pitch below the zone costs the league far more
  than one off the up-and-away corner, and the headline expects the same
  from both. A baseline that also knows the side of the zone
  (`xchase_plus_location` in `results/xchase/location_baseline/`) moves
  hitters by an SD of 2.2 points, 8.1 at most. Within hitters, a
  costlier spot lowers the score by 88% of what it costs the league (81
  to 96%), so the headline does charge hitters for where they were
  pitched. Part of that may be the hitter's own doing: hitters who chase
  more at the same spots are shown somewhat costlier spots in games that
  share no pitch (r -0.07, -0.13 to -0.01). The location version is
  closer to xwOBA, by 0.023 in r in games that share no pitch and by
  0.028 the next season, but that gain is which hitters get pitched
  where, and once this season's xwOBA and chase rate are known neither
  version is shown to add anything. The part beyond chase rate repeats
  less from season to season (-0.023, interval -0.041 to -0.005). It
  stays beside the headline, by a rule set after these seasons were seen
  that binds from 2027. Details in
  `results/xchase/location_baseline/location_baseline.md`.
- **2026 is measured against a shorter zone.** Statcast now records the
  ABS box set from height, 2.86 inches shorter than 2025's. The zone as
  called got shorter too, by about 1.6 inches by step 25's fit of the
  calls and 1.0 by a fit on the middle of each side: before 2026 umpires
  called a top under Statcast's, and in 2026 the calls follow the box.
  The league's chase rate rose 2.3 points (28.3% to 30.5%), and 1.6 to
  2.0 of that is the box: 2.0 with the 2026 box put on 2025's pitches,
  1.6 with the 2025 box put on 2026's. Rankings within 2026 are
  unaffected, but a 2026 trend point sits on a different box. A box read
  off each season's calls is kept beside the recorded zone
  ([results/xchase/zone_definition/zone_definition.md](results/xchase/zone_definition/zone_definition.md)).
  It agrees with more calls than Statcast's flag in 2021 to 2025 and
  only matches it in 2026. Priced under it, hitters move by an SD of 2.6
  to 3.4 points in 2021 to 2025 and 1.1 in 2026. The number is not
  clearly more repeatable (+0.009 in year-to-year r, with an interval
  that reaches zero) and no closer to offense, so the recorded zone
  stays the definition of a chase.

## Running it

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the scripts in order; steps 4-8 build Chase+, and rerun with
`--expected-contact` they build xChase+ into `results/xchase/`.

A fresh pull will not give exactly the committed numbers, because Savant
revises its records (re-scored plays, re-measured pitches). On a pull of
2026-12-22, 2021-2023 rebuilt within 0.02 points of the committed
leaderboards and 2024-2026 moved xChase+ by up to 1.7 points (Chase+ by
up to 3.1, one re-scored play). The committed `results/` are the record.

<details>
<summary>What each script does</summary>

| Step | Script | What it does |
|---|---|---|
| 1 | `scripts/01_download_baseline.py` | Downloads Statcast data by month with `pybaseball` into `data/raw/` |
| 2 | `scripts/02_build_chase_dataset.py` | Cleans and labels pitches (swing, zone, chase), keeps xwOBA |
| 3 | `scripts/03_build_run_value_tables.py` | Builds run expectancy, event and count run values |
| 4 | `scripts/04_build_chase_leaderboard.py` | Prices chases, fits the models, writes the leaderboards |
| 5 | `scripts/05_build_hitter_value_leaderboard.py` | Compares chase value with total offense |
| 6 | `scripts/06_build_chase_reliability.py` | Tests year-to-year repeatability |
| 7 | `scripts/07_check_chase_invariants.py` | Runs the consistency checks (below) |
| | `scripts/chase_model.py` | Shared by steps 02, 04, 12, 13, 27 and the college path: zone geometry, pitch groups, the called-strike model, DerSimonian-Laird, the two-part shrinkage. Tested by `tests/test_chase_model.py` |
| | `scripts/fit_pool.py` | Runs the called-strike model's fits side by side, one worker process per core, for step 04 and `college_method.price()` (step 25, the college path and its round trip), and keeps step 04's fits in `data/cache/called_strike_fits/`, so the `--expected-contact` run reads them back instead of fitting the same takes again. Neither changes a bit of a fit. `CHASEPLUS_FIT_WORKERS=1` fits one at a time, `CHASEPLUS_FIT_CACHE=0` turns the cache off, and deleting the folder is always safe. Tested by `tests/test_fit_pool.py` |
| | `scripts/ci_checks.py` | The checks that need no `data/`, run by hand and by GitHub Actions on every push: the plans on every committed page, the pages' scripts, page against template, pitch files, tracked files and README links (a link to a card on the site must name a hitter on its season page), the frozen 2026 predictions and step 20's pre-registered criterion (see Checks). Tested by `tests/test_ci_checks.py` |
| 8 | `scripts/08_make_figures.py` | Draws the charts and prints the README tables |
| 9 | `scripts/09_build_xchase_comparison.py` | Lines up Chase+ and xChase+, tests both against wOBA / xwOBA (needs step 4 both ways) |
| 10 | `scripts/10_make_xchase_figures.py` | Draws the two charts that compare them |
| 11 | `scripts/11_build_matchup_leaderboards.py` | xChase+ leaderboards by handedness matchup (needs step 4 with `--expected-contact`) |
| 12 | `scripts/12_build_coaching_profiles.py` | Splits the bottom 10 hitters' runs lost into decision and execution, by count, zone, pitch group and more, into `results/xchase/coaching/` (needs step 4 with `--expected-contact`) |
| 13 | `scripts/13_build_actionability_profiles.py` | Scores every qualified hitter on how much of the loss is swing decisions on far-off pitches, and sorts them into archetypes (needs step 4 with `--expected-contact`) |
| 14 | `scripts/14_test_take_advice.py` | Checks whether hitters who cut far-off chases from one season to the next walked more, struck out less and gained xwOBA, and what it cost in swings at strikes |
| 15 | `scripts/15_build_count_check.py` | The count check: each hitter's xwOBA once a plate appearance reaches each count group, against the league's in the same counts, shrunk for noise, and how much each part repeats (needs step 4 with `--expected-contact`) |
| 16 | `scripts/16_backtest_leak_fixes.py` | Finds every hitter's card leaks in one season or half and checks what happened when he cut them the next: xChase+, offense runs, walks, strikeouts and swings at strikes, and whether the count check changes the payoff (needs step 15) |
| 17 | `scripts/17_build_player_cards.py` | Draws a decision card for every qualified hitter in one season: the interactive page, with its roster view, and its pitches (`player_cards/<season>/`), the CSVs behind them with each hitter's team, and the noted hitters' report, which links each hitter to that hitter's card. `--draw-cards` also draws PDF and image copies, which are not committed (needs steps 13, 15 and 16, and the raw files from step 01 for the teams, and step 28's strikes; `--data-only` writes just the card data for an earlier season) |
| 18 | `scripts/18_make_terrain_figures.py` | Draws the same surfaces in 3D as still images: the average hitter's chase terrain by count, and one hitter's costliest panel (needs step 17) |
| | `scripts/stable_png.py` | Shared by the steps that draw (06, 08, 10, 16, 17, 18): saves a picture only when its pixels changed, as PNG or, for step 17's card images, as lossless WebP (the file's suffix decides), counts the files written and left alone for the line each step prints, and tells steps 08, 10, 16, 17 and 18 when the font their pictures are set in is not installed, so they skip the drawing. Tested by `tests/test_stable_png.py` |
| 19 | `scripts/19_freeze_leak_predictions.py` | Writes down, before the 2027 season, a prediction for every 2026 card's leaks, for step 20 to score out of sample. Run once: a later run only checks the frozen file (needs steps 16 and 17). `--season <year> --retrospective` writes the same file for an earlier season (2022 to 2025), marked as not out of sample, to test the loop |
| 20 | `scripts/20_score_leak_predictions.py` | Scores a frozen file on the season that followed: is the actual leak chasing centered on the prediction, and did the frozen payoffs hold on the frozen cells? Run after the next season is in (needs step 19). `--period h1` scores the first half only, for a midseason check |
| 22 | `scripts/22_build_season_pages.py` | The card site for every season: runs step 17 per season, freezing an earlier season's targets first (step 19 `--retrospective`) when its frozen file is missing, so every page carries the same wording and the same season switcher (needs the inputs of step 17 for each season) |
| 23 | `scripts/23_check_pitch_mix_confound.py` | A diagnostic that nothing downstream reads: how much of xChase+ follows the kind of off-zone pitches a hitter was shown, across hitters and within each hitter (odd against even games), into `results/xchase/pitch_mix_confound.md` and its two CSVs (needs step 4 with `--expected-contact`) |
| 24 | `scripts/24_check_survivorship.py` | Survivorship check: who stops qualifying between seasons, how they differed, and every year-to-year test (steps 9, 14 and 16, and the frozen files step 20 scores) rerun with the second season open to hitters who did not qualify. A diagnostic beside the survivor numbers, which it reproduces first; only the findings page (step 32) reads its outputs (needs steps 4 in both modes, 6, 9, 14 and 16, and step 20's score files). `--label <name>` puts a variant definition through the same tables |
| | `scripts/survivorship.py` | Used by step 24: every hitter-season rebuilt from the priced pitches, the second-season floors, the noise-corrected correlation, the hitter bootstrap, trimming bounds, and the rule for which number is quoted. Tested by `tests/test_survivorship.py` |
| 25 | `scripts/25_compare_zone_definitions.py` | A diagnostic beside the pipeline, read by nothing: fits a box to each season's called takes, tests it on games it was not fitted on, puts the league's chase rate on the recorded zone, the called box and each hitter's 2025 box, takes the 2026 rise apart, and prices every hitter under the called box against the headline, into `results/xchase/zone_definition/` (needs steps 2 and 3, step 4 with `--expected-contact` and step 9; about 12 minutes) |
| | `scripts/called_zone.py` | The called box for step 25: the fit, the labels and the two held-out tests it has to pass. Tested by `tests/test_called_zone.py` |
| 26 | `scripts/26_check_called_strike_variants.py` | A check beside the pipeline that nothing downstream reads: what would the called-strike model gain from knowing the pitch, and how far off is it on takes that look like the pitches hitters chase? Writes `results/xchase/called_strike_variants.md` and `.csv` with a verdict for each variant. `--pitch-file` and `--label` run it on another pitch table (needs step 9, and `data/raw/` for the version that knows movement; 10 to 20 minutes) |
| | `scripts/called_strike_variants.py` | The variant models, their solver and the rule step 26 judges them by. Tested by `tests/test_called_strike_variants.py` |
| 27 | `scripts/27_check_shrinkage.py` | Scores the headline shrinkage and ten other estimators on games they were not fit on (random splits of a season's games, halves by date, next season), by chase rate, at each number's own extremes and for its level, and prints a verdict for `xchase_plus_two_part`; writes `shrinkage_check.md` and two CSVs (needs steps 4 and 5; `--expected-contact` for xChase+). Tested by `tests/test_check_shrinkage.py` |
| 28 | `scripts/28_build_strike_decisions.py` | The value of swinging at strikes, beside xChase+: prices every in-zone pitch by step 04's rules, compares each hitter's swings with the league's on the same season, count, zone cell and pitch group, tests whether it repeats and goes with xwOBA, and marks hitters who take too many strikes (`takes_too_many_strikes`), into `results/xchase/strike_decisions/` (needs step 04 with `--expected-contact` and step 9; about a minute) |
| | `scripts/strike_decisions.py` | Used by step 28: the zone cells, the pricing of a strike, the league's cells, the shrinkage and the caution rule. Tested by `tests/test_strike_decisions.py` |
| 29 | `scripts/29_freeze_leak_challenger.py` | Compares the target line with four slightly richer forms on step 16's season pairs and freezes the chosen one beside it, before any 2027 pitch, with an 80% interval. The cards keep the line's targets. A later run only checks the frozen file and rebuilds the report. `--score` applies the rule written down for 2027 (replace the line or drop the challenger), after step 20 has scored 2027; `--score --season <year>` tries it on an earlier frozen file, 2022 to 2025 (needs steps 16, 19 and 20). Tested by `tests/test_leak_challenger.py` |
| 30 | `scripts/30_build_multiseason_estimate.py` | A best guess of each hitter's level from every season up to that one (`xchase_plus_multi`) and one season forward (`xchase_plus_next`), beside the single-season headline: a small model of talent that drifts from year to year plus noise of known size, scored on the next season's raw runs against the headline, plain averages, fixed weights, a 5/4/3 rule on three seasons and the two-part number. Writes one CSV per season, the fitted numbers, a summary and `multiseason_estimate.md` into `results/xchase/multiseason/`; nothing downstream reads them (needs step 4 with `--expected-contact`; under a minute). Tested by `tests/test_multiseason_estimate.py` |
| 31 | `scripts/31_check_location_baseline.py` | A diagnostic that nothing downstream reads: xChase+ against a league baseline that also knows which side of the zone the pitch missed, how far that moves hitters, whether it repeats, whether it is closer to xwOBA (in games that share no pitch and the next season), and whether where a hitter is pitched is the hitter's own doing, with a verdict, into `results/xchase/location_baseline/` (needs step 4 with `--expected-contact` and step 9; about a minute). `--verify-stamp` says whether its files are current. Tested by `tests/test_location_baseline.py` |
| 32 | `scripts/32_build_findings_page.py` | Writes the site's findings page, `results/xchase/findings/index.html`: four findings with a chart each, and what the stat does not do. Reads step 34 and other committed files under `results/` only, stops when a sentence no longer matches its numbers, and with `--check` says whether the committed page is what a rebuild gives; ties sort by the hitter's id, so every CPU builds the same page (needs steps 04, 06, 08, 09, 16, 19, 20 and 24, and step 22 for the newest season). Tested by `tests/test_findings_page.py` |
| 33 | `scripts/33_compare_public_measures.py` | A diagnostic that nothing downstream reads: xChase+ beside Baseball Savant's swing/take run values (its chase and waste regions, per 600 PA) and O-Contact%, within a season and from one season to the next, into `results/xchase/public_measures/` (needs steps 04 and 17; downloads Savant's leaderboard once per season into `data/raw/`; under a minute). Tested by `tests/test_public_measures.py` |
| 34 | `scripts/34_what_it_adds.py` | What xChase+ adds to chase rate and how sure a card can be: how much of Choices is chase rate, what repeats once chase rate and misses per chase are out, the leak payoff with overall chasing held fixed, what the leak finder and the outlines give a made-up average hitter, how far next season lands from a card's number, and how wide the ranks are, into `results/xchase/what_it_adds/`. Reads committed files only; needs node (needs steps 14, 16, 17 and 20; under a minute). The findings page and step 17's evidence line read it |
| | `scripts/refresh_pages.py` | Rewrites the committed pages with the current words and template when no number changed, with no `data/`: step 17's own functions write each card again from what the page stores, and the run stops if a stored number would change. Not a pipeline step: step 22 is the full build |
| | `scripts/figure_rules.py` | Two small rules shared by steps 08 and 10: when a season counts as in progress (under 98% of the fullest season's games), and the plain mean of correlations printed on the reliability chart. Tested by `tests/test_figure_rules.py` |
| | `scripts/check_live.py` | Says whether the hosted site is serving the commit `main`: fetches the site's pages, redirects and pitch files and compares each with the same file in the commit. `--local` checks the build stamp (`player_cards/build.js`, written by step 17) against the commit with no network. Not a pipeline step. Tested by `tests/test_build_stamp.py` |

</details>

```
python scripts/01_download_baseline.py
python scripts/02_build_chase_dataset.py
python scripts/03_build_run_value_tables.py

python scripts/04_build_chase_leaderboard.py
python scripts/05_build_hitter_value_leaderboard.py
python scripts/06_build_chase_reliability.py
python scripts/07_check_chase_invariants.py
python scripts/08_make_figures.py
python scripts/27_check_shrinkage.py

python scripts/04_build_chase_leaderboard.py --expected-contact
python scripts/05_build_hitter_value_leaderboard.py --expected-contact
python scripts/06_build_chase_reliability.py --expected-contact
python scripts/07_check_chase_invariants.py --expected-contact
python scripts/08_make_figures.py --expected-contact
python scripts/27_check_shrinkage.py --expected-contact

python scripts/09_build_xchase_comparison.py
python scripts/10_make_xchase_figures.py
python scripts/11_build_matchup_leaderboards.py
python scripts/12_build_coaching_profiles.py
python scripts/13_build_actionability_profiles.py
python scripts/14_test_take_advice.py
python scripts/15_build_count_check.py
python scripts/16_backtest_leak_fixes.py
python scripts/24_check_survivorship.py
python scripts/28_build_strike_decisions.py
python scripts/29_freeze_leak_challenger.py
python scripts/30_build_multiseason_estimate.py
python scripts/22_build_season_pages.py
python scripts/34_what_it_adds.py
python scripts/32_build_findings_page.py
python scripts/18_make_terrain_figures.py
python scripts/23_check_pitch_mix_confound.py
python scripts/25_compare_zone_definitions.py
python scripts/31_check_location_baseline.py
python scripts/33_compare_public_measures.py
```

Step 19 was run once before 2027; step 20 runs after 2027 is in, and then
`python scripts/29_freeze_leak_challenger.py --score`, once, on the
complete season. Before 2027, step 29 only checks its frozen file. `data/`
is not committed; `results/` is, and GitHub Pages serves main as it is.
Each page's footer says the day it was built (UTC) and the commit the
build started from; step 17 writes that into
`results/xchase/player_cards/build.js`, the build stamp. After a push,
`python scripts/check_live.py --wait 900` says whether the hosted site is
serving the commit.

Steps 23, 25, 27 and 31 are diagnostics and step 30 is an extra output:
nothing downstream reads their files, so the rest of the run is the same
without them. The findings page (step 32) reads step 24. Step 17 reads
step 28, so a rerun of step 04 needs step 28 before step 22. A rerun of
any step the findings page reads needs step 32 again;
`tests/test_findings_page.py` fails until it is.

Two write-ups hold sentences about 2026 by design. When 2027 is added,
steps 28 and 32 stop, name the sentences that no longer hold and wait for
them to be reworded. Step 28 has written its CSVs by then, so the cards
can still be built.

Step 26 is a check beside the pipeline. Nothing reads its files:

```
python scripts/26_check_called_strike_variants.py
```

Its files carry step 04's fingerprint, as step 31's do. After any rerun of step 04, run
it again and re-read the two called-strike bullets under Limitations,
which quote it. Run with `--verify-stamp` it only says whether the files
on disk are current.

The charts are drawn on the Mac. They are set in Avenir Next and Helvetica
Neue, which ship with macOS. On a machine without the font, steps 08, 10,
16 and 18 skip their drawing, and only their drawing (`--any-font` draws
anyway). A picture whose pixels did not change is not rewritten. No drawn
copy of a card is committed: step 17's `--draw-cards`, `--static` and
`--print` make them on request, the page is the one copy, and it prints
from the browser. Until December 2026 the PDF cards were committed, and 7
of 17 had fallen behind the page. Step 34's two drawings are plain SVG and
need no font. A full clone is over 400 MB, most of it earlier drawings of
the cards; `git clone --depth 1` is about 38 MB.

## Checks

`07_check_chase_invariants.py` rebuilds the key numbers from the pitch
level and runs 23 checks: league Chase+ is exactly 100, shrinkage never
overshoots, the two-part number is the posterior of its saved prior
(the plain means of its two parts, with the EM's covariance), the
called-strike rate never rises with distance, the
out-of-fold check doesn't leak, and the results on disk match the current
script and data. The pieces of the method that more than one script
needs (the zone geometry, the pitch groups, the called-strike model, the
DerSimonian-Laird estimator and the two-part shrinkage) live in
`scripts/chase_model.py`, which
step 04 and the college path both import, and
`tests/test_chase_model.py` exercises them on a synthetic season.
`tests/test_survivorship.py` does the same for the pieces of the
survivorship check (step 24). It also holds the survivor rows of
`results/xchase/survivorship.csv` to the committed files they mirror, so
a rerun of step 9, 14 or 16 without step 24 is noticed, and every
recorded verdict of step 24's rule to the rule as written.
`tests/test_called_strike_variants.py` does the same for step 26: the
variant models and their solver, the pricing through `college_method`,
the chase-weighted residual and the rule.
`tests/test_check_shrinkage.py` tests step 27 on synthetic seasons: the
estimators, the scoring on held-out games, the decision rule and the
2027 fold. `tests/test_called_zone.py` tests step 25's called box:

```
python -m unittest tests.test_chase_model tests.test_called_zone tests.test_survivorship tests.test_called_strike_variants tests.test_check_shrinkage -v
```

`tests/test_script_numbers.py` checks that no two scripts share a step
number, that 21 stays retired, and that every numbered script has a row
in the table above and a line in the run order (steps 17, 19 and 20,
which step 22 runs or which are run by hand, need only the row).

Step 17 tests every fact in the analyst's
notes, and `scripts/plan_checks.py` tests every generated plan against
the numbers beside it; any failure stops the run and names the card.

The wording has its own tests, in five files that need no `data/` and
take about ten seconds on their own:

```
python -m unittest tests.test_plan_checks tests.test_plan_wording tests.test_coach_notes tests.test_leak_rules tests.test_card_site
```

Each of `plan_checks.py`'s checks is run against a card built to break
it. The sentences step 17 writes are pinned, and so are the numbers that
choose between them: each threshold is read from the card exactly on it
and the card just off it. The leak rule and the count check run on
synthetic pitches, and the redirects run in Node. Every card on the
committed pages is written again from its own numbers, so a change to a
sentence is checked on every card before step 22 rebuilds the pages (10 to
17 minutes).

After a change to a sentence in step 17, one of these tests fails until
step 22 has rebuilt the pages. That failure is the test saying the pages
are stale. When only words or the template changed, `python scripts/refresh_pages.py`
rewrites the pages in seconds with no `data/`.

`scripts/check_live.py` compares the hosted site with the commit `main`:
every page, redirect and pitch file the site serves against the same file
in the commit. GitHub Pages serves the committed files unchanged, so
git's own ids are the reference. It exits 0 when they are the same, 1
when the site is behind (not pushed, not published yet, or Pages has
stopped publishing, as it had from 2026-10-23 to 2026-12-05) and 2 when
it could not look. It asks for the build stamp first. When the site
serves another build's stamp it asks for nothing else, and it does not
look at all for a commit that is not pushed: the CDN keeps a "not found"
answer for a file asked for before the site has it (at least 29 minutes,
measured, against 10 for a file it has). `--full` compares the 2.6 to 3.0
MB pages byte for byte instead of by size.

`--local` needs no network. It checks that the stamp in a commit
describes that commit: each season's entry carries the ids of the page
and pitch file committed beside it, and the pages were built from the
commit's own source. The source is step 17, the modules in `scripts/` it
imports and the two page templates, 11 files today, found from the
imports and not listed by hand. An edit to any of them fails `--local`
until step 22 is rerun, even an edit to `card_style.py`, which only draws
the card images and PDF cards, or a comment in `chase_model.py`. The stamp does not cover
the result files step 17 reads (steps 13, 15, 16, 19, 20 and 28 write
them):
a rerun of one of those needs step 22 too, and `--local` cannot say so.
A rebuild from the same source and the same step 04 run that changes no
page changes no file, the stamp included.
`tests/test_build_stamp.py` tests the stamp, the footer and the check on
a throwaway folder, with no data and no network:

```
python scripts/check_live.py
python scripts/check_live.py --local --ref HEAD
python -m unittest tests.test_build_stamp -v
```

A second set of checks needs no `data/`. `data/` is not in the
repository, so the numbered steps and step 07 cannot run on a clean
copy of it. What can run there is every unit test in `tests/` and
`scripts/ci_checks.py`, 15 checks that need only what is committed:
`plan_checks.py` on every season's page, the pages' scripts
parsed in Node, each page against the committed template, each
`pitches.bin` against the page that indexes it, every file the site
fetches and every README link tracked by git (a link to a card on the site must name a hitter on a tracked season page), the page's JavaScript
smoother against the Python one, and the frozen 2026 prediction file and
step 20's pre-registered criterion (its three constants, the docstring
paragraph that states it, the block of code that applies it and the
lines that print it) against the day they were written, and the
same for the challenger frozen beside it and its rule (step 29). The
findings page must load nothing from elsewhere and link only to hitters
who have a card. It cannot tell
whether the committed leaderboards were written by the committed step
04: step 07's fingerprint answers that, and it needs `data/`.
GitHub runs these on every push, with the unit tests, and checks after
every push to `main` and once a day that the hosted site serves the
commit. The two workflows are kept in `ci/` and pasted into
`.github/workflows/` by hand (`ci/README.md` says why and how). By hand:

```
python -m unittest discover tests
python scripts/ci_checks.py
```

## TrackMan files: the college path

**Untested on a real file.** Everything below was run on MLB games
rewritten in TrackMan's format. No college or minor-league file has been
through it, and a real one will differ in ways the round trip cannot show
(how an operator tags plays, missing exit speeds, unmeasured heights).

The method should port to a league with pitch tracking once the numbers are
refit on its pitches. `scripts/college_build.py` does that for TrackMan
in about 15 seconds for a 60-game season:

```
python scripts/college_build.py --name clemson_2026 \
    --trackman college/clemson_2026/trackman --heights college/clemson_2026/heights.csv
```

It takes the season's per-pitch CSVs and a roster of heights (TrackMan
has no strike zone, so each hitter's is set from height as MLB's 2026
zone is) and refits run values, wOBA weights, xwOBA, the called-strike
model and the league baseline on the files alone. A round trip of every
MLB team's first 60 games of 2026
([results/trackman_roundtrip/](results/trackman_roundtrip/README.md))
landed 6.1 xChase+ points (RMSE) from the MLB build with the same top
leak for 92% of hitters. `college/<name>/` is gitignored, so no commit
can carry a team's data.

## Appendix: Chase+ vs xChase+

They mostly agree (r = 0.91-0.95). Luck has an SD of 5.8-7.3 points and
doesn't repeat; 12-20 hitters a season (4.5-7.1%) sit 2 standard errors
from zero (`regression_candidates.csv`), against about 4.6% by chance
alone, give or take 1.3 points at 250-280 hitters. 2022 and 2023, at
6.4% and 7.1%, are 1.4 and 2.1 standard errors over it; one season in
six that far over is about what chance gives, so no season is clearly
above it.
Same season,
xChase+ tracks xwOBA better than Chase+ tracks wOBA; next season, once
this year's xwOBA and chase rate are known, neither adds anything.
xChase+ is a real, repeatable part of a hitter's approach, not a hidden
predictor of production.

## Appendix: xChase+ by matchup

The same priced pitches split by batter/pitcher hand, one board per
matchup per season. 100 on a board is the average hitter in that
matchup, not the league, so a board score and the overall score beside
it are on different baselines. On the overall scale, hitters chase worse
against same-handed pitchers (average 93-99) and better against
opposite-handed ones (102-107), every season. The R/R board repeats about like overall xChase+
(0.74) and L/R a little less (0.64); boards against lefties rest on
26-30% of the plate appearances and are noisier (R/L 0.47, L/L 0.44).

<details>
<summary>2026 top 5 and bottom 5 on each board</summary>

**R/R** (101 qualified hitters)

| Rank | Player | Bats | PA | Chase% | xChase+ ± 1 SD | Overall xChase+ |
|---:|---|:---:|---:|---:|---|---:|
| 1 | Taylor Ward | R | 414 | 14.0% | **160** ± 8 | 154 |
| 2 | Miguel Vargas | R | 491 | 21.0% | **146** ± 9 | 143 |
| 3 | Gleyber Torres | R | 292 | 21.4% | **142** ± 9 | 144 |
| 4 | Isaac Paredes | R | 500 | 25.9% | **136** ± 8 | 126 |
| 5 | Gabriel Moreno | R | 403 | 28.2% | **135** ± 10 | 133 |
| | ... | | | | | |
| 97 | Salvador Pérez | R | 453 | 44.2% | **73** ± 10 | 72 |
| 98 | Trea Turner | R | 466 | 37.4% | **72** ± 9 | 77 |
| 99 | Ezequiel Tovar | R | 338 | 45.2% | **71** ± 10 | 66 |
| 100 | Jeremy Peña | R | 370 | 39.8% | **71** ± 9 | 76 |
| 101 | Oswald Peraza | R | 230 | 39.9% | **69** ± 11 | 75 |

**L/L** (81 qualified hitters)

| Rank | Player | Bats | PA | Chase% | xChase+ ± 1 SD | Overall xChase+ |
|---:|---|:---:|---:|---:|---|---:|
| 1 | J. P. Crawford | L | 159 | 18.7% | **143** ± 12 | 135 |
| 2 | Steven Kwan | L | 204 | 19.9% | **138** ± 10 | 148 |
| 3 | Jonathan Aranda | L | 188 | 24.9% | **137** ± 11 | 130 |
| 4 | JJ Wetherholt | L | 218 | 21.9% | **130** ± 11 | 126 |
| 5 | Wilyer Abreu | L | 218 | 27.3% | **130** ± 12 | 112 |
| | ... | | | | | |
| 77 | Daylen Lile | L | 182 | 42.2% | **77** ± 12 | 90 |
| 78 | Brandon Lowe | L | 209 | 40.5% | **76** ± 12 | 84 |
| 79 | Brandon Marsh | L | 130 | 42.3% | **73** ± 13 | 83 |
| 80 | Jac Caglianone | L | 169 | 46.8% | **65** ± 12 | 77 |
| 81 | Andrés Giménez | L | 141 | 45.9% | **55** ± 11 | 67 |

**R/L** (182 qualified hitters)

| Rank | Player | Bats | PA | Chase% | xChase+ ± 1 SD | Overall xChase+ |
|---:|---|:---:|---:|---:|---|---:|
| 1 | Gleyber Torres | R | 127 | 14.0% | **147** ± 12 | 144 |
| 2 | Taylor Ward | R | 192 | 17.2% | **144** ± 9 | 154 |
| 3 | Seiya Suzuki | R | 165 | 18.4% | **143** ± 14 | 124 |
| 4 | Miguel Vargas | R | 205 | 20.5% | **138** ± 11 | 143 |
| 5 | Junior Caminero | R | 187 | 25.6% | **138** ± 15 | 105 |
| | ... | | | | | |
| 178 | Brenton Doyle | R | 97 | 36.5% | **72** ± 15 | - |
| 179 | Hunter Goodman | R | 185 | 40.3% | **70** ± 14 | 78 |
| 180 | Ozzie Albies | S | 260 | 44.5% | **68** ± 11 | 82 |
| 181 | Brooks Lee | S | 206 | 36.8% | **67** ± 12 | 83 |
| 182 | Colby Thomas | R | 104 | 40.6% | **61** ± 14 | - |

**L/R** (161 qualified hitters)

| Rank | Player | Bats | PA | Chase% | xChase+ ± 1 SD | Overall xChase+ |
|---:|---|:---:|---:|---:|---|---:|
| 1 | Steven Kwan | L | 433 | 19.2% | **145** ± 7 | 148 |
| 2 | Geraldo Perdomo | S | 481 | 20.2% | **145** ± 7 | 149 |
| 3 | Trent Grisham | L | 349 | 19.0% | **135** ± 8 | 133 |
| 4 | Kevin McGonigle | L | 501 | 19.1% | **134** ± 7 | 130 |
| 5 | Juan Soto | L | 306 | 19.0% | **132** ± 10 | 130 |
| | ... | | | | | |
| 157 | Spencer Jones | L | 229 | 35.7% | **69** ± 12 | - |
| 158 | Colson Montgomery | L | 438 | 32.7% | **62** ± 8 | 68 |
| 159 | Luke Raley | L | 257 | 34.4% | **61** ± 9 | - |
| 160 | Jarren Duran | L | 465 | 35.2% | **60** ± 8 | 67 |
| 161 | Mickey Moniak | L | 344 | 43.6% | **56** ± 9 | 54 |

</details>

Full boards: `results/xchase/matchups/`.

## Version history

- **2026-12-21, no version change.** Steps 28 to 31 add numbers beside the
  headline: strikes, a multi-season estimate, a baseline that knows the
  side of the zone, and a second set of 2027 targets. The cards show the
  strikes number. Step 32 adds the findings page. No existing column of a
  leaderboard changes.
- **2026-12-06, no version change.** `xchase_plus_two_part` and
  `chase_plus_two_part` now shrink toward the plain means of choices and
  contact, keeping the EM's 2 x 2 prior covariance, instead of the EM's
  fitted means. The column rises 0.2-0.4 points a season on xChase+ and
  0.7-1.1 on Chase+, and its level goes from 0.12 to 0.04 runs low
  (0.48 to 0.16 on Chase+). The headline and every column outside the
  two-part block are unchanged, so neither version number moves. In the
  block, `choices_shrunk`, `contact_shrunk`,
  `runs_saved_shrunk_two_part`, the two-part column and
  `two_part_shift` change. In `shrinkage_comparison.csv`,
  `prior_mean_*` now holds the plain means used; the fitted means moved
  to `fitted_mean_*`, and `plain_mean_*` is gone. Step 27 keeps the
  fitted-mean version as a diagnostic row.
- **xChase+ 1.1, Chase+ 2.0.** Balls in play priced context neutral
  (league-average outcome value instead of RE24). xChase+ barely moved
  (r = 0.999 with 1.0); Chase+ moved more (r = 0.95). Luck is now contact
  luck only.
- **xChase+ 1.0, Chase+ 1.0.** First release.
