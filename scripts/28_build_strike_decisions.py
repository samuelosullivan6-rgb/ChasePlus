"""
Step 28: the value of swinging at strikes, carried beside xChase+.

xChase+ looks only at pitches outside the zone, so a hitter who seldom
swings at anything looks good on it. This step prices the other half of
the decision, the strikes a hitter let go, in the same runs, and marks
the hitters who give a lot back there. It never changes xChase+, which
stays the headline.

THE NUMBER

    strike_choices = (swung - league swing rate)
                     x (league swing value - league take value)

on every pitch in the zone, added up per hitter-season and put per 600
plate appearances. Positive is good. The league is every hitter's
strikes in the same season, count, zone cell and pitch group. It is swing
DECISIONS only: what the hitter's own swings produced is not in it. How a
strike is priced, the cells, what happens where taking is worth more
(3-0), and the known bias of the swing values are in the docstring of
scripts/strike_decisions.py.

It adds to the leaderboard's choices_per_600_pa, the same split on
pitches outside the zone (chase_choices_per_600_pa here):

    all_choices_per_600_pa = chase_choices + strike_choices

CHECKED BEFORE ANYTHING IS WRITTEN (any failure stops the step)
  - the pricing rules, run on step 04's chases, give step 04's
    value_if_swung on every one of them;
  - plate appearances match the leaderboard for every qualified
    hitter-season, and every one of them is here;
  - choices add to zero over the league in every season;
  - the same-season correlations of xChase+ with xwOBA match step 09's
    committed ones.

SHRINKAGE
  DerSimonian-Laird per season toward the inverse-variance-weighted mean,
  as step 04. The standard error treats pitches as independent, as step
  04 does. Two parts it leaves out are measured in the report: pitches
  inside a game, and the league's own prices being estimates.

IS IT USEFUL
  Per season and averaged over seasons, with 95% intervals that resample
  whole hitters (every season of a drawn hitter comes along): does it
  repeat, how it goes with zone swing rate, chase rate and xChase+, and
  how it goes with xwOBA the same season and the next, alone and added to
  xChase+ run for run. Same-season xwOBA leaves out the plate appearances
  that ended on a chase put in play, as step 09 does; the version with
  all of them is in the summary too. Nothing is fit to xwOBA to make the
  sum. One more asks whether the runs come back: xwOBA points per run of
  strike choices, across hitters and when a hitter changes from one season
  to the next, against the points a run is worth (step 03's run values). The tests describe 2021-2026; they were not written down before
  those seasons were seen.

takes_too_many_strikes
  The caution for the cards: strike_choices_shrunk at or below -3 runs
  per 600 PA, at least 1.5 posterior SDs below zero, and a zone swing rate
  below the league's on the same pitches. A take plan for such a hitter
  should say "keep swinging at strikes" and mean it. The thresholds were
  picked on 2021-2026.

Inputs:  data/cleaned/baseline_chase_pitches.parquet
         data/cleaned/plate_appearance_run_values.parquet
         data/cleaned/xchase_costs_by_pitch.parquet
         results/run_values/run_value_by_count.csv, run_value_by_event.csv
         results/xchase/chase_cost_leaderboard_by_season.csv
         results/xchase/chase_plus_league_scale.csv (step 04's fingerprint)
         results/xchase/offense_same_season.csv
         results/xchase/coaching/leak_predictions_<latest season>.csv
             (only to count the flagged hitters whose card has a leak;
             left out of the report when that season has no such file)
Outputs: results/xchase/strike_decisions/strike_decisions_by_season.csv
             one row per qualified hitter-season. Swing rates are in
             percent, like chase_rate
         results/xchase/strike_decisions/strike_decisions_summary.csv
             every number in the report: section, measure, season (or
             "mean"), value, the 95% interval, how many rows
         results/xchase/strike_decisions/strike_decisions.md
             written only if every sentence in it still holds

Needs step 04 with --expected-contact and step 09. About a minute.
"""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leak_rules as lr  # noqa: E402
import strike_decisions as sd  # noqa: E402
from survivorship import bootstrap_by_hitter  # noqa: E402

# --------------------------------------------------
# SETTINGS AND FILES
# --------------------------------------------------

DRAWS = 2000
SEED = 28
OTHER_CELL_SIZES = (25, 100, 200)

# The bias check: every swing at a strike worth this much less than the
# league's average says, in runs.
SWING_VALUE_CUT = 0.02

# The first season on MLB's ABS box.
ABS_SEASON = 2026

PROJECT_DIR = Path(__file__).resolve().parents[1]
CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"
RUN_VALUES = PROJECT_DIR / "results" / "run_values"
XCHASE_DIR = PROJECT_DIR / "results" / "xchase"
OUTPUT_DIR = XCHASE_DIR / "strike_decisions"

PITCH_FILE = CLEAN_DIR / "baseline_chase_pitches.parquet"
PA_VALUE_FILE = CLEAN_DIR / "plate_appearance_run_values.parquet"
CHASE_COST_FILE = CLEAN_DIR / "xchase_costs_by_pitch.parquet"
LEADERBOARD = XCHASE_DIR / "chase_cost_leaderboard_by_season.csv"
SCALE_FILE = XCHASE_DIR / "chase_plus_league_scale.csv"
OFFENSE_FILE = XCHASE_DIR / "offense_same_season.csv"

for needed in (PITCH_FILE, PA_VALUE_FILE, CHASE_COST_FILE, LEADERBOARD, SCALE_FILE, OFFENSE_FILE,
               RUN_VALUES / "run_value_by_count.csv", RUN_VALUES / "run_value_by_event.csv"):
    if not needed.exists():
        raise SystemExit(f"{needed.relative_to(PROJECT_DIR)} is missing. Run step 04 with "
                         "--expected-contact, then step 09.")

HITTER = ["batter", "game_year"]
summary = []


def record(section, measure, season, value, low=np.nan, high=np.nan, n=np.nan):
    summary.append({"section": section, "measure": measure, "season": season, "value": value,
                    "low": low, "high": high, "n": n})


STALE = []


def says(holds, sentence):
    """A conclusion the report states in words. If the numbers of this run
    no longer support it, the report is not written."""

    if not bool(holds):
        STALE.append(sentence)
    return sentence


# --------------------------------------------------
# PITCHES
# --------------------------------------------------

print("Loading pitches...")

pitches = pd.read_parquet(PITCH_FILE, columns=lr.PA_KEY + [
    "pitch_number", "batter", "game_year", "stand", "zone", "balls", "strikes", "plate_x",
    "plate_z", "sz_top", "sz_bot", "description", "events", "pitch_type",
    "estimated_woba_using_speedangle", "woba_value", "woba_denom", "is_analyzable", "is_swing",
    "is_in_zone", "is_chase"])

