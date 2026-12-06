# Called-strike model variants

Written by `scripts/26_check_called_strike_variants.py`. Stamp `6e76693b3b4d4d18+54111fe96dee1a7d` (step 04's run fingerprint + a hash of the check's two scripts). Pitch table: `xchase_costs_by_pitch.parquet`. Seasons 2021-2026. A check beside the pipeline: no leaderboard, card or frozen prediction reads it. Every number here is in `called_strike_variants.csv`.

## Verdicts

- **Pitch group x side** (+ pitch group x side of zone): **keep beside**. out-of-fold log loss is 0.23% lower on average, under the 1% bar.
- **Everything** (+ pitch group, movement, handedness, edge location): **drop**. on takes that look like chases it is farther off than today's model by more than its standard error in 2021, 2022, 2023, 2024, 2025.

The rule, set on the pipeline's 2021-2026 seasons after the sizing and not pre-registered: a variant is judged against today's model season by season. **Drop** if in any season its out-of-fold log loss on takes is not lower than today's, or its chase-weighted take residual is farther from zero than today's by more than its own standard error. **Adopt** only if out-of-fold log loss is lower in every season and by at least 1% on average, the chase-weighted take residual is nearer zero than today's and within 3 SE of zero in every season, margins the variant was not fit to show no more cells beyond 3 SE than today's in any season and fewer in total, and neither year-to-year correlation falls by more than 2 bootstrap SE and 0.005 under both baseline cells. **Keep beside** otherwise. No take price can move a hitter-level correlation by 0.01 (the borderline bucket is 12% of chase cost), so those correlations are do-no-harm guards and the evidence for a called-strike model has to be on the takes, where chases live. Steps 14 and 16 are not part of the rule: neither can be pointed at another pitch file.

## Takes, out of fold by game

Step 04's folds. Log loss, with the change from today's model. Coefficients: today's model 47, pitch group x side 56, everything 80.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model | 0.13773 | 0.13169 | 0.12496 | 0.12764 | 0.11011 | 0.09745 |
| Pitch group x side | 0.13758 (-0.11%) | 0.13144 (-0.19%) | 0.12472 (-0.19%) | 0.12739 (-0.20%) | 0.10992 (-0.17%) | 0.09693 (-0.54%) |
| Everything | 0.12871 (-6.55%) | 0.12414 (-5.73%) | 0.11817 (-5.43%) | 0.11901 (-6.76%) | 0.10357 (-5.94%) | 0.09051 (-7.12%) |
| Boosted, today's inputs | 0.13818 (+0.33%) | 0.13216 (+0.36%) | 0.12531 (+0.28%) | 0.12799 (+0.27%) | 0.11051 (+0.36%) | 0.09789 (+0.45%) |
| Boosted, all inputs | 0.12672 (-7.99%) | 0.12196 (-7.39%) | 0.11602 (-7.15%) | 0.11700 (-8.34%) | 0.10182 (-7.53%) | 0.09009 (-7.56%) |

Calibration slope: today's model 0.995 to 0.997; pitch group x side 0.995 to 0.997; everything 0.992 to 0.994; boosted, today's inputs 0.924 to 0.947; boosted, all inputs 0.938 to 0.974.

## Calibration by pitch group: the margin the variant was given

Actual minus out-of-fold predicted called strikes per 1,000 takes (z in brackets), near-zone takes. The borderline bucket is 0 to 0.15 ft outside the zone, just off 0.15 to 0.35 ft. The pitch-group model has a free level for breaking and offspeed pitches on each side of the zone, so this table is close to in-sample for it.

