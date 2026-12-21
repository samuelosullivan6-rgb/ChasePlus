"""
A multi-season estimate of a hitter's xChase+, beside the single-season
headline.

The headline (step 04's xchase_plus) uses one season and nothing else. It
answers "what did this hitter's chasing save this season, with the noise
pulled in". This step answers another question: "what is the best guess
of this hitter's level now, and of next season", using every season up
to that one. A hitter whose earlier seasons were far better or worse than
this one moves toward them; how far depends on how noisy each season is
and on how fast hitters change.

    python scripts/30_build_multiseason_estimate.py

Nothing downstream reads its outputs. The headline, the rankings and the
cards still use xchase_plus.

THE MODEL

Unshrunk xChase+ (step 04's xchase_plus_raw) for hitter i in season t:

    raw(i, t) = level(t) + talent(i, t) + noise,
                noise ~ Normal(0, SE(i, t)^2)
    talent(i, first season) ~ Normal(0, spread^2)
    talent(i, t + 1) = carry * talent(i, t) + change,
                change ~ Normal(0, (1 - carry^2) * spread^2)

  level(t)   the plain mean of the season's qualified hitters, each
             counted once. Talent is measured from it. It is NOT the
             headline's target, which weights hitters by 1 / SE^2 and
             sits higher: heavy chasers have larger SEs, so that mean
             leans to the selective ones. It is not the PA-weighted mean
             either, which leans to everyday players and also sits a
             little higher. Next season is scored with each hitter
             counted once, so the level is built the same way.
  SE(i, t)   step 04's standard error, taken as known.
  spread     the SD of real talent among qualified hitters, the same
             every season.
  carry      the share of a hitter's distance from the level that is
             still there a season later. The change is sized so the
             spread stays constant.

THE UNIT is xChase+ points: a hitter's runs as a share of what chasing
cost the league that season. The season's estimate is then turned back
into runs per 600 PA for scoring. In 2021-2025 it makes little difference.
In 2026 the zone box got shorter, more pitches count as off the zone and
the league's chase cost per 600 PA rose by about a sixth. If every
hitter's distance from the average had stretched with it, points would
take the stretch out. The spread of hitters did not follow it that
closely: it grew by less than a sixth in runs and so shrank in points
(see 2026 AND THE ABS BOX). The unit is a choice between two imperfect
ones, and the scores barely tell them apart.

This is an AR(1) with known measurement error, run as a Kalman filter per
hitter (filter_hitters). Two numbers are fit, spread and carry, by
maximum likelihood across hitters (fit_model). A season a hitter did not
play costs nothing but time: talent carries over twice with no new
evidence. With one season the filter is the usual one-season shrinkage.

WHICH SEASONS COUNT

Step 04's file holds only qualified seasons, but the priced pitch file
holds every hitter (scripts/survivorship.py rebuilds them, and stops the
run if the qualified ones do not match step 04 to 1e-9). An earlier
season that did not qualify is used if it has PAST_SEASON_FLOOR_PA (100)
plate appearances and twice that in off-zone pitches, prorated like step
04's floors. It carries its own larger SE, so it counts for less.
Estimates are printed for qualified hitter-seasons only. The seasons
before 2021 are not in the data, so a veteran's 2021 stands alone.

WHAT IS PRINTED

Per qualified hitter-season, using only seasons up to it (also the two
fitted numbers, which are refit for every season on the seasons up to
it):

  xchase_plus_multi   the hitter's level this season, on the season's own
                      100 scale: 100 + 100 * runs / league cost. With
                      xchase_plus_multi_posterior_sd.
  xchase_plus_next    the same one season later (talent times carry, on
                      this season's level and scale). A little closer to
                      the middle, with a wider sd. Its sd is for the
                      talent; a season's own sampling noise comes on top.
  multi_shift         xchase_plus_multi minus xchase_plus.
  weight_this_season  how much of a run more this season moves the
                      estimate. The rest is earlier seasons and the mean.

2021 has no earlier season, so no carry can be fit and xchase_plus_next
is empty there.

HOW IT IS TESTED

Season T's number is scored on season T + 1's RAW runs saved per 600 PA,
for T = 2022 to 2025 (2021 has no past to use). The model never sees
T + 1: its two numbers are fit on seasons up to T. Two samples, step 27's
and step 24's: hitters qualified in both seasons, each pair counted once;
and T + 1 open to anyone with 100 PA, weighted by that season's pitches.
Compared with:

  headline         xchase_plus's runs_saved_shrunk
  two_part         step 04's two-part number
  average_two      plain average of this and last season's headline
  average_all      plain average of every qualified season's headline
  fixed_60_40      0.6 this + 0.4 last. The weights came from looking at
                   these same seasons, so this row is not a fair test of
                   itself.
  fixed_fitted     w this + (1 - w) last, w fit on pairs already
                   finished by T. The first w needs seasons 2021-2023, so
                   it starts at T = 2023.
  weights_543      5/4/3 on this season, last season and the one before,
                   each times 1 / SE^2, pulled toward the same level by
                   the same spread. It sees the same seasons as the model
                   but has no carry. 5/4/3 are the Marcel forecast's
                   weights for hitters, published long before this and
                   not tuned here. Added in review, after the other
                   scores were known.
  one_season       this model with the earlier seasons hidden: what the
                   change of level and spread does on its own
  no_change        this model with carry fixed at 1: every past season
                   counts in full
  multi            the column printed
  multi_next       the forecast column

A hitter with no qualified season the year before gets the headline
itself in the three averages of "last season". Every interval resamples
whole hitters, all their pairs together, 2,000 times. The fits are held
fixed in the resampling; they were made on earlier seasons.

Beating the headline shows that earlier seasons help. It does not show
that this model is needed: the report scores it against the three simple
weightings directly (against_simple), over everyone and over the hitters
qualified the season before too, where the 0.6 / 0.4 rules have both
their seasons, and says so where there is no clear difference.

What was chosen with 2021-2026 in view: the form of the model, the 100 PA
floor for earlier seasons, points rather than runs as the unit (chosen
for the 2026 box change, not for the scores, which barely differ), and
the idea itself (a hand-weighted prototype had shown a gain). The variants
table scores the other choices, so the reader can see how little they
matter. The two fitted numbers never see the season they are scored on.

2026 AND THE ABS BOX

2026 is the first season under the ABS challenge system. Its recorded
zone is shorter, so its off-zone pitches are not quite the same set.
Measuring each season from its own level takes out a shift common to all
hitters, and working in points would take out a stretch of the whole
scale. unit_spreads measures how the spread of hitters moved into 2026 in
each unit, and the report prints both.
If the change also reshuffled hitters, 2025 to 2026 should show more
change than a normal year. step_change fits an extra change for one step
between seasons, with spread and carry refit, and gives the likelihood
ratio. The report prints it for the step into 2026 in both units, beside
the largest found at any other step, and says how far the estimates would
move if it were used. It is not used: one step cannot be tested out of
sample until 2027.

THE ONE TEST THESE SEASONS CANNOT HAVE SHAPED (written 2026-12-21, before
any 2027 pitch)

The settings under "THE 2027 FOLD" are literals. The 2026 number, fit on
2021-2026, is scored on 2027's raw runs saved per 600 PA, once, when the
pitch file holds at least OUT_OF_SAMPLE_FULL_SEASON_SHARE of a full
season's games. Until then the script prints "waiting for 2027". The
fitted spread, carry and 2026 level are written down below
(RECORDED_2026); if a rebuild gives others, the fold stops rather than
score a number that has moved. The reading, for `multi` against
`headline`, is step 27's:

  SUPPORTS      the hitter-resampled 95% interval of the difference in
                squared error on the 100 PA pitch-weighted sample lies
                wholly below zero, and the error is lower on the hitters
                qualified in both seasons too
  AGAINST       the interval lies wholly above zero, and the error is
                higher on the hitters qualified in both seasons too
  INCONCLUSIVE  anything else

The rule was set with the earlier pairs in view; 2027 is the season it
has not seen. One season can come out inconclusive with the model right;
the report applies the same reading to each earlier pair alone to show
how often.
The intervals get their own line: of 2027's qualified-in-both hitters,
the share inside the 80% interval of multi_next (with 2027's sampling
noise added) should be within COVERAGE_SE_ALLOWED binomial standard
errors of 80%. Do not edit these settings once 2027 has started.

Inputs:  data/cleaned/xchase_costs_by_pitch.parquet and
             baseline_chase_pitches.parquet (through survivorship.py)
         results/xchase/chase_cost_leaderboard_by_season.csv
Outputs: results/xchase/multiseason/
             multiseason_estimate_<season>.csv   one file per season
             multiseason_parameters.csv          spread and carry by season
             multiseason_summary.csv             every test, sample, group
                                                 and method
             multiseason_estimate.md             the tables in words
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import survivorship as sv  # noqa: E402


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

# The tests in the main tables run on these seasons and only these, so a
# later season cannot slip into "the seasons the design was chosen on".
DESIGN_SEASONS = [2021, 2022, 2023, 2024, 2025, 2026]

# An earlier season that did not qualify needs this many plate
# appearances (and twice that in off-zone pitches) to be used. It is the
# repo's reported floor (survivorship.REPORTED_FLOOR_PA).
PAST_SEASON_FLOOR_PA = 100

# The second season's floor in the wider test sample.
SECOND_SEASON_FLOOR_PA = 100

BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_SEED = 20261221
PARAMETER_RESAMPLES = 200

# Fitted numbers are rounded to this many decimals before use, so two
# machines whose optimizers stop a hair apart write the same files.
PARAMETER_DECIMALS = 4

FIXED_WEIGHT = 0.6               # the prototype's weight on this season
SEASON_WEIGHTS = (5, 4, 3)       # Marcel's, this season first
SIMPLE_RULES = ("fixed_60_40", "fixed_fitted", "weights_543")
COVERAGE_LEVELS = (0.5, 0.8, 0.95)
ABS_SEASON = 2026
MOVERS_SHOWN = 8

# THE 2027 FOLD. Written 2026-12-21, before any 2027 pitch existed.
OUT_OF_SAMPLE_FIT_SEASON = 2026
OUT_OF_SAMPLE_SCORE_SEASON = 2027
OUT_OF_SAMPLE_FULL_SEASON_SHARE = 0.95
OUT_OF_SAMPLE_METHOD = "multi"
COVERAGE_LEVEL_READ = 0.8
COVERAGE_SE_ALLOWED = 2.0
# The 2026 fit, in xChase+ points, as it stood when this was written.
RECORDED_2026 = {"spread": 20.0512, "carry": 0.9136, "level": 103.2750}
RECORDED_TOLERANCE = 0.001

METHODS = {
    "headline": "Headline (one season)",
    "two_part": "Two-part (one season)",
    "one_season": "This model, earlier seasons hidden",
    "average_two": "Plain average, this and last headline",
    "average_all": "Plain average, every season's headline",
    "fixed_60_40": "0.6 this + 0.4 last (weights picked on these seasons)",
    "fixed_fitted": "This and last, weight fit on finished pairs",
    "weights_543": "5/4/3 on three seasons, by precision, pulled in",
    "no_change": "This model, no year-to-year change",
    "multi": "Multi-season estimate",
    "multi_next": "Multi-season forecast",
}

GROUPS = {
    "everyone": "Every hitter",
    "has_past": "Has an earlier season (100+ PA)",
    "last_qualified": "Qualified the season before too",
    "no_past": "No earlier season (100+ PA)",
}

SAMPLES = {
    "qualified both": "qualified in both seasons",
    "100+ PA": "next season open to 100 PA, weighted by its pitches",
}


# --------------------------------------------------
# THE MODEL
# --------------------------------------------------

def filter_hitters(deviations, standard_errors, spread, carry, extra_change=None):
    """
    The Kalman filter, for every hitter at once.

    deviations, standard_errors: (hitters, seasons), consecutive seasons
    in order, NaN where a hitter has no usable season. extra_change:
    optional (seasons,), a variance added to the change going INTO each
    season (0 = a normal year); the first entry is not used.

    Returns the filtered mean and variance after the last season, the
    weight the last season got (0 if the hitter has none), and each
    hitter's log likelihood. Before a hitter's first season the talent
    is the prior, Normal(0, spread^2).
    """

    deviations = np.asarray(deviations, dtype=float)
    standard_errors = np.asarray(standard_errors, dtype=float)
    seen = ~np.isnan(deviations)

    if not (np.isfinite(standard_errors[seen]).all() and (standard_errors[seen] > 0).all()):
        raise ValueError("Every season with a value needs a positive standard error.")

    hitters, seasons = deviations.shape
    mean = np.zeros(hitters)
    variance = np.full(hitters, float(spread) ** 2)
    started = np.zeros(hitters, dtype=bool)
    weight = np.zeros(hitters)
    log_likelihood = np.zeros(hitters)

    for season in range(seasons):

        if season:
            change = (1 - carry ** 2) * spread ** 2
            if extra_change is not None:
                change = change + extra_change[season]
            mean = np.where(started, carry * mean, mean)
            variance = np.where(started, carry ** 2 * variance + change, variance)

        here = seen[:, season]
        total = variance + np.where(here, standard_errors[:, season], 1.0) ** 2
        miss = np.where(here, deviations[:, season] - mean, 0.0)

        log_likelihood -= np.where(here, 0.5 * (np.log(2 * np.pi * total) + miss ** 2 / total), 0.0)
        weight = np.where(here, variance / total, 0.0)
        mean = mean + weight * miss
        variance = variance * (1 - weight)
        started |= here

    return mean, variance, weight, log_likelihood


def fit_model(deviations, standard_errors, hitter_weights=None, carry=None):
    """
    Spread and carry by maximum likelihood across hitters.

    hitter_weights: how many times each hitter counts (for a hitter
    bootstrap). carry: hold it at this value and fit the spread alone.
    With one season carry cannot be fit and comes back NaN.

    Raises RuntimeError if the search does not converge.
    """

    deviations = np.asarray(deviations, dtype=float)
    weights = np.ones(len(deviations)) if hitter_weights is None else np.asarray(hitter_weights, float)
    fit_carry = carry is None and deviations.shape[1] > 1

    def unpack(point):
        if fit_carry:
            return np.exp(point[0]), expit(point[1])
        return np.exp(point[0]), 1.0 if carry is None else carry

    def loss(point):
        return -np.dot(weights, filter_hitters(deviations, standard_errors, *unpack(point))[3])

    start = [np.log(np.nanstd(deviations))] + ([2.0] if fit_carry else [])
    result = minimize(loss, start, method="Nelder-Mead",
                      options={"xatol": 1e-7, "fatol": 1e-8, "maxiter": 5000})

    if not result.success:
        raise RuntimeError(f"The fit of spread and carry did not converge: {result.message}")

    spread, fitted_carry = unpack(result.x)

    if carry is None and not fit_carry:
        fitted_carry = np.nan

    return round(float(spread), PARAMETER_DECIMALS), (
        fitted_carry if carry is not None else round(float(fitted_carry), PARAMETER_DECIMALS))


POINTS = ("plus_raw", "plus_se")
RUNS = ("runs_saved_per_600_pa", "standard_error_per_600_pa")


def panel_through(table, season, floor_pa=PAST_SEASON_FLOOR_PA, unit=POINTS):
    """
    What the filter needs for one season's estimates: every usable season
    up to `season`, for the hitters with at least one qualified season
    among them.

    Returns (batters, deviations, standard errors, levels, qualified):
    the middle two are (hitters, seasons) with NaN where there is no
    usable season; levels is the plain mean of each season's qualified
    hitters; qualified marks the hitters qualified in `season`.
    floor_pa=None uses qualified seasons only.
    """

    value, error = unit
    past = table[table["game_year"] <= season]

    if past.duplicated(["batter", "game_year"]).any():
        raise SystemExit("A hitter-season appears twice in the table of hitter-seasons.")

    seasons = np.arange(past["game_year"].min(), season + 1)
    missing = sorted(set(seasons) - set(past.loc[past["qualified"], "game_year"]))
    if missing:
        raise SystemExit(f"No qualified hitters in {missing}; the seasons must be consecutive.")

    usable = past["qualified"].to_numpy(bool)
    if floor_pa is not None:
        usable = usable | sv.meets_floor(past, floor_pa)
    past = past[usable]

    gaps = past[[value, error]].isna().any(axis=1) | ~(past[error] > 0)
    if gaps.any():
        raise SystemExit(f"{int(gaps.sum())} usable hitter-seasons have no value or no standard error.")

    past = past[past["batter"].isin(past.loc[past["qualified"], "batter"])]
    levels = past[past["qualified"]].groupby("game_year")[value].mean()
    past = past.assign(deviation=past[value] - past["game_year"].map(levels))

    batters = np.sort(past["batter"].unique())

    def wide(column):
        return (past.pivot(index="batter", columns="game_year", values=column)
                .reindex(index=batters, columns=seasons).to_numpy(dtype=float))

    now = past[(past["game_year"] == season) & past["qualified"]]

    return batters, wide("deviation"), wide(error), levels, np.isin(batters, now["batter"])


def estimate_season(table, season, floor_pa=PAST_SEASON_FLOOR_PA, carry=None, hide_past=False,
                    unit=POINTS):
    """
    The estimate for every hitter qualified in `season`, from the seasons
    up to it, in runs per 600 PA. Returns (estimates, parameters).

    carry holds that parameter fixed. hide_past keeps the fitted numbers
    but blanks every season before this one. The parameters are in the
    model's unit, points by default.
    """

    batters, deviations, errors, levels, now = panel_through(table, season, floor_pa, unit)
    spread, fitted_carry = fit_model(deviations, errors, carry=carry)

    if hide_past:
        deviations = deviations.copy()
        deviations[:, :-1] = np.nan

    # With one season the carry is not used: there is no step to take.
    step = 1.0 if np.isnan(fitted_carry) else fitted_carry
    mean, variance, weight, _ = filter_hitters(deviations, errors, spread, step)

    used = ~np.isnan(deviations)
    years = np.arange(season - deviations.shape[1] + 1, season + 1)
    level = float(levels[season])

    estimates = pd.DataFrame({
        "batter": batters,
        "game_year": season,
        "seasons_used": used.sum(axis=1),
        "seasons_used_list": [" ".join(str(y) for y in years[row]) for row in used],
        "level": level,
        "estimate": level + mean,
        "estimate_sd": np.sqrt(variance),
        "forecast": level + fitted_carry * mean,
        "forecast_sd": np.sqrt(fitted_carry ** 2 * variance + (1 - fitted_carry ** 2) * spread ** 2),
        "weight_this_season": weight,
    })[now].reset_index(drop=True)

    if unit == POINTS:
        league = table.loc[table["game_year"] == season, "league_chase_cost_per_600_pa"].iloc[0]
        for column in ("level", "estimate", "forecast"):
            estimates[column] = (estimates[column] - 100) * league / 100
        for column in ("estimate_sd", "forecast_sd"):
            estimates[column] = estimates[column] * league / 100

    parameters = {"game_year": season, "spread": spread, "carry": fitted_carry, "level": level,
                  "hitters_fit": len(batters), "hitter_seasons_fit": int((~np.isnan(errors)).sum()),
                  "yearly_change_sd": spread * np.sqrt(1 - fitted_carry ** 2)}

    return estimates, parameters


def weighted_seasons(table, season, season_weights=SEASON_WEIGHTS):
    """
    The simple rule beside the model: the last few seasons' distances from
    the level, averaged with season_weights (this season first) times
    1 / SE^2, and pulled toward the level by 1 / spread^2. The spread is
    the model's, fit on the seasons up to this one; there is no carry.
    Returns batter, game_year and the estimate in runs per 600 PA.
    """

    batters, deviations, errors, levels, now = panel_through(table, season)
    spread, _ = fit_model(deviations, errors)
    share = np.zeros(deviations.shape[1])
    for back, weight in enumerate(season_weights[:len(share)]):
        share[-1 - back] = weight / season_weights[0]

    precision = np.where(np.isnan(deviations), 0.0, share / errors ** 2)
    mean = (precision * np.nan_to_num(deviations)).sum(axis=1) / (precision.sum(axis=1) + 1 / spread ** 2)
    league = table.loc[table["game_year"] == season, "league_chase_cost_per_600_pa"].iloc[0]

    return pd.DataFrame({"batter": batters, "game_year": season,
                         "estimate": (levels[season] + mean - 100) * league / 100})[now].reset_index(drop=True)


def parameter_errors(table, season, resamples=PARAMETER_RESAMPLES, seed=BOOTSTRAP_SEED):
    """
    Refit spread and carry on resampled hitters. Returns their standard
    deviations over the resamples, and the median and largest SD that
    refitting puts on a printed estimate (which the posterior sd leaves
    out), in points.
    """

    _, deviations, errors, _, now = panel_through(table, season)
    rng = np.random.default_rng(seed)
    fits, estimates = [], []

    for _ in range(resamples):
        times = np.bincount(rng.integers(0, len(deviations), len(deviations)), minlength=len(deviations))
        spread, carry = fit_model(deviations, errors, hitter_weights=times)
        fits.append((spread, carry))
        estimates.append(filter_hitters(deviations, errors, spread, carry)[0][now])

    fits = np.array(fits)
    moved = np.array(estimates).std(axis=0, ddof=1)

    return {"spread_se": fits[:, 0].std(ddof=1), "carry_se": fits[:, 1].std(ddof=1),
            "estimate_sd_from_refitting_median": np.median(moved),
            "estimate_sd_from_refitting_max": moved.max()}


def step_change(deviations, standard_errors, step):
    """
    Was one step between seasons bigger than the rest? Refits spread and
    carry with an extra variance on the change going into column `step`.
    Returns the extra SD, the refit normal year's SD, the likelihood ratio
    against no extra change and its p-value (half a chi-squared with one
    degree of freedom, since the extra variance cannot be negative), and
    the estimates after the last season.
    """

    def unpack(point):
        extra = np.zeros(deviations.shape[1])
        extra[step] = point[2] ** 2
        return np.exp(point[0]), expit(point[1]), extra

    def loss(point):
        return -filter_hitters(deviations, standard_errors, *unpack(point))[3].sum()

    spread, carry = fit_model(deviations, standard_errors)
    base = -filter_hitters(deviations, standard_errors, spread, carry)[3].sum()
    inside = np.clip(carry, 0.02, 0.98)      # a start on the boundary is stuck there
    start = np.array([np.log(spread), np.log(inside / (1 - inside)), 0.0])
    simplex = np.vstack([start, start + [0.05, 0, 0], start + [0, 0.2, 0], start + [0, 0, 0.3 * spread]])
    result = minimize(loss, start, method="Nelder-Mead",
                      options={"xatol": 1e-6, "fatol": 1e-7, "maxiter": 8000, "initial_simplex": simplex})

    if not result.success:
        raise RuntimeError(f"The fit of the extra change did not converge: {result.message}")

    fitted_spread, fitted_carry, extra = unpack(result.x)
    ratio = max(2 * (base - result.fun), 0.0)

    return {"extra_sd": abs(float(result.x[2])),
            "normal_sd": float(fitted_spread * np.sqrt(1 - fitted_carry ** 2)),
            "likelihood_ratio": ratio,
            "p_value": 1.0 if ratio == 0 else 0.5 * stats.chi2.sf(ratio, 1),
            "estimates": filter_hitters(deviations, standard_errors, fitted_spread, fitted_carry, extra)[0]}


def abs_step(table, season, abs_season=ABS_SEASON):
    """
    step_change for the step into the ABS season, on the seasons up to
    `season`: in points and in runs, the largest ratio at any other step
    (points), and how far the printed estimates would move (points).
    """

    _, deviations, errors, _, now = panel_through(table, season)
    column = deviations.shape[1] - 1 - (season - abs_season)
    points = step_change(deviations, errors, column)
    others = [step_change(deviations, errors, step)["likelihood_ratio"]
              for step in range(1, deviations.shape[1]) if step != column]
    _, run_deviations, run_errors, _, _ = panel_through(table, season, unit=RUNS)
    runs = step_change(run_deviations, run_errors, column)
    moved = np.abs(points["estimates"] - filter_hitters(deviations, errors, *fit_model(deviations, errors))[0])[now]

    out = {name: points[name] for name in ("extra_sd", "normal_sd", "likelihood_ratio", "p_value")}
    out.update({"likelihood_ratio_in_runs": runs["likelihood_ratio"], "extra_sd_in_runs": runs["extra_sd"],
                "largest_other_likelihood_ratio": max(others, default=0.0),
                "estimates_would_move_median": np.median(moved), "estimates_would_move_max": moved.max()})
    out.update(unit_spreads(table, abs_season))

    # Rounded like the fitted numbers, so a rerun elsewhere writes the
    # same file; the p-value is small and is left alone.
    return {name: value if name == "p_value" else round(float(value), PARAMETER_DECIMALS)
            for name, value in out.items()}


def unit_spreads(table, season=ABS_SEASON, resamples=BOOTSTRAP_RESAMPLES, seed=BOOTSTRAP_SEED):
    """
    How the spread of real talent among qualified hitters moved into
    `season`, in points and in runs: the root of (variance of the raw
    values minus their mean SE^2), this season over the last one, with a
    95% interval over resampled hitters. A unit that takes out all of a
    stretched scale would sit at 1.
    """

    two = table[table["qualified"] & table["game_year"].isin([season - 1, season])]
    batters, code = np.unique(two["batter"], return_inverse=True)
    draws = np.vstack([np.ones(len(batters)), hitter_draws(len(batters), resamples, seed)])
    out = {}

    for name, (value, error) in (("points", POINTS), ("runs", RUNS)):
        spreads = []
        for year in (season - 1, season):
            here = (two["game_year"] == year).to_numpy()
            times = draws[:, code[here]]
            x, noise = two.loc[here, value].to_numpy(float), two.loc[here, error].to_numpy(float) ** 2
            count = times.sum(axis=1)
            mean = times @ x / count
            variance = (times @ x ** 2 / count - mean ** 2) * count / (count - 1) - times @ noise / count
            spreads.append(np.sqrt(np.clip(variance, 0, None)))
        ratio = spreads[1] / spreads[0]
        out[f"spread_ratio_in_{name}"] = ratio[0]
        out[f"spread_ratio_in_{name}_low"], out[f"spread_ratio_in_{name}_high"] = np.percentile(
            ratio[1:], [2.5, 97.5])

    return out


# --------------------------------------------------
# THE COMPARISONS
# --------------------------------------------------

def last_season_columns(table):
    """For each qualified hitter-season: last season's headline (NaN if the
    hitter did not qualify then) and the plain average of every qualified
    season's headline so far."""

    board = table[table["qualified"]].sort_values(["batter", "game_year"])
    last = board[["batter", "game_year", "headline"]].assign(game_year=board["game_year"] + 1)
    out = board[["batter", "game_year", "headline"]].merge(
        last.rename(columns={"headline": "last_headline"}), on=["batter", "game_year"], how="left")
    out["average_all"] = out.groupby("batter")["headline"].transform(lambda s: s.expanding().mean())

    return out.drop(columns="headline")


