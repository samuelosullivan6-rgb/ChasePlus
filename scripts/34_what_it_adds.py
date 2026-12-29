"""
Step 34: what xChase+ adds to chase rate, and how sure a card can be.

A diagnostic: it reads committed files only (no pitch data), changes no
score, and the frozen 2027 predictions and their rule are not touched.
Every number the README, the findings page and the cards quote about
their own limits comes from here.

It answers six questions a skeptical reader asks.

  1. How much of the decision half (Choices) is chase rate?
  2. Does Choices track offense better than chase rate does?
  3. What is left of the score after chase rate and misses per chase,
     and does it repeat from one season to the next?
  4. Does cutting chases in a card's leaks pay, or does chasing less
     pay? Step 16's regression, run again with the change in the
     hitter's far-off chase rate held fixed.
  5. What does a made-up hitter who chases at exactly the league's rate
     get from the leak finder and from the outlines on the pictures?
  6. How often does a hitter land under his card's number for next
     season with nobody doing anything, how far do results land from it,
     and how wide is the range of ranks a score is good for?

Inputs:  results/xchase/chase_cost_leaderboard_by_season.csv   (step 04)
         results/xchase/player_cards/<season>/index.html and pitches.bin (step 17)
         results/xchase/coaching/leak_backtest_pairs.csv       (step 16)
         results/xchase/coaching/leak_scores_<season>.csv      (step 20)
         results/xchase/coaching/take_advice_backtest.csv      (step 14)
Outputs: results/xchase/what_it_adds/what_it_adds.csv  question, measure, season, value, se, n
         results/xchase/what_it_adds/what_it_adds.md   the answers in plain words
         results/xchase/what_it_adds/how_a_score_is_made.svg, leaks_or_chasing_less.svg
             two small drawings for the README and METHODS (and _dark)

The outline simulation runs the pages' own JavaScript, so it needs node.
"""

import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

import plan_checks

PROJECT_DIR = Path(__file__).resolve().parents[1]
XCHASE = PROJECT_DIR / "results" / "xchase"
CARDS = XCHASE / "player_cards"
OUT = XCHASE / "what_it_adds"
SEED = 34
BOOTSTRAP = 4000
LEAK_REPS = 20                  # average hitters drawn per real hitter, leak finder
HALF_PLATE = 0.83
RECORD = np.dtype([("x", "<i2"), ("z", "<i2"), ("flags", "u1"), ("e_all", "u1"), ("e_match", "u1"),
                   ("w_all", "u1"), ("w_match", "u1")])
# the leak finder's rules (leak_rules.py) and the "clear" rule on top (step 17, plan_checks.RULES)
LEAK_MIN_PITCHES = 12
LEAK_MIN_RUNS = 0.75
CLEAR_SE = plan_checks.RULES["LEAK_CLEAR_SE"]
CLEAR_RUNS = plan_checks.RULES["LEAK_CLEAR_RUNS"]
LEAGUE_STEADY_PTS = 1.0                 # a season whose average hitter moved less than this from the last one
DISTANCE_EDGES = [0.15, 0.35, 0.70]     # ft, step 04's distance bands

rows = []


def record(question, measure, value, se=np.nan, n=np.nan, season="all"):
    rows.append({"question": question, "measure": measure, "season": season, "value": value, "se": se, "n": n})
    return value


def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def residual(y, *xs):
    a = np.column_stack([np.ones(len(y)), *xs])
    return np.asarray(y) - a @ np.linalg.lstsq(a, np.asarray(y, float), rcond=None)[0]


def ols_clustered(y, columns, cluster):
    """Least squares with standard errors clustered on the hitter."""

    x = np.column_stack([np.ones(len(y)), *columns])
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    r = y - x @ beta
    bread = np.linalg.inv(x.T @ x)
    groups = np.unique(cluster)
    meat = sum(np.outer(s, s) for s in (x[cluster == g].T @ r[cluster == g] for g in groups))
    cov = bread @ meat @ bread * len(groups) / (len(groups) - 1)
    return beta, np.sqrt(np.diag(cov))


def partial_effect(q, controls, outcome="change_offense_runs"):
    """Offense runs gained per 10-point cut of the first control, others held fixed."""

    beta, se = ols_clustered(q[outcome].to_numpy(), [q[c].to_numpy() for c in controls],
                             q["batter"].to_numpy())
    return -0.1 * beta[1:], 0.1 * se[1:]


