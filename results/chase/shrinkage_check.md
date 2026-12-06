# Is one shrinkage factor on the total right for Chase+?

Qualified hitter-seasons, 2021-2026, from `scripts/27_check_shrinkage.py`. Step 04 pulls a hitter's whole Chase+ toward the season mean by one factor. This rebuilds that number and 10 other estimators from the priced pitch file and scores each on games it was not fit on. Errors are in runs per 600 PA; standard errors and intervals resample whole hitters. The level's standard error on full seasons refits every number on each resample (300 resamples; the count groups shrunk together and the four-part model are not refit); every other level standard error holds the fits fixed, which overstates the level's uncertainty, and is labelled so.

This script's rebuild of step 04's headline differs from the saved column by at most 2e-13 points, and of `chase_plus_two_part` by at most 2e-13.

## The verdict

**ADOPT** for the two-part shrinkage (choices and contact shrunk together): A1, A2 and A3 all hold.

The rule was set on these same seasons with the results in view. It is a decision rule, not a pre-registration, and rerunning it on the same pitches confirms nothing. The one test it could not have shaped is the 2027 fold at the end of this file.

The verdict is for this run alone: Chase+ and xChase+ are checked separately and need not agree. Step 04's headline is the one factor on the total in both runs whatever is printed here (`SHRINKAGE_METHOD` in `scripts/chase_model.py`), and the two-part number is saved beside it.

The level (not a gate), as the mean of (raw minus the number) per 600 PA over the hitters a number is fit on: on full seasons, which are the columns step 04 saves, today's number sits 0.30 runs (0.8 points) above the plain mean of the same hitters' raw numbers (SE 0.05 with every number refit on each hitter resample, 6.4 standard errors from zero; the same sign in 6 of 6 seasons) and the two-part number 0.16 runs (0.4 points) below it (SE 0.02 with every number refit on each hitter resample, 9.9 standard errors from zero; the same sign in 6 of 6 seasons). Fit on half a season (the mean miss on split halves, which is the same statistic) today's sits 0.17 runs above it (SE 0.16 with the fits held fixed, which overstates the level's uncertainty; the same sign in 5 of 6 seasons) and the two-part number 0.21 runs below it (SE 0.15 with the fits held fixed, which overstates the level's uncertainty; the same sign in 6 of 6 seasons), and no significance is read from those SEs. So `chase_plus_two_part` as step 04 saves it is biased low by about 0.16 runs (0.4 points), small but detectable (SE 0.02 with every number refit on each hitter resample, 95% interval +0.12 to +0.19 runs; low in 6 of 6 seasons); today's number is off by about 1.8 times as much, the other way. Fit on less of a season its level is about the same (+0.21 on half a season, +0.20 on two thirds, +0.19 on three quarters, +0.16 on a full season; the half-season figure is within its own SE of 0.15, fits held fixed, of the full-season one). Since 2026-12-06 step 04 saves the two-part number shrunk toward the plain means of the two parts. Until then it shrank toward the EM's fitted means, and that version sits +0.48 (SE 0.03 with every number refit on each hitter resample, 17.0 standard errors from zero) on full seasons and +1.02 (SE 0.15, fits held fixed) on half a season, with a squared error -8.7% against today's on split halves, against -9.9% as saved (see The shrink target and the level). The plain means were chosen after the fitted-mean version's level miss was seen on these seasons, so these figures describe the saved column and are not a test of it; the 2027 fold is the clean test. Read ADOPT as: this way of shrinking beats today's by the rule. It does not say the saved column is ready to be the headline, since the rule never tested its level.

| Method | A1 split halves | A2 next season (qualified both / 100 PA) | A3 calibration vs today's | Verdict | Decided by | Level fit on half a season: mean miss on split halves (SE, fits held fixed), not a gate | Level of the full-season number: raw minus the number (SE, every number refit), not a gate |
|---|---|---|---|---|---|---|---|
| Unshrunk | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails | +0.00 (0.00) | +0.00 (0.00) |
| Today's tau, random-effects target | holds | holds (holds / holds) | fails | KEEP BESIDE | A1 holds, A3 (calibration) fails | -0.07 (0.16) | -0.16 (0.03) |
| Today's tau, plain-mean target | fails | holds (holds / holds) | fails | DROP | A1 (split halves) fails | -0.04 (0.16) | -0.12 (0.02) |
| Count groups shrunk separately, summed | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails | +0.14 (0.20) | -0.28 (0.06) |
| Choices and contact shrunk separately, summed | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails | +1.85 (0.14) | +1.07 (0.05) |
| Raw choices plus shrunk contact | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails | +1.99 (0.15) | +1.13 (0.05) |
| Count groups shrunk together | holds | fails (fails / fails) | fails | KEEP BESIDE | A1 holds, A2 (next season) and A3 (calibration) fail | +0.38 (0.15) | -0.00 (0.11), fits held fixed |
| Choices and contact shrunk together (two-part) | holds | holds (holds / holds) | holds | ADOPT | A1, A2 and A3 all hold | +0.21 (0.15) | +0.16 (0.02) |
| Two-part, fitted prior means (saved until 2026-12-06) | holds | holds (holds / holds) | holds | ADOPT | A1, A2 and A3 all hold | +1.02 (0.15) | +0.48 (0.03) |
| Count x mechanism shrunk together (four parts) | holds | holds (holds / holds) | fails | KEEP BESIDE | A1 holds, A3 (calibration) fails | +1.96 (0.14) | +0.97 (0.12), fits held fixed |

A1: lower mean squared error on split halves, the 95% interval excludes zero, better in at least 5 of 6 seasons. A2: lower mean squared error next season, and the interval excludes zero or it is better in at least 4 of 5 season pairs, on both samples. A3: at none of four places is the miss larger than today's by more than 2 standard errors of the difference, and the four squared misses add up to less than today's. ADOPT needs all three, KEEP BESIDE needs A1, DROP is A1 failing. Offense is reported below and is not a gate. The mean miss is the average of (held-out raw value minus the number): positive means the number sits too low. On split halves it is not an out-of-sample test of the level: with both directions of a season scored it is identically the mean of (raw minus the number) on the fit halves, which is why the unshrunk row reads +0.00 (0.00). So it is the level of a number fit on half a season, and the last column is the same statistic on full seasons, the columns step 04 saves. The level is a function of the fit (the fitted-mean two-part number's is exactly the plain mean minus its fitted prior mean; the saved one's is each part's gap between the plain and the fitted mean times the share of that part a hitter's number keeps, added up), so only the last column's SE, which refits every number on each hitter resample, measures how uncertain the level is; the half-season SE holds the fits fixed and measures how much the pull differs between hitters (on full seasons that figure is 2.3 to 7.4 times the refit one for today's number and the two-part number). The two rows that only move today's target were added to describe the level. The two-part row with the fitted prior means is the version step 04 saved until 2026-12-06; the plain means of the saved row were chosen after its level miss was seen.

