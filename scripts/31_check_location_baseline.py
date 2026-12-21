"""
Step 31: the location-baseline check. What happens to xChase+ when the
league it is compared with was pitched on the same side of the zone?

A diagnostic: nothing downstream reads its outputs, and no model,
leaderboard, card or frozen prediction is touched. xChase+ stays what
step 04 writes, whatever the verdict below says.

The headline compares a hitter with the league in the same season, count
and distance bucket. It does not know where the pitch missed. A pitch
below the zone costs the league far more than one off the up-and-away
corner at the same distance, because hitters chase the first far more,
and the headline expects the same from both. The decision cards already
compare at the same spot. This step builds the leaderboard number that
way too and asks whether it is a better number.

THE BASELINES

  region       season x count x distance bucket x region of the miss
               (card_surfaces.zone_region: up, down, in, away and the
               four corners, in and away from the batter's side). This is
               xchase_plus_location, the version the verdict is about.
  region_side  the same x batter side. A sensitivity check: it also
               compares left-handed hitters only with each other, so it
               takes out the gap between the two groups.

  A cell with fewer pitches than step 04 asks of a pitch-group cell
  (PITCH_GROUP_CELL_MINIMUM, read from step 04) falls back to the next
  coarser one. Every headline cell is then moved by one constant so its
  expected total is its actual total. The league is therefore exactly 100
  in every season, count and distance bucket, and a location baseline
  only moves cost between spots inside those cells. The points are
  shrunk the way step 04 shrinks its pitch-group column: the hitter's
  headline shrinkage factor, toward the version's own weighted mean.

  Leave-out check: a hitter's own pitches sit in the league cells they
  are compared with. Everything is also computed with them removed.

THE EXPOSURE

  The region version minus the headline is not about what the hitter did.
  Both subtract the same actual cost, so the difference is only the
  league's extra cost on the spots the hitter was shown. That is called
  the exposure here (computed with the hitter's own pitches left out).
  Two consequences run through the whole write-up. A gain in the relation
  with xwOBA can only come from the exposure going with xwOBA, that is,
  from who is pitched where. And the step 04 objection to its pitch-group
  baseline applies: if hitters are thrown to certain spots because of
  their own habit, the baseline excuses part of the habit.

WHAT IS MEASURED (qualified hitters, one season at a time, then averaged)

  movement        the shift from the headline, by season
  repeatability   odd against even games, and one season against the next,
                  on unshrunk points as step 09 does; and both again for
                  the part a straight line on chase rate leaves
  offense         xwOBA the same season (every plate appearance, and step
                  09's version without the chased balls in play), and the
                  next season, on shrunk points as step 09 does; next
                  season also given this season's xwOBA and chase rate
  is it mechanical?  A chase that ends in a strikeout lowers xChase+ and
                  xwOBA at once, so part of the same-season relation is
                  the same pitches counted twice. The unshrunk points in
                  one half of the games are set against xwOBA in the same
                  games and in the other half. The second pair shares no
                  pitch.
  within hitters  step 23's test: does a hitter score lower in the half of
                  the games with costlier spots? Here the answer has a
                  scale. If a costlier spot is a plain nuisance the slope
                  of the headline on the exposure is -1; if spots do not
                  matter to the hitter it is 0. Step 23 uses odd against
                  even games. That is one split, and a check with other
                  splits moved the slope from -0.98 to between -0.60
                  and -1.04, so the slope quoted and used in the rule is
                  the average over 50 random splits, with odd against
                  even beside it. Its interval is much narrower because
                  the splits together use every game-to-game difference,
                  where one split uses one difference a season. The same
                  slope across hitters adds targeting and hitter type.
  worse choosers in costlier spots  does a hitter's location-adjusted score
                  in one half of the games go with the exposure in the
                  other half? Below zero, hitters who chase more than the
                  league at the same spots are shown costlier spots, which
                  is the objection in its general form. The two sides
                  share no pitch. Added in review, after the rule was
                  written, and not part of the rule.
  pitched to the habit  over hitter x region: does the share of pitches a
                  hitter gets in a region in one half of the games follow
                  how much more than the league they chased there in the
                  other half? This sees a habit for one side of the zone.
                  A hitter who chases everywhere and gets tempting spots
                  for it raises some regions and lowers others, which
                  largely cancels here.

  Intervals are 95%, from resampling whole hitters with all their seasons
  (survivorship.bootstrap_by_hitter); every version is scored on the same
  draw, so a difference is paired. The league cells, the shrinkage and
  the called-strike model are held fixed, so the intervals are a little
  too narrow. Odd and even games interleave, so a half is not a stretch
  of the calendar; the league cells are the full season's in both halves.

THE RULE

  Set on 2026-12-21, after a prototype and the first run of this script
  had shown the 2021-2026 numbers. It describes those seasons and does
  not test them; it binds from 2027.

  DROP         if hitters move by an SD under 1 point, or if the within-
               hitter slope (random splits) is not shown to be below
               zero, or if a loss of repeatability is shown and no gain
               on either offense test
  ADOPT        only if all of these hold: no loss is shown on any of the
               four repeatability tests; a gain is shown on both offense
               tests (xwOBA in the other half of the games, xwOBA next
               season); and the version says something about next season's
               xwOBA beyond this season's xwOBA and chase rate (its own r
               there has an interval above zero). The headline does not
               meet that last condition either. It is asked of a
               replacement because a number that is closer to offense only
               through who gets pitched where is not a better measure of
               swing decisions
  KEEP BESIDE  otherwise

  "Shown" means the 95% interval is wholly on that side of zero. ADOPT
  would be a recommendation for the next version of the stat. Nothing in
  the pipeline reads it.

CHECKS THAT STOP THE RUN

  the headline rebuilt here is the leaderboard's, raw and shrunk; the
  same code on step 04's saved pitch-group prices gives its pitch-group
  column; the headline's year-to-year and offense correlations are the
  ones step 09 wrote (all to 1e-6); the league is 100 in every headline
  cell under every version (1e-9 runs a pitch); plate appearances match;
  no priced pitch lacks a location. Sentences in the write-up that read
  the numbers one way stop the run when the numbers stop saying it.

Inputs:  data/cleaned/xchase_costs_by_pitch.parquet
         data/cleaned/baseline_chase_pitches.parquet
         results/xchase/chase_cost_leaderboard_by_season.csv
         results/xchase/chase_plus_league_scale.csv (step 04's fingerprint)
         results/xchase/xchase_reliability.csv, offense_same_season.csv,
             offense_next_season.csv (step 09, for the checks)
         scripts/04_build_chase_leaderboard.py (the cell minimum, read
             with ast)
Outputs: results/xchase/location_baseline/location_baseline_by_season.csv
             one row per qualified hitter-season
         results/xchase/location_baseline/location_baseline_summary.csv
             long: statistic, version, season, value, low, high, the
             difference from the headline with its interval, n
         results/xchase/location_baseline/location_baseline.md
             the tables and the verdict

run_fingerprint is step 04's plus a hash of this script. Run it after
step 09. --verify-stamp only says whether the files on disk are current.
About a minute.

Tested by tests/test_location_baseline.py on synthetic seasons.
"""

import argparse
import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import card_surfaces as cs  # noqa: E402
import chase_model as cm  # noqa: E402
from called_strike_variants import hash_of  # noqa: E402
from survivorship import bootstrap_by_hitter  # noqa: E402

PROJECT_DIR = SCRIPT_DIR.parent
CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"
XCHASE_DIR = PROJECT_DIR / "results" / "xchase"
OUTPUT_DIR = XCHASE_DIR / "location_baseline"

PITCH_FILE = CLEAN_DIR / "baseline_chase_pitches.parquet"
COST_FILE = CLEAN_DIR / "xchase_costs_by_pitch.parquet"
BOARD_FILE = XCHASE_DIR / "chase_cost_leaderboard_by_season.csv"
SCALE_FILE = XCHASE_DIR / "chase_plus_league_scale.csv"
SAME_SEASON_FILE = XCHASE_DIR / "offense_same_season.csv"
NEXT_SEASON_FILE = XCHASE_DIR / "offense_next_season.csv"
RELIABILITY_FILE = XCHASE_DIR / "xchase_reliability.csv"
LEADERBOARD_SCRIPT = SCRIPT_DIR / "04_build_chase_leaderboard.py"

OUTPUT_BY_SEASON = OUTPUT_DIR / "location_baseline_by_season.csv"
OUTPUT_SUMMARY = OUTPUT_DIR / "location_baseline_summary.csv"
OUTPUT_MD = OUTPUT_DIR / "location_baseline.md"


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

KEYS = ["game_pk", "at_bat_number", "pitch_number", "batter", "game_year"]
SEASON = ["batter", "game_year"]

PER_600 = 600

# Step 04's baseline cell, and what each version adds to it. The list
# runs from the finest cell to the coarsest: a pitch is priced in the
# first one that is not thin.
HEADLINE_CELL = ["game_year", "balls", "strikes", "distance_bucket"]
REGION_CELL = HEADLINE_CELL + ["region"]
SIDE_CELL = REGION_CELL + ["stand"]

BASELINES = {
    "headline": [HEADLINE_CELL],
    "region": [REGION_CELL, HEADLINE_CELL],
    "region_side": [SIDE_CELL, REGION_CELL, HEADLINE_CELL],
}
VERSIONS = list(BASELINES)

