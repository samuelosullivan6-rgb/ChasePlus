# Is one shrinkage factor on the total right for xChase+?

Qualified hitter-seasons, 2021-2026, from `scripts/27_check_shrinkage.py`. Step 04 pulls a hitter's whole xChase+ toward the season mean by one factor. This rebuilds that number and eight other estimators from the priced pitch file and scores each on games it was not fit on. Errors are in runs per 600 PA; standard errors and intervals resample whole hitters.

This script's rebuild of step 04's headline differs from the saved column by at most 1e-13 points, and of `xchase_plus_two_part` by at most 2e-13.

## The verdict

**KEEP BESIDE** for the two-part shrinkage (choices and contact shrunk together): A1 holds, A2 (next season) fails.

The rule was set on these same seasons with the results in view. It is a decision rule, not a pre-registration, and rerunning it on the same pitches confirms nothing. The one test it could not have shaped is the 2027 fold at the end of this file.

The verdict is for this run alone: Chase+ and xChase+ are checked separately and need not agree. Step 04's headline is the one factor on the total in both runs whatever is printed here (`SHRINKAGE_METHOD` in `scripts/chase_model.py`), and the two-part number is saved beside it.

| Method | A1 split halves | A2 next season (qualified both / 100 PA) | A3 calibration vs today's | Verdict | Decided by |
|---|---|---|---|---|---|
| Unshrunk | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails |
| Today's tau, random-effects target | holds | holds (holds / holds) | fails | KEEP BESIDE | A1 holds, A3 (calibration) fails |
| Count groups shrunk separately, summed | fails | fails (holds / fails) | fails | DROP | A1 (split halves) fails |
| Choices and contact shrunk separately, summed | holds | fails (fails / fails) | fails | KEEP BESIDE | A1 holds, A2 (next season) and A3 (calibration) fail |
| Raw choices plus shrunk contact | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails |
| Count groups shrunk together | holds | fails (fails / holds) | holds | KEEP BESIDE | A1 holds, A2 (next season) fails |
| Choices and contact shrunk together (two-part) | holds | fails (fails / fails) | holds | KEEP BESIDE | A1 holds, A2 (next season) fails |
| Count x mechanism shrunk together (four parts) | holds | fails (fails / fails) | holds | KEEP BESIDE | A1 holds, A2 (next season) fails |

A1: lower mean squared error on split halves, the 95% interval excludes zero, better in at least 5 of 6 seasons. A2: lower mean squared error next season, and the interval excludes zero or it is better in at least 4 of 5 season pairs, on both samples. A3: at none of four places is the miss larger than today's by more than 2 standard errors of the difference, and the four squared misses add up to less than today's. ADOPT needs all three, KEEP BESIDE needs A1, DROP is A1 failing. Offense is reported below and is not a gate.

## This season's level: games the fit did not see

### Split halves (fit on half the games, score the other half)

3188 hitter-folds, 571 hitters. Today's mean squared error 48.11, of which 28.47 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 58.49 | +21.6% | +8.34 to +12.66 | 0 of 6 | +52.9% | 0.65 | +0.00 | -0.05 |
| Today's: one factor on the total | 48.11 |  |  |  |  | 0.97 | -0.42 |  |
| Today's tau, random-effects target | 47.87 | -0.5% | -0.33 to -0.14 | 6 of 6 | -1.2% | 0.97 | -0.23 |  |
| Count groups shrunk separately, summed | 47.95 | -0.3% | -1.13 to +0.75 | 2 of 6 | -0.8% | 1.19 | -0.54 | 0.58 |
| Choices and contact shrunk separately, summed | 46.00 | -4.4% | -3.43 to -0.79 | 5 of 6 | -10.8% | 0.85 | +0.94 | 0.72 |
| Raw choices plus shrunk contact | 50.44 | +4.8% | +0.79 to +3.94 | 0 of 6 | +11.9% | 0.73 | +1.08 | 0.45 |
| Count groups shrunk together | 46.42 | -3.5% | -2.35 to -1.11 | 6 of 6 | -8.6% | 0.97 | -0.19 | 0.95 |
| Choices and contact shrunk together (two-part) | 43.93 | -8.7% | -5.45 to -3.00 | 6 of 6 | -21.3% | 0.96 | +0.34 | 0.95 |
| Count x mechanism shrunk together (four parts) | 42.11 | -12.5% | -7.69 to -4.46 | 6 of 6 | -30.6% | 0.95 | +0.79 | 0.89 |