pa_values = pd.read_parquet(PA_VALUE_FILE, columns=lr.PA_KEY + ["run_value"]).rename(
    columns={"run_value": "plate_appearance_value"})

counts = sd.CountValues(pd.read_csv(RUN_VALUES / "run_value_by_count.csv"),
                        pd.read_csv(RUN_VALUES / "run_value_by_event.csv"))

outcomes = sd.outcome_values(
    pitches.loc[pitches["description"] == "hit_into_play", lr.PA_KEY + ["game_year", "events"]]
    .merge(pa_values, on=lr.PA_KEY))

# Step 04's plate appearances: every one with an analyzable pitch,
# walk-off innings included.
analyzable = pitches[pitches["is_analyzable"] == 1]
plate_appearances = (
    analyzable[HITTER + lr.PA_KEY].drop_duplicates().groupby(HITTER).size()
    .rename("plate_appearances").reset_index())

# The pricing rules on step 04's own chases: they have to give its values.
chases = analyzable[analyzable["is_chase"] == 1].merge(
    pd.read_parquet(CHASE_COST_FILE, columns=lr.PA_KEY + ["pitch_number", "value_if_swung"])
    .rename(columns={"value_if_swung": "step_04"}),
    on=lr.PA_KEY + ["pitch_number"], how="inner").reset_index(drop=True)
rebuilt, chase_lines = sd.swing_values(chases, counts, outcomes)
if len(chases) < 100_000 or not np.allclose(rebuilt, chases["step_04"], rtol=0, atol=1e-9):
    raise SystemExit("The swing pricing here does not reproduce step 04's value_if_swung on its "
                     "chases. Rerun step 04 --expected-contact, or bring strike_decisions.py back "
                     "in line with it.")
print(f"Pricing rules reproduce step 04 on all {len(chases):,} chases.")
chases_checked = len(chases)
del chases, rebuilt

in_zone = analyzable[analyzable["is_in_zone"] == 1].merge(pa_values, on=lr.PA_KEY, how="left")
no_value = in_zone["plate_appearance_value"].isna()
print(f"{len(in_zone):,} strikes; {int(no_value.sum()):,} are in plate appearances with no run "
      "value (walk-off innings) and are dropped, as step 04 does.")
in_zone = in_zone[~no_value].drop(columns="plate_appearance_value").reset_index(drop=True)
del analyzable

needed_columns = ["stand", "zone", "balls", "strikes", "plate_x", "plate_z", "sz_top", "sz_bot",
                  "description", "pitch_type"]
if in_zone[needed_columns].isna().any().any():
    raise SystemExit("Some in-zone pitches are missing "
                     f"{in_zone[needed_columns].isna().sum().loc[lambda s: s > 0].to_dict()}.")

in_zone = in_zone.astype({"balls": int, "strikes": int, "batter": int, "game_year": int})
in_zone["zone_cell"] = sd.zone_cell(in_zone["zone"], in_zone["stand"])
in_zone["pitch_group"] = lr.pitch_group(in_zone["pitch_type"])
in_zone[list(sd.DEPTHS)] = sd.edge_depths(in_zone)
in_zone, strike_lines = sd.price_strikes(in_zone, counts, outcomes)

seasons = sorted(in_zone["game_year"].unique().tolist())
latest = seasons[-1]

# --------------------------------------------------
# THE NUMBER
# --------------------------------------------------

leaderboard = pd.read_csv(LEADERBOARD)
if sorted(leaderboard["game_year"].unique()) != seasons:
    raise SystemExit("The leaderboard and the pitch file hold different seasons. Rerun step 04.")


def build(cells, choices=None, frame=in_zone):
    """Every qualified hitter-season's number under one set of league cells."""

    if choices is None:
        choices, _ = sd.strike_choices(frame, cells)
    table = leaderboard[HITTER + ["player"]].merge(
        sd.hitter_table(frame, choices, cells, plate_appearances), on=HITTER, how="left",
        validate="one_to_one")
    table, priors = sd.shrink_by_season(table)
    table["takes_too_many_strikes"] = sd.takes_too_many_strikes(table)
    return table, priors


cells = sd.league_cells(in_zone)
choices, _ = sd.strike_choices(in_zone, cells)

season_totals = pd.Series(choices).groupby(in_zone["game_year"]).sum()
if season_totals.abs().max() > 1e-6:
    raise SystemExit(f"Choices do not add to zero over the league: {season_totals.to_dict()}")

table, priors = build(cells, choices)

if table["strikes_seen"].isna().any() or not np.array_equal(
        table["plate_appearances"], leaderboard["plate_appearances"]):
    raise SystemExit("Qualified hitter-seasons or their plate appearances do not match the "
                     "leaderboard. Rerun step 04 --expected-contact.")

table = table.merge(
    leaderboard[HITTER + ["xchase_plus", "choices_per_600_pa", "chase_rate", "runs_saved_shrunk",
                          "runs_saved_per_600_pa"]]
    .rename(columns={"choices_per_600_pa": "chase_choices_per_600_pa"}),
    on=HITTER, validate="one_to_one")
table["all_choices_per_600_pa"] = (
    table["chase_choices_per_600_pa"] + table["strike_choices_per_600_pa"])

gap = -cells["league_swing_cost"].to_numpy()          # swing value minus take value
taking_worth_more = gap < 0

# What the standard error leaves out.
table = table.merge(sd.price_noise(in_zone, cells, plate_appearances), on=HITTER, how="left")
by_game = (
    pd.DataFrame({"batter": in_zone["batter"], "game_year": in_zone["game_year"],
                  "game_pk": in_zone["game_pk"], "choices": choices})
    .groupby(HITTER + ["game_pk"])["choices"].agg(["sum", "size"]).reset_index())
by_game["mean"] = (by_game.groupby(HITTER)["sum"].transform("sum")
                   / by_game.groupby(HITTER)["size"].transform("sum"))
by_game["squared"] = (by_game["sum"] - by_game["size"] * by_game["mean"]) ** 2
game_se = by_game.groupby(HITTER)["squared"].agg(["sum", "size"]).reset_index()
game_se["game_total_se"] = np.sqrt(game_se["sum"] * game_se["size"] / (game_se["size"] - 1))
table = table.merge(game_se[HITTER + ["game_total_se"]], on=HITTER, how="left")
table["se_by_game"] = table["game_total_se"] / table["plate_appearances"] * 600

# --------------------------------------------------
# SENSITIVITY
# --------------------------------------------------

