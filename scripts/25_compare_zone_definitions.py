"""
Zone definitions side by side: the recorded zone, which defines a chase
everywhere in this project, against the zone that was actually called.

A diagnostic, not a pipeline step. Nothing downstream reads its outputs,
and no model, baseline, leaderboard or card number is touched. The
recorded zone stays the definition of a chase.

WHY

  "Outside the zone" is Statcast's own flag, and distance is measured
  from the recorded box. In 2026 Statcast began recording the ABS box set
  from the hitter's height, 2.86 inches shorter than the stance zones of
  2021 to 2025, so a 2026 chase rate sits on a different ruler from the
  five before it. The zone umpires call is a third thing again. This
  script measures how far apart the rulers are, season by season, so that
  when 2027 arrives there is a table that says how much of any change is
  the ruler.

STAGE 1, EVERY RUN: THE LEAGUE TABLES

  The called box (called_zone.py): for each season, the rectangle that
  agrees with the most calls on that season's takes. It starts as
  Statcast's flag and an edge moves only when the calls clearly say so.

  Whether it describes the calls is tested on games it did not see (fit
  on odd-numbered games, scored on even ones, and the reverse): agreement
  with the call against the flag's, and the called-strike rate of the
  takes it moves across the flag, by side of the zone and by count group.
  Two other readings of the calls are scored the same way: a flexible
  two-dimensional model of the call (no rectangle can beat it, so it is
  the ceiling) and the box of the design's first fit, whose edges were
  fitted on the middle of each side only.

  The league's chase rate, far-off chase rate and zone swing rate are
  then put on every ruler, with one more: 2026 measured against each
  hitter's own 2025 box, the only ruler on which nothing but the hitters
  changed. A last table takes the 2025-to-2026 rise in chase rate apart
  into the box, the scatter in the recorded box before 2026, and what is
  left.

STAGE 2, ONLY IF THE BOX PASSES: PRICING HITTERS UNDER IT

  If the called box passes both held-out tests in every season, every
  season is priced under it and each hitter's xChase+ compared with the
  headline. Until it passes, stage 2 does not run and this script stops
  after the league tables, saying which test failed in which season.

THE RULE (set 2026-12-05, before the called box below was evaluated)

  The rule was written with the 2021-2026 data already in hand, and
  after the design had priced a first box (the middle-band one, which
  fails its own definition). It is not blind to these seasons; what it
  fixes is the reading of the numbers this script produces from here on.

  Every comparison is called box minus recorded zone, on the headline's
  qualified hitters (the same hitters both ways), with a 95% interval
  from a bootstrap over hitters (BOOTSTRAP_RESAMPLES resamples). "Shown"
  means the whole interval is on that side of zero.

    repeatability            year-to-year r of xChase+, five consecutive pairs
                             (unshrunk, as steps 06 and 09 report it)
    what it adds             the same for the part chase rate does not explain
    across definitions       r of season 1 under the called box with season 2
                             under the recorded zone, minus the recorded
                             zone's own year-to-year r: a less noisy measure
                             of the same thing predicts the other one better
                             than that one predicts itself
    offense, same season     r with xwOBA (step 09's definition; plate
                             appearances ending on a ball in play that is a
                             chase under either definition left out of both)
    offense, next season     r of season 1 xChase+ with season 2 xwOBA

  KEEP BESIDE, league tables only
      the box fails a held-out test in any season. Hitters are not priced.
  DROP (the per-hitter number; the league tables stay)
      the pricing under the box breaks an invariant, or
      hitters move by an SD under TRIVIAL_MOVE_SD points in every season, or
      a loss is shown on any of the five comparisons while no gain is
      shown on "what it adds" or "across definitions".
  ADOPT (the called box becomes the definition of a chase)
      all of: the box agrees with more held-out calls than the flag in
      every season, the interval of the calls gained above zero; a gain
      is shown on repeatability, on what it adds and across definitions
      (a gain in repeatability alone does not count: xChase+ is mostly
      chase rate, which repeats at 0.85, so leaning further on chase rate
      raises it without measuring anything better); no loss is shown on
      either offense comparison; no invariant breaks; and step 20 has
      scored the frozen 2026 predictions on 2027 under the recorded zone.
  KEEP BESIDE, league tables and the per-hitter comparison
      anything else.

  The plan's condition on the smoothest league trend is gone: which
  season a called box moves depends on how its edges are fitted, so a
  smoother line is not evidence. The trend is reported beside the 2025
  stance-box ruler instead.

INPUT

  data/cleaned/baseline_chase_pitches.parquet (step 02)

  Stage 2 also reads step 03's run values (data/cleaned/
  plate_appearance_run_values.parquet and results/run_values/
  run_value_by_count.csv and run_value_by_event.csv) and, to compare
  against and to check itself, step 04's xChase+ leaderboard, league
  scale and priced pitches (data/cleaned/xchase_costs_by_pitch.parquet)
  and step 09's xchase_reliability.csv and offense_same_season.csv. It
  stops if its recorded side does not reproduce step 09's numbers.

OUTPUT, in results/xchase/zone_definition/

  called_zone_edges.csv        one row per season: the six edges, the takes
                               each was placed on, agreement with the call in
                               sample and on held-out games (flag, called box,
                               the two-dimensional ceiling, the middle-band
                               box), the odd-game and even-game edges and
                               whether the season passes
  zone_flips_by_season.csv     the pitches the box moves across the flag, by
                               side of the zone and by count group: how many,
                               how often swung at, and how often the taken
                               ones are called strikes on held-out games
  league_trend_by_zone.csv     chase rate, far-off chase rate, zone swing
                               rate and out-of-zone pitches per plate
                               appearance on every ruler, every season
  chase_rate_rise_2026.csv     the 2025-to-2026 rise taken apart
  zone_definition.md           the write-up, built from the tables; the run
                               stops rather than print wording the numbers
                               no longer support

  and, when stage 2 runs (removed when it does not):

  zone_definition_comparison.csv  one row per headline hitter-season: his
                               xChase+ on the recorded zone and on the
                               called box, and whether he still qualifies
  zone_definition_summary.csv  how far hitters move, the five comparisons
                               with their intervals, the league scale, the
                               invariants, what "borderline" means on each
                               zone, and the verdict

  The four league tables carry zone_fingerprint: a hash of this script,
  called_zone.py and the pitch file. The two stage 2 tables hash
  chase_model.py, college_method.py and step 03's run values as well, and
  carry the headline's run_fingerprint: rerun this after step 04 is rerun.

  Nothing is written to data/. No warped coordinates are kept: the called
  box is six numbers a season, and the labels are rebuilt from them.

NOT HERE

  Steps 14 and 16 have no --zone option. The take advice and the leak-fix
  payoff under the called box were left for a later change; adopting the
  box would need them, and the rule above does not let it be adopted yet.

Run with:  python scripts/25_compare_zone_definitions.py
           python scripts/25_compare_zone_definitions.py --check-recorded

About 15 minutes (4 for the league tables, the rest pricing six seasons
under the called box). --check-recorded also prices the recorded zone
through the same code and stops unless it reproduces the committed
leaderboard: about 6 minutes more.
"""

import argparse
import hashlib
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
import called_zone as cz  # noqa: E402
from chase_model import BALL_RADIUS, HALF_PLATE_PLUS_BALL  # noqa: E402


# --------------------------------------------------
# FILES
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]
PITCH_FILE = PROJECT_DIR / "data" / "cleaned" / "baseline_chase_pitches.parquet"
XCHASE_DIR = PROJECT_DIR / "results" / "xchase"
OUTPUT_DIR = XCHASE_DIR / "zone_definition"

OUTPUT_EDGES = OUTPUT_DIR / "called_zone_edges.csv"
OUTPUT_FLIPS = OUTPUT_DIR / "zone_flips_by_season.csv"
OUTPUT_TREND = OUTPUT_DIR / "league_trend_by_zone.csv"
OUTPUT_RISE = OUTPUT_DIR / "chase_rate_rise_2026.csv"
OUTPUT_MD = OUTPUT_DIR / "zone_definition.md"

OUTPUT_COMPARISON = OUTPUT_DIR / "zone_definition_comparison.csv"
OUTPUT_SUMMARY = OUTPUT_DIR / "zone_definition_summary.csv"

# Stage 2 reads the headline and prices against step 03's run values.
PA_VALUE_FILE = PROJECT_DIR / "data" / "cleaned" / "plate_appearance_run_values.parquet"
COUNT_VALUE_FILE = PROJECT_DIR / "results" / "run_values" / "run_value_by_count.csv"
EVENT_VALUE_FILE = PROJECT_DIR / "results" / "run_values" / "run_value_by_event.csv"
HEADLINE_FILE = XCHASE_DIR / "chase_cost_leaderboard_by_season.csv"
HEADLINE_SCALE_FILE = XCHASE_DIR / "chase_plus_league_scale.csv"
HEADLINE_PITCH_FILE = PROJECT_DIR / "data" / "cleaned" / "xchase_costs_by_pitch.parquet"
RELIABILITY_FILE = XCHASE_DIR / "xchase_reliability.csv"
OFFENSE_FILE = XCHASE_DIR / "offense_same_season.csv"

# Step 20 writes this when the frozen 2026 predictions have been scored.
SCORED_2027_FILE = XCHASE_DIR / "coaching" / "leak_scores_2027.csv"

KEYS = ["game_pk", "at_bat_number", "pitch_number"]

PITCH_COLUMNS = KEYS + [
    "batter", "stand", "game_year", "description", "balls", "strikes",
    "is_analyzable", "is_swing", "is_in_zone", "is_outside_zone",
    "distance_outside_zone", "plate_x_batter", "plate_z", "sz_top", "sz_bot",
]


PRICING_COLUMNS = PITCH_COLUMNS + [
    "events", "is_chase", "plate_x", "estimated_woba_using_speedangle",
    "woba_value", "woba_denom",
]

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

# A pitch more than this far outside a zone is far off (the cards' and
# step 16's cut, feet).
FAR_OFF_FT = 0.35

# The season Statcast's recorded zone became the ABS box, and the last
# season of stance zones before it.
ABS_FIRST_SEASON = 2026
LAST_STANCE_SEASON = 2025

# The two-dimensional model of the call: P(called strike) from where the
# pitch crossed, the batter's hand and his recorded zone. Fitted out of
# fold like the box, it is the ceiling on any rectangle.
CONTOUR_SETTINGS = {
    "max_iter": 300,
    "learning_rate": 0.08,
    "max_leaf_nodes": 31,
    "min_samples_leaf": 300,
    "random_state": 0,
}

# The design's first box: each edge a logistic fit on the middle of the
# side it belongs to. Kept only to show how much the way an edge is fitted
# matters.
MIDDLE_BAND_HALF_WIDTH = 0.5        # ft: |plate_x| under this for the top and bottom
MIDDLE_BAND_HEIGHT = [0.25, 0.75]   # share of the recorded zone's height, for the sides
MIDDLE_BAND_VERTICAL_WINDOW = 0.75  # ft either side of the recorded top / bottom
MIDDLE_BAND_SIDE_WINDOW = 0.6       # ft either side of 0.83

# THE RULE's settings (see the docstring). Do not change these after the
# called box has been priced.
INTERVAL_PERCENTILES = [2.5, 97.5]
BOOTSTRAP_RESAMPLES = 1000
BOOTSTRAP_SEED = 0
TRIVIAL_MOVE_SD = 1.0               # xChase+ points

COMPARISONS = [
    "repeatability",
    "what_it_adds",
    "across_definitions",
    "offense_same_season",
    "offense_next_season",
]

COUNT_GROUPS = ["first", "ahead", "even", "two"]

# The recorded side of every stage 2 comparison is read from the
# committed leaderboard; it must reproduce steps 06 and 09 this closely.
REPRODUCTION_TOLERANCE = 1e-6

# --check-recorded: the recorded zone priced through the same code must
# match the committed leaderboard this closely (xChase+ points).
PARITY_TOLERANCE = 1e-9

BORDERLINE_FT = 0.15


# --------------------------------------------------
# THE RULE
# --------------------------------------------------

