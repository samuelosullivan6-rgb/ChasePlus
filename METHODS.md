# Methods

How [xChase+](README.md) works, how sure it is and what it cannot do, in
about ten minutes. Every test, limitation and script is in
[METHODS_DETAIL.md](METHODS_DETAIL.md). Changes that need a new version
are in [NEXT_VERSION.md](NEXT_VERSION.md).

- [How it works](#how-it-works)
- [What it adds, and what it doesn't](#what-it-adds-and-what-it-doesnt)
- [How sure is a score?](#how-sure-is-a-score)
- [The decision cards](#the-decision-cards)
- [Checking the advice](#checking-the-advice)
- [The 2027 test](#the-2027-test)
- [Limitations](#limitations)

## How it works

A chase is a swing at a pitch in Statcast's zones 11 to 14, outside the
strike zone.

1. **Price every pitch outside the zone** by how much it moved the
   inning's expected runs: a take by the chance it was called a strike, a
   miss or a foul by the count it led to, a ball in play by its exit
   speed and launch angle. Everything is computed from the season's own
   pitches.
2. **Compare with the league** in the same count at the same distance off
   the zone (four distances). The hitter's runs above or below that are
   the raw score.
3. **Split it in two.** Choices prices the hitter's chases and takes with
   the league's average results, so only the decision counts. Contact is
   the rest: what those chases produced against what the league's do.
4. **Pull it toward average** by how small the sample is, then put it on
   a scale where 100 is the league and 110 saves 10% of what the league's
   chases cost.

Chase+ is the same stat with balls in play priced by what happened
instead of by exit speed and angle.
([The full version](METHODS_DETAIL.md#how-it-works), with every
definition.)

## What it adds, and what it doesn't

From [step 34](results/xchase/what_it_adds/what_it_adds.md), on 1,594
hitter-seasons:

- **Choices is chase rate in runs.** Chase rate alone explains 90 to 93%
  of it and 57 to 71% of the full score. Against the same season's xwOBA,
  Choices correlates at 0.22 and chase rate at 0.25, a small but real
  difference (95% interval 0.016 to 0.052).
- **Contact is what separates the full score from chase rate**, and it is
  a result. It says a hitter does damage, or avoids it, on the pitches
  that hitter chases. It does not say chasing them was a good idea. It
  repeats at 0.62 from year to year.
- **What is left is small.** Take out chase rate and misses per chase,
  and what remains varies by 8 points and repeats at 0.26. One season's
  error is 9 points.
- **It does not forecast offense.** This season's xChase+ adds nothing to
  next season's xwOBA once xwOBA and chase rate are in
  ([details](METHODS_DETAIL.md#does-it-repeat)).

Beside [Savant's swing/take runs](METHODS_DETAIL.md#beside-the-public-measures)
on pitches off the plate, it repeats a little better: 0.73 against 0.68,
with a 95% interval of 0.004 to 0.082 on the gap. Chase rate repeats at
0.85, better than either.

## How sure is a score?

The ± on every score is one standard deviation, about 9 points for a full
season. The 95% rank range on a card counts how often each hitter lands
in each place when every score is redrawn from its error. The middle
hitter's range covers 137 of 261 places. The two ends are firmer: Taylor
Ward is 1st to 5th and Mickey Moniak 254th to 261st.

The ± leaves out one known lean. Every hitter is pulled toward the same
average, which leaves the heaviest-chasing tenth about 5.5 to 6 points
too high over a full season. A second column, `xchase_plus_two_part`,
removes most of that: Salvador Pérez is 65 on it, not 72, and Luis Arráez
121, not 130. It is no better at forecasting the next season, so it has
stayed beside the headline until the 2027 test
([why](METHODS_DETAIL.md#limitations)).

Compare scores within a season, not across seasons. The scale is the
season's own: a point is about 0.37 runs in 2021 to 2025 and 0.43 in
2026. For hitters in different seasons use `runs_saved_vs_anchor_shrunk`,
which prices every season against 2024.

A hitter can score well by never swinging. The Strikes column says what
the hitter's decisions on pitches in the zone were worth, and a star or a
warning marks those who take too many.

## The decision cards

A card shows the difference between the hitter and the average hitter:
red where the hitter chases more, blue where less. Color fades where the
gap is under two standard errors, and an outline needs 15 points and 3.3
standard errors.

A **leak** is a kind of pitch in a kind of count in one region (say,
two-strike breaking balls below the zone) where the hitter chased more
than the league and lost runs. That bar is low on purpose, so a card
always has something to look at, and it means a leak alone proves little:

| | An average hitter, by chance alone | Real hitters |
|---|---:|---:|
| At least one leak | 59 to 84% | 85 to 88% |
| At least one leak marked clear of noise | 7 to 9% | 52 to 59% |

A leak is clear when the hitter chased two standard errors more than the
league and it cost at least one run. The others are marked "could be
noise" or, when the extra chasing is past two standard errors and only the
cost is small, "under a run".

**The plan** names up to two leaks to start with, and only clear ones: a
take before two strikes first, since it costs nothing in strikeouts, then
the costliest. A card with no clear leak says so and names none: 85 of the
229 cards with a leak in 2026. On 71 of them every leak could be chance;
on 14 at least one is more than chance but cost under a run.

**The number for next season** is where past hitters with that leak
landed, which is closer to the league. It is what to expect if nothing
changes. Results miss it by about 9 points, and 38 to 51% of hitters land
under it with no plan. Landing under it is not proof of a fix.

**The words** are written by code from the numbers, and a check stops the
build when a sentence disagrees with them. The notes on 17 hitters are the
project's own. No club, coach or player took part in them. A card says
where a hitter chases, not why, so it is a reason to look at video, not a
diagnosis.

## Checking the advice

Two tests look at past seasons. Both are about hitters who happened to
change, not hitters who were told to, so neither shows cause.

Each compares a hitter's change in chasing with the change in that hitter's offense
over the same two seasons, so the same plate appearances sit on both
sides.

- **Chasing more went with worse hitting. Chasing less is less clear.**
  Per 3 points of chase rate on pitches well off the zone, about one
  standard deviation of a year's change, the overall slope is 2.9 ± 0.4
  runs of offense per 600 PA. Split by direction, a rise went with -3.8
  to -4.5 runs of expected offense (xwOBA) in all five versions. A cut
  went with +1.0 ± 0.8 from one season to the next, +2.4 ± 0.8 against
  that season's average change (the league's own rate jumps in some
  seasons), +0.8 ± 0.9 in the seasons the league held steady, and about
  +3 ± 0.8 from a season's first half to its second. Two of those are not
  clearly above zero, so the size of the gain is not settled, and neither
  is whether it is smaller than the loss. By actual results (wOBA) both
  come out smaller: -2.4 to -3.7 for a rise, +0.1 to +2.3 for a cut
  ([every version](results/xchase/what_it_adds/what_it_adds.md)).
- **Fixing the exact leaks showed no clear gain beyond that.** A 10-point
  cut in a hitter's leaks went with +1.5 ± 0.5 runs from one season to the
  next. With the overall chase rate held level it was +0.1 ± 0.6, so a
  gain of a run is still possible. From a season's first half to its
  second, +2.1 ± 0.4 becomes +0.5 ± 0.5.

So a card is a map of where one hitter's extra chases are. It is not a
list of repairs with a known payoff.
([Both tests in full](METHODS_DETAIL.md#checking-the-advice).)

## The 2027 test

The 2026 cards' expected chase rates for 2027 were frozen on October 14,
2026 ([the file](results/xchase/coaching/leak_predictions_2026.csv)). The
rule for a pass was written on November 12, 2026, before any 2027 pitch.
Neither has changed since. The rule asks for three things: the average result
close to the average expectation, the right slope, and an offense payoff
one standard error above zero.

**What it can show.** The first two parts check that leaks shrink toward
the league, which they would do with no cards at all. The third passes
16% of the time if leaks have nothing to do with offense and 64% of the
time if the payoff is what step 16 measured. A hitter who chased less
everywhere would earn it too. A pass would be weak support for the cards,
and would not show that the leaks are the right spots.

**What it needs.** The scorer counts the frozen pitches again and stops
if the 2026 file has changed. Savant revises its records: a fresh
download on December 22, 2026 no longer matched in 19 of the frozen
rows. The test can be scored only with the 2026 files saved before that
date, and those are not in this repository. If they are lost,
the frozen rates themselves are still in the file, and
[NEXT_VERSION.md](NEXT_VERSION.md) says how a new, clearly labeled
version of the test could use them.

## Limitations

- **Only pitches outside the zone.** Passive hitters do well. Read the
  Strikes column beside it.
- **Contact is counted as part of the score**, so a hitter with a high
  chase rate and strong results can be above 100 (Luis Arráez, 130).
- **A chase's price is an average.** It knows the count and the distance,
  not the pitch type or the side of the zone. About 5 points separate
  hitters shown few and many breaking and offspeed pitches.
- **A leak's rate and its cost use slightly different baselines**: the
  rate is compared by count and spot, the runs by count and distance. So a leak
  can show many extra chases and few runs, or the other way around.
- **2026 is a different zone.** Statcast's zone changed with the
  challenge system, so 2026 has more pitches outside it.
- **Hitters who lost their jobs drop out** of every year-to-year test.
- **Built on the seasons it is tested on.** The frozen 2027
  predictions are the first test on a season it has not seen.
- **The TrackMan version has never seen a real TrackMan file.** It was
  tried on MLB pitches rewritten in that format.

Each with its numbers, and the smaller ones, in
[the detailed list](METHODS_DETAIL.md#limitations).