# --------------------------------------------------
# THE BOARD AND THE PAGES
# --------------------------------------------------

seasons = sorted(int(p.parent.name) for p in CARDS.glob("[0-9][0-9][0-9][0-9]/index.html"))
pages = {y: plan_checks.load_page(CARDS / str(y) / "index.html") for y in seasons}
board = pd.DataFrame([{
    "batter": p["id"], "game_year": y, "player": p["name"], "pa": p["pa"], "xchase_plus": p["xchase_plus"],
    "chase": p["chase"], "whiff": p["whiff"], "choices": p["choices"], "contact": p["contact"],
    # every plate appearance starts at 0-0, so the first-pitch row is the whole season's xwOBA
    "xwoba": next(t["xwoba"] for t in p["tables"]["all"] if t["group"] == "first"),
} for y, players in pages.items() for p in players])
scale = pd.read_csv(XCHASE / "chase_cost_leaderboard_by_season.csv")
board = board.merge(scale[["batter", "game_year", "xchase_plus_posterior_sd"]], on=["batter", "game_year"],
                    validate="one_to_one")

# 1. Choices and chase rate
for y, g in board.groupby("game_year"):
    record("choices", "share of Choices chase rate explains (R2)", corr(g["choices"], g["chase"]) ** 2, n=len(g), season=y)
    record("choices", "share of xChase+ chase rate explains (R2)", corr(g["xchase_plus"], g["chase"]) ** 2, n=len(g),
           season=y)
    record("choices", "how much a hitter's Choices vary, runs per 600 PA (SD)", g["choices"].std(), n=len(g), season=y)
    record("choices", "how much a hitter's Contact varies, runs per 600 PA (SD)", g["contact"].std(), n=len(g), season=y)


# 2. Offense in the same season
def offense_gaps(d):
    parts = [(corr(g["choices"], g["xwoba"]), -corr(g["chase"], g["xwoba"]), corr(g["contact"], g["xwoba"]),
              corr(g["xchase_plus"], g["xwoba"])) for _, g in d.groupby("game_year")]
    return np.mean(parts, axis=0)


base = offense_gaps(board)
rng = np.random.default_rng(SEED)
batters = board["batter"].unique()
by_batter = {b: g for b, g in board.groupby("batter")}
draws = []
for _ in range(400):
    pick = rng.choice(batters, len(batters))
    draws.append(offense_gaps(pd.concat([by_batter[b] for b in pick])))
draws = np.array(draws)
for k, name in enumerate(["Choices", "chase rate (sign flipped)", "Contact", "xChase+"]):
    record("offense", f"{name} with the same season's xwOBA (r)", base[k], draws[:, k].std(), len(board))
gap = draws[:, 0] - draws[:, 1]
record("offense", "Choices less chase rate (r)", base[0] - base[1], gap.std(), len(board))
record("offense", "Choices less chase rate, 95% low", np.percentile(gap, 2.5))
record("offense", "Choices less chase rate, 95% high", np.percentile(gap, 97.5))

# 3. What is left after chase rate and misses per chase
for y, g in board.groupby("game_year"):
    board.loc[g.index, "left"] = residual(g["xchase_plus"], g["chase"], g["whiff"])
following = board[["batter", "game_year", "left", "chase", "xchase_plus", "choices", "contact"]].assign(
    game_year=lambda d: d["game_year"] - 1)
pairs = board.merge(following, on=["batter", "game_year"], suffixes=("", "_next"))
for column, name in (("left", "what is left after chase rate and misses per chase"), ("chase", "chase rate"),
                     ("xchase_plus", "xChase+"), ("choices", "Choices"), ("contact", "Contact")):
    each = [corr(g[column], g[column + "_next"]) for _, g in pairs.groupby("game_year")]
    record("repeat", f"{name}, one season to the next (r)", np.mean(each), n=len(pairs))
record("repeat", "size of what is left (SD, points)", board.groupby("game_year")["left"].std().mean(), n=len(board))
record("repeat", "typical error of a season's xChase+ (posterior SD, points)", board["xchase_plus_posterior_sd"].median(),
       n=len(board))