| Season | Bucket | Pitch group | Takes | Today's model | Pitch group x side | Everything |
|---|---|---|---|---|---|---|
| 2021 | borderline | fastball | 16,131 | -7.5 (-2.1) | +1.0 (+0.3) | +0.5 (+0.1) |
| 2021 | borderline | breaking | 6,024 | +19.7 (+3.3) | +1.9 (+0.3) | +0.6 (+0.1) |
| 2021 | borderline | offspeed | 2,134 | -4.6 (-0.5) | -19.2 (-1.9) | -13.9 (-1.5) |
| 2021 | just off | fastball | 32,342 | -4.5 (-2.5) | -0.1 (-0.1) | -0.0 (-0.0) |
| 2021 | just off | breaking | 12,917 | +7.5 (+2.7) | -2.3 (-0.8) | -1.8 (-0.6) |
| 2021 | just off | offspeed | 5,618 | +11.7 (+2.9) | +8.7 (+2.1) | +7.3 (+1.8) |
| 2022 | borderline | fastball | 15,425 | -6.9 (-1.8) | +1.9 (+0.5) | +1.1 (+0.3) |
| 2022 | borderline | breaking | 6,496 | +17.4 (+3.1) | -8.0 (-1.4) | -7.4 (-1.3) |
| 2022 | borderline | offspeed | 2,036 | -25.1 (-2.5) | -10.7 (-1.1) | -4.6 (-0.5) |
| 2022 | just off | fastball | 31,029 | -5.5 (-3.1) | +0.1 (+0.1) | +0.3 (+0.2) |
| 2022 | just off | breaking | 13,844 | +16.2 (+6.3) | +2.1 (+0.8) | +2.0 (+0.8) |
| 2022 | just off | offspeed | 5,567 | -0.8 (-0.2) | +3.1 (+0.8) | +2.3 (+0.6) |
| 2023 | borderline | fastball | 15,895 | -12.0 (-3.3) | +1.0 (+0.3) | +1.0 (+0.3) |
| 2023 | borderline | breaking | 6,544 | +23.6 (+4.2) | -5.5 (-1.0) | -5.8 (-1.1) |
| 2023 | borderline | offspeed | 2,233 | +3.6 (+0.4) | -4.1 (-0.4) | -0.9 (-0.1) |
| 2023 | just off | fastball | 31,311 | -6.8 (-4.1) | -0.1 (-0.1) | -0.5 (-0.3) |
| 2023 | just off | breaking | 14,271 | +13.8 (+5.8) | +1.6 (+0.6) | +1.6 (+0.7) |
| 2023 | just off | offspeed | 5,795 | +6.3 (+1.7) | +0.3 (+0.1) | +1.3 (+0.3) |
| 2024 | borderline | fastball | 15,723 | -13.1 (-3.6) | -1.2 (-0.3) | -1.2 (-0.4) |
| 2024 | borderline | breaking | 6,418 | +30.7 (+5.4) | -0.1 (-0.0) | -0.3 (-0.1) |
| 2024 | borderline | offspeed | 2,311 | -15.8 (-1.7) | -11.1 (-1.2) | -7.0 (-0.8) |
| 2024 | just off | fastball | 31,037 | -3.6 (-2.1) | +1.3 (+0.8) | +1.0 (+0.6) |
| 2024 | just off | breaking | 13,585 | +11.0 (+4.4) | -1.1 (-0.4) | -0.9 (-0.4) |
| 2024 | just off | offspeed | 5,744 | +1.9 (+0.5) | +3.8 (+1.1) | +3.4 (+1.0) |
| 2025 | borderline | fastball | 15,689 | -6.8 (-2.0) | +1.1 (+0.3) | +0.5 (+0.2) |
| 2025 | borderline | breaking | 6,901 | +18.1 (+3.5) | -3.3 (-0.6) | -3.6 (-0.7) |
| 2025 | borderline | offspeed | 2,338 | -13.5 (-1.6) | -3.5 (-0.4) | +0.2 (+0.0) |
| 2025 | just off | fastball | 30,780 | -1.4 (-1.0) | +0.3 (+0.2) | -0.1 (-0.1) |
| 2025 | just off | breaking | 14,349 | +5.6 (+2.7) | +1.2 (+0.6) | +1.2 (+0.6) |
| 2025 | just off | offspeed | 6,003 | -4.0 (-1.3) | -2.1 (-0.7) | -0.1 (-0.0) |
| 2026 | borderline | fastball | 14,373 | -4.5 (-1.3) | +1.3 (+0.4) | +0.7 (+0.2) |
| 2026 | borderline | breaking | 6,153 | +16.0 (+3.0) | -1.9 (-0.3) | -2.5 (-0.5) |
| 2026 | borderline | offspeed | 2,311 | -21.9 (-2.6) | -10.9 (-1.3) | -5.0 (-0.6) |
| 2026 | just off | fastball | 29,700 | -4.1 (-2.7) | +1.5 (+1.0) | +0.6 (+0.4) |
| 2026 | just off | breaking | 13,283 | +13.2 (+5.9) | +1.0 (+0.4) | +0.9 (+0.4) |
| 2026 | just off | offspeed | 6,006 | -5.1 (-1.6) | -5.9 (-1.9) | -1.6 (-0.5) |

Side x bucket x pitch group cells beyond 3 SE, of 24 a season:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model | 3 | 3 | 5 | 3 | 4 | 5 |
| Pitch group x side | 0 | 0 | 0 | 0 | 0 | 1 |
| Everything | 0 | 0 | 0 | 0 | 0 | 0 |
| Boosted, today's inputs | 5 | 4 | 7 | 7 | 5 | 6 |
| Boosted, all inputs | 0 | 1 | 0 | 0 | 0 | 0 |

## Calibration on margins the variant was not fit to

Near-zone takes, out of fold, cells with at least 300 takes: pitch type, pitch group x two strikes, pitch group x batter side. Cells beyond 3 SE, all three margins together (cells a season in the header):

