# Survivorship: who drops out between seasons, and what the tests say with them back

From `scripts/24_check_survivorship.py`, seasons 2021-2026 (5 back-to-back pairs). A diagnostic beside the survivor numbers, which stay the headline. Every year-to-year test in the README pairs hitters qualified in both seasons. This rebuilds every hitter-season from the priced pitches (step 04's arithmetic, matching both leaderboards to 1e-9), first reproduces each committed survivor number or stops, and then reruns each test with the second season open to hitters who did not qualify. Every number here is in `survivorship.csv`; each first-season qualifier and where he went is in `survivorship_pairs.csv`.

## The finding

392 of 1,333 first-season qualifiers (29%) do not qualify the next season. 344 of them (88%) batted again. They were 0.31 SD lower in unshrunk xChase+ and 0.71 SD lower in xwOBA to begin with, and in the season they lost the job the xChase+ of those who still batted (332 of the 392 had 20 or more PA) fell a further 5.5 ± 1.4 points against the stayers'. So the pairs do leave out hitters who chased more and lost playing time. Putting back the ones with 100 PA the next season (241 hitters a pair instead of 188) moves the repeat correlations by at most 0.014. Step 14's xwOBA gain per 10-point cut goes from +20.8 to +23.1 points (a difference of +2.3 ± 1.7) and step 16's offense payoff from +1.45 to +1.70 runs (+0.26 ± 0.29). At the reported floor of 100 PA no governed number moves by more than the rule allows. That reading depends on the floor: at the other floors 1 to 3 of the 13 would move. The survivor numbers stay the headline, for the reasons in the last section.

## Who drops, and where they go

| Pair | First-season qualifiers | Qualify next | Drop | 200+ PA, not qualified | 100-199 PA | 1-99 PA | No PA |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2021-2022 | 251 | 181 | 70 (28%) | 30 | 17 | 14 | 9 |
| 2022-2023 | 267 | 191 | 76 (28%) | 25 | 26 | 13 | 12 |
| 2023-2024 | 280 | 192 | 88 (31%) | 41 | 22 | 16 | 9 |
| 2024-2025 | 269 | 189 | 80 (30%) | 31 | 23 | 17 | 9 |
| 2025-2026 | 266 | 188 | 78 (29%) | 32 | 23 | 14 | 9 |
| All | 1,333 | 941 | 392 (29%) | 159 | 111 | 74 | 48 |

Share of first-season qualifiers outside the sample at each second-season floor (PA and twice that in off-zone pitches): 200 PA 18.5%, 150 PA 13.7%, 100 PA 9.7%, 50 PA 6.2%, 20 PA 4.7%. At the reported floor of 100 PA, 9% had fewer plate appearances than that and 10% are outside the sample once the pitch floor is applied too. They cannot be checked.

## How the leavers differed in the first season

| First-season number | Stayers (941) | Leavers (392) | Leavers minus stayers | In within-season SD |
|---|---:|---:|---:|---:|
| xChase+ (shrunk) | 104.1 | 98.6 | -5.5 ± 1.2 | -0.30 |
| xChase+ (unshrunk) | 103.7 | 96.7 | -7.0 ± 1.5 | -0.31 |
| Chase rate, % | 28.3 | 29.1 | +0.8 ± 0.4 | +0.13 |
| Far-off chase rate, % | 19.1 | 19.8 | +0.8 ± 0.4 |  |
| xwOBA | 0.332 | 0.308 | -0.024 ± 0.002 | -0.71 |
| Plate appearances | 532.8 | 431.4 | -101.4 ± 6.5 | -0.88 |
| K% | 21.3 | 23.2 | +1.9 ± 0.4 |  |
| BB% | 8.5 | 7.8 | -0.7 ± 0.2 |  |

Standard errors clustered by hitter (the 1,333 first seasons are 513 hitters). Share who drop, by first-season quintile within the season (lowest first): xChase+ 37%, 35%, 30%, 24%, 21%; chase rate 27%, 25%, 30%, 29%, 36%; xwOBA 52%, 41%, 26%, 18%, 9%; plate appearances 55%, 41%, 30%, 15%, 5%.

## What happened in the season they lost the job

| Next season | Hitters | xChase+ (unshrunk) | Chase rate, points | Far-off chase rate, points | xwOBA, points |
|---|---:|---:|---:|---:|---:|
| qualified | 941 | -0.6 ± 0.4 | +0.6 ± 0.1 | +0.7 ± 0.1 | -5 ± 1 |
| 200+ PA, not qualified | 159 | -5.5 ± 1.5 | +1.3 ± 0.3 | +1.3 ± 0.3 | -17 ± 2 |
| 100-199 PA | 111 | -8.6 ± 1.8 | +1.2 ± 0.4 | +1.0 ± 0.4 | -25 ± 4 |
| 20-99 PA | 62 | -3.0 ± 4.0 | -0.1 ± 0.7 | +0.4 ± 0.7 | -25 ± 7 |
| all leavers with 20+ PA | 332 | -6.1 ± 1.2 | +1.0 ± 0.2 | +1.0 ± 0.3 | -21 ± 2 |

Second season minus first, for every first-season qualifier with 20 or more PA the next season: 332 of the 392 leavers, so the 60 with fewer or none are not in this table. Standard errors clustered by hitter. A group that starts below average should drift up by regression to the mean; the leavers went down. Their xChase+ fell 5.5 ± 1.4 points more than the stayers' and their xwOBA 16 ± 2 points more. Weighted by plate appearances, the leavers went from 96.4 to 91.2 and the stayers from 104.4 to 103.9. The hitters whose next season ended at 100-199 PA lost 25 points of xwOBA and 8.6 of xChase+: those seasons were cut short after a bad stretch, which is why the wider samples below are not an unselected truth either.

## Who qualifies again (logit)

| Predictors | xChase+ | Chase rate | PA | xwOBA | Qualified the season before | AUC |
|---|---:|---:|---:|---:|---:|---:|
| xChase+ alone | +0.32 ± 0.07 |  |  |  |  | 0.59 |
| chase rate alone |  | -0.13 ± 0.07 |  |  |  | 0.54 |
| xwOBA alone |  |  |  | +0.91 ± 0.09 |  | 0.72 |
| xChase+, PA, xwOBA | +0.04 ± 0.07 |  | +0.87 ± 0.08 | +0.60 ± 0.09 |  | 0.79 |
| chase rate, PA, xwOBA |  | +0.02 ± 0.07 | +0.87 ± 0.08 | +0.62 ± 0.09 |  | 0.79 |
| everything | +0.14 ± 0.12 | +0.12 ± 0.11 | +0.86 ± 0.08 | +0.60 ± 0.09 | -0.03 ± 0.15 | 0.79 |

Coefficients per within-season SD, season dummies in every model, standard errors clustered by hitter. Two questions, two answers. Does a low xChase+ go with losing the job? Yes: +0.32 ± 0.07 on its own (chase rate -0.13 ± 0.07). Does xChase+ say anything about who drops that playing time and xwOBA do not already say? No: +0.04 ± 0.07 with both in the model (chase rate +0.02 ± 0.07). The second answer over-controls if read as "chasing does not cost jobs": xwOBA is downstream of swing decisions, so holding it fixed removes the path the question is about.

## Does it repeat, with the leavers back?

| Measure | Second season | Hitters / pair | r | r, weighted by second-season pitches | r true | Reliability, first season | Reliability, second season |
|---|---:|---:|---:|---:|---:|---:|---:|
| xChase+ | qualified both | 188 | 0.726 | 0.732 | 0.90 | 0.81 | 0.80 |
|  | 200+ PA | 217 | 0.714 | 0.725 | 0.90 | 0.80 | 0.78 |
|  | 150+ PA | 230 | 0.717 | 0.727 | 0.91 | 0.80 | 0.78 |
|  | 100+ PA | 241 | 0.717 | 0.727 | 0.91 | 0.80 | 0.77 |
|  | 50+ PA | 250 | 0.704 | 0.724 | 0.91 | 0.80 | 0.76 |
|  | 20+ PA | 254 | 0.700 | 0.724 | 0.91 | 0.80 | 0.73 |
| Chase rate | qualified both | 188 | 0.847 | 0.847 | 0.90 | 0.94 | 0.94 |
|  | 200+ PA | 217 | 0.844 | 0.846 | 0.90 | 0.94 | 0.93 |
|  | 150+ PA | 230 | 0.844 | 0.846 | 0.90 | 0.94 | 0.93 |
|  | 100+ PA | 241 | 0.842 | 0.845 | 0.90 | 0.94 | 0.92 |
|  | 50+ PA | 250 | 0.838 | 0.844 | 0.90 | 0.94 | 0.91 |
|  | 20+ PA | 254 | 0.833 | 0.844 | 0.91 | 0.94 | 0.90 |
| xChase+ beyond chase rate | qualified both | 188 | 0.495 | 0.504 | 0.92 | 0.52 | 0.57 |
|  | 200+ PA | 217 | 0.481 | 0.496 | 0.92 | 0.52 | 0.54 |
|  | 150+ PA | 230 | 0.495 | 0.501 | 0.96 | 0.52 | 0.52 |
|  | 100+ PA | 241 | 0.495 | 0.501 | 0.94 | 0.53 | 0.53 |
|  | 50+ PA | 250 | 0.481 | 0.499 | 0.93 | 0.53 | 0.51 |
|  | 20+ PA | 254 | 0.482 | 0.499 | 0.95 | 0.53 | 0.49 |
| Chase+ | qualified both | 188 | 0.652 | 0.657 | 0.92 | 0.71 | 0.71 |
|  | 200+ PA | 217 | 0.632 | 0.647 | 0.91 | 0.70 | 0.68 |
|  | 150+ PA | 230 | 0.634 | 0.648 | 0.93 | 0.70 | 0.67 |
|  | 100+ PA | 241 | 0.638 | 0.649 | 0.93 | 0.70 | 0.67 |
|  | 50+ PA | 250 | 0.630 | 0.647 | 0.93 | 0.70 | 0.65 |
|  | 20+ PA | 254 | 0.619 | 0.646 | 0.92 | 0.70 | 0.64 |
| Luck | qualified both | 188 | 0.029 | 0.030 | not defined | 0.06 | 0.08 |
|  | 200+ PA | 217 | 0.027 | 0.030 | not defined | 0.07 | 0.08 |
|  | 150+ PA | 230 | 0.049 | 0.039 | not defined | 0.08 | 0.06 |
|  | 100+ PA | 241 | 0.035 | 0.034 | not defined | 0.07 | 0.08 |
|  | 50+ PA | 250 | 0.031 | 0.034 | not defined | 0.08 | 0.06 |
|  | 20+ PA | 254 | 0.027 | 0.033 | not defined | 0.08 | 0.09 |

First season qualified, second season at the floor shown, unshrunk values, mean over the 5 pairs. "r true" takes each season's sampling noise out of its spread (the covariance needs no correction: two seasons' noise is independent). Lower floors add noisier seasons, so raw r falls for a reason that is not selection; r true and the weighted r are the ones that compare across floors. Change from the survivor sample to the 100 PA floor (hitter bootstrap, 500 draws):

