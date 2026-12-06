# Is one shrinkage factor on the total right for xChase+?

Qualified hitter-seasons, 2021-2026, from `scripts/27_check_shrinkage.py`. Step 04 pulls a hitter's whole xChase+ toward the season mean by one factor. This rebuilds that number and 10 other estimators from the priced pitch file and scores each on games it was not fit on. Errors are in runs per 600 PA; standard errors and intervals resample whole hitters. The level's standard error on full seasons refits every number on each resample (300 resamples; the count groups shrunk together and the four-part model are not refit); every other level standard error holds the fits fixed, which overstates the level's uncertainty, and is labelled so.

This script's rebuild of step 04's headline differs from the saved column by at most 1e-13 points, and of `xchase_plus_two_part` by at most 2e-13.

## The verdict

**KEEP BESIDE** for the two-part shrinkage (choices and contact shrunk together): A1 holds, A2 (next season) fails.

The rule was set on these same seasons with the results in view. It is a decision rule, not a pre-registration, and rerunning it on the same pitches confirms nothing. The one test it could not have shaped is the 2027 fold at the end of this file.

The verdict is for this run alone: Chase+ and xChase+ are checked separately and need not agree. Step 04's headline is the one factor on the total in both runs whatever is printed here (`SHRINKAGE_METHOD` in `scripts/chase_model.py`), and the two-part number is saved beside it.

The level (not a gate), as the mean of (raw minus the number) per 600 PA over the hitters a number is fit on: on full seasons, which are the columns step 04 saves, today's number sits 0.30 runs (0.8 points) above the plain mean of the same hitters' raw numbers (SE 0.03 with every number refit on each hitter resample, 10.7 standard errors from zero; the same sign in 6 of 6 seasons) and the two-part number 0.04 runs (0.1 points) below it (SE 0.01 with every number refit on each hitter resample, 2.9 standard errors from zero; the same sign in 6 of 6 seasons). Fit on half a season (the mean miss on split halves, which is the same statistic) today's sits 0.42 runs above it (SE 0.12 with the fits held fixed, which overstates the level's uncertainty; the same sign in 6 of 6 seasons) and the two-part number 0.05 runs below it (SE 0.12 with the fits held fixed, which overstates the level's uncertainty; the same sign in 5 of 6 seasons), and no significance is read from those SEs. So `xchase_plus_two_part` as step 04 saves it is biased low by about 0.04 runs (0.1 points), small but detectable (SE 0.01 with every number refit on each hitter resample, 95% interval +0.01 to +0.06 runs; low in 6 of 6 seasons); today's number is off by about 8.6 times as much, the other way. Fit on less of a season its level is about the same (+0.05 on half a season, +0.05 on two thirds, +0.04 on three quarters, +0.04 on a full season; the half-season figure is within its own SE of 0.12, fits held fixed, of the full-season one). Since 2026-12-06 step 04 saves the two-part number shrunk toward the plain means of the two parts. Until then it shrank toward the EM's fitted means, and that version sits +0.12 (SE 0.02 with every number refit on each hitter resample, 6.1 standard errors from zero) on full seasons and +0.34 (SE 0.12, fits held fixed) on half a season, with a squared error -8.7% against today's on split halves, against -8.8% as saved (see The shrink target and the level). The plain means were chosen after the fitted-mean version's level miss was seen on these seasons, so these figures describe the saved column and are not a test of it; the 2027 fold is the clean test.

| Method | A1 split halves | A2 next season (qualified both / 100 PA) | A3 calibration vs today's | Verdict | Decided by | Level fit on half a season: mean miss on split halves (SE, fits held fixed), not a gate | Level of the full-season number: raw minus the number (SE, every number refit), not a gate |
|---|---|---|---|---|---|---|---|
| Unshrunk | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails | +0.00 (0.00) | +0.00 (0.00) |
| Today's tau, random-effects target | holds | holds (holds / holds) | fails | KEEP BESIDE | A1 holds, A3 (calibration) fails | -0.23 (0.11) | -0.16 (0.02) |
| Today's tau, plain-mean target | holds | holds (holds / holds) | fails | KEEP BESIDE | A1 holds, A3 (calibration) fails | -0.16 (0.11) | -0.13 (0.01) |
| Count groups shrunk separately, summed | fails | fails (holds / fails) | fails | DROP | A1 (split halves) fails | -0.54 (0.16) | -0.47 (0.04) |
| Choices and contact shrunk separately, summed | holds | fails (fails / fails) | fails | KEEP BESIDE | A1 holds, A2 (next season) and A3 (calibration) fail | +0.94 (0.10) | +0.51 (0.04) |
| Raw choices plus shrunk contact | fails | fails (fails / fails) | fails | DROP | A1 (split halves) fails | +1.08 (0.11) | +0.58 (0.03) |
| Count groups shrunk together | holds | fails (fails / holds) | holds | KEEP BESIDE | A1 holds, A2 (next season) fails | -0.19 (0.11) | -0.20 (0.07), fits held fixed |
| Choices and contact shrunk together (two-part) | holds | fails (fails / fails) | holds | KEEP BESIDE | A1 holds, A2 (next season) fails | +0.05 (0.12) | +0.04 (0.01) |
| Two-part, fitted prior means (saved until 2026-12-06) | holds | fails (fails / fails) | holds | KEEP BESIDE | A1 holds, A2 (next season) fails | +0.34 (0.12) | +0.12 (0.02) |
| Count x mechanism shrunk together (four parts) | holds | fails (fails / fails) | holds | KEEP BESIDE | A1 holds, A2 (next season) fails | +0.79 (0.12) | +0.42 (0.09), fits held fixed |

A1: lower mean squared error on split halves, the 95% interval excludes zero, better in at least 5 of 6 seasons. A2: lower mean squared error next season, and the interval excludes zero or it is better in at least 4 of 5 season pairs, on both samples. A3: at none of four places is the miss larger than today's by more than 2 standard errors of the difference, and the four squared misses add up to less than today's. ADOPT needs all three, KEEP BESIDE needs A1, DROP is A1 failing. Offense is reported below and is not a gate. The mean miss is the average of (held-out raw value minus the number): positive means the number sits too low. On split halves it is not an out-of-sample test of the level: with both directions of a season scored it is identically the mean of (raw minus the number) on the fit halves, which is why the unshrunk row reads +0.00 (0.00). So it is the level of a number fit on half a season, and the last column is the same statistic on full seasons, the columns step 04 saves. The level is a function of the fit (the fitted-mean two-part number's is exactly the plain mean minus its fitted prior mean; the saved one's is each part's gap between the plain and the fitted mean times the share of that part a hitter's number keeps, added up), so only the last column's SE, which refits every number on each hitter resample, measures how uncertain the level is; the half-season SE holds the fits fixed and measures how much the pull differs between hitters (on full seasons that figure is 2.5 to 6.9 times the refit one for today's number and the two-part number). The two rows that only move today's target were added to describe the level. The two-part row with the fitted prior means is the version step 04 saved until 2026-12-06; the plain means of the saved row were chosen after its level miss was seen.

