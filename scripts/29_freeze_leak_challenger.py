"""
Step 29: a challenger to the leak target line, frozen beside the
pre-registered one before any 2027 pitch.

Step 19 froze a prediction for every 2026 card's leaks with one line,

    next = intercept + slope x this season's leak excess

(excess: chases above the league's on the same pitches, per pitch in the
hitter's leak cells). On the 756 season pairs of step 16 that line misses
in a pattern: it predicts too much for hitters with few leak pitches and
too little for hitters who chase a lot far off the plate. This step asks
whether a slightly richer form does better, freezes the one that does,
and writes down now how 2027 will decide between them.

NOTHING ON THE CARDS CHANGES. The cards keep the line's targets for 2027,
the file of step 19 is not touched, and step 20's pass criterion is about
the line alone. This is a second prediction beside the first.

THE CANDIDATES
  x is this season's leak excess, n the leak pitches it was measured on,
  f the hitter's far-off chase rate (swings at tracked pitches more than
  0.35 ft outside the zone) minus the league's the same season. The
  league is taken out because its own rate moves: 19.3% in 2025, 21.8% in
  2026, when Statcast's box became the shorter ABS box.

    line               a + b x                      2 fitted numbers
    reliability        a + b w x                    3
    far_off            a + b x + c f                3
    reliability_far    a + b w x + c f              4
    empirical_bayes    a + w x + (1 - w) c f        3

  with w = n / (n + k). k is the number of leak pitches at which half of
  the excess is believed, fit on a grid (K_GRID) with the rest. The last
  one is the empirical Bayes form: a hitter's own number and what their
  overall chasing implies, weighted by how many pitches stand behind the
  first; a then takes out what every leak loses for having been picked as
  a worst spot. All are fit by plain least squares, the way step 16 fits
  the line, so the form is the only thing that differs.

  These five are the whole list. They and the rule below were settled
  before the five were first scored, in a scratch run, and written up
  here after it, so no dated record shows that order. They were not
  blind either: an earlier look at the same pairs had shown that a
  sample-size term and the far-off rate each helped. So the form, like
  the line itself, was chosen on 2021 to 2026, and the intervals below do
  not count that choice.

HOW ONE IS CHOSEN
  forward     each season's pairs predicted from earlier pairs only
              (first seasons 2022 to 2025; the 2021 pairs have none)
  left out    each season's pairs predicted from all the others
  Both are scored by mean squared error in points, weighted by
  the next season's pitches in the cells and unweighted. Intervals
  resample whole hitters.

  A challenger is eligible if its weighted forward error is below the
  line's with a 95% interval clear of zero and it is also below the line
  on the other three scores. Of the eligible, those whose weighted
  forward error can't be told from the lowest (95% interval of the
  difference includes zero) are kept, then the fewest fitted numbers
  wins, then the lowest error.

THE 80% INTERVAL
  prediction +- 1.2816 x sqrt(v0 + v1 / n). v0 and v1 come from the
  fitted pairs' squared misses regressed on 1 / n (neither below zero),
  scaled up for the numbers fitted. It covers next season's MEASURED
  excess, coin flips included, for a hitter who qualifies and sees 10 or
  more pitches in the same cells. The n is this season's, since next
  season's is not known. Coverage is checked forward, and on the four
  earlier frozen files.

THE 2027 RULE (written 2026-12-21, before any 2027 pitch)
  Applied once, when the 2027 regular season is complete; a run on part
  of the season decides nothing. Scored on exactly the hitters step 20
  scores (qualified in 2027, 10 or more pitches in the frozen cells), on
  step 20's own actual excess. The challenger replaces the line for the
  cards' targets from 2028 on only if
    1. its squared error, weighted by 2027 pitches in the cells, is below
       the line's, and the 80% interval of the difference (RULE_INTERVAL;
       hitters resampled RULE_DRAWS times) is wholly below zero; and
    2. its unweighted squared error is also below the line's.
  Otherwise it is dropped, a near miss included: the line keeps the job
  and the challenger is not carried to another season. If it wins, the
  same form is refit through 2027. Step 20's criterion on the line is a
  separate question; this rule doesn't read it and can't change it.

  The rule was written before 2027 but after seeing 2021 to 2026, and its
  80% was set with those seasons in view: one season is about 160
  hitters, too few to ask for 95%. It was written before it was tried on
  the earlier files, and its two conditions were not changed after; the
  sentence that it is applied once was added the same day. The report
  gives what it would have said in each earlier season and how often it
  would pass.

MODES
  (default)          the comparison, the four retrospective scores, and
                     the frozen file: written once, afterwards only
                     checked, as in step 19. It refuses to write when the
                     pitch file holds 2027 pitches. A check rebuilds the
                     inputs and the arithmetic of every row; a refit that
                     has drifted because the pairs were repriced is
                     reported and changes nothing.
  --score            apply the 2027 rule. Run step 20 first: its
                     leak_scores_2027.csv is where the actual excess is
                     read, so both predictions are scored on one number.
  --score --season Y for Y from 2022 to 2025: the same rule on step 19's
                     retrospective file, with the frozen form fit only on
                     pairs that end by Y. Printed, not written.
  --freeze-date, --commit   the stamps (default: today, this checkout)

OUTPUTS, in results/xchase/coaching/
  leak_challenger_2026.csv      frozen: one row per 2026 hitter with leaks
                                in leak_predictions_2026.csv
  leak_challenger_backtest.csv  every number the report quotes
  leak_challenger.md            the report
  leak_challenger_score_2027.csv   written by --score once 2027 is in

Run after steps 16, 19 and 20 (20 on the retrospective files). Nothing
downstream reads these files.
"""

import argparse
from datetime import date
import io
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
CLEAN = PROJECT_DIR / "data" / "cleaned"
OUT = PROJECT_DIR / "results" / "xchase" / "coaching"

SEASON = 2026                    # the season frozen here
FIRST_SEASON = 2021
FAR_OFF_FT = 0.35                # steps 16 and 20
RETROSPECTIVE = (2022, 2023, 2024, 2025)
LEAK_CELL = ["count_group", "pitch_group", "region"]

FORMS = {"line": 2, "reliability": 3, "far_off": 3, "reliability_far": 4, "empirical_bayes": 3}
FORM_LABELS = {"line": "The line (step 19)", "reliability": "Excess shrunk by leak pitches",
               "far_off": "Line plus far-off chase rate",
               "reliability_far": "Both", "empirical_bayes": "Empirical Bayes"}
SHRUNK = ("reliability", "reliability_far", "empirical_bayes")   # the forms with a k
K_GRID = np.arange(0.0, 305.0, 5.0)
FROZEN_FORM = "empirical_bayes"  # what the rule chose on 2026-12-21
Z80 = 1.2816
DRAWS = 10000                    # bootstrap draws for the comparison
PASS_SEASONS = 2000              # made-up seasons for how often the rule passes
SEED = 29

