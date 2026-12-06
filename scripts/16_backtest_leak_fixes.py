"""
Step 16: when a hitter fixes the leaks on his card, does it pay?

Step 14 asked whether cutting far-off chases in general goes with better
results. This asks the narrower question the cards raise: a hitter's
card names his worst leaks. When he stops chasing in exactly those
spots, what happens to his xChase+ and his offense, and does it matter
whether he was struggling in those counts (step 15)?

PAIRS
  season    one qualified season to the next (2021-22 ... 2025-26)
  half      first half to second half of one qualified season, split at
            the hitter's own plate-appearance midpoint by game date, so
            both halves are the same size

LEAKS
  The first period's leaks by the card rule (leak_rules.leak_cells, top
  3, all pitchers). Each pitch's league expectation is the league's
  chase rate in the same season, count, distance bucket, pitch group and
  side of the zone missed. The cards use a smoother, matchup-adjusted
  version of the same thing; the two pick the same top leak for most
  hitters (printed below for the latest season).

  Leak chasing = chases minus that expectation, per pitch, over the leak
  cells: how many points above the league the hitter chases there. It is
  measured in the first period and in the same cells in the second.

REGRESSION TO THE MEAN
  Leaks are the worst-looking cells of the first period, so part of
  every leak is bad luck and shrinks next period whatever the hitter
  does. The "fix" is the second period's leak chasing minus what the
  first period's predicts (a straight line fit across all pairs of that
  kind). Negative = cut more than expected. Every outcome regression
  also holds the first period's level fixed.

OUTCOMES (second period minus first)
  xChase+ (unshrunk), offense runs per 600 PA from xwOBA, the same from
  wOBA, BB%, K%, zone swing rate and far-off chase rate.

  Offense runs = (xwOBA - league xwOBA) / wOBA scale x 600. This is
  batting runs above average built on xwOBA rather than results, in the
  same units as xChase+'s runs. Each season's wOBA scale is fit from
  Savant's wOBA weights against this project's own run values (it comes
  out 1.20-1.23). wRC+ would add park factors this data doesn't carry
  and the luck xwOBA leaves out; OPS weights on-base and slugging wrong.

TESTS (standard errors clustered by hitter: the same hitter appears in
several pairs)
  1. Payoff: each change regressed on the fix, the first period's leak
     chasing and the first period's level of the outcome. Reported per
     10-point cut beyond expected.
  2. Run accounting: the change in offense runs against the change in
     the leaks' choices (step 13's decision runs), both per 600 PA. A
     slope of 1 means each run the card puts on a leak shows up as a run
     of offense when the leak is fixed.
  3. The count check: does the payoff depend on how the hitter did in
     the leak's counts in the first period (step 15's shrunk estimate)?
     An interaction term, and the payoff for struggling / average /
     productive hitters separately.

OUTPUTS, in results/xchase/coaching/
  leak_backtest_pairs.csv     one row per hitter pair of periods
  leak_backtest_summary.csv   every number quoted in the README and on
                              the cards
  leak_backtest_pairs_all.csv the season pairs again, with the ones whose
                              second season did not qualify (20+ PA) kept
                              and marked, at full precision: read only by
                              the survivorship check (step 24)
and in results/xchase/figures/
  leak_fix_direction.png      (and _dark) every pair's change in offense
                              against its fix, with the three groups'
                              adjusted changes marked: which direction
                              the payoff comes from

Run after step 04 (--expected-contact) and step 15.
"""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leak_rules as lr  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[1]
CLEAN = PROJECT_DIR / "data" / "cleaned"
XCHASE = PROJECT_DIR / "results" / "xchase"
OUT = XCHASE / "coaching"

PA_SCALE = 600
FAR_OFF_FT = 0.35
MIN_SECOND_PERIOD_PITCHES = 10     # in the first period's leak cells
MIN_PA_ANY = 20                    # an unqualified second season kept for step 24
GROUP_CUTOFF = 0.08                # fix of 8+ points either way, for the group table