## This season's level: games the fit did not see

### Split halves (fit on half the games, score the other half)

3188 hitter-folds, 571 hitters. Today's mean squared error 48.11, of which 28.47 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 58.49 | +21.6% | +8.34 to +12.66 | 0 of 6 | +52.9% | 0.65 | +0.00 | -0.05 |
| Today's: one factor on the total | 48.11 |  |  |  |  | 0.97 | -0.42 |  |
| Today's tau, random-effects target | 47.87 | -0.5% | -0.33 to -0.14 | 6 of 6 | -1.2% | 0.97 | -0.23 |  |
| Today's tau, plain-mean target | 47.80 | -0.6% | -0.44 to -0.17 | 6 of 6 | -1.6% | 0.97 | -0.16 |  |
| Count groups shrunk separately, summed | 47.95 | -0.3% | -1.13 to +0.75 | 2 of 6 | -0.8% | 1.19 | -0.54 | 0.58 |
| Choices and contact shrunk separately, summed | 46.00 | -4.4% | -3.43 to -0.79 | 5 of 6 | -10.8% | 0.85 | +0.94 | 0.72 |
| Raw choices plus shrunk contact | 50.44 | +4.8% | +0.79 to +3.94 | 0 of 6 | +11.9% | 0.73 | +1.08 | 0.45 |
| Count groups shrunk together | 46.42 | -3.5% | -2.35 to -1.11 | 6 of 6 | -8.6% | 0.97 | -0.19 | 0.95 |
| Choices and contact shrunk together (two-part) | 43.89 | -8.8% | -5.45 to -3.11 | 6 of 6 | -21.5% | 0.96 | +0.05 | 0.95 |
| Two-part, fitted prior means (saved until 2026-12-06) | 43.93 | -8.7% | -5.45 to -3.00 | 6 of 6 | -21.3% | 0.96 | +0.34 | 0.95 |
| Count x mechanism shrunk together (four parts) | 42.11 | -12.5% | -7.69 to -4.46 | 6 of 6 | -30.6% | 0.95 | +0.79 | 0.89 |

### Fit on two thirds of the games, score the remaining third

4782 hitter-folds, 571 hitters. Today's mean squared error 57.46, of which 43.02 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 62.98 | +9.6% | +4.63 to +6.39 | 0 of 6 | +38.2% | 0.73 | -0.02 | 0.02 |
| Today's: one factor on the total | 57.46 |  |  |  |  | 0.99 | -0.39 |  |
| Today's tau, random-effects target | 57.25 | -0.4% | -0.28 to -0.13 | 6 of 6 | -1.4% | 0.99 | -0.22 |  |
| Today's tau, plain-mean target | 57.20 | -0.4% | -0.35 to -0.16 | 6 of 6 | -1.8% | 0.99 | -0.17 |  |
| Count groups shrunk separately, summed | 57.85 | +0.7% | -0.29 to +1.07 | 1 of 6 | +2.8% | 1.18 | -0.54 | 0.40 |
| Choices and contact shrunk separately, summed | 55.78 | -2.9% | -2.55 to -0.75 | 6 of 6 | -11.6% | 0.87 | +0.72 | 0.71 |
| Raw choices plus shrunk contact | 58.50 | +1.8% | +0.01 to +2.13 | 0 of 6 | +7.3% | 0.78 | +0.82 | 0.47 |
| Count groups shrunk together | 56.41 | -1.8% | -1.50 to -0.63 | 6 of 6 | -7.3% | 0.99 | -0.22 | 0.85 |
| Choices and contact shrunk together (two-part) | 54.44 | -5.2% | -3.80 to -2.19 | 6 of 6 | -20.9% | 0.98 | +0.03 | 0.92 |
| Two-part, fitted prior means (saved until 2026-12-06) | 54.44 | -5.2% | -3.82 to -2.17 | 6 of 6 | -20.9% | 0.98 | +0.21 | 0.92 |
| Count x mechanism shrunk together (four parts) | 53.01 | -7.7% | -5.48 to -3.38 | 6 of 6 | -30.8% | 0.97 | +0.63 | 0.86 |

### Fit on three quarters of the games, score the remaining quarter