def fit_fixed_weight(pairs, season):
    """
    The weight on this season in w * this + (1 - w) * last that would have
    predicted best, from pairs whose outcome was in by the end of
    `season`. NaN when there is none. Held to 0-1.
    """

    done = pairs[(pairs["season_1"] + 1 <= season) & pairs["last_headline"].notna()]

    if done.empty:
        return np.nan

    gap = done["headline"] - done["last_headline"]
    weight = (gap * (done["outcome"] - done["last_headline"])).sum() / (gap ** 2).sum()

    return float(np.clip(weight, 0, 1))


def scoring_pairs(table, seasons, floor_pa):
    """(First season, next season) pairs with the outcome and the weight.
    floor_pa=None: qualified in both, each pair counted once."""

    pairs = sv.pair_seasons(table, floor_pa, seasons=seasons)
    weight = np.ones(len(pairs)) if floor_pa is None else pairs["opportunities_2"].to_numpy(float)

    return pd.DataFrame({
        "batter": pairs["batter"], "season_1": pairs["season_1"],
        "outcome": pairs["runs_saved_per_600_pa_2"], "outcome_se": pairs["standard_error_per_600_pa_2"],
        "weight": weight, "chase_rate": pairs["chase_rate_1"],
        "headline": pairs["headline_1"], "headline_sd": pairs["headline_sd_1"],
        "two_part": pairs["two_part_1"],
    })


