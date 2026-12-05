# Is one shrinkage factor on the total right for Chase+?

Qualified hitter-seasons, 2021-2026, from `scripts/27_check_shrinkage.py`. Step 04 pulls a hitter's whole Chase+ toward the season mean by one factor. This rebuilds that number and eight other estimators from the priced pitch file and scores each on games it was not fit on. Errors are in runs per 600 PA; standard errors and intervals resample whole hitters.

This script's rebuild of step 04's headline differs from the saved column by at most 2e-13 points, and of `chase_plus_two_part` by at most 2e-13.

## The verdict

**ADOPT** for the two-part shrinkage (choices and contact shrunk together): A1, A2 and A3 all hold.

The rule was set on these same seasons with the results in view. It is a decision rule, not a pre-registration, and rerunning it on the same pitches confirms nothing. The one test it could not have shaped is the 2027 fold at the end of this file.

The verdict is for this run alone: Chase+ and xChase+ are checked separately and need not agree. Step 04's headline is the one factor on the total in both runs whatever is printed here (`SHRINKAGE_METHOD` in `scripts/chase_model.py`), and the two-part number is saved beside it.

| Method | A1 split halves | A2 next season (qualified both / 100 PA) | A3 calibration vs today's | Verdict | Decided by |
|---|---|---|---|---|---|
| Unshrunk | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails |
| Today's tau, random-effects target | holds | holds (holds / holds) | fails | KEEP BESIDE | A1 holds, A3 (calibration) fails |
| Count groups shrunk separately, summed | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails |
| Choices and contact shrunk separately, summed | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails |
| Raw choices plus shrunk contact | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails |
| Count groups shrunk together | holds | fails (fails / fails) | fails | KEEP BESIDE | A1 holds, A2 (next season) and A3 (calibration) fail |
| Choices and contact shrunk together (two-part) | holds | holds (holds / holds) | holds | ADOPT | A1, A2 and A3 all hold |
| Count x mechanism shrunk together (four parts) | holds | holds (holds / holds) | fails | KEEP BESIDE | A1 holds, A3 (calibration) fails |

A1: lower mean squared error on split halves, the 95% interval excludes zero, better in at least 5 of 6 seasons. A2: lower mean squared error next season, and the interval excludes zero or it is better in at least 4 of 5 season pairs, on both samples. A3: at none of four places is the miss larger than today's by more than 2 standard errors of the difference, and the four squared misses add up to less than today's. ADOPT needs all three, KEEP BESIDE needs A1, DROP is A1 failing. Offense is reported below and is not a gate.

## This season's level: games the fit did not see

### Split halves (fit on half the games, score the other half)

3188 hitter-folds, 571 hitters. Today's mean squared error 72.49, of which 47.81 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 95.78 | +32.1% | +19.55 to +27.44 | 0 of 6 | +94.3% | 0.53 | -0.00 | -0.05 |
| Today's: one factor on the total | 72.49 |  |  |  |  | 0.96 | -0.17 |  |
| Today's tau, random-effects target | 72.37 | -0.2% | -0.19 to -0.05 | 6 of 6 | -0.5% | 0.96 | -0.07 |  |
| Count groups shrunk separately, summed | 72.18 | -0.4% | -1.57 to +0.99 | 3 of 6 | -1.3% | 1.22 | +0.14 | 0.57 |
| Choices and contact shrunk separately, summed | 70.78 | -2.4% | -4.42 to +0.94 | 4 of 6 | -6.9% | 0.80 | +1.85 | 0.69 |
| Raw choices plus shrunk contact | 76.28 | +5.2% | +0.78 to +6.91 | 0 of 6 | +15.3% | 0.70 | +1.99 | 0.50 |
| Count groups shrunk together | 71.34 | -1.6% | -2.10 to -0.24 | 5 of 6 | -4.7% | 0.94 | +0.38 | 0.84 |
| Choices and contact shrunk together (two-part) | 66.18 | -8.7% | -8.59 to -4.17 | 6 of 6 | -25.6% | 0.94 | +1.02 | 0.92 |
| Count x mechanism shrunk together (four parts) | 66.13 | -8.8% | -9.21 to -3.68 | 6 of 6 | -25.8% | 0.92 | +1.96 | 0.90 |

