"""
Step 4 of the pipeline: the chase cost leaderboard and Chase+.

Chase rate treats every swing at a ball as the same mistake, but the run
value tables say chases differ a lot in cost (about 0.06 runs on 0-1 versus
about 0.36 on 3-2). This script ranks hitters by what their chases cost.

COST OF ONE CHASE

    chase_cost = value_if_taken - value_if_swung

Both sides come from the count run value table, so the value of the
current count cancels out.
  - value_if_taken weights "ball" and "called strike" by a called-strike
    probability from a per-season logistic model (distance outside the
    zone, with one curve for each side of the zone the pitch missed on,
    + count), fit on this data's takes.
  - value_if_swung: a whiff or foul tip adds a strike, a foul adds a strike
    unless there are already two, and a ball in play gets the league
    average run value of its outcome (single, double, triple, home run or
    out) that season, whatever the base-out state.
Takes cost 0.

COMPARING HITTERS

Raw cost is not fair on its own: deep counts (e.g. 3-1) are expensive
places to chase, and feared hitters see more easy-to-take pitches nowhere
near the zone. So every pitch is priced against the league average cost in
the same season, count and distance bucket. The headline number is runs
SAVED against that baseline, per 600 PA (positive = good).

CHASE+ (league average = 100, like wRC+)

    chase_plus = 100 + 100 * runs_saved_shrunk / league chase cost per 600 PA

The unshrunk chase_plus_raw averages exactly 100 over every hitter-season
weighted by plate appearances. 130 means he saved runs worth 30% of what an
average hitter lost to chasing that season.

Known limitation: one shrinkage factor pulls a hitter's whole total
toward the season's mean, and it does not know chase rate. Sorted by the
number itself that is about right (on xChase+ within noise; on Chase+ its
own bottom 15 come out about 2 runs too low on held-out games). Sorted by
chase rate it is too strong at both ends, most of all for the heaviest
chasers, because the swing choices repeat far better than what the swings
produce and one factor treats them alike. scripts/27_check_shrinkage.py
measures it on held-out games. A two-part shrinkage (choices and contact
shrunk together, each with its own spread) is computed beside the
headline as chase_plus_two_part, with shrinkage_comparison.csv; it never
replaces the headline here. Since 2026-12-06 it shrinks toward the plain
means of the two parts (chase_model.TWO_PART_PRIOR_MEAN), and its own
level still sits a little low (see the block that computes it).

DESIGN CHOICES
  - Every season stands on its own: the called-strike model, league
    baseline, shrinkage prior, ranks and floors are all per season, and
    one file is written per season. The environment moves between years,
    and 2026 is the first season under the ABS Challenge System.
  - runs_saved is relative to the hitter's own season, so every season
    averages to zero (PA-weighted). runs_saved_vs_anchor re-prices every
    season against one fixed anchor season for absolute comparisons.
  - Qualification is per season (opportunity and PA floors, prorated for
    an unfinished season). There is no chase-count floor, because it would
    only ever remove the hitters best at not chasing.
  - Out-of-zone pitches from plate appearances with no run value (almost
    all walk-off half innings, excluded by 03_build_run_value_tables.py) are
    dropped rather than priced at zero. Those plate appearances still
    count in each hitter's PA total (about 0.4% of PAs).
  - Every hitter-season is shrunk toward its season's mean
    (DerSimonian-Laird) in proportion to its standard error.
  - Context neutral on purpose: base-out state is ignored on both sides of
    the cost, so a hitter is not credited or charged for when his
    teammates reached base. That is why a ball in play is priced by its
    outcome's league value, not by its own plate appearance's RE24 value
    (which would make a chased grounder into a double play cost far more
    than the same grounder with the bases empty).

Inputs:  data/cleaned/baseline_chase_pitches.parquet
         data/cleaned/plate_appearance_run_values.parquet
         results/run_values/run_value_by_count.csv, results/run_values/run_value_by_event.csv
Outputs: results/chase/chase_cost_leaderboard_<season>.csv (one per season)
         results/chase/chase_cost_leaderboard_by_season.csv
         results/chase/chase_cost_leaderboard.csv (career)
         results/chase/chase_plus_league_scale.csv
         results/chase/called_strike_model_check.csv
         results/chase/pitch_group_baseline_comparison.csv
         results/chase/shrinkage_comparison.csv
         data/cleaned/chase_costs_by_pitch.parquet

Console output (presentation only; calculations, checks and saved files
are identical in every mode, and warnings/errors always print):

    python scripts/04_build_chase_leaderboard.py                season summary,
        leaderboards, rank comparison, warnings, saved files
    python scripts/04_build_chase_leaderboard.py --diagnostics  + numerical
        diagnostic tables
    python scripts/04_build_chase_leaderboard.py --verbose      + explanations
        and progress messages

xChase+ (a second run, not a display mode):

    python scripts/04_build_chase_leaderboard.py --expected-contact

prices every chase put in play at its expected value from Savant's xwOBA
instead of the league value of its actual outcome. Everything else (takes,
whiffs, fouls, the called-strike model, baselines, floors, shrinkage,
Chase+ scaling) is the same code. Its outputs go to results/xchase/ and
data/cleaned/xchase_costs_by_pitch.parquet, so the Chase+ files are never
touched. 09_build_xchase_comparison.py then lines the two runs up.

07_check_chase_invariants.py reads several settings below with the ast
module. Keep them as plain top-level NAME = <literal> assignments.
"""

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chase_model import (  # noqa: E402
    BALL_RADIUS,
    CALLED_STRIKE_DISTANCE_KNOTS,
    COUNTS_IN_ORDER,
    HALF_PLATE_PLUS_BALL,
    PITCH_GROUPS,
    SHRINKAGE_METHOD,
    TWO_PART_PRIOR_MEAN,
    ZONE_SIDES,
    MonotoneCalledStrikeModel,
    called_strike_features,
    distance_only_features,
    estimate_between_hitter_variance,
    label_zone_side,
    new_no_side_model,
    no_side_features,
    pitch_group,
    shrink_components,
    split_choices_contact,
    two_part_prior,
)
from fit_pool import fit_all  # noqa: E402

# chase_model.SHRINKAGE_METHOD records which shrinkage makes the headline.
# It is not a switch: this script only knows the one below (DerSimonian-
# Laird on the season total) and computes the two-part number beside it.
if SHRINKAGE_METHOD != "total":
    raise SystemExit(
        f'chase_model.SHRINKAGE_METHOD is "{SHRINKAGE_METHOD}", but this '
        'script builds the headline with "total" only. The two-part number '
        "is always written beside it as chase_plus_two_part."
    )

# chase_model.TWO_PART_PRIOR_MEAN records what the two-part number shrinks
# toward. Also a record, not a switch: chase_model.two_part_prior returns
# the plain means as the mean used, and this script knows only that.
if TWO_PART_PRIOR_MEAN != "plain":
    raise SystemExit(
        f'chase_model.TWO_PART_PRIOR_MEAN is "{TWO_PART_PRIOR_MEAN}", but this '
        'script shrinks the two-part number toward the plain means only.'
    )


# --------------------------------------------------
# DISPLAY MODE
#
# Parsed before anything is read or fitted, so --help exits right away.
# Only console output depends on it. Warnings and errors use plain print()
# (or raise) and show in every mode.
# --------------------------------------------------

def parse_command_line():
    """
    Returns (display level, expected contact). Display level: 0 = concise
    (default), 1 = --diagnostics, 2 = --verbose.
    """

    parser = argparse.ArgumentParser(
        description=(
            "Build the per-season chase cost leaderboards and Chase+. "
            "--diagnostics and --verbose only change what is printed: "
            "every calculation, check and saved file is the same in all "
            "modes, and warnings always print. --expected-contact is "
            "different: it builds xChase+ into results/xchase/."
        )
    )
    parser.add_argument(
        "--diagnostics",
        action="store_true",
        help="also print the numerical diagnostic tables (called-strike "
             "model, out-of-fold check, calibration, qualification, "
             "shrinkage, baselines, Chase+ scale, consistency checks)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="everything in --diagnostics plus detailed explanations and "
             "progress messages (wins if both flags are given)",
    )
    parser.add_argument(
        "--expected-contact",
        action="store_true",
        help="xChase+: price chases put in play at their expected value "
             "from Savant's xwOBA instead of the actual result, and write "
             "everything to results/xchase/ instead of results/chase/",
    )

    arguments = parser.parse_args()

    if arguments.verbose:
        level = 2
    elif arguments.diagnostics:
        level = 1
    else:
        level = 0

    return level, arguments.expected_contact


DISPLAY_LEVEL, EXPECTED_CONTACT = parse_command_line()


def show_diagnostic(*values):
    """Print only with --diagnostics or --verbose."""

    if DISPLAY_LEVEL >= 1:
        print(*values)


def show_detail(*values):
    """Print only with --verbose (explanations and progress messages)."""

    if DISPLAY_LEVEL >= 2:
        print(*values)


def show_diagnostic_header(title):
    """Section banner for a diagnostic block."""

    show_diagnostic()
    show_diagnostic("=" * 78)
    show_diagnostic(title)
    show_diagnostic("=" * 78)


def print_header(title):
    """Section banner that prints in every mode."""

    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

# Method version of each stat, saved in chase_plus_league_scale.csv next to
# the run fingerprint. Change it whenever a change to the method moves the
# numbers, and add a line to "Version history" in README.md. Chase+ 2.0
# and xChase+ 1.1 price balls in play by their outcome's league value
# instead of their plate appearance's RE24 value (context neutral).
CHASE_PLUS_VERSION = "2.0"

XCHASE_PLUS_VERSION = "1.1"

# QUALIFYING, ONE SEASON AT A TIME
#
# Both floors must be cleared in the same season. The median qualified
# hitter-season sees about 950 out-of-zone pitches (the busiest about
# 1,600), so these are roughly a half-season regular: about 265-270
# hitters a year.
#
# There is deliberately no chase floor. An old 120-chase floor implied a
# 20% chase rate at 600 opportunities, so it only removed the most
# disciplined hitters (Edouard Julien 2024 and 2026, Lars Nootbaar 2026).
# Their standard errors hold up in split-half checks, and shrinkage
# handles their smaller chase samples.
MINIMUM_OPPORTUNITIES_PER_SEASON = 600

MINIMUM_PLATE_APPEARANCES_PER_SEASON = 300

# cost_per_chase divides by chases, so it is left blank below this many
# chases (at 120 chases one ball in play can move it by a whole
# between-hitter standard deviation). Not prorated by season length: the
# noise depends on the number of chases, not the calendar.
MINIMUM_CHASES_FOR_COST_PER_CHASE = 120

# Not a floor. A qualified hitter-season with fewer chases than this is
# below the range where the standard error was checked, and gets a warning.
CHASE_COUNT_WARNING_BELOW = 50

# Scale each season's floors by its games / the longest season's games, so
# an in-progress season is not emptied by the calendar. Small samples still
# get bigger standard errors and more shrinkage.
PRORATE_FLOORS_BY_SEASON_LENGTH = True

# The season every other season is re-priced against for
# runs_saved_vs_anchor. None means the earliest season in the data. Set to
# 2024 so adding earlier seasons doesn't move the yardstick.
ANCHOR_SEASON = 2024

# Distance-outside-the-zone buckets (feet). They define the league
# baseline cells (season x count x bucket) and are used for reporting.
# The called-strike model does not use them; it takes distance as a
# continuous number.
DISTANCE_BINS = [-0.001, 0.15, 0.35, 0.70, 100]

DISTANCE_LABELS = [
    "borderline",
    "just off",
    "clearly off",
    "nowhere near",
]

# A (season, count, bucket) baseline cell with fewer pitches than this is
# listed as noisy.
THIN_CELL_WARNING_PITCHES = 200

PLATE_APPEARANCES_PER_SEASON = 600

LEADERBOARD_SIZE = 10

# The called-strike distance knots and ridge penalty
# (CALLED_STRIKE_DISTANCE_KNOTS, CALLED_STRIKE_PENALTY) are set in
# chase_model.py, which step 07 also reads.

# Out-of-fold check of the called-strike model: each season's takes are
# split into folds by game, and each fold is predicted by a model that
# never saw it. Adds about half a minute. False skips it.
RUN_OUT_OF_FOLD_CHECK = True

OUT_OF_FOLD_SPLITS = 5

OUT_OF_FOLD_SEED = 0

# Minimum amount by which out-of-fold log loss must exceed in-sample log
# loss, as a share of p/n (p fitted numbers, n takes). A model's in-sample
# optimism is about p/n, and clean folds here recover about 1.0-1.2 x p/n.
# Folds that saw all their own test takes would score the in-sample number
# itself, so a plain "worse than in sample" test would be decided by
# rounding; this margin catches that. Folds that saw only some of their
# test takes are not caught.
OUT_OF_FOLD_GAP_SHARE_OF_OPTIMISM = 0.25

# Calibration cells more than this many standard errors off are flagged.
CALIBRATION_Z_WARNING = 3.0

# xChase+ only (--expected-contact): a warning prints if more than this
# share of a season's chases put in play have no xwOBA (those keep the
# league value of their actual outcome).
MISSING_XWOBA_WARNING_SHARE = 0.01


# --------------------------------------------------
# FILE LOCATIONS
#
# Paths are anchored to the project folder (the parent of scripts/), not
# to the directory the script is run from. Output names are fixed, so each
# run overwrites the last.
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

if not (PROJECT_DIR / "data").exists():
    PROJECT_DIR = PROJECT_DIR.parent

CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"

# Player names (Chadwick register), downloaded once and cached.
PLAYER_REGISTER_FILE = PROJECT_DIR / "data" / "raw" / "chadwick_register.parquet"
RESULTS_DIR = PROJECT_DIR / "results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

PITCH_FILE = CLEAN_DIR / "baseline_chase_pitches.parquet"
PA_VALUE_FILE = CLEAN_DIR / "plate_appearance_run_values.parquet"

COUNT_VALUE_FILE = RESULTS_DIR / "run_values" / "run_value_by_count.csv"
EVENT_VALUE_FILE = RESULTS_DIR / "run_values" / "run_value_by_event.csv"

# One file per season, plus every qualified hitter-season stacked, plus the
# career table (the same hitters added up over the seasons they qualified).
SEASON_LEADERBOARD_NAME = "chase_cost_leaderboard_{season}.csv"

# Chase+ writes to results/chase/ and xChase+ writes the same files to
# results/xchase/ (both read the shared run value tables in
# results/run_values/), so neither run can overwrite the other.
if EXPECTED_CONTACT:
    OUTPUT_DIR = RESULTS_DIR / "xchase"
    OUTPUT_PITCH_COSTS = CLEAN_DIR / "xchase_costs_by_pitch.parquet"
else:
    OUTPUT_DIR = RESULTS_DIR / "chase"
    OUTPUT_PITCH_COSTS = CLEAN_DIR / "chase_costs_by_pitch.parquet"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_BY_SEASON = OUTPUT_DIR / "chase_cost_leaderboard_by_season.csv"
OUTPUT_CAREER = OUTPUT_DIR / "chase_cost_leaderboard.csv"

# Diagnostic tables: the called-strike model on takes it never saw, and
# the Chase+ scale for each season.
OUTPUT_CALLED_STRIKE_CHECK = OUTPUT_DIR / "called_strike_model_check.csv"
OUTPUT_CHASE_PLUS_SCALE = OUTPUT_DIR / "chase_plus_league_scale.csv"


def fingerprint_of(paths):
    """
    Short hash of the given files (names and contents). Written into the
    diagnostic tables so 07_check_chase_invariants.py can tell whether the
    results on disk came from the current script and data.
    """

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


RUN_FINGERPRINT = fingerprint_of([
    Path(__file__).resolve(),
    Path(__file__).resolve().parent / "chase_model.py",
    PITCH_FILE,
    PA_VALUE_FILE,
    COUNT_VALUE_FILE,
    EVENT_VALUE_FILE,
])


# --------------------------------------------------
# RUN VALUE TABLES
# --------------------------------------------------

if DISPLAY_LEVEL == 0:
    print(
        "Chase leaderboard (concise output; add --diagnostics or --verbose "
        "for more)"
    )

if EXPECTED_CONTACT:
    print(
        "xChase+ run (--expected-contact): chases put in play are priced "
        "from xwOBA. Writing to results/xchase/."
    )

show_detail(f"Run fingerprint (this script + the files it reads): {RUN_FINGERPRINT}")
show_detail()
show_detail("Loading run value tables...")

count_values = pd.read_csv(COUNT_VALUE_FILE)
event_values = pd.read_csv(EVENT_VALUE_FILE)

# The run value tables are per season (03_build_run_value_tables.py), so
# every lookup below is keyed by season too: each pitch is priced in its
# own season's run environment.
count_value_lookup = {
    (int(row["game_year"]), int(row["balls"]), int(row["strikes"])):
        float(row["run_value"])
    for _, row in count_values.iterrows()
}


def event_value(season, event_name):
    """Run value of a terminal outcome in one season, from the event table."""

    match = event_values[
        (event_values["game_year"] == season)
        & (event_values["event"] == event_name)
    ]

    if len(match) != 1:
        raise RuntimeError(
            f"Could not find a single {season} run value for '{event_name}'."
        )

    return float(match["run_value"].iloc[0])


run_value_seasons = sorted(int(season) for season in count_values["game_year"].unique())

WALK_VALUE = {season: event_value(season, "walk") for season in run_value_seasons}
STRIKEOUT_VALUE = {season: event_value(season, "strikeout") for season in run_value_seasons}