### Fit on two thirds of the games, score the remaining third

4782 hitter-folds, 571 hitters. Today's mean squared error 57.46, of which 43.02 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 62.98 | +9.6% | +4.63 to +6.39 | 0 of 6 | +38.2% | 0.73 | -0.02 | 0.02 |
| Today's: one factor on the total | 57.46 |  |  |  |  | 0.99 | -0.39 |  |
| Today's tau, random-effects target | 57.25 | -0.4% | -0.28 to -0.13 | 6 of 6 | -1.4% | 0.99 | -0.22 |  |
| Count groups shrunk separately, summed | 57.85 | +0.7% | -0.29 to +1.07 | 1 of 6 | +2.8% | 1.18 | -0.54 | 0.40 |
| Choices and contact shrunk separately, summed | 55.78 | -2.9% | -2.55 to -0.75 | 6 of 6 | -11.6% | 0.87 | +0.72 | 0.71 |
| Raw choices plus shrunk contact | 58.50 | +1.8% | +0.01 to +2.13 | 0 of 6 | +7.3% | 0.78 | +0.82 | 0.47 |
| Count groups shrunk together | 56.41 | -1.8% | -1.50 to -0.63 | 6 of 6 | -7.3% | 0.99 | -0.22 | 0.85 |
| Choices and contact shrunk together (two-part) | 54.44 | -5.2% | -3.82 to -2.17 | 6 of 6 | -20.9% | 0.98 | +0.21 | 0.92 |
| Count x mechanism shrunk together (four parts) | 53.01 | -7.7% | -5.48 to -3.38 | 6 of 6 | -30.8% | 0.97 | +0.63 | 0.86 |

### Fit on three quarters of the games, score the remaining quarter

6376 hitter-folds, 571 hitters. Today's mean squared error 74.04, of which 57.84 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 79.16 | +6.9% | +4.29 to +5.98 | 0 of 6 | +31.5% | 0.74 | -0.04 | -0.05 |
| Today's: one factor on the total | 74.04 |  |  |  |  | 0.98 | -0.40 |  |
| Today's tau, random-effects target | 73.85 | -0.3% | -0.26 to -0.13 | 6 of 6 | -1.2% | 0.97 | -0.23 |  |
| Count groups shrunk separately, summed | 74.11 | +0.1% | -0.58 to +0.70 | 1 of 6 | +0.4% | 1.15 | -0.55 | 0.54 |
| Choices and contact shrunk separately, summed | 72.46 | -2.1% | -2.37 to -0.80 | 6 of 6 | -9.8% | 0.87 | +0.62 | 0.71 |
| Raw choices plus shrunk contact | 74.83 | +1.1% | -0.12 to +1.67 | 1 of 6 | +4.9% | 0.79 | +0.71 | 0.47 |
| Count groups shrunk together | 72.86 | -1.6% | -1.61 to -0.80 | 6 of 6 | -7.3% | 0.98 | -0.25 | 0.95 |
| Choices and contact shrunk together (two-part) | 71.16 | -3.9% | -3.62 to -2.18 | 6 of 6 | -17.8% | 0.97 | +0.15 | 0.95 |
| Count x mechanism shrunk together (four parts) | 69.62 | -6.0% | -5.44 to -3.44 | 6 of 6 | -27.3% | 0.96 | +0.53 | 0.88 |

### Chronological halves (first half of the games against the second)

