# Strikes: what a hitter's swings and takes in the zone are worth

From `scripts/28_build_strike_decisions.py`, seasons 2021-2026, step 04 run `5207ed9dbb73bdfd`. xChase+ looks only at pitches outside the zone, so a hitter who rarely swings at anything looks good on it. This prices the other half: every strike, the league's swing value against its take value, times how much more or less often the hitter swung than the league did at the same kind of pitch. Runs per 600 plate appearances, plus is better, decisions only. Brackets are 95% intervals from resampling whole hitters.

## The finding

Strike choices are a repeatable habit and mostly a different one from xChase+'s. They repeat from one season to the next at r = +0.75 (+0.71 to +0.79), and go against xChase+ at -0.40 (-0.46 to -0.33): the hitters best at leaving balls alone also tend to let more strikes go.
Hitters differ by an SD of 3.4 runs per 600 PA, about 41% of the spread in xChase+'s runs.

On their own they do not go with offense: r = +0.02 (-0.06 to +0.09) with the same season's xwOBA. They count only beside xChase+, because the hitters who take more strikes also chase less, and each hides part of the other.
Adding them to xChase+'s runs raises the same-season correlation with xwOBA from 0.325 to 0.362, a gain of +0.037 (+0.006 to +0.067).
For next season's xwOBA the gain is +0.023 (-0.021 to +0.070), which could be nothing.
And in 2026 it goes the other way: adding strike choices lowers the same-season correlation, a change of -0.020 (-0.069 to +0.030), after raising it in every season from 2021 to 2025.

**Verdict: carried beside xChase+, not the headline.** It answers a question xChase+ cannot (is the good chase number bought with taken strikes?) and it repeats. But its gain on offense is not there every season, the next-season gain is not established, and its swing values carry a bias that cannot be measured here (below).

## By season

| Season | Hitters | SD | Median SE | r with xChase+ | r with xwOBA, alone | r with xwOBA, xChase+ | Gain from adding | Flagged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 251 | 3.2 | 1.2 | -0.35 (-0.46 to -0.23) | +0.06 (-0.08 to +0.20) | +0.34 (+0.23 to +0.45) | +0.049 (-0.002 to +0.103) | 20 |
| 2022 | 267 | 3.3 | 1.1 | -0.44 (-0.54 to -0.33) | +0.03 (-0.09 to +0.17) | +0.32 (+0.22 to +0.43) | +0.053 (+0.004 to +0.104) | 29 |
| 2023 | 280 | 3.7 | 1.3 | -0.40 (-0.50 to -0.29) | +0.10 (-0.01 to +0.21) | +0.34 (+0.24 to +0.44) | +0.076 (+0.031 to +0.120) | 42 |
| 2024 | 269 | 3.5 | 1.2 | -0.40 (-0.49 to -0.30) | +0.02 (-0.09 to +0.14) | +0.30 (+0.18 to +0.41) | +0.038 (-0.011 to +0.090) | 32 |
| 2025 | 266 | 3.5 | 1.2 | -0.34 (-0.45 to -0.23) | +0.01 (-0.10 to +0.13) | +0.32 (+0.20 to +0.42) | +0.025 (-0.025 to +0.077) | 30 |
| 2026 | 261 | 3.5 | 1.3 | -0.47 (-0.57 to -0.37) | -0.14 (-0.26 to -0.01) | +0.32 (+0.22 to +0.42) | -0.020 (-0.069 to +0.030) | 28 |
| Mean | 1,594 | 3.4 | 1.2 | -0.40 (-0.46 to -0.33) | +0.02 (-0.06 to +0.09) | +0.33 (+0.26 to +0.39) | +0.037 (+0.006 to +0.067) | 181 |

SD and SE are runs per 600 PA, unshrunk. Correlations use the shrunk numbers. Same-season xwOBA leaves out plate appearances that ended on a chase put in play, as step 09 does. In the last row, hitter-seasons and flags are totals.