def add_methods(pairs, table, survivors, estimates):
    """
    Every method's number beside each pair. `estimates` is {method:
    table from estimate_season for all seasons}; `survivors` is the
    qualified-in-both pairs the fixed weight is fit on.
    """

    pairs = pairs.merge(last_season_columns(table), left_on=["batter", "season_1"],
                        right_on=["batter", "game_year"], how="left").drop(columns="game_year")
    known = pairs["last_headline"].notna()

    def blend(weight):
        return np.where(known, weight * pairs["headline"] + (1 - weight) * pairs["last_headline"],
                        pairs["headline"])

    pairs["average_two"] = blend(0.5)
    pairs["fixed_60_40"] = blend(FIXED_WEIGHT)

    survivors = survivors.merge(last_season_columns(table), left_on=["batter", "season_1"],
                                right_on=["batter", "game_year"], how="left")
    weights = {season: fit_fixed_weight(survivors, season) for season in sorted(pairs["season_1"].unique())}
    fitted = pairs["season_1"].map(weights)
    pairs["fixed_fitted"] = np.where(fitted.isna(), np.nan, blend(fitted))

    for method, frame in estimates.items():
        columns = {"estimate": method}
        if method == "multi":
            columns.update({"forecast": "multi_next", "forecast_sd": "multi_next_sd",
                            "estimate_sd": "multi_sd", "seasons_used": "seasons_used"})
        before = len(pairs)
        pairs = pairs.merge(frame[["batter", "game_year", *columns]].rename(columns=columns),
                            left_on=["batter", "season_1"], right_on=["batter", "game_year"],
                            how="left").drop(columns="game_year")
        if len(pairs) != before or pairs[method].isna().any():
            raise SystemExit(f"The {method} estimates do not cover every qualified hitter once.")

    return pairs, weights