### Fit on two thirds of the games, score the remaining third

4782 hitter-folds, 571 hitters. Today's mean squared error 94.67, of which 72.19 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 109.56 | +15.7% | +12.76 to +16.98 | 0 of 6 | +66.2% | 0.60 | -0.03 | -0.06 |
| Today's: one factor on the total | 94.67 |  |  |  |  | 0.96 | -0.28 |  |
| Today's tau, random-effects target | 94.51 | -0.2% | -0.23 to -0.08 | 5 of 6 | -0.7% | 0.96 | -0.16 |  |
| Count groups shrunk separately, summed | 94.38 | -0.3% | -1.36 to +0.76 | 3 of 6 | -1.3% | 1.20 | -0.11 | 0.56 |
| Choices and contact shrunk separately, summed | 91.93 | -2.9% | -4.70 to -0.72 | 6 of 6 | -12.2% | 0.82 | +1.46 | 0.72 |
| Raw choices plus shrunk contact | 95.38 | +0.7% | -1.51 to +3.03 | 2 of 6 | +3.1% | 0.74 | +1.56 | 0.55 |
| Count groups shrunk together | 93.30 | -1.4% | -2.01 to -0.75 | 6 of 6 | -6.1% | 0.96 | +0.15 | 0.97 |
| Choices and contact shrunk together (two-part) | 88.50 | -6.5% | -7.90 to -4.41 | 6 of 6 | -27.4% | 0.95 | +0.72 | 0.96 |
| Count x mechanism shrunk together (four parts) | 87.25 | -7.8% | -9.49 to -5.35 | 6 of 6 | -33.0% | 0.95 | +1.45 | 0.94 |

### Fit on three quarters of the games, score the remaining quarter

6376 hitter-folds, 571 hitters. Today's mean squared error 117.08, of which 97.04 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 128.93 | +10.1% | +10.23 to +13.65 | 0 of 6 | +59.1% | 0.63 | -0.05 | -0.04 |
| Today's: one factor on the total | 117.08 |  |  |  |  | 0.97 | -0.33 |  |
| Today's tau, random-effects target | 116.89 | -0.2% | -0.26 to -0.12 | 6 of 6 | -1.0% | 0.97 | -0.20 |  |
| Count groups shrunk separately, summed | 117.13 | +0.0% | -0.92 to +1.00 | 2 of 6 | +0.2% | 1.19 | -0.21 | 0.47 |
| Choices and contact shrunk separately, summed | 115.10 | -1.7% | -3.84 to -0.16 | 6 of 6 | -9.9% | 0.82 | +1.30 | 0.67 |
| Raw choices plus shrunk contact | 118.15 | +0.9% | -1.01 to +3.11 | 1 of 6 | +5.3% | 0.75 | +1.39 | 0.52 |
| Count groups shrunk together | 116.06 | -0.9% | -1.66 to -0.41 | 6 of 6 | -5.1% | 0.96 | +0.07 | 0.85 |
| Choices and contact shrunk together (two-part) | 111.99 | -4.4% | -6.68 to -3.58 | 6 of 6 | -25.4% | 0.95 | +0.61 | 0.89 |
| Count x mechanism shrunk together (four parts) | 110.54 | -5.6% | -8.55 to -4.68 | 6 of 6 | -32.6% | 0.94 | +1.27 | 0.91 |

### Chronological halves (first half of the games against the second)