|  | 2021 (21) | 2022 (21) | 2023 (22) | 2024 (22) | 2025 (22) | 2026 (22) | Total |
|---|---|---|---|---|---|---|---|
| Today's model | 11 | 10 | 8 | 11 | 10 | 9 | 59 |
| Pitch group x side | 7 | 6 | 5 | 6 | 9 | 5 | 38 |
| Everything | 4 | 2 | 2 | 3 | 4 | 3 | 18 |
| Boosted, today's inputs | 8 | 8 | 8 | 11 | 11 | 12 | 58 |
| Boosted, all inputs | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

By margin, cells beyond 3 SE summed over the seasons (rms z in brackets, mean of seasons):

| Margin | Today's model | Pitch group x side | Everything |
|---|---|---|---|
| pitch type | 23 (3.4) | 13 (2.4) | 17 (2.3) |
| pitch group x two strikes | 12 (3.2) | 1 (1.4) | 1 (1.4) |
| pitch group x batter side | 24 (6.2) | 24 (5.4) | 0 (0.6) |

Inside the fastball group, per 1,000 near-zone takes (z):

| Season | Pitch | Takes | Today's model | Pitch group x side | Everything |
|---|---|---|---|---|---|
| 2021 | four-seam | 29,645 | -15.7 (-7.2) | -9.6 (-4.4) | -4.5 (-2.2) |
| 2021 | sinker | 13,338 | +10.5 (+3.2) | +15.5 (+4.8) | +11.7 (+3.7) |
| 2021 | cutter | 5,403 | +10.1 (+2.0) | +16.3 (+3.2) | -2.1 (-0.4) |
| 2022 | four-seam | 27,245 | -16.5 (-7.3) | -9.3 (-4.2) | -4.8 (-2.3) |
| 2022 | sinker | 13,305 | +6.8 (+2.1) | +12.2 (+3.9) | +10.9 (+3.5) |
| 2022 | cutter | 5,765 | +12.4 (+2.6) | +19.3 (+4.1) | +2.3 (+0.5) |
| 2023 | four-seam | 27,079 | -18.1 (-8.3) | -9.1 (-4.3) | -4.7 (-2.3) |
| 2023 | sinker | 13,625 | +7.7 (+2.5) | +16.1 (+5.3) | +14.3 (+4.9) |
| 2023 | cutter | 6,401 | -5.0 (-1.1) | +4.1 (+0.9) | -10.8 (-2.5) |
| 2024 | four-seam | 26,054 | -18.2 (-8.1) | -10.4 (-4.7) | -2.3 (-1.1) |
| 2024 | sinker | 14,010 | +8.6 (+2.8) | +14.6 (+4.9) | +9.3 (+3.2) |
| 2024 | cutter | 6,639 | +5.3 (+1.2) | +13.0 (+3.0) | -8.4 (-2.0) |
| 2025 | four-seam | 26,704 | -12.9 (-6.5) | -8.8 (-4.4) | -2.2 (-1.2) |
| 2025 | sinker | 13,673 | +12.1 (+4.3) | +15.0 (+5.4) | +9.9 (+3.6) |
| 2025 | cutter | 5,986 | +1.9 (+0.4) | +5.9 (+1.4) | -13.0 (-3.1) |
| 2026 | four-seam | 23,474 | -8.4 (-4.0) | -3.8 (-1.8) | +2.6 (+1.3) |
| 2026 | sinker | 14,403 | -1.9 (-0.7) | +5.9 (+2.2) | +4.0 (+1.6) |
| 2026 | cutter | 6,139 | +3.6 (+0.9) | +8.3 (+2.0) | -15.8 (-3.8) |

## Where chases live: the take residual, weighted by chases

A league swing-propensity model (boosted trees on location, count, pitch group, movement, approach angles, velocity and handedness, no hitter identity, out of fold by game) scores how much each pitch looks like one hitters swing at. Near-zone takes are cut into five bins at the quintiles of the chases' propensity; in each bin x bucket the take residual (called minus predicted, out of fold) is taken, and the cells are weighted by the chases in them. Points of strike chance, SE in brackets; positive means the model is too low on takes that look like chases. This is the model's misfit on recorded features at the chase distribution. It is not a measure of selection: what the hitter saw and Statcast did not record cannot show up in any takes-only calibration.