def decide(evidence):
    """
    The verdict the docstring's rule gives. evidence is a dict:

      box_failures          called_zone.failures(): empty when the box passes
      box_beats_flag        True when, in every season, the 95% interval of
                            the held-out calls gained over the flag is above
                            zero
      comparisons           {name: (estimate, low, high)} for COMPARISONS,
                            called box minus recorded zone
      invariant_failures    a list of sentences, empty when all hold
      largest_move_sd       the largest season SD of the xChase+ move, points
      scored_2027           True once step 20 has scored the frozen 2026 file

    Only box_failures is needed when the box fails. Returns
    (verdict, scope, reasons): verdict is ADOPT, KEEP BESIDE or DROP.
    """

    if evidence["box_failures"]:
        return (
            "KEEP BESIDE",
            "league tables only",
            ["the called box fails its own definition, so hitters are not "
             "priced under it"] + list(evidence["box_failures"]),
        )

    comparisons = evidence["comparisons"]
    missing = [name for name in COMPARISONS if name not in comparisons]
    if missing:
        raise ValueError(f"No evidence for {missing}.")

    def gain_shown(name):
        return comparisons[name][1] > 0

    def loss_shown(name):
        return comparisons[name][2] < 0

    def stated(name):
        estimate, low, high = comparisons[name]
        return f"{name.replace('_', ' ')} {signed(estimate)} ({signed(low)} to {signed(high)})"

    if evidence["invariant_failures"]:
        return (
            "DROP", "the per-hitter number; the league tables stay",
            ["the pricing under the called box breaks an invariant"]
            + list(evidence["invariant_failures"]),
        )

    if evidence["largest_move_sd"] < TRIVIAL_MOVE_SD:
        return (
            "DROP", "the per-hitter number; the league tables stay",
            [f"hitters move by an SD of at most {evidence['largest_move_sd']:.2f} "
             f"points in every season (under {TRIVIAL_MOVE_SD:.0f})"],
        )

    losses = [name for name in COMPARISONS if loss_shown(name)]
    adds_something = gain_shown("what_it_adds") or gain_shown("across_definitions")

    if losses and not adds_something:
        return (
            "DROP", "the per-hitter number; the league tables stay",
            ["a loss is shown and no gain in what the stat adds: "
             + "; ".join(stated(name) for name in losses),
             "not shown: " + "; ".join(
                 stated(name) for name in ["what_it_adds", "across_definitions"])],
        )

    unmet = []

    if not evidence["box_beats_flag"]:
        unmet.append("the box is not shown to agree with more held-out calls than "
                     "the flag in every season")

    for name in ["repeatability", "what_it_adds", "across_definitions"]:
        if not gain_shown(name):
            unmet.append("no gain shown: " + stated(name))

    for name in ["offense_same_season", "offense_next_season"]:
        if loss_shown(name):
            unmet.append("a loss is shown: " + stated(name))

    if not evidence["scored_2027"]:
        unmet.append("step 20 has not scored the frozen 2026 predictions on 2027")

    if not unmet:
        return (
            "ADOPT", "the called box becomes the definition of a chase",
            [stated(name) for name in COMPARISONS],
        )

    return "KEEP BESIDE", "league tables and the per-hitter comparison", unmet


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def fingerprint_of(paths):
    """Short hash of the given files (names and contents), as step 04's."""

    digest = hashlib.sha256()

    for path in paths:

        digest.update(Path(path).name.encode())

        with open(path, "rb") as handle:
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)

    return digest.hexdigest()[:16]


def count_group(balls, strikes):
    """The cards' four count groups (leak_rules.count_group)."""

    balls = np.asarray(balls)
    strikes = np.asarray(strikes)

    return np.select(
        [(balls == 0) & (strikes == 0), strikes == 2, balls > strikes],
        ["first", "two", "ahead"],
        "even",
    )


def called_strike(pitches):
    return (pitches["description"] == "called_strike").to_numpy()


# --------------------------------------------------
# THE TWO OTHER READINGS OF THE CALLS
# --------------------------------------------------

def edge_at_half(model):
    """Where a one-variable logistic fit crosses 50%."""

    return -model.intercept_[0] / model.coef_[0, 0]


def fit_middle_band_box(pitches):
    """
    The design's first box, in called_zone's columns: every edge the 50%
    point of a logistic fit on the takes in the middle of that side (top
    and bottom within MIDDLE_BAND_HALF_WIDTH of the middle of the plate,
    sides between MIDDLE_BAND_HEIGHT of the recorded zone's height), the
    top and bottom with a height slope.
    """

    def logistic(columns, outcome):
        return LogisticRegression(C=1e6, max_iter=3000).fit(np.column_stack(columns), outcome)

    takes = pitches[cz.called_takes(pitches)]
    rows = []

    for season, part in takes.groupby("game_year"):

        strike = called_strike(part).astype(int)
        x = part["plate_x_batter"].to_numpy()
        z = part["plate_z"].to_numpy()
        top = part["sz_top"].to_numpy()
        bottom = part["sz_bot"].to_numpy()
        height = top - bottom
        mean_height = height.mean()
        share = (z - bottom) / height
        row = {"game_year": int(season), "mean_zone_height": mean_height}

        for name, distance in [("top", z - top), ("bottom", bottom - z)]:
            band = (np.abs(x) < MIDDLE_BAND_HALF_WIDTH) & (np.abs(distance) < MIDDLE_BAND_VERTICAL_WINDOW)
            model = logistic([distance[band], (height - mean_height)[band]], strike[band])
            row[f"{name}_offset"] = -model.intercept_[0] / model.coef_[0, 0]
            row[f"{name}_slope"] = -model.coef_[0, 1] / model.coef_[0, 0]

        for hand in cz.BATTER_HANDS:
            for side, sign in [("away", 1.0), ("inside", -1.0)]:
                distance = sign * x - HALF_PLATE_PLUS_BALL
                band = (
                    (part["stand"].to_numpy() == hand)
                    & (share >= MIDDLE_BAND_HEIGHT[0]) & (share <= MIDDLE_BAND_HEIGHT[1])
                    & (np.abs(distance) < MIDDLE_BAND_SIDE_WINDOW)
                )
                model = logistic([distance[band]], strike[band])
                row[f"{side}_edge_{hand}"] = HALF_PLATE_PLUS_BALL + edge_at_half(model)

        rows.append(row)

    return pd.DataFrame(rows)[["game_year"] + cz.BOX_COLUMNS]


def middle_band_held_out(pitches):
    """called_zone.held_out_labels for the middle-band box."""

    parity = pitches["game_pk"].to_numpy() % 2
    parts = []

    for fitted_on in (0, 1):
        box = fit_middle_band_box(pitches[parity == fitted_on])
        parts.append(cz.apply_called_box(pitches[parity != fitted_on], box))

    return pd.concat(parts).reindex(pitches.index)


def contour_out_of_fold(pitches):
    """
    P(called strike) for every pitch from a two-dimensional model of the
    call that never saw its game: one model a season and fold, fitted on
    the takes of the odd-numbered (or even-numbered) games and applied to
    the pitches of the others.
    """

    def features(frame):
        return np.column_stack([
            frame["plate_x_batter"].to_numpy(),
            (frame["stand"] == "L").to_numpy().astype(float),
            (frame["plate_z"] - frame["sz_top"]).to_numpy(),
            (frame["plate_z"] - frame["sz_bot"]).to_numpy(),
            (frame["sz_top"] - frame["sz_bot"]).to_numpy(),
        ])

    takes = cz.called_takes(pitches).to_numpy()
    parity = pitches["game_pk"].to_numpy() % 2
    season_of = pitches["game_year"].to_numpy()
    chance = pd.Series(np.nan, index=pitches.index)

    for season in np.unique(season_of):
        for fitted_on in (0, 1):
            train = pitches[(season_of == season) & takes & (parity == fitted_on)]
            score = (season_of == season) & (parity != fitted_on)
            model = HistGradientBoostingClassifier(**CONTOUR_SETTINGS).fit(
                features(train), called_strike(train).astype(int)
            )
            chance[score] = model.predict_proba(features(pitches[score]))[:, 1]

    return chance


# --------------------------------------------------
# RULERS THAT MOVE THE RECORDED BOX
# --------------------------------------------------

def moved_box_flags(pitches, top, bottom):
    """
    Out-of-zone flag and distance with the recorded top and bottom
    replaced, the sides left at 0.83 ft. As with the called box, a pitch
    keeps Statcast's flag unless the move puts it on the other side of
    the rule. Distance is script 02's (no ball radius above and below).
    """

    moved = pitches.assign(sz_top=top, sz_bot=bottom)
    rule_before = cz.recorded_rule_out(pitches)
    rule_after = cz.recorded_rule_out(moved)

    is_out = np.where(
        rule_before == rule_after, pitches["is_outside_zone"].to_numpy() == 1, rule_after
    )

    sideways = np.clip(np.abs(pitches["plate_x_batter"].to_numpy()) - HALF_PLATE_PLUS_BALL, 0, None)
    vertical = (
        np.clip(pitches["plate_z"].to_numpy() - np.asarray(top), 0, None)
        + np.clip(np.asarray(bottom) - pitches["plate_z"].to_numpy(), 0, None)
    )

    return is_out, np.hypot(sideways, vertical)


def hitter_boxes(pitches):
    """Each hitter's median recorded top and bottom in the two seasons
    either side of the ABS box, and the league regression of one season's
    on the other's for hitters who batted in only one."""

    def medians(season):
        part = pitches[pitches["game_year"] == season]
        return part.groupby("batter")[["sz_top", "sz_bot"]].median()

    stance = medians(LAST_STANCE_SEASON)
    abs_box = medians(ABS_FIRST_SEASON)
    both = stance.join(abs_box, how="inner", lsuffix="_stance", rsuffix="_abs")

    lines = {}
    for edge in ["sz_top", "sz_bot"]:
        lines[(edge, "stance from abs")] = np.polyfit(both[f"{edge}_abs"], both[f"{edge}_stance"], 1)
        lines[(edge, "abs from stance")] = np.polyfit(both[f"{edge}_stance"], both[f"{edge}_abs"], 1)

    return stance, abs_box, both, lines


def rates(pitches, is_out, distance):
    """The league rates on one ruler for one set of pitches."""

    is_out = np.asarray(is_out, dtype=bool)
    swing = pitches["is_swing"].to_numpy() == 1
    row = {
        "pitches": len(pitches),
        "out_of_zone_pitches": int(is_out.sum()),
        "out_of_zone_share": 100 * is_out.mean(),
        "chase_rate": 100 * swing[is_out].mean(),
        "zone_swing_rate": 100 * swing[~is_out].mean(),
    }

    if distance is None:
        row["far_off_chase_rate"] = np.nan
        row["far_off_share_of_out_of_zone"] = np.nan
    else:
        far = is_out & (np.asarray(distance) > FAR_OFF_FT)
        row["far_off_chase_rate"] = 100 * swing[far].mean()
        row["far_off_share_of_out_of_zone"] = 100 * far.sum() / is_out.sum()

    return row


# --------------------------------------------------
# STAGE 2: HITTERS UNDER THE CALLED BOX
# --------------------------------------------------

def weighted_r(x, y, weights):
    """Pearson r with a whole-number weight on each row."""

    total = weights.sum()
    x_centred = x - (weights * x).sum() / total
    y_centred = y - (weights * y).sum() / total

    return (weights * x_centred * y_centred).sum() / np.sqrt(
        (weights * x_centred ** 2).sum() * (weights * y_centred ** 2).sum()
    )


def beyond_chase_rate(table, value, rate):
    """What a straight line in chase rate leaves of a value, season by
    season (step 06's residual)."""

    left = pd.Series(np.nan, index=table.index)

    for _, one in table.groupby("game_year"):
        slope, intercept = np.polyfit(one[rate], one[value], 1)
        left.loc[one.index] = one[value] - (intercept + slope * one[rate])

    return left


def offense_by_hitter(plate_appearances, name):
    """xwOBA per hitter-season from plate-appearance rows (step 09's)."""

    totals = plate_appearances.groupby(["batter", "game_year"])[["xwoba_value", "woba_denom"]].sum()

    return (totals["xwoba_value"] / totals["woba_denom"]).rename(name)


def the_five_comparisons(blocks, weights):
    """
    COMPARISONS, called box minus recorded zone, each the mean over its
    seasons or pairs, with every hitter counted `weights` times. Also
    returns the r on each side of every difference.
    """

    detail = []
    means = {}

    def one(name, label, block, x_called, y_called, x_recorded, y_recorded):
        w = weights[block["hitter"]]
        called = weighted_r(block[x_called], block[y_called], w)
        recorded = weighted_r(block[x_recorded], block[y_recorded], w)
        detail.append((name, label, recorded, called, int(w.sum())))
        return called - recorded

    for name, kind, columns in [
        ("repeatability", "pairs", ("raw_called_1", "raw_called_2", "raw_recorded_1", "raw_recorded_2")),
        ("what_it_adds", "pairs", ("beyond_called_1", "beyond_called_2", "beyond_recorded_1", "beyond_recorded_2")),
        ("across_definitions", "pairs", ("raw_called_1", "raw_recorded_2", "raw_recorded_1", "raw_recorded_2")),
        ("offense_next_season", "pairs", ("x_called_1", "xwoba_all_2", "x_recorded_1", "xwoba_all_2")),
        ("offense_same_season", "seasons", ("x_called", "xwoba_union", "x_recorded", "xwoba_union")),
    ]:
        differences = [one(name, label, block, *columns) for label, block in blocks[kind]]
        means[name] = float(np.mean(differences))

    return means, detail


