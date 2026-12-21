# A challenger to the leak target line, frozen for 2027

From `scripts/29_freeze_leak_challenger.py`. Step 19 predicts next season's leak excess (chases above the league's in a hitter's leak cells, per pitch) with one line. This compares that line with four richer forms on step 16's 756 season pairs and freezes one beside it. The cards keep the line's targets for 2027. Every number is in `leak_challenger_backtest.csv`.

## The finding

The frozen form is "Empirical Bayes". Predicting each season from earlier ones, its squared error weighted by pitches is 60.4 square points against the line's 64.7, a difference of -4.3 [-7.8, -0.8] (7% lower; 95% interval over hitters, clear of zero). It is also lower on the other three scores. Coin flips alone leave 28.0, so it removes 12% of the error a perfect forecast could remove.

The gain is not steady. In the newest pair, 2025 to 2026, it is -0.3 [-7.7, +8.2], the smallest of the 4 and not clear of zero. 2026 is also the season Statcast's zone became the shorter ABS box, and one pair can't tell the box from an ordinary off year.

The candidates and the rule for picking one were settled before the five were first scored but written up after, so no dated record shows that order; an earlier look at the same pairs had already pointed at both ingredients. The form was chosen on 2021 to 2026, and the intervals don't count that choice. The season that can test it is 2027.

## The five forms

`x` is this season's leak excess, `n` the pitches behind it, `w = n / (n + k)`, and `f` the hitter's far-off chase rate minus the league's that season. Difference from the line in squared error (square points, negative is closer), with 95% intervals from resampling hitters.

| Form | Fitted numbers | Forward, weighted | Forward, unweighted | Season left out, weighted | Season left out, unweighted |
|---|---:|---:|---:|---:|---:|
| The line (step 19) (its error) | 2 | 64.7 | 84.7 | 64.2 | 83.3 |
| Excess shrunk by leak pitches | 3 | -3.5 [-6.2, -0.7] | -5.3 [-9.2, -1.5] | -3.4 [-5.9, -1.0] | -5.4 [-9.3, -1.7] |
| Line plus far-off chase rate | 3 | -3.2 [-6.5, +0.1] | -5.0 [-8.8, -1.3] | -3.4 [-6.2, -0.6] | -5.7 [-8.9, -2.5] |
| Both | 4 | -4.3 [-7.5, -1.0] | -6.7 [-10.9, -2.6] | -4.4 [-7.4, -1.5] | -7.2 [-11.3, -3.2] |
| **Empirical Bayes** (frozen) | 3 | -4.3 [-7.8, -0.8] | -6.6 [-11.9, -1.6] | -4.5 [-7.7, -1.3] | -7.1 [-12.1, -2.2] |
| Coin flips alone (the floor) | | 28.0 | 39.9 | 28.7 | 40.9 |

Forward scores 613 pairs (first seasons 2022 to 2025), season-left-out all 756.
The rule: eligible if the weighted forward gain is clear of zero and the other three point the same way; then drop any that is clearly behind the best; then the fewest fitted numbers; then the lowest error. Not eligible: Line plus far-off chase rate. The rule picks "Empirical Bayes", the frozen form.
The choice over "Excess shrunk by leak pitches" is thin: that form has as many fitted numbers and does without the far-off rate, and the frozen form beats it by only -0.9 [-2.2, +0.4], within noise. It was picked on the lower error.
Scored without the newest pair, the rule picks "Empirical Bayes" too.

The line is fit unweighted, as step 16 fits it, and so are the others. If every form is instead fit with next season's pitches as weights, the line's weighted forward error is 63.4, the frozen form's difference is -3.6 [-6.5, -0.8], and the rule picks "Empirical Bayes".

## By season

| Pair | Hitters | Line's error | Frozen form minus line (95%) | Mean miss, line | Mean miss, frozen form |
|---|---:|---:|---:|---:|---:|
| 2022 to 2023 | 149 | 63.0 | -6.6 [-14.7, +1.0] | +1.5 | +1.1 |
| 2023 to 2024 | 153 | 72.8 | -5.7 [-12.3, +0.4] | +1.4 | +1.0 |
| 2024 to 2025 | 155 | 62.6 | -5.1 [-10.8, +0.4] | -0.8 | -0.9 |
| 2025 to 2026 | 156 | 60.8 | -0.3 [-7.7, +8.2] | -1.0 | -1.2 |

Forward and weighted by pitches; the misses are actual minus predicted in points, unweighted.

## Where the misses were

Mean of actual minus predicted, in points, with each season predicted from the others. `±` is one standard error clustered by hitter. The last column is the size of miss coin flips alone would leave in a group that size if the forecast were perfect.

