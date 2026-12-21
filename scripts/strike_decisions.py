"""
Pricing swings and takes at pitches IN the zone, the other half of a
hitter's swing decisions. Step 28 (28_build_strike_decisions.py) runs
these functions on the real pitches; tests/test_strike_decisions.py runs
them on synthetic ones.

WHY
  xChase+ looks only at pitches outside the zone. A hitter who seldom
  swings at anything looks good on it, because the strikes let go by are
  never counted. This prices the strikes the same way.

THE PRICE OF ONE SWING AT A STRIKE (step 04's rules, on in-zone pitches)

    swing_cost = value_if_taken - value_if_swung

  value_if_taken  weights "called strike" and "ball" by a called-strike
                  chance from a per-season logistic model fit on the
                  season's in-zone takes. Step 04's model uses distance
                  outside the zone, which an in-zone pitch does not have,
                  so this one uses depth inside each of the three edges
                  (side, top, bottom) and the count.
  value_if_swung  whiff or foul tip: a strike. Foul: a strike unless there
                  are already two. Ball in play: a straight line in
                  Savant's xwOBA, fit per season on in-zone balls in play
                  against the league value of their outcome. Same fit as
                  step 04, whose own line is fit on chases. A ball in play
                  with no xwOBA keeps its outcome's value, as there.

  Every value comes from that season's count run values, so the value of
  the current count cancels. A take costs 0. swing_cost is usually
  negative on a strike: swinging is worth more than taking.

THE LEAGUE'S CELLS
  season x count x zone cell x pitch group. The zone cells are Savant's
  nine, mirrored for left-handed hitters so a cell is the same place to
  every hitter (1, 4, 7 are the inside third for both). Pitch groups are
  leak_rules' (a rare or unlabelled type counts as offspeed). A zone cell
  is split by pitch group only where every group has at least
  MINIMUM_SWINGS_AND_TAKES swings and as many takes. Zone cells too thin
  even as a whole are pooled within their season and count.

A HITTER'S NUMBER IS SWING DECISIONS ONLY
  On each strike:

    strike_choices = (swung - league swing rate)
                     x (league swing value - league take value)

  which is chase_model.split_choices_contact, the split step 04 uses for
  chases. The two league values are the averages over the cell's swings.
  What the hitter's own swings produced is not in it.

  CELLS WHERE TAKING IS WORTH MORE (most of 3-0) KEEP THEIR SIGN. There a
  take earns runs and a swing gives them back. The number asks what a
  decision was worth, not whether the hitter swung, and 3-0 is where the
  league itself takes. Step 28 prints what dropping them would change.

KNOWN BIAS
  The league's swing value comes from strikes hitters chose to swing at.
  A strike they let go was probably a worse one to hit (a corner, a pitch
  they were not looking for), so a swing at it would probably have been
  worth less. The runs lost to takes are therefore probably overstated,
  and the data cannot say by how much.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import SplineTransformer

from chase_model import (
    COUNTS_IN_ORDER,
    HALF_PLATE_PLUS_BALL,
    estimate_between_hitter_variance,
    shrink,
    split_choices_contact,
)

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

PLATE_APPEARANCES_PER_SEASON = 600

# A league cell needs this many swings AND this many takes; its swing
# value is a mean over the swings alone. Set before the results were
# looked at; step 28 reruns with 25, 100 and 200.
MINIMUM_SWINGS_AND_TAKES = 50

FINE_CELL = ("game_year", "balls", "strikes", "zone_cell", "pitch_group")
CELL_LEVELS = (
    FINE_CELL,
    ("game_year", "balls", "strikes", "zone_cell"),
    ("game_year", "balls", "strikes"),
)

# takes_too_many_strikes, on the SHRUNK number: at least this many runs
# per 600 PA below zero, and at least this many posterior SDs below zero
# (and swinging at fewer strikes than the league, see the function).
# Chosen on 2021-2026, so those seasons describe the rule and do not
# test it.
TOO_MANY_TAKES_RUNS = -3.0
TOO_MANY_TAKES_POSTERIOR_SDS = 1.5

# Depth inside each edge, in feet. The zone is about 0.83 ft from the
# middle to the side, so the last knot is near the middle of the plate.
DEPTH_KNOTS = (-0.12, 0.0, 0.08, 0.17, 0.30, 0.55)
DEPTHS = ("side_depth", "top_depth", "bottom_depth")

# Below this many the fits stop. Step 04 uses 1,000 chases in play.
MINIMUM_FOR_A_FIT = 1000

WHIFFS = {"swinging_strike", "swinging_strike_blocked", "foul_tip"}
FOULS = {"foul"}
IN_PLAY = {"hit_into_play"}
CALLED_STRIKES = {"called_strike"}
CALLED_BALLS = {"ball", "blocked_ball"}
IN_PLAY_HITS = ("single", "double", "triple", "home_run")


# --------------------------------------------------
# WHERE THE PITCH WAS
# --------------------------------------------------

MIRRORED_ZONE = {1: 3, 2: 2, 3: 1, 4: 6, 5: 5, 6: 4, 7: 9, 8: 8, 9: 7}


def zone_cell(zone, stand):
    """
    Savant's zones 1-9 (numbered from the catcher's view) turned to the
    hitter's side: 1, 4, 7 are the inside third and 3, 6, 9 the outside
    third for hitters of either hand.
    """

    zone = pd.Series(zone)
    stand = pd.Series(stand, index=zone.index)

    if not zone.isin(list(MIRRORED_ZONE)).all():
        raise ValueError("zone_cell only knows Savant's in-zone cells, 1 to 9.")
    if not stand.isin(["L", "R"]).all():
        raise ValueError("Every pitch needs the side the hitter stood on (L or R).")

    zone = zone.astype(int)

    return zone.where(stand == "R", zone.map(MIRRORED_ZONE)).astype(int)


def edge_depths(pitches):
    """Feet inside the side, the top and the bottom of the zone. Slightly
    negative where the ball only clipped the edge."""

    return pd.DataFrame({
        "side_depth": HALF_PLATE_PLUS_BALL - pitches["plate_x"].abs(),
        "top_depth": pitches["sz_top"] - pitches["plate_z"],
        "bottom_depth": pitches["plate_z"] - pitches["sz_bot"],
    }, index=pitches.index).astype(float)


# --------------------------------------------------
# RUN VALUES
# --------------------------------------------------

class CountValues:
    """
    Step 04's value_at_count on whole columns. A fourth ball is a walk and
    a third strike a strikeout, both from the event table.
    """

    def __init__(self, count_values, event_values):

        self.first = int(count_values["game_year"].min())
        seasons = int(count_values["game_year"].max()) - self.first + 1
        self.table = np.full((seasons, 5, 4), np.nan)

        for row in count_values.itertuples():
            self.table[int(row.game_year) - self.first, int(row.balls), int(row.strikes)] = (
                row.run_value
            )

        for name, cells in (("walk", (4, slice(None))), ("strikeout", (slice(0, 4), 3))):
            for row in event_values[event_values["event"] == name].itertuples():
                self.table[(int(row.game_year) - self.first, *cells)] = row.run_value

    def at(self, season, balls, strikes):

        season = np.asarray(season, dtype=int) - self.first

        if len(season) and (season.min() < 0 or season.max() >= len(self.table)):
            raise RuntimeError("A season has no run value table. Rerun step 03.")

        values = self.table[season, np.asarray(balls, int), np.asarray(strikes, int)]

        if np.isnan(values).any():
            raise RuntimeError("A count, walk or strikeout has no run value. Rerun step 03.")

        return values


def in_play_outcome(events):
    """single / double / triple / home_run, or out for anything else."""

    return np.where(events.isin(IN_PLAY_HITS), events, "out")


def outcome_values(balls_in_play):
    """League average run value by season and outcome of a ball in play,
    from every ball in play (step 04's in_play_value_lookup). Needs
    game_year, events and plate_appearance_value."""

    outcome = pd.Series(in_play_outcome(balls_in_play["events"]),
                        index=balls_in_play.index, name="outcome")
    values = balls_in_play.groupby(["game_year", outcome])["plate_appearance_value"].mean()

    expected = balls_in_play["game_year"].nunique() * (len(IN_PLAY_HITS) + 1)
    if len(values) != expected or values.isna().any():
        raise RuntimeError("Some season is missing an in-play outcome.")

    return values


def fit_xwoba_line(xwoba, value, minimum=MINIMUM_FOR_A_FIT):
    """Step 04's line: value = intercept + slope * xwOBA, least squares.
    Returns (intercept, slope)."""

    xwoba, value = np.asarray(xwoba, float), np.asarray(value, float)

    if len(xwoba) < minimum:
        raise RuntimeError(f"Only {len(xwoba):,} balls in play have an xwOBA.")

    slope, intercept = np.polyfit(xwoba, value, 1)

    if slope <= 0:
        raise RuntimeError(f"The xwOBA line has a slope of {slope:.4f}. Check the column.")

    return intercept, slope


# --------------------------------------------------
# THE CALLED-STRIKE CHANCE OF AN IN-ZONE PITCH
# --------------------------------------------------

def in_zone_features(pitches):
    """A cubic spline of depth inside each edge, and an indicator for every
    count but 0-0. The same columns for any slice of pitches."""

    knots = np.array(DEPTH_KNOTS).reshape(-1, 1)
    blocks = []

    for name in DEPTHS:
        depth = pitches[name].to_numpy(float).clip(DEPTH_KNOTS[0], DEPTH_KNOTS[-1])
        spline = SplineTransformer(knots=knots, degree=3, include_bias=False,
                                   extrapolation="constant")
        blocks.append(spline.fit(knots).transform(depth.reshape(-1, 1)))

    balls, strikes = pitches["balls"].to_numpy(), pitches["strikes"].to_numpy()
    blocks.append(np.column_stack([
        (balls == b) & (strikes == s) for b, s in COUNTS_IN_ORDER[1:]
    ]).astype(float))

    return np.column_stack(blocks)


def called_strike_chance(pitches, minimum=MINIMUM_FOR_A_FIT):
    """
    The chance each in-zone pitch is called a strike if taken, from one
    logistic model per season fit on that season's in-zone takes. Swings
    are scored by a model that never saw them.
    """

    chance = pd.Series(np.nan, index=pitches.index)

    for season, one in pitches.groupby("game_year"):

        takes = one[one["is_swing"] == 0]
        called = takes["description"].isin(CALLED_STRIKES).astype(int)

        if len(takes) < minimum or called.nunique() < 2:
            raise RuntimeError(f"{season}: too few in-zone takes to fit the called-strike model.")

        model = LogisticRegression(C=10.0, max_iter=2000)
        model.fit(in_zone_features(takes), called)
        chance[one.index] = model.predict_proba(in_zone_features(one))[:, 1]

    return chance


# --------------------------------------------------
# PRICING EVERY STRIKE
# --------------------------------------------------

def swing_values(pitches, counts, outcomes, minimum=MINIMUM_FOR_A_FIT):
    """
    What each swing produced, in runs (blank on a take), by step 04's
    rules. The xwOBA line is fit per season on the balls in play passed
    in, so handed step 04's chases this returns step 04's value_if_swung;
    step 28 checks that it does. Returns (values, {season: (intercept,
    slope)}).
    """

    season = pitches["game_year"].to_numpy(int)
    balls = pitches["balls"].to_numpy(int)
    strikes = pitches["strikes"].to_numpy(int)
    description = pitches["description"]
    swung = pitches["is_swing"].to_numpy() == 1

    unknown = set(description[swung]) - WHIFFS - FOULS - IN_PLAY
    if unknown:
        raise RuntimeError(f"Swings with descriptions I cannot price: {sorted(unknown)}")

    in_play = description.isin(IN_PLAY).to_numpy()
    actual = np.full(len(pitches), np.nan)
    keys = pd.MultiIndex.from_arrays(
        [season[in_play], in_play_outcome(pitches.loc[in_play, "events"])])
    actual[in_play] = outcomes.reindex(keys).to_numpy()

    xwoba = pd.to_numeric(
        pitches["estimated_woba_using_speedangle"], errors="coerce").to_numpy(float)
    has_xwoba = in_play & np.isfinite(xwoba)
    fitted = np.full(len(pitches), np.nan)
    lines = {}

    for year in np.unique(season):
        rows = has_xwoba & (season == year)
        intercept, slope = fit_xwoba_line(xwoba[rows], actual[rows], minimum)
        fitted[rows] = intercept + slope * xwoba[rows]
        lines[int(year)] = (float(intercept), float(slope))

    values = np.select(
        [~swung, description.isin(WHIFFS), description.isin(FOULS), has_xwoba, in_play],
        [np.nan,
         counts.at(season, balls, strikes + 1),
         counts.at(season, balls, np.minimum(strikes + 1, 2)),
         fitted,
         actual],
        np.nan,
    )

    if np.isnan(values[swung]).any():
        raise RuntimeError("A swing has no value.")

    return values, lines


def price_strikes(pitches, counts, outcomes, minimum=MINIMUM_FOR_A_FIT):
    """
    Adds called_strike_rate, value_if_taken, value_if_swung (blank on a
    take) and swing_cost (0 on a take) to a frame of in-zone pitches.
    Returns (pitches, the xwOBA lines).
    """

    pitches = pitches.copy()
    season = pitches["game_year"].to_numpy(int)
    balls = pitches["balls"].to_numpy(int)
    strikes = pitches["strikes"].to_numpy(int)
    swung = pitches["is_swing"].to_numpy() == 1

    unknown = set(pitches["description"][~swung]) - CALLED_STRIKES - CALLED_BALLS
    if unknown:
        raise RuntimeError(f"Takes with descriptions I cannot price: {sorted(unknown)}")

    chance = called_strike_chance(pitches, minimum).to_numpy()
    pitches["called_strike_rate"] = chance
    pitches["value_if_taken"] = (
        chance * counts.at(season, balls, strikes + 1)
        + (1 - chance) * counts.at(season, balls + 1, strikes)
    )
    pitches["value_if_swung"], lines = swing_values(pitches, counts, outcomes, minimum)
    pitches["swing_cost"] = np.where(
        swung, pitches["value_if_taken"] - pitches["value_if_swung"], 0.0)

    return pitches, lines


# --------------------------------------------------
# THE LEAGUE'S CELLS AND THE CHOICES
# --------------------------------------------------

def league_cells(pitches, levels=CELL_LEVELS, minimum=MINIMUM_SWINGS_AND_TAKES,
                 leave_hitter_out=False):
    """
    For every pitch: the league's swing rate and mean swing cost in its
    cell.

    A cell needs at least `minimum` swings and `minimum` takes. A wider
    cell is split into the finer ones only where every part has them
    (every pitch group of a zone cell, say); otherwise it is used whole.
    The last level is the exception: it pools only the cells still too
    thin, not the good ones beside them. Each pitch is in exactly one cell
    and is compared with that cell's own average, so choices add to
    exactly zero over the league every season. (Comparing a thin cell with
    the whole wider cell while its neighbours keep their own would move
    every hitter's number up by about 0.2 runs.)

    leave_hitter_out  the averages leave out the hitter's own pitches (the
                      cells themselves are chosen with the hitter in)

    Returns a frame with league_swing_rate, league_swing_cost (per swing),
    league_swing_cost_se, cell_level (0 is the finest) and cell_id.
    """

    number = len(pitches)
    rate, price, price_se = (np.full(number, np.nan) for _ in range(3))
    cell_level = np.full(number, -1)
    cell_id = np.full(number, -1)
    next_id = 0

    base = pitches.assign(cost_squared=pitches["swing_cost"] ** 2)

    for level, columns in enumerate(levels):

        left = np.flatnonzero(cell_level < 0)
        if not len(left):
            break

        pool = base.iloc[left]
        cells = pool.groupby(list(columns), sort=True)
        n = cells["is_swing"].transform("size").to_numpy(float)
        swings = cells["is_swing"].transform("sum").to_numpy(float)
        cost = cells["swing_cost"].transform("sum").to_numpy(float)
        squares = cells["cost_squared"].transform("sum").to_numpy(float)

        use = (swings >= minimum) & (n - swings >= minimum)
        if level == len(levels) - 1:
            use[:] = True
        elif level < len(levels) - 2:
            # one thin part sends the whole wider cell up a level
            parents = [pool[name].to_numpy() for name in levels[level + 1]]
            use = pd.Series(use).groupby(parents).transform("all").to_numpy()

        with np.errstate(divide="ignore", invalid="ignore"):
            variance = (squares - cost ** 2 / swings) / (swings - 1)
            error = np.sqrt(np.clip(variance, 0, None) / swings)

        if leave_hitter_out:
            own = pool.groupby(["batter"] + list(columns))
            n = n - own["is_swing"].transform("size").to_numpy(float)
            swings = swings - own["is_swing"].transform("sum").to_numpy(float)
            cost = cost - own["swing_cost"].transform("sum").to_numpy(float)

        if (swings[use] <= 0).any():
            raise RuntimeError(f"A league cell of {list(columns)} holds no swing, so it has no price.")

        where = left[use]
        rate[where] = swings[use] / n[use]
        price[where] = cost[use] / swings[use]
        price_se[where] = error[use]
        cell_level[where] = level
        cell_id[where] = next_id + cells.ngroup().to_numpy()[use]
        next_id += cells.ngroups

    return pd.DataFrame({
        "league_swing_rate": rate, "league_swing_cost": price, "league_swing_cost_se": price_se,
        "cell_level": cell_level, "cell_id": cell_id,
    }, index=pitches.index)


def strike_choices(pitches, cells):
    """
    chase_model.split_choices_contact on strikes. Returns (choices,
    contact): what the decision was worth against the league in the cell,
    and what the swing produced against the league's average swing there.
    """

    rate = cells["league_swing_rate"].to_numpy()

    return split_choices_contact(
        rate * cells["league_swing_cost"].to_numpy(),
        pitches["is_swing"].to_numpy(),
        pitches["swing_cost"].to_numpy(),
        rate,
    )


# --------------------------------------------------
# ONE ROW PER HITTER-SEASON
# --------------------------------------------------

def hitter_table(pitches, choices, cells, plate_appearances):
    """
    Per hitter-season: strikes seen, swing rate at strikes and the
    league's on the same pitches (percent, like chase_rate), choices per
    600 PA and the standard error with pitches treated as independent, as
    step 04 does.
    """

    table = (
        pd.DataFrame({
            "batter": pitches["batter"], "game_year": pitches["game_year"],
            "swing": pitches["is_swing"], "rate": cells["league_swing_rate"],
            "choices": np.asarray(choices, float),
        })
        .groupby(["batter", "game_year"])
        .agg(strikes_seen=("swing", "size"), zone_swing_rate=("swing", "mean"),
             league_zone_swing_rate_same_pitches=("rate", "mean"),
             mean=("choices", "mean"), sd=("choices", "std"))
        .reset_index()
        .merge(plate_appearances, on=["batter", "game_year"], how="left", validate="one_to_one")
    )

    table["zone_swing_rate"] *= 100
    table["league_zone_swing_rate_same_pitches"] *= 100

    scale = table["strikes_seen"] / table["plate_appearances"] * PLATE_APPEARANCES_PER_SEASON
    table["strike_choices_per_600_pa"] = table["mean"] * scale
    table["strike_choices_se"] = table["sd"] / np.sqrt(table["strikes_seen"]) * scale

    return table.drop(columns=["mean", "sd"])


def price_noise(pitches, cells, plate_appearances):
    """
    The part of a hitter's error that strike_choices_se leaves out: the
    league's swing values are averages over a limited number of swings.
    Per hitter-season and per 600 PA,

        sqrt(sum over cells of (extra swings x SE of the cell's price)^2)

    where extra swings is the hitter's swings minus the league's on the
    same pitches.
    """

    frame = pd.DataFrame({
        "batter": pitches["batter"], "game_year": pitches["game_year"], "cell": cells["cell_id"],
        "extra": pitches["is_swing"] - cells["league_swing_rate"],
        "error": cells["league_swing_cost_se"],
    })
    by_cell = frame.groupby(["batter", "game_year", "cell"]).agg(
        extra=("extra", "sum"), error=("error", "first")).reset_index()
    by_cell["variance"] = (by_cell["extra"] * by_cell["error"]) ** 2
    out = (by_cell.groupby(["batter", "game_year"])["variance"].sum().reset_index()
           .merge(plate_appearances, on=["batter", "game_year"], how="left"))
    out["price_noise"] = (
        np.sqrt(out["variance"]) / out["plate_appearances"] * PLATE_APPEARANCES_PER_SEASON)

    return out[["batter", "game_year", "price_noise"]]


def shrink_by_season(table, value="strike_choices_per_600_pa", error="strike_choices_se"):
    """
    DerSimonian-Laird within each season, toward the season's
    inverse-variance-weighted mean (step 04's shrinkage). Adds
    strike_choices_shrunk and strike_choices_posterior_sd. Also returns a
    frame with each season's tau and target.
    """

    table = table.copy()
    priors = []

    for season, one in table.groupby("game_year"):

        tau_squared, target, _ = estimate_between_hitter_variance(one[value], one[error])
        shrunk, factor = shrink(one[value], one[error], tau_squared, target)

        table.loc[one.index, "strike_choices_shrunk"] = shrunk
        table.loc[one.index, "strike_choices_posterior_sd"] = one[error] * np.sqrt(1 - factor)
        priors.append({"game_year": int(season), "tau": np.sqrt(tau_squared), "target": target,
                       "median_shrinkage": float(np.median(factor))})

    return table, pd.DataFrame(priors)


def takes_too_many_strikes(table, runs=TOO_MANY_TAKES_RUNS,
                           posterior_sds=TOO_MANY_TAKES_POSTERIOR_SDS):
    """
    The caution flag. All three have to hold:

      - strike_choices_shrunk is at or below `runs`;
      - it is at least `posterior_sds` posterior SDs below zero;
      - the hitter swung at fewer strikes than the league did at the same
        pitches. Without this the flag's name would be false for the odd
        hitter who swings as often as the league but at the wrong strikes.
    """

    shrunk = table["strike_choices_shrunk"]

    return (
        (shrunk <= runs)
        & (shrunk <= -posterior_sds * table["strike_choices_posterior_sd"])
        & (table["zone_swing_rate"] < table["league_zone_swing_rate_same_pitches"])
    )


# --------------------------------------------------
# STATISTICS FOR THE USEFULNESS TESTS
# --------------------------------------------------

def correlation(x, y):
    """Pearson r on plain arrays."""

    x, y = np.asarray(x, float), np.asarray(y, float)
    x, y = x - x.mean(), y - y.mean()

    return float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum()))


def interval(draws):
    """The middle 95% of the draws."""

    return tuple(float(v) for v in np.percentile(np.asarray(draws, float), [2.5, 97.5]))


def share_as_far_out(point, draws, column):
    """
    For a season singled out after seeing the results. Each season's
    distance from the mean of the others is put in its own bootstrap SEs;
    this is the share of draws, centred so that all seasons are alike, in
    which SOME season is at least as far out as `column` really is.

    point is one number per season, draws is (draws, seasons).
    """

    def from_the_rest(values):
        others = (values.sum(axis=-1, keepdims=True) - values) / (values.shape[-1] - 1)
        return values - others

    point = from_the_rest(np.asarray(point, float))
    noise = from_the_rest(np.asarray(draws, float)) - point
    error = noise.std(axis=0)

    return float((np.abs(noise / error).max(axis=1) >= abs(point[column] / error[column])).mean())