| Measure | Change in r | Change in r true |
|---|---:|---:|
| xChase+ | -0.009 ± 0.008 | +0.010 ± 0.009 |
| Chase rate | -0.006 ± 0.005 | +0.003 ± 0.005 |
| xChase+ beyond chase rate | +0.000 ± 0.016 | +0.027 ± 0.034 |
| Chase+ | -0.014 ± 0.012 | +0.007 ± 0.017 |

One season measures chase rate with reliability 0.94, xChase+ 0.80, the part pricing adds 0.54, Chase+ 0.70 and luck 0.08 (over every qualified hitter-season). With that noise taken out the first three repeat at 0.90 to 0.91 (chase rate), 0.90 to 0.91 (xChase+), 0.92 to 0.96 (the part pricing adds) across the floors in the table, so the gap between 0.85, 0.73 and 0.49 is how well one season measures each, not how long each lasts. Two cautions. It is the persistence of whatever the number measures, which includes the pitches a hitter keeps being shown, not only his own habit. And for the part beyond chase rate the bootstrap interval in the survivor sample is 0.84 to 1.03, so its second decimal is not known. Weighting the survivors by 1 / their fitted chance of qualifying gives 0.717 for xChase+, but that weight only knows the first season and the selection is on the second.

## Does taking more pay (step 14), with the leavers back?

