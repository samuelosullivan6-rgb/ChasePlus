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
  zone_definition.md           the write-up

  Every CSV carries zone_fingerprint: a hash of this script,
  called_zone.py and the pitch file.

Run with:  python scripts/25_compare_zone_definitions.py
About 3 minutes.
"""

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

# Step 20 writes this when the frozen 2026 predictions have been scored.
SCORED_2027_FILE = XCHASE_DIR / "coaching" / "leak_scores_2027.csv"

KEYS = ["game_pk", "at_bat_number", "pitch_number"]

PITCH_COLUMNS = KEYS + [
    "batter", "stand", "game_year", "description", "balls", "strikes",
    "is_analyzable", "is_swing", "is_in_zone", "is_outside_zone",
    "distance_outside_zone", "plate_x_batter", "plate_z", "sz_top", "sz_bot",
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
        return f"{name.replace('_', ' ')} {estimate:+.3f} ({low:+.3f} to {high:+.3f})"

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
# MAIN
# --------------------------------------------------

def main():

    started = time.time()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    fingerprint = fingerprint_of([
        Path(__file__).resolve(),
        Path(__file__).resolve().parent / "called_zone.py",
        PITCH_FILE,
    ])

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
        part = pitches[season_mask & sample]
        is_out, distance = moved_box_flags(part, new_top[season_mask & sample], new_bottom[season_mask & sample])
        return rates(part, is_out, distance)

    def actual(season_mask, sample):
        part = pitches[season_mask & sample]
        return rates(part, recorded_out[season_mask & sample], recorded_distance[season_mask & sample])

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

    evidence = {"box_failures": failures}
    verdict, scope, reasons = decide(evidence) if failures else (None, None, None)

    if failures:
        print(f"\nVERDICT: {verdict} ({scope}).")
        for reason in reasons:
            print(f"  - {reason}")
    else:
        print("\nThe called box passes both held-out tests in every season.")

    print(f"\nWrote {OUTPUT_DIR.relative_to(PROJECT_DIR)}/ in {time.time() - started:.0f} s.")


if __name__ == "__main__":
    main()
