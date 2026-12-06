"""
Called-strike model check: what does it cost that the model which prices
a take does not know the pitch, and that it is fit on takes and applied
to swings?

A diagnostic beside the pipeline, not a step in it: nothing downstream
reads its outputs, and chase_model.py, step 04 and step 07 are not
touched, so no fingerprint moves and no leaderboard, card or frozen
prediction changes. The models, the solver and the rule a variant is
judged by are in called_strike_variants.py (read its docstring first).

WHAT IS MEASURED, PER SEASON

  On takes (out of fold by game, step 04's folds): log loss and Brier of
  today's model, of the model with a level per pitch group on each side
  of the zone, of the model with every recorded pitch feature, and of
  two boosted-tree models as a ceiling. Calibration on the margins the
  pitch-group model was given a parameter for (side x bucket x pitch
  group) and on margins it was not (pitch type, pitch group x two
  strikes, pitch group x batter side).

  Where chases live: a league swing-propensity model (boosted trees on
  location, count, pitch and movement, no hitter identity, out of fold
  by game) says how much each pitch looks like one hitters swing at. The
  primary number is the take residual in each propensity bin x distance
  bucket weighted by the chases in it, with its standard error
  (called_strike_variants.chase_weighted_residual). The logit-linear
  slope is kept beside it. Both measure the model's misfit on recorded
  features at the chase distribution. Neither can see selection on what
  Statcast does not record.

  One handle on the unrecorded part: if hitters swing at the pitches
  that look most like strikes, a free swinger's near-zone takes are the
  leftovers and should be called strikes less often than the model says.
  The hitter-level table is the take residual against the hitter's own
  near-zone chase rate.

  Hitters: each variant's chance is priced by college_method.price()
  (the copy of step 04 the round trip checks) and the season table is
  rebuilt by college_method.hitter_seasons(), so the standard errors and
  the DerSimonian-Laird spread are re-estimated under the variant. Each
  price is also judged against the pitch-group baseline cell, because a
  pitch-aware price against a pitch-blind baseline is on unequal footing.
  Year to year as step 09 does it; offense as steps 05 and 09 define it
  (same season: xwOBA without the plate appearances that ended on a
  chased ball in play; next season: xwOBA over every plate appearance).

  Steps 14 and 16 are not rerun under a variant and are not part of the
  rule: neither takes a pitch file.

CHECKS THAT STOP THE RUN (on the pipeline's own pitch file)

  the saved chance x strike value + (1 - chance) x ball value is the
  saved value_if_taken (1e-12); today's model refit by Newton scores the
  out-of-fold log loss step 04 wrote (1e-5); the saved chance priced by
  college_method reproduces every saved chase cost, baseline and runs
  saved and every xChase+ on the leaderboard (1e-9), and the year-to-year
  and offense correlations steps 09 wrote (1e-9).

  With --pitch-file naming another pitch table (one measured against a
  different zone) the first check still runs against that table; the
  others run against --check-file and --leaderboard when given and are
  skipped with a printed notice when not.

Inputs:  data/cleaned/xchase_costs_by_pitch.parquet (or --pitch-file)
         data/cleaned/baseline_chase_pitches.parquet
         data/cleaned/plate_appearance_run_values.parquet
         data/raw/statcast_*.parquet (vx0 vy0 vz0 ax ay az only, for the
             approach angles of the "everything" reference; without them
             that reference is dropped, the boosted models and the swing
             model run without the angles, and the run says so)
         results/run_values/run_value_by_count.csv, run_value_by_event.csv
         results/xchase/chase_cost_leaderboard_by_season.csv
         results/xchase/called_strike_model_check.csv
         results/xchase/chase_plus_league_scale.csv (step 04's run_fingerprint)
         results/xchase/xchase_reliability.csv, offense_same_season.csv,
             offense_next_season.csv
         scripts/04_build_chase_leaderboard.py (the fold settings and the
             pitch-group cell minimum, read with ast as step 07 does)
Outputs: results/xchase/called_strike_variants.csv
             long: game_year, model, baseline, check, group, value, se, n,
             note, run_fingerprint
         results/xchase/called_strike_variants.md
             the tables and the verdict lines
         data/cleaned/called_strike_variant_costs.parquet (not committed)
             per pitch: each variant's chance, chase cost, baseline and
             runs saved (against the main baseline cell only)
         With --label NAME the three files end in _NAME.

run_fingerprint is step 04's fingerprint (from chase_plus_league_scale.csv)
plus a hash of this script and called_strike_variants.py. After any step
04 rerun, run this again and re-read the two README limitation bullets
that quote it; --verify-stamp says whether the file on disk is current.

Runtime: about 4 minutes a season; expect 10 to 20 minutes for the six
seasons at the default 3 at a time (16 and 20 measured on a machine busy
with other work; not timed on an idle one).
"""

import argparse
import ast
import glob
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from joblib import Parallel, delayed
from scipy import special
from threadpoolctl import threadpool_limits

import called_strike_variants as variants
import chase_model as cm
import college_method as method
import leak_rules as lr

PROJECT_DIR = Path(__file__).resolve().parent
if not (PROJECT_DIR / "data").exists():
    PROJECT_DIR = PROJECT_DIR.parent
SCRIPT_DIR = PROJECT_DIR / "scripts"
CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"
RAW_DIR = PROJECT_DIR / "data" / "raw"
XCHASE_DIR = PROJECT_DIR / "results" / "xchase"
RUN_VALUE_DIR = PROJECT_DIR / "results" / "run_values"

PITCH_FILE = CLEAN_DIR / "baseline_chase_pitches.parquet"
COST_FILE = CLEAN_DIR / "xchase_costs_by_pitch.parquet"
PA_VALUE_FILE = CLEAN_DIR / "plate_appearance_run_values.parquet"
COUNT_VALUE_FILE = RUN_VALUE_DIR / "run_value_by_count.csv"
EVENT_VALUE_FILE = RUN_VALUE_DIR / "run_value_by_event.csv"
LEADERBOARD_FILE = XCHASE_DIR / "chase_cost_leaderboard_by_season.csv"
CHECK_FILE = XCHASE_DIR / "called_strike_model_check.csv"
SCALE_FILE = XCHASE_DIR / "chase_plus_league_scale.csv"
RELIABILITY_FILE = XCHASE_DIR / "xchase_reliability.csv"
SAME_SEASON_FILE = XCHASE_DIR / "offense_same_season.csv"
NEXT_SEASON_FILE = XCHASE_DIR / "offense_next_season.csv"
LEADERBOARD_SCRIPT = SCRIPT_DIR / "04_build_chase_leaderboard.py"
STAMPED_SCRIPTS = [Path(__file__).resolve(), SCRIPT_DIR / "called_strike_variants.py"]

KEYS = variants.KEYS
NEAR = variants.NEAR_BUCKETS
MODEL_INPUTS = ["distance_outside_zone", "zone_side", "balls", "strikes"]

COST_COLUMNS = KEYS + [
    "batter", "game_year", "balls", "strikes", "distance_outside_zone",
    "distance_bucket", "zone_side", "is_chase", "called_strike_rate",
    "value_if_taken", "chase_cost", "expected_cost_per_pitch", "runs_saved",
]

BASE_COLUMNS = KEYS + [
    "batter", "pitcher", "game_year", "balls", "strikes", "count_state",
    "description", "events", "is_analyzable", "is_outside_zone", "is_swing",
    "is_chase", "distance_outside_zone", "plate_x", "plate_z", "sz_top",
    "sz_bot", "estimated_woba_using_speedangle", "woba_value", "woba_denom",
    "pitch_type", "stand", "p_throws", "pfx_x", "pfx_z", "pfx_x_arm",
    "release_speed", "plate_x_batter", "plate_z_normalized",
]

FEATURE_COLUMNS = [
    "description", "pitch_type", "stand", "p_throws", "plate_x", "plate_z",
    "sz_top", "sz_bot", "pfx_x", "pfx_z", "pfx_x_arm", "release_speed",
    "plate_x_batter", "plate_z_normalized",
]

TRAJECTORY_COLUMNS = ["vx0", "vy0", "vz0", "ax", "ay", "az"]

# The models whose chance is priced, the first one step 04's saved chance.
PRICES = ["side", "side_pitch_group", "everything"]
BASELINES = ["main", "pitch group"]

BOOSTED = {
    "boosted_today_inputs": variants.BOOSTED_TODAY_INPUTS,
    "boosted_all_inputs": variants.BOOSTED_ALL_INPUTS,
}

MODEL_NAMES = {
    "side": "Today's model",
    "side_pitch_group": "Pitch group x side",
    "everything": "Everything",
    "boosted_today_inputs": "Boosted, today's inputs",
    "boosted_all_inputs": "Boosted, all inputs",
}

# Cells with fewer takes than this are left out of a calibration margin.
MARGIN_MINIMUM_TAKES = 300
CELL_Z = 3.0

OUTSIDE_MARGINS = {
    "pitch type": ["pitch_type"],
    "pitch group x two strikes": ["pitch_group", "two_strikes"],
    "pitch group x batter side": ["pitch_group", "stand"],
}
OWN_MARGIN = ["zone_side", "distance_bucket", "pitch_group"]

# The hitter-level called-strike table: hitters with at least this many
# out-of-zone pitches and near-zone takes.
HITTER_MINIMUM_OPPORTUNITIES = 400
HITTER_MINIMUM_NEAR_TAKES = 30

BOOTSTRAP_DRAWS = 1000
BOOTSTRAP_SEED = 0

REPRODUCTION_TOLERANCE = 1e-9
OUT_OF_FOLD_TOLERANCE = 1e-5

CSV_COLUMNS = [
    "game_year", "model", "baseline", "check", "group", "value", "se", "n",
    "note", "run_fingerprint",
]


def log(*values):
    print(*values, flush=True)


# --------------------------------------------------
# SETTINGS AND THE STAMP
# --------------------------------------------------

def read_step_04_settings(names):
    """Top-level literal assignments from step 04, without running it."""

    tree = ast.parse(LEADERBOARD_SCRIPT.read_text(encoding="utf-8"))
    found = {}

    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in names:
                found[target.id] = ast.literal_eval(node.value)

    missing = set(names) - set(found)
    if missing:
        raise SystemExit(f"Step 04 no longer sets {sorted(missing)}.")

    return found


def step_04_fingerprint():
    """The run_fingerprint step 04 stamped on the xChase+ scale file."""

    stamps = pd.read_csv(SCALE_FILE, dtype={"run_fingerprint": str},
                         keep_default_na=False)["run_fingerprint"].unique()

    if len(stamps) != 1:
        raise SystemExit(f"{SCALE_FILE.name} carries {len(stamps)} run fingerprints.")

    return stamps[0]