# The 2027 rule (see the docstring). Do not change these once a season
# has been scored out of sample; ci_checks.py pins them.
RULE_INTERVAL = 0.80
RULE_DRAWS = 10000
RULE_SEED = 2027

STAMPS = ["freeze_date", "made_from_commit"]


# --------------------------------------------------
# FIT AND PREDICT
# --------------------------------------------------
# rows: a frame with excess, pitches, far_off (minus the league's) and,
# to fit, target. All rates are fractions, not points.

def _parts(form, rows, k):
    """(what enters with a coefficient of 1, the fitted columns)."""

    x = rows["excess"].to_numpy(float)
    f = rows["far_off"].to_numpy(float)
    n = rows["pitches"].to_numpy(float)
    w = n / (n + k)
    one, zero = np.ones(len(x)), np.zeros(len(x))
    if form == "line":
        return zero, [one, x]
    if form == "reliability":
        return zero, [one, w * x]
    if form == "far_off":
        return zero, [one, x, f]
    if form == "reliability_far":
        return zero, [one, w * x, f]
    if form == "empirical_bayes":
        return w * x, [one, (1 - w) * f]
    raise ValueError(f"no form named {form}")


def _need(rows, columns):
    bad = [c for c in columns if not np.isfinite(rows[c].to_numpy(float)).all()]
    if bad:
        raise SystemExit(f"Missing values in {', '.join(bad)}; nothing is fit or predicted on a gap.")
    if (rows["pitches"].to_numpy(float) <= 0).any():
        raise SystemExit("A row with no leak pitches cannot be fit or predicted.")


def fit(form, rows, weights=None):
    """Least squares over the pairs in rows, k from the grid. Returns the
    model: form, k, coefficients, v0 and v1 of the interval."""

    _need(rows, ["excess", "pitches", "far_off", "target"])
    if len(rows) <= FORMS[form] + 2:
        raise SystemExit(f"{len(rows)} pairs are too few to fit {form}.")
    y = rows["target"].to_numpy(float)
    root = np.sqrt(np.ones(len(y)) if weights is None else np.asarray(weights, float))
    best = None
    for k in (K_GRID if form in SHRUNK else [0.0]):
        offset, X = _parts(form, rows, k)
        X = np.column_stack(X)
        beta = np.linalg.lstsq(X * root[:, None], (y - offset) * root, rcond=None)[0]
        miss = y - offset - X @ beta
        sse = float(((miss * root) ** 2).sum())
        if best is None or sse < best[0] - 1e-15:
            best = (sse, float(k), beta, miss)
    _, k, beta, miss = best
    v0, v1 = spread(miss, rows["pitches"].to_numpy(float), FORMS[form])
    return {"form": form, "k": k, "beta": [float(b) for b in beta], "v0": v0, "v1": v1}


def spread(miss, pitches, fitted):
    """v0 and v1 of var(miss) = v0 + v1 / pitches, neither below zero."""

    sq = np.asarray(miss, float) ** 2 * len(miss) / (len(miss) - fitted)
    X = np.column_stack([np.ones(len(sq)), 1.0 / np.asarray(pitches, float)])
    v0, v1 = np.linalg.lstsq(X, sq, rcond=None)[0]
    if v1 < 0:
        v0, v1 = sq.mean(), 0.0
    elif v0 < 0:
        v0, v1 = 0.0, (sq * X[:, 1]).sum() / (X[:, 1] ** 2).sum()
    return float(v0), float(v1)


def predict(model, rows):
    _need(rows, ["excess", "pitches", "far_off"])
    offset, X = _parts(model["form"], rows, model["k"])
    return offset + np.column_stack(X) @ np.asarray(model["beta"])


def half_width(model, rows):
    """Half the 80% interval."""

    return Z80 * np.sqrt(model["v0"] + model["v1"] / rows["pitches"].to_numpy(float))


def rounded(model):
    """The model as the frozen file states it, so a row can be redone by hand."""

    return {**model, "beta": [round(b, 4) for b in model["beta"]],
            "v0": round(model["v0"], 6), "v1": round(model["v1"], 5)}


# --------------------------------------------------
# SCORING
# --------------------------------------------------

def folds(rows, scheme):
    """[(train mask, test mask)] by first season. forward trains on pairs
    that had ended when the scored season's leaks were known."""

    s = rows["season"].to_numpy()
    out = []
    for season in sorted(set(s)):
        train = (s < season) if scheme == "forward" else (s != season)
        if train.any():
            out.append((train, s == season))
    return out


def out_of_fold(form, rows, scheme, weights=None):
    """Predictions and interval half-widths for rows no model was fit on
    (nan where a scheme has nothing to fit on)."""

    pred, half = np.full(len(rows), np.nan), np.full(len(rows), np.nan)
    for train, test in folds(rows, scheme):
        m = fit(form, rows[train], None if weights is None else weights[train])
        pred[test], half[test] = predict(m, rows[test]), half_width(m, rows[test])
    return pred, half


def hitter_draws(batters, draws, seed):
    """(index of each row's hitter, how often each draw takes each hitter)."""

    ids, inverse = np.unique(np.asarray(batters), return_inverse=True)
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=draws)
    return inverse, counts


def gain(actual, challenger, line, weights, batters, interval=0.95, draws=None, seed=SEED):
    """The challenger's weighted mean squared error minus the line's, in
    squared points (negative: the challenger is closer), with an interval
    from resampling whole hitters."""

    actual, w = np.asarray(actual, float), np.asarray(weights, float)
    d = w * ((actual - challenger) ** 2 - (actual - line) ** 2) * 1e4
    inverse, counts = hitter_draws(batters, draws or DRAWS, seed)
    top, bottom = np.bincount(inverse, d), np.bincount(inverse, w)
    tail = (1 - interval) / 2
    low, high = np.quantile((counts @ top) / (counts @ bottom), [tail, 1 - tail])
    return float(d.sum() / w.sum()), float(low), float(high)


def error(actual, predicted, weights):
    return float(np.average((np.asarray(actual) - predicted) ** 2, weights=weights) * 1e4)


def coin_flip_floor(rate, pitches, weights):
    """The squared error (points) left if every hitter's true rate were
    known: the binomial variance of the chase rate over their pitches."""

    rate, n = np.asarray(rate, float), np.asarray(pitches, float)
    return float(np.average(rate * (1 - rate) / n, weights=weights) * 1e4)


