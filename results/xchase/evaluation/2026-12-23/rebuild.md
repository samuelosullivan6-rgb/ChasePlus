# The rebuild from the 2026-12-22 data pull

Every step in METHODS' run order was run again on this branch, on the
Statcast files pulled on 2026-12-22. `page_fixes.patch` is applied, and
the six season pages are built from one commit (the stamp in
`player_cards/build.js`). Nothing about the method changed: no step's
code moved a number. What moved is Savant's own data: it re-scored some
pitches after the season, mostly in 2026, a few in 2024-2025 and a
handful before that. The five method changes proposed in this folder's
[README](README.md) are still not made.

`rebuild_hitter_seasons.csv` has every qualified hitter-season before
(`main` at 67da46e) and after: xChase+, its rank and Chase+.

## The scores

| Season | Hitters | Median move | Largest | Moved 0.5 or more | Ranks that moved | Largest rank move |
|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 251 | 0.00 | 0.00 | 0 | 0 | 0 |
| 2022 | 267 | 0.00 | 0.00 | 0 | 0 | 0 |
| 2023 | 280 | 0.00 | 0.02 | 0 | 0 | 0 |
| 2024 | 269 | 0.01 | 1.11 | 5 | 25 | 8 |
| 2025 | 266 | 0.01 | 1.43 | 5 | 28 | 14 |
| 2026 | 261 | 0.03 | 1.71 | 8 | 106 | 9 |

The same hitters qualify in every season, and every season's top five is
the same, in the same order. Most of 2026's 106 rank moves are one or
two places among hitters a tenth of a point apart. Chase+ moved by up to
3.1 points (Dominic Canzone 2026, 95.5 to 92.4, from one re-scored play)
and 1.5 for David Hamilton 2026; no other hitter moved a full point.

The largest xChase+ moves:

| Season | Hitter | Before | After | Rank before | Rank after |
|---:|---|---:|---:|---:|---:|
| 2026 | Dominic Canzone | 107.9 | 106.2 | 108 | 117 |
| 2026 | David Hamilton | 95.1 | 93.4 | 185 | 191 |
| 2025 | Josh Lowe | 98.5 | 97.0 | 144 | 158 |
| 2024 | Andrew Benintendi | 125.6 | 124.5 | 26 | 27 |
| 2024 | Ryan O'Hearn | 107.4 | 106.4 | 97 | 102 |
| 2026 | Andrew Benintendi | 97.3 | 96.3 | 173 | 177 |
| 2025 | Andrew Benintendi | 106.6 | 105.7 | 113 | 115 |
| 2024 | Mickey Moniak | 54.6 | 53.7 | 269 | 269 |
| 2026 | Ryan O'Hearn | 96.0 | 95.2 | 179 | 182 |
| 2026 | Richie Palacios | 110.3 | 109.5 | 91 | 98 |

## The cards

| Season | Cards | Plans changed | only a number in them | what they advise | Top leak changed | Teams changed (the patch) |
|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 251 | 8 | 4 | 4 | 1 | 1 |
| 2022 | 267 | 13 | 8 | 5 | 0 | 5 |
| 2023 | 280 | 13 | 6 | 7 | 4 | 1 |
| 2024 | 269 | 16 | 12 | 4 | 0 | 6 |
| 2025 | 266 | 19 | 14 | 5 | 1 | 3 |
| 2026 | 261 | 65 | 57 | 8 | 1 | 3 |

"Only a number" is a plan whose text is the same with its numbers taken
out, such as a swing rate of 52% that is now 53%. In the others a leak
crossed one of the rules that decide what a card says: how many pitches
or runs a leak needs to be listed (`leak_rules.py`), which leak a plan
leads with, or the 4 inches a take rule needs. That happens even in
2021-2023, where Savant re-scored only a few pitches and no score moved,
because some leaks sat right at a rule's line (Brandon Belt's 2023
two-strike leak, 0.95 runs, is no longer listed). The 2026 cards whose
advice changed:

- **Mookie Betts**: the card had no line ("nothing stands out"); it now
  has one, two-strike breaking balls below the zone, 1.0 runs a season.