def stage_two(box, season_tests, args):
    """Price every season under the called box and compare each of the
    headline's hitters with his headline number. Returns the summary rows,
    the comparison table and the evidence the rule reads."""

    import college_method as method
    import chase_model

    rows = []

    def record(section, season, measure, recorded=np.nan, called=np.nan, difference=np.nan,
               low=np.nan, high=np.nan, hitters=np.nan, note=""):
        rows.append({
            "section": section, "season": season, "measure": measure,
            "recorded": recorded, "called_box": called,
            "called_minus_recorded": difference, "low": low, "high": high,
            "hitters": hitters, "note": note,
        })

    print("\nSTAGE 2. Loading every pitch and step 03's run values...")
    full = pd.read_parquet(PITCH_FILE, columns=PRICING_COLUMNS)
    full["game_year"] = full["game_year"].astype(int)
    run_values = {
        "counts": pd.read_csv(COUNT_VALUE_FILE, encoding="utf-8"),
        "events": pd.read_csv(EVENT_VALUE_FILE, encoding="utf-8"),
        "plate_appearances": pd.read_parquet(
            PA_VALUE_FILE, columns=["game_pk", "at_bat_number", "run_value"]
        ),
    }
    board = pd.read_csv(HEADLINE_FILE, encoding="utf-8")

    # ---- the default path still gives the committed leaderboard

    if args.check_recorded:
        print("Pricing the recorded zone through the same code (about 6 minutes)...")
        opp, _ = method.price(full, run_values, method.MLB_SETTINGS, expected_contact=True)
        qualified, _, _ = method.hitter_seasons(opp, full, method.MLB_SETTINGS)
        both = qualified.merge(board[["batter", "game_year", "xchase_plus"]],
                               on=["batter", "game_year"], how="outer", indicator=True)
        apart = float((both["chase_plus"] - both["xchase_plus"]).abs().max())
        same_hitters = bool((both["_merge"] == "both").all())
        print(f"  {len(both)} hitter-seasons, same set: {same_hitters}, "
              f"largest xChase+ difference {apart:.2e}")
        if not same_hitters or not apart < PARITY_TOLERANCE:
            raise SystemExit("The recorded zone priced through college_method.price() no longer "
                             "reproduces the committed leaderboard.")
        record("recorded zone reproduces", "all", "largest xChase+ difference from the committed leaderboard",
               difference=apart, hitters=len(both))
        del opp, qualified, both

    # ---- price under the called box

    labels = cz.apply_called_box(full, box)
    called = cz.as_headline_columns(full, labels)

    print("Pricing every season under the called box (about 6 minutes)...")
    settings = {**method.MLB_SETTINGS, "zone_definition": "called"}
    opp, diagnostics = method.price(called, run_values, settings, expected_contact=True)
    qualified_called, everyone, scale = method.hitter_seasons(opp, called, method.MLB_SETTINGS)

    # ---- the headline's hitters under it: shrunk among themselves, on
    # the called run's league scale (as step 04 does on its own)

    on_board = everyone.merge(board[["batter", "game_year"]], on=["batter", "game_year"], how="inner")
    if len(on_board) != len(board):
        raise SystemExit(f"{len(board) - len(on_board)} headline hitter-seasons have no "
                         "pitches under the called box.")

    parts = []
    for _, one in on_board.groupby("game_year"):
        one = one.copy()
        tau_squared, mean, _ = chase_model.estimate_between_hitter_variance(
            one["runs_saved_per_600_pa"], one["standard_error_per_600_pa"]
        )
        shrunk, factor = chase_model.shrink(
            one["runs_saved_per_600_pa"], one["standard_error_per_600_pa"], tau_squared, mean
        )
        one["xchase_plus_called_zone"] = 100 + 100 * shrunk / one["league_chase_cost_per_600_pa"]
        one["shrinkage_factor_called_zone"] = factor
        parts.append(one)
    on_board = pd.concat(parts, ignore_index=True)

    qualifies = set(map(tuple, qualified_called[["batter", "game_year"]].to_numpy()))

    comparison = board[[
        "batter", "player", "game_year", "plate_appearances", "opportunities", "chase_rate",
        "runs_saved_per_600_pa", "xchase_plus", "xchase_plus_posterior_sd",
    ]].merge(
        on_board[["batter", "game_year", "opportunities", "chase_rate", "runs_saved_per_600_pa",
                  "xchase_plus_called_zone"]].rename(columns={
                      "opportunities": "opportunities_called_zone",
                      "chase_rate": "chase_rate_called_zone",
                      "runs_saved_per_600_pa": "runs_saved_per_600_pa_called_zone",
                  }),
        on=["batter", "game_year"], how="left",
    )
    comparison["called_zone_shift"] = comparison["xchase_plus_called_zone"] - comparison["xchase_plus"]
    comparison["qualifies_on_called_zone"] = [
        key in qualifies for key in map(tuple, comparison[["batter", "game_year"]].to_numpy())
    ]

    # ---- how far hitters move

    largest_move_sd = 0.0
    for season, one in comparison.groupby("game_year"):
        move = one["called_zone_shift"]
        rank_move = (one["xchase_plus_called_zone"].rank(ascending=False)
                     - one["xchase_plus"].rank(ascending=False)).abs().max()
        largest_move_sd = max(largest_move_sd, float(move.std()))
        for measure, value in [
            ("SD of the move, xChase+ points", move.std()),
            ("mean move", move.mean()),
            ("largest move", move.abs().max()),
            ("hitters moving 5 or more points", int((move.abs() >= 5).sum())),
            ("largest rank move", rank_move),
            ("hitters who qualify at the 600 floor under the called box",
             int(one["qualifies_on_called_zone"].sum())),
        ]:
            record("how far hitters move", season, measure, difference=value, hitters=len(one))
        record("how far hitters move", season, "Pearson r with the headline",
               called=one["xchase_plus_called_zone"].corr(one["xchase_plus"]), hitters=len(one))
        record("how far hitters move", season, "Spearman r with the headline",
               called=one["xchase_plus_called_zone"].corr(one["xchase_plus"], method="spearman"),
               hitters=len(one))
        record("how far hitters move", season, "chase rate, r between the two zones",
               called=one["chase_rate_called_zone"].corr(one["chase_rate"]), hitters=len(one))
        record("how far hitters move", season, "share of xChase+ variance that is chase rate",
               recorded=one["xchase_plus"].corr(one["chase_rate"]) ** 2,
               called=one["xchase_plus_called_zone"].corr(one["chase_rate_called_zone"]) ** 2,
               hitters=len(one))
        record("how far hitters move", season, "median opportunities",
               recorded=one["opportunities"].median(), called=one["opportunities_called_zone"].median(),
               hitters=len(one))

    for row in scale.itertuples():
        record("league scale", row.game_year, "league chase cost per 600 PA, runs",
               called=row.league_chase_cost_per_600_pa)
        record("league scale", row.game_year, "league chase rate, %", called=row.league_chase_rate)
        record("league scale", row.game_year, "out-of-zone pitches per plate appearance",
               called=row.opportunities_per_pa)
    headline_scale = pd.read_csv(HEADLINE_SCALE_FILE, encoding="utf-8").set_index("game_year")
    for row in rows:
        if row["section"] == "league scale":
            column = {"league chase cost per 600 PA, runs": "league_chase_cost_per_600_pa",
                      "league chase rate, %": "league_chase_rate",
                      "out-of-zone pitches per plate appearance": "opportunities_per_pa"}[row["measure"]]
            row["recorded"] = headline_scale.loc[row["season"], column]
            row["called_minus_recorded"] = row["called_box"] - row["recorded"]

    # ---- offense (step 09's xwOBA), with the plate appearances that
    # ended on a ball in play that is a chase under either zone left out

    ends = full[full["woba_denom"] > 0].copy()
    in_play = ends["description"] == "hit_into_play"
    ends["xwoba_value"] = np.where(
        in_play & ends["estimated_woba_using_speedangle"].notna(),
        ends["estimated_woba_using_speedangle"], ends["woba_value"],
    )
    chased_recorded = in_play & (ends["is_chase"] == 1)
    chased_called = in_play & (called.loc[ends.index, "is_chase"] == 1)

    offense = pd.concat([
        offense_by_hitter(ends, "xwoba_all"),
        offense_by_hitter(ends[~chased_recorded], "xwoba_recorded_exclusion"),
        offense_by_hitter(ends[~chased_called], "xwoba_called_exclusion"),
        offense_by_hitter(ends[~(chased_recorded | chased_called)], "xwoba_union"),
    ], axis=1).reset_index()

    # ---- the five comparisons, with a bootstrap over hitters

    # Year to year the project correlates the unshrunk number (steps 06
    # and 09; runs saved per 600 PA is unshrunk xChase+ up to each
    # season's scale). Against offense it uses xChase+ itself (step 09).
    hitters = comparison.rename(columns={
        "xchase_plus": "x_recorded", "xchase_plus_called_zone": "x_called",
        "runs_saved_per_600_pa": "raw_recorded", "runs_saved_per_600_pa_called_zone": "raw_called",
    }).merge(offense, on=["batter", "game_year"], how="left")
    hitters["beyond_recorded"] = beyond_chase_rate(hitters, "raw_recorded", "chase_rate")
    hitters["beyond_called"] = beyond_chase_rate(hitters, "raw_called", "chase_rate_called_zone")
    ids = {batter: position for position, batter in enumerate(sorted(hitters["batter"].unique()))}
    hitters["hitter"] = hitters["batter"].map(ids)

    def arrays(frame):
        return {column: frame[column].to_numpy() for column in frame.columns
                if column == "hitter" or frame[column].dtype.kind == "f"}

    seasons = sorted(hitters["game_year"].unique())
    blocks = {"seasons": [], "pairs": []}
    for season in seasons:
        blocks["seasons"].append((str(season), arrays(hitters[hitters["game_year"] == season])))
    for first in seasons[:-1]:
        if first + 1 not in seasons:
            continue
        pair = hitters[hitters["game_year"] == first].merge(
            hitters[hitters["game_year"] == first + 1], on="batter", suffixes=("_1", "_2")
        ).rename(columns={"hitter_1": "hitter"})
        blocks["pairs"].append((f"{first}-{first + 1}", arrays(pair)))

    ones = np.ones(len(ids))
    observed, detail = the_five_comparisons(blocks, ones)

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    draws = {name: [] for name in COMPARISONS}
    for _ in range(BOOTSTRAP_RESAMPLES):
        counts = np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids)).astype(float)
        resampled, _ = the_five_comparisons(blocks, counts)
        for name in COMPARISONS:
            draws[name].append(resampled[name])

    comparisons = {}
    for name in COMPARISONS:
        low, high = np.percentile(draws[name], INTERVAL_PERCENTILES)
        comparisons[name] = (observed[name], float(low), float(high))

    for name, label, recorded, called_r, n in detail:
        record(name.replace("_", " "), label, "r", recorded=recorded, called=called_r,
               difference=called_r - recorded, hitters=n)
    for name in COMPARISONS:
        estimate, low, high = comparisons[name]
        side = [d for d in detail if d[0] == name]
        record(name.replace("_", " "), "all", "mean r",
               recorded=float(np.mean([d[2] for d in side])), called=float(np.mean([d[3] for d in side])),
               difference=estimate, low=low, high=high,
               note=f"95% interval, {BOOTSTRAP_RESAMPLES} resamples of hitters")

    # ---- the recorded side must be steps 06 and 09

    reliability = pd.read_csv(RELIABILITY_FILE, encoding="utf-8")
    committed = {f"{int(r.first_season)}-{int(r.second_season)}": r for r in reliability.itertuples()}
    for name, label, recorded, _, _ in detail:
        if name == "repeatability":
            wanted = committed[label].xchase_plus_r
        elif name == "what_it_adds":
            wanted = committed[label].xchase_plus_beyond_chase_rate_r
        else:
            continue
        if abs(recorded - wanted) > REPRODUCTION_TOLERANCE:
            raise SystemExit(f"{name} {label}: the recorded side is {recorded:.6f}, step 09 "
                             f"wrote {wanted:.6f}.")
    same_season = pd.read_csv(OFFENSE_FILE, encoding="utf-8").set_index("game_year")["xchase_plus_vs_xwoba"]
    for season in seasons:
        one = hitters[hitters["game_year"] == season]
        own = one["x_recorded"].corr(one["xwoba_recorded_exclusion"])
        if abs(own - same_season[season]) > REPRODUCTION_TOLERANCE:
            raise SystemExit(f"offense {season}: the recorded side is {own:.6f}, step 09 wrote "
                             f"{same_season[season]:.6f}.")
        record("offense same season, each zone's own exclusion", str(season), "r",
               recorded=own, called=one["x_called"].corr(one["xwoba_called_exclusion"]),
               difference=one["x_called"].corr(one["xwoba_called_exclusion"]) - own, hitters=len(one))

    # ---- invariants of the pricing under the box

    invariant_failures = []

    def invariant(holds, sentence, value):
        record("invariant", "all", sentence, difference=value, note="holds" if holds else "FAILS")
        if not holds:
            invariant_failures.append(sentence)

    by_season = opp.groupby("game_year")
    worst_sum = float(by_season["runs_saved"].sum().abs().max())
    invariant(worst_sum < 1e-6, "runs saved sum to zero in every season (largest sum, runs)", worst_sum)
    worst_scale = float((scale["league_average_chase_plus"] - 100).abs().max())
    invariant(worst_scale < 1e-9, "the league averages 100 in every season (largest gap)", worst_scale)
    takes_only = opp[opp["is_chase"] == 0]
    invariant(bool((takes_only["chase_cost"] == 0).all()), "a take costs nothing (takes with a cost)",
              int((takes_only["chase_cost"] != 0).sum()))
    not_flagged = int(((opp["distance_outside_zone"] == 0) & (opp["miss_direction"] != "on the edge")).sum())
    invariant(not_flagged == 0,
              "out of the zone means distance above zero, but for pitches on the edge "
              "(others at distance zero)", not_flagged)
    rates_ok = bool(opp["called_strike_rate"].between(0, 1).all())
    invariant(rates_ok, "every called-strike chance is between 0 and 1 (and no curve rises: "
              "price() stops if one does)", float(opp["called_strike_rate"].max()))

    on_edge = 100 * (opp["distance_outside_zone"] == 0).groupby(opp["game_year"]).mean()
    for season, value in on_edge.items():
        record("pricing under the box", season, "out-of-zone pitches at distance zero (on the edge), %",
               called=value)

    for season, model in diagnostics["called_strike_models"].items():
        grid = pd.DataFrame({"distance_outside_zone": 0.0, "zone_side": chase_model.ZONE_SIDES,
                             "balls": 0, "strikes": 0})
        chance = model.predict_proba(chase_model.called_strike_features(grid))[:, 1]
        for side, value in zip(chase_model.ZONE_SIDES, chance):
            record("pricing under the box", int(season),
                   f"the pricing model's called-strike chance on the box's edge at 0-0, {side}",
                   called=value)

    # ---- what "borderline" means on each side, each zone

    taken = cz.called_takes(full).to_numpy()
    strike = called_strike(full)
    for zone, is_out, distance, side in [
        ("recorded", full["is_outside_zone"].to_numpy() == 1, full["distance_outside_zone"].to_numpy(),
         cz.recorded_miss_side(full).to_numpy()),
        ("called_box", called["is_outside_zone"].to_numpy() == 1, called["distance_outside_zone"].to_numpy(),
         labels["called_miss_direction"].to_numpy()),
    ]:
        near = taken & is_out & (distance <= BORDERLINE_FT)
        table = (pd.DataFrame({"game_year": full["game_year"].to_numpy()[near], "side": side[near],
                               "strike": strike[near]})
                 .groupby(["game_year", "side"])["strike"].agg(["mean", "size"]).reset_index())
        for row in table.itertuples():
            if row.side not in cz.FLIP_SIDES:
                continue
            existing = next((r for r in rows if r["section"] == "borderline takes"
                             and r["season"] == row.game_year and r["measure"].endswith(row.side)), None)
            if existing is None:
                record("borderline takes", row.game_year,
                       f"called-strike rate of takes within {BORDERLINE_FT} ft of the zone, %, {row.side}")
                existing = rows[-1]
            existing[zone] = 100 * row.mean

    headline_pitches = pd.read_parquet(HEADLINE_PITCH_FILE,
                                       columns=["game_year", "distance_bucket", "is_chase", "chase_cost"])
    for zone, priced in [("recorded", headline_pitches), ("called_box", opp)]:
        cost = priced[priced["is_chase"] == 1].groupby(["game_year", "distance_bucket"])["chase_cost"].sum()
        share = 100 * cost / cost.groupby(level=0).transform("sum")
        for (season, bucket), value in share.items():
            if bucket != "borderline":
                continue
            existing = next((r for r in rows if r["section"] == "borderline takes"
                             and r["season"] == season and r["measure"].startswith("share of chase cost")), None)
            if existing is None:
                record("borderline takes", int(season), "share of chase cost in the borderline bucket, %")
                existing = rows[-1]
            existing[zone] = value

    evidence = {
        "box_failures": [],
        "box_beats_flag": bool((season_tests["held_out_calls_gained_low"] > 0).all()),
        "comparisons": comparisons,
        "invariant_failures": invariant_failures,
        "largest_move_sd": largest_move_sd,
        "scored_2027": SCORED_2027_FILE.exists(),
    }

    return rows, comparison, evidence