def choose(scores, tied_with_best):
    """The rule of HOW ONE IS CHOSEN. scores: {form: {"forward weighted":
    (value, low, high), and the other three}} as gains on the line.
    tied_with_best(form, best): is the form's weighted forward error within
    noise of the best's? Returns (choice or "line", the eligible forms)."""

    eligible = [f for f, s in scores.items()
                if s["forward weighted"][2] < 0 and all(v[0] < 0 for v in s.values())]
    if not eligible:
        return "line", []
    error_of = lambda f: scores[f]["forward weighted"][0]
    best = min(eligible, key=error_of)
    kept = [f for f in eligible if f == best or tied_with_best(f, best)]
    return min(kept, key=lambda f: (FORMS[f], error_of(f))), eligible


def verdict(actual, challenger, line, pitches, batters):
    """THE 2027 RULE. Returns the numbers and "replace" (True: the
    challenger takes the cards' targets from the next season on)."""

    value, low, high = gain(actual, challenger, line, pitches, batters, interval=RULE_INTERVAL,
                            draws=RULE_DRAWS, seed=RULE_SEED)
    even = np.ones(len(np.asarray(actual)))
    plain = error(actual, challenger, even) - error(actual, line, even)
    return {"weighted_gain": value, "low": low, "high": high, "unweighted_gain": plain,
            "replace": bool(value < 0 and high < 0 and plain < 0)}


def pass_rate(scored, true_gain=None, hitters=160, seasons=None, draws=400, seed=SEED):
    """How often the rule passes on made-up seasons of `hitters` drawn from
    the scored rows. true_gain=0 first takes the average gain out of every
    row, so it gives the rate for a challenger that is no better."""

    a, n = scored["actual"].to_numpy(), scored["pitches_next"].to_numpy(float)
    d = ((a - scored["challenger"]) ** 2 - (a - scored["line"]) ** 2).to_numpy() * 1e4
    plain = d.copy()
    if true_gain is not None:
        d = d - np.average(d, weights=n) + true_gain
        plain = plain - plain.mean() + true_gain
    seasons = seasons or PASS_SEASONS
    rng = np.random.default_rng(seed)
    tail, passed = (1 - RULE_INTERVAL) / 2, 0
    for _ in range(seasons):
        i = rng.integers(0, len(d), hitters)
        counts = rng.multinomial(hitters, np.full(hitters, 1 / hitters), size=draws)
        w = n[i]
        boot = (counts @ (w * d[i])) / (counts @ w)
        passed += np.quantile(boot, 1 - tail) < 0 and plain[i].mean() < 0
    return passed / seasons


def quartile_misses(rows, by, predictions):
    """Mean of actual minus predicted (points) by quartile of `by`, with
    clustered standard errors and the error coin flips alone would leave."""

    group = pd.qcut(rows[by], 4, labels=False).to_numpy()
    out = []
    for q in range(4):
        m = group == q
        flips = rows["next_rate"][m] * (1 - rows["next_rate"][m]) / rows["pitches_next"][m]
        row = {"by": by, "quartile": q + 1, "n": int(m.sum()), "mean": rows[by][m].mean(),
               "coin_flips": float(np.sqrt(flips.sum()) / m.sum() * 100)}
        for name, p in predictions.items():
            miss = (rows["target"].to_numpy() - p)[m] * 100
            per = np.bincount(np.unique(rows["batter"].to_numpy()[m], return_inverse=True)[1],
                              miss - miss.mean())
            row[name], row[name + "_se"] = miss.mean(), float(np.sqrt((per ** 2).sum()) / m.sum())
        out.append(row)
    return out


# --------------------------------------------------
# LOAD
# --------------------------------------------------

def far_off_rates():
    """({(season, batter): far-off chase rate}, {season: the league's}),
    as steps 16 and 20 measure it, and the latest season in the file."""

    path = CLEAN / "baseline_chase_pitches.parquet"
    latest = int(pd.read_parquet(path, columns=["game_year"])["game_year"].max())
    d = pd.read_parquet(path, columns=["batter", "game_year", "is_swing"],
                        filters=[("is_analyzable", "==", 1), ("is_outside_zone", "==", 1),
                                 ("distance_outside_zone", ">", FAR_OFF_FT),
                                 ("game_year", "<=", SEASON)])
    missing = set(range(FIRST_SEASON, SEASON + 1)) - set(d["game_year"])
    if missing:
        raise SystemExit(f"No far-off pitches in {sorted(missing)}; run steps 02 and 03 for every season.")
    return (d.groupby(["game_year", "batter"])["is_swing"].mean(),
            d.groupby("game_year")["is_swing"].mean(), latest)


def season_pairs(own, league, path=None):
    """Step 16's season pairs through SEASON, with the names used here."""

    p = pd.read_csv(path or OUT / "leak_backtest_pairs.csv")
    p = p[(p["kind"] == "season") & (p["season_2"] <= SEASON)].reset_index(drop=True)
    if p.empty:
        raise SystemExit("leak_backtest_pairs.csv has no season pairs; run step 16.")
    on_file = p["far_off_chase_rate_1"].to_numpy(float)
    today = own.reindex(pd.MultiIndex.from_frame(p[["season_1", "batter"]])).to_numpy(float)
    if not (np.abs(on_file - today) <= 0.0001).all():
        raise SystemExit("The far-off chase rates in leak_backtest_pairs.csv are not the ones in the "
                         "pitch file; run step 16 again.")
    return pd.DataFrame({
        "batter": p["batter"], "player": p["player"], "season": p["season_1"],
        "season_next": p["season_2"], "excess": p["leak_excess_1"], "pitches": p["pitches_1"],
        "far_off": on_file - p["season_1"].map(league).to_numpy(),
        "far_off_rate": on_file, "target": p["leak_excess_2"], "pitches_next": p["pitches_2"],
        "next_rate": p["leak_chase_rate_2"]})


def read_scores(season, folder=None):
    """Step 20's scored hitters for a frozen season: its actual excess, the
    line's prediction, and the inputs a challenger needs."""

    path = Path(folder or OUT) / f"leak_scores_{season + 1}.csv"
    if not path.exists():
        raise SystemExit(f"{path.name} is missing: run step 20 --season {season} first.")
    s = pd.read_csv(path)
    if s["batter"].duplicated().any() or set(s["season"]) != {season} or set(s["period"]) != {"full"}:
        raise SystemExit(f"{path.name} is not one row per hitter for the whole of {season + 1}.")
    return pd.DataFrame({
        "batter": s["batter"], "player": s["player"], "excess": s[f"excess_{season}"],
        "pitches": s[f"pitches_{season}"], "far_off_rate": s["far_off_chase_rate_1"],
        "line": s[f"predicted_excess_{season + 1}"], "actual": s[f"actual_excess_{season + 1}"],
        "pitches_next": s[f"pitches_{season + 1}"]})