Borderline bucket:

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model | +0.22 (0.54) | -0.26 (0.53) | -0.12 (0.49) | -0.30 (0.52) | -0.27 (0.46) | +0.89 (0.48) |
| Pitch group x side | +0.15 (0.54) | -0.14 (0.53) | -0.21 (0.49) | -0.32 (0.52) | -0.17 (0.46) | +0.64 (0.48) |
| Everything | -1.23 (0.52) | -1.20 (0.51) | -0.75 (0.48) | -1.28 (0.50) | -1.23 (0.45) | -0.72 (0.49) |
| Boosted, today's inputs | -1.09 (0.54) | -1.25 (0.53) | -1.21 (0.50) | -1.05 (0.52) | -1.18 (0.47) | -0.29 (0.49) |
| Boosted, all inputs | -0.78 (0.50) | -0.46 (0.50) | -0.35 (0.47) | -0.61 (0.49) | -0.59 (0.43) | -0.22 (0.48) |

Both near buckets (the rule reads this one):

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model | -0.20 (0.26) | -0.32 (0.25) | -0.37 (0.23) | -0.35 (0.24) | -0.43 (0.21) | +0.88 (0.23) |
| Pitch group x side | -0.14 (0.26) | -0.14 (0.25) | -0.36 (0.23) | -0.22 (0.24) | -0.28 (0.21) | +0.48 (0.23) |
| Everything | -0.95 (0.25) | -0.90 (0.24) | -0.91 (0.23) | -0.90 (0.24) | -1.01 (0.21) | -0.84 (0.24) |
| Boosted, today's inputs | -0.55 (0.26) | -0.58 (0.25) | -0.60 (0.23) | -0.53 (0.24) | -0.68 (0.21) | +0.61 (0.23) |
| Boosted, all inputs | -0.33 (0.24) | -0.21 (0.23) | -0.22 (0.22) | -0.20 (0.23) | -0.32 (0.20) | -0.14 (0.23) |

Beside it, the same with ten bins (both near buckets), and the logit-linear slope b on swing propensity (SE). The slope is fit mostly on takes in the lowest propensity bin and extrapolated to the chases, so its sign can disagree with the binned number; the binned number is the one to read.

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Today's model, ten bins | -0.25 (0.27) | -0.38 (0.26) | -0.33 (0.24) | -0.25 (0.25) | -0.51 (0.22) | +1.02 (0.24) |
| Pitch group x side, ten bins | -0.18 (0.27) | -0.16 (0.26) | -0.32 (0.24) | -0.11 (0.25) | -0.35 (0.22) | +0.59 (0.24) |
| Everything, ten bins | -1.08 (0.27) | -1.04 (0.26) | -0.97 (0.24) | -0.95 (0.25) | -1.15 (0.22) | -0.95 (0.26) |
| Today's model, slope b | +0.026 (0.008) | +0.028 (0.009) | +0.031 (0.009) | +0.023 (0.008) | +0.028 (0.009) | +0.138 (0.010) |
| Pitch group x side, slope b | +0.036 (0.008) | +0.045 (0.009) | +0.036 (0.008) | +0.037 (0.008) | +0.041 (0.009) | +0.104 (0.010) |
| Everything, slope b | -0.010 (0.008) | -0.004 (0.009) | -0.007 (0.009) | -0.008 (0.009) | -0.020 (0.010) | -0.000 (0.010) |
| Today's model, logit-linear shift, borderline chases | +0.86 | +0.84 | +0.86 | +0.70 | +0.70 | +3.15 |
| Pitch group x side, logit-linear shift, borderline chases | +1.16 | +1.38 | +1.01 | +1.11 | +1.03 | +2.32 |
| Everything, logit-linear shift, borderline chases | -0.29 | -0.10 | -0.20 | -0.24 | -0.48 | -0.00 |

Take residual per 1,000 by fifth of the chases' swing propensity (1 = least like a swing), z in brackets:

| Season | Model | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| 2021 | Today's model | -1.3 (-0.8) | +4.7 (+1.4) | +3.0 (+0.7) | +6.3 (+1.0) | -22.9 (-2.4) |
| 2021 | Pitch group x side | -1.8 (-1.1) | +6.0 (+1.8) | +3.9 (+0.9) | +7.0 (+1.2) | -22.1 (-2.4) |
| 2021 | Everything | +1.3 (+0.8) | +3.0 (+0.9) | -2.2 (-0.5) | -3.1 (-0.5) | -45.2 (-4.9) |
| 2022 | Today's model | -0.9 (-0.5) | +6.7 (+2.1) | +0.9 (+0.2) | -2.2 (-0.4) | -20.2 (-2.3) |
| 2022 | Pitch group x side | -2.2 (-1.3) | +9.2 (+2.9) | +2.8 (+0.6) | +0.0 (+0.0) | -15.9 (-1.8) |
| 2022 | Everything | +1.6 (+1.0) | +3.5 (+1.1) | -2.6 (-0.6) | -7.8 (-1.4) | -38.4 (-4.3) |
| 2023 | Today's model | -0.4 (-0.2) | +0.0 (+0.0) | +9.2 (+2.2) | -2.6 (-0.5) | -25.8 (-3.1) |
| 2023 | Pitch group x side | -0.5 (-0.3) | +0.5 (+0.2) | +9.5 (+2.3) | -3.1 (-0.6) | -25.2 (-3.0) |
| 2023 | Everything | +2.0 (+1.4) | -2.1 (-0.7) | +3.8 (+0.9) | -8.0 (-1.5) | -42.0 (-5.0) |
| 2024 | Today's model | +0.8 (+0.5) | +3.7 (+1.2) | -3.1 (-0.7) | -14.4 (-2.6) | -4.1 (-0.5) |
| 2024 | Pitch group x side | -0.1 (-0.1) | +5.3 (+1.7) | -1.3 (-0.3) | -12.5 (-2.3) | -1.7 (-0.2) |
| 2024 | Everything | +2.4 (+1.6) | +2.6 (+0.8) | -4.9 (-1.2) | -17.6 (-3.3) | -25.6 (-3.1) |
| 2025 | Today's model | +0.1 (+0.0) | +6.2 (+2.1) | -2.1 (-0.6) | -8.7 (-1.7) | -17.4 (-2.3) |
| 2025 | Pitch group x side | -0.9 (-0.6) | +7.8 (+2.7) | -0.5 (-0.1) | -6.8 (-1.4) | -13.9 (-1.9) |
| 2025 | Everything | +2.6 (+1.9) | +2.4 (+0.8) | -4.2 (-1.1) | -16.9 (-3.4) | -34.2 (-4.5) |
| 2026 | Today's model | -6.9 (-4.8) | +16.5 (+5.5) | +14.1 (+3.6) | +9.9 (+1.9) | +10.2 (+1.2) |
| 2026 | Pitch group x side | -4.3 (-3.0) | +11.0 (+3.6) | +9.9 (+2.5) | +3.1 (+0.6) | +4.0 (+0.5) |
| 2026 | Everything | +1.7 (+1.2) | +2.1 (+0.7) | -3.2 (-0.8) | -11.9 (-2.2) | -31.1 (-3.4) |

## The strike chance each model puts on actual chases

Full-season fits; today's column is the chance step 04 priced with.