# 4. The leaks, or chasing less?
backtest = pd.read_csv(XCHASE / "coaching" / "leak_backtest_pairs.csv")
for kind, name in (("season", "season to season"), ("half", "first half to second")):
    whole = backtest[backtest["kind"] == kind]
    q = whole.dropna(subset=["change_offense_runs", "offense_runs_1", "leak_excess_1", "leak_excess_2",
                             "change_far_off_chase_rate"]).copy()
    slope, intercept = np.polyfit(whole["leak_excess_1"], whole["leak_excess_2"], 1)
    q["cut"] = q["leak_excess_2"] - (intercept + slope * q["leak_excess_1"])
    b, se = partial_effect(q, ["cut", "leak_excess_1", "offense_runs_1"])
    record("payoff", f"{name}: runs per 10-point leak cut, as step 16 measures it", b[0], se[0], len(q))
    b, se = partial_effect(q, ["cut", "leak_excess_1", "offense_runs_1", "change_far_off_chase_rate",
                               "far_off_chase_rate_1"])
    record("payoff", f"{name}: runs per 10-point leak cut, far-off chasing overall held fixed", b[0], se[0], len(q))
    b, se = partial_effect(q, ["change_far_off_chase_rate", "far_off_chase_rate_1", "offense_runs_1"])
    # per 3 points: about one standard deviation of what hitters' far-off rates really change by
    record("payoff", f"{name}: runs per 3-point cut in far-off chase rate overall", 0.3 * b[0], 0.3 * se[0], len(q))
    # the same, letting hitters who cut and hitters who chased more have their own slope
    # and again against that season's average change, because the whole league's rate moves (the zone
    # changed in 2026), so a hitter can chase more with everyone else; and on the seasons it held steady
    average = q.groupby("season_1")["change_far_off_chase_rate"].transform("mean")
    ways = [("", q["change_far_off_chase_rate"], slice(None)),
            (", against that season's average change", q["change_far_off_chase_rate"] - average, slice(None))]
    if kind == "season":
        shift = q.groupby("season_1")["change_far_off_chase_rate"].mean() * 100
        for y, points in shift.items():
            record("payoff", f"{name}: the average hitter's change in far-off chase rate (points)", points,
                   n=int((q["season_1"] == y).sum()), season=y + 1)
        steady = q["season_1"].isin(shift.index[shift.abs() < LEAGUE_STEADY_PTS])
        ways.append((", seasons the league held steady", q["change_far_off_chase_rate"], steady))
    for how, move, only in ways:
        s, m = q.loc[only].copy(), move.loc[only]
        s["came_down"], s["went_up"], s["move"] = m.clip(upper=0), m.clip(lower=0), m
        b, se = partial_effect(s, ["came_down", "went_up", "far_off_chase_rate_1", "offense_runs_1"])
        record("payoff", f"{name}: runs per 3-point cut, hitters who chased less{how}", 0.3 * b[0], 0.3 * se[0], int((m < 0).sum()))
        record("payoff", f"{name}: runs per 3-point rise, hitters who chased more{how}", -0.3 * b[1], 0.3 * se[1], int((m > 0).sum()))
        # the same split on what really happened (wOBA), which carries the luck of batted balls that xwOBA takes out
        r = s.dropna(subset=["change_woba_runs", "woba_runs_1"])
        b_results, se_results = partial_effect(r, ["came_down", "went_up", "far_off_chase_rate_1", "woba_runs_1"],
                                               outcome="change_woba_runs")
        record("payoff", f"{name}: by results (wOBA), a 3-point rise{how}", -0.3 * b_results[1], 0.3 * se_results[1], int((r["move"] > 0).sum()))
        record("payoff", f"{name}: by results (wOBA), a 3-point cut{how}", 0.3 * b_results[0], 0.3 * se_results[0], int((r["move"] < 0).sum()))
        # the slope's change at zero is how much bigger the loss is than the gain
        b, se = partial_effect(s, ["move", "went_up", "far_off_chase_rate_1", "offense_runs_1"])
        record("payoff", f"{name}: how much more a 3-point rise costs than a 3-point cut gains{how}", 0.3 * b[1], 0.3 * se[1], len(s))
advice = pd.read_csv(XCHASE / "coaching" / "take_advice_backtest.csv")
change = advice["change_far_off_chase_rate"].dropna() * 100
record("payoff", "year-to-year change in far-off chase rate (SD, points)", change.std(), n=len(change))
record("payoff", "largest one-year cut in far-off chase rate (points)", -change.min(), n=len(change))
for group, g in advice.groupby("group"):
    record("payoff", f"{group}: change in far-off chase rate (points)", g["change_far_off_chase_rate"].mean() * 100, n=len(g))
    record("payoff", f"{group}: change in xwOBA", g["change_xwoba"].mean(), n=len(g))