def group_mask(pairs, group):
    return {
        "everyone": np.ones(len(pairs), dtype=bool),
        "has_past": (pairs["seasons_used"] > 1).to_numpy(),
        "last_qualified": pairs["last_headline"].notna().to_numpy(),
        "no_past": (pairs["seasons_used"] == 1).to_numpy(),
    }[group]


def hitter_draws(hitters, resamples=BOOTSTRAP_RESAMPLES, seed=BOOTSTRAP_SEED):
    """(resamples, hitters): how many times each hitter is drawn."""

    rng = np.random.default_rng(seed)
    return np.array([np.bincount(rng.integers(0, hitters, hitters), minlength=hitters)
                     for _ in range(resamples)], dtype=float)


def resampled_mean(values, weights, batters, draws=None, resamples=BOOTSTRAP_RESAMPLES):
    """Weighted means of `values` over resampled hitters (whole hitters,
    all their rows). `values` is (rows,) or (rows, k)."""

    values = np.asarray(values, float).reshape(len(values), -1)
    weights = np.asarray(weights, float)
    _, code = np.unique(np.asarray(batters), return_inverse=True)
    hitters = code.max() + 1
    draws = hitter_draws(hitters, resamples) if draws is None else draws
    top = np.column_stack([np.bincount(code, weights=weights * values[:, j], minlength=hitters)
                           for j in range(values.shape[1])])
    bottom = np.bincount(code, weights=weights, minlength=hitters)

    return (draws @ top) / (draws @ bottom)[:, None]


def score_methods(pairs, against="headline", resamples=BOOTSTRAP_RESAMPLES):
    """
    One row per method with a number on every pair: squared error on the
    raw outcome, the difference from `against` with its hitter-resampled
    95% interval, the same with the outcome's own sampling noise taken
    out of the base, the mean miss (outcome minus number), the slope of
    the outcome on the number, and the mean within-season correlation.
    """

    weight = pairs["weight"].to_numpy(float)
    outcome = pairs["outcome"].to_numpy(float)
    noise = np.average(pairs["outcome_se"] ** 2, weights=weight)
    methods = [m for m in METHODS if m in pairs and pairs[m].notna().all()]
    errors = np.column_stack([(outcome - pairs[m].to_numpy(float)) ** 2 for m in methods])
    base = errors[:, methods.index(against)]
    draws = resampled_mean(errors - base[:, None], weight, pairs["batter"], resamples=resamples)
    base_error = np.average(base, weights=weight)
    rows = []

    for position, method in enumerate(methods):
        number = pairs[method].to_numpy(float)
        mean_error = np.average(errors[:, position], weights=weight)
        difference = mean_error - base_error
        low, high = np.percentile(draws[:, position], [2.5, 97.5])
        within = [np.corrcoef(g[method], g["outcome"])[0, 1] for _, g in pairs.groupby("season_1")]
        rows.append({
            "method": method, "pairs": len(pairs), "hitters": pairs["batter"].nunique(),
            "mse": mean_error, "outcome_noise": noise, "difference": difference,
            "ci_low": low, "ci_high": high, "difference_pct": 100 * difference / base_error,
            "difference_pct_noise_out": 100 * difference / (base_error - noise),
            "mean_miss": np.average(outcome - number, weights=weight),
            "slope": sv.shrinkage_score(number, outcome, weight)["calibration_slope"],
            "r_within_season": float(np.mean(within)),
        })

    return pd.DataFrame(rows)


def against_simple(samples, method="multi", rules=SIMPLE_RULES):
    """
    `method` scored against each simple weighting on the same pairs: one
    row per sample, rule and group ("everyone", and "last_qualified",
    where the two-season rules have both their seasons). A rule without a
    number in the first test season is compared on the later ones.
    """

    rows = []
    for sample, pairs in samples.items():
        for rule in rules:
            for group in ("everyone", "last_qualified"):
                part = pairs[group_mask(pairs, group) & pairs[rule].notna()]
                part = part.drop(columns=[m for m in METHODS if m in part and m not in (method, rule)])
                scored = score_methods(part, against=rule).set_index("method")
                rows.append({"sample": sample, "group": group, "against": rule, "method": method,
                             "first_season_from": part["season_1"].min(), "first_season_to": part["season_1"].max(),
                             "against_mse": scored.loc[rule, "mse"],
                             **scored.loc[method, ["pairs", "hitters", "mse", "difference", "ci_low", "ci_high"]]})

    return pd.DataFrame(rows)


def share_of_move(pairs, method, against="headline", resamples=BOOTSTRAP_RESAMPLES):
    """Of the distance from `against` to `method`, the share next season
    sided with (least squares through zero): 1 = all of it, 0.5 = break
    even, 0 = none. With its 95% interval."""

    move = (pairs[method] - pairs[against]).to_numpy(float)
    after = (pairs["outcome"] - pairs[against]).to_numpy(float)
    weight = pairs["weight"].to_numpy(float)
    both = np.column_stack([move * after, move ** 2])
    draws = resampled_mean(both, weight, pairs["batter"], resamples=resamples)
    top, bottom = np.average(both, axis=0, weights=weight)
    low, high = np.percentile(draws[:, 0] / draws[:, 1], [2.5, 97.5])

    return top / bottom, low, high


def coverage(pairs, number, sd, levels=COVERAGE_LEVELS, resamples=BOOTSTRAP_RESAMPLES):
    """
    How often next season's raw value lands inside the interval around
    `number`: sqrt(sd^2 + that season's own SE^2), Normal. One row per
    level, unweighted, with a hitter-resampled 95% interval of the share.
    """

    z = np.abs(pairs["outcome"] - pairs[number]) / np.sqrt(pairs[sd] ** 2 + pairs["outcome_se"] ** 2)
    rows = []

    for level in levels:
        inside = (z <= stats.norm.ppf(0.5 + level / 2)).to_numpy(float)
        low, high = np.percentile(
            resampled_mean(inside, np.ones(len(inside)), pairs["batter"], resamples=resamples), [2.5, 97.5])
        rows.append({"level": level, "share_inside": inside.mean(), "ci_low": low, "ci_high": high,
                     "pairs": len(pairs)})

    return pd.DataFrame(rows)


def chase_rate_ends(pairs, methods=("headline", "two_part", "multi"), resamples=BOOTSTRAP_RESAMPLES):
    """Mean miss (next season's raw minus the number) in the most selective
    and the heaviest-chasing tenth by first-season chase rate, within each
    season."""

    rank = pairs.groupby("season_1")["chase_rate"].rank(pct=True)
    rows = []

    for end, mask in (("most selective tenth", rank <= 0.1), ("heaviest-chasing tenth", rank > 0.9)):
        part = pairs[mask]
        for method in methods:
            miss = (part["outcome"] - part[method]).to_numpy(float)
            draws = resampled_mean(miss, part["weight"], part["batter"], resamples=resamples)
            rows.append({"end": end, "method": method, "pairs": len(part),
                         "mean_miss": np.average(miss, weights=part["weight"]),
                         "mean_miss_se": draws.std(ddof=1)})

    return pd.DataFrame(rows)


# --------------------------------------------------
# READING ONE SEASON PAIR, AND THE 2027 FOLD
# --------------------------------------------------

def read_pair(wide, qualified):
    """
    SUPPORTS, AGAINST or INCONCLUSIVE (see the docstring). `wide` and
    `qualified` are score_methods rows of the 100 PA sample and of the
    hitters qualified in both seasons.
    """

    if wide["ci_high"] < 0 and qualified["difference"] < 0:
        return "SUPPORTS"

    if wide["ci_low"] > 0 and qualified["difference"] > 0:
        return "AGAINST"

    return "INCONCLUSIVE"


def read_coverage(pairs, level=COVERAGE_LEVEL_READ, allowed=COVERAGE_SE_ALLOWED):
    """(share inside, holds): is the share inside the interval within
    `allowed` binomial standard errors of `level`? For one season pair,
    where each hitter appears once."""

    share = float(coverage(pairs, "multi_next", "multi_next_sd", (level,), resamples=2)
                  ["share_inside"].iloc[0])

    return share, bool(abs(share - level) <= allowed * np.sqrt(level * (1 - level) / len(pairs)))


def recorded_drift(parameters, recorded=None, tolerance=RECORDED_TOLERANCE):
    """The names of the 2026 fitted numbers that are not the ones written
    down (an empty list when all match)."""

    recorded = RECORDED_2026 if recorded is None else recorded
    return [name for name, value in recorded.items() if abs(parameters[name] - value) > tolerance]


def check_recorded(parameters, recorded=None, tolerance=RECORDED_TOLERANCE):
    """Stop if the 2026 fit is not the one written down."""

    recorded = RECORDED_2026 if recorded is None else recorded

    for name in recorded_drift(parameters, recorded, tolerance):
        raise SystemExit(
            f"The {OUT_OF_SAMPLE_FIT_SEASON} fit is not the one written down before "
            f"{OUT_OF_SAMPLE_SCORE_SEASON}: {name} is {parameters[name]:.4f}, recorded {recorded[name]}. "
            "The 2021-2026 pitches or step 04 have changed since. Restore them, or score the "
            "committed multiseason_estimate_2026.csv by hand and say so.")