print("Sensitivity runs...")


def compare(measure, other):
    """One variant against the number as built."""

    both = table[HITTER + ["strike_choices_per_600_pa", "takes_too_many_strikes"]].merge(
        other[HITTER + ["strike_choices_per_600_pa", "takes_too_many_strikes"]], on=HITTER,
        suffixes=("", "_other"))
    r = np.mean([sd.correlation(one["strike_choices_per_600_pa"],
                                one["strike_choices_per_600_pa_other"])
                 for _, one in both.groupby("game_year")])
    move = both["strike_choices_per_600_pa_other"] - both["strike_choices_per_600_pa"]
    one = both["game_year"] == latest
    row = {"measure": measure, "r": r, "sd_of_move": move.std(), "largest_move": move.abs().max(),
           "flags": int(both["takes_too_many_strikes_other"].sum()),
           "flags_kept": int((both["takes_too_many_strikes_other"]
                              & both["takes_too_many_strikes"]).sum()),
           "flags_latest": int(both.loc[one, "takes_too_many_strikes_other"].sum())}
    for name in ("r", "sd_of_move", "largest_move", "flags", "flags_kept", "flags_latest"):
        record("sensitivity", f"{measure}: {name}", "all", row[name], n=len(both))
    return row


sensitivity = []
for size in OTHER_CELL_SIZES:
    sensitivity.append(compare(f"cells need {size} swings and takes",
                               build(sd.league_cells(in_zone, minimum=size))[0]))
sensitivity.append(compare("no pitch group", build(
    sd.league_cells(in_zone, levels=sd.CELL_LEVELS[1:]))[0]))
near_edge = in_zone.assign(near_edge=in_zone[list(sd.DEPTHS)].min(axis=1) < 0.2)
sensitivity.append(compare("cells also split at 0.2 ft from the edge", build(
    sd.league_cells(near_edge, levels=(sd.FINE_CELL + ("near_edge",),) + sd.CELL_LEVELS),
    frame=near_edge)[0]))
del near_edge
sensitivity.append(compare("hitter left out of the league", build(
    sd.league_cells(in_zone, leave_hitter_out=True))[0]))
sensitivity.append(compare("cells where taking is worth more count zero", build(
    cells, np.where(taking_worth_more, 0.0, choices))[0]))
cut_table, _ = build(cells.assign(league_swing_cost=cells["league_swing_cost"] + SWING_VALUE_CUT))
sensitivity.append(compare(f"every swing worth {SWING_VALUE_CUT:.2f} runs less", cut_table))
by_name = {row["measure"]: row for row in sensitivity}

# --------------------------------------------------
# OFFENSE (step 09's xwOBA)
# --------------------------------------------------

ends = pitches[pitches["woba_denom"] > 0].copy()
in_play = ends["description"] == "hit_into_play"
ends["value"] = np.where(in_play & ends["estimated_woba_using_speedangle"].notna(),
                         ends["estimated_woba_using_speedangle"], ends["woba_value"]).astype(float)
chased_in_play = in_play & (ends["is_chase"] == 1)


def xwoba_of(rows, name):
    totals = rows.groupby(HITTER)[["value", "woba_denom"]].sum()
    return (totals["value"] / totals["woba_denom"]).rename(name).reset_index()


tested = (
    table.merge(xwoba_of(ends, "xwoba"), on=HITTER, how="left")
    .merge(xwoba_of(ends[~chased_in_play], "xwoba_same"), on=HITTER, how="left"))
if tested[["xwoba", "xwoba_same"]].isna().any().any():
    raise SystemExit("A qualified hitter-season has no xwOBA.")
del pitches, ends

committed = pd.read_csv(OFFENSE_FILE).set_index("game_year")["xchase_plus_vs_xwoba"]
for season, one in tested.groupby("game_year"):
    mine = sd.correlation(one["xchase_plus"], one["xwoba_same"])
    if abs(mine - committed[season]) > 1e-6:
        raise SystemExit(f"{season}: xChase+ against xwOBA is {mine:.6f} here and "
                         f"{committed[season]:.6f} in offense_same_season.csv. Rerun step 09.")

tested["strike"] = tested["strike_choices_shrunk"]
tested["both"] = tested["runs_saved_shrunk"] + tested["strike"]
tested["both_cut"] = tested["runs_saved_shrunk"] + tested[HITTER].merge(
    cut_table[HITTER + ["strike_choices_shrunk"]], on=HITTER, how="left",
    validate="one_to_one")["strike_choices_shrunk"].to_numpy()

next_season = tested[HITTER + ["xwoba", "strike_choices_per_600_pa", "zone_swing_rate",
                               "runs_saved_per_600_pa", "takes_too_many_strikes"]].copy()
next_season["game_year"] -= 1
pairs = tested.merge(next_season, on=HITTER, suffixes=("", "_next"))

# --------------------------------------------------
# THE TESTS, WITH HITTERS RESAMPLED
# --------------------------------------------------


def slope(y, x, controls):
    """The coefficient of x with the controls held."""

    X = np.column_stack([np.ones(len(y)), x] + list(controls))
    return np.linalg.lstsq(X, y, rcond=None)[0][1]


def standardized(y, x, controls):
    """The coefficient of x with the controls held, everything in SDs."""

    y, x = ((np.asarray(v, float) - np.mean(v)) / np.std(v) for v in (y, x))
    return slope(y, x, controls)


