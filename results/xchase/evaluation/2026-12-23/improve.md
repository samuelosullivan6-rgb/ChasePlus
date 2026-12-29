# The improvement pass, 2026-12-23

The branch `improve-2026-12-23` starts from `rebuild-2026-12-23` and holds
what a pass over the [review](README.md)'s "Left for later" list kept. It is
not published. Each change was checked by a reviewer (an AI agent, not a person) that had not made it,
and kept only once its findings were answered. No method changed, and no
score, rank, plan, target or table moved; the 2027 files were not touched.
The six season pages are built from one commit (the stamp in
`player_cards/build.js`).

## What changed

1. **The findings page's leak section** now leads with what holds in both
   periods: hitters who chased more in a leak than predicted hit worse,
   season to season (−3.2 ± 1.1 runs per 600 PA) and half to half
   (−3.1 ± 1.1). Cutting more went with better offense within a season
   (+3.5 ± 1.2) but not across seasons (0.0 ± 1.2), so over a season a
   card points mostly to runs not lost. The old headline leaned on the
   gain, which the season pairs show least. The wOBA caveat gives the
   group figures (only the half-to-half loss clears two standard errors
   by wOBA). Each of the section's sentences with a number has a check
   that stops the build if the number stops saying it, and a new test
   requires every check's words to be on the page.
2. **The card pages** (all six seasons rebuilt from one commit):
   - the search box, the team, order, season and problem-kind selects and
     the "more" button are outlined at 3.5:1 (light) and 3.4:1 (dark),
     from 1.8:1 and 2.0:1; WCAG 1.4.11 asks 3:1 for what shows a control
     is there;
   - the selected choice in a switch (pitcher hand, pitch type, metric) is
     outlined in the same color: its tint alone was 1.2:1;
   - the 3D view's toolbar icons take the text's muted color (1.7:1
     before), and the mesh checkbox's label is at least 24 px tall;
   - plotly.js loads with its sha384 hash from the npm package, so a
     changed file on the CDN is blocked and the page shows its fallback;
   - on the phone layout, where the 3D plot is 360 px tall, the camera
     steps back so no axis title is cut off (every width from 320 to 860,
     phones turned sideways and tablets included), and turning a phone or
     resizing a window redraws the view with the camera that fits; tick
     labels are 12 px, and on the narrowest phones there are fewer of them;
   - the target notes called the forecast's baseline a "simpler league
     rate", which did not say why its number differs from the leak list's.
     They now call it the target's own league rate, and the two notes
     that explain the gap say what each rate is: the target's is the
     league's rate for the same pitch group, count, side of the zone and
     distance band, over both batter sides and pitcher hands; the leak
     list's is the league's chase rate around each pitch's spot in its
     count, adjusted for batter side and pitcher hand, over all pitch
     types. About 300 lines a season changed. No number on any card
     moved (the card CSVs differ in `target_text` only, in those words).
3. **The step 12 coaching report** (`coaching/bottom10_2026_coaching_notes.md`)
   was written from the October pull. Its figures are brought to the
   current tables (about 120 numbers) and four claims reworded where the
   numbers changed what they say. A second check matched over 110 of the
   changed numbers to their sources and found Peña's 2024-25 breaking-ball
   runs stale, and four lines that were wrong before the re-pull (a
   0-strike league rate labelled 0-1, Pérez's "every count", Giménez's
   2025 choices, Moniak's early take without the card's small-sample
   note); all are fixed.

## Checked and left alone

- **The 3D fold scrolling only until its top shows**: after a click on a
  zone picture, the whole fold comes into view at 1280×900, 1280×720 and
  900×1000. Not reproduced.
- **Tap targets**: the pitcher-hand switch's labels are 43 px tall on a
  phone (the 13 px radios are hidden; the label is the target). The
  roster's and footer's short links pass under WCAG 2.5.8's spacing and
  inline exceptions.
- **The README's leak paragraph** already says most of the season effect
  is hitters who chased more.

## Limits

- The 3D view's vertical title is still clipped on windows under 320 px,
  below the width WCAG's reflow rule uses, and its "0" sits on the height
  axis's top tick at every width, as before.
- The card images, PDF cards and charts were not redrawn: the fonts they
  are drawn in are not installed here. The noted hitters' write-up, which
  step 17 writes only alongside them, was regenerated from the committed
  2026 page the way its test does, and differs only in the target words.
- Step 19's docstring still calls the target's baseline "simpler"; the
  frozen 2027 files and the code that writes them are untouched.

## Recommended, not made

- **A line on each card tying Choices and Contact to the score.** The two
  bars are the hitter's unshrunk runs; xChase+ is about 101 + 1.9 × their
  sum in 2026, after shrinkage (residual SD 1.0 points). A true line needs
  that shrinkage caveat, and the conversion differs by season.
- **One name for the project**: Chase Value, ChasePlus and xChase+ are all
  used.

## What needs a yes

1. **Put the rebuild live**: merge `rebuild-2026-12-23` into `main`, after
   looking at its pages ([rebuild.md](rebuild.md) lists what moved).
2. **Or this branch in its place**: `improve-2026-12-23` holds the rebuild
   and this pass, so merging it puts both live.
3. **The 2027 prediction file no longer reproduces** on the re-pulled data
   (19 frozen cells count different 2026 pitches and 10 different chases),
   so step 20 as written will refuse to score 2027 on a pull like this
   one. The file is unchanged. The simplest course is to keep a copy of
   the raw 2026 data it was frozen from, if one exists
   ([rebuild.md](rebuild.md)).
4. **The five method changes** in the [review](README.md#proposals-that-would-change-numbers-not-done),
   best taken together as a new version after 2027 is scored.
5. **One name for the project** and the line tying Choices and Contact to
   the score (above).