- **Max Muncy**: the same line added beside his first.
- **Munetaka Murakami**: his first line was the two-strike breaking ball
  below the zone. It is now fastballs above the zone when he is ahead. The
  card adds that the two-strike leak costs more, but the earlier-count
  lines go first because a take before two strikes costs no strikeouts.
- **Jeremy Peña**: the breaking ball below the zone at 0-1 or 1-1, chased
  typically 4.2 inches off the zone, is a take rule; it was a video item
  at under 4 inches.
- **Heriberto Hernandez**: from "nothing stands out" to a card about his
  contact (he misses on 59% of his chases, against 40%).
- **Pete Alonso, David Hamilton, Michael Massey**: one sentence each.
  Alonso's line now says he chases these pitches about as often as other
  hitters but more of them at 1-2 and 3-2 (2.2 runs a season); Hamilton's
  adds that his contact is the bigger cost; Massey's says his two-strike
  choices cost about 2 runs, paid for by what he hits.

Team lists: the patch reads a card's teams from regular-season games only.
That changes 19 hitter-seasons' lists, named in the [README](README.md),
and Moisés Ballesteros's 2026 card now leads with LAA, not CHC.

The 2027 targets on the 2026 cards come from the frozen
`leak_predictions_2026.csv` and are unchanged. On 20 cards the frozen
spots are not all among the card's leaks; those cards name the spots.

## The coach's notes

Five of the 95 claims in `scripts/coach_notes.py` no longer held, the
same five a scratch rebuild found on this pull earlier in the day. Each
is reworded to the rebuilt numbers and its check changed with it.

| Hitter | Before | After |
|---|---|---|
| Ernie Clement | puts 44% of his chased fastballs above the zone in play | 43% |
| Ernie Clement | weak contact (.173 xwOBA vs .283) | .177 (exactly .1765) vs .283 |
| Zach Neto | pitchers threw him far more (290 in any count, up from 184 in 2024) | 289 |
| Jeremy Peña | the plan's first line and the one clear take on his card | the plan's first line |
| Jeremy Peña | The two-strike breaking ball away (mostly sliders) and the breaking ball below the zone at 0-1 or 1-1, both mostly from right-handers, were typically under 4 inches off the zone: video items, not take rules. | The second line, the breaking ball below the zone at 0-1 or 1-1 (mostly from right-handers), is a take rule by a whisker: he chased those typically 4.2 inches off the zone, just past the 4 a take rule needs. The two-strike breaking ball away (mostly sliders from right-handers) was typically under 4 inches off the zone: a video item, not a take rule. |

The step 12 report's two sentences on Peña's card say the same now. The
rest of that report (`bottom10_2026_coaching_notes.md`) was written from
the October data and was not re-checked number by number; its figures
are a tenth or so off in places.

## The write-ups

README and METHODS were checked figure by figure against the rebuilt
files, and every figure the pull moved now reads the new value:

- **The leaderboards**: six xChase+ rows (2024 Moniak, 2025 Pagés, 2026
  Perdomo, Kwan, Torres and Moniak; README has the four 2026 ones) and
  seven rows of the 2026 matchup tables.
- **Step 16, does fixing a leak pay**: 754 season pairs and 1,196 halves
  (were 756 and 1,194); the season payoff is +1.5 ± 0.5 runs per 600 PA
  per 10 points cut (was +1.4; +1.7 weighted, was +1.6); hitters who
  chased more than predicted lost 3.2 ± 1.1 runs (was 3.0); and the
  smaller figures around them.
- **Step 24, survivorship**: 965 pairs at 100 PA (was 967), payoff +1.8
  (was +1.7), the wOBA version +0.6 to +1.2 across floors (was +0.5 to
  +1.1).
- **Step 33, against Savant's measures**: xChase+ repeats better than
  Chase+ by 0.042 (0.004 to 0.082; was 0.041, 0.004 to 0.081).
