# xChase+ beside the public measures

Written by `scripts/33_compare_public_measures.py`: every qualified
hitter-season 2021-2026 (1,594 in all),
joined to Baseball Savant's swing/take run values. A diagnostic: nothing
else reads it.

## Savant's swing/take run values

Savant prices every pitch a hitter swung at or took by what it produced,
and sums the runs by region. Its chase and waste regions are the nearest
to the pitches xChase+ prices (Statcast zones 11-14, which also take in
the outer part of Savant's shadow region), so the comparison uses chase
plus waste, per 600 PA. Savant's values are by what happened and are not
shrunk; xChase+ is shrunk, which does not change a correlation much
(within a season the shrunk and unshrunk scores rank hitters almost
alike).

- **They go together closely.** Within a season xChase+ correlates
  r = 0.77 to 0.82 with Savant's chase-and-waste runs per 600 PA,
  and Chase+ r = 0.76 to 0.80. Chase rate alone correlates
  r = -0.83 to -0.78 with Savant's number, so both are mostly
  chase rate. Against Savant's runs on every pitch, xChase+ correlates only
  r = 0.25 to 0.34: decisions outside the zone are a small part of a
  hitter's swing and take value.
- **xChase+ repeats a little better.** On the same hitters, qualified in
  two seasons in a row, xChase+ repeats at r = 0.73 averaged over
  5 pairs of seasons, Savant's chase-and-waste runs at
  0.68, Chase+ at 0.65 and chase rate at
  0.85. xChase+ is higher in 5 of 5 pairs; the average gap is
  +0.042 (95% interval +0.004 to +0.082, resampling hitters).
- **The gain is the xwOBA.** Chase+ has everything xChase+ has except
  that it prices a ball in play by what happened, as Savant does, and it
  repeats a little less than Savant's number. So comparing each decision
  with the league in the same count and distance, and pricing a take by
  its chance of a called strike, do not by themselves make the number
  repeat better. What they buy is a fairer comparison (a hitter thrown
  more pitches nowhere near the zone is not credited for taking pitches
  everyone takes) and the cards, which say where in the zone and count
  the runs go.

## Chase rate and O-Contact%

Chase rate alone explains 57-71% of xChase+'s variance within a
season (R²). With the hitter's misses per chase added (one minus
O-Contact%), the two explain 75-82%. So most of what pricing adds
beyond chase rate is how often a hitter misses when he chases; the rest is
which counts and distances he chases in and what his contact produced.

## By season

| Season | Hitters | r, xChase+ and Savant chase + waste | r, Chase+ and Savant chase + waste | r, chase rate and Savant chase + waste | R², xChase+ on chase rate | R², on chase rate and misses per chase |
|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 251 | 0.80 | 0.76 | -0.78 | 0.66 | 0.77 |
| 2022 | 267 | 0.82 | 0.78 | -0.81 | 0.64 | 0.78 |
| 2023 | 280 | 0.82 | 0.80 | -0.83 | 0.71 | 0.82 |
| 2024 | 269 | 0.77 | 0.77 | -0.80 | 0.57 | 0.75 |
| 2025 | 266 | 0.79 | 0.78 | -0.79 | 0.62 | 0.79 |
| 2026 | 261 | 0.79 | 0.77 | -0.80 | 0.61 | 0.77 |

## By pair of seasons

Year-to-year r on the hitters qualified in both seasons.

| First season | Hitters | xChase+ | Savant chase + waste | Chase+ | Chase rate |
|---:|---:|---:|---:|---:|---:|
| 2021 | 181 | 0.70 | 0.67 | 0.61 | 0.85 |
| 2022 | 191 | 0.76 | 0.68 | 0.65 | 0.84 |
| 2023 | 192 | 0.75 | 0.73 | 0.71 | 0.86 |
| 2024 | 189 | 0.72 | 0.71 | 0.68 | 0.84 |
| 2025 | 188 | 0.70 | 0.64 | 0.59 | 0.84 |
