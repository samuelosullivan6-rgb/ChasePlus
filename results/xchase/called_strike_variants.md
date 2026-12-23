# Called-strike model variants

Written by `scripts/26_check_called_strike_variants.py`. Stamp `b3c3cf6fbe0470a4+54111fe96dee1a7d` (step 04's run fingerprint + a hash of the check's two scripts). Pitch table: `xchase_costs_by_pitch.parquet`. Seasons 2021-2026. A check beside the pipeline: no leaderboard, card or frozen prediction reads it. Every number here is in `called_strike_variants.csv`.

## Verdicts

- **Pitch group x side** (+ pitch group x side of zone): **keep beside**. out-of-fold log loss is 0.23% lower on average, under the 1% bar.
- **Everything** (+ pitch group, movement, handedness, edge location): **drop**. on takes that look like chases it is farther off than today's model by more than its standard error in 2021, 2022, 2023, 2024, 2025.

The rule, set on the pipeline's 2021-2026 seasons after the sizing and not pre-registered: a variant is judged against today's model season by season. **Drop** if in any season its out-of-fold log loss on takes is not lower than today's, or its chase-weighted take residual is farther from zero than today's by more than its own standard error. **Adopt** only if out-of-fold log loss is lower in every season and by at least 1% on average, the chase-weighted take residual is nearer zero than today's and within 3 SE of zero in every season, margins the variant was not fit to show no more cells beyond 3 SE than today's in any season and fewer in total, and neither year-to-year correlation falls by more than 2 bootstrap SE and 0.005 under both baseline cells. **Keep beside** otherwise. No take price can move a hitter-level correlation by 0.01 (the borderline bucket is 12% of chase cost), so those correlations are do-no-harm guards and the evidence for a called-strike model has to be on the takes, where chases live. Steps 14 and 16 are not part of the rule: neither can be pointed at another pitch file.

## Takes, out of fold by game

Step 04's folds. Log loss, with the change from today's model. Coefficients: today's model 47, pitch group x side 56, everything 80.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model | 0.13773 | 0.13169 | 0.12496 | 0.12764 | 0.11011 | 0.09736 |
| Pitch group x side | 0.13758 (-0.11%) | 0.13144 (-0.19%) | 0.12471 (-0.20%) | 0.12740 (-0.19%) | 0.10992 (-0.17%) | 0.09683 (-0.54%) |
| Everything | 0.12870 (-6.55%) | 0.12415 (-5.73%) | 0.11817 (-5.43%) | 0.11901 (-6.76%) | 0.10356 (-5.95%) | 0.09042 (-7.13%) |
| Boosted, today's inputs | 0.13818 (+0.33%) | 0.13216 (+0.36%) | 0.12532 (+0.29%) | 0.12796 (+0.25%) | 0.11051 (+0.36%) | 0.09780 (+0.46%) |
| Boosted, all inputs | 0.12678 (-7.95%) | 0.12203 (-7.33%) | 0.11595 (-7.20%) | 0.11682 (-8.48%) | 0.10177 (-7.57%) | 0.09006 (-7.50%) |

Calibration slope: today's model 0.995 to 0.997; pitch group x side 0.995 to 0.997; everything 0.992 to 0.994; boosted, today's inputs 0.925 to 0.947; boosted, all inputs 0.936 to 0.974.

## Calibration by pitch group: the margin the variant was given

Actual minus out-of-fold predicted called strikes per 1,000 takes (z in brackets), near-zone takes. The borderline bucket is 0 to 0.15 ft outside the zone, just off 0.15 to 0.35 ft. The pitch-group model has a free level for breaking and offspeed pitches on each side of the zone, so this table is close to in-sample for it.