def current_stamp():
    return f"{step_04_fingerprint()}+{variants.hash_of(STAMPED_SCRIPTS)}"


def output_paths(label):
    suffix = f"_{label}" if label else ""
    return (
        XCHASE_DIR / f"called_strike_variants{suffix}.csv",
        XCHASE_DIR / f"called_strike_variants{suffix}.md",
        CLEAN_DIR / f"called_strike_variant_costs{suffix}.parquet",
    )


# --------------------------------------------------
# SMALL HELPERS
# --------------------------------------------------

def count_values(year):
    """(ball value, strike value) after a pitch in each count, step 04's."""

    counts = pd.read_csv(COUNT_VALUE_FILE)
    events = pd.read_csv(EVENT_VALUE_FILE)
    counts = counts[counts["game_year"] == year]
    events = events[events["game_year"] == year].set_index("event")["run_value"]

    lookup = {
        (int(row.balls), int(row.strikes)): float(row.run_value)
        for row in counts.itertuples()
    }

    def value_at(balls, strikes):
        if balls >= 4:
            return float(events["walk"])
        if strikes >= 3:
            return float(events["strikeout"])
        return lookup[(balls, strikes)]

    return {
        count: (value_at(count[0] + 1, count[1]), value_at(count[0], count[1] + 1))
        for count in cm.COUNTS_IN_ORDER
    }


def approach_angles(year):
    """
    Vertical and horizontal approach angle at the front of the plate, in
    degrees, from the raw trajectory columns. None if the season's raw
    files or columns are not there.
    """

    files = sorted(glob.glob(str(RAW_DIR / f"statcast_{year}-*.parquet")))

    if not files:
        return None

    parts = []

    for path in files:
        if not set(KEYS + TRAJECTORY_COLUMNS) <= set(pq.read_schema(path).names):
            return None
        parts.append(pd.read_parquet(path, columns=KEYS + TRAJECTORY_COLUMNS))

    raw = pd.concat(parts, ignore_index=True).drop_duplicates(KEYS)

    for column in TRAJECTORY_COLUMNS:
        raw[column] = pd.to_numeric(raw[column], errors="coerce")

    # From the state at y = 50 ft to the front of the plate, y = 17/12 ft.
    start, plate = 50.0, 17.0 / 12.0
    speed_at_plate = -np.sqrt(
        np.clip(raw["vy0"] ** 2 - 2 * raw["ay"] * (start - plate), 0, None)
    )
    flight = (speed_at_plate - raw["vy0"]) / raw["ay"]

    raw["vaa"] = -np.degrees(np.arctan((raw["vz0"] + raw["az"] * flight) / speed_at_plate))
    raw["haa"] = -np.degrees(np.arctan((raw["vx0"] + raw["ax"] * flight) / speed_at_plate))

    return raw[KEYS + ["vaa", "haa"]]


def named_columns(config):
    """The two columns the pitch is placed along the edge with."""

    return list(dict.fromkeys([config["height_column"], config["across_column"]]))


def check_named_columns(config):
    """Stop with a message if --height-column or --across-column is in neither file."""

    in_table = set(pq.read_schema(config["pitch_file"]).names)
    in_cleaned = set(pq.read_schema(PITCH_FILE).names)
    nowhere = [c for c in named_columns(config) if c not in in_table | in_cleaned]

    if nowhere:
        raise SystemExit(
            f"No column {nowhere} in {Path(config['pitch_file']).name} or in "
            f"{PITCH_FILE.name} (--height-column / --across-column)."
        )


def season_pitches(year, config):
    """
    One season of the pitch table with the pitch features beside it. A
    column the table carries is the table's; the rest, and the two named
    columns when the table does not have them, come from the cleaned
    pitches on the pitch key. Returns that frame, the pitch table's own
    rows and the season's cleaned pitches.
    """

    cost_schema = pq.read_schema(config["pitch_file"]).names
    missing = [column for column in COST_COLUMNS if column not in cost_schema]
    if missing:
        raise SystemExit(f"{config['pitch_file']} has no {missing}.")

    check_named_columns(config)

    extra = [
        column for column in ["pitch_group"] + named_columns(config)
        if column in cost_schema and column not in COST_COLUMNS
    ]

    costs = pd.read_parquet(
        config["pitch_file"], columns=COST_COLUMNS + extra,
        filters=[("game_year", "==", year)]
    ).reset_index(drop=True)

    wanted = FEATURE_COLUMNS + [c for c in named_columns(config) if c not in FEATURE_COLUMNS]
    from_base = [column for column in wanted if column not in costs.columns]

    base = pd.read_parquet(
        PITCH_FILE,
        columns=BASE_COLUMNS + [c for c in from_base if c not in BASE_COLUMNS],
        filters=[("game_year", "==", year)]
    ).reset_index(drop=True)

    opp = costs.merge(base[KEYS + from_base], on=KEYS, how="left", validate="one_to_one")

    if opp["description"].isna().any():
        raise SystemExit(f"{year}: priced pitches missing from {PITCH_FILE.name}.")

    if "pitch_group" not in opp.columns:
        opp["pitch_group"] = cm.pitch_group(opp["pitch_type"]).to_numpy()

    return opp, costs, base[BASE_COLUMNS]


def weighted_slope(x, y, weights):
    """Weighted least-squares slope of y on x with a robust (HC0) SE."""

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    weights = np.asarray(weights, dtype=float)

    x_mean = np.average(x, weights=weights)
    y_mean = np.average(y, weights=weights)
    spread = np.sum(weights * (x - x_mean) ** 2)
    slope = np.sum(weights * (x - x_mean) * (y - y_mean)) / spread
    residual = y - y_mean - slope * (x - x_mean)
    error = np.sqrt(np.sum(weights ** 2 * (x - x_mean) ** 2 * residual ** 2)) / spread

    return float(slope), float(error)


# --------------------------------------------------
# ONE SEASON
# --------------------------------------------------

def run_season(year, config):
    """Everything that is measured inside one season. Returns plain tables."""

    with threadpool_limits(limits=config["threads"]):
        return season_tables(year, config)