def retrospective(season, pairs, league, form=FROZEN_FORM):
    """An earlier frozen file scored by the 2027 rule, the challenger fit
    only on pairs that end by that season."""

    s = read_scores(season)
    s["far_off"] = s["far_off_rate"] - league[season]
    model = fit(form, pairs[pairs["season_next"] <= season])
    s["challenger"], s["half"] = predict(model, s), half_width(model, s)
    return s, verdict(s["actual"], s["challenger"], s["line"], s["pitches_next"], s["batter"])


# --------------------------------------------------
# THE FROZEN FILE
# --------------------------------------------------

def frozen_rows(incumbent, own, league, model):
    """One row per hitter with leaks in step 19's file: its excess, pitches
    and prediction as they are, the far-off rate, and the challenger's."""

    h = incumbent[(incumbent["row"] == "hitter") & (incumbent["leaks"] > 0)].copy()
    cells = (incumbent[incumbent["row"] != "hitter"].sort_values(["batter", "row"])
             .assign(cell=lambda d: d[LEAK_CELL].agg(" / ".join, axis=1))
             .groupby("batter")["cell"].agg("; ".join))
    line = h["line_intercept"] + h["line_slope"] * h[f"excess_{SEASON}"]
    if ((line - h[f"predicted_excess_{SEASON + 1}"]).abs() > 0.0002).any():
        raise SystemExit("leak_predictions_2026.csv: a prediction is not its own line.")
    rate = own.reindex([(SEASON, b) for b in h["batter"]]).to_numpy(float).round(4)
    rows = pd.DataFrame({
        "season": SEASON, f"rank_{SEASON}": h[f"rank_{SEASON}"], "player": h["player"],
        "batter": h["batter"], "leaks": h["leaks"].astype(int), "leak_cells": h["batter"].map(cells),
        f"pitches_{SEASON}": h[f"pitches_{SEASON}"].astype(int),
        f"league_rate_{SEASON}": h[f"league_rate_{SEASON}"], f"excess_{SEASON}": h[f"excess_{SEASON}"],
        f"far_off_chase_rate_{SEASON}": rate,
        f"league_far_off_chase_rate_{SEASON}": round(float(league[SEASON]), 4),
        f"line_predicted_excess_{SEASON + 1}": h[f"predicted_excess_{SEASON + 1}"]})
    rows["form"] = model["form"]
    rows["intercept"], rows["far_off_coefficient"] = model["beta"]
    rows["shrink_pitches"] = model["k"]
    rows["interval_v0"], rows["interval_v1"] = model["v0"], model["v1"]
    return with_predictions(rows)


def frozen_model(rows):
    """The model written on the rows of the frozen file."""

    first = rows.iloc[0]
    return {"form": first["form"], "k": float(first["shrink_pitches"]),
            "beta": [float(first["intercept"]), float(first["far_off_coefficient"])],
            "v0": float(first["interval_v0"]), "v1": float(first["interval_v1"])}


def with_predictions(rows):
    """The challenger's columns, from the inputs and the model on the rows."""

    model = frozen_model(rows)
    inputs = pd.DataFrame({
        "excess": rows[f"excess_{SEASON}"].to_numpy(float),
        "pitches": rows[f"pitches_{SEASON}"].to_numpy(float),
        "far_off": (rows[f"far_off_chase_rate_{SEASON}"]
                    - rows[f"league_far_off_chase_rate_{SEASON}"]).to_numpy(float)})
    p, half = predict(model, inputs), half_width(model, inputs)
    rows = rows.copy()
    rows["weight_on_own_excess"] = inputs["pitches"].to_numpy() / (inputs["pitches"].to_numpy() + model["k"])
    rows[f"challenger_predicted_excess_{SEASON + 1}"] = p
    rows["low_80"], rows["high_80"] = p - half, p + half
    return rows


def frozen_problems(frozen, fresh):
    """What no longer holds in the frozen file: its inputs against step
    19's file and today's pitches (fresh), its predictions against its own
    model. Empty when the freeze reproduces."""

    out = []
    if list(frozen["batter"]) != list(fresh["batter"]):
        return ["the hitters are not the ones with leaks in leak_predictions_2026.csv"]
    for c in ("form", "shrink_pitches", "intercept", "far_off_coefficient", "interval_v0", "interval_v1"):
        if frozen[c].nunique() != 1:
            out.append(f"{c} is not one value for the whole file")
    if out:
        return out
    if not (frozen["leak_cells"] == fresh["leak_cells"]).all():
        out.append("some leak cells are not step 19's")
    own_model = with_predictions(frozen)
    line, new = f"line_predicted_excess_{SEASON + 1}", f"challenger_predicted_excess_{SEASON + 1}"
    for other, columns in ((fresh, [f"pitches_{SEASON}", f"excess_{SEASON}", line,
                                    f"far_off_chase_rate_{SEASON}", f"league_far_off_chase_rate_{SEASON}"]),
                           (own_model, [new, "low_80", "high_80"])):
        for c in columns:
            bad = ~((frozen[c].astype(float) - other[c].astype(float)).abs() <= 0.00015)
            if bad.any():
                out.append(f"{int(bad.sum())} rows have a different {c}")
    return out


def head_commit(out_file):
    def git(*a):
        return subprocess.run(["git", *a], cwd=PROJECT_DIR, capture_output=True, text=True)

    sha = git("rev-parse", "--short", "HEAD")
    if sha.returncode != 0:
        raise SystemExit("Not a git checkout; pass --commit.")
    changed = git("status", "--porcelain", "--untracked-files=no", "--", ".",
                  f":(exclude){out_file.relative_to(PROJECT_DIR)}").stdout.strip()
    return sha.stdout.strip() + ("-dirty" if changed else "")


# --------------------------------------------------
# THE COMPARISON
# --------------------------------------------------

SCORES = [("forward", "weighted"), ("forward", "unweighted"),
          ("left out", "weighted"), ("left out", "unweighted")]