| Season | Bucket | Pitch group | Takes | Today's model | Pitch group x side | Everything |
|---|---|---|---|---|---|---|
| 2021 | borderline | fastball | 16,123 | -7.5 (-2.1) | +1.0 (+0.3) | +0.5 (+0.1) |
| 2021 | borderline | breaking | 6,032 | +19.7 (+3.3) | +2.0 (+0.3) | +0.6 (+0.1) |
| 2021 | borderline | offspeed | 2,134 | -4.6 (-0.5) | -19.2 (-1.9) | -13.9 (-1.5) |
| 2021 | just off | fastball | 32,328 | -4.5 (-2.5) | -0.1 (-0.0) | -0.0 (-0.0) |
| 2021 | just off | breaking | 12,932 | +7.5 (+2.7) | -2.3 (-0.8) | -1.8 (-0.6) |
| 2021 | just off | offspeed | 5,617 | +11.6 (+2.8) | +8.7 (+2.1) | +7.3 (+1.8) |
| 2022 | borderline | fastball | 15,402 | -6.8 (-1.8) | +2.0 (+0.5) | +1.3 (+0.4) |
| 2022 | borderline | breaking | 6,518 | +17.3 (+3.0) | -8.1 (-1.4) | -7.5 (-1.4) |
| 2022 | borderline | offspeed | 2,037 | -25.3 (-2.5) | -11.6 (-1.2) | -5.5 (-0.6) |
| 2022 | just off | fastball | 30,990 | -5.6 (-3.2) | +0.1 (+0.0) | +0.2 (+0.1) |
| 2022 | just off | breaking | 13,880 | +16.3 (+6.4) | +2.1 (+0.8) | +2.0 (+0.8) |
| 2022 | just off | offspeed | 5,570 | -0.5 (-0.1) | +3.3 (+0.9) | +2.5 (+0.6) |
| 2023 | borderline | fastball | 15,865 | -12.3 (-3.4) | +1.1 (+0.3) | +1.1 (+0.3) |
| 2023 | borderline | breaking | 6,573 | +24.2 (+4.4) | -5.7 (-1.0) | -6.0 (-1.1) |
| 2023 | borderline | offspeed | 2,234 | +3.5 (+0.4) | -4.3 (-0.5) | -1.1 (-0.1) |
| 2023 | just off | fastball | 31,237 | -6.9 (-4.2) | -0.2 (-0.1) | -0.5 (-0.3) |
| 2023 | just off | breaking | 14,336 | +13.9 (+5.8) | +1.7 (+0.7) | +1.7 (+0.7) |
| 2023 | just off | offspeed | 5,804 | +6.5 (+1.8) | +0.5 (+0.1) | +1.4 (+0.4) |
| 2024 | borderline | fastball | 15,713 | -13.2 (-3.6) | -1.4 (-0.4) | -1.4 (-0.4) |
| 2024 | borderline | breaking | 6,427 | +31.1 (+5.5) | +0.4 (+0.1) | +0.2 (+0.0) |
| 2024 | borderline | offspeed | 2,312 | -15.9 (-1.7) | -11.1 (-1.2) | -7.0 (-0.8) |
| 2024 | just off | fastball | 31,004 | -3.5 (-2.0) | +1.4 (+0.8) | +1.1 (+0.7) |
| 2024 | just off | breaking | 13,618 | +10.6 (+4.3) | -1.3 (-0.5) | -1.2 (-0.5) |
| 2024 | just off | offspeed | 5,744 | +1.9 (+0.5) | +3.8 (+1.1) | +3.4 (+1.0) |
| 2025 | borderline | fastball | 15,668 | -6.8 (-2.0) | +1.1 (+0.3) | +0.5 (+0.2) |
| 2025 | borderline | breaking | 6,922 | +18.1 (+3.5) | -3.3 (-0.6) | -3.5 (-0.7) |
| 2025 | borderline | offspeed | 2,338 | -13.5 (-1.6) | -3.5 (-0.4) | +0.2 (+0.0) |
| 2025 | just off | fastball | 30,741 | -1.4 (-1.0) | +0.3 (+0.2) | -0.1 (-0.1) |
| 2025 | just off | breaking | 14,388 | +5.6 (+2.7) | +1.2 (+0.6) | +1.1 (+0.6) |
| 2025 | just off | offspeed | 6,003 | -4.0 (-1.3) | -2.1 (-0.7) | -0.1 (-0.0) |
| 2026 | borderline | fastball | 14,381 | -4.5 (-1.3) | +1.2 (+0.3) | +0.6 (+0.2) |
| 2026 | borderline | breaking | 6,143 | +15.5 (+2.9) | -1.6 (-0.3) | -2.4 (-0.5) |
| 2026 | borderline | offspeed | 2,311 | -21.8 (-2.6) | -11.7 (-1.4) | -5.4 (-0.7) |
| 2026 | just off | fastball | 29,698 | -4.0 (-2.6) | +1.6 (+1.1) | +0.6 (+0.4) |
| 2026 | just off | breaking | 13,277 | +13.0 (+5.9) | +1.0 (+0.4) | +0.9 (+0.4) |
| 2026 | just off | offspeed | 6,007 | -4.8 (-1.5) | -5.8 (-1.9) | -1.4 (-0.5) |

Side x bucket x pitch group cells beyond 3 SE, of 24 a season:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model | 3 | 3 | 5 | 3 | 4 | 5 |
| Pitch group x side | 0 | 0 | 0 | 0 | 0 | 1 |
| Everything | 0 | 0 | 0 | 0 | 0 | 0 |
| Boosted, today's inputs | 5 | 4 | 7 | 6 | 5 | 6 |
| Boosted, all inputs | 0 | 1 | 0 | 0 | 0 | 0 |

## Calibration on margins the variant was not fit to