3188 hitter-folds, 571 hitters. Today's mean squared error 88.82, of which 56.23 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 122.93 | +38.4% | +29.75 to +38.69 | 0 of 6 | +104.6% | 0.47 | +0.00 | -0.10 |
| Today's: one factor on the total | 88.82 |  |  |  |  | 0.90 | -0.22 |  |
| Today's tau, random-effects target | 88.68 | -0.2% | -0.25 to -0.03 | 5 of 6 | -0.4% | 0.90 | -0.08 |  |
| Count groups shrunk separately, summed | 87.84 | -1.1% | -2.43 to +0.39 | 5 of 6 | -3.0% | 1.16 | +0.05 | 0.69 |
| Choices and contact shrunk separately, summed | 88.80 | -0.0% | -2.77 to +2.77 | 4 of 6 | -0.1% | 0.75 | +1.82 | 0.63 |
| Raw choices plus shrunk contact | 96.83 | +9.0% | +4.70 to +11.43 | 0 of 6 | +24.6% | 0.64 | +1.98 | 0.41 |
| Count groups shrunk together | 87.69 | -1.3% | -2.15 to -0.13 | 4 of 6 | -3.5% | 0.88 | +0.39 | 0.79 |
| Choices and contact shrunk together (two-part) | 83.18 | -6.4% | -8.02 to -3.31 | 6 of 6 | -17.3% | 0.88 | +0.98 | 0.89 |
| Count x mechanism shrunk together (four parts) | 83.06 | -6.5% | -8.76 to -2.82 | 6 of 6 | -17.7% | 0.88 | +1.94 | 0.84 |

Slope is the scored games' raw value regressed on the prediction: 1 is calibrated, above 1 over-shrunk, below 1 under-shrunk. The percentage against today's depends on how noisy the scored sample is (a half, a third, a quarter of a season); the error with the target's own noise taken out does not, and is the figure to quote.

**Error variance of the two-part number against today's, target noise out:** -26%, -27%, -25%, -17% across the four designs above. The fitted model's own figure for a full season is -28% (posterior variance), and the median plus-or-minus goes from 10.7 to 9.1 points.

Split halves again with each half on its own pitches-per-PA scale instead of the full season's: two-part against today's -8.6% (interval -8.54 to -4.10).

## Calibration: where each number misses

Mean of (held-out raw value minus prediction), runs per 600 PA, standard error in brackets. Positive means the hitters there did better than the number said.

### Split halves (fit on half the games, score the other half)

| Method | Its own top 15 | Its own bottom 15 | The most selective tenth | The heaviest-chasing tenth | Sum of squared misses |
|---|---|---|---|---|---|
| Unshrunk | -9.67 (0.87) | +10.21 (0.86) | -1.69 (0.37) | +1.30 (0.40) | 202.25 |
| Today's: one factor on the total | +0.00 (0.72) | +2.05 (0.90) | +3.05 (0.39) | -3.95 (0.54) | 29.08 |
| Today's tau, random-effects target | +0.08 (0.72) | +2.19 (0.90) | +3.12 (0.39) | -3.84 (0.54) | 29.29 |
| Count groups shrunk separately, summed | +2.95 (0.63) | -0.32 (0.90) | +4.57 (0.42) | -4.60 (0.61) | 50.88 |
| Choices and contact shrunk separately, summed | -0.91 (0.64) | +6.27 (0.85) | +0.88 (0.39) | +4.24 (0.55) | 58.95 |
| Raw choices plus shrunk contact | -2.70 (0.62) | +8.46 (0.83) | -0.74 (0.40) | +6.37 (0.56) | 120.13 |
| Count groups shrunk together | +0.58 (0.62) | +2.93 (0.88) | +2.94 (0.39) | -2.69 (0.54) | 24.78 |
| Choices and contact shrunk together (two-part) | +0.32 (0.61) | +2.99 (0.86) | +1.63 (0.41) | +1.67 (0.57) | 14.49 |
| Count x mechanism shrunk together (four parts) | +1.09 (0.55) | +3.74 (0.84) | +1.95 (0.40) | +3.44 (0.52) | 30.76 |

### Chronological halves (first half of the games against the second)