| First-season leak pitches | Mean | Pairs | Line | Frozen form | Coin flips |
|---|---:|---:|---:|---:|---:|
| Quartile 1 | 33 | 190 | -3.5 ± 0.9 | +0.4 ± 0.9 | 0.6 |
| Quartile 2 | 68 | 195 | +0.2 ± 0.7 | +0.2 ± 0.6 | 0.4 |
| Quartile 3 | 95 | 185 | +1.5 ± 0.5 | +0.1 ± 0.5 | 0.4 |
| Quartile 4 | 139 | 186 | +1.9 ± 0.5 | -0.7 ± 0.5 | 0.3 |

Largest miss: 3.5 points for the line, 0.7 for the frozen form. No quartile of the frozen form is more than 2 standard errors off.

| First-season far-off chase rate | Mean | Pairs | Line | Frozen form | Coin flips |
|---|---:|---:|---:|---:|---:|
| Quartile 1 | 14.3% | 190 | -3.0 ± 0.8 | -0.1 ± 0.7 | 0.5 |
| Quartile 2 | 18.3% | 188 | -0.1 ± 0.7 | +0.5 ± 0.7 | 0.5 |
| Quartile 3 | 21.3% | 189 | -0.3 ± 0.6 | -1.0 ± 0.6 | 0.4 |
| Quartile 4 | 27.5% | 189 | +3.5 ± 0.5 | +0.6 ± 0.5 | 0.4 |

Largest miss: 3.5 points for the line, 1.0 for the frozen form. No quartile of the frozen form is more than 2 standard errors off.

These are the two splits that suggested the extra terms, so a smaller miss here is expected and is not evidence of its own.

## The four earlier frozen files

Step 19's retrospective files hold the card leaks a hitter was shown, not step 16's. The form is refit on pairs that end by the frozen season and scored on step 20's actual excess with the 2027 rule. The hitters and seasons overlap the pairs above, so this checks the card leaks, not new data. The rule was written before this table was made; its two conditions were not changed after it.

| Frozen | Scored on | Hitters | Difference, weighted (80%) | Difference, unweighted | The rule says | 80% interval covers |
|---|---|---:|---:|---:|---|---:|
| 2022 | 2023 | 159 | -6.2 [-11.0, -1.6] | -5.4 | replace | 80% |
| 2023 | 2024 | 161 | -3.6 [-7.1, -0.2] | +0.2 | drop | 78% |
| 2024 | 2025 | 160 | -3.1 [-6.5, +0.3] | -6.6 | drop | 79% |
| 2025 | 2026 | 160 | -0.4 [-5.1, +4.4] | -3.3 | drop | 79% |

The rule would have passed in 1 of 4.

Only hitters who qualified again and saw 10 or more pitches in the same cells can be scored: 159 to 161 from each earlier file, against 229 frozen here. The pairs above are cut the same way, so none of this speaks for hitters who dropped out.

## The 80% interval

Prediction ± 1.2816 x sqrt(0.003352 + 0.25095 / n), from the misses of the fitted pairs. Forward, it covered 80% of 613 pairs (2023: 83%, 2024: 76%, 2025: 80%, 2026: 82%), and 79% of the hitters in the four earlier frozen files. For the 2026 hitters it runs ± 8 to 19 points (median 10), against a typical difference between the two predictions of 1.7. It is about the measured excess of a hitter who qualifies again and sees 10 or more pitches in the same cells.

## What is frozen

`leak_challenger_2026.csv`: 229 hitters, frozen 2026-12-21 from commit b3b9e0d.

    w = n / (n + 30)
    next = -3.46 points + w x excess + (1 - w) x 0.8684 x (far-off chase rate - league's)

The line on the same hitters: +5.1 points on average; this: +5.3. They differ by more than 2 points for 99 of the 229; the largest gaps are Alejandro Kirk (+24.1 by the line, +8.4 by this), Jared Triolo (+14.1 by the line, +2.9 by this), Max Muncy (+14.7 by the line, +4.0 by this).

## How 2027 decides

Written before any 2027 pitch, after seeing 2021 to 2026, and applied once, when the 2027 regular season is complete: a run on part of it decides nothing. On the hitters step 20 scores, with step 20's actual excess, the challenger takes over the cards' targets from 2028 only if its squared error weighted by 2027 pitches is below the line's with the 80% interval of the difference wholly below zero, and its unweighted error is below the line's too. Otherwise it is dropped. Step 20's pass criterion for the line is separate and unchanged. `python scripts/29_freeze_leak_challenger.py --score` applies it.

On made-up seasons of 160 hitters drawn from the four earlier files, the rule passes 44% of the time if 2027 is like the four together, 19% if it is like 2026, and 11% if the form is truly no better. So a real gain of the average size can still be missed in one season, and a drop would not prove the line is better.