SAME = {
    "r with zone swing rate": lambda d: sd.correlation(d["strike"], d["zone_swing_rate"]),
    "r with chase rate": lambda d: sd.correlation(d["strike"], d["chase_rate"]),
    "r with xChase+": lambda d: sd.correlation(d["strike"], d["xchase_plus"]),
    "xwOBA same season: r of strike choices": lambda d: sd.correlation(d["strike"], d["xwoba_same"]),
    "xwOBA same season: r of xChase+": lambda d: sd.correlation(d["xchase_plus"], d["xwoba_same"]),
    "xwOBA same season: r of the two added": lambda d: sd.correlation(d["both"], d["xwoba_same"]),
    "xwOBA same season: gain from adding": lambda d: (
        sd.correlation(d["both"], d["xwoba_same"])
        - sd.correlation(d["xchase_plus"], d["xwoba_same"])),
    "xwOBA same season: strike choices holding xChase+, SD per SD": lambda d: standardized(
        d["xwoba_same"], d["strike"], [d["xchase_plus"]]),
    "payback across hitters: xwOBA points per run, holding xChase+": lambda d: 1000 * slope(
        d["xwoba"], d["strike"], [d["runs_saved_shrunk"]]),
    "xwOBA same season, every PA: gain from adding": lambda d: (
        sd.correlation(d["both"], d["xwoba"]) - sd.correlation(d["xchase_plus"], d["xwoba"])),
    f"xwOBA same season: gain from adding, every swing worth {SWING_VALUE_CUT:.2f} less": lambda d: (
        sd.correlation(d["both_cut"], d["xwoba_same"])
        - sd.correlation(d["xchase_plus"], d["xwoba_same"])),
    "xwOBA same season: r of zone swing rate": lambda d: sd.correlation(
        d["zone_swing_rate"], d["xwoba_same"]),
    "xwOBA same season: strike choices holding xChase+ and zone swing rate, SD per SD":
        lambda d: standardized(d["xwoba_same"], d["strike"],
                               [d["xchase_plus"], d["zone_swing_rate"]]),
    "xwOBA same season: zone swing rate holding xChase+ and strike choices, SD per SD":
        lambda d: standardized(d["xwoba_same"], d["zone_swing_rate"],
                               [d["xchase_plus"], d["strike"]]),
}
NEXT = {
    "repeats: strike choices": lambda d: sd.correlation(
        d["strike_choices_per_600_pa"], d["strike_choices_per_600_pa_next"]),
    "repeats: zone swing rate": lambda d: sd.correlation(
        d["zone_swing_rate"], d["zone_swing_rate_next"]),
    "xwOBA next season: r of strike choices": lambda d: sd.correlation(d["strike"], d["xwoba_next"]),
    "xwOBA next season: r of xChase+": lambda d: sd.correlation(d["xchase_plus"], d["xwoba_next"]),
    "xwOBA next season: r of the two added": lambda d: sd.correlation(d["both"], d["xwoba_next"]),
    "xwOBA next season: gain from adding": lambda d: (
        sd.correlation(d["both"], d["xwoba_next"])
        - sd.correlation(d["xchase_plus"], d["xwoba_next"])),
    "xwOBA next season: strike choices holding xChase+ and this season's xwOBA, SD per SD":
        lambda d: standardized(d["xwoba_next"], d["strike"], [d["xchase_plus"], d["xwoba"]]),
    "payback of a change: next-season xwOBA points per run changed": lambda d: 1000 * slope(
        d["xwoba_next"], d["strike_choices_per_600_pa_next"],
        [d["strike_choices_per_600_pa"], d["runs_saved_per_600_pa"],
         d["runs_saved_per_600_pa_next"], d["xwoba"]]),
}
columns = sorted(set(HITTER) | {
    "strike", "both", "both_cut", "zone_swing_rate", "chase_rate", "xchase_plus", "xwoba", "xwoba_same",
    "strike_choices_per_600_pa", "runs_saved_shrunk", "runs_saved_per_600_pa"})
next_columns = columns + ["strike_choices_per_600_pa_next", "zone_swing_rate_next", "xwoba_next",
                          "runs_saved_per_600_pa_next"]


def every_test(frames):
    """One row per test, one column per season (blank where a season has
    no next season), flattened."""

    out = np.full((len(SAME) + len(NEXT), len(seasons)), np.nan)
    for name, tests, first in (("season", SAME, 0), ("pairs", NEXT, len(SAME))):
        frame = frames[name]
        for column, season in enumerate(seasons):
            rows = frame["game_year"] == season
            if not rows.any():
                continue
            one = {key: values[rows] for key, values in frame.items()}
            for row, test in enumerate(tests.values()):
                out[first + row, column] = test(one)
    return out.ravel()


print(f"Resampling hitters {DRAWS:,} times...")
frames = {"season": tested[columns], "pairs": pairs[next_columns]}
shape = (len(SAME) + len(NEXT), len(seasons))
point = every_test({k: {c: f[c].to_numpy() for c in f} for k, f in frames.items()}).reshape(shape)
draws = bootstrap_by_hitter(frames, every_test, draws=DRAWS, seed=SEED).reshape((DRAWS,) + shape)

results = {}
for row, name in enumerate(list(SAME) + list(NEXT)):
    has = np.isfinite(point[row])
    frame = tested if name in SAME else pairs
    results[name] = {"mean": (point[row, has].mean(), *sd.interval(draws[:, row, has].mean(axis=1)))}
    record("tests", name, "mean", *results[name]["mean"], n=len(frame))
    for column in np.flatnonzero(has):
        season = seasons[column]
        results[name][season] = (point[row, column], *sd.interval(draws[:, row, column]))
        record("tests", name, season, *results[name][season],
               n=int((frame["game_year"] == season).sum()))

gain_row = list(SAME).index("xwOBA same season: gain from adding")
latest_minus_rest = draws[:, gain_row, -1] - draws[:, gain_row, :-1].mean(axis=1)
latest_gap = (point[gain_row, -1] - point[gain_row, :-1].mean(), *sd.interval(latest_minus_rest))
record("tests", "xwOBA same season: gain from adding, latest season minus the mean of the others",
       latest, *latest_gap)
# The latest season was looked at because it was the odd one out, so the
# interval above flatters it. This asks how odd some season would be.
as_odd = sd.share_as_far_out(point[gain_row], draws[:, gain_row], len(seasons) - 1)
record("tests", "xwOBA same season: gain from adding, share of resamples with some season as far "
       "from the others if all seasons were alike", latest, as_odd)

# --------------------------------------------------
# THE FLAG
# --------------------------------------------------


def flag_gaps(frames):
    """Flagged minus the rest, averaged over seasons: xwOBA, xChase+; and
    the flagged hitters' next season."""

    season, following = frames["season"], frames["pairs"]
    out = []
    for value in ("xwoba", "xchase_plus"):
        gaps = []
        for year in seasons:
            rows = season["game_year"] == year
            flag = season["flag"][rows]
            if flag.any():
                gaps.append(season[value][rows][flag].mean() - season[value][rows][~flag].mean())
        out.append(np.mean(gaps))
    flag = following["flag"]
    out.append(following["strike_choices_per_600_pa"][flag].mean())
    out.append(following["strike_choices_per_600_pa_next"][flag].mean())
    out.append(following["flag_next"][flag].mean())
    out.append(following["flag_next"][~flag].mean())
    return np.array(out)


flag_frames = {
    "season": tested[HITTER + ["xwoba", "xchase_plus"]].assign(flag=tested["takes_too_many_strikes"]),
    "pairs": pairs[HITTER + ["strike_choices_per_600_pa", "strike_choices_per_600_pa_next"]].assign(
        flag=pairs["takes_too_many_strikes"], flag_next=pairs["takes_too_many_strikes_next"])}
