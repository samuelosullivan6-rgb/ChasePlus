# Noted hitters, 2026

The 17 hitters named in the two coaching reports:
the nine whose chase losses look easiest to fix
([actionable_hitters_2026.md](../coaching/actionable_hitters_2026.md)) and the
bottom 10 by xChase+
([bottom10_2026_coaching_notes.md](../coaching/bottom10_2026_coaching_notes.md)).
Their decision cards are on the interactive page with every other qualified hitter's,
`results/xchase/player_cards/2026/index.html` (hosted at
[samuelosullivan6-rgb.github.io/ChasePlus](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html),
with a switcher to every other season), and each hitter below links to that
hitter's own card there. The leak numbers in each plan are the ones on that card,
which lists the leaks and draws them on its pictures.
The analyst's notes were written for this project from the numbers. No club, coach or
player had a hand in them. Every chased pitch in these hitters'
leaks, with the date, the pitcher, the count, the pitch and how far off it was, is in
[`leak_pitches_2026.csv`](leak_pitches_2026.csv), for the video room. A leak
named for a pitcher hand ("mostly vs RHP": that hand threw most of its pitches and
carries most of its extra chases and their cost) counts the other hand's pitches too, as
its rates do; the `from_leak_hand` column marks which are which, so a reel can be cut
to the named hand.