Near-zone takes, out of fold, cells with at least 300 takes: pitch type, pitch group x two strikes, pitch group x batter side. Cells beyond 3 SE, all three margins together (cells a season in the header):

|  | 2021 (21) | 2022 (21) | 2023 (22) | 2024 (22) | 2025 (22) | 2026 (22) | Total |
|---|---|---|---|---|---|---|---|
| Today's model | 10 | 11 | 8 | 11 | 10 | 9 | 59 |
| Pitch group x side | 7 | 6 | 5 | 7 | 9 | 5 | 39 |
| Everything | 4 | 2 | 2 | 3 | 4 | 3 | 18 |
| Boosted, today's inputs | 8 | 8 | 8 | 11 | 11 | 11 | 57 |
| Boosted, all inputs | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

By margin, cells beyond 3 SE summed over the seasons (rms z in brackets, mean of seasons):

| Margin | Today's model | Pitch group x side | Everything |
|---|---|---|---|
| pitch type | 23 (3.4) | 14 (2.4) | 17 (2.3) |
| pitch group x two strikes | 13 (3.2) | 1 (1.4) | 1 (1.4) |
| pitch group x batter side | 23 (6.2) | 24 (5.4) | 0 (0.7) |

Inside the fastball group, per 1,000 near-zone takes (z):

| Season | Pitch | Takes | Today's model | Pitch group x side | Everything |
|---|---|---|---|---|---|
| 2021 | four-seam | 29,645 | -15.7 (-7.2) | -9.6 (-4.4) | -4.6 (-2.2) |
| 2021 | sinker | 13,338 | +10.5 (+3.2) | +15.4 (+4.7) | +11.6 (+3.7) |
| 2021 | cutter | 5,381 | +10.5 (+2.1) | +16.7 (+3.3) | -1.7 (-0.3) |
| 2022 | four-seam | 27,245 | -16.5 (-7.3) | -9.2 (-4.2) | -4.8 (-2.3) |
| 2022 | sinker | 13,301 | +6.7 (+2.1) | +12.2 (+3.9) | +10.8 (+3.5) |
| 2022 | cutter | 5,707 | +12.3 (+2.6) | +19.3 (+4.1) | +2.7 (+0.6) |
| 2023 | four-seam | 27,068 | -18.1 (-8.4) | -9.0 (-4.2) | -4.7 (-2.3) |
| 2023 | sinker | 13,625 | +7.7 (+2.5) | +16.2 (+5.3) | +14.5 (+4.9) |
| 2023 | cutter | 6,308 | -6.1 (-1.4) | +3.1 (+0.7) | -11.3 (-2.6) |
| 2024 | four-seam | 26,055 | -18.2 (-8.1) | -10.5 (-4.7) | -2.3 (-1.1) |
| 2024 | sinker | 14,007 | +8.6 (+2.8) | +14.6 (+4.8) | +9.1 (+3.1) |
| 2024 | cutter | 6,598 | +5.7 (+1.3) | +13.4 (+3.1) | -8.1 (-1.9) |
| 2025 | four-seam | 26,703 | -12.9 (-6.5) | -8.8 (-4.4) | -2.2 (-1.2) |
| 2025 | sinker | 13,674 | +12.1 (+4.3) | +15.0 (+5.4) | +9.7 (+3.5) |
| 2025 | cutter | 5,926 | +1.9 (+0.4) | +6.0 (+1.4) | -12.7 (-3.0) |
| 2026 | four-seam | 23,476 | -8.4 (-4.0) | -3.9 (-1.9) | +2.6 (+1.3) |
| 2026 | sinker | 14,408 | -1.8 (-0.7) | +6.0 (+2.3) | +3.9 (+1.5) |
| 2026 | cutter | 6,136 | +3.6 (+0.9) | +8.2 (+2.0) | -16.1 (-3.8) |

## Where chases live: the take residual, weighted by chases

A league swing-propensity model (boosted trees on location, count, pitch group, movement, approach angles, velocity and handedness, no hitter identity, out of fold by game) scores how much each pitch looks like one hitters swing at. Near-zone takes are cut into five bins at the quintiles of the chases' propensity; in each bin x bucket the take residual (called minus predicted, out of fold) is taken, and the cells are weighted by the chases in them. Points of strike chance, SE in brackets; positive means the model is too low on takes that look like chases. This is the model's misfit on recorded features at the chase distribution. It is not a measure of selection: what the hitter saw and Statcast did not record cannot show up in any takes-only calibration.