# Which outcomes are evidence and which are accounting. xChase+, the
# far-off chase rate and BB% are built from the same swings as the fix:
# a hitter who takes the pitches in his leak cells mechanically gains
# xChase+ points (about 2.7 per run of leak choices, the season scale),
# chases far-off pitches less and walks more. They confirm the cells were
# priced consistently; they are not a test of whether taking paid off.
# Offense runs (xwOBA over every plate appearance), wOBA runs, K% and
# the swing rate at strikes are the outcomes that can fail.
MEASURE_TYPE = {"xchase_plus": "accounting", "far_off_chase_rate": "accounting",
                "bb_rate": "accounting", "offense_runs": "outcome", "woba_runs": "outcome",
                "k_rate": "outcome", "zone_swing_rate": "outcome", "leak_excess": "design",
                "leak_chase_rate": "design"}
KEYS = ["game_pk", "at_bat_number", "pitch_number", "batter", "game_year"]

# --------------------------------------------------
# LOAD
# --------------------------------------------------

print("Loading pitches...")
base = pd.read_parquet(CLEAN / "baseline_chase_pitches.parquet", columns=KEYS + [
    "game_date", "pitch_type", "description", "events", "balls", "strikes", "woba_value",
    "woba_denom", "estimated_woba_using_speedangle", "is_analyzable", "is_in_zone",
    "is_outside_zone", "is_swing", "distance_outside_zone", "plate_x_batter",
    "plate_z_normalized", "sz_top", "sz_bot"])
costs = pd.read_parquet(CLEAN / "xchase_costs_by_pitch.parquet")
boards = pd.concat([pd.read_csv(p)[["batter", "game_year", "player"]]
                    for p in sorted(XCHASE.glob("xchase_leaderboard_20??.csv"))], ignore_index=True)
scale = (pd.read_csv(XCHASE / "chase_plus_league_scale.csv")
         .set_index("game_year")["league_chase_cost_per_600_pa"])
run_values = pd.read_csv(PROJECT_DIR / "results" / "run_values" / "run_value_by_event.csv")

# Halves: each qualified hitter-season split at his plate-appearance
# midpoint, whole games only, in date order.
plate_apps = (base[base["is_analyzable"] == 1][["batter", "game_year", "game_pk", "game_date",
                                                "at_bat_number"]]
              .drop_duplicates(["game_pk", "at_bat_number", "batter"]))
games = (plate_apps.groupby(["batter", "game_year", "game_pk", "game_date"]).size()
         .rename("pa").reset_index().sort_values(["batter", "game_year", "game_date", "game_pk"]))
games["before"] = games.groupby(["batter", "game_year"])["pa"].cumsum() - games["pa"]
games["total"] = games.groupby(["batter", "game_year"])["pa"].transform("sum")
games["half"] = np.where(games["before"] + games["pa"] / 2 <= games["total"] / 2, "h1", "h2")
half_of = games.set_index(["batter", "game_pk"])["half"]


def tag_half(frame):
    idx = pd.MultiIndex.from_arrays([frame["batter"], frame["game_pk"]])
    frame["half"] = half_of.reindex(idx).to_numpy()
    return frame


# Priced out-of-zone pitches with the card's labels
df = costs.merge(base.drop(columns=["balls", "strikes", "distance_outside_zone"]), on=KEYS,
                 how="left", validate="one_to_one")
df = df[df["plate_x_batter"].notna() & df["plate_z_normalized"].notna()]
parts = []
for season, g in df.groupby("game_year"):
    g = lr.add_labels(g.copy(), float((g["sz_top"] - g["sz_bot"]).mean()))
    parts.append(lr.add_choices_contact(g))
df = tag_half(pd.concat(parts, ignore_index=True))
df["e"] = df.groupby(lr.BACKTEST_LEAGUE_CELL)["is_chase"].transform("mean")

pas = tag_half(lr.plate_appearances(base))
tracked = base[base["is_analyzable"] == 1]
zone = tag_half(tracked[tracked["is_in_zone"] == 1][["batter", "game_year", "game_pk", "is_swing"]].copy())
far = tag_half(tracked[(tracked["is_outside_zone"] == 1)
                       & (tracked["distance_outside_zone"] > FAR_OFF_FT)]
               [["batter", "game_year", "game_pk", "is_swing"]].copy())
plate_apps = tag_half(plate_apps)
base = tag_half(base)

# wOBA scale: Savant's weights against this project's run values above an out
woba_scale = lr.woba_scale(run_values)
in_woba = pas[pas["in_woba"]]
league_x = in_woba.groupby("game_year")["x"].mean()
league_w = in_woba.groupby("game_year")["w"].mean()