flag_point = flag_gaps({k: {c: f[c].to_numpy() for c in f} for k, f in flag_frames.items()})
flag_draws = bootstrap_by_hitter(flag_frames, flag_gaps, draws=DRAWS, seed=SEED)
FLAG_NAMES = ("xwOBA, flagged minus the rest", "xChase+, flagged minus the rest",
              "strike choices of the flagged, that season",
              "strike choices of the flagged, next season",
              "share of the flagged who are flagged again",
              "share of the others who are flagged next season")
flags = {}
for position, name in enumerate(FLAG_NAMES):
    flags[name] = (flag_point[position], *sd.interval(flag_draws[:, position]))
    record("flag", name, "mean", *flags[name],
           n=int((tested if position < 2 else pairs)["takes_too_many_strikes"].sum()))

per_season = tested.groupby("game_year").agg(
    hitters=("batter", "size"), flagged=("takes_too_many_strikes", "sum"),
    spread=("strike_choices_per_600_pa", "std"), se=("strike_choices_se", "median"),
    posterior_sd=("strike_choices_posterior_sd", "median"))
per_season = per_season.join(priors.set_index("game_year"))
for season, row in per_season.iterrows():
    for name in ("spread", "se", "posterior_sd", "tau", "target", "median_shrinkage", "flagged"):
        record("by season", name, season, row[name], n=row["hitters"])

# What one run per 600 PA is worth in xwOBA points.
points_per_run = float(
    (1000 * lr.woba_scale(pd.read_csv(RUN_VALUES / "run_value_by_event.csv")) / 600)
    .loc[seasons].mean())
record("tests", "xwOBA points in one run per 600 PA", "mean", points_per_run)

leak_file = XCHASE_DIR / "coaching" / f"leak_predictions_{latest}.csv"
flagged_latest = tested[(tested["game_year"] == latest) & tested["takes_too_many_strikes"]]
flagged_with_leaks = None
if leak_file.exists():
    leaks = pd.read_csv(leak_file)
    leaks = leaks[leaks["row"] == "hitter"].set_index("batter")["leaks"]
    if not tested.loc[tested["game_year"] == latest, "batter"].isin(leaks.index).all():
        raise SystemExit(f"{leak_file.name} does not cover every {latest} hitter.")
    with_leaks = set(leaks.index[leaks > 0])
    flagged_with_leaks = flagged_latest[flagged_latest["batter"].isin(with_leaks)]
    record("flag", "hitters with a card leak", latest, len(with_leaks))
    record("flag", "flagged hitters with a card leak", latest, len(flagged_with_leaks))

for measure, value in (
        ("strikes priced", len(in_zone)),
        ("chases on which the pricing reproduces step 04", chases_checked),
        ("swing value minus take value, mean over strikes", gap.mean()),
        ("share of strikes where taking is worth more", taking_worth_more.mean()),
        ("share of strikes in a cell split by pitch group", (cells["cell_level"] == 0).mean()),
        ("price noise, median hitter-season", table["price_noise"].median()),
        ("standard error clustered by game over the plain one, median",
         (table["se_by_game"] / table["strike_choices_se"]).median())):
    record("build", measure, "all", value)
for season in seasons:
    record("build", "xwOBA line on strikes: slope", season, strike_lines[season][1])
    record("build", "xwOBA line on chases (step 04): slope", season, chase_lines[season][1])

# --------------------------------------------------
# WRITE THE TABLES
# --------------------------------------------------

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
SAVED = ["batter", "player", "game_year", "plate_appearances", "strikes_seen", "zone_swing_rate",
         "league_zone_swing_rate_same_pitches", "strike_choices_per_600_pa", "strike_choices_se",
         "strike_choices_shrunk", "strike_choices_posterior_sd", "xchase_plus",
         "chase_choices_per_600_pa", "all_choices_per_600_pa", "takes_too_many_strikes"]
saved = table[SAVED].sort_values(["game_year", "strike_choices_shrunk", "batter"],
                                 ascending=[True, False, True])

# --------------------------------------------------
# THE REPORT
# --------------------------------------------------


def ci(numbers, digits=2, scale=1.0):
    value, low, high = (scale * v for v in numbers)
    return f"{value:+.{digits}f} ({low:+.{digits}f} to {high:+.{digits}f})"


def test(name, season="mean"):
    return results[name][season]


gain = "xwOBA same season: gain from adding"
gain_next = "xwOBA next season: gain from adding"
alone = "xwOBA same season: r of strike choices"
holding = "xwOBA same season: strike choices holding xChase+, SD per SD"
beyond = "xwOBA next season: strike choices holding xChase+ and this season's xwOBA, SD per SD"
priced_beyond = "xwOBA same season: strike choices holding xChase+ and zone swing rate, SD per SD"
rate_beyond = "xwOBA same season: zone swing rate holding xChase+ and strike choices, SD per SD"
payback = "payback across hitters: xwOBA points per run, holding xChase+"
change = "payback of a change: next-season xwOBA points per run changed"
others = [s for s in seasons if s != latest]
by_count = pd.DataFrame({"balls": in_zone["balls"], "strikes": in_zone["strikes"], "gap": gap,
                         "rate": cells["league_swing_rate"], "more": taking_worth_more})
two_strike_gap = by_count.loc[by_count["strikes"] == 2, "gap"].mean()
early_gap = by_count.loc[by_count["strikes"] < 2, "gap"].mean()
three_oh = by_count[(by_count["balls"] == 3) & (by_count["strikes"] == 0)]
count_table = by_count.groupby(["balls", "strikes"]).mean()
cut = by_name[f"every swing worth {SWING_VALUE_CUT:.2f} runs less"]
edge = by_name["cells also split at 0.2 ft from the edge"]
left_out = by_name["hitter left out of the league"]
no_group = by_name["no pitch group"]
no_negative = by_name["cells where taking is worth more count zero"]
sizes = [by_name[f"cells need {size} swings and takes"] for size in OTHER_CELL_SIZES]
all_flags = int(tested["takes_too_many_strikes"].sum())
fingerprint = "+".join(sorted(set(
    pd.read_csv(SCALE_FILE, dtype={"run_fingerprint": str})["run_fingerprint"])))

text = []
add = text.append
add("# Strikes: what a hitter's swings and takes in the zone are worth")
add("")
add(f"From `scripts/28_build_strike_decisions.py`, seasons {seasons[0]}-{latest}, step 04 run "
    f"`{fingerprint}`. xChase+ looks only at pitches outside the zone, so a hitter who rarely "
    "swings at anything looks good on it. This prices the other half: every strike, the league's "
    "swing value against its take value, times how much more or less often the hitter swung than "
    "the league did at the same kind of pitch. Runs per 600 plate appearances, plus is better, "
    "decisions only. Brackets are 95% intervals from resampling whole hitters.")
