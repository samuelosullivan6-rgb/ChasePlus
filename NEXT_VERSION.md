# What a next version would change

The December 2026 review found problems that wording and display cannot
fix. Each needs a change to the scores, the leak rule or the 2027 test,
so none of it is in the current numbers. Nothing here has been built or
tested. The order is by how much it would change what the stat can claim.

## Scoring

1. **Lead with Choices, and show Contact beside it.** The headline would
   be the decision only. It would then be close to chase rate, and say so,
   and Arráez would no longer read as a good decision-maker. The two-part
   score (`xchase_plus_two_part`) already shrinks the halves apart.
2. **Price each swing by what it was likely to produce.** Today every
   chase in the same count and distance costs the same. A model of whiff
   and contact quality by pitch type, speed, movement and exact spot
   would separate a chaseable pitch from a bad one. This is what could
   make Choices more than chase rate, and it is close to what Yee and
   Deshpande (2023) and SwRV already do, so it should be tested against
   them.
3. **Cover pitches in the zone too**, so a hitter cannot score well by
   never swinging.
4. **One scale across seasons**: a fixed number of runs per point.

The bar for any of these, set before running it: beat chase rate at
tracking the same season's xwOBA, or beat xwOBA and chase rate together
at predicting the next season's, on seasons the version was not built on.

## Leaks

1. **Put the noise test in the rule**, not only in the display: a leak
   would need two standard errors, and an average hitter would get one
   under 10% of the time.
2. **Ask for more pitches** than 12.
3. **Compare the rate and the runs with the same baseline.**
4. **Give next season's number as a range**, with the 80% interval the
   challenger (step 29) already carries.

These would change which leaks the cards list, so they would need a new
frozen file and a new date. The 2026 file stays as it is.

## The 2027 test

1. **Keep the files.** The test needs the 2026 raw and cleaned pitch
   files from before December 22, 2026.
   `python scripts/19_freeze_leak_predictions.py` checks whether the ones
   on disk still match, and changes nothing.
2. **If they are lost**, a second scorer could take the 2026 rates from
   the frozen file and count only the 2027 pitches. That is a different
   test. It would be written and dated before any 2027 pitch and reported
   beside the first, never in its place.
3. **Add the question the first test cannot answer**: does cutting a leak
   go with better offense once the overall chase rate is held fixed? In
   past seasons it did not (+0.1 ± 0.6 runs), so one more season is
   unlikely to settle it. It should be reported with its error and no
   pass mark.
4. **A real test of the cards needs hitters who use them** and similar
   hitters who don't.

## Comparisons still to run

SEAGER, Decision Value and SwRV on the same hitters and seasons. The
numbers are other people's, so this needs their published tables or their
permission.

## Pages

A season page still carries every card's numbers in one file. Splitting it
into one file per hitter would make the first load lighter.