def fold_status(table, score_season=OUT_OF_SAMPLE_SCORE_SEASON,
                full_season_share=OUT_OF_SAMPLE_FULL_SEASON_SHARE):
    """(ready, words)."""

    there = table[table["game_year"] == score_season]

    if there.empty or not there["qualified"].any():
        return False, f"waiting for {score_season}"

    share = float(there["season_share"].iloc[0])

    if share < full_season_share:
        return False, (f"waiting for {score_season} to finish ({share:.0%} of a full season's games are "
                       f"in the pitch file; it is scored once, at {full_season_share:.0%} or more)")

    return True, f"scored on {score_season} ({share:.0%} of a full season's games)"


# --------------------------------------------------
# PUTTING IT TOGETHER
# --------------------------------------------------

def all_estimates(table, seasons, **options):
    """estimate_season for each season, each fit on the seasons up to it."""

    out = [estimate_season(table, season, **options) for season in seasons]
    return pd.concat([e for e, _ in out], ignore_index=True), pd.DataFrame([p for _, p in out])


def build_pairs(table, seasons, estimates):
    """{sample: pairs with every method}, and the fitted fixed weights."""

    all_seasons = sorted(table.loc[table["qualified"], "game_year"].unique())
    earlier = [s for s in all_seasons if s + 1 in all_seasons and s <= max(seasons)]
    survivors = scoring_pairs(table, earlier, None)
    out = {}

    for sample, floor in (("qualified both", None), ("100+ PA", SECOND_SEASON_FLOOR_PA)):
        out[sample], weights = add_methods(scoring_pairs(table, seasons, floor), table, survivors, estimates)

    return out, weights


def summarise(samples, tested):
    """score_methods for every sample, group and set of seasons."""

    rows = []
    spans = [("pooled", tested), ("from the first fitted weight", tested[1:])]
    spans += [(str(season), [season]) for season in tested]

    for sample, pairs in samples.items():
        for span, seasons in spans:
            for group in GROUPS:
                part = pairs[pairs["season_1"].isin(seasons) & group_mask(pairs, group)]
                if group != "everyone" and span not in ("pooled",):
                    continue
                if len(part) < 20:
                    continue
                rows.append(score_methods(part).assign(
                    sample=sample, group=group, span=span, first_season_from=min(seasons),
                    first_season_to=max(seasons)))

    out = pd.concat(rows, ignore_index=True)
    first = ["sample", "group", "span", "first_season_from", "first_season_to", "method"]
    return out[first + [c for c in out.columns if c not in first]]


VARIANTS = {
    "as printed (100 PA floor for earlier seasons)": {},
    "earlier seasons only if qualified": {"floor_pa": None},
    "earlier seasons from 50 PA": {"floor_pa": 50},
    "earlier seasons from 20 PA": {"floor_pa": 20},
    "carried over in runs instead of xChase+ points": {"unit": RUNS},
    "no year-to-year change (carry = 1)": {"carry": 1.0},
    "earlier seasons hidden": {"hide_past": True},
}


def score_variants(table, seasons):
    """The squared error of `multi` under each other choice of design."""

    rows = []
    for name, options in VARIANTS.items():
        estimates, _ = all_estimates(table, seasons, **options)
        for sample, floor in (("qualified both", None), ("100+ PA", SECOND_SEASON_FLOOR_PA)):
            pairs = scoring_pairs(table, seasons, floor).merge(
                estimates[["batter", "game_year", "estimate"]], left_on=["batter", "season_1"],
                right_on=["batter", "game_year"], how="left")
            if pairs["estimate"].isna().any():
                raise SystemExit(f"The variant '{name}' does not cover every pair.")
            rows.append({"variant": name, "sample": sample, "pairs": len(pairs),
                         "mse": np.average((pairs["outcome"] - pairs["estimate"]) ** 2,
                                           weights=pairs["weight"])})
    return pd.DataFrame(rows)


def output_table(table, estimates):
    """The printed columns, best estimate first within each season."""

    board = table.loc[table["qualified"], ["batter", "player", "game_year", "plate_appearances",
                                           "headline", "headline_sd", "plus", "plus_posterior_sd",
                                           "league_chase_cost_per_600_pa"]]
    out = board.merge(estimates, on=["batter", "game_year"], how="outer", validate="one_to_one")

    if out[["player", "estimate"]].isna().any().any():
        raise SystemExit("The estimates and the leaderboard do not hold the same hitter-seasons.")

    per_run = 100 / out["league_chase_cost_per_600_pa"]
    out = pd.DataFrame({
        "batter": out["batter"], "player": out["player"], "game_year": out["game_year"],
        "plate_appearances": out["plate_appearances"],
        "seasons_used": out["seasons_used"], "seasons_used_list": out["seasons_used_list"],
        "xchase_plus": out["plus"], "xchase_plus_posterior_sd": out["plus_posterior_sd"],
        "xchase_plus_multi": 100 + out["estimate"] * per_run,
        "xchase_plus_multi_posterior_sd": out["estimate_sd"] * per_run,
        "multi_shift": 100 + out["estimate"] * per_run - out["plus"],
        "xchase_plus_next": 100 + out["forecast"] * per_run,
        "xchase_plus_next_sd": out["forecast_sd"] * per_run,
        "weight_this_season": out["weight_this_season"],
        "runs_saved_shrunk": out["headline"], "runs_saved_multi": out["estimate"],
        "runs_saved_multi_posterior_sd": out["estimate_sd"],
        "runs_saved_next": out["forecast"], "runs_saved_next_sd": out["forecast_sd"],
        "season_level": out["level"], "league_chase_cost_per_600_pa": out["league_chase_cost_per_600_pa"],
    })
    by_season = out.groupby("game_year")
    out.insert(3, "headline_rank", by_season["xchase_plus"].rank(ascending=False, method="min").astype(int))
    out.insert(4, "multi_rank", by_season["xchase_plus_multi"].rank(ascending=False, method="min").astype(int))

    return out.sort_values(["game_year", "multi_rank", "batter"]).reset_index(drop=True)


def run(table, parameter_resamples=PARAMETER_RESAMPLES):
    """Everything the outputs need, from the table of hitter-seasons
    (load() below, or a synthetic one)."""

    seasons = sorted(int(s) for s in table.loc[table["qualified"], "game_year"].unique())
    design = [s for s in seasons if s in DESIGN_SEASONS]
    tested = [s for s in design[1:] if s + 1 in design]

    if len(tested) < 2:
        raise SystemExit("The test needs at least four consecutive seasons.")

    estimates, parameters = all_estimates(table, seasons)
    comparisons = {
        "one_season": all_estimates(table, seasons, hide_past=True)[0],
        "no_change": all_estimates(table, seasons, carry=1.0)[0],
        "weights_543": pd.concat([weighted_seasons(table, season) for season in seasons], ignore_index=True),
        "multi": estimates,
    }
    samples, weights = build_pairs(table, tested, comparisons)
    summary = summarise(samples, tested)
    pick = summary[(summary["group"] == "everyone")
                   & (summary["method"] == OUT_OF_SAMPLE_METHOD)].set_index(["span", "sample"])

    readings = []
    for season in tested:
        pairs = samples["qualified both"]
        share, holds = read_coverage(pairs[pairs["season_1"] == season])
        readings.append({"season": season, "share_inside_80": share, "coverage_holds": holds,
                         "reading": read_pair(pick.loc[(str(season), "100+ PA")],
                                              pick.loc[(str(season), "qualified both")])})

    covered = pd.concat([
        coverage(samples["qualified both"], number, sd).assign(method=number)
        for number, sd in (("multi_next", "multi_next_sd"), ("headline", "headline_sd"))
    ], ignore_index=True)

    latest = seasons[-1]
    ready, status = fold_status(table)
    fold = None

    if ready:
        check_recorded(parameters.set_index("game_year").loc[OUT_OF_SAMPLE_FIT_SEASON])
        fold_samples, _ = build_pairs(table, [OUT_OF_SAMPLE_FIT_SEASON], comparisons)
        scored = {sample: score_methods(pairs) for sample, pairs in fold_samples.items()}
        rows = {sample: frame.set_index("method").loc[OUT_OF_SAMPLE_METHOD] for sample, frame in scored.items()}
        share, holds = read_coverage(fold_samples["qualified both"])
        fold = {"scores": pd.concat([frame.assign(sample=sample, group="everyone",
                                                  span=f"{OUT_OF_SAMPLE_SCORE_SEASON} fold")
                                     for sample, frame in scored.items()], ignore_index=True),
                "reading": read_pair(rows["100+ PA"], rows["qualified both"]),
                "share_inside_80": share, "coverage_holds": holds}

    return {
        "seasons": seasons, "tested": tested, "latest": latest,
        "estimates": output_table(table, estimates), "parameters": parameters,
        "parameter_errors": parameter_errors(table, latest, parameter_resamples),
        "abs_step": abs_step(table, latest) if seasons[0] < ABS_SEASON <= latest else None,
        "samples": samples, "weights": weights, "summary": summary,
        "against_simple": against_simple(samples),
        "move": {sample: share_of_move(pairs, "multi") for sample, pairs in samples.items()},
        "ends": chase_rate_ends(samples["qualified both"]),
        "coverage": covered, "variants": score_variants(table, tested),
        "readings": pd.DataFrame(readings), "fold_status": status, "fold": fold,
        "recorded_drift": recorded_drift(parameters.set_index("game_year").loc[OUT_OF_SAMPLE_FIT_SEASON])
        if OUT_OF_SAMPLE_FIT_SEASON in seasons else [],
    }


# --------------------------------------------------
# THE REPORT
# --------------------------------------------------

def md_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows])


def interval_words(row, digits=2):
    return f"{row['ci_low']:+.{digits}f} to {row['ci_high']:+.{digits}f}"


def verdict_words(row):
    """What a difference in squared error and its interval allow to be said."""

    if row["ci_high"] < 0:
        return "lower, and the interval excludes zero"
    if row["ci_low"] > 0:
        return "HIGHER, and the interval excludes zero"
    return "no clear difference: the interval spans zero"