3188 hitter-folds, 571 hitters. Today's mean squared error 59.21, of which 33.48 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 75.90 | +28.2% | +14.15 to +19.43 | 0 of 6 | +64.9% | 0.59 | +0.00 | -0.11 |
| Today's: one factor on the total | 59.21 |  |  |  |  | 0.93 | -0.47 |  |
| Today's tau, random-effects target | 58.97 | -0.4% | -0.36 to -0.12 | 6 of 6 | -0.9% | 0.93 | -0.26 |  |
| Count groups shrunk separately, summed | 58.68 | -0.9% | -1.59 to +0.50 | 4 of 6 | -2.0% | 1.15 | -0.60 | 0.66 |
| Choices and contact shrunk separately, summed | 58.00 | -2.0% | -2.49 to +0.16 | 6 of 6 | -4.7% | 0.81 | +0.91 | 0.63 |
| Raw choices plus shrunk contact | 64.86 | +9.6% | +3.84 to +7.61 | 0 of 6 | +22.0% | 0.68 | +1.08 | 0.35 |
| Count groups shrunk together | 57.82 | -2.3% | -2.19 to -0.64 | 6 of 6 | -5.4% | 0.93 | -0.21 | 0.80 |
| Choices and contact shrunk together (two-part) | 55.27 | -6.6% | -5.10 to -2.74 | 6 of 6 | -15.3% | 0.92 | +0.31 | 0.90 |
| Count x mechanism shrunk together (four parts) | 53.88 | -9.0% | -6.87 to -3.78 | 6 of 6 | -20.7% | 0.91 | +0.82 | 0.82 |

Slope is the scored games' raw value regressed on the prediction: 1 is calibrated, above 1 over-shrunk, below 1 under-shrunk. The percentage against today's depends on how noisy the scored sample is (a half, a third, a quarter of a season); the error with the target's own noise taken out does not, and is the figure to quote.

**Error variance of the two-part number against today's, target noise out:** -21%, -21%, -18%, -15% across the four designs above. The fitted model's own figure for a full season is -17% (posterior variance), and the median plus-or-minus goes from 8.8 to 8.1 points.

Split halves again with each half on its own pitches-per-PA scale instead of the full season's: two-part against today's -8.6% (interval -5.41 to -3.00).

## Calibration: where each number misses

Mean of (held-out raw value minus prediction), runs per 600 PA, standard error in brackets. Positive means the hitters there did better than the number said.

### Split halves (fit on half the games, score the other half)

| Method | Its own top 15 | Its own bottom 15 | The most selective tenth | The heaviest-chasing tenth | Sum of squared misses |
|---|---|---|---|---|---|
| Unshrunk | -6.16 (0.71) | +7.55 (0.82) | -1.61 (0.31) | +1.47 (0.36) | 99.68 |
| Today's: one factor on the total | -0.53 (0.62) | +0.85 (0.84) | +1.77 (0.31) | -2.85 (0.43) | 12.23 |
| Today's tau, random-effects target | -0.38 (0.62) | +1.02 (0.84) | +1.93 (0.31) | -2.63 (0.43) | 11.81 |
| Count groups shrunk separately, summed | +1.65 (0.59) | -1.93 (0.82) | +2.89 (0.35) | -3.99 (0.48) | 30.77 |
| Choices and contact shrunk separately, summed | -0.90 (0.57) | +4.35 (0.72) | +0.39 (0.32) | +2.74 (0.43) | 27.40 |
| Raw choices plus shrunk contact | -2.96 (0.61) | +6.85 (0.72) | -1.24 (0.34) | +4.89 (0.46) | 81.11 |
| Count groups shrunk together | -0.34 (0.54) | +0.88 (0.78) | +1.42 (0.33) | -1.90 (0.43) | 6.50 |
| Choices and contact shrunk together (two-part) | +0.25 (0.56) | +1.68 (0.72) | +1.05 (0.34) | +0.81 (0.45) | 4.65 |
| Count x mechanism shrunk together (four parts) | +0.41 (0.55) | +1.93 (0.64) | +1.08 (0.36) | +1.96 (0.44) | 8.90 |

### Chronological halves (first half of the games against the second)

