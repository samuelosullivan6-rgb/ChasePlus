# Outside which zone? The recorded box and the zone that was called

From `scripts/25_compare_zone_definitions.py` and `scripts/called_zone.py`, on the 4,246,432 analyzable pitches of 2021-2026. A diagnostic: the recorded zone stays the definition of a chase everywhere in the project, and no leaderboard, card or frozen prediction reads anything here.

Every chase in this project is a swing at a pitch Statcast flags out of the zone, and every distance is measured from the recorded box. In 2026 Statcast began recording the ABS box set from the hitter's height, 2.86 inches shorter than the stance zones before it. This asks how far the recorded zone is from the zone that was called, season by season, and what that does to the league's chase rate and to each hitter's xChase+.

## The finding

- **A box read off the calls beats Statcast's flag in 2021-2025 and only matches it in 2026.** On games it was not fitted on, the called box agrees with 0.38 to 0.75 more points of takes than the flag in 2021-2025. In 2026 the gain is 0.02 points: 70 more calls right of 371,374 (95% interval 4 to 136). From 2026 the flag is the ABS box and the calls follow it.
- **The recorded box got 2.86 inches shorter in 2026; the zone as called got about 1.6 inches shorter by this fit.** The design's first fit, on the middle of each side, puts it at 1.0, so the size of that number depends on how the edges are fitted. By this fit, before 2026 umpires called a top lower than the flag's (0.25 to 0.76 inches above the recorded top, against the flag's 1.45).
- **The league's chase rate rose in 2026 on every ruler.** By 2.26 points on the recorded zone, 1.54 on the called box, 1.54 on the two-dimensional model of the call, and 0.70 with every 2026 pitch measured against the hitter's own 2025 box.
- **1.6 to 2.0 of the 2.26-point rise is the box.** 2.04 when the 2026 box is put on 2025's pitches, 1.57 when the 2025 box is put on 2026's. The earlier "2.1 of 2.6" had the right box part on 2025's pitches and the wrong total.
- **Priced under the called box, hitters move and no comparison shows the number better or worse.** The move has an SD of 2.6 to 3.4 xChase+ points in 2021-2025 (largest 11.6) and 1.1 in 2026. None of the five comparisons shows a gain or a loss. Repeatability comes closest (+0.009, with an interval that reaches zero); what it adds to chase rate and how it tracks offense do not move.
- **Verdict: KEEP BESIDE** (league tables and the per-hitter comparison). The recorded zone stays the definition of a chase. The called box is kept as league tables and one per-hitter comparison table, and nothing else reads it.

## The called box

For each season, the rectangle that agrees with the most calls on that season's called takes. It starts as Statcast's flag (0.83 ft either side of the middle of the plate, a ball radius, 1.45 in, above the recorded top and below the recorded bottom). Each edge is then placed on every take along its whole length, where a called strike inside it and a ball outside it are right most often. Where the calls change smoothly across an edge, that is the place where a take along it is a called strike half the time. The bottom before 2026 is not such an edge (below). An edge leaves the flag's only if the calls it gains outnumber the calls it loses by 2 standard errors. The top and bottom may also move with the recorded zone height. A pitch no edge moved across keeps Statcast's flag.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| top, in above the recorded top (flag 1.45) | 0.42 | 0.62 | 0.76 | 0.54 | 0.25 | 1.50 |
| top, slope on recorded zone height | -0.50 | -0.30 | -0.35 | -0.25 | -0.20 | -0.30 |
| bottom, in below the recorded bottom (flag 1.45) | 1.45 | 1.45 | 1.48 | 1.48 | 1.45 | 1.45 |
| away edge, right-handed batters, ft (flag 0.83) | 0.923 | 0.908 | 0.905 | 0.931 | 0.875 | 0.843 |
| inside edge, right-handed batters, ft | 0.864 | 0.864 | 0.830 | 0.860 | 0.830 | 0.830 |
| away edge, left-handed batters, ft | 0.909 | 0.893 | 0.882 | 0.872 | 0.830 | 0.830 |
| inside edge, left-handed batters, ft | 0.830 | 0.830 | 0.821 | 0.841 | 0.794 | 0.830 |
| called zone height at the mean recorded zone, in | 23.3 | 23.4 | 23.4 | 23.7 | 23.7 | 22.1 |
| flag's zone height, in | 24.3 | 24.3 | 24.1 | 24.6 | 24.9 | 22.0 |
| pitches moved into the zone, % of recorded out-of-zone pitches | 4.75 | 4.04 | 3.14 | 4.32 | 1.28 | 0.58 |
| pitches moved out of the zone, % of recorded out-of-zone pitches | 2.54 | 1.73 | 1.55 | 1.93 | 3.18 | 0.10 |

- **The top.** In 2021-2025 the called top is 0.25 to 0.76 in above the recorded top, about an inch under the flag's. In 2026 it is 1.50 in above the ABS top, which is the flag's. The slope is negative every season (-0.50 to -0.20): a hitter with a taller recorded zone is not called all of it.
- **The bottom** is the flag's in every season (within 0.02 in). Before 2026 that is not a clean reading of umpires: see the step below.
- **The sides.** Umpires gave right-handed batters 0.5 to 1.2 in off the outside edge in 2021-2025, the most in 2024 and the least in 2025. In 2026 it is 0.2 in, and 3 of the four side edges sit on the flag's.
- **Stability.** Fitted on the odd-numbered games and on the even-numbered ones, no edge differs by more than 0.6 in. The largest gaps are edges that cleared the 2 standard errors in one half and stayed on the flag's in the other.

**A step at the recorded bottom before 2026.** Across the flag's bottom edge the called-strike rate drops in a step. Along the middle of the plate, takes within 0.02 ft inside that edge were called strikes 64 to 74% of the time in 2021-2025, and takes within 0.02 ft outside it 20 to 25%. No other edge of the flag does that in those seasons (the largest fall across the top or a side is 10 points), and 0.24 of an inch is finer than a call made by eye can follow. The step is in the Statcast files as downloaded. What puts it there was not established here. So before 2026 the recorded bottom is not independent of the call: an edge placed by agreement lands on it whatever umpires did, and the agreement with the call of everything built on the recorded bottom (the flag, this box, the two-dimensional model) is partly built in for those seasons. In 2026 the fall across the bottom is 66% to 45%, and the falls across the other three edges are 14 to 24 points against -3 to 10 before.

| called strikes among takes within 0.02 ft of the flag's edge, % | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| bottom: just inside | 69 | 72 | 74 | 67 | 64 | 66 |
| bottom: just outside | 23 | 25 | 20 | 22 | 21 | 45 |
| top: just inside | 34 | 42 | 42 | 40 | 28 | 71 |
| top: just outside | 36 | 37 | 40 | 34 | 24 | 57 |
| away: just inside | 84 | 80 | 81 | 80 | 67 | 70 |
| away: just outside | 80 | 77 | 72 | 75 | 63 | 52 |
| inside: just inside | 74 | 69 | 60 | 64 | 60 | 69 |
| inside: just outside | 63 | 63 | 59 | 64 | 53 | 45 |

The same step shows in the pricing under the box. The pricing model's called-strike chance for a take exactly on the box's edge at 0-0, %:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| top | 53 | 51 | 52 | 55 | 56 | 53 |
| bottom | 25 | 25 | 21 | 20 | 21 | 51 |
| either side | 53 | 52 | 52 | 50 | 51 | 47 |
| off a corner | 18 | 18 | 12 | 15 | 17 | 10 |

On the top and the sides it is near a half (47 to 56%), which is what the edge was placed to be. On the bottom it is 20 to 25% in 2021-2025 and 51% in 2026: before 2026 a take on the bottom edge is already past the step. A corner is under a half in every season: a rectangle's corner sticks out past the zone that is called.

## Does it describe the calls?

A box fitted to the calls will agree with the calls it was fitted to. So it is fitted on the odd-numbered games and scored on the even ones, and the other way round. Agreement is the share of called takes on which "in the zone" matches "called strike".

| agreement with the call on held-out games, % of takes | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Statcast's flag | 92.18 | 92.50 | 92.85 | 92.58 | 92.90 | 95.03 |
| the called box | 92.93 | 93.01 | 93.23 | 93.12 | 93.40 | 95.05 |
| the called box without the height slope | 92.90 | 92.96 | 93.19 | 93.06 | 93.36 | 95.03 |
| the design's first box (edges fitted on the middle of each side) | 92.65 | 92.74 | 92.97 | 92.94 | 93.16 | 94.74 |
| a two-dimensional model of the call (the ceiling) | 93.42 | 93.44 | 93.62 | 93.54 | 93.74 | 95.26 |
| calls the box gains over the flag | +2,779 | +1,900 | +1,437 | +1,965 | +1,829 | +70 |
| ... 95% interval | +2,578 to +2,980 | +1,711 to +2,089 | +1,268 to +1,606 | +1,772 to +2,158 | +1,673 to +1,985 | +4 to +136 |

The two-dimensional model (location, batter hand and recorded zone, any shape) is another 0.21 to 0.49 points above the box: what a rectangle gives up at the corners. The design's first box fails the second test below on 3 to 5 sides in every season, and in 2026 it also gets 1,095 more takes wrong than the flag. Its edges were fitted on the middle of each side and then run the whole length of it.

The second test is on the takes the box moves across the flag. A take moved into the zone should be a called strike at least half the time, and a take moved out at most half the time. A side fails only when its whole 95% interval is on the wrong side of 50%; a side with under 100 such takes is not tested.

| called strikes among held-out takes the box moves | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| moved out to in, above | 56% of 232 | 62% of 58 (too few) | 58% of 38 (too few) | 100% of 1 (too few) | 60% of 5 (too few) | 57% of 450 |
| moved out to in, below |  |  | 63% of 57 (too few) | 60% of 81 (too few) |  |  |
| moved out to in, inside | 54% of 419 | 54% of 458 |  | 55% of 616 |  |  |
| moved out to in, away | 61% of 7,967 | 59% of 6,388 | 56% of 5,099 | 58% of 6,641 | 54% of 2,238 | 50% of 525 (within noise) |
| moved out to in, corner | 26% of 27 (too few) | 33% of 9 (too few) | 0% of 8 (too few) | 0% of 3 (too few) |  |  |
| moved in to out, above | 31% of 2,598 | 36% of 2,735 | 34% of 2,410 | 35% of 2,709 | 29% of 3,918 | 48% of 151 |
| moved in to out, inside |  |  | 49% of 81 (too few) |  | 47% of 670 |  |
| moved in to out, corner |  |  |  |  | 0% of 8 (too few) |  |

No side fails in any season. On the wrong side of 50%, but within noise: 2026 moved out to in, away (49.9% of 525).

**The same test as a point test.** The review that set this test wrote it without an interval: at least half, at most half. Read that way 2026 moved out to in, away, fails (262 of 525 takes called strikes). So the box as fitted passes only on the interval reading, and that reading is what lets hitters be priced under this box. The review's remedy is that a season that fails keeps the recorded flag. Read narrowly, the failing side's edges go back on the flag, in the full fit and in both folds (2026: the away edge for right-handed batters, 0.843 ft back to 0.83). That leaves no side on the wrong side of 50%, changes 1,057 pitches in 2026, puts the chase rate on the called box at 30.48% in 2026 against 30.43%, and gains 71 held-out calls over the flag in 2026 against 70. Read widely, the whole season keeps the flag and its box is Statcast's. Either way there is a box that passes the point test, so hitters are priced under either reading of the test. The tables here are for the box as fitted; what the other two do to hitters is in the section on them.

**By count.** The box is pooled over counts, and the zone that is called is not: it is smaller with two strikes. Called strikes among the held-out takes the box moves into the zone:

| moved out to in | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| first pitch | 65% | 62% | 63% | 65% | 60% | 60% |
| hitter ahead | 67% | 66% | 64% | 64% | 58% | 60% |
| even | 52% | 51% | 45% | 50% | 46% | 45% |
| two strikes | 48% | 44% | 45% | 41% | 42% | 31% |

With two strikes they are strikes 31 to 48% of the time, under half in every season and clearly so in 5 of 6. Under the called box a two-strike swing at one of these pitches stops being a chase, though the pitch is more often a ball. The cards lead with the two-strike plan, so nothing built on this box should reach a card without a zone that knows the count.

## The league on each ruler

| chase rate, % | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2025 to 2026 |
|---|---|---|---|---|---|---|---|
| recorded zone (the definition) | 27.77 | 29.28 | 28.72 | 28.62 | 28.26 | 30.52 | +2.26 |
| called box | 27.78 | 28.96 | 28.62 | 28.30 | 28.89 | 30.43 | +1.54 |
| called box without the height slope | 27.34 | 29.04 | 28.78 | 28.35 | 28.87 | 30.48 | +1.61 |
| the design's first box | 26.84 | 28.15 | 27.94 | 27.79 | 28.31 | 29.50 | +1.19 |
| two-dimensional model of the call, out of fold | 27.31 | 28.59 | 28.31 | 28.12 | 28.67 | 30.20 | +1.54 |
| recorded, 2026 against each hitter's 2025 box | 27.77 | 29.28 | 28.72 | 28.62 | 28.26 | 28.96 | +0.70 |

| far-off chase rate (more than 0.35 ft out), % | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2025 to 2026 |
|---|---|---|---|---|---|---|---|
| recorded zone (the definition) | 18.44 | 19.88 | 19.67 | 19.44 | 19.28 | 21.79 | +2.51 |
| called box | 16.41 | 17.41 | 17.32 | 16.95 | 17.49 | 19.04 | +1.56 |
| called box without the height slope | 16.05 | 17.50 | 17.47 | 17.02 | 17.50 | 19.07 | +1.57 |
| the design's first box | 15.81 | 16.90 | 16.93 | 16.69 | 17.26 | 18.28 | +1.02 |
| recorded, 2026 against each hitter's 2025 box | 18.44 | 19.88 | 19.67 | 19.44 | 19.28 | 20.31 | +1.02 |

- On the called box the 2026 step is 1.54 points, not 2.26. It gets there by raising 2025 (28.26 to 28.89: umpires called a lower top than the flag's that season) and leaving 2026 where the flag has it (30.43 against 30.52).
- The called box is not a fixed ruler. It follows the umpires, so its 2024-2025 change is +0.59 where the recorded zone's is -0.36, with no change in what hitters swung at.
- How the edges are fitted decides which season moves. Across the four readings of the calls the 2026 step runs from 1.19 to 1.61. The design's first box got its 1.19 by pulling 2026 down a point (29.50); the box that passes its tests does not.
- Only the last row holds the ruler still: 2026's pitches against each hitter's own 2025 box. On it the rise is 0.70 points. That ruler cannot be carried forward: a hitter who arrives after 2025 has no stance box.
- The far-off rate sits 1.8 to 2.7 points lower on the called box in every season, 2026 included, where the two boxes are nearly the same. That is where the distance starts, not the zone. Step 02 measures up from the recorded top and down from the recorded bottom with no ball radius, so a pitch just over the flag's top is already 1.45 in out. The called box measures from the edge a pitch has to cross. Read the far-off rows along a row, not down a column.

## How much of the 2026 rise is the box

The league's chase rate went from 28.26% to 30.52%, a rise of 2.26 points. How much of that is the box depends on whose pitches the box is moved on.

| pitches | box | chase rate, % | the box's part of the rise | what is left |
|---|---|---|---|---|
| 2025 | recorded (stance) | 28.26 |  |  |
| 2025 | each hitter's own 2026 ABS box | 30.30 | 2.04 | 0.22 |
| 2025 | recorded box moved by the league's mean shift | 30.39 | 2.13 | 0.14 |
| 2026 | recorded (ABS) | 30.52 |  |  |
| 2026 | each hitter's own 2025 box | 28.96 | 1.57 | 0.70 |
| 2026 | recorded box moved by the league's mean shift | 28.80 | 1.72 | 0.54 |

Both directions are right, and they answer different questions. The two boxes differ by a strip of pitches, most of it at the top: the recorded top came down 2.6 inches and the bottom moved 0.2. Put the 2026 box on 2025's pitches and 32,124 pitches change sides, swung at 55.9% of the time. Put the 2025 box on 2026's pitches and 28,758 change sides, swung at 54.8%. Hitters swung less at that strip once it was outside the box, and that change in behaviour lands in the box's part on 2025's pitches and in what is left on 2026's. So the box is 1.6 to 2.0 of the 2.26 points, and what hitters and pitchers did differently is 0.2 to 0.7.

The three earlier figures, on this project's pitches:

- **"About 2.1 of the 2.6-point rise"** (the README, and the step 19 docstring until this change; `results/xchase/evaluation/2026-10-23/abs_zone_findings.md` has the 2.1 beside the right rates, 28.3% to 30.5%, and no 2.6). The 2.1 is the box's part on 2025's pitches, and it reproduces: 2.04 here (2.02 among the 533 hitters who batted in both seasons). The 2.6 was the ABS study's total, not this project's. Here the rise is 2.26, and 2.43 among hitters in both seasons.
- **"1.6 of 2.26"** (the design's alternative C). The box's part on 2026's pitches: 1.57 here.
- **"1.76"** (one league shift of the recorded box). 1.72 here on 2026's pitches, 2.13 on 2025's.

The README, `abs_zone_findings.md`, the step 19 docstring until this change and a comment in step 04 (left as it is: step 04 was not edited here, and editing it changes its run fingerprint) say umpires kept calling the taller zone. That is half right. Measured from the recorded top, the called top is 1.50 in up in 2026 against 0.25 to 0.76 before, which reads as a taller zone. But a ball radius above the recorded top is the rule's own edge and Statcast's flag. In 2026 the calls sit on it; before 2026 they sat under it. So the zone as called did shrink, by about 1.6 inches by this fit and 1.0 by the design's first, where the recorded one shrank by 2.86.

The far-off chase rate rose 2.51 points (19.28% to 21.79%), of which the box is 1.5 to 2.0. One thing is not part of the story: before 2026 the recorded box was set pitch by pitch and scattered round each hitter's own. Holding every hitter's 2025 box at its median moves the 2025 chase rate by +0.06.

## Hitters under the called box

The box passes both tests in every season, so every season was priced under it with `college_method.price()` (the importable copy of step 04, which reproduces the committed leaderboard) and each of the headline's qualified hitters compared with his headline number. The called number is shrunk among the same hitters, on the called run's own league scale.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| hitters | 251 | 267 | 280 | 269 | 266 | 261 |
| SD of the move, xChase+ points | 3.4 | 2.7 | 2.8 | 2.8 | 2.6 | 1.1 |
| largest move | 11.6 | 11.2 | 7.1 | 8.4 | 9.1 | 3.5 |
| hitters moving 5 or more points | 32 | 15 | 27 | 28 | 18 | 0 |
| Spearman r with the headline | 0.974 | 0.988 | 0.989 | 0.985 | 0.989 | 0.997 |
| largest rank move | 75 | 50 | 35 | 49 | 40 | 22 |
| still qualify at 600 out-of-zone pitches | 248 | 264 | 278 | 263 | 265 | 260 |
| SD of the move with the zone unchanged (the flag as a box) | 1.0 | 0.9 | 0.9 | 0.8 | 0.7 | 0.6 |
| ... largest | 3.1 | 2.9 | 2.2 | 3.0 | 2.1 | 1.8 |
| SD of the rest of the move (called box minus the flag as a box) | 3.3 | 2.6 | 2.7 | 2.8 | 2.6 | 1.0 |
| ... largest | 10.8 | 10.5 | 7.4 | 8.6 | 9.4 | 3.3 |

The last four rows split the move. The called box changes two things at once: which pitches are outside the zone, and where distance starts (step 02 measures up from the recorded top and down from the recorded bottom with no ball radius; the called box measures from the edge a pitch has to cross). Statcast's flag written as a box moves no pitch across the zone and changes only the second. Priced that way hitters move by an SD of 0.7 to 1.0 points in 2021-2025 and 0.6 in 2026. The rest of the move is where the box's edges sit: the pitches they move across the zone, and the distance of every pitch beyond a moved edge. It has an SD of 2.6 to 3.3 and 1.0. So before 2026 most of the move is the edges, and in 2026, where the two boxes are nearly the same, the edges are still the larger part. The two parts are not independent, so their SDs do not add.

Is it a better measure or only a different one? Called box minus recorded zone, the same hitters both ways, 95% intervals from 1,000 resamples of hitters:

|  | recorded zone | called box | difference | 95% interval | reading |
|---|---|---|---|---|---|
| year-to-year r (unshrunk, five pairs) | 0.726 | 0.735 | +0.009 | -0.0005 to +0.020 | nothing shown |
| year-to-year r of the part chase rate does not explain | 0.495 | 0.493 | -0.002 | -0.026 to +0.022 | nothing shown |
| season 1 predicting season 2 on the recorded zone | 0.726 | 0.728 | +0.002 | -0.005 to +0.009 | nothing shown |
| r with xwOBA, same season | 0.330 | 0.326 | -0.004 | -0.011 to +0.003 | nothing shown |
| r with next season's xwOBA | 0.215 | 0.214 | -0.001 | -0.011 to +0.009 | nothing shown |

Repeatability comes closest: +0.009, higher in 4 of 5 pairs, with an interval that reaches zero (-0.0005 to +0.020). The difference is at or below zero in 3.0% of the 1,000 resamples, and 2.5% is the line. From 7 other seeds the lower end runs from -0.0011 to +0.0000, so which side of zero it falls is within what the resampling can resolve. The number may repeat a little better under the called box; that is not shown.

The verdict does not rest on that sign. The rule counts a gain in repeatability only with a gain in the two rows under it, and neither shows one (-0.002, interval -0.026 to +0.022; +0.002, interval -0.005 to +0.009). A zone that leans further on chase rate repeats better without measuring anything better.

The offense rows leave out plate appearances that end on a ball in play that is a chase under either zone, so both sides are scored on the same plate appearances. With each zone's own exclusion the recorded side is step 09's (0.325 on average) and the called box's is 0.323.

**KEEP BESIDE** (league tables and the per-hitter comparison), by the rule:

- no gain shown: repeatability +0.009 (-0.0005 to +0.020)
- no gain shown: what it adds -0.002 (-0.026 to +0.022)
- no gain shown: across definitions +0.002 (-0.005 to +0.009)
- step 20 has not scored the frozen 2026 predictions on 2027

The pricing under the box holds its invariants (5 of 5: runs saved sum to zero in every season, the league averages 100, a take costs nothing, out of the zone means distance above zero, no called-strike curve rises).

What "borderline" (within 0.15 ft of the zone) means on each side, as the called-strike rate of the takes there, %:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| recorded zone: above | 29 | 29 | 31 | 29 | 21 | 45 |
| called box: above | 34 | 32 | 30 | 32 | 28 | 29 |
| recorded zone: below | 20 | 21 | 17 | 18 | 16 | 36 |
| called box: below | 17 | 18 | 16 | 15 | 13 | 23 |
| recorded zone: away | 53 | 48 | 44 | 46 | 35 | 27 |
| called box: away | 32 | 31 | 27 | 28 | 30 | 25 |
| recorded zone: inside | 34 | 33 | 29 | 30 | 24 | 19 |
| called box: inside | 29 | 28 | 30 | 24 | 28 | 19 |
| share of chase cost in the borderline bucket, recorded zone | 8 | 8 | 10 | 10 | 12 | 13 |
| share of chase cost in the borderline bucket, called box | 22 | 22 | 22 | 23 | 23 | 24 |

On the recorded zone a borderline take off the outside edge was a called strike 53% of the time in 2021 and 27% in 2026. On the called box it is 25 to 32% throughout. That is what the box is good for: the same words mean the same pitch from season to season.

Two cautions on the per-hitter table. The borderline bucket holds 22 to 24% of chase cost on the called box against 8 to 13% on the recorded zone, and that is the distance again: measured from the edge a pitch has to cross, more chases are within 0.15 ft. And the move is partly that too. In 2026 the box moves 0.7% of out-of-zone pitches across the flag and hitters still move by an SD of 1.1 points, of which 0.6 is there with the zone unchanged (the split above).

**Under the point reading of the flipped-take test.** With the failing side's edges back on the flag (above), the seasons that reading touches were priced again, each alone, beside the box as fitted priced the same way:

- 2026: hitters differ from their numbers under the box as fitted by an SD of 0.49 xChase+ points (largest 2.3, r 0.9996; right-handed hitters 0.68, left-handed hitters 0.05, switch hitters 0.46), and the move from the headline has an SD of 1.00 against 1.11. Priced alone, the box as fitted gives the six-season run's numbers (largest difference 0.0000).

That is a large move for a small change: no edge went back by more than 0.16 of an inch, and a hitter moves by up to 2.3 points. Every pitch beyond a moved edge is measured from it, so the hitters that edge applies to are priced again on every pitch on that side, and the others hardly move. The per-hitter number under a called box is sensitive to where each edge is put, which is one more reason to keep it beside the headline and not in it.

The five differences, called box minus recorded zone, with those seasons on each box. The whole season on the flag is the flag written as a box, priced for the split above. There are no intervals here: the rule reads the box as fitted.

|  | box as fitted | failing side's edges on the flag | whole season on the flag |
|---|---|---|---|
| year-to-year r (unshrunk, five pairs) | +0.009 | +0.009 | +0.008 |
| year-to-year r of the part chase rate does not explain | -0.002 | -0.002 | -0.003 |
| season 1 predicting season 2 on the recorded zone | +0.002 | +0.002 | +0.002 |
| r with xwOBA, same season | -0.004 | -0.004 | -0.003 |
| r with next season's xwOBA | -0.001 | -0.001 | -0.001 |

The largest change is 0.0015, against intervals at least 0.014 wide. With every interval moved by the change in its estimate, the rule gives KEEP BESIDE under each reading, so the verdict does not hang on how the flipped-take test is read.

## The rule, and when it was set

The tests of the box and the rule for the verdict are in the two scripts' docstrings. They were written on 2026-12-05 with the 2021-2026 data already in hand, after the design had fitted and priced a first box (the middle-band one) and a review had shown it fails its own definition. So the rule is not blind to these seasons. What it fixes is the reading of the numbers above: it was committed before the refitted box was scored on held-out games and before any hitter was priced under it. One change was made after that first commit and before any real season was scored: the flipped-take test first compared a point estimate with 50%, which failed a correctly fitted box on the synthetic season of the unit tests (53.9% of 102 takes just inside an edge that sits on 50%), and it now fails a side only when the whole 95% interval is on the wrong side. That is softer than the review's wording, and the point reading is reported beside it above. A second change was made before any hitter's result under the box was seen. The first pricing run stopped at its own check, because its year-to-year r was on shrunk values and steps 06 and 09 report unshrunk ones. The three year-to-year comparisons were moved to unshrunk values to match, and the recorded side now reproduces those steps.

The verdict's comparisons are 95% intervals from a bootstrap over hitters. A gain in year-to-year repeatability counts only with a gain in the part chase rate does not explain and in predicting the recorded zone's own next season, because xChase+ is mostly chase rate and a zone that leans further on chase rate repeats better without measuring anything better. ADOPT also needs step 20 to have scored the frozen 2026 predictions on 2027 under the recorded zone, which cannot be true yet.

## What this does not do

- It does not change the definition of a chase, any leaderboard, any card, or the frozen 2026 predictions, which were made and will be scored on the recorded zone.
- Steps 14 and 16 were not run under the called box (no `--zone` option was added to them), so there is no take-advice or leak-fix payoff on it.
- The cards' leaks were not rebuilt under the called box, and how many of the frozen 2026 cells would still be a hitter's cells under it was not counted. The design measured both on its first box only (about one first leak in five changed). Nothing here reaches a card or the frozen file, so neither was re-measured for the box that passes.
- Chase+ (actual outcomes) was not priced under the called box, only xChase+.
- Whether Statcast's 2026 `description` is the call after a challenge was not checked. If it is, part of the 2026 agreement between the calls and the flag is the ABS box by rule.
- The called box needs a season of calls. At a college season's size (about 9,000 takes) the design put its edges within about 0.3 in; the height slope cannot be fitted there.

## Files

- `called_zone_edges.csv`: the box, the takes each edge was placed on, agreement in sample and on held-out games, the odd-game and even-game edges, whether the season passes, the point reading of the flipped-take test, and the called-strike rate just inside and just outside each edge of the flag.
- `zone_flips_by_season.csv`: the pitches the box moves across the flag, by side of the zone and by count group.
- `league_trend_by_zone.csv`: the league's rates on every ruler, every season.
- `chase_rate_rise_2026.csv`: the rise taken apart, for every hitter and for hitters in both seasons.
- `zone_definition_comparison.csv`: one row per headline hitter-season, his xChase+ on the recorded zone, on the called box, and with the flag written as a box.
- `zone_definition_summary.csv`: how far hitters move and how that splits, the five comparisons with their intervals, the point reading, the invariants, the verdict.