| First season | Pairs | Repeats | r with next xwOBA, alone | r with next xwOBA, xChase+ | Gain from adding |
|---|---:|---:|---:|---:|---:|
| 2021 | 181 | +0.69 (+0.61 to +0.76) | +0.09 (-0.08 to +0.26) | +0.22 (+0.07 to +0.38) | +0.058 (-0.008 to +0.126) |
| 2022 | 191 | +0.79 (+0.73 to +0.83) | +0.06 (-0.07 to +0.19) | +0.20 (+0.07 to +0.33) | +0.053 (-0.003 to +0.110) |
| 2023 | 192 | +0.78 (+0.73 to +0.83) | -0.02 (-0.18 to +0.15) | +0.23 (+0.09 to +0.37) | +0.019 (-0.044 to +0.083) |
| 2024 | 189 | +0.78 (+0.72 to +0.83) | +0.03 (-0.12 to +0.18) | +0.29 (+0.16 to +0.40) | +0.035 (-0.033 to +0.108) |
| 2025 | 188 | +0.72 (+0.64 to +0.80) | -0.11 (-0.27 to +0.06) | +0.13 (-0.00 to +0.27) | -0.049 (-0.131 to +0.035) |
| Mean | 941 | +0.75 (+0.71 to +0.79) | +0.01 (-0.10 to +0.12) | +0.22 (+0.13 to +0.31) | +0.023 (-0.021 to +0.070) |

Pairs are hitters qualified in both seasons, so these are survivors like every year-to-year test in the README (step 24).

### The 2026 reversal

The 2026 loss on its own is within noise (-0.020 (-0.069 to +0.030)). Set against the other seasons' mean it is -0.068 (-0.121 to -0.014), but 2026 was singled out for being the lowest of 6 seasons, which that interval does not allow for. If the true gain were the same every season, some season would still land as far from the others in 7% of resamples. So this is a warning sign, not proof that 2026 is different.
Strike choices alone went against xwOBA that season, at -0.14 (-0.26 to -0.01), the only season below zero; with xChase+ held fixed they went with nothing (+0.02 (-0.12 to +0.16) SD per SD).
2026 is also the first season on the ABS box, which is shorter, so which pitches count as strikes changed too. One season cannot say whether that is the reason, and the comparison was made after seeing the drop. The next season is the test.

## What it goes with

- Zone swing rate: r = +0.83 (+0.80 to +0.85). Most of the number is how often a hitter swings at strikes; the pricing adds which ones.
- Zone swing rate alone goes with same-season xwOBA at +0.00 (-0.08 to +0.09), strike choices at +0.02 (-0.06 to +0.09).
- The pricing is not what ties the number to offense. With xChase+ and zone swing rate both held fixed, one SD of strike choices goes with +0.01 (-0.09 to +0.12) SD of same-season xwOBA; with xChase+ and strike choices held fixed, zone swing rate goes with +0.21 (+0.09 to +0.33). What the pricing gives is runs that add to xChase+'s, not a better link with xwOBA than the plain rate.
- Chase rate: r = +0.54 (+0.48 to +0.59). Free swingers swing at strikes too.
- Holding xChase+ fixed, one SD of strike choices goes with +0.17 (+0.10 to +0.25) SD of same-season xwOBA.
- Holding xChase+ and this season's xwOBA fixed, it goes with -0.01 (-0.07 to +0.06) SD of next season's xwOBA. Once a hitter's current offense is known it adds nothing that can be told from zero, which is also what step 09 finds for xChase+.
- With every plate appearance in the xwOBA, chased balls in play included, the mean gain is +0.036 (+0.005 to +0.069) and 2026's -0.024 (-0.074 to +0.028).

### Do the runs come back?

One run per 600 PA is worth 2.0 points of xwOBA. Across hitters, with xChase+'s runs held fixed, a run of strike choices goes with +2.1 (+1.2 to +3.0) points. When a hitter's strike choices change from one season to the next, with both seasons' xChase+ runs and the first season's xwOBA and strike choices held fixed, each run gained comes with +1.5 (+0.8 to +2.2).
Both are clear of zero, and neither can be told apart from the full 2.0.
In 2026 alone the first is +0.1 (-1.2 to +1.6), and the second from 2025 to 2026 is +0.5 (-0.8 to +1.7). Neither can be told from zero, and both intervals stop short of 2.0.

These are associations. Swinging at strikes and hitting the ball hard can both come from the same hitter without one causing the other.

## Hitters who take too many strikes