# --------------------------------------------------
# EVERY HITTER-PERIOD: OUTCOMES, LEAKS, COUNT CHECK
# --------------------------------------------------

print("Building hitter-periods...")


def pick(frame, season, period):
    frame = frame[frame["game_year"] == season]
    return frame if period == "full" else frame[frame["half"] == period]


stats, leaks, checks, cells = [], [], [], {}
for season in sorted(boards["game_year"].unique()):
    hitters = set(boards.loc[boards["game_year"] == season, "batter"])
    for period in ("full", "h1", "h2"):
        d = pick(df, season, period)
        p = pick(pas, season, period)
        pw = p[p["in_woba"]]
        st = pd.DataFrame({"pa": pick(plate_apps, season, period).groupby("batter").size()})
        # Unqualified hitters keep a full-season row so step 24 can pair a
        # qualified season with whatever its hitter did next (leaks are still
        # found, and the count check still fit, on qualified hitters only).
        keep = st.index.isin(hitters)
        if period == "full":
            keep = keep | (st["pa"] >= MIN_PA_ANY).to_numpy()
        st = st[keep]
        st["runs_saved"] = d.groupby("batter")["runs_saved"].sum()
        st["xwoba"] = pw.groupby("batter")["x"].mean()
        st["woba"] = pw.groupby("batter")["w"].mean()
        st["k_rate"] = p.groupby("batter")["strikeout"].mean()
        st["bb_rate"] = p.groupby("batter")["walk"].mean()
        st["zone_swing_rate"] = pick(zone, season, period).groupby("batter")["is_swing"].mean()
        st["far_off_chase_rate"] = pick(far, season, period).groupby("batter")["is_swing"].mean()
        st["xchase_plus"] = 100 + 100 * (st["runs_saved"] * PA_SCALE / st["pa"]) / scale[season]
        st["offense_runs"] = (st["xwoba"] - league_x[season]) / woba_scale[season] * PA_SCALE
        st["woba_runs"] = (st["woba"] - league_w[season]) / woba_scale[season] * PA_SCALE
        st["game_year"], st["period"] = season, period
        stats.append(st.reset_index())

        for batter, mine in d[d["batter"].isin(hitters)].groupby("batter"):
            lk = lr.leak_cells(mine, PA_SCALE / st.loc[batter, "pa"], "e").head(lr.LEAK_TOP)
            lk["batter"], lk["game_year"], lk["period"] = batter, season, period
            leaks.append(lk)
        cells[(season, period)] = d.groupby(["batter"] + lr.LEAK_CELL).agg(
            n=("is_chase", "size"), chases=("is_chase", "sum"), expected=("e", "sum"),
            choices=("choices", "sum"))

        through = lr.through_counts(pick(base, season, period), p)
        cc = lr.count_check(through, hitters)
        cc["game_year"], cc["period"] = season, period
        checks.append(cc)

stats = pd.concat(stats, ignore_index=True).set_index(["game_year", "period", "batter"])
leaks = pd.concat(leaks, ignore_index=True)
checks = (pd.concat(checks, ignore_index=True)
          .set_index(["game_year", "period", "batter", "count_group"])["gap"])

# --------------------------------------------------
# PAIRS
# --------------------------------------------------

print("Pairing periods...")
OUTCOMES = ["xchase_plus", "offense_runs", "woba_runs", "bb_rate", "k_rate",
            "zone_swing_rate", "far_off_chase_rate"]
specs = ([(s, "full", s + 1, "full", "season") for s in range(2021, 2026)]
         + [(s, "h1", s, "h2", "half") for s in range(2021, 2027)])
