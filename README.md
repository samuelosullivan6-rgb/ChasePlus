# xChase+

**Chase rate, plus what a hitter's chases produced, in runs.** Every
qualified MLB hitter from 2021 to 2026, from Statcast's regular seasons.
100 is the league and higher is better.

- **[The roster and the decision cards](https://samuelosullivan6-rgb.github.io/ChasePlus/)**: every hitter, by team and season
- **[The findings in four charts](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/findings/index.html)**: a two-minute read
- **[METHODS.md](METHODS.md)**: how it works and how sure it is, with the full record in [METHODS_DETAIL.md](METHODS_DETAIL.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/xchase/what_it_adds/how_a_score_is_made_dark.svg">
  <img alt="Salvador Pérez, 2026: Choices of -23.0 runs and Contact of +7.2 add up to -15.8, pulled toward average to -12.0, an xChase+ of 72 plus or minus 9" src="results/xchase/what_it_adds/how_a_score_is_made.svg" width="700">
</picture>

The score has two halves, in runs per 600 plate appearances against the
league in the same count at the same distance off the zone.

- **Choices** is which pitches a hitter chased. It is chase rate in runs:
  chase rate alone explains 90 to 93% of it in every season.
- **Contact** is what the chases produced. It is a result, not a
  decision. Luis Arráez scores 130 in 2026 because his chases turned out
  well (+19.0). His choices cost 4.3 runs.

## What it adds to chase rate

Not much, and it is worth knowing how much
([step 34](results/xchase/what_it_adds/what_it_adds.md)).

| Question | Answer |
|---|---|
| Does pricing find a different skill? | No. With the same season's xwOBA, Choices correlates at 0.22 and chase rate at 0.25. |
| Is anything left after chase rate and misses per chase? | A little: about 8 points, the size of one season's error. It repeats from year to year at 0.26. Chase rate repeats at 0.85. |
| Does it forecast offense? | No. Once this season's xwOBA and chase rate are known, it adds nothing to next season's. |
| Is one season's rank reliable? | Only roughly. The middle hitter's 95% range covers 137 of 261 places. |

Use it to see in runs what a hitter's chases cost and whether the cost
came from the swings or from their results. To find out who chases,
chase rate is enough.

## Leaders and trailers, 2026

| Rank | Player | PA | Chase% | xChase+ ± 1 SD | Likely rank | Choices | Contact | Strikes |
|---:|---|---:|---:|---|---|---:|---:|---:|
| 1 | Taylor Ward | 606 | 15.0% | **154** ± 6 | 1-5 | +26.8 | -0.9 | -6.9* |
| 2 | Geraldo Perdomo | 681 | 20.6% | **149** ± 6 | 1-9 | +15.5 | +8.0 | -2.2 |
| 3 | Steven Kwan | 637 | 19.4% | **148** ± 6 | 1-10 | +17.4 | +5.2 | -5.2* |
| 4 | Gleyber Torres | 419 | 18.9% | **144** ± 8 | 1-21 | +21.7 | +0.7 | +0.1 |
| 5 | Miguel Vargas | 696 | 20.9% | **143** ± 7 | 2-22 | +15.3 | +6.2 | +1.9 |
| | ... | | | | | | | |
| 257 | Colson Montgomery | 633 | 32.7% | **68** ± 7 | 233-260 | -3.5 | -12.7 | -2.5 |
| 258 | Jarren Duran | 607 | 34.5% | **67** ± 7 | 234-260 | -6.7 | -10.1 | +2.1 |
| 259 | Andrés Giménez | 503 | 44.1% | **67** ± 7 | 233-260 | -14.6 | -2.5 | +5.8 |
| 260 | Ezequiel Tovar | 508 | 43.7% | **66** ± 8 | 232-261 | -18.1 | -0.9 | +9.1 |
| 261 | Mickey Moniak | 435 | 44.1% | **54** ± 8 | 254-261 | -18.4 | -7.2 | +3.5 |

**Strikes is not in the score.** xChase+ sees only pitches outside the
zone, so a hitter who takes everything does well on it. A star marks
hitters who also take too many strikes: eight of the top 20.

Compare scores within a season. A point was worth about 0.37 runs in 2021
to 2025 and 0.43 in 2026, when Statcast's zone changed, so the same score
means more runs in 2026.

## The cards

Each hitter has a card: where that hitter chases more than average, the
spots that cost the most (**leaks**), and where to start.

**What past seasons show is about chasing overall, not one exact spot.**
From one season to the next, a 10-point cut in a hitter's leaks went with
+1.5 ± 0.5 runs of offense. But hitters who cut their leaks usually
chased less everywhere. With overall chasing held level, the leaks were
worth +0.1 ± 0.6. Overall, chasing more is the clear part: 3 points more
well off the plate went with about 4 fewer runs of expected offense
(xwOBA) in all five versions. Chasing 3 points less went with +0.8
to +2.4 from one season to the next, and about +3 from a season's first
half to its second ([all five](results/xchase/what_it_adds/what_it_adds.md)).
The smallest of those are not clearly above zero, so the size of that gain
is not settled. By actual results (wOBA) both come out smaller: 2.4 to 3.7
fewer runs, and +0.1 to +2.3.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/xchase/what_it_adds/leaks_or_chasing_less_dark.svg">
  <img alt="Runs of offense for a 10-point cut in leaks: +1.5 ± 0.5 as measured and +0.1 ± 0.6 with overall chasing held level from one season to the next, +2.1 ± 0.4 and +0.5 ± 0.5 from the first half to the second" src="results/xchase/what_it_adds/leaks_or_chasing_less.svg" width="700">
</picture>

- **A leak can be noise.** A made-up hitter who chases exactly as often as
  the league still gets one 59 to 84% of the time (84% in 2026). So a card
  marks the leaks that could be chance or cost under a run: 295 of the
  544 listed in 2026.
  Only 7 to 9% of average hitters get one past that mark.
- **The plan names only leaks past that mark.** In 2026 that gives
  144 hitters a place to start. The other 85 cards with a leak say there
  is no clear one: on 71 of them every leak could be chance, and on 14 at
  least one is more than chance but cost under a run.
- **The number for next season is an expectation, not a goal.** Leaks
  shrink on their own. In past seasons 38 to 51% of hitters landed under
  their number with no plan at all.
- **It is always the far-off pitch.** A two-strike take of a borderline
  pitch is a called third strike.

[How to read a card](METHODS.md#the-decision-cards) ·
[the plans for 17 hitters, with an analyst's notes](results/xchase/noted_players/README.md)

## What others have done

Pricing swing decisions in runs is not new. Savant's swing/take run
values do it for every pitch. On the same hitters and the pitches farther
off the plate
([step 33](results/xchase/public_measures/public_measures.md)) the two correlate at 0.77 to 0.82, and xChase+
repeats a little better from year to year, 0.73 against 0.68 (95%
interval on the gap 0.004 to 0.082). Chase rate repeats at 0.85.

The others have not been run against xChase+ yet:

- [Ben Clemens, FanGraphs](https://blogs.fangraphs.com/who-makes-the-best-swing-decisions-in-baseball/)
  gives every swing and take in each part of the zone its league-average
  value, so it leaves out what a hitter's own swings produce.
- [SEAGER, Robert Orr, Baseball Prospectus](https://www.baseballprospectus.com/news/article/86572/the-crooked-inning-corey-seager-rangers/)
  prices swings and takes by count and location and asks whether a hitter
  takes bad pitches without also taking hittable ones.
- [Decision Value, Pitcher List](https://pitcherlist.com/plv-weekly-analyzing-swing-decisions-with-plv)
  grades decisions inside and outside the zone apart, and keeps contact
  as a separate grade.
- SwRV, Drew Haugen, combines the expected run values of swings and takes
  (as [Adam Salorio describes it](https://adamsalorio.substack.com/p/a-closer-look-at-swing-decision-metrics)
  in a comparison of these measures).
- [Yee and Deshpande (2023)](https://arxiv.org/abs/2305.05752) model called
  strikes, contact and expected runs pitch by pitch, with the uncertainty
  carried through.

They cover strikes as well as balls, and Clemens and Pitcher List keep
what the swing produced apart from the decision. xChase+ is narrower:
only chases, with their results counted in. What it offers is the two halves
side by side, the error on every score, and a card for each hitter.

## Limits

[METHODS.md](METHODS.md#limitations) has these with their numbers.

- **It sees only pitches outside the zone.**
- **It is too kind to the heaviest chasers**, by about 5.5 to 6 points in a
  full season, because every hitter is pulled toward the same average. A
  version that corrects for it (`xchase_plus_two_part`) has Pérez at 65,
  not 72, and Arráez at 121, not 130. The ± does not include this.
- **It is a season's result, not a talent estimate.** A
  [multi-season version](results/xchase/multiseason/multiseason_estimate.md)
  predicts next season's chase runs with about 9% less squared error.
- **The league comparison knows the count and the distance**, not the
  pitch type or the side of the zone. About 5 points separate hitters
  shown few and many breaking and offspeed pitches.
- **Every year-to-year test is on hitters who kept their jobs.**
- **Most choices were made with 2021 to 2026 in view.** The 2026 cards'
  predictions were frozen in October 2026 and will be scored on 2027 by
  a rule added that November, before any 2027 pitch. A pass would be weak support: chasing less
  everywhere would help the predictions pass too
  ([what the test can show](METHODS.md#the-2027-test)).

## Running it

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

[METHODS_DETAIL.md](METHODS_DETAIL.md#running-it) has the run order, what
each script does and the checks. `data/` is not committed; `results/` is.
Every plan on a card and every sentence on the findings page is checked
against its numbers when the page is built.

There is also a build for TrackMan files. It has run only on MLB games
rewritten in TrackMan's format, never on a real college file
([details](METHODS_DETAIL.md#trackman-files-the-college-path)).

## Use of AI

The idea and design of xChase+ are mine: ranking hitters by the run value
of their chases, mapping where each hitter chases, and breaking it down by
pitch type, handedness and count. Claude helped me build it, and its
reviews led to some later changes, like the error ranges.

The git log shows where Claude helped. 53 commits from October 3 to 22,
2026 name it as co-author. They cover the change to today's pricing
(xChase+ 1.1 and Chase+ 2.0), the matchup boards, the coaching profiles,
the leak backtest, the decision cards and their notes, the frozen 2027
predictions and their scorer, and the TrackMan path. Those commits first
added 22 of the 55 scripts in `scripts/`. The first ten steps, from the
download to the xChase+ comparison, were added from September 22 to 26,
before any of them. Commits after October 22 carry no such credit, so
the log does not say how much AI help they had. In December 2026 Claude
reviewed the project and rewrote much of the wording of the cards, the
findings page and this README.

The reviews in `results/xchase/evaluation/` that mention independent
reviewers mean AI agents, not people.

## License

Code is MIT (see `LICENSE`). Statcast data is the property of MLB
Advanced Media and is not covered by this license.