def compare(pairs, seasons=None, fit_weights=None):
    """Every form out of fold. Returns predictions, half-widths, the gains
    on the line, the errors, the floors and the choice. seasons limits the
    first seasons that are SCORED (the last-pair check)."""

    n = pairs["pitches_next"].to_numpy(float)
    preds, halves = {}, {}
    for scheme in ("forward", "left out"):
        for form in FORMS:
            preds[form, scheme], halves[form, scheme] = out_of_fold(form, pairs, scheme, fit_weights)
    in_scope = np.ones(len(pairs), bool) if seasons is None else pairs["season"].isin(seasons).to_numpy()
    gains, errors, floors, sizes = {f: {} for f in FORMS if f != "line"}, {}, {}, {}
    for scheme, weighting in SCORES:
        m = in_scope & np.isfinite(preds["line", scheme])
        t, b = pairs["target"].to_numpy()[m], pairs["batter"].to_numpy()[m]
        w = n[m] if weighting == "weighted" else np.ones(m.sum())
        name = f"{scheme} {weighting}"
        sizes[name] = int(m.sum())
        floors[name] = coin_flip_floor(pairs["next_rate"][m], n[m], w)
        errors["line", name] = error(t, preds["line", scheme][m], w)
        for form in gains:
            p = preds[form, scheme][m]
            errors[form, name] = error(t, p, w)
            gains[form][name] = gain(t, p, preds["line", scheme][m], w, b)

    m = in_scope & np.isfinite(preds["line", "forward"])
    against_best = {}

    def tied(form, best):
        against_best[form, best] = gain(pairs["target"][m], preds[form, "forward"][m],
                                        preds[best, "forward"][m], n[m], pairs["batter"][m])
        return against_best[form, best][1] <= 0

    choice, eligible = choose(gains, tied)
    return {"preds": preds, "halves": halves, "gains": gains, "errors": errors, "floors": floors,
            "sizes": sizes, "choice": choice, "eligible": eligible, "against_best": against_best}


def coverage(actual, predicted, half):
    return float((np.abs(np.asarray(actual) - predicted) <= half).mean())


def evidence(c, pairs, frozen, retro):
    """Everything the report quotes beside the comparison itself."""

    n = pairs["pitches_next"].to_numpy(float)
    line, new = c["preds"]["line", "forward"], c["preds"][FROZEN_FORM, "forward"]
    half = c["halves"][FROZEN_FORM, "forward"]
    by_season, detail, covered = {}, {}, {}
    for s in sorted(set(pairs["season"])):
        m = (pairs["season"] == s).to_numpy() & np.isfinite(line)
        if not m.any():
            continue
        t = pairs["target"].to_numpy()[m]
        by_season[s] = gain(t, new[m], line[m], n[m], pairs["batter"][m])
        detail[s] = {"n": int(m.sum()), "error": error(t, line[m], n[m]),
                     "line": (t - line[m]).mean() * 100, "new": (t - new[m]).mean() * 100}
        covered[s] = coverage(t, new[m], half[m])
    m = np.isfinite(line)
    weighted = compare(pairs, fit_weights=n)
    in_sample = predict(fit("line", pairs), pairs)
    quartiles = []
    for by in ("pitches", "far_off_rate"):
        quartiles += quartile_misses(pairs, by, {"line": c["preds"]["line", "left out"],
                                                 "new": c["preds"][FROZEN_FORM, "left out"],
                                                 "in_sample_line": in_sample})
    pooled = pd.concat([rows for rows, _ in retro.values()], ignore_index=True)
    return {
        "pairs": pairs, "by_season": by_season, "season_detail": detail, "coverage_by_season": covered,
        "coverage": coverage(pairs["target"][m], new[m], half[m]),
        "last": {"gain": by_season[SEASON - 1]}, "quartiles": quartiles,
        "against_reliability": gain(pairs["target"][m], new[m], c["preds"]["reliability", "forward"][m], n[m],
                                    pairs["batter"][m]),
        "without_last": compare(pairs, seasons=range(FIRST_SEASON, SEASON - 1))["choice"],
        "weighted_fit": {"line": weighted["errors"]["line", "forward weighted"], "choice": weighted["choice"],
                         "gain": weighted["gains"][FROZEN_FORM]["forward weighted"]},
        "retro_coverage": coverage(pooled["actual"], pooled["challenger"], pooled["half"]),
        "half": ((frozen["high_80"] - frozen["low_80"]) / 2).to_numpy(),
        "pass_rates": {"average": pass_rate(pooled), "last": pass_rate(retro[max(retro)][0]),
                       "none": pass_rate(pooled, true_gain=0.0)}}


# --------------------------------------------------
# THE REPORT
# --------------------------------------------------

def pct(v):
    return f"{v * 100:.0f}%"


def points(v):
    return f"{v * 100:+.1f}"


def span(v, digits=1):
    return f"{v[0]:+.{digits}f} [{v[1]:+.{digits}f}, {v[2]:+.{digits}f}]"