add("")
add("## The finding")
add("")
add(says(test("r with xChase+")[2] < 0 and test("repeats: strike choices")[1] > 0.6,
         f"Strike choices are a repeatable habit and mostly a different one from xChase+'s. "
         f"They repeat from one season to the next at r = {ci(test('repeats: strike choices'))}, and "
         f"go against xChase+ at {ci(test('r with xChase+'))}: the hitters best at leaving balls "
         "alone also tend to let more strikes go."))
add(f"Hitters differ by an SD of {per_season['spread'].mean():.1f} runs per 600 PA, about "
    f"{per_season['spread'].mean() / tested.groupby('game_year')['runs_saved_per_600_pa'].std().mean():.0%} "
    "of the spread in xChase+'s runs.")
add("")
add(says(test(alone)[1] < 0 < test(alone)[2],
         f"On their own they do not go with offense: r = {ci(test(alone))} with the same season's "
         "xwOBA. They count only beside xChase+, because the hitters who take more strikes also "
         "chase less, and each hides part of the other."))
add(says(test(gain)[1] > 0,
         f"Adding them to xChase+'s runs raises the same-season correlation with xwOBA from "
         f"{test('xwOBA same season: r of xChase+')[0]:.3f} to "
         f"{test('xwOBA same season: r of the two added')[0]:.3f}, a gain of {ci(test(gain), 3)}."))
add(says(test(gain_next)[1] < 0 < test(gain_next)[2],
         f"For next season's xwOBA the gain is {ci(test(gain_next), 3)}, which could be nothing."))
add(says(test(gain, latest)[0] < 0 and all(test(gain, s)[0] > 0 for s in others),
         f"And in {latest} it goes the other way: adding strike choices lowers the same-season "
         f"correlation, a change of {ci(test(gain, latest), 3)}, after raising it in every season "
         f"from {others[0]} to {others[-1]}."))
add("")
add("**Verdict: carried beside xChase+, not the headline.** It answers a question xChase+ cannot "
    "(is the good chase number bought with taken strikes?) and it repeats. But its gain on offense "
    "is not there every season, the next-season gain is not established, and its swing values "
    "carry a bias that cannot be measured here (below).")
add("")
add("## By season")
add("")
add("| Season | Hitters | SD | Median SE | r with xChase+ | r with xwOBA, alone | r with xwOBA, "
    "xChase+ | Gain from adding | Flagged |")