| Per 10-point cut in far-off chase rate | qualified both (941) | 200+ PA (1,087) | 150+ PA (1,150) | 100+ PA (1,204) | 50+ PA (1,250) | 20+ PA (1,271) | 100+ PA minus survivors |
|---|---:|---:|---:|---:|---:|---:|---:|
| xwOBA | +20.8 ± 2.6 | +22.7 ± 2.3 | +22.6 ± 2.2 | +23.1 ± 2.2 | +22.3 ± 2.2 | +21.9 ± 2.5 | +2.3 ± 1.7 |
| Strikeout rate | -1.51 ± 0.33 | -1.40 ± 0.31 | -1.51 ± 0.31 | -1.56 ± 0.30 | -1.55 ± 0.29 | -1.61 ± 0.31 | -0.05 ± 0.23 |
| Swings at strikes | -2.69 ± 0.35 | -2.58 ± 0.32 | -2.47 ± 0.31 | -2.35 ± 0.30 | -2.24 ± 0.28 | -2.07 ± 0.28 | +0.34 ± 0.21 |
| Walk rate (accounting) | +3.06 ± 0.18 | +2.98 ± 0.16 | +2.85 ± 0.16 | +2.87 ± 0.15 | +2.85 ± 0.15 | +2.84 ± 0.16 | -0.19 ± 0.10 |

