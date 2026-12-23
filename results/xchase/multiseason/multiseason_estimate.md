# A multi-season estimate beside xChase+

From `scripts/30_build_multiseason_estimate.py`. The headline xChase+ says what a hitter's chasing was worth in one season. `xchase_plus_multi` is a best guess of the hitter's level, made from every season up to that one, and `xchase_plus_next` carries it one season forward. The headline is unchanged, and the rankings and cards still use it. Errors are in runs per 600 PA; intervals resample whole hitters 2,000 times.

## The finding

Earlier seasons help. Scored on the next season's raw runs saved, on 760 pairs of seasons (325 hitters, first seasons 2022-2025, qualified in both), the multi-season number's squared error is 31.0 against 34.1 for the headline (-3.11, 95% interval -4.41 to -1.85, -9%). About 13.8 of either figure is the next season's own sampling noise, which no estimate can predict; with that out the change is -15%. With the next season open to anyone with 100 PA (976 pairs, weighted by its pitches) it is 32.8 against 36.4 (-3.57, -4.88 to -2.49).

The prototype was 0.6 x this season + 0.4 x last season, on the 561 pairs with a qualified season the year before: -3.18 (-4.92 to -1.47), with weights picked on those same pairs. The model's gain over every qualified hitter, rookies included, is about the same size as that; on the prototype's own pairs it is -3.71 (-5.38 to -2.05).

Against simple weights, on the hitters qualified in both, the model's difference is -0.77 (-1.59 to -0.02) against "0.6 this + 0.4 last (weights picked on these seasons)"; -0.65 (-1.66 to +0.30) against "This and last, weight fit on finished pairs"; -0.23 (-0.76 to +0.32) against "5/4/3 on three seasons, by precision, pulled in". It is not clearly better than any of the 3 once every sample and group below is read. So the finding is that earlier seasons help, and not that this model is needed to use them: 5/4/3 weights on the last three seasons do about as well. What the model adds is weights fit on past seasons and an sd for each estimate and forecast.

The gain comes from the earlier seasons and not from the change of level: the same model with them hidden is at -0.12 (-0.27 to +0.01).

## Every method, next season's raw runs saved

**Qualified in both seasons** (760 pairs, 325 hitters)

| Method | MSE, 2022-2025 | vs headline | 95% interval | MSE, 2023-2025 | vs headline (95% interval) | Mean miss | Slope | r |
|---|---|---|---|---|---|---|---|---|
| Headline (one season) | 34.09 |  |  | 34.27 |  | -0.15 | 0.92 | 0.733 |
| Two-part (one season) | 33.37 | -0.72 | -1.77 to +0.29 | 34.17 | -0.10 (-1.18 to +1.06) | +0.28 | 0.91 | 0.741 |
| This model, earlier seasons hidden | 33.96 | -0.12 | -0.27 to +0.01 | 34.18 | -0.09 (-0.25 to +0.08) | +0.02 | 0.92 | 0.733 |
| Plain average, this and last headline | 32.02 | -2.07 | -3.58 to -0.53 | 32.26 | -2.01 (-4.08 to -0.01) | -0.23 | 0.98 | 0.749 |
| Plain average, every season's headline | 32.27 | -1.82 | -3.92 to +0.19 | 32.60 | -1.67 (-4.28 to +1.12) | -0.25 | 1.00 | 0.746 |
| 0.6 this + 0.4 last (weights picked on these seasons) | 31.74 | -2.35 | -3.59 to -1.11 | 31.97 | -2.30 (-3.98 to -0.66) | -0.21 | 0.99 | 0.752 |
| This and last, weight fit on finished pairs |  |  |  | 31.98 | -2.29 (-3.80 to -0.78) | -0.07 | 0.95 | 0.741 |
| 5/4/3 on three seasons, by precision, pulled in | 31.20 | -2.88 | -4.64 to -1.25 | 31.66 | -2.61 (-4.75 to -0.44) | +0.03 | 0.93 | 0.759 |
| This model, no year-to-year change | 31.82 | -2.27 | -4.49 to -0.19 | 32.40 | -1.87 (-4.45 to +0.87) | +0.07 | 0.91 | 0.754 |
| Multi-season estimate | 30.97 | -3.11 | -4.41 to -1.85 | 31.33 | -2.94 (-4.60 to -1.28) | +0.06 | 0.92 | 0.762 |
| Multi-season forecast | 30.73 | -3.36 | -4.68 to -2.15 | 30.76 | -3.51 (-5.19 to -1.83) | +0.11 | 1.00 | 0.762 |