# --------------------------------------------------
# THE WRITE-UP
# --------------------------------------------------

def claim(holds, sentence):
    """
    The write-up reads the numbers a particular way. If a rerun moves
    them off that reading, stop so the wording is revisited rather than
    printed over numbers that no longer say it.
    """

    if not holds:
        raise SystemExit(f"The write-up's wording no longer holds: {sentence}.")


def signed(value, digits=3):
    """+0.009, and -0.0005 rather than -0.000."""

    text = f"{value:+.{digits}f}"

    return text if float(text) != 0 or value == 0 else f"{value:+.{digits + 1}f}"


def markdown_table(header, body):

    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in body]

    return lines


def write_markdown(edges, flips, trend, rise, summary, verdict, scope, reasons, pitch_count):
    """zone_definition.md from the tables this script wrote. summary is
    None when the box failed and hitters were not priced."""

    edges = edges.set_index("game_year")
    seasons = [int(season) for season in edges.index]
    stance_seasons = [season for season in seasons if season < ABS_FIRST_SEASON]
    first, last = seasons[0], seasons[-1]
    before, after = LAST_STANCE_SEASON, ABS_FIRST_SEASON
    passes = bool((edges["passes"] == "yes").all())

    def by_season(series, digits=2, signed=False):
        return [f"{series[season]:{'+' if signed else ''}.{digits}f}" for season in seasons]

    def spread(values, digits=2):
        return f"{min(values):.{digits}f} to {max(values):.{digits}f}"

    chase = trend.pivot(index="zone", columns="game_year", values="chase_rate")
    far = trend.pivot(index="zone", columns="game_year", values="far_off_chase_rate")
    step = (chase[after] - chase[before]).to_dict()
    far_step = (far[after] - far[before]).to_dict()

    gain = edges["held_out_agreement_called_box"] - edges["held_out_agreement_recorded"]
    ceiling = edges["held_out_agreement_two_dimensional"] - edges["held_out_agreement_called_box"]
    new = edges.loc[after]

    everyone = rise[rise["sample"] == "every hitter"].set_index(["pitches_of", "box"])
    in_both = rise[rise["sample"] == "hitters in both seasons"].set_index(["pitches_of", "box"])
    names = {
        "recorded_before": (before, "recorded (a stance box set pitch by pitch)"),
        "fixed_before": (before, "his own 2025 median box, held fixed"),
        "abs_before": (before, "his 2026 ABS box"),
        "shift_before": (before, "recorded box moved by the league's mean shift"),
        "recorded_after": (after, "recorded (the ABS box)"),
        "stance_after": (after, "his own 2025 median box, held fixed"),
        "shift_after": (after, "recorded box moved by the league's mean shift"),
    }
    rate = {name: everyone.loc[key, "chase_rate"] for name, key in names.items()}
    far_rate = {name: everyone.loc[key, "far_off_chase_rate"] for name, key in names.items()}
    both_rate = {name: in_both.loc[key, "chase_rate"] for name, key in names.items()}

    total = rate["recorded_after"] - rate["recorded_before"]
    box_on_before = rate["abs_before"] - rate["recorded_before"]
    box_on_after = rate["recorded_after"] - rate["stance_after"]
    shift_on_before = rate["shift_before"] - rate["recorded_before"]
    shift_on_after = rate["recorded_after"] - rate["shift_after"]
    scatter = rate["fixed_before"] - rate["recorded_before"]
    far_total = far_rate["recorded_after"] - far_rate["recorded_before"]
    far_on_before = far_rate["abs_before"] - far_rate["recorded_before"]
    far_on_after = far_rate["recorded_after"] - far_rate["stance_after"]
    strip_before = everyone.loc[names["abs_before"]]
    strip_after = everyone.loc[names["stance_after"]]

    claim(passes == (summary is not None), "hitters are priced exactly when the box passes")
    claim(box_on_before > box_on_after > 0, "the box is more of the rise on 2025's pitches than on 2026's")
    claim(abs(scatter) < 0.15, "the scatter in the pre-2026 box barely moves the chase rate")
    claim(step["recorded"] > step["called_box"] > step["stance_box_2025"] > 0,
          "the 2026 step is largest on the recorded zone and smallest on the 2025 stance box")
    claim(strip_before["swing_rate_of_pitches_changed"] > strip_after["swing_rate_of_pitches_changed"],
          "the pitches between the two boxes were swung at less in 2026")

    recorded_height = edges["mean_recorded_top_in"] - edges["mean_recorded_bottom_in"]
    recorded_shrink = recorded_height[before] - recorded_height[after]

    whole = flips[flips["split"] == "all"]
    moved_share = {
        direction: (whole[whole["direction"] == direction].set_index("game_year")
                    ["share_of_recorded_out_of_zone"].reindex(seasons).fillna(0))
        for direction in ["out to in", "in to out"]
    }

    lines = []
    add = lines.append

    add("# Outside which zone? The recorded box and the zone that was called")
    add("")
    add(f"From `scripts/25_compare_zone_definitions.py` and `scripts/called_zone.py`, on the "
        f"{pitch_count:,} analyzable pitches of {first}-{last}. A diagnostic: the recorded zone "
        "stays the definition of a chase everywhere in the project, and no leaderboard, card or "
        "frozen prediction reads anything here.")
    add("")
    add("Every chase in this project is a swing at a pitch Statcast flags out of the zone, and "
        "every distance is measured from the recorded box. In 2026 Statcast began recording the "
        f"ABS box set from the hitter's height, {recorded_shrink:.2f} "
        "inches shorter than the stance zones before it. This asks how far the recorded zone is "
        "from the zone that was called, season by season, and what that does to the league's "
        "chase rate and to each hitter's xChase+.")
    add("")

    # ---- the finding

    add("## The finding")
    add("")
    add(f"- **A box read off the calls beats Statcast's flag in {stance_seasons[0]}-{stance_seasons[-1]} "
        f"and only matches it in {after}.** On games it was not fitted on, the called box agrees "
        f"with {spread(gain[stance_seasons])} more points of takes than the flag in "
        f"{stance_seasons[0]}-{stance_seasons[-1]}. In {after} the gain is {gain[after]:.2f} points: "
        f"{int(new['held_out_calls_gained'])} more calls right of {int(new['held_out_takes']):,} "
        f"(95% interval {new['held_out_calls_gained_low']:.0f} to {new['held_out_calls_gained_high']:.0f}). "
        f"From {after} the flag is the ABS box and the calls follow it.")
    add(f"- **The recorded box got {recorded_shrink:.2f} "
        f"inches shorter in {after}; the zone as called got "
        f"{edges.loc[before, 'called_zone_height_in'] - new['called_zone_height_in']:.1f} inches shorter.** "
        f"Before {after} umpires called a top lower than the flag's "
        f"({spread(12 * edges.loc[stance_seasons, 'top_offset'])} inches above the recorded top, "
        f"against the flag's {12 * BALL_RADIUS:.2f}).")
    add(f"- **The league's chase rate rose in {after} on every ruler.** By {step['recorded']:.2f} "
        f"points on the recorded zone, {step['called_box']:.2f} on the called box, "
        f"{step['two_dimensional']:.2f} on the two-dimensional model of the call, and "
        f"{step['stance_box_2025']:.2f} with every {after} pitch measured against the hitter's own "
        f"{before} box.")
    add(f"- **{box_on_after:.1f} to {box_on_before:.1f} of the {total:.2f}-point rise is the box.** "
        f"{box_on_before:.2f} when the {after} box is put on {before}'s pitches, {box_on_after:.2f} "
        f"when the {before} box is put on {after}'s. The earlier \"2.1 of 2.6\" had the right box "
        "part on 2025's pitches and the wrong total.")
    if summary is not None:
        summary = summary.assign(season=summary["season"].astype(str))
        moves = summary[summary["section"] == "how far hitters move"]
        move_sd = (moves[moves["measure"] == "SD of the move, xChase+ points"]
                   .set_index("season")["called_minus_recorded"])
        largest = moves[moves["measure"] == "largest move"]["called_minus_recorded"].max()
        overall = summary[
            (summary["season"] == "all")
            & summary["section"].isin([name.replace("_", " ") for name in COMPARISONS])
        ].set_index("section")
        shown = [name for name in COMPARISONS
                 if overall.loc[name.replace("_", " "), "low"] > 0
                 or overall.loc[name.replace("_", " "), "high"] < 0]
        claim(not shown, "none of the five comparisons shows a gain or a loss")
        claim(verdict == "KEEP BESIDE", "the verdict is KEEP BESIDE")
        add(f"- **Priced under the called box, hitters move and the number is no better.** The move "
            f"has an SD of {spread([move_sd[str(season)] for season in stance_seasons], 1)} xChase+ "
            f"points in {stance_seasons[0]}-{stance_seasons[-1]} (largest {largest:.1f}) and "
            f"{move_sd[str(after)]:.1f} in {after}. None of the five comparisons shows a gain or a "
            "loss: not how well it repeats, not what it adds to chase rate, not how it tracks offense.")
    add(f"- **Verdict: {verdict}** ({scope}). " + (
        "Hitters were not priced under it." if summary is None else
        "The recorded zone stays the definition of a chase. The called box is kept as league "
        "tables and one per-hitter comparison table, and nothing else reads it."))
    add("")

    # ---- the box

    add("## The called box")
    add("")
    add("For each season, the rectangle that agrees with the most calls on that season's called "
        "takes. It starts as Statcast's flag (0.83 ft either side of the middle of the plate, a "
        f"ball radius, {12 * BALL_RADIUS:.2f} in, above the recorded top and below the recorded "
        "bottom). Each edge is then placed on every take along its whole length, where a called "
        "strike inside it and a ball outside it are right most often. That is the place where a "
        "take along that edge is a called strike half the time. An edge leaves the flag's only if "
        "the calls it gains outnumber the calls it loses by 2 standard errors. The top and bottom "
        "may also move with the recorded zone height. A pitch no edge moved across keeps "
        "Statcast's flag.")
    add("")
    lines.extend(markdown_table(
        ["", *[str(season) for season in seasons]],
        [
            ["top, in above the recorded top (flag 1.45)", *by_season(12 * edges["top_offset"])],
            ["top, slope on recorded zone height", *by_season(edges["top_slope"])],
            ["bottom, in below the recorded bottom (flag 1.45)", *by_season(12 * edges["bottom_offset"])],
            ["away edge, right-handed batters, ft (flag 0.83)", *by_season(edges["away_edge_R"], 3)],
            ["inside edge, right-handed batters, ft", *by_season(edges["inside_edge_R"], 3)],
            ["away edge, left-handed batters, ft", *by_season(edges["away_edge_L"], 3)],
            ["inside edge, left-handed batters, ft", *by_season(edges["inside_edge_L"], 3)],
            ["called zone height at the mean recorded zone, in", *by_season(edges["called_zone_height_in"], 1)],
            ["flag's zone height, in", *by_season(edges["flag_zone_height_in"], 1)],
            ["pitches moved into the zone, % of recorded out-of-zone pitches",
             *by_season(moved_share["out to in"])],
            ["pitches moved out of the zone, % of recorded out-of-zone pitches",
             *by_season(moved_share["in to out"])],
        ],
    ))
    add("")

    side_columns = ["away_edge_R", "inside_edge_R", "away_edge_L", "inside_edge_L"]
    unmoved_sides = int((new[side_columns] == HALF_PLATE_PLUS_BALL).sum())
    bottoms = 12 * edges["bottom_offset"]
    claim((12 * edges.loc[stance_seasons, "top_offset"] < 12 * BALL_RADIUS - 0.5).all(),
          "before 2026 the called top is at least half an inch under the flag's")
    claim((bottoms - 12 * BALL_RADIUS).abs().max() < 0.1, "the called bottom is the flag's")
    claim((edges["top_slope"] < 0).all(), "the top slope is negative every season")

    add(f"- **The top.** In {stance_seasons[0]}-{stance_seasons[-1]} the called top is "
        f"{spread(12 * edges.loc[stance_seasons, 'top_offset'])} in above the recorded top, about an "
        f"inch under the flag's. In {after} it is {12 * new['top_offset']:.2f} in above the ABS top, "
        "which is the flag's. The slope is negative every season "
        f"({spread(edges['top_slope'])}): a hitter with a taller recorded zone is not called all of "
        "it.")
    add(f"- **The bottom** is the flag's in every season (within "
        f"{(bottoms - 12 * BALL_RADIUS).abs().max():.2f} in).")
    add(f"- **The sides.** Umpires gave right-handed batters "
        f"{spread(12 * (edges.loc[stance_seasons, 'away_edge_R'] - HALF_PLATE_PLUS_BALL), 1)} in off "
        f"the outside edge in {stance_seasons[0]}-{stance_seasons[-1]}, less each season. In {after} "
        f"it is {12 * (new['away_edge_R'] - HALF_PLATE_PLUS_BALL):.1f} in, and {unmoved_sides} of the "
        "four side edges sit on the flag's.")
    odd_even = max(
        12 * (edges[f"{column}_odd_games"] - edges[f"{column}_even_games"]).abs().max()
        for column in ["top_offset", "bottom_offset"] + side_columns
    )
    add(f"- **Stability.** Fitted on the odd-numbered games and on the even-numbered ones, no "
        f"edge differs by more than {odd_even:.1f} in. The largest gaps are edges that cleared the "
        "2 standard errors in one half and stayed on the flag's in the other.")
    add("")

    # ---- does it describe the calls

    add("## Does it describe the calls?")
    add("")
    add("A box fitted to the calls will agree with the calls it was fitted to. So it is fitted on "
        "the odd-numbered games and scored on the even ones, and the other way round. Agreement "
        "is the share of called takes on which \"in the zone\" matches \"called strike\".")
    add("")
    lines.extend(markdown_table(
        ["agreement with the call on held-out games, % of takes", *[str(season) for season in seasons]],
        [
            ["Statcast's flag", *by_season(edges["held_out_agreement_recorded"])],
            ["the called box", *by_season(edges["held_out_agreement_called_box"])],
            ["the called box without the height slope", *by_season(edges["held_out_agreement_box_no_height_slope"])],
            ["the design's first box (edges fitted on the middle of each side)", *by_season(edges["held_out_agreement_middle_band_box"])],
            ["a two-dimensional model of the call (the ceiling)", *by_season(edges["held_out_agreement_two_dimensional"])],
            ["calls the box gains over the flag", *[f"{int(edges.loc[season, 'held_out_calls_gained']):+,}" for season in seasons]],
            ["... 95% interval", *[f"{edges.loc[season, 'held_out_calls_gained_low']:+,.0f} to {edges.loc[season, 'held_out_calls_gained_high']:+,.0f}" for season in seasons]],
        ],
    ))
    add("")
    middle_sides = edges["flipped_take_tests_failed_middle_band_box"]
    claim((middle_sides > 0).all(), "the middle-band box fails a flipped-take test in every season")
    claim(edges.loc[after, "agreement_test_middle_band_box"] == "fail",
          "the middle-band box fails the agreement test in 2026")
    claim((ceiling > 0).all(), "the two-dimensional model is above the box every season")
    claim(edges.loc[after, "held_out_agreement_middle_band_box"] < edges.loc[after, "held_out_agreement_recorded"],
          "the middle-band box is below the flag in 2026")
    add(f"The two-dimensional model (location, batter hand and recorded zone, any shape) is "
        f"another {spread(ceiling)} points above the box: what a rectangle gives up at the corners. "
        f"The design's first box fails the second test below on {int(middle_sides.min())} to "
        f"{int(middle_sides.max())} sides in every season, and in {after} it also gets "
        f"{-int(edges.loc[after, 'held_out_calls_gained_middle_band_box']):,} more takes wrong than "
        "the flag. Its edges were fitted on the middle of each side and then run the whole length "
        "of it.")
    add("")
    add("The second test is on the takes the box moves across the flag. A take moved into the zone "
        "should be a called strike at least half the time, and a take moved out at most half the "
        "time. A side fails only when its whole 95% interval is on the wrong side of 50%; a side "
        f"with under {cz.CALLED_ZONE_MINIMUM_FLIPPED_TAKES} such takes is not tested.")
    add("")

    sides = flips[flips["split"] == "side"]
    body = []
    for direction in ["out to in", "in to out"]:
        for side in cz.FLIP_SIDES:
            part = sides[(sides["direction"] == direction) & (sides["group"] == side)].set_index("game_year")
            if part["held_out_takes"].fillna(0).sum() == 0:
                continue
            cells = []
            for season in seasons:
                if season not in part.index or not part.loc[season, "held_out_takes"] > 0:
                    cells.append("")
                    continue
                row = part.loc[season]
                mark = {"pass": "", "too few": " (too few)", "within noise": " (within noise)",
                        "fail": " (FAILS)"}[row["test"]]
                cells.append(f"{row['held_out_called_strike_rate']:.0f}% of {int(row['held_out_takes']):,}{mark}")
            body.append([f"moved {direction}, {side}", *cells])
    lines.extend(markdown_table(
        ["called strikes among held-out takes the box moves", *[str(season) for season in seasons]], body
    ))
    add("")
    failed = sides[sides["test"] == "fail"]
    noisy = sides[sides["test"] == "within noise"]
    if passes:
        add("No side fails in any season." + ("" if not len(noisy) else
            " On the wrong side of 50%, but within noise: " + "; ".join(
                f"{int(row.game_year)} moved {row.direction}, {row.group} "
                f"({row.held_out_called_strike_rate:.1f}% of {int(row.held_out_takes):,})"
                for row in noisy.itertuples()) + "."))
    else:
        add(f"{len(failed)} side tests fail: " + "; ".join(
            f"{int(row.game_year)} moved {row.direction}, {row.group}" for row in failed.itertuples()) + ".")
    add("")

    two = flips[(flips["split"] == "count_group") & (flips["direction"] == "out to in")]
    two_strikes = two[two["group"] == "two"].set_index("game_year")
    under_half = int((two_strikes["held_out_rate_high"] < 50).sum())
    claim((two_strikes["held_out_called_strike_rate"] < 50).all(),
          "with two strikes the takes moved into the zone are strikes under half the time in every season")
    add("**By count.** The box is pooled over counts, and the zone that is called is not: it is "
        "smaller with two strikes. Called strikes among the held-out takes the box moves into the "
        "zone:")
    add("")
    labels = {"first": "first pitch", "ahead": "hitter ahead", "even": "even", "two": "two strikes"}
    lines.extend(markdown_table(
        ["moved out to in", *[str(season) for season in seasons]],
        [[labels[group], *[
            (f"{two[(two['group'] == group) & (two['game_year'] == season)]['held_out_called_strike_rate'].iloc[0]:.0f}%"
             if len(two[(two["group"] == group) & (two["game_year"] == season)]) else "")
            for season in seasons]] for group in COUNT_GROUPS],
    ))
    add("")
    add(f"With two strikes they are strikes {spread(two_strikes['held_out_called_strike_rate'], 0)}% "
        f"of the time, under half in every season and clearly so in {under_half} of {len(seasons)}. "
        "Under the called box a two-strike swing at one of these pitches stops being a chase, "
        "though the pitch is more often a ball. The cards lead with the two-strike plan, so "
        "nothing built on this box should reach a card without a zone that knows the count.")
    add("")

    # ---- the league on each ruler

    add("## The league on each ruler")
    add("")
    order = [
        ("recorded", "recorded zone (the definition)"),
        ("called_box", "called box"),
        ("called_box_no_height_slope", "called box without the height slope"),
        ("middle_band_box", "the design's first box"),
        ("two_dimensional", "two-dimensional model of the call, out of fold"),
        ("stance_box_2025", f"recorded, {after} against each hitter's {before} box"),
    ]
    lines.extend(markdown_table(
        ["chase rate, %", *[str(season) for season in seasons], f"{before} to {after}"],
        [[label, *by_season(chase.loc[zone]), f"{step[zone]:+.2f}"] for zone, label in order],
    ))
    add("")
    lines.extend(markdown_table(
        [f"far-off chase rate (more than {FAR_OFF_FT} ft out), %", *[str(season) for season in seasons],
         f"{before} to {after}"],
        [[label, *by_season(far.loc[zone]), f"{far_step[zone]:+.2f}"] for zone, label in order
         if not far.loc[zone].isna().all()],
    ))
    add("")
    previous = seasons[seasons.index(before) - 1]
    called_before_step = chase.loc["called_box", before] - chase.loc["called_box", previous]
    recorded_before_step = chase.loc["recorded", before] - chase.loc["recorded", previous]
    estimators = ["called_box", "called_box_no_height_slope", "middle_band_box", "two_dimensional"]
    claim(called_before_step > 0 > recorded_before_step,
          "the called box turns the 2024-2025 fall into a rise")
    claim(abs(chase.loc["called_box", after] - chase.loc["recorded", after]) < 0.2,
          "the called box leaves the 2026 chase rate about where the flag has it")
    claim(chase.loc["middle_band_box", after] < chase.loc["called_box", after] - 0.5,
          "the middle-band box pulls 2026 down")
    add(f"- On the called box the {after} step is {step['called_box']:.2f} points, not "
        f"{step['recorded']:.2f}. It gets there by raising {before} "
        f"({chase.loc['recorded', before]:.2f} to {chase.loc['called_box', before]:.2f}: umpires "
        f"called a lower top than the flag's that season) and leaving {after} where the flag has it "
        f"({chase.loc['called_box', after]:.2f} against {chase.loc['recorded', after]:.2f}).")
    add(f"- The called box is not a fixed ruler. It follows the umpires, so its {previous}-{before} "
        f"change is {called_before_step:+.2f} where the recorded zone's is {recorded_before_step:+.2f}, "
        "with no change in what hitters swung at.")
    add(f"- How the edges are fitted decides which season moves. Across the four readings of the "
        f"calls the {after} step runs from {min(step[z] for z in estimators):.2f} to "
        f"{max(step[z] for z in estimators):.2f}. The design's first box got its "
        f"{step['middle_band_box']:.2f} by pulling {after} down a point "
        f"({chase.loc['middle_band_box', after]:.2f}); the box that passes its tests does not.")
    add(f"- Only the last row holds the ruler still: {after}'s pitches against each hitter's own "
        f"{before} box. On it the rise is {step['stance_box_2025']:.2f} points. That ruler cannot "
        f"be carried forward: a hitter who arrives after {before} has no stance box.")
    far_gap = far.loc["recorded"] - far.loc["called_box"]
    claim((far_gap > 1.5).all(), "the far-off rate is lower on the called box in every season")
    add(f"- The far-off rate sits {spread(far_gap, 1)} points lower on the called box in every "
        f"season, {after} included, where the two boxes are nearly the same. That is where the "
        "distance starts, not the zone. Step 02 measures up from the recorded top and down from "
        "the recorded bottom with no ball radius, so a pitch just over the flag's top is already "
        f"{12 * BALL_RADIUS:.2f} in out. The called box measures from the edge a pitch has to cross. "
        "Read the far-off rows along a row, not down a column.")
    add("")

    # ---- the 2026 rise

    add(f"## How much of the {after} rise is the box")
    add("")
    add(f"The league's chase rate went from {rate['recorded_before']:.2f}% to "
        f"{rate['recorded_after']:.2f}%, a rise of {total:.2f} points. How much of that is the box "
        "depends on whose pitches the box is moved on.")
    add("")
    lines.extend(markdown_table(
        ["pitches", "box", "chase rate, %", "the box's part of the rise", "what is left"],
        [
            [str(before), "recorded (stance)", f"{rate['recorded_before']:.2f}", "", ""],
            [str(before), f"each hitter's own {after} ABS box", f"{rate['abs_before']:.2f}",
             f"{box_on_before:.2f}", f"{total - box_on_before:.2f}"],
            [str(before), "recorded box moved by the league's mean shift", f"{rate['shift_before']:.2f}",
             f"{shift_on_before:.2f}", f"{total - shift_on_before:.2f}"],
            [str(after), "recorded (ABS)", f"{rate['recorded_after']:.2f}", "", ""],
            [str(after), f"each hitter's own {before} box", f"{rate['stance_after']:.2f}",
             f"{box_on_after:.2f}", f"{total - box_on_after:.2f}"],
            [str(after), "recorded box moved by the league's mean shift", f"{rate['shift_after']:.2f}",
             f"{shift_on_after:.2f}", f"{total - shift_on_after:.2f}"],
        ],
    ))
    add("")
    top_drop = edges.loc[before, "mean_recorded_top_in"] - new["mean_recorded_top_in"]
    bottom_rise = new["mean_recorded_bottom_in"] - edges.loc[before, "mean_recorded_bottom_in"]
    claim(top_drop > 4 * abs(bottom_rise), "the recorded zone shrank at the top")
    add(f"Both directions are right, and they answer different questions. The two boxes differ by "
        f"a strip of pitches, most of it at the top: the recorded top came down {top_drop:.1f} "
        f"inches and the bottom moved {abs(bottom_rise):.1f}. Put the {after} box on {before}'s pitches and "
        f"{int(strip_before['pitches_changed']):,} pitches change sides, swung at "
        f"{strip_before['swing_rate_of_pitches_changed']:.1f}% of the time. Put the {before} box on "
        f"{after}'s pitches and {int(strip_after['pitches_changed']):,} change sides, swung at "
        f"{strip_after['swing_rate_of_pitches_changed']:.1f}%. Hitters swung less at that strip once "
        f"it was outside the box, and that change in behaviour lands in the box's part on "
        f"{before}'s pitches and in what is left on {after}'s. So the box is "
        f"{box_on_after:.1f} to {box_on_before:.1f} of the {total:.2f} points, and what hitters and "
        f"pitchers did differently is {total - box_on_before:.1f} to {total - box_on_after:.1f}.")
    add("")
    add("The three earlier figures, on this project's pitches:")
    add("")
    add(f"- **\"About 2.1 of the 2.6-point rise\"** (README, the step 19 docstring, "
        "`results/xchase/evaluation/2026-10-23/abs_zone_findings.md`). The 2.1 is the box's part "
        f"on {before}'s pitches, and it reproduces: {box_on_before:.2f} here "
        f"({both_rate['abs_before'] - both_rate['recorded_before']:.2f} among the "
        f"{int(in_both.loc[names['recorded_before'], 'hitters'])} hitters who batted in both "
        "seasons). The 2.6 is not this project's rise. It came from the ABS study's own rebuilt "
        f"rates (28.0% to 30.6%, its sample and its zone rule). Here the rise is {total:.2f}, and "
        f"{both_rate['recorded_after'] - both_rate['recorded_before']:.2f} among hitters in both seasons.")
    add(f"- **\"1.6 of 2.26\"** (the design's alternative C). The box's part on {after}'s pitches: "
        f"{box_on_after:.2f} here.")
    add(f"- **\"1.76\"** (one league shift of the recorded box). {shift_on_after:.2f} here on "
        f"{after}'s pitches, {shift_on_before:.2f} on {before}'s.")
    add("")
    claim(abs(12 * new["top_offset"] - 12 * BALL_RADIUS) < 0.2, "in 2026 the called top is the flag's")
    add("The same three places say umpires kept calling the taller zone. That is half right. "
        f"Measured from the recorded top, the called top is {12 * new['top_offset']:.2f} in up in "
        f"{after} against {spread(12 * edges.loc[stance_seasons, 'top_offset'])} before, which reads "
        "as a taller zone. But a ball radius above the recorded top is the rule's own edge and "
        f"Statcast's flag. In {after} the calls sit on it; before {after} they sat under it. So the "
        f"zone as called did shrink, by {edges.loc[before, 'called_zone_height_in'] - new['called_zone_height_in']:.1f} "
        f"inches where the recorded one shrank by {recorded_shrink:.2f}.")
    add("")
    add(f"The far-off chase rate rose {far_total:.2f} points ({far_rate['recorded_before']:.2f}% to "
        f"{far_rate['recorded_after']:.2f}%), of which the box is {far_on_after:.1f} to "
        f"{far_on_before:.1f}. One thing is not part of the story: before {after} the recorded box "
        "was set pitch by pitch and scattered round each hitter's own. Holding every hitter's "
        f"{before} box at its median moves the {before} chase rate by {scatter:+.2f}.")
    add("")

    # ---- hitters

    add("## Hitters under the called box")
    add("")
    if summary is None:
        add("Not priced. The called box fails its own definition, so no hitter is measured against "
            "it:")
        add("")
        for reason in reasons[1:]:
            add(f"- {reason}")
        add("")
    else:
        def moved(measure, column="called_minus_recorded", digits=1):
            part = moves[moves["measure"] == measure].set_index("season")[column]
            return [f"{part[str(season)]:.{digits}f}" for season in seasons]

        add("The box passes both tests in every season, so every season was priced under it with "
            "`college_method.price()` (the importable copy of step 04, which reproduces the "
            "committed leaderboard) and each of the headline's qualified hitters compared with his "
            "headline number. The called number is shrunk among the same hitters, on the called "
            "run's own league scale.")
        add("")
        lines.extend(markdown_table(
            ["", *[str(season) for season in seasons]],
            [
                ["hitters", *moved("SD of the move, xChase+ points", "hitters", 0)],
                ["SD of the move, xChase+ points", *moved("SD of the move, xChase+ points")],
                ["largest move", *moved("largest move")],
                ["hitters moving 5 or more points", *moved("hitters moving 5 or more points", digits=0)],
                ["Spearman r with the headline", *moved("Spearman r with the headline", "called_box", 3)],
                ["largest rank move", *moved("largest rank move", digits=0)],
                ["still qualify at 600 out-of-zone pitches",
                 *moved("hitters who qualify at the 600 floor under the called box", digits=0)],
            ],
        ))
        add("")
        add("Is it a better measure or only a different one? Called box minus recorded zone, the "
            f"same hitters both ways, 95% intervals from {BOOTSTRAP_RESAMPLES:,} resamples of hitters:")
        add("")
        titles = {
            "repeatability": "year-to-year r (unshrunk, five pairs)",
            "what_it_adds": "year-to-year r of the part chase rate does not explain",
            "across_definitions": "season 1 predicting season 2 on the recorded zone",
            "offense_same_season": "r with xwOBA, same season",
            "offense_next_season": "r with next season's xwOBA",
        }
        body = []
        for name in COMPARISONS:
            row = summary[(summary["section"] == name.replace("_", " ")) & (summary["season"] == "all")].iloc[0]
            reading = ("a gain is shown" if row["low"] > 0 else
                       "a loss is shown" if row["high"] < 0 else "nothing shown")
            body.append([titles[name], f"{row['recorded']:.3f}", f"{row['called_box']:.3f}",
                         signed(row["called_minus_recorded"]),
                         f"{signed(row['low'])} to {signed(row['high'])}",
                         reading])
        lines.extend(markdown_table(
            ["", "recorded zone", "called box", "difference", "95% interval", "reading"], body
        ))
        add("")
        repeat = overall.loc["repeatability"]
        adds = overall.loc["what it adds"]
        across = overall.loc["across definitions"]
        claim(repeat["called_minus_recorded"] > 0 and repeat["low"] <= 0,
              "repeatability is higher under the called box but the interval reaches zero")
        claim(adds["low"] < 0 < adds["high"] and across["low"] < 0 < across["high"],
              "the two comparisons that would back a repeatability gain show nothing")
        add(f"Repeatability comes closest: {signed(repeat['called_minus_recorded'])}, with an "
            f"interval that reaches zero ({signed(repeat['low'])} to {signed(repeat['high'])}). The "
            "rule counts a gain there only with a gain in the two rows under it, and neither shows "
            f"one ({signed(adds['called_minus_recorded'])} and {signed(across['called_minus_recorded'])}). "
            "A zone that leans further on chase rate repeats better without measuring anything "
            "better.")
        add("")
        own = summary[summary["section"] == "offense same season, each zone's own exclusion"]
        add("The offense rows leave out plate appearances that end on a ball in play that is a "
            "chase under either zone, so both sides are scored on the same plate appearances. With "
            f"each zone's own exclusion the recorded side is step 09's ({own['recorded'].mean():.3f} "
            f"on average) and the called box's is {own['called_box'].mean():.3f}.")
        add("")
        add(f"**{verdict}** ({scope}), by the rule:")
        add("")
        for reason in reasons:
            add(f"- {reason}")
        add("")
        invariants = summary[summary["section"] == "invariant"]
        add(f"The pricing under the box holds its invariants ({int((invariants['note'] == 'holds').sum())} "
            f"of {len(invariants)}: runs saved sum to zero in every season, the league averages 100, "
            "a take costs nothing, out of the zone means distance above zero, no called-strike "
            "curve rises)." if (invariants["note"] == "holds").all() else
            "An invariant of the pricing under the box FAILS: "
            + "; ".join(invariants.loc[invariants["note"] != "holds", "measure"]) + ".")
        add("")
        border = summary[summary["section"] == "borderline takes"]
        share = border[border["measure"].str.startswith("share of chase cost")].set_index("season")
        body = []
        for side in ["above", "below", "away", "inside"]:
            part = border[border["measure"].str.endswith(f", {side}")].set_index("season")
            for zone, label in [("recorded", "recorded zone"), ("called_box", "called box")]:
                body.append([f"{label}: {side}", *[
                    (f"{part.loc[str(season), zone]:.0f}" if str(season) in part.index
                     and part.loc[str(season), zone] == part.loc[str(season), zone] else "")
                    for season in seasons]])
        body.append(["share of chase cost in the borderline bucket, recorded zone",
                     *[f"{share.loc[str(season), 'recorded']:.0f}" for season in seasons]])
        body.append(["share of chase cost in the borderline bucket, called box",
                     *[f"{share.loc[str(season), 'called_box']:.0f}" for season in seasons]])
        add("What \"borderline\" (within 0.15 ft of the zone) means on each side, as the "
            "called-strike rate of the takes there, %:")
        add("")
        lines.extend(markdown_table(["", *[str(season) for season in seasons]], body))
        add("")

        def border_rate(side, zone):
            part = border[border["measure"].str.endswith(f", {side}")].set_index("season")[zone]
            return [part[str(season)] for season in seasons]

        away_recorded, away_called = border_rate("away", "recorded"), border_rate("away", "called_box")
        claim(max(away_recorded) - min(away_recorded) > 2 * (max(away_called) - min(away_called)),
              "a borderline take away means a steadier thing on the called box")
        add(f"On the recorded zone a borderline take off the outside edge was a called strike "
            f"{away_recorded[0]:.0f}% of the time in {first} and {away_recorded[-1]:.0f}% in {last}. On "
            f"the called box it is {min(away_called):.0f} to {max(away_called):.0f}% throughout. That "
            "is what the box is good for: the same words mean the same pitch from season to season.")
        add("")
        claim(share["called_box"].min() > 1.5 * share["recorded"].max(),
              "the borderline bucket holds a larger share of chase cost on the called box")
        add(f"Two cautions on the per-hitter table. The borderline bucket holds "
            f"{spread(share['called_box'], 0)}% of chase cost on the called box against "
            f"{spread(share['recorded'], 0)}% on the recorded zone, and that is the distance again: "
            "measured from the edge a pitch has to cross, more chases are within 0.15 ft. And the "
            "move is partly "
            f"that too. In {after} the box moves {moved_share['out to in'][after] + moved_share['in to out'][after]:.1f}% "
            f"of out-of-zone pitches across the flag and hitters still move by an SD of "
            f"{move_sd[str(after)]:.1f} points. How much of each season's move is the zone and how "
            "much is where the distance starts was not separated.")
        add("")

    # ---- the rule

    add("## The rule, and when it was set")
    add("")
    add("The tests of the box and the rule for the verdict are in the two scripts' docstrings. "
        f"They were written on 2026-12-05 with the {first}-{last} data already in hand, after the "
        "design had fitted and priced a first box (the middle-band one) and a review had shown it "
        "fails its own definition. So the rule is not blind to these seasons. What it fixes is the "
        "reading of the numbers above: it was committed before the refitted box was scored on "
        "held-out games and before any hitter was priced under it. One change was made after "
        "that first commit and before any real season was scored: the flipped-take test first "
        "compared a point estimate with 50%, which failed a correctly fitted box on the synthetic "
        "season of the unit tests (53.9% of 102 takes just inside an edge that sits on 50%), and "
        "it now fails a side only when the whole 95% interval is on the wrong side. A second "
        "change was made before any hitter's result under the box was seen. The first pricing "
        "run stopped at its own check, because its year-to-year r was on shrunk values and steps "
        "06 and 09 report unshrunk ones. The three year-to-year comparisons were moved to "
        "unshrunk values to match, and the recorded side now reproduces those steps.")
    add("")
    add("The verdict's comparisons are 95% intervals from a bootstrap over hitters. A gain in "
        "year-to-year repeatability counts only with a gain in the part chase rate does not "
        "explain and in predicting the recorded zone's own next season, because xChase+ is mostly "
        "chase rate and a zone that leans further on chase rate repeats better without measuring "
        "anything better. ADOPT also needs step 20 to have scored the frozen 2026 predictions on "
        "2027 under the recorded zone, which cannot be true yet.")
    add("")

    # ---- not done

    add("## What this does not do")
    add("")
    add("- It does not change the definition of a chase, any leaderboard, any card, or the frozen "
        "2026 predictions, which were made and will be scored on the recorded zone.")
    add("- Steps 14 and 16 were not run under the called box (no `--zone` option was added to "
        "them), so there is no take-advice or leak-fix payoff on it.")
    add("- The cards' leaks were not rebuilt under the called box. The design measured that on "
        "its first box only (about one first leak in five changed).")
    add("- Chase+ (actual outcomes) was not priced under the called box, only xChase+.")
    add("- Whether Statcast's 2026 `description` is the call after a challenge was not checked. If "
        f"it is, part of the {after} agreement between the calls and the flag is the ABS box by rule.")
    add("- The called box needs a season of calls. At a college season's size (about 9,000 takes) "
        "the design put its edges within about 0.3 in; the height slope cannot be fitted there.")
    add("")
    add("## Files")
    add("")
    add("- `called_zone_edges.csv`: the box, the takes each edge was placed on, agreement in "
        "sample and on held-out games, the odd-game and even-game edges, whether the season passes.")
    add("- `zone_flips_by_season.csv`: the pitches the box moves across the flag, by side of the "
        "zone and by count group.")
    add("- `league_trend_by_zone.csv`: the league's rates on every ruler, every season.")
    add("- `chase_rate_rise_2026.csv`: the rise taken apart, for every hitter and for hitters in "
        "both seasons.")
    if summary is not None:
        add("- `zone_definition_comparison.csv`: one row per headline hitter-season, his xChase+ "
            "on the recorded zone and on the called box.")
        add("- `zone_definition_summary.csv`: how far hitters move, the five comparisons with "
            "their intervals, the invariants, the verdict.")
    add("")

    OUTPUT_MD.write_text("\n".join(lines), encoding="utf-8")


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="The recorded zone against the zone that was called."
    )
    parser.add_argument(
        "--check-recorded", action="store_true",
        help="in stage 2, also price the recorded zone through the same code and stop "
             "unless it reproduces the committed leaderboard (about 6 more minutes)",
    )
    args = parser.parse_args()

    started = time.time()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    scripts = Path(__file__).resolve().parent
    fingerprint = fingerprint_of([Path(__file__).resolve(), scripts / "called_zone.py", PITCH_FILE])

    print("Loading pitches...")
    pitches = pd.read_parquet(PITCH_FILE, columns=PITCH_COLUMNS)
    pitches = pitches[pitches["is_analyzable"] == 1].reset_index(drop=True)
    pitches["game_year"] = pitches["game_year"].astype(int)
    seasons = sorted(pitches["game_year"].unique())
    season_of = pitches["game_year"].to_numpy()
    takes = cz.called_takes(pitches).to_numpy()
    strike = called_strike(pitches)
    recorded_out = pitches["is_outside_zone"].to_numpy() == 1
    print(f"  {len(pitches):,} analyzable pitches, {takes.sum():,} called takes, "
          f"{seasons[0]}-{seasons[-1]}")

    # --------------------------------------------------
    # THE BOXES
    # --------------------------------------------------

    print("Fitting the called box...")
    box = cz.fit_called_box(pitches, check=False)
    labels = cz.apply_called_box(pitches, box)

    box_flat = cz.fit_called_box(pitches, height_slope=False, check=False)
    labels_flat = cz.apply_called_box(pitches, box_flat)

    middle_box = fit_middle_band_box(pitches)
    labels_middle = cz.apply_called_box(pitches, middle_box)

    print("Scoring it on games it did not see...")
    held_out, fold_boxes = cz.held_out_labels(pitches)
    season_tests, side_tests = cz.check_called_box(pitches, labels=held_out)
    failures = cz.failures(season_tests, side_tests)

    held_out_flat, _ = cz.held_out_labels(pitches, height_slope=False)
    flat_tests, flat_sides = cz.check_called_box(pitches, height_slope=False, labels=held_out_flat)

    held_out_middle = middle_band_held_out(pitches)
    middle_tests, middle_sides = cz.check_called_box(pitches, labels=held_out_middle)

    print("Fitting the two-dimensional ceiling out of fold...")
    contour_chance = contour_out_of_fold(pitches)
    contour_out = (contour_chance < 0.5).to_numpy()

    # --------------------------------------------------
    # called_zone_edges.csv
    # --------------------------------------------------

    edges = box.merge(season_tests, on="game_year")

    def held_out_agreement(tests, name):
        return tests.set_index("game_year")["held_out_agreement_called_box"].rename(name)

    edges = edges.join(held_out_agreement(flat_tests, "held_out_agreement_box_no_height_slope"), on="game_year")
    edges = edges.join(held_out_agreement(middle_tests, "held_out_agreement_middle_band_box"), on="game_year")
    edges["held_out_agreement_two_dimensional"] = [
        100 * ((~contour_out[(season_of == season) & takes]) == strike[(season_of == season) & takes]).mean()
        for season in edges["game_year"]
    ]

    for parity, name in [(1, "odd_games"), (0, "even_games")]:
        fold = fold_boxes[parity].set_index("game_year")[
            [c for c in cz.BOX_COLUMNS if c != "mean_zone_height"]
        ].add_suffix(f"_{name}")
        edges = edges.join(fold, on="game_year")

    middle = middle_tests.set_index("game_year")
    edges["held_out_calls_gained_middle_band_box"] = edges["game_year"].map(middle["held_out_calls_gained"])
    edges["agreement_test_middle_band_box"] = edges["game_year"].map(middle["agreement_test"])
    middle_fails = middle_sides[middle_sides["test"] == "fail"].groupby("game_year").size()
    edges["flipped_take_tests_failed_middle_band_box"] = (
        edges["game_year"].map(middle_fails).fillna(0).astype(int)
    )

    # The zone's height at the season's mean recorded zone, in inches.
    edges["called_zone_height_in"] = 12 * (
        edges["mean_zone_height"] + edges["top_offset"] + edges["bottom_offset"]
    )
    edges["flag_zone_height_in"] = 12 * (edges["mean_zone_height"] + 2 * BALL_RADIUS)
    edges["recorded_zone_height_in"] = 12 * edges["mean_zone_height"]
    for column, name in [("sz_top", "mean_recorded_top_in"), ("sz_bot", "mean_recorded_bottom_in")]:
        edges[name] = edges["game_year"].map(12 * pitches.groupby("game_year")[column].mean())

    side_fails = side_tests[side_tests["test"] == "fail"].groupby("game_year").size()
    edges["flipped_take_tests_failed"] = edges["game_year"].map(side_fails).fillna(0).astype(int)
    edges["passes"] = np.where(
        (edges["agreement_test"] == "pass") & (edges["flipped_take_tests_failed"] == 0), "yes", "no"
    )
    edges["zone_fingerprint"] = fingerprint
    edges.to_csv(OUTPUT_EDGES, index=False, encoding="utf-8")

    # --------------------------------------------------
    # zone_flips_by_season.csv
    # --------------------------------------------------

    called_out = labels["is_outside_called_zone"].to_numpy() == 1
    flipped = recorded_out != called_out
    swing = pitches["is_swing"].to_numpy() == 1

    flips = pd.DataFrame({
        "game_year": season_of[flipped],
        "direction": np.where(recorded_out[flipped], "out to in", "in to out"),
        "side": np.where(
            recorded_out[flipped],
            cz.recorded_miss_side(pitches[flipped]).to_numpy(),
            labels.loc[flipped, "called_miss_direction"].to_numpy(),
        ),
        "count_group": count_group(pitches.loc[flipped, "balls"], pitches.loc[flipped, "strikes"]),
        "is_swing": swing[flipped],
    })
    flips["all"] = "all"

    held_out_flips = cz.flipped_takes(pitches, held_out)
    held_out_flips["count_group"] = count_group(held_out_flips["balls"], held_out_flips["strikes"])
    held_out_flips["all"] = "all"

    recorded_out_by_season = pd.Series(recorded_out).groupby(season_of).sum()
    flip_rows = []

    for split in ["all", "side", "count_group"]:

        counted = (flips.groupby(["game_year", "direction", split])
                   .agg(pitches=("is_swing", "size"), swing_rate=("is_swing", "mean"))
                   .reset_index())
        counted["swing_rate"] *= 100
        tested = cz.flip_test_rows(held_out_flips, split)
        merged = counted.merge(tested, on=["game_year", "direction", split], how="outer")
        merged = merged.rename(columns={split: "group"})
        merged.insert(2, "split", split)
        flip_rows.append(merged)

    flip_table = pd.concat(flip_rows, ignore_index=True)
    flip_table["pitches"] = flip_table["pitches"].fillna(0).astype(int)
    flip_table["share_of_recorded_out_of_zone"] = (
        100 * flip_table["pitches"] / flip_table["game_year"].map(recorded_out_by_season)
    )
    # Only the sides are part of the box's test; the other splits are read, not gated.
    flip_table.loc[flip_table["split"] != "side", "test"] = np.where(
        flip_table.loc[flip_table["split"] != "side", "test"] == "too few", "too few", "reported"
    )
    order = {"all": 0, "side": 1, "count_group": 2}
    flip_table = (flip_table.assign(_order=flip_table["split"].map(order))
                  .sort_values(["game_year", "direction", "_order", "group"])
                  .drop(columns="_order"))
    flip_table = flip_table[[
        "game_year", "direction", "split", "group", "pitches",
        "share_of_recorded_out_of_zone", "swing_rate", "held_out_takes",
        "held_out_called_strike_rate", "held_out_rate_low", "held_out_rate_high", "test",
    ]]
    flip_table["zone_fingerprint"] = fingerprint
    flip_table.to_csv(OUTPUT_FLIPS, index=False, encoding="utf-8")

    # --------------------------------------------------
    # THE 2025 STANCE BOX AND THE 2026 RISE
    # --------------------------------------------------

    stance, abs_box, both, lines = hitter_boxes(pitches)
    is_abs = season_of == ABS_FIRST_SEASON
    is_stance = season_of == LAST_STANCE_SEASON
    batter = pitches["batter"]
    top = pitches["sz_top"].to_numpy()
    bottom = pitches["sz_bot"].to_numpy()
    recorded_distance = pitches["distance_outside_zone"].to_numpy()

    def own_or_line(table, other, edge, direction):
        """A hitter's box in the other season; the league line when he has none."""
        own = batter.map(table[edge]).to_numpy()
        from_line = np.polyval(lines[(edge, direction)], batter.map(other[edge]).to_numpy())
        return np.where(np.isnan(own), from_line, own)

    # 2026 pitches against each hitter's 2025 stance box (alternative C).
    stance_top = np.where(is_abs, own_or_line(stance, abs_box, "sz_top", "stance from abs"), top)
    stance_bottom = np.where(is_abs, own_or_line(stance, abs_box, "sz_bot", "stance from abs"), bottom)
    stance_out, stance_distance = moved_box_flags(pitches, stance_top, stance_bottom)
    stance_out = np.where(is_abs, stance_out, recorded_out)
    stance_distance = np.where(is_abs, stance_distance, recorded_distance)

    in_both = batter.isin(both.index).to_numpy()
    league_shift = {
        edge: pitches.loc[is_stance, edge].mean() - pitches.loc[is_abs, edge].mean()
        for edge in ["sz_top", "sz_bot"]
    }

    def counterfactual(season_mask, new_top, new_bottom, sample):
        here = season_mask & sample
        part = pitches[here]
        is_out, distance = moved_box_flags(part, new_top[here], new_bottom[here])
        changed = is_out != recorded_out[here]
        row = rates(part, is_out, distance)
        row["pitches_changed"] = int(changed.sum())
        row["swing_rate_of_pitches_changed"] = 100 * (part["is_swing"].to_numpy()[changed] == 1).mean()
        return row

    def actual(season_mask, sample):
        here = season_mask & sample
        row = rates(pitches[here], recorded_out[here], recorded_distance[here])
        row["pitches_changed"] = 0
        row["swing_rate_of_pitches_changed"] = np.nan
        return row

    fixed_stance_top = batter.map(stance["sz_top"]).to_numpy()
    fixed_stance_bottom = batter.map(stance["sz_bot"]).to_numpy()
    abs_top = own_or_line(abs_box, stance, "sz_top", "abs from stance")
    abs_bottom = own_or_line(abs_box, stance, "sz_bot", "abs from stance")

    everyone = np.ones(len(pitches), dtype=bool)
    rise_rows = []

    for sample_name, sample in [("every hitter", everyone), ("hitters in both seasons", in_both)]:

        steps = [
            (LAST_STANCE_SEASON, "recorded (a stance box set pitch by pitch)", actual(is_stance, sample)),
            (LAST_STANCE_SEASON, "his own 2025 median box, held fixed",
             counterfactual(is_stance, fixed_stance_top, fixed_stance_bottom, sample)),
            (LAST_STANCE_SEASON, "his 2026 ABS box", counterfactual(is_stance, abs_top, abs_bottom, sample)),
            (LAST_STANCE_SEASON, "recorded box moved by the league's mean shift",
             counterfactual(is_stance, top - league_shift["sz_top"], bottom - league_shift["sz_bot"], sample)),
            (ABS_FIRST_SEASON, "recorded (the ABS box)", actual(is_abs, sample)),
            (ABS_FIRST_SEASON, "his own 2025 median box, held fixed",
             counterfactual(is_abs, stance_top, stance_bottom, sample)),
            (ABS_FIRST_SEASON, "recorded box moved by the league's mean shift",
             counterfactual(is_abs, top + league_shift["sz_top"], bottom + league_shift["sz_bot"], sample)),
        ]

        for season, ruler, row in steps:
            rise_rows.append({
                "sample": sample_name,
                "hitters": int(pitches.loc[(season_of == season) & sample, "batter"].nunique()),
                "pitches_of": season,
                "box": ruler,
                **row,
            })

    rise = pd.DataFrame(rise_rows)
    rise["zone_fingerprint"] = fingerprint
    rise.to_csv(OUTPUT_RISE, index=False, encoding="utf-8")

    # --------------------------------------------------
    # league_trend_by_zone.csv
    # --------------------------------------------------

    plate_appearances = (pitches[["game_year", "game_pk", "at_bat_number"]]
                         .drop_duplicates().groupby("game_year").size())

    rulers = [
        ("recorded", "Statcast's flag and recorded box, the definition of a chase",
         recorded_out, recorded_distance),
        ("called_box", "the called box, fitted each season",
         labels["is_outside_called_zone"].to_numpy() == 1,
         labels["distance_outside_called_zone"].to_numpy()),
        ("called_box_no_height_slope", "the called box without the height slope",
         labels_flat["is_outside_called_zone"].to_numpy() == 1,
         labels_flat["distance_outside_called_zone"].to_numpy()),
        ("middle_band_box", "the design's first box, edges fitted on the middle of each side",
         labels_middle["is_outside_called_zone"].to_numpy() == 1,
         labels_middle["distance_outside_called_zone"].to_numpy()),
        ("two_dimensional", "under 50% in a two-dimensional model of the call, out of fold",
         contour_out, None),
        ("stance_box_2025", "recorded, with 2026 measured against each hitter's 2025 box",
         stance_out, stance_distance),
    ]

    trend_rows = []

    for name, description, is_out, distance in rulers:
        for season in seasons:
            here = season_of == season
            row = rates(pitches[here], np.asarray(is_out)[here],
                        None if distance is None else np.asarray(distance)[here])
            row["out_of_zone_per_plate_appearance"] = row["out_of_zone_pitches"] / plate_appearances[season]
            trend_rows.append({"zone": name, "what": description, "game_year": int(season), **row})

    trend = pd.DataFrame(trend_rows)

    for column in ["chase_rate", "far_off_chase_rate", "zone_swing_rate"]:
        trend[f"{column}_change"] = trend.groupby("zone")[column].diff()

    trend["zone_fingerprint"] = fingerprint
    trend.to_csv(OUTPUT_TREND, index=False, encoding="utf-8")

    # --------------------------------------------------
    # CONSOLE
    # --------------------------------------------------

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 60)

    print("\nThe called box (offsets in inches past the recorded top and bottom; the flag's "
          f"own are {12 * BALL_RADIUS:.2f}):")
    shown = box[["game_year"] + [c for c in cz.BOX_COLUMNS if c != "mean_zone_height"]].copy()
    shown[["top_offset", "bottom_offset"]] *= 12
    print(shown.round(3).to_string(index=False))

    print("\nAgreement with the call on held-out games, % of takes:")
    print(edges[["game_year", "held_out_agreement_recorded", "held_out_agreement_called_box",
                 "held_out_agreement_box_no_height_slope", "held_out_agreement_middle_band_box",
                 "held_out_agreement_two_dimensional", "held_out_calls_gained",
                 "held_out_calls_gained_low", "held_out_calls_gained_high",
                 "agreement_test"]].round(2).to_string(index=False))

    print("\nCalled-strike rate of the takes the box moves, held-out games, by side:")
    print(side_tests.round(1).to_string(index=False))

    print("\nChase rate by ruler:")
    print(trend.pivot(index="zone", columns="game_year", values="chase_rate").round(2).to_string())
    print("\nFar-off chase rate by ruler:")
    print(trend.pivot(index="zone", columns="game_year", values="far_off_chase_rate").round(2).to_string())

    print("\nThe 2025-to-2026 rise:")
    print(rise.drop(columns=["zone_fingerprint"]).round(2).to_string(index=False))

    # --------------------------------------------------
    # STAGE 2, AND THE VERDICT
    # --------------------------------------------------

    pitch_count = len(pitches)
    summary = None

    if failures:
        evidence = {"box_failures": failures}
        for stale in (OUTPUT_COMPARISON, OUTPUT_SUMMARY):
            if stale.exists():
                stale.unlink()
    else:
        print("\nThe called box passes both held-out tests in every season.")
        del pitches, labels, labels_flat, labels_middle, held_out, held_out_flat, held_out_middle
        summary_rows, comparison, evidence = stage_two(box, season_tests, args)

    verdict, scope, reasons = decide(evidence)

    if not failures:
        priced_fingerprint = fingerprint_of([
            Path(__file__).resolve(), scripts / "called_zone.py", scripts / "chase_model.py",
            scripts / "college_method.py", PITCH_FILE, PA_VALUE_FILE, COUNT_VALUE_FILE,
            EVENT_VALUE_FILE,
        ])
        headline_fingerprint = str(
            pd.read_csv(HEADLINE_SCALE_FILE, encoding="utf-8")["run_fingerprint"].iloc[0]
        )
        summary_rows.append({
            "section": "verdict", "season": "all", "measure": verdict,
            "note": f"{scope}: " + "; ".join(reasons),
        })
        summary = pd.DataFrame(summary_rows)
        for table, path in [(comparison, OUTPUT_COMPARISON), (summary, OUTPUT_SUMMARY)]:
            table["zone_fingerprint"] = priced_fingerprint
            table["headline_run_fingerprint"] = headline_fingerprint
            table.to_csv(path, index=False, encoding="utf-8")

        shown = summary[
            ((summary["season"].astype(str) == "all")
             & summary["section"].isin([name.replace("_", " ") for name in COMPARISONS]))
            | summary["measure"].isin(["SD of the move, xChase+ points", "largest move"])
        ]
        print("\nHow far the headline's hitters move, and the five comparisons:")
        print(shown[["section", "season", "measure", "recorded", "called_box",
                     "called_minus_recorded", "low", "high"]].round(4).to_string(index=False))

    print(f"\nVERDICT: {verdict} ({scope}).")
    for reason in reasons:
        print(f"  - {reason}")

    write_markdown(edges, flip_table, trend, rise, summary, verdict, scope, reasons, pitch_count)

    print(f"\nWrote {OUTPUT_DIR.relative_to(PROJECT_DIR)}/ in {time.time() - started:.0f} s.")


if __name__ == "__main__":
    main()