- **Steps 23, 26, 27 and 28**: the pitch-mix spread is −4.7 ± 1.6 (was
  −4.8); today's called-strike model is 0.1 to 0.4 points too high on
  chase-like takes in 2021-2025 (was 0.2 to 0.4); the random-effects
  target is 101.1-103.6 (was 101.2) and would lower hitters by 0.1 to 0.9
  points (was "to 1.0", a rounding slip before the pull too); the two-part
  number sits 0.03 runs low (was 0.04); the strike-decision caution marks
  9 hitters if every swing were worth 0.02 runs less (was 8).
- **The TrackMan round trip**, rerun on this pull: still 6.1 xChase+
  points (RMSE) from the MLB build, with the same top leak for 92% of
  hitters (was 93%). Its zone check now shows a 4.7-inch gap. On this
  pull 241 of 2026's regular-season pitches (102 hitters) carry a zone
  height other than the hitter's usual one; the earlier pull had none in
  any team's 60 games. In 2026 the zone is set from a hitter's height, so
  these are Savant's records; the pipeline takes each pitch's zone as
  Savant gives it. The round trip's text said the zones match to a few
  thousandths of an inch and now names the exception.
- **Step 26** (the called-strike check beside the pipeline, which its own
  notes say to rerun after step 04) was rerun; only the residual above
  moved in what METHODS quotes.
- One figure was wrong before the pull and is corrected: boards against
  lefties rest on 26-30% of plate appearances, not 27-30% (2023 is
  26.5%).

`noted_players/README.md` is rebuilt from the page: its evidence
paragraph reads 1.5 to 2.1 runs and 4.3 to 4.9 points (was 1.4 and 4.2).
This folder's review write-up keeps the numbers it was written on.

## What did not run, or could not be redrawn here

- **Step 29** stops, by design: `leak_challenger_2026.csv`, frozen on
  2026-12-21 from the earlier pull, no longer reproduces (33 hitters'
  2026 far-off chase rates moved), and a frozen prediction is not
  rewritten. Both frozen 2027 files are byte for byte as frozen
  (`ci_checks` frozen and challenger), and the 2027 rules are untouched.
  When 2027 is scored, the challenger is scored as frozen.
- **The main 2027 prediction has the same problem.** Step 19's check
  (run without `--overwrite`, which writes nothing) finds that
  `leak_predictions_2026.csv`, frozen on 2026-10-14, no longer reproduces
  on this pull: 19 frozen cells count different 2026 pitches, 10 count
  different chases, and the league rates behind 470 cells moved. Step 20
  checks the same thing before it scores, so as written it will refuse to
  score 2027 on a pull like this one. Nothing was changed: the file is
  byte for byte as frozen and the 2027 rules are untouched. What to do is
  a decision for before 2027 is scored; the simplest is to keep a copy of
  the raw 2026 data that the file was frozen from, if one exists.
- **Step 20** can't rescore its four retrospective files on this pull for
  the same reason (18, 16, 9 and 17 hitters' frozen cells in 2022-2025
  count different pitches or chases). It stops by design and writes
  nothing; the committed scores, which METHODS quotes, stand as scored on
  the earlier pull.
- **The charts** (steps 08, 10, 18 and the reliability charts) are set in
  Helvetica Neue, which is not on this machine. The committed charts are
  the earlier ones. Their numbers moved by at most a few hundredths, too
  little to see at their size.
- **The card images, the PDF cards and the noted report's pictures** are
  set in Avenir Next, also not here. The noted report's text
  (`noted_players/README.md`) is rebuilt with step 17's own function on
  the rebuilt page; its pictures and PDFs are the earlier ones. On a Mac:
  `python scripts/17_build_player_cards.py --season 2026` redraws them,
  and `python scripts/08_make_figures.py --expected-contact`,
  `python scripts/10_make_xchase_figures.py` and step 18 the charts.

## Viewing the pages before they go live

The branch is not published: GitHub Pages serves `main` only. To look at
it, from a clone:

```
git fetch origin rebuild-2026-12-23
git switch rebuild-2026-12-23
python -m http.server 8000
```

then open http://localhost:8000/results/xchase/player_cards/2026/index.html
(and http://localhost:8000/ for the home page). Merging the branch into
`main` puts it live within a few minutes.
