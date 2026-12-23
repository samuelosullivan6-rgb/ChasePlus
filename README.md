# Chase Value (xChase+ and Chase+)

Chase rate counts how often a hitter swings outside the zone and treats
every one of those swings as the same mistake. They aren't: a chase on
3-2 costs about 5.6 times as many runs as one on 0-1. This project prices
every swing and take on a pitch outside the zone in runs, against what
the league does in the same count at the same distance off the zone, from
Statcast's regular seasons 2021-2026. It turns the prices into a score
and a one-page plan for every qualified hitter, and tests whether any of
it holds up.

- **[The roster and the decision cards](https://samuelosullivan6-rgb.github.io/ChasePlus/)**: every qualified hitter since 2021, by team
- **[The findings in four charts](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/findings/index.html)**: the two-minute version of this page
- **[METHODS.md](METHODS.md)**: the method, every test, the full limitations, how to run it

**The short version.** xChase+ is the runs a hitter's swings and takes
outside the zone saved or cost per 600 PA, against the league in the same
count and distance, pulled toward average for sample size; 100 is the
league and higher is better.

It is mostly chase rate: within a season,
chase rate explains 57-71% of it. The part that pricing adds is smaller,
but it is real and it repeats from year to year (r = 0.49). One season
measures that part with reliability 0.54, so most of what keeps the 0.49
low is one season's noise, not change. Most of that
part is what came of the chases, the misses and the contact, and not
which pitches were chased. xChase+ goes with offense in the same season a
little better than chase rate does (r = 0.30 to 0.34 with xwOBA, against
-0.23 to -0.30), though a good part of any such link is the same plate
appearances counted on both sides. It does not improve a forecast of next
season's offense once this season's xwOBA and chase rate are known. Use
it to see where a hitter's chases cost runs, not to project a hitter.
The cards' targets for 2027 were frozen before the season, with the rule
that will score them.

**Beside what you already use.** Chase rate here is Statcast's (zones
11-14). Savant's swing/take run values price the same kind of decisions
by what each pitch produced; on its chase and waste regions they
correlate with xChase+ at r = 0.77 to 0.82 within a season, and xChase+
repeats from year to year a little better (0.73 against 0.68 on the same
hitters), because it prices a ball in play by its xwOBA. Chase rate plus
misses per chase (one minus O-Contact%) explain 75-82% of xChase+. What
xChase+ adds is the comparison with the league in the same count and
distance, and the cards
([details](METHODS.md#beside-the-public-measures)).

## The two scores

**xChase+** (the main number, version 1.1) prices a chase put in play by
how it was hit, using Savant's xwOBA. **Chase+** (version 2.0) prices it
by what actually happened. Takes, whiffs and fouls are priced the same in
both, and Chase+ minus xChase+ is **luck**. On both, 100 is the league
and higher is better. 130 means saving runs worth 30% of what the
league's chases cost per 600 PA, and is about the top 7% of the 250-280
hitters who qualify in a season (300 PA and 600 pitches outside the
zone). The league includes part-timers, who chase worse, so qualified
hitters average a little above 100.

In the charts, a solid mark is an estimate, a pale band or ± is its
uncertainty, and the thin gray line is the league (100).

## Results

### A chase costs more with every ball in the count

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/xchase/figures/chase_cost_by_count_dark.png">
  <img alt="Average runs lost per chase in each count, from 0.061 at 0-1 to 0.338 at 3-2" src="results/xchase/figures/chase_cost_by_count.png" width="560">
</picture>

### Leaders and trailers, 2026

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

Runs saved is the total behind xChase+, after it is pulled toward
average. A card's Choices and Contact are the same runs before that pull
(Ward's add up to +25.9).

Every season is in
[`xchase_leaderboard_<season>.csv`](results/xchase/xchase_leaderboard_2026.csv),
and the top and bottom five of each are in
[METHODS.md](METHODS.md#leaders-and-trailers-season-by-season).

### What chase rate misses

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/xchase/figures/chase_plus_vs_chase_rate_dark.png">
  <img alt="xChase+ against chase rate for 2026, highlighting the ten hitters whose two rankings disagree most" src="results/xchase/figures/chase_plus_vs_chase_rate.png" width="720">
</picture>

Some hitters chase often but cheaply; some rarely chase but pay when they
do. The highlighted hitters are where the two rankings disagree most.
Each card splits the difference in two: **Choices**, what chasing those
pitches instead of taking them was worth, and **Contact**, what the
chases produced.

### What repeats

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/xchase/figures/reliability_chase_vs_xchase_dark.png">
  <img alt="Year-to-year correlations averaged over five pairs of seasons: chase rate 0.85, xChase+ 0.73, the part of xChase+ chase rate doesn't explain 0.49, Chase+ 0.65, luck 0.03" src="results/xchase/figures/reliability_chase_vs_xchase.png" width="720">
</picture>

Luck does not repeat, which is why xChase+ is the main number and not
Chase+. These are hitters who qualified in both seasons; putting back
those who still batted 100 times the next year moves the figures by at
most 0.014
([details](METHODS.md#does-it-repeat)).

### Does chasing less pay?

Hitters who cut their far-off chase rate (pitches 4 or more inches off
the zone) by 10 points from one season to the next gained about .021 of xwOBA (standard error .003) and gave back
2.7 points of swings at strikes. A card's leaks, the spots where a
hitter's chases cost the most, are a harder test, because about half of a
leak goes away on its own. A leak is also small (the median hitter's
leaks saw 77 pitches the next season), so 10 points there is far fewer
chases than 10 points of far-off chase rate. Measured against that, each 10
points cut beyond the prediction came with +1.5 ± 0.5 runs per 600 PA
from season to season. Most of that is hitters who chased *more* than
predicted losing offense; those who cut more about broke even. This is
association, not an experiment
([details](METHODS.md#checking-the-advice)).

## The decision cards

xChase+ says how many runs a hitter loses; a card says where, and what to
do about it. Red is where the hitter swings more than the average hitter
on that side of the plate, blue is where the hitter takes more. Salvador
Pérez, 255th of 261 in 2026:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/xchase/noted_players/cards/salvador_perez_dark.webp">
  <img alt="Salvador Pérez's 2026 decision card: red below and away from the zone in every count, with a plan, leaks, a count table and a season trend" src="results/xchase/noted_players/cards/salvador_perez_light.webp" width="900">
</picture>

The **leaks** are the spots that cost the most runs, the **plan** turns
them into one line per pitch, and the **target** is the number to get
under next season: how far above the league's chase rate on those leaks
the hitter is expected to be with no change at all, since leak chasing
comes down on its own. Three rules for using one:

- Promise fewer wasted counts, not a better slash line.
- Measure against the target, not this season's rate. A leak at 15 points
  over the league falls to about 7 on its own.
- It is always the far-off pitch. A two-strike take of a borderline pitch
  is a called third strike.

[How to read every part of a card](METHODS.md#the-decision-cards) ·
[the 17 noted hitters' plans and printable cards](results/xchase/noted_players/README.md)

**The test that is still to come.** The targets of the 229 hitters with a
leak in 2026 are
[frozen](results/xchase/coaching/leak_predictions_2026.csv) and will be
scored on 2027 by a rule written before any 2027 pitch. Tried after the
fact on four earlier seasons, the same rule was met in one: the slope
held in all four, the level missed in the two earliest, and the offense
payoff was positive in all four but clear of zero by one standard error
in two. A
[second set of targets](results/xchase/coaching/leak_challenger.md) that
leans less on small samples is frozen beside it, with its own rule for
whether it takes over.

## Three numbers beside the headline

None of these changes xChase+, the rankings or the plans. Each answers a
question the headline leaves open.

| Question | Answer | Where |
|---|---|---|
| What about strikes? | xChase+ does not see them. Choices on strikes are a separate habit (it repeats at r = 0.75) that runs against xChase+ (r = -0.40): hitters who leave balls alone also tend to let strikes go. When a plan tells a hitter to take a pitch and that hitter already takes too many strikes, the card says so. It is a caution and not a grade: on its own the number does not go with offense, in 2026 adding it to xChase+ lowered the fit, and the cost of a taken strike is probably overstated. | [Step 28](results/xchase/strike_decisions/strike_decisions.md) |
| What is a hitter's level, over several seasons? | A multi-season estimate predicts next season's chase runs (not offense) with about 9% less squared error than one season does (31.0 against 34.1). Simple 5/4/3 weights on three seasons do about as well: the gain is from using the earlier seasons. | [Step 30](results/xchase/multiseason/multiseason_estimate.md) |
| Does it matter where the pitch missed? | Somewhat. A baseline that knows the side of the zone moves hitters by 2 points as a rule and 8 at most. It sits closer to xwOBA, but the part beyond chase rate repeats less, so it stays beside the headline. | [Step 31](results/xchase/location_baseline/location_baseline.md) |

## Limitations

The full list, with the numbers behind each, is in
[METHODS.md](METHODS.md#limitations).

- **It is mostly chase rate**, as above.
- **It sees only pitches outside the zone.** A hitter who rarely swings
  at anything looks good on it.
- **Every year-to-year test is on survivors**, hitters who kept enough
  playing time to be measured twice.
- **It is too kind to the heaviest chasers**, by about 6 points for the
  heaviest-chasing tenth, and 1 to 3 points too harsh on the most
  selective tenth, because one shrink factor covers both.
- **The league baseline knows the count and the distance**, not the pitch
  type or the side of the zone. Hitters shown more breaking and offspeed
  pitches off the zone score lower (16 points between the 10th and 90th
  percentile), and about 5 of those points are the pitches they were
  shown.
- **2026 is measured on a shorter zone.** Rankings within 2026 are
  unaffected, but a 2026 point on a trend sits on a different box.
- **Most choices were made with 2021-2026 in view**, the rules for the
  2027 tests included. 2027 is the first season they will be scored on
  that nobody had seen.

## Running it

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

[METHODS.md](METHODS.md#running-it) has the run order, what each script
does and the checks. `data/` is not committed; `results/` is. Every plan
on a card and every sentence on the findings page is checked against its
numbers when the page is built.

The method also runs on a team's own TrackMan files, for a college or
minor-league season ([how](METHODS.md#trackman-files-the-college-path)).
On every MLB team's first 60 games of 2026 that path landed 6.1 xChase+
points (RMSE) from the MLB build, with the same top leak for 92% of
hitters.

## Use of AI

AI tools (Claude) were used for code cleanup, refactoring, review and the
chart script, checked against the invariant tests and by comparing
outputs before and after on the same data.

## License

Code is MIT (see `LICENSE`). Statcast data is the property of MLB
Advanced Media and is not covered by this license.