REGIONS = ["up", "up-in", "in", "down-in", "down", "down-away", "away", "up-away"]

MAX_EDGE_SHARE = 0.002
REPRODUCTION_TOLERANCE = 1e-6
LEAGUE_TOLERANCE = 1e-9

BOOTSTRAP_DRAWS = 1000
BOOTSTRAP_SEED = 0
INTERVAL = (2.5, 97.5)

# The rule's thresholds (see the docstring: set after seeing 2021-2026).
TRIVIAL_MOVE_SD = 1.0
BIG_MOVE = 5.0
SPLITS = "slope within hitters, random splits"
REPEAT_TESTS = ["split half r", "split half r beyond chase rate",
                "year to year r", "year to year r beyond chase rate"]
OFFENSE_TESTS = ["other games xwOBA r", "next season xwOBA r"]

# Random splits of the games the within-hitter slope is averaged over.
GAME_SPLITS = 50

# Cell floors the shift is also computed at, beside step 04's.
OTHER_MINIMUMS = [50, 400]


# --------------------------------------------------
# THE BASELINES
# --------------------------------------------------

def cell_baseline(pitches, cells, minimum, cost="chase_cost"):
    """
    The league's mean cost per pitch in each pitch's cell, and the same
    with the hitter's own pitches left out.

    cells: column lists, finest first; the last is the headline's cell.
    A cell with fewer than `minimum` pitches falls back to the next one.
    The last level never falls back. Because a thin cell's pitches do not
    cost exactly what their parent cell does, every headline cell is then
    moved by one constant so its expected total is its actual total: the
    league scores exactly 100 in every season, count and distance bucket,
    and a location baseline only moves cost around inside those cells.

    The leave-out version uses the same cells and the same constants, so
    the two differ by the hitter's own pitches and nothing else.

    Returns a frame on pitches.index: expected, expected_without, level
    (0 = the finest cell).
    """

    value = pitches[cost].astype(float)
    expected = pd.Series(np.nan, index=pitches.index)
    without = expected.copy()
    level = pd.Series(-1, index=pitches.index)

    for depth, cell in enumerate(cells):
        last = depth == len(cells) - 1
        keys = [pitches[column] for column in cell]
        grouped = value.groupby(keys, observed=True)
        size, total = grouped.transform("size"), grouped.transform("sum")
        own = value.groupby(keys + [pitches["batter"]], observed=True)
        own_size, own_total = own.transform("size"), own.transform("sum")
        use = (level == -1) & ((size >= minimum) | last)
        if (use & (size == own_size)).any():
            raise SystemExit(f"A {' x '.join(cell)} cell was seen by one hitter only.")
        expected[use] = (total / size)[use]
        without[use] = ((total - own_total) / (size - own_size).where(size > own_size))[use]
        level[use] = depth

    parent = [pitches[column] for column in cells[-1]]
    constant = (value - expected).groupby(parent, observed=True).transform("mean")
    return pd.DataFrame({"expected": expected + constant,
                         "expected_without": without + constant, "level": level})


def add_baselines(pitches, minimum):
    """expected_<version> and without_<version> on every pitch, in place."""

    for version, cells in BASELINES.items():
        found = cell_baseline(pitches, cells, minimum)
        pitches[f"expected_{version}"] = found["expected"]
        pitches[f"without_{version}"] = found["expected_without"]
        pitches[f"level_{version}"] = found["level"].astype("int8")
    return pitches


def points(pitches, plate_appearances, league_cost, keys, prefix="expected"):
    """
    Unshrunk xChase+ points above 100 per hitter-season (or half) under
    every version: (expected - actual cost) per 600 PA, as a percent of
    the league's chase cost per 600 PA.

    plate_appearances: a Series indexed by `keys`. league_cost: a Series
    by season.
    """

    sums = pitches.groupby(keys)[[f"{prefix}_{v}" for v in VERSIONS] + ["chase_cost"]].sum()
    pa = plate_appearances.reindex(sums.index)
    if pa.isna().any() or (pa <= 0).any():
        raise SystemExit("A hitter with priced pitches has no plate appearances.")
    scale = 100 * PER_600 / pa / sums.index.get_level_values("game_year").map(league_cost)
    return pd.DataFrame({v: (sums[f"{prefix}_{v}"] - sums["chase_cost"]) * scale
                         for v in VERSIONS})


def shrink_like_headline(raw, standard_error, factor, season):
    """
    Step 04's shrinkage as it is applied to the pitch-group column: the
    hitter's own headline factor, toward this version's own inverse-
    variance-weighted mean of the season's qualified hitters.
    """

    raw, factor = pd.Series(raw), pd.Series(factor)
    weight = 1 / pd.Series(standard_error) ** 2
    pooled = ((weight * raw).groupby(season).transform("sum")
              / weight.groupby(season).transform("sum"))
    return raw - factor * (raw - pooled)


# --------------------------------------------------
# FROM THE FILES TO ONE ROW PER HITTER-SEASON
# --------------------------------------------------

def step_04_minimum():
    """PITCH_GROUP_CELL_MINIMUM, read from step 04 without running it, so a
    location cell is thin exactly when a pitch-group cell is."""

    for node in ast.parse(LEADERBOARD_SCRIPT.read_text(encoding="utf-8")).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and getattr(node.targets[0], "id", None) == "PITCH_GROUP_CELL_MINIMUM"):
            return ast.literal_eval(node.value)
    raise SystemExit("Step 04 no longer sets PITCH_GROUP_CELL_MINIMUM.")


def load_pitches():
    """Step 04's priced pitches with the batter's side and the region of the miss."""

    pitches = pd.read_parquet(COST_FILE, columns=KEYS + [
        "balls", "strikes", "distance_bucket", "is_chase", "chase_cost",
        "expected_cost_per_pitch", "expected_cost_pitch_group"])
    if pitches[KEYS].duplicated().any():
        raise SystemExit("The priced pitches hold a pitch twice.")
    where = pd.read_parquet(PITCH_FILE, filters=[("is_outside_zone", "==", 1)],
                            columns=KEYS + ["stand", "plate_x_batter", "plate_z_normalized"])
    pitches = pitches.merge(where, on=KEYS, how="left", validate="one_to_one")
    if pitches["stand"].isna().any():
        raise SystemExit("Priced pitches are missing from the cleaned pitch file.")
    if not pitches["stand"].isin(["R", "L"]).all():
        raise SystemExit("A batter side is neither R nor L.")
    lost = pitches[["plate_x_batter", "plate_z_normalized"]].isna().any(axis=1).mean()
    if lost > 0:
        raise SystemExit(f"{lost:.3%} of priced pitches have no plate location.")
    pitches[["is_chase", "balls", "strikes"]] = (
        pitches[["is_chase", "balls", "strikes"]].astype(int))
    return add_region(pitches)


def add_region(pitches):
    """
    The side of the zone missed (card_surfaces.zone_region, as the cards
    label it) and the half of the season, in place. Heights are in units
    of the hitter's own zone, so its height does not enter.
    """

    region = cs.zone_region(pitches["plate_x_batter"], pitches["plate_z_normalized"], 1.0)
    unknown = set(region) - set(REGIONS) - {"edge"}
    if unknown:
        raise SystemExit(f"Unknown regions of the zone: {sorted(unknown)}.")
    edge = (region == "edge").mean()
    if edge > MAX_EDGE_SHARE:
        raise SystemExit(f"{edge:.2%} of off-zone pitches sit on no side of the zone.")
    pitches["region"] = pd.Categorical(region, categories=REGIONS + ["edge"])
    pitches["stand"] = pd.Categorical(pitches["stand"], categories=["R", "L"])
    pitches["distance_bucket"] = pitches["distance_bucket"].astype("category")
    pitches["half"] = np.where(pitches["game_pk"] % 2 == 1, "odd", "even")
    return pitches


def load_plate_appearances():
    """Plate appearances per hitter, season and game, counted as step 04 does."""

    rows = pd.read_parquet(PITCH_FILE, filters=[("is_analyzable", "==", 1)],
                           columns=["batter", "game_year", "game_pk", "at_bat_number"])
    return rows.drop_duplicates().groupby(SEASON + ["game_pk"]).size()


def by_half(per_game):
    """Plate appearances by odd and even games, from plate appearances by game."""

    half = np.where(per_game.index.get_level_values("game_pk") % 2 == 1, "odd", "even")
    index = [per_game.index.get_level_values(k) for k in SEASON]
    return per_game.groupby(index + [pd.Index(half, name="half")]).sum()


def load_offense():
    """
    xwOBA per hitter-season as step 09 builds it: over every plate
    appearance (xwoba), without the ones that ended on a chased ball in
    play (xwoba_clean), and every plate appearance by half.
    """

    ends = pd.read_parquet(PITCH_FILE, filters=[("woba_denom", ">", 0)], columns=[
        "batter", "game_year", "game_pk", "description", "is_chase", "woba_value",
        "woba_denom", "estimated_woba_using_speedangle"])
    in_play = ends["description"] == "hit_into_play"
    estimate = ends["estimated_woba_using_speedangle"]
    ends["value"] = np.where(in_play & estimate.notna(), estimate, ends["woba_value"])
    ends["half"] = np.where(ends["game_pk"] % 2 == 1, "odd", "even")

    def xwoba(rows, keys):
        totals = rows.groupby(keys)[["value", "woba_denom"]].sum()
        return totals["value"] / totals["woba_denom"]

    halves = xwoba(ends, SEASON + ["half"]).unstack("half")
    return pd.DataFrame({
        "xwoba": xwoba(ends, SEASON),
        "xwoba_clean": xwoba(ends[~(in_play & (ends["is_chase"] == 1))], SEASON),
        "xwoba_odd": halves["odd"], "xwoba_even": halves["even"]})