Borderline bucket:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model | +0.37 (0.54) | -0.03 (0.52) | +0.05 (0.49) | -0.21 (0.52) | -0.17 (0.46) | +1.03 (0.47) |
| Pitch group x side | +0.30 (0.54) | +0.09 (0.52) | -0.04 (0.49) | -0.25 (0.52) | -0.07 (0.45) | +0.78 (0.48) |
| Everything | -1.02 (0.52) | -1.09 (0.51) | -0.64 (0.48) | -1.19 (0.50) | -1.10 (0.45) | -0.52 (0.48) |
| Boosted, today's inputs | -0.96 (0.54) | -1.03 (0.53) | -1.02 (0.50) | -0.95 (0.53) | -1.08 (0.46) | -0.09 (0.48) |
| Boosted, all inputs | -0.60 (0.50) | -0.38 (0.50) | -0.28 (0.47) | -0.52 (0.49) | -0.44 (0.43) | -0.01 (0.47) |

Both near buckets (the rule reads this one):

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model | -0.12 (0.26) | -0.23 (0.25) | -0.31 (0.23) | -0.32 (0.24) | -0.40 (0.21) | +0.93 (0.23) |
| Pitch group x side | -0.07 (0.26) | -0.05 (0.24) | -0.30 (0.23) | -0.20 (0.24) | -0.26 (0.21) | +0.53 (0.23) |
| Everything | -0.85 (0.25) | -0.86 (0.24) | -0.87 (0.23) | -0.89 (0.24) | -0.98 (0.21) | -0.79 (0.24) |
| Boosted, today's inputs | -0.48 (0.26) | -0.48 (0.25) | -0.53 (0.23) | -0.50 (0.24) | -0.65 (0.21) | +0.66 (0.23) |
| Boosted, all inputs | -0.25 (0.24) | -0.17 (0.23) | -0.19 (0.22) | -0.16 (0.23) | -0.28 (0.20) | -0.13 (0.23) |

Beside it, the same with ten bins (both near buckets), and the logit-linear slope b on swing propensity (SE). The slope is fit mostly on takes in the lowest propensity bin and extrapolated to the chases, so its sign can disagree with the binned number; the binned number is the one to read.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model, ten bins | -0.25 (0.27) | -0.20 (0.26) | -0.33 (0.24) | -0.26 (0.25) | -0.47 (0.22) | +1.00 (0.24) |
| Pitch group x side, ten bins | -0.19 (0.27) | +0.02 (0.26) | -0.32 (0.24) | -0.12 (0.25) | -0.31 (0.22) | +0.57 (0.24) |
| Everything, ten bins | -1.09 (0.27) | -0.90 (0.26) | -1.03 (0.24) | -0.92 (0.25) | -1.12 (0.22) | -0.96 (0.26) |
| Today's model, slope b | +0.025 (0.008) | +0.029 (0.009) | +0.030 (0.009) | +0.022 (0.009) | +0.030 (0.009) | +0.137 (0.010) |
| Pitch group x side, slope b | +0.034 (0.008) | +0.047 (0.009) | +0.035 (0.008) | +0.036 (0.009) | +0.043 (0.009) | +0.103 (0.010) |
| Everything, slope b | -0.010 (0.008) | -0.003 (0.009) | -0.007 (0.009) | -0.010 (0.009) | -0.018 (0.010) | -0.000 (0.010) |
| Today's model, logit-linear shift, borderline chases | +0.82 | +0.90 | +0.83 | +0.67 | +0.75 | +3.15 |
| Pitch group x side, logit-linear shift, borderline chases | +1.12 | +1.43 | +0.99 | +1.08 | +1.09 | +2.32 |
| Everything, logit-linear shift, borderline chases | -0.30 | -0.06 | -0.22 | -0.29 | -0.43 | -0.00 |

Take residual per 1,000 by fifth of the chases' swing propensity (1 = least like a swing), z in brackets:

| Season | Model | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| 2021 | Today's model | -1.2 (-0.7) | +2.7 (+0.8) | +7.7 (+1.7) | +0.1 (+0.0) | -16.0 (-1.7) |
| 2021 | Pitch group x side | -1.7 (-1.0) | +4.0 (+1.2) | +8.7 (+2.0) | +0.7 (+0.1) | -15.2 (-1.6) |
| 2021 | Everything | +1.4 (+0.9) | +0.6 (+0.2) | +3.6 (+0.8) | -11.2 (-1.9) | -36.0 (-3.9) |
| 2022 | Today's model | -0.9 (-0.5) | +4.8 (+1.5) | +4.5 (+1.0) | -4.6 (-0.8) | -15.4 (-1.8) |
| 2022 | Pitch group x side | -2.2 (-1.3) | +7.2 (+2.2) | +6.6 (+1.5) | -2.4 (-0.4) | -11.2 (-1.3) |
| 2022 | Everything | +1.7 (+1.1) | +2.0 (+0.6) | +0.6 (+0.1) | -10.1 (-1.8) | -35.9 (-4.1) |
| 2023 | Today's model | -0.7 (-0.4) | +3.3 (+1.1) | +6.0 (+1.5) | -5.7 (-1.1) | -19.7 (-2.4) |
| 2023 | Pitch group x side | -0.8 (-0.5) | +3.7 (+1.2) | +6.1 (+1.5) | -5.8 (-1.1) | -19.4 (-2.3) |
| 2023 | Everything | +1.5 (+1.0) | +2.0 (+0.7) | +0.5 (+0.1) | -10.5 (-2.0) | -38.1 (-4.5) |
| 2024 | Today's model | +0.8 (+0.5) | +3.7 (+1.2) | -3.4 (-0.8) | -14.5 (-2.6) | -3.1 (-0.4) |
| 2024 | Pitch group x side | -0.1 (-0.0) | +5.1 (+1.6) | -1.5 (-0.4) | -12.6 (-2.3) | -0.8 (-0.1) |
| 2024 | Everything | +2.5 (+1.6) | +2.1 (+0.7) | -4.9 (-1.2) | -18.0 (-3.3) | -24.6 (-2.9) |
| 2025 | Today's model | -0.3 (-0.2) | +7.0 (+2.4) | -0.3 (-0.1) | -9.2 (-1.9) | -17.8 (-2.4) |
| 2025 | Pitch group x side | -1.3 (-0.9) | +8.5 (+2.9) | +1.4 (+0.4) | -7.3 (-1.5) | -14.6 (-2.0) |
| 2025 | Everything | +2.3 (+1.7) | +2.6 (+0.9) | -3.6 (-1.0) | -14.5 (-3.0) | -35.5 (-4.7) |
| 2026 | Today's model | -6.8 (-4.7) | +17.1 (+5.7) | +10.6 (+2.7) | +10.6 (+2.1) | +14.6 (+1.7) |
| 2026 | Pitch group x side | -4.2 (-3.0) | +11.8 (+3.9) | +6.5 (+1.6) | +4.0 (+0.8) | +7.8 (+0.9) |
| 2026 | Everything | +1.8 (+1.3) | +2.7 (+0.9) | -6.4 (-1.6) | -11.6 (-2.2) | -26.2 (-2.9) |

## The strike chance each model puts on actual chases

Full-season fits; today's column is the chance step 04 priced with.