pairs = []
for s1, p1, s2, p2, kind in specs:
    if (s1, p1) not in cells or (s2, p2) not in cells:
        continue
    a = stats.loc[(s1, p1)]
    b = stats.loc[(s2, p2)]
    both = a.index.intersection(b.index)
    lk = leaks[(leaks["game_year"] == s1) & (leaks["period"] == p1) & leaks["batter"].isin(both)]
    if lk.empty:
        continue
    at = ["batter"] + lr.LEAK_CELL
    lk = (lk.join(cells[(s1, p1)].add_suffix("_1"), on=at)
            .join(cells[(s2, p2)].add_suffix("_2"), on=at))
    for c in ("n_2", "chases_2", "expected_2", "choices_2"):
        lk[c] = lk[c].fillna(0.0)
    lk["count_gap"] = checks.reindex(pd.MultiIndex.from_arrays(
        [np.full(len(lk), s1), np.full(len(lk), p1), lk["batter"], lk["count_group"]])).to_numpy()
    g = lk.groupby("batter").agg(
        leaks=("n_1", "size"), pitches_1=("n_1", "sum"), chases_1=("chases_1", "sum"),
        expected_1=("expected_1", "sum"), choices_1=("choices_1", "sum"),
        pitches_2=("n_2", "sum"), chases_2=("chases_2", "sum"),
        expected_2=("expected_2", "sum"), choices_2=("choices_2", "sum"))
    g["leak_count_gap"] = (lk.assign(w=lk["n_1"] * lk["count_gap"]).groupby("batter")["w"].sum()
                           / g["pitches_1"])
    top = lk.sort_values("choices").groupby("batter").head(1).set_index("batter")
    g["top_leak"] = top["count_group"] + " / " + top["pitch_group"] + " / " + top["region"]
    g["top_leak_count_group"] = top["count_group"]
    g["leak_excess_1"] = (g["chases_1"] - g["expected_1"]) / g["pitches_1"]
    g["leak_excess_2"] = (g["chases_2"] - g["expected_2"]) / g["pitches_2"].where(g["pitches_2"] > 0)
    g["leak_chase_rate_1"] = g["chases_1"] / g["pitches_1"]
    g["leak_chase_rate_2"] = g["chases_2"] / g["pitches_2"].where(g["pitches_2"] > 0)
    g["leak_choices_per_600_1"] = g["choices_1"] * PA_SCALE / a.loc[g.index, "pa"]
    g["leak_choices_per_600_2"] = g["choices_2"] * PA_SCALE / b.loc[g.index, "pa"]
    for m in OUTCOMES + ["pa"]:
        g[m + "_1"] = a.loc[g.index, m]
        g[m + "_2"] = b.loc[g.index, m]
        g["change_" + m] = g[m + "_2"] - g[m + "_1"]
    g["kind"], g["season_1"], g["period_1"], g["season_2"], g["period_2"] = kind, s1, p1, s2, p2
    pairs.append(g.reset_index())
pairs = pd.concat(pairs, ignore_index=True)
pairs = pairs[pairs["pitches_2"] >= MIN_SECOND_PERIOD_PITCHES].copy()
pairs = pairs.merge(boards.rename(columns={"game_year": "season_1"}), on=["batter", "season_1"])
pairs["change_leak_choices"] = pairs["leak_choices_per_600_2"] - pairs["leak_choices_per_600_1"]

# Season pairs whose second season did not qualify: written for step 24
# (full precision, so it can reproduce the summary below), then dropped,
# so every test and file below is what it has always been.
pairs["qualified_2"] = pd.MultiIndex.from_frame(pairs[["batter", "season_2"]]).isin(
    pd.MultiIndex.from_frame(boards[["batter", "game_year"]]))
ALL_KEEP = (["kind", "player", "batter", "season_1", "season_2", "qualified_2", "leaks",
             "pitches_1", "pitches_2", "leak_excess_1", "leak_excess_2", "leak_chase_rate_1",
             "leak_chase_rate_2", "leak_choices_per_600_1", "leak_choices_per_600_2",
             "change_leak_choices"]
            + [f"{m}_{i}" for m in OUTCOMES + ["pa"] for i in (1, 2)]
            + [f"change_{m}" for m in OUTCOMES])
pairs["pitches_2"] = pairs["pitches_2"].astype("int64")   # the wider frame made it float
OUT.mkdir(parents=True, exist_ok=True)
(pairs[pairs["kind"] == "season"][ALL_KEEP].sort_values(["season_1", "player", "batter"])
 .to_csv(OUT / "leak_backtest_pairs_all.csv", index=False, encoding="utf-8"))
pairs = pairs[pairs["qualified_2"]].drop(columns="qualified_2").reset_index(drop=True)

# --------------------------------------------------
# TESTS
# --------------------------------------------------


ols = lr.ols      # clustered OLS, shared with step 20


summary = []


def record(kind, measure, test, value, se, n, hitters):
    summary.append({"pair_kind": kind, "measure": measure, "test": test, "value": value,
                    "se": se, "n_pairs": n, "n_hitters": hitters})