| Season | Bucket | Pitch group | Chases | Today's model | Pitch group x side | Everything |
|---|---|---|---|---|---|---|
| 2021 | borderline | all | 22,929 | 0.4067 | 0.4070 | 0.4307 |
| 2021 | borderline | fastball | 13,317 | 0.4259 | 0.4164 | 0.4258 |
| 2021 | borderline | breaking | 5,834 | 0.3722 | 0.3887 | 0.4179 |
| 2021 | borderline | offspeed | 3,778 | 0.3919 | 0.4018 | 0.4678 |
| 2021 | just off | all | 35,102 | 0.1195 | 0.1174 | 0.1263 |
| 2021 | just off | fastball | 18,159 | 0.1334 | 0.1268 | 0.1346 |
| 2021 | just off | breaking | 10,290 | 0.1031 | 0.1099 | 0.1155 |
| 2021 | just off | offspeed | 6,653 | 0.1068 | 0.1033 | 0.1201 |
| 2022 | borderline | all | 23,273 | 0.3732 | 0.3710 | 0.3935 |
| 2022 | borderline | fastball | 13,137 | 0.3951 | 0.3853 | 0.3978 |
| 2022 | borderline | breaking | 6,410 | 0.3411 | 0.3639 | 0.3891 |
| 2022 | borderline | offspeed | 3,726 | 0.3514 | 0.3332 | 0.3855 |
| 2022 | just off | all | 37,468 | 0.1093 | 0.1061 | 0.1170 |
| 2022 | just off | fastball | 18,959 | 0.1227 | 0.1141 | 0.1266 |
| 2022 | just off | breaking | 11,681 | 0.0944 | 0.1029 | 0.1084 |
| 2022 | just off | offspeed | 6,828 | 0.0972 | 0.0896 | 0.1052 |
| 2023 | borderline | all | 22,627 | 0.3329 | 0.3329 | 0.3484 |
| 2023 | borderline | fastball | 12,432 | 0.3552 | 0.3410 | 0.3470 |
| 2023 | borderline | breaking | 6,421 | 0.3036 | 0.3293 | 0.3501 |
| 2023 | borderline | offspeed | 3,773 | 0.3094 | 0.3126 | 0.3500 |
| 2023 | just off | all | 36,841 | 0.0978 | 0.0965 | 0.1066 |
| 2023 | just off | fastball | 18,248 | 0.1092 | 0.1003 | 0.1127 |
| 2023 | just off | breaking | 11,687 | 0.0866 | 0.0950 | 0.1006 |
| 2023 | just off | offspeed | 6,901 | 0.0864 | 0.0890 | 0.1004 |
| 2024 | borderline | all | 22,448 | 0.3528 | 0.3524 | 0.3706 |
| 2024 | borderline | fastball | 12,307 | 0.3748 | 0.3623 | 0.3669 |
| 2024 | borderline | breaking | 6,468 | 0.3259 | 0.3535 | 0.3814 |
| 2024 | borderline | offspeed | 3,665 | 0.3261 | 0.3172 | 0.3646 |
| 2024 | just off | all | 35,954 | 0.0976 | 0.0947 | 0.1047 |
| 2024 | just off | fastball | 17,569 | 0.1123 | 0.1049 | 0.1150 |
| 2024 | just off | breaking | 11,376 | 0.0832 | 0.0911 | 0.0983 |
| 2024 | just off | offspeed | 7,002 | 0.0844 | 0.0749 | 0.0894 |
| 2025 | borderline | all | 22,137 | 0.2668 | 0.2654 | 0.2817 |
| 2025 | borderline | fastball | 11,963 | 0.2850 | 0.2767 | 0.2843 |
| 2025 | borderline | breaking | 6,448 | 0.2456 | 0.2647 | 0.2850 |
| 2025 | borderline | offspeed | 3,726 | 0.2452 | 0.2303 | 0.2675 |
| 2025 | just off | all | 34,624 | 0.0694 | 0.0671 | 0.0761 |
| 2025 | just off | fastball | 16,339 | 0.0794 | 0.0762 | 0.0862 |
| 2025 | just off | breaking | 11,256 | 0.0604 | 0.0634 | 0.0696 |
| 2025 | just off | offspeed | 7,029 | 0.0606 | 0.0516 | 0.0628 |
| 2026 | borderline | all | 21,977 | 0.2300 | 0.2321 | 0.2569 |
| 2026 | borderline | fastball | 12,304 | 0.2451 | 0.2416 | 0.2615 |
| 2026 | borderline | breaking | 5,888 | 0.2093 | 0.2335 | 0.2620 |
| 2026 | borderline | offspeed | 3,785 | 0.2130 | 0.1991 | 0.2340 |
| 2026 | just off | all | 39,413 | 0.0887 | 0.0935 | 0.1130 |
| 2026 | just off | fastball | 19,883 | 0.1024 | 0.1002 | 0.1251 |
| 2026 | just off | breaking | 11,737 | 0.0745 | 0.0983 | 0.1111 |
| 2026 | just off | offspeed | 7,793 | 0.0750 | 0.0694 | 0.0850 |

| Season | Borderline takes called strikes | Just-off takes called strikes | Pitch group x side: SD of change per near chase | moved 10+ points | Everything: SD of change per near chase | moved 10+ points |
|---|---|---|---|---|---|---|
| 2021 | 43.2% | 12.7% | 0.013 | 0.1% | 0.107 | 28.7% |
| 2022 | 40.2% | 11.5% | 0.016 | 0.0% | 0.096 | 23.9% |
| 2023 | 36.5% | 10.1% | 0.016 | 0.1% | 0.089 | 20.3% |
| 2024 | 38.3% | 10.3% | 0.017 | 0.2% | 0.103 | 24.2% |
| 2025 | 29.4% | 7.3% | 0.013 | 0.1% | 0.085 | 16.2% |
| 2026 | 26.5% | 8.6% | 0.025 | 1.8% | 0.091 | 20.2% |

The pitch-group model's fitted levels (log-odds, fastball on a side miss the reference):

| Level | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| group_breaking | +0.13 | +0.16 | +0.21 | +0.20 | +0.17 | +0.09 |
| group_offspeed | +0.10 | -0.07 | +0.07 | +0.02 | -0.05 | -0.10 |
| group_other | +0.00 | +0.00 | -3.54 | -0.42 | -0.07 | +0.00 |
| group_breaking_above | +0.19 | +0.38 | +0.22 | +0.20 | -0.01 | -0.38 |
| group_breaking_below | -0.08 | -0.10 | -0.09 | -0.18 | -0.22 | +0.66 |
| group_breaking_corner | -0.11 | -0.15 | -0.20 | +0.15 | +0.06 | +0.03 |
| group_offspeed_above | +0.60 | +0.59 | +0.66 | +0.91 | +0.85 | +0.56 |
| group_offspeed_below | -0.31 | -0.05 | -0.01 | -0.31 | -0.31 | +0.27 |
| group_offspeed_corner | +0.09 | +0.37 | +0.12 | +0.23 | +0.64 | +0.27 |

## Hitter-level called strikes: a handle on what is not recorded