xwOBA in points (x1000), the rest in percentage points; step 14's design, standard errors clustered by hitter; the last column's ± is the hitter bootstrap of the difference. The leavers alone (263 pairs at the 100 PA floor) give +22.8 ± 4.0, the same slope as the stayers within sampling error, so the wider number is not a different relationship among leavers. Inverse-probability weights on the survivors give +18.9 ± 2.6: they move the slope the other way, because they only know the first season. The cost in swings at strikes is the number here that depends most on the floor: the difference from the survivor slope is +0.11 ± 0.15 at 200+ PA (0.73 SE), +0.22 ± 0.17 at 150+ PA (1.32 SE), +0.34 ± 0.21 at 100+ PA (1.65 SE), +0.42 ± 0.21 at 100+ PA, no pitch floor (1.999 SE), +0.45 ± 0.22 at 50+ PA (2.04 SE), +0.62 ± 0.24 at 20+ PA (2.60 SE). The rule's line is 2.

## Does fixing a leak pay (step 16), with the leavers back?

| Season pairs, per 10-point cut beyond expected | qualified both | 200+ PA | 150+ PA | 100+ PA | 50+ PA | 20+ PA | 100+ PA minus survivors |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pairs / hitters | 756 / 333 | 879 / 388 | 926 / 408 | 967 / 425 | 991 / 437 | 997 / 439 |  |
| Carried-over line (not governed: frozen) | -3.8 + 0.71x | -3.8 + 0.73x | -4.2 + 0.75x | -4.4 + 0.76x | -4.6 + 0.77x | -4.7 + 0.77x | +0.048 ± 0.023 in the slope |
| Offense runs / 600 PA (xwOBA) | +1.45 ± 0.47 | +1.73 ± 0.46 | +1.77 ± 0.45 | +1.70 ± 0.44 | +1.55 ± 0.45 | +1.49 ± 0.45 | +0.26 ± 0.29 |
| Offense runs / 600 PA (xwOBA), weighted by pitches | +1.62 ± 0.57 | +1.69 ± 0.54 | +1.75 ± 0.53 | +1.70 ± 0.51 | +1.65 ± 0.51 | +1.63 ± 0.51 |  |
| Offense runs / 600 PA (wOBA) | +0.86 ± 0.56 | +1.08 ± 0.55 | +1.10 ± 0.55 | +0.98 ± 0.55 | +0.60 ± 0.58 | +0.54 ± 0.59 | +0.12 ± 0.40 |
| Offense runs / 600 PA (wOBA), weighted by pitches | +0.95 ± 0.68 | +0.98 ± 0.66 | +0.98 ± 0.65 | +0.93 ± 0.64 | +0.85 ± 0.64 | +0.83 ± 0.64 |  |
| Strikeout rate, points | -0.09 ± 0.13 | -0.15 ± 0.13 | -0.13 ± 0.13 | -0.17 ± 0.13 | -0.20 ± 0.14 | -0.18 ± 0.14 |  |
| Strikeout rate, points, weighted by pitches | +0.01 ± 0.16 | +0.01 ± 0.15 | +0.00 ± 0.15 | +0.00 ± 0.14 | -0.03 ± 0.14 | -0.02 ± 0.15 |  |
| Swings at strikes, points | -0.53 ± 0.14 | -0.55 ± 0.13 | -0.52 ± 0.12 | -0.50 ± 0.12 | -0.52 ± 0.11 | -0.50 ± 0.11 |  |
| Swings at strikes, points, weighted by pitches | -0.82 ± 0.17 | -0.81 ± 0.16 | -0.79 ± 0.15 | -0.77 ± 0.15 | -0.78 ± 0.15 | -0.77 ± 0.15 |  |
| Offense runs per run of leak choices recovered | +0.75 ± 0.31 | +0.98 ± 0.30 | +0.95 ± 0.29 | +0.87 ± 0.29 | +0.91 ± 0.27 | +0.90 ± 0.28 | +0.13 ± 0.21 |
| Chased more than expected vs as expected, runs | -3.01 ± 1.10 | -3.12 ± 1.10 | -3.01 ± 1.06 | -3.14 ± 1.07 | -2.81 ± 1.07 | -2.82 ± 1.09 | -0.14 ± 0.80 |
| Cut more than expected vs as expected, runs | +0.23 ± 1.21 | +0.71 ± 1.18 | +0.90 ± 1.16 | +0.61 ± 1.17 | -0.22 ± 1.21 | -0.49 ± 1.22 | +0.39 ± 0.89 |