# --------------------------------------------------
# 5. THE AVERAGE HITTER'S CARD
# --------------------------------------------------

def null_leaks(y):
    """The leak finder on the real hitters, then on made-up ones who see the
    same pitches and chase each with the league's own chance."""

    players = pages[y]
    b = np.fromfile(CARDS / str(y) / "pitches.bin", RECORD)
    chase = (b["flags"] & 1).astype(float)
    group, pitch, left = (b["flags"] >> 3) & 3, (b["flags"] >> 5) & 3, (b["flags"] >> 7) & 1
    who = np.repeat(np.arange(len(players)), [p["n"] for p in players])
    zone = np.array([p["zone"] for p in players])[who]
    x, z = b["x"] / 100, b["z"] / 100
    off = np.hypot(np.maximum(np.abs(x) - HALF_PLATE, 0), np.maximum(np.maximum(z - zone[:, 1], zone[:, 0] - z), 0))
    price = pd.read_csv(XCHASE / "chase_cost_by_count.csv", dtype={"season": str})
    price = price[price["season"] == str(y)].copy()
    price["group"] = [0 if (p, s) == (0, 0) else 3 if s == 2 else 1 if p > s else 2
                      for p, s in zip(price["balls"], price["strikes"])]
    cost = np.array([np.average(g["cost_per_chase"], weights=g["chases"]) for _, g in price.groupby("group")])[group]
    cell = group.astype(int) * 4 + np.digitize(off, DISTANCE_EDGES)
    league = (np.bincount(cell, chase) / np.bincount(cell))[cell]
    expected = b["e_match"] / 255.0
    inside = np.where(left == 1, -x, x)
    region = (np.where(z > zone[:, 1], 1, np.where(z < zone[:, 0], 2, 0)) * 3
              + np.where(inside < -HALF_PLATE, 1, np.where(inside > HALF_PLATE, 2, 0)))
    keys, inv = np.unique(who * 1000 + group.astype(int) * 100 + pitch.astype(int) * 10 + region, return_inverse=True)
    n, e = np.bincount(inv), np.bincount(inv, expected)
    per600 = 600 / np.array([p["pa"] for p in players])[keys // 1000]
    should, each = np.bincount(inv, league * cost) * per600, np.bincount(inv, cost) / n * per600
    se = np.sqrt(e * (1 - e / n))
    usable = (n >= LEAK_MIN_PITCHES) & (keys % 10 != 0)

    def shares(count):
        runs = should - count * each
        leak = usable & (runs <= -LEAK_MIN_RUNS) & (count > e)
        clear = leak & (count - e >= CLEAR_SE * se) & (np.round(runs, 1) <= -CLEAR_RUNS)
        return len(np.unique(keys[leak] // 1000)) / len(players), len(np.unique(keys[clear] // 1000)) / len(players)

    gen = np.random.default_rng(SEED + y)
    made_up = np.mean([shares(np.bincount(inv, (gen.random(len(b)) < expected).astype(float)))
                       for _ in range(LEAK_REPS)], axis=0)
    return made_up


for y in seasons:
    listed = [p["leaks"]["all"] for p in pages[y]]
    any_real = np.mean([bool(ls) for ls in listed])
    clear_real = np.mean([any((lk["chases"] - lk["league"] * lk["pitches"])
                              >= CLEAR_SE * math.sqrt(lk["league"] * (1 - lk["league"]) * lk["pitches"])
                              and round(-lk["choices"] + 1e-9, 1) >= CLEAR_RUNS for lk in ls) for ls in listed])
    any_null, clear_null = null_leaks(y)
    record("average hitter", "real hitters with a leak listed", any_real, n=len(listed), season=y)
    record("average hitter", "average hitters given a leak", any_null, n=len(listed), season=y)
    record("average hitter", "real hitters with a leak clear of noise", clear_real, n=len(listed), season=y)
    record("average hitter", "average hitters given a leak clear of noise", clear_null, n=len(listed), season=y)

OUTLINE_JS = r"""
const M = require(process.argv[1]), fs = require("fs"), dir = process.argv[2];
const D = JSON.parse(fs.readFileSync(dir + "/index.html", "utf8").match(/id="card-data">([\s\S]*?)<\/script>/)[1].replace(/<\\\//g, "</"));
const b = fs.readFileSync(dir + "/pitches.bin"), XS = Float64Array.from(D.xs), ZS = Float64Array.from(D.zs);
let seed = 34; const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
const rule = M.C.OUTLINE_NOISE, out = { n: 0, real_old: 0, real: 0, null_old: 0, null: 0 };
for (const p of D.players) {
  if (p.bats === "S") continue;
  out.n++;
  const mask = M.zoneMask(XS, ZS, p.zone[0], p.zone[1]);
  for (const who of ["real", "null"]) {
    const got = { old: false, now: false }, swung = [];
    for (let i = p.off; i < p.off + p.n; i++) swung.push(who === "real" ? b[i * 9 + 4] & 1 : +(rnd() < b[i * 9 + 6] / 255));
    for (const hand of ["all", 1, 0]) for (let g = 0; g < 4; g++) {
      const x = [], z = [], y = [], e = [];
      for (let i = p.off; i < p.off + p.n; i++) {
        const o = i * 9, f = b[o + 4];
        if (((f >> 3) & 3) !== g || (hand !== "all" && ((f >> 2) & 1) !== hand)) continue;
        x.push(b.readInt16LE(o) / 100); z.push(b.readInt16LE(o + 2) / 100); y.push(swung[i - p.off]); e.push(b[o + 6] / 255);
      }
      const s = M.surface(x, z, y, e, XS, ZS);
      for (const [k, noise] of [["old", 1e-9], ["now", rule]]) {
        M.C.OUTLINE_NOISE = noise;
        if (!got[k] && M.outlines(s.gap, s.noise, s.evidence, mask, XS, ZS).length) got[k] = true;
      }
    }
    if (got.old) out[who + "_old"]++;
    if (got.now) out[who]++;
  }
}
process.stdout.write(JSON.stringify(out));
"""
node = shutil.which("node")
if node is None:
    raise SystemExit("Step 34 needs node: the outline simulation runs the pages' own JavaScript.")
jobs = {y: subprocess.Popen([node, "-e", OUTLINE_JS, str(PROJECT_DIR / "scripts" / "templates" / "card_surfaces.js"),
                             str(CARDS / str(y))], stdout=subprocess.PIPE, text=True) for y in seasons}
for y, job in jobs.items():
    got = json.loads(job.communicate()[0])
    for key, name in (("real_old", "real hitters with an outline, 15 points alone"),
                      ("null_old", "average hitters given an outline, 15 points alone"),
                      ("real", "real hitters with an outline"), ("null", "average hitters given an outline")):
        record("average hitter", name, got[key] / got["n"], n=got["n"], season=y)

# --------------------------------------------------
# 6. THE NUMBER FOR NEXT SEASON, AND THE RANKS
# --------------------------------------------------

misses = []
for path in sorted((XCHASE / "coaching").glob("leak_scores_[0-9][0-9][0-9][0-9].csv")):
    y = int(path.stem[-4:])
    s = pd.read_csv(path)
    if "period" in s:
        s = s[s["period"] == "full"]
    miss = (s[f"actual_excess_{y}"] - s[f"predicted_excess_{y}"]) * 100
    misses.append(miss)
    record("next season", "hitters who landed under the number with nobody doing anything", (miss < 0).mean(), n=len(s),
           season=y)
    record("next season", "how far results land from the number (SD, points)", miss.std(), n=len(s), season=y)
every = pd.concat(misses)
record("next season", "hitters who landed under the number with nobody doing anything", (every < 0).mean(), n=len(every))
record("next season", "how far results land from the number (SD, points)", every.std(), n=len(every))
summaries = pd.concat([pd.read_csv(p) for p in sorted((XCHASE / "coaching").glob("leak_scores_summary_[0-9][0-9][0-9][0-9].csv"))])
payoff = summaries[(summaries["group"] == "all") & (summaries["measure"] == "offense_runs")
                   & (summaries["test"] == "payoff per 10-pt cut beyond predicted")]
error = payoff["se"].mean()
normal = lambda v: 0.5 * (1 + math.erf(v / math.sqrt(2)))  # noqa: E731
claimed = next(r["value"] for r in rows if r["measure"].startswith("season to season: runs per 10-point leak cut, as"))
record("2027 test", "the offense part's typical standard error, past seasons (runs)", error, n=len(payoff))
record("2027 test", "chance the offense part passes if leaks have nothing to do with offense", 1 - normal(1))
record("2027 test", "chance the offense part passes if step 16's payoff is real", 1 - normal(1 - claimed / error))

for y, g in board.groupby("game_year"):
    score, sd = g["xchase_plus"].to_numpy(), g["xchase_plus_posterior_sd"].to_numpy()
    gen = np.random.default_rng(SEED)
    drawn = score + gen.normal(size=(BOOTSTRAP, len(g))) * sd
    rank = (-drawn).argsort(1).argsort(1) + 1
    low, high = np.percentile(rank, [2.5, 97.5], axis=0)
    record("ranks", "places in a hitter's 95% range of ranks (median)", np.median(high - low), n=len(g), season=y)
    record("ranks", "typical error of a score (posterior SD, points)", np.median(sd), n=len(g), season=y)

# --------------------------------------------------
# WRITE
# --------------------------------------------------

table = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
table.to_csv(OUT / "what_it_adds.csv", index=False, float_format="%.4f")


def get(measure, season="all", column="value"):
    hit = table[(table["measure"] == measure) & (table["season"].astype(str) == str(season))]
    return float(hit[column].iloc[0])


def span(measure, k=1.0, digits=0):
    v = table[(table["measure"] == measure) & (table["season"].astype(str) != "all")]["value"] * k
    lo, hi = f"{v.min():.{digits}f}", f"{v.max():.{digits}f}"
    return lo if lo == hi else f"{lo} to {hi}"


def pm(measure, digits=1):
    return f"{get(measure):+.{digits}f} ± {get(measure, column='se'):.{digits}f}".replace("-", "−")


newest = seasons[-1]
AVERAGE_MOVE = "season to season: the average hitter's change in far-off chase rate (points)"
split_rows = []
for label, kind, how in (("One season to the next, as measured", "season to season", ""),
                         ("...against that season's average change", "season to season", ", against that season's average change"),
                         ("...only seasons the league held steady (to 2023, 2024 and 2025)", "season to season",
                          ", seasons the league held steady"),
                         ("First half to second, as measured", "first half to second", ""),
                         ("...against that season's average change", "first half to second", ", against that season's average change")):
    more, less, gap = (pm(f"{kind}: {what}{how}") for what in (
        "runs per 3-point rise, hitters who chased more", "runs per 3-point cut, hitters who chased less",
        "how much more a 3-point rise costs than a 3-point cut gains"))
    split_rows.append(f"| {label} | {more} | {less} | {gap} |")
def results(way):
    """The lowest and highest of a split by actual results, over the same five versions."""

    v = [r["value"] for r in rows if f": by results (wOBA), a 3-point {way}" in r["measure"]]
    low, high = sorted(v, key=abs)[0], sorted(v, key=abs)[-1]
    return f"{low:+.1f} to {high:+.1f}".replace("-", "−")


loss = [-r["value"] for r in rows if ": runs per 3-point rise, hitters who chased more" in r["measure"]]
gain = [r["value"] for r in rows if ": runs per 3-point cut, hitters who chased less" in r["measure"]]
held = [r["season"] for r in rows if r["measure"] == AVERAGE_MOVE and abs(r["value"]) < LEAGUE_STEADY_PTS]
if not (all(3.5 <= v < 4.6 for v in loss) and 0.5 <= min(gain) < 1.5 and 2.5 <= max(gain) < 3.5 and held == [2023, 2024, 2025]):
    raise SystemExit("The split by direction no longer says what the text under it says; rewrite it.")
text = f"""# What xChase+ adds to chase rate, and how sure a card can be

Written by `scripts/34_what_it_adds.py` from committed files only. The
numbers are in [`what_it_adds.csv`](what_it_adds.csv).

**1. The decision half is chase rate, in runs.** Chase rate alone explains
{span('share of Choices chase rate explains (R2)', 100)}% of Choices in each of {len(seasons)} seasons. Pricing chases by
count and distance changes the units and moves a few hitters. It does not
find a different skill. The rest of xChase+ is Contact, what the chases
produced. Chase rate explains {span('share of xChase+ chase rate explains (R2)', 100)}% of the full score.

**2. Choices does not track offense better than chase rate.** With the same
season's xwOBA: Choices r = {get('Choices with the same season\'s xwOBA (r)'):.2f}, chase rate {get('chase rate (sign flipped) with the same season\'s xwOBA (r)'):.2f}. The gap is
{get('Choices less chase rate (r)'):.3f} (95% interval {get('Choices less chase rate, 95% low'):.3f} to {get('Choices less chase rate, 95% high'):.3f}), so chase rate does slightly
better.

**3. A little is left, and a little of it repeats.** After chase rate and
misses per chase, what is left of xChase+ varies by {get('size of what is left (SD, points)'):.0f} points, about the
size of one season's error in the score ({get('typical error of a season\'s xChase+ (posterior SD, points)'):.0f} points). It repeats from one
season to the next at r = {get('what is left after chase rate and misses per chase, one season to the next (r)'):.2f}. Chase rate repeats at {get('chase rate, one season to the next (r)'):.2f} and
Contact at {get('Contact, one season to the next (r)'):.2f}.

**4. The backtest is about chasing overall, not these exact spots.** A 10-point
cut in a hitter's leaks went with {pm('season to season: runs per 10-point leak cut, as step 16 measures it')} runs per 600 PA from one season
to the next. Hitters who cut their leaks usually chased less everywhere,
though. With the change in the overall far-off chase rate held fixed, the
leaks themselves are worth {pm('season to season: runs per 10-point leak cut, far-off chasing overall held fixed')} runs (first half to second:
{pm('first half to second: runs per 10-point leak cut, as step 16 measures it')}, then {pm('first half to second: runs per 10-point leak cut, far-off chasing overall held fixed')}). A 3-point cut in far-off chasing overall, about one
standard deviation of what hitters change by from year to year, went with
{pm('season to season: runs per 3-point cut in far-off chase rate overall')} runs. The largest cut by any hitter was {get('largest one-year cut in far-off chase rate (points)'):.1f} points.

Split by direction, chasing more is clear and chasing less depends on how it
is measured (runs per 600 PA for 3 points, ± one standard error):

| | Chased 3 points more | Chased 3 points less | How much bigger the loss is |
|---|---:|---:|---:|
{chr(10).join(split_rows)}

The league's own rate moves too: the average hitter here chased {get(AVERAGE_MOVE, 2022):.1f} points
more in 2022 than the year before and {get(AVERAGE_MOVE, 2026):.1f} more in 2026, when the zone changed. So
the second row asks whether a hitter chased more or less than the rest of
the league did, and the third leaves those two seasons out. The loss is about 4 runs
in all five. The gain runs from about 1 run to about 3, and the two smallest are not
clearly above zero, so its size is not settled, and neither is whether it is smaller
than the loss.

Those are runs of expected offense (xwOBA). By actual results (wOBA), which keep the
luck of batted balls, both are smaller: a rise went with {results('rise')} runs and a cut
with {results('cut')}.

**5. The leak finder lists something for almost anyone.** A made-up hitter who
sees a real hitter's pitches and chases each one with the league's own
chance still gets a leak {span('average hitters given a leak', 100)}% of the time (real hitters: {span('real hitters with a leak listed', 100)}%).
So the cards now mark a leak as clear only when the hitter chased at least
{CLEAR_SE:g} standard errors more than the league and it cost {CLEAR_RUNS:g} run or more:
{span('average hitters given a leak clear of noise', 100)}% of average hitters get one of those, and {span('real hitters with a leak clear of noise', 100)}% of real ones. The outlines
on the pictures had the same problem: {span('average hitters given an outline, 15 points alone', 100)}% of average hitters got at least one
under the 15-point rule alone, and {span('average hitters given an outline', 100)}% do with the noise test added (real
hitters: {span('real hitters with an outline, 15 points alone', 100)}% before, {span('real hitters with an outline', 100)}% now).

**6. The number for next season is an expectation, not a pass mark.** In the
four seasons scored, {span('hitters who landed under the number with nobody doing anything', 100)}% of hitters landed under theirs with no plan at
all, and results landed {get('how far results land from the number (SD, points)'):.0f} points from it (one standard deviation).

**7. Ranks are loose.** The middle hitter's 95% range covers {get('places in a hitter\'s 95% range of ranks (median)', newest):.0f} of
{int(get('places in a hitter\'s 95% range of ranks (median)', newest, 'n'))} places in {newest}.

**8. What the 2027 test can and can't show.** Two of its three parts check that
leak chasing falls back toward the league, which it would with no card at
all. The third asks for an offense payoff one standard error above zero.
Past seasons' errors run about {get('the offense part\'s typical standard error, past seasons (runs)'):.1f} runs, so that part passes {get('chance the offense part passes if leaks have nothing to do with offense') * 100:.0f}% of the time
if leaks have nothing to do with offense, and {get('chance the offense part passes if step 16\'s payoff is real') * 100:.0f}% of the time if step 16's
payoff is real. Chasing less overall would also earn it. A pass would be
weak support, and would not show that the leaks are the right spots.
"""
(OUT / "what_it_adds.md").write_text(text)

# --------------------------------------------------
# TWO SMALL DRAWINGS, for the README and METHODS
# --------------------------------------------------
# Plain SVG written here, light and dark, so they never fall behind the
# numbers and need no drawing library.

INK = {"": {"bg": "#fcfcfb", "ink": "#0b0b0b", "soft": "#52514e", "line": "#898781", "good": "#2a78d6", "bad": "#e34948"},
       "_dark": {"bg": "#1a1a19", "ink": "#ffffff", "soft": "#c3c2b7", "line": "#898781", "good": "#3987e5", "bad": "#e66767"}}
FACE = 'font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif"'


def say(v, digits=1):
    return (f"{v:+.{digits}f}" if round(v, digits) else f"{0:.{digits}f}").replace("-", "\u2212")


def bars(name, title, note, items, low, high):
    """Horizontal bars from zero: (label, second line, value, error or None, text)."""

    width, left, end, top, step_y = 760, 250, 640, 66, 46
    height = top + step_y * len(items) + 34
    x = lambda v: left + (v - low) / (high - low) * (end - left)  # noqa: E731
    for suffix, c in INK.items():
        t = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" {FACE}>',
             f'<rect width="{width}" height="{height}" fill="{c["bg"]}"/>',
             f'<text x="16" y="28" font-size="17" font-weight="700" fill="{c["ink"]}">{title}</text>',
             f'<text x="16" y="{height - 12}" font-size="13" fill="{c["soft"]}">{note}</text>',
             f'<line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="{top - 14}" y2="{height - 38}" stroke="{c["line"]}"/>']
        for i, (label, under, value, err, words) in enumerate(items):
            y = top + i * step_y
            a, b = sorted((x(0), x(value)))
            t.append(f'<text x="16" y="{y + 9}" font-size="14" font-weight="600" fill="{c["ink"]}">{label}</text>')
            t.append(f'<text x="16" y="{y + 25}" font-size="12" fill="{c["soft"]}">{under}</text>')
            t.append(f'<rect x="{a:.1f}" y="{y}" width="{max(b - a, 1):.1f}" height="16" fill="{c["good"] if value >= 0 else c["bad"]}"/>')
            edge = b
            if err is not None:
                e0, e1 = x(value - err), x(value + err)
                t.append(f'<line x1="{e0:.1f}" x2="{e1:.1f}" y1="{y + 8}" y2="{y + 8}" stroke="{c["ink"]}" stroke-width="2"/>')
                edge = max(b, e1)
            t.append(f'<text x="{edge + 10:.1f}" y="{y + 13}" font-size="14" font-weight="700" fill="{c["ink"]}">{words}</text>')
        (OUT / f"{name}{suffix}.svg").write_text("\n".join(t) + "\n</svg>\n", encoding="utf-8")


example = next(p for p in pages[newest] if p["name"] == "Salvador P\u00e9rez")
total = round(example["choices"], 1) + round(example["contact"], 1)
bars("how_a_score_is_made", f"How {example['name']}'s {newest} score is made, in runs per 600 PA",
     "100 is the league. \u00b1 is one standard deviation.",
     [("Choices", "which pitches were chased", example["choices"], None, say(example["choices"])),
      ("Contact", "what the chases produced", example["contact"], None, say(example["contact"])),
      ("Added up", "", total, None, say(total)),
      ("Pulled toward average", "for sample size", example["runs_saved"], None,
       f"{say(example['runs_saved'])}, an xChase+ of {example['xchase_plus']:.0f} \u00b1 {example['sd']:.0f}")], -25, 25)
effects = []
for kind, title in (("season to season", "One season to the next"), ("first half to second", "First half to second")):
    for measure, under in ((f"{kind}: runs per 10-point leak cut, as step 16 measures it", "as measured"),
                           (f"{kind}: runs per 10-point leak cut, far-off chasing overall held fixed",
                            "overall chasing held level")):
        effects.append((title, under, get(measure), get(measure, column="se"), pm(measure)))
bars("leaks_or_chasing_less", "Runs of offense per 600 PA for a 10-point cut in a hitter's leaks",
     "Lines are one standard error. An association, not an experiment.", effects, -1, 4)
print(text)
print(f"Wrote {OUT.relative_to(PROJECT_DIR)}/what_it_adds.csv and .md ({len(table)} rows)")