If hitters swing at the pitches that look most like strikes, a free swinger's near-zone takes are the leftovers and should be called strikes less often than the model says. Per hitter (at least 400 out-of-zone pitches and 30 near-zone takes): his out-of-fold take residual on borderline and just-off takes against his own near-zone chase rate. Slope in points of strike chance per point of chase rate (robust SE); thirds of hitters by chase rate, residual in points (z).

| Season | Model | Hitters | Slope (SE) | Patient third | Free-swinging third |
|---|---|---|---|---|---|
| 2021 | Today's model | 361 | +0.113 (0.026) | -1.21 (-5.2) | +0.34 (+1.2) |
| 2021 | Pitch group x side | 361 | +0.111 (0.026) | -1.19 (-5.1) | +0.31 (+1.1) |
| 2021 | Everything | 361 | +0.069 (0.024) | -0.81 (-3.6) | +0.14 (+0.5) |
| 2021 | Boosted, all inputs | 361 | +0.061 (0.023) | -0.89 (-4.0) | -0.01 (-0.0) |
| 2022 | Today's model | 357 | +0.132 (0.031) | -1.20 (-5.2) | +1.15 (+4.1) |
| 2022 | Pitch group x side | 357 | +0.126 (0.031) | -1.15 (-5.0) | +1.10 (+3.9) |
| 2022 | Everything | 357 | +0.099 (0.029) | -0.87 (-3.9) | +0.96 (+3.5) |
| 2022 | Boosted, all inputs | 357 | +0.095 (0.028) | -0.91 (-4.2) | +0.84 (+3.2) |
| 2023 | Today's model | 354 | +0.102 (0.029) | -0.90 (-4.1) | +0.83 (+3.1) |
| 2023 | Pitch group x side | 354 | +0.099 (0.028) | -0.86 (-4.0) | +0.78 (+3.0) |
| 2023 | Everything | 354 | +0.073 (0.025) | -0.65 (-3.1) | +0.65 (+2.5) |
| 2023 | Boosted, all inputs | 354 | +0.068 (0.025) | -0.67 (-3.2) | +0.46 (+1.8) |
| 2024 | Today's model | 361 | +0.095 (0.033) | -0.63 (-2.9) | +0.68 (+2.5) |
| 2024 | Pitch group x side | 361 | +0.094 (0.033) | -0.63 (-2.9) | +0.67 (+2.5) |
| 2024 | Everything | 361 | +0.059 (0.027) | -0.43 (-2.1) | +0.48 (+1.9) |
| 2024 | Boosted, all inputs | 361 | +0.051 (0.026) | -0.47 (-2.3) | +0.35 (+1.4) |
| 2025 | Today's model | 333 | +0.101 (0.028) | -0.63 (-3.1) | +1.37 (+5.6) |
| 2025 | Pitch group x side | 333 | +0.097 (0.028) | -0.60 (-3.0) | +1.34 (+5.5) |
| 2025 | Everything | 333 | +0.064 (0.024) | -0.35 (-1.8) | +0.90 (+3.8) |
| 2025 | Boosted, all inputs | 333 | +0.056 (0.024) | -0.28 (-1.5) | +0.84 (+3.6) |
| 2026 | Today's model | 358 | +0.024 (0.027) | -0.24 (-1.2) | -0.25 (-1.0) |
| 2026 | Pitch group x side | 358 | +0.025 (0.027) | -0.26 (-1.3) | -0.24 (-1.0) |
| 2026 | Everything | 358 | +0.019 (0.024) | -0.07 (-0.3) | -0.15 (-0.6) |
| 2026 | Boosted, all inputs | 358 | +0.013 (0.023) | -0.09 (-0.5) | -0.26 (-1.1) |

What that would do to xChase+ if the same slope held on his chases (today's model, each bucket's own slope, shrunk scale). Hitter identity is not in any price here and should not be: his chase rate would then price his chases.

| Season | Slope, borderline | Slope, just off | SD of shift | Largest | r with xChase+ |
|---|---|---|---|---|---|
| 2021 | +0.205 | +0.068 | 0.73 | 2.73 | -0.73 |
| 2022 | +0.201 | +0.109 | 0.91 | 2.90 | -0.75 |
| 2023 | +0.133 | +0.091 | 0.70 | 1.91 | -0.80 |
| 2024 | +0.133 | +0.065 | 0.53 | 1.92 | -0.72 |
| 2025 | +0.138 | +0.065 | 0.56 | 2.07 | -0.75 |
| 2026 | -0.001 | +0.019 | 0.07 | 0.22 | -0.75 |

## Hitters

Each chance is priced by `college_method.price()` and the season table rebuilt by `college_method.hitter_seasons()`, so the league baseline, every standard error and the DerSimonian-Laird spread are re-estimated under the variant. With step 04's saved chance this reproduces every xChase+ on the leaderboard.