First season qualified and its leaks found as always; the second season kept for any hitter with 20+ PA and 10+ pitches in those cells (step 16 writes them to `coaching/leak_backtest_pairs_all.csv`). The line is refit on each sample for this table only: the frozen line and each card's target are the survivor line and are never refit. That survivor line, scored on the 241 leavers it never saw, misses by +0.1 ± 0.7 points (211 with 100+ PA: +0.5 ± 0.7; standard errors clustered by hitter), so the line's level holds for them. Their calibration slope is 1.36 against 1.00 for the stayers by construction: leavers with big leaks keep more of them. Their offense fell 10.6 runs per 600 PA, and the stayers' fell 1.7.

The 100 PA column hangs on a few pairs. With the floor in plate appearances alone, without the off-zone pitch floor beside it (972 pairs instead of 967), the xwOBA payoff is +1.77 ± 0.43 and the wOBA payoff +0.81 ± 0.55, against +0.98 ± 0.55 in the table and +0.86 ± 0.56 for the survivors. So the payoffs with the leavers back read as no smaller than the survivors', within sampling error, and not as larger. Across the floors the wOBA payoff runs from +0.54 to +1.10 and the xwOBA payoff from +1.49 to +1.77, around survivor values of +0.86 and +1.45.

## Next season's xwOBA (step 09), with the leavers back?

| Second season | Pairs | r(xChase+, next xwOBA) | xwOBA points per 10 of xChase+, beyond xwOBA and chase rate | Weighted by next-season PA |
|---|---:|---:|---:|---:|
| qualified both | 941 | 0.215 | -1.0 ± 0.8 | -1.2 ± 0.8 |
| 200+ PA | 1,087 | 0.223 | -1.3 ± 0.7 | -1.3 ± 0.8 |
| 150+ PA | 1,150 | 0.225 | -1.2 ± 0.7 | -1.3 ± 0.7 |
| 100+ PA | 1,204 | 0.233 | -0.9 ± 0.8 | -1.2 ± 0.7 |
| 50+ PA | 1,250 | 0.241 | -0.6 ± 0.8 | -1.1 ± 0.7 |
| 20+ PA | 1,271 | 0.251 | -0.4 ± 0.8 | -1.1 ± 0.7 |