`takes_too_many_strikes` is true when the shrunk number is -3 runs or worse, at least 1.5 posterior SDs below zero, and the hitter swung at fewer strikes than the league did at the same pitches. The thresholds were picked on 2021-2026, so those seasons describe the rule and do not test it. It marks 181 of 1,594 hitter-seasons (11%).
The posterior SD condition decided nothing in these seasons: every hitter at -3 or lower clears it. It is there for smaller samples, such as an unfinished season.
In 2026 it marks 28 of 261 hitters. 20 of them have at least one leak on their card (of 229 hitters who do), so a card can tell a hitter to take more pitches who already takes too many strikes. Step 17 puts a caution under the plan when it does.
The flag depends on the league's swing values being right: with every swing worth 0.02 runs less it marks 53 (see Known bias).

The flagged hitters are mostly good on xChase+: +15.1 (+11.7 to +18.5) points against the rest of their season.
The habit carries over: -6.0 runs in the flagged season and -4.3 (-5.0 to -3.6) in the next, both unshrunk, and 53% are flagged again against 6% of the others.
Their xwOBA is +1 points (-5 to +9) against the rest. So the flag does not pick out poor hitters. It is a caution about what to tell them, not a grade.

| 2026 hitter | xChase+ | Strikes swung at | League, same pitches | Strike choices (shrunk) ± 1 SD | Card leak |
|---|---:|---:|---:|---:|---|
| Oneil Cruz | 108 | 57.3% | 67.4% | -8.2 ± 1.8 | yes |
| Elly De La Cruz | 123 | 57.7% | 67.8% | -8.0 ± 1.4 | yes |
| James Wood | 122 | 56.8% | 66.2% | -6.9 ± 1.4 | yes |
| Taylor Ward | 154 | 54.1% | 67.0% | -6.9 ± 1.4 | no |
| Lars Nootbaar | 130 | 53.6% | 66.2% | -6.5 ± 1.8 | yes |
| Seiya Suzuki | 124 | 59.5% | 67.1% | -6.1 ± 1.4 | yes |
| Isaac Collins | 119 | 59.0% | 68.0% | -5.9 ± 1.4 | yes |
| Steven Kwan | 148 | 50.9% | 66.7% | -5.2 ± 1.1 | no |
| Trent Grisham | 133 | 58.8% | 67.3% | -5.1 ± 1.5 | no |
| Colton Cowser | 92 | 59.9% | 67.1% | -4.8 ± 1.6 | yes |
| Dylan Beavers | 113 | 60.1% | 67.6% | -4.7 ± 1.7 | yes |
| Garrett Mitchell | 119 | 66.2% | 67.8% | -4.4 ± 1.5 | no |
| Mike Yastrzemski | 113 | 59.2% | 68.5% | -4.3 ± 1.5 | yes |
| Nick Loftin | 113 | 56.9% | 64.8% | -4.2 ± 1.4 | yes |
| Lane Thomas | 127 | 62.5% | 67.4% | -4.0 ± 1.7 | yes |
| Adley Rutschman | 127 | 57.0% | 65.5% | -4.0 ± 1.4 | yes |
| Maikel García | 116 | 55.0% | 65.6% | -4.0 ± 1.5 | yes |
| J. P. Crawford | 135 | 56.2% | 66.6% | -3.8 ± 1.4 | yes |
| Víctor Caratini | 112 | 58.6% | 66.4% | -3.7 ± 1.4 | no |
| Ryan Jeffers | 127 | 56.3% | 65.6% | -3.7 ± 1.6 | no |
| Spencer Horwitz | 114 | 58.4% | 66.7% | -3.5 ± 1.4 | yes |
| Munetaka Murakami | 112 | 61.8% | 67.7% | -3.4 ± 1.4 | yes |
| Jakob Marsee | 129 | 59.4% | 66.2% | -3.4 ± 1.2 | yes |
| Evan Carter | 127 | 60.9% | 68.7% | -3.3 ± 1.5 | no |
| Taylor Walls | 115 | 61.6% | 66.5% | -3.3 ± 1.5 | yes |
| Nick Kurtz | 123 | 66.3% | 68.2% | -3.2 ± 1.6 | yes |
| Jake Bauers | 131 | 61.7% | 66.8% | -3.1 ± 1.3 | no |
| Jackson Holliday | 108 | 63.9% | 67.0% | -3.1 ± 1.6 | yes |

## What a strike is worth, by count