**Next season open to 100 PA, weighted by its pitches** (976 pairs, 421 hitters)

| Method | MSE, 2022-2025 | vs headline | 95% interval | MSE, 2023-2025 | vs headline (95% interval) | Mean miss | Slope | r |
|---|---|---|---|---|---|---|---|---|
| Headline (one season) | 36.37 |  |  | 36.50 |  | -0.33 | 0.95 | 0.726 |
| Two-part (one season) | 35.66 | -0.71 | -1.69 to +0.32 | 36.44 | -0.06 (-1.16 to +1.07) | +0.10 | 0.93 | 0.733 |
| This model, earlier seasons hidden | 36.19 | -0.18 | -0.33 to -0.04 | 36.33 | -0.17 (-0.34 to -0.02) | -0.17 | 0.95 | 0.727 |
| Plain average, this and last headline | 33.98 | -2.39 | -3.93 to -0.99 | 34.32 | -2.18 (-4.06 to -0.40) | -0.39 | 1.02 | 0.744 |
| Plain average, every season's headline | 34.26 | -2.11 | -4.17 to -0.14 | 34.69 | -1.81 (-4.42 to +0.79) | -0.41 | 1.03 | 0.744 |
| 0.6 this + 0.4 last (weights picked on these seasons) | 33.77 | -2.60 | -3.86 to -1.47 | 34.07 | -2.43 (-3.98 to -0.98) | -0.38 | 1.02 | 0.747 |
| This and last, weight fit on finished pairs |  |  |  | 34.09 | -2.41 (-3.82 to -1.09) | -0.32 | 0.99 | 0.738 |
| 5/4/3 on three seasons, by precision, pulled in | 32.99 | -3.38 | -5.12 to -1.92 | 33.39 | -3.11 (-5.17 to -1.13) | -0.14 | 0.96 | 0.754 |
| This model, no year-to-year change | 33.61 | -2.76 | -4.90 to -0.77 | 34.16 | -2.34 (-4.90 to +0.24) | -0.09 | 0.94 | 0.749 |
| Multi-season estimate | 32.80 | -3.57 | -4.88 to -2.49 | 33.07 | -3.43 (-4.98 to -1.89) | -0.12 | 0.94 | 0.756 |
| Multi-season forecast | 32.75 | -3.62 | -4.93 to -2.51 | 32.73 | -3.77 (-5.33 to -2.24) | -0.06 | 1.03 | 0.756 |

Seasons are the first of each pair. Mean miss is next season's raw value minus the number; slope is that of the line of one on the other (1 = right size, under 1 = not pulled in enough for a forecast); r is the mean correlation within a season. The fitted weight on this season needs finished pairs with a season before them, so it starts in 2023 (2023: 0.62, 2024: 0.66, 2025: 0.65) and its last three columns are for that span.

## Is the model better than simple weights?

| Sample | Simple rule | Hitters | Pairs | Its MSE | Multi MSE | Multi minus rule (95% interval) | Reading |
|---|---|---|---|---|---|---|---|
| qualified both | 0.6 this + 0.4 last (weights picked on these seasons) | Every hitter | 760 | 31.74 | 30.97 | -0.77 (-1.59 to -0.02) | lower, and the interval excludes zero |
| qualified both | 0.6 this + 0.4 last (weights picked on these seasons) | Qualified the season before too | 561 | 31.40 | 30.87 | -0.53 (-1.37 to +0.36) | no clear difference: the interval spans zero |
| qualified both | This and last, weight fit on finished pairs | Every hitter | 569 | 31.98 | 31.33 | -0.65 (-1.66 to +0.30) | no clear difference: the interval spans zero |
| qualified both | This and last, weight fit on finished pairs | Qualified the season before too | 428 | 32.10 | 31.70 | -0.40 (-1.46 to +0.67) | no clear difference: the interval spans zero |
| qualified both | 5/4/3 on three seasons, by precision, pulled in | Every hitter | 760 | 31.20 | 30.97 | -0.23 (-0.76 to +0.32) | no clear difference: the interval spans zero |
| qualified both | 5/4/3 on three seasons, by precision, pulled in | Qualified the season before too | 561 | 31.25 | 30.87 | -0.38 (-1.09 to +0.33) | no clear difference: the interval spans zero |
| 100+ PA | 0.6 this + 0.4 last (weights picked on these seasons) | Every hitter | 976 | 33.77 | 32.80 | -0.97 (-1.75 to -0.20) | lower, and the interval excludes zero |
| 100+ PA | 0.6 this + 0.4 last (weights picked on these seasons) | Qualified the season before too | 691 | 32.00 | 31.39 | -0.62 (-1.50 to +0.22) | no clear difference: the interval spans zero |
| 100+ PA | This and last, weight fit on finished pairs | Every hitter | 736 | 34.09 | 33.07 | -1.03 (-1.99 to -0.15) | lower, and the interval excludes zero |
| 100+ PA | This and last, weight fit on finished pairs | Qualified the season before too | 525 | 32.59 | 31.99 | -0.61 (-1.67 to +0.38) | no clear difference: the interval spans zero |
| 100+ PA | 5/4/3 on three seasons, by precision, pulled in | Every hitter | 976 | 32.99 | 32.80 | -0.19 (-0.67 to +0.34) | no clear difference: the interval spans zero |
| 100+ PA | 5/4/3 on three seasons, by precision, pulled in | Qualified the season before too | 691 | 31.64 | 31.39 | -0.25 (-0.94 to +0.37) | no clear difference: the interval spans zero |