def simple_rules_words(simple):
    """The finding against the simple weightings: which ones the model
    clearly beats in both samples, over everyone and where the two-season
    rules have both their seasons, and what follows."""

    rows = simple.set_index(["against", "group", "sample"]).sort_index()
    words = []
    for rule in SIMPLE_RULES:
        row = rows.loc[(rule, "everyone", "qualified both")]
        words.append(f"{row['difference']:+.2f} ({interval_words(row)}) against \"{METHODS[rule]}\"")
    clear = [rule for rule in SIMPLE_RULES if (rows.loc[rule, "ci_high"] < 0).all()]
    unclear = [rule for rule in SIMPLE_RULES if rule not in clear]
    text = "Against simple weights, on the hitters qualified in both, the model's difference is " + "; ".join(words) + ". "

    if not unclear:
        return text + "It is clearly lower than each of them in both samples and both groups below."

    text += ("It is not clearly better than " + ("any" if not clear else f"{len(unclear)}") + f" of the {len(SIMPLE_RULES)} "
             "once every sample and group below is read. ")
    if "weights_543" in unclear:
        text += ("So the finding is that earlier seasons help, and not that this model is needed to use them: "
                 "5/4/3 weights on the last three seasons do about as well. What the model adds is weights fit on "
                 "past seasons and an sd for each estimate and forecast.")
    return text.rstrip()