| Season | Bucket | Pitch group | Chases | Today's model | Pitch group x side | Everything |
|---|---|---|---|---|---|---|
| 2021 | borderline | all | 22,929 | 0.4067 | 0.4069 | 0.4307 |
| 2021 | borderline | fastball | 13,312 | 0.4260 | 0.4165 | 0.4259 |
| 2021 | borderline | breaking | 5,839 | 0.3722 | 0.3886 | 0.4177 |
| 2021 | borderline | offspeed | 3,778 | 0.3919 | 0.4017 | 0.4677 |
| 2021 | just off | all | 35,102 | 0.1195 | 0.1174 | 0.1262 |
| 2021 | just off | fastball | 18,145 | 0.1334 | 0.1268 | 0.1346 |
| 2021 | just off | breaking | 10,304 | 0.1032 | 0.1100 | 0.1155 |
| 2021 | just off | offspeed | 6,653 | 0.1068 | 0.1032 | 0.1199 |
| 2022 | borderline | all | 23,273 | 0.3732 | 0.3711 | 0.3935 |
| 2022 | borderline | fastball | 13,101 | 0.3950 | 0.3851 | 0.3976 |
| 2022 | borderline | breaking | 6,446 | 0.3415 | 0.3642 | 0.3892 |
| 2022 | borderline | offspeed | 3,726 | 0.3514 | 0.3341 | 0.3863 |
| 2022 | just off | all | 37,468 | 0.1093 | 0.1061 | 0.1171 |
| 2022 | just off | fastball | 18,931 | 0.1228 | 0.1140 | 0.1266 |
| 2022 | just off | breaking | 11,706 | 0.0945 | 0.1029 | 0.1085 |
| 2022 | just off | offspeed | 6,831 | 0.0972 | 0.0898 | 0.1053 |
| 2023 | borderline | all | 22,627 | 0.3329 | 0.3330 | 0.3484 |
| 2023 | borderline | fastball | 12,400 | 0.3552 | 0.3405 | 0.3463 |
| 2023 | borderline | breaking | 6,453 | 0.3039 | 0.3303 | 0.3514 |
| 2023 | borderline | offspeed | 3,773 | 0.3094 | 0.3128 | 0.3501 |
| 2023 | just off | all | 36,841 | 0.0978 | 0.0964 | 0.1065 |
| 2023 | just off | fastball | 18,205 | 0.1093 | 0.1003 | 0.1127 |
| 2023 | just off | breaking | 11,729 | 0.0866 | 0.0949 | 0.1006 |
| 2023 | just off | offspeed | 6,902 | 0.0864 | 0.0890 | 0.1004 |
| 2024 | borderline | all | 22,448 | 0.3527 | 0.3524 | 0.3706 |
| 2024 | borderline | fastball | 12,281 | 0.3747 | 0.3622 | 0.3666 |
| 2024 | borderline | breaking | 6,494 | 0.3262 | 0.3538 | 0.3817 |
| 2024 | borderline | offspeed | 3,665 | 0.3261 | 0.3172 | 0.3646 |
| 2024 | just off | all | 35,954 | 0.0976 | 0.0946 | 0.1047 |
| 2024 | just off | fastball | 17,553 | 0.1123 | 0.1050 | 0.1151 |
| 2024 | just off | breaking | 11,392 | 0.0832 | 0.0910 | 0.0982 |
| 2024 | just off | offspeed | 7,002 | 0.0844 | 0.0748 | 0.0894 |
| 2025 | borderline | all | 22,137 | 0.2668 | 0.2654 | 0.2817 |
| 2025 | borderline | fastball | 11,947 | 0.2850 | 0.2767 | 0.2844 |
| 2025 | borderline | breaking | 6,464 | 0.2457 | 0.2648 | 0.2850 |
| 2025 | borderline | offspeed | 3,726 | 0.2452 | 0.2303 | 0.2675 |
| 2025 | just off | all | 34,624 | 0.0694 | 0.0671 | 0.0761 |
| 2025 | just off | fastball | 16,298 | 0.0795 | 0.0763 | 0.0863 |
| 2025 | just off | breaking | 11,297 | 0.0604 | 0.0633 | 0.0696 |
| 2025 | just off | offspeed | 7,029 | 0.0606 | 0.0516 | 0.0628 |
| 2026 | borderline | all | 21,971 | 0.2301 | 0.2322 | 0.2567 |
| 2026 | borderline | fastball | 12,288 | 0.2453 | 0.2419 | 0.2615 |
| 2026 | borderline | breaking | 5,896 | 0.2094 | 0.2330 | 0.2609 |
| 2026 | borderline | offspeed | 3,787 | 0.2129 | 0.1996 | 0.2345 |
| 2026 | just off | all | 39,408 | 0.0886 | 0.0934 | 0.1129 |
| 2026 | just off | fastball | 19,875 | 0.1023 | 0.1001 | 0.1251 |
| 2026 | just off | breaking | 11,742 | 0.0744 | 0.0981 | 0.1109 |
| 2026 | just off | offspeed | 7,791 | 0.0748 | 0.0694 | 0.0849 |

| Season | Borderline takes called strikes | Just-off takes called strikes | Pitch group x side: SD of change per near chase | moved 10+ points | Everything: SD of change per near chase | moved 10+ points |
|---|---|---|---|---|---|---|
| 2021 | 43.2% | 12.7% | 0.013 | 0.1% | 0.107 | 28.7% |
| 2022 | 40.2% | 11.5% | 0.016 | 0.0% | 0.096 | 23.9% |
| 2023 | 36.5% | 10.1% | 0.016 | 0.1% | 0.089 | 20.3% |
| 2024 | 38.3% | 10.3% | 0.017 | 0.2% | 0.103 | 24.2% |
| 2025 | 29.4% | 7.3% | 0.013 | 0.1% | 0.085 | 16.2% |
| 2026 | 26.5% | 8.6% | 0.026 | 1.9% | 0.091 | 20.2% |

The pitch-group model's fitted levels (log-odds, fastball on a side miss the reference):

| Level | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| group_breaking | +0.13 | +0.16 | +0.22 | +0.20 | +0.17 | +0.09 |
| group_offspeed | +0.10 | -0.07 | +0.07 | +0.02 | -0.05 | -0.10 |
| group_other | +0.00 | +0.00 | -3.54 | -0.42 | -0.07 | +0.00 |
| group_breaking_above | +0.19 | +0.39 | +0.21 | +0.20 | -0.01 | -0.39 |
| group_breaking_below | -0.08 | -0.10 | -0.10 | -0.18 | -0.22 | +0.66 |
| group_breaking_corner | -0.11 | -0.15 | -0.22 | +0.14 | +0.05 | -0.03 |
| group_offspeed_above | +0.60 | +0.59 | +0.66 | +0.91 | +0.85 | +0.56 |
| group_offspeed_below | -0.31 | -0.06 | -0.01 | -0.31 | -0.31 | +0.27 |
| group_offspeed_corner | +0.09 | +0.37 | +0.11 | +0.22 | +0.63 | +0.31 |

## Hitter-level called strikes: a handle on what is not recorded