def hitter_table(pitches, appearances, offense, board):
    """
    One row per qualified hitter-season (the leaderboard's rows): raw and
    shrunk points for every version, the same with the hitter's own
    pitches left out of the league cells (without_), each half's points,
    chase rates, and offense.

    appearances is indexed by batter, game_year, half.
    """

    board = board.set_index(SEASON)
    league = board["league_chase_cost_per_600_pa"].groupby("game_year").first()
    mine = pitches[pd.MultiIndex.from_frame(pitches[SEASON]).isin(board.index)]
    season_pa = appearances.groupby(level=SEASON).sum()
    halves = mine.groupby(SEASON + ["half"]).size().unstack("half")
    if halves.isna().any().any():
        raise SystemExit("A qualified hitter has no off-zone pitch in one half of the games.")

    table = board[["player", "xchase_plus", "xchase_plus_raw", "plate_appearances",
                   "shrinkage_factor", "xchase_plus_se", "xchase_plus_posterior_sd",
                   "league_chase_cost_per_600_pa"]].copy()
    table = table.rename(columns={"xchase_plus_posterior_sd": "posterior_sd"})
    if (season_pa.reindex(table.index) != table["plate_appearances"]).any():
        raise SystemExit("Plate appearances do not add up to the leaderboard's.")

    for prefix, name in (("expected", ""), ("without", "without_")):
        full = points(mine, season_pa, league, SEASON, prefix)
        half = points(mine, appearances, league, SEASON + ["half"], prefix).unstack("half")
        for v in VERSIONS:
            table[f"raw_{name}{v}" if not name else f"without_{v}"] = 100 + full[v]
            for side in ("odd", "even"):
                table[f"{side}_{name}{v}"] = 100 + half[(v, side)]

    season = table.index.get_level_values("game_year")
    for v in VERSIONS:
        for source, target in ((f"raw_{v}", f"shrunk_{v}"),
                               (f"without_{v}", f"shrunk_without_{v}")):
            table[target] = shrink_like_headline(
                table[source], table["xchase_plus_se"], table["shrinkage_factor"], season)

    table["chase_rate"] = 100 * mine.groupby(SEASON)["is_chase"].mean()
    rates = 100 * mine.groupby(SEASON + ["half"])["is_chase"].mean().unstack("half")
    table["rate_odd"], table["rate_even"] = rates["odd"], rates["even"]
    table = table.join(offense)
    numbers = table.drop(columns="player")
    if not np.isfinite(numbers.to_numpy(float)).all():
        raise SystemExit("A qualified hitter-season is missing a number.")
    return table.reset_index()


def leave_out_view(hitters):
    """The hitter table with every version read off the leave-out baseline."""

    view = hitters.copy()
    for v in VERSIONS:
        view[f"raw_{v}"] = hitters[f"without_{v}"]
        view[f"shrunk_{v}"] = hitters[f"shrunk_without_{v}"]
        view[f"odd_{v}"] = hitters[f"odd_without_{v}"]
        view[f"even_{v}"] = hitters[f"even_without_{v}"]
    return view


def consecutive(hitters):
    """Hitters qualified in a season and the next; the next's columns end in _next."""

    after = hitters.assign(game_year=hitters["game_year"] - 1)
    return hitters.merge(after, on=SEASON, suffixes=("", "_next"), validate="one_to_one")


# --------------------------------------------------
# STATISTICS
# --------------------------------------------------

def correlation(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    x, y = x - x.mean(), y - y.mean()
    return float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum()))


def line(x, y):
    """(slope, intercept) of y on x."""

    x, y = np.asarray(x, float), np.asarray(y, float)
    spread = ((x - x.mean()) ** 2).sum()
    slope = ((x - x.mean()) * (y - y.mean())).sum() / spread
    return slope, y.mean() - slope * x.mean()


def left_over(target, controls):
    """What a least-squares fit on the controls leaves of the target."""

    design = np.column_stack([np.ones(len(target))] + [np.asarray(c, float) for c in controls])
    target = np.asarray(target, float)
    return target - design @ np.linalg.lstsq(design, target, rcond=None)[0]


# name -> which seasons it is read on. "pair" statistics need the next season.
STATISTICS = {
    "split half r": "season",
    "split half r beyond chase rate": "season",
    "year to year r": "pair",
    "year to year r beyond chase rate": "pair",
    "r with chase rate": "season",
    "same season xwOBA r, every PA": "season",
    "same season xwOBA r, no chased balls in play": "season",
    "same games xwOBA r": "season",
    "other games xwOBA r": "season",
    "next season xwOBA r": "pair",
    "next season xwOBA r given xwOBA and chase rate": "pair",
}


def yardsticks(frames):
    """
    {(statistic, version, season): r}, one season (or pair) at a time.

    frames["hitters"]: one row per qualified hitter-season, with raw_ and
    shrunk_<version>, odd_ and even_<version> (unshrunk points in the odd
    and even games), chase_rate and its two halves, and the xwOBA columns.
    frames["pairs"]: hitters qualified in both seasons, the second's
    columns ending in _next. A pair is filed under its first season.
    """

    h, p = frames["hitters"], frames["pairs"]
    out = {}
    lines = {}

    for season in np.unique(h["game_year"]):
        one = {c: v[h["game_year"] == season] for c, v in h.items() if c != "player"}
        rate = one["chase_rate"]
        for v in VERSIONS:
            raw, shrunk = one[f"raw_{v}"], one[f"shrunk_{v}"]
            odd, even = one[f"odd_{v}"], one[f"even_{v}"]
            lines[(v, season)] = line(rate, raw)
            out[("split half r", v, season)] = correlation(odd, even)
            out[("split half r beyond chase rate", v, season)] = correlation(
                left_over(odd, [one["rate_odd"]]), left_over(even, [one["rate_even"]]))
            out[("r with chase rate", v, season)] = correlation(shrunk, rate)
            out[("same season xwOBA r, every PA", v, season)] = correlation(
                shrunk, one["xwoba"])
            out[("same season xwOBA r, no chased balls in play", v, season)] = correlation(
                shrunk, one["xwoba_clean"])
            out[("same games xwOBA r", v, season)] = np.mean([
                correlation(odd, one["xwoba_odd"]), correlation(even, one["xwoba_even"])])
            out[("other games xwOBA r", v, season)] = np.mean([
                correlation(odd, one["xwoba_even"]), correlation(even, one["xwoba_odd"])])

    for season in np.unique(p["game_year"]):
        one = {c: v[p["game_year"] == season] for c, v in p.items()
               if c not in ("player", "player_next")}
        rate, rate_next = one["chase_rate"], one["chase_rate_next"]
        target = left_over(one["xwoba_next"], [one["xwoba"], rate])
        for v in VERSIONS:
            raw, after = one[f"raw_{v}"], one[f"raw_{v}_next"]
            slope, intercept = lines[(v, season)]
            slope_next, intercept_next = lines[(v, season + 1)]
            out[("year to year r", v, season)] = correlation(raw, after)
            out[("year to year r beyond chase rate", v, season)] = correlation(
                raw - intercept - slope * rate,
                after - intercept_next - slope_next * rate_next)
            out[("next season xwOBA r", v, season)] = correlation(
                one[f"shrunk_{v}"], one["xwoba_next"])
            out[("next season xwOBA r given xwOBA and chase rate", v, season)] = correlation(
                left_over(one[f"shrunk_{v}"], [one["xwoba"], rate]), target)
    return out


def plain(frame):
    return {c: frame[c].to_numpy() for c in frame.columns}


def yardstick_table(hitters, pairs, draws=BOOTSTRAP_DRAWS, seed=BOOTSTRAP_SEED):
    """
    Every yardstick for every version, by season and averaged over the
    seasons, with the difference from the headline and a 95% interval
    from resampling whole hitters (a hitter brings every one of their
    seasons, and the same draw scores every version, so a difference is
    paired). The baselines and the shrinkage are held as they are.
    """

    frames = {"hitters": hitters, "pairs": pairs}
    names = list(yardsticks({k: plain(f) for k, f in frames.items()}))
    point = np.array(list(yardsticks({k: plain(f) for k, f in frames.items()}).values()))
    drawn = bootstrap_by_hitter(frames, lambda f: list(yardsticks(f).values()), draws, seed)
    where = {name: i for i, name in enumerate(names)}
    rows = []

    for statistic in STATISTICS:
        seasons = [s for (k, v, s) in names if k == statistic and v == "headline"]
        for version in VERSIONS:
            for label, chosen in [("all", seasons)] + [(str(s), [s]) for s in seasons]:
                mine = [where[(statistic, version, s)] for s in chosen]
                base = [where[(statistic, "headline", s)] for s in chosen]
                value, values = point[mine].mean(), drawn[:, mine].mean(axis=1)
                gap = value - point[base].mean()
                gaps = values - drawn[:, base].mean(axis=1)
                low, high = np.percentile(values, INTERVAL)
                gap_low, gap_high = np.percentile(gaps, INTERVAL)
                rows.append({
                    "statistic": statistic, "version": version, "season": label,
                    "value": value, "low": low, "high": high, "difference": gap,
                    "difference_low": gap_low, "difference_high": gap_high,
                    "n": int(sum((pairs if STATISTICS[statistic] == "pair" else hitters)
                                 ["game_year"].isin(chosen))),
                })
    return pd.DataFrame(rows)