6376 hitter-folds, 571 hitters. Today's mean squared error 74.04, of which 57.84 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 79.16 | +6.9% | +4.29 to +5.98 | 0 of 6 | +31.5% | 0.74 | -0.04 | -0.05 |
| Today's: one factor on the total | 74.04 |  |  |  |  | 0.98 | -0.40 |  |
| Today's tau, random-effects target | 73.85 | -0.3% | -0.26 to -0.13 | 6 of 6 | -1.2% | 0.97 | -0.23 |  |
| Today's tau, plain-mean target | 73.81 | -0.3% | -0.32 to -0.16 | 6 of 6 | -1.5% | 0.97 | -0.19 |  |
| Count groups shrunk separately, summed | 74.11 | +0.1% | -0.58 to +0.70 | 1 of 6 | +0.4% | 1.15 | -0.55 | 0.54 |
| Choices and contact shrunk separately, summed | 72.46 | -2.1% | -2.37 to -0.80 | 6 of 6 | -9.8% | 0.87 | +0.62 | 0.71 |
| Raw choices plus shrunk contact | 74.83 | +1.1% | -0.12 to +1.67 | 1 of 6 | +4.9% | 0.79 | +0.71 | 0.47 |
| Count groups shrunk together | 72.86 | -1.6% | -1.61 to -0.80 | 6 of 6 | -7.3% | 0.98 | -0.25 | 0.95 |
| Choices and contact shrunk together (two-part) | 71.19 | -3.9% | -3.58 to -2.18 | 6 of 6 | -17.6% | 0.97 | +0.00 | 0.95 |
| Two-part, fitted prior means (saved until 2026-12-06) | 71.16 | -3.9% | -3.62 to -2.18 | 6 of 6 | -17.8% | 0.97 | +0.15 | 0.95 |
| Count x mechanism shrunk together (four parts) | 69.62 | -6.0% | -5.44 to -3.44 | 6 of 6 | -27.3% | 0.96 | +0.53 | 0.88 |

### Halves by date (games up to the season's median game date against the later ones)

3184 hitter-folds, 570 hitters. Today's mean squared error 58.66, of which 30.91 is the scored games' own sampling noise.

| Method | MSE | vs today's | 95% interval of the difference | Seasons better | Error with target noise out, vs today's | Slope | Mean miss | Held-out games side with this much of the move |
|---|---|---|---|---|---|---|---|---|
| Unshrunk | 74.00 | +26.1% | +12.89 to +18.16 | 0 of 6 | +55.3% | 0.60 | +0.00 | -0.14 |
| Today's: one factor on the total | 58.66 |  |  |  |  | 0.92 | -0.48 |  |
| Today's tau, random-effects target | 58.43 | -0.4% | -0.34 to -0.13 | 6 of 6 | -0.8% | 0.92 | -0.28 |  |
| Today's tau, plain-mean target | 58.38 | -0.5% | -0.44 to -0.13 | 6 of 6 | -1.0% | 0.92 | -0.19 |  |
| Count groups shrunk separately, summed | 58.02 | -1.1% | -1.66 to +0.37 | 5 of 6 | -2.3% | 1.13 | -0.61 | 0.71 |
| Choices and contact shrunk separately, summed | 57.99 | -1.1% | -1.98 to +0.65 | 4 of 6 | -2.4% | 0.79 | +0.88 | 0.59 |
| Raw choices plus shrunk contact | 64.40 | +9.8% | +3.98 to +7.55 | 0 of 6 | +20.7% | 0.68 | +1.04 | 0.33 |
| Count groups shrunk together | 57.46 | -2.0% | -1.94 to -0.49 | 5 of 6 | -4.3% | 0.92 | -0.23 | 0.78 |
| Choices and contact shrunk together (two-part) | 55.35 | -5.6% | -4.47 to -2.17 | 6 of 6 | -11.9% | 0.90 | +0.01 | 0.83 |
| Two-part, fitted prior means (saved until 2026-12-06) | 55.24 | -5.8% | -4.63 to -2.26 | 6 of 6 | -12.3% | 0.90 | +0.27 | 0.84 |
| Count x mechanism shrunk together (four parts) | 54.32 | -7.4% | -5.97 to -2.82 | 6 of 6 | -15.6% | 0.89 | +0.78 | 0.76 |

Slope is the scored games' raw value regressed on the prediction: 1 is calibrated, above 1 over-shrunk, below 1 under-shrunk. The percentage against today's depends on how noisy the scored sample is (a half, a third, a quarter of a season); the error with the target's own noise taken out does not, and is the figure to quote.

The first three designs split a season's games at random (by game_pk, which does not follow the calendar). The fourth predicts the later part of a season from the earlier part and the reverse, so it also carries whatever changed in a hitter between the two: today's error with target noise out is 27.75 there against 19.64 on split halves.

**Error variance of the two-part number against today's, target noise out:** -21%, -21%, -18% on the three random splits and -12% on halves by date. The fitted model's own figure for a full season is -17% (posterior variance), and the median plus-or-minus goes from 8.8 to 8.1 points.

Split halves again with each half on its own pitches-per-PA scale instead of the full season's: two-part against today's -8.7% (interval -5.41 to -3.10).

## Calibration: where each number misses

Mean of (held-out raw value minus prediction), runs per 600 PA, standard error in brackets. Positive means the hitters there did better than the number said.

### Split halves (fit on half the games, score the other half)

| Method | Its own top 15 | Its own bottom 15 | The most selective tenth | The heaviest-chasing tenth | Sum of squared misses |
|---|---|---|---|---|---|
| Unshrunk | -6.16 (0.71) | +7.55 (0.82) | -1.61 (0.31) | +1.47 (0.36) | 99.68 |
| Today's: one factor on the total | -0.53 (0.62) | +0.85 (0.84) | +1.77 (0.31) | -2.85 (0.43) | 12.23 |
| Today's tau, random-effects target | -0.38 (0.62) | +1.02 (0.84) | +1.93 (0.31) | -2.63 (0.43) | 11.81 |
| Today's tau, plain-mean target | -0.32 (0.61) | +1.09 (0.84) | +1.99 (0.31) | -2.54 (0.43) | 11.74 |
| Count groups shrunk separately, summed | +1.65 (0.59) | -1.93 (0.82) | +2.89 (0.35) | -3.99 (0.48) | 30.77 |
| Choices and contact shrunk separately, summed | -0.90 (0.57) | +4.35 (0.72) | +0.39 (0.32) | +2.74 (0.43) | 27.40 |
| Raw choices plus shrunk contact | -2.96 (0.61) | +6.85 (0.72) | -1.24 (0.34) | +4.89 (0.46) | 81.11 |
| Count groups shrunk together | -0.34 (0.54) | +0.88 (0.78) | +1.42 (0.33) | -1.90 (0.43) | 6.50 |
| Choices and contact shrunk together (two-part) | -0.06 (0.57) | +1.36 (0.72) | +0.79 (0.34) | +0.48 (0.45) | 2.72 |
| Two-part, fitted prior means (saved until 2026-12-06) | +0.25 (0.56) | +1.68 (0.72) | +1.05 (0.34) | +0.81 (0.45) | 4.65 |
| Count x mechanism shrunk together (four parts) | +0.41 (0.55) | +1.93 (0.64) | +1.08 (0.36) | +1.96 (0.44) | 8.90 |