If hitters swing at the pitches that look most like strikes, a free swinger's near-zone takes are the leftovers and should be called strikes less often than the model says. Per hitter (at least 400 out-of-zone pitches and 30 near-zone takes): his out-of-fold take residual on borderline and just-off takes against his own near-zone chase rate. Slope in points of strike chance per point of chase rate (robust SE); thirds of hitters by chase rate, residual in points (z).

| Season | Model | Hitters | Slope (SE) | Patient third | Free-swinging third |
|---|---|---|---|---|---|
| 2021 | Today's model | 361 | +0.113 (0.026) | -1.21 (-5.2) | +0.34 (+1.2) |
| 2021 | Pitch group x side | 361 | +0.111 (0.026) | -1.19 (-5.1) | +0.31 (+1.1) |
| 2021 | Everything | 361 | +0.069 (0.024) | -0.81 (-3.6) | +0.15 (+0.5) |
| 2021 | Boosted, all inputs | 361 | +0.061 (0.023) | -0.88 (-4.0) | -0.00 (-0.0) |
| 2022 | Today's model | 357 | +0.132 (0.031) | -1.20 (-5.2) | +1.15 (+4.1) |
| 2022 | Pitch group x side | 357 | +0.126 (0.031) | -1.15 (-5.0) | +1.10 (+3.9) |
| 2022 | Everything | 357 | +0.099 (0.029) | -0.87 (-3.9) | +0.96 (+3.5) |
| 2022 | Boosted, all inputs | 357 | +0.093 (0.028) | -0.89 (-4.1) | +0.83 (+3.1) |
| 2023 | Today's model | 354 | +0.102 (0.029) | -0.90 (-4.1) | +0.83 (+3.1) |
| 2023 | Pitch group x side | 354 | +0.099 (0.028) | -0.86 (-4.0) | +0.78 (+3.0) |
| 2023 | Everything | 354 | +0.073 (0.025) | -0.65 (-3.1) | +0.65 (+2.5) |
| 2023 | Boosted, all inputs | 354 | +0.068 (0.025) | -0.68 (-3.3) | +0.46 (+1.8) |
| 2024 | Today's model | 361 | +0.095 (0.033) | -0.63 (-2.9) | +0.68 (+2.5) |
| 2024 | Pitch group x side | 361 | +0.094 (0.033) | -0.63 (-2.9) | +0.67 (+2.5) |
| 2024 | Everything | 361 | +0.059 (0.027) | -0.43 (-2.0) | +0.48 (+1.9) |
| 2024 | Boosted, all inputs | 361 | +0.053 (0.026) | -0.48 (-2.3) | +0.38 (+1.5) |
| 2025 | Today's model | 333 | +0.101 (0.028) | -0.63 (-3.1) | +1.37 (+5.6) |
| 2025 | Pitch group x side | 333 | +0.097 (0.028) | -0.60 (-3.0) | +1.34 (+5.5) |
| 2025 | Everything | 333 | +0.064 (0.024) | -0.35 (-1.8) | +0.90 (+3.8) |
| 2025 | Boosted, all inputs | 333 | +0.057 (0.024) | -0.29 (-1.5) | +0.84 (+3.6) |
| 2026 | Today's model | 358 | +0.023 (0.027) | -0.24 (-1.2) | -0.25 (-1.0) |
| 2026 | Pitch group x side | 358 | +0.024 (0.027) | -0.26 (-1.3) | -0.25 (-1.0) |
| 2026 | Everything | 358 | +0.018 (0.024) | -0.06 (-0.3) | -0.16 (-0.7) |
| 2026 | Boosted, all inputs | 358 | +0.013 (0.023) | -0.11 (-0.6) | -0.29 (-1.2) |

What that would do to xChase+ if the same slope held on his chases (today's model, each bucket's own slope, shrunk scale). Hitter identity is not in any price here and should not be: his chase rate would then price his chases.

| Season | Slope, borderline | Slope, just off | SD of shift | Largest | r with xChase+ |
|---|---|---|---|---|---|
| 2021 | +0.205 | +0.068 | 0.73 | 2.73 | -0.73 |
| 2022 | +0.201 | +0.109 | 0.91 | 2.90 | -0.75 |
| 2023 | +0.133 | +0.091 | 0.70 | 1.91 | -0.80 |
| 2024 | +0.133 | +0.065 | 0.53 | 1.92 | -0.72 |
| 2025 | +0.138 | +0.065 | 0.56 | 2.07 | -0.75 |
| 2026 | -0.002 | +0.019 | 0.06 | 0.20 | -0.75 |

## Hitters

Each chance is priced by `college_method.price()` and the season table rebuilt by `college_method.hitter_seasons()`, so the league baseline, every standard error and the DerSimonian-Laird spread are re-estimated under the variant. With step 04's saved chance this reproduces every xChase+ on the leaderboard.