| Method | Its own top 15 | Its own bottom 15 | The most selective tenth | The heaviest-chasing tenth | Sum of squared misses |
|---|---|---|---|---|---|
| Unshrunk | -6.86 (0.78) | +8.96 (0.84) | -2.82 (0.37) | +2.31 (0.44) | 140.56 |
| Today's: one factor on the total | -0.23 (0.58) | +1.30 (0.88) | +0.97 (0.36) | -2.50 (0.50) | 8.94 |
| Today's tau, random-effects target | -0.02 (0.58) | +1.47 (0.88) | +1.17 (0.36) | -2.25 (0.49) | 8.57 |
| Count groups shrunk separately, summed | +1.55 (0.59) | -0.80 (0.88) | +2.20 (0.39) | -3.77 (0.54) | 22.09 |
| Choices and contact shrunk separately, summed | -1.55 (0.60) | +4.83 (0.71) | -0.49 (0.36) | +3.11 (0.46) | 35.69 |
| Raw choices plus shrunk contact | -4.15 (0.67) | +8.14 (0.74) | -2.45 (0.38) | +5.55 (0.47) | 120.26 |
| Count groups shrunk together | -0.74 (0.62) | +2.00 (0.88) | +0.65 (0.39) | -1.56 (0.50) | 7.40 |
| Choices and contact shrunk together (two-part) | -0.67 (0.63) | +2.29 (0.73) | +0.19 (0.38) | +1.16 (0.48) | 7.09 |
| Count x mechanism shrunk together (four parts) | -0.08 (0.56) | +3.06 (0.70) | +0.33 (0.40) | +2.33 (0.49) | 14.87 |

**Both numbers overstate how bad their own bottom 15 are, and the two-part number more on split halves.** On split halves today's bottom 15 did +0.85 runs (+2.3 points, SE 0.84 runs) better than it said, the two-part number's +1.68 (+4.6 points, SE 0.72). On chronological halves: +1.30 and +2.29. The bottom of the board is where the coaching profiles and the biggest-losses list pick hitters.

## The limitation: one factor does not know chase rate

Hitters sorted by the fit sample's chase rate. Applied is how far today's shrinkage moved the tenth toward the mean; the miss is what the held-out games say was too much (heaviest chasers, negative: they did worse than the number said) or too little.

| Fit on | End | Applied, runs | Today's miss, runs (SE) | Today's miss, points (SE) | Share of the pull not backed | Two-part miss, runs (SE) | Share of today's miss removed |
|---|---|---|---|---|---|---|---|
| half a season | heaviest-chasing tenth | +4.32 | -2.85 (0.43) | -7.7 (1.2) | 0.66 | +0.81 (0.45) | 71% |
| half a season | most selective tenth | -3.37 | +1.77 (0.31) | +4.7 (0.8) | 0.52 | +1.05 (0.34) | 41% |
| two thirds | heaviest-chasing tenth | +3.52 | -2.70 (0.30) | -7.2 (0.8) | 0.77 | +0.44 (0.34) | 84% |
| two thirds | most selective tenth | -2.71 | +1.46 (0.24) | +3.9 (0.6) | 0.54 | +0.88 (0.27) | 40% |
| three quarters | heaviest-chasing tenth | +3.30 | -2.59 (0.28) | -7.0 (0.7) | 0.78 | +0.30 (0.35) | 88% |
| three quarters | most selective tenth | -2.44 | +1.32 (0.23) | +3.6 (0.6) | 0.54 | +0.78 (0.27) | 41% |

A full season cannot be scored against itself. Three readings of it, none a direct measurement: (a) the miss at half and three quarters of a season continued in a straight line to a whole one; (b) the full-season pull at each end times the share of the pull not backed at three quarters; (c) how far the fitted two-part model moves that tenth on full seasons (two-part minus headline, which includes the level difference between the two targets, -1.1 points on average).

| End | Full-season pull, points | (a) trend, points | (b) share, points | (c) two-part model, points |
|---|---|---|---|---|
| heaviest-chasing tenth | +7.0 | -6.2 | -5.5 | -6.5 |
| most selective tenth | -5.2 | +2.3 | +2.8 | +1.1 |

Sorted by the number itself: on split halves today's own top 15 miss by -0.53 runs (SE 0.62) and its own bottom 15 by +0.85 (SE 0.84). Both are within 2 standard errors of zero, so at its own extremes the one factor is about right, and the miss is by chase rate, not by the number.