# --------------------------------------------------
# WHOSE DOING IS THE LOCATION?
# --------------------------------------------------

def centre(values, groups, weights=None):
    """Values minus their (weighted) group mean, on plain arrays."""

    values = np.asarray(values, float)
    weights = np.ones(len(values)) if weights is None else np.asarray(weights, float)
    _, codes = np.unique(np.asarray(groups), return_inverse=True)
    means = np.bincount(codes, weights * values) / np.bincount(codes, weights)
    return values - means[codes]


def exposure(frame, version, half="", ending=""):
    """The leave-out version minus the leave-out headline: what the league,
    without this hitter, pays on the spots they were shown, beyond what it
    pays at their counts and distances, in xChase+ points."""

    prefix = f"{half}_" if half else ""
    return (np.asarray(frame[f"{prefix}without_{version}{ending}"], float)
            - np.asarray(frame[f"{prefix}without_headline{ending}"], float))


def whose_doing(frames):
    """
    {(statistic, version): value}, seasons centred and pooled.

    slope across / within hitters: the headline (the hitter's own pitches
    left out of every league cell) on the exposure, over hitter-seasons,
    and odd minus even games on odd minus even games. If the spots are a
    plain nuisance every point of exposure takes a point off the headline
    and the slope is -1. At 0 the spots cost this hitter nothing.

    The rest says how much the exposure belongs to the hitter: how well
    it repeats, and what it goes with. "location-adjusted score r with
    exposure in the other games" is below zero when hitters who chase more
    than the league at the same spots are shown costlier spots.

    pitched to the habit: over hitter x region, the share of the hitter's
    off-zone pitches in one half of the games on how much more than the
    league they chased there in the other half (see region_pairs).
    """

    h, p, r = frames["hitters"], frames["pairs"], frames["regions"]
    season, first = h["game_year"], p["game_year"]
    out = {}

    for v in VERSIONS[1:]:
        shown = centre(exposure(h, v), season)
        odd, even = exposure(h, v, "odd"), exposure(h, v, "even")
        out[("slope across hitters", v)] = line(
            shown, centre(h["without_headline"], season))[0]
        out[("slope within hitters", v)] = line(
            centre(odd - even, season),
            centre(h["odd_without_headline"] - h["even_without_headline"], season))[0]
        out[("exposure split half r", v)] = correlation(
            centre(odd, season), centre(even, season))
        out[("exposure year to year r", v)] = correlation(
            centre(exposure(p, v), first), centre(exposure(p, v, ending="_next"), first))
        out[("exposure r with chase rate", v)] = correlation(
            shown, centre(h["chase_rate"], season))
        out[("exposure r with xwOBA in the other games", v)] = np.mean([
            correlation(centre(odd, season), centre(h["xwoba_even"], season)),
            correlation(centre(even, season), centre(h["xwoba_odd"], season))])
        out[("location-adjusted score r with exposure in the other games", v)] = np.mean([
            correlation(centre(h[f"odd_without_{v}"], season), centre(even, season)),
            correlation(centre(h[f"even_without_{v}"], season), centre(odd, season))])
        out[("exposure r with next season's xwOBA", v)] = correlation(
            centre(exposure(p, v), first), centre(p["xwoba_next"], first))

    group = r["game_year"] * 10 + r["region_code"]
    w = r["weight"]
    slopes, rs = [], []
    for x, y in (("habit_odd", "share_even"), ("habit_even", "share_odd")):
        x, y = centre(r[x], group, w), centre(r[y], group, w)
        slopes.append((w * x * y).sum() / (w * x * x).sum())
        rs.append((w * x * y).sum() / np.sqrt((w * x * x).sum() * (w * y * y).sum()))
    out[("pitched to the habit, r", "region")] = np.mean(rs)
    out[("pitched to the habit, slope", "region")] = np.mean(slopes)
    return out


def within_over_splits(pitches, per_game, hitters, version="region", splits=GAME_SPLITS,
                       draws=BOOTSTRAP_DRAWS, seed=BOOTSTRAP_SEED):
    """
    The within-hitter slope averaged over many random splits of the games
    into halves. Odd against even games is one split, and which games fall
    where moves the slope by about as much as its own standard error.

    A hitter's difference between the halves is centred on its season's
    mean. The interval resamples whole hitters, with every split of every
    season of theirs. Returns {value, low, high, smallest, largest}, the
    last two over the splits.
    """

    table = hitters.set_index(SEASON)
    sums = pitches.assign(
        x=pitches[f"without_{version}"] - pitches["without_headline"],
        y=pitches["without_headline"] - pitches["chase_cost"],
    ).groupby(SEASON + ["game_pk"])[["x", "y"]].sum()
    games = per_game.rename("pa").to_frame().join(sums).fillna(0.0)
    index = pd.MultiIndex.from_arrays([games.index.get_level_values(k) for k in SEASON])
    games = games[index.isin(table.index)]
    row = table.index.get_indexer(
        pd.MultiIndex.from_arrays([games.index.get_level_values(k) for k in SEASON]))
    season = table.index.get_level_values("game_year").to_numpy()
    scale = 100 * PER_600 / table["league_chase_cost_per_600_pa"].to_numpy()
    game, position = np.unique(games.index.get_level_values("game_pk"), return_inverse=True)
    rng = np.random.default_rng(seed)
    _, hitter = np.unique(table.index.get_level_values("batter"), return_inverse=True)
    products, squares = [], []

    for _ in range(splits):
        first = (rng.random(len(game)) < 0.5)[position]
        rates = {}
        for column in ("x", "y"):
            halves = []
            for chosen in (first, ~first):
                pa = np.bincount(row, games["pa"] * chosen, len(table))
                if (pa == 0).any():
                    raise SystemExit("A random half of the games leaves a hitter without any.")
                halves.append(np.bincount(row, games[column] * chosen, len(table)) / pa * scale)
            rates[column] = centre(halves[0] - halves[1], season)
        products.append(np.bincount(hitter, rates["x"] * rates["y"]))
        squares.append(np.bincount(hitter, rates["x"] ** 2))

    products, squares = np.array(products), np.array(squares)
    each = products.sum(axis=1) / squares.sum(axis=1)
    drawn = []
    for _ in range(draws):
        times = np.bincount(rng.integers(0, products.shape[1], products.shape[1]),
                            minlength=products.shape[1])
        drawn.append(((products @ times) / (squares @ times)).mean())
    low, high = np.percentile(drawn, INTERVAL)
    return {"value": each.mean(), "low": low, "high": high,
            "smallest": each.min(), "largest": each.max()}


def region_pairs(pitches, hitters):
    """
    One row per qualified hitter-season and region with a pitch there in
    both halves. For each half:

      habit   chases per 100 pitches there beyond what the league, without
              this hitter, makes at the same count, distance and region
      share   percent of the hitter's off-zone pitches that went there,
              minus the league's percent from the same batter sides

    weight is the number of pitches the league's mix would have put there,
    so it does not depend on where this hitter was in fact pitched.
    """

    cell = pitches.groupby(REGION_CELL, observed=True)["is_chase"]
    own = pitches.groupby(REGION_CELL + ["batter"], observed=True)["is_chase"]
    others = cell.transform("size") - own.transform("size")
    rate = (cell.transform("sum") - own.transform("sum")) / others.where(others > 0)

    league = (pitches.groupby(["game_year", "stand", "region"], observed=False).size()
              / pitches.groupby(["game_year", "stand"], observed=False).size())
    league = 100 * league.unstack("region")

    mine = pitches[SEASON + ["half", "stand", "region"]].assign(
        extra=100 * (pitches["is_chase"] - rate))
    qualified = pd.MultiIndex.from_frame(hitters[SEASON])
    mine = mine[pd.MultiIndex.from_frame(mine[SEASON]).isin(qualified)]
    halves = SEASON + ["half"]
    total = mine.groupby(halves).size()

    rows = mine.groupby(halves + ["region"], observed=True)["extra"].agg(["size", "mean"])
    rows = rows.rename(columns={"mean": "habit"}).reset_index()

    sides = mine.groupby(halves + ["stand"], observed=False).size().unstack("stand")
    sides = sides.div(sides.sum(axis=1), axis=0)
    season = sides.index.get_level_values("game_year")
    usual = sum(sides[[stand]].to_numpy()
                * league.loc[list(zip(season, [stand] * len(sides)))].to_numpy()
                for stand in ("R", "L"))
    usual = pd.DataFrame(usual, index=sides.index, columns=league.columns).stack()
    usual.index.names = halves + ["region"]

    at = pd.MultiIndex.from_frame(rows[halves + ["region"]].astype({"region": str}))
    usual.index = usual.index.set_levels(usual.index.levels[-1].astype(str), level=-1)
    rows["usual"] = usual.reindex(at).to_numpy()
    n = total.reindex(pd.MultiIndex.from_frame(rows[halves])).to_numpy()
    rows["share"] = 100 * rows["size"] / n - rows["usual"]
    rows["weight"] = rows["usual"] * n / 100
    rows = rows[(rows["region"] != "edge") & rows["habit"].notna()]

    key = SEASON + ["region"]
    both = (rows[rows["half"] == "odd"].drop(columns="half")
            .merge(rows[rows["half"] == "even"].drop(columns="half"),
                   on=key, suffixes=("_odd", "_even"), validate="one_to_one"))
    both["weight"] = both["weight_odd"] + both["weight_even"]
    both["region_code"] = both["region"].map({r: i for i, r in enumerate(REGIONS)}).astype(int)
    return both[SEASON + ["region_code", "habit_odd", "habit_even",
                          "share_odd", "share_even", "weight"]]