## This season's level: games the fit did not see

### Split halves (fit on half the games, score the other half)

3188 hitter-folds, 571 hitters. Today's mean squared error 72.49, of which 47.81 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 95.78 | +32.1% | +19.55 to +27.44 | 0 of 6 | +94.3% | 0.53 | -0.00 | -0.05 |
| Today's: one factor on the total | 72.49 |  |  |  |  | 0.96 | -0.17 |  |
| Today's tau, random-effects target | 72.37 | -0.2% | -0.19 to -0.05 | 6 of 6 | -0.5% | 0.96 | -0.07 |  |
| Today's tau, plain-mean target | 72.34 | -0.2% | -0.25 to -0.05 | 4 of 6 | -0.6% | 0.96 | -0.04 |  |
| Count groups shrunk separately, summed | 72.18 | -0.4% | -1.57 to +0.99 | 3 of 6 | -1.3% | 1.22 | +0.14 | 0.57 |
| Choices and contact shrunk separately, summed | 70.78 | -2.4% | -4.42 to +0.94 | 4 of 6 | -6.9% | 0.80 | +1.85 | 0.69 |
| Raw choices plus shrunk contact | 76.28 | +5.2% | +0.78 to +6.91 | 0 of 6 | +15.3% | 0.70 | +1.99 | 0.50 |
| Count groups shrunk together | 71.34 | -1.6% | -2.10 to -0.24 | 5 of 6 | -4.7% | 0.94 | +0.38 | 0.84 |
| Choices and contact shrunk together (two-part) | 65.34 | -9.9% | -9.22 to -5.17 | 6 of 6 | -29.0% | 0.94 | +0.21 | 0.92 |
| Two-part, fitted prior means (saved until 2026-12-06) | 66.18 | -8.7% | -8.59 to -4.17 | 6 of 6 | -25.6% | 0.94 | +1.02 | 0.92 |
| Count x mechanism shrunk together (four parts) | 66.13 | -8.8% | -9.21 to -3.68 | 6 of 6 | -25.8% | 0.92 | +1.96 | 0.90 |

### Fit on two thirds of the games, score the remaining third

4782 hitter-folds, 571 hitters. Today's mean squared error 94.67, of which 72.19 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 109.56 | +15.7% | +12.76 to +16.98 | 0 of 6 | +66.2% | 0.60 | -0.03 | -0.06 |
| Today's: one factor on the total | 94.67 |  |  |  |  | 0.96 | -0.28 |  |
| Today's tau, random-effects target | 94.51 | -0.2% | -0.23 to -0.08 | 5 of 6 | -0.7% | 0.96 | -0.16 |  |
| Today's tau, plain-mean target | 94.46 | -0.2% | -0.32 to -0.11 | 5 of 6 | -0.9% | 0.96 | -0.11 |  |
| Count groups shrunk separately, summed | 94.38 | -0.3% | -1.36 to +0.76 | 3 of 6 | -1.3% | 1.20 | -0.11 | 0.56 |
| Choices and contact shrunk separately, summed | 91.93 | -2.9% | -4.70 to -0.72 | 6 of 6 | -12.2% | 0.82 | +1.46 | 0.72 |
| Raw choices plus shrunk contact | 95.38 | +0.7% | -1.51 to +3.03 | 2 of 6 | +3.1% | 0.74 | +1.56 | 0.55 |
| Count groups shrunk together | 93.30 | -1.4% | -2.01 to -0.75 | 6 of 6 | -6.1% | 0.96 | +0.15 | 0.97 |
| Choices and contact shrunk together (two-part) | 88.13 | -6.9% | -8.14 to -4.90 | 6 of 6 | -29.1% | 0.96 | +0.17 | 0.97 |
| Two-part, fitted prior means (saved until 2026-12-06) | 88.50 | -6.5% | -7.90 to -4.41 | 6 of 6 | -27.4% | 0.95 | +0.72 | 0.96 |
| Count x mechanism shrunk together (four parts) | 87.25 | -7.8% | -9.49 to -5.35 | 6 of 6 | -33.0% | 0.95 | +1.45 | 0.94 |

### Fit on three quarters of the games, score the remaining quarter

6376 hitter-folds, 571 hitters. Today's mean squared error 117.08, of which 97.04 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 128.93 | +10.1% | +10.23 to +13.65 | 0 of 6 | +59.1% | 0.63 | -0.05 | -0.04 |
| Today's: one factor on the total | 117.08 |  |  |  |  | 0.97 | -0.33 |  |
| Today's tau, random-effects target | 116.89 | -0.2% | -0.26 to -0.12 | 6 of 6 | -1.0% | 0.97 | -0.20 |  |
| Today's tau, plain-mean target | 116.82 | -0.2% | -0.36 to -0.16 | 6 of 6 | -1.3% | 0.97 | -0.15 |  |
| Count groups shrunk separately, summed | 117.13 | +0.0% | -0.92 to +1.00 | 2 of 6 | +0.2% | 1.19 | -0.21 | 0.47 |
| Choices and contact shrunk separately, summed | 115.10 | -1.7% | -3.84 to -0.16 | 6 of 6 | -9.9% | 0.82 | +1.30 | 0.67 |
| Raw choices plus shrunk contact | 118.15 | +0.9% | -1.01 to +3.11 | 1 of 6 | +5.3% | 0.75 | +1.39 | 0.52 |
| Count groups shrunk together | 116.06 | -0.9% | -1.66 to -0.41 | 6 of 6 | -5.1% | 0.96 | +0.07 | 0.85 |
| Choices and contact shrunk together (two-part) | 111.73 | -4.6% | -6.91 to -3.92 | 6 of 6 | -26.7% | 0.95 | +0.14 | 0.90 |
| Two-part, fitted prior means (saved until 2026-12-06) | 111.99 | -4.4% | -6.68 to -3.58 | 6 of 6 | -25.4% | 0.95 | +0.61 | 0.89 |
| Count x mechanism shrunk together (four parts) | 110.54 | -5.6% | -8.55 to -4.68 | 6 of 6 | -32.6% | 0.94 | +1.27 | 0.91 |