Standard errors clustered by hitter (step 09's own file reports a classical t). Once this season's xwOBA and chase rate are known, xChase+ adds nothing about next season's xwOBA at any floor. Lee trimming bounds for the top against the bottom third of first-season xChase+ (the first-season xwOBA gap is 25.6 points):

| Observed if | Top third observed | Bottom third observed | Next-season gap, points | Bounds |
|---|---:|---:|---:|---:|
| qualified both | 78% | 63% | +15.4 | [+2.5, +25.7] |
| 100+ PA | 93% | 87% | +18.5 | [+12.1, +23.2] |
| 20+ PA | 96% | 94% | +21.5 | [+19.9, +22.5] |

The bounds are 23 points wide at qualified both, 11 points wide at 100+ PA, 3 points wide at 20+ PA: lowering the floor is what narrows them.

## The rule for which number is quoted

The rule and its list are in `scripts/survivorship.py` (`GOVERNED`, `NOT_GOVERNED`). A survivor number stays the headline while the 100 PA number differs from it by less than 2 bootstrap standard errors and by less than a tolerance (0.03 in a noise-corrected correlation, 25% of a payoff slope), and a payoff clears 1 SE from zero in both samples or in neither. Otherwise the 100 PA number is quoted first with the survivor number beside it. The thresholds were set on 2021-2026 data after these numbers were known, so the column below describes that data; it is not a test the numbers passed. The rule binds reruns on new data, from the first run that includes 2027. The last governed number, the cut-more group, was added to the list on 2026-12-05 after review: the README quotes it in words and it had been in neither list.

| Governed number | Survivors | 100+ PA | Difference | As the rule reads |
|---|---:|---:|---:|---:|
| xChase+ (r true) | 0.901 | 0.911 | +0.010 ± 0.009 | stays: the difference is 1.1 bootstrap SE and inside the tolerance |
| chase rate (r true) | 0.901 | 0.904 | +0.003 ± 0.005 | stays: the difference is 0.6 bootstrap SE and inside the tolerance |
| xChase+ beyond chase rate (r true) | 0.916 | 0.943 | +0.027 ± 0.034 | stays: the difference is 0.8 bootstrap SE and inside the tolerance |
| Chase+ (r true) | 0.922 | 0.929 | +0.007 ± 0.017 | stays: the difference is 0.4 bootstrap SE and inside the tolerance |
| step 14, xwOBA per 10-point cut in far-off chase rate | +20.850 | +23.133 | +2.283 ± 1.709 | stays: the difference is 1.3 bootstrap SE and inside the tolerance |
| step 14, strikeout rate per 10-point cut in far-off chase rate | -1.506 | -1.559 | -0.053 ± 0.229 | stays: the difference is 0.2 bootstrap SE and inside the tolerance |
| step 14, swings at strikes per 10-point cut in far-off chase rate | -2.690 | -2.349 | +0.341 ± 0.206 | stays: the difference is 1.7 bootstrap SE and inside the tolerance |
| step 16, offense runs (xwOBA) per 10-point cut beyond expected | +1.448 | +1.703 | +0.255 ± 0.291 | stays: the difference is 0.9 bootstrap SE and inside the tolerance |
| step 16, offense runs (wOBA) per 10-point cut beyond expected | +0.860 | +0.984 | +0.124 ± 0.396 | stays: the difference is 0.3 bootstrap SE and inside the tolerance |
| step 16, offense runs per run of leak choices recovered | +0.745 | +0.874 | +0.129 ± 0.214 | stays: the difference is 0.6 bootstrap SE and inside the tolerance |
| step 16, chased more than expected against as expected | -3.008 | -3.144 | -0.136 ± 0.800 | stays: the difference is 0.2 bootstrap SE and inside the tolerance |
| step 09, next-season xwOBA per 10 points of xChase+ | -0.970 | -0.933 | +0.037 ± 0.546 | stays: inside 2 SE of zero in both samples |
| step 16, cut more than expected against as expected | +0.227 | +0.614 | +0.387 ± 0.890 | stays: inside 2 SE of zero in both samples |

Step 14 slopes are in xwOBA points (x1000) and percentage points. Not governed, and why: **step 16, the carried-over line**: step 19 froze it for the 2026 cards and step 20 scores against it; it is never refit on a wider sample, so no result here can move it. **repeat: luck**: one season measures it with reliability under 0.2, so there is no noise-corrected correlation to judge; the raw r is reported at every floor. **walk rate, xChase+ and far-off chase rate as outcomes**: accounting, built from the same swings as the regressor (step 16's MEASURE_TYPE). **step 16, strikeout rate and swings at strikes**: the README quotes them without a standard error; reported at every floor.

### The same rule read at the other floors

| Governed number | Survivors | 200+ PA | 150+ PA | 100+ PA (the rule) | 100+ PA, no pitch floor | 50+ PA | 20+ PA | Reads "moves" at |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| xChase+ (r true) | 0.901 | 0.900 | 0.909 | 0.911 | 0.911 | 0.905 | 0.913 | 0 of 6 |
| chase rate (r true) | 0.901 | 0.901 | 0.903 | 0.904 | 0.904 | 0.905 | 0.905 | 0 of 6 |
| xChase+ beyond chase rate (r true) | 0.916 | 0.917 | **0.956 moves** | 0.943 | **0.946 moves** | 0.929 | **0.952 moves** | 3 of 6 |
| Chase+ (r true) | 0.922 | 0.915 | 0.926 | 0.929 | 0.934 | 0.934 | 0.925 | 0 of 6 |
| step 14, xwOBA per 10-point cut in far-off chase rate | +20.850 | +22.738 | +22.650 | +23.133 | +23.068 | +22.340 | +21.904 | 0 of 6 |
| step 14, strikeout rate per 10-point cut in far-off chase rate | -1.506 | -1.398 | -1.506 | -1.559 | -1.603 | -1.548 | -1.606 | 0 of 6 |
| step 14, swings at strikes per 10-point cut in far-off chase rate | -2.690 | -2.582 | -2.472 | -2.349 | -2.271 | **-2.243 moves** | **-2.067 moves** | 2 of 6 |
| step 16, offense runs (xwOBA) per 10-point cut beyond expected | +1.448 | +1.727 | +1.771 | +1.703 | +1.769 | +1.553 | +1.486 | 0 of 6 |
| step 16, offense runs (wOBA) per 10-point cut beyond expected | +0.860 | **+1.082 moves** | **+1.098 moves** | +0.984 | +0.815 | **+0.604 moves** | **+0.542 moves** | 4 of 6 |
| step 16, offense runs per run of leak choices recovered | +0.745 | **+0.982 moves** | **+0.954 moves** | +0.874 | +0.901 | +0.909 | +0.897 | 2 of 6 |
| step 16, chased more than expected against as expected | -3.008 | -3.117 | -3.009 | -3.144 | -3.003 | -2.806 | -2.823 | 0 of 6 |
| step 09, next-season xwOBA per 10 points of xChase+ | -0.970 | -1.279 | -1.224 | -0.933 | -0.905 | -0.597 | -0.381 | 0 of 6 |
| step 16, cut more than expected against as expected | +0.227 | +0.710 | +0.898 | +0.614 | +0.761 | -0.215 | -0.489 | 0 of 6 |
| Governed numbers that move |  | 2 of 13 | 3 of 13 | 0 of 13 | 1 of 13 | 2 of 13 | 3 of 13 |  |

The rule is read at 100 PA and nowhere else; that floor is a convention, and this table is for information. Each cell is the number with the second season at that floor, in bold where the rule, read there, would quote it ahead of the survivor number. Only 100+ PA reads "stays" for all 13. The numbers that move somewhere, with the difference from the survivor value: xChase+ beyond chase rate, at 150+ PA (+0.041), 100+ PA, no pitch floor (+0.030), 20+ PA (+0.036); step 14, swings at strikes per 10-point cut in far-off chase rate, at 50+ PA (+0.45), 20+ PA (+0.62); step 16, offense runs (wOBA) per 10-point cut beyond expected, at 200+ PA (+0.22), 150+ PA (+0.24), 50+ PA (-0.26), 20+ PA (-0.32); step 16, offense runs per run of leak choices recovered, at 200+ PA (+0.24), 150+ PA (+0.21). So "no governed number moves" describes the reported floor, not the choice of floor: the thresholds were set after the numbers were known, and the movements sit close to them on both sides. Which way a bold cell points matters more than how many there are. The survivor number is the flattering one only where the wider value is weaker (a lower correlation, a smaller gain, a larger cost): that is 2 of the 11 bold cells (step 16, offense runs (wOBA) per 10-point cut beyond expected at 50+ PA; step 16, offense runs (wOBA) per 10-point cut beyond expected at 20+ PA). In the other 9 the wider sample repeats more, pays more or costs less than the survivors do.

## The frozen prediction files: hitters step 20 does not score

Step 20 scores a frozen file on hitters who qualify the next season (its pre-registered WHO IS SCORED), and that script is not touched. This block reads the same frozen files and reports, outside any verdict, the level and calibration slope for the frozen hitters who did not qualify but saw 10+ pitches in their frozen cells. Where step 20 has scored a file, its level for the qualified hitters is reproduced first.

| Frozen file | Check | Qualified: actual minus predicted, points (hitters) | Qualified: calibration slope | Did not qualify: actual minus predicted, points (hitters) | Did not qualify: calibration slope |
|---|---:|---:|---:|---:|---:|
| 2022 on 2023 | matches step 20 | +2.1 ± 0.7 (159) | +1.04 ± 0.12 | +1.6 ± 1.6 (52) | +1.52 ± 0.18 |
| 2023 on 2024 | matches step 20 | +2.3 ± 0.7 (161) | +0.78 ± 0.12 | +0.6 ± 1.3 (58) | +1.28 ± 0.20 |
| 2024 on 2025 | matches step 20 | +0.0 ± 0.7 (160) | +1.14 ± 0.12 | -1.2 ± 1.4 (48) | +1.34 ± 0.27 |
| 2025 on 2026 | matches step 20 | -0.6 ± 0.7 (160) | +1.02 ± 0.12 | +0.6 ± 1.3 (54) | +0.81 ± 0.19 |
| 2026 on 2027 | next season not in the data |  |  |  |  |

The 2022-2025 files are retrospective (not out of sample). **Expectation for the 2026 file, written 2026-12-05, before any 2027 pitch:** about 50 hitters who do not qualify in 2027 will have 10+ pitches in their frozen cells (48 to 58 in the four retrospective files); their mean actual minus predicted will be near zero (the retrospective files ran from -1.2 to +1.6 points, each with a standard error near 1.4, and the 241 leavers in the 2021-2026 season pairs +0.1 ± 0.7); their calibration slope will be above 1 (1.36 in the season pairs; 1.52, 1.28 and 1.34 in three retrospective files and 0.81 ± 0.19 in the latest, so at one file's precision a slope under 1 would not be a surprise). It is an expectation to compare against, not a pass criterion, and it is not part of step 20's verdict.

## A yardstick for a variant definition (worked on the pitch-group baseline)

`--label` puts another definition through the repeat table. Repeatability is necessary, not sufficient: reliability rises mechanically with more pitches, and r true rewards anything persistent the number loads on, including the pitches a hitter keeps being shown (the README, as it read on 2026-12-05, reports r = -0.36 between xChase+ and the share of breaking and offspeed pitches seen). So the variant also gets a cross-prediction block and next-season xwOBA, on the pairs the headline qualifies. A cleaner measurement of the same habit predicts next season's headline at least as well as the headline predicts itself; a merely different number does not. The offense tests (steps 05, 09, 14 and 16) decide adoption. The pitch-group baseline, already in the pitch file, as the example:

| Second season | headline s1 to headline s2 | variant s1 to headline s2 | headline s1 to variant s2 | variant s1 to variant s2 | headline s1 to xwOBA s2 | variant s1 to xwOBA s2 |
|---|---:|---:|---:|---:|---:|---:|
| qualified both | 0.726 | 0.719 | 0.715 | 0.713 | 0.217 | 0.238 |
| 100+ PA | 0.717 | 0.714 | 0.705 | 0.706 | 0.235 | 0.255 |

On r, r true and reliability the pitch-group baseline reads slightly worse (0.713 / 0.89 / 0.80 against 0.726 / 0.90 / 0.81) while it predicts next season's xwOBA slightly better, which the repeat table alone would miss. For a shrinkage rule the score is not a correlation but the squared error and calibration slope of the shrunk first season against next season's unshrunk value, weighted by next-season pitches (`--shrunk-file`): today's shrunk xChase+ scores a calibration slope of 0.87 on the survivors and 0.89 at the 100 PA floor. The mark for that slope is the r true of the rate, not 1: xChase+ itself repeats at 0.90 with the noise out, so a right rule's estimate still overshoots next season by that much, and the better of two rules is the one with the smaller squared error. For a variant that changes which pitches count, pass its pitch file with `--chase-column` and `--chase-cost-column`, so the chase rate, the league scale and the part beyond chase rate all follow its definition.

## Not covered, and why the survivor numbers stay the headline

Not rerun here: step 15's count-check year-to-year correlations (the README's r = 0.07 and 0.53, as it read on 2026-12-05, are on the same survivor pairs), step 11's matchup boards (qualified on the same board both seasons), step 20's retrospective scores beyond the level above, and step 16's half-season pairs (both halves of one qualified season). Not corrected: the 10% of first-season qualifiers outside the 100 PA sample (5% at the 20 PA floor), and who reaches 300 PA in the first place.

The survivor numbers stay the headline for two reasons that do not depend on a threshold. The frozen 2026 line, the card footer and step 20's reference payoffs were built on them. And the wider sample is selected too: a season that ends at 100-199 PA was mostly cut short after a bad stretch (that group lost 25 points of xwOBA and 8.6 of xChase+ from the year before, against 5 and 0.6 for the stayers), so it is stopped on the outcome, which pushes the payoff slopes the other way from dropping the hitter. The 100 PA numbers are the other side of a bracket, not the unselected truth. The rule is a third and weaker reason. At the reported floor of 100 PA no governed number moves by more than the rule allows. That reading depends on the floor: at the other floors 1 to 3 of the 13 would move. It is a description of one floor on data the thresholds were chosen on, so it is not offered as evidence that the choice of sample does not matter.