def whose_doing_table(hitters, pairs, regions, draws=BOOTSTRAP_DRAWS, seed=BOOTSTRAP_SEED):
    """whose_doing with a 95% interval from resampling whole hitters."""

    frames = {"hitters": hitters, "pairs": pairs, "regions": regions}
    point = whose_doing({k: plain(f) for k, f in frames.items()})
    drawn = bootstrap_by_hitter(frames, lambda f: list(whose_doing(f).values()), draws, seed)
    low, high = np.percentile(drawn, INTERVAL, axis=0)
    size = {"pitched": len(regions), "next": len(pairs)}
    return pd.DataFrame([
        {"statistic": name, "version": version, "season": "all", "value": value,
         "low": low[i], "high": high[i],
         "n": size["pitched"] if name.startswith("pitched")
         else size["next"] if "year" in name or "next" in name else len(hitters)}
        for i, ((name, version), value) in enumerate(point.items())])


# --------------------------------------------------
# HOW FAR HITTERS MOVE
# --------------------------------------------------

def movement(hitters):
    """The shift of every version from the headline, by season and together,
    and the same shift with the hitter's own pitches left out."""

    rows = []
    for v in VERSIONS[1:]:
        shift = hitters[f"shrunk_{v}"] - hitters["shrunk_headline"]
        without = hitters[f"shrunk_without_{v}"] - hitters["shrunk_without_headline"]
        for label, one in [("all", hitters)] + [
                (str(s), g) for s, g in hitters.groupby("game_year")]:
            d, e = shift[one.index], without[one.index]
            facts = {
                "shift SD": d.std(), "shift mean": d.mean(),
                "largest shift": d.abs().max(),
                f"moved {BIG_MOVE:g} points or more": (d.abs() >= BIG_MOVE).sum(),
                "r with the headline": correlation(
                    one[f"shrunk_{v}"], one["shrunk_headline"]),
                "leave-out: shift SD": e.std(),
                "leave-out: largest change in a shift": (d - e).abs().max(),
            }
            rows += [{"statistic": k, "version": v, "season": label, "value": float(x),
                      "n": len(one)} for k, x in facts.items()]
    return pd.DataFrame(rows)


def side_level_share(hitters, shift):
    """How much of a shift's variance is the average left-handed, right-
    handed and switch hitter moving as a group, seasons centred."""

    d = pd.Series(centre(shift, hitters["game_year"]), index=hitters.index)
    level = d.groupby(hitters["bats"]).transform("mean")
    return float((level ** 2).sum() / (d ** 2).sum())


def batting_side(pitches, hitters):
    """R, L, or S for a hitter with over 5% of off-zone pitches from each side."""

    left = (pitches["stand"] == "L").groupby([pitches[k] for k in SEASON]).mean()
    left = left.reindex(pd.MultiIndex.from_frame(hitters[SEASON])).to_numpy()
    return np.where(left > 0.95, "L", np.where(left < 0.05, "R", "S"))


# --------------------------------------------------
# THE RULE
# --------------------------------------------------

def decide(evidence):
    """
    The verdict the docstring's rule gives, for the region version.

      shift_sd          SD of the shift over every hitter-season
      slope_within      (value, low, high) of the within-hitter slope
      repeats           {name: (difference, low, high)} for REPEAT_TESTS
      offense           {name: (difference, low, high)} for OFFENSE_TESTS
      beyond_what_is_known   (value, low, high) of the version's own r with
                        next season's xwOBA given this season's xwOBA and
                        chase rate

    Returns (verdict, [reasons]).
    """

    for name, values in {"slope_within": evidence["slope_within"],
                         "beyond_what_is_known": evidence["beyond_what_is_known"],
                         **evidence["repeats"], **evidence["offense"]}.items():
        if not np.isfinite(values).all():
            raise ValueError(f"No finite interval for {name}.")
    if set(evidence["repeats"]) != set(REPEAT_TESTS) or set(evidence["offense"]) != set(
            OFFENSE_TESTS):
        raise ValueError("The rule needs every repeat and offense test.")

    losses = [k for k, (_, _, high) in evidence["repeats"].items() if high < 0]
    gains = [k for k, (_, low, _) in evidence["offense"].items() if low > 0]

    if evidence["shift_sd"] < TRIVIAL_MOVE_SD:
        return "DROP", [f"hitters move by an SD of {evidence['shift_sd']:.2f} points, under "
                        f"{TRIVIAL_MOVE_SD:g}"]
    if not evidence["slope_within"][2] < 0:
        return "DROP", ["within hitters, a half with costlier spots is not shown to score lower"]
    if losses and not gains:
        return "DROP", ["it repeats less and is no closer to offense"]

    unmet = []
    if losses:
        unmet.append("it repeats less than the headline (difference in r): " + "; ".join(
            f"{k.replace(' r', '', 1)} {interval(evidence['repeats'][k])}" for k in losses))
    if not evidence["beyond_what_is_known"][1] > 0:
        unmet.append("it is not shown to say anything about next season's xwOBA beyond this "
                     "season's xwOBA and chase rate: "
                     f"r {interval(evidence['beyond_what_is_known'])}")
    if len(gains) < len(OFFENSE_TESTS):
        unmet.append("it is not shown to be closer to offense on every test")
    if unmet:
        return "KEEP BESIDE", unmet
    return "ADOPT", ["every condition holds"]


def interval(values, digits=3):
    """+0.028 (+0.015 to +0.041)"""

    value, low, high = (signed(v, digits) for v in values)
    return f"{value} ({low} to {high})"


def signed(value, digits=3):
    text = f"{value:+.{digits}f}"
    return text if float(text) != 0 else f"{0:.{digits}f}"


# --------------------------------------------------
# CHECKS AGAINST STEPS 04 AND 09
# --------------------------------------------------

def same(name, mine, theirs, tolerance=REPRODUCTION_TOLERANCE):
    gap = float(np.abs(np.asarray(mine, float) - np.asarray(theirs, float)).max())
    if not gap <= tolerance:
        raise SystemExit(f"Could not reproduce {name}: off by up to {gap:.3g}. "
                         "The files are not from one run of steps 04 and 09.")


def check_league(pitches):
    """Every headline cell's expected total is its actual total."""

    keys = [pitches[column] for column in HEADLINE_CELL]
    for v in VERSIONS:
        gap = (pitches[f"expected_{v}"] - pitches["chase_cost"]).groupby(
            keys, observed=True).mean().abs().max()
        if not gap <= LEAGUE_TOLERANCE:
            raise SystemExit(f"The league is not 100 under {v}: a cell is off by {gap:.3g}.")


def check_against_pipeline(pitches, hitters, appearances, board, yard):
    """The headline here is step 04's, and so is this script's way of
    pricing and shrinking a second baseline; the yardsticks are step 09's."""

    same("step 04's baseline", pitches["expected_headline"], pitches["expected_cost_per_pitch"])
    same("xchase_plus_raw", hitters["raw_headline"], hitters["xchase_plus_raw"])
    same("xchase_plus", hitters["shrunk_headline"], hitters["xchase_plus"])

    board = board.set_index(SEASON)
    league = board["league_chase_cost_per_600_pa"].groupby("game_year").first()
    mine = pitches[pd.MultiIndex.from_frame(pitches[SEASON]).isin(board.index)]
    as_versions = mine[SEASON + ["chase_cost"]].assign(
        **{f"group_{v}": mine["expected_cost_pitch_group"] for v in VERSIONS})
    raw = 100 + points(as_versions, appearances.groupby(level=SEASON).sum(), league, SEASON,
                       "group")["headline"].reindex(board.index)
    same("xchase_plus_pitch_group", shrink_like_headline(
        raw, board["xchase_plus_se"], board["shrinkage_factor"],
        board.index.get_level_values("game_year")), board["xchase_plus_pitch_group"])

    def saved(statistic):
        one = yard[(yard["statistic"] == statistic) & (yard["version"] == "headline")
                   & (yard["season"] != "all")]
        return one.sort_values("season")["value"]

    reliability = pd.read_csv(RELIABILITY_FILE).sort_values("first_season")
    offense_next = pd.read_csv(NEXT_SEASON_FILE)
    offense_next = offense_next[(offense_next["stat"] == "xChase+")
                                & (offense_next["seasons"] != "all pairs")]
    for statistic, theirs in {
        "year to year r": reliability["xchase_plus_r"],
        "year to year r beyond chase rate": reliability["xchase_plus_beyond_chase_rate_r"],
        "same season xwOBA r, no chased balls in play": pd.read_csv(SAME_SEASON_FILE).sort_values(
            "game_year")["xchase_plus_vs_xwoba"],
        "next season xwOBA r": offense_next.sort_values("seasons")["r_with_next_xwoba"],
    }.items():
        if len(theirs) != len(saved(statistic)):
            raise SystemExit(f"Step 09's file has other seasons for: {statistic}.")
        same(f"step 09's {statistic}", saved(statistic), theirs)