def report(c, extra, retro, frozen, model, refit):
    """leak_challenger.md. Every sentence that says which way a number
    points is picked by the number."""

    form = model["form"]
    label = FORM_LABELS[form]
    g, e = c["gains"][form], c["errors"]
    fw = "forward weighted"
    cut = -g[fw][0] / e["line", fw]
    b0, b1 = model["beta"]
    line_col, new_col = f"line_predicted_excess_{SEASON + 1}", f"challenger_predicted_excess_{SEASON + 1}"
    shift = (frozen[new_col] - frozen[line_col]) * 100
    L = [f"# A challenger to the leak target line, frozen for {SEASON + 1}", "",
         f"From `scripts/29_freeze_leak_challenger.py`. Step 19 predicts next season's leak excess (chases "
         f"above the league's in a hitter's leak cells, per pitch) with one line. This compares that line with "
         f"four richer forms on step 16's {len(extra['pairs']):,} season pairs and freezes one beside it. The "
         f"cards keep the line's targets for {SEASON + 1}. Every number is in `leak_challenger_backtest.csv`.", "",
         "## The finding", ""]
    clear = g[fw][2] < 0
    better = all(v[0] < 0 for v in g.values())
    L.append(
        f"The frozen form is \"{label}\". Predicting each season from earlier ones, its squared error weighted "
        f"by pitches is {e[form, fw]:.1f} square points against the line's {e['line', fw]:.1f}, a difference of "
        f"{span(g[fw])} ({abs(cut):.0%} {'lower' if cut > 0 else 'higher'}; 95% interval over hitters"
        f"{', clear of zero' if clear else ', which includes zero'}). "
        + ("It is also lower on the other three scores. " if better else "It is not lower on all four scores. ")
        + f"Coin flips alone leave {c['floors'][fw]:.1f}, so it removes "
        f"{-g[fw][0] / (e['line', fw] - c['floors'][fw]):.0%} of the error a perfect forecast could remove.")
    last = extra["last"]
    others = [v for s, v in extra["by_season"].items() if s != SEASON - 1]
    fades = last["gain"][0] > max(v[0] for v in others) and last["gain"][2] >= 0
    L += ["", (f"The gain is not steady. In the newest pair, {SEASON - 1} to {SEASON}, it is "
               f"{span(last['gain'])}, the smallest of the {len(others) + 1} and not clear of zero."
               if fades else f"In the newest pair, {SEASON - 1} to {SEASON}, the difference is {span(last['gain'])}.")
          + f" {SEASON} is also the season Statcast's zone became the shorter ABS box"
          + (", and one pair can't tell the box from an ordinary off year." if fades else
             ", so that pair is the only one that crosses the change."), "",
          "The candidates and the rule for picking one were settled before the five were first scored but written "
          "up after, so no dated record shows that order; an earlier look at the same pairs had already pointed at both ingredients. The form was "
          "chosen on 2021 to 2026, "
          "and the intervals don't count that choice. The season that can test it is 2027.", "",
          "## The five forms", "",
          "`x` is this season's leak excess, `n` the pitches behind it, `w = n / (n + k)`, and `f` the hitter's "
          f"far-off chase rate minus the league's that season. Difference from the line in squared error (square "
          "points, negative is closer), with 95% intervals from resampling hitters.", "",
          "| Form | Fitted numbers | Forward, weighted | Forward, unweighted | Season left out, weighted | "
          "Season left out, unweighted |", "|---|---:|---:|---:|---:|---:|",
          "| " + FORM_LABELS["line"] + " (its error) | 2 | "
          + " | ".join(f"{e['line', f'{a} {b}']:.1f}" for a, b in SCORES) + " |"]
    for f in c["gains"]:
        name = f"**{FORM_LABELS[f]}** (frozen)" if f == form else FORM_LABELS[f]
        L.append(f"| {name} | {FORMS[f]} | "
                 + " | ".join(span(c["gains"][f][f"{a} {b}"]) for a, b in SCORES) + " |")
    L.append("| Coin flips alone (the floor) | | "
             + " | ".join(f"{c['floors'][f'{a} {b}']:.1f}" for a, b in SCORES) + " |")
    L += ["", f"Forward scores {c['sizes'][fw]} pairs (first seasons 2022 to 2025), season-left-out all "
          f"{c['sizes']['left out weighted']}."]
    ineligible = [FORM_LABELS[f] for f in c["gains"] if f not in c["eligible"]]
    L.append("The rule: eligible if the weighted forward gain is clear of zero and the other three point the "
             "same way; then drop any that is clearly behind the best; then the fewest fitted numbers; then the "
             "lowest error. "
             + (f"Not eligible: {', '.join(ineligible)}. " if ineligible else "All four are eligible. ")
             + (f"The rule picks \"{FORM_LABELS[c['choice']]}\", the frozen form."
                if c["choice"] == form else
                f"On today's pairs the rule picks \"{FORM_LABELS[c['choice']]}\", not the frozen form; the "
                "frozen file stands."))
    r = extra["against_reliability"]
    if form == "empirical_bayes" and r[1] <= 0 <= r[2]:
        L.append(f"The choice over \"{FORM_LABELS['reliability']}\" is thin: that form has as many fitted "
                 f"numbers and does without the far-off rate, and the frozen form beats it by only {span(r)}, "
                 "within noise. It was picked on the lower error.")
    early = extra["without_last"]
    L.append(f"Scored without the newest pair, the rule picks \"{FORM_LABELS[early]}\""
             + (" too." if early == form else "."))
    wf = extra["weighted_fit"]
    L += ["", f"The line is fit unweighted, as step 16 fits it, and so are the others. If every form is instead "
          f"fit with next season's pitches as weights, the line's weighted forward error is {wf['line']:.1f}, the "
          f"frozen form's difference is {span(wf['gain'])}, and the rule picks \"{FORM_LABELS[wf['choice']]}\".", "",
          "## By season", "",
          "| Pair | Hitters | Line's error | Frozen form minus line (95%) | Mean miss, line | Mean miss, frozen form |",
          "|---|---:|---:|---:|---:|---:|"]
    for s, v in extra["by_season"].items():
        d = extra["season_detail"][s]
        L.append(f"| {s} to {s + 1} | {d['n']} | {d['error']:.1f} | {span(v)} | {d['line']:+.1f} | {d['new']:+.1f} |")
    L += ["", "Forward and weighted by pitches; the misses are actual minus predicted in points, unweighted.", "",
          "## Where the misses were", "",
          "Mean of actual minus predicted, in points, with each season predicted from the others. `±` is one "
          "standard error clustered by hitter. The last column is the size of miss coin flips alone would leave "
          "in a group that size if the forecast were perfect.", ""]
    for by, title, unit in (("pitches", "First-season leak pitches", "{:.0f}"),
                            ("far_off_rate", "First-season far-off chase rate", "{:.1%}")):
        q = [r_ for r_ in extra["quartiles"] if r_["by"] == by]
        L += [f"| {title} | Mean | Pairs | Line | Frozen form | Coin flips |", "|---|---:|---:|---:|---:|---:|"]
        for r_ in q:
            L.append(f"| Quartile {r_['quartile']} | {unit.format(r_['mean'])} | {r_['n']} | "
                     f"{r_['line']:+.1f} ± {r_['line_se']:.1f} | {r_['new']:+.1f} ± {r_['new_se']:.1f} | "
                     f"{r_['coin_flips']:.1f} |")
        worst = {k: max(abs(r_[k]) for r_ in q) for k in ("line", "new")}
        beyond = [r_["quartile"] for r_ in q if abs(r_["new"]) > 2 * r_["new_se"]]
        L += ["", f"Largest miss: {worst['line']:.1f} points for the line, {worst['new']:.1f} for the frozen form"
              + (". " if worst["new"] < worst["line"] else ", so this split is not improved. ")
              + ("No quartile of the frozen form is more than 2 standard errors off."
                 if not beyond else "Still more than 2 standard errors off: quartile "
                 + ", ".join(map(str, beyond)) + "."), ""]
    L += ["These are the two splits that suggested the extra terms, so a smaller miss here is expected and is "
          "not evidence of its own.", "",
          "## The four earlier frozen files", "",
          "Step 19's retrospective files hold the card leaks a hitter was shown, not step 16's. The form is refit "
          "on pairs that end by the frozen season and scored on step 20's actual excess with the 2027 rule. The "
          "hitters and seasons overlap the pairs above, so this checks the card leaks, not new data. The rule was "
          "written before this table was made; its two conditions were not changed after it.", "",
          "| Frozen | Scored on | Hitters | Difference, weighted (80%) | Difference, unweighted | The rule says | "
          "80% interval covers |", "|---|---|---:|---:|---:|---|---:|"]
    for s, (rows, v) in retro.items():
        L.append(f"| {s} | {s + 1} | {len(rows)} | {span((v['weighted_gain'], v['low'], v['high']))} | "
                 f"{v['unweighted_gain']:+.1f} | {'replace' if v['replace'] else 'drop'} | "
                 f"{pct(coverage(rows['actual'], rows['challenger'], rows['half']))} |")
    wins = sum(v["replace"] for _, v in retro.values())
    kept = [len(rows) for rows, _ in retro.values()]
    L += ["", f"The rule would have passed in {wins} of {len(retro)}.", "",
          f"Only hitters who qualified again and saw 10 or more pitches in the same cells can be scored: "
          f"{min(kept)} to {max(kept)} from each earlier file, against {len(frozen)} frozen here. The pairs above "
          "are cut the same way, so none of this speaks for hitters who dropped out.", "",
          "## The 80% interval", "",
          f"Prediction ± {Z80} x sqrt({model['v0']} + {model['v1']} / n), from the misses of the fitted pairs. "
          f"Forward, it covered {pct(extra['coverage'])} of {c['sizes'][fw]} pairs ("
          + ", ".join(f"{s + 1}: {pct(v)}" for s, v in extra["coverage_by_season"].items())
          + f"), and {pct(extra['retro_coverage'])} of the hitters in the four earlier frozen files. For the "
          f"{SEASON} hitters it runs ± {extra['half'].min() * 100:.0f} to {extra['half'].max() * 100:.0f} points "
          f"(median {np.median(extra['half']) * 100:.0f}), against a typical difference between the two "
          f"predictions of {shift.abs().median():.1f}. It is about the measured excess of a hitter who qualifies "
          "again and sees 10 or more pitches in the same cells.", "",
          "## What is frozen", "",
          f"`leak_challenger_{SEASON}.csv`: {len(frozen)} hitters, frozen {frozen['freeze_date'].iloc[0]} from "
          f"commit {frozen['made_from_commit'].iloc[0]}.", "",
          f"    w = n / (n + {model['k']:.0f})",
          f"    next = {b0 * 100:+.2f} points + w x excess + (1 - w) x {b1:.4f} x (far-off chase rate - league's)", "",
          f"The line on the same hitters: {frozen[line_col].mean() * 100:+.1f} points on average; this: "
          f"{frozen[new_col].mean() * 100:+.1f}. They differ by more than 2 points for "
          f"{int((shift.abs() > 2).sum())} of the {len(frozen)}; the largest gaps are "
          + ", ".join(f"{frozen['player'][i]} ({frozen[line_col][i] * 100:+.1f} by the line, "
                      f"{frozen[new_col][i] * 100:+.1f} by this)"
                      for i in shift.abs().sort_values(ascending=False).index[:3]) + ".", ""]
    if refit != model:
        L += [f"Fit on today's pairs the numbers would be intercept {refit['beta'][0]}, far-off {refit['beta'][1]}, "
              f"k {refit['k']:.0f}: the pairs have been repriced since the freeze. The frozen numbers stand.", ""]
    p = extra["pass_rates"]
    L += ["## How 2027 decides", "",
          "Written before any 2027 pitch, after seeing 2021 to 2026, and applied once, when the 2027 regular "
          "season is complete: a run on part of it decides nothing. On the hitters step 20 scores, with step "
          "20's actual excess, the challenger takes over the cards' targets from 2028 only if its squared error "
          f"weighted by 2027 pitches is below the line's with the {RULE_INTERVAL:.0%} interval of the difference "
          "wholly below zero, and its unweighted error is below the line's too. Otherwise it is dropped. Step "
          "20's pass criterion for the line is separate and unchanged. "
          "`python scripts/29_freeze_leak_challenger.py --score` applies it.", "",
          f"On made-up seasons of 160 hitters drawn from the four earlier files, the rule passes {pct(p['average'])} "
          f"of the time if 2027 is like the four together, {pct(p['last'])} if it is like {SEASON}, and "
          f"{pct(p['none'])} if the form is truly no better. "
          + ("So a real gain of the average size can still be missed in one season, and a drop would not prove "
             "the line is better." if p["average"] < 0.9 else
             "So one season should be enough to see a gain of the average size."), ""]
    return "\n".join(L)