| Method | Its own top 15 | Its own bottom 15 | The most selective tenth | The heaviest-chasing tenth | Sum of squared misses |
|---|---|---|---|---|---|
| Unshrunk | -10.77 (1.09) | +12.51 (0.89) | -3.34 (0.45) | +2.56 (0.54) | 290.10 |
| Today's: one factor on the total | -0.12 (0.79) | +3.09 (0.81) | +1.92 (0.43) | -3.34 (0.62) | 24.43 |
| Today's tau, random-effects target | -0.00 (0.79) | +3.22 (0.81) | +2.04 (0.43) | -3.17 (0.62) | 24.63 |
| Count groups shrunk separately, summed | +2.42 (0.73) | +0.40 (0.80) | +3.53 (0.47) | -4.22 (0.68) | 36.31 |
| Choices and contact shrunk separately, summed | -1.40 (0.77) | +6.08 (0.78) | -0.22 (0.42) | +4.61 (0.59) | 60.22 |
| Raw choices plus shrunk contact | -3.98 (0.80) | +10.17 (0.83) | -2.18 (0.44) | +7.04 (0.58) | 173.64 |
| Count groups shrunk together | -0.19 (0.69) | +3.27 (0.81) | +1.82 (0.45) | -2.10 (0.62) | 18.45 |
| Choices and contact shrunk together (two-part) | -0.16 (0.75) | +2.98 (0.80) | +0.48 (0.44) | +2.09 (0.61) | 13.50 |
| Count x mechanism shrunk together (four parts) | +0.04 (0.74) | +4.79 (0.76) | +1.04 (0.46) | +3.86 (0.60) | 38.95 |

**Both numbers overstate how bad their own bottom 15 are, and the two-part number more on split halves.** On split halves today's bottom 15 did +2.05 runs (+5.7 points, SE 0.90 runs) better than it said, the two-part number's +2.99 (+8.2 points, SE 0.86). On chronological halves: +3.09 and +2.98. The bottom of the board is where the coaching profiles and the biggest-losses list pick hitters.

## The limitation: one factor does not know chase rate

Hitters sorted by the fit sample's chase rate. Applied is how far today's shrinkage moved the tenth toward the mean; the miss is what the held-out games say was too much (heaviest chasers, negative: they did worse than the number said) or too little.

| Fit on | End | Applied, runs | Today's miss, runs (SE) | Today's miss, points (SE) | Share of the pull not backed | Two-part miss, runs (SE) | Share of today's miss removed |
|---|---|---|---|---|---|---|---|
| half a season | heaviest-chasing tenth | +5.25 | -3.95 (0.54) | -10.6 (1.4) | 0.75 | +1.67 (0.57) | 58% |
| half a season | most selective tenth | -4.74 | +3.05 (0.39) | +8.2 (1.0) | 0.64 | +1.63 (0.41) | 47% |
| two thirds | heaviest-chasing tenth | +4.50 | -3.91 (0.43) | -10.4 (1.2) | 0.87 | +1.05 (0.49) | 73% |
| two thirds | most selective tenth | -3.80 | +2.58 (0.30) | +7.0 (0.8) | 0.68 | +1.37 (0.33) | 47% |
| three quarters | heaviest-chasing tenth | +4.39 | -3.65 (0.40) | -9.8 (1.1) | 0.83 | +1.00 (0.49) | 73% |
| three quarters | most selective tenth | -3.47 | +2.34 (0.30) | +6.4 (0.8) | 0.68 | +1.20 (0.33) | 49% |

A full season cannot be scored against itself. Three readings of it, none a direct measurement: (a) the miss at half and three quarters of a season continued in a straight line to a whole one; (b) the full-season pull at each end times the share of the pull not backed at three quarters; (c) how far the fitted two-part model moves that tenth on full seasons (two-part minus headline, which includes the level difference between the two targets, -2.1 points on average).

| End | Full-season pull, points | (a) trend, points | (b) share, points | (c) two-part model, points |
|---|---|---|---|---|
| heaviest-chasing tenth | +9.7 | -9.0 | -8.1 | -11.0 |
| most selective tenth | -7.4 | +4.4 | +5.0 | +2.5 |

Sorted by the number itself: on split halves today's own top 15 miss by +0.00 runs (SE 0.72) and its own bottom 15 by +2.05 (SE 0.90). The bottom 15 miss is more than 2 standard errors from zero (0.0 at the top, 2.3 at the bottom), so the one factor is not right at its own extremes either, though the miss by chase rate is larger.