xChase+ (shrunk) against today's price on the same baseline cell, all seasons; counts are per season:

| Price | Baseline cell | SD of shift | Largest | Moved 2+ | Moved 5+ | Spearman | Rank moves of 5+ | League chase cost / 600 PA |
|---|---|---|---|---|---|---|---|---|
| Pitch group x side | main | 0.16 | 0.68 | 0.0 | 0.0 | 1.000 | 1 | +0.08% |
| Pitch group x side | pitch group | 0.12 | 0.51 | 0.0 | 0.0 | 1.000 | 0 | +0.08% |
| Everything | main | 1.60 | 5.36 | 55.2 | 0.5 | 0.995 | 128 | -1.73% |
| Everything | pitch group | 1.58 | 4.93 | 54.0 | 0.0 | 0.995 | 135 | -1.73% |

Talent SD re-estimated under each price (main baseline), xChase+ points: today's model 18.7 to 22.2; pitch group x side 18.7 to 22.1; everything 19.0 to 22.2.

### Price by baseline cell

A price that knows the pitch judged against a baseline that does not lets pitch mix into the stat, so each price is judged against both baseline cells: the main one (season x count x distance bucket) and step 04's pitch-group cell. Mean of the season pairs; the difference from today's price on the same baseline with its paired bootstrap SE. A difference that shows on the main baseline and not on the pitch-group baseline is the footing, not the price. The everything model also prices movement, handedness and edge location, which neither baseline cell matches, so its rows are on unequal footing in both.

| Price | Baseline cell | Year-to-year r | Beyond chase rate r |
|---|---|---|---|
| Today's model | main | 0.7262 | 0.4948 |
| Pitch group x side | main | 0.7251 (-0.0011, SE 0.0003) | 0.4928 (-0.0020, SE 0.0006) |
| Everything | main | 0.7205 (-0.0057, SE 0.0021) | 0.4938 (-0.0009, SE 0.0048) |
| Today's model | pitch group | 0.7133 | 0.4629 |
| Pitch group x side | pitch group | 0.7129 (-0.0003, SE 0.0002) | 0.4627 (-0.0003, SE 0.0005) |
| Everything | pitch group | 0.7078 (-0.0054, SE 0.0022) | 0.4651 (+0.0022, SE 0.0052) |

### Offense

Steps 05 and 09's definitions: same season, shrunk xChase+ against xwOBA without the plate appearances that ended on a chased ball in play; next season, shrunk xChase+ against next season's xwOBA over every plate appearance. Reported, not part of the rule: better hitters are pitched differently, so a correlation with xwOBA is not a test of how well a take is priced.

| Price | Baseline cell | Same-season xwOBA r | Next-season xwOBA r |
|---|---|---|---|
| Today's model | main | 0.3253 | 0.2155 |
| Pitch group x side | main | 0.3260 (+0.0008, SE 0.0002) | 0.2161 (+0.0006, SE 0.0003) |
| Everything | main | 0.3178 (-0.0074, SE 0.0021) | 0.2084 (-0.0071, SE 0.0030) |
| Today's model | pitch group | 0.3494 | 0.2363 |
| Pitch group x side | pitch group | 0.3499 (+0.0004, SE 0.0002) | 0.2366 (+0.0003, SE 0.0002) |
| Everything | pitch group | 0.3412 (-0.0083, SE 0.0022) | 0.2283 (-0.0080, SE 0.0031) |

Bootstrap: hitters resampled within each season pair (within each season for the same-season column), 1,000 draws, seed 0, the same draw for every price. The fitted models and the league baseline are held fixed and each pair is resampled separately though hitters recur across pairs, so the SEs are a little small. Every pair is hitters qualified in both seasons.

## Cards

`leak_rules.leak_cells` (the backtest's rule, top 3) on 2026 under each price: 261 qualified hitters, 219 with a leak, 511 leak cells today. This is not step 17's own card rule (which adds the count check and a shrunk expectation). Targets do not move under any price: a target is a chase rate against the league's.

| Price | Same leak set | Same first two leaks | Cells dropped | Cells added |
|---|---|---|---|---|
| Pitch group x side | 255 | 257 | 6 | 6 |
| Everything | 245 | 246 | 16 | 9 |

## What this does not show

- Nothing here measures selection on what Statcast does not record. The chase-weighted residual is misfit on recorded features; the hitter-level table is one indirect handle with one specification.
- Fastball / breaking / offspeed is a coarse grain: inside the fastball group the four-seam and the sinker miss in opposite directions and the pitch-group model does not fix either.
- Catcher and umpire are not in any model here.
- Steps 14 and 16 and step 17's own card rule were not run under a variant.
- The rule's thresholds were chosen with the pipeline's 2021-2026 seasons in view.