# --------------------------------------------------
# MODES
# --------------------------------------------------

def print_verdict(season, rows, v):
    n = rows["pitches_next"].to_numpy(float)
    print(f"\n{season} predictions scored on {season + 1}: {len(rows)} hitters")
    print(f"  squared error weighted by pitches: line {error(rows['actual'], rows['line'], n):.1f}, "
          f"challenger {error(rows['actual'], rows['challenger'], n):.1f}")
    print(f"  difference {v['weighted_gain']:+.1f}, {RULE_INTERVAL:.0%} interval "
          f"[{v['low']:+.1f}, {v['high']:+.1f}]; unweighted {v['unweighted_gain']:+.1f}")
    print(f"  80% prediction interval covers {coverage(rows['actual'], rows['challenger'], rows['half']):.0%}")
    print("  THE RULE: " + ("replace the line for the cards' targets" if v["replace"]
                            else "drop the challenger; the line keeps the job"))


def score(season):
    if season != SEASON:
        if season not in RETROSPECTIVE:
            raise SystemExit(f"--season is {SEASON} or one of {RETROSPECTIVE}.")
        own, league, _ = far_off_rates()
        rows, v = retrospective(season, season_pairs(own, league), league)
        print("RETROSPECTIVE: the form was chosen with these seasons in view.")
        print_verdict(season, rows, v)
        return
    s = read_scores(SEASON)
    frozen = pd.read_csv(OUT / f"leak_challenger_{SEASON}.csv").set_index("batter")
    rows = score_rows(s, frozen)
    v = verdict(rows["actual"], rows["challenger"], rows["line"], rows["pitches_next"], rows["batter"])
    print_verdict(SEASON, rows, v)
    print(f"  (the rule counts once, on the complete {SEASON + 1} regular season)")
    out = rows[["batter", "player", "pitches_next", "line", "challenger", "half", "actual"]].assign(
        **{f"rule_{k}": value for k, value in v.items()})
    path = OUT / f"leak_challenger_score_{SEASON + 1}.csv"
    out.to_csv(path, index=False, float_format="%.4f", lineterminator="\n")
    print(f"\nWrote {path.name}")


def score_rows(s, frozen):
    """Step 20's scored hitters with the frozen challenger beside them."""

    if not s["batter"].isin(frozen.index).all():
        raise SystemExit("Step 20 scored a hitter who is not in the frozen challenger file.")
    f = frozen.loc[s["batter"]]
    if (np.abs(f[f"excess_{SEASON}"].to_numpy() - s["excess"].to_numpy()) > 0.00015).any() or \
       (np.abs(f[f"line_predicted_excess_{SEASON + 1}"].to_numpy() - s["line"].to_numpy()) > 0.00015).any():
        raise SystemExit("Step 20's file and the frozen challenger file don't hold the same line.")
    new = f[f"challenger_predicted_excess_{SEASON + 1}"].to_numpy()
    return s.assign(challenger=new, half=(f["high_80"] - f["low_80"]).to_numpy() / 2)