for season in run_value_seasons:
    show_diagnostic(
        f"{season}: walk value {WALK_VALUE[season]:+.4f}, "
        f"strikeout value {STRIKEOUT_VALUE[season]:+.4f}"
    )


def value_at_count(season, balls, strikes):
    """
    Run value of standing at this count in this season. A fourth ball is a
    walk and a third strike is a strikeout, so those come from the event
    table.
    """

    if balls >= 4:
        return WALK_VALUE[season]

    if strikes >= 3:
        return STRIKEOUT_VALUE[season]

    return count_value_lookup[(season, balls, strikes)]


# --------------------------------------------------
# PITCHES
# --------------------------------------------------

show_detail()
show_detail("Loading pitches...")

# Only the columns this script uses.
wanted_pitch_columns = [
    "game_pk",
    "at_bat_number",
    "pitch_number",
    "batter",
    "pitcher",
    "game_year",
    "description",
    "events",
    "balls",
    "strikes",
    "count_state",
    "is_analyzable",
    "is_outside_zone",
    "is_swing",
    "is_chase",
    "distance_outside_zone",
    # only for the pitch-group baseline comparison further down
    "pitch_type",
    # location and the hitter's zone: only used to label which side of
    # the zone a pitch missed on, for the called-strike model
    "plate_x",
    "plate_z",
    "sz_top",
    "sz_bot",
]

# Only the xChase+ run reads xwOBA, so the Chase+ run loads exactly what
# it always has.
if EXPECTED_CONTACT:
    wanted_pitch_columns.append("estimated_woba_using_speedangle")

df = pd.read_parquet(PITCH_FILE, columns=wanted_pitch_columns)

show_detail(f"Loaded {len(df):,} pitches.")

opportunities = df[
    (df["is_analyzable"] == 1)
    & (df["is_outside_zone"] == 1)
].copy()

show_diagnostic(f"Out-of-zone chase opportunities: {len(opportunities):,}")

opportunities["balls"] = opportunities["balls"].astype(int)
opportunities["strikes"] = opportunities["strikes"].astype(int)

opportunities["distance_bucket"] = pd.cut(
    opportunities["distance_outside_zone"],
    bins=DISTANCE_BINS,
    labels=DISTANCE_LABELS
).astype(str)

# fastball / breaking / offspeed / other, for the comparison baseline
# below. The pricing itself never uses it.
opportunities["pitch_group"] = pitch_group(opportunities["pitch_type"])


# --------------------------------------------------
# DROP PLATE APPEARANCES THAT CANNOT BE PRICED
#
# The run value file excludes half innings cut short by the end of the
# game (03_build_run_value_tables.py), so the count and outcome values
# below are built without them. Those plate appearances are left out here
# too, so the decisions being priced come from the same innings as the
# prices. Every out-of-zone pitch of them is removed, takes included
# (keeping only the takes would pad the sample with decisions that could
# never cost anything). The plate appearances still count in each
# hitter's PA total below.
# --------------------------------------------------

pa_values = pd.read_parquet(PA_VALUE_FILE)

pa_lookup = pa_values[
    ["game_pk", "at_bat_number", "run_value"]
].rename(columns={"run_value": "plate_appearance_value"})

opportunities = opportunities.merge(
    pa_lookup,
    on=["game_pk", "at_bat_number"],
    how="left"
)

unpriceable = opportunities["plate_appearance_value"].isna()

show_diagnostic()
show_diagnostic(
    f"Dropping {int(unpriceable.sum()):,} opportunities from plate "
    f"appearances with no run value "
    f"({unpriceable.mean():.2%} of the sample)."
)
show_detail(
    "These are almost entirely walk-off innings, which the run "
    "value script excludes on purpose."
)
show_detail(
    "Their plate appearances still count in each hitter's PA total."
)

opportunities = opportunities[~unpriceable].copy()


# --------------------------------------------------
# WHAT A BALL IN PLAY IS WORTH, CONTEXT NEUTRAL
#
# A ball in play is priced by what kind of outcome it was, not by its own
# plate appearance's RE24 value. The RE24 value depends on the base-out
# state: the same chased grounder costs far more as a double play with a
# runner on first than as an out with the bases empty, and a single is
# worth more with runners on. The take side of every chase is already
# context neutral (count run values), so the swing side has to be too.
#
# Outcomes are grouped the way wOBA groups them: single, double, triple,
# home run, and everything else as an out (double plays, fielder's
# choices, sacrifices and reaching on an error included -- those depend on
# the runners or the fielders, not on how the ball was hit). Each group's
# value is the average RE24 value of every ball in play with that outcome
# that season, so the league's average ball in play is worth the same as
# before; only how it is shared between hitters changes.
# --------------------------------------------------

IN_PLAY_HIT_EVENTS = ["single", "double", "triple", "home_run"]


def in_play_outcome(events):
    """single / double / triple / home_run, or out for anything else."""

    return pd.Series(
        np.where(events.isin(IN_PLAY_HIT_EVENTS), events, "out"),
        index=events.index
    )


every_ball_in_play = (
    df.loc[
        df["description"] == "hit_into_play",
        ["game_pk", "at_bat_number", "game_year", "events"]
    ]
    .merge(pa_lookup, on=["game_pk", "at_bat_number"], how="inner")
)

every_ball_in_play["outcome"] = in_play_outcome(every_ball_in_play["events"])

in_play_outcome_values = (
    every_ball_in_play
    .groupby(["game_year", "outcome"])
    .agg(
        balls_in_play=("plate_appearance_value", "size"),
        run_value=("plate_appearance_value", "mean"),
    )
    .reset_index()
)

expected_outcome_cells = len(run_value_seasons) * (len(IN_PLAY_HIT_EVENTS) + 1)

if len(in_play_outcome_values) != expected_outcome_cells:
    raise RuntimeError(
        "Some season is missing an in-play outcome (single, double, triple, "
        "home run or out), so its balls in play cannot all be priced."
    )

in_play_value_lookup = {
    (int(row["game_year"]), row["outcome"]): float(row["run_value"])
    for _, row in in_play_outcome_values.iterrows()
}

show_diagnostic_header("WHAT A BALL IN PLAY IS WORTH (league average RE24, by season)")
show_diagnostic()
show_diagnostic(
    in_play_outcome_values
    .pivot(index="outcome", columns="game_year", values="run_value")
    .reindex(IN_PLAY_HIT_EVENTS + ["out"])
    .round(4)
    .to_string()
)


# --------------------------------------------------
# HOW LIKELY WAS A TAKE TO BE CALLED A STRIKE
#
# Assuming every take is a ball would make every borderline chase look
# like a pure giveaway. Instead, a per-season logistic model estimates the
# called-strike probability of each out-of-zone pitch if taken.
#
# Distance: a cubic spline with fixed knots (CALLED_STRIKE_DISTANCE_KNOTS),
# not buckets (which would give 0.16 ft and 0.34 ft the same rate) and not
# a straight line (which misfit the curve near the zone badly enough to
# show in the 2026 calibration table). Each season's curve is checked
# below to never rise with distance.
#
# Count: one indicator per count (0-0 is the reference). Umpires call the
# same pitch differently by count (0-2 gets a much smaller zone, 3-0 the
# most generous). Without count, two-strike chases look cheap, which hurts
# the most disciplined hitters most. Out of fold, count improves log loss
# by 2-3% every season. Straight lines in balls and strikes were rejected
# in all three seasons.
#
# This does not count the count twice:
#
#   value_if_taken = P(called strike) * V(balls, strikes + 1)
#                    + (1 - P) * V(balls + 1, strikes)
#
# P gives the probabilities and V the payoffs of one expected value; both
# have to know the count. The count x distance baseline further down is a
# separate thing: a benchmark for which pitches a hitter was shown.
#
# Side of the zone: which way the take missed (above, below, to the side,
# or off a corner). Each side gets its own distance curve, so a pitch
# 0.1 ft above the zone and one 0.1 ft off the corner are priced apart.
# Without it the model over-called corners and under-called the top every
# season, and in 2026 the gap at the top more than doubled: from 2026
# Statcast records the ABS box (set from the hitter's height, about 2.9 in
# shorter than his stance zone) while umpires kept calling a taller zone,
# so a take just above the recorded top is a called strike about three
# times in four. Count only shifts each side's curve, the same shift on
# every side.
#
# Deliberately not a pitch-quality model: no pitch type, velocity,
# catcher or umpire. Adding any of those needs its own before/after test.
#
# One model per season: from 2026 calls can be challenged under the ABS
# Challenge System, and calling drifts between seasons anyway (a 2024
# model badly misses 2025's overall called-strike rate).
# --------------------------------------------------

# Which side of the zone each pitch missed on (chase_model.label_zone_side:
# same geometry as distance_outside_zone in script 02; "on the edge"
# joins the side curve, a take above or below but within a ball's radius
# of the recorded edge joins the corners, unknown is missing).
opportunities["miss_direction"], opportunities["zone_side"] = (
    label_zone_side(opportunities)
)

takes = opportunities[opportunities["is_swing"] == 0].copy()

takes["was_called_strike"] = (
    takes["description"] == "called_strike"
).astype(int)

model_inputs = ["distance_outside_zone", "zone_side", "balls", "strikes"]

# Takes are a subset of opportunities, so only opportunities are counted.
missing_features = int(
    opportunities[model_inputs].isna().any(axis=1).sum()
)

if missing_features > 0:
    print()
    print(
        f"WARNING: {missing_features:,} opportunities are missing one "
        f"of {model_inputs} (likely a null sz_top/sz_bot upstream). "
        "Leaving them out of the model fit and giving them their "
        "season's called-strike rate for the count instead."
    )
    takes = takes.dropna(subset=model_inputs)

unexpected_sides = set(opportunities["zone_side"].dropna()) - {
    "side", "above", "below", "corner"
}

if unexpected_sides:
    raise RuntimeError(
        f"Unexpected zone_side values {sorted(unexpected_sides)}."
    )

# An impossible count would not raise an error in the count indicators;
# it would silently be treated as 0-0. Stop instead.
impossible_counts = (
    ~opportunities["balls"].between(0, 3)
    | ~opportunities["strikes"].between(0, 2)
)

if impossible_counts.any():
    raise RuntimeError(
        f"{int(impossible_counts.sum()):,} opportunities have a count "
        "outside 0-3 balls / 0-2 strikes. Fix that upstream first."
    )

# COUNTS_IN_ORDER, ZONE_SIDES, the feature columns and the models live in
# chase_model.py, shared with the college path (college_method.py) so the
# two builds cannot drift apart.


def count_effects(model):
    """
    Each count's shift in the log-odds of a called strike versus 0-0 at the
    same distance, as a balls x strikes grid.
    """

    grid = pd.DataFrame(
        0.0,
        index=pd.Index(range(4), name="balls"),
        columns=pd.Index(range(3), name="strikes")
    )

    for count_balls, count_strikes in COUNTS_IN_ORDER[1:]:
        grid.loc[count_balls, count_strikes] = model.coefficient(
            f"count_{count_balls}_{count_strikes}"
        )

    return grid


def pitches_at(distances, balls=0, strikes=0, zone_side="side"):
    """Made-up takes at these distances, all in one count and side."""

    return pd.DataFrame({
        "distance_outside_zone": distances,
        "zone_side": zone_side,
        "balls": balls,
        "strikes": strikes,
    })


show_diagnostic_header(
    "CALLED-STRIKE MODEL (logistic: distance curve per side of the zone "
    "+ count, per season)"
)

# A 0-0 take at each of these distances shows the shape of the curve.
DISTANCES_TO_SHOW = [0.05, 0.15, 0.25, 0.35, 0.50, 0.75, 1.00]

# Count terms only shift each side's whole curve, so if a side's 0-0
# curve never rises with distance, no count's curve on that side does
# either. Each side has its own curve, so each is checked.
MONOTONE_CHECK_DISTANCES = np.linspace(0, 10, 4001)

called_strike_models = {}

# The seasons' fits run side by side, and a fit already made on the same
# takes is read back (fit_pool.py; neither changes a bit of a fit).
fit_years = sorted(takes["game_year"].dropna().unique())

season_fits = fit_all([
    (
        called_strike_features(takes[takes["game_year"] == year]),
        takes.loc[takes["game_year"] == year, "was_called_strike"]
    )
    for year in fit_years
])

for year, model in zip(fit_years, season_fits):

    year_takes = takes[takes["game_year"] == year]

    called_strike_models[year] = model

    show_diagnostic()
    show_diagnostic(
        f"{int(year)}  (takes used to fit: {len(year_takes):,}; "
        f"called strikes: {int(year_takes['was_called_strike'].sum()):,})"
    )

    show_diagnostic()
    show_diagnostic("Count effect on the log-odds of a called strike, vs 0-0:")
    show_diagnostic(count_effects(model).round(3).to_string())

    show_diagnostic()
    show_diagnostic(
        "Called-strike chance of a 0-0 take, by feet outside the zone "
        "and the side it missed on:"
    )

    for side in ZONE_SIDES:

        shown_rates = model.predict_proba(
            called_strike_features(
                pitches_at(DISTANCES_TO_SHOW, zone_side=side)
            )
        )[:, 1]

        show_diagnostic(
            f"  {side:<7}"
            + "  ".join(
                f"{distance:.2f} ft {rate:.3f}"
                for distance, rate in zip(DISTANCES_TO_SHOW, shown_rates)
            )
        )

    rising_sides = []

    for side in ZONE_SIDES:

        curve = model.predict_proba(
            called_strike_features(
                pitches_at(MONOTONE_CHECK_DISTANCES, zone_side=side)
            )
        )[:, 1]

        rises = np.diff(curve) > 1e-12

        if rises.any():

            first_rise = MONOTONE_CHECK_DISTANCES[int(np.argmax(rises)) + 1]
            rising_sides.append(side)

            print(
                f"WARNING: the fitted {side} curve rises again past "
                f"{first_rise:.2f} ft. A pitch farther off the plate "
                "should never be likelier to be called a strike. Check "
                "the knots before trusting value_if_taken for this season."
            )

    if not rising_sides:
        show_diagnostic(
            "No side's curve ever rises with distance (checked 0 to 10 ft): OK"
        )

    if not model.converged_:
        print(
            f"WARNING: the {int(year)} fit stopped at "
            f"{model.n_iter_} iterations without converging."
        )

show_detail()
show_detail(
    "Read each grid across a row for what adding strikes does to the "
    "zone, and down a column for what adding balls does. Negative "
    "means fewer called strikes than at 0-0 for a pitch the same "
    "distance off the plate."
)

two_strike_effects = ", ".join(
    f"{int(year)} {count_effects(model).loc[0, 2]:+.2f}"
    for year, model in sorted(called_strike_models.items())
)

show_diagnostic()
show_diagnostic(f"The 0-2 effect by season: {two_strike_effects}.")
show_detail(
    "These models describe how out-of-zone takes were called each "
    "season; they cannot say why the calling changed between seasons."
)

opportunities["called_strike_rate"] = np.nan

for year, model in called_strike_models.items():

    year_mask = (
        (opportunities["game_year"] == year)
        & opportunities[model_inputs].notna().all(axis=1)
    )

    opportunities.loc[year_mask, "called_strike_rate"] = (
        model.predict_proba(
            called_strike_features(opportunities.loc[year_mask])
        )[:, 1]
    )

# A pitch the model could not score (no distance) gets its season's
# called-strike rate for takes in the same count, or the rate over all
# takes if even that is missing.
unscored = opportunities["called_strike_rate"].isna()

if unscored.any():

    count_called_strike_rate = (
        takes
        .groupby(["game_year", "balls", "strikes"])["was_called_strike"]
        .mean()
        .rename("count_called_strike_rate")
        .reset_index()
    )

    fallback_rate = (
        opportunities.loc[unscored, ["game_year", "balls", "strikes"]]
        .merge(
            count_called_strike_rate,
            on=["game_year", "balls", "strikes"],
            how="left"
        )["count_called_strike_rate"]
        .fillna(takes["was_called_strike"].mean())
        .to_numpy()
    )

    opportunities.loc[unscored, "called_strike_rate"] = fallback_rate

takes["predicted_rate"] = np.nan

for year, model in called_strike_models.items():

    year_mask = takes["game_year"] == year

    takes.loc[year_mask, "predicted_rate"] = (
        model.predict_proba(
            called_strike_features(takes.loc[year_mask])
        )[:, 1]
    )

show_diagnostic()
show_diagnostic("Out-of-zone takes called strikes, actual vs the model's average:")

for year in sorted(called_strike_models):

    year_takes = takes[takes["game_year"] == year]

    show_diagnostic(
        f"  {int(year)}: {year_takes['was_called_strike'].mean():.2%} "
        f"actual, {year_takes['predicted_rate'].mean():.2%} predicted"
    )


# --------------------------------------------------
# DOES THE MODEL HOLD UP ON TAKES IT NEVER SAW
#
# The models above are fit on every take of a season and used on those
# same pitches, which is fine for pricing but cannot show whether the
# model is right. So each season's takes are split into folds by GAME (a
# game's umpire and catcher stay together, or the check would flatter
# itself), and every fold is predicted by a model fit on the others. The
# model without the side of the zone and a distance-only model get the
# same treatment, to measure what the side and the count terms add.
#
# How to read the output:
#   - Calibration matters most: when the model says 5%, about 5% should
#     be strikes, in every count and at every distance.
#   - log_loss and brier_score: lower is better. auc only measures
#     ranking, which matters least here.
#   - calibration_slope near 1 and calibration_intercept near 0: the
#     predictions are neither too spread out nor shifted.
#   - z = (called strikes - expected) / standard error. With this many
#     takes a big z can be a tiny gap, so actual_minus_predicted_per_1000
#     is shown next to it. Both are positive when the model under-calls
#     strikes.
# --------------------------------------------------