def season_tables(year, config):

    started = time.time()
    rows = []
    notices = []
    seconds = {}

    def clock(stage, since):
        seconds[stage] = seconds.get(stage, 0.0) + time.time() - since
        return time.time()

    def add(model, check, group, value=np.nan, se=np.nan, n=np.nan, baseline="", note=""):
        rows.append({
            "game_year": str(year), "model": model, "baseline": baseline,
            "check": check, "group": str(group), "value": value, "se": se,
            "n": n, "note": note,
        })

    # ---------- the season's pitches ----------

    opp, costs, base = season_pitches(year, config)

    model_names = list(PRICES)
    angles = approach_angles(year)

    if angles is None:
        opp["vaa"] = np.nan
        opp["haa"] = np.nan
        model_names.remove("everything")
        notices.append(
            f"{year}: no raw trajectory columns, so the 'everything' reference "
            "is dropped and the boosted models run without approach angles."
        )
    else:
        opp = opp.merge(angles, on=KEYS, how="left", validate="one_to_one")

    opp["edge_height"], opp["edge_across"] = variants.edge_position(
        opp, config["height_column"], config["across_column"]
    )
    opp["was_called_strike"] = (opp["description"] == "called_strike").astype(int)
    opp["two_strikes"] = np.where(opp["strikes"] == 2, "two strikes", "under two")
    opp["known_group"] = variants.known_pitch_group(opp["pitch_group"]).to_numpy()

    # ---------- check 1: the saved value of a take ----------

    values = count_values(year)
    counts = list(zip(opp["balls"].astype(int), opp["strikes"].astype(int)))
    ball_value = np.array([values[count][0] for count in counts])
    strike_value = np.array([values[count][1] for count in counts])

    rebuilt = (
        opp["called_strike_rate"] * strike_value
        + (1 - opp["called_strike_rate"]) * ball_value
    )
    gap = float(np.abs(rebuilt - opp["value_if_taken"]).max())
    add("side", "reproduction", "value_if_taken, largest difference", gap, n=len(opp))

    if gap > 1e-12:
        raise SystemExit(
            f"{year}: the saved called-strike chance and count values do not "
            f"rebuild value_if_taken (largest difference {gap:.3g})."
        )

    # ---------- the models on takes ----------

    usable = opp[MODEL_INPUTS].notna().all(axis=1).to_numpy()
    is_take = usable & (opp["is_chase"].to_numpy() == 0)

    groups = ["group", "group_x_side"]
    if "everything" in model_names:
        groups += ["movement", "handedness", "location"]

    statistics = variants.season_statistics(opp)
    features = variants.variant_features(opp[usable], statistics, groups=groups)
    shared = list(cm.called_strike_features(opp.iloc[:1]).columns)
    columns_of = {name: shared + variants.free_columns(name) for name in model_names}

    take_features = features[is_take[usable]]
    takes = opp[is_take]
    outcomes = takes["was_called_strike"].to_numpy()
    games = takes["game_pk"].to_numpy()

    boosted_all = variants.boosted_inputs(opp)
    boosted_takes = boosted_all[is_take]

    # Without the raw files the approach angles have no value at all, and
    # the trees cannot bin a column like that: it is left out.
    boosted_columns = {
        name: variants.columns_with_values(boosted_takes, inputs)
        for name, inputs in BOOSTED.items()
    }
    propensity_columns = variants.columns_with_values(
        boosted_all[usable], variants.BOOSTED_ALL_INPUTS
    )
    mark = clock("load and features", started)

    for name in model_names:

        def fit_and_predict(train, test, name=name):
            model = variants.new_variant_model(name).fit(
                take_features.iloc[train][columns_of[name]], outcomes[train]
            )
            if not model.converged_:
                raise RuntimeError(f"{year} {name}: an out-of-fold fit did not converge.")
            return model.predict_proba(take_features.iloc[test][columns_of[name]])[:, 1]

        opp[f"oof_{name}"] = np.nan
        opp.loc[is_take, f"oof_{name}"] = variants.out_of_fold(
            fit_and_predict, len(takes), outcomes, games,
            config["splits"], config["seed"]
        )

    mark = clock("out-of-fold monotone fits", mark)

    for name, inputs in boosted_columns.items():

        def fit_and_predict(train, test, inputs=inputs):
            model = variants.boosted_model(inputs, monotone_in_distance=True).fit(
                boosted_takes.iloc[train][inputs], outcomes[train]
            )
            return model.predict_proba(boosted_takes.iloc[test][inputs])[:, 1]

        opp[f"oof_{name}"] = np.nan
        opp.loc[is_take, f"oof_{name}"] = variants.out_of_fold(
            fit_and_predict, len(takes), outcomes, games,
            config["splits"], config["seed"]
        )

    mark = clock("out-of-fold boosted fits", mark)
    scored = model_names + list(BOOSTED)
    takes = opp[is_take]

    # check 2: today's model by Newton scores what step 04 wrote
    today_log_loss = variants.scores(outcomes, takes["oof_side"])["log_loss"]

    if config["check_file"] is None:
        notices.append(
            f"{year}: no called-strike check file for this pitch table, so "
            "the out-of-fold log loss is not compared with step 04's."
        )
    else:
        check = pd.read_csv(config["check_file"])
        used = check[
            (check["game_year"] == year) & (check["check"] == "summary")
            & check["group"].astype(str).str.startswith("distance by side of zone + count")
        ]
        if len(used) != 1:
            raise SystemExit(f"{year}: no single '(used)' row in {config['check_file']}.")
        gap = abs(today_log_loss - float(used["log_loss"].iloc[0]))
        add("side", "reproduction", "out-of-fold log loss, difference from step 04", gap,
            n=len(takes))
        if gap > OUT_OF_FOLD_TOLERANCE:
            raise SystemExit(
                f"{year}: today's model refit here scores {today_log_loss:.6f} out of "
                f"fold, step 04 wrote {float(used['log_loss'].iloc[0]):.6f}."
            )

    for name in scored:

        chance = takes[f"oof_{name}"].to_numpy()
        result = variants.scores(outcomes, chance)
        intercept, slope = variants.calibration_line(outcomes, chance)

        add(name, "out-of-fold log loss", "all", result["log_loss"], n=result["n"])
        add(name, "out-of-fold Brier score", "all", result["brier"], n=result["n"])
        add(name, "calibration intercept", "all", intercept, n=result["n"])
        add(name, "calibration slope", "all", slope, n=result["n"])

        for column, labels in (("known_group", cm.PITCH_GROUPS), ("distance_bucket", NEAR)):
            for label in labels:
                part = (takes[column] == label).to_numpy()
                add(name, "out-of-fold log loss", label,
                    variants.scores(outcomes[part], chance[part])["log_loss"],
                    n=int(part.sum()))

    # ---------- calibration, on the variant's margins and off them ----------

    near_takes = takes[takes["distance_bucket"].isin(NEAR)]
    rate_columns = {name: f"oof_{name}" for name in scored}

    def write_cells(check, table):
        for cell in table.itertuples():
            for name in scored:
                gap_per_1000 = getattr(cell, f"{name}_gap")
                z = getattr(cell, f"{name}_z")
                add(name, check, cell.cell, gap_per_1000,
                    se=abs(gap_per_1000 / z) if z else np.nan, n=cell.takes)

    known = near_takes[near_takes["pitch_group"].isin(cm.PITCH_GROUPS)]

    write_cells(
        "calibration: pitch group x bucket",
        variants.cell_gaps(known, ["distance_bucket", "pitch_group"], rate_columns),
    )

    own = variants.cell_gaps(known, OWN_MARGIN, rate_columns)
    write_cells("calibration: side x bucket x pitch group", own)

    for name in scored:
        add(name, "cells beyond 3 SE", "side x bucket x pitch group",
            int((own[f"{name}_z"].abs() > CELL_Z).sum()), n=len(own))

    outside_total = {name: 0 for name in scored}
    outside_cells = 0

    for label, by in OUTSIDE_MARGINS.items():

        table = variants.cell_gaps(near_takes, by, rate_columns, MARGIN_MINIMUM_TAKES)
        write_cells(f"calibration: {label}", table)
        outside_cells += len(table)

        for name in scored:
            beyond = int((table[f"{name}_z"].abs() > CELL_Z).sum())
            outside_total[name] += beyond
            add(name, "cells beyond 3 SE", label, beyond, n=len(table))
            add(name, "rms z", label,
                float(np.sqrt((table[f"{name}_z"] ** 2).mean())), n=len(table))

    for name in scored:
        add(name, "cells beyond 3 SE", "margins the variant was not fit to",
            outside_total[name], n=outside_cells)

    # ---------- full-season fits: the chance on every pitch ----------

    mark = clock("take tables", mark)
    full_models = {}

    for name in model_names:

        model = variants.new_variant_model(name).fit(
            take_features[columns_of[name]], outcomes
        )
        if not model.converged_:
            raise RuntimeError(f"{year} {name}: the full-season fit did not converge.")

        for side in cm.ZONE_SIDES:
            for group in cm.PITCH_GROUPS + ["other"]:
                if not variants.variant_curve_never_rises(model, side, group):
                    raise RuntimeError(
                        f"{year} {name}: the chance rises with distance ({side}, {group})."
                    )

        full_models[name] = model
        opp[f"rate_{name}"] = opp["called_strike_rate"].to_numpy()
        opp.loc[usable, f"rate_{name}"] = model.predict_proba(
            features[columns_of[name]]
        )[:, 1]

        add(name, "coefficients", "all", len(model.coef_), n=len(takes))
        add(name, "in-sample log loss", "all",
            variants.scores(outcomes, opp.loc[is_take, f"rate_{name}"])["log_loss"],
            n=len(takes))

    add("side", "solver", "Newton minus the saved chance, largest",
        float(np.abs(opp["rate_side"] - opp["called_strike_rate"]).max()), n=len(opp))

    if "side_pitch_group" in full_models:
        model = full_models["side_pitch_group"]
        for column in variants.free_columns("side_pitch_group"):
            add("side_pitch_group", "coefficient (log-odds)", column,
                model.coefficient(column), n=len(takes))

    # The chance step 04 priced with is the saved one, not the Newton refit.
    opp["price_side"] = opp["called_strike_rate"].to_numpy()
    for name in model_names[1:]:
        opp[f"price_{name}"] = opp[f"rate_{name}"].to_numpy()

    chases = opp[opp["is_chase"] == 1]

    for bucket in NEAR:
        for group in ["all"] + cm.PITCH_GROUPS:
            part = chases[chases["distance_bucket"] == bucket]
            if group != "all":
                part = part[part["pitch_group"] == group]
            for name in model_names:
                add(name, "mean strike chance on chases", f"{bucket} / {group}",
                    float(part[f"price_{name}"].mean()), n=len(part))

    near_chases = chases[chases["distance_bucket"].isin(NEAR)]

    for name in model_names[1:]:
        change = near_chases[f"price_{name}"] - near_chases["price_side"]
        add(name, "change in strike chance on near chases", "sd",
            float(change.std()), n=len(change))
        add(name, "change in strike chance on near chases", "share beyond 10 points",
            float((change.abs() > 0.10).mean()), n=len(change))

    for bucket in NEAR:
        part = takes[takes["distance_bucket"] == bucket]
        add("side", "called-strike rate on takes", bucket,
            float(part["was_called_strike"].mean()), n=len(part))

    # ---------- where chases live ----------

    mark = clock("full-season fits", mark)

    def propensity_fit(train, test):
        model = variants.boosted_model(
            propensity_columns, monotone_in_distance=False
        ).fit(usable_inputs.iloc[train], swung[train])
        return model.predict_proba(usable_inputs.iloc[test])[:, 1]

    usable_inputs = boosted_all[usable][propensity_columns]
    swung = opp.loc[usable, "is_chase"].to_numpy()

    opp["swing_propensity"] = np.nan
    opp.loc[usable, "swing_propensity"] = variants.out_of_fold(
        propensity_fit, int(usable.sum()), swung,
        opp.loc[usable, "game_pk"].to_numpy(), config["splits"], config["seed"]
    )

    add("swing propensity", "out-of-fold log loss", "all",
        variants.scores(swung, opp.loc[usable, "swing_propensity"])["log_loss"],
        n=int(usable.sum()))

    mark = clock("swing propensity", mark)
    near = opp[usable & opp["distance_bucket"].isin(NEAR).to_numpy()]
    near_takes = near[near["is_chase"] == 0]
    near_chases = near[near["is_chase"] == 1]

    fifths = near_chases["swing_propensity"].quantile([0.2, 0.4, 0.6, 0.8]).to_numpy()
    take_fifth = np.digitize(near_takes["swing_propensity"], fifths) + 1

    for name in scored:

        for bins in (5, 10):
            result = variants.chase_weighted_residual(near, f"oof_{name}", bins=bins)
            for label in NEAR + ["near"]:
                residual, error, count = result[label]
                add(name, f"chase-weighted take residual, {bins} bins (points)", label,
                    100 * residual, se=100 * error, n=count)
            if result["uncovered"] > 0:
                notices.append(
                    f"{year} {name}: {100 * result['uncovered']:.2f}% of near chases sit "
                    f"in a propensity bin x bucket with no takes ({bins} bins)."
                )

        for fifth in range(1, 6):
            part = near_takes[take_fifth == fifth]
            gap, z = variants.gap_and_z(part["was_called_strike"], part[f"oof_{name}"])
            add(name, "calibration: swing-propensity fifth", fifth, 1000 * gap,
                se=abs(1000 * gap / z) if z else np.nan, n=len(part))

        intercept, slope, error = variants.recalibration_slope(near_takes, f"oof_{name}")
        add(name, "recalibration slope on swing propensity", "near", slope, se=error,
            n=len(near_takes))

        if name in model_names:
            # The logit-linear extrapolation to the chases, for comparison only.
            chance = near_chases[f"price_{name}"].to_numpy()
            adjusted = special.expit(
                special.logit(np.clip(chance, 1e-9, 1 - 1e-9)) + intercept
                + slope * special.logit(
                    np.clip(near_chases["swing_propensity"].to_numpy(), 1e-6, 1 - 1e-6)
                )
            )
            for bucket in NEAR:
                part = (near_chases["distance_bucket"] == bucket).to_numpy()
                add(name, "logit-linear shift on chases (points)", bucket,
                    100 * float((adjusted[part] - chance[part]).mean()), n=int(part.sum()))

    # ---------- the hitter-level called-strike table ----------

    by_hitter = opp.groupby("batter").agg(opportunities=("is_chase", "size"))
    by_hitter["near_chase_rate"] = 100 * near.groupby("batter")["is_chase"].mean()
    bucket_slopes = {}

    for bucket in NEAR + ["near"]:

        part = near_takes if bucket == "near" else near_takes[
            near_takes["distance_bucket"] == bucket
        ]

        for name in scored:

            chance = part[f"oof_{name}"]
            table = pd.DataFrame({
                "batter": part["batter"].to_numpy(),
                "called": part["was_called_strike"].to_numpy(dtype=float),
                "expected": chance.to_numpy(),
                "variance": (chance * (1 - chance)).to_numpy(),
            }).groupby("batter").agg(
                takes=("called", "size"), called=("called", "sum"),
                expected=("expected", "sum"), variance=("variance", "sum"),
            ).join(by_hitter)

            table = table[
                (table["opportunities"] >= HITTER_MINIMUM_OPPORTUNITIES)
                & (table["takes"] >= HITTER_MINIMUM_NEAR_TAKES)
            ]

            residual = 100 * (table["called"] - table["expected"]) / table["takes"]
            slope, error = weighted_slope(table["near_chase_rate"], residual, table["takes"])

            add(name, "hitter-level called strikes: slope", bucket, slope, se=error,
                n=len(table))

            if name == "side":
                bucket_slopes[bucket] = slope

            if bucket != "near":
                continue

            thirds = pd.qcut(
                table["near_chase_rate"], 3,
                labels=["patient third", "middle third", "free-swinging third"]
            )

            for third, members in table.groupby(thirds, observed=True):
                add(name, "hitter-level called strikes: thirds", third,
                    100 * (members["called"].sum() - members["expected"].sum())
                    / members["takes"].sum(),
                    se=100 * np.sqrt(members["variance"].sum()) / members["takes"].sum(),
                    n=int(members["takes"].sum()))

    # ---------- hitters, priced by the pipeline's own code ----------

    mark = clock("chase and hitter-level tables", mark)

    in_file = base[KEYS].merge(
        costs[KEYS + ["distance_outside_zone", "is_chase"]].rename(columns={
            "distance_outside_zone": "frame_distance", "is_chase": "frame_is_chase",
        }),
        on=KEYS, how="left", validate="one_to_one"
    )
    priced_here = in_file["frame_is_chase"].notna().to_numpy()

    # The opportunity set, the distance and the chase flag are the pitch
    # table's, so a table measured against another zone is priced as it is.
    pitches = base.copy()
    pitches["is_outside_zone"] = priced_here.astype(int)
    if not config["default_run"]:
        # A pitch that is not an opportunity in this table is not a chase.
        pitches["is_chase"] = 0
    pitches.loc[priced_here, "distance_outside_zone"] = (
        in_file.loc[priced_here, "frame_distance"].to_numpy()
    )
    pitches.loc[priced_here, "is_chase"] = (
        in_file.loc[priced_here, "frame_is_chase"].to_numpy().astype(int)
    )

    run_values = {
        "counts": config["counts"][config["counts"]["game_year"] == year],
        "events": config["events"][config["events"]["game_year"] == year],
        "plate_appearances": pd.read_parquet(
            PA_VALUE_FILE, columns=["game_pk", "at_bat_number", "game_year", "run_value"],
            filters=[("game_year", "==", year)]
        ),
    }

    hitters = []
    scales = []
    pitch_costs = costs[KEYS + ["batter", "game_year"]].copy()
    priced_by = {}

    for name in model_names:

        priced = variants.price_with_rate(
            pitches, run_values, opp.set_index(KEYS)[f"price_{name}"]
        )

        if len(priced) != len(costs):
            raise SystemExit(
                f"{year}: college_method priced {len(priced)} pitches, the pitch "
                f"table has {len(costs)}."
            )

        bucket = costs.merge(priced[KEYS + ["distance_bucket"]], on=KEYS,
                             suffixes=("", "_priced"), validate="one_to_one")
        if (bucket["distance_bucket"].astype(str)
                != bucket["distance_bucket_priced"].astype(str)).any():
            raise SystemExit(
                f"{year}: the pitch table's distance buckets are not step 04's "
                "bins of its own distance."
            )

        priced["pitch_group"] = cm.pitch_group(priced["pitch_type"]).to_numpy()
        priced_by[name] = priced

        if name == "side":

            saved = priced.merge(costs, on=KEYS, suffixes=("", "_saved"), validate="one_to_one")

            for column in ("chase_cost", "expected_cost_per_pitch", "runs_saved"):
                gap = float(np.abs(saved[column] - saved[f"{column}_saved"]).max())
                add("side", "reproduction", f"{column}, largest difference", gap,
                    n=len(saved))
                if gap > REPRODUCTION_TOLERANCE:
                    raise SystemExit(
                        f"{year}: college_method.price() with the saved chance does "
                        f"not reproduce {column} (largest difference {gap:.3g})."
                    )
        else:
            pitch_costs = pitch_costs.merge(
                priced[KEYS + ["called_strike_rate", "chase_cost",
                               "expected_cost_per_pitch", "runs_saved"]]
                .rename(columns=lambda c: c if c in KEYS else f"{c}_{name}"),
                on=KEYS, how="left", validate="one_to_one"
            )

        for baseline in BASELINES:

            frame = priced if baseline == "main" else variants.with_pitch_group_baseline(
                priced, config["pitch_group_minimum"]
            )
            qualified, _, scale = method.hitter_seasons(frame, pitches, method.MLB_SETTINGS)

            hitters.append(qualified[[
                "batter", "game_year", "plate_appearances", "chase_rate",
                "runs_saved_per_600_pa", "standard_error_per_600_pa",
                "shrinkage_factor", "league_chase_cost_per_600_pa",
                "chase_plus", "chase_plus_raw",
            ]].assign(price=name, baseline=baseline))

            scales.append(scale.assign(price=name, baseline=baseline))

    # ---------- the hitter-level effect, if it carried to his chases ----------

    mark = clock("pricing and hitter seasons", mark)

    today = hitters[0].set_index("batter")
    centre = by_hitter["near_chase_rate"].reindex(today.index).mean()
    strike_minus_ball = pd.Series(strike_value - ball_value, index=opp.index)

    carried = near_chases[["batter", "distance_bucket"]].copy()
    carried["change"] = (
        carried["distance_bucket"].map(bucket_slopes).astype(float)
        * (carried["batter"].map(by_hitter["near_chase_rate"]) - centre) / 100
        * strike_minus_ball.reindex(carried.index)
    )
    cost_change = carried.groupby("batter")["change"].sum().reindex(today.index).fillna(0.0)
    points = (
        -100 * (cost_change / today["plate_appearances"] * 600)
        / today["league_chase_cost_per_600_pa"] * (1 - today["shrinkage_factor"])
    )

    add("side", "hitter-level effect carried to chases (xChase+ points)", "sd",
        float(points.std()), n=len(points))
    add("side", "hitter-level effect carried to chases (xChase+ points)", "largest",
        float(points.abs().max()), n=len(points))
    add("side", "hitter-level effect carried to chases (xChase+ points)",
        "r with xChase+", float(points.corr(today["chase_plus"])), n=len(points))

    # ---------- offense, as steps 05 and 09 define it ----------

    ends = pitches[pitches["woba_denom"] > 0].copy()
    in_play = ends["description"] == "hit_into_play"
    has_estimate = ends["estimated_woba_using_speedangle"].notna()
    ends["xwoba_value"] = np.where(
        in_play & has_estimate, ends["estimated_woba_using_speedangle"], ends["woba_value"]
    )
    chased_in_play = in_play & (ends["is_chase"] == 1)

    def xwoba(table):
        totals = table.groupby(["batter", "game_year"])[["xwoba_value", "woba_denom"]].sum()
        return totals["xwoba_value"] / totals["woba_denom"]

    offense = pd.DataFrame({
        "xwoba": xwoba(ends),
        "xwoba_without_chased_in_play": xwoba(ends[~chased_in_play]),
    }).reset_index()

    # ---------- cards: the backtest's leak rule, latest season only ----------

    leaks = {}

    if year == config["latest"]:

        plate_appearances = today["plate_appearances"]

        for name in model_names:

            frame = priced_by[name]
            frame = frame[
                frame["plate_x_batter"].notna() & frame["plate_z_normalized"].notna()
            ].copy()
            frame = lr.add_labels(frame, float((frame["sz_top"] - frame["sz_bot"]).mean()))
            frame = lr.add_choices_contact(frame)
            frame["e"] = frame.groupby(lr.BACKTEST_LEAGUE_CELL)["is_chase"].transform("mean")

            found = {}

            for batter, mine in frame[frame["batter"].isin(today.index)].groupby("batter"):
                top = lr.leak_cells(mine, 600 / plate_appearances[batter], "e").head(lr.LEAK_TOP)
                found[int(batter)] = [
                    tuple(cell) for cell in top[lr.LEAK_CELL].itertuples(index=False)
                ]

            leaks[name] = found

    return {
        "year": year,
        "rows": rows,
        "notices": notices,
        "has_angles": angles is not None,
        "hitters": pd.concat(hitters, ignore_index=True),
        "scales": pd.concat(scales, ignore_index=True),
        "offense": offense,
        "pitch_costs": pitch_costs,
        "leaks": leaks,
        "models": model_names,
        "seconds": time.time() - started,
        "stage_seconds": {**seconds, "offense and cards": time.time() - mark},
    }