### Halves by date (games up to the season's median game date against the later ones)

| Method | Its own top 15 | Its own bottom 15 | The most selective tenth | The heaviest-chasing tenth | Sum of squared misses |
|---|---|---|---|---|---|
| Unshrunk | -6.81 (0.72) | +8.67 (0.81) | -2.99 (0.39) | +2.27 (0.38) | 135.58 |
| Today's: one factor on the total | -0.87 (0.61) | +0.77 (0.79) | +0.48 (0.40) | -2.31 (0.45) | 6.88 |
| Today's tau, random-effects target | -0.70 (0.61) | +1.10 (0.79) | +0.65 (0.40) | -2.07 (0.45) | 6.40 |
| Today's tau, plain-mean target | -0.63 (0.61) | +1.10 (0.79) | +0.73 (0.40) | -1.97 (0.45) | 6.01 |
| Count groups shrunk separately, summed | +0.62 (0.64) | -1.13 (0.80) | +1.71 (0.45) | -3.64 (0.50) | 17.84 |
| Choices and contact shrunk separately, summed | -2.04 (0.63) | +4.09 (0.61) | -0.97 (0.40) | +3.30 (0.41) | 32.68 |
| Raw choices plus shrunk contact | -4.16 (0.69) | +7.38 (0.59) | -2.71 (0.41) | +5.53 (0.42) | 109.72 |
| Count groups shrunk together | -1.70 (0.67) | +1.28 (0.79) | +0.19 (0.43) | -1.51 (0.45) | 6.84 |
| Choices and contact shrunk together (two-part) | -1.24 (0.65) | +1.65 (0.64) | -0.51 (0.42) | +1.03 (0.42) | 5.60 |
| Two-part, fitted prior means (saved until 2026-12-06) | -0.92 (0.64) | +1.92 (0.63) | -0.27 (0.42) | +1.33 (0.42) | 6.37 |
| Count x mechanism shrunk together (four parts) | -0.91 (0.62) | +2.81 (0.65) | -0.14 (0.45) | +2.48 (0.43) | 14.89 |

**Both numbers overstate how bad their own bottom 15 are, and the two-part number more on split halves.** On split halves today's bottom 15 did +0.85 runs (+2.3 points, SE 0.84 runs) better than it said, the two-part number's +1.36 (+3.8 points, SE 0.72). On halves by date: +0.77 (SE 0.79) and +1.65 (SE 0.64). The bottom of the board is where the coaching profiles and the biggest-losses list pick hitters.

## The limitation: one factor does not know chase rate

Hitters sorted by the fit sample's chase rate. Applied is how far today's shrinkage moved the tenth toward the mean; the miss is what the held-out games say was too much (heaviest chasers, negative: they did worse than the number said) or too little.

| Fit on | End | Applied, runs | Today's miss, runs (SE) | Today's miss, points (SE) | Share of the pull not backed | Two-part miss, runs (SE) | Share of today's miss removed |
|---|---|---|---|---|---|---|---|
| half a season | heaviest-chasing tenth | +4.32 | -2.85 (0.43) | -7.7 (1.2) | 0.66 | +0.48 (0.45) | 83% |
| half a season | most selective tenth | -3.37 | +1.77 (0.31) | +4.7 (0.8) | 0.52 | +0.79 (0.34) | 55% |
| two thirds | heaviest-chasing tenth | +3.52 | -2.70 (0.30) | -7.2 (0.8) | 0.77 | +0.23 (0.34) | 91% |
| two thirds | most selective tenth | -2.71 | +1.46 (0.24) | +3.9 (0.6) | 0.54 | +0.72 (0.27) | 51% |
| three quarters | heaviest-chasing tenth | +3.30 | -2.59 (0.28) | -7.0 (0.7) | 0.78 | +0.13 (0.35) | 95% |
| three quarters | most selective tenth | -2.44 | +1.32 (0.23) | +3.6 (0.6) | 0.54 | +0.65 (0.27) | 51% |

A full season cannot be scored against itself. Three readings of it, none a direct measurement: (a) the miss at half and three quarters of a season continued in a straight line to a whole one; (b) the full-season pull at each end times the share of the pull not backed at three quarters; (c) how far the saved two-part number moves that tenth on full seasons, with the two-part number's own level error (-0.1 points: its mean minus the plain mean of the same hitters' raw numbers, see The shrink target and the level) taken out. All three are readings of today's miss as the tables above measure it, which includes today's own level error, so (c) leaves that part in; the last column is the whole two-part move, with the two-part number's level error in as well.

| End | Full-season pull, points | (a) trend, points | (b) share, points | (c) two-part move less its own level, points | Two-part minus headline, points |
|---|---|---|---|---|---|
| heaviest-chasing tenth | +7.0 | -6.2 | -5.5 | -6.2 | -6.3 |
| most selective tenth | -5.2 | +2.3 | +2.8 | +1.4 | +1.3 |

Reading (b) carries the share of the pull not backed at three quarters over to a full season unchanged. At the heaviest-chasing tenth it was 0.66 at half a season, 0.77 at two thirds and 0.78 at three quarters: it was higher at three quarters than at half a season, so (b) is more likely too small than too large there; at the most selective tenth it was 0.52 at half a season, 0.54 at two thirds and 0.54 at three quarters: it barely moved with the fit share.

Sorted by the number itself: on split halves today's own top 15 miss by -0.53 runs (SE 0.62) and its own bottom 15 by +0.85 (SE 0.84). Both are within 2 standard errors of zero, so at its own extremes the one factor is about right, and the miss is by chase rate, not by the number.

## Next season

### Next season, hitters qualified in both

941 pairs, 369 hitters, 5 season pairs. Today's mean squared error 33.57.