def report(out):
    """The markdown. Each sentence that states a conclusion is chosen from
    the numbers, so a rerun with other numbers says something else."""

    summary = out["summary"].set_index(["sample", "group", "span", "method"]).sort_index()
    tested, latest = out["tested"], out["latest"]
    main = {sample: summary.loc[(sample, "everyone", "pooled", "multi")] for sample in SAMPLES}
    base = {sample: summary.loc[(sample, "everyone", "pooled", "headline")] for sample in SAMPLES}
    fit = out["parameters"].set_index("game_year").loc[latest]
    errors = out["parameter_errors"]
    board = out["estimates"]
    now = board[board["game_year"] == latest]
    text = []

    text.append("# A multi-season estimate beside xChase+")
    text.append(
        f"From `scripts/30_build_multiseason_estimate.py`. The headline xChase+ says what a hitter's "
        f"chasing was worth in one season. `xchase_plus_multi` is a best guess of the hitter's level, "
        f"made from every season up to that one, and `xchase_plus_next` carries it one season forward. "
        f"The headline is unchanged, and the rankings and cards still use it. Errors are in runs per "
        f"600 PA; intervals resample whole hitters {BOOTSTRAP_RESAMPLES:,} times.")

    # ---------------- the finding
    both = main["qualified both"]
    wide = main["100+ PA"]
    clear = both["ci_high"] < 0 and wide["ci_high"] < 0
    text.append("## The finding")
    text.append(
        ("Earlier seasons help. " if clear else
         "The gain from earlier seasons is NOT clear in both samples. ")
        + f"Scored on the next season's raw runs saved, on {int(both['pairs'])} pairs of seasons "
        f"({int(both['hitters'])} hitters, first seasons {tested[0]}-{tested[-1]}, qualified in both), the "
        f"multi-season number's squared error is {both['mse']:.1f} against {base['qualified both']['mse']:.1f} "
        f"for the headline ({both['difference']:+.2f}, 95% interval {interval_words(both)}, "
        f"{both['difference_pct']:+.0f}%). About {both['outcome_noise']:.1f} of either figure is the next "
        f"season's own sampling noise, which no estimate can predict; with that out the change is "
        f"{both['difference_pct_noise_out']:+.0f}%. With the next season open to anyone with 100 PA "
        f"({int(wide['pairs'])} pairs, weighted by its pitches) it is {wide['mse']:.1f} against "
        f"{base['100+ PA']['mse']:.1f} ({wide['difference']:+.2f}, {interval_words(wide)}).")

    prototype = summary.loc[("qualified both", "last_qualified", "pooled", "fixed_60_40")]
    same = summary.loc[("qualified both", "last_qualified", "pooled", "multi")]
    size = abs(both["difference"]) - abs(prototype["difference"])
    size_words = ("about the same size as" if abs(size) < 0.25 else
                  "larger than" if size > 0 else "smaller than")
    text.append(
        f"The prototype was 0.6 x this season + 0.4 x last season, on the {int(prototype['pairs'])} pairs "
        f"with a qualified season the year before: {prototype['difference']:+.2f} "
        f"({interval_words(prototype)}), with weights picked on those same pairs. The model's gain over "
        f"every qualified hitter, rookies included, is {size_words} that; on the prototype's own pairs it "
        f"is {same['difference']:+.2f} ({interval_words(same)}).")
    text.append(simple_rules_words(out["against_simple"]))

    alone = summary.loc[("qualified both", "everyone", "pooled", "one_season")]
    text.append(
        f"The gain comes from the earlier seasons and not from the change of level: the same model with "
        f"them hidden is at {alone['difference']:+.2f} ({interval_words(alone)})."
        if clear and abs(alone["difference"]) < 0.25 * abs(both["difference"]) else
        f"The same model with the earlier seasons hidden is at {alone['difference']:+.2f} "
        f"({interval_words(alone)}), which is the part of the difference that is not the earlier seasons.")

    # ---------------- the tables
    text.append("## Every method, next season's raw runs saved")

    for sample, words in SAMPLES.items():
        rows = []
        pooled = summary.loc[(sample, "everyone", "pooled")]
        later = summary.loc[(sample, "everyone", "from the first fitted weight")]
        for method, label in METHODS.items():
            row = pooled.loc[method] if method in pooled.index else None
            late = later.loc[method]
            rows.append([
                label,
                "" if row is None else f"{row['mse']:.2f}",
                "" if row is None or method == "headline" else f"{row['difference']:+.2f}",
                "" if row is None or method == "headline" else interval_words(row),
                f"{late['mse']:.2f}",
                "" if method == "headline" else f"{late['difference']:+.2f} ({interval_words(late)})",
                f"{(late if row is None else row)['mean_miss']:+.2f}",
                f"{(late if row is None else row)['slope']:.2f}",
                f"{(late if row is None else row)['r_within_season']:.3f}",
            ])
        span = f"{tested[0]}-{tested[-1]}"
        text.append(f"**{words[0].upper() + words[1:]}** ({int(pooled.iloc[0]['pairs'])} pairs, "
                    f"{int(pooled.iloc[0]['hitters'])} hitters)")
        text.append(md_table(
            ["Method", f"MSE, {span}", "vs headline", "95% interval", f"MSE, {tested[1]}-{tested[-1]}",
             "vs headline (95% interval)", "Mean miss", "Slope", "r"], rows))

    simple = out["against_simple"]
    rows = [[row["sample"], METHODS[row["against"]], GROUPS[row["group"]], int(row["pairs"]),
             f"{row['against_mse']:.2f}", f"{row['mse']:.2f}", f"{row['difference']:+.2f} ({interval_words(row)})",
             verdict_words(row)] for _, row in simple.iterrows()]
    simple_table = md_table(["Sample", "Simple rule", "Hitters", "Pairs", "Its MSE", "Multi MSE",
                             "Multi minus rule (95% interval)", "Reading"], rows)

    fitted = ", ".join(f"{season}: {weight:.2f}" for season, weight in out["weights"].items()
                       if not np.isnan(weight))
    text.append(
        "Seasons are the first of each pair. Mean miss is next season's raw value minus the number; slope "
        "is that of the line of one on the other (1 = right size, under 1 = not pulled in enough for a forecast); r is "
        "the mean correlation within a season. The fitted weight on this season needs finished pairs with a "
        f"season before them, so it starts in {tested[1]} ({fitted}) and its last three columns are for that span.")

    text.append("## Is the model better than simple weights?")
    text.append(simple_table)
    text.append(
        "The 0.6 / 0.4 rules use the headline alone when the season before did not qualify, so over every hitter "
        "part of the model's edge on them is that it also uses short seasons and seasons further back. The 5/4/3 "
        "rule uses short seasons too, and was added after the other scores were known. "
        f"The rule with the fitted weight is compared from {tested[1]} on.")

    rows = []
    for season in tested:
        one = {sample: summary.loc[(sample, "everyone", str(season))] for sample in SAMPLES}
        read = out["readings"].set_index("season").loc[season]
        rows.append([f"{season} to {season + 1}", int(one["qualified both"].loc["multi", "pairs"]),
                     f"{one['qualified both'].loc['headline', 'mse']:.1f}",
                     f"{one['qualified both'].loc['multi', 'mse']:.1f}",
                     f"{one['qualified both'].loc['multi', 'difference']:+.2f} "
                     f"({interval_words(one['qualified both'].loc['multi'])})",
                     f"{one['100+ PA'].loc['multi', 'difference']:+.2f} "
                     f"({interval_words(one['100+ PA'].loc['multi'])})",
                     read["reading"], f"{read['share_inside_80']:.0%}"])
    better = sum(summary.loc[("qualified both", "everyone", str(s), "multi"), "difference"] < 0 for s in tested)
    text.append("## Season by season")
    text.append(md_table(["Pair", "Pairs", "Headline MSE", "Multi MSE", "Difference, qualified both",
                          "Difference, 100+ PA", "One-pair reading", "Inside the 80% interval"], rows))
    text.append(f"Lower error in {better} of {len(tested)} pairs of seasons.")

    rows = []
    for group, label in GROUPS.items():
        if ("qualified both", group, "pooled", "multi") not in summary.index:
            continue
        row = summary.loc[("qualified both", group, "pooled", "multi")]
        rows.append([label, int(row["pairs"]),
                     f"{summary.loc[('qualified both', group, 'pooled', 'headline'), 'mse']:.1f}",
                     f"{row['mse']:.1f}", f"{row['difference']:+.2f} ({interval_words(row)})"])
    text.append("## Who it helps")
    text.append(md_table(["Hitters (qualified in both)", "Pairs", "Headline MSE", "Multi MSE",
                          "Difference (95% interval)"], rows))
    if ("qualified both", "no_past", "pooled", "multi") in summary.index:
        rookies = summary.loc[("qualified both", "no_past", "pooled", "multi")]
        pair = summary.loc[("qualified both", "no_past", "pooled", "two_part")]
        text.append(
            f"A hitter with no earlier season of 100 PA gets one season's shrinkage and nothing more "
            f"({rookies['difference']:+.2f}, {interval_words(rookies)}). For those {int(rookies['pairs'])} pairs "
            f"the two-part number's difference from the headline is {pair['difference']:+.2f} "
            f"({interval_words(pair)}).")

    share, low, high = out["move"]["qualified both"]
    text.append(
        f"Next season sided with {share:.2f} of the move from the headline to the multi-season number "
        f"({low:.2f} to {high:.2f}; 0.5 is break even, 1 is all of it)."
        + (" Moves this size are about right." if low <= 1 <= high else
           " The moves are larger than next season bore out." if high < 1 else
           " The moves are smaller than next season bore out."))

    rows = [[row["end"], METHODS[row["method"]], int(row["pairs"]),
             f"{row['mean_miss']:+.2f} ± {row['mean_miss_se']:.2f}"] for _, row in out["ends"].iterrows()]
    ends = out["ends"].set_index(["end", "method"])
    heavy = ends.loc[("heaviest-chasing tenth", "multi")]
    heavy_base = ends.loc[("heaviest-chasing tenth", "headline")]
    text.append("## The heaviest and lightest chasers")
    text.append(md_table(["Tenth by first-season chase rate", "Method", "Pairs", "Mean miss ± SE"], rows))
    text.append(
        "The headline is known to run high on the heaviest chasers (one shrink factor for choices and contact; "
        "README, Limitations). "
        + ("The multi-season number still runs high on them, by "
           f"{abs(heavy['mean_miss']):.1f} runs against {abs(heavy_base['mean_miss']):.1f}: it shrinks the same "
           "total, so it narrows that miss and does not remove it."
           if heavy["mean_miss"] < -2 * heavy["mean_miss_se"]
           and abs(heavy["mean_miss"]) < abs(heavy_base["mean_miss"]) else
           "The multi-season number's miss there is "
           f"{heavy['mean_miss']:+.1f} ± {heavy['mean_miss_se']:.1f} runs, the headline's "
           f"{heavy_base['mean_miss']:+.1f} ± {heavy_base['mean_miss_se']:.1f}."))

    # ---------------- intervals
    text.append("## Do the intervals hold?")
    covered = out["coverage"].set_index(["method", "level"])
    rows = []
    for level in COVERAGE_LEVELS:
        a, b = covered.loc[("multi_next", level)], covered.loc[("headline", level)]
        rows.append([f"{level:.0%}", f"{a['share_inside']:.1%} ({a['ci_low']:.1%} to {a['ci_high']:.1%})",
                     f"{b['share_inside']:.1%} ({b['ci_low']:.1%} to {b['ci_high']:.1%})"])
    text.append(md_table(["Interval", "Forecast: share of next seasons inside",
                          "Headline ± its own SD, read as a forecast"], rows))
    holds = [covered.loc[("multi_next", level), "ci_low"] <= level <= covered.loc[("multi_next", level), "ci_high"]
             for level in COVERAGE_LEVELS]
    short = [covered.loc[("multi_next", level), "share_inside"] < level for level in COVERAGE_LEVELS]
    text.append(
        "Next season's raw value against the forecast's sd plus that season's own standard error. "
        + ("The forecast's intervals hold at all three widths"
           + (", each a little on the narrow side." if all(short) else ".") if all(holds) else
           f"The forecast's intervals miss at {sum(not h for h in holds)} of the {len(holds)} widths"
           + (", on the narrow side." if all(s for s, h in zip(short, holds) if not h) else "."))
        + " The headline's ± is for the season it was measured in and was never meant as a forecast.")

    # ---------------- parameters
    text.append("## The two fitted numbers")
    rows = [[int(row["game_year"]), int(row["hitters_fit"]), int(row["hitter_seasons_fit"]),
             f"{row['spread']:.2f}", "" if np.isnan(row["carry"]) else f"{row['carry']:.3f}",
             "" if np.isnan(row["carry"]) else f"{row['yearly_change_sd']:.1f}", f"{row['level']:.1f}"]
            for _, row in out["parameters"].iterrows()]
    text.append(md_table(["Fit through", "Hitters", "Hitter-seasons", "Spread of talent (SD, points)",
                          "Carry", "Real change in a year (SD, points)", "Season's level"], rows))
    text.append(
        f"Fit through {latest}: spread {fit['spread']:.2f} ± {errors['spread_se']:.2f}, carry {fit['carry']:.3f} ± "
        f"{errors['carry_se']:.3f} (hitters resampled and both refit). So about {fit['carry']:.0%} of a "
        f"hitter's distance from the average is still there a year later, and a hitter's real level moves by "
        f"about {fit['yearly_change_sd']:.1f} points a year (one SD). The printed sds take these two numbers as "
        f"known. Refitting them moves an estimate by {errors['estimate_sd_from_refitting_median']:.2f} points "
        f"(median SD over hitters; largest {errors['estimate_sd_from_refitting_max']:.2f}).")

    if out["abs_step"] is not None:
        step = out["abs_step"]
        cost = board.groupby("game_year")["league_chase_cost_per_600_pa"].first()
        text.append(
            f"**{ABS_SEASON} and the ABS box.** Each season is measured from its own level, so a shift common to "
            f"every hitter is out. The recorded zone is shorter in {ABS_SEASON}, and chasing cost the league "
            f"{cost[ABS_SEASON]:.1f} runs per 600 PA against {cost[ABS_SEASON - 1]:.1f} the season before. The model "
            f"works in points so that a stretch of the whole scale would drop out. In runs the step into {ABS_SEASON} looks much bigger than a normal "
            f"year's (likelihood ratio {step['likelihood_ratio_in_runs']:.1f}); in points "
            f"{step['likelihood_ratio']:.1f}."
            if step["likelihood_ratio_in_runs"] > 2 * step["likelihood_ratio"] + 2 else
            f"**{ABS_SEASON} and the ABS box.** Each season is measured from its own level, so a shift common to "
            f"every hitter is out. The likelihood ratio for an extra change into {ABS_SEASON} is "
            f"{step['likelihood_ratio']:.1f} in points and {step['likelihood_ratio_in_runs']:.1f} in runs.")
        ratios = {unit: [step[f"spread_ratio_in_{unit}{end}"] for end in ("", "_low", "_high")]
                  for unit in ("runs", "points")}
        text.append(
            f"The unit is a choice and not a finding. The league's cost in {ABS_SEASON} is "
            f"{cost[ABS_SEASON] / cost[ABS_SEASON - 1]:.0%} of {ABS_SEASON - 1}'s, and the spread of real talent among "
            f"qualified hitters is {ratios['runs'][0]:.0%} of {ABS_SEASON - 1}'s in runs ({ratios['runs'][1]:.0%} to "
            f"{ratios['runs'][2]:.0%}) and {ratios['points'][0]:.0%} in points ({ratios['points'][1]:.0%} to "
            f"{ratios['points'][2]:.0%}). "
            + ("Both intervals include 100%, so these seasons do not say which unit kept its size."
               if all(low <= 1 <= high for _, low, high in ratios.values()) else
               "Where an interval leaves out 100%, the spread in that unit changed, and the model, which holds the "
               "spread fixed, does not allow for it."))
        text.append(
            f"What is left in points is an extra change of {step['extra_sd']:.1f} points (SD) on top of a normal "
            f"year's {step['normal_sd']:.1f} (p = {step['p_value']:.3f}; the largest likelihood ratio at any other "
            f"step is {step['largest_other_likelihood_ratio']:.1f}). "
            + (f"So hitters moved a little more into {ABS_SEASON} than in a normal year, by this one reading. The new "
               "box is one possible reason; this cannot say. "
               if step["p_value"] < 0.05 else
               f"So there is no clear sign that hitters moved more into {ABS_SEASON} than in a normal year, though "
               "a small effect cannot be ruled out. ")
            + f"It is not used, because nothing before {OUT_OF_SAMPLE_SCORE_SEASON} can test it. Using it would "
            f"move the {latest} estimates by {step['estimates_would_move_median']:.1f} points at the median and "
            f"{step['estimates_would_move_max']:.1f} at most.")

    text.append("## Other ways to build it")
    variants = out["variants"].pivot(index="variant", columns="sample", values="mse")
    text.append(md_table(["Variant", "MSE, qualified both", "MSE, 100+ PA"],
                         [[name, f"{variants.loc[name, 'qualified both']:.2f}", f"{variants.loc[name, '100+ PA']:.2f}"]
                          for name in VARIANTS]))
    text.append(
        "The form of the model, the floor for earlier seasons and the unit were chosen with these seasons in "
        "view, after the prototype had shown a gain. The two fitted numbers never see the season they are "
        "scored on. So the size of the gain is out of sample for the fit and not for the idea.")

    # ---------------- who moves
    past = now[now["seasons_used"] > 1]
    text.append(f"## Who moves most in {latest}")
    text.append(
        f"{len(past)} of the {len(now)} qualified hitters have an earlier season to use. The shift has an SD of "
        f"{now['multi_shift'].std():.1f} points and a mean of {now['multi_shift'].mean():+.1f} (the level is the "
        f"plain mean, below the headline's target); {int((now['multi_shift'].abs() >= 5).sum())} hitters move by 5 "
        f"points or more. The median hitter with a past gives {past['weight_this_season'].median():.2f} of the "
        "weight to this season.")
    history = board[["batter", "game_year", "xchase_plus"]]

    def mover_rows(frame):
        rows = []
        for _, row in frame.iterrows():
            before = history[(history["batter"] == row["batter"]) & (history["game_year"] < latest)]
            words = ", ".join(f"{int(y)}: {v:.0f}" for y, v in zip(before["game_year"], before["xchase_plus"]))
            rows.append([row["player"], f"{row['xchase_plus']:.0f} ± {row['xchase_plus_posterior_sd']:.0f}",
                         f"{row['xchase_plus_multi']:.0f} ± {row['xchase_plus_multi_posterior_sd']:.0f}",
                         f"{row['multi_shift']:+.1f}", f"{row['headline_rank']} to {row['multi_rank']}",
                         int(row["seasons_used"]), words or "none qualified"])
        return rows

    header = ["Player", f"{latest} xChase+", "Multi-season", "Shift", "Rank", "Seasons used",
              "Headline in earlier qualified seasons"]
    order = past.sort_values(["multi_shift", "batter"])
    up = order[order["multi_shift"] > 0].iloc[::-1].head(MOVERS_SHOWN)
    down = order[order["multi_shift"] < 0].head(MOVERS_SHOWN)
    text.append(f"Up: {latest} was below what the earlier seasons say.")
    text.append(md_table(header, mover_rows(up)))
    text.append(f"Down: {latest} was above what the earlier seasons say.")
    text.append(md_table(header, mover_rows(down)))
    text.append(
        "A big shift says this season disagrees with the hitter's past. It cannot say which is right: a real "
        "change (a new approach, an injury, a new role) and a lucky season look the same here, and the model "
        "bets on a mix. For a hitter known to have changed on purpose, the headline may be the better guide.")
    top = now.sort_values(["multi_rank", "batter"]).head(5)
    text.append(f"Top of the {latest} list by the multi-season number: "
                + ", ".join(f"{row['player']} {row['xchase_plus_multi']:.0f} (headline {row['xchase_plus']:.0f})"
                            for _, row in top.iterrows()) + ".")

    # ---------------- the fold
    counts = out["readings"]["reading"].value_counts()
    text.append(f"## The {OUT_OF_SAMPLE_SCORE_SEASON} test")
    text.append(
        f"Status: **{out['fold_status']}**. Written 2026-12-21, before any {OUT_OF_SAMPLE_SCORE_SEASON} pitch: the "
        f"{OUT_OF_SAMPLE_FIT_SEASON} multi-season number against the {OUT_OF_SAMPLE_FIT_SEASON} headline, on "
        f"{OUT_OF_SAMPLE_SCORE_SEASON}'s raw runs saved, scored once on a finished season. SUPPORTS if the 95% "
        "interval of the difference on the 100 PA sample is wholly below zero and the error is lower on the "
        "hitters qualified in both; AGAINST if it is wholly above zero and the error is higher on both; "
        f"INCONCLUSIVE otherwise. Its 80% intervals should hold 80% of hitters within {COVERAGE_SE_ALLOWED:g} "
        f"binomial standard errors. The fit it will use is written in the script (spread {RECORDED_2026['spread']}, "
        f"carry {RECORDED_2026['carry']}, level {RECORDED_2026['level']})"
        + (". " if not out["recorded_drift"] else
           ", and THIS RUN NO LONGER GIVES IT (" + ", ".join(out["recorded_drift"]) + "): the pitches or step 04 "
           "have changed since. ")
        + f"The rule was set with the {len(tested)} earlier pairs in view. Read the same way, they come out "
        + ", ".join(f"{counts[name]} {name}" for name in ("SUPPORTS", "INCONCLUSIVE", "AGAINST") if name in counts)
        + f", and the 80% intervals hold in {int(out['readings']['coverage_holds'].sum())} of {len(tested)}.")

    if out["fold"] is not None:
        fold = out["fold"]
        rows = [[row["sample"], METHODS[row["method"]], int(row["pairs"]), f"{row['mse']:.2f}",
                 f"{row['difference']:+.2f} ({interval_words(row)})"] for _, row in fold["scores"].iterrows()]
        text.append(f"Reading: **{fold['reading']}**. Inside the 80% interval: {fold['share_inside_80']:.0%} ("
                    + ("holds" if fold["coverage_holds"] else "does not hold") + ").")
        text.append(md_table(["Sample", "Method", "Pairs", "MSE", "vs headline (95% interval)"], rows))

    text.append("## What it is not")
    text.append(
        "It is not what happened this season, so it does not replace the headline on a leaderboard or a card. It "
        "knows chasing and nothing else: no age, no injury, no swing change. Seasons before 2021 are not in the "
        "data, so a veteran has as little past in 2021 as a rookie. The hitters it is scored on are ones who came "
        "to the plate again. It shrinks the total and not choices and contact apart; a version that carries the "
        "two parts across seasons has not been tried.")

    return "\n\n".join(text) + "\n"