# --------------------------------------------------
# ACROSS SEASONS: HITTERS
# --------------------------------------------------

def beyond_chase_rate(table, column):
    """Step 09's: what a straight line on chase rate leaves, per season."""

    left_over = pd.Series(np.nan, index=table.index)

    for _, one in table.groupby("game_year"):
        slope, intercept = np.polyfit(one["chase_rate"], one[column], 1)
        left_over.loc[one.index] = one[column] - (intercept + slope * one["chase_rate"])

    return left_over


def correlation(a, b):
    return float(np.corrcoef(np.asarray(a, dtype=float), np.asarray(b, dtype=float))[0, 1])


def hitter_checks(results, prices, default_run, add, notices):
    """
    Movement of xChase+, year to year, offense, the 2 x 2 of price by
    baseline cell and the bootstrap of each difference from today's.
    Returns the rows the rule needs.
    """

    hitters = pd.concat([r["hitters"] for r in results], ignore_index=True)
    offense = pd.concat([r["offense"] for r in results], ignore_index=True)
    scales = pd.concat([r["scales"] for r in results], ignore_index=True)
    seasons = sorted(int(year) for year in hitters["game_year"].unique())

    wide = (
        hitters[(hitters["price"] == "side") & (hitters["baseline"] == "main")]
        [["batter", "game_year", "plate_appearances", "chase_rate"]]
        .merge(offense, on=["batter", "game_year"], how="left")
    )

    for price in prices:
        for baseline in BASELINES:
            part = hitters[(hitters["price"] == price) & (hitters["baseline"] == baseline)]
            part = part[["batter", "game_year", "chase_plus", "chase_plus_raw",
                         "shrinkage_factor", "league_chase_cost_per_600_pa"]]
            part = part.rename(columns={
                "chase_plus": f"shrunk|{price}|{baseline}",
                "chase_plus_raw": f"raw|{price}|{baseline}",
                "shrinkage_factor": f"factor|{price}|{baseline}",
                "league_chase_cost_per_600_pa": f"league|{price}|{baseline}",
            })
            wide = wide.merge(part, on=["batter", "game_year"], how="left", validate="one_to_one")
            wide[f"beyond|{price}|{baseline}"] = beyond_chase_rate(
                wide, f"raw|{price}|{baseline}"
            )

    if wide.isna().any().any():
        raise SystemExit("Some qualified hitter-seasons are missing a price or an offense.")

    # ---------- movement against today's, fully re-estimated ----------

    for price in prices[1:]:
        for baseline in BASELINES:

            shift_column = wide[f"shrunk|{price}|{baseline}"] - wide[f"shrunk|side|{baseline}"]
            per_season = []

            for year, one in wide.groupby("game_year"):

                shift = shift_column.loc[one.index]
                new = one[f"shrunk|{price}|{baseline}"]
                old = one[f"shrunk|side|{baseline}"]

                summary = {
                    "sd": shift.std(),
                    "p10": shift.quantile(0.1),
                    "p90": shift.quantile(0.9),
                    "largest": shift.abs().max(),
                    "moved 2+": int((shift.abs() >= 2).sum()),
                    "moved 5+": int((shift.abs() >= 5).sum()),
                    "pearson": new.corr(old),
                    "spearman": new.corr(old, method="spearman"),
                    "rank moves of 5+": int(
                        (new.rank(ascending=False) - old.rank(ascending=False)).abs().ge(5).sum()
                    ),
                    "league chase cost per 600 PA, change %": 100 * (
                        one[f"league|{price}|{baseline}"].iloc[0]
                        / one[f"league|side|{baseline}"].iloc[0] - 1
                    ),
                    "mean shrinkage factor, change": (
                        one[f"factor|{price}|{baseline}"].mean()
                        - one[f"factor|side|{baseline}"].mean()
                    ),
                }
                per_season.append(summary)

                for group, value in summary.items():
                    add(year, price, "xChase+ shift from today's", group, float(value),
                        n=len(one), baseline=baseline)

            mean = pd.DataFrame(per_season).mean()
            for group, value in mean.items():
                add("all", price, "xChase+ shift from today's", group, float(value),
                    n=len(wide), baseline=baseline)
            add("all", price, "xChase+ shift from today's", "sd, all seasons",
                float(shift_column.std()), n=len(wide), baseline=baseline)
            add("all", price, "xChase+ shift from today's", "largest, all seasons",
                float(shift_column.abs().max()), n=len(wide), baseline=baseline)

    for row in scales.itertuples():
        add(row.game_year, row.price, "talent SD (xChase+ points)", "all",
            float(row.talent_sd_chase_plus), n=int(row.qualified), baseline=row.baseline)

    # ---------- the yardsticks ----------

    pairs = {}

    # Only consecutive seasons make a pair: --seasons 2021 2023 has none.
    for first, second in zip(seasons[:-1], seasons[1:]):
        if second != first + 1:
            continue
        a = wide[wide["game_year"] == first].set_index("batter")
        b = wide[wide["game_year"] == second].set_index("batter")
        both = a.index.intersection(b.index)
        pairs[f"{first}-{second}"] = (a.loc[both], b.loc[both])

    by_season = {year: wide[wide["game_year"] == year] for year in seasons}

    yardsticks = {
        "year-to-year r, unshrunk xChase+": lambda a, b, key: correlation(
            a[f"raw|{key}"], b[f"raw|{key}"]),
        "year-to-year r, beyond chase rate": lambda a, b, key: correlation(
            a[f"beyond|{key}"], b[f"beyond|{key}"]),
        "next-season xwOBA r": lambda a, b, key: correlation(
            a[f"shrunk|{key}"], b["xwoba"]),
    }
    same_season = "same-season xwOBA r"

    if not pairs:
        # One season: nothing to correlate year to year.
        yardsticks = {}
        notices.append(
            "No two consecutive seasons in this run, so there is no year-to-year "
            "or next-season correlation and the rule's do-no-harm guard is not applied."
        )

    def all_statistics(pair_sample, season_sample):
        out = {}
        for price in prices:
            for baseline in BASELINES:
                key = f"{price}|{baseline}"
                for name, function in yardsticks.items():
                    out[(name, price, baseline)] = [
                        function(a, b, key) for a, b in pair_sample.values()
                    ]
                out[(same_season, price, baseline)] = [
                    correlation(one[f"shrunk|{key}"], one["xwoba_without_chased_in_play"])
                    for one in season_sample.values()
                ]
        return out

    point = all_statistics(pairs, by_season)

    # Paired bootstrap: hitters resampled within each pair (and within each
    # season for the same-season row), the same draw for every price, so
    # the SE is of the difference. The fitted models and the league
    # baseline are held fixed, and a hitter in two pairs is drawn in each
    # separately.
    generator = np.random.default_rng(BOOTSTRAP_SEED)
    draws = []

    for _ in range(BOOTSTRAP_DRAWS):

        pair_sample = {}
        for label, (a, b) in pairs.items():
            picked = generator.integers(0, len(a), len(a))
            pair_sample[label] = (a.iloc[picked], b.iloc[picked])

        season_sample = {}
        for year, one in by_season.items():
            season_sample[year] = one.iloc[generator.integers(0, len(one), len(one))]

        sample = all_statistics(pair_sample, season_sample)
        draws.append({
            key: np.mean(values) - np.mean(sample[(key[0], "side", key[2])])
            for key, values in sample.items() if key[1] != "side"
        })

    draws = pd.DataFrame(draws)
    rule_rows = {price: [] for price in prices[1:]}

    for (name, price, baseline), values in point.items():

        labels = list(by_season) if name == same_season else list(pairs)
        sizes = (
            [len(one) for one in by_season.values()] if name == same_season
            else [len(a) for a, _ in pairs.values()]
        )

        for label, value, size in zip(labels, values, sizes):
            add(label, price, name, "r", value, n=size, baseline=baseline)

        add("all", price, name, "mean r", float(np.mean(values)), n=int(np.sum(sizes)),
            baseline=baseline)

        if price == "side":
            continue

        difference = float(np.mean(values) - np.mean(point[(name, "side", baseline)]))
        error = float(draws[(name, price, baseline)].std())

        add("all", price, name, "mean r minus today's", difference, se=error,
            n=int(np.sum(sizes)), baseline=baseline)

        if name.startswith("year-to-year"):
            rule_rows[price].append({
                "yardstick": name, "baseline": baseline,
                "difference": difference, "se": error,
            })

    # ---------- check 3, second half: the correlations step 09 wrote ----------

    if default_run:

        def largest_gap(label, mine, theirs):
            # Matched by season or season pair, so an order or a row
            # missing from step 09's file cannot slip through.
            missing = [key for key in mine if key not in theirs.index]
            if missing:
                raise SystemExit(f"{label} has no row for {missing}. Run step 09.")
            return float(max(abs(mine[key] - theirs[key]) for key in mine))

        def pair_label(frame):
            return (frame["first_season"].astype(int).astype(str) + "-"
                    + frame["second_season"].astype(int).astype(str))

        gaps = {}

        if pairs:
            reliability = pd.read_csv(RELIABILITY_FILE)
            reliability = reliability.set_index(pair_label(reliability))
            following = pd.read_csv(NEXT_SEASON_FILE)
            following = following[following["stat"] == "xChase+"].set_index("seasons")
            for column, yardstick in (
                ("xchase_plus_r", "year-to-year r, unshrunk xChase+"),
                ("xchase_plus_beyond_chase_rate_r", "year-to-year r, beyond chase rate"),
            ):
                gaps[f"xchase_reliability.csv, {column}"] = largest_gap(
                    RELIABILITY_FILE.name,
                    dict(zip(pairs, point[(yardstick, "side", "main")])),
                    reliability[column])
            gaps["offense_next_season.csv, r_with_next_xwoba"] = largest_gap(
                NEXT_SEASON_FILE.name,
                dict(zip(pairs, point[("next-season xwOBA r", "side", "main")])),
                following["r_with_next_xwoba"])

        same = pd.read_csv(SAME_SEASON_FILE)
        same = same.set_index(same["game_year"].astype(int))
        gaps["offense_same_season.csv, xchase_plus_vs_xwoba"] = largest_gap(
            SAME_SEASON_FILE.name,
            dict(zip(by_season, point[(same_season, "side", "main")])),
            same["xchase_plus_vs_xwoba"])

        for label, gap in gaps.items():
            add("all", "side", "reproduction", f"{label}, largest difference", float(gap))
            if gap > REPRODUCTION_TOLERANCE:
                raise SystemExit(
                    f"The hitters rebuilt here do not reproduce {label} "
                    f"(largest difference {gap:.3g})."
                )
    elif not default_run:
        notices.append(
            "Not the pipeline's pitch file, so the year-to-year and offense "
            "correlations are not compared with step 09's files."
        )

    return rule_rows, wide


