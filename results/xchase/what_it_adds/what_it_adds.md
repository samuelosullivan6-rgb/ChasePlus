# What xChase+ adds to chase rate, and how sure a card can be

Written by `scripts/34_what_it_adds.py` from committed files only. The
numbers are in [`what_it_adds.csv`](what_it_adds.csv).

**1. The decision half is chase rate, in runs.** Chase rate alone explains
90 to 93% of Choices in each of 6 seasons. Pricing chases by
count and distance changes the units and moves a few hitters. It does not
find a different skill. The rest of xChase+ is Contact, what the chases
produced. Chase rate explains 57 to 71% of the full score.

**2. Choices does not track offense better than chase rate.** With the same
season's xwOBA: Choices r = 0.22, chase rate 0.25. The gap is
-0.033 (95% interval -0.052 to -0.016), so chase rate does slightly
better.

**3. A little is left, and a little of it repeats.** After chase rate and
misses per chase, what is left of xChase+ varies by 8 points, about the
size of one season's error in the score (9 points). It repeats from one
season to the next at r = 0.26. Chase rate repeats at 0.85 and
Contact at 0.62.

**4. The backtest is about chasing overall, not these exact spots.** A 10-point
cut in a hitter's leaks went with +1.5 ± 0.5 runs per 600 PA from one season
to the next. Hitters who cut their leaks usually chased less everywhere,
though. With the change in the overall far-off chase rate held fixed, the
leaks themselves are worth +0.1 ± 0.6 runs (first half to second:
+2.1 ± 0.4, then +0.5 ± 0.5). A 3-point cut in far-off chasing overall, about one
standard deviation of what hitters change by from year to year, went with
+2.9 ± 0.4 runs. The largest cut by any hitter was 9.8 points.

Split by direction, chasing more is clear and chasing less depends on how it
is measured (runs per 600 PA for 3 points, ± one standard error):

| | Chased 3 points more | Chased 3 points less | How much bigger the loss is |
|---|---:|---:|---:|
| One season to the next, as measured | −4.2 ± 0.6 | +1.0 ± 0.8 | +3.2 ± 1.2 |
| ...against that season's average change | −3.8 ± 0.7 | +2.4 ± 0.8 | +1.4 ± 1.3 |
| ...only seasons the league held steady (to 2023, 2024 and 2025) | −4.5 ± 1.0 | +0.8 ± 0.9 | +3.7 ± 1.6 |
| First half to second, as measured | −3.8 ± 0.6 | +2.9 ± 0.8 | +0.9 ± 1.2 |
| ...against that season's average change | −3.8 ± 0.6 | +3.0 ± 0.8 | +0.8 ± 1.2 |

The league's own rate moves too: the average hitter here chased 1.5 points
more in 2022 than the year before and 2.4 more in 2026, when the zone changed. So
the second row asks whether a hitter chased more or less than the rest of
the league did, and the third leaves those two seasons out. The loss is about 4 runs
in all five. The gain runs from about 1 run to about 3, and the two smallest are not
clearly above zero, so its size is not settled, and neither is whether it is smaller
than the loss.

Those are runs of expected offense (xwOBA). By actual results (wOBA), which keep the
luck of batted balls, both are smaller: a rise went with −2.4 to −3.7 runs and a cut
with +0.1 to +2.3.

**5. The leak finder lists something for almost anyone.** A made-up hitter who
sees a real hitter's pitches and chases each one with the league's own
chance still gets a leak 59 to 84% of the time (real hitters: 85 to 88%).
So the cards now mark a leak as clear only when the hitter chased at least
2 standard errors more than the league and it cost 1 run or more:
7 to 9% of average hitters get one of those, and 52 to 59% of real ones. The outlines
on the pictures had the same problem: 89 to 95% of average hitters got at least one
under the 15-point rule alone, and 8 to 12% do with the noise test added (real
hitters: 88 to 91% before, 38 to 45% now).

**6. The number for next season is an expectation, not a pass mark.** In the
four seasons scored, 38 to 51% of hitters landed under theirs with no plan at
all, and results landed 9 points from it (one standard deviation).

**7. Ranks are loose.** The middle hitter's 95% range covers 137 of
261 places in 2026.

**8. What the 2027 test can and can't show.** Two of its three parts check that
leak chasing falls back toward the league, which it would with no card at
all. The third asks for an offense payoff one standard error above zero.
Past seasons' errors run about 1.1 runs, so that part passes 16% of the time
if leaks have nothing to do with offense, and 64% of the time if step 16's
payoff is real. Chasing less overall would also earn it. A pass would be
weak support, and would not show that the leaks are the right spots.