## Next season

### Next season, hitters qualified in both

941 pairs, 369 hitters, 5 season pairs. Today's mean squared error 33.57.

| Method | MSE | vs today's | 95% interval of the difference | Pairs better | Slope | Next season sides with this much of the move |
|---|---|---|---|---|---|---|
| Unshrunk | 38.20 | +13.8% | +3.57 to +5.73 | 0 of 5 | 0.73 | -0.35 |
| Today's: one factor on the total | 33.57 |  |  |  | 0.90 |  |
| Today's tau, random-effects target | 33.46 | -0.3% | -0.20 to -0.02 | 4 of 5 | 0.90 |  |
| Count groups shrunk separately, summed | 33.12 | -1.4% | -1.11 to +0.24 | 4 of 5 | 1.03 | 0.81 |
| Choices and contact shrunk separately, summed | 35.03 | +4.3% | +0.18 to +2.62 | 1 of 5 | 0.81 | 0.29 |
| Raw choices plus shrunk contact | 37.32 | +11.2% | +2.07 to +5.33 | 1 of 5 | 0.75 | 0.16 |
| Count groups shrunk together | 33.59 | +0.1% | -0.69 to +0.75 | 3 of 5 | 0.90 | 0.46 |
| Choices and contact shrunk together (two-part) | 33.28 | -0.9% | -1.28 to +0.68 | 2 of 5 | 0.88 | 0.56 |
| Count x mechanism shrunk together (four parts) | 33.09 | -1.4% | -1.95 to +1.01 | 3 of 5 | 0.87 | 0.58 |

### Next season, second season open to 100 PA, weighted by its pitches

1204 pairs, 464 hitters, 5 season pairs. Today's mean squared error 35.57.

| Method | MSE | vs today's | 95% interval of the difference | Pairs better | Slope | Next season sides with this much of the move |
|---|---|---|---|---|---|---|
| Unshrunk | 39.70 | +11.6% | +3.12 to +5.26 | 0 of 5 | 0.75 | -0.25 |
| Today's: one factor on the total | 35.57 |  |  |  | 0.93 |  |
| Today's tau, random-effects target | 35.42 | -0.4% | -0.24 to -0.06 | 5 of 5 | 0.93 |  |
| Count groups shrunk separately, summed | 35.30 | -0.8% | -0.98 to +0.40 | 3 of 5 | 1.06 | 0.71 |
| Choices and contact shrunk separately, summed | 36.68 | +3.1% | +0.01 to +2.30 | 2 of 5 | 0.83 | 0.31 |
| Raw choices plus shrunk contact | 38.85 | +9.2% | +1.87 to +4.85 | 1 of 5 | 0.77 | 0.19 |
| Count groups shrunk together | 35.28 | -0.8% | -0.97 to +0.44 | 5 of 5 | 0.92 | 0.62 |
| Choices and contact shrunk together (two-part) | 35.19 | -1.1% | -1.32 to +0.56 | 3 of 5 | 0.90 | 0.54 |
| Count x mechanism shrunk together (four parts) | 34.77 | -2.3% | -2.30 to +0.71 | 3 of 5 | 0.89 | 0.59 |

A move away from today's number pays for itself next season only if next season sides with more than half of it (break-even 0.5). Within a season the held-out games side with 0.95 of the two-part move; next season with 0.56. Less of the move carries into next season than holds within one, and gate A2 fails (hitters qualified in both: -0.9% in mean squared error, interval of the difference -1.28 to +0.68, better in 2 of 5 season pairs; the 100 PA sample: -1.1% in mean squared error, interval of the difference -1.32 to +0.56, better in 3 of 5 season pairs): the contact discount is right for this season's level and no clear help to a forecast.

## The shrink target