### Halves by date (games up to the season's median game date against the later ones)

3184 hitter-folds, 570 hitters. Today's mean squared error 89.67, of which 51.58 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 123.53 | +37.8% | +29.54 to +38.65 | 0 of 6 | +88.9% | 0.46 | +0.00 | -0.18 |
| Today's: one factor on the total | 89.67 |  |  |  |  | 0.84 | -0.21 |  |
| Today's tau, random-effects target | 89.54 | -0.2% | -0.22 to -0.05 | 6 of 6 | -0.4% | 0.84 | -0.10 |  |
| Today's tau, plain-mean target | 89.54 | -0.1% | -0.27 to +0.01 | 3 of 6 | -0.4% | 0.84 | -0.06 |  |
| Count groups shrunk separately, summed | 88.21 | -1.6% | -2.85 to -0.17 | 6 of 6 | -3.8% | 1.08 | +0.08 | 0.80 |
| Choices and contact shrunk separately, summed | 89.49 | -0.2% | -2.90 to +2.63 | 2 of 6 | -0.5% | 0.73 | +1.83 | 0.64 |
| Raw choices plus shrunk contact | 96.96 | +8.1% | +4.07 to +10.75 | 0 of 6 | +19.1% | 0.63 | +1.98 | 0.42 |
| Count groups shrunk together | 89.12 | -0.6% | -1.52 to +0.38 | 3 of 6 | -1.4% | 0.82 | +0.36 | 0.66 |
| Choices and contact shrunk together (two-part) | 82.83 | -7.6% | -8.98 to -4.69 | 6 of 6 | -18.0% | 0.85 | +0.21 | 0.91 |
| Two-part, fitted prior means (saved until 2026-12-06) | 83.45 | -6.9% | -8.52 to -3.89 | 6 of 6 | -16.3% | 0.85 | +0.97 | 0.91 |
| Count x mechanism shrunk together (four parts) | 84.05 | -6.3% | -8.66 to -2.70 | 6 of 6 | -14.8% | 0.84 | +1.93 | 0.85 |

Slope is the scored games' raw value regressed on the prediction: 1 is calibrated, above 1 over-shrunk, below 1 under-shrunk. The percentage against today's depends on how noisy the scored sample is (a half, a third, a quarter of a season); the error with the target's own noise taken out does not, and is the figure to quote.

The first three designs split a season's games at random (by game_pk, which does not follow the calendar). The fourth predicts the later part of a season from the earlier part and the reverse, so it also carries whatever changed in a hitter between the two: today's error with target noise out is 38.09 there against 24.69 on split halves.

**Error variance of the two-part number against today's, target noise out:** -29%, -29%, -27% on the three random splits and -18% on halves by date. The fitted model's own figure for a full season is -28% (posterior variance), and the median plus-or-minus goes from 10.7 to 9.1 points.

Split halves again with each half on its own pitches-per-PA scale instead of the full season's: two-part against today's -9.8% (interval -9.14 to -5.12).

## Calibration: where each number misses

Mean of (held-out raw value minus prediction), runs per 600 PA, standard error in brackets. Positive means the hitters there did better than the number said.

### Split halves (fit on half the games, score the other half)

| Method | Its own top 15 | Its own bottom 15 | The most selective tenth | The heaviest-chasing tenth | Sum of squared misses |
|---|---|---|---|---|---|
| Unshrunk | -9.67 (0.87) | +10.21 (0.86) | -1.69 (0.37) | +1.30 (0.40) | 202.25 |
| Today's: one factor on the total | +0.00 (0.72) | +2.05 (0.90) | +3.05 (0.39) | -3.95 (0.54) | 29.08 |
| Today's tau, random-effects target | +0.08 (0.72) | +2.19 (0.90) | +3.12 (0.39) | -3.84 (0.54) | 29.29 |
| Today's tau, plain-mean target | +0.11 (0.72) | +2.20 (0.90) | +3.15 (0.39) | -3.80 (0.54) | 29.23 |
| Count groups shrunk separately, summed | +2.95 (0.63) | -0.32 (0.90) | +4.57 (0.42) | -4.60 (0.61) | 50.88 |
| Choices and contact shrunk separately, summed | -0.91 (0.64) | +6.27 (0.85) | +0.88 (0.39) | +4.24 (0.55) | 58.95 |
| Raw choices plus shrunk contact | -2.70 (0.62) | +8.46 (0.83) | -0.74 (0.40) | +6.37 (0.56) | 120.13 |
| Count groups shrunk together | +0.58 (0.62) | +2.93 (0.88) | +2.94 (0.39) | -2.69 (0.54) | 24.78 |
| Choices and contact shrunk together (two-part) | -0.53 (0.62) | +2.16 (0.88) | +0.90 (0.41) | +0.77 (0.56) | 6.34 |
| Two-part, fitted prior means (saved until 2026-12-06) | +0.32 (0.61) | +2.99 (0.86) | +1.63 (0.41) | +1.67 (0.57) | 14.49 |
| Count x mechanism shrunk together (four parts) | +1.09 (0.55) | +3.74 (0.84) | +1.95 (0.40) | +3.44 (0.52) | 30.76 |