def leaderboard_check(results, leaderboard_file, add, notices):
    """Check 3, first half: the saved chance rebuilds the leaderboard."""

    if leaderboard_file is None:
        notices.append(
            "No leaderboard for this pitch table, so the rebuilt xChase+ is "
            "not compared with step 04's."
        )
        return

    board = pd.read_csv(leaderboard_file)
    hitters = pd.concat([r["hitters"] for r in results], ignore_index=True)
    hitters = hitters[hitters["price"] == "side"]
    board = board[board["game_year"].isin(hitters["game_year"].unique())]

    for baseline, shrunk, raw in (
        ("main", "xchase_plus", "xchase_plus_raw"),
        ("pitch group", None, "xchase_plus_pitch_group_raw"),
    ):
        mine = hitters[hitters["baseline"] == baseline]
        both = mine.merge(board, on=["batter", "game_year"], suffixes=("", "_board"))

        if baseline == "main" and not (len(both) == len(mine) == len(board)):
            raise SystemExit(
                f"{len(mine)} hitter-seasons qualify here, the leaderboard has {len(board)}."
            )

        for mine_column, board_column in (("chase_plus", shrunk), ("chase_plus_raw", raw)):

            if board_column is None:
                continue
            if board_column not in both.columns:
                notices.append(f"The leaderboard has no {board_column}; not compared.")
                continue

            gap = float(np.abs(both[mine_column] - both[board_column]).max())
            add("all", "side", "reproduction",
                f"leaderboard {board_column}, largest difference", gap,
                n=len(both), baseline=baseline)

            if gap > REPRODUCTION_TOLERANCE:
                raise SystemExit(
                    f"college_method with the saved chance does not reproduce the "
                    f"leaderboard's {board_column} (largest difference {gap:.3g})."
                )