Each card is drawn from the catcher's view, to scale, around the hitter's own
strike zone; nobody is mirrored, so a left-handed batter's inside is on the right.
It compares the hitter with the average hitter on pitches at the same spot
relative to their zone, in the same count and the same batter-side and
pitcher-hand matchup.
Red is where they swing more, blue where they take more, gray is about average,
and the background shows through where there are too few pitches to say. The
plan is written to the player, one pitch per
line, numbered in the order to work on them (a pitch chased well above the league's
rate before one chased at about it, and a take before two strikes first when it rests on
20 or more pitches, since it costs nothing in strikeouts), each tagged with its leak on
the list, which is ranked by runs; the order can put a smaller leak on the plan ahead of
a bigger one, and a line under the plan then names the bigger one and why it comes
later, as it does a count costing a run or more that no line covers. The
analyst's note underneath is for the staff, and names the leak the plan leads with. A
card says where a hitter chases, not why:
the same leak can be pitch recognition, timing or a two-strike approach, and the
drill is different for each, so the card says where to point the camera. For
what a normal card looks like, compare with
[the average right-handed hitter's card](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#average-right-handed-hitter).

**Does fixing a leak pay?** Past seasons speak to chasing overall, not to these exact spots. Hitters who cut their leak chasing 10 points more than their numbers predicted gained 1.5 to 2.1 runs per 600 PA (xwOBA). But they usually chased less everywhere, and with far-off chasing overall held level the leaks themselves brought no clear gain (step 34). From one season to the next most of the payoff was runs not lost: hitters who chased more than predicted lost 3.2 ± 1.1 runs, and those who cut more gained 0.0 ± 1.2. So the first promise to a hitter is fewer wasted counts, not a better slash line.
(Step 16; the method is in [METHODS.md](../../../METHODS.md#checking-the-advice).)

**What to expect next season.** Under each plan, how far above the league's chase rate, in points,
the hitter chased in all of his card's leaks together in 2026 (on the backtest's
scale, so it need not match any one leak's rates), and what the season-to-season line
predicts for 2027 if he changes nothing (step 19, frozen before the season).
Leaks are a hitter's worst-looking spots, so about half of the excess goes away by
itself. The number is an expectation, not a pass mark: 38 to 51% of hitters landed
under theirs in past seasons with no plan at all, and results land about 9 points
from it. A hitter whose prediction for next season is about at the league's rate gets
no number, and neither does one whose leaks are all video items. 2026 rates are measured against the ABS box set from the hitter's height, about 3 inches shorter than the zones before, so the trend's last point and this number are not on the same box as the earlier seasons.

**The count check.** Under each plan, how the hitter does once the count
reaches the counts his leaks are in: the xwOBA of every plate appearance
that got there, against the league's in the same counts (step 15). The
verdict uses an estimate shrunk for noise, so a small sample or a split that
doesn't repeat from year to year (being ahead in the count) can't swing it.
It is context, not a filter: step 16 found that hitters gained about as much
from fixing a leak whether they were hitting well in those counts or not.

## Easiest to improve

Their chases turn out about as well as an average hitter's or better, and the pattern repeats across seasons, so a take rule is most of the adjustment; where contact may be part of it, the analyst's note says so.

### Salvador Pérez

xChase+ 72 ± 9 (255 of 261, somewhere from 207 to 260). Far-off chases above the league's rate cost 16.9 runs per 600 PA at league prices. Choices −23.0, contact +7.2.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#salvador_perez) (it prints from the browser)

**Where to start**

1. At 0-1 or 1-1, let breaking balls below the zone go. You swung at 74% of them; hitters on average swing at 42%. The ones you swung at were typically 4 inches off the zone. (leak ③)
2. With two strikes, let breaking balls below the zone go. You swung at 78% of them; hitters on average swing at 49%. The ones you swung at were typically 5 inches off the zone. (leak ①)
- Leak 2 (two strikes, mostly vs RHP, breaking balls away) costs more than line 1, but a take before two strikes costs you no strikeouts, so line 1 goes first. Your choices also cost about 3 runs a season on the first pitch and 7 when you're ahead in the count, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .226 xwOBA once there, league .234; allowing for noise, about average (.231). 0-1 or 1-1: .278 xwOBA once there, league .276; allowing for noise, about average (.280).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 24 points above the league's chase rate in 2026 (30 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 13 points above it in 2027, give or take 9. Landing under 13 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** At 0-1 or 1-1, breaking balls below the zone: the plan's first line, where the take costs nothing in strikeouts. Volume, not contact: these chases turn out better than the league's, which softens every leak but erases none.

### Michael Harris

xChase+ 78 ± 8 (249 of 261, somewhere from 184 to 259). Far-off chases above the league's rate cost 16.8 runs per 600 PA at league prices. Choices −21.7, contact +9.2.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#michael_harris) (it prints from the browser)

**Where to start**

1. With two strikes, let breaking balls below the zone go. You swung at 81% of them; hitters on average swing at 48%. The ones you swung at were typically 8 inches off the zone. (leak ①)
2. With two strikes, mostly against right-handers, let changeups and splitters below the zone go. You swung at 62% of them; hitters on average swing at 41%. The ones you swung at were typically 6 inches off the zone. (leak ②)
- Your choices also cost about 1 run a season on the first pitch, 4 when you're ahead in the count and 5 at 0-1 or 1-1, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .254 xwOBA once there, league .234; allowing for noise, hitting well (.252).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 25 points above the league's chase rate in 2026 (29 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 14 points above it in 2027, give or take 9. Landing under 14 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, breaking balls below the zone: the plan's first line. The breaking balls, changeups and splitters below the zone that right-handers throw him with two strikes are about half of what his chases cost him, net of contact; the changeups and splitters among them are the plan's second line. His contact is among the best two of the nine hitters noted as easiest to improve.

### Ernie Clement

xChase+ 73 ± 8 (254 of 261, somewhere from 211 to 259). Far-off chases above the league's rate cost 13.8 runs per 600 PA at league prices. Choices −17.2, contact +3.0.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#ernie_clement) (it prints from the browser)

**Where to start**

1. On the first pitch, let fastballs above the zone go. You swung at 41% of them; hitters on average swing at 16%. The ones you swung at were typically 5 inches off the zone. (leak ③)
2. With two strikes, let fastballs above the zone go. You swung at 82% of them; hitters on average swing at 42%. The ones you swung at were typically 7 inches off the zone. (leak ①)
- Your chase choices cost 17 runs a season, across every count; the two pitches above are two of the pieces, the ones to work on first.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .213 xwOBA once there, league .234; allowing for noise, struggling (.211). First pitch: .258 xwOBA once there, league .315; allowing for noise, struggling (.275).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 25 points above the league's chase rate in 2026 (32 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 14 points above it in 2027, give or take 9. Landing under 14 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** On the first pitch, fastballs above the zone: the plan's first line. Before two strikes he puts 43% of his chased fastballs above the zone in play (league 18%), so it never looks like a mistake, but it is weak contact (.177 xwOBA vs .283) that gives away a hitter's count.

### Angel Martínez

xChase+ 87 ± 10 (223 of 261, somewhere from 122 to 255). Far-off chases above the league's rate cost 12.6 runs per 600 PA at league prices. Choices −17.6, contact +8.9.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#angel_martinez) (it prints from the browser)

**Where to start**

1. With two strikes, let breaking balls below the zone go. You swung at 78% of them; hitters on average swing at 50%. The ones you swung at were typically 6 inches off the zone. (leak ①)
2. With two strikes, let changeups and splitters below the zone go. You swung at 70% of them; hitters on average swing at 44%. The ones you swung at were typically 8 inches off the zone. (leak ②)
- Your choices also cost about 1 run a season on the first pitch, 2 when you're ahead in the count and 4 at 0-1 or 1-1, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .211 xwOBA once there, league .234; allowing for noise, struggling (.223).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 28 points above the league's chase rate in 2026 (31 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 16 points above it in 2027, give or take 9. Landing under 16 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, breaking balls below the zone, then changeups and splitters below the zone: the plan's two lines. More of what they cost him comes from right-handers than from left-handers, and the contact is there on the swings that stay.

### Ceddanne Rafaela

xChase+ 86 ± 8 (224 of 261, somewhere from 146 to 253). Far-off chases above the league's rate cost 12.3 runs per 600 PA at league prices. Choices −16.6, contact +8.6.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#ceddanne_rafaela) (it prints from the browser)

**Where to start**

1. With two strikes, let fastballs above the zone go. You swung at 67% of them; hitters on average swing at 43%. The ones you swung at were typically 5 inches off the zone. (leak ①)
2. At 0-1 or 1-1, let fastballs above the zone go. You swung at 64% of them; hitters on average swing at 35%. The ones you swung at were typically 5 inches off the zone. (leak ③)
- Your choices also cost about 2 runs a season on the first pitch and 2 when you're ahead in the count, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .212 xwOBA once there, league .234; allowing for noise, struggling (.220). 0-1 or 1-1: .247 xwOBA once there, league .276; allowing for noise, struggling (.257).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 17 points above the league's chase rate in 2026 (21 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 8 points above it in 2027, give or take 9. Landing under 8 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, fastballs above the zone: the plan's first line. His early-count chasing came down in 2025 (35% to 28% of far-off pitches) and held at 27% in 2026, still well above the league's 17%; it costs about 4 runs per 600 PA, and it is next.

### José Caballero

xChase+ 79 ± 8 (243 of 261, somewhere from 182 to 258). Far-off chases above the league's rate cost 11.7 runs per 600 PA at league prices. Choices −13.4, contact +1.6.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#jose_caballero) (it prints from the browser)

**Where to start**

1. With two strikes, let fastballs above the zone go. You swung at 81% of them; hitters on average swing at 51%. The ones you swung at were typically 6 inches off the zone. (leak ①)
2. With two strikes, let breaking balls below the zone go. You swung at 77% of them; hitters on average swing at 51%. The ones you swung at were typically 5 inches off the zone. (leak ②)
- Your choices also cost about 1 run a season when you're ahead in the count, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .195 xwOBA once there, league .234; allowing for noise, struggling (.211).

**What to expect in 2027.** Frozen on 2026-10-14 for spots the re-ranked leaks above no longer all cover (two strikes, fastballs above the zone; two strikes, breaking balls below the zone; ahead in the count, fastballs above the zone): you chased 24 points above the league's chase rate there in 2026. Those spots get better on their own, so with no change you'd be about 14 points above it in 2027, give or take 9. Landing under 14 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, fastballs above the zone: the plan's first line, then breaking balls below the zone. He has chased more of the far-off (4+ inch) fastballs above the zone with two strikes every year (55%, 65%, 77% since 2024; 81% in 2026 counting the near ones, as the leak list does), even in 2025, when his xChase+ was 109.

### Hunter Goodman

xChase+ 78 ± 9 (248 of 261, somewhere from 173 to 259). Far-off chases above the league's rate cost 10.0 runs per 600 PA at league prices. Choices −14.7, contact +1.1.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#hunter_goodman) (it prints from the browser)

**Where to start**

1. When you're ahead in the count, let breaking balls below the zone go. You swung at 63% of them; hitters on average swing at 28%. The ones you swung at were typically 8 inches off the zone. (leak ③)
2. With two strikes, let breaking balls below the zone go. You swung at 66% of them; hitters on average swing at 46%. The ones you swung at were typically 6 inches off the zone. (leak ①)
- Your choices also cost about 3 runs a season on the first pitch and 3 at 0-1 or 1-1, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .226 xwOBA once there, league .234; allowing for noise, about average (.231). Ahead in the count: .410 xwOBA once there, league .358; allowing for noise, hitting well (.370).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 11 points above the league's chase rate in 2026 (19 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 4 points above it in 2027, give or take 9. Landing under 4 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** When he is ahead in the count, breaking balls below the zone: the plan's first line, and the free part, since the take costs nothing in strikeouts. Across every count before two strikes, not only ahead, he chases them 48% of the time against 30% on the same pitches, about 5 runs per 600 PA net of contact. Fastballs above the zone before two strikes look worse than they are: his contact nearly pays for them. The two-strike breaking ball, the plan's second line, may be contact as much as choice.

### Ozzie Albies

xChase+ 82 ± 7 (239 of 261, somewhere from 175 to 255). Far-off chases above the league's rate cost 8.5 runs per 600 PA at league prices. Choices −13.2, contact +3.6.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#ozzie_albies) (it prints from the browser)

**Where to start**

1. With two strikes, let changeups and splitters below the zone go. You swung at 76% of them; hitters on average swing at 46%. The ones you swung at were typically 7 inches off the zone. (leak ①)
2. At 0-1 or 1-1, let changeups and splitters below the zone go. You swung at 70% of them; hitters on average swing at 35%. The ones you swung at were typically 7 inches off the zone. (leak ③)
- Leak 2 (two strikes, breaking balls below the zone) costs more than line 2, but a take before two strikes costs you no strikeouts, so line 2 goes first. Your choices also cost about 1 run a season on the first pitch and 3 when you're ahead in the count, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .224 xwOBA once there, league .234; allowing for noise, about average (.224). 0-1 or 1-1: .262 xwOBA once there, league .276; allowing for noise, struggling (.258).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 25 points above the league's chase rate in 2026 (29 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 14 points above it in 2027, give or take 9. Landing under 14 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, changeups and splitters below the zone: the plan's first line and his biggest leak. He chases them in every count and from both hands, and at 0-1 or 1-1 they are the plan's second line. Against left-handers he chases far-off pitches more (35% vs 18%, the vs LHP table's All counts).

### Luis García

xChase+ 85 ± 9 (226 of 261, somewhere from 133 to 255). Far-off chases above the league's rate cost 8.4 runs per 600 PA at league prices. Choices −14.7, contact +5.5.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#luis_garcia) (it prints from the browser)

**Where to start**

1. When you're ahead in the count, let fastballs above the zone go. You swung at 79% of them; hitters on average swing at 21%. The ones you swung at were typically 5 inches off the zone. Only 14 of these pitches so far, a small sample: go over them on video with your coaches before you make it a rule. (leak ①)
2. When you're ahead, mostly against right-handers, let breaking balls below the zone go. You swung at 43% of them; hitters on average swing at 33%. The ones you swung at were typically 5 inches off the zone. (leak ③, could be noise)
- Your chase choices cost 15 runs a season, across every count; the two pitches above are two of the pieces, the ones to work on first.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Ahead in the count: .369 xwOBA once there, league .358; allowing for noise, hitting well (.377). Two strikes: .285 xwOBA once there, league .234; allowing for noise, hitting well (.269).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 14 points above the league's chase rate in 2026 (20 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 6 points above it in 2027, give or take 9. Landing under 6 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** When he is ahead in the count, fastballs above the zone: the plan's first line, on 14 pitches so far. Three-ball counts sit inside it and in the 3-2 part of 'Two strikes', and with three balls his choices cost about 5 runs per 600 PA; the card cannot show those counts on their own yet, so swinging only at strikes there is the staff's rule to add, not the card's. With two strikes he chases nine fastballs above the zone in ten, but his contact there pays for it, so don't coach that one.

## Biggest losses

The rest of the bottom 10 by xChase+. Larger losses, but spread wider, and for two of them the problem is contact as much as choice.

### Mickey Moniak

xChase+ 54 ± 8 (261 of 261, somewhere from 254 to 261). Far-off chases above the league's rate cost 13.5 runs per 600 PA at league prices. Choices −18.4, contact −7.2.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#mickey_moniak) (it prints from the browser)

**Where to start**

1. When you're ahead against right-handers, let changeups and splitters below the zone go. You swung at 61% of them; hitters on average swing at 30%. The ones you swung at were typically 5 inches off the zone. Only 18 of these pitches so far, a small sample: go over them on video with your coaches before you make it a rule. (leak ③)
2. With two strikes, mostly against right-handers, let breaking balls below the zone go. You swung at 71% of them; hitters on average swing at 43%. The ones you swung at were typically 8 inches off the zone. (leak ①)
- Leak 2 (two strikes, fastballs above the zone) costs more than line 1 and comes next, after the line the analyst's note starts with.
- Your chase choices cost 18 runs a season, across every count; the two pitches above are two of the pieces, the ones to work on first.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .216 xwOBA once there, league .234; allowing for noise, struggling (.223). Ahead in the count: .368 xwOBA once there, league .358; allowing for noise, struggling (.341).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 22 points above the league's chase rate in 2026 (27 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 12 points above it in 2027, give or take 9. Landing under 12 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** When he is ahead against right-handers, changeups and splitters below the zone: the plan's first line, a take that costs nothing in strikeouts, on 18 pitches so far. The second line, breaking balls below the zone with two strikes, mostly against right-handers, is the bigger leak; fix the early one first.

### Ezequiel Tovar

xChase+ 66 ± 8 (260 of 261, somewhere from 232 to 261). Far-off chases above the league's rate cost 12.0 runs per 600 PA at league prices. Choices −18.1, contact −0.9.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#ezequiel_tovar) (it prints from the browser)

**Where to start**

1. With two strikes, let breaking balls below the zone go. You swung at 87% of them; hitters on average swing at 50%. The ones you swung at were typically 6 inches off the zone. (leak ①)
2. With two strikes, let changeups and splitters below the zone go. You swung at 86% of them; hitters on average swing at 53%. The ones you swung at were typically 5 inches off the zone. (leak ②)
- Your choices also cost about 3 runs a season on the first pitch, 2 when you're ahead in the count and 4 at 0-1 or 1-1, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .188 xwOBA once there, league .234; allowing for noise, struggling (.205).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 26 points above the league's chase rate in 2026 (30 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 15 points above it in 2027, give or take 9. Landing under 15 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, breaking balls below the zone: the plan's first line, and he chases them above the league in every count, so after the plan's two lines the earlier counts are next. With two strikes, changeups and splitters below the zone are the plan's second line. The fastball decisions are fine.

### Zach Neto

xChase+ 70 ± 8 (256 of 261, somewhere from 222 to 260). Far-off chases above the league's rate cost 10.5 runs per 600 PA at league prices. Choices −13.1, contact −3.0.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#zach_neto) (it prints from the browser)

**Where to start**

1. With two strikes, let breaking balls below the zone go. You swung at 69% of them; hitters on average swing at 47%. The ones you swung at were typically 7 inches off the zone. (leak ①)
2. With two strikes, mostly against right-handers, let breaking balls down and away go. You swung at 43% of them; hitters on average swing at 23%. The ones you swung at were typically 9 inches off the zone. (leak ②)
- Your choices also cost about 3 runs a season on the first pitch, 2 when you're ahead in the count and 2 at 0-1 or 1-1, spread over many pitches rather than one take.
- Keep swinging at strikes; your fastball decisions are a strength. The changes to start with are the pitches above.

**Count check.** Two strikes: .214 xwOBA once there, league .234; allowing for noise, struggling (.221).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 16 points above the league's chase rate in 2026 (20 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 7 points above it in 2027, give or take 9. Landing under 7 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, breaking balls below the zone: the plan's first line, from either hand. The sliders among them from right-handers are the steady part: he chased those well above league in 2024 and 2025 too, and in 2026 pitchers threw him far more (289 in any count, up from 184 in 2024). The fastball decisions are a strength.

### Andrés Giménez

xChase+ 67 ± 7 (259 of 261, somewhere from 233 to 260). Far-off chases above the league's rate cost 9.9 runs per 600 PA at league prices. Choices −14.6, contact −2.5.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#andres_gimenez) (it prints from the browser)

**Where to start**

1. With two strikes, mostly against right-handers, let fastballs above the zone go. You swung at 77% of them; hitters on average swing at 51%. The ones you swung at were typically 6 inches off the zone. (leak ②)
2. With two strikes, mostly against right-handers, let breaking balls below the zone go. You swung at 65% of them; hitters on average swing at 49%. The ones you swung at were typically 5 inches off the zone. (leak ①)
- Your choices also cost about 2 runs a season when you're ahead in the count and 4 at 0-1 or 1-1, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .223 xwOBA once there, league .234; allowing for noise, about average (.227).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 16 points above the league's chase rate in 2026 (19 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 8 points above it in 2027, give or take 9. Landing under 8 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, mostly against right-handers, fastballs above the zone, then breaking balls below the zone: the plan's two lines, the cheap rules while the staff looks into the rest. Not new: xChase+ 69 and 74 in 2022-23, then 95 and 105, and back to 67, so find out what made 2024-25 work before any mechanical change. His biggest net loss by count is at 0-1 and 1-1, where none of his three biggest leaks sits, which is why the plan starts with two strikes.

### Jeremy Peña

xChase+ 76 ± 9 (252 of 261, somewhere from 181 to 260). Far-off chases above the league's rate cost 8.8 runs per 600 PA at league prices. Choices −12.6, contact −1.8.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#jeremy_pena) (it prints from the browser)

**Where to start**

1. With two strikes, let fastballs above the zone go. You swung at 78% of them; hitters on average swing at 53%. The ones you swung at were typically 5 inches off the zone. (leak ①)
2. At 0-1 or 1-1, mostly against right-handers, let breaking balls below the zone go. You swung at 85% of them; hitters on average swing at 41%. The ones you swung at were typically 4 inches off the zone. In this count your chases pay for themselves overall (contact +3.2 against choices −2.2 in the count table); this pitch is where they don't: it costs about 1 run, and what you hit on these chases loses a little more. (leak ③)
- Leak 2 (two strikes, mostly vs RHP, breaking balls away) costs more than line 2, but the ones you swung at were typically under 4 inches off the zone: one to go over on video with your coaches. Your choices also cost about 3 runs a season on the first pitch and 3 when you're ahead in the count, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .237 xwOBA once there, league .234; allowing for noise, about average (.240). 0-1 or 1-1: .288 xwOBA once there, league .276; allowing for noise, hitting well (.287).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 30 points above the league's chase rate in 2026 (33 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 18 points above it in 2027, give or take 9. Landing under 18 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, fastballs above the zone: the plan's first line. His contact pays for most of his chases on fastballs above the zone, so keep him swinging at strikes at the top of it. The second line, the breaking ball below the zone at 0-1 or 1-1 (mostly from right-handers), is a take rule by a whisker: he chased those typically 4.2 inches off the zone, just past the 4 a take rule needs. The two-strike breaking ball away (mostly sliders from right-handers) was typically under 4 inches off the zone: a video item, not a take rule.

### Oswald Peraza

xChase+ 75 ± 9 (253 of 261, somewhere from 189 to 260). Far-off chases above the league's rate cost 7.6 runs per 600 PA at league prices. Choices −13.6, contact −1.5.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#oswald_peraza) (it prints from the browser)

**Where to start**

1. With two strikes, let breaking balls below the zone go. You swung at 69% of them; hitters on average swing at 43%. The ones you swung at were typically 6 inches off the zone. (leak ①)
2. With two strikes, mostly against right-handers, let breaking balls down and away go. You swung at 45% of them; hitters on average swing at 22%. The ones you swung at were typically 12 inches off the zone. (leak ②)
- Your choices also cost about 6 runs a season when you're ahead in the count, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .175 xwOBA once there, league .234; allowing for noise, struggling (.201).

**What to expect in 2027.** Leaks 1 to 3 together: you chased 15 points above the league's chase rate in 2026 (19 on the leak rows of the card linked above; the target is scored on its own league rate). Those spots get better on their own, so with no change you'd be about 7 points above it in 2027, give or take 9. Landing under 7 is not proof of a fix: 38 to 51% of hitters did in past seasons with no plan. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, breaking balls below the zone: the plan's first line and his biggest leak. The second line is breaking balls down and away, mostly from right-handers. Three-ball counts are a separate piece the card cannot show on its own yet (62% chase against about 40%, about 5 runs per 600 PA net of contact, from 45 pitches; they sit inside 'Ahead in the count' and the 3-2 part of 'Two strikes'): swinging only at strikes there is the staff's rule to add, not the card's. Fewest plate appearances of the 17, so flag the sample on anything beyond these.

### Jarren Duran

xChase+ 67 ± 7 (258 of 261, somewhere from 234 to 260). Far-off chases above the league's rate cost 4.6 runs per 600 PA at league prices. Choices −6.7, contact −10.1.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#jarren_duran) (it prints from the browser)

**Where to start**

1. With two strikes, mostly against right-handers, let breaking balls below the zone go. You swung at 52% of them; hitters on average swing at 41%. The ones you swung at were typically 8 inches off the zone. You miss on 60% of your chases, against 47% for other hitters on the same pitches: contact is your bigger cost, so this one is a take even when you could reach it. (leak ①, could be noise)
2. With two strikes, mostly against right-handers, let fastballs above the zone go. You swung at 53% of them; hitters on average swing at 47%. The ones you swung at were typically 4 inches off the zone. (leak ②, could be noise)
- Your choices also cost about 3 runs a season when you're ahead in the count, where leak 3 is next after these, and about 2 at 0-1 or 1-1, spread over many pitches rather than one take.
- Keep swinging at strikes. The changes to start with are the pitches above.

**Count check.** Two strikes: .204 xwOBA once there, league .234; allowing for noise, struggling (.215). Ahead in the count: .360 xwOBA once there, league .358; allowing for noise, about average (.353).

**What to expect in 2027.** Nothing to expect above the league in 2027: leaks 1 to 3 together were 11 points above the league's chase rate in 2026 (7 on the target's own league rate), and with no change should be about at it in 2027. The number to move is contact on chases. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** With two strikes, mostly against right-handers, breaking balls below the zone: the plan's first line, a take even when he could reach it, since six chases in ten are misses. A contact problem, so his two-strike take line should be stricter than league norms.

### Colson Montgomery

xChase+ 68 ± 7 (257 of 261, somewhere from 233 to 260). Far-off chases above the league's rate cost 3.1 runs per 600 PA at league prices. Choices −3.5, contact −12.7.

[Card on the site](https://samuelosullivan6-rgb.github.io/ChasePlus/results/xchase/player_cards/2026/index.html#colson_montgomery) (it prints from the browser)

**Where to start**

1. When you're ahead, mostly against right-handers, let breaking balls below the zone go. You swung at 57% of them; hitters on average swing at 25%. The ones you swung at were typically 9 inches off the zone. You miss on 68% of your chases, against 45% for other hitters on the same pitches: contact is your bigger cost, so this one is a take even when you could reach it. (leak ②)
2. With two strikes, mostly against right-handers, let breaking balls below the zone go. You swung at these about as often as other hitters do, but more of yours came at 0-2 and 3-2, and over a season they cost you 1.9 runs. The ones you swung at were typically 4 inches off the zone. In this count your choices are a plus overall (+1.6 runs in the count table); this pitch is where they give some back. (leak ①, could be noise)
- Your choices also cost about 2 runs a season on the first pitch and 1 at 0-1 or 1-1, spread over many pitches rather than one take.
- Keep swinging at strikes; your fastball decisions are a strength. The changes to start with are the pitches above.

**Count check.** Two strikes: .191 xwOBA once there, league .234; allowing for noise, struggling (.205). Ahead in the count: .304 xwOBA once there, league .358; allowing for noise, struggling (.340).

**What to expect in 2027.** Nothing to expect above the league in 2027: leaks 1 and 2 together were 10 points above the league's chase rate in 2026 (4 on the target's own league rate), and with no change should be about at it in 2027. The number to move is contact on chases. These rates are measured against the ABS box set from your height, not the zone of the seasons before.

**Analyst's note, for the staff.** When he is ahead, mostly against right-handers, breaking balls below the zone: the plan's first take. A contact problem: two chases in three are misses, so a chase is close to a sure strike. With two strikes, the same pitch, mostly from right-handers, is the plan's second line.