def fitted_numbers(model):
    """Every coefficient the fit chose, plus the intercept."""

    if isinstance(model, MonotoneCalledStrikeModel):
        return int(model.coef_.size)

    return int(model[-1].coef_.size + model[-1].intercept_.size)


def calibration_intercept_and_slope(outcomes, predicted):
    """
    slope: logistic fit of the outcome on logit(p).
    intercept ("calibration in the large"): the shift that makes
    logit(p) + shift match the actual strike rate, with slope held at 1.
    """

    clipped = np.clip(predicted, 1e-12, 1 - 1e-12)
    logit = np.log(clipped / (1 - clipped))

    # C=inf means no penalty, so this is a plain maximum-likelihood fit
    slope_fit = LogisticRegression(C=np.inf, max_iter=1000)
    slope_fit.fit(logit.reshape(-1, 1), outcomes)
    slope = float(slope_fit.coef_[0][0])

    # Newton's method on the one shift parameter
    shift = 0.0

    for _ in range(50):

        chance = 1 / (1 + np.exp(-(logit + shift)))
        step = (
            np.sum(outcomes - chance)
            / np.sum(chance * (1 - chance))
        )
        shift += step

        if abs(step) < 1e-10:
            break

    return shift, slope


def calibration_table(frame, group_columns, rate_column):
    """Actual vs predicted called strikes in each group, with z."""

    table = (
        frame
        .assign(
            predicted=frame[rate_column],
            variance=frame[rate_column] * (1 - frame[rate_column])
        )
        .groupby(group_columns, observed=True)
        .agg(
            takes=("was_called_strike", "size"),
            called_strikes=("was_called_strike", "sum"),
            actual_rate=("was_called_strike", "mean"),
            predicted_rate=("predicted", "mean"),
            expected_strikes=("predicted", "sum"),
            variance=("variance", "sum"),
        )
    )

    table["actual_minus_predicted_per_1000"] = (
        1000 * (table["actual_rate"] - table["predicted_rate"])
    )

    table["z"] = (
        (table["called_strikes"] - table["expected_strikes"])
        / np.sqrt(table["variance"])
    )

    return table.drop(columns=["expected_strikes", "variance"])


def print_calibration(table):
    """
    Show a calibration table, then its chi-square over all cells
    (diagnostic output).
    """

    show_diagnostic(
        table[
            [
                "takes",
                "actual_rate",
                "predicted_rate",
                "actual_minus_predicted_per_1000",
                "z",
            ]
        ]
        .round(4)
        .to_string()
    )

    # One number for the whole table, since a table-wide misfit can hide
    # behind cells that each look fine. It should be about the number of
    # cells if the model is right; p is how often chance alone would do
    # worse.
    chi_square = (table["z"] ** 2).sum()

    show_diagnostic(
        f"chi-square {chi_square:.1f} on {len(table)} cells "
        f"(p = {chi2.sf(chi_square, len(table)):.2g})"
    )


def group_label(group):
    """'just off / 2' for a multi-column group, str(group) otherwise."""

    if isinstance(group, tuple):
        return " / ".join(str(part) for part in group)

    return str(group)


def calibration_check_row(year, check_name, group, row):
    """One calibration cell as a row of the called-strike check file."""

    return {
        "game_year": int(year),
        "check": check_name,
        "group": group_label(group),
        "takes": int(row["takes"]),
        "actual_rate": row["actual_rate"],
        "predicted_rate": row["predicted_rate"],
        "actual_minus_predicted_per_1000": (
            row["actual_minus_predicted_per_1000"]
        ),
        "z": row["z"],
    }


called_strike_check_rows = []

USED_MODEL_LABEL = "distance by side of zone + count (used)"
NO_SIDE_MODEL_LABEL = "distance + count, no side of zone (comparison)"
DISTANCE_ONLY_MODEL_LABEL = "distance only (comparison)"

SIDE_TABLE_CHECK = "by distance bucket x side of zone"
SIDE_TABLE_NO_SIDE_CHECK = (
    "by distance bucket x side of zone, no side of zone (comparison)"
)

# The called-strike model is identical in the xChase+ run, so this check
# gives the same numbers there. It still runs, so results/xchase/ has
# every file results/chase/ has (07_check_chase_invariants.py --expected-contact
# reads it).
run_out_of_fold_check = RUN_OUT_OF_FOLD_CHECK

if run_out_of_fold_check:

    show_diagnostic_header(
        "CALLED-STRIKE MODEL ON TAKES IT NEVER SAW (out of fold, by game)"
    )

    # Every season's folds first, so all the used model's fold fits run
    # side by side in one batch (fit_pool.py); the loop below reads them.
    fold_splits = {}

    for year in sorted(called_strike_models):

        year_takes = takes[takes["game_year"] == year]

        folds = GroupKFold(
            n_splits=OUT_OF_FOLD_SPLITS,
            shuffle=True,
            random_state=OUT_OF_FOLD_SEED
        )

        fold_splits[year] = list(folds.split(
            year_takes,
            year_takes["was_called_strike"],
            groups=year_takes["game_pk"]
        ))

    fold_fits = iter(fit_all([
        (
            called_strike_features(
                takes[takes["game_year"] == year].iloc[train_rows]
            ),
            takes[takes["game_year"] == year]
            .iloc[train_rows]["was_called_strike"]
        )
        for year in sorted(called_strike_models)
        for train_rows, _ in fold_splits[year]
    ]))

    for year in sorted(called_strike_models):

        year_takes = takes[takes["game_year"] == year].copy()

        oof_full = np.full(len(year_takes), np.nan)
        oof_no_side = np.full(len(year_takes), np.nan)
        oof_distance_only = np.full(len(year_takes), np.nan)

        for train_rows, test_rows in fold_splits[year]:

            train = year_takes.iloc[train_rows]
            test = year_takes.iloc[test_rows]

            # The point of grouping by game: no game on both sides
            if set(train["game_pk"]) & set(test["game_pk"]):
                raise RuntimeError(
                    "A game landed in a training fold and its test fold."
                )

            full_model = next(fold_fits)

            oof_full[test_rows] = full_model.predict_proba(
                called_strike_features(test)
            )[:, 1]

            no_side_model = new_no_side_model().fit(
                no_side_features(train),
                train["was_called_strike"]
            )

            oof_no_side[test_rows] = no_side_model.predict_proba(
                no_side_features(test)
            )[:, 1]

            distance_model = new_no_side_model().fit(
                distance_only_features(train),
                train["was_called_strike"]
            )

            oof_distance_only[test_rows] = distance_model.predict_proba(
                distance_only_features(test)
            )[:, 1]

        year_takes["oof_rate"] = oof_full
        year_takes["oof_rate_no_side"] = oof_no_side
        year_takes["oof_rate_distance_only"] = oof_distance_only

        outcomes = year_takes["was_called_strike"].to_numpy()

        # The same three models fit on the whole season and scored on their
        # own takes. Out of fold must come out worse than this by at least
        # the minimum gap. The used model was already fit above; the
        # comparison models are fit here.
        in_sample_no_side = new_no_side_model().fit(
            no_side_features(year_takes),
            year_takes["was_called_strike"]
        )

        in_sample_distance_only = new_no_side_model().fit(
            distance_only_features(year_takes),
            year_takes["was_called_strike"]
        )

        in_sample_of = {
            USED_MODEL_LABEL: (
                called_strike_models[year],
                year_takes["predicted_rate"].to_numpy()
            ),
            NO_SIDE_MODEL_LABEL: (
                in_sample_no_side,
                in_sample_no_side.predict_proba(
                    no_side_features(year_takes)
                )[:, 1]
            ),
            DISTANCE_ONLY_MODEL_LABEL: (
                in_sample_distance_only,
                in_sample_distance_only.predict_proba(
                    distance_only_features(year_takes)
                )[:, 1]
            ),
        }

        summary_rows = []

        for label, column in [
            (USED_MODEL_LABEL, "oof_rate"),
            (NO_SIDE_MODEL_LABEL, "oof_rate_no_side"),
            (DISTANCE_ONLY_MODEL_LABEL, "oof_rate_distance_only"),
        ]:

            predicted = year_takes[column].to_numpy()

            fitted_model, in_sample_rate = in_sample_of[label]

            coefficients = fitted_numbers(fitted_model)

            in_sample_loss = log_loss(outcomes, in_sample_rate)

            minimum_gap = (
                OUT_OF_FOLD_GAP_SHARE_OF_OPTIMISM
                * coefficients
                / len(year_takes)
            )

            intercept, slope = calibration_intercept_and_slope(
                outcomes,
                predicted
            )

            summary_rows.append({
                "model": label,
                "log_loss": log_loss(outcomes, predicted),
                "brier_score": brier_score_loss(outcomes, predicted),
                "auc": roc_auc_score(outcomes, predicted),
                "calibration_intercept": intercept,
                "calibration_slope": slope,
                "in_sample_log_loss": in_sample_loss,
                "model_coefficients": coefficients,
                "minimum_out_of_fold_gap": minimum_gap,
            })

        summary = pd.DataFrame(summary_rows)

        side_gain = (
            1
            - summary["log_loss"].iloc[0] / summary["log_loss"].iloc[1]
        )

        count_gain = (
            1
            - summary["log_loss"].iloc[1] / summary["log_loss"].iloc[2]
        )

        summary["gap_over_in_sample"] = (
            summary["log_loss"] - summary["in_sample_log_loss"]
        )

        printed = summary.drop(columns=["model_coefficients"])

        show_diagnostic()
        show_diagnostic(
            f"{int(year)}  ({len(year_takes):,} takes, "
            f"{OUT_OF_FOLD_SPLITS} folds grouped by game)"
        )
        show_diagnostic()
        show_diagnostic(printed.round(6).to_string(index=False))
        show_diagnostic()
        show_diagnostic(
            f"The side of the zone lowers out-of-fold log loss by "
            f"{side_gain:.1%} and the count terms by {count_gain:.1%}. "
            f"In sample the used model scores "
            f"{summary['in_sample_log_loss'].iloc[0]:.5f}, so out of "
            f"fold has to come in at least "
            f"{summary['minimum_out_of_fold_gap'].iloc[0]:.6f} worse "
            "than that."
        )

        for _, row in summary.iterrows():
            if row["gap_over_in_sample"] <= row["minimum_out_of_fold_gap"]:
                print(
                    f"WARNING: {row['model']} scores only "
                    f"{row['gap_over_in_sample']:+.6f} against its own "
                    f"in-sample fit, under the "
                    f"{row['minimum_out_of_fold_gap']:.6f} I expect. The "
                    "folds are probably leaking -- check that each "
                    "fold's model is fit without its test takes."
                )

        for _, row in summary.iterrows():
            called_strike_check_rows.append({
                "game_year": int(year),
                "check": "summary",
                "group": row["model"],
                "takes": len(year_takes),
                "log_loss": row["log_loss"],
                "brier_score": row["brier_score"],
                "auc": row["auc"],
                "calibration_intercept": row["calibration_intercept"],
                "calibration_slope": row["calibration_slope"],
                "in_sample_log_loss": row["in_sample_log_loss"],
                "model_coefficients": row["model_coefficients"],
                "minimum_out_of_fold_gap": row["minimum_out_of_fold_gap"],
                "fold_splits": OUT_OF_FOLD_SPLITS,
                "fold_groups": "game_pk",
                "fold_seed": OUT_OF_FOLD_SEED,
            })

        year_takes["distance_decile"] = pd.qcut(
            year_takes["distance_outside_zone"],
            10,
            duplicates="drop"
        )

        tables = [
            ("by count", ["count_state"]),
            ("by distance decile", ["distance_decile"]),
            ("by distance bucket x strikes", ["distance_bucket", "strikes"]),
        ]

        flagged = []

        for check_name, group_columns in tables:

            table = calibration_table(year_takes, group_columns, "oof_rate")

            show_diagnostic()
            show_diagnostic(f"Calibration {check_name}:")
            print_calibration(table)

            for group, row in table.iterrows():

                called_strike_check_rows.append(
                    calibration_check_row(year, check_name, group, row)
                )

                if abs(row["z"]) > CALIBRATION_Z_WARNING:
                    flagged.append(
                        f"  {check_name} {group_label(group)}: "
                        f"z = {row['z']:+.1f}, predicted "
                        f"{row['predicted_rate']:.4f} vs actual "
                        f"{row['actual_rate']:.4f} "
                        f"({row['actual_minus_predicted_per_1000']:+.1f} "
                        "called strikes per 1000 takes)"
                    )

        if flagged:
            print()
            print(
                f"WARNING: {len(flagged)} calibration cell(s) more than "
                f"{CALIBRATION_Z_WARNING:.0f} standard errors off. With "
                "this many takes, check the gap before worrying about it:"
            )
            for line in flagged:
                print(line)
        else:
            show_detail()
            show_detail(
                f"No calibration cell above is more than "
                f"{CALIBRATION_Z_WARNING:.0f} standard errors off. Read "
                "the chi-square lines too: a small p there means the "
                "table as a whole is off by more than chance even when "
                "no single cell is. (The by-count table can hardly miss "
                "for a model with one term per count; bucket x strikes "
                "is the real test of count.)"
            )

        # The side of the zone by distance bucket, for the used model and
        # for the model without it: where the model was furthest off
        # before the side went in (takes just above the zone called
        # strikes far more often than predicted, corners far less, and in
        # 2026 the top most of all, because Statcast records the shorter
        # ABS box).
        for check_name, column in [
            (SIDE_TABLE_CHECK, "oof_rate"),
            (SIDE_TABLE_NO_SIDE_CHECK, "oof_rate_no_side"),
        ]:

            by_side = calibration_table(
                year_takes,
                ["distance_bucket", "zone_side"],
                column
            )

            show_diagnostic()
            show_diagnostic(f"Calibration {check_name}:")
            print_calibration(by_side)

            for group, row in by_side.iterrows():
                called_strike_check_rows.append(
                    calibration_check_row(year, check_name, group, row)
                )

else:

    # A check file from an earlier run may describe a model that no longer
    # exists, so remove it.
    if OUTPUT_CALLED_STRIKE_CHECK.exists():
        OUTPUT_CALLED_STRIKE_CHECK.unlink()
        print()
        print(
            f"Out-of-fold check skipped; removed the old "
            f"{OUTPUT_CALLED_STRIKE_CHECK.name} so it cannot be mistaken "
            "for this run's."
        )

    # Without the out-of-fold check, show the in-sample version, clearly
    # labelled as in sample.
    takes["distance_decile"] = (
        takes
        .groupby("game_year")["distance_outside_zone"]
        .transform(lambda x: pd.qcut(x, 10, duplicates="drop"))
    )

    show_diagnostic()
    show_diagnostic(
        "Calibration by season and distance decile (IN SAMPLE -- set "
        "RUN_OUT_OF_FOLD_CHECK = True for the honest version):"
    )
    show_diagnostic(
        calibration_table(
            takes,
            ["game_year", "distance_decile"],
            "predicted_rate"
        )
        .round(4)
        .to_string()
    )


# --------------------------------------------------
# WHAT TAKING IT WAS WORTH
# --------------------------------------------------

ball_value = np.array([
    value_at_count(season, balls + 1, strikes)
    for season, balls, strikes in zip(
        opportunities["game_year"].astype(int),
        opportunities["balls"],
        opportunities["strikes"]
    )
])

called_strike_value = np.array([
    value_at_count(season, balls, strikes + 1)
    for season, balls, strikes in zip(
        opportunities["game_year"].astype(int),
        opportunities["balls"],
        opportunities["strikes"]
    )
])

opportunities["value_if_taken"] = (
    opportunities["called_strike_rate"] * called_strike_value
    + (1 - opportunities["called_strike_rate"]) * ball_value
)


# --------------------------------------------------
# WHAT SWINGING PRODUCED
# --------------------------------------------------

# foul_tip means the catcher held it, so it is a strike, not a foul
strike_descriptions = {
    "swinging_strike",
    "swinging_strike_blocked",
    "foul_tip",
}

foul_descriptions = {
    "foul",
}

in_play_descriptions = {
    "hit_into_play",
}

# A foul with two strikes leaves the count where it was
foul_value = np.array([
    value_at_count(season, balls, min(strikes + 1, 2))
    for season, balls, strikes in zip(
        opportunities["game_year"].astype(int),
        opportunities["balls"],
        opportunities["strikes"]
    )
])

opportunities["value_if_swung"] = np.nan

is_whiff = opportunities["description"].isin(strike_descriptions)
is_foul = opportunities["description"].isin(foul_descriptions)
is_in_play = opportunities["description"].isin(in_play_descriptions)

opportunities.loc[is_whiff, "value_if_swung"] = (
    called_strike_value[is_whiff.to_numpy()]
)

opportunities.loc[is_foul, "value_if_swung"] = (
    foul_value[is_foul.to_numpy()]
)

# Balls in play get the league value of what actually happened (see WHAT A
# BALL IN PLAY IS WORTH above). A chase that drops in for a hit is not
# treated as a mistake in hindsight.
opportunities.loc[is_in_play, "value_if_swung"] = [
    in_play_value_lookup[(season, outcome)]
    for season, outcome in zip(
        opportunities.loc[is_in_play, "game_year"].astype(int),
        in_play_outcome(opportunities.loc[is_in_play, "events"])
    )
]