| Method | MSE | vs today's | 95% interval of the difference | Pairs better | Slope | Next season sides with this much of the move |
|---|---|---|---|---|---|---|
| Unshrunk | 38.20 | +13.8% | +3.57 to +5.73 | 0 of 5 | 0.73 | -0.35 |
| Today's: one factor on the total | 33.57 |  |  |  | 0.90 |  |
| Today's tau, random-effects target | 33.46 | -0.3% | -0.20 to -0.02 | 4 of 5 | 0.90 |  |
| Today's tau, plain-mean target | 33.44 | -0.4% | -0.24 to -0.02 | 4 of 5 | 0.90 |  |
| Count groups shrunk separately, summed | 33.12 | -1.4% | -1.11 to +0.24 | 4 of 5 | 1.03 | 0.81 |
| Choices and contact shrunk separately, summed | 35.03 | +4.3% | +0.18 to +2.62 | 1 of 5 | 0.81 | 0.29 |
| Raw choices plus shrunk contact | 37.32 | +11.2% | +2.07 to +5.33 | 1 of 5 | 0.75 | 0.16 |
| Count groups shrunk together | 33.59 | +0.1% | -0.69 to +0.75 | 3 of 5 | 0.90 | 0.46 |
| Choices and contact shrunk together (two-part) | 33.26 | -0.9% | -1.27 to +0.64 | 2 of 5 | 0.88 | 0.56 |
| Two-part, fitted prior means (saved until 2026-12-06) | 33.28 | -0.9% | -1.28 to +0.68 | 2 of 5 | 0.88 | 0.56 |
| Count x mechanism shrunk together (four parts) | 33.09 | -1.4% | -1.95 to +1.01 | 3 of 5 | 0.87 | 0.58 |

### Next season, second season open to 100 PA, weighted by its pitches

1204 pairs, 464 hitters, 5 season pairs. Today's mean squared error 35.57.

| Method | MSE | vs today's | 95% interval of the difference | Pairs better | Slope | Next season sides with this much of the move |
|---|---|---|---|---|---|---|
| Unshrunk | 39.70 | +11.6% | +3.12 to +5.26 | 0 of 5 | 0.75 | -0.25 |
| Today's: one factor on the total | 35.57 |  |  |  | 0.93 |  |
| Today's tau, random-effects target | 35.42 | -0.4% | -0.24 to -0.06 | 5 of 5 | 0.93 |  |
| Today's tau, plain-mean target | 35.39 | -0.5% | -0.29 to -0.07 | 5 of 5 | 0.93 |  |
| Count groups shrunk separately, summed | 35.30 | -0.8% | -0.98 to +0.40 | 3 of 5 | 1.06 | 0.71 |
| Choices and contact shrunk separately, summed | 36.68 | +3.1% | +0.01 to +2.30 | 2 of 5 | 0.83 | 0.31 |
| Raw choices plus shrunk contact | 38.85 | +9.2% | +1.87 to +4.85 | 1 of 5 | 0.77 | 0.19 |
| Count groups shrunk together | 35.28 | -0.8% | -0.97 to +0.44 | 5 of 5 | 0.92 | 0.62 |
| Choices and contact shrunk together (two-part) | 35.20 | -1.0% | -1.30 to +0.55 | 3 of 5 | 0.91 | 0.54 |
| Two-part, fitted prior means (saved until 2026-12-06) | 35.19 | -1.1% | -1.32 to +0.56 | 3 of 5 | 0.90 | 0.54 |
| Count x mechanism shrunk together (four parts) | 34.77 | -2.3% | -2.30 to +0.71 | 3 of 5 | 0.89 | 0.59 |

A move away from today's number pays for itself next season only if next season sides with more than half of it (break-even 0.5). Within a season the held-out games side with 0.95 of the two-part move; next season with 0.56. Less of the move carries into next season than holds within one, and gate A2 fails (hitters qualified in both: -0.9% in mean squared error, interval of the difference -1.27 to +0.64, better in 2 of 5 season pairs; the 100 PA sample: -1.0% in mean squared error, interval of the difference -1.30 to +0.55, better in 3 of 5 season pairs): the contact discount is right for this season's level and no clear help to a forecast.

## The shrink target and the level

A shrunk number is only as well centred as what it shrinks toward, and none of the gates looks at that. Today's target is the 1/SE^2-weighted mean of the qualified hitters. Heavy chasers have larger standard errors, so they count for less and the target sits above the plain mean of the same hitters. The two-part number as saved shrinks toward the plain means of its two parts, so its target is the plain mean of raw. Its covariance is fit by maximum likelihood with the mean left free, and the mean that fit gives, each hitter weighted by the inverse of (prior + his sampling covariance) over the two parts, is not the plain mean and not the random-effects mean of the total either: it comes out below both, because a hitter's contact part is noisier the better it is (one long hit on a chase raises his mean and his variance together), so the hitters with the best contact count for less and the fitted mean of contact sits under the plain mean of contact. Step 04 shrank toward those fitted means until 2026-12-06 (the fitted-mean row). Shrunk toward the plain means the number still sits a little under them. The mean of (raw minus the number) then works part by part: each part's gap (plain minus fitted mean) times the share of that part a hitter's number keeps, averaged over hitters, and the two terms added up (the last rows of the parts table below). The fitted mean of choices sits above its plain mean, the other way from contact, and choices keep more of themselves, so the choices term takes back part of the contact term.