| Count | League swing rate | Swing minus take, runs | Share where taking is worth more |
|---|---:|---:|---:|
| 0-0 | 45% | +0.037 | 3% |
| 0-1 | 74% | +0.051 | 0% |
| 0-2 | 87% | +0.160 | 0% |
| 1-0 | 60% | +0.028 | 12% |
| 1-1 | 78% | +0.046 | 2% |
| 1-2 | 89% | +0.175 | 0% |
| 2-0 | 57% | +0.014 | 25% |
| 2-1 | 78% | +0.033 | 11% |
| 2-2 | 89% | +0.195 | 0% |
| 3-0 | 13% | -0.010 | 59% |
| 3-1 | 72% | +0.002 | 45% |
| 3-2 | 89% | +0.235 | 0% |

A strike let go with two strikes gives up 0.19 runs on average, against 0.036 before that.
On 3-0 taking is worth a little more on average (-0.010).
Cells where taking is worth more keep their sign: a take there earns runs and a swing gives them back, because the number asks what the decision was worth.

## Known bias

The league's swing values come from strikes hitters chose to swing at. The ones they let go were probably worse to hit, so a swing at them would probably have been worth less than the average says. That overstates what taking strikes costs, by an amount this data cannot give, because nobody swung at those pitches.
As a gauge, if every swing at a strike were worth 0.02 runs less than the league average says (the average gap is 0.076), the order of the hitters would mostly hold (r = 0.955, largest move 5.9 runs) but the flags would fall from 181 to 53, and from 28 to 9 in 2026. The size of the number leans on the swing values more than the order does.
The gain on offense leans on them too. With the same 0.02 off every swing, adding strike choices to xChase+'s runs changes the same-season correlation by +0.015 (-0.002 to +0.034) instead of +0.037, which could be nothing.

## How much the choices in the method matter

| Variant | r with the number as built | SD of the move | Largest move | Flags | Of the 181 kept | Flags in 2026 |
|---|---:|---:|---:|---:|---:|---:|
| cells need 25 swings and takes | 0.999 | 0.18 | 0.75 | 184 | 176 | 28 |
| cells need 100 swings and takes | 0.999 | 0.19 | 0.69 | 174 | 172 | 28 |
| cells need 200 swings and takes | 0.996 | 0.30 | 1.71 | 179 | 173 | 28 |
| no pitch group | 0.996 | 0.32 | 1.16 | 174 | 168 | 27 |
| cells also split at 0.2 ft from the edge | 0.991 | 0.45 | 1.71 | 162 | 154 | 26 |
| hitter left out of the league | 1.000 | 0.02 | 0.09 | 181 | 181 | 28 |
| cells where taking is worth more count zero | 0.999 | 0.12 | 0.52 | 186 | 181 | 28 |
| every swing worth 0.02 runs less | 0.955 | 1.32 | 5.88 | 53 | 53 | 9 |

Moves are runs per 600 PA, unshrunk; r is within season, averaged. Cell size (25 to 200) moves a hitter by an SD of 0.18 to 0.30, leaving out the pitch group 0.32, leaving the hitter out of the league 0.02, and splitting each cell by distance from the edge 0.45, against a median standard error of 1.2.
Counting the cells where taking is worth more as zero moves it by 0.12.

## How it is built

- 2,077,370 strikes. Every rule for what a swing produced is step 04's, and run on its 621,805 chases it gives back step 04's values.
- Balls in play are priced from xwOBA with a line fit on in-zone balls in play each season (slope 0.81 to 0.85; step 04's line on chases 0.82 to 0.87).
- A take is priced by its chance of being called a strike, from a model of depth inside each edge and the count, fit on the season's in-zone takes.
- League cells are season x count x zone cell (Savant's nine, mirrored for left-handed hitters) x pitch group. 64% of strikes sit in a cell split by pitch group; the rest are in a zone cell where some group has fewer than 50 swings or takes, so the groups are kept together.
- Shrunk within the season (DerSimonian-Laird, as step 04), by 13% to 16% for the median hitter, toward +1.0 to +1.5 runs. The target sits above the plain mean because hitters who take more strikes have larger standard errors and count for less.
- The standard error treats pitches as independent. Clustered by game it is 1.00 times as large for the median hitter. The league's own prices being estimates adds a further 0.13 runs, which is not in it.

Files: `strike_decisions_by_season.csv` (one row per qualified hitter-season; swing rates in percent) and `strike_decisions_summary.csv` (every number here with its interval).