# --------------------------------------------------
# xChase+ ONLY: WHAT THE CONTACT SHOULD HAVE PRODUCED
#
# With --expected-contact, a chase put in play is priced by how it was hit
# rather than where it landed. Within each season, the Chase+ value of the
# chases put in play (the league value of their actual outcome) is fit as
# a straight line in Savant's xwOBA:
#
#   expected in-play value = intercept + slope * xwOBA
#
# and the fitted line replaces the actual outcome's value. The slope is 1 / wOBA
# scale in this project's own RE24 units (published scales are about
# 1.2-1.25), so there is no outside constant to keep up to date.
#
# Least squares with an intercept makes the fitted values average exactly
# to the actual ones, so each season's league chase cost, and with it the
# Chase+ scale, is the same as the Chase+ run. Only which hitters got the
# runs moves.
#
# Both runs price balls in play context neutral, so Chase+ minus xChase+ is
# only contact luck: how the outcome compared with what xwOBA expected
# from the exit velocity and launch angle.
#
# Balls in play with no xwOBA (bunts, untracked balls) keep the value of
# their actual outcome and are counted.
# --------------------------------------------------

if EXPECTED_CONTACT:

    opportunities["xwoba"] = pd.to_numeric(
        opportunities["estimated_woba_using_speedangle"],
        errors="coerce"
    )

    xwoba_fit_rows = []

    for season in sorted(opportunities["game_year"].unique()):

        in_season = (opportunities["game_year"] == season).to_numpy()

        season_in_play = is_in_play.to_numpy() & in_season

        has_xwoba = (
            season_in_play
            & opportunities["xwoba"].notna().to_numpy()
        )

        in_play_count = int(season_in_play.sum())
        missing_count = in_play_count - int(has_xwoba.sum())

        if has_xwoba.sum() < 1000:
            raise RuntimeError(
                f"{season}: only {int(has_xwoba.sum()):,} chases put in "
                "play have an xwOBA. Rebuild the cleaned data with "
                "02_build_chase_dataset.py so it keeps "
                "estimated_woba_using_speedangle."
            )

        season_xwoba = opportunities.loc[has_xwoba, "xwoba"].to_numpy()
        # Still the Chase+ price here: the league value of the outcome
        season_actual = (
            opportunities.loc[has_xwoba, "value_if_swung"]
            .to_numpy()
        )

        slope, intercept = np.polyfit(season_xwoba, season_actual, 1)

        if slope <= 0:
            raise RuntimeError(
                f"{season}: the xwOBA line has a slope of {slope:.4f}. "
                "More xwOBA has to mean more runs; check the column."
            )

        fitted = intercept + slope * season_xwoba

        opportunities.loc[has_xwoba, "value_if_swung"] = fitted

        xwoba_fit_rows.append({
            "game_year": int(season),
            "chases_in_play": in_play_count,
            "without_xwoba": missing_count,
            "intercept": intercept,
            "slope": slope,
            "implied_woba_scale": 1 / slope,
            "r_squared": np.corrcoef(season_xwoba, season_actual)[0, 1] ** 2,
            "actual_mean": season_actual.mean(),
            "fitted_mean": fitted.mean(),
        })

        if missing_count > MISSING_XWOBA_WARNING_SHARE * in_play_count:
            print()
            print(
                f"WARNING: {season}: {missing_count:,} of "
                f"{in_play_count:,} chases put in play have no xwOBA "
                f"({missing_count / in_play_count:.1%}). They keep the "
                "value of their actual outcome."
            )

    xwoba_fit = pd.DataFrame(xwoba_fit_rows)

    # Least squares guarantees this. If it fails, the fit is wired wrong.
    if not np.allclose(
        xwoba_fit["actual_mean"],
        xwoba_fit["fitted_mean"],
        rtol=0,
        atol=1e-9
    ):
        raise RuntimeError(
            "The xwOBA fit does not preserve the average in-play value."
        )

    show_diagnostic_header("xChase+: IN-PLAY CHASES PRICED FROM xwOBA")
    show_diagnostic()
    show_diagnostic(xwoba_fit.round(4).to_string(index=False))
    show_detail()
    show_detail(
        "implied_woba_scale is 1 / slope. r_squared is how much of the "
        "in-play value (by outcome) xwOBA explains; the rest is what "
        "xChase+ treats as luck."
    )


# --------------------------------------------------
# THE COST
# --------------------------------------------------

opportunities["chase_cost"] = (
    opportunities["value_if_taken"]
    - opportunities["value_if_swung"]
)

# Takes cost nothing. Only swings at balls do.
opportunities.loc[
    opportunities["is_chase"] == 0,
    "chase_cost"
] = 0.0

unpriced = (
    (opportunities["is_chase"] == 1)
    & opportunities["chase_cost"].isna()
)

if unpriced.sum() > 0:

    print()
    print(
        f"WARNING: {int(unpriced.sum()):,} chases still cannot be "
        f"priced. Swing descriptions I have not handled:"
    )

    print(
        opportunities.loc[unpriced, "description"]
        .value_counts()
        .to_string()
    )

    print("Dropping them rather than calling them free.")

    opportunities = opportunities[~unpriced].copy()


# --------------------------------------------------
# WHAT A CHASE COSTS, BY COUNT
# --------------------------------------------------

chases = opportunities[opportunities["is_chase"] == 1]

cost_by_count = (
    chases
    .groupby(["balls", "strikes"])
    .agg(
        chases=("chase_cost", "size"),
        mean_cost=("chase_cost", "mean")
    )
    .reset_index()
)

show_diagnostic_header("AVERAGE COST OF ONE CHASE, BY COUNT (RUNS)")

show_diagnostic()
show_diagnostic(
    cost_by_count
    .pivot(index="balls", columns="strikes", values="mean_cost")
    .round(4)
    .to_string()
)

cheapest = cost_by_count["mean_cost"].min()
dearest = cost_by_count["mean_cost"].max()

show_diagnostic()
show_diagnostic(
    f"Cheapest count to chase in costs {cheapest:.4f} runs, "
    f"dearest costs {dearest:.4f}. "
    f"A {dearest / cheapest:.1f}x spread."
)


# --------------------------------------------------
# WHAT AN AVERAGE HITTER WOULD HAVE LOST (THE BASELINE)
#
# Two things vary between hitters that are not plate discipline:
#   - Hitters who work deep counts see more expensive counts to chase in.
#   - Some hitters are shown more pitches nowhere near the zone, which are
#     easy takes. This happens to feared hitters, and even more to hitters
#     pitchers expect to chase.
# So each pitch's baseline is what the league lost on average on the same
# kind of pitch: same season, count and distance bucket. Removing the
# easy-take credit can widen the spread between hitters, not only narrow
# it.
#
# The baseline is computed within each season, never pooled. Chase rate
# (28.6% / 28.3% / 30.5%) and zone rate (49.6% / 50.7% / 47.6%) moved
# across 2024/2025/2026, and 2026 added the ABS Challenge System. A pooled
# baseline would show a league-wide shift as every hitter moving together.
# The career table's shrinkage is the only place seasons meet.
# --------------------------------------------------

league_by_cell = (
    opportunities
    .groupby(["game_year", "balls", "strikes", "distance_bucket"])
    .agg(
        expected_cost_per_pitch=("chase_cost", "mean"),
        league_chase_rate=("is_chase", "mean"),
        league_pitches=("is_chase", "size")
    )
    .reset_index()
)

# Count-only baseline, kept to show what the distance adjustment changes.
league_by_count = (
    opportunities
    .groupby(["game_year", "balls", "strikes"])
    .agg(
        expected_cost_count_only=("chase_cost", "mean")
    )
    .reset_index()
)

opportunities = opportunities.merge(
    league_by_cell[
        [
            "game_year",
            "balls",
            "strikes",
            "distance_bucket",
            "expected_cost_per_pitch",
            "league_chase_rate"
        ]
    ],
    on=["game_year", "balls", "strikes", "distance_bucket"],
    how="left"
)

opportunities = opportunities.merge(
    league_by_count,
    on=["game_year", "balls", "strikes"],
    how="left"
)

# Edge cases:
#   - A pitch with a distance is always part of its own cell, so it always
#     has a baseline.
#   - A pitch with no distance (missing sz_top/sz_bot upstream) has no
#     bucket, so it falls back to its season's count-only baseline. That
#     is reported, because it also means that season's runs saved will not
#     add to exactly zero.
#   - A pitch WITH a distance that missed every bucket means the bucket
#     edges are wrong, and stops the script.
unknown_buckets = ~opportunities["distance_bucket"].isin(DISTANCE_LABELS)

no_distance = opportunities["distance_outside_zone"].isna()

if (unknown_buckets & ~no_distance).any():
    raise RuntimeError(
        f"{int((unknown_buckets & ~no_distance).sum()):,} opportunities "
        "have a distance outside every bucket. Check DISTANCE_BINS."
    )

if no_distance.any():

    print()
    print(
        f"WARNING: {int(no_distance.sum()):,} opportunities have no "
        "distance outside the zone. They are priced with their "
        "season's called-strike rate for the count and measured "
        "against their season's count-only baseline. Check "
        "sz_top/sz_bot upstream."
    )

    opportunities.loc[no_distance, "expected_cost_per_pitch"] = (
        opportunities.loc[no_distance, "expected_cost_count_only"]
    )

if opportunities["expected_cost_per_pitch"].isna().any():
    raise RuntimeError(
        "Some opportunities with a distance have no league baseline, "
        "which should be impossible. Check the cell merge."
    )

thin_cells = league_by_cell[
    league_by_cell["league_pitches"] < THIN_CELL_WARNING_PITCHES
]

if len(thin_cells) > 0:
    print()
    print(
        f"{len(thin_cells)} (season, count, distance) cells have fewer "
        f"than {THIN_CELL_WARNING_PITCHES} pitches, so their baselines "
        "are noisy:"
    )
    print(
        thin_cells[
            [
                "game_year",
                "balls",
                "strikes",
                "distance_bucket",
                "league_pitches",
            ]
        ]
        .to_string(index=False)
    )

# Positive means this pitch went better than the league average for the
# same kind of pitch in the same count and season.
opportunities["runs_saved"] = (
    opportunities["expected_cost_per_pitch"]
    - opportunities["chase_cost"]
)

# The same runs saved split in two (chase_model.split_choices_contact):
# choices is what the swing decision cost against the league in the cell,
# contact what the swing produced against the league's average chase
# there. They feed the two-part shrinkage that is carried beside the
# headline; runs_saved itself is not rebuilt from them. They are not
# saved in the pitch file: leak_rules.add_choices_contact rebuilds the
# same two numbers wherever a later step needs them.
opportunities["choices"], opportunities["contact"] = split_choices_contact(
    opportunities["expected_cost_per_pitch"].to_numpy(),
    opportunities["is_chase"].to_numpy(),
    opportunities["chase_cost"].to_numpy(),
    opportunities["league_chase_rate"].to_numpy(),
)

if not np.allclose(
    opportunities["choices"] + opportunities["contact"],
    opportunities["runs_saved"]
):
    raise RuntimeError(
        "choices + contact does not reproduce runs_saved. The split has "
        "to use the same cell as the baseline."
    )


# --------------------------------------------------
# A SECOND BASELINE THAT KNOWS THE PITCH (COMPARISON ONLY)
#
# The baseline above compares a hitter with the league on the same
# season, count and distance, but not the same pitch. A slider a foot off
# the plate is harder to take than a fastball a foot off, and pitchers do
# not throw the two at random: results/xchase/pitch_mix_confound.md finds
# that the share of breaking and offspeed pitches a hitter was shown
# correlates about -0.36 with xChase+, of which an estimated 5 to 8
# points between the 10th and 90th percentile hitters survives a
# within-hitter test. So every pitch is priced a second time against the
# league's cost in the same season, count, distance bucket AND pitch
# group (fastball / breaking / offspeed), and the hitter table carries
# the result beside the main number as runs_saved_pitch_group_per_600_pa
# and chase_plus_pitch_group.
#
# It is a comparison, not the headline, because the pitch mix a hitter
# sees is partly his own doing (pitchers throw sliders off the plate to
# hitters who chase them), so this baseline also removes part of the
# habit the stat is meant to measure. The gap between the two is the
# most a pitch-aware baseline could move anyone.
#
# Cells of a pitch group "other" (rare or unlabelled types), and any cell
# below PITCH_GROUP_CELL_MINIMUM pitches, fall back to the count x
# distance baseline, so a thin cell never prices a pitch.
# --------------------------------------------------

PITCH_GROUP_CELL_MINIMUM = 100

PITCH_GROUP_CELL = ["game_year", "balls", "strikes", "distance_bucket", "pitch_group"]

league_by_pitch_cell = (
    opportunities[opportunities["pitch_group"].isin(PITCH_GROUPS)]
    .groupby(PITCH_GROUP_CELL)
    .agg(
        expected_cost_pitch_group=("chase_cost", "mean"),
        pitch_cell_pitches=("is_chase", "size"),
    )
    .reset_index()
)

league_by_pitch_cell = league_by_pitch_cell[
    league_by_pitch_cell["pitch_cell_pitches"] >= PITCH_GROUP_CELL_MINIMUM
]

opportunities = opportunities.merge(
    league_by_pitch_cell[PITCH_GROUP_CELL + ["expected_cost_pitch_group"]],
    on=PITCH_GROUP_CELL,
    how="left"
)

pitch_cell_fallback = opportunities["expected_cost_pitch_group"].isna()

opportunities["expected_cost_pitch_group"] = (
    opportunities["expected_cost_pitch_group"]
    .fillna(opportunities["expected_cost_per_pitch"])
)

opportunities["runs_saved_pitch_group"] = (
    opportunities["expected_cost_pitch_group"]
    - opportunities["chase_cost"]
)

show_diagnostic()
show_diagnostic(
    f"Pitch-group baseline: {len(league_by_pitch_cell):,} season x count x "
    f"bucket x pitch-group cells with at least {PITCH_GROUP_CELL_MINIMUM} "
    f"pitches; {int(pitch_cell_fallback.sum()):,} opportunities "
    f"({pitch_cell_fallback.mean():.2%}, mostly pitch group 'other') fall "
    "back to the count x distance baseline."
)


# --------------------------------------------------
# QUALIFICATION FLOORS, BY SEASON
#
# Each floor is scaled by the season's games / the longest season's games,
# so a season in progress is not emptied by the calendar. This does not
# wave small samples through: they still get larger standard errors and
# more shrinkage.
# --------------------------------------------------

season_floors = (
    opportunities
    .groupby("game_year")
    .agg(
        league_opportunities=("is_chase", "size"),
        games=("game_pk", "nunique")
    )
    .reset_index()
)

longest_season_games = int(season_floors["games"].max())

season_floors["season_share"] = (
    season_floors["games"] / longest_season_games
)

if PRORATE_FLOORS_BY_SEASON_LENGTH:
    floor_scale = season_floors["season_share"]
else:
    floor_scale = 1.0

season_floors["minimum_opportunities"] = np.round(
    MINIMUM_OPPORTUNITIES_PER_SEASON * floor_scale
).astype(int)

season_floors["minimum_plate_appearances"] = np.round(
    MINIMUM_PLATE_APPEARANCES_PER_SEASON * floor_scale
).astype(int)

show_diagnostic_header("WHAT IT TAKES TO QUALIFY, SEASON BY SEASON")

show_diagnostic()
show_diagnostic(
    season_floors[
        [
            "game_year",
            "games",
            "season_share",
            "minimum_opportunities",
            "minimum_plate_appearances",
        ]
    ]
    .round(3)
    .to_string(index=False)
)

show_detail()
show_detail(
    f"No chase minimum. cost_per_chase is only shown for hitter-seasons "
    f"with at least {MINIMUM_CHASES_FOR_COST_PER_CHASE} chases (not "
    f"scaled by season length): below that, one ball in play can move "
    f"it by a whole between-hitter standard deviation."
)

partial_seasons = season_floors[season_floors["season_share"] < 0.98]

for _, season_row in partial_seasons.iterrows():

    show_diagnostic()
    show_diagnostic(
        f"{int(season_row['game_year'])} has "
        f"{int(season_row['games']):,} games against "
        f"{longest_season_games:,} in the fullest season "
        f"({season_row['season_share']:.0%}), so its floors are "
        f"scaled to match. Read that season as a partial one."
    )


# --------------------------------------------------
# PLATE APPEARANCES PER HITTER PER SEASON
#
# Counted from every analyzable pitch in the full pitch file, so this
# includes the walk-off plate appearances dropped from the opportunities.
# --------------------------------------------------

plate_appearance_counts = (
    df[df["is_analyzable"] == 1][
        ["batter", "game_year", "game_pk", "at_bat_number"]
    ]
    .drop_duplicates()
    .groupby(["batter", "game_year"])
    .size()
    .rename("plate_appearances")
    .reset_index()
)


# --------------------------------------------------
# ONE FIXED YARDSTICK ACROSS SEASONS (THE ANCHOR)
#
# runs_saved is relative to the hitter's own season, so every season
# averages to zero and seasons cannot be compared in absolute runs. So
# every pitch is priced a second time against the anchor season's league
# baseline. The cost side does not change, only the yardstick; the gap
# between runs_saved and runs_saved_vs_anchor is the league, not the
# hitter.
# --------------------------------------------------

if ANCHOR_SEASON is None:
    anchor_season = int(opportunities["game_year"].min())
else:
    anchor_season = int(ANCHOR_SEASON)

show_diagnostic()
show_diagnostic(f"Anchor season for cross-season comparison: {anchor_season}")