The 0.6 / 0.4 rules use the headline alone when the season before did not qualify, so over every hitter part of the model's edge on them is that it also uses short seasons and seasons further back. The 5/4/3 rule uses short seasons too, and was added after the other scores were known. The rule with the fitted weight is compared from 2023 on.

## Season by season

| Pair | Pairs | Headline MSE | Multi MSE | Difference, qualified both | Difference, 100+ PA | One-pair reading | Inside the 80% interval |
|---|---|---|---|---|---|---|---|
| 2022 to 2023 | 191 | 33.6 | 29.9 | -3.64 (-6.39 to -1.14) | -3.98 (-6.38 to -1.53) | SUPPORTS | 77% |
| 2023 to 2024 | 192 | 31.9 | 30.2 | -1.70 (-4.65 to +1.21) | -2.42 (-5.10 to +0.27) | INCONCLUSIVE | 79% |
| 2024 to 2025 | 189 | 30.1 | 27.3 | -2.76 (-5.17 to -0.44) | -3.13 (-5.40 to -0.85) | SUPPORTS | 80% |
| 2025 to 2026 | 188 | 40.9 | 36.5 | -4.38 (-8.46 to -0.70) | -4.73 (-8.00 to -1.48) | SUPPORTS | 74% |

Lower error in 4 of 4 pairs of seasons.

## Who it helps

| Hitters (qualified in both) | Pairs | Headline MSE | Multi MSE | Difference (95% interval) |
|---|---|---|---|---|
| Every hitter | 760 | 34.1 | 31.0 | -3.11 (-4.41 to -1.85) |
| Has an earlier season (100+ PA) | 691 | 33.6 | 30.2 | -3.39 (-4.86 to -1.94) |
| Qualified the season before too | 561 | 34.6 | 30.9 | -3.71 (-5.38 to -2.05) |
| No earlier season (100+ PA) | 69 | 39.5 | 39.2 | -0.31 (-0.84 to +0.24) |

A hitter with no earlier season of 100 PA gets one season's shrinkage and nothing more (-0.31, -0.84 to +0.24). For those 69 pairs the two-part number's difference from the headline is -3.94 (-8.09 to -0.20).

Next season sided with 1.00 of the move from the headline to the multi-season number (0.80 to 1.21; 0.5 is break even, 1 is all of it). Moves this size are about right.

## The heaviest and lightest chasers

| Tenth by first-season chase rate | Method | Pairs | Mean miss ± SE |
|---|---|---|---|
| most selective tenth | Headline (one season) | 74 | -0.53 ± 0.67 |
| most selective tenth | Two-part (one season) | 74 | -0.95 ± 0.69 |
| most selective tenth | Multi-season estimate | 74 | -0.86 ± 0.65 |
| heaviest-chasing tenth | Headline (one season) | 78 | -1.27 ± 0.55 |
| heaviest-chasing tenth | Two-part (one season) | 78 | +0.78 ± 0.55 |
| heaviest-chasing tenth | Multi-season estimate | 78 | -0.20 ± 0.53 |

The headline is known to run high on the heaviest chasers (one shrink factor for choices and contact; README, Limitations). The multi-season number's miss there is -0.2 ± 0.5 runs, the headline's -1.3 ± 0.5.

## Do the intervals hold?

