"""
Shared pieces of the survivorship check (step 24): every hitter-season
rebuilt from the priced pitches, qualified or not, and the statistics
that compare the survivor sample with a wider one.

Every year-to-year test in this project pairs hitters who qualified in
both seasons. A hitter who lost his job is not in those pairs. The
leaderboards hold only qualified hitters, but the priced pitch file
step 04 writes carries every hitter, so the season of a hitter who did
not qualify can be rebuilt with step 04's own arithmetic and put back.

WHAT IS HERE
  hitter_seasons_from_pitches   step 04's hitter-season arithmetic on
                                any priced pitch table, for every hitter
  all_hitter_seasons            the same from the files on disk, checked
                                against the committed leaderboard
  season_outcomes               step 14's rates and outcomes, for every
                                hitter-season
  add_beyond_chase_rate         step 09's "beyond chase rate" residual
  second_seasons, pair_seasons  who counts as observed the next season
  true_score_correlation        a correlation with each season's sampling
                                noise taken out of the two spreads
  fit_logit, auc                who qualifies again (numpy only)
  lee_bounds                    trimming bounds for a gap between two
                                groups that survive at different rates
  bootstrap_by_hitter           resamples hitters, keeps their pairs
  shrinkage_score               how well a shrunk estimate predicts next
                                season's unshrunk value
  apply_rule, GOVERNED          the rule for when a wider-sample number
                                is quoted ahead of the survivor number

THE RULE, AND WHEN IT WAS SET
  The thresholds below (2 standard errors, 0.03 in a correlation, 25% of
  a payoff) were chosen on 2021-2026 data, after every number they
  govern had been computed. They are not a test those numbers passed.
  They are fixed here for reruns on new data: from the first run that
  includes 2027, a governed number that moves by more than the rule
  allows is quoted from the wider sample first, with the survivor number
  beside it. GOVERNED is the whole list. NOT_GOVERNED says what is left
  out and why.

  The rule is read at one second-season floor, REPORTED_FLOOR_PA. That
  floor is a convention and the verdict can depend on it: the table under
  "The same rule read at the other floors" in results/xchase/survivorship.md
  names, for each governed number, the floors at which it reads "moves".
  Step 24 reads the rule at every other floor too and records the
  verdicts for information; they are not part of the rule.

Nothing here touches a model, a baseline, a leaderboard or a card.
Tested by tests/test_survivorship.py on synthetic data.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

SECOND_SEASON_FLOORS_PA = (200, 150, 100, 50, 20)
REPORTED_FLOOR_PA = 100          # the floor the README quotes and the rule is
                                 # read at; a convention. Every floor above is
                                 # in survivorship.csv, and the rule's verdicts
                                 # at the others differ for some numbers
OPPORTUNITIES_PER_PA = 2         # step 04's 600 off-zone pitches : 300 PA
MIN_PA_ANY = 20                  # step 16 keeps an unqualified second season
                                 # with this many PA (its own MIN_PA_ANY; a
                                 # test holds the two equal)
PA_SCALE = 600
FAR_OFF_FT = 0.35                # step 14's far-off edge
BOOTSTRAP_DRAWS = 500
BOOTSTRAP_SEED = 0
REPRODUCE_TOLERANCE = 1e-9       # files written at full precision
SUMMARY_TOLERANCE = 6e-6         # leak_backtest_summary.csv is written %.5f
MIN_RELIABILITY = 0.2            # below this a noise-corrected r is not defined

# The rule (see the docstring). Do not change these after a run that
# includes 2027.
RULE_SET_ON = "2021-2026"
RULE_BINDS_FROM = 2027
RULE_STANDARD_ERRORS = 2.0
STAYS = "stays"
MOVES = "quote the 100 PA number first"

# (name, tolerance). The name's first word says how the tolerance reads:
#   repeat   year-to-year correlation, judged on the noise-corrected r
#            (raw r falls with the floor because low-PA seasons are
#            noisier, which is not selection). Tolerance: absolute.
#   payoff   a slope. Tolerance: share of the survivor estimate. It also
#            moves if the estimate clears 1 SE from zero in one sample
#            and not in the other.
#   null     a slope the README reports as nothing. Tolerance: standard
#            errors from zero. It moves if it is inside that band in one
#            sample and outside it in the other.
# A repeat or payoff number also moves when the difference between the
# two samples exceeds RULE_STANDARD_ERRORS bootstrap standard errors.
# The last entry was added on 2026-12-05 after review (the README quotes
# it in words, "about broke even", and it had been in neither list), the
# same day as the rest and before any 2027 pitch.
GOVERNED = (
    ("repeat: xChase+", 0.03),
    ("repeat: chase rate", 0.03),
    ("repeat: xChase+ beyond chase rate", 0.03),
    ("repeat: Chase+", 0.03),
    ("payoff: step 14, xwOBA per 10-point cut in far-off chase rate", 0.25),
    ("payoff: step 14, strikeout rate per 10-point cut in far-off chase rate", 0.25),
    ("payoff: step 14, swings at strikes per 10-point cut in far-off chase rate", 0.25),
    ("payoff: step 16, offense runs (xwOBA) per 10-point cut beyond expected", 0.25),
    ("payoff: step 16, offense runs (wOBA) per 10-point cut beyond expected", 0.25),
    ("payoff: step 16, offense runs per run of leak choices recovered", 0.25),
    ("payoff: step 16, chased more than expected against as expected", 0.25),
    ("null: step 09, next-season xwOBA per 10 points of xChase+", 2.0),
    ("null: step 16, cut more than expected against as expected", 2.0),
)

NOT_GOVERNED = {
    "step 16, the carried-over line": (
        "step 19 froze it for the 2026 cards and step 20 scores against it; it is never "
        "refit on a wider sample, so no result here can move it"),
    "repeat: luck": (
        "one season measures it with reliability under 0.2, so there is no "
        "noise-corrected correlation to judge; the raw r is reported at every floor"),
    "walk rate, xChase+ and far-off chase rate as outcomes": (
        "accounting, built from the same swings as the regressor (step 16's MEASURE_TYPE)"),
    "step 16, strikeout rate and swings at strikes": (
        "the README quotes them without a standard error; reported at every floor"),
}


# --------------------------------------------------
# EVERY HITTER-SEASON, AS STEP 04 BUILDS IT
# --------------------------------------------------

def plate_appearance_counts(project_dir):
    """Plate appearances per hitter-season as step 04 counts them: distinct
    (game, at-bat) over analyzable pitches. Every hitter, qualified or not."""

    base = pd.read_parquet(
        Path(project_dir) / "data" / "cleaned" / "baseline_chase_pitches.parquet",
        columns=["batter", "game_year", "game_pk", "at_bat_number", "is_analyzable"])
    base = base[base["is_analyzable"] == 1]
    return (base[["batter", "game_year", "game_pk", "at_bat_number"]].drop_duplicates()
            .groupby(["batter", "game_year"]).size().rename("plate_appearances").reset_index())


def hitter_seasons_from_pitches(pitches, plate_appearances, runs_saved_column="runs_saved",
                                chase_column="is_chase", chase_cost_column="chase_cost"):
    """
    One row per hitter-season for every hitter with a priced pitch, by
    step 04's arithmetic (04_build_chase_leaderboard.py, "hitter_seasons"):

        scale     = opportunities / plate appearances x 600
        plus_raw  = 100 + 100 x mean(runs saved) x scale / league
        plus_se   = 100 x sd(runs saved) / sqrt(opportunities) x scale / league
        league    = sum(chase cost) / sum(plate appearances) x 600, over
                    every hitter-season of the season

    pitches: one row per priced off-zone pitch with batter, game_year,
    game_pk and the three named columns. A variant passes its own columns
    (or its own pitch table, when it changes which pitches count): the
    chase rate, the league scale and so the "beyond chase rate" residual
    all follow the columns given.

    Also returns chase_rate (percent) with its binomial standard error,
    the sampling covariance of plus_raw and chase_rate (for the standard
    error of the residual), and season_share (the season's games over the
    longest season's, the factor step 04 prorates its floors by).
    """

    keys = ["batter", "game_year"]
    frame = pd.DataFrame({
        "batter": pitches["batter"].to_numpy(),
        "game_year": pitches["game_year"].to_numpy(),
        "chase": pitches[chase_column].to_numpy(float),
        "cost": pitches[chase_cost_column].to_numpy(float),
        "saved": pitches[runs_saved_column].to_numpy(float),
    })
    frame["saved_x_chase"] = frame["saved"] * frame["chase"]
    table = frame.groupby(keys).agg(
        opportunities=("chase", "size"), chases=("chase", "sum"),
        total_cost=("cost", "sum"), mean_runs_saved=("saved", "mean"),
        standard_deviation=("saved", "std"), saved_sum=("saved", "sum"),
        cross_sum=("saved_x_chase", "sum")).reset_index()
    table = table.merge(plate_appearances[keys + ["plate_appearances"]], on=keys, how="left")

    n = table["opportunities"].astype(float)
    table["chase_rate"] = 100 * table["chases"] / n
    scale = n / table["plate_appearances"] * PA_SCALE
    table["runs_saved_per_600_pa"] = table["mean_runs_saved"] * scale
    table["standard_error_per_600_pa"] = table["standard_deviation"] / np.sqrt(n) * scale

    league = table.groupby("game_year").agg(pa=("plate_appearances", "sum"),
                                            cost=("total_cost", "sum"))
    league["league_chase_cost_per_600_pa"] = league["cost"] / league["pa"] * PA_SCALE
    table = table.merge(league[["league_chase_cost_per_600_pa"]], left_on="game_year",
                        right_index=True, how="left")
    per_run = 100 / table["league_chase_cost_per_600_pa"]
    table["plus_raw"] = 100 + table["runs_saved_per_600_pa"] * per_run
    table["plus_se"] = table["standard_error_per_600_pa"] * per_run

    rate = table["chases"] / n
    table["chase_rate_se"] = 100 * np.sqrt(rate * (1 - rate) / n)
    # cov(mean runs saved, mean chase) = cov(runs saved, chase) / n per pitch
    pitch_covariance = ((table["cross_sum"] - table["saved_sum"] * table["chases"] / n)
                        / (n - 1).where(n > 1))
    table["cov_value_rate"] = scale * per_run * 100 * pitch_covariance / n

    games = pd.DataFrame({"game_year": pitches["game_year"].to_numpy(),
                          "game_pk": pitches["game_pk"].to_numpy()}).drop_duplicates()
    games = games.groupby("game_year").size()
    table["season_share"] = table["game_year"].map(games / games.max())

    table["chases"] = table["chases"].astype(int)
    return table[keys + ["plate_appearances", "opportunities", "chases", "chase_rate",
                         "chase_rate_se", "runs_saved_per_600_pa", "standard_error_per_600_pa",
                         "league_chase_cost_per_600_pa", "plus_raw", "plus_se",
                         "cov_value_rate", "season_share"]]


def all_hitter_seasons(project_dir, expected_contact=True, pitch_file=None,
                       runs_saved_column="runs_saved", chase_column="is_chase",
                       chase_cost_column="chase_cost", plate_appearances=None):
    """
    hitter_seasons_from_pitches() on the files on disk, for xChase+
    (expected_contact=True) or Chase+.

    `qualified` is membership in the committed headline leaderboard
    (chase_cost_leaderboard_by_season.csv), never a second application of
    the floors, so it cannot disagree with step 04. On the default pitch
    file and columns the qualified rows are then held to that leaderboard
    within REPRODUCE_TOLERANCE, and anything else stops the run: a check
    that does not start from the committed numbers is not testing them.
    With another pitch file or column the comparison is skipped (the
    variant is meant to differ) and `qualified` is still the headline's.

    Qualified rows also carry `plus` (the shrunk stat) and `player`.
    """

    project_dir = Path(project_dir)
    clean = project_dir / "data" / "cleaned"
    results = project_dir / "results" / ("xchase" if expected_contact else "chase")
    stat = "xchase_plus" if expected_contact else "chase_plus"
    default_file = clean / ("xchase_costs_by_pitch.parquet" if expected_contact
                            else "chase_costs_by_pitch.parquet")
    headline = ((pitch_file is None or Path(pitch_file).resolve() == default_file.resolve())
                and (runs_saved_column, chase_column, chase_cost_column)
                == ("runs_saved", "is_chase", "chase_cost"))

    columns = list(dict.fromkeys(["batter", "game_year", "game_pk", chase_column,
                                  chase_cost_column, runs_saved_column]))
    pitches = pd.read_parquet(pitch_file or default_file, columns=columns)
    if plate_appearances is None:
        plate_appearances = plate_appearance_counts(project_dir)
    table = hitter_seasons_from_pitches(pitches, plate_appearances, runs_saved_column,
                                        chase_column, chase_cost_column)

    board = pd.read_csv(results / "chase_cost_leaderboard_by_season.csv", encoding="utf-8")
    keys = ["batter", "game_year"]
    on_board = board[keys + ["player", stat]].rename(columns={stat: "plus"})
    table = table.merge(on_board.assign(qualified=True), on=keys, how="left")
    table["qualified"] = table["qualified"].eq(True)

    if headline:
        both = board.merge(table, on=keys, how="left", suffixes=("_board", ""))
        if both["plus_raw"].isna().any():
            raise SystemExit(f"{int(both['plus_raw'].isna().sum())} leaderboard hitter-seasons "
                             f"are missing from {default_file.name}; rerun step 04.")
        for mine, theirs in (("plus_raw", f"{stat}_raw"), ("plus_se", f"{stat}_se"),
                             ("plate_appearances", "plate_appearances_board"),
                             ("opportunities", "opportunities_board"),
                             ("chase_rate", "chase_rate_board")):
            gap = float((both[mine] - both[theirs]).abs().max())
            if not gap <= REPRODUCE_TOLERANCE:
                raise SystemExit(
                    f"Could not reproduce the {stat} leaderboard from {default_file.name}: "
                    f"{mine} is off by up to {gap:.3g}. The pitch file and the leaderboard "
                    "are not from the same run of step 04.")
    return table


def season_outcomes(pitches, far_off_ft=FAR_OFF_FT):
    """Step 14's per-hitter-season rates and outcomes (14_test_take_advice.py,
    "PER HITTER-SEASON RATES"), for every hitter-season in the pitch table:
    far-off chase rate, swing rate at strikes, K%, BB% and xwOBA over the
    plate appearances in the wOBA denominator."""

    keys = ["batter", "game_year"]
    tracked = pitches[pitches["is_analyzable"] == 1]
    zone = tracked[tracked["is_in_zone"] == 1]
    far = tracked[(tracked["is_outside_zone"] == 1)
                  & (tracked["distance_outside_zone"] > far_off_ft)]
    rates = pd.DataFrame({
        "far_off_chase_rate": far.groupby(keys)["is_swing"].mean(),
        "far_off_pitches": far.groupby(keys).size(),
        "zone_swing_rate": zone.groupby(keys)["is_swing"].mean(),
        "zone_pitches": zone.groupby(keys).size(),
    })
    ends = pitches[pitches["events"].notna() & (pitches["events"] != "truncated_pa")].copy()
    in_play = ends["description"] == "hit_into_play"
    has_x = ends["estimated_woba_using_speedangle"].notna()
    ends["x_value"] = np.where(in_play & has_x, ends["estimated_woba_using_speedangle"],
                               ends["woba_value"]).astype(float)
    ends["in_woba"] = (ends["woba_denom"] == 1).fillna(False).astype(bool)
    ends["x_in"] = ends["x_value"].where(ends["in_woba"])
    ends["k"] = ends["events"].isin({"strikeout", "strikeout_double_play"})
    ends["bb"] = ends["events"].isin({"walk"})
    outcomes = ends.groupby(keys).agg(pa_ends=("events", "size"), k=("k", "sum"),
                                      bb=("bb", "sum"), x_sum=("x_in", "sum"),
                                      denom=("in_woba", "sum"))
    outcomes["k_rate"] = outcomes["k"] / outcomes["pa_ends"]
    outcomes["bb_rate"] = outcomes["bb"] / outcomes["pa_ends"]
    outcomes["xwoba"] = outcomes["x_sum"] / outcomes["denom"].where(outcomes["denom"] > 0)
    return rates.join(outcomes[["k_rate", "bb_rate", "xwoba"]], how="outer").reset_index()


def add_beyond_chase_rate(table, value="plus_raw", value_se="plus_se", name="beyond"):
    """
    Step 09's "beyond chase rate" (09_build_xchase_comparison.py,
    beyond_chase_rate): what is left of `value` after a straight line on
    chase rate fit within each season across that season's QUALIFIED
    hitters. Every hitter-season gets a residual on that line, and the
    residual's sampling standard error:

        sqrt(se(value)^2 + slope^2 se(rate)^2 - 2 slope cov(value, rate))
    """

    table = table.copy()
    table[name] = np.nan
    table[name + "_se"] = np.nan
    for _, season in table.groupby("game_year"):
        fit_on = season[season["qualified"]]
        slope, intercept = np.polyfit(fit_on["chase_rate"], fit_on[value], 1)
        table.loc[season.index, name] = season[value] - (intercept + slope * season["chase_rate"])
        variance = (season[value_se] ** 2 + slope ** 2 * season["chase_rate_se"] ** 2
                    - 2 * slope * season["cov_value_rate"])
        table.loc[season.index, name + "_se"] = np.sqrt(variance.clip(lower=0))
    return table


# --------------------------------------------------
# WHO IS OBSERVED THE NEXT SEASON
# --------------------------------------------------

def floor_label(floor_pa, pitch_floor=True):
    if floor_pa is None:
        return "qualified both"
    return f"{int(floor_pa)}+ PA" + ("" if pitch_floor else ", no pitch floor")


def meets_floor(table, floor_pa, pitch_floor=True):
    """True where a hitter-season clears a playing-time floor: floor_pa
    plate appearances and twice that in off-zone pitches (step 04's 2:1),
    both prorated by the season's share of a full schedule as step 04
    prorates its own. floor_pa=None is step 04's qualification itself.
    pitch_floor=False asks for the plate appearances alone."""

    if floor_pa is None:
        return table["qualified"].to_numpy(bool)
    share = table["season_share"]
    meets = table["plate_appearances"] >= np.round(floor_pa * share)
    if pitch_floor:
        meets = meets & (table["opportunities"]
                         >= np.round(OPPORTUNITIES_PER_PA * floor_pa * share))
    return meets.to_numpy(bool)


def second_seasons(table, season, floor_pa, pitch_floor=True):
    """The rows of `season` that count as observed at `floor_pa` (None =
    qualified)."""

    one = table[table["game_year"] == season]
    return one[meets_floor(one, floor_pa, pitch_floor)]


def pair_seasons(table, floor_pa, seasons=None, pitch_floor=True):
    """Every (qualified first season, observed next season) pair: one row
    per hitter and pair, the first season's columns suffixed _1, the
    next's _2, with season_1. floor_pa=None is today's survivor sample."""

    if seasons is None:
        years = sorted(table["game_year"].unique())
        seasons = [s for s in years if s + 1 in years]
    out = []
    for season in seasons:
        first = second_seasons(table, season, None)
        second = second_seasons(table, season + 1, floor_pa, pitch_floor)
        paired = first.merge(second, on="batter", suffixes=("_1", "_2"))
        paired["season_1"] = season
        out.append(paired)
    return pd.concat(out, ignore_index=True)


# --------------------------------------------------
# STATISTICS
# --------------------------------------------------

def true_score_correlation(x1, x2, se1, se2, weights=None):
    """
    The correlation of two seasons' values, raw and with each season's
    sampling noise taken out of its spread:

        r_true = cov(x1, x2) / sqrt((var(x1) - mean se1^2) (var(x2) - mean se2^2))

    The two seasons' noise is independent, so the covariance needs no
    correction. reliability = 1 - mean se^2 / var is the share of a
    season's spread that is not sampling noise. r_true is NaN when either
    reliability is under MIN_RELIABILITY (nothing stable to correlate).

    r_true is how persistent the thing the number measures is, whatever
    that is (the hitter's habit, and also the pitches he keeps being
    shown). It says nothing about how well one season measures it; the
    reliabilities say that.

    weights: optional (second-season pitches, or inverse probability of
    being observed). Unweighted moments use n - 1; weighted ones use the
    normalized weights as they are.
    """

    x1, x2 = np.asarray(x1, float), np.asarray(x2, float)
    se1, se2 = np.asarray(se1, float), np.asarray(se2, float)
    n = len(x1)
    empty = {"n": n, "r": np.nan, "r_true": np.nan, "reliability_1": np.nan,
             "reliability_2": np.nan}
    if n < 3:
        return empty
    if weights is None:
        w = np.full(n, 1.0 / n)
        correction = n / (n - 1)
    else:
        w = np.asarray(weights, float)
        w = w / w.sum()
        correction = 1.0
    d1, d2 = x1 - (w * x1).sum(), x2 - (w * x2).sum()
    var1 = (w * d1 * d1).sum() * correction
    var2 = (w * d2 * d2).sum() * correction
    cov = (w * d1 * d2).sum() * correction
    if var1 <= 0 or var2 <= 0:
        return empty
    noise1, noise2 = (w * se1 ** 2).sum(), (w * se2 ** 2).sum()
    rel1, rel2 = 1 - noise1 / var1, 1 - noise2 / var2
    r_true = np.nan
    if rel1 >= MIN_RELIABILITY and rel2 >= MIN_RELIABILITY:
        r_true = cov / np.sqrt((var1 - noise1) * (var2 - noise2))
    return {"n": n, "r": cov / np.sqrt(var1 * var2), "r_true": r_true,
            "reliability_1": rel1, "reliability_2": rel2}


def fit_logit(X, y, cluster, max_steps=100, tolerance=1e-10):
    """Logistic regression by Newton steps (X must carry its own constant),
    with standard errors clustered by `cluster`. Returns (coefficients,
    standard errors, fitted probabilities, McFadden pseudo R^2)."""

    X = np.asarray(X, float)
    y = np.asarray(y, float)
    cluster = np.asarray(cluster)
    beta = np.zeros(X.shape[1])
    for _ in range(max_steps):
        mu = 1 / (1 + np.exp(-X @ beta))
        step = np.linalg.solve(X.T @ (X * (mu * (1 - mu))[:, None]), X.T @ (y - mu))
        beta += step
        if np.abs(step).max() < tolerance:
            break
    mu = 1 / (1 + np.exp(-X @ beta))
    bread = np.linalg.inv(X.T @ (X * (mu * (1 - mu))[:, None]))
    meat = np.zeros_like(bread)
    groups = np.unique(cluster)
    for g in groups:
        score = X[cluster == g].T @ (y - mu)[cluster == g]
        meat += np.outer(score, score)
    cov = bread @ meat @ bread * len(groups) / (len(groups) - 1)
    clipped = np.clip(mu, 1e-12, 1 - 1e-12)
    log_likelihood = np.sum(y * np.log(clipped) + (1 - y) * np.log(1 - clipped))
    base = y.mean()
    null = np.sum(y * np.log(base) + (1 - y) * np.log(1 - base))
    return beta, np.sqrt(np.diag(cov)), mu, 1 - log_likelihood / null


def auc(y, score):
    """Area under the ROC curve: the chance a random 1 outranks a random 0
    (ties count half)."""

    y = np.asarray(y).astype(bool)
    ranks = rankdata(np.asarray(score, float))
    ones, zeros = int(y.sum()), int((~y).sum())
    return (ranks[y].sum() - ones * (ones + 1) / 2) / (ones * zeros)


def lee_bounds(y_high, y_low, share_high, share_low):
    """
    Bounds on the gap mean(y_high) - mean(y_low) when the two groups are
    observed at different rates (Lee 2009): the group observed more often
    is trimmed by the excess share, once from the top and once from the
    bottom, so both groups keep the same share of their members.

    y_high, y_low: the observed outcomes. share_high, share_low: the share
    of each group that was observed. Returns (naive gap, lower, upper,
    rows trimmed).
    """

    high = np.sort(np.asarray(y_high, float))
    low = np.sort(np.asarray(y_low, float))
    naive = high.mean() - low.mean()
    if share_high >= share_low:
        k = int(round(len(high) * (1 - share_low / share_high)))
        if k == 0:
            return naive, naive, naive, 0
        return naive, high[:len(high) - k].mean() - low.mean(), high[k:].mean() - low.mean(), k
    k = int(round(len(low) * (1 - share_high / share_low)))
    if k == 0:
        return naive, naive, naive, 0
    return naive, high.mean() - low[k:].mean(), high.mean() - low[:len(low) - k].mean(), k


def bootstrap_by_hitter(frames, statistic, draws=BOOTSTRAP_DRAWS, seed=BOOTSTRAP_SEED):
    """
    Resample hitters with replacement and evaluate `statistic` on every
    frame from the same draw.

    frames: {name: DataFrame with a "batter" column}. A drawn hitter
    brings every one of his rows in every frame, as many times as he was
    drawn, so a hitter's pairs stay together and the samples stay nested:
    a difference between two frames' statistics is a paired difference.

    statistic({name: {column: numpy array}}) returns a 1-D array. The
    resampled frames are handed over as plain arrays by column (see
    as_arrays), which is what keeps 500 draws to a few seconds; a
    statistic written with frame["column"] and numpy works on both.

    Returns an array of shape (draws, len(statistic output)).
    """

    hitters = np.unique(np.concatenate([np.asarray(f["batter"]) for f in frames.values()]))
    codes = {name: np.searchsorted(hitters, np.asarray(f["batter"])) for name, f in frames.items()}
    columns = {name: as_arrays(f) for name, f in frames.items()}
    rows = {name: np.arange(len(f)) for name, f in frames.items()}
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(draws):
        times = np.bincount(rng.integers(0, len(hitters), len(hitters)), minlength=len(hitters))
        resampled = {}
        for name, arrays in columns.items():
            take = np.repeat(rows[name], times[codes[name]])
            resampled[name] = {column: values[take] for column, values in arrays.items()}
        out.append(np.asarray(statistic(resampled), float))
    return np.array(out)


def as_arrays(frame):
    """A DataFrame as {column: numpy array}, the form bootstrap_by_hitter
    hands to its statistic."""

    return {column: frame[column].to_numpy() for column in frame.columns}


def shrinkage_score(estimate_1, raw_2, weights=None):
    """
    How well a first-season estimate predicts the next season's UNSHRUNK
    value: the weighted mean squared error of (raw_2 - estimate_1) and the
    calibration line raw_2 = intercept + slope x estimate_1. A correlation
    barely sees a shrinkage rule, so this is the score for one: the
    better rule has the smaller error. If the underlying rate never
    moved, a right rule would score a slope of 1; it repeats at about 0.9
    between seasons (the noise-corrected r), so about 0.9 is the mark, a
    slope well under it says the estimate is not shrunk enough and one
    over it says it is shrunk too far. Weights are usually the second
    season's pitches, so a 100 PA season counts for what it is worth.
    """

    estimate_1, raw_2 = np.asarray(estimate_1, float), np.asarray(raw_2, float)
    w = np.ones(len(raw_2)) if weights is None else np.asarray(weights, float)
    w = w / w.sum()
    mean_1, mean_2 = (w * estimate_1).sum(), (w * raw_2).sum()
    slope = ((w * (estimate_1 - mean_1) * (raw_2 - mean_2)).sum()
             / (w * (estimate_1 - mean_1) ** 2).sum())
    return {"mean_squared_error": float((w * (raw_2 - estimate_1) ** 2).sum()),
            "calibration_slope": float(slope),
            "calibration_intercept": float(mean_2 - slope * mean_1)}


# --------------------------------------------------
# THE RULE
# --------------------------------------------------

def apply_rule(name, tolerance, survivor, wider, se_difference=np.nan,
               survivor_se=np.nan, wider_se=np.nan):
    """
    One governed number: does the survivor value stay the headline?
    Returns (STAYS or MOVES, the reason in words). See GOVERNED for how
    each kind reads its tolerance.

    Raises ValueError when a value or a standard error the kind needs is
    not finite: every comparison with NaN is False, so a failed bootstrap
    or regression would otherwise read as "stays".
    """

    kind = name.split(":")[0]
    if kind not in ("repeat", "payoff", "null"):
        raise ValueError(f"Unknown kind of governed number: {name}")
    needed = {"survivor value": survivor, "wider value": wider}
    if kind in ("repeat", "payoff"):
        needed["standard error of the difference"] = se_difference
    if kind in ("payoff", "null"):
        needed["survivor standard error"] = survivor_se
        needed["wider standard error"] = wider_se
    missing = [what for what, value in needed.items() if not np.isfinite(value)]
    if missing:
        raise ValueError(f"The rule cannot be read for '{name}': " + ", ".join(missing)
                         + " not finite.")
    difference = wider - survivor
    if kind == "null":
        inside_survivor = abs(survivor) <= tolerance * survivor_se
        inside_wider = abs(wider) <= tolerance * wider_se
        if inside_survivor == inside_wider:
            where = "inside" if inside_survivor else "outside"
            return STAYS, f"{where} {tolerance:g} SE of zero in both samples"
        return MOVES, f"within {tolerance:g} SE of zero in one sample and not the other"

    reasons = []
    if abs(difference) >= RULE_STANDARD_ERRORS * se_difference:
        reasons.append(f"the difference is {abs(difference) / se_difference:.1f} bootstrap SE")
    allowed = tolerance if kind == "repeat" else tolerance * abs(survivor)
    if abs(difference) >= allowed:
        reasons.append("the difference is over the tolerance (" + (
            f"{tolerance:g}" if kind == "repeat" else f"{tolerance:.0%} of the estimate") + ")")
    if kind == "payoff" and (abs(survivor) > survivor_se) != (abs(wider) > wider_se):
        reasons.append("it clears 1 SE from zero in one sample and not the other")
    if reasons:
        return MOVES, "; ".join(reasons)
    return STAYS, (f"the difference is {abs(difference) / se_difference:.1f} bootstrap SE and "
                   "inside the tolerance")