xChase+ (shrunk) against today's price on the same baseline cell, all seasons; counts are per season:

| Price | Baseline cell | SD of shift | Largest | Moved 2+ | Moved 5+ | Spearman | Rank moves of 5+ | League chase cost / 600 PA |
|---|---|---|---|---|---|---|---|---|
| Pitch group x side | main | 0.16 | 0.68 | 0.0 | 0.0 | 1.000 | 1 | +0.08% |
| Pitch group x side | pitch group | 0.12 | 0.51 | 0.0 | 0.0 | 1.000 | 0 | +0.08% |
| Everything | main | 1.60 | 5.36 | 55.5 | 0.5 | 0.995 | 128 | -1.73% |
| Everything | pitch group | 1.58 | 4.94 | 54.2 | 0.0 | 0.995 | 135 | -1.73% |

Talent SD re-estimated under each price (main baseline), xChase+ points: today's model 18.7 to 22.2; pitch group x side 18.7 to 22.1; everything 19.0 to 22.2.

### Price by baseline cell

A price that knows the pitch judged against a baseline that does not lets pitch mix into the stat, so each price is judged against both baseline cells: the main one (season x count x distance bucket) and step 04's pitch-group cell. Mean of the season pairs; the difference from today's price on the same baseline with its paired bootstrap SE. A difference that shows on the main baseline and not on the pitch-group baseline is the footing, not the price. The everything model also prices movement, handedness and edge location, which neither baseline cell matches, so its rows are on unequal footing in both.

| Price | Baseline cell | Year-to-year r | Beyond chase rate r |
|---|---|---|---|
| Today's model | main | 0.7260 | 0.4947 |
| Pitch group x side | main | 0.7249 (-0.0011, SE 0.0003) | 0.4927 (-0.0020, SE 0.0006) |
| Everything | main | 0.7203 (-0.0057, SE 0.0021) | 0.4937 (-0.0010, SE 0.0048) |
| Today's model | pitch group | 0.7129 | 0.4624 |
| Pitch group x side | pitch group | 0.7126 (-0.0003, SE 0.0002) | 0.4621 (-0.0003, SE 0.0005) |
| Everything | pitch group | 0.7075 (-0.0054, SE 0.0022) | 0.4645 (+0.0021, SE 0.0052) |

### Offense

Steps 05 and 09's definitions: same season, shrunk xChase+ against xwOBA without the plate appearances that ended on a chased ball in play; next season, shrunk xChase+ against next season's xwOBA over every plate appearance. Reported, not part of the rule: better hitters are pitched differently, so a correlation with xwOBA is not a test of how well a take is priced.

| Price | Baseline cell | Same-season xwOBA r | Next-season xwOBA r |
|---|---|---|---|
| Today's model | main | 0.3252 | 0.2151 |
| Pitch group x side | main | 0.3259 (+0.0007, SE 0.0002) | 0.2157 (+0.0006, SE 0.0003) |
| Everything | main | 0.3177 (-0.0074, SE 0.0021) | 0.2079 (-0.0072, SE 0.0030) |
| Today's model | pitch group | 0.3491 | 0.2357 |
| Pitch group x side | pitch group | 0.3495 (+0.0004, SE 0.0002) | 0.2359 (+0.0003, SE 0.0002) |
| Everything | pitch group | 0.3409 (-0.0082, SE 0.0022) | 0.2276 (-0.0081, SE 0.0031) |

Bootstrap: hitters resampled within each season pair (within each season for the same-season column), 1,000 draws, seed 0, the same draw for every price. The fitted models and the league baseline are held fixed and each pair is resampled separately though hitters recur across pairs, so the SEs are a little small. Every pair is hitters qualified in both seasons.

## Cards

`leak_rules.leak_cells` (the backtest's rule, top 3) on 2026 under each price: 261 qualified hitters, 219 with a leak, 511 leak cells today. This is not step 17's own card rule (which adds the count check and a shrunk expectation). Targets do not move under any price: a target is a chase rate against the league's.

| Price | Same leak set | Same first two leaks | Cells dropped | Cells added |
|---|---|---|---|---|
| Pitch group x side | 256 | 257 | 5 | 5 |
| Everything | 244 | 245 | 17 | 9 |

## What this does not show

- Nothing here measures selection on what Statcast does not record. The chase-weighted residual is misfit on recorded features; the hitter-level table is one indirect handle with one specification.
- Fastball / breaking / offspeed is a coarse grain: inside the fastball group the four-seam and the sinker miss in opposite directions and the pitch-group model does not fix either.
- Catcher and umpire are not in any model here.
- Steps 14 and 16 and step 17's own card rule were not run under a variant.
- The rule's thresholds were chosen with the pipeline's 2021-2026 seasons in view.