### Halves by date (games up to the season's median game date against the later ones)

| Method | Its own top 15 | Its own bottom 15 | The most selective tenth | The heaviest-chasing tenth | Sum of squared misses |
|---|---|---|---|---|---|
| Unshrunk | -10.56 (1.04) | +12.97 (1.00) | -3.50 (0.46) | +2.60 (0.51) | 298.82 |
| Today's: one factor on the total | -1.28 (0.79) | +3.49 (0.85) | +1.35 (0.47) | -2.89 (0.59) | 23.97 |
| Today's tau, random-effects target | -1.19 (0.79) | +3.73 (0.85) | +1.44 (0.47) | -2.76 (0.59) | 24.97 |
| Today's tau, plain-mean target | -1.00 (0.79) | +3.84 (0.85) | +1.48 (0.47) | -2.71 (0.59) | 25.23 |
| Count groups shrunk separately, summed | +1.84 (0.69) | +1.26 (0.88) | +2.98 (0.51) | -3.73 (0.66) | 27.76 |
| Choices and contact shrunk separately, summed | -2.25 (0.76) | +6.98 (0.89) | -0.72 (0.46) | +5.12 (0.56) | 80.60 |
| Raw choices plus shrunk contact | -4.35 (0.79) | +10.06 (0.89) | -2.45 (0.47) | +7.35 (0.56) | 180.12 |
| Count groups shrunk together | -1.35 (0.72) | +4.05 (0.91) | +1.20 (0.50) | -1.71 (0.60) | 22.62 |
| Choices and contact shrunk together (two-part) | -1.87 (0.75) | +2.83 (0.91) | -0.70 (0.47) | +1.70 (0.58) | 14.93 |
| Two-part, fitted prior means (saved until 2026-12-06) | -1.15 (0.74) | +3.71 (0.91) | -0.02 (0.47) | +2.56 (0.58) | 21.64 |
| Count x mechanism shrunk together (four parts) | -1.35 (0.73) | +5.23 (0.85) | +0.39 (0.50) | +4.22 (0.53) | 47.13 |

**Both numbers overstate how bad their own bottom 15 are, and the two-part number more on split halves.** On split halves today's bottom 15 did +2.05 runs (+5.7 points, SE 0.90 runs) better than it said, the two-part number's +2.16 (+5.9 points, SE 0.88). On halves by date: +3.49 (SE 0.85) and +2.83 (SE 0.91). The bottom of the board is where the coaching profiles and the biggest-losses list pick hitters.

## The limitation: one factor does not know chase rate

Hitters sorted by the fit sample's chase rate. Applied is how far today's shrinkage moved the tenth toward the mean; the miss is what the held-out games say was too much (heaviest chasers, negative: they did worse than the number said) or too little.

| Fit on | End | Applied, runs | Today's miss, runs (SE) | Today's miss, points (SE) | Share of the pull not backed | Two-part miss, runs (SE) | Share of today's miss removed |
|---|---|---|---|---|---|---|---|
| half a season | heaviest-chasing tenth | +5.25 | -3.95 (0.54) | -10.6 (1.4) | 0.75 | +0.77 (0.56) | 80% |
| half a season | most selective tenth | -4.74 | +3.05 (0.39) | +8.2 (1.0) | 0.64 | +0.90 (0.41) | 70% |
| two thirds | heaviest-chasing tenth | +4.50 | -3.91 (0.43) | -10.4 (1.2) | 0.87 | +0.43 (0.49) | 89% |
| two thirds | most selective tenth | -3.80 | +2.58 (0.30) | +7.0 (0.8) | 0.68 | +0.89 (0.33) | 66% |
| three quarters | heaviest-chasing tenth | +4.39 | -3.65 (0.40) | -9.8 (1.1) | 0.83 | +0.47 (0.48) | 87% |
| three quarters | most selective tenth | -3.47 | +2.34 (0.30) | +6.4 (0.8) | 0.68 | +0.79 (0.33) | 66% |

A full season cannot be scored against itself. Three readings of it, none a direct measurement: (a) the miss at half and three quarters of a season continued in a straight line to a whole one; (b) the full-season pull at each end times the share of the pull not backed at three quarters; (c) how far the saved two-part number moves that tenth on full seasons, with the two-part number's own level error (-0.4 points: its mean minus the plain mean of the same hitters' raw numbers, see The shrink target and the level) taken out. All three are readings of today's miss as the tables above measure it, which includes today's own level error, so (c) leaves that part in; the last column is the whole two-part move, with the two-part number's level error in as well.

| End | Full-season pull, points | (a) trend, points | (b) share, points | (c) two-part move less its own level, points | Two-part minus headline, points |
|---|---|---|---|---|---|
| heaviest-chasing tenth | +9.7 | -9.0 | -8.1 | -9.6 | -10.0 |
| most selective tenth | -7.4 | +4.4 | +5.0 | +3.7 | +3.2 |

Reading (b) carries the share of the pull not backed at three quarters over to a full season unchanged. At the heaviest-chasing tenth it was 0.75 at half a season, 0.87 at two thirds and 0.83 at three quarters: it was higher at three quarters than at half a season, so (b) is more likely too small than too large there; at the most selective tenth it was 0.64 at half a season, 0.68 at two thirds and 0.68 at three quarters: it barely moved with the fit share.

Sorted by the number itself: on split halves today's own top 15 miss by +0.00 runs (SE 0.72) and its own bottom 15 by +2.05 (SE 0.90). The bottom 15 miss is more than 2 standard errors from zero (0.0 at the top, 2.3 at the bottom), so the one factor is not right at its own extremes either, though the miss by chase rate is larger.

## Next season

### Next season, hitters qualified in both

941 pairs, 369 hitters, 5 season pairs. Today's mean squared error 46.62.