anchor_by_cell = (
    league_by_cell[
        league_by_cell["game_year"] == anchor_season
    ][
        [
            "balls",
            "strikes",
            "distance_bucket",
            "expected_cost_per_pitch"
        ]
    ]
    .rename(
        columns={
            "expected_cost_per_pitch": "expected_cost_anchor"
        }
    )
)

anchor_by_count = (
    league_by_count[
        league_by_count["game_year"] == anchor_season
    ][
        ["balls", "strikes", "expected_cost_count_only"]
    ]
    .rename(
        columns={
            "expected_cost_count_only": "anchor_count_only"
        }
    )
)

opportunities = opportunities.merge(
    anchor_by_cell,
    on=["balls", "strikes", "distance_bucket"],
    how="left"
)

opportunities = opportunities.merge(
    anchor_by_count,
    on=["balls", "strikes"],
    how="left"
)

# A cell can be missing from the anchor season specifically. Fall back to
# the anchor season's count-only baseline, then to the pitch's own
# season's baseline, so nothing silently becomes NaN.
opportunities["expected_cost_anchor"] = (
    opportunities["expected_cost_anchor"]
    .fillna(opportunities["anchor_count_only"])
    .fillna(opportunities["expected_cost_per_pitch"])
)

opportunities["runs_saved_vs_anchor"] = (
    opportunities["expected_cost_anchor"]
    - opportunities["chase_cost"]
)


# --------------------------------------------------
# AGGREGATE BY HITTER AND SEASON
#
# One row per hitter per season, never one row per hitter.
# --------------------------------------------------

# Squared chase costs are summed too, so the spread of a hitter's chase
# costs (and the standard error of cost_per_chase) can be computed from
# the totals. Takes contribute 0.
opportunities["chase_cost_squared"] = opportunities["chase_cost"] ** 2

hitter_seasons = (
    opportunities
    .groupby(["batter", "game_year"])
    .agg(
        opportunities=("is_chase", "size"),
        chases=("is_chase", "sum"),
        chase_rate=("is_chase", "mean"),
        total_cost=("chase_cost", "sum"),
        chase_cost_squared=("chase_cost_squared", "sum"),
        expected_cost=("expected_cost_per_pitch", "sum"),
        expected_cost_count_only=("expected_cost_count_only", "sum"),
        expected_cost_anchor=("expected_cost_anchor", "sum"),
        expected_cost_pitch_group=("expected_cost_pitch_group", "sum"),
        mean_runs_saved=("runs_saved", "mean"),
        standard_deviation=("runs_saved", "std"),
    )
    .reset_index()
)

hitter_seasons = hitter_seasons.merge(
    plate_appearance_counts,
    on=["batter", "game_year"],
    how="left"
)

hitter_seasons["chase_rate"] *= 100


def add_cost_per_chase(table):
    """
    Add cost_per_chase and its standard error, left blank below
    MINIMUM_CHASES_FOR_COST_PER_CHASE chases. Used for both the season and
    career tables (both carry chases, total_cost and chase_cost_squared).
    """

    chases = table["chases"].astype(float)

    table["cost_per_chase"] = table["total_cost"] / chases.where(chases > 0)

    # sample variance of the individual chase costs, from the running totals
    chase_cost_variance = (
        (
            table["chase_cost_squared"]
            - table["total_cost"] ** 2 / chases.where(chases > 0)
        )
        / (chases - 1).where(chases > 1)
    )

    table["cost_per_chase_se"] = np.sqrt(
        chase_cost_variance.clip(lower=0) / chases.where(chases > 0)
    )

    too_few = chases < MINIMUM_CHASES_FOR_COST_PER_CHASE

    table.loc[too_few, ["cost_per_chase", "cost_per_chase_se"]] = np.nan

    return table


hitter_seasons = add_cost_per_chase(hitter_seasons)