# --------------------------------------------------
# THE WRITE-UP
# --------------------------------------------------

def claim(holds, sentence):
    """Stop when a rerun moves the numbers off the way a sentence reads them."""

    if not holds:
        raise SystemExit(f"The write-up's wording no longer holds: {sentence}.")


def markdown_table(header, body):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(str(cell) for cell in row) + " |" for row in body]


def shown(low, high):
    return "a gain is shown" if low > 0 else "a loss is shown" if high < 0 else "no change is shown"


def listed(items):
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


class Summary:
    """The summary table, looked up by statistic, version and season."""

    def __init__(self, table):
        self.rows = table.set_index(["statistic", "version", "season"])

    def value(self, statistic, version="region", season="all"):
        return float(self.rows.loc[(statistic, version, season), "value"])

    def with_interval(self, statistic, version="region", season="all"):
        return tuple(self.rows.loc[(statistic, version, season), ["value", "low", "high"]])

    def difference(self, statistic, version="region", season="all"):
        return tuple(self.rows.loc[(statistic, version, season),
                                   ["difference", "difference_low", "difference_high"]])


def evidence_from(summary):
    return {
        "shift_sd": summary.value("shift SD"),
        "slope_within": summary.with_interval(SPLITS),
        "repeats": {k: summary.difference(k) for k in REPEAT_TESTS},
        "offense": {k: summary.difference(k) for k in OFFENSE_TESTS},
        "beyond_what_is_known": summary.with_interval(
            "next season xwOBA r given xwOBA and chase rate"),
    }


def league_by_region(pitches):
    """Share of off-zone pitches, chase rate, cost and the headline's price by region."""

    table = pitches[pitches["region"] != "edge"].groupby("region", observed=True).agg(
        pitches=("is_chase", "size"), chase_rate=("is_chase", "mean"),
        cost=("chase_cost", "mean"), headline=("expected_headline", "mean"))
    table["share"] = 100 * table["pitches"] / table["pitches"].sum()
    return table.sort_values("cost", ascending=False)