xChase+ points. Today's target is the 1/SE^2-weighted mean of the qualified hitters. Heavy chasers have larger standard errors, so they count for less and the target sits above the plain mean. The random-effects mean (weights 1/(SE^2 + tau^2)) is what the two-part prior uses.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Qualified hitters, plain mean of raw | 102.6 | 101.8 | 100.6 | 101.5 | 101.7 | 103.3 |
| Random-effects mean, today's tau | 103.0 | 102.4 | 101.2 | 101.8 | 102.1 | 103.6 |
| Today's target (1/SE^2 weights) | 105.1 | 104.7 | 103.9 | 103.2 | 103.8 | 105.2 |
| Two-part target (sum of the prior means) | 102.2 | 101.6 | 100.4 | 101.1 | 101.3 | 103.0 |
| Mean of the headline | 103.5 | 102.9 | 101.6 | 102.1 | 102.4 | 103.9 |
| Mean of the two-part number | 102.2 | 101.6 | 100.4 | 101.1 | 101.3 | 103.0 |
| Mean of (two-part minus headline) | -1.30 | -1.30 | -1.25 | -0.98 | -1.10 | -0.93 |
| r(standard error, raw value) | -0.27 | -0.42 | -0.38 | -0.24 | -0.28 | -0.28 |

On split halves today's number sits 0.42 runs above the other half on average (mean miss -0.42, SE 0.12). Moving only the target to the random-effects mean brings that to -0.23 and changes the mean squared error by -0.5% (better in 11 of 12 folds, 6 of 6 seasons). The two-part number's shift from the headline carries this level difference as well as the choices-and-contact effect.

## Shape of the spread between hitters

A normal prior is symmetric. Skewness and excess kurtosis of (raw minus the random-effects mean) / sqrt(SE^2 + tau^2), and of the two parts scaled the same way; with about 265 hitters a season the standard error of a skewness is about 0.15.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mean |
|---|---|---|---|---|---|---|---|
| Skewness, total | +0.34 | +0.28 | +0.10 | +0.05 | +0.09 | +0.04 | +0.15 |
| Skewness, choices | -0.16 | -0.12 | -0.04 | -0.14 | -0.29 | -0.08 | -0.14 |
| Skewness, contact | +0.09 | -0.06 | +0.17 | +0.16 | +0.05 | +0.27 | +0.11 |
| Excess kurtosis, total | +0.29 | -0.40 | -0.26 | -0.24 | -0.26 | -0.04 | -0.15 |
| tau, heavier-chasing half (runs) | 3.78 | 3.53 | 5.31 | 5.12 | 4.54 | 6.05 | 4.72 |
| tau, lighter-chasing half (runs) | 5.78 | 5.78 | 6.22 | 5.15 | 5.28 | 5.88 | 5.68 |

A positive skew is a shorter tail below the mean than above it. A normal prior would then believe a very low raw number too readily and the lowest hitters would come out too low, which is the direction of the bottom-15 miss; a negative skew works the other way. The total's skewness averages +0.15 over the seasons, the choices part -0.14 and the contact part +0.11. The largest single-season value of the three is +0.34, against a standard error of about 0.15, and no skewed prior was fitted here. The two tau rows fit the spread between hitters separately on the heavier- and the lighter-chasing half of each season (each is smaller than the whole season's, since the split removes the difference between the halves).

## The fitted two-part prior