add("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for season in seasons + ["mean"]:
    if season == "mean":
        head = (f"| Mean | {len(tested):,} | {per_season['spread'].mean():.1f} | "
                f"{per_season['se'].mean():.1f}")
        count = str(all_flags)
    else:
        row = per_season.loc[season]
        head = f"| {season} | {int(row['hitters'])} | {row['spread']:.1f} | {row['se']:.1f}"
        count = str(int(row["flagged"]))
    add(f"{head} | {ci(test('r with xChase+', season))} | {ci(test(alone, season))} | "
        f"{ci(test('xwOBA same season: r of xChase+', season))} | {ci(test(gain, season), 3)} | "
        f"{count} |")
add("")
add("SD and SE are runs per 600 PA, unshrunk. Correlations use the shrunk numbers. Same-season "
    "xwOBA leaves out plate appearances that ended on a chase put in play, as step 09 does. In the "
    "last row, hitter-seasons and flags are totals.")
add("")
add("| First season | Pairs | Repeats | r with next xwOBA, alone | r with next xwOBA, xChase+ | "
    "Gain from adding |")
add("|---|---:|---:|---:|---:|---:|")
for season in others + ["mean"]:
    number = len(pairs) if season == "mean" else int((pairs["game_year"] == season).sum())
    add(f"| {'Mean' if season == 'mean' else season} | {number:,} | "
        f"{ci(test('repeats: strike choices', season))} | "
        f"{ci(test('xwOBA next season: r of strike choices', season))} | "
        f"{ci(test('xwOBA next season: r of xChase+', season))} | {ci(test(gain_next, season), 3)} |")
add("")
add("Pairs are hitters qualified in both seasons, so these are survivors like every year-to-year "
    "test in the README (step 24).")
add("")
add(f"### The {latest} reversal")
add("")
add(says(test(gain, latest)[1] < 0 < test(gain, latest)[2] and latest_gap[2] < 0
         and 0.03 < as_odd < 0.25,
         f"The {latest} loss on its own is within noise ({ci(test(gain, latest), 3)}). Set against "
         f"the other seasons' mean it is {ci(latest_gap, 3)}, but {latest} was singled out for being "
         f"the lowest of {len(seasons)} seasons, which that interval does not allow for. If the true "
         f"gain were the same every season, some season would still land as far from the others in "
         f"{as_odd:.0%} of resamples. So this is a warning sign, not proof that {latest} is "
         "different."))
add(says(test(alone, latest)[2] < 0 and all(test(alone, s)[0] > 0 for s in others)
         and test(holding, latest)[1] < 0 < test(holding, latest)[2],
         f"Strike choices alone went against xwOBA that season, at {ci(test(alone, latest))}, the "
         "only season below zero; with xChase+ held fixed they went with nothing "
         f"({ci(test(holding, latest))} SD per SD)."))
add(says(latest == ABS_SEASON,
         f"{latest} is also the first season on the ABS box, which is shorter, so which pitches "
         "count as strikes changed too. One season cannot say whether that is the reason, and the "
         "comparison was made after seeing the drop. The next season is the test."))
add("")
add("## What it goes with")
add("")
add(f"- Zone swing rate: r = {ci(test('r with zone swing rate'))}. "
    + says(test("r with zone swing rate")[1] > 0.7,
           "Most of the number is how often a hitter swings at strikes; the pricing adds which ones."))
add(f"- Zone swing rate alone goes with same-season xwOBA at "
    f"{ci(test('xwOBA same season: r of zone swing rate'))}, strike choices at {ci(test(alone))}.")
add("- " + says(
    test(priced_beyond)[1] < 0 < test(priced_beyond)[2] and test(rate_beyond)[1] > 0,
    "The pricing is not what ties the number to offense. With xChase+ and zone swing rate both held "
    f"fixed, one SD of strike choices goes with {ci(test(priced_beyond))} SD of same-season xwOBA; "
    f"with xChase+ and strike choices held fixed, zone swing rate goes with {ci(test(rate_beyond))}. "
    "What the pricing gives is runs that add to xChase+'s, not a better link with xwOBA than the "
    "plain rate."))
add(f"- Chase rate: r = {ci(test('r with chase rate'))}. Free swingers swing at strikes too.")
add(f"- Holding xChase+ fixed, one SD of strike choices goes with {ci(test(holding))} SD of "
    "same-season xwOBA.")
add("- " + says(test(beyond)[1] < 0 < test(beyond)[2],
                f"Holding xChase+ and this season's xwOBA fixed, it goes with {ci(test(beyond))} SD "
                "of next season's xwOBA. Once a hitter's current offense is known it adds nothing "
                "that can be told from zero, which is also what step 09 finds for xChase+."))
add(f"- With every plate appearance in the xwOBA, chased balls in play included, the mean gain is "
    f"{ci(test('xwOBA same season, every PA: gain from adding'), 3)} and {latest}'s "
    f"{ci(test('xwOBA same season, every PA: gain from adding', latest), 3)}.")
add("")
add("### Do the runs come back?")
add("")
add(f"One run per 600 PA is worth {points_per_run:.1f} points of xwOBA. Across hitters, with "
    f"xChase+'s runs held fixed, a run of strike choices goes with {ci(test(payback), 1)} points. "
    "When a hitter's strike choices change from one season to the next, with both seasons' "
    "xChase+ runs and the first season's xwOBA and strike choices held fixed, each run gained comes "
    f"with {ci(test(change), 1)}.")
add(says(test(payback)[1] > 0 and test(change)[1] > 0
         and test(payback)[1] < points_per_run < test(payback)[2]
         and test(change)[1] < points_per_run < test(change)[2],
         "Both are clear of zero, and neither can be told apart from the full "
         f"{points_per_run:.1f}."))
add(says(test(payback, latest)[1] < 0 < test(payback, latest)[2] < points_per_run
         and test(change, others[-1])[1] < 0 < test(change, others[-1])[2] < points_per_run,
         f"In {latest} alone the first is {ci(test(payback, latest), 1)}, and the second from "
         f"{others[-1]} to {latest} is {ci(test(change, others[-1]), 1)}. Neither "
         f"can be told from zero, and both intervals stop short of {points_per_run:.1f}."))
add("")
add("These are associations. Swinging at strikes and hitting the ball hard can both come from the "
    "same hitter without one causing the other.")
add("")
add("## Hitters who take too many strikes")
add("")
add(f"`takes_too_many_strikes` is true when the shrunk number is {sd.TOO_MANY_TAKES_RUNS:.0f} runs "
    f"or worse, at least {sd.TOO_MANY_TAKES_POSTERIOR_SDS} posterior SDs below zero, and the hitter "
    "swung at fewer strikes than the league did at the same pitches. The thresholds were picked on "
    f"{seasons[0]}-{latest}, so those seasons describe the rule and do not test it. It marks "
    f"{all_flags} of {len(tested):,} hitter-seasons ({all_flags / len(tested):.0%}).")
add(says(((tested["strike_choices_shrunk"] <= sd.TOO_MANY_TAKES_RUNS)
          & (tested["strike_choices_shrunk"] > -sd.TOO_MANY_TAKES_POSTERIOR_SDS
             * tested["strike_choices_posterior_sd"])).sum() == 0,
         "The posterior SD condition decided nothing in these seasons: every hitter at "
         f"{sd.TOO_MANY_TAKES_RUNS:.0f} or lower clears it. It is there for smaller samples, such as "
         "an unfinished season."))
if flagged_with_leaks is not None:
    add(f"In {latest} it marks {len(flagged_latest)} of {int(per_season.loc[latest, 'hitters'])} "
        f"hitters. {len(flagged_with_leaks)} of them have at least one leak on their card (of "
        f"{len(with_leaks)} hitters who do), so a card can tell a "
        "hitter to take more pitches who already takes too many strikes. Step 17 puts a caution under "
        "the plan when it does.")
add(f"The flag depends on the league's swing values being right: with every swing worth "
    f"{SWING_VALUE_CUT:.2f} runs less it marks {cut['flags']} (see Known bias).")
add("")
add(says(flags["xChase+, flagged minus the rest"][1] > 0,
         "The flagged hitters are mostly good on xChase+: "
         f"{ci(flags['xChase+, flagged minus the rest'], 1)} points against the rest of their season."))
add(says(flags["strike choices of the flagged, next season"][2] < -1,
         f"The habit carries over: {flags[FLAG_NAMES[2]][0]:+.1f} runs in the flagged season and "
         f"{ci(flags[FLAG_NAMES[3]], 1)} in the next, both unshrunk, and "
         f"{flags[FLAG_NAMES[4]][0]:.0%} are flagged again against {flags[FLAG_NAMES[5]][0]:.0%} of "
         "the others."))
low, high = (1000 * v for v in flags["xwOBA, flagged minus the rest"][1:])
flag_gap = (f"Their xwOBA is {1000 * flags['xwOBA, flagged minus the rest'][0]:+.0f} points "
            f"({low:+.0f} to {high:+.0f}) against the rest.")
add(says(low < 0 < high, flag_gap + " So the flag does not pick out poor hitters. It is a caution "
         "about what to tell them, not a grade."))
add("")
add(f"| {latest} hitter | xChase+ | Strikes swung at | League, same pitches | Strike choices "
    "(shrunk) ± 1 SD | Card leak |")
add("|---|---:|---:|---:|---:|---|")
for row in flagged_latest.sort_values("strike_choices_shrunk").itertuples():
    has_leak = "" if flagged_with_leaks is None else ("yes" if row.batter in with_leaks else "no")
    add(f"| {row.player} | {row.xchase_plus:.0f} | {row.zone_swing_rate:.1f}% | "
        f"{row.league_zone_swing_rate_same_pitches:.1f}% | {row.strike_choices_shrunk:+.1f} ± "
        f"{row.strike_choices_posterior_sd:.1f} | {has_leak} |")
add("")
add("## What a strike is worth, by count")
add("")
add("| Count | League swing rate | Swing minus take, runs | Share where taking is worth more |")
add("|---|---:|---:|---:|")
for (balls, strikes), row in count_table.iterrows():
    add(f"| {balls}-{strikes} | {row['rate']:.0%} | {row['gap']:+.3f} | {row['more']:.0%} |")
add("")
add(says(two_strike_gap > 3 * early_gap,
         f"A strike let go with two strikes gives up {two_strike_gap:.2f} runs on average, against "
         f"{early_gap:.3f} before that."))
add(says(three_oh["gap"].mean() < 0 and three_oh["more"].mean() > 0.4,
         f"On 3-0 taking is worth a little more on average ({three_oh['gap'].mean():+.3f})."))
add("Cells where taking is worth more keep their sign: a take there earns runs and a swing gives "
    "them back, because the number asks what the decision was worth.")
add("")
add("## Known bias")
add("")
add("The league's swing values come from strikes hitters chose to swing at. The ones they let go "
    "were probably worse to hit, so a swing at them would probably have been worth less than the "
    "average says. That overstates what taking strikes costs, by an amount this data cannot give, "
    "because nobody swung at those pitches.")
add(says(cut["flags"] < all_flags and cut["r"] > 0.95,
         f"As a gauge, if every swing at a strike were worth {SWING_VALUE_CUT:.2f} runs less than "
         f"the league average says (the average gap is {gap.mean():.3f}), the order of the hitters "
         f"would mostly hold (r = {cut['r']:.3f}, largest move {cut['largest_move']:.1f} runs) but the flags would fall from {all_flags} to "
         f"{cut['flags']}, and from {len(flagged_latest)} to {cut['flags_latest']} in {latest}. The "
         "size of the number leans on the swing values more than the order does."))
gain_cut = test(f"xwOBA same season: gain from adding, every swing worth {SWING_VALUE_CUT:.2f} less")
add(says(gain_cut[0] < test(gain)[0] and gain_cut[1] < 0 < gain_cut[2],
         f"The gain on offense leans on them too. With the same {SWING_VALUE_CUT:.2f} off every "
         f"swing, adding strike choices to xChase+'s runs changes the same-season correlation by "
         f"{ci(gain_cut, 3)} instead of {test(gain)[0]:+.3f}, which could be nothing."))
add("")
add("## How much the choices in the method matter")
add("")
add("| Variant | r with the number as built | SD of the move | Largest move | Flags | Of the "
    f"{all_flags} kept | Flags in {latest} |")
add("|---|---:|---:|---:|---:|---:|---:|")
for row in sensitivity:
    add(f"| {row['measure']} | {row['r']:.3f} | {row['sd_of_move']:.2f} | {row['largest_move']:.2f} | "
        f"{row['flags']} | {row['flags_kept']} | {row['flags_latest']} |")
add("")
add("Moves are runs per 600 PA, unshrunk; r is within season, averaged. "
    + says(max(row["sd_of_move"] for row in sensitivity if row is not cut) < 0.6,
           f"Cell size ({OTHER_CELL_SIZES[0]} to {OTHER_CELL_SIZES[-1]}) moves a hitter by an SD of "
           f"{min(r['sd_of_move'] for r in sizes):.2f} to {max(r['sd_of_move'] for r in sizes):.2f}, "
           f"leaving out the pitch group {no_group['sd_of_move']:.2f}, leaving the hitter out of the "
           f"league {left_out['sd_of_move']:.2f}, and splitting each cell by distance from the edge "
           f"{edge['sd_of_move']:.2f}, against a median standard error of "
           f"{table['strike_choices_se'].median():.1f}."))
add(f"Counting the cells where taking is worth more as zero moves it by {no_negative['sd_of_move']:.2f}.")
add("")
add("## How it is built")
add("")
add(f"- {len(in_zone):,} strikes. Every rule for what a swing produced is step 04's, and run on its "
    f"{chases_checked:,} chases it gives back step 04's values.")
add(f"- Balls in play are priced from xwOBA with a line fit on in-zone balls in play each season "
    f"(slope {min(v[1] for v in strike_lines.values()):.2f} to "
    f"{max(v[1] for v in strike_lines.values()):.2f}; step 04's line on chases "
    f"{min(v[1] for v in chase_lines.values()):.2f} to {max(v[1] for v in chase_lines.values()):.2f}).")
add("- A take is priced by its chance of being called a strike, from a model of depth inside each "
    "edge and the count, fit on the season's in-zone takes.")
add(f"- League cells are season x count x zone cell (Savant's nine, mirrored for left-handed "
    f"hitters) x pitch group. {(cells['cell_level'] == 0).mean():.0%} of strikes sit in a cell split "
    f"by pitch group; the rest are in a zone cell where some group has fewer than "
    f"{sd.MINIMUM_SWINGS_AND_TAKES} swings or takes, so the groups are kept together.")
add(f"- Shrunk within the season (DerSimonian-Laird, as step 04), by {per_season['median_shrinkage'].min():.0%} "
    f"to {per_season['median_shrinkage'].max():.0%} for the median hitter, toward "
    f"{per_season['target'].min():+.1f} to {per_season['target'].max():+.1f} runs. "
    + says(all(sd.correlation(one["strike_choices_per_600_pa"], one["strike_choices_se"]) < 0
               and one["strike_choices_per_600_pa"].mean() < priors.set_index("game_year").loc[s, "target"]
               for s, one in table.groupby("game_year")),
           "The target sits above the plain mean because hitters who take more strikes have larger "
           "standard errors and count for less."))
add(f"- The standard error treats pitches as independent. Clustered by game it is "
    f"{(table['se_by_game'] / table['strike_choices_se']).median():.2f} times as large for the median "
    f"hitter. The league's own prices being estimates adds a further "
    f"{table['price_noise'].median():.2f} runs, which is not in it.")
add("")
add("Files: `strike_decisions_by_season.csv` (one row per qualified hitter-season; swing rates in "
    "percent) and `strike_decisions_summary.csv` (every number here with its interval).")
add("")

saved.to_csv(OUTPUT_DIR / "strike_decisions_by_season.csv", index=False, float_format="%.6f",
             encoding="utf-8")
pd.DataFrame(summary).assign(run_fingerprint=fingerprint).to_csv(
    OUTPUT_DIR / "strike_decisions_summary.csv", index=False, float_format="%.6f")

if STALE:
    print("\nThese sentences no longer hold on this run's numbers:")
    for sentence in STALE:
        print(f"  - {sentence}")
    raise SystemExit("The CSVs are written; strike_decisions.md is NOT, because it would say "
                     "something its numbers do not. Reword it in this script and rerun.")

(OUTPUT_DIR / "strike_decisions.md").write_text("\n".join(text), encoding="utf-8", newline="\n")

print(per_season.round(2).to_string())
print(f"\nSame-season gain {ci(test(gain), 3)}, next season {ci(test(gain_next), 3)}, "
      f"{latest} {ci(test(gain, latest), 3)}.")
print(f"takes_too_many_strikes: {all_flags} hitter-seasons, {len(flagged_latest)} in {latest}.")
print(f"Saved three files under {OUTPUT_DIR.relative_to(PROJECT_DIR)}.")