# Scale from "per opportunity" to "per 600 plate appearances". A hitter
# who sees more out-of-zone pitches per plate appearance has more chances
# to gain or lose, and this carries that through.
hitter_seasons["scale_to_600_pa"] = (
    hitter_seasons["opportunities"]
    / hitter_seasons["plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

hitter_seasons["runs_saved_per_600_pa"] = (
    hitter_seasons["mean_runs_saved"]
    * hitter_seasons["scale_to_600_pa"]
)

# The same number against the anchor season's league. Use this column to
# compare seasons in absolute runs.
hitter_seasons["runs_saved_vs_anchor_per_600_pa"] = (
    (hitter_seasons["expected_cost_anchor"] - hitter_seasons["total_cost"])
    / hitter_seasons["plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

# The count-only version, for comparison only
hitter_seasons["runs_saved_count_only_per_600_pa"] = (
    (hitter_seasons["expected_cost_count_only"] - hitter_seasons["total_cost"])
    / hitter_seasons["plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

# The pitch-group version (count x distance x pitch group baseline), for
# comparison only
hitter_seasons["runs_saved_pitch_group_per_600_pa"] = (
    (hitter_seasons["expected_cost_pitch_group"] - hitter_seasons["total_cost"])
    / hitter_seasons["plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

# Standard error of the hitter's mean, on the same scale. It treats
# pitches as independent; pitches within a game are weakly correlated, so
# this is slightly optimistic but does not change the ranking.
# 27_check_shrinkage.py measures by how much: clustering by game raises
# the median hitter's standard error by about 1% (0.8-1.4% a season on
# xChase+, 0.1-1.2% on Chase+), clustering by plate appearance by 0.4%
# or less.
hitter_seasons["standard_error_per_600_pa"] = (
    hitter_seasons["standard_deviation"]
    / np.sqrt(hitter_seasons["opportunities"])
    * hitter_seasons["scale_to_600_pa"]
)

# The two parts of runs saved per hitter-season, on the same scale, with
# their sampling variances and covariance (pitches independent, as above).
# The two parts add up to runs_saved_per_600_pa, and variance + variance
# + 2 x covariance is standard_error_per_600_pa squared; both are checked
# on the qualified rows below. A separate pass over the pitches, so the
# table above is built exactly as it was.
opportunities["choices_squared"] = opportunities["choices"] ** 2
opportunities["contact_squared"] = opportunities["contact"] ** 2
opportunities["choices_x_contact"] = (
    opportunities["choices"] * opportunities["contact"]
)

part_sums = (
    opportunities
    .groupby(["batter", "game_year"])
    .agg(
        mean_choices=("choices", "mean"),
        mean_contact=("contact", "mean"),
        choices_squared=("choices_squared", "sum"),
        contact_squared=("contact_squared", "sum"),
        choices_x_contact=("choices_x_contact", "sum"),
    )
    .reset_index()
)

opportunities = opportunities.drop(
    columns=["choices_squared", "contact_squared", "choices_x_contact"]
)

hitter_seasons = hitter_seasons.merge(
    part_sums,
    on=["batter", "game_year"],
    how="left",
    validate="one_to_one"
)


def sampling_covariance_of_means(sum_of_products, mean_a, mean_b, table):
    """
    Sampling covariance of two per-pitch means, per 600 PA, from the
    running sums (sample covariance with n - 1, over n pitches). Blank for
    a hitter-season with one opportunity, like standard_deviation.
    """

    pitches_seen = table["opportunities"].astype(float)

    covariance = (
        (sum_of_products - pitches_seen * mean_a * mean_b)
        / (pitches_seen - 1).where(pitches_seen > 1)
    )

    return covariance / pitches_seen * table["scale_to_600_pa"] ** 2


hitter_seasons["choices_per_600_pa"] = (
    hitter_seasons["mean_choices"]
    * hitter_seasons["scale_to_600_pa"]
)

hitter_seasons["contact_per_600_pa"] = (
    hitter_seasons["mean_contact"]
    * hitter_seasons["scale_to_600_pa"]
)

hitter_seasons["choices_sampling_variance"] = sampling_covariance_of_means(
    hitter_seasons["choices_squared"],
    hitter_seasons["mean_choices"],
    hitter_seasons["mean_choices"],
    hitter_seasons
)

hitter_seasons["contact_sampling_variance"] = sampling_covariance_of_means(
    hitter_seasons["contact_squared"],
    hitter_seasons["mean_contact"],
    hitter_seasons["mean_contact"],
    hitter_seasons
)

hitter_seasons["choices_contact_sampling_covariance"] = (
    sampling_covariance_of_means(
        hitter_seasons["choices_x_contact"],
        hitter_seasons["mean_choices"],
        hitter_seasons["mean_contact"],
        hitter_seasons
    )
)


# --------------------------------------------------
# THE LEAGUE'S CHASE DAMAGE, AND CHASE+
#
#   chase_plus = 100 + 100 * runs saved per 600 PA
#                          / league chase cost per 600 PA
#
# The league number is every run that season's hitters lost to chasing,
# per 600 PA, over EVERY hitter-season (qualified or not), so it does not
# move with the floors. Because the baseline is built from the same
# pitches, it is also what an average hitter is expected to lose, so it is
# on the same scale as runs saved. Weighted by PA, the league averages
# exactly 100; qualified regulars sit a little above it.
#
# Chase+ is one straight line through runs saved per season, so it ranks
# hitters exactly like runs saved, and shrinking before or after the
# conversion gives the same number. (A ratio to the hitter's own expected
# damage was tested and dropped: unstable for small samples, and it only
# averages to 100 under an odd weighting.)
# --------------------------------------------------

league_chase_damage = (
    hitter_seasons
    .groupby("game_year")
    .agg(
        league_plate_appearances=("plate_appearances", "sum"),
        league_total_cost=("total_cost", "sum"),
    )
    .reset_index()
)

league_chase_damage["league_chase_cost_per_600_pa"] = (
    league_chase_damage["league_total_cost"]
    / league_chase_damage["league_plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

bad_scale = (
    ~np.isfinite(league_chase_damage["league_chase_cost_per_600_pa"])
    | (league_chase_damage["league_chase_cost_per_600_pa"] <= 0)
)

if bad_scale.any():
    raise RuntimeError(
        "League chase cost per 600 PA has to be positive in every "
        "season for Chase+ to mean anything. Check the pricing."
    )

hitter_seasons = hitter_seasons.merge(
    league_chase_damage[["game_year", "league_chase_cost_per_600_pa"]],
    on="game_year",
    how="left"
)

hitter_seasons["chase_plus_raw"] = (
    100
    + 100
    * hitter_seasons["runs_saved_per_600_pa"]
    / hitter_seasons["league_chase_cost_per_600_pa"]
)

hitter_seasons["chase_plus_se"] = (
    100
    * hitter_seasons["standard_error_per_600_pa"]
    / hitter_seasons["league_chase_cost_per_600_pa"]
)


# --------------------------------------------------
# WHO QUALIFIES
# --------------------------------------------------

hitter_seasons = hitter_seasons.merge(
    season_floors[
        [
            "game_year",
            "minimum_opportunities",
            "minimum_plate_appearances",
        ]
    ],
    on="game_year",
    how="left"
)

meets_the_floors = (
    (
        hitter_seasons["opportunities"]
        >= hitter_seasons["minimum_opportunities"]
    )
    & (
        hitter_seasons["plate_appearances"]
        >= hitter_seasons["minimum_plate_appearances"]
    )
    & (hitter_seasons["standard_error_per_600_pa"] > 0)
    & hitter_seasons["standard_error_per_600_pa"].notna()
)

qualified = hitter_seasons[meets_the_floors].copy()

# The two parts have to be the same runs saved and the same standard
# error, split. Checked on the qualified rows only: a hitter-season with
# one opportunity has no standard deviation at all.
if not np.allclose(
    qualified["choices_per_600_pa"] + qualified["contact_per_600_pa"],
    qualified["runs_saved_per_600_pa"],
    rtol=0,
    atol=1e-9
):
    raise RuntimeError(
        "choices_per_600_pa + contact_per_600_pa is not "
        "runs_saved_per_600_pa for some qualified hitter-season."
    )

if not np.allclose(
    qualified["choices_sampling_variance"]
    + qualified["contact_sampling_variance"]
    + 2 * qualified["choices_contact_sampling_covariance"],
    qualified["standard_error_per_600_pa"] ** 2,
    rtol=0,
    atol=1e-9
):
    raise RuntimeError(
        "The sampling variances of choices and contact do not add up to "
        "standard_error_per_600_pa squared for some qualified hitter-season."
    )

show_diagnostic()
show_diagnostic("Hitter-seasons in the data, and how many cleared the floors:")

qualification_summary = (
    hitter_seasons
    .assign(
        qualified=meets_the_floors.astype(int),
        blank_cost_per_chase=(
            meets_the_floors
            & (hitter_seasons["chases"] < MINIMUM_CHASES_FOR_COST_PER_CHASE)
        ).astype(int),
    )
    .groupby("game_year")
    .agg(
        hitter_seasons=("batter", "size"),
        qualified=("qualified", "sum"),
        median_opportunities=("opportunities", "median"),
        qualified_with_blank_cost_per_chase=("blank_cost_per_chase", "sum"),
    )
)

show_diagnostic()
show_diagnostic(qualification_summary.to_string())


# --------------------------------------------------
# SHRINK TOWARD THE LEAGUE, WITHIN EACH SEASON
#
# Whoever has the least data is most likely to land at an extreme (the
# winner's curse). The DerSimonian-Laird estimator measures how much
# hitters really differ (tau^2), then each hitter is pulled toward the
# season's inverse-variance-weighted mean by
#
#   shrinkage_factor = SE^2 / (SE^2 + tau^2)
#
# The prior is fit one season at a time, like the baseline: the spread
# between hitters is itself a fact about a season.
# --------------------------------------------------

# estimate_between_hitter_variance (DerSimonian-Laird) is in chase_model.py.


seasons = sorted(qualified["game_year"].unique())

shrunk_seasons = []

shrinkage_rows = []

for season in seasons:

    one_season = qualified[
        qualified["game_year"] == season
    ].copy()

    tau_squared, pooled_mean, q_statistic = (
        estimate_between_hitter_variance(
            one_season["runs_saved_per_600_pa"],
            one_season["standard_error_per_600_pa"]
        )
    )

    sampling_variance = (
        one_season["standard_error_per_600_pa"] ** 2
    )

    if tau_squared > 0:

        one_season["shrinkage_factor"] = (
            sampling_variance
            / (sampling_variance + tau_squared)
        )

    else:

        # No real spread between hitters: everyone collapses to the mean
        one_season["shrinkage_factor"] = 1.0

    one_season["runs_saved_shrunk"] = (
        one_season["runs_saved_per_600_pa"]
        - one_season["shrinkage_factor"]
        * (one_season["runs_saved_per_600_pa"] - pooled_mean)
    )

    one_season["season_pooled_mean"] = pooled_mean

    # The anchored column is the same hitter with the league yardstick
    # swapped. The only noisy part is the cost of his own decisions, which
    # has just been shrunk. The swap itself (anchor baseline minus own
    # baseline over the pitches he saw) is fixed by which pitches he saw,
    # so it is added back unshrunk. In the anchor season the two shrunk
    # columns are then identical.
    one_season["runs_saved_vs_anchor_shrunk"] = (
        one_season["runs_saved_shrunk"]
        + (
            one_season["runs_saved_vs_anchor_per_600_pa"]
            - one_season["runs_saved_per_600_pa"]
        )
    )

    # Ranks are within season too.
    one_season["chase_rate_rank"] = (
        one_season["chase_rate"].rank(ascending=True)
    )

    one_season["value_rank"] = (
        one_season["runs_saved_shrunk"].rank(ascending=False)
    )

    one_season["rank_gap"] = (
        one_season["chase_rate_rank"]
        - one_season["value_rank"]
    )

    shrunk_seasons.append(one_season)

    shrinkage_rows.append(
        {
            "game_year": season,
            "hitters": len(one_season),
            "true_spread": np.sqrt(tau_squared),
            "pooled_mean": pooled_mean,
            "median_shrinkage": one_season["shrinkage_factor"].median(),
            "opportunities_vs_shrinkage": one_season["opportunities"].corr(
                one_season["shrinkage_factor"]
            ),
        }
    )

qualified = pd.concat(shrunk_seasons, ignore_index=True)

shrinkage_summary = pd.DataFrame(shrinkage_rows)

# The headline Chase+ comes from the shrunk runs saved.
qualified["chase_plus"] = (
    100
    + 100
    * qualified["runs_saved_shrunk"]
    / qualified["league_chase_cost_per_600_pa"]
)

# The pitch-group comparison on the same scale: raw, and shrunk with the
# hitter's own shrinkage factor (the standard error is the same number of
# pitches either way) toward the pitch-group version's own
# inverse-variance-weighted mean.
qualified["chase_plus_pitch_group_raw"] = (
    100
    + 100
    * qualified["runs_saved_pitch_group_per_600_pa"]
    / qualified["league_chase_cost_per_600_pa"]
)

pitch_group_shrunk = []

for season in seasons:

    one_season = qualified[qualified["game_year"] == season]
    weights = 1.0 / one_season["standard_error_per_600_pa"] ** 2
    pooled = (
        np.sum(weights * one_season["runs_saved_pitch_group_per_600_pa"])
        / np.sum(weights)
    )

    pitch_group_shrunk.append(
        one_season["runs_saved_pitch_group_per_600_pa"]
        - one_season["shrinkage_factor"]
        * (one_season["runs_saved_pitch_group_per_600_pa"] - pooled)
    )

qualified["runs_saved_pitch_group_shrunk"] = pd.concat(pitch_group_shrunk)

qualified["chase_plus_pitch_group"] = (
    100
    + 100
    * qualified["runs_saved_pitch_group_shrunk"]
    / qualified["league_chase_cost_per_600_pa"]
)

qualified["pitch_group_shift"] = (
    qualified["chase_plus_pitch_group"] - qualified["chase_plus"]
)

# chase_plus_se is the standard error of the unshrunk measurement. The
# uncertainty left after shrinkage is smaller, by sqrt(1 - shrinkage_factor).
qualified["chase_plus_posterior_sd"] = (
    qualified["chase_plus_se"]
    * np.sqrt(1 - qualified["shrinkage_factor"])
)


# --------------------------------------------------
# THE TWO-PART SHRINKAGE (BESIDE THE HEADLINE, NEVER INSTEAD OF IT)
#
# The headline pulls a hitter's whole total toward the mean by one factor.
# But the total is two things with very different reliability: the swing
# choices (about 0.93 in a full season) and what the swings produced
# (about 0.67). Here the two are shrunk together, one season at a time
# over the same qualified hitters: a 2 x 2 prior covariance (each part's
# own spread and their correlation, which is negative: hitters who swing
# at more of it get more out of the swings) fit by EM, a prior mean, then
# each hitter's posterior given his own 2 x 2 sampling covariance. The
# shrunk total is the sum of the two posterior parts.
#
# Two things differ from the headline by construction.
#
# The level. The prior means are the plain means of the two parts over
# the season's qualified hitters, every hitter counted once
# (chase_model.two_part_prior). The covariance still comes from the EM
# with the mean left free; only the mean is replaced. The EM's own mean
# weights hitters by (prior + sampling)^-1 and comes out under the plain
# mean of contact, because a hitter's contact part is noisier the better
# it is (one long hit on a chase raises his mean and his variance
# together). Shrunk toward it, the number sat about 0.12 runs per 600 PA
# low on xChase+ and 0.48 on Chase+. That version was the saved one
# until 2026-12-06; its means are kept as fitted_mean_choices and
# fitted_mean_contact in shrinkage_comparison.csv, so it can be rebuilt.
# Shrunk toward the plain means the number still sits a little low,
# about 0.04 runs on xChase+ and 0.16 on Chase+ in step 27's
# measurement. The average of (raw minus posterior) works part by part:
# each part's gap (plain minus fitted mean) times choices_weight_kept or
# contact_weight_kept, averaged over hitters, added up. The fitted mean
# of choices sits above its plain mean, so its term (about -0.1 runs)
# cancels most of the contact term on xChase+ (+0.12 to +0.18) and
# 35-50% of it on Chase+ (+0.22 to +0.31; chase_model.two_part_prior).
# The headline's weights favour light chasers, who have smaller standard
# errors, so its target sits well above the plain mean (1.7 to 3.3
# points on xChase+) and its mean about 0.3 runs above it. So the
# two-part number sits about a point below the headline on average on
# xChase+ and one to one and a half on Chase+ (shift_mean in
# shrinkage_comparison.csv). The plain means were chosen after the
# fitted-mean version's miss was seen on 2021-2026, so those seasons
# describe this choice and do not test it (27_check_shrinkage.py, "The
# shrink target and the level", and its 2027 fold).
#
# The direction. A hitter can end further from the target than his raw
# number (a strong choices part with the contact part discounted, or the
# reverse), which the headline never does.
#
# Nothing above this block reads anything below it.
# --------------------------------------------------

two_part_seasons = []

two_part_prior_rows = []

for season in seasons:

    one_season = qualified[qualified["game_year"] == season]

    parts = one_season[
        ["choices_per_600_pa", "contact_per_600_pa"]
    ].to_numpy()

    sampling_covariances = np.empty((len(one_season), 2, 2))
    sampling_covariances[:, 0, 0] = one_season["choices_sampling_variance"]
    sampling_covariances[:, 1, 1] = one_season["contact_sampling_variance"]
    sampling_covariances[:, 0, 1] = (
        one_season["choices_contact_sampling_covariance"]
    )
    sampling_covariances[:, 1, 0] = sampling_covariances[:, 0, 1]

    # the plain means (the mean used), the EM's fitted means (kept for
    # the record) and the EM's covariance
    prior_mean, fitted_mean, prior_covariance = two_part_prior(
        parts, sampling_covariances
    )

    posterior, posterior_covariance, part_weights = shrink_components(
        parts, sampling_covariances, prior_mean, prior_covariance
    )

    two_part_seasons.append(
        pd.DataFrame(
            {
                "choices_shrunk": posterior[:, 0],
                "contact_shrunk": posterior[:, 1],
                "runs_saved_shrunk_two_part": posterior.sum(axis=1),
                "two_part_posterior_sd_runs": np.sqrt(
                    posterior_covariance.sum(axis=(1, 2))
                ),
                # what one more raw run of choices (of contact) adds to
                # the shrunk total
                "choices_weight_kept": part_weights[:, :, 0].sum(axis=1),
                "contact_weight_kept": part_weights[:, :, 1].sum(axis=1),
            },
            index=one_season.index
        )
    )

    # The headline's tau with the random-effects weights, for the target
    # comparison only: what the headline's target would be if hitters
    # were weighted by 1 / (SE^2 + tau^2) instead of 1 / SE^2.
    headline_spread = shrinkage_summary.loc[
        shrinkage_summary["game_year"] == season, "true_spread"
    ].iloc[0]

    random_effects_weights = 1.0 / (
        one_season["standard_error_per_600_pa"] ** 2 + headline_spread ** 2
    )

    two_part_prior_rows.append({
        "game_year": int(season),
        "prior_mean_choices": prior_mean[0],
        "prior_mean_contact": prior_mean[1],
        "fitted_mean_choices": fitted_mean[0],
        "fitted_mean_contact": fitted_mean[1],
        "prior_sd_choices": np.sqrt(prior_covariance[0, 0]),
        "prior_sd_contact": np.sqrt(prior_covariance[1, 1]),
        "prior_correlation": (
            prior_covariance[0, 1]
            / np.sqrt(prior_covariance[0, 0] * prior_covariance[1, 1])
        ),
        "median_sampling_sd_choices": np.sqrt(
            one_season["choices_sampling_variance"].median()
        ),
        "median_sampling_sd_contact": np.sqrt(
            one_season["contact_sampling_variance"].median()
        ),
        "random_effects_mean_runs": (
            np.sum(random_effects_weights * one_season["runs_saved_per_600_pa"])
            / np.sum(random_effects_weights)
        ),
    })

qualified = qualified.join(pd.concat(two_part_seasons))

two_part_priors = pd.DataFrame(two_part_prior_rows)

qualified["chase_plus_two_part"] = (
    100
    + 100
    * qualified["runs_saved_shrunk_two_part"]
    / qualified["league_chase_cost_per_600_pa"]
)

qualified["chase_plus_two_part_posterior_sd"] = (
    100
    * qualified["two_part_posterior_sd_runs"]
    / qualified["league_chase_cost_per_600_pa"]
)

qualified["two_part_shift"] = (
    qualified["chase_plus_two_part"] - qualified["chase_plus"]
)

show_diagnostic_header("HOW MUCH DO HITTERS REALLY DIFFER, SEASON BY SEASON")

show_diagnostic()
show_diagnostic(shrinkage_summary.round(3).to_string(index=False))

show_detail()
show_detail(
    "true_spread is real hitter-to-hitter difference in runs per "
    "600 PA with measurement noise taken out. A raw number far "
    "outside it is much more likely to be a small sample than a "
    "special player."
)

show_detail()
show_detail(
    "opportunities_vs_shrinkage must be negative in every season: "
    "more data has to mean less shrinkage."
)

if (shrinkage_summary["opportunities_vs_shrinkage"] > 0).any():
    print("WARNING: wrong sign somewhere. Stop and check before reading on.")


# --------------------------------------------------
# NAMES
# --------------------------------------------------

def attach_names(table, id_column="batter"):
    """
    Add a 'player' column from the Chadwick player register, which keeps
    names as written (McCann, LeMahieu, Acuña), so nothing is re-cased.
    The register is downloaded once and cached in data/raw/, so reruns get
    the same names without a network call. If it cannot be loaded, print
    why and return the table unchanged.
    """

    try:

        if PLAYER_REGISTER_FILE.exists():

            register = pd.read_parquet(PLAYER_REGISTER_FILE)

        else:

            from pybaseball import chadwick_register

            register = chadwick_register()[
                ["key_mlbam", "name_first", "name_last"]
            ]

            PLAYER_REGISTER_FILE.parent.mkdir(parents=True, exist_ok=True)
            register.to_parquet(PLAYER_REGISTER_FILE, index=False)

        # One name per id. A duplicated id in the register would otherwise
        # duplicate that hitter's rows in the merge.
        lookup = (
            register
            .dropna(subset=["key_mlbam"])
            .drop_duplicates(subset="key_mlbam")
        )

        lookup = pd.DataFrame({
            id_column: lookup["key_mlbam"].astype(int),
            "player": (
                lookup["name_first"].str.strip()
                + " "
                + lookup["name_last"].str.strip()
            ),
        })

        named = table.merge(
            lookup,
            on=id_column,
            how="left",
            validate="many_to_one"
        )

        if len(named) != len(table):
            raise RuntimeError("the name merge changed the number of rows")

        return named

    except Exception as error:

        print(f"Could not look up player names ({error}).")

        return table


show_detail()
show_detail("Looking up player names...")

qualified = attach_names(qualified)

thin_chase_samples = qualified[
    qualified["chases"] < CHASE_COUNT_WARNING_BELOW
]

if len(thin_chase_samples) > 0:

    print()
    print(
        f"WARNING: {len(thin_chase_samples)} qualified hitter-season(s) "
        f"with fewer than {CHASE_COUNT_WARNING_BELOW} chases. That is "
        "below the range where the standard error was checked, so read "
        "them with extra care:"
    )
    print(
        thin_chase_samples[
            [
                column
                for column in [
                    "player",
                    "batter",
                    "game_year",
                    "opportunities",
                    "chases",
                    "standard_error_per_600_pa",
                ]
                if column in thin_chase_samples.columns
            ]
        ]
        .to_string(index=False)
    )


# --------------------------------------------------
# THE CAREER TABLE
#
# Each hitter's QUALIFIED seasons added up. Seasons that did not qualify
# are not folded in, which is why seasons_qualified is carried alongside.
# --------------------------------------------------

# The variance of a sum of independent pieces is the sum of their
# variances, so each season contributes its own squared spread.
qualified["variance_component"] = (
    (
        qualified["standard_error_per_600_pa"]
        * qualified["plate_appearances"]
        / PLATE_APPEARANCES_PER_SEASON
    )
    ** 2
)

# A career crosses several league environments, so its Chase+ scale is
# the PA-weighted average of its seasons' scales.
qualified["league_cost_x_pa"] = (
    qualified["league_chase_cost_per_600_pa"]
    * qualified["plate_appearances"]
)

career = (
    qualified
    .groupby("batter")
    .agg(
        seasons_qualified=("game_year", "nunique"),
        first_season=("game_year", "min"),
        last_season=("game_year", "max"),
        plate_appearances=("plate_appearances", "sum"),
        opportunities=("opportunities", "sum"),
        chases=("chases", "sum"),
        total_cost=("total_cost", "sum"),
        chase_cost_squared=("chase_cost_squared", "sum"),
        expected_cost=("expected_cost", "sum"),
        expected_cost_count_only=("expected_cost_count_only", "sum"),
        expected_cost_anchor=("expected_cost_anchor", "sum"),
        variance_total=("variance_component", "sum"),
        league_cost_x_pa=("league_cost_x_pa", "sum"),
    )
    .reset_index()
)

career["chase_rate"] = (
    100 * career["chases"] / career["opportunities"]
)

career = add_cost_per_chase(career)

career["runs_saved_per_600_pa"] = (
    (career["expected_cost"] - career["total_cost"])
    / career["plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

career["runs_saved_vs_anchor_per_600_pa"] = (
    (career["expected_cost_anchor"] - career["total_cost"])
    / career["plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

career["runs_saved_count_only_per_600_pa"] = (
    (career["expected_cost_count_only"] - career["total_cost"])
    / career["plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

career["standard_error_per_600_pa"] = (
    np.sqrt(career["variance_total"])
    / career["plate_appearances"]
    * PLATE_APPEARANCES_PER_SEASON
)

career = career[
    (career["standard_error_per_600_pa"] > 0)
    & career["standard_error_per_600_pa"].notna()
].copy()

# Career shrinkage: one prior across all career lines (the one place where
# seasons are combined).
career_tau_squared, career_mean, career_q = (
    estimate_between_hitter_variance(
        career["runs_saved_per_600_pa"],
        career["standard_error_per_600_pa"]
    )
)

career_sampling_variance = career["standard_error_per_600_pa"] ** 2

if career_tau_squared > 0:

    career["shrinkage_factor"] = (
        career_sampling_variance
        / (career_sampling_variance + career_tau_squared)
    )

else:

    career["shrinkage_factor"] = 1.0

career["runs_saved_shrunk"] = (
    career["runs_saved_per_600_pa"]
    - career["shrinkage_factor"]
    * (career["runs_saved_per_600_pa"] - career_mean)
)

# Career Chase+ on the PA-weighted league scale. This makes a career's raw
# Chase+ the average of its seasons' raw Chase+, weighted by plate
# appearances times each season's scale.
career["league_chase_cost_per_600_pa"] = (
    career["league_cost_x_pa"]
    / career["plate_appearances"]
)

career["chase_plus_raw"] = (
    100
    + 100
    * career["runs_saved_per_600_pa"]
    / career["league_chase_cost_per_600_pa"]
)

career["chase_plus"] = (
    100
    + 100
    * career["runs_saved_shrunk"]
    / career["league_chase_cost_per_600_pa"]
)

career["chase_plus_se"] = (
    100
    * career["standard_error_per_600_pa"]
    / career["league_chase_cost_per_600_pa"]
)

career["chase_plus_posterior_sd"] = (
    career["chase_plus_se"]
    * np.sqrt(1 - career["shrinkage_factor"])
)

career["chase_rate_rank"] = career["chase_rate"].rank(ascending=True)

career["value_rank"] = career["runs_saved_shrunk"].rank(ascending=False)

career["rank_gap"] = career["chase_rate_rank"] - career["value_rank"]

career = attach_names(career)

# The per-season league_cost_x_pa column stays on `qualified` a little
# longer, for the career check further down.
career = career.drop(columns=["variance_total", "league_cost_x_pa"])


# --------------------------------------------------
# LEAGUE AVERAGE
# --------------------------------------------------

show_diagnostic_header("LEAGUE AVERAGE, SEASON BY SEASON")

league_by_season = (
    opportunities
    .groupby("game_year")
    .agg(
        opportunities=("is_chase", "size"),
        chases=("is_chase", "sum"),
        total_cost=("chase_cost", "sum"),
    )
)

league_by_season["chase_rate"] = (
    100 * league_by_season["chases"] / league_by_season["opportunities"]
)

league_by_season["cost_per_chase"] = (
    league_by_season["total_cost"] / league_by_season["chases"]
)

show_diagnostic()
show_diagnostic(
    league_by_season[
        ["opportunities", "chases", "chase_rate", "cost_per_chase"]
    ]
    .round(4)
    .to_string()
)

show_detail()
show_detail(
    "That movement between seasons is exactly why each one is "
    "priced against itself. By construction the average hitter "
    "saves zero runs against the average hitter *in his own "
    "season* (every hitter-season weighted by plate appearances), "
    "so each table below is entirely about the spread around that."
)


# --------------------------------------------------
# THE CHASE+ SCALE, SEASON BY SEASON
#
# One row per season: the league's chase damage and where it came from,
# Chase+ points per run, and where the qualified hitters landed.
# league_average_chase_plus (every hitter-season, PA-weighted) must be
# 100.000.
# --------------------------------------------------

show_diagnostic_header("THE CHASE+ SCALE, SEASON BY SEASON")

spread_by_season = shrinkage_summary.set_index("game_year")

chase_plus_scale_rows = []

for season in seasons:

    everyone = hitter_seasons[hitter_seasons["game_year"] == season]
    regulars = qualified[qualified["game_year"] == season]

    scale = float(everyone["league_chase_cost_per_600_pa"].iloc[0])

    chase_plus_scale_rows.append({
        "game_year": int(season),
        "league_plate_appearances": int(everyone["plate_appearances"].sum()),
        "opportunities_per_pa": (
            everyone["opportunities"].sum()
            / everyone["plate_appearances"].sum()
        ),
        "league_chase_rate": (
            100 * everyone["chases"].sum() / everyone["opportunities"].sum()
        ),
        "league_cost_per_chase": (
            everyone["total_cost"].sum() / everyone["chases"].sum()
        ),
        "league_chase_cost_per_600_pa": scale,
        "chase_plus_points_per_run": 100 / scale,
        "runs_saved_for_110": 0.10 * scale,
        "runs_saved_for_130": 0.30 * scale,
        "league_average_chase_plus": np.average(
            everyone["chase_plus_raw"],
            weights=everyone["plate_appearances"]
        ),
        "qualified": len(regulars),
        "qualified_mean_chase_plus": regulars["chase_plus"].mean(),
        "qualified_pa_weighted_chase_plus": np.average(
            regulars["chase_plus"],
            weights=regulars["plate_appearances"]
        ),
        "qualified_median_chase_plus": regulars["chase_plus"].median(),
        "qualified_sd_chase_plus": regulars["chase_plus"].std(),
        "qualified_sd_chase_plus_raw": regulars["chase_plus_raw"].std(),
        "talent_sd_chase_plus": (
            100 * spread_by_season.loc[season, "true_spread"] / scale
        ),
        "shrink_target_chase_plus": (
            100 + 100 * spread_by_season.loc[season, "pooled_mean"] / scale
        ),
        "median_chase_plus_se": regulars["chase_plus_se"].median(),
    })

chase_plus_scale = pd.DataFrame(chase_plus_scale_rows)

show_diagnostic()
show_diagnostic(
    chase_plus_scale
    .set_index("game_year")
    .T
    .round(3)
    .to_string()
)

show_detail()
show_detail(
    "100 is the league: every hitter-season that season, weighted by "
    "plate appearances. Qualified regulars average a little above it "
    "because the part-timers who do not qualify chase worse. 130 "
    "means he saved runs worth 30% of what an average hitter lost to "
    "chasing per plate appearance that season, which is "
    "runs_saved_for_130 runs per 600 PA -- more runs in a season "
    "whose league lost more. talent_sd_chase_plus is how far apart "
    "hitters really are on this scale once measurement noise is "
    "taken out."
)


# --------------------------------------------------
# CHECKS ON THE CHASE+ SCALE
#
# Things that must hold if every piece above agrees. A failure prints a
# WARNING.
# --------------------------------------------------

chase_plus_problems = []

for season in seasons:

    season_pitches = opportunities[opportunities["game_year"] == season]

    # The baseline is built from these same pitches, so the league's runs
    # saved must add up to zero.
    league_runs_saved = (
        season_pitches["expected_cost_per_pitch"]
        - season_pitches["chase_cost"]
    ).sum()

    if abs(league_runs_saved) > 1e-6 * season_pitches["chase_cost"].sum():
        chase_plus_problems.append(
            f"{int(season)}: league runs saved add up to "
            f"{league_runs_saved:+.6f}, not zero"
        )

    regulars = qualified[qualified["game_year"] == season]

    in_value_order = regulars.sort_values("runs_saved_shrunk")["chase_plus"]

    if not in_value_order.is_monotonic_increasing:
        chase_plus_problems.append(
            f"{int(season)}: chase_plus does not rank hitters the same "
            "way runs_saved_shrunk does"
        )

    wrong_side = (
        (regulars["chase_plus"] - 100) * regulars["runs_saved_shrunk"]
        < -1e-9
    )

    if wrong_side.any():
        chase_plus_problems.append(
            f"{int(season)}: {int(wrong_side.sum())} hitters are above "
            "100 with negative runs saved, or the other way round"
        )

off_100 = (chase_plus_scale["league_average_chase_plus"] - 100).abs() > 1e-6

for _, row in chase_plus_scale[off_100].iterrows():
    chase_plus_problems.append(
        f"{int(row['game_year'])}: league average Chase+ is "
        f"{row['league_average_chase_plus']:.6f}, not 100"
    )

# A career's raw Chase+ must be the (PA x league scale)-weighted average
# of its seasons' raw Chase+.
career_check = (
    qualified
    .assign(
        weighted_chase_plus=(
            qualified["chase_plus_raw"] * qualified["league_cost_x_pa"]
        )
    )
    .groupby("batter")
    .agg(
        weighted_chase_plus=("weighted_chase_plus", "sum"),
        weights=("league_cost_x_pa", "sum"),
    )
)

career_check["expected"] = (
    career_check["weighted_chase_plus"] / career_check["weights"]
)

career_gap = (
    career.set_index("batter")["chase_plus_raw"]
    - career_check["expected"]
).abs().max()

if career_gap > 1e-9:
    chase_plus_problems.append(
        f"career raw Chase+ is off its seasons' weighted average by "
        f"up to {career_gap:.2e}"
    )

outside_0_200 = (
    (qualified["chase_plus_raw"] < 0)
    | (qualified["chase_plus_raw"] > 200)
)

if chase_plus_problems:
    print()
    for problem in chase_plus_problems:
        print(f"WARNING: {problem}")
else:
    show_diagnostic()
    show_diagnostic(
        "Chase+ checks passed: league runs saved add to zero, league "
        "Chase+ is 100.000, Chase+ and runs saved agree on order and "
        "sign, and career Chase+ is the weighted average of its seasons."
    )

show_diagnostic(
    f"Qualified hitter-seasons with a raw Chase+ outside 0 to 200: "
    f"{int(outside_0_200.sum())}"
)

qualified = qualified.drop(columns=["variance_component", "league_cost_x_pa"])


# --------------------------------------------------
# CONSOLE TABLES
#
# Display-only formatting helpers. Saved files keep their own column names
# and full precision.
# --------------------------------------------------

def player_labels(table):
    """Player names, or the batter ID wherever the name lookup failed."""

    batter_ids = table["batter"].astype(str)

    if "player" not in table.columns:
        return batter_ids

    return table["player"].fillna(batter_ids)


def format_percent(value):
    """chase_rate is already stored in percent (28.4, not 0.284)."""

    return f"{value:.1f}%"


def format_rank(rank):
    """Ranks print as whole numbers, except ties (e.g. 12.5)."""

    return f"{rank:g}"


def whole_number(values):
    """Chase+ and its SE read like wRC+, as whole numbers."""

    return values.round().astype("Int64")


def leaderboard_view(table):
    """Player | PA | Chase% | Runs Saved/600 (shrunk) | Chase+ | Chase+ SE"""

    return pd.DataFrame({
        "Player": player_labels(table),
        "PA": table["plate_appearances"],
        "Chase%": table["chase_rate"].map(format_percent),
        "Runs Saved/600 (shrunk)": table["runs_saved_shrunk"].map(
            lambda value: f"{value:+.1f}"
        ),
        "Chase+": whole_number(table["chase_plus"]),
        "Chase+ SE": whole_number(table["chase_plus_se"]),
    })


def rank_comparison_view(table):
    """Player | PA | Chase% | Chase-rate rank | Chase+ rank | Chase+ | Chase+ SE"""

    return pd.DataFrame({
        "Player": player_labels(table),
        "PA": table["plate_appearances"],
        "Chase%": table["chase_rate"].map(format_percent),
        "Chase-rate rank": table["chase_rate_rank"].map(format_rank),
        "Chase+ rank": table["value_rank"].map(format_rank),
        "Chase+": whole_number(table["chase_plus"]),
        "Chase+ SE": whole_number(table["chase_plus_se"]),
    })


def print_table(view):
    print(view.to_string(index=False))


# --------------------------------------------------
# SEASON SUMMARY
# --------------------------------------------------

print_header("SEASON SUMMARY")

season_summary = pd.DataFrame({
    "Season": chase_plus_scale["game_year"],
    "Qualified hitters": chase_plus_scale["qualified"],
    "Mean Chase+": chase_plus_scale["qualified_mean_chase_plus"].map(
        lambda value: f"{value:.1f}"
    ),
    "SD Chase+": chase_plus_scale["qualified_sd_chase_plus"].map(
        lambda value: f"{value:.1f}"
    ),
})

print()
print_table(season_summary)
print()
print(
    "Qualified-player statistics: mean and SD of Chase+ across qualified "
    "hitters only (unweighted)."
)

for _, season_row in partial_seasons.iterrows():
    print(
        f"Note: {int(season_row['game_year'])} is a partial season "
        f"({season_row['season_share']:.0%} of the fullest season's games); "
        "its qualification floors are scaled to match."
    )


# --------------------------------------------------
# THE LEADERBOARDS, ONE PER SEASON
#
# Ranked by runs_saved_shrunk (positive = fewer runs lost to chasing than
# an average hitter shown the same pitches). Chase+ ranks them identically.
# --------------------------------------------------

show_detail()
show_detail(
    "READ cost_per_chase AND standard_error_per_600_pa ALONGSIDE "
    "THE OTHER COLUMNS, NOT ON THEIR OWN:"
)
show_detail(
    "  cost_per_chase is what actually happened on the chases a "
    "hitter took. It includes contact-outcome luck (a chase that "
    "turned into a double lowers it) and it is cheap to post a low "
    "number just by chasing in easy counts. It describes his "
    "chases, it is not a skill estimate on its own. It is blank "
    f"below {MINIMUM_CHASES_FOR_COST_PER_CHASE} chases."
)
show_detail(
    "  standard_error_per_600_pa is the sampling error of the "
    "unshrunk runs_saved_per_600_pa. Two hitters whose gap is "
    "smaller than roughly one combined standard error should be "
    "read as 'not clearly different', not as a real ranking. The "
    "uncertainty left in the shrunk number is smaller: standard "
    "error x sqrt(1 - shrinkage_factor)."
)
show_detail(
    "  chase_plus is runs_saved_shrunk against the season's league: "
    "100 is league average, 130 means he saved runs worth 30% of "
    "what the average hitter lost to chasing per plate appearance "
    "that season, 80 means he gave away an extra 20%. chase_plus_se "
    "is the standard error on that scale -- usually around 14 "
    "points, so about 20 points is one combined standard error for "
    "two typical hitters and about 40 is two."
)
show_detail(
    "  Shrinkage pulls a hitter's whole total toward one season-wide "
    "mean by one factor. Sorted by the number itself that is about "
    "right. Sorted by chase rate it is too strong at both ends: on "
    "held-out games the heaviest chasers come out a few runs too high "
    "and the most selective a run or two too low "
    "(27_check_shrinkage.py). chase_plus_two_part shrinks the swing "
    "choices and the contact together, each with its own spread, "
    "toward the plain means of the two parts, and is saved beside the "
    "headline with shrinkage_comparison.csv; it is a comparison, not "
    "the headline. Its level still sits a little low, by about 0.04 "
    "runs per 600 PA on xChase+ and 0.16 on Chase+."
)
show_detail(
    f"  Across seasons: use chase_plus to compare how dominant "
    f"hitters were in their own seasons, and "
    f"runs_saved_vs_anchor_shrunk (the same hitter measured in runs "
    f"against {anchor_season}'s league) to compare absolute runs. "
    f"runs_saved_shrunk is for comparing hitters within one season."
)

print()
print(
    "Chase+ SE is the standard error of the unshrunk estimate, in Chase+ "
    "points; it is not the posterior uncertainty after shrinkage."
)

for season in seasons:

    one_season = qualified[
        qualified["game_year"] == season
    ].sort_values("runs_saved_shrunk", ascending=False)

    print_header(
        f"{int(season)}: BEST {LEADERBOARD_SIZE} AND WORST {LEADERBOARD_SIZE} "
        f"({len(one_season)} qualified hitters)"
    )

    print()
    print("FEWEST RUNS GIVEN AWAY BY CHASING")
    print()
    print_table(leaderboard_view(one_season.head(LEADERBOARD_SIZE)))

    print()
    print("MOST RUNS GIVEN AWAY BY CHASING")
    print()
    print_table(leaderboard_view(one_season.tail(LEADERBOARD_SIZE).iloc[::-1]))


# --------------------------------------------------
# WHAT THE TWO ADJUSTMENTS ACTUALLY DID
#
# Spread across the same qualified hitters, in runs per 600 PA:
#
#   count_only_no_shrinkage   baseline = league, same season and count
#   count_x_distance          baseline = league, same season, count AND
#                             distance bucket (runs_saved_per_600_pa)
#   count_x_distance_shrunk   the same after shrinkage
#
# Neither of the first two ignores distance: the take side of every chase
# already uses the called-strike model. (If distance ever leaves that
# model, this note and the printed one below must change.) Only the
# baseline differs between them.
#
# The difference between them (the "distance term") depends only on which
# counts and buckets a hitter's pitches fell in, never on whether he
# swung, and it sums to zero over each season's hitters weighted by PA
# (not necessarily over the qualified table). It re-prices the pitches he
# was shown; it is not noise removal, so it can widen the spread:
#
#   var(count_x_distance) - var(count_only)
#       = var(distance term) + 2 * cov(count_only, distance term)
#
# In this data it widens it, because the hitters shown the most pitches
# nowhere near the zone include the heaviest chasers. The printout reports
# the direction rather than assuming it.
#
# Shrinkage pulls every hitter toward his season's mean and never past it,
# so it is expected (not guaranteed) to narrow the spread.
# --------------------------------------------------

show_diagnostic_header("WHAT THE ADJUSTMENTS CHANGED")

adjustment_summary = (
    qualified
    .groupby("game_year")
    .agg(
        count_only_no_shrinkage=(
            "runs_saved_count_only_per_600_pa", "std"
        ),
        count_x_distance=("runs_saved_per_600_pa", "std"),
        count_x_distance_shrunk=("runs_saved_shrunk", "std"),
        count_x_distance_x_pitch_group=(
            "runs_saved_pitch_group_per_600_pa", "std"
        ),
    )
)

# What a pitch-aware baseline would move. One row per season, saved for
# the README's limitation on the pitch mix.
pitch_group_rows = []

for season in seasons:

    one_season = qualified[qualified["game_year"] == season]
    shift = one_season["pitch_group_shift"]
    biggest = one_season.loc[shift.abs().idxmax()]

    pitch_group_rows.append({
        "game_year": int(season),
        "hitters": len(one_season),
        "r_with_main": one_season["chase_plus"].corr(
            one_season["chase_plus_pitch_group"]
        ),
        "r_raw_with_main_raw": one_season["chase_plus_raw"].corr(
            one_season["chase_plus_pitch_group_raw"]
        ),
        "shift_sd": shift.std(),
        "shift_p10": shift.quantile(0.10),
        "shift_p90": shift.quantile(0.90),
        "shift_max_abs": shift.abs().max(),
        "biggest_mover": biggest["batter"],
        "biggest_mover_shift": biggest["pitch_group_shift"],
        "rank_moves_5_or_more": int(
            (
                one_season["chase_plus_pitch_group"].rank(ascending=False)
                - one_season["value_rank"]
            ).abs().ge(5).sum()
        ),
    })

pitch_group_comparison = pd.DataFrame(pitch_group_rows)

show_diagnostic()
show_diagnostic(
    "The pitch-group baseline against the main one (chase_plus_pitch_group "
    "minus chase_plus, Chase+ points, qualified hitters):"
)
show_diagnostic()
show_diagnostic(
    pitch_group_comparison
    .drop(columns=["biggest_mover"])
    .round(3)
    .to_string(index=False)
)

# What the two-part shrinkage would move. One row per season, saved for
# the README's limitation on the shrinkage and read back by step 07. The
# prior columns are the prior the saved columns are shrunk under, in runs
# per 600 PA: prior_mean_* are the means used (the plain means of the
# same hitters' raw parts), prior_sd_* and prior_correlation the EM's
# covariance. fitted_mean_* are the EM's own means, which the saved
# columns shrank toward until 2026-12-06; with them and the covariance
# the old version can be rebuilt.
shrinkage_comparison_rows = []

for season in seasons:

    one_season = qualified[qualified["game_year"] == season]
    prior_row = two_part_priors[two_part_priors["game_year"] == season].iloc[0]
    scale = one_season["league_chase_cost_per_600_pa"].iloc[0]
    shift = one_season["two_part_shift"]
    biggest = one_season.loc[shift.abs().idxmax()]

    headline_target = one_season["season_pooled_mean"].iloc[0]
    two_part_target = (
        prior_row["prior_mean_choices"] + prior_row["prior_mean_contact"]
    )

    shrinkage_comparison_rows.append({
        "game_year": int(season),
        "hitters": len(one_season),
        # the means used, which are the plain means of the raw parts
        # (the plain_mean_* columns that sat here until 2026-12-06 would
        # now repeat them), then the EM's fitted means beside them: the
        # fitted mean of contact is the lower
        "prior_mean_choices": prior_row["prior_mean_choices"],
        "prior_mean_contact": prior_row["prior_mean_contact"],
        "fitted_mean_choices": prior_row["fitted_mean_choices"],
        "fitted_mean_contact": prior_row["fitted_mean_contact"],
        "prior_sd_choices": prior_row["prior_sd_choices"],
        "prior_sd_contact": prior_row["prior_sd_contact"],
        "prior_correlation": prior_row["prior_correlation"],
        "median_sampling_sd_choices": prior_row["median_sampling_sd_choices"],
        "median_sampling_sd_contact": prior_row["median_sampling_sd_contact"],
        # The levels, in Chase+ points: the plain mean of the qualified
        # hitters before shrinking, of the headline and of the two-part
        # number, then the targets. The headline's target is the
        # 1 / SE^2-weighted mean and sits above the plain mean. The
        # two-part number's is the sum of its prior means, the plain
        # means, so it equals qualified_mean_chase_plus_raw; its own mean
        # still sits a little under it (see the two-part block above).
        # The headline's own tau with random-effects weights lands
        # between the headline's target and the plain mean.
        "qualified_mean_chase_plus_raw": one_season["chase_plus_raw"].mean(),
        "qualified_mean_chase_plus": one_season["chase_plus"].mean(),
        "qualified_mean_chase_plus_two_part": (
            one_season["chase_plus_two_part"].mean()
        ),
        "shrink_target_chase_plus": 100 + 100 * headline_target / scale,
        "random_effects_target_chase_plus": (
            100 + 100 * prior_row["random_effects_mean_runs"] / scale
        ),
        "shrink_target_chase_plus_two_part": (
            100 + 100 * two_part_target / scale
        ),
        "r_with_main": one_season["chase_plus"].corr(
            one_season["chase_plus_two_part"]
        ),
        "spearman_with_main": one_season["chase_plus"].corr(
            one_season["chase_plus_two_part"], method="spearman"
        ),
        "shift_mean": shift.mean(),
        "shift_sd": shift.std(),
        "shift_p10": shift.quantile(0.10),
        "shift_p90": shift.quantile(0.90),
        "shift_max_abs": shift.abs().max(),
        "biggest_mover": biggest["batter"],
        "biggest_mover_shift": biggest["two_part_shift"],
        "moved_5_points_or_more": int(shift.abs().ge(5).sum()),
        # the same count with the level difference between the two
        # targets (shift_mean) taken out first
        "moved_5_points_or_more_beyond_shift_mean": int(
            (shift - shift.mean()).abs().ge(5).sum()
        ),
        "rank_moves_10_or_more": int(
            (
                one_season["chase_plus_two_part"].rank(ascending=False)
                - one_season["value_rank"]
            ).abs().ge(10).sum()
        ),
        # Hitters whose two-part number is further from the target than
        # their raw number (the headline never is): against the two-part
        # number's own target, and against the headline's.
        "further_from_own_target_than_raw": int(
            (
                (one_season["runs_saved_shrunk_two_part"] - two_part_target).abs()
                > (one_season["runs_saved_per_600_pa"] - two_part_target).abs()
                + 1e-9
            ).sum()
        ),
        "further_from_main_target_than_raw": int(
            (
                (one_season["runs_saved_shrunk_two_part"] - headline_target).abs()
                > (one_season["runs_saved_per_600_pa"] - headline_target).abs()
                + 1e-9
            ).sum()
        ),
        "median_chase_plus_posterior_sd": (
            one_season["chase_plus_posterior_sd"].median()
        ),
        "median_chase_plus_two_part_posterior_sd": (
            one_season["chase_plus_two_part_posterior_sd"].median()
        ),
        "median_choices_weight_kept": (
            one_season["choices_weight_kept"].median()
        ),
        "median_contact_weight_kept": (
            one_season["contact_weight_kept"].median()
        ),
        "median_weight_kept_main": (
            (1 - one_season["shrinkage_factor"]).median()
        ),
    })

shrinkage_comparison = pd.DataFrame(shrinkage_comparison_rows)

show_diagnostic()
show_diagnostic(
    "The two-part shrinkage against the headline (chase_plus_two_part "
    "minus chase_plus, Chase+ points, qualified hitters; priors in runs "
    "per 600 PA):"
)
show_diagnostic()
show_diagnostic(
    shrinkage_comparison
    .drop(columns=["biggest_mover"])
    .set_index("game_year")
    .T
    .round(3)
    .to_string()
)

show_diagnostic()
show_diagnostic("Standard deviation across qualified hitters, runs per 600 PA:")
show_diagnostic()
show_diagnostic(adjustment_summary.round(2).to_string())

show_detail()
show_detail(
    "count_only_no_shrinkage prices every pitch against what the "
    "league lost on pitches in the same season and count. It is not "
    "free of distance: the take side of every chase comes from the "
    "called-strike model, so a chase is charged less the likelier "
    "that pitch was to be called a strike. count_x_distance changes "
    "only the baseline, to the league average in the same count AND "
    "distance bucket."
)

# Average baseline change per bucket (count x bucket baseline minus
# count-only baseline). Positive means pitches in that bucket now carry
# more expected cost, so a take there earns more credit.
bucket_shift = (
    opportunities
    .assign(
        baseline_shift=(
            opportunities["expected_cost_per_pitch"]
            - opportunities["expected_cost_count_only"]
        )
    )
    .groupby(["game_year", "distance_bucket"])["baseline_shift"]
    .mean()
    .mul(100)
    .unstack("distance_bucket")
    [DISTANCE_LABELS]
)

show_diagnostic()
show_diagnostic(
    "Average change in the baseline, runs per 100 pitches, distance "
    "baseline minus count-only (positive = more credit for pitches "
    "in that bucket):"
)
show_diagnostic()
show_diagnostic(bucket_shift.round(2).to_string())

decomposition_rows = []

for season in seasons:

    one_season = qualified[qualified["game_year"] == season]

    count_only = one_season["runs_saved_count_only_per_600_pa"]
    with_distance = one_season["runs_saved_per_600_pa"]
    shrunk = one_season["runs_saved_shrunk"]
    pooled_mean = one_season["season_pooled_mean"].iloc[0]

    distance_term = with_distance - count_only

    biggest_move_at = distance_term.abs().idxmax()

    decomposition_rows.append({
        "game_year": int(season),
        "sd_distance_term": distance_term.std(),
        "corr_count_only_vs_term": count_only.corr(distance_term),
        "narrows_if_corr_below": (
            -distance_term.std() / (2 * count_only.std())
        ),
        "var_of_term": distance_term.var(),
        "two_cov_term": 2 * np.cov(count_only, distance_term)[0, 1],
        "variance_change": with_distance.var() - count_only.var(),
        "rank_corr_before_after": count_only.corr(
            with_distance,
            method="spearman"
        ),
        "rms_from_mean_raw": np.sqrt(
            ((with_distance - pooled_mean) ** 2).mean()
        ),
        "rms_from_mean_shrunk": np.sqrt(
            ((shrunk - pooled_mean) ** 2).mean()
        ),
        "largest_mover": one_season.loc[biggest_move_at].get(
            "player",
            one_season.loc[biggest_move_at, "batter"]
        ),
        "largest_move": distance_term.loc[biggest_move_at],
    })

decomposition = pd.DataFrame(decomposition_rows)

show_diagnostic()
show_diagnostic("Where the change in spread comes from, season by season:")
show_diagnostic()
show_diagnostic(decomposition.round(3).to_string(index=False))

show_detail()
show_detail(
    "sd_distance_term is how much the distance baseline moves "
    "hitters. variance_change = var_of_term + two_cov_term, exactly, "
    "so the middle column comes out narrower than the first only "
    "when corr_count_only_vs_term is below narrows_if_corr_below. "
    "rank_corr_before_after is the Spearman (rank) correlation "
    "between the two unshrunk columns: close to 1 means the distance "
    "baseline barely reorders hitters."
)

show_detail()
show_detail(
    "The distance term depends only on which counts and buckets a "
    "hitter's pitches fell in, never on whether he swung, and, "
    "weighted by plate appearances, it adds to zero over each "
    "season's hitters (not necessarily over the qualified table "
    "above). It re-prices the pitches he was shown; "
    "it is not noise removal, so it can widen the spread as well as "
    "narrow it. It widens it when it runs with the count-only "
    "numbers -- for instance when the hitters thrown the most pitches "
    "nowhere near the zone are also the ones losing the most to "
    "chasing -- and then the count-only baseline was hiding real "
    "differences, and a wider middle column is not an error."
)

show_detail()
show_detail(
    "Shrinkage is different: it moves every hitter toward his "
    "season's pooled mean and never past it, so the last column is "
    "expected to be the narrowest -- it is here, but that is not "
    "guaranteed. That step removes the part that was small samples "
    "pretending to be talent."
)

rms_grew = (
    decomposition["rms_from_mean_shrunk"]
    > decomposition["rms_from_mean_raw"]
)

if rms_grew.any():
    print(
        "WARNING: shrinkage moved hitters AWAY from their season's "
        f"mean in {decomposition.loc[rms_grew, 'game_year'].tolist()}. "
        "That cannot happen if the shrinkage factors are between 0 and 1."
    )

sd_grew = (
    (
        adjustment_summary["count_x_distance_shrunk"]
        > adjustment_summary["count_x_distance"]
    )
    | (
        adjustment_summary["count_x_distance_shrunk"]
        > adjustment_summary["count_only_no_shrinkage"]
    )
)

if sd_grew.any():
    print(
        "WARNING: the shrunk column is not the narrowest in "
        f"{[int(season) for season in adjustment_summary.index[sd_grew]]}."
    )

biggest_movers = qualified.copy()

biggest_movers["moved"] = (
    biggest_movers["runs_saved_per_600_pa"]
    - biggest_movers["runs_saved_shrunk"]
).abs()

mover_columns = [
    column
    for column in [
        "player",
        "game_year",
        "plate_appearances",
        "runs_saved_per_600_pa",
        "runs_saved_shrunk",
    ]
    if column in biggest_movers.columns
]

show_diagnostic()
show_diagnostic("HITTER-SEASONS SHRINKAGE MOVED MOST")

show_diagnostic()
show_diagnostic(
    biggest_movers
    .sort_values("moved", ascending=False)
    [mover_columns]
    .head(8)
    .round(2)
    .to_string(index=False)
)

show_detail()
show_detail(
    "These should be the seasons with the fewest plate "
    "appearances. If a full season from a regular is near the top "
    "of this list, something is wrong."
)


# --------------------------------------------------
# DOES COST TELL ANYTHING CHASE RATE DOES NOT
#
# If runs saved simply tracked chase rate, this project would be a slower
# way to compute chase rate.
# --------------------------------------------------

show_diagnostic_header("DOES COST TELL ME ANYTHING CHASE RATE DOES NOT")

show_diagnostic()
show_diagnostic("Spearman correlation between chase rate and runs saved:")
show_diagnostic()

for season in seasons:

    one_season = qualified[qualified["game_year"] == season]

    rank_correlation = (
        one_season["chase_rate"]
        .corr(one_season["runs_saved_shrunk"], method="spearman")
    )

    show_diagnostic(f"  {int(season)}: {rank_correlation:+.3f}")

show_detail()
show_detail(
    "Strongly negative is expected: chasing more should cost more. "
    "What matters is how far from -1.0 it sits, because that gap "
    "is the information chase rate does not carry."
)


# --------------------------------------------------
# CHASE RATE RANK VS CHASE+ RANK, LATEST SEASON
#
# rank_gap = chase_rate_rank - value_rank (rank 1 is best on both). The
# five largest gaps each way; the sort is the same one the tables have
# always used, so selection and tie handling are unchanged.
# --------------------------------------------------

latest_season = seasons[-1]

latest = qualified[qualified["game_year"] == latest_season]

ranked_better_by_chase_plus = (
    latest
    .sort_values("rank_gap", ascending=False)
    .head(5)
)

ranked_better_by_chase_rate = (
    latest
    .sort_values("rank_gap", ascending=True)
    .head(5)
)

print_header(f"{int(latest_season)}: CHASE RATE RANK VS CHASE+ RANK")
print()
print(
    "Players with the largest differences between their chase-rate rank "
    "and Chase+ rank."
)

print()
print("Ranked better by Chase+")
show_detail("(they chase often, and it barely costs them)")
print()
print_table(rank_comparison_view(ranked_better_by_chase_plus))

print()
print("Ranked better by chase rate")
show_detail("(they chase rarely, and it costs them anyway)")
print()
print_table(rank_comparison_view(ranked_better_by_chase_rate))


# --------------------------------------------------
# SAVE
# --------------------------------------------------

output_columns = [
    column
    for column in [
        "batter",
        "player",
        "game_year",
        "plate_appearances",
        "opportunities",
        "chases",
        "chase_rate",
        "cost_per_chase",
        "cost_per_chase_se",
        "runs_saved_per_600_pa",
        "runs_saved_shrunk",
        "standard_error_per_600_pa",
        "chase_plus",
        "chase_plus_raw",
        "chase_plus_se",
        "chase_plus_posterior_sd",
        "league_chase_cost_per_600_pa",
        "runs_saved_vs_anchor_per_600_pa",
        "runs_saved_vs_anchor_shrunk",
        "runs_saved_count_only_per_600_pa",
        "runs_saved_pitch_group_per_600_pa",
        "runs_saved_pitch_group_shrunk",
        "chase_plus_pitch_group_raw",
        "chase_plus_pitch_group",
        "pitch_group_shift",
        "shrinkage_factor",
        "chase_rate_rank",
        "value_rank",
        "rank_gap",
        "total_cost",
        "expected_cost",
        "expected_cost_anchor",
        "expected_cost_pitch_group",
        "mean_runs_saved",
        "standard_deviation",
        "scale_to_600_pa",
        # The two-part shrinkage, appended so every column before these
        # stays where it was. choices_per_600_pa and contact_per_600_pa
        # are the numbers step 13 saves as decision_per_600 and
        # execution_per_600 and the cards print as Choices and Contact.
        "choices_per_600_pa",
        "contact_per_600_pa",
        "choices_shrunk",
        "contact_shrunk",
        "runs_saved_shrunk_two_part",
        "chase_plus_two_part",
        "chase_plus_two_part_posterior_sd",
        "two_part_shift",
        "choices_weight_kept",
        "contact_weight_kept",
    ]
    if column in qualified.columns
]

def columns_for_saving(table):
    """
    In the xChase+ run the Chase+ columns are saved as xChase+ columns
    (chase_plus -> xchase_plus, chase_plus_se -> xchase_plus_se, ...), so a
    file from results/xchase/ can never be mistaken for a Chase+ file.
    Everything above this point still uses the chase_plus names; only the
    saved files change. The Chase+ run saves the names unchanged.
    """

    if not EXPECTED_CONTACT:
        return table

    return table.rename(
        columns=lambda name: name.replace("chase_plus", "xchase_plus")
    )


by_season_table = (
    qualified[output_columns]
    .sort_values(
        ["game_year", "runs_saved_shrunk"],
        ascending=[True, False]
    )
)

columns_for_saving(by_season_table).to_csv(OUTPUT_BY_SEASON, index=False)

written_files = [OUTPUT_BY_SEASON]

for season in seasons:

    season_file = OUTPUT_DIR / SEASON_LEADERBOARD_NAME.format(
        season=int(season)
    )

    columns_for_saving(
        by_season_table[by_season_table["game_year"] == season]
    ).to_csv(season_file, index=False)

    written_files.append(season_file)

career_columns = [
    column
    for column in [
        "batter",
        "player",
        "seasons_qualified",
        "first_season",
        "last_season",
        "plate_appearances",
        "opportunities",
        "chases",
        "chase_rate",
        "cost_per_chase",
        "cost_per_chase_se",
        "runs_saved_per_600_pa",
        "runs_saved_shrunk",
        "standard_error_per_600_pa",
        "chase_plus",
        "chase_plus_raw",
        "chase_plus_se",
        "chase_plus_posterior_sd",
        "league_chase_cost_per_600_pa",
        "runs_saved_vs_anchor_per_600_pa",
        "runs_saved_count_only_per_600_pa",
        "shrinkage_factor",
        "chase_rate_rank",
        "value_rank",
        "rank_gap",
        "total_cost",
        "expected_cost",
        "expected_cost_anchor",
    ]
    if column in career.columns
]

columns_for_saving(
    career[career_columns]
    .sort_values("runs_saved_shrunk", ascending=False)
).to_csv(OUTPUT_CAREER, index=False)

written_files.append(OUTPUT_CAREER)

opportunities[
    [
        "game_pk",
        "at_bat_number",
        "pitch_number",
        "batter",
        "pitcher",
        "game_year",
        "count_state",
        "balls",
        "strikes",
        "distance_outside_zone",
        "distance_bucket",
        "zone_side",
        "is_chase",
        "called_strike_rate",
        "value_if_taken",
        "value_if_swung",
        "chase_cost",
        "expected_cost_per_pitch",
        "expected_cost_count_only",
        "expected_cost_anchor",
        "runs_saved",
        "runs_saved_vs_anchor",
        "pitch_group",
        "expected_cost_pitch_group",
        "runs_saved_pitch_group",
    ]
].to_parquet(OUTPUT_PITCH_COSTS, index=False)

written_files.append(OUTPUT_PITCH_COSTS)

OUTPUT_PITCH_GROUP_COMPARISON = OUTPUT_DIR / "pitch_group_baseline_comparison.csv"

columns_for_saving(
    attach_names(pitch_group_comparison.rename(columns={"biggest_mover": "batter"}))
    .rename(columns={"batter": "biggest_mover", "player": "biggest_mover_name"})
).assign(run_fingerprint=RUN_FINGERPRINT).to_csv(
    OUTPUT_PITCH_GROUP_COMPARISON, index=False
)

written_files.append(OUTPUT_PITCH_GROUP_COMPARISON)

OUTPUT_SHRINKAGE_COMPARISON = OUTPUT_DIR / "shrinkage_comparison.csv"

columns_for_saving(
    attach_names(shrinkage_comparison.rename(columns={"biggest_mover": "batter"}))
    .rename(columns={"batter": "biggest_mover", "player": "biggest_mover_name"})
).assign(run_fingerprint=RUN_FINGERPRINT).to_csv(
    OUTPUT_SHRINKAGE_COMPARISON, index=False, encoding="utf-8"
)

written_files.append(OUTPUT_SHRINKAGE_COMPARISON)

# These two are written last and carry the run fingerprint, so a results
# folder can be checked against the current script and data
# (07_check_chase_invariants.py does that).
STAT_VERSION = (
    f"xChase+ {XCHASE_PLUS_VERSION}" if EXPECTED_CONTACT
    else f"Chase+ {CHASE_PLUS_VERSION}"
)

columns_for_saving(chase_plus_scale).assign(
    stat_version=STAT_VERSION,
    run_fingerprint=RUN_FINGERPRINT,
).to_csv(
    OUTPUT_CHASE_PLUS_SCALE,
    index=False
)

written_files.append(OUTPUT_CHASE_PLUS_SCALE)

if called_strike_check_rows:

    (
        pd.DataFrame(called_strike_check_rows)
        .assign(run_fingerprint=RUN_FINGERPRINT)
        .to_csv(OUTPUT_CALLED_STRIKE_CHECK, index=False)
    )

    written_files.append(OUTPUT_CALLED_STRIKE_CHECK)

print()
print(
    f"Done ({STAT_VERSION}, run fingerprint {RUN_FINGERPRINT}). Saved, "
    f"overwriting the previous run, under {PROJECT_DIR}:"
)

for path in written_files:
    print(f"  {path.relative_to(PROJECT_DIR)}")