## Next season

### Next season, hitters qualified in both

941 pairs, 369 hitters, 5 season pairs. Today's mean squared error 46.62.

| Method | MSE | vs today's | 95% interval of the difference | Pairs better | Slope | Next season sides with this much of the move |
|---|---|---|---|---|---|---|
| Unshrunk | 54.79 | +17.5% | +5.90 to +10.51 | 0 of 5 | 0.66 | -0.14 |
| Today's: one factor on the total | 46.62 |  |  |  | 0.92 |  |
| Today's tau, random-effects target | 46.46 | -0.4% | -0.28 to -0.05 | 5 of 5 | 0.92 |  |
| Count groups shrunk separately, summed | 46.38 | -0.5% | -1.29 to +0.83 | 3 of 5 | 1.09 | 0.57 |
| Choices and contact shrunk separately, summed | 47.60 | +2.1% | -1.62 to +3.63 | 1 of 5 | 0.78 | 0.50 |
| Raw choices plus shrunk contact | 50.13 | +7.5% | +0.53 to +6.55 | 1 of 5 | 0.73 | 0.39 |
| Count groups shrunk together | 46.73 | +0.2% | -0.79 to +0.98 | 3 of 5 | 0.90 | 0.41 |
| Choices and contact shrunk together (two-part) | 44.63 | -4.3% | -4.16 to +0.12 | 5 of 5 | 0.89 | 0.72 |
| Count x mechanism shrunk together (four parts) | 44.09 | -5.4% | -5.16 to -0.03 | 4 of 5 | 0.87 | 0.73 |

### Next season, second season open to 100 PA, weighted by its pitches

1204 pairs, 464 hitters, 5 season pairs. Today's mean squared error 49.90.

| Method | MSE | vs today's | 95% interval of the difference | Pairs better | Slope | Next season sides with this much of the move |
|---|---|---|---|---|---|---|
| Unshrunk | 57.73 | +15.7% | +5.61 to +10.24 | 0 of 5 | 0.67 | -0.09 |
| Today's: one factor on the total | 49.90 |  |  |  | 0.94 |  |
| Today's tau, random-effects target | 49.68 | -0.4% | -0.33 to -0.10 | 5 of 5 | 0.94 |  |
| Count groups shrunk separately, summed | 49.83 | -0.1% | -1.16 to +0.97 | 2 of 5 | 1.11 | 0.48 |
| Choices and contact shrunk separately, summed | 50.04 | +0.3% | -2.19 to +2.65 | 1 of 5 | 0.80 | 0.52 |
| Raw choices plus shrunk contact | 52.43 | +5.1% | -0.00 to +5.38 | 1 of 5 | 0.74 | 0.41 |
| Count groups shrunk together | 49.58 | -0.6% | -1.13 to +0.50 | 2 of 5 | 0.92 | 0.55 |
| Choices and contact shrunk together (two-part) | 47.43 | -5.0% | -4.48 to -0.35 | 4 of 5 | 0.90 | 0.73 |
| Count x mechanism shrunk together (four parts) | 46.59 | -6.6% | -5.73 to -0.69 | 4 of 5 | 0.89 | 0.75 |

A move away from today's number pays for itself next season only if next season sides with more than half of it (break-even 0.5). Within a season the held-out games side with 0.92 of the two-part move; next season with 0.72. Less of the move carries into next season than holds within one, but it stays past break-even and gate A2 holds (hitters qualified in both: -4.3% in mean squared error, interval of the difference -4.16 to +0.12, better in 5 of 5 season pairs; the 100 PA sample: -5.0% in mean squared error, interval of the difference -4.48 to -0.35, better in 4 of 5 season pairs).

## The shrink target