| Method | MSE | vs today's | 95% interval of the difference | Pairs better | Slope | Next season sides with this much of the move |
|---|---|---|---|---|---|---|
| Unshrunk | 54.79 | +17.5% | +5.90 to +10.51 | 0 of 5 | 0.66 | -0.14 |
| Today's: one factor on the total | 46.62 |  |  |  | 0.92 |  |
| Today's tau, random-effects target | 46.46 | -0.4% | -0.28 to -0.05 | 5 of 5 | 0.92 |  |
| Today's tau, plain-mean target | 46.41 | -0.5% | -0.38 to -0.06 | 5 of 5 | 0.92 |  |
| Count groups shrunk separately, summed | 46.38 | -0.5% | -1.29 to +0.83 | 3 of 5 | 1.09 | 0.57 |
| Choices and contact shrunk separately, summed | 47.60 | +2.1% | -1.62 to +3.63 | 1 of 5 | 0.78 | 0.50 |
| Raw choices plus shrunk contact | 50.13 | +7.5% | +0.53 to +6.55 | 1 of 5 | 0.73 | 0.39 |
| Count groups shrunk together | 46.73 | +0.2% | -0.79 to +0.98 | 3 of 5 | 0.90 | 0.41 |
| Choices and contact shrunk together (two-part) | 44.41 | -4.7% | -4.29 to -0.18 | 5 of 5 | 0.89 | 0.73 |
| Two-part, fitted prior means (saved until 2026-12-06) | 44.63 | -4.3% | -4.16 to +0.12 | 5 of 5 | 0.89 | 0.72 |
| Count x mechanism shrunk together (four parts) | 44.09 | -5.4% | -5.16 to -0.03 | 4 of 5 | 0.87 | 0.73 |

### Next season, second season open to 100 PA, weighted by its pitches

1204 pairs, 464 hitters, 5 season pairs. Today's mean squared error 49.90.

| Method | MSE | vs today's | 95% interval of the difference | Pairs better | Slope | Next season sides with this much of the move |
|---|---|---|---|---|---|---|
| Unshrunk | 57.73 | +15.7% | +5.61 to +10.24 | 0 of 5 | 0.67 | -0.09 |
| Today's: one factor on the total | 49.90 |  |  |  | 0.94 |  |
| Today's tau, random-effects target | 49.68 | -0.4% | -0.33 to -0.10 | 5 of 5 | 0.94 |  |
| Today's tau, plain-mean target | 49.62 | -0.6% | -0.44 to -0.13 | 5 of 5 | 0.94 |  |
| Count groups shrunk separately, summed | 49.83 | -0.1% | -1.16 to +0.97 | 2 of 5 | 1.11 | 0.48 |
| Choices and contact shrunk separately, summed | 50.04 | +0.3% | -2.19 to +2.65 | 1 of 5 | 0.80 | 0.52 |
| Raw choices plus shrunk contact | 52.43 | +5.1% | -0.00 to +5.38 | 1 of 5 | 0.74 | 0.41 |
| Count groups shrunk together | 49.58 | -0.6% | -1.13 to +0.50 | 2 of 5 | 0.92 | 0.55 |
| Choices and contact shrunk together (two-part) | 47.34 | -5.1% | -4.47 to -0.57 | 5 of 5 | 0.91 | 0.73 |
| Two-part, fitted prior means (saved until 2026-12-06) | 47.43 | -5.0% | -4.48 to -0.35 | 4 of 5 | 0.90 | 0.73 |
| Count x mechanism shrunk together (four parts) | 46.59 | -6.6% | -5.73 to -0.69 | 4 of 5 | 0.89 | 0.75 |

A move away from today's number pays for itself next season only if next season sides with more than half of it (break-even 0.5). Within a season the held-out games side with 0.92 of the two-part move; next season with 0.73. Less of the move carries into next season than holds within one, but it stays past break-even and gate A2 holds (hitters qualified in both: -4.7% in mean squared error, interval of the difference -4.29 to -0.18, better in 5 of 5 season pairs; the 100 PA sample: -5.1% in mean squared error, interval of the difference -4.47 to -0.57, better in 5 of 5 season pairs).

## The shrink target and the level

A shrunk number is only as well centred as what it shrinks toward, and none of the gates looks at that. Today's target is the 1/SE^2-weighted mean of the qualified hitters. Heavy chasers have larger standard errors, so they count for less and the target sits above the plain mean of the same hitters. The two-part number as saved shrinks toward the plain means of its two parts, so its target is the plain mean of raw. Its covariance is fit by maximum likelihood with the mean left free, and the mean that fit gives, each hitter weighted by the inverse of (prior + his sampling covariance) over the two parts, is not the plain mean and not the random-effects mean of the total either: it comes out below both, because a hitter's contact part is noisier the better it is (one long hit on a chase raises his mean and his variance together), so the hitters with the best contact count for less and the fitted mean of contact sits under the plain mean of contact. Step 04 shrank toward those fitted means until 2026-12-06 (the fitted-mean row). Shrunk toward the plain means the number still sits a little under them. The mean of (raw minus the number) then works part by part: each part's gap (plain minus fitted mean) times the share of that part a hitter's number keeps, averaged over hitters, and the two terms added up (the last rows of the parts table below). The fitted mean of choices sits above its plain mean, the other way from contact, and choices keep more of themselves, so the choices term takes back part of the contact term.

Chase+ points, full seasons:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Qualified hitters, plain mean of raw | 103.5 | 101.8 | 100.7 | 101.6 | 101.7 | 103.4 |
| Random-effects mean, today's tau | 103.9 | 102.6 | 101.3 | 101.8 | 102.1 | 103.7 |
| Today's target (1/SE^2 weights) | 105.1 | 104.1 | 103.4 | 102.4 | 103.0 | 104.8 |
| Two-part target (sum of the plain means of the parts) | 103.5 | 101.8 | 100.7 | 101.6 | 101.7 | 103.4 |
| Fitted-mean target (sum of the fitted prior means, saved until 2026-12-06) | 101.9 | 100.6 | 99.6 | 100.2 | 100.4 | 102.3 |
| Mean of the headline | 104.3 | 103.1 | 101.8 | 102.0 | 102.3 | 104.0 |
| Mean of the two-part number | 103.0 | 101.5 | 100.3 | 101.1 | 101.2 | 103.0 |
| Headline minus the plain mean of raw | +0.76 | +1.25 | +1.09 | +0.41 | +0.60 | +0.64 |
| Two-part minus the plain mean of raw | -0.45 | -0.32 | -0.42 | -0.49 | -0.55 | -0.40 |
| Mean of (two-part minus headline) | -1.21 | -1.57 | -1.51 | -0.90 | -1.15 | -1.04 |
| r(standard error, raw value) | -0.13 | -0.29 | -0.26 | -0.10 | -0.16 | -0.18 |