def tidy(c, extra, retro):
    """Every quoted number, one per row."""

    out = []

    def add(table, item, measure, value, low=np.nan, high=np.nan, n=np.nan):
        out.append({"table": table, "item": item, "measure": measure, "value": value, "low": low,
                    "high": high, "n": n})

    for (form, name), v in c["errors"].items():
        add("error", form, name, v, n=c["sizes"][name])
    for form, g in c["gains"].items():
        for name, v in g.items():
            add("difference from the line", form, name, *v, n=c["sizes"][name])
    for name, v in c["floors"].items():
        add("coin-flip floor", "floor", name, v, n=c["sizes"][name])
    add("choice", c["choice"], "chosen on all pairs", 1)
    add("choice", extra["without_last"], "chosen without the newest pair", 1)
    add("choice", extra["weighted_fit"]["choice"], "chosen when fit weighted by pitches", 1)
    add("frozen form minus reliability", FROZEN_FORM, "forward weighted", *extra["against_reliability"])
    add("fit weighted by pitches", "line", "forward weighted error", extra["weighted_fit"]["line"])
    add("fit weighted by pitches", FROZEN_FORM, "forward weighted difference", *extra["weighted_fit"]["gain"])
    for s, v in extra["by_season"].items():
        d = extra["season_detail"][s]
        add("by season", f"{s}-{s + 1}", "forward weighted difference", *v, n=d["n"])
        add("by season", f"{s}-{s + 1}", "line's forward weighted error", d["error"], n=d["n"])
        add("by season", f"{s}-{s + 1}", "mean miss, line", d["line"], n=d["n"])
        add("by season", f"{s}-{s + 1}", "mean miss, frozen form", d["new"], n=d["n"])
        add("80% interval", f"{s}-{s + 1}", "forward coverage", extra["coverage_by_season"][s], n=d["n"])
    add("80% interval", "all", "forward coverage", extra["coverage"], n=c["sizes"]["forward weighted"])
    add("80% interval", "all", "coverage on the earlier frozen files", extra["retro_coverage"])
    for r in extra["quartiles"]:
        item = f"{r['by']} quartile {r['quartile']}"
        for k in ("line", "new", "in_sample_line"):
            add("mean miss by quartile", item, {"line": "line, season left out", "new": "frozen form, season left out",
                                                "in_sample_line": "line, in sample"}[k],
                r[k], r[k] - 1.96 * r[k + "_se"], r[k] + 1.96 * r[k + "_se"], r["n"])
        add("mean miss by quartile", item, "coin flips alone", r["coin_flips"], n=r["n"])
    for s, (rows, v) in retro.items():
        add("2027 rule, earlier files", f"{s}-{s + 1}", "weighted difference (80% interval)", v["weighted_gain"],
            v["low"], v["high"], len(rows))
        add("2027 rule, earlier files", f"{s}-{s + 1}", "unweighted difference", v["unweighted_gain"], n=len(rows))
        add("2027 rule, earlier files", f"{s}-{s + 1}", "replace", float(v["replace"]), n=len(rows))
        add("80% interval", f"file {s}", "coverage",
            coverage(rows["actual"], rows["challenger"], rows["half"]), n=len(rows))
    for k, v in extra["pass_rates"].items():
        add("how often the rule passes", k, {"average": "2027 like the four files together", "none": "no true gain",
                                             "last": "2027 like the newest file"}[k], v)
    return pd.DataFrame(out).astype({"n": "Int64"})


def freeze_or_check(args):
    print("Loading...")
    own, league, latest = far_off_rates()
    pairs = season_pairs(own, league)
    incumbent = pd.read_csv(OUT / f"leak_predictions_{SEASON}.csv")

    print("Comparing the forms...")
    c = compare(pairs)
    out_file = OUT / f"leak_challenger_{SEASON}.csv"
    refit = rounded(fit(FROZEN_FORM, pairs))
    fresh = frozen_rows(incumbent, own, league, refit).reset_index(drop=True)
    if out_file.exists():
        frozen = pd.read_csv(out_file)
        problems = frozen_problems(frozen, fresh)
        if problems:
            raise SystemExit(f"{out_file.name}, frozen {frozen['freeze_date'].iloc[0]}, no longer reproduces: "
                             + "; ".join(problems) + ". A frozen prediction is not rewritten.")
        print(f"The frozen file reproduces ({len(frozen)} hitters, frozen {frozen['freeze_date'].iloc[0]} from "
              f"commit {frozen['made_from_commit'].iloc[0]}). Left as it is.")
    else:
        if latest > SEASON:
            raise SystemExit(f"The pitch file already has {latest} pitches, so a prediction written now would "
                             "not be out of sample. Not writing.")
        if c["choice"] != FROZEN_FORM:
            raise SystemExit(f"The rule picks {c['choice']}, not {FROZEN_FORM}. Not freezing.")
        fresh["freeze_date"] = args.freeze_date
        fresh["made_from_commit"] = args.commit or head_commit(out_file)
        numbers = {k: 4 for k in ("weight_on_own_excess", f"challenger_predicted_excess_{SEASON + 1}",
                                  "low_80", "high_80")}
        text = fresh.round(numbers).to_csv(index=False, lineterminator="\n", float_format="%.6g")
        frozen = pd.read_csv(io.StringIO(text))
        problems = frozen_problems(frozen, fresh)
        if problems:
            raise SystemExit("The file would not reproduce itself: " + "; ".join(problems))
        out_file.write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote {out_file.relative_to(PROJECT_DIR)} ({len(frozen)} hitters).")
    model = frozen_model(frozen)
    if refit != model:
        print(f"NOTE: refit on today's pairs the model is {refit}; the frozen one is {model}.")

    retro = {s: retrospective(s, pairs, league) for s in RETROSPECTIVE}
    extra = evidence(c, pairs, frozen, retro)
    tidy(c, extra, retro).to_csv(OUT / "leak_challenger_backtest.csv", index=False, float_format="%.4f",
                                 lineterminator="\n")
    text = report(c, extra, retro, frozen, model, refit)
    (OUT / "leak_challenger.md").write_text(text, encoding="utf-8", newline="\n")
    for s, (rows, v) in retro.items():
        print_verdict(s, rows, v)
    print(f"\nThe rule picks {c['choice']} (eligible: {', '.join(c['eligible']) or 'none'}).")
    print(f"Wrote leak_challenger_backtest.csv and leak_challenger.md to {OUT.relative_to(PROJECT_DIR)}/")


def main():
    parser = argparse.ArgumentParser(description="Freeze or score the challenger to the leak target line.")
    parser.add_argument("--score", action="store_true", help="apply the 2027 rule (after step 20)")
    parser.add_argument("--season", type=int, default=SEASON, help="with --score: the frozen season")
    parser.add_argument("--freeze-date", default=date.today().isoformat())
    parser.add_argument("--commit", default=None)
    args = parser.parse_args()
    if args.season != SEASON and not args.score:
        parser.error("--season goes with --score")
    if args.score:
        score(args.season)
    else:
        freeze_or_check(args)


if __name__ == "__main__":
    sys.exit(main())
