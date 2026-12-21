# Does it matter where the pitch missed?

Written by `scripts/31_check_location_baseline.py`. Stamp `e3cf4a0bd6615ef8+b93b85dede0d875e` (step 04's run fingerprint + a hash of the script). 1,594 qualified hitter-seasons, 2021-2026. A check beside the pipeline: xChase+ does not change, whatever the verdict, and no card or leaderboard reads these files.

## Verdict

**KEEP BESIDE.** It repeats less than the headline (difference in r): split half beyond chase rate -0.020 (-0.033 to -0.006); year to year beyond chase rate -0.023 (-0.041 to -0.005). It is not shown to say anything about next season's xwOBA beyond this season's xwOBA and chase rate: r -0.027 (-0.090 to +0.037).

The rule was set on 2026-12-21, after a prototype and a first run had shown these numbers, so it describes 2021-2026 and does not test them. It binds from 2027. **Drop** if hitters move by an SD under 1 point, if a hitter is not shown to score lower in the half of the games with costlier spots, or if a loss of repeatability comes with no gain on either offense test. **Adopt** only if no loss is shown on any of the four repeatability tests, a gain is shown on both offense tests (xwOBA in the other half of the games, xwOBA next season), and the number says something about next season's xwOBA beyond this season's xwOBA and chase rate (the headline does not meet that one either; it is asked of a replacement because being closer to offense only through who gets pitched where does not make a better measure of swing decisions). **Keep beside** otherwise. "Shown" means the 95% interval is wholly on that side of zero.

## What changes

xChase+ compares a hitter with the league at the same count and distance from the zone. `xchase_plus_location` also asks for the same side of the zone (up, down, in, away or a corner, in and away from the batter's side). The league does not chase those spots alike. A pitch missing down costs the league 4.5 runs per 100, against the 3.4 the headline expects at those counts and distances; one missing up-away costs 0.8 against 2.8.

| Missed | % of off-zone pitches | Chase rate | Runs lost per 100 | Headline's price |
|---|---|---|---|---|
| down | 23.8 | 36.4% | 4.46 | 3.36 |
| up | 14.5 | 31.7% | 3.46 | 3.38 |
| in | 12.7 | 38.6% | 3.39 | 3.31 |
| down-in | 5.9 | 19.2% | 3.18 | 2.96 |
| down-away | 11.5 | 18.9% | 2.91 | 2.74 |
| away | 23.8 | 28.1% | 2.37 | 3.16 |
| up-in | 2.6 | 16.3% | 2.25 | 2.95 |
| up-away | 5.3 | 6.1% | 0.79 | 2.83 |

Hitters move by an SD of 2.2 points (by season 1.7 to 2.4), 8.1 at most, and 43 of 1,594 by 5 or more. The two numbers correlate at 0.992. The headline's own ± is 7 to 11 points for nine hitters in ten. The league is still exactly 100 in every season, count and distance bucket. 1.0% of pitches sit in a cell too thin to use and keep the headline's price.

| Player | Season | xChase+ | With location | Shift |
|---|---|---|---|---|
| Oneil Cruz | 2022 | 73 | 81 | +8.1 |
| Aaron Judge | 2023 | 119 | 127 | +7.9 |
| Fernando Tatís | 2025 | 109 | 117 | +7.8 |
| Aaron Judge | 2021 | 111 | 119 | +7.7 |
| Aaron Judge | 2025 | 98 | 106 | +7.5 |
| Steven Kwan | 2022 | 145 | 138 | -7.3 |
| Eduardo Escobar | 2021 | 115 | 108 | -7.1 |
| Eduardo Escobar | 2022 | 98 | 92 | -6.3 |
| Pete Crow-Armstrong | 2025 | 72 | 65 | -6.2 |
| Daulton Varsho | 2024 | 99 | 93 | -6.1 |

The shift holds nothing the hitter did, apart from their own few pitches in the league cells (see Sensitivity). Both numbers subtract the same actual cost, so the shift is only what the league pays on the spots this hitter was shown, beyond what it pays at those counts and distances. Hitters who move up were pitched where the league chases; hitters who move down were pitched where it does not.

## Does it repeat?

Unshrunk points, r averaged over the seasons, with 95% intervals from resampling whole hitters.

|  | Headline | Region | Difference | Region x batter side | Difference |
|---|---|---|---|---|---|
| Odd against even games | 0.651 | 0.646 | -0.005 (-0.012 to +0.001) | 0.640 | -0.011 (-0.020 to -0.001) |
| Odd against even games, beyond chase rate | 0.358 | 0.338 | -0.020 (-0.033 to -0.006) | 0.355 | -0.003 (-0.024 to +0.018) |
| Season to season | 0.726 | 0.720 | -0.006 (-0.013 to +0.002) | 0.719 | -0.007 (-0.018 to +0.004) |
| Season to season, beyond chase rate | 0.495 | 0.471 | -0.023 (-0.041 to -0.005) | 0.497 | +0.003 (-0.028 to +0.030) |

For the region version, no change is shown on "odd against even games" or on "season to season"; a loss is shown on "odd against even games, beyond chase rate" and on "season to season, beyond chase rate". So part of what the headline repeats beyond chase rate is where the hitter keeps being pitched. The exposure itself repeats at 0.65 from one season to the next and 0.58 between odd and even games. A lower r is therefore not proof of a worse number: what was taken out is itself stable.

## Is it closer to offense?

|  | Headline | Region | Difference | Region x batter side | Difference |
|---|---|---|---|---|---|
| xwOBA, same season, every plate appearance | 0.353 | 0.381 | +0.028 (+0.019 to +0.039) | 0.374 | +0.021 (+0.005 to +0.038) |
| xwOBA, same season, without chased balls in play (step 09's) | 0.325 | 0.351 | +0.026 (+0.017 to +0.037) | 0.343 | +0.018 (+0.003 to +0.035) |
| xwOBA in the same half of the games (unshrunk) | 0.370 | 0.392 | +0.022 (+0.014 to +0.030) | 0.386 | +0.016 (+0.004 to +0.030) |
| xwOBA in the other half of the games (unshrunk) | 0.203 | 0.226 | +0.023 (+0.015 to +0.032) | 0.218 | +0.015 (+0.003 to +0.030) |
| xwOBA next season | 0.215 | 0.243 | +0.028 (+0.015 to +0.043) | 0.235 | +0.020 (-0.002 to +0.045) |
| xwOBA next season, given this season's xwOBA and chase rate | -0.045 | -0.027 | +0.017 (+0.001 to +0.033) | -0.034 | +0.011 (-0.014 to +0.037) |

**How much is the same pitches counted twice?** A chase that ends a plate appearance in a strikeout lowers xChase+ and xwOBA together. In the same half of the games the headline and xwOBA correlate at 0.37; against xwOBA in the other half, where they share no pitch, 0.20, on the same number of games. So a large part of any same-season figure is shared plate appearances (or a hitter's form in those weeks, which this cannot tell apart). The region version's gain does not come from that: it is +0.022 in the same games and +0.023 (+0.015 to +0.032) in the other ones.

**The gain says who is pitched where, not who chooses better.** The two numbers differ only by the exposure, and the exposure goes with xwOBA: r = +0.15 (+0.09 to +0.22) with xwOBA in the other games and +0.18 (+0.08 to +0.30) with next season's. Better hitters are pitched more where the league chases, and the location baseline gives them credit for it. That is a fair correction to a score for swing decisions, but it is information about the pitchers' plan.

**Once this season's xwOBA and chase rate are known**, the region version's r with next season's xwOBA is -0.027 (-0.090 to +0.037); the headline's is -0.045 (-0.108 to +0.023). Neither is shown to add anything, which is what step 09 finds for the headline.

By season, the region version minus the headline:

| Season | Other half of the games | No chased balls in play | Next season |
|---|---|---|---|
| 2021 | +0.018 (+0.007 to +0.031) | +0.022 (+0.008 to +0.037) | +0.028 (+0.008 to +0.052) |
| 2022 | +0.020 (+0.005 to +0.035) | +0.023 (+0.007 to +0.041) | +0.033 (+0.013 to +0.054) |
| 2023 | +0.021 (+0.009 to +0.033) | +0.023 (+0.009 to +0.039) | +0.024 (+0.004 to +0.045) |
| 2024 | +0.024 (+0.011 to +0.037) | +0.029 (+0.014 to +0.044) | +0.020 (+0.001 to +0.038) |
| 2025 | +0.034 (+0.021 to +0.049) | +0.040 (+0.024 to +0.058) | +0.035 (+0.012 to +0.056) |
| 2026 | +0.018 (+0.007 to +0.029) | +0.019 (+0.008 to +0.032) | – |

## Is where a hitter is pitched the hitter's own doing?

Step 04 keeps its pitch-group column beside the headline because pitchers choose the mix, partly by the hitter's own habit, and a baseline that knows the mix then excuses part of the habit. The same can be said of location. Four readings:

**Within hitters.** One half of a season's games against the other. If a costlier spot is a plain nuisance, each point of exposure takes one point off the headline (slope -1); if it means nothing to the hitter, none (0). Over 50 random splits of the games the slope averages -0.88 (-0.96 to -0.81). So the headline does charge hitters for where they were pitched, but at less than the league's full price: 88% of it. The region baseline corrects in the right direction and too far. Why the price is under 100% is not established here. One split is a noisy reading: single splits run from -1.30 to -0.47, and step 23's odd against even games gives -0.98 (-1.39 to -0.57).

**Across hitters** the slope is -1.66 (-2.23 to -1.09). It is steeper than -1: hitters who are shown costlier spots over a season also chase worse than the spots explain. The region baseline leaves that extra chasing in their score, but both sides of this slope come from the same games.

**Worse choosers in costlier spots.** The location-adjusted score in one half of the games against the exposure in the other half: r = -0.068 (-0.127 to -0.010). Hitters who chase more than the league at the same spots are shown somewhat costlier spots in games that share no pitch with that chasing. The link is weak, but it is the objection in its general form: some of what the region baseline forgives may be drawn by the hitter's own chasing.

**Pitched to the habit.** Over hitter and region, how much more than the league a hitter chases in a region in one half of the games, against how many more pitches than usual they get there in the other half: r = +0.018 (-0.007 to +0.045). Ten points more chasing goes with +0.06 points of pitch share. Pitchers are not shown to go to the one side of the zone where a hitter chases more than the league. This test cannot see the general form above: a hitter who chases everywhere raises some regions and lowers others, which largely cancels.

These do not settle whose doing it is. The exposure stays with the hitter from season to season, so something about the hitter draws it (power, swing path, stance), and the last test only sees the side of the zone, not how far out or which pitch. The within-hitter slope's interval covers sampling noise only. It has step 23's two biases: a chase can draw the same pitch again in the same game or in the next one, and they pull opposite ways.

## Sensitivity

- **The hitter's own pitches.** With them left out of the league cells no shift changes by more than 0.15 points, and no difference in the tables above by more than 0.002.
- **The cell floor.** Step 04's floor is 100 pitches. The largest change in any shift is 0.9 points with a floor of 50 and 2.6 points with a floor of 400.
- **Batter side too.** Adding it moves hitters by an SD of 3.4 points (10.9 at most), but 57% of that is left-handed, right-handed and switch hitters moving as groups (left-handed -3.1 on average, right-handed +2.3), because each side is then compared only with itself. That is a change in what 100 means and not a finding about location, so this version is not put forward.
- **The pitch group.** The shift correlates 0.56 with the shift step 04's pitch-group baseline makes. The two overlap and should not be added.
- **Not covered.** The shrinkage factor is the headline's and is not refit. The intervals hold the league cells and the called-strike model fixed. Every next-season test is on hitters who qualified twice (step 24).

Every number is in `location_baseline_summary.csv`; every hitter-season is in `location_baseline_by_season.csv`.