xChase+ points, full seasons:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Qualified hitters, plain mean of raw | 102.6 | 101.8 | 100.6 | 101.5 | 101.7 | 103.3 |
| Random-effects mean, today's tau | 103.0 | 102.4 | 101.2 | 101.8 | 102.1 | 103.6 |
| Today's target (1/SE^2 weights) | 105.1 | 104.7 | 103.9 | 103.2 | 103.8 | 105.2 |
| Two-part target (sum of the plain means of the parts) | 102.6 | 101.8 | 100.6 | 101.5 | 101.7 | 103.3 |
| Fitted-mean target (sum of the fitted prior means, saved until 2026-12-06) | 102.2 | 101.6 | 100.4 | 101.1 | 101.3 | 103.0 |
| Mean of the headline | 103.5 | 102.9 | 101.6 | 102.1 | 102.4 | 103.9 |
| Mean of the two-part number | 102.5 | 101.8 | 100.6 | 101.3 | 101.6 | 103.1 |
| Headline minus the plain mean of raw | +0.83 | +1.09 | +1.03 | +0.61 | +0.69 | +0.63 |
| Two-part minus the plain mean of raw | -0.11 | -0.00 | -0.01 | -0.16 | -0.16 | -0.13 |
| Mean of (two-part minus headline) | -0.94 | -1.09 | -1.04 | -0.76 | -0.86 | -0.76 |
| r(standard error, raw value) | -0.27 | -0.42 | -0.38 | -0.24 | -0.28 | -0.28 |

The two parts, runs per 600 PA, full seasons:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Choices, plain mean (the prior mean used) | +0.16 | -0.06 | -0.00 | -0.05 | -0.02 | +0.78 |
| Choices, fitted prior mean | +0.32 | +0.08 | +0.14 | +0.07 | +0.11 | +0.90 |
| Contact, plain mean (the prior mean used) | +0.80 | +0.70 | +0.23 | +0.59 | +0.66 | +0.64 |
| Contact, fitted prior mean | +0.46 | +0.48 | -0.00 | +0.33 | +0.38 | +0.39 |
| r(sampling variance, value), choices | -0.23 | -0.25 | -0.22 | -0.19 | -0.14 | -0.06 |
| r(sampling variance, value), contact | +0.55 | +0.46 | +0.41 | +0.53 | +0.51 | +0.46 |
| Share kept, choices (mean over hitters) | 0.84 | 0.85 | 0.87 | 0.84 | 0.86 | 0.85 |
| Share kept, contact (mean over hitters) | 0.52 | 0.56 | 0.58 | 0.63 | 0.61 | 0.62 |
| Level term, choices (plain minus fitted mean, times the share kept) | -0.14 | -0.12 | -0.13 | -0.11 | -0.11 | -0.10 |
| Level term, contact | +0.18 | +0.12 | +0.13 | +0.16 | +0.17 | +0.15 |
| Level of the saved number (the two terms added) | +0.04 | +0.00 | +0.00 | +0.06 | +0.06 | +0.05 |

The level by how much of a season a number is fit on. Each cell is the mean of (raw minus the number) over the hitters the number is fit on, runs per 600 PA, hitter-resampled standard error in brackets: negative means the number sits above the plain mean of the same hitters' raw numbers (too high), positive below it (too low). Raw is unbiased for a hitter whatever the sample, so this needs no held-out games. The full-season columns are the level of the numbers step 04 saves.

The level is a function of the fit, so its standard error has to move the fit with the hitters drawn. On full seasons it does: whole hitters (all their seasons) are resampled 300 times and every number is refit, season by season, on each resample (the target and tau of the one-factor numbers by DerSimonian-Laird, the two-part prior by its EM at 150 steps instead of 400, which on the real sample moves no level by more than 4e-17 runs). On half a season, two thirds and three quarters the fits are held fixed: that SE measures how much the pull differs between hitters, overstates the level's uncertainty (on full seasons it runs 2.5 to 6.9 times the refit figure for today's number and the two-part number), and no significance is read from it.

| Method | Half a season | Two thirds | Three quarters | Full season (as saved) | Full season, 95% interval (refit) | Full season, points |
|---|---|---|---|---|---|---|
| Today's: one factor on the total | -0.42 (0.12) | -0.37 (0.10) | -0.36 (0.09) | -0.30 (0.03) | -0.36 to -0.25 | -0.82 (0.08) |
| Today's tau, random-effects target | -0.23 (0.11) | -0.21 (0.10) | -0.19 (0.09) | -0.16 (0.02) | -0.19 to -0.13 | -0.44 (0.04) |
| Today's tau, plain-mean target | -0.16 (0.11) | -0.15 (0.10) | -0.15 (0.09) | -0.13 (0.01) | -0.16 to -0.10 | -0.35 (0.04) |
| Choices and contact shrunk together (two-part) | +0.05 (0.12) | +0.05 (0.10) | +0.04 (0.10) | +0.04 (0.01) | +0.01 to +0.06 | +0.09 (0.03) |
| Two-part, fitted prior means (saved until 2026-12-06) | +0.34 (0.12) | +0.23 (0.10) | +0.19 (0.10) | +0.12 (0.02) | +0.09 to +0.16 | +0.33 (0.05) |

Season to season: the SD of the 6 season means over the square root of 6, and the seasons whose mean has the sign of the pooled level. Seasons share a method and a league, so this is a check on the resampled SE, not a replacement for it.

| Method | Half a season: season SE; seasons with the same sign | Two thirds: season SE; seasons with the same sign | Three quarters: season SE; seasons with the same sign | Full season (as saved): season SE; seasons with the same sign |
|---|---|---|---|---|
| Today's: one factor on the total | 0.04; 6 of 6 | 0.04; 6 of 6 | 0.04; 6 of 6 | 0.03; 6 of 6 |
| Today's tau, random-effects target | 0.03; 6 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 |
| Today's tau, plain-mean target | 0.02; 6 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 | 0.01; 6 of 6 |
| Choices and contact shrunk together (two-part) | 0.02; 5 of 6 | 0.01; 6 of 6 | 0.01; 6 of 6 | 0.01; 6 of 6 |
| Two-part, fitted prior means (saved until 2026-12-06) | 0.02; 6 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 | 0.02; 6 of 6 |