The two parts, runs per 600 PA, full seasons:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Choices, plain mean (the prior mean used) | +0.16 | -0.05 | -0.00 | -0.06 | -0.02 | +0.78 |
| Choices, fitted prior mean | +0.31 | +0.08 | +0.13 | +0.06 | +0.11 | +0.89 |
| Contact, plain mean (the prior mean used) | +1.11 | +0.70 | +0.28 | +0.63 | +0.65 | +0.69 |
| Contact, fitted prior mean | +0.39 | +0.15 | -0.30 | +0.02 | +0.03 | +0.12 |
| r(sampling variance, value), choices | -0.23 | -0.25 | -0.22 | -0.18 | -0.13 | -0.06 |
| r(sampling variance, value), contact | +0.70 | +0.57 | +0.54 | +0.61 | +0.62 | +0.57 |
| Share kept, choices (mean over hitters) | 0.78 | 0.81 | 0.86 | 0.81 | 0.84 | 0.81 |
| Share kept, contact (mean over hitters) | 0.40 | 0.40 | 0.47 | 0.45 | 0.50 | 0.46 |
| Level term, choices (plain minus fitted mean, times the share kept) | -0.12 | -0.11 | -0.11 | -0.10 | -0.11 | -0.09 |
| Level term, contact | +0.29 | +0.22 | +0.27 | +0.27 | +0.31 | +0.26 |
| Level of the saved number (the two terms added) | +0.16 | +0.11 | +0.16 | +0.18 | +0.20 | +0.17 |

The level by how much of a season a number is fit on. Each cell is the mean of (raw minus the number) over the hitters the number is fit on, runs per 600 PA, hitter-resampled standard error in brackets: negative means the number sits above the plain mean of the same hitters' raw numbers (too high), positive below it (too low). Raw is unbiased for a hitter whatever the sample, so this needs no held-out games. The full-season columns are the level of the numbers step 04 saves.

The level is a function of the fit, so its standard error has to move the fit with the hitters drawn. On full seasons it does: whole hitters (all their seasons) are resampled 300 times and every number is refit, season by season, on each resample (the target and tau of the one-factor numbers by DerSimonian-Laird, the two-part prior by its EM at 150 steps instead of 400, which on the real sample moves no level by more than 6e-17 runs). On half a season, two thirds and three quarters the fits are held fixed: that SE measures how much the pull differs between hitters, overstates the level's uncertainty (on full seasons it runs 2.3 to 7.4 times the refit figure for today's number and the two-part number), and no significance is read from it.

| Method | Half a season | Two thirds | Three quarters | Full season (as saved) | Full season, 95% interval (refit) | Full season, points |
|---|---|---|---|---|---|---|
| Today's: one factor on the total | -0.17 (0.16) | -0.25 (0.14) | -0.27 (0.13) | -0.30 (0.05) | -0.39 to -0.21 | -0.79 (0.13) |
| Today's tau, random-effects target | -0.07 (0.16) | -0.13 (0.14) | -0.15 (0.13) | -0.16 (0.03) | -0.22 to -0.11 | -0.44 (0.07) |
| Today's tau, plain-mean target | -0.04 (0.16) | -0.08 (0.14) | -0.10 (0.13) | -0.12 (0.02) | -0.16 to -0.08 | -0.31 (0.05) |
| Choices and contact shrunk together (two-part) | +0.21 (0.15) | +0.20 (0.14) | +0.19 (0.14) | +0.16 (0.02) | +0.12 to +0.19 | +0.44 (0.04) |
| Two-part, fitted prior means (saved until 2026-12-06) | +1.02 (0.15) | +0.75 (0.14) | +0.66 (0.14) | +0.48 (0.03) | +0.42 to +0.53 | +1.28 (0.08) |

Season to season: the SD of the 6 season means over the square root of 6, and the seasons whose mean has the sign of the pooled level. Seasons share a method and a league, so this is a check on the resampled SE, not a replacement for it.

| Method | Half a season: season SE; seasons with the same sign | Two thirds: season SE; seasons with the same sign | Three quarters: season SE; seasons with the same sign | Full season (as saved): season SE; seasons with the same sign |
|---|---|---|---|---|
| Today's: one factor on the total | 0.07; 5 of 6 | 0.05; 6 of 6 | 0.05; 6 of 6 | 0.05; 6 of 6 |
| Today's tau, random-effects target | 0.04; 5 of 6 | 0.03; 6 of 6 | 0.03; 6 of 6 | 0.03; 6 of 6 |
| Today's tau, plain-mean target | 0.03; 5 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 |
| Choices and contact shrunk together (two-part) | 0.01; 6 of 6 | 0.01; 6 of 6 | 0.01; 6 of 6 | 0.01; 6 of 6 |
| Two-part, fitted prior means (saved until 2026-12-06) | 0.02; 6 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 |