fits = {}
for kind, P in pairs.groupby("kind"):
    P = P.dropna(subset=["leak_excess_1", "leak_excess_2"]).copy()
    n, hitters = len(P), P["batter"].nunique()
    cluster = P["batter"].to_numpy()

    slope, intercept = np.polyfit(P["leak_excess_1"], P["leak_excess_2"], 1)
    P["fix"] = P["leak_excess_2"] - (intercept + slope * P["leak_excess_1"])
    fits[kind] = (intercept, slope)
    record(kind, "leak_excess", "first period mean", P["leak_excess_1"].mean(), np.nan, n, hitters)
    record(kind, "leak_excess", "second period mean", P["leak_excess_2"].mean(), np.nan, n, hitters)
    record(kind, "leak_excess", "carried over (slope)", slope, np.nan, n, hitters)
    # with the slope, the whole line: next = intercept + slope x first
    # (step 19 freezes predictions with it)
    record(kind, "leak_excess", "carried over (intercept)", intercept, np.nan, n, hitters)
    record(kind, "leak_chase_rate", "first period mean", P["leak_chase_rate_1"].mean(), np.nan, n, hitters)
    record(kind, "leak_chase_rate", "second period mean", P["leak_chase_rate_2"].mean(), np.nan, n, hitters)

    # How much of the fix is a coin flip: the binomial variance of the
    # second period's chase rate over its pitches in the cells, against
    # the variance of the fix across pairs. Around half, so the payoff
    # slopes below are attenuated (errors in the regressor pull them
    # toward zero) and the "cut more than expected" group is partly luck.
    r2 = P["leak_chase_rate_2"]
    binomial = (r2 * (1 - r2) / P["pitches_2"]).mean()
    record(kind, "leak_excess", "noise share of the fix (binomial / var)",
           binomial / P["fix"].var(), np.nan, n, hitters)
    record(kind, "leak_excess", "median second-period pitches in the cells",
           P["pitches_2"].median(), np.nan, n, hitters)
    weights = P["pitches_2"].to_numpy(float)

    # 1. payoff per 10-point cut beyond expected, unweighted (the number
    #    the README has always quoted) and weighted by the second period's
    #    pitches in the cells (a 13-pitch pair and a 200-pitch pair no
    #    longer count the same)
    for m in OUTCOMES:
        ok = P["change_" + m].notna() & P[m + "_1"].notna()
        Q = P[ok]
        beta, se = ols(Q["change_" + m], [Q["fix"], Q["leak_excess_1"], Q[m + "_1"]],
                       Q["batter"].to_numpy())
        record(kind, m, "per 10-pt cut beyond expected", -0.1 * beta[1], 0.1 * se[1], len(Q),
               Q["batter"].nunique())
        beta, se = ols(Q["change_" + m], [Q["fix"], Q["leak_excess_1"], Q[m + "_1"]],
                       Q["batter"].to_numpy(), weights=Q["pitches_2"].to_numpy(float))
        record(kind, m, "per 10-pt cut beyond expected, weighted by pitches", -0.1 * beta[1],
               0.1 * se[1], len(Q), Q["batter"].nunique())

    # 2. run accounting
    for m in ("offense_runs", "woba_runs", "xchase_plus"):
        beta, se = ols(P["change_" + m], [P["change_leak_choices"], P["leak_choices_per_600_1"],
                                          P[m + "_1"]], cluster)
        record(kind, m, "per run of leak choices recovered", beta[1], se[1], n, hitters)
        beta, se = ols(P["change_" + m], [P["change_leak_choices"], P["leak_choices_per_600_1"],
                                          P[m + "_1"]], cluster, weights=weights)
        record(kind, m, "per run of leak choices recovered, weighted by pitches", beta[1], se[1],
               n, hitters)

    # 3. does the count check change the payoff?
    Q = P.dropna(subset=["leak_count_gap"])
    beta, se = ols(Q["change_offense_runs"],
                   [Q["fix"], Q["fix"] * Q["leak_count_gap"], Q["leak_count_gap"],
                    Q["leak_excess_1"], Q["offense_runs_1"]], Q["batter"].to_numpy())
    # payoff per 10-pt cut, and how much it moves per +20 pts of xwOBA in the leak's counts
    record(kind, "offense_runs", "count check: payoff at league average in the counts",
           -0.1 * beta[1], 0.1 * se[1], len(Q), Q["batter"].nunique())
    record(kind, "offense_runs", "count check: payoff change per +20 pts xwOBA in the counts",
           -0.1 * beta[2] * 0.020, 0.1 * se[2] * 0.020, len(Q), Q["batter"].nunique())
    P["count_status"] = np.select([P["leak_count_gap"] <= -lr.COUNT_MARGIN,
                                   P["leak_count_gap"] >= lr.COUNT_MARGIN],
                                  ["struggling", "productive"], "average")
    for status, S in P.groupby("count_status"):
        for m in ("offense_runs", "xchase_plus"):
            beta, se = ols(S["change_" + m], [S["fix"], S["leak_excess_1"], S[m + "_1"]],
                           S["batter"].to_numpy())
            record(kind, m, f"per 10-pt cut beyond expected, {status} in the counts",
                   -0.1 * beta[1], 0.1 * se[1], len(S), S["batter"].nunique())

    # groups: change relative to the "as expected" group, first-period levels held fixed
    P["group"] = np.select([P["fix"] <= -GROUP_CUTOFF, P["fix"] >= GROUP_CUTOFF],
                           ["cut more than expected", "chased more than expected"], "as expected")
    for m in OUTCOMES:
        Q = P.dropna(subset=["change_" + m, m + "_1"])
        dummies = [(Q["group"] == g).astype(float) for g in
                   ("cut more than expected", "chased more than expected")]
        beta, se = ols(Q["change_" + m], dummies + [Q["leak_excess_1"], Q[m + "_1"]],
                       Q["batter"].to_numpy())
        for k, g in enumerate(("cut more than expected", "chased more than expected"), start=1):
            Gq = Q[Q["group"] == g]
            record(kind, m, f"group vs as expected: {g}", beta[k], se[k], len(Gq),
                   Gq["batter"].nunique())
    pairs.loc[P.index, "fix"] = P["fix"]
    pairs.loc[P.index, "group"] = P["group"]
    pairs.loc[P.index, "count_status"] = P["count_status"]