The same on games the fit did not see. Mean miss is the average of (held-out raw value minus the number), runs per 600 PA, standard error in brackets with the fits held fixed: negative means the number sits too high, positive too low. On split halves this is the half-season column above and not a second test: with both directions of a season scored, the mean miss is identically the mean of (raw minus the number) on the fit halves (the unshrunk number's own mean miss is +0.00 with a standard error of 0.00). Next season is a separate sample.

| Method | Split halves, mean miss (SE) | Folds with the number too low | Split halves, MSE vs today's | Sum of squared calibration misses | Next season, mean miss (SE) | Next season 100 PA, mean miss (SE) | Next season, MSE vs today's (qualified both / 100 PA) |
|---|---|---|---|---|---|---|---|
| Today's: one factor on the total | -0.42 (0.12) | 1 of 12 |  | 12.23 | -0.30 (0.16) | -0.44 (0.15) |  |
| Today's tau, random-effects target | -0.23 (0.11) | 5 of 12 | -0.5% | 11.81 | -0.16 (0.16) | -0.31 (0.15) | -0.3% / -0.4% |
| Today's tau, plain-mean target | -0.16 (0.11) | 5 of 12 | -0.6% | 11.74 | -0.13 (0.15) | -0.27 (0.15) | -0.4% / -0.5% |
| Choices and contact shrunk together (two-part) | +0.05 (0.12) | 7 of 12 | -8.8% | 2.72 | +0.14 (0.17) | -0.00 (0.17) | -0.9% / -1.0% |
| Two-part, fitted prior means (saved until 2026-12-06) | +0.34 (0.12) | 10 of 12 | -8.7% | 4.65 | +0.22 (0.17) | +0.08 (0.17) | -0.9% / -1.1% |

On full seasons today's number sits 0.30 runs (0.8 points) above the plain mean of raw (SE 0.03 with every number refit on each hitter resample, 10.7 standard errors from zero; the same sign in 6 of 6 seasons); fit on half a season, 0.42 runs above it (SE 0.12, fits held fixed). Moving only its target to the random-effects mean brings the full-season level to -0.16 and the half-season one to -0.23; moving it to the plain mean, to -0.13 and -0.16. On split halves that changes the mean squared error by -0.5% and -0.6% (the random-effects target is better in 6 of 6 seasons).

The two-part number as step 04 saves it, shrunk toward the plain means, sits 0.04 runs (0.1 points) below the plain mean of raw (SE 0.01 with every number refit on each hitter resample, 2.9 standard errors from zero; the same sign in 6 of 6 seasons). Fit on half a season it sits 0.05 runs below it (SE 0.12 with the fits held fixed, so no significance is read from it; too low in 7 of 12 folds), +0.05 at two thirds and +0.04 at three quarters. What is left of its level works part by part (the last rows of the parts table): each part's gap between the plain and the fitted mean, times the share of that part a hitter's number keeps, added up. The plain mean of contact sits above its fitted mean (+0.21 to +0.33 runs a season). That gap comes from sampling noise: the correlation between a hitter's contact sampling variance and his contact value is +0.41 to +0.55 a season, and that variance is larger the fewer games the fit sees. The gap in choices goes the other way (-0.16 to -0.12), and choices keep 0.84 to 0.87 of themselves against 0.52 to 0.63 for contact, so the choices term (-0.14 to -0.10) offsets the contact term (+0.12 to +0.18). On fewer games the level is about the same: the half-season figure is within its own SE of the full-season one. With the prior means at the fitted means, as step 04 saved it until 2026-12-06, the level is +0.12 (SE 0.02, every number refit) on full seasons and +0.34 (SE 0.12, fits held fixed) on half a season, the mean squared error on split halves -8.7% against today's (-8.8% as saved) and the four squared calibration misses add up to 4.65 (2.72 as saved, 12.23 today's). So the fitted prior means buy nothing over the plain ones: the gain is the two spreads, and the lower level that comes with the fitted means has no return. The plain means were chosen on 2026-12-06, after the fitted-mean version's level miss was seen on these six seasons, so these in-sample numbers describe the saved column and are not a test of it; the 2027 fold is the clean test.

The mean of (two-part minus headline) above is both levels at once: on average over the seasons, +0.8 points of the headline against the plain mean of raw and -0.1 of the two-part number against it. Next season's raw value is a weaker test of a level, since the hitters who come back are not a random draw of those who qualified; it is shown for completeness.

## Shape of the spread between hitters

A normal prior is symmetric. Skewness and excess kurtosis of (raw minus the random-effects mean) / sqrt(SE^2 + tau^2), and of the two parts the same way (each about its fitted prior mean, over sqrt(sampling + prior variance)); with about 265 hitters a season the standard error of a skewness is about 0.15.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mean |
|---|---|---|---|---|---|---|---|
| Skewness, total | +0.34 | +0.28 | +0.10 | +0.05 | +0.09 | +0.04 | +0.15 |
| Skewness, choices | -0.16 | -0.12 | -0.04 | -0.14 | -0.29 | -0.08 | -0.14 |
| Skewness, contact | +0.09 | -0.06 | +0.17 | +0.16 | +0.05 | +0.27 | +0.11 |
| Excess kurtosis, total | +0.29 | -0.40 | -0.26 | -0.24 | -0.26 | -0.04 | -0.15 |
| tau, heavier-chasing half (runs) | 3.78 | 3.53 | 5.31 | 5.12 | 4.54 | 6.05 | 4.72 |
| tau, lighter-chasing half (runs) | 5.78 | 5.78 | 6.22 | 5.15 | 5.28 | 5.88 | 5.68 |

A positive skew is a shorter tail below the mean than above it. A normal prior would then believe a very low raw number too readily and the lowest hitters would come out too low, which is the direction of the bottom-15 miss; a negative skew works the other way. The total's skewness averages +0.15 over the seasons, the choices part -0.14 and the contact part +0.11. The largest single-season value of the three is +0.34, against a standard error of about 0.15, and no skewed prior was fitted here. The two tau rows fit the spread between hitters separately on the heavier- and the lighter-chasing half of each season (each is smaller than the whole season's, since the split removes the difference between the halves).

## Step 04's standard error

Step 04's standard error takes a hitter's pitches as independent. The same standard error with pitches clustered by game, and by plate appearance, over the independent one, for the median qualified hitter:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Clustered by game | 1.010 | 1.008 | 1.013 | 1.012 | 1.014 | 1.011 |
| Clustered by plate appearance | 1.003 | 1.003 | 1.004 | 1.002 | 1.002 | 1.001 |

A ratio of 1.010 is a standard error 1% too small. Nothing here is corrected for it.

## The two-part prior

Runs per 600 PA. The spreads and the correlation are the EM's fit; the means are in The shrink target and the level. Reliability is the prior variance over itself plus the median hitter's sampling variance.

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
| Today's tau, plain-mean target | -0.46 | 0.12 | 1.1 | 1.000 | 0 | 0 | -0.6 | -0.4 |  |
| Count groups shrunk separately, summed | +0.45 | 2.55 | 13.2 | 0.995 | 14 | 31 | +3.0 | -2.3 |  |
| Choices and contact shrunk separately, summed | -2.18 | 4.72 | 35.1 | 0.965 | 62 | 124 | -10.4 | +2.7 |  |
| Raw choices plus shrunk contact | -2.36 | 6.22 | 39.7 | 0.956 | 93 | 141 | -13.4 | +5.0 |  |
| Count groups shrunk together | -0.26 | 2.51 | 16.5 | 0.985 | 16 | 74 | -1.3 | +0.7 | 8.4 |
| Choices and contact shrunk together (two-part) | -0.91 | 3.91 | 27.5 | 0.962 | 45 | 125 | -6.3 | +1.3 | 8.1 |
| Two-part, fitted prior means (saved until 2026-12-06) | -1.14 | 3.93 | 27.8 | 0.961 | 47 | 125 | -6.5 | +1.1 | 8.1 |
| Count x mechanism shrunk together (four parts) | -1.94 | 5.63 | 37.1 | 0.944 | 87 | 156 | -8.8 | +0.8 | 7.3 |

## Repeatability, chase rate and offense (reported, not a gate)

Mean of the seasons. Offense is step 05's runs per 600 PA: the same season without plate appearances ending on a chased ball in play, and the next season's.

| Method | Year-to-year r | The part beyond chase rate, r | r with next season's raw | R squared with chase rate (range) | r with same-season offense | r with next season's offense |
|---|---|---|---|---|---|---|
| Unshrunk | 0.726 | 0.495 | 0.726 | 0.57-0.72 | 0.292 | 0.247 |
| Today's: one factor on the total | 0.726 | 0.501 | 0.727 | 0.57-0.71 | 0.287 | 0.244 |
| Today's tau, random-effects target | 0.727 | 0.502 | 0.727 | 0.58-0.71 | 0.287 | 0.244 |
| Today's tau, plain-mean target | 0.728 | 0.503 | 0.728 | 0.58-0.71 | 0.287 | 0.244 |
| Count groups shrunk separately, summed | 0.736 | 0.500 | 0.728 | 0.60-0.72 | 0.280 | 0.243 |
| Choices and contact shrunk separately, summed | 0.778 | 0.463 | 0.732 | 0.72-0.85 | 0.269 | 0.226 |
| Raw choices plus shrunk contact | 0.784 | 0.452 | 0.730 | 0.75-0.86 | 0.266 | 0.222 |
| Count groups shrunk together | 0.744 | 0.490 | 0.727 | 0.62-0.75 | 0.279 | 0.244 |
| Choices and contact shrunk together (two-part) | 0.778 | 0.461 | 0.732 | 0.72-0.85 | 0.265 | 0.224 |
| Two-part, fitted prior means (saved until 2026-12-06) | 0.779 | 0.462 | 0.732 | 0.72-0.85 | 0.265 | 0.224 |
| Count x mechanism shrunk together (four parts) | 0.819 | 0.594 | 0.741 | 0.75-0.86 | 0.239 | 0.201 |

The unshrunk number has the highest correlation with offense in the table, so this column cannot tell a good shrinkage from a bad one. The contact part carries general hitting ability; an estimator that discounts its noise moves toward chase rate and away from offense. How far xChase+ should be allowed to move toward chase rate is a choice about what the stat is for, not something this check can settle.

## The 2027 fold (written 2026-12-05, before any 2027 pitch)

Changed 2026-12-06, before any 2027 pitch: the two-part column the fold tests became the plain-mean version step 04 now saves. The fitted-mean version, the subject when the fold was written, is still scored as its own row (Two-part, fitted prior means (saved until 2026-12-06)). The settings are unchanged.

Fit on 2026, score 2027's raw value (hitters qualified in both, and the 100 PA sample weighted by second-season pitches); fit on one half of 2027's games, score the other, both directions. Scored once, on the finished season (at least 95% of a full season's games in the pitch file).

This is not the pooled rule again. Gate A2 leans on five season pairs, and one pair cannot carry it: the sign of a single pair's difference is close to a coin toss for an effect of 1%. So the fold has three readings. **SUPPORTS**: lower error on the season's split halves with the interval excluding zero, A3 as above, and next season the hitter-resampled 95% interval of the difference on the 100 PA pitch-weighted sample lies wholly below zero, with a lower error on the hitters qualified in both seasons too. **AGAINST**: the split-half interval lies wholly above zero, or the next-season one does (with a higher error on the qualified-in-both sample too). **INCONCLUSIVE**: anything else, which is the likely result.

What one pair has been able to say: the same next-season reading applied to each 2021-2026 pair on its own, for the two-part number (100 PA pitch-weighted sample; these pairs are in sample, so this shows the power of the reading, not a result).

| Fit season | Pairs of hitter-seasons | MSE vs today's | 95% interval of the difference | Share of resamples with two-part better | Qualified in both, MSE vs today's | Reads |
|---|---|---|---|---|---|---|
| 2021 | 228 | +3.2% | -1.30 to +3.60 | 0.19 | +4.4% | inconclusive |
| 2022 | 240 | -7.4% | -5.02 to -0.29 | 0.99 | -7.6% | for |
| 2023 | 254 | +3.5% | -0.90 to +3.29 | 0.14 | +2.6% | inconclusive |
| 2024 | 240 | -4.1% | -3.23 to +0.42 | 0.93 | -4.2% | inconclusive |
| 2025 | 242 | -0.1% | -2.46 to +2.39 | 0.52 | +0.3% | inconclusive |

For 1, against 0, inconclusive 4 of 5.

**Status: waiting for 2027.**