| Interval | Forecast: share of next seasons inside | Headline ± its own SD, read as a forecast |
|---|---|---|
| 50% | 48.0% (44.4% to 51.6%) | 41.6% (38.2% to 45.0%) |
| 80% | 77.8% (74.9% to 80.6%) | 70.7% (67.1% to 74.1%) |
| 95% | 93.9% (92.3% to 95.5%) | 89.9% (87.7% to 91.9%) |

Next season's raw value against the forecast's sd plus that season's own standard error. The forecast's intervals hold at all three widths, each a little on the narrow side. The headline's ± is for the season it was measured in and was never meant as a forecast.

## The two fitted numbers

| Fit through | Hitters | Hitter-seasons | Spread of talent (SD, points) | Carry | Real change in a year (SD, points) | Season's level |
|---|---|---|---|---|---|---|
| 2021 | 251 | 251 | 20.10 |  |  | 102.6 |
| 2022 | 337 | 621 | 20.35 | 0.899 | 8.9 | 101.8 |
| 2023 | 407 | 1015 | 21.06 | 0.927 | 7.9 | 100.6 |
| 2024 | 465 | 1415 | 20.63 | 0.925 | 7.8 | 101.5 |
| 2025 | 513 | 1798 | 20.35 | 0.924 | 7.8 | 101.7 |
| 2026 | 571 | 2192 | 20.05 | 0.914 | 8.1 | 103.3 |

Fit through 2026: spread 20.05 ± 0.57, carry 0.914 ± 0.011 (hitters resampled and both refit). So about 91% of a hitter's distance from the average is still there a year later, and a hitter's real level moves by about 8.1 points a year (one SD). The printed sds take these two numbers as known. Refitting them moves an estimate by 0.19 points (median SD over hitters; largest 0.77).

**2026 and the ABS box.** Each season is measured from its own level, so a shift common to every hitter is out. The recorded zone is shorter in 2026, and chasing cost the league 43.2 runs per 600 PA against 36.8 the season before. The model works in points so that a stretch of the whole scale would drop out. In runs the step into 2026 looks much bigger than a normal year's (likelihood ratio 17.8); in points 3.6.

The unit is a choice and not a finding. The league's cost in 2026 is 118% of 2025's, and the spread of real talent among qualified hitters is 107% of 2025's in runs (95% to 121%) and 91% in points (81% to 103%). Both intervals include 100%, so these seasons do not say which unit kept its size.

What is left in points is an extra change of 6.1 points (SD) on top of a normal year's 7.7 (p = 0.028; the largest likelihood ratio at any other step is 0.0). So hitters moved a little more into 2026 than in a normal year, by this one reading. The new box is one possible reason; this cannot say. It is not used, because nothing before 2027 can test it. Using it would move the 2026 estimates by 0.4 points at the median and 2.4 at most.

## Other ways to build it

| Variant | MSE, qualified both | MSE, 100+ PA |
|---|---|---|
| as printed (100 PA floor for earlier seasons) | 30.97 | 32.80 |
| earlier seasons only if qualified | 31.32 | 33.21 |
| earlier seasons from 50 PA | 30.94 | 32.74 |
| earlier seasons from 20 PA | 30.89 | 32.73 |
| carried over in runs instead of xChase+ points | 30.91 | 32.76 |
| no year-to-year change (carry = 1) | 31.82 | 33.61 |
| earlier seasons hidden | 33.96 | 36.19 |

The form of the model, the floor for earlier seasons and the unit were chosen with these seasons in view, after the prototype had shown a gain. The two fitted numbers never see the season they are scored on. So the size of the gain is out of sample for the fit and not for the idea.

## Who moves most in 2026