summary = pd.DataFrame(summary)
summary["measure_type"] = summary["measure"].map(MEASURE_TYPE).fillna("outcome")

# --------------------------------------------------
# WRITE
# --------------------------------------------------

OUT.mkdir(parents=True, exist_ok=True)
keep = (["kind", "player", "batter", "season_1", "period_1", "season_2", "period_2", "leaks",
         "top_leak", "top_leak_count_group", "pitches_1", "pitches_2", "leak_chase_rate_1",
         "leak_chase_rate_2", "leak_excess_1", "leak_excess_2", "fix", "group",
         "leak_choices_per_600_1", "leak_choices_per_600_2", "leak_count_gap", "count_status"]
        + [f"{m}_{i}" for m in OUTCOMES + ["pa"] for i in (1, 2)]
        + [f"change_{m}" for m in OUTCOMES])
pairs = pairs.dropna(subset=["fix"])
pairs[keep].sort_values(["kind", "season_1", "player"]).to_csv(
    OUT / "leak_backtest_pairs.csv", index=False, float_format="%.4f")
summary.to_csv(OUT / "leak_backtest_summary.csv", index=False, float_format="%.5f")

# --------------------------------------------------
# REPORT
# --------------------------------------------------

latest = int(boards["game_year"].max())
card_file = CLEAN / f"card_players_{latest}.json"
if card_file.exists():
    import json
    card = json.loads(card_file.read_text())["players"]
    mine = leaks[(leaks["game_year"] == latest) & (leaks["period"] == "full")]
    same = total = 0
    for p in card:
        ours = mine[mine["batter"] == p["id"]]
        if p["leaks"]["all"] and len(ours):
            total += 1
            top = p["leaks"]["all"][0]
            same += tuple(ours.iloc[0][lr.LEAK_CELL]) == (top["count_group"], top["pitch_group"],
                                                         top["region"])
    print(f"\n{latest}: the backtest's top leak matches the card's for {same} of {total} hitters.")