def card_checks(results, add):
    """How many latest-season leak sets a variant's prices would change."""

    latest = results[-1]

    if not latest["leaks"]:
        return

    today = latest["leaks"]["side"]
    year = latest["year"]

    add(year, "side", "cards: the backtest's leak rule", "hitters", len(today))
    add(year, "side", "cards: the backtest's leak rule", "hitters with a leak",
        sum(len(cells) > 0 for cells in today.values()))
    add(year, "side", "cards: the backtest's leak rule", "leak cells",
        sum(len(cells) for cells in today.values()))

    for name, found in latest["leaks"].items():

        if name == "side":
            continue

        summary = {
            "same leak set": sum(set(found[b]) == set(today[b]) for b in today),
            "same first two leaks": sum(found[b][:2] == today[b][:2] for b in today),
            "cells dropped": sum(len(set(today[b]) - set(found[b])) for b in today),
            "cells added": sum(len(set(found[b]) - set(today[b])) for b in today),
        }

        for group, value in summary.items():
            add(year, name, "cards: the backtest's leak rule", group, value, n=len(today))


# --------------------------------------------------
# THE WRITE-UP
# --------------------------------------------------

def markdown(table, seasons, models, verdicts, stamp, config, notices,
             without_angles=()):
    """called_strike_variants.md from the rows of the csv."""

    lookup = {
        (r.game_year, r.model, r.baseline, r.check, r.group): r
        for r in table.itertuples()
    }

    def cell(year, model, check, group, baseline=""):
        return lookup[(str(year), model, baseline, check, str(group))]

    def value(year, model, check, group, baseline=""):
        return cell(year, model, check, group, baseline).value

    def with_se(year, model, check, group, digits=2, baseline=""):
        r = cell(year, model, check, group, baseline)
        return f"{r.value:+.{digits}f} ({r.se:.{digits}f})"

    def with_z(year, model, check, group):
        r = cell(year, model, check, group)
        z = r.value / r.se if r.se else float("nan")
        return f"{r.value:+.1f} ({z:+.1f})"

    def md_table(header, body):
        lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
        return "\n".join(lines)

    def span(numbers, pattern="{:.2f}"):
        low, high = min(numbers), max(numbers)
        if pattern.format(low) == pattern.format(high):
            return pattern.format(low)
        return f"{pattern.format(low)} to {pattern.format(high)}"

    candidates = [name for name in models if name != "side"]
    scored = models + list(BOOSTED)
    residual = "chase-weighted take residual, 5 bins (points)"
    residual_10 = "chase-weighted take residual, 10 bins (points)"

    if len(seasons) == 1:
        season_text = f"Season {seasons[0]}"
    elif seasons == list(range(seasons[0], seasons[-1] + 1)):
        season_text = f"Seasons {seasons[0]}-{seasons[-1]}"
    else:
        season_text = "Seasons " + ", ".join(str(year) for year in seasons)

    out = []
    out.append("# Called-strike model variants")
    out.append("")
    out.append(
        f"Written by `scripts/26_check_called_strike_variants.py`. Stamp `{stamp}` "
        "(step 04's run fingerprint + a hash of the check's two scripts). "
        f"Pitch table: `{Path(config['pitch_file']).name}`. {season_text}. "
        "A check beside the pipeline: no leaderboard, "
        "card or frozen prediction reads it. Every number here is in "
        f"`{config['csv_name']}`."
    )
    out.append("")
    out.append("## Verdicts")
    out.append("")

    for name in candidates:
        label, reasons = verdicts[name]
        out.append(f"- **{MODEL_NAMES[name]}** ({variants.VARIANT_LABELS[name]}): "
                   f"**{label}**. " + "; ".join(reasons) + ".")

    out.append("")
    out.append(
        "The rule, set on the pipeline's 2021-2026 seasons after the sizing and not "
        "pre-registered: "
        "a variant is judged against today's model season by season. "
        "**Drop** if in any season its out-of-fold log loss on takes is not lower than "
        "today's, or its chase-weighted take residual is farther from zero than today's "
        "by more than its own standard error. "
        f"**Adopt** only if out-of-fold log loss is lower in every season and by at least "
        f"{100 * variants.RULE_LOG_LOSS_GAIN:.0f}% on average, the chase-weighted take "
        "residual is nearer zero than today's and within "
        f"{variants.RULE_RESIDUAL_ZERO_SE:.0f} SE of zero in every season, margins the "
        "variant was not fit to show no more cells beyond 3 SE than today's in any season "
        "and fewer in total, and neither year-to-year correlation falls by more than "
        f"{variants.RULE_HARM_SE:.0f} bootstrap SE and {variants.RULE_HARM_R} under both "
        "baseline cells. **Keep beside** otherwise. "
        "No take price can move a hitter-level correlation by 0.01 (the borderline bucket "
        "is 12% of chase cost), so those correlations are do-no-harm guards and the "
        "evidence for a called-strike model has to be on the takes, where chases live. "
        "Steps 14 and 16 are not part of the rule: neither can be pointed at another "
        "pitch file."
    )
    out.append("")

    # ---------- takes ----------

    out.append("## Takes, out of fold by game")
    out.append("")
    out.append(
        "Step 04's folds. Log loss, with the change from today's model. Coefficients: "
        + ", ".join(
            f"{MODEL_NAMES[name].lower()} {int(value(seasons[-1], name, 'coefficients', 'all'))}"
            for name in models
        ) + "."
    )
    out.append("")

    body = []
    for name in scored:
        row = [MODEL_NAMES[name]]
        for year in seasons:
            mine = value(year, name, "out-of-fold log loss", "all")
            today = value(year, "side", "out-of-fold log loss", "all")
            row.append(f"{mine:.5f}" if name == "side"
                       else f"{mine:.5f} ({100 * (mine / today - 1):+.2f}%)")
        body.append(row)
    out.append(md_table([""] + [str(year) for year in seasons], body))
    out.append("")

    slopes = {
        name: [value(year, name, "calibration slope", "all") for year in seasons]
        for name in scored
    }
    out.append(
        "Calibration slope: "
        + "; ".join(f"{MODEL_NAMES[name].lower()} {span(slopes[name], '{:.3f}')}"
                    for name in scored) + "."
    )
    out.append("")

    # ---------- calibration ----------

    out.append("## Calibration by pitch group: the margin the variant was given")
    out.append("")
    out.append(
        "Actual minus out-of-fold predicted called strikes per 1,000 takes (z in "
        "brackets), near-zone takes. The borderline bucket is 0 to 0.15 ft outside the "
        "zone, just off 0.15 to 0.35 ft. The pitch-group model has a free level for "
        "breaking and offspeed pitches on each side of the zone, so this table is close "
        "to in-sample for it."
    )
    out.append("")

    shown = [name for name in models]
    body = []
    for year in seasons:
        for bucket in NEAR:
            for group in cm.PITCH_GROUPS:
                key = f"{bucket} / {group}"
                takes = int(cell(year, "side", "calibration: pitch group x bucket", key).n)
                body.append(
                    [year, bucket, group, f"{takes:,}"]
                    + [with_z(year, name, "calibration: pitch group x bucket", key)
                       for name in shown]
                )
    out.append(md_table(
        ["Season", "Bucket", "Pitch group", "Takes"] + [MODEL_NAMES[name] for name in shown],
        body
    ))
    out.append("")

    body = []
    for name in scored:
        body.append(
            [MODEL_NAMES[name]]
            + [int(value(year, name, "cells beyond 3 SE", "side x bucket x pitch group"))
               for year in seasons]
        )
    cells = int(cell(seasons[-1], "side", "cells beyond 3 SE", "side x bucket x pitch group").n)
    out.append(f"Side x bucket x pitch group cells beyond 3 SE, of {cells} a season:")
    out.append("")
    out.append(md_table([""] + [str(year) for year in seasons], body))
    out.append("")

    out.append("## Calibration on margins the variant was not fit to")
    out.append("")
    out.append(
        f"Near-zone takes, out of fold, cells with at least {MARGIN_MINIMUM_TAKES} takes: "
        "pitch type, pitch group x two strikes, pitch group x batter side. Cells beyond "
        "3 SE, all three margins together (cells a season in the header):"
    )
    out.append("")

    body = []
    for name in scored:
        body.append(
            [MODEL_NAMES[name]]
            + [int(value(year, name, "cells beyond 3 SE", "margins the variant was not fit to"))
               for year in seasons]
            + [int(sum(value(year, name, "cells beyond 3 SE",
                             "margins the variant was not fit to") for year in seasons))]
        )
    header = [""] + [
        f"{year} ({int(cell(year, 'side', 'cells beyond 3 SE', 'margins the variant was not fit to').n)})"
        for year in seasons
    ] + ["Total"]
    out.append(md_table(header, body))
    out.append("")

    out.append("By margin, cells beyond 3 SE summed over the seasons (rms z in brackets, "
               "mean of seasons):")
    out.append("")
    body = []
    for label in OUTSIDE_MARGINS:
        row = [label]
        for name in models:
            beyond = int(sum(value(year, name, "cells beyond 3 SE", label) for year in seasons))
            rms = np.mean([value(year, name, "rms z", label) for year in seasons])
            row.append(f"{beyond} ({rms:.1f})")
        body.append(row)
    out.append(md_table(["Margin"] + [MODEL_NAMES[name] for name in models], body))
    out.append("")

    out.append("Inside the fastball group, per 1,000 near-zone takes (z):")
    out.append("")
    body = []
    for year in seasons:
        for pitch_type, label in (("FF", "four-seam"), ("SI", "sinker"), ("FC", "cutter")):
            key = (str(year), "side", "", "calibration: pitch type", pitch_type)
            if key not in lookup:
                continue
            body.append(
                [year, label, f"{int(lookup[key].n):,}"]
                + [with_z(year, name, "calibration: pitch type", pitch_type) for name in models]
            )
    out.append(md_table(
        ["Season", "Pitch", "Takes"] + [MODEL_NAMES[name] for name in models], body
    ))
    out.append("")

    # ---------- where chases live ----------

    if not without_angles:
        swing_inputs = "movement, approach angles, velocity and handedness"
    elif set(without_angles) == set(seasons):
        swing_inputs = (
            "movement, velocity and handedness (no approach angles: the raw trajectory "
            "columns were not there)"
        )
    else:
        swing_inputs = (
            "movement, approach angles (not in "
            + ", ".join(str(year) for year in without_angles)
            + ", where the raw trajectory columns were not there), velocity and handedness"
        )

    out.append("## Where chases live: the take residual, weighted by chases")
    out.append("")
    out.append(
        "A league swing-propensity model (boosted trees on location, count, pitch group, "
        f"{swing_inputs}, no hitter identity, out of "
        "fold by game) scores how much each pitch looks like one hitters swing at. "
        "Near-zone takes are cut into five bins at the quintiles of the chases' "
        "propensity; in each bin x bucket the take residual (called minus predicted, out "
        "of fold) is taken, and the cells are weighted by the chases in them. Points of "
        "strike chance, SE in brackets; positive means the model is too low on takes that "
        "look like chases. This is the model's misfit on recorded features at the chase "
        "distribution. It is not a measure of selection: what the hitter saw and Statcast "
        "did not record cannot show up in any takes-only calibration."
    )
    out.append("")

    for label, title in (("borderline", "Borderline bucket"),
                         ("near", "Both near buckets (the rule reads this one)")):
        out.append(f"{title}:")
        out.append("")
        body = []
        for name in scored:
            body.append([MODEL_NAMES[name]]
                        + [with_se(year, name, residual, label) for year in seasons])
        out.append(md_table([""] + [str(year) for year in seasons], body))
        out.append("")

    out.append("Beside it, the same with ten bins (both near buckets), and the "
               "logit-linear slope b on swing propensity (SE). The slope is fit mostly on "
               "takes in the lowest propensity bin and extrapolated to the chases, so its "
               "sign can disagree with the binned number; the binned number is the one to "
               "read.")
    out.append("")
    body = []
    for name in models:
        body.append([f"{MODEL_NAMES[name]}, ten bins"]
                    + [with_se(year, name, residual_10, "near") for year in seasons])
    for name in models:
        body.append([f"{MODEL_NAMES[name]}, slope b"]
                    + [with_se(year, name, "recalibration slope on swing propensity",
                               "near", digits=3) for year in seasons])
    for name in models:
        body.append([f"{MODEL_NAMES[name]}, logit-linear shift, borderline chases"]
                    + [f"{value(year, name, 'logit-linear shift on chases (points)', 'borderline'):+.2f}"
                       for year in seasons])
    out.append(md_table([""] + [str(year) for year in seasons], body))
    out.append("")

    out.append("Take residual per 1,000 by fifth of the chases' swing propensity "
               "(1 = least like a swing), z in brackets:")
    out.append("")
    body = []
    for year in seasons:
        for name in models:
            body.append(
                [year, MODEL_NAMES[name]]
                + [with_z(year, name, "calibration: swing-propensity fifth", fifth)
                   for fifth in range(1, 6)]
            )
    out.append(md_table(["Season", "Model", "1", "2", "3", "4", "5"], body))
    out.append("")

    # ---------- the chance on chases ----------

    out.append("## The strike chance each model puts on actual chases")
    out.append("")
    out.append("Full-season fits; today's column is the chance step 04 priced with.")
    out.append("")
    body = []
    for year in seasons:
        for bucket in NEAR:
            for group in ["all"] + cm.PITCH_GROUPS:
                key = f"{bucket} / {group}"
                chases = int(cell(year, "side", "mean strike chance on chases", key).n)
                body.append(
                    [year, bucket, group, f"{chases:,}"]
                    + [f"{value(year, name, 'mean strike chance on chases', key):.4f}"
                       for name in models]
                )
    out.append(md_table(
        ["Season", "Bucket", "Pitch group", "Chases"] + [MODEL_NAMES[name] for name in models],
        body
    ))
    out.append("")

    body = []
    for year in seasons:
        row = [year] + [
            f"{100 * value(year, 'side', 'called-strike rate on takes', bucket):.1f}%"
            for bucket in NEAR
        ]
        for name in candidates:
            row.append(
                f"{value(year, name, 'change in strike chance on near chases', 'sd'):.3f}"
            )
            row.append(
                f"{100 * value(year, name, 'change in strike chance on near chases', 'share beyond 10 points'):.1f}%"
            )
        body.append(row)
    header = ["Season", "Borderline takes called strikes", "Just-off takes called strikes"]
    for name in candidates:
        header += [f"{MODEL_NAMES[name]}: SD of change per near chase", "moved 10+ points"]
    out.append(md_table(header, body))
    out.append("")

    if "side_pitch_group" in models:
        out.append("The pitch-group model's fitted levels (log-odds, fastball on a side "
                   "miss the reference):")
        out.append("")
        body = []
        for column in variants.free_columns("side_pitch_group"):
            body.append(
                [column] + [f"{value(year, 'side_pitch_group', 'coefficient (log-odds)', column):+.2f}"
                            for year in seasons]
            )
        out.append(md_table(["Level"] + [str(year) for year in seasons], body))
        out.append("")

    # ---------- hitter-level called strikes ----------

    out.append("## Hitter-level called strikes: a handle on what is not recorded")
    out.append("")
    out.append(
        "If hitters swing at the pitches that look most like strikes, a free swinger's "
        "near-zone takes are the leftovers and should be called strikes less often than "
        "the model says. Per hitter (at least "
        f"{HITTER_MINIMUM_OPPORTUNITIES} out-of-zone pitches and "
        f"{HITTER_MINIMUM_NEAR_TAKES} near-zone takes): his out-of-fold take residual on "
        "borderline and just-off takes against his own near-zone chase rate. Slope in "
        "points of strike chance per point of chase rate (robust SE); thirds of hitters "
        "by chase rate, residual in points (z)."
    )
    out.append("")

    def third(year, name, label):
        r = cell(year, name, "hitter-level called strikes: thirds", label)
        return f"{r.value:+.2f} ({r.value / r.se:+.1f})"

    body = []
    for year in seasons:
        for name in scored:
            if name == "boosted_today_inputs":
                continue
            r = cell(year, name, "hitter-level called strikes: slope", "near")
            body.append([
                year, MODEL_NAMES[name], int(r.n), f"{r.value:+.3f} ({r.se:.3f})",
                third(year, name, "patient third"),
                third(year, name, "free-swinging third"),
            ])
    out.append(md_table(
        ["Season", "Model", "Hitters", "Slope (SE)", "Patient third", "Free-swinging third"],
        body
    ))
    out.append("")

    effect = "hitter-level effect carried to chases (xChase+ points)"
    body = [
        [year,
         f"{value(year, 'side', 'hitter-level called strikes: slope', 'borderline'):+.3f}",
         f"{value(year, 'side', 'hitter-level called strikes: slope', 'just off'):+.3f}",
         f"{value(year, 'side', effect, 'sd'):.2f}",
         f"{value(year, 'side', effect, 'largest'):.2f}",
         f"{value(year, 'side', effect, 'r with xChase+'):+.2f}"]
        for year in seasons
    ]
    out.append(
        "What that would do to xChase+ if the same slope held on his chases (today's "
        "model, each bucket's own slope, shrunk scale). Hitter identity is not in any "
        "price here and should not be: his chase rate would then price his chases."
    )
    out.append("")
    out.append(md_table(
        ["Season", "Slope, borderline", "Slope, just off", "SD of shift", "Largest",
         "r with xChase+"], body
    ))
    out.append("")

    # ---------- hitters ----------

    out.append("## Hitters")
    out.append("")
    if config["leaderboard"] is None:
        rebuilt = (
            "No leaderboard was given for this pitch table, so the xChase+ rebuilt from "
            "its saved chance is not compared with one."
        )
    elif config["default_run"]:
        rebuilt = "With step 04's saved chance this reproduces every xChase+ on the leaderboard."
    else:
        rebuilt = (
            "With the table's saved chance this reproduces every xChase+ in "
            f"`{Path(config['leaderboard']).name}`."
        )

    out.append(
        "Each chance is priced by `college_method.price()` and the season table rebuilt "
        "by `college_method.hitter_seasons()`, so the league baseline, every standard "
        "error and the DerSimonian-Laird spread are re-estimated under the variant. "
        + rebuilt
    )
    out.append("")

    shift = "xChase+ shift from today's"
    body = []
    for name in candidates:
        for baseline in BASELINES:
            def mean_of(group, name=name, baseline=baseline):
                return value("all", name, shift, group, baseline)
            body.append([
                MODEL_NAMES[name], baseline,
                f"{mean_of('sd, all seasons'):.2f}",
                f"{mean_of('largest, all seasons'):.2f}",
                f"{mean_of('moved 2+'):.1f}", f"{mean_of('moved 5+'):.1f}",
                f"{mean_of('spearman'):.3f}", f"{mean_of('rank moves of 5+'):.0f}",
                f"{mean_of('league chase cost per 600 PA, change %'):+.2f}%",
            ])
    out.append("xChase+ (shrunk) against today's price on the same baseline cell, "
               "all seasons; counts are per season:")
    out.append("")
    out.append(md_table(
        ["Price", "Baseline cell", "SD of shift", "Largest", "Moved 2+", "Moved 5+",
         "Spearman", "Rank moves of 5+", "League chase cost / 600 PA"], body
    ))
    out.append("")

    talent = "talent SD (xChase+ points)"
    out.append(
        "Talent SD re-estimated under each price (main baseline), xChase+ points: "
        + "; ".join(
            f"{MODEL_NAMES[name].lower()} "
            + span([value(year, name, talent, "all", "main") for year in seasons], "{:.1f}")
            for name in models
        ) + "."
    )
    out.append("")

    out.append("### Price by baseline cell")
    out.append("")
    out.append(
        "A price that knows the pitch judged against a baseline that does not lets pitch "
        "mix into the stat, so each price is judged against both baseline cells: the "
        "main one (season x count x distance bucket) and step 04's pitch-group cell. "
        "Mean of the season pairs; the difference from today's price on the same "
        "baseline with its paired bootstrap SE. A difference that shows on the main "
        "baseline and not on the pitch-group baseline is the footing, not the price. "
        "The everything model also prices movement, handedness and edge location, "
        "which neither baseline cell matches, so its rows are on unequal footing in both."
    )
    out.append("")

    repeat = "year-to-year r, unshrunk xChase+"
    beyond = "year-to-year r, beyond chase rate"

    def with_difference(name, check, baseline, key="all"):
        if (key, name, baseline, check, "mean r") not in lookup:
            return "no season pair"
        mean = value(key, name, check, "mean r", baseline)
        if name == "side":
            return f"{mean:.4f}"
        r = cell(key, name, check, "mean r minus today's", baseline)
        return f"{mean:.4f} ({r.value:+.4f}, SE {r.se:.4f})"

    body = []
    for baseline in BASELINES:
        for name in models:
            body.append([
                MODEL_NAMES[name], baseline,
                with_difference(name, repeat, baseline),
                with_difference(name, beyond, baseline),
            ])
    out.append(md_table(
        ["Price", "Baseline cell", "Year-to-year r", "Beyond chase rate r"], body
    ))
    out.append("")

    out.append("### Offense")
    out.append("")
    out.append(
        "Steps 05 and 09's definitions: same season, shrunk xChase+ against xwOBA without "
        "the plate appearances that ended on a chased ball in play; next season, shrunk "
        "xChase+ against next season's xwOBA over every plate appearance. Reported, not "
        "part of the rule: better hitters are pitched differently, so a correlation with "
        "xwOBA is not a test of how well a take is priced."
    )
    out.append("")
    body = []
    for baseline in BASELINES:
        for name in models:
            body.append([
                MODEL_NAMES[name], baseline,
                with_difference(name, "same-season xwOBA r", baseline),
                with_difference(name, "next-season xwOBA r", baseline),
            ])
    out.append(md_table(
        ["Price", "Baseline cell", "Same-season xwOBA r", "Next-season xwOBA r"], body
    ))
    out.append("")
    out.append(
        f"Bootstrap: hitters resampled within each season pair (within each season for "
        f"the same-season column), {BOOTSTRAP_DRAWS:,} draws, seed {BOOTSTRAP_SEED}, the "
        "same draw for every price. The fitted models and the league baseline are held "
        "fixed and each pair is resampled separately though hitters recur across pairs, "
        "so the SEs are a little small. Every pair is hitters qualified in both seasons."
    )
    out.append("")

    # ---------- cards ----------

    card = "cards: the backtest's leak rule"
    latest = seasons[-1]

    if (str(latest), "side", "", card, "hitters") in lookup:
        out.append("## Cards")
        out.append("")
        out.append(
            f"`leak_rules.leak_cells` (the backtest's rule, top {lr.LEAK_TOP}) on "
            f"{latest} under each price: {int(value(latest, 'side', card, 'hitters'))} "
            f"qualified hitters, {int(value(latest, 'side', card, 'hitters with a leak'))} "
            f"with a leak, {int(value(latest, 'side', card, 'leak cells'))} leak cells "
            "today. This is not step 17's own card rule (which adds the count check and "
            "a shrunk expectation). Targets do not move under any price: a target is a "
            "chase rate against the league's."
        )
        out.append("")
        body = [
            [MODEL_NAMES[name]]
            + [int(value(latest, name, card, group))
               for group in ("same leak set", "same first two leaks", "cells dropped",
                             "cells added")]
            for name in candidates
        ]
        out.append(md_table(
            ["Price", "Same leak set", "Same first two leaks", "Cells dropped",
             "Cells added"], body
        ))
        out.append("")

    out.append("## What this does not show")
    out.append("")
    out.append(
        "- Nothing here measures selection on what Statcast does not record. The "
        "chase-weighted residual is misfit on recorded features; the hitter-level table "
        "is one indirect handle with one specification.\n"
        "- Fastball / breaking / offspeed is a coarse grain: inside the fastball group "
        "the four-seam and the sinker miss in opposite directions and the pitch-group "
        "model does not fix either.\n"
        "- Catcher and umpire are not in any model here.\n"
        "- Steps 14 and 16 and step 17's own card rule were not run under a variant.\n"
        "- The rule's thresholds were chosen with the pipeline's 2021-2026 seasons in "
        "view."
    )

    if notices:
        out.append("")
        out.append("## Notices from this run")
        out.append("")
        out += [f"- {notice}" for notice in notices]

    return "\n".join(out) + "\n"


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Called-strike model variants beside the pipeline."
    )
    parser.add_argument("--pitch-file", default=str(COST_FILE),
                        help="Per-pitch price table (step 04's columns). Its distance, "
                             "zone side, bucket and chase flag are used as they are.")
    parser.add_argument("--label", default="",
                        help="Suffix for the three output files.")
    parser.add_argument("--leaderboard", default=None,
                        help="Leaderboard that matches --pitch-file (default: step 04's "
                             "for the pipeline's pitch file, none otherwise).")
    parser.add_argument("--check-file", default=None,
                        help="called_strike_model_check.csv that matches --pitch-file.")
    parser.add_argument("--height-column", default="plate_z_normalized",
                        help="Height as a share of the zone the distance was measured "
                             "from (pitch table first, then the cleaned pitches).")
    parser.add_argument("--across-column", default="plate_x_batter",
                        help="Position across the plate toward the outside edge, edge at "
                             "0.83 ft (pitch table first, then the cleaned pitches).")
    parser.add_argument("--seasons", default=None,
                        help="Comma-separated seasons (testing; needs --label).")
    parser.add_argument("--jobs", type=int, default=3, help="Seasons at a time.")
    parser.add_argument("--threads", type=int, default=4, help="Threads per season.")
    parser.add_argument("--verify-stamp", action="store_true",
                        help="Only say whether the csv on disk carries the current stamp.")
    args = parser.parse_args()

    output_csv, output_md, output_pitches = output_paths(args.label)
    stamp = current_stamp()

    if args.verify_stamp:
        if not output_csv.exists():
            raise SystemExit(f"{output_csv.name} is not there. Run this script.")
        on_disk = pd.read_csv(output_csv, dtype={"run_fingerprint": str},
                              keep_default_na=False)["run_fingerprint"].unique()
        if list(on_disk) != [stamp]:
            raise SystemExit(
                f"{output_csv.name} carries {list(on_disk)}, the current stamp is "
                f"{stamp}: step 04 or the check's scripts changed. Run this script "
                "again and re-read the README bullets that quote it."
            )
        log(f"{output_csv.name} carries the current stamp {stamp}.")
        return

    pitch_file = Path(args.pitch_file).resolve()
    default_run = pitch_file == COST_FILE.resolve()

    if args.seasons and not args.label:
        raise SystemExit("--seasons is for testing: give the outputs a --label.")

    leaderboard = args.leaderboard or (str(LEADERBOARD_FILE) if default_run else None)
    check_file = args.check_file or (str(CHECK_FILE) if default_run else None)

    settings = read_step_04_settings(
        ["OUT_OF_FOLD_SPLITS", "OUT_OF_FOLD_SEED", "PITCH_GROUP_CELL_MINIMUM"]
    )

    seasons = sorted(
        int(year) for year in
        pd.read_parquet(pitch_file, columns=["game_year"])["game_year"].unique()
    )
    if args.seasons:
        seasons = [int(year) for year in args.seasons.split(",")]

    config = {
        "pitch_file": str(pitch_file),
        "check_file": check_file,
        "leaderboard": leaderboard,
        "height_column": args.height_column,
        "across_column": args.across_column,
        "splits": settings["OUT_OF_FOLD_SPLITS"],
        "seed": settings["OUT_OF_FOLD_SEED"],
        "pitch_group_minimum": settings["PITCH_GROUP_CELL_MINIMUM"],
        "counts": pd.read_csv(COUNT_VALUE_FILE),
        "events": pd.read_csv(EVENT_VALUE_FILE),
        "latest": seasons[-1],
        "default_run": default_run,
        "threads": args.threads,
        "csv_name": output_csv.name,
    }

    check_named_columns(config)

    log(f"Called-strike variants on {pitch_file.name}, seasons {seasons}, stamp {stamp}")
    if not default_run:
        log("Not the pipeline's pitch file: distance, zone side, bucket and chase flag "
            "are the table's own.")

    started = time.time()
    results = Parallel(n_jobs=min(args.jobs, len(seasons)))(
        delayed(run_season)(year, config) for year in seasons
    )
    results = sorted(results, key=lambda r: r["year"])

    for r in results:
        log(f"  {r['year']}: {r['seconds']:.0f} s, models {r['models']} ("
            + ", ".join(f"{stage} {spent:.0f}" for stage, spent in r["stage_seconds"].items())
            + ")")

    notices = [notice for r in results for notice in r["notices"]]
    rows = [row for r in results for row in r["rows"]]

    def add(year, model, check, group, value=np.nan, se=np.nan, n=np.nan, baseline="", note=""):
        rows.append({
            "game_year": str(year), "model": model, "baseline": baseline, "check": check,
            "group": str(group), "value": value, "se": se, "n": n, "note": note,
        })

    # Only the models every season could fit are priced and judged.
    models = [name for name in PRICES if all(name in r["models"] for r in results)]

    leaderboard_check(results, leaderboard, add, notices)
    rule_rows, _ = hitter_checks(results, models, default_run, add, notices)
    card_checks(results, add)

    table = pd.DataFrame(rows)

    def season_value(year, model, check, group):
        match = table[
            (table["game_year"] == str(year)) & (table["model"] == model)
            & (table["check"] == check) & (table["group"] == group)
        ]
        return match.iloc[0]

    residual = "chase-weighted take residual, 5 bins (points)"
    outside = "margins the variant was not fit to"
    verdicts = {}

    for name in models[1:]:

        season_rows = []

        for year in seasons:
            mine = season_value(year, name, residual, "near")
            season_rows.append({
                "game_year": year,
                "log_loss": season_value(year, name, "out-of-fold log loss", "all")["value"],
                "log_loss_today": season_value(year, "side", "out-of-fold log loss", "all")["value"],
                "residual": mine["value"],
                "residual_se": mine["se"],
                "residual_today": season_value(year, "side", residual, "near")["value"],
                "outside_cells": season_value(year, name, "cells beyond 3 SE", outside)["value"],
                "outside_cells_today": season_value(year, "side", "cells beyond 3 SE", outside)["value"],
            })

        label, reasons = variants.verdict(season_rows, rule_rows[name])
        verdicts[name] = (label, reasons)
        add("all", name, "verdict", label, note="; ".join(reasons))
        log(f"VERDICT {name}: {label.upper()}. " + "; ".join(reasons))

    table = pd.DataFrame(rows).assign(run_fingerprint=stamp)[CSV_COLUMNS]
    without_angles = [r["year"] for r in results if not r["has_angles"]]

    # "\n" line ends on every machine, so a rerun on the Windows PC can be
    # compared with the committed files line by line.
    table.to_csv(output_csv, index=False, encoding="utf-8", lineterminator="\n")

    with open(output_md, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(
            markdown(table.fillna({"baseline": "", "note": ""}), seasons, models,
                     verdicts, stamp, config, notices, without_angles)
        )

    pd.concat([r["pitch_costs"] for r in results], ignore_index=True).to_parquet(
        output_pitches, index=False
    )

    for notice in notices:
        log("NOTICE:", notice)

    log(f"Done in {time.time() - started:.0f} s. Wrote {output_csv.name}, "
        f"{output_md.name} and {output_pitches.name} ({len(table)} rows, stamp {stamp}).")


if __name__ == "__main__":
    main()