Chase+ points. Today's target is the 1/SE^2-weighted mean of the qualified hitters. Heavy chasers have larger standard errors, so they count for less and the target sits above the plain mean. The random-effects mean (weights 1/(SE^2 + tau^2)) is what the two-part prior uses.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Qualified hitters, plain mean of raw | 103.5 | 101.8 | 100.7 | 101.6 | 101.7 | 103.4 |
| Random-effects mean, today's tau | 103.9 | 102.6 | 101.3 | 101.8 | 102.1 | 103.7 |
| Today's target (1/SE^2 weights) | 105.1 | 104.1 | 103.4 | 102.4 | 103.0 | 104.8 |
| Two-part target (sum of the prior means) | 101.9 | 100.6 | 99.6 | 100.2 | 100.4 | 102.3 |
| Mean of the headline | 104.3 | 103.1 | 101.8 | 102.0 | 102.3 | 104.0 |
| Mean of the two-part number | 101.9 | 100.6 | 99.6 | 100.2 | 100.4 | 102.3 |
| Mean of (two-part minus headline) | -2.31 | -2.43 | -2.29 | -1.75 | -1.94 | -1.70 |
| r(standard error, raw value) | -0.13 | -0.29 | -0.26 | -0.10 | -0.16 | -0.18 |

On split halves today's number sits 0.17 runs above the other half on average (mean miss -0.17, SE 0.16). Moving only the target to the random-effects mean brings that to -0.07 and changes the mean squared error by -0.2% (better in 10 of 12 folds, 6 of 6 seasons). The two-part number's shift from the headline carries this level difference as well as the choices-and-contact effect.

## Shape of the spread between hitters

A normal prior is symmetric. Skewness and excess kurtosis of (raw minus the random-effects mean) / sqrt(SE^2 + tau^2), and of the two parts scaled the same way; with about 265 hitters a season the standard error of a skewness is about 0.15.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mean |
|---|---|---|---|---|---|---|---|
| Skewness, total | +0.29 | -0.04 | +0.03 | +0.11 | +0.02 | -0.16 | +0.04 |
| Skewness, choices | -0.16 | -0.12 | -0.05 | -0.13 | -0.28 | -0.09 | -0.14 |
| Skewness, contact | +0.09 | -0.02 | +0.11 | +0.15 | -0.10 | +0.11 | +0.06 |
| Excess kurtosis, total | +0.19 | -0.47 | -0.37 | -0.29 | -0.31 | +0.44 | -0.13 |
| tau, heavier-chasing half (runs) | 3.68 | 4.28 | 5.61 | 4.66 | 4.83 | 6.02 | 4.85 |
| tau, lighter-chasing half (runs) | 5.88 | 5.51 | 6.66 | 5.27 | 5.58 | 5.41 | 5.72 |

A positive skew is a shorter tail below the mean than above it. A normal prior would then believe a very low raw number too readily and the lowest hitters would come out too low, which is the direction of the bottom-15 miss; a negative skew works the other way. The total's skewness averages +0.04 over the seasons, the choices part -0.14 and the contact part +0.06. The largest single-season value of the three is +0.29, against a standard error of about 0.15, and no skewed prior was fitted here. The two tau rows fit the spread between hitters separately on the heavier- and the lighter-chasing half of each season (each is smaller than the whole season's, since the split removes the difference between the halves).

## The fitted two-part prior