S = summary.set_index(["pair_kind", "measure", "test"])
for kind, label in (("season", "Season to next season"), ("half", "First half to second half")):
    n = int(S.loc[(kind, "xchase_plus", "per 10-pt cut beyond expected"), "n_pairs"])
    h = int(S.loc[(kind, "xchase_plus", "per 10-pt cut beyond expected"), "n_hitters"])
    i, s = fits[kind]
    print(f"\n{label}: {n} pairs, {h} hitters")
    print(f"  leak chasing, points above the league: "
          f"{S.loc[(kind, 'leak_excess', 'first period mean'), 'value'] * 100:.1f} -> "
          f"{S.loc[(kind, 'leak_excess', 'second period mean'), 'value'] * 100:.1f} "
          f"(next = {i * 100:+.1f} + {s:.2f} x first)")
    noise = S.loc[(kind, "leak_excess", "noise share of the fix (binomial / var)"), "value"]
    med = S.loc[(kind, "leak_excess", "median second-period pitches in the cells"), "value"]
    print(f"  the fix is {noise:.0%} coin-flip noise (median {med:.0f} second-period pitches "
          "in the cells), so the slopes below are attenuated")
    print("  per 10-point cut beyond expected (unweighted | weighted by pitches):")
    for m, lab, k, unit in [("offense_runs", "offense (xwOBA)", 1, "runs / 600 PA"),
                            ("woba_runs", "offense (wOBA)", 1, "runs / 600 PA"),
                            ("k_rate", "K%", 100, "pts"),
                            ("zone_swing_rate", "zone swing rate", 100, "pts"),
                            ("xchase_plus", "xChase+", 1, "pts"),
                            ("bb_rate", "BB%", 100, "pts"),
                            ("far_off_chase_rate", "far-off chase rate", 100, "pts")]:
        r = S.loc[(kind, m, "per 10-pt cut beyond expected")]
        w = S.loc[(kind, m, "per 10-pt cut beyond expected, weighted by pitches")]
        tag = "  (accounting: built from the same swings)" if MEASURE_TYPE[m] == "accounting" else ""
        print(f"    {lab:20s} {r['value'] * k:+6.2f} ± {r['se'] * k:4.2f} | "
              f"{w['value'] * k:+6.2f} ± {w['se'] * k:4.2f} {unit}{tag}")
    r = S.loc[(kind, "offense_runs", "per run of leak choices recovered")]
    w = S.loc[(kind, "offense_runs", "per run of leak choices recovered, weighted by pitches")]
    print(f"  offense runs per run of leak choices recovered: {r['value']:+.2f} ± {r['se']:.2f} "
          f"(weighted {w['value']:+.2f} ± {w['se']:.2f})")
    r = S.loc[(kind, "xchase_plus", "per run of leak choices recovered")]
    print(f"  xChase+ per run of leak choices recovered: {r['value']:+.2f} ± {r['se']:.2f} "
          f"(the season scale is about 2.7 points per run: an identity, not a payoff)")
    r = S.loc[(kind, "offense_runs", "count check: payoff change per +20 pts xwOBA in the counts")]
    print(f"  payoff change per +20 pts xwOBA in the leak's counts: {r['value']:+.2f} ± {r['se']:.2f} runs")
    for status in ("struggling", "average", "productive"):
        r = S.loc[(kind, "offense_runs", f"per 10-pt cut beyond expected, {status} in the counts")]
        print(f"    {status:10s} in the counts ({int(r['n_pairs']):4d} pairs): "
              f"{r['value']:+.2f} ± {r['se']:.2f} runs per 10-pt cut")
print(f"\nWrote leak_backtest_pairs.csv and leak_backtest_summary.csv to "
      f"{OUT.relative_to(PROJECT_DIR)}/")

# --------------------------------------------------
# FIGURE: which direction the payoff comes from
#
# Every pair as a dot: the fix (next period's leak chasing against what
# the first predicted; negative = cut more) against the change in xwOBA
# offense. The three groups' markers are the summary's adjusted changes
# against the "as expected" group, first-period levels held fixed, drawn
# at each group's mean fix. "As expected" sits at zero by construction.
# --------------------------------------------------

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from stable_png import font_missing, no_font_line, png_tally, save_png  # noqa: E402

FIG_DIR = XCHASE / "figures"
FIG_FONT = ["Avenir Next", "Helvetica Neue", "Arial", "DejaVu Sans"]
# Without the figure's font (it ships with macOS) the CSVs above are
# written and the figure is left as committed, unless --any-font is given.
SKIP_FIGURE = font_missing(FIG_FONT[0]) and "--any-font" not in sys.argv[1:]
if SKIP_FIGURE:
    print(no_font_line(FIG_FONT[0], "leak_fix_direction.png not drawn (the CSVs are written)"))