229 of the 261 qualified hitters have an earlier season to use. The shift has an SD of 4.7 points and a mean of -0.2 (the level is the plain mean, below the headline's target); 71 hitters move by 5 points or more. The median hitter with a past gives 0.60 of the weight to this season.

Up: 2026 was below what the earlier seasons say.

| Player | 2026 xChase+ | Multi-season | Shift | Rank | Seasons used | Headline in earlier qualified seasons |
|---|---|---|---|---|---|---|
| Juan Soto | 130 ± 9 | 144 ± 7 | +13.9 | 14 to 6 | 6 | 2021: 167, 2022: 153, 2023: 154, 2024: 149, 2025: 145 |
| Cedric Mullins | 88 ± 8 | 98 ± 7 | +10.0 | 218 to 148 | 6 | 2021: 106, 2022: 105, 2023: 117, 2024: 113, 2025: 116 |
| Jake Cronenworth | 90 ± 8 | 100 ± 7 | +9.6 | 210 to 141 | 6 | 2021: 120, 2022: 115, 2023: 101, 2024: 116, 2025: 119 |
| Maikel García | 116 ± 8 | 125 ± 7 | +9.3 | 61 to 32 | 4 | 2023: 137, 2024: 122, 2025: 133 |
| Matt Chapman | 107 ± 9 | 116 ± 7 | +8.9 | 111 to 63 | 6 | 2021: 119, 2022: 138, 2023: 122, 2024: 128, 2025: 118 |
| Lars Nootbaar | 130 ± 10 | 138 ± 8 | +8.3 | 15 to 7 | 6 | 2022: 134, 2023: 151, 2024: 143, 2025: 128 |
| Ketel Marte | 102 ± 8 | 111 ± 7 | +8.1 | 137 to 96 | 6 | 2021: 120, 2022: 114, 2023: 124, 2024: 110, 2025: 127 |
| Paul Goldschmidt | 103 ± 9 | 111 ± 7 | +8.0 | 132 to 90 | 6 | 2021: 126, 2022: 135, 2023: 131, 2024: 110, 2025: 119 |

Down: 2026 was above what the earlier seasons say.

| Player | 2026 xChase+ | Multi-season | Shift | Rank | Seasons used | Headline in earlier qualified seasons |
|---|---|---|---|---|---|---|
| Yainer Diaz | 100 ± 10 | 82 ± 8 | -17.7 | 156 to 236 | 4 | 2023: 81, 2024: 71, 2025: 71 |
| Zack Gelof | 120 ± 10 | 103 ± 8 | -16.6 | 44 to 129 | 4 | 2024: 78 |
| Pete Crow-Armstrong | 109 ± 9 | 95 ± 7 | -14.5 | 99 to 179 | 3 | 2024: 79, 2025: 72 |
| Elly De La Cruz | 123 ± 8 | 111 ± 7 | -11.7 | 34 to 88 | 4 | 2023: 82, 2024: 91, 2025: 92 |
| Hunter Goodman | 78 ± 9 | 66 ± 8 | -11.5 | 248 to 259 | 3 | 2025: 61 |
| Trevor Larnach | 108 ± 9 | 97 ± 7 | -11.3 | 104 to 159 | 6 | 2021: 95, 2024: 87, 2025: 83 |
| Jesús Sánchez | 102 ± 11 | 91 ± 8 | -11.2 | 140 to 204 | 6 | 2022: 89, 2023: 83, 2024: 80, 2025: 88 |
| Junior Caminero | 105 ± 10 | 95 ± 8 | -10.6 | 119 to 183 | 3 | 2025: 87 |

A big shift says this season disagrees with the hitter's past. It cannot say which is right: a real change (a new approach, an injury, a new role) and a lucky season look the same here, and the model bets on a mix. For a hitter known to have changed on purpose, the headline may be the better guide.

Top of the 2026 list by the multi-season number: Geraldo Perdomo 150 (headline 149), Gleyber Torres 149 (headline 144), Steven Kwan 148 (headline 148), Taylor Ward 147 (headline 154), Miguel Vargas 144 (headline 143).

## The 2027 test

Status: **waiting for 2027**. Written 2026-12-21, before any 2027 pitch: the 2026 multi-season number against the 2026 headline, on 2027's raw runs saved, scored once on a finished season. SUPPORTS if the 95% interval of the difference on the 100 PA sample is wholly below zero and the error is lower on the hitters qualified in both; AGAINST if it is wholly above zero and the error is higher on both; INCONCLUSIVE otherwise. Its 80% intervals should hold 80% of hitters within 2 binomial standard errors. The fit it will use is written in the script (spread 20.0512, carry 0.9136, level 103.275), and THIS RUN NO LONGER GIVES IT (level): the pitches or step 04 have changed since. The rule was set with the 4 earlier pairs in view. Read the same way, they come out 3 SUPPORTS, 1 INCONCLUSIVE, and the 80% intervals hold in 4 of 4.

## What it is not

It is not what happened this season, so it does not replace the headline on a leaderboard or a card. It knows chasing and nothing else: no age, no injury, no swing change. Seasons before 2021 are not in the data, so a veteran has as little past in 2021 as a rookie. The hitters it is scored on are ones who came to the plate again. It shrinks the total and not choices and contact apart; a version that carries the two parts across seasons has not been tried.