The same on games the fit did not see. Mean miss is the average of (held-out raw value minus the number), runs per 600 PA, standard error in brackets with the fits held fixed: negative means the number sits too high, positive too low. On split halves this is the half-season column above and not a second test: with both directions of a season scored, the mean miss is identically the mean of (raw minus the number) on the fit halves (the unshrunk number's own mean miss is +0.00 with a standard error of 0.00). Next season is a separate sample.

| Method | Split halves, mean miss (SE) | Folds with the number too low | Split halves, MSE vs today's | Sum of squared calibration misses | Next season, mean miss (SE) | Next season 100 PA, mean miss (SE) | Next season, MSE vs today's (qualified both / 100 PA) |
|---|---|---|---|---|---|---|---|
| Today's: one factor on the total | -0.17 (0.16) | 5 of 12 |  | 29.08 | -0.31 (0.20) | -0.51 (0.19) |  |
| Today's tau, random-effects target | -0.07 (0.16) | 6 of 12 | -0.2% | 29.29 | -0.18 (0.20) | -0.38 (0.19) | -0.4% / -0.4% |
| Today's tau, plain-mean target | -0.04 (0.16) | 5 of 12 | -0.2% | 29.23 | -0.13 (0.20) | -0.34 (0.19) | -0.5% / -0.6% |
| Choices and contact shrunk together (two-part) | +0.21 (0.15) | 9 of 12 | -9.9% | 6.34 | +0.26 (0.21) | +0.06 (0.21) | -4.7% / -5.1% |
| Two-part, fitted prior means (saved until 2026-12-06) | +1.02 (0.15) | 12 of 12 | -8.7% | 14.49 | +0.57 (0.21) | +0.37 (0.21) | -4.3% / -5.0% |

On full seasons today's number sits 0.30 runs (0.8 points) above the plain mean of raw (SE 0.05 with every number refit on each hitter resample, 6.4 standard errors from zero; the same sign in 6 of 6 seasons); fit on half a season, 0.17 runs above it (SE 0.16, fits held fixed). Moving only its target to the random-effects mean brings the full-season level to -0.16 and the half-season one to -0.07; moving it to the plain mean, to -0.12 and -0.04. On split halves that changes the mean squared error by -0.2% and -0.2% (the random-effects target is better in 6 of 6 seasons).

The two-part number as step 04 saves it, shrunk toward the plain means, sits 0.16 runs (0.4 points) below the plain mean of raw (SE 0.02 with every number refit on each hitter resample, 9.9 standard errors from zero; the same sign in 6 of 6 seasons). Fit on half a season it sits 0.21 runs below it (SE 0.15 with the fits held fixed, so no significance is read from it; too low in 9 of 12 folds), +0.20 at two thirds and +0.19 at three quarters. What is left of its level works part by part (the last rows of the parts table): each part's gap between the plain and the fitted mean, times the share of that part a hitter's number keeps, added up. The plain mean of contact sits above its fitted mean (+0.55 to +0.72 runs a season). That gap comes from sampling noise: the correlation between a hitter's contact sampling variance and his contact value is +0.54 to +0.70 a season, and that variance is larger the fewer games the fit sees. The gap in choices goes the other way (-0.16 to -0.11), and choices keep 0.78 to 0.86 of themselves against 0.40 to 0.50 for contact, so the choices term (-0.12 to -0.09) offsets the contact term (+0.22 to +0.31). On fewer games the level is about the same: the half-season figure is within its own SE of the full-season one. With the prior means at the fitted means, as step 04 saved it until 2026-12-06, the level is +0.48 (SE 0.03, every number refit) on full seasons and +1.02 (SE 0.15, fits held fixed) on half a season, the mean squared error on split halves -8.7% against today's (-9.9% as saved) and the four squared calibration misses add up to 14.49 (6.34 as saved, 29.08 today's). So the fitted prior means buy nothing over the plain ones: the gain is the two spreads, and the lower level that comes with the fitted means has no return. The plain means were chosen on 2026-12-06, after the fitted-mean version's level miss was seen on these six seasons, so these in-sample numbers describe the saved column and are not a test of it; the 2027 fold is the clean test.

The mean of (two-part minus headline) above is both levels at once: on average over the seasons, +0.8 points of the headline against the plain mean of raw and -0.4 of the two-part number against it. Next season's raw value is a weaker test of a level, since the hitters who come back are not a random draw of those who qualified; it is shown for completeness.

## Shape of the spread between hitters

A normal prior is symmetric. Skewness and excess kurtosis of (raw minus the random-effects mean) / sqrt(SE^2 + tau^2), and of the two parts the same way (each about its fitted prior mean, over sqrt(sampling + prior variance)); with about 265 hitters a season the standard error of a skewness is about 0.15.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mean |
|---|---|---|---|---|---|---|---|
| Skewness, total | +0.29 | -0.04 | +0.03 | +0.11 | +0.02 | -0.16 | +0.04 |
| Skewness, choices | -0.16 | -0.12 | -0.05 | -0.13 | -0.28 | -0.09 | -0.14 |
| Skewness, contact | +0.09 | -0.02 | +0.11 | +0.15 | -0.10 | +0.11 | +0.06 |
| Excess kurtosis, total | +0.19 | -0.47 | -0.37 | -0.29 | -0.31 | +0.44 | -0.13 |
| tau, heavier-chasing half (runs) | 3.68 | 4.28 | 5.61 | 4.66 | 4.83 | 6.02 | 4.85 |
| tau, lighter-chasing half (runs) | 5.88 | 5.51 | 6.66 | 5.27 | 5.58 | 5.41 | 5.72 |

A positive skew is a shorter tail below the mean than above it. A normal prior would then believe a very low raw number too readily and the lowest hitters would come out too low, which is the direction of the bottom-15 miss; a negative skew works the other way. The total's skewness averages +0.04 over the seasons, the choices part -0.14 and the contact part +0.06. The largest single-season value of the three is +0.29, against a standard error of about 0.15, and no skewed prior was fitted here. The two tau rows fit the spread between hitters separately on the heavier- and the lighter-chasing half of each season (each is smaller than the whole season's, since the split removes the difference between the halves).

## Step 04's standard error

Step 04's standard error takes a hitter's pitches as independent. The same standard error with pitches clustered by game, and by plate appearance, over the independent one, for the median qualified hitter:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Clustered by game | 1.002 | 1.001 | 1.012 | 1.008 | 1.010 | 1.002 |
| Clustered by plate appearance | 1.002 | 1.002 | 1.002 | 1.000 | 1.001 | 1.002 |

A ratio of 1.010 is a standard error 1% too small. Nothing here is corrected for it.

## The two-part prior

Runs per 600 PA. The spreads and the correlation are the EM's fit; the means are in The shrink target and the level. Reliability is the prior variance over itself plus the median hitter's sampling variance.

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
| Today's tau, plain-mean target | -0.48 | 0.12 | 1.3 | 1.000 | 0 | 0 | -0.6 | -0.4 |  |
| Count groups shrunk separately, summed | -0.05 | 3.13 | 13.6 | 0.987 | 30 | 44 | +2.9 | -3.2 |  |
| Choices and contact shrunk separately, summed | -3.65 | 7.58 | 42.8 | 0.911 | 108 | 172 | -16.7 | +4.6 |  |
| Raw choices plus shrunk contact | -3.83 | 9.06 | 52.2 | 0.898 | 133 | 178 | -19.7 | +6.9 |  |
| Count groups shrunk together | -0.79 | 2.59 | 19.7 | 0.982 | 20 | 74 | -1.8 | +0.3 | 10.4 |
| Choices and contact shrunk together (two-part) | -1.23 | 6.10 | 28.2 | 0.908 | 87 | 170 | -10.0 | +3.2 | 9.1 |
| Two-part, fitted prior means (saved until 2026-12-06) | -2.07 | 6.18 | 29.3 | 0.906 | 88 | 171 | -11.0 | +2.5 | 9.1 |
| Count x mechanism shrunk together (four parts) | -3.39 | 7.53 | 35.7 | 0.888 | 123 | 185 | -13.9 | +2.0 | 8.2 |

## Repeatability, chase rate and offense (reported, not a gate)

Mean of the seasons. Offense is step 05's runs per 600 PA: the same season without plate appearances ending on a chased ball in play, and the next season's.

| Method | Year-to-year r | The part beyond chase rate, r | r with next season's raw | R squared with chase rate (range) | r with same-season offense | r with next season's offense |
|---|---|---|---|---|---|---|
| Unshrunk | 0.652 | 0.403 | 0.652 | 0.49-0.63 | 0.277 | 0.227 |
| Today's: one factor on the total | 0.649 | 0.403 | 0.649 | 0.49-0.62 | 0.272 | 0.224 |
| Today's tau, random-effects target | 0.651 | 0.405 | 0.650 | 0.49-0.62 | 0.272 | 0.224 |
| Today's tau, plain-mean target | 0.651 | 0.405 | 0.651 | 0.49-0.62 | 0.273 | 0.224 |
| Count groups shrunk separately, summed | 0.652 | 0.392 | 0.649 | 0.51-0.64 | 0.264 | 0.222 |
| Choices and contact shrunk separately, summed | 0.774 | 0.379 | 0.673 | 0.76-0.85 | 0.252 | 0.211 |
| Raw choices plus shrunk contact | 0.781 | 0.378 | 0.671 | 0.78-0.87 | 0.250 | 0.208 |
| Count groups shrunk together | 0.657 | 0.383 | 0.648 | 0.52-0.65 | 0.264 | 0.223 |
| Choices and contact shrunk together (two-part) | 0.769 | 0.375 | 0.672 | 0.76-0.85 | 0.249 | 0.209 |
| Two-part, fitted prior means (saved until 2026-12-06) | 0.771 | 0.378 | 0.672 | 0.76-0.85 | 0.249 | 0.209 |
| Count x mechanism shrunk together (four parts) | 0.812 | 0.523 | 0.688 | 0.77-0.86 | 0.228 | 0.195 |

The unshrunk number has the highest correlation with offense in the table, so this column cannot tell a good shrinkage from a bad one. The contact part carries general hitting ability; an estimator that discounts its noise moves toward chase rate and away from offense. How far Chase+ should be allowed to move toward chase rate is a choice about what the stat is for, not something this check can settle.

## The 2027 fold (written 2026-12-05, before any 2027 pitch)

Changed 2026-12-06, before any 2027 pitch: the two-part column the fold tests became the plain-mean version step 04 now saves. The fitted-mean version, the subject when the fold was written, is still scored as its own row (Two-part, fitted prior means (saved until 2026-12-06)). The settings are unchanged.

Fit on 2026, score 2027's raw value (hitters qualified in both, and the 100 PA sample weighted by second-season pitches); fit on one half of 2027's games, score the other, both directions. Scored once, on the finished season (at least 95% of a full season's games in the pitch file).

This is not the pooled rule again. Gate A2 leans on five season pairs, and one pair cannot carry it: the sign of a single pair's difference is close to a coin toss for an effect of 1%. So the fold has three readings. **SUPPORTS**: lower error on the season's split halves with the interval excluding zero, A3 as above, and next season the hitter-resampled 95% interval of the difference on the 100 PA pitch-weighted sample lies wholly below zero, with a lower error on the hitters qualified in both seasons too. **AGAINST**: the split-half interval lies wholly above zero, or the next-season one does (with a higher error on the qualified-in-both sample too). **INCONCLUSIVE**: anything else, which is the likely result.

What one pair has been able to say: the same next-season reading applied to each 2021-2026 pair on its own, for the two-part number (100 PA pitch-weighted sample; these pairs are in sample, so this shows the power of the reading, not a result).

| Fit season | Pairs of hitter-seasons | MSE vs today's | 95% interval of the difference | Share of resamples with two-part better | Qualified in both, MSE vs today's | Reads |
|---|---|---|---|---|---|---|
| 2021 | 228 | -3.2% | -5.51 to +2.92 | 0.75 | -0.4% | inconclusive |
| 2022 | 240 | -14.6% | -14.53 to -3.57 | 1.00 | -14.9% | for |
| 2023 | 254 | -2.0% | -5.04 to +3.31 | 0.64 | -1.6% | inconclusive |
| 2024 | 240 | -0.4% | -3.49 to +3.09 | 0.54 | -1.5% | inconclusive |
| 2025 | 242 | -2.6% | -5.23 to +2.10 | 0.80 | -2.2% | inconclusive |

For 1, against 0, inconclusive 4 of 5.

**Status: waiting for 2027.**