def summary_file(out):
    """Every number the report quotes, in one table (rows named by `test`)."""

    parts = [out["summary"].assign(test="next_season")]
    parts.append(out["against_simple"].assign(test="next_season_against_simple_weights", span="pooled"))
    parts.append(pd.DataFrame([{"test": "share_of_move", "sample": sample, "method": "multi", "value": v[0],
                                "ci_low": v[1], "ci_high": v[2]} for sample, v in out["move"].items()]))
    parts.append(out["coverage"].assign(test="coverage", sample="qualified both").rename(
        columns={"share_inside": "value"}))
    parts.append(out["ends"].rename(columns={"end": "group"}).assign(test="chase_rate_ends",
                                                                    sample="qualified both"))
    parts.append(out["variants"].rename(columns={"variant": "group"}).assign(test="variant", method="multi"))
    parts.append(out["readings"].assign(test="one_pair_reading", method="multi",
                                        span=out["readings"]["season"].astype(str),
                                        value=out["readings"]["share_inside_80"]).drop(
        columns=["season", "share_inside_80"]))
    if out["fold"] is None:
        parts.append(pd.DataFrame([{"test": f"{OUT_OF_SAMPLE_SCORE_SEASON}_fold", "method": OUT_OF_SAMPLE_METHOD,
                                    "reading": out["fold_status"]}]))
    else:
        parts.append(out["fold"]["scores"].assign(test=f"{OUT_OF_SAMPLE_SCORE_SEASON}_fold"))
        parts.append(pd.DataFrame([{"test": f"{OUT_OF_SAMPLE_SCORE_SEASON}_fold", "method": OUT_OF_SAMPLE_METHOD,
                                    "reading": out["fold"]["reading"], "value": out["fold"]["share_inside_80"],
                                    "coverage_holds": out["fold"]["coverage_holds"]}]))

    combined = pd.concat(parts, ignore_index=True)
    first = ["test", "sample", "group", "span", "method", "reading", "value"]
    return combined[first + [c for c in combined.columns if c not in first]]


# --------------------------------------------------
# FILES
# --------------------------------------------------

def load(project_dir):
    """Every hitter-season (survivorship.all_hitter_seasons, which stops
    unless it matches step 04), with step 04's shrunk columns beside the
    qualified ones."""

    project_dir = Path(project_dir)
    table = sv.all_hitter_seasons(project_dir, expected_contact=True)
    board = pd.read_csv(project_dir / "results" / "xchase" / "chase_cost_leaderboard_by_season.csv",
                        encoding="utf-8")
    columns = {
        "runs_saved_shrunk": "headline", "runs_saved_shrunk_two_part": "two_part",
        "xchase_plus_posterior_sd": "plus_posterior_sd",
    }
    missing = set(columns) - set(board.columns)
    if missing:
        raise SystemExit(f"The leaderboard has no {sorted(missing)}; rerun step 04 with --expected-contact.")

    table = table.merge(board[["batter", "game_year", *columns]].rename(columns=columns),
                        on=["batter", "game_year"], how="left", validate="one_to_one")
    table["headline_sd"] = table["plus_posterior_sd"] * table["league_chase_cost_per_600_pa"] / 100

    if table.loc[table["qualified"], ["headline", "two_part", "headline_sd"]].isna().any().any():
        raise SystemExit("A qualified hitter-season has no shrunk number on the leaderboard.")

    return table


def main():

    project_dir = Path(__file__).resolve().parents[1]
    out = run(load(project_dir))
    text = report(out)

    folder = project_dir / "results" / "xchase" / "multiseason"
    folder.mkdir(parents=True, exist_ok=True)
    saved = []

    for season, frame in out["estimates"].groupby("game_year"):
        saved.append(folder / f"multiseason_estimate_{season}.csv")
        frame.to_csv(saved[-1], index=False, encoding="utf-8")

    saved.append(folder / "multiseason_parameters.csv")
    parameters = out["parameters"].copy()
    for name, value in out["parameter_errors"].items():
        parameters.loc[parameters["game_year"] == out["latest"], name] = value
    if out["abs_step"] is not None:
        for name, value in out["abs_step"].items():
            parameters.loc[parameters["game_year"] == out["latest"], f"abs_step_{name}"] = value
    parameters.to_csv(saved[-1], index=False, encoding="utf-8")

    saved.append(folder / "multiseason_summary.csv")
    summary_file(out).to_csv(saved[-1], index=False, encoding="utf-8")

    saved.append(folder / "multiseason_estimate.md")
    with open(saved[-1], "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)

    print("Multi-season estimate, xChase+")
    print()
    print(out["parameters"].round(4).to_string(index=False))
    print()
    shown = out["summary"]
    shown = shown[(shown["span"] == "pooled") & (shown["group"] == "everyone")]
    print(shown[["sample", "method", "pairs", "mse", "difference", "ci_low", "ci_high", "difference_pct",
                 "mean_miss", "slope", "r_within_season"]].round(3).to_string(index=False))
    print()
    print(out["readings"].round(3).to_string(index=False))
    print()
    print(f"The {OUT_OF_SAMPLE_SCORE_SEASON} fold: {out['fold_status']}.")
    if out["recorded_drift"]:
        print(f"WARNING: the {OUT_OF_SAMPLE_FIT_SEASON} fit is not the one written down for it "
              f"({', '.join(out['recorded_drift'])}).")
    if out["fold"] is not None:
        print(f"Reading: {out['fold']['reading']}.")
    print()
    print("Saved:")
    for path in saved:
        print(f"  {path.relative_to(project_dir)}")


if __name__ == "__main__":
    main()