def build_markdown(summary, hitters, by_region, stamp):
    s = summary
    seasons = [str(y) for y in sorted(hitters["game_year"].unique())]
    pairs = seasons[:-1]
    verdict, reasons = decide(evidence_from(s))

    shift = hitters.assign(shift=hitters["shrunk_region"] - hitters["shrunk_headline"])
    moved = int(s.value(f"moved {BIG_MOVE:g} points or more"))
    top, bottom = by_region.iloc[0], by_region.iloc[-1]
    within = s.with_interval(SPLITS)
    across = s.with_interval("slope across hitters")
    habit = s.with_interval("pitched to the habit, r")
    habit_slope = s.with_interval("pitched to the habit, slope")
    known = s.with_interval("next season xwOBA r given xwOBA and chase rate")
    claim(top["cost"] > 1.2 * top["headline"] and bottom["cost"] < 0.8 * bottom["headline"],
          "the headline misprices the costliest and the cheapest region")
    targeted = s.with_interval("location-adjusted score r with exposure in the other games")
    known_headline = s.with_interval("next season xwOBA r given xwOBA and chase rate", "headline")
    claim(not known_headline[1] > 0, "the headline does not meet the last ADOPT condition")
    claim(s.with_interval("exposure year to year r")[1] > 0.3, "the exposure repeats")
    claim(s.value("r with step 04 pitch-group shift") > 0.3,
          "the location and pitch-group shifts overlap")
    same_games, other_games = "same games xwOBA r", "other games xwOBA r"

    lines = [
        "# Does it matter where the pitch missed?",
        "",
        f"Written by `scripts/31_check_location_baseline.py`. Stamp `{stamp}` (step 04's run "
        f"fingerprint + a hash of the script). {len(hitters):,} qualified hitter-seasons, "
        f"{seasons[0]}-{seasons[-1]}. A check beside the pipeline: xChase+ does not change, "
        "whatever the verdict, and no card or leaderboard reads these files.",
        "",
        "## Verdict",
        "",
        f"**{verdict}.** " + " ".join(r[0].upper() + r[1:] + "." for r in reasons),
        "",
        "The rule was set on 2026-12-21, after a prototype and a first run had shown these "
        "numbers, so it describes 2021-2026 and does not test them. It binds from 2027. "
        f"**Drop** if hitters move by an SD under {TRIVIAL_MOVE_SD:g} point, if a hitter is not "
        "shown to score lower in the half of the games with costlier spots, or if a loss of "
        "repeatability comes with no gain on either offense test. **Adopt** only if no loss is "
        "shown on any of the four repeatability tests, a gain is shown on both offense tests "
        "(xwOBA in the other half of the games, xwOBA next season), and the number says "
        "something about next season's xwOBA beyond this season's xwOBA and chase rate (the "
        "headline does not meet that one either; it is asked of a replacement because being "
        "closer to offense only through who gets pitched where does not make a better measure "
        "of swing decisions). **Keep beside** otherwise. \"Shown\" means the 95% interval is "
        "wholly on that side of zero.",
        "",
        "## What changes",
        "",
        "xChase+ compares a hitter with the league at the same count and distance from the "
        "zone. `xchase_plus_location` also asks for the same side of the zone (up, down, in, "
        "away or a corner, in and away from the batter's side). The league does not chase "
        f"those spots alike. A pitch missing {top.name} costs the league {100 * top['cost']:.1f} "
        f"runs per 100, against the {100 * top['headline']:.1f} the headline expects at those "
        f"counts and distances; one missing {bottom.name} costs {100 * bottom['cost']:.1f} "
        f"against {100 * bottom['headline']:.1f}.",
        "",
    ]
    lines += markdown_table(
        ["Missed", "% of off-zone pitches", "Chase rate", "Runs lost per 100", "Headline's price"],
        [[name, f"{r['share']:.1f}", f"{100 * r['chase_rate']:.1f}%", f"{100 * r['cost']:.2f}",
          f"{100 * r['headline']:.2f}"] for name, r in by_region.iterrows()])
    lines += [
        "",
        f"Hitters move by an SD of {s.value('shift SD'):.1f} points (by season "
        f"{min(s.value('shift SD', season=y) for y in seasons):.1f} to "
        f"{max(s.value('shift SD', season=y) for y in seasons):.1f}), "
        f"{s.value('largest shift'):.1f} at most, and {moved} of {len(hitters):,} by "
        f"{BIG_MOVE:g} or more. The two numbers correlate at "
        f"{s.value('r with the headline'):.3f}. The headline's own ± is "
        f"{hitters['posterior_sd'].quantile(0.05):.0f} to "
        f"{hitters['posterior_sd'].quantile(0.95):.0f} points for nine hitters in ten. "
        "The league is "
        "still exactly 100 in every season, count and distance bucket. "
        f"{s.value('pitches priced in a coarser cell, %'):.1f}% of pitches sit in a cell too "
        "thin to use and keep the headline's price.",
        "",
    ]
    ends = shift.sort_values("shift")
    body = []
    for one in list(ends.tail(5).iloc[::-1].itertuples()) + list(ends.head(5).itertuples()):
        body.append([one.player, one.game_year, f"{one.shrunk_headline:.0f}",
                     f"{one.shrunk_region:.0f}", signed(one.shift, 1)])
    lines += markdown_table(["Player", "Season", "xChase+", "With location", "Shift"], body)

    lines += [
        "",
        "The shift holds nothing the hitter did, apart from their own few pitches in the league "
        "cells (see Sensitivity). Both numbers subtract the same actual cost, so "
        "the shift is only what the league pays on the spots this hitter was shown, beyond what "
        "it pays at those counts and distances. Hitters who move up were pitched where the "
        "league chases; hitters who move down were pitched where it does not.",
        "",
        "## Does it repeat?",
        "",
        "Unshrunk points, r averaged over the seasons, with 95% intervals from resampling whole "
        "hitters.",
        "",
    ]

    def comparison(names, versions=("region", "region_side")):
        header = ["", "Headline"]
        for v in versions:
            header += [NAMES[v], "Difference"]
        rows = []
        for name in names:
            row = [LABELS[name], f"{s.value(name, 'headline'):.3f}"]
            for v in versions:
                row += [f"{s.value(name, v):.3f}", interval(s.difference(name, v))]
            rows.append(row)
        return markdown_table(header, rows)

    lines += comparison(REPEAT_TESTS)
    results = {k: s.difference(k) for k in REPEAT_TESTS}
    words = {}
    for k, (_, low, high) in results.items():
        words.setdefault(shown(low, high), []).append(LABELS[k].lower())
    lines += ["", "For the region version, " + "; ".join(
        f"{what} on " + (" or on " if what.startswith("no ") else " and on ").join(
            f'"{name}"' for name in names)
        for what, names in words.items()) + "."]
    if any(results[k][2] < 0 for k in REPEAT_TESTS if "beyond" in k):
        lines[-1] += (
            " So part of what the headline repeats beyond chase rate is where the hitter keeps "
            f"being pitched. The exposure itself repeats at {s.value('exposure year to year r'):.2f} "
            f"from one season to the next and {s.value('exposure split half r'):.2f} between odd "
            "and even games. A lower r is therefore not proof of a worse number: what was "
            "taken out is itself stable.")

    lines += [
        "",
        "## Is it closer to offense?",
        "",
    ]
    lines += comparison([
        "same season xwOBA r, every PA", "same season xwOBA r, no chased balls in play",
        same_games, other_games, "next season xwOBA r",
        "next season xwOBA r given xwOBA and chase rate"])

    gap_same, gap_other = s.difference(same_games), s.difference(other_games)
    level_same, level_other = s.value(same_games, "headline"), s.value(other_games, "headline")
    claim(level_other < 0.75 * level_same, "the same games agree much more than the other games")
    lines += [
        "",
        "**How much is the same pitches counted twice?** A chase that ends a plate appearance "
        "in a strikeout lowers xChase+ and xwOBA together. In the same half of the games the "
        f"headline and xwOBA correlate at {level_same:.2f}; against xwOBA in the other half, "
        f"where they share no pitch, {level_other:.2f}, on the same number of games. So a large "
        "part of any same-season figure is shared plate appearances (or a hitter's form in "
        "those weeks, which this cannot tell apart).",
        "",
    ]
    if gap_other[1] > 0:
        claim(gap_other[0] > 0.5 * gap_same[0], "most of the gain survives in the other games")
        lines[-2] += (
            " The region version's gain does not come from that: it is "
            f"{signed(gap_same[0])} in the same games and {interval(gap_other)} in the other "
            "ones.")
        other_r = s.with_interval("exposure r with xwOBA in the other games")
        next_r = s.with_interval("exposure r with next season's xwOBA")
        claim(other_r[1] > 0 and next_r[1] > 0, "better hitters are shown costlier spots")
        lines += [
            "**The gain says who is pitched where, not who chooses better.** The two numbers "
            "differ only by the exposure, and the exposure goes with xwOBA: "
            f"r = {interval(other_r, 2)} with xwOBA in the other games and {interval(next_r, 2)} "
            "with next season's. Better hitters are pitched more where the league chases, and "
            "the location baseline gives them credit for it. That is a fair correction to a "
            "score for swing decisions, but it is information about the pitchers' plan.",
            "",
        ]
    lines += [
        "**Once this season's xwOBA and chase rate are known**, the region version's r with next "
        f"season's xwOBA is {interval(known)}; the headline's is {interval(known_headline)}. "
        + ("Neither is shown to add anything, which is what step 09 finds for the headline."
           if known[1] <= 0 <= known[2] and known_headline[1] <= 0 <= known_headline[2] else
           "At least one interval leaves zero out."),
        "",
        "By season, the region version minus the headline:",
        "",
    ]
    lines += markdown_table(
        ["Season", "Other half of the games", "No chased balls in play", "Next season"],
        [[y, interval(s.difference(other_games, season=y)),
          interval(s.difference("same season xwOBA r, no chased balls in play", season=y)),
          interval(s.difference("next season xwOBA r", season=y)) if y in pairs else "–"]
         for y in seasons])

    lines += [
        "",
        "## Is where a hitter is pitched the hitter's own doing?",
        "",
        "Step 04 keeps its pitch-group column beside the headline because pitchers choose the "
        "mix, partly by the hitter's own habit, and a baseline that knows the mix then excuses "
        "part of the habit. The same can be said of location. Four readings:",
        "",
        "**Within hitters.** One half of a season's games against the other. If a costlier "
        "spot is a plain nuisance, each point of exposure takes one point off the headline "
        f"(slope -1); if it means nothing to the hitter, none (0). Over {GAME_SPLITS} random "
        f"splits of the games the slope averages {interval(within, 2)}. "
        + ("So the headline does charge hitters for where they were pitched, at a rate that "
           "cannot be told from the league's full price. The best estimate is that "
           f"{100 * abs(within[0]):.0f}% of a shift is owed." if within[1] <= -1 <= within[2]
           and within[2] < 0 else
           "So the headline does charge hitters for where they were pitched, but at less than "
           f"the league's full price: {100 * abs(within[0]):.0f}% of it. The region baseline "
           "corrects in the right direction and too far. Why the price is under 100% is not "
           "established here." if within[1] > -1 and within[2] < 0 else
           "That is more than the full price." if within[2] < -1 else
           "The spots are not shown to cost these hitters anything.")
        + " One split is a noisy reading: single splits run from "
        f"{signed(s.value(f'{SPLITS}: smallest'), 2)} to {signed(s.value(f'{SPLITS}: largest'), 2)}"
        ", and step 23's odd against even games gives "
        f"{interval(s.with_interval('slope within hitters'), 2)}.",
        "",
        f"**Across hitters** the slope is {interval(across, 2)}. "
        + ("It is steeper than -1: hitters who are shown costlier spots over a season also chase "
           "worse than the spots explain. The region baseline leaves that extra chasing in "
           "their score, but both sides of this slope come from the same games." if across[2] < -1 else
           "It is not shown to differ from the full price of -1." if across[1] <= -1 else
           "It is flatter than -1."),
        "",
        "**Worse choosers in costlier spots.** The location-adjusted score in one half of the "
        f"games against the exposure in the other half: r = {interval(targeted)}. "
        + ("Hitters who chase more than the league at the same spots are shown somewhat "
           "costlier spots in games that share no pitch with that chasing. The link is weak, but it "
           "is the objection in its general form: some of what the region baseline forgives may "
           "be drawn by the hitter's own chasing." if targeted[2] < 0 else
           "Hitters who chase more than the league at the same spots are not shown to get "
           "costlier spots." if targeted[1] <= 0 else
           "Hitters who chase less than the league at the same spots are shown costlier spots, "
           "the opposite of the objection."),
        "",
        "**Pitched to the habit.** Over hitter and region, how much more than the league a "
        "hitter chases in a region in one half of the games, against how many more pitches "
        f"than usual they get there in the other half: r = {interval(habit, 3)}. Ten points "
        f"more chasing goes with {signed(10 * habit_slope[0], 2)} points of pitch share. "
        + ("Pitchers are not shown to go to the one side of the zone where a hitter chases more "
           "than the league. This test cannot see the general form above: a hitter who chases "
           "everywhere raises some regions and lowers others, which largely cancels."
           if habit[1] <= 0 <= habit[2] else
           "Pitchers do go where the hitter chases more than the league, so the objection "
           "applies." if habit[1] > 0 else
           "Pitchers go there less."),
        "",
        "These do not settle whose doing it is. The exposure stays with the hitter from season "
        "to season, so something about the hitter draws it (power, swing path, stance), and the "
        "last test only sees the side of the zone, not how far out or which pitch. The within-"
        "hitter slope's interval covers sampling noise only. It has step 23's two biases: a chase "
        "can draw the same pitch again in the same game or in the next one, and they pull "
        "opposite ways.",
        "",
        "## Sensitivity",
        "",
        "- **The hitter's own pitches.** With them left out of the league cells no shift changes "
        f"by more than {s.value('leave-out: largest change in a shift'):.2f} points, and no "
        "difference in the tables above by more than "
        f"{s.value('leave-out: largest change in a difference'):.3f}.",
        f"- **The cell floor.** Step 04's floor is {int(s.value('cell floor'))} pitches. The "
        "largest change in any shift is " + listed(
            f"{s.value(f'cell floor {m}: largest change in a shift'):.1f} points with a floor "
            f"of {m}" for m in OTHER_MINIMUMS) + ".",
        "- **Batter side too.** Adding it moves hitters by an SD of "
        f"{s.value('shift SD', 'region_side'):.1f} points "
        f"({s.value('largest shift', 'region_side'):.1f} at most), but "
        f"{100 * s.value('share of the shift that is batting side alone', 'region_side'):.0f}% "
        "of that is left-handed, right-handed and switch hitters moving as groups (left-handed "
        f"{signed(s.value('mean shift, L', 'region_side'), 1)} on average, right-handed "
        f"{signed(s.value('mean shift, R', 'region_side'), 1)}), because each side is then "
        "compared only with itself. That is a change in what 100 means and not a finding about "
        "location, so this version is not put forward.",
        "- **The pitch group.** The shift correlates "
        f"{s.value('r with step 04 pitch-group shift'):.2f} with the shift step 04's pitch-group "
        "baseline makes. The two overlap and should not be added.",
        "- **Not covered.** The shrinkage factor is the headline's and is not refit. The "
        "intervals hold the league cells and the called-strike model fixed. Every next-season "
        "test is on hitters who qualified twice (step 24).",
        "",
        "Every number is in `location_baseline_summary.csv`; every hitter-season is in "
        "`location_baseline_by_season.csv`.",
        "",
    ]
    return "\n".join(lines), verdict, reasons


NAMES = {"headline": "Headline", "region": "Region", "region_side": "Region x batter side"}

LABELS = {
    "split half r": "Odd against even games",
    "split half r beyond chase rate": "Odd against even games, beyond chase rate",
    "year to year r": "Season to season",
    "year to year r beyond chase rate": "Season to season, beyond chase rate",
    "same season xwOBA r, every PA": "xwOBA, same season, every plate appearance",
    "same season xwOBA r, no chased balls in play":
        "xwOBA, same season, without chased balls in play (step 09's)",
    "same games xwOBA r": "xwOBA in the same half of the games (unshrunk)",
    "other games xwOBA r": "xwOBA in the other half of the games (unshrunk)",
    "next season xwOBA r": "xwOBA next season",
    "next season xwOBA r given xwOBA and chase rate":
        "xwOBA next season, given this season's xwOBA and chase rate",
}