FIG_THEMES = {
    "light": {"surface": "#fcfcfb", "ink": "#0b0b0b", "ink2": "#52514e", "muted": "#898781",
              "grid": "#e1e0d9", "axis": "#c3c2b7", "dots": "#c3c2b7",
              "blue": "#2a78d6", "red": "#e34948"},
    "dark": {"surface": "#1a1a19", "ink": "#ffffff", "ink2": "#c3c2b7", "muted": "#898781",
             "grid": "#2c2c2a", "axis": "#383835", "dots": "#4a4a47",
             "blue": "#3987e5", "red": "#e66767"},
}
GROUP_STYLE = [("cut more than expected", "blue", "Cut more\nthan predicted"),
               ("as expected", "muted", "As predicted"),
               ("chased more than expected", "red", "Chased more\nthan predicted")]

for mode, th in ([] if SKIP_FIGURE else FIG_THEMES.items()):
    plt.rcParams.update({"font.family": "sans-serif",
                         "font.sans-serif": FIG_FONT,
                         "figure.facecolor": th["surface"], "axes.facecolor": th["surface"],
                         "savefig.facecolor": th["surface"], "text.color": th["ink"],
                         "axes.labelcolor": th["ink2"], "xtick.color": th["ink2"],
                         "ytick.color": th["ink2"], "axes.edgecolor": th["axis"],
                         "axes.unicode_minus": True})
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.9), dpi=200, sharey=True)
    for ax, (kind, title) in zip(axes, [("season", "Season to next season"),
                                        ("half", "First half to second half")]):
        P = pairs[pairs["kind"] == kind]
        ax.scatter(P["fix"] * 100, P["change_offense_runs"], s=8, color=th["dots"], lw=0,
                   alpha=0.8, zorder=1)
        ax.axhline(0, color=th["axis"], lw=0.8, zorder=2)
        ax.axvline(0, color=th["axis"], lw=0.8, zorder=2)
        for group, color, label in GROUP_STYLE:
            G = P[P["group"] == group]
            if G.empty:
                continue
            xm = G["fix"].mean() * 100
            if group == "as expected":
                v, se = 0.0, np.nan
            else:
                r = S.loc[(kind, "offense_runs", f"group vs as expected: {group}")]
                v, se = r["value"], r["se"]
            ax.errorbar(xm, v, yerr=None if np.isnan(se) else se, fmt="o", color=th[color],
                        ms=7, capsize=4, lw=1.6, zorder=5)
            text = label if np.isnan(se) else f"{label}\n{v:+.1f} ± {se:.1f} runs"
            offset, ha, va = {"blue": ((-10, 10), "right", "bottom"),
                              "muted": ((0, 12), "center", "bottom"),
                              "red": ((10, -12), "left", "top")}[color]
            ax.annotate(text, (xm, v), xytext=offset, textcoords="offset points", ha=ha, va=va,
                        fontsize=8.5, color=th[color], fontweight="bold", zorder=6)
        ax.set_xlim(-45, 45)
        ax.set_ylim(-45, 45)
        ax.set_title(f"{title}  ({len(P):,} pairs)", fontsize=11, color=th["ink"], loc="left")
        ax.set_xlabel("Leak chasing, points vs what the first period predicted (negative = cut more)",
                      fontsize=9)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.grid(True, color=th["grid"], lw=0.6, zorder=0)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Change in offense, runs per 600 PA (xwOBA)", fontsize=9)
    fig.suptitle("Where the payoff comes from: mostly runs not lost", x=0.01, ha="left",
                 fontsize=13, fontweight="bold", color=th["ink"])
    fig.text(0.01, 0.915, "Markers: each group's change in offense against the as-predicted group, "
             "first-period levels held fixed (± 1 SE). Dots: every hitter pair.",
             fontsize=8.5, color=th["muted"])
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / ("leak_fix_direction.png" if mode == "light" else "leak_fix_direction_dark.png")
    save_png(fig, out, dpi=200)
    plt.close(fig)
if not SKIP_FIGURE:
    print(f"Drew leak_fix_direction.png and leak_fix_direction_dark.png in "
          f"{FIG_DIR.relative_to(PROJECT_DIR)}/ ({png_tally()})")