Runs per 600 PA. Reliability is the prior variance over itself plus the median hitter's sampling variance.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Spread between hitters, choices | 8.35 | 7.88 | 9.04 | 7.58 | 7.74 | 8.69 |
| Spread between hitters, contact | 4.25 | 3.99 | 4.28 | 4.25 | 4.31 | 4.72 |
| Correlation of the two | -0.52 | -0.43 | -0.31 | -0.41 | -0.31 | -0.46 |
| Median sampling SD, choices | 2.26 | 2.10 | 2.23 | 2.16 | 2.21 | 2.33 |
| Median sampling SD, contact | 4.18 | 4.16 | 4.20 | 4.04 | 3.94 | 4.31 |
| Reliability, choices | 0.93 | 0.93 | 0.94 | 0.93 | 0.92 | 0.93 |
| Reliability, contact | 0.51 | 0.48 | 0.51 | 0.53 | 0.54 | 0.55 |
| Reliability, total (today's tau) | 0.70 | 0.69 | 0.76 | 0.69 | 0.73 | 0.73 |

## How far each number sits from today's (full seasons)

Chase+ points, mean of the seasons unless marked.

| Method | Mean move | SD of the move | Largest move (any season) | Lowest Spearman | Moved 5+ points (a season) | Rank moved 10+ places | Heaviest-chasing tenth | Most selective tenth | Median plus-or-minus |
|---|---|---|---|---|---|---|---|---|---|
| Unshrunk | -0.79 | 7.10 | 42.2 | 0.997 | 118 | 17 | -9.7 | +7.4 | 12.6 |
| Today's tau, random-effects target | -0.36 | 0.09 | 1.0 | 1.000 | 0 | 0 | -0.4 | -0.3 |  |
| Count groups shrunk separately, summed | -0.05 | 3.13 | 13.6 | 0.987 | 30 | 44 | +2.9 | -3.2 |  |
| Choices and contact shrunk separately, summed | -3.65 | 7.58 | 42.8 | 0.911 | 108 | 172 | -16.7 | +4.6 |  |
| Raw choices plus shrunk contact | -3.83 | 9.06 | 52.2 | 0.898 | 133 | 178 | -19.7 | +6.9 |  |
| Count groups shrunk together | -0.79 | 2.59 | 19.7 | 0.982 | 20 | 74 | -1.8 | +0.3 | 10.4 |
| Choices and contact shrunk together (two-part) | -2.07 | 6.18 | 29.3 | 0.906 | 88 | 171 | -11.0 | +2.5 | 9.1 |
| Count x mechanism shrunk together (four parts) | -3.39 | 7.53 | 35.7 | 0.888 | 123 | 185 | -13.9 | +2.0 | 8.2 |

## Repeatability, chase rate and offense (reported, not a gate)

Mean of the seasons. Offense is step 05's runs per 600 PA: the same season without plate appearances ending on a chased ball in play, and the next season's.

| Method | Year-to-year r | The part beyond chase rate, r | r with next season's raw | R squared with chase rate (range) | r with same-season offense | r with next season's offense |
|---|---|---|---|---|---|---|
| Unshrunk | 0.652 | 0.403 | 0.652 | 0.49-0.63 | 0.277 | 0.227 |
| Today's: one factor on the total | 0.649 | 0.403 | 0.649 | 0.49-0.62 | 0.272 | 0.224 |
| Today's tau, random-effects target | 0.651 | 0.405 | 0.650 | 0.49-0.62 | 0.272 | 0.224 |
| Count groups shrunk separately, summed | 0.652 | 0.392 | 0.649 | 0.51-0.64 | 0.264 | 0.222 |
| Choices and contact shrunk separately, summed | 0.774 | 0.379 | 0.673 | 0.76-0.85 | 0.252 | 0.211 |
| Raw choices plus shrunk contact | 0.781 | 0.378 | 0.671 | 0.78-0.87 | 0.250 | 0.208 |
| Count groups shrunk together | 0.657 | 0.383 | 0.648 | 0.52-0.65 | 0.264 | 0.223 |
| Choices and contact shrunk together (two-part) | 0.771 | 0.378 | 0.672 | 0.76-0.85 | 0.249 | 0.209 |
| Count x mechanism shrunk together (four parts) | 0.812 | 0.523 | 0.688 | 0.77-0.86 | 0.228 | 0.195 |

The unshrunk number has the highest correlation with offense in the table, so this column cannot tell a good shrinkage from a bad one. The contact part carries general hitting ability; an estimator that discounts its noise moves toward chase rate and away from offense. How far Chase+ should be allowed to move toward chase rate is a choice about what the stat is for, not something this check can settle.

## The 2027 fold (written 2026-12-05, before any 2027 pitch)

Fit on 2026, score 2027's raw value (hitters qualified in both, and the 100 PA sample weighted by second-season pitches); fit on one half of 2027's games, score the other, both directions. The same gates on that fold alone: A1 on its split halves (lower error, interval excluding zero), A2 lower error on both next-season samples, A3 as above. ADOPT is supported if all three hold, KEEP BESIDE if A1 holds and another fails, DROP if A1 fails.

**Status: waiting for 2027.**