# --------------------------------------------------
# THE RUN
# --------------------------------------------------

def current_stamp():
    stamps = pd.read_csv(SCALE_FILE, dtype={"run_fingerprint": str})["run_fingerprint"].unique()
    if len(stamps) != 1:
        raise SystemExit(f"{SCALE_FILE.name} carries {len(stamps)} run fingerprints.")
    return f"{stamps[0]}+{hash_of([Path(__file__).resolve()])}"


def by_season_table(hitters, stamp):
    """One row per qualified hitter-season, the named columns first."""

    out = hitters[["batter", "player", "game_year", "xchase_plus"]].copy()
    out["xchase_plus_location"] = hitters["shrunk_region"]
    out["location_shift"] = hitters["shrunk_region"] - hitters["xchase_plus"]
    out["xchase_plus_raw"] = hitters["xchase_plus_raw"]
    out["xchase_plus_location_raw"] = hitters["raw_region"]
    out["location_exposure"] = exposure(hitters, "region")
    out["xchase_plus_location_side"] = hitters["shrunk_region_side"]
    out["location_side_shift"] = hitters["shrunk_region_side"] - hitters["xchase_plus"]
    out["bats"] = hitters["bats"]
    out["run_fingerprint"] = stamp
    return out.sort_values(["game_year", "xchase_plus_location"], ascending=[True, False])


def main():
    parser = argparse.ArgumentParser(description="xChase+ against a baseline that knows where "
                                                 "the pitch missed (a check beside the pipeline).")
    parser.add_argument("--verify-stamp", action="store_true",
                        help="only say whether the files on disk are current")
    args = parser.parse_args()

    for needed in (SCALE_FILE, BOARD_FILE, RELIABILITY_FILE, SAME_SEASON_FILE, NEXT_SEASON_FILE):
        if not needed.exists():
            raise SystemExit(f"{needed.relative_to(PROJECT_DIR)} is missing. Run steps 04 "
                             "(--expected-contact) and 09 first.")
    stamp = current_stamp()

    if args.verify_stamp:
        if not all(path.exists() for path in (OUTPUT_SUMMARY, OUTPUT_BY_SEASON, OUTPUT_MD)):
            raise SystemExit("A file of this step is missing on disk. Run the step.")
        on_disk = {found for path in (OUTPUT_SUMMARY, OUTPUT_BY_SEASON)
                   for found in pd.read_csv(path)["run_fingerprint"]}
        if f"`{stamp}`" not in OUTPUT_MD.read_text(encoding="utf-8"):
            raise SystemExit(f"Stale: {OUTPUT_MD.name} does not carry {stamp}.")
        if on_disk != {stamp}:
            raise SystemExit(f"Stale: the files carry {sorted(on_disk)}, a run now is {stamp}.")
        print(f"Current: {stamp}")
        return

    for needed in (PITCH_FILE, COST_FILE):
        if not needed.exists():
            raise SystemExit(f"{needed.relative_to(PROJECT_DIR)} is missing.")

    minimum = step_04_minimum()
    board = pd.read_csv(BOARD_FILE)
    if board.duplicated(SEASON).any():
        raise SystemExit(f"{BOARD_FILE.name} lists a hitter-season twice.")

    pitches = add_baselines(load_pitches(), minimum)
    check_league(pitches)
    per_game = load_plate_appearances()
    appearances = by_half(per_game)
    hitters = hitter_table(pitches, appearances, load_offense(), board)
    hitters["bats"] = batting_side(pitches, hitters)
    pairs = consecutive(hitters)
    print(f"{len(pitches):,} priced pitches, {len(hitters):,} qualified hitter-seasons, "
          f"{len(pairs)} pairs of seasons.", flush=True)

    numeric = [c for c in hitters.columns if c not in ("player", "bats")]
    yard = yardstick_table(hitters[numeric], consecutive(hitters[numeric]))
    check_against_pipeline(pitches, hitters, appearances, board, yard)

    regions = region_pairs(pitches, hitters)
    doing = whose_doing_table(hitters[numeric], consecutive(hitters[numeric]), regions)
    by_year = []
    for season in sorted(hitters["game_year"].unique()):
        one = hitters[hitters["game_year"] == season]
        for v in VERSIONS[1:]:
            by_year.append({"statistic": "slope within hitters", "version": v,
                            "season": str(season), "n": len(one), "value": line(
                                exposure(one, v, "odd") - exposure(one, v, "even"),
                                one["odd_without_headline"] - one["even_without_headline"])[0]})

    # The same yardsticks with the hitter's own pitches out of the league cells.
    view = leave_out_view(hitters[numeric])
    without = yardsticks({"hitters": plain(view), "pairs": plain(consecutive(view))})
    without = pd.Series(without)
    without = without.groupby(level=[0, 1], sort=False).mean().unstack()
    together = yard[yard["season"] == "all"].set_index(["statistic", "version"])["difference"]
    changes = [abs(without.loc[k, v] - without.loc[k, "headline"] - together[(k, v)])
               for k in STATISTICS for v in VERSIONS[1:]]

    splits = {v: within_over_splits(pitches, per_game, hitters, v) for v in VERSIONS[1:]}
    by_year += [{"statistic": SPLITS, "version": v, "season": "all", "n": len(hitters),
                 **{k: one[k] for k in ("value", "low", "high")}} for v, one in splits.items()]

    def fact(statistic, value, version="region"):
        return {"statistic": statistic, "version": version, "season": "all",
                "value": float(value), "n": len(hitters)}

    extra = [
        fact("cell floor", minimum),
        fact("pitches priced in a coarser cell, %", 100 * (pitches["level_region"] > 0).mean()),
        fact("pitches priced in a coarser cell, %",
             100 * (pitches["level_region_side"] > 0).mean(), "region_side"),
        fact("leave-out: largest change in a difference", max(changes)),
        fact("r with step 04 pitch-group shift", correlation(
            hitters["shrunk_region"] - hitters["shrunk_headline"],
            hitters[SEASON].merge(board, on=SEASON, how="left")["pitch_group_shift"])),
    ]
    for v in VERSIONS[1:]:
        shift = hitters[f"shrunk_{v}"] - hitters["shrunk_headline"]
        extra.append(fact(f"{SPLITS}: smallest", splits[v]["smallest"], v))
        extra.append(fact(f"{SPLITS}: largest", splits[v]["largest"], v))
        extra.append(fact("share of the shift that is batting side alone",
                          side_level_share(hitters, shift), v))
        for side in ("L", "R", "S"):
            extra.append(fact(f"mean shift, {side}", shift[hitters["bats"] == side].mean(), v))

    # The shift at other cell floors, on the same hitters.
    league = board.groupby("game_year")["league_chase_cost_per_600_pa"].first()
    season_pa = appearances.groupby(level=SEASON).sum()
    index = pd.MultiIndex.from_frame(hitters[SEASON])
    for other in OTHER_MINIMUMS:
        found = cell_baseline(pitches, BASELINES["region"], other)["expected"]
        gap = (found - pitches["expected_region"]).groupby(
            [pitches[k] for k in SEASON]).sum().reindex(index).to_numpy()
        gap = (100 * PER_600 * gap / season_pa.reindex(index).to_numpy()
               / hitters["game_year"].map(league).to_numpy())
        changed = pd.Series(shrink_like_headline(
            hitters["raw_region"] + gap, hitters["xchase_plus_se"],
            hitters["shrinkage_factor"], hitters["game_year"]))
        extra.append(fact(f"cell floor {other}: largest change in a shift",
                          (changed - hitters["shrunk_region"]).abs().max()))

    table = pd.concat([movement(hitters), yard, doing, pd.DataFrame(by_year),
                       pd.DataFrame(extra)], ignore_index=True)
    if table.duplicated(["statistic", "version", "season"]).any():
        raise SystemExit("The summary holds a number twice.")
    if not np.isfinite(table["value"]).all():
        raise SystemExit("A summary number is missing.")

    text, verdict, reasons = build_markdown(Summary(table), hitters, league_by_region(pitches),
                                            stamp)
    table = pd.concat([table, pd.DataFrame([{
        "statistic": "verdict", "version": "region", "season": "all", "note": verdict,
        "n": len(hitters)}])], ignore_index=True)
    table["run_fingerprint"] = stamp

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    by_season_table(hitters, stamp).to_csv(OUTPUT_BY_SEASON, index=False, lineterminator="\n")
    table[["statistic", "version", "season", "value", "low", "high", "difference",
           "difference_low", "difference_high", "n", "note", "run_fingerprint"]].to_csv(
               OUTPUT_SUMMARY, index=False, lineterminator="\n")
    OUTPUT_MD.write_text(text, encoding="utf-8", newline="\n")

    print(yard[yard["season"] == "all"].drop(columns="season").round(3).to_string(index=False))
    print(doing.drop(columns="season").round(3).to_string(index=False))
    print(f"\nVerdict: {verdict}")
    for reason in reasons:
        print(f"  {reason}")
    for path in (OUTPUT_BY_SEASON, OUTPUT_SUMMARY, OUTPUT_MD):
        print(f"  {path.relative_to(PROJECT_DIR)}")


if __name__ == "__main__":
    main()