Runs per 600 PA. Reliability is the prior variance over itself plus the median hitter's sampling variance.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Spread between hitters, choices | 8.36 | 7.92 | 9.04 | 7.60 | 7.75 | 8.69 |
| Spread between hitters, contact | 3.77 | 3.82 | 4.15 | 4.38 | 4.00 | 4.66 |
| Correlation of the two | -0.47 | -0.42 | -0.39 | -0.40 | -0.36 | -0.43 |
| Median sampling SD, choices | 2.27 | 2.11 | 2.24 | 2.16 | 2.21 | 2.33 |
| Median sampling SD, contact | 2.78 | 2.84 | 2.94 | 2.84 | 2.71 | 2.94 |
| Reliability, choices | 0.93 | 0.93 | 0.94 | 0.93 | 0.92 | 0.93 |
| Reliability, contact | 0.65 | 0.64 | 0.67 | 0.70 | 0.69 | 0.72 |
| Reliability, total (today's tau) | 0.80 | 0.80 | 0.83 | 0.79 | 0.81 | 0.82 |

## How far each number sits from today's (full seasons)

xChase+ points, mean of the seasons unless marked.

| Method | Mean move | SD of the move | Largest move (any season) | Lowest Spearman | Moved 5+ points (a season) | Rank moved 10+ places | Heaviest-chasing tenth | Most selective tenth | Median plus-or-minus |
|---|---|---|---|---|---|---|---|---|---|
| Unshrunk | -0.81 | 4.60 | 25.9 | 0.998 | 68 | 8 | -7.0 | +5.2 | 9.8 |
| Today's tau, random-effects target | -0.38 | 0.10 | 0.9 | 1.000 | 0 | 0 | -0.5 | -0.3 |  |
| Count groups shrunk separately, summed | +0.45 | 2.55 | 13.2 | 0.995 | 14 | 31 | +3.0 | -2.3 |  |
| Choices and contact shrunk separately, summed | -2.18 | 4.72 | 35.1 | 0.965 | 62 | 124 | -10.4 | +2.7 |  |
| Raw choices plus shrunk contact | -2.36 | 6.22 | 39.7 | 0.956 | 93 | 141 | -13.4 | +5.0 |  |
| Count groups shrunk together | -0.26 | 2.51 | 16.5 | 0.985 | 16 | 74 | -1.3 | +0.7 | 8.4 |
| Choices and contact shrunk together (two-part) | -1.14 | 3.93 | 27.8 | 0.961 | 47 | 125 | -6.5 | +1.1 | 8.1 |
| Count x mechanism shrunk together (four parts) | -1.94 | 5.63 | 37.1 | 0.944 | 87 | 156 | -8.8 | +0.8 | 7.3 |

## Repeatability, chase rate and offense (reported, not a gate)

Mean of the seasons. Offense is step 05's runs per 600 PA: the same season without plate appearances ending on a chased ball in play, and the next season's.

| Method | Year-to-year r | The part beyond chase rate, r | r with next season's raw | R squared with chase rate (range) | r with same-season offense | r with next season's offense |
|---|---|---|---|---|---|---|
| Unshrunk | 0.726 | 0.495 | 0.726 | 0.57-0.72 | 0.292 | 0.247 |
| Today's: one factor on the total | 0.726 | 0.501 | 0.727 | 0.57-0.71 | 0.287 | 0.244 |
| Today's tau, random-effects target | 0.727 | 0.502 | 0.727 | 0.58-0.71 | 0.287 | 0.244 |
| Count groups shrunk separately, summed | 0.736 | 0.500 | 0.728 | 0.60-0.72 | 0.280 | 0.243 |
| Choices and contact shrunk separately, summed | 0.778 | 0.463 | 0.732 | 0.72-0.85 | 0.269 | 0.226 |
| Raw choices plus shrunk contact | 0.784 | 0.452 | 0.730 | 0.75-0.86 | 0.266 | 0.222 |
| Count groups shrunk together | 0.744 | 0.490 | 0.727 | 0.62-0.75 | 0.279 | 0.244 |
| Choices and contact shrunk together (two-part) | 0.779 | 0.462 | 0.732 | 0.72-0.85 | 0.265 | 0.224 |
| Count x mechanism shrunk together (four parts) | 0.819 | 0.594 | 0.741 | 0.75-0.86 | 0.239 | 0.201 |

The unshrunk number has the highest correlation with offense in the table, so this column cannot tell a good shrinkage from a bad one. The contact part carries general hitting ability; an estimator that discounts its noise moves toward chase rate and away from offense. How far xChase+ should be allowed to move toward chase rate is a choice about what the stat is for, not something this check can settle.

## The 2027 fold (written 2026-12-05, before any 2027 pitch)

Fit on 2026, score 2027's raw value (hitters qualified in both, and the 100 PA sample weighted by second-season pitches); fit on one half of 2027's games, score the other, both directions. The same gates on that fold alone: A1 on its split halves (lower error, interval excluding zero), A2 lower error on both next-season samples, A3 as above. ADOPT is supported if all three hold, KEEP BESIDE if A1 holds and another fails, DROP if A1 fails.

**Status: waiting for 2027.**
