"""
Survivorship check: who drops out between seasons, and what the
year-to-year tests say with those hitters put back.

A diagnostic, not a pipeline step: nothing downstream reads its outputs,
and no model, baseline, leaderboard, card or frozen number is touched.
The survivor numbers stay the headline; this is reported beside them.

THE QUESTION

Every year-to-year test here pairs hitters qualified in both seasons
(181-192 of the 250-280 who qualify in the first). A hitter who chased
his way out of a job is not in those pairs. Do the survivor samples
flatter the repeat correlations or the payoff tests?

WHAT IS DONE

  A  Reproduce or stop. The survivor version of every test is rebuilt
     from the pitch level and compared with the committed files: step 09's
     xchase_reliability.csv and step 06's chase rate correlation in
     results/chase/chase_value_reliability.csv (both 1e-9),
     step 14's take_advice_summary.csv (1e-9), step 16's
     leak_backtest_summary.csv (6e-6: it is written to five decimals),
     step 09's offense_next_season.csv (1e-9) and, where it exists,
     step 20's level for each frozen file already scored
     (leak_scores_summary_<season>.csv, 6e-6). Any miss stops
     the run and names the number: a check that cannot reproduce the
     survivor numbers is not testing them.
  B  Attrition and selection. Where each first-season qualifier went
     the next year; how the leavers differed in the first season; what
     happened to them in the season they lost the job; a logit of
     qualifying again. Standard errors clustered by hitter (a hitter is
     in up to five pairs).
  C  Repeat correlations at each second-season floor (first season
     always qualified; the next at 200, 150, 100, 50 or 20 PA with twice
     that in off-zone pitches, unshrunk values): r, r weighted by
     second-season pitches, and r with each season's sampling noise
     taken out of its spread (survivorship.true_score_correlation).
     Lower floors add noisier seasons, so raw r falls for a reason that
     is not selection; the noise-corrected r is the one that can be
     compared across floors.
  D  Step 14's payoff slopes, E step 16's (from leak_backtest_pairs_all.csv,
     which step 16 writes with the unqualified second seasons kept) and
     F step 09's next-season test, each at every floor, with a hitter
     bootstrap of the difference from the survivor sample; Lee trimming
     bounds for next-season xwOBA by xChase+ third.
  G  The rule (survivorship.GOVERNED), applied at the reported floor and
     printed for each governed number, then read at every other floor
     and at 100 PA without the pitch floor, for information.
  H  The frozen prediction files: step 20 scores only hitters who
     qualify the next season. For each frozen file whose next season is
     in the data, the same level and calibration slope for the frozen
     hitters who did NOT qualify (10+ pitches in their frozen cells).
     Step 20 and its criterion are not touched and this row is not part
     of any verdict.
  Y  The variant yardstick, on the pitch-group baseline as the worked
     example (see OPTIONS).

THE REPORTED FLOOR

100 PA (and 200 off-zone pitches, prorated like step 04's floors). A
convention, and the choice can matter to the rule: the verdicts at the
other floors are in survivorship.csv (section "G rule"), and the table
under "The same rule read at the other floors" in survivorship.md names,
for each governed number, the floors at which it reads "moves".

WHY THE SURVIVOR NUMBERS STAY THE HEADLINE

Two reasons carry it. The frozen 2026 line, the card footer and step
20's reference payoffs were built on the survivor backtest and stay that
way through 2027. And the wider sample is selected too. A season that
ends at 100-199 PA was mostly cut short after a bad stretch (benched,
demoted, hurt), so it is stopped on the outcome, which pushes the payoff
slopes the other way from dropping the hitter altogether. The 100 PA
numbers are the other side of a bracket, not the unselected truth. The
rule's verdict at the reported floor is a weaker reason: it can differ
at the other floors (the same table in survivorship.md).

THE RULE, AND WHEN IT WAS SET

survivorship.GOVERNED lists every governed number with its tolerance.
The thresholds were chosen on 2021-2026 data after the numbers were
known, so on that data the verdicts printed here are a description, not
a test passed. They bind reruns on new data, from the first run that
includes 2027.

EXPECTATION FOR THE 2026 FILE (written 2026-12-05, before any 2027 pitch)

When 2027 is in the data, section H will score the 2026 file's hitters
who do not qualify in 2027. The expectation is the EXPECTATION constant
below, typed in on 2026-12-05 from that day's run and not recomputed:
about 50 hitters, mean actual minus predicted near zero, a calibration
slope above 1 (hitters who lose the job with a big leak keep more of
it). It is an expectation, not a pass criterion, and it is not part of
step 20's verdict.

NOT RERUN HERE

Step 15's count-check year-to-year correlations (the README's r = 0.07
and 0.53, as it read on 2026-12-05, are on the same survivor pairs),
step 11's matchup boards (qualified on the same board both seasons),
step 20's retrospective scores other than the level in H, and step 16's
half-season pairs (both halves of one qualified season). The hitters
with fewer than the floor's plate appearances the next season, and who
reaches 300 PA in the first place, are not corrected for.

OPTIONS

  --label NAME            variant mode: put another definition through
                          section C and the yardstick, write
                          survivorship_NAME.csv and nothing else
  --pitch-file PATH       the variant's priced pitch file (default: the
                          headline's)
  --runs-saved-column, --chase-column, --chase-cost-column
                          the variant's columns in that file
  --shrunk-file PATH, --shrunk-column NAME
                          a CSV of batter, game_year and a shrunk
                          estimate, scored against the next season's
                          unshrunk headline value (for a shrinkage rule)

The yardstick for a variant: repeatability is necessary, not sufficient.
Reliability rises mechanically with more pitches, and a noise-corrected
r rewards anything persistent the number loads on, including the pitches
a hitter keeps being shown. So beside r, r true and reliability the
variant gets, on the fixed sample the headline qualifies:
  cross-prediction   does the variant's first season predict the
                     headline's next season at least as well as the
                     headline predicts itself (a cleaner measurement of
                     the same habit does; a different quantity does not)
  next-season xwOBA  for both
The offense tests (steps 05, 09, 14, 16) decide adoption, not this table.

OUTPUTS, in results/xchase/
  survivorship.csv         every number, one per row
  survivorship_pairs.csv   every first-season qualifier and where he went
  survivorship.md          the tables with a paragraph each

Run after steps 04 (both modes), 06, 09, 14 and 16, and after step 20
if step 04 was rerun (section H holds step 20's level for each frozen
file it has scored). About a minute on a quiet machine.

THE REPORT'S WORDING

survivorship.md states conclusions in words. Each one that could stop
being true is wrapped in says() with the check of it on the run's
numbers. If one fails, the CSVs are written, the report is not, and the
run stops naming the sentence, so the text cannot go stale beside
tables that moved.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leak_rules as lr  # noqa: E402
import survivorship as sv  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[1]
CLEAN = PROJECT_DIR / "data" / "cleaned"
XCHASE = PROJECT_DIR / "results" / "xchase"
COACHING = XCHASE / "coaching"

FLOORS = (None,) + sv.SECOND_SEASON_FLOORS_PA
REPORTED = sv.floor_label(sv.REPORTED_FLOOR_PA)
SURVIVORS = sv.floor_label(None)
# the reported floor in plate appearances alone: computed like every floor,
# kept out of the wide tables, read by the rule for information
PA_ONLY = sv.floor_label(sv.REPORTED_FLOOR_PA, pitch_floor=False)
README_AS_OF = "2026-12-05"      # the day the README figures quoted in the report were read
FROZEN_MIN_PITCHES = 10          # step 20's MIN_NEXT_PITCHES
EXPECTATION_WRITTEN = "2026-12-05"
# Typed in from the run of that date; never recomputed, so it stays what
# was expected before any 2027 pitch.
EXPECTATION = (
    "about 50 hitters who do not qualify in 2027 will have 10+ pitches in their frozen cells "
    "(48 to 58 in the four retrospective files); their mean actual minus predicted will be "
    "near zero (the retrospective files ran from -1.2 to +1.6 points, each with a standard "
    "error near 1.4, and the 241 leavers in the 2021-2026 season pairs +0.1 ± 0.7); their "
    "calibration slope will be above 1 (1.36 in the season pairs; 1.52, 1.28 and 1.34 in three "
    "retrospective files and 0.81 ± 0.19 in the latest, so at one file's precision a slope "
    "under 1 would not be a surprise)")
GROUP_CUTOFF = 0.08              # step 16's
KEYS = ["game_pk", "at_bat_number", "pitch_number", "batter", "game_year"]

parser = argparse.ArgumentParser(description="Survivorship check (a diagnostic).")
parser.add_argument("--label", help="variant mode: name for survivorship_<label>.csv")
parser.add_argument("--pitch-file", help="the variant's priced pitch file")
parser.add_argument("--runs-saved-column", default="runs_saved")
parser.add_argument("--chase-column", default="is_chase")
parser.add_argument("--chase-cost-column", default="chase_cost")
parser.add_argument("--shrunk-file", help="CSV with batter, game_year and a shrunk estimate")
parser.add_argument("--shrunk-column", default="xchase_plus")
args = parser.parse_args()
VARIANT_GIVEN = (args.pitch_file is not None or args.shrunk_file is not None
                 or (args.runs_saved_column, args.chase_column, args.chase_cost_column)
                 != ("runs_saved", "is_chase", "chase_cost"))
if VARIANT_GIVEN and not args.label:
    raise SystemExit("A variant needs --label: its numbers go to survivorship_<label>.csv, "
                     "never into the headline files.")

rows = []


def record(section, measure, sample, statistic, value, se=np.nan, n_pairs=np.nan,
           n_hitters=np.nan, first_season=np.nan):
    rows.append({"section": section, "measure": measure, "sample": sample,
                 "statistic": statistic, "value": value, "se": se, "n_pairs": n_pairs,
                 "n_hitters": n_hitters, "first_season": first_season})


def stop(what, mine, committed, tolerance):
    raise SystemExit(f"Could not reproduce {what}: rebuilt {mine!r}, committed {committed!r} "
                     f"(tolerance {tolerance:g}). The survivor numbers are not the ones on "
                     "disk, so nothing here would be testing them. Rerun the step that "
                     "writes the file, or bring this script back in line with it.")


def hold(what, mine, committed, tolerance):
    if not abs(float(mine) - float(committed)) <= tolerance:
        stop(what, mine, committed, tolerance)


def clustered_mean(values, hitters):
    """Mean with its standard error clustered by hitter (a hitter is in up
    to five pairs, so his rows are not independent). Returns (mean, SE,
    rows used)."""

    values = np.asarray(values, float)
    ok = np.isfinite(values)
    beta, se = lr.ols(values[ok], [], np.asarray(hitters)[ok])
    return beta[0], se[0], int(ok.sum())


def clustered_gap(values, in_second_group, hitters):
    """Mean of the second group minus mean of the first, with its standard
    error clustered by hitter (least squares on a dummy)."""

    values = np.asarray(values, float)
    ok = np.isfinite(values)
    beta, se = lr.ols(values[ok], [np.asarray(in_second_group, float)[ok]],
                      np.asarray(hitters)[ok])
    return beta[1], se[1]


STALE = []


def says(holds, sentence):
    """A conclusion the report states in words. `holds` is the check of it
    on this run's numbers; a sentence that no longer holds stops the
    report from being written (see REPORT) instead of going out stale."""

    if not bool(holds):
        STALE.append(sentence)
    return sentence


def coefficient(y, columns, weights=None):
    """Least squares coefficients, intercept first (the point estimates of
    lr.ols, for the bootstrap)."""

    X = np.column_stack([np.ones(len(y))] + [np.asarray(c, float) for c in columns])
    y = np.asarray(y, float)
    if weights is not None:
        root = np.sqrt(np.asarray(weights, float))
        X, y = X * root[:, None], y * root
    return np.linalg.lstsq(X, y, rcond=None)[0]


# --------------------------------------------------
# EVERY HITTER-SEASON
# --------------------------------------------------

print("Rebuilding every hitter-season from the priced pitches...")
plate_appearances = sv.plate_appearance_counts(PROJECT_DIR)
X = sv.add_beyond_chase_rate(
    sv.all_hitter_seasons(PROJECT_DIR, True, plate_appearances=plate_appearances))
C = sv.all_hitter_seasons(PROJECT_DIR, False, plate_appearances=plate_appearances)
print(f"  {len(X):,} hitter-seasons with an off-zone pitch, {int(X['qualified'].sum()):,} "
      "qualified; the qualified rows match both leaderboards to "
      f"{sv.REPRODUCE_TOLERANCE:g}.")

pitches = pd.read_parquet(
    CLEAN / "baseline_chase_pitches.parquet",
    columns=["batter", "game_year", "is_analyzable", "is_in_zone", "is_outside_zone",
             "is_swing", "distance_outside_zone", "events", "woba_value", "woba_denom",
             "estimated_woba_using_speedangle", "description"])
SEASONS_IN_DATA = sorted(int(s) for s in pitches["game_year"].unique())
outcomes = sv.season_outcomes(pitches)
del pitches

KEY = ["batter", "game_year"]
T = X.rename(columns={"plus_raw": "xchase_plus_raw", "plus_se": "xchase_plus_se",
                      "plus": "xchase_plus", "beyond": "beyond_chase_rate",
                      "beyond_se": "beyond_chase_rate_se"})
T = T.merge(C[KEY + ["plus_raw", "plus_se"]].rename(
    columns={"plus_raw": "chase_plus_raw", "plus_se": "chase_plus_se"}), on=KEY, how="left")
T = T.merge(outcomes, on=KEY, how="left")
SEASONS = sorted(int(s) for s in T["game_year"].unique())
FIRST_SEASONS = [s for s in SEASONS if s + 1 in SEASONS]

# Luck = Chase+ minus xChase+, unshrunk. Its sampling SE here is the
# simple one (the spread of the per-pitch difference); step 09's own is
# built from the repriced balls in play. It is only used to show that one
# season's luck is nearly all noise.
both_runs = pd.read_parquet(CLEAN / "chase_costs_by_pitch.parquet",
                            columns=["game_pk", "at_bat_number", "pitch_number", "batter",
                                     "game_year", "runs_saved"])
x_run = pd.read_parquet(CLEAN / "xchase_costs_by_pitch.parquet",
                        columns=["game_pk", "at_bat_number", "pitch_number", "runs_saved"])
for column in ("game_pk", "at_bat_number", "pitch_number"):
    if not np.array_equal(both_runs[column].to_numpy(), x_run[column].to_numpy()):
        raise SystemExit("The two priced pitch files do not hold the same pitches in the same "
                         "order; rerun step 04 in both modes.")
both_runs["gap"] = both_runs["runs_saved"].to_numpy() - x_run["runs_saved"].to_numpy()
gap_sd = both_runs.groupby(KEY)["gap"].std().rename("gap_sd").reset_index()
del both_runs, x_run
T = T.merge(gap_sd, on=KEY, how="left")
T["luck_raw"] = T["chase_plus_raw"] - T["xchase_plus_raw"]
T["luck_se"] = (T["gap_sd"] / np.sqrt(T["opportunities"]) * T["opportunities"]
                / T["plate_appearances"] * sv.PA_SCALE * 100 / T["league_chase_cost_per_600_pa"])

MEASURES = {   # name: (value column, standard error column, label)
    "xchase_plus": ("xchase_plus_raw", "xchase_plus_se", "xChase+"),
    "chase_rate": ("chase_rate", "chase_rate_se", "Chase rate"),
    "beyond_chase_rate": ("beyond_chase_rate", "beyond_chase_rate_se",
                          "xChase+ beyond chase rate"),
    "chase_plus": ("chase_plus_raw", "chase_plus_se", "Chase+"),
    "luck": ("luck_raw", "luck_se", "Luck"),
}


def repeat(P, value, error, weights=None):
    """Mean over the season pairs of r, the noise-corrected r and the two
    reliabilities, and the per-pair rows."""

    per_pair = []
    season = np.asarray(P["season_1"])
    x1, x2 = np.asarray(P[value + "_1"], float), np.asarray(P[value + "_2"], float)
    s1, s2 = np.asarray(P[error + "_1"], float), np.asarray(P[error + "_2"], float)
    w = None if weights is None else np.asarray(P[weights], float)
    for s in FIRST_SEASONS:
        m = season == s
        one = sv.true_score_correlation(x1[m], x2[m], s1[m], s2[m],
                                        None if w is None else w[m])
        one["first_season"] = s
        per_pair.append(one)
    per_pair = pd.DataFrame(per_pair)
    mean = per_pair[["n", "r", "r_true", "reliability_1", "reliability_2"]].mean(skipna=False)
    return mean, per_pair


# --------------------------------------------------
# VARIANT YARDSTICK (section Y, and all of --label mode)
# --------------------------------------------------

def yardstick(variant, label, section, shrunk=None):
    """
    A variant hitter-season table (from sv.all_hitter_seasons with other
    columns or another pitch file) against the headline T, on the pairs
    the HEADLINE qualifies and observes, so both are scored on the same
    hitters. Returns the lines of a short report.
    """

    V = sv.add_beyond_chase_rate(variant)
    V = V[KEY + ["plus_raw", "plus_se", "chase_rate", "chase_rate_se", "beyond", "beyond_se",
                 "opportunities"]].rename(columns={
                     "plus_raw": "variant_raw", "plus_se": "variant_se",
                     "chase_rate": "variant_chase_rate", "chase_rate_se": "variant_chase_rate_se",
                     "beyond": "variant_beyond", "beyond_se": "variant_beyond_se",
                     "opportunities": "variant_opportunities"})
    both = T.merge(V, on=KEY, how="left")
    if shrunk is not None:
        both = both.merge(shrunk, on=KEY, how="left")
    lines = [f"Variant yardstick: {label}", ""]
    table = []
    frames = {}
    for floor in FLOORS:
        sample = sv.floor_label(floor)
        P = sv.pair_seasons(both, floor)
        missing = int(P["variant_raw_1"].isna().sum() + P["variant_raw_2"].isna().sum())
        P = P.dropna(subset=["variant_raw_1", "variant_raw_2"])
        frames[sample] = P
        for name, value, error in (("headline xChase+", "xchase_plus_raw", "xchase_plus_se"),
                                   (f"{label} xChase+", "variant_raw", "variant_se"),
                                   ("headline chase rate", "chase_rate", "chase_rate_se"),
                                   (f"{label} chase rate", "variant_chase_rate",
                                    "variant_chase_rate_se"),
                                   ("headline beyond chase rate", "beyond_chase_rate",
                                    "beyond_chase_rate_se"),
                                   (f"{label} beyond chase rate", "variant_beyond",
                                    "variant_beyond_se")):
            mean, _ = repeat(P, value, error)
            weighted, _ = repeat(P, value, error, "opportunities_2")
            for statistic, v in (("r", mean["r"]), ("r weighted by second-season pitches",
                                                    weighted["r"]),
                                 ("r true", mean["r_true"]),
                                 ("first-season reliability", mean["reliability_1"])):
                record(section, name, sample, statistic, v, n_pairs=len(P),
                       n_hitters=P["batter"].nunique())
            if floor in (None, sv.REPORTED_FLOOR_PA) and "xChase+" in name:
                table.append((name, sample, len(P), mean["r"], mean["r_true"],
                              mean["reliability_1"]))
        if missing:
            lines.append(f"  {sample}: {missing} season values missing in the variant, "
                         "pairs dropped")

    lines.append(f"  {'':34s} {'sample':16s} {'pairs':>6s} {'r':>7s} {'r true':>7s} "
                 f"{'reliability':>11s}")
    for name, sample, n, r, r_true, reliability in table:
        lines.append(f"  {name:34s} {sample:16s} {n:6d} {r:7.3f} {r_true:7.3f} "
                     f"{reliability:11.3f}")

    # cross-prediction and next-season offense, mean over the season pairs
    CROSS = [("headline s1 to headline s2", "xchase_plus_raw_1", "xchase_plus_raw_2"),
             ("variant s1 to headline s2", "variant_raw_1", "xchase_plus_raw_2"),
             ("headline s1 to variant s2", "xchase_plus_raw_1", "variant_raw_2"),
             ("variant s1 to variant s2", "variant_raw_1", "variant_raw_2"),
             ("headline s1 to xwOBA s2", "xchase_plus_raw_1", "xwoba_2"),
             ("variant s1 to xwOBA s2", "variant_raw_1", "xwoba_2")]

    def cross(P):
        season = np.asarray(P["season_1"])
        out = []
        for _, a, b in CROSS:
            x, y = np.asarray(P[a], float), np.asarray(P[b], float)
            out.append(np.mean([np.corrcoef(x[season == s], y[season == s])[0, 1]
                                for s in FIRST_SEASONS]))
        return np.array(out)

    lines += ["", "  Cross-prediction on the headline's samples (mean r over the season pairs;",
              "  +/- is the hitter-bootstrap SE of variant minus headline):"]
    for sample in (SURVIVORS, REPORTED):
        P = frames[sample].dropna(subset=["xwoba_2"])
        P = P[["batter", "season_1"] + sorted({c for _, a, b in CROSS for c in (a, b)})]
        point = cross(P)
        draws = sv.bootstrap_by_hitter({"p": P}, lambda f: cross(f["p"]))
        for k, (name, _, _) in enumerate(CROSS):
            record(section, label, sample, "cross-prediction: " + name, point[k],
                   draws[:, k].std(ddof=1), len(P), P["batter"].nunique())
        for name, k, base in (("variant s1 to headline s2 minus headline s1 to headline s2", 1, 0),
                              ("variant s1 to xwOBA s2 minus headline s1 to xwOBA s2", 5, 4)):
            record(section, label, sample, "cross-prediction: " + name, point[k] - point[base],
                   (draws[:, k] - draws[:, base]).std(ddof=1), len(P), P["batter"].nunique())
        lines.append(f"  {sample} ({len(P)} pairs)")
        for k, (name, _, _) in enumerate(CROSS):
            extra = ""
            if k in (1, 5):
                base = 0 if k == 1 else 4
                extra = (f"   ({point[k] - point[base]:+.3f} +/- "
                         f"{(draws[:, k] - draws[:, base]).std(ddof=1):.3f} against the headline)")
            lines.append(f"    {name:28s} {point[k]:6.3f}{extra}")

    # a shrinkage rule: the shrunk first season against next season's unshrunk headline
    estimates = [("headline shrunk xChase+", "xchase_plus_1")]
    if shrunk is not None:
        estimates.append((f"{label} shrunk", "variant_shrunk_1"))
    lines += ["", "  Shrunk first season against next season's unshrunk headline value",
              "  (weighted by next-season off-zone pitches; the mark for the slope is about 0.9,",
              "  the r true of the rate itself, not 1):"]
    for sample in (SURVIVORS, REPORTED):
        for name, column in estimates:
            P = frames[sample].dropna(subset=[column])
            score = sv.shrinkage_score(P[column], P["xchase_plus_raw_2"], P["opportunities_2"])
            for statistic, v in score.items():
                record(section, name, sample, "shrinkage score: " + statistic.replace("_", " "),
                       v, n_pairs=len(P), n_hitters=P["batter"].nunique())
            lines.append(f"    {name:28s} {sample:16s} mean squared error "
                         f"{score['mean_squared_error']:7.1f}, calibration slope "
                         f"{score['calibration_slope']:.3f}")
    return lines


if args.label:
    print(f"Variant mode: {args.label}")
    variant = sv.all_hitter_seasons(
        PROJECT_DIR, True, pitch_file=args.pitch_file, runs_saved_column=args.runs_saved_column,
        chase_column=args.chase_column, chase_cost_column=args.chase_cost_column,
        plate_appearances=plate_appearances)
    shrunk = None
    if args.shrunk_file:
        shrunk = pd.read_csv(args.shrunk_file, encoding="utf-8")[KEY + [args.shrunk_column]]
        shrunk = shrunk.rename(columns={args.shrunk_column: "variant_shrunk"})
    print("\n".join(yardstick(variant, args.label, "Y variant yardstick", shrunk)))
    out_file = XCHASE / f"survivorship_{args.label}.csv"
    pd.DataFrame(rows).to_csv(out_file, index=False, float_format="%.8f", encoding="utf-8",
                              lineterminator="\n")
    print(f"\nWrote {out_file.relative_to(PROJECT_DIR)} (a variant's numbers; the headline "
          "files were not touched).")
    raise SystemExit(0)


# --------------------------------------------------
# PAIRS AT EVERY FLOOR
# --------------------------------------------------

CHANGES = ["far_off_chase_rate", "zone_swing_rate", "xchase_plus_raw", "chase_rate", "k_rate",
           "bb_rate", "xwoba"]
PAIRS = {}
for floor, pitch_floor in [(floor, True) for floor in FLOORS] + [(sv.REPORTED_FLOOR_PA, False)]:
    P = sv.pair_seasons(T, floor, pitch_floor=pitch_floor)
    for c in CHANGES:
        P["change_" + c] = P[c + "_2"] - P[c + "_1"]
    PAIRS[sv.floor_label(floor, pitch_floor)] = P
SAMPLES = list(PAIRS)                       # every sample computed, PA_ONLY last
SHOWN = [s for s in SAMPLES if s != PA_ONLY]     # the columns of the report's wide tables

# --------------------------------------------------
# A. REPRODUCE OR STOP (the tests rebuilt from T; step 16 follows in E,
#    the frozen files in H)
# --------------------------------------------------

print("A. Reproducing the committed survivor numbers...")
reliability = pd.read_csv(XCHASE / "xchase_reliability.csv", encoding="utf-8").set_index(
    "first_season")
chase_rate_file = pd.read_csv(PROJECT_DIR / "results" / "chase" / "chase_value_reliability.csv",
                              encoding="utf-8").set_index("first_season")
COMMITTED_R = {"xchase_plus": reliability["xchase_plus_r"],
               "chase_plus": reliability["chase_plus_r"], "luck": reliability["luck_r"],
               "beyond_chase_rate": reliability["xchase_plus_beyond_chase_rate_r"],
               "chase_rate": chase_rate_file["chase_rate_correlation"]}
survivor_repeat = {}
for name, (value, error, _) in MEASURES.items():
    mean, per_pair = repeat(PAIRS[SURVIVORS], value, error)
    survivor_repeat[name] = (mean, per_pair)
    for one in per_pair.itertuples():
        s = int(one.first_season)
        hold(f"{name} r, {s}-{s + 1}", one.r, COMMITTED_R[name].loc[s], sv.REPRODUCE_TOLERANCE)
        if int(one.n) != int(reliability.loc[s, "paired_hitters"]):
            stop(f"paired hitters, {s}-{s + 1}", int(one.n),
                 int(reliability.loc[s, "paired_hitters"]), 0)
print("   step 09 and step 06 year-to-year correlations: reproduced "
      f"({', '.join(f'{survivor_repeat[m][0].r:.3f}' for m in MEASURES)})")

STEP14 = {"xwoba": ("xwOBA", 1000), "k_rate": ("Strikeout rate", 100),
          "zone_swing_rate": ("Swings at strikes", 100), "bb_rate": ("Walk rate (accounting)", 100)}


def step14(P, outcome, weights=None):
    """Step 14's slope: per 10-point CUT in far-off chase rate, the
    first-season far-off rate and outcome level held fixed, SE clustered
    by hitter."""

    Q = P.dropna(subset=["change_" + outcome, "change_far_off_chase_rate",
                         "far_off_chase_rate_1", outcome + "_1"])
    beta, se = lr.ols(Q["change_" + outcome],
                      [Q["change_far_off_chase_rate"], Q["far_off_chase_rate_1"],
                       Q[outcome + "_1"]], Q["batter"].to_numpy(),
                      weights=None if weights is None else Q[weights].to_numpy(float))
    return -0.10 * beta[1], 0.10 * se[1], len(Q), Q["batter"].nunique()


def step14_point(P, outcome):
    """step14()'s slope alone, on a frame or on arrays (for the bootstrap)."""

    y = np.asarray(P["change_" + outcome], float)
    columns = [np.asarray(P[c], float) for c in
               ("change_far_off_chase_rate", "far_off_chase_rate_1", outcome + "_1")]
    ok = np.isfinite(y) & np.all(np.isfinite(columns), axis=0)
    return -0.10 * coefficient(y[ok], [c[ok] for c in columns])[1]


take_advice = pd.read_csv(COACHING / "take_advice_summary.csv", encoding="utf-8")
take_advice = take_advice[take_advice["kind"] == "slope_per_10pt_cut"].set_index("measure")
for outcome in STEP14:
    value, se, n, _ = step14(PAIRS[SURVIVORS], outcome)
    hold(f"step 14 {outcome} slope", value, take_advice.loc[outcome, "value"],
         sv.REPRODUCE_TOLERANCE)
    hold(f"step 14 {outcome} clustered SE", se, take_advice.loc[outcome, "se_clustered"],
         sv.REPRODUCE_TOLERANCE)
    if n != int(take_advice.loc[outcome, "n_pairs"]):
        stop(f"step 14 {outcome} pairs", n, int(take_advice.loc[outcome, "n_pairs"]), 0)
print(f"   step 14 slopes and clustered SEs: reproduced ({len(PAIRS[SURVIVORS])} pairs)")


def step09(P, weights=None):
    """Step 09's next-season test, all pairs stacked: next season's xwOBA
    on this season's xwOBA, chase rate, one intercept per pair and shrunk
    xChase+. Returns xwOBA points per 10 points of xChase+ with its
    hitter-clustered SE, and the plain r."""

    Q = P.dropna(subset=["xwoba_1", "xwoba_2", "xchase_plus_1"])
    controls = [Q["xwoba_1"], Q["chase_rate_1"]] + [
        (Q["season_1"] == s).astype(float) for s in FIRST_SEASONS[1:]]
    beta, se = lr.ols(Q["xwoba_2"], controls + [Q["xchase_plus_1"]], Q["batter"].to_numpy(),
                      weights=None if weights is None else Q[weights].to_numpy(float))
    return 10000 * beta[-1], 10000 * se[-1], Q["xchase_plus_1"].corr(Q["xwoba_2"]), len(Q)


def step09_point(P):
    """step09()'s coefficient alone, on a frame or on arrays (for the bootstrap)."""

    y = np.asarray(P["xwoba_2"], float)
    season = np.asarray(P["season_1"])
    columns = ([np.asarray(P["xwoba_1"], float), np.asarray(P["chase_rate_1"], float)]
               + [(season == s).astype(float) for s in FIRST_SEASONS[1:]]
               + [np.asarray(P["xchase_plus_1"], float)])
    ok = np.isfinite(y) & np.all(np.isfinite(columns), axis=0)
    return 10000 * coefficient(y[ok], [c[ok] for c in columns])[-1]


next_season = pd.read_csv(XCHASE / "offense_next_season.csv", encoding="utf-8")
next_season = next_season[(next_season["seasons"] == "all pairs")
                          & (next_season["stat"] == "xChase+")].iloc[0]
value, _, r, n = step09(PAIRS[SURVIVORS])
hold("step 09 next-season xwOBA per 10 points of xChase+", value,
     next_season["next_xwoba_per_10_points"], sv.REPRODUCE_TOLERANCE)
hold("step 09 r(xChase+, next xwOBA)", r, next_season["r_with_next_xwoba"],
     sv.REPRODUCE_TOLERANCE)
print(f"   step 09 next-season test: reproduced ({value:+.3f} xwOBA points per 10)")

# --------------------------------------------------
# B. ATTRITION AND SELECTION
# --------------------------------------------------

print("B. Attrition and selection...")
first = T[T["qualified"] & T["game_year"].isin(FIRST_SEASONS)].copy()
later = T[KEY + ["opportunities", "qualified", "season_share", "xchase_plus_raw",
                 "xchase_plus_se", "chase_rate", "far_off_chase_rate", "xwoba"]].copy()
later["game_year"] -= 1
F = first.merge(later, on=KEY, how="left", suffixes=("", "_2"))
later_pa = plate_appearances.rename(columns={"plate_appearances": "plate_appearances_2"}).copy()
later_pa["game_year"] -= 1
F = F.merge(later_pa, on=KEY, how="left")
F["plate_appearances_2"] = F["plate_appearances_2"].fillna(0).astype(int)
F["opportunities_2"] = F["opportunities_2"].fillna(0).astype(int)
F["stay"] = F["qualified_2"].eq(True)
F["fate"] = np.select(
    [F["stay"], F["plate_appearances_2"] == 0, F["plate_appearances_2"] < 100,
     F["plate_appearances_2"] < 200],
    ["qualified", "no PA", "1-99 PA", "100-199 PA"], "200+ PA, not qualified")
FATES = ["qualified", "200+ PA, not qualified", "100-199 PA", "1-99 PA", "no PA"]
for floor in sv.SECOND_SEASON_FLOORS_PA:
    observed = pd.DataFrame({
        "qualified": F["stay"], "season_share": F["season_share_2"].fillna(1.0),
        "plate_appearances": F["plate_appearances_2"], "opportunities": F["opportunities_2"]})
    F[f"observed_{floor}"] = F["stay"] | sv.meets_floor(observed, floor)

attrition = []
for label, G in [(f"{s}-{s + 1}", F[F["game_year"] == s]) for s in FIRST_SEASONS] + [("All", F)]:
    counts = G["fate"].value_counts().reindex(FATES, fill_value=0)
    attrition.append((label, len(G), counts))
    season = np.nan if label == "All" else int(label[:4])
    record("B attrition", "first-season qualifiers", "all", "count", len(G), n_pairs=len(G),
           first_season=season)
    for fate in FATES:
        record("B attrition", "fate: " + fate, "all", "count", counts[fate], n_pairs=len(G),
               first_season=season)
    record("B attrition", "drop share", "all", "share", 1 - G["stay"].mean(), n_pairs=len(G),
           first_season=season)
N_FIRST = len(F)
N_STAY = int(F["stay"].sum())
N_DROP = N_FIRST - N_STAY
for floor in sv.SECOND_SEASON_FLOORS_PA:
    record("B attrition", "outside the sample", sv.floor_label(floor), "share",
           1 - F[f"observed_{floor}"].mean(), n_pairs=N_FIRST)
    record("B attrition", f"fewer than {floor} PA the next season", "all", "share",
           (F["plate_appearances_2"] < floor).mean(), n_pairs=N_FIRST)

# within-season z scores among that season's qualifiers
for c in ("xchase_plus", "xchase_plus_raw", "chase_rate", "xwoba", "plate_appearances"):
    F["z_" + c] = F.groupby("game_year")[c].transform(lambda s: (s - s.mean()) / s.std())
previous = T.loc[T["qualified"], KEY].copy()
previous["game_year"] += 1
F["qualified_before"] = pd.MultiIndex.from_frame(F[KEY]).isin(
    pd.MultiIndex.from_frame(previous)).astype(float)

GAPS = [("xchase_plus", "xChase+ (shrunk)", 1, "z_xchase_plus"),
        ("xchase_plus_raw", "xChase+ (unshrunk)", 1, "z_xchase_plus_raw"),
        ("chase_rate", "Chase rate, %", 1, "z_chase_rate"),
        ("far_off_chase_rate", "Far-off chase rate, %", 100, None),
        ("xwoba", "xwOBA", 1, "z_xwoba"),
        ("plate_appearances", "Plate appearances", 1, "z_plate_appearances"),
        ("k_rate", "K%", 100, None), ("bb_rate", "BB%", 100, None)]
gap_table = []
for column, label, k, z in GAPS:
    stayers, leavers = F.loc[F["stay"], column] * k, F.loc[~F["stay"], column] * k
    diff, se = clustered_gap(F[column] * k, ~F["stay"], F["batter"])
    in_sd = clustered_gap(F[z], ~F["stay"], F["batter"]) if z else (np.nan, np.nan)
    gap_table.append((label, stayers.mean(), leavers.mean(), diff, se, in_sd[0]))
    record("B first season", column, "stayers", "mean", stayers.mean(), n_pairs=N_STAY)
    record("B first season", column, "leavers", "mean", leavers.mean(), n_pairs=N_DROP)
    record("B first season", column, "leavers minus stayers", "difference", diff, se, N_FIRST)
    if z:
        record("B first season", column, "leavers minus stayers", "difference in within-season SD",
               in_sd[0], in_sd[1], N_FIRST)

QUINTILES = [("xchase_plus", "xChase+"), ("chase_rate", "chase rate"), ("xwoba", "xwOBA"),
             ("plate_appearances", "plate appearances")]
quintile_table = {}
for column, label in QUINTILES:
    q = F.groupby("game_year")[column].transform(lambda s: pd.qcut(s, 5, labels=False))
    share = 1 - F.groupby(q)["stay"].mean()
    quintile_table[label] = share.to_numpy()
    for k, v in enumerate(share):
        record("B first season", column, f"quintile {k + 1} (lowest = 1)", "drop share", v,
               n_pairs=int((q == k).sum()))

# what happened in the season the job was lost: second season minus first,
# for every first-season qualifier with MIN_PA_ANY plate appearances the
# next season (plate appearances only, the fate table's own groups)
low = sv.floor_label(sv.MIN_PA_ANY)
L = F[(F["plate_appearances_2"] >= sv.MIN_PA_ANY) & F["xchase_plus_raw_2"].notna()].copy()
for c in ("xchase_plus_raw", "chase_rate", "far_off_chase_rate", "xwoba"):
    L["change_" + c] = L[c + "_2"] - L[c]
L["fate"] = L["fate"].replace({"1-99 PA": f"{sv.MIN_PA_ANY}-99 PA"})
SECOND = [("change_xchase_plus_raw", "xChase+ (unshrunk)", 1),
          ("change_chase_rate", "Chase rate, points", 1),
          ("change_far_off_chase_rate", "Far-off chase rate, points", 100),
          ("change_xwoba", "xwOBA, points", 1000)]
change_table = []
groups = [(fate, L[L["fate"] == fate]) for fate in
          ("qualified", "200+ PA, not qualified", "100-199 PA", f"{sv.MIN_PA_ANY}-99 PA")]
groups.append((f"all leavers with {sv.MIN_PA_ANY}+ PA", L[~L["stay"]]))
for fate, G in groups:
    row = [fate, len(G)]
    for column, label, k in SECOND:
        mean, se, n = clustered_mean(G[column] * k, G["batter"])
        row += [mean, se]
        record("B second season", column, fate, "mean change, second season minus first",
               mean, se, n, G["batter"].nunique())
    change_table.append(row)
change_gap = {}
for column, label, k in SECOND:
    diff, se = clustered_gap(L[column] * k, ~L["stay"], L["batter"])
    change_gap[column] = (diff, se)
    record("B second season", column, "leavers minus stayers", "difference in the change",
           diff, se, len(L), L["batter"].nunique())
N_LEAVERS_SEEN = int((~L["stay"]).sum())     # leavers with MIN_PA_ANY plate appearances
record("B second season", f"leavers with {sv.MIN_PA_ANY}+ PA the next season", "all", "count",
       N_LEAVERS_SEEN, n_pairs=N_DROP)
pooled = {}
for label, G in (("stayers", L[L["stay"]]), ("leavers", L[~L["stay"]])):
    for i, suffix in ((1, ""), (2, "_2")):
        w = G["plate_appearances" + suffix]
        pooled[(label, i)] = float((G["xchase_plus_raw" + suffix] * w).sum() / w.sum())
        record("B second season", "xchase_plus_raw", label,
               f"PA-weighted mean, season {i}", pooled[(label, i)], n_pairs=len(G))

# who qualifies again
season_dummies = pd.get_dummies(F["game_year"], drop_first=True, dtype=float)
LOGITS = [("xChase+ alone", ["z_xchase_plus"]), ("chase rate alone", ["z_chase_rate"]),
          ("xwOBA alone", ["z_xwoba"]),
          ("xChase+, PA, xwOBA", ["z_xchase_plus", "z_plate_appearances", "z_xwoba"]),
          ("chase rate, PA, xwOBA", ["z_chase_rate", "z_plate_appearances", "z_xwoba"]),
          ("everything", ["z_xchase_plus", "z_chase_rate", "z_plate_appearances", "z_xwoba",
                          "qualified_before"])]
logit_table = []
for label, columns in LOGITS:
    design = np.column_stack([np.ones(len(F)), F[columns].to_numpy(float),
                              season_dummies.to_numpy(float)])
    beta, se, fitted, pseudo = sv.fit_logit(design, F["stay"], F["batter"].to_numpy())
    area = sv.auc(F["stay"], fitted)
    logit_table.append((label, dict(zip(columns, zip(beta[1:], se[1:]))), area))
    for k, column in enumerate(columns, start=1):
        record("B logit: qualifies next season", column, label, "coefficient per within-season SD",
               beta[k], se[k], N_FIRST, F["batter"].nunique())
    record("B logit: qualifies next season", "model", label, "AUC", area, n_pairs=N_FIRST)
    record("B logit: qualifies next season", "model", label, "McFadden pseudo R2", pseudo,
           n_pairs=N_FIRST)
F["chance_of_qualifying"] = fitted            # from the last model, "everything"
chance = F.set_index(KEY)["chance_of_qualifying"]
for P in PAIRS.values():
    P["ipw"] = 1 / chance.reindex(pd.MultiIndex.from_arrays(
        [P["batter"], P["season_1"]])).to_numpy()

print(f"   {N_FIRST:,} first-season qualifiers, {N_STAY} qualify the next season, {N_DROP} "
      f"({N_DROP / N_FIRST:.1%}) do not; "
      f"{int((F['fate'] == 'no PA').sum())} of those never batted the next season")

# --------------------------------------------------
# C. REPEAT CORRELATIONS BY FLOOR
# --------------------------------------------------

print("C. Repeat correlations by floor (bootstrap)...")
repeat_frames = {}
for sample, P in PAIRS.items():
    columns = ["batter", "season_1", "opportunities_2", "ipw"]
    for value, error, _ in MEASURES.values():
        columns += [value + "_1", value + "_2", error + "_1", error + "_2"]
    repeat_frames[sample] = P[list(dict.fromkeys(columns))]


def repeat_statistic(frames):
    out = []
    for sample in SAMPLES:
        for value, error, _ in MEASURES.values():
            mean, _ = repeat(frames[sample], value, error)
            out += [mean["r"], mean["r_true"]]
    return out


repeat_draws = sv.bootstrap_by_hitter(repeat_frames, repeat_statistic)
REPEAT = {}       # (measure, sample) -> dict
position = 0
for sample in SAMPLES:
    for name, (value, error, _) in MEASURES.items():
        P = repeat_frames[sample]
        mean, per_pair = repeat(P, value, error)
        weighted, _ = repeat(P, value, error, "opportunities_2")
        REPEAT[(name, sample)] = {
            "n": mean["n"], "r": mean["r"], "r_true": mean["r_true"],
            "reliability_1": mean["reliability_1"], "reliability_2": mean["reliability_2"],
            "r_weighted": weighted["r"], "r_true_weighted": weighted["r_true"],
            "r_draws": repeat_draws[:, position], "r_true_draws": repeat_draws[:, position + 1],
            "per_pair": per_pair}
        position += 2
for (name, sample), R in REPEAT.items():
    base = REPEAT[(name, SURVIVORS)]
    n_pairs = len(repeat_frames[sample])
    n_hitters = repeat_frames[sample]["batter"].nunique()
    R["r_se"] = R["r_draws"].std(ddof=1)
    R["r_true_se"] = np.nanstd(R["r_true_draws"], ddof=1) if np.isfinite(R["r_true"]) else np.nan
    R["r_difference"] = R["r"] - base["r"]
    R["r_difference_se"] = (R["r_draws"] - base["r_draws"]).std(ddof=1)
    R["r_true_difference"] = R["r_true"] - base["r_true"]
    R["r_true_difference_se"] = (np.nanstd(R["r_true_draws"] - base["r_true_draws"], ddof=1)
                                 if np.isfinite(R["r_true"]) else np.nan)
    R["r_true_interval"] = (np.nanquantile(R["r_true_draws"], [0.025, 0.975])
                            if np.isfinite(R["r_true"]) else (np.nan, np.nan))
    for statistic, v, se in (
            ("r", R["r"], R["r_se"]), ("r true", R["r_true"], R["r_true_se"]),
            ("r weighted by second-season pitches", R["r_weighted"], np.nan),
            ("r true weighted by second-season pitches", R["r_true_weighted"], np.nan),
            ("first-season reliability", R["reliability_1"], np.nan),
            ("second-season reliability", R["reliability_2"], np.nan),
            ("hitters per pair", R["n"], np.nan)):
        record("C repeat", name, sample, statistic, v, se, n_pairs, n_hitters)
    if np.isfinite(R["r_true"]):
        record("C repeat", name, sample, "r true, bootstrap 2.5%", R["r_true_interval"][0],
               n_pairs=n_pairs, n_hitters=n_hitters)
        record("C repeat", name, sample, "r true, bootstrap 97.5%", R["r_true_interval"][1],
               n_pairs=n_pairs, n_hitters=n_hitters)
    if sample != SURVIVORS:
        record("C repeat", name, sample, "r minus the survivor r", R["r_difference"],
               R["r_difference_se"], n_pairs, n_hitters)
        record("C repeat", name, sample, "r true minus the survivor r true",
               R["r_true_difference"], R["r_true_difference_se"], n_pairs, n_hitters)
    for one in R["per_pair"].itertuples():
        record("C repeat", name, sample, "r", one.r, n_pairs=int(one.n), n_hitters=int(one.n),
               first_season=int(one.first_season))
        record("C repeat", name, sample, "r true", one.r_true, n_pairs=int(one.n),
               n_hitters=int(one.n), first_season=int(one.first_season))
for name, (value, error, _) in MEASURES.items():
    weighted, _ = repeat(repeat_frames[SURVIVORS], value, error, "ipw")
    REPEAT[(name, SURVIVORS)]["r_ipw"] = weighted["r"]
    record("C repeat", name, SURVIVORS, "r weighted by 1 / fitted chance of qualifying",
           weighted["r"], n_pairs=len(repeat_frames[SURVIVORS]))

# one season's reliability, over every qualified hitter-season
RELIABILITY = {}
for name, (value, error, _) in MEASURES.items():
    per_season = [1 - (g[error] ** 2).mean() / g[value].var(ddof=1)
                  for _, g in T[T["qualified"]].groupby("game_year")]
    RELIABILITY[name] = float(np.mean(per_season))
    record("C repeat", name, "qualified hitter-seasons", "one-season reliability",
           RELIABILITY[name], n_pairs=int(T["qualified"].sum()))

# both seasons at one lower floor (no qualification on either side)
for floor in (100, 50):
    out = []
    for s in FIRST_SEASONS:
        a, b = sv.second_seasons(T, s, floor), sv.second_seasons(T, s + 1, floor)
        m = a.merge(b, on="batter", suffixes=("_1", "_2"))
        m["season_1"] = s
        out.append(m)
    both_low = pd.concat(out, ignore_index=True)
    for name in ("xchase_plus", "chase_rate", "beyond_chase_rate"):
        value, error, _ = MEASURES[name]
        mean, _ = repeat(both_low, value, error)
        for statistic in ("r", "r_true"):
            record("C repeat", name, f"both seasons {floor}+ PA", statistic.replace("_", " "),
                   mean[statistic], n_pairs=len(both_low), n_hitters=both_low["batter"].nunique())
        record("C repeat", name, f"both seasons {floor}+ PA", "hitters per pair", mean["n"],
               n_pairs=len(both_low))

# --------------------------------------------------
# D. STEP 14 BY FLOOR
# --------------------------------------------------

print("D. Step 14 by floor...")
step14_frames = {s: P[["batter", "season_1", "change_far_off_chase_rate", "far_off_chase_rate_1"]
                      + [c for o in STEP14 for c in ("change_" + o, o + "_1")]]
                 for s, P in PAIRS.items()}
step14_draws = sv.bootstrap_by_hitter(
    step14_frames, lambda f: [step14_point(f[s], o) for s in SAMPLES for o in STEP14])
D = {}
position = 0
for sample in SAMPLES:
    for outcome in STEP14:
        value, se, n, hitters = step14(PAIRS[sample], outcome)
        weighted = step14(PAIRS[sample], outcome, "plate_appearances_2")
        D[(outcome, sample)] = {"value": value, "se": se, "n": n, "hitters": hitters,
                                "weighted": weighted[0], "weighted_se": weighted[1],
                                "draws": step14_draws[:, position]}
        position += 1
for (outcome, sample), R in D.items():
    base = D[(outcome, SURVIVORS)]
    R["difference"] = R["value"] - base["value"]
    R["difference_se"] = (R["draws"] - base["draws"]).std(ddof=1)
    record("D step 14", outcome, sample, "per 10-pt cut in far-off chase rate", R["value"],
           R["se"], R["n"], R["hitters"])
    record("D step 14", outcome, sample,
           "per 10-pt cut in far-off chase rate, weighted by second-season PA", R["weighted"],
           R["weighted_se"], R["n"], R["hitters"])
    if sample != SURVIVORS:
        record("D step 14", outcome, sample, "minus the survivor slope", R["difference"],
               R["difference_se"], R["n"], R["hitters"])
for outcome in STEP14:
    value, se, n, hitters = step14(PAIRS[SURVIVORS], outcome, "ipw")
    D[(outcome, SURVIVORS)]["ipw"] = (value, se)
    record("D step 14", outcome, SURVIVORS,
           "per 10-pt cut in far-off chase rate, weighted by 1 / fitted chance of qualifying",
           value, se, n, hitters)
    leavers = PAIRS[REPORTED][~PAIRS[REPORTED]["qualified_2"]]
    value, se, n, hitters = step14(leavers, outcome)
    D[(outcome, "leavers")] = {"value": value, "se": se, "n": n}
    record("D step 14", outcome, f"leavers only, {REPORTED}",
           "per 10-pt cut in far-off chase rate", value, se, n, hitters)

# --------------------------------------------------
# E. STEP 16 BY FLOOR
# --------------------------------------------------

print("E. Step 16 by floor...")
pairs_file = COACHING / "leak_backtest_pairs_all.csv"
if not pairs_file.exists():
    raise SystemExit(f"{pairs_file.name} is missing: run step 16 first.")
leak = pd.read_csv(pairs_file, encoding="utf-8")
leak = leak[leak["kind"] == "season"].dropna(subset=["leak_excess_1", "leak_excess_2"])
second = T[KEY + ["plate_appearances", "opportunities", "season_share", "qualified"]].rename(
    columns={"game_year": "season_2"})
leak = leak.merge(second, on=["batter", "season_2"], how="left", validate="many_to_one")
if not (leak["qualified"].eq(True) == leak["qualified_2"]).all():
    raise SystemExit("leak_backtest_pairs_all.csv marks different second seasons as qualified "
                     "than the leaderboard does; rerun step 16.")
if not (leak["plate_appearances"] == leak["pa_2"]).all():
    raise SystemExit("leak_backtest_pairs_all.csv counts different second-season plate "
                     "appearances than the pitch file; rerun step 16.")
leak["qualified"] = leak["qualified"].eq(True)
LEAK = {}
for floor, pitch_floor in [(floor, True) for floor in FLOORS] + [(sv.REPORTED_FLOOR_PA, False)]:
    LEAK[sv.floor_label(floor, pitch_floor)] = leak[
        leak["qualified_2"] | sv.meets_floor(leak, floor, pitch_floor)].reset_index(drop=True)
if list(LEAK) != SAMPLES:
    raise SystemExit("Step 16's samples and the pair samples are not the same list.")
LEAK_OUTCOMES = {"offense_runs": ("Offense runs / 600 PA (xwOBA)", 1),
                 "woba_runs": ("Offense runs / 600 PA (wOBA)", 1),
                 "k_rate": ("Strikeout rate, points", 100),
                 "zone_swing_rate": ("Swings at strikes, points", 100)}
PER_CUT = "per 10-pt cut beyond expected"
PER_RUN = "per run of leak choices recovered"
CHASED_MORE = "group vs as expected: chased more than expected"
CUT_MORE = "group vs as expected: cut more than expected"


def with_fix(P):
    P = P.copy()
    slope, intercept = np.polyfit(P["leak_excess_1"], P["leak_excess_2"], 1)
    P["fix"] = P["leak_excess_2"] - (intercept + slope * P["leak_excess_1"])
    return P, slope, intercept


def step16(P):
    """Step 16's season tests on a set of pairs, the line refit on it.
    Returns {(measure, test): (value, se, n pairs, n hitters)}."""

    P, slope, intercept = with_fix(P)
    n, hitters = len(P), P["batter"].nunique()
    out = {("leak_excess", "carried over (slope)"): (slope, np.nan, n, hitters),
           ("leak_excess", "carried over (intercept)"): (intercept, np.nan, n, hitters),
           ("leak_excess", "first period mean"): (P["leak_excess_1"].mean(), np.nan, n, hitters),
           ("leak_excess", "second period mean"): (P["leak_excess_2"].mean(), np.nan, n, hitters)}
    for m in LEAK_OUTCOMES:
        Q = P[P["change_" + m].notna() & P[m + "_1"].notna()]
        for test, weights in ((PER_CUT, None),
                              (PER_CUT + ", weighted by pitches", Q["pitches_2"].to_numpy(float))):
            beta, se = lr.ols(Q["change_" + m], [Q["fix"], Q["leak_excess_1"], Q[m + "_1"]],
                              Q["batter"].to_numpy(), weights=weights)
            out[(m, test)] = (-0.1 * beta[1], 0.1 * se[1], len(Q), Q["batter"].nunique())
    Q = P.dropna(subset=["change_offense_runs", "change_leak_choices",
                         "leak_choices_per_600_1", "offense_runs_1"])
    beta, se = lr.ols(Q["change_offense_runs"],
                      [Q["change_leak_choices"], Q["leak_choices_per_600_1"], Q["offense_runs_1"]],
                      Q["batter"].to_numpy())
    out[("offense_runs", PER_RUN)] = (beta[1], se[1], len(Q), Q["batter"].nunique())
    group = np.select([P["fix"] <= -GROUP_CUTOFF, P["fix"] >= GROUP_CUTOFF],
                      ["cut", "chased"], "same")
    Q = P.assign(group=group).dropna(subset=["change_offense_runs", "offense_runs_1"])
    dummies = [(Q["group"] == g).astype(float) for g in ("cut", "chased")]
    beta, se = lr.ols(Q["change_offense_runs"], dummies + [Q["leak_excess_1"], Q["offense_runs_1"]],
                      Q["batter"].to_numpy())
    for k, test in enumerate((CUT_MORE, CHASED_MORE), start=1):
        G = Q[Q["group"] == ("cut", "chased")[k - 1]]
        out[("offense_runs", test)] = (beta[k], se[k], len(G), G["batter"].nunique())
    return out


BOOTSTRAPPED16 = [("offense_runs", PER_CUT), ("woba_runs", PER_CUT), ("offense_runs", PER_RUN),
                  ("offense_runs", CHASED_MORE), ("offense_runs", CUT_MORE),
                  ("leak_excess", "carried over (slope)"),
                  ("leak_excess", "carried over (intercept)")]


def step16_point(P):
    """The BOOTSTRAPPED16 numbers of step16() alone, in that order, on a
    frame or on arrays (for the bootstrap)."""

    first, second = np.asarray(P["leak_excess_1"], float), np.asarray(P["leak_excess_2"], float)
    slope, intercept = np.polyfit(first, second, 1)
    fix = second - (intercept + slope * first)
    out = []
    for m in ("offense_runs", "woba_runs"):
        change, level = np.asarray(P["change_" + m], float), np.asarray(P[m + "_1"], float)
        ok = np.isfinite(change) & np.isfinite(level)
        out.append(-0.1 * coefficient(change[ok], [fix[ok], first[ok], level[ok]])[1])
    # rows with a missing value are dropped test by test, as step16() drops them
    change = np.asarray(P["change_offense_runs"], float)
    level = np.asarray(P["offense_runs_1"], float)
    choices = np.asarray(P["change_leak_choices"], float)
    choices_level = np.asarray(P["leak_choices_per_600_1"], float)
    ok = (np.isfinite(change) & np.isfinite(level) & np.isfinite(choices)
          & np.isfinite(choices_level))
    out.append(coefficient(change[ok], [choices[ok], choices_level[ok], level[ok]])[1])
    ok = np.isfinite(change) & np.isfinite(level)
    groups = coefficient(change[ok], [(fix[ok] <= -GROUP_CUTOFF).astype(float),
                                      (fix[ok] >= GROUP_CUTOFF).astype(float), first[ok],
                                      level[ok]])
    return out + [groups[2], groups[1], slope, intercept]


# reproduce step 16's summary on the survivor pairs, or stop
backtest = pd.read_csv(COACHING / "leak_backtest_summary.csv", encoding="utf-8")
backtest = backtest[backtest["pair_kind"] == "season"].set_index(["measure", "test"])
survivors16 = step16(LEAK[SURVIVORS])
for (measure, test), (value, se, n, hitters) in survivors16.items():
    committed = backtest.loc[(measure, test)]
    hold(f"step 16 {measure}, {test}", value, committed["value"], sv.SUMMARY_TOLERANCE)
    if np.isfinite(se):
        hold(f"step 16 {measure}, {test} (SE)", se, committed["se"], sv.SUMMARY_TOLERANCE)
    if n != int(committed["n_pairs"]):
        stop(f"step 16 {measure}, {test} (pairs)", n, int(committed["n_pairs"]), 0)
print(f"   step 16's season rows: reproduced to {sv.SUMMARY_TOLERANCE:g} "
      f"({len(LEAK[SURVIVORS])} pairs)")

LEAK_COLUMNS = (["batter", "leak_excess_1", "leak_excess_2", "change_leak_choices",
                 "leak_choices_per_600_1"]
                + [c for m in ("offense_runs", "woba_runs") for c in ("change_" + m, m + "_1")])
step16_draws = sv.bootstrap_by_hitter(
    {s: P[LEAK_COLUMNS] for s, P in LEAK.items()},
    lambda f: [v for s in SAMPLES for v in step16_point(f[s])])
for k, key in enumerate(BOOTSTRAPPED16):     # the two routes to one number must agree
    hold(f"step 16 {key[0]}, {key[1]} (bootstrap statistic against the clustered fit)",
         step16_point(LEAK[SURVIVORS])[k], survivors16[key][0], sv.REPRODUCE_TOLERANCE)
E = {}
for i, sample in enumerate(SAMPLES):
    result = step16(LEAK[sample])
    for key, (value, se, n, hitters) in result.items():
        E[key + (sample,)] = {"value": value, "se": se, "n": n, "hitters": hitters}
        record("E step 16", key[0], sample, key[1], value, se, n, hitters)
    for k, key in enumerate(BOOTSTRAPPED16):
        E[key + (sample,)]["draws"] = step16_draws[:, i * len(BOOTSTRAPPED16) + k]
for sample in SAMPLES[1:]:
    for key in BOOTSTRAPPED16:
        R, base = E[key + (sample,)], E[key + (SURVIVORS,)]
        R["difference"] = R["value"] - base["value"]
        R["difference_se"] = (R["draws"] - base["draws"]).std(ddof=1)
        record("E step 16", key[0], sample, key[1] + ", minus the survivor value",
               R["difference"], R["difference_se"], R["n"], R["hitters"])

# how much the reported floor's numbers hang on a few pairs: the same floor in
# plate appearances alone, without the off-zone pitch floor beside it (the
# PA_ONLY sample, recorded with the others above)
PA_ONLY16 = {key[:2]: (R["value"], R["se"], R["n"], R["hitters"])
             for key, R in E.items() if key[2] == PA_ONLY}

# the survivor line, scored on the leavers it never saw
_, line_slope, line_intercept = with_fix(LEAK[SURVIVORS])
LEAVERS16 = {}
for label, G in (("all leavers in the file", leak[~leak["qualified_2"]]),
                 (f"leavers, {REPORTED}", LEAK[REPORTED][~LEAK[REPORTED]["qualified_2"]]),
                 ("stayers", LEAK[SURVIVORS])):
    predicted = line_intercept + line_slope * G["leak_excess_1"]
    miss = G["leak_excess_2"] - predicted
    calibration = np.polyfit(predicted, G["leak_excess_2"], 1)[0]
    level, level_se, _ = clustered_mean(miss, G["batter"])        # SE clustered by hitter
    LEAVERS16[label] = {"n": len(G), "level": level, "level_se": level_se,
                        "slope": calibration, "offense": G["change_offense_runs"].mean()}
    record("E step 16", "leak_excess", label, "survivor line: actual minus predicted",
           level, level_se, len(G), G["batter"].nunique())
    record("E step 16", "leak_excess", label, "survivor line: calibration slope", calibration,
           n_pairs=len(G), n_hitters=G["batter"].nunique())
    record("E step 16", "offense_runs", label, "mean change", G["change_offense_runs"].mean(),
           n_pairs=len(G), n_hitters=G["batter"].nunique())

# --------------------------------------------------
# F. STEP 09 BY FLOOR, AND TRIMMING BOUNDS
# --------------------------------------------------

print("F. Step 09 by floor...")
step09_frames = {s: P[["batter", "season_1", "xwoba_1", "xwoba_2", "chase_rate_1",
                       "xchase_plus_1"]] for s, P in PAIRS.items()}
step09_draws = sv.bootstrap_by_hitter(step09_frames,
                                      lambda f: [step09_point(f[s]) for s in SAMPLES])
NEXT = {}
for i, sample in enumerate(SAMPLES):
    value, se, r, n = step09(PAIRS[sample])
    weighted = step09(PAIRS[sample], "plate_appearances_2")
    NEXT[sample] = {"value": value, "se": se, "r": r, "n": n, "weighted": weighted[0],
                    "weighted_se": weighted[1], "draws": step09_draws[:, i]}
    hitters = PAIRS[sample]["batter"].nunique()
    record("F step 09", "next-season xwOBA", sample, "r with first-season xChase+", r,
           n_pairs=n, n_hitters=hitters)
    record("F step 09", "next-season xwOBA", sample,
           "xwOBA points per 10 points of xChase+, beyond xwOBA and chase rate", value, se, n,
           hitters)
    record("F step 09", "next-season xwOBA", sample,
           "xwOBA points per 10 points of xChase+, weighted by second-season PA", weighted[0],
           weighted[1], n, hitters)
for sample in SAMPLES[1:]:
    NEXT[sample]["difference_se"] = (NEXT[sample]["draws"] - NEXT[SURVIVORS]["draws"]).std(ddof=1)
    record("F step 09", "next-season xwOBA", sample, "minus the survivor coefficient",
           NEXT[sample]["value"] - NEXT[SURVIVORS]["value"], NEXT[sample]["difference_se"],
           NEXT[sample]["n"])

F["third"] = F.groupby("game_year")["xchase_plus"].transform(
    lambda s: pd.qcut(s, 3, labels=False))
LEE = []
top, bottom = F[F["third"] == 2], F[F["third"] == 0]
first_gap = 1000 * (top["xwoba"].mean() - bottom["xwoba"].mean())
record("F step 09", "xwOBA, top minus bottom third of xChase+", "first season", "gap, points",
       first_gap, n_pairs=len(top) + len(bottom))
for label, column in ((SURVIVORS, "stay"), (REPORTED, f"observed_{sv.REPORTED_FLOOR_PA}"),
                      (low, f"observed_{sv.MIN_PA_ANY}")):
    seen_top = top[top[column] & top["xwoba_2"].notna()]
    seen_bottom = bottom[bottom[column] & bottom["xwoba_2"].notna()]
    share_top, share_bottom = len(seen_top) / len(top), len(seen_bottom) / len(bottom)
    naive, lower, upper, trimmed = sv.lee_bounds(seen_top["xwoba_2"], seen_bottom["xwoba_2"],
                                                 share_top, share_bottom)
    LEE.append((label, share_top, share_bottom, 1000 * naive, 1000 * lower, 1000 * upper, trimmed))
    for statistic, v in (("share observed, top third", share_top),
                         ("share observed, bottom third", share_bottom),
                         ("next-season gap, points", 1000 * naive),
                         ("Lee lower bound, points", 1000 * lower),
                         ("Lee upper bound, points", 1000 * upper)):
        record("F step 09", "xwOBA, top minus bottom third of xChase+", label, statistic, v,
               n_pairs=len(seen_top) + len(seen_bottom))

# --------------------------------------------------
# G. THE RULE
# --------------------------------------------------

print("G. The rule...")


def governed_at(wide):
    """{governed name: (survivor value, wider value, bootstrap SE of the
    difference, survivor SE, wider SE)} with `wide` as the wider sample."""

    def from_repeat(name):
        a, b = REPEAT[(name, SURVIVORS)], REPEAT[(name, wide)]
        return a["r_true"], b["r_true"], b["r_true_difference_se"], a["r_true_se"], b["r_true_se"]

    def from_step14(outcome):
        a, b = D[(outcome, SURVIVORS)], D[(outcome, wide)]
        k = STEP14[outcome][1]        # xwOBA in points, rates in percentage points
        return a["value"] * k, b["value"] * k, b["difference_se"] * k, a["se"] * k, b["se"] * k

    def from_step16(measure, test):
        a, b = E[(measure, test, SURVIVORS)], E[(measure, test, wide)]
        return a["value"], b["value"], b["difference_se"], a["se"], b["se"]

    return {
        "repeat: xChase+": from_repeat("xchase_plus"),
        "repeat: chase rate": from_repeat("chase_rate"),
        "repeat: xChase+ beyond chase rate": from_repeat("beyond_chase_rate"),
        "repeat: Chase+": from_repeat("chase_plus"),
        "payoff: step 14, xwOBA per 10-point cut in far-off chase rate": from_step14("xwoba"),
        "payoff: step 14, strikeout rate per 10-point cut in far-off chase rate":
            from_step14("k_rate"),
        "payoff: step 14, swings at strikes per 10-point cut in far-off chase rate":
            from_step14("zone_swing_rate"),
        "payoff: step 16, offense runs (xwOBA) per 10-point cut beyond expected":
            from_step16("offense_runs", PER_CUT),
        "payoff: step 16, offense runs (wOBA) per 10-point cut beyond expected":
            from_step16("woba_runs", PER_CUT),
        "payoff: step 16, offense runs per run of leak choices recovered":
            from_step16("offense_runs", PER_RUN),
        "payoff: step 16, chased more than expected against as expected":
            from_step16("offense_runs", CHASED_MORE),
        "null: step 09, next-season xwOBA per 10 points of xChase+":
            (NEXT[SURVIVORS]["value"], NEXT[wide]["value"], NEXT[wide]["difference_se"],
             NEXT[SURVIVORS]["se"], NEXT[wide]["se"]),
        "null: step 16, cut more than expected against as expected":
            from_step16("offense_runs", CUT_MORE),
    }


def read_rule(wide, binding):
    """The rule with `wide` as the wider sample: one tuple per governed
    number (name, survivor, wider, difference, SE of the difference,
    survivor SE, wider SE, verdict, reason). At the reported floor
    (binding) a number the rule cannot be read for stops the run; at any
    other floor it is recorded as not defined."""

    values = governed_at(wide)
    if set(values) != {name for name, _ in sv.GOVERNED}:
        raise SystemExit("survivorship.GOVERNED and this script's governed numbers have "
                         "drifted apart.")
    out = []
    for name, tolerance in sv.GOVERNED:
        survivor, wider, se_difference, survivor_se, wider_se = values[name]
        try:
            verdict, reason = sv.apply_rule(name, tolerance, survivor, wider, se_difference,
                                            survivor_se, wider_se)
        except ValueError as problem:
            if binding:
                raise SystemExit(str(problem))
            verdict, reason = "not defined", str(problem)
        out.append((name, survivor, wider, wider - survivor, se_difference, survivor_se,
                    wider_se, verdict, reason))
    return out


# the rule itself: read at the reported floor
RULE = read_rule(REPORTED, binding=True)
VERDICTS = [(name, a, b, d, se, verdict, reason)
            for name, a, b, d, se, _, _, verdict, reason in RULE]
# and at every other floor, for information: the choice of floor is a
# convention, and what the rule says depends on it
RULE_FLOORS = [sv.floor_label(200), sv.floor_label(150), REPORTED, PA_ONLY, sv.floor_label(50),
               sv.floor_label(20)]
if sorted(RULE_FLOORS) != sorted(SAMPLES[1:]):
    raise SystemExit("The floors the rule is read at and the samples have drifted apart.")
BY_FLOOR = {sample: RULE if sample == REPORTED else read_rule(sample, binding=False)
            for sample in RULE_FLOORS}
VERDICT_AT_REPORTED = f"verdict (1 = {sv.STAYS}, 0 = {sv.MOVES})"
VERDICT_ELSEWHERE = f"the rule read at this floor, for information (1 = {sv.STAYS}, 0 = moves)"
for sample, verdicts in BY_FLOOR.items():
    for name, survivor, wider, difference, se_difference, survivor_se, wider_se, verdict, _ \
            in verdicts:
        if sample == REPORTED:
            record("G rule", name, SURVIVORS, "value", survivor, survivor_se)
        record("G rule", name, sample, "value", wider, wider_se)
        record("G rule", name, sample, "difference from the survivor value", difference,
               se_difference)
        record("G rule", name, sample,
               VERDICT_AT_REPORTED if sample == REPORTED else VERDICT_ELSEWHERE,
               {sv.STAYS: 1.0, sv.MOVES: 0.0}.get(verdict, np.nan))
MOVES_AT = {sample: [(name, reason) for name, *_, verdict, reason in verdicts
                     if verdict == sv.MOVES] for sample, verdicts in BY_FLOOR.items()}

# Which side of the survivor value a wider-sample value has to fall on for
# the survivor number to be the flattering one: a lower correlation, a
# smaller gain, a larger cost. Signed as the numbers are: the strikeout
# slope and the chased-more loss are negative when they favour the advice
# (weaker = higher), the cost in swings at strikes is negative too
# (a larger cost = lower). A null has no flattering side.
FLATTERING_SIDE = {
    "repeat: xChase+": "lower", "repeat: chase rate": "lower",
    "repeat: xChase+ beyond chase rate": "lower", "repeat: Chase+": "lower",
    "payoff: step 14, xwOBA per 10-point cut in far-off chase rate": "lower",
    "payoff: step 14, strikeout rate per 10-point cut in far-off chase rate": "higher",
    "payoff: step 14, swings at strikes per 10-point cut in far-off chase rate": "lower",
    "payoff: step 16, offense runs (xwOBA) per 10-point cut beyond expected": "lower",
    "payoff: step 16, offense runs (wOBA) per 10-point cut beyond expected": "lower",
    "payoff: step 16, offense runs per run of leak choices recovered": "lower",
    "payoff: step 16, chased more than expected against as expected": "higher",
}
if set(FLATTERING_SIDE) != {name for name, _ in sv.GOVERNED if not name.startswith("null")}:
    raise SystemExit("FLATTERING_SIDE and survivorship.GOVERNED have drifted apart.")


def flatters(name, difference):
    """True when the wider value is on the side that makes the survivor
    number the flattering one."""

    side = FLATTERING_SIDE.get(name)
    return (side == "lower" and difference < 0) or (side == "higher" and difference > 0)
RULE_BINDS = max(SEASONS) >= sv.RULE_BINDS_FROM

# --------------------------------------------------
# H. THE FROZEN FILES: HITTERS WHO DID NOT QUALIFY THE NEXT SEASON
# --------------------------------------------------

print("H. Frozen files...")
QUALIFIED = set(map(tuple, T.loc[T["qualified"], KEY].to_numpy()))


def frozen_file(season):
    """
    One frozen prediction file scored as step 20 scores its level, for the
    hitters step 20 scores (qualified the next season) and for the ones it
    leaves out. Returns None when the next season is not in the data, a
    string when the file can't be scored, else {group: numbers}.
    """

    frozen = pd.read_csv(COACHING / f"leak_predictions_{season}.csv", encoding="utf-8")
    following = season + 1
    if following not in SEASONS_IN_DATA:
        return None
    hitters = frozen[(frozen["row"] == "hitter") & (frozen["leaks"] > 0)].set_index("batter")
    cells_frozen = frozen[frozen["row"] != "hitter"][["batter"] + lr.LEAK_CELL]
    wanted = [("game_year", "in", [season, following])]
    base = pd.read_parquet(CLEAN / "baseline_chase_pitches.parquet", filters=wanted,
                           columns=KEYS + ["pitch_type", "plate_x_batter", "plate_z_normalized",
                                           "sz_top", "sz_bot"])
    costs = pd.read_parquet(CLEAN / "xchase_costs_by_pitch.parquet", filters=wanted,
                            columns=KEYS + ["balls", "strikes", "count_state", "distance_bucket",
                                            "is_chase"])
    df = costs.merge(base, on=KEYS, how="left", validate="one_to_one")
    df = df[df["plate_x_batter"].notna() & df["plate_z_normalized"].notna()]
    parts = [lr.add_labels(g.copy(), float((g["sz_top"] - g["sz_bot"]).mean()))
             for _, g in df.groupby("game_year")]
    df = pd.concat(parts, ignore_index=True)
    df["e"] = df.groupby(lr.BACKTEST_LEAGUE_CELL)["is_chase"].transform("mean")
    at = ["batter"] + lr.LEAK_CELL
    cells = {s: df[df["game_year"] == s].groupby(at).agg(
        n=("is_chase", "size"), chases=("is_chase", "sum"), expected=("e", "sum"))
        for s in (season, following)}
    lk = (cells_frozen.join(cells[season].add_suffix("_1"), on=at)
          .join(cells[following].add_suffix("_2"), on=at))
    for c in ("n_2", "chases_2", "expected_2"):
        lk[c] = lk[c].fillna(0.0)
    g = lk.groupby("batter").agg(pitches_1=("n_1", "sum"), chases_1=("chases_1", "sum"),
                                 pitches_2=("n_2", "sum"), chases_2=("chases_2", "sum"),
                                 expected_2=("expected_2", "sum"))
    g = g.loc[g.index.isin(hitters.index)]
    then = hitters.loc[g.index]
    if ((g["pitches_1"] != then[f"pitches_{season}"])
            | (g["chases_1"] != then[f"chases_{season}"])).any():
        return "its frozen cells count different pitches today than when it was frozen"
    g["predicted_2"] = then[f"predicted_excess_{following}"]
    g["excess_2"] = (g["chases_2"] - g["expected_2"]) / g["pitches_2"].where(g["pitches_2"] > 0)
    g["qualified_next"] = [(b, following) in QUALIFIED for b in g.index]
    scored = g[g["pitches_2"] >= FROZEN_MIN_PITCHES].dropna(subset=["excess_2", "predicted_2"])
    out = {"frozen hitters with leaks": len(g)}
    for label, S in (("qualified the next season (step 20's sample)", scored[scored["qualified_next"]]),
                     ("did not qualify the next season", scored[~scored["qualified_next"]])):
        miss = S["excess_2"] - S["predicted_2"]
        numbers = {"n": len(S), "level": miss.mean(),
                   "level_se": miss.std(ddof=1) / np.sqrt(len(S)) if len(S) > 1 else np.nan,
                   "slope": np.nan, "slope_se": np.nan}
        if len(S) >= 5:
            beta, se = lr.ols(S["excess_2"], [S["predicted_2"]], S.index.to_numpy())
            numbers["slope"], numbers["slope_se"] = beta[1], se[1]
        out[label] = numbers
    return out


FROZEN = []
for path in sorted(COACHING.glob("leak_predictions_20??.csv")):
    season = int(path.stem[-4:])
    result = frozen_file(season)
    sample = f"{season} file on {season + 1}"
    if result is None:
        FROZEN.append((season, "not yet", None))
        record("H frozen files", "leak_excess", sample,
               "not scored: the next season is not in the data", np.nan)
        continue
    if isinstance(result, str):
        FROZEN.append((season, result, None))
        record("H frozen files", "leak_excess", sample, "not scored: " + result, np.nan)
        continue
    # step 20's own level for this file, where it has been scored: reproduce or stop
    scores_file = COACHING / f"leak_scores_summary_{season + 1}.csv"
    checked = "step 20 has not scored it"
    if scores_file.exists():
        scores = pd.read_csv(scores_file, encoding="utf-8")
        scores = scores[(scores["group"] == "all") & (scores["measure"] == "leak_excess")
                        & (scores["test"] == "actual minus predicted")].iloc[0]
        mine = result["qualified the next season (step 20's sample)"]
        hold(f"step 20's level for the {season} file", mine["level"], scores["value"],
             sv.SUMMARY_TOLERANCE)
        if mine["n"] != int(scores["n_hitters"]):
            stop(f"step 20's scored hitters for the {season} file", mine["n"],
                 int(scores["n_hitters"]), 0)
        checked = "matches step 20"
    FROZEN.append((season, checked, result))
    for label in list(result)[1:]:
        numbers = result[label]
        record("H frozen files", "leak_excess", f"{sample}: {label}", "actual minus predicted",
               numbers["level"], numbers["level_se"], n_hitters=numbers["n"])
        record("H frozen files", "leak_excess", f"{sample}: {label}", "calibration slope",
               numbers["slope"], numbers["slope_se"], n_hitters=numbers["n"])
left_out = [r["did not qualify the next season"] for _, _, r in FROZEN if r]
frozen_hitters = int(sum(r["n"] for r in left_out))

# --------------------------------------------------
# Y. THE VARIANT YARDSTICK, ON THE PITCH-GROUP BASELINE
# --------------------------------------------------

print("Y. The variant yardstick on the pitch-group baseline...")
pitch_group = sv.all_hitter_seasons(PROJECT_DIR, True, runs_saved_column="runs_saved_pitch_group",
                                    plate_appearances=plate_appearances)
board = pd.read_csv(XCHASE / "chase_cost_leaderboard_by_season.csv", encoding="utf-8")
check = board.merge(pitch_group, on=KEY)
hold("the pitch-group baseline's unshrunk xChase+ (largest gap)",
     (check["xchase_plus_pitch_group_raw"] - check["plus_raw"]).abs().max(), 0.0,
     sv.REPRODUCE_TOLERANCE)
yardstick_lines = yardstick(pitch_group, "pitch-group baseline", "Y variant yardstick")
Y = pd.DataFrame(rows)
Y = Y[Y["section"] == "Y variant yardstick"].set_index(["measure", "sample", "statistic"])["value"]

# --------------------------------------------------
# WRITE
# --------------------------------------------------

# Line endings are written as "\n" on every machine (the project is also
# run on a Windows PC), so a rerun there does not rewrite every line.
table = pd.DataFrame(rows)
table.to_csv(XCHASE / "survivorship.csv", index=False, float_format="%.8f", encoding="utf-8",
             lineterminator="\n")

F["season_2"] = F["game_year"] + 1
keep = F.rename(columns={
    "game_year": "season_1", "plate_appearances": "plate_appearances_1",
    "xchase_plus": "xchase_plus_1", "xchase_plus_raw": "xchase_plus_raw_1",
    "chase_rate": "chase_rate_1", "xwoba": "xwoba_1"})
keep = keep[["player", "batter", "season_1", "season_2", "plate_appearances_1", "xchase_plus_1",
             "xchase_plus_raw_1", "chase_rate_1", "xwoba_1", "plate_appearances_2",
             "opportunities_2", "fate", "chance_of_qualifying", "xchase_plus_raw_2",
             "xchase_plus_se_2", "chase_rate_2", "xwoba_2"]]
keep.sort_values(["season_1", "player", "batter"]).to_csv(
    XCHASE / "survivorship_pairs.csv", index=False, float_format="%.4f", encoding="utf-8",
    lineterminator="\n")

# --------------------------------------------------
# REPORT
# --------------------------------------------------


def pm(value, se, digits=2, signed=True):
    sign = "+" if signed else ""
    return f"{value:{sign}.{digits}f} ± {se:.{digits}f}"


def fell_or_rose(value, digits=1):
    """'fell 1.2' or 'rose 1.2': the word follows the sign, the number is
    the size."""
    size = f"{abs(value):.{digits}f}"
    if float(size) == 0:
        return f"moved {size}"
    return f"{'fell' if value < 0 else 'rose'} {size}"


def in_se(difference, se):
    """|difference| in standard errors, to two decimals, or to as many as
    it takes to show which side of the rule's threshold it is on."""

    ratio = abs(difference) / se
    digits = 2
    while (round(ratio, digits) == sv.RULE_STANDARD_ERRORS and ratio != sv.RULE_STANDARD_ERRORS
           and digits < 6):
        digits += 1
    return f"{ratio:.{digits}f}"


def md_table(header, body):
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join(["---"] + ["---:"] * (len(header) - 1)) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    return "\n".join(lines)


total = attrition[-1][2]
largest_r_change = max(abs(REPEAT[(name, REPORTED)]["r_difference"]) for name in MEASURES)
def short(name):
    """A governed number's name without its kind."""

    return name.split(": ", 1)[1]


moved = [short(name) for name, _ in MOVES_AT[REPORTED]]
N_GOVERNED = len(sv.GOVERNED)
OTHER_FLOORS = [sample for sample in RULE_FLOORS if sample != REPORTED]
moves_elsewhere = [len(MOVES_AT[sample]) for sample in OTHER_FLOORS]
at_floor = f"At the reported floor of {sv.REPORTED_FLOOR_PA} PA "
rule_sentence = (at_floor + "no governed number moves by more than the rule allows."
                 if not moved else
                 at_floor + "these move enough, by the rule, to be quoted from the wider sample "
                 "first: " + "; ".join(moved) + ".")
if max(moves_elsewhere) == 0:
    floor_sentence = "The same holds read at every other floor."
elif min(moves_elsewhere) == max(moves_elsewhere):
    floor_sentence = (f"That reading depends on the floor: at each of the other floors "
                      f"{moves_elsewhere[0]} of the {N_GOVERNED} would move.")
else:
    floor_sentence = (f"That reading depends on the floor: at the other floors "
                      f"{min(moves_elsewhere)} to {max(moves_elsewhere)} of the {N_GOVERNED} "
                      "would move.")
headline_sentence = ("The survivor numbers stay the headline, for the reasons in the last section."
                     if not moved else
                     "The other survivor numbers stay the headline, for the reasons in the last "
                     "section.")
under = {floor: (F["plate_appearances_2"] < floor).mean() for floor in sv.SECOND_SEASON_FLOORS_PA}
batted_again = N_DROP - int(total["no PA"])
outside = {floor: 1 - F[f"observed_{floor}"].mean() for floor in sv.SECOND_SEASON_FLOORS_PA}
n_wide = len(PAIRS[REPORTED])
per_pair_wide = REPEAT[("xchase_plus", REPORTED)]["n"]
per_pair_survivors = REPEAT[("xchase_plus", SURVIVORS)]["n"]
# unshrunk, like the second-season change it is set beside
xgap = next(g for g in gap_table if g[0] == "xChase+ (unshrunk)")
wgap = next(g for g in gap_table if g[0] == "xwOBA")
pgap = next(g for g in gap_table if g[0] == "Plate appearances")
cgap = next(g for g in gap_table if g[0] == "Chase rate, %")
alone = dict(logit_table[0][1])["z_xchase_plus"]
given = dict(logit_table[3][1])["z_xchase_plus"]
rate_alone = dict(logit_table[1][1])["z_chase_rate"]
rate_given = dict(logit_table[4][1])["z_chase_rate"]
cut_short = next(r for r in change_table if r[0] == "100-199 PA")
stayed = next(r for r in change_table if r[0] == "qualified")
left = next(r for r in change_table if r[0].startswith("all leavers"))
beyond_interval = REPEAT[("beyond_chase_rate", SURVIVORS)]["r_true_interval"]

md = []
md.append("# Survivorship: who drops out between seasons, and what the tests say with them back")
md.append(
    f"From `scripts/24_check_survivorship.py`, seasons {SEASONS[0]}-{SEASONS[-1]} "
    f"({len(FIRST_SEASONS)} back-to-back pairs). A diagnostic beside the survivor numbers, which "
    "stay the headline. Every year-to-year test in the README pairs hitters qualified in both "
    "seasons. This rebuilds every hitter-season from the priced pitches (step 04's arithmetic, "
    "matching both leaderboards to 1e-9), first reproduces each committed survivor number or "
    "stops, and then reruns each test with the second season open to hitters who did not "
    "qualify. Every number here is in `survivorship.csv`; each first-season qualifier and where "
    "he went is in `survivorship_pairs.csv`.")
md.append("## The finding")
md.append(
    f"{N_DROP} of {N_FIRST:,} first-season qualifiers ({N_DROP / N_FIRST:.0%}) do not qualify "
    f"the next season. {batted_again} of them ({batted_again / N_DROP:.0%}) batted again. They "
    f"were {abs(xgap[5]):.2f} SD lower in unshrunk xChase+ and {abs(wgap[5]):.2f} SD lower in xwOBA to "
    f"begin with, and in the season they lost the job the xChase+ of those who still batted "
    f"({N_LEAVERS_SEEN} of the {N_DROP} had {sv.MIN_PA_ANY} or more PA) fell a further "
    f"{abs(change_gap['change_xchase_plus_raw'][0]):.1f} ± "
    f"{change_gap['change_xchase_plus_raw'][1]:.1f} points against the stayers'. "
    + says(xgap[3] < -2 * xgap[4] and change_gap["change_xchase_plus_raw"][0]
           < -2 * change_gap["change_xchase_plus_raw"][1],
           "So the pairs do leave out hitters who chased more and lost playing time.")
    + " Putting back the ones with "
    f"{sv.REPORTED_FLOOR_PA} PA the next season ({per_pair_wide:.0f} hitters a pair instead of "
    f"{per_pair_survivors:.0f}) moves the repeat correlations by at most {largest_r_change:.3f}"
    f". Step 14's xwOBA gain per 10-point cut goes from "
    f"{D[('xwoba', SURVIVORS)]['value'] * 1000:+.1f} to "
    f"{D[('xwoba', REPORTED)]['value'] * 1000:+.1f} points (a difference of "
    f"{pm(D[('xwoba', REPORTED)]['difference'] * 1000, D[('xwoba', REPORTED)]['difference_se'] * 1000, 1)}"
    f") and step 16's offense payoff from {E[('offense_runs', PER_CUT, SURVIVORS)]['value']:+.2f} "
    f"to {E[('offense_runs', PER_CUT, REPORTED)]['value']:+.2f} runs ("
    f"{pm(E[('offense_runs', PER_CUT, REPORTED)]['difference'], E[('offense_runs', PER_CUT, REPORTED)]['difference_se'])}"
    f"). {rule_sentence} {floor_sentence} {headline_sentence}")
md.append("## Who drops, and where they go")
md.append(md_table(
    ["Pair", "First-season qualifiers", "Qualify next", "Drop", "200+ PA, not qualified",
     "100-199 PA", "1-99 PA", "No PA"],
    [(label, f"{n:,}", counts["qualified"],
      f"{n - counts['qualified']} ({(n - counts['qualified']) / n:.0%})",
      counts["200+ PA, not qualified"], counts["100-199 PA"], counts["1-99 PA"], counts["no PA"])
     for label, n, counts in attrition]))
md.append(
    "Share of first-season qualifiers outside the sample at each second-season floor (PA and "
    "twice that in off-zone pitches): "
    + ", ".join(f"{floor} PA {outside[floor]:.1%}" for floor in sv.SECOND_SEASON_FLOORS_PA)
    + f". At the reported floor of {sv.REPORTED_FLOOR_PA} PA, "
    f"{under[sv.REPORTED_FLOOR_PA]:.0%} had fewer plate appearances than that and "
    f"{outside[sv.REPORTED_FLOOR_PA]:.0%} are outside the sample once the pitch floor is applied "
    "too. They cannot be checked.")
md.append("## How the leavers differed in the first season")
md.append(md_table(
    ["First-season number", f"Stayers ({N_STAY})", f"Leavers ({N_DROP})", "Leavers minus stayers",
     "In within-season SD"],
    [(label, f"{a:.3f}" if label == "xwOBA" else f"{a:.1f}",
      f"{b:.3f}" if label == "xwOBA" else f"{b:.1f}",
      pm(d, se, 3) if label == "xwOBA" else pm(d, se, 1),
      "" if np.isnan(z) else f"{z:+.2f}") for label, a, b, d, se, z in gap_table]))
md.append(f"Standard errors clustered by hitter (the {N_FIRST:,} first seasons are "
          f"{F['batter'].nunique()} hitters). Share who drop, by first-season quintile within "
          "the season (lowest first): "
          + "; ".join(f"{label} " + ", ".join(f"{v:.0%}" for v in shares)
                      for label, shares in quintile_table.items()) + ".")
md.append("## What happened in the season they lost the job")
md.append(md_table(
    ["Next season", "Hitters", "xChase+ (unshrunk)", "Chase rate, points",
     "Far-off chase rate, points", "xwOBA, points"],
    [(row[0], row[1], pm(row[2], row[3], 1), pm(row[4], row[5], 1), pm(row[6], row[7], 1),
      pm(row[8], row[9], 0)) for row in change_table]))
md.append(
    f"Second season minus first, for every first-season qualifier with {sv.MIN_PA_ANY} or more PA the "
    f"next season: {N_LEAVERS_SEEN} of the {N_DROP} leavers, so the "
    f"{N_DROP - N_LEAVERS_SEEN} with fewer or none are not in this table. Standard errors "
    "clustered by hitter. "
    + says(left[2] < 0 and xgap[3] < 0,
           "A group that starts below average should drift up by regression to the mean; the "
           "leavers went down.")
    + f" Their xChase+ fell {abs(change_gap['change_xchase_plus_raw'][0]):.1f} ± "
    f"{change_gap['change_xchase_plus_raw'][1]:.1f} points more than the stayers' and their "
    f"xwOBA {abs(change_gap['change_xwoba'][0]):.0f} ± {change_gap['change_xwoba'][1]:.0f} "
    f"points more. Weighted by plate appearances, the leavers went from "
    f"{pooled[('leavers', 1)]:.1f} to {pooled[('leavers', 2)]:.1f} and the stayers from "
    f"{pooled[('stayers', 1)]:.1f} to {pooled[('stayers', 2)]:.1f}. The hitters whose next "
    f"season ended at 100-199 PA lost {abs(cut_short[8]):.0f} points of xwOBA and "
    f"{abs(cut_short[2]):.1f} of xChase+: "
    + says(cut_short[8] < stayed[8] - 2 * np.hypot(cut_short[9], stayed[9])
           and cut_short[2] < stayed[2] - 2 * np.hypot(cut_short[3], stayed[3]),
           "those seasons were cut short after a bad stretch, which is why the wider samples "
           "below are not an unselected truth either."))
md.append("## Who qualifies again (logit)")
logit_columns = ["z_xchase_plus", "z_chase_rate", "z_plate_appearances", "z_xwoba",
                 "qualified_before"]
md.append(md_table(
    ["Predictors", "xChase+", "Chase rate", "PA", "xwOBA", "Qualified the season before", "AUC"],
    [(label, *[pm(*coefficients[c]) if c in coefficients else "" for c in logit_columns],
      f"{area:.2f}") for label, coefficients, area in logit_table]))
md.append(
    "Coefficients per within-season SD, season dummies in every model, standard errors "
    "clustered by hitter. Two questions, two answers. "
    + says(alone[0] > 2 * alone[1], "Does a low xChase+ go with losing the job? Yes")
    + f": {pm(*alone)} on its own (chase rate {pm(*rate_alone)}). "
    + says(abs(given[0]) < 2 * given[1],
           "Does xChase+ say anything about who drops that playing time and xwOBA do not "
           "already say? No")
    + f": {pm(*given)} with both in the model (chase rate {pm(*rate_given)}). The second answer "
    "over-controls if read as \"chasing does not cost jobs\": xwOBA is downstream of swing "
    "decisions, so holding it fixed removes the path the question is about.")

md.append("## Does it repeat, with the leavers back?")
repeat_rows = []
for name, (_, _, label) in MEASURES.items():
    for sample in SHOWN:
        R = REPEAT[(name, sample)]
        true = "not defined" if np.isnan(R["r_true"]) else f"{R['r_true']:.2f}"
        repeat_rows.append((label if sample == SURVIVORS else "", sample, f"{R['n']:.0f}",
                            f"{R['r']:.3f}", f"{R['r_weighted']:.3f}", true,
                            f"{R['reliability_1']:.2f}", f"{R['reliability_2']:.2f}"))
md.append(md_table(["Measure", "Second season", "Hitters / pair", "r",
                    "r, weighted by second-season pitches", "r true",
                    "Reliability, first season", "Reliability, second season"], repeat_rows))
change_rows = []
for name in ("xchase_plus", "chase_rate", "beyond_chase_rate", "chase_plus"):
    R = REPEAT[(name, REPORTED)]
    change_rows.append((MEASURES[name][2], pm(R["r_difference"], R["r_difference_se"], 3),
                        pm(R["r_true_difference"], R["r_true_difference_se"], 3)))
md.append(
    "First season qualified, second season at the floor shown, unshrunk values, mean over the "
    f"{len(FIRST_SEASONS)} pairs. \"r true\" takes each season's sampling noise out of its "
    "spread (the covariance needs no correction: two seasons' noise is independent). Lower "
    "floors add noisier seasons, so raw r falls for a reason that is not selection; r true and "
    "the weighted r are the ones that compare across floors. Change from the survivor sample to "
    f"the {sv.REPORTED_FLOOR_PA} PA floor (hitter bootstrap, {sv.BOOTSTRAP_DRAWS} draws):")
md.append(md_table(["Measure", "Change in r", "Change in r true"], change_rows))
STABLE = ("chase_rate", "xchase_plus", "beyond_chase_rate")
true_range = {name: (min(REPEAT[(name, sample)]["r_true"] for sample in SHOWN),
                     max(REPEAT[(name, sample)]["r_true"] for sample in SHOWN))
              for name in STABLE}
lowest_true = min(low_end for low_end, _ in true_range.values())
highest_true = max(high_end for _, high_end in true_range.values())
raw_spread = (REPEAT[("chase_rate", SURVIVORS)]["r"]
              - REPEAT[("beyond_chase_rate", SURVIVORS)]["r"])
md.append(
    f"One season measures chase rate with reliability {RELIABILITY['chase_rate']:.2f}, xChase+ "
    f"{RELIABILITY['xchase_plus']:.2f}, the part pricing adds "
    f"{RELIABILITY['beyond_chase_rate']:.2f}, Chase+ {RELIABILITY['chase_plus']:.2f} and luck "
    f"{RELIABILITY['luck']:.2f} (over every qualified hitter-season). With that noise taken out "
    "the first three repeat at "
    + ", ".join(f"{true_range[name][0]:.2f} to {true_range[name][1]:.2f} ({label})"
                for name, label in zip(STABLE, ("chase rate", "xChase+",
                                                "the part pricing adds")))
    + " across the floors in the table, "
    + says(np.isfinite(lowest_true) and highest_true - lowest_true < raw_spread / 3,
           "so the gap between "
           f"{REPEAT[('chase_rate', SURVIVORS)]['r']:.2f}, "
           f"{REPEAT[('xchase_plus', SURVIVORS)]['r']:.2f} "
           f"and {REPEAT[('beyond_chase_rate', SURVIVORS)]['r']:.2f} is how well one season "
           "measures each, not how long each lasts.")
    + " Two cautions. It is the persistence of whatever the number "
    "measures, which includes the pitches a hitter keeps being shown, not only his own habit. "
    "And for the part beyond chase rate the bootstrap interval in the survivor sample is "
    f"{beyond_interval[0]:.2f} to {beyond_interval[1]:.2f}, so its second decimal is not known. "
    "Weighting the survivors by 1 / their fitted chance of qualifying gives "
    f"{REPEAT[('xchase_plus', SURVIVORS)]['r_ipw']:.3f} for xChase+, but that weight only knows "
    "the first season and the selection is on the second.")

md.append("## Does taking more pay (step 14), with the leavers back?")
md.append(md_table(
    ["Per 10-point cut in far-off chase rate"] + [f"{s} ({D[('xwoba', s)]['n']:,})"
                                                   for s in SHOWN]
    + [f"{REPORTED} minus survivors"],
    [(label, *[pm(D[(o, s)]["value"] * k, D[(o, s)]["se"] * k, 1 if o == "xwoba" else 2)
               for s in SHOWN],
      pm(D[(o, REPORTED)]["difference"] * k, D[(o, REPORTED)]["difference_se"] * k,
         1 if o == "xwoba" else 2)) for o, (label, k) in STEP14.items()]))
lv = D[("xwoba", "leavers")]
sv14, wide14 = D[("xwoba", SURVIVORS)], D[("xwoba", REPORTED)]
swing = {sample: D[("zone_swing_rate", sample)] for sample in SAMPLES}
md.append(
    "xwOBA in points (x1000), the rest in percentage points; step 14's design, standard errors "
    "clustered by hitter; the last column's ± is the hitter bootstrap of the difference. The "
    f"leavers alone ({lv['n']} pairs at the {sv.REPORTED_FLOOR_PA} PA floor) give "
    f"{pm(lv['value'] * 1000, lv['se'] * 1000, 1)}, "
    + says(abs(lv["value"] - sv14["value"]) < 2 * np.hypot(lv["se"], sv14["se"]),
           "the same slope as the stayers within sampling error, so the wider number is not a "
           "different relationship among leavers.")
    + " Inverse-probability weights on the "
    f"survivors give {pm(sv14['ipw'][0] * 1000, sv14['ipw'][1] * 1000, 1)}: "
    + says((sv14["ipw"][0] - sv14["value"]) * (wide14["value"] - sv14["value"]) < 0,
           "they move the slope the other way, because they only know the first season.")
    + " The cost in swings at strikes is the number here that depends most on the floor: the "
    "difference from the survivor slope is "
    + ", ".join(f"{pm(swing[s]['difference'] * 100, swing[s]['difference_se'] * 100)} at "
                f"{s} ({in_se(swing[s]['difference'], swing[s]['difference_se'])} SE)"
                for s in RULE_FLOORS)
    + f". The rule's line is {sv.RULE_STANDARD_ERRORS:g}.")

md.append("## Does fixing a leak pay (step 16), with the leavers back?")
leak_rows = [("Pairs / hitters", *[f"{len(LEAK[s])} / {LEAK[s]['batter'].nunique()}"
                                   for s in SHOWN], ""),
             ("Carried-over line (not governed: frozen)",
              *[f"{E[('leak_excess', 'carried over (intercept)', s)]['value'] * 100:+.1f} + "
                f"{E[('leak_excess', 'carried over (slope)', s)]['value']:.2f}x" for s in SHOWN],
              pm(E[("leak_excess", "carried over (slope)", REPORTED)]["difference"],
                 E[("leak_excess", "carried over (slope)", REPORTED)]["difference_se"], 3)
              + " in the slope")]
for m, (label, k) in LEAK_OUTCOMES.items():
    for test, suffix in ((PER_CUT, ""), (PER_CUT + ", weighted by pitches", ", weighted by pitches")):
        last = ""
        if (m, test) in BOOTSTRAPPED16:
            last = pm(E[(m, test, REPORTED)]["difference"] * k,
                      E[(m, test, REPORTED)]["difference_se"] * k)
        leak_rows.append((label + suffix,
                          *[pm(E[(m, test, s)]["value"] * k, E[(m, test, s)]["se"] * k)
                            for s in SHOWN], last))
for test, label in ((PER_RUN, "Offense runs per run of leak choices recovered"),
                    (CHASED_MORE, "Chased more than expected vs as expected, runs"),
                    (CUT_MORE, "Cut more than expected vs as expected, runs")):
    last = ""
    if ("offense_runs", test) in BOOTSTRAPPED16:
        last = pm(E[("offense_runs", test, REPORTED)]["difference"],
                  E[("offense_runs", test, REPORTED)]["difference_se"])
    leak_rows.append((label, *[pm(E[("offense_runs", test, s)]["value"],
                                  E[("offense_runs", test, s)]["se"]) for s in SHOWN], last))
md.append(md_table(["Season pairs, per 10-point cut beyond expected"] + SHOWN
                   + [f"{REPORTED} minus survivors"], leak_rows))
al, a100 = LEAVERS16["all leavers in the file"], LEAVERS16[f"leavers, {REPORTED}"]
md.append(
    "First season qualified and its leaks found as always; the second season kept for any "
    f"hitter with {sv.MIN_PA_ANY}+ PA and 10+ pitches in those cells (step 16 writes them to "
    "`coaching/leak_backtest_pairs_all.csv`). The line is refit on each sample for this table "
    "only: the frozen line and each card's target are the survivor line and are never refit. "
    f"That survivor line, scored on the {al['n']} leavers it never saw, misses by "
    f"{pm(al['level'] * 100, al['level_se'] * 100, 1)} points ({a100['n']} with "
    f"{sv.REPORTED_FLOOR_PA}+ PA: {pm(a100['level'] * 100, a100['level_se'] * 100, 1)}; "
    "standard errors clustered by hitter), so the line's level "
    + ("holds for them" if abs(al["level"]) <= 2 * al["level_se"] else "does not hold for them")
    + f". Their calibration slope is {al['slope']:.2f} against 1.00 for the stayers by "
    "construction: "
    + ("leavers with big leaks keep more of them" if al["slope"] > 1 else
       "leavers with big leaks keep no more of them than the line says")
    + f". Their offense {fell_or_rose(al['offense'])} runs per 600 PA, and the stayers' "
    f"{fell_or_rose(LEAVERS16['stayers']['offense'])}.")
pa_only_x, pa_only_w = PA_ONLY16[("offense_runs", PER_CUT)], PA_ONLY16[("woba_runs", PER_CUT)]
wide_n = E[("offense_runs", PER_CUT, REPORTED)]["n"]
md.append(
    f"The {sv.REPORTED_FLOOR_PA} PA column hangs on a few pairs. With the floor in plate "
    f"appearances alone, without the off-zone pitch floor beside it ({pa_only_x[2]:,} pairs "
    f"instead of {wide_n:,}), the xwOBA payoff is {pm(pa_only_x[0], pa_only_x[1])} and the wOBA "
    f"payoff {pm(pa_only_w[0], pa_only_w[1])}, against "
    f"{pm(E[('woba_runs', PER_CUT, REPORTED)]['value'], E[('woba_runs', PER_CUT, REPORTED)]['se'])} "
    f"in the table and {pm(E[('woba_runs', PER_CUT, SURVIVORS)]['value'], E[('woba_runs', PER_CUT, SURVIVORS)]['se'])} "
    "for the survivors. "
    + says(all(abs(E[key + (REPORTED,)]["difference"]) < 2 * E[key + (REPORTED,)]["difference_se"]
               for key in (("offense_runs", PER_CUT), ("woba_runs", PER_CUT),
                           ("offense_runs", PER_RUN)))
           and pa_only_w[0] < E[("woba_runs", PER_CUT, SURVIVORS)]["value"]
           < E[("woba_runs", PER_CUT, REPORTED)]["value"],
           "So the payoffs with the leavers back read as no smaller than the survivors', within "
           "sampling error, and not as larger.")
    + " Across the floors the wOBA payoff runs from "
    + f"{min(E[('woba_runs', PER_CUT, s)]['value'] for s in SAMPLES[1:]):+.2f} to "
    + f"{max(E[('woba_runs', PER_CUT, s)]['value'] for s in SAMPLES[1:]):+.2f} and the xwOBA "
    + f"payoff from {min(E[('offense_runs', PER_CUT, s)]['value'] for s in SAMPLES[1:]):+.2f} to "
    + f"{max(E[('offense_runs', PER_CUT, s)]['value'] for s in SAMPLES[1:]):+.2f}, around "
    + f"survivor values of {E[('woba_runs', PER_CUT, SURVIVORS)]['value']:+.2f} and "
    + f"{E[('offense_runs', PER_CUT, SURVIVORS)]['value']:+.2f}.")

md.append("## Next season's xwOBA (step 09), with the leavers back?")
md.append(md_table(
    ["Second season", "Pairs", "r(xChase+, next xwOBA)",
     "xwOBA points per 10 of xChase+, beyond xwOBA and chase rate", "Weighted by next-season PA"],
    [(s, f"{NEXT[s]['n']:,}", f"{NEXT[s]['r']:.3f}", pm(NEXT[s]["value"], NEXT[s]["se"], 1),
      pm(NEXT[s]["weighted"], NEXT[s]["weighted_se"], 1)) for s in SHOWN]))
md.append(
    "Standard errors clustered by hitter (step 09's own file reports a classical t). "
    + says(all(abs(NEXT[s]["value"]) <= 2 * NEXT[s]["se"] for s in SAMPLES),
           "Once this season's xwOBA and chase rate are known, xChase+ adds nothing about next "
           "season's xwOBA at any floor.")
    + " Lee trimming bounds for the top against the bottom third of first-season "
    f"xChase+ (the first-season xwOBA gap is {first_gap:.1f} points):")
md.append(md_table(
    ["Observed if", "Top third observed", "Bottom third observed", "Next-season gap, points",
     "Bounds"],
    [(label, f"{a:.0%}", f"{b:.0%}", f"{gap:+.1f}", f"[{lo:+.1f}, {hi:+.1f}]")
     for label, a, b, gap, lo, hi, _ in LEE]))
lee_width = [hi - lo for _, _, _, _, lo, hi, _ in LEE]
md.append("The bounds are " + ", ".join(f"{width:.0f} points wide at {label}"
                                         for (label, *_), width in zip(LEE, lee_width))
          + says(lee_width[0] > lee_width[1] > lee_width[2],
                 ": lowering the floor is what narrows them."))

md.append("## The rule for which number is quoted")
md.append(
    f"The rule and its list are in `scripts/survivorship.py` (`GOVERNED`, `NOT_GOVERNED`). A "
    f"survivor number stays the headline while the {sv.REPORTED_FLOOR_PA} PA number differs "
    f"from it by less than {sv.RULE_STANDARD_ERRORS:g} bootstrap standard errors and by less "
    "than a tolerance (0.03 in a noise-corrected correlation, 25% of a payoff slope), and a "
    "payoff clears 1 SE from zero in both samples or in neither. Otherwise the "
    f"{sv.REPORTED_FLOOR_PA} PA number is quoted first with the survivor number beside it. The "
    f"thresholds were set on {sv.RULE_SET_ON} data after these numbers were known, so the "
    "column below describes that data; it is not a test the numbers passed. The rule binds "
    f"reruns on new data, from the first run that includes {sv.RULE_BINDS_FROM}."
    + (" This run includes it: the verdicts below are binding." if RULE_BINDS else "")
    + " The last governed number, the cut-more group, was added to the list on 2026-12-05 "
    "after review: the README quotes it in words and it had been in neither list.")
md.append(md_table(
    ["Governed number", "Survivors", f"{REPORTED}", "Difference", "As the rule reads"],
    [(name.split(": ", 1)[1] + (" (r true)" if name.startswith("repeat") else ""),
      f"{a:+.3f}" if not name.startswith("repeat") else f"{a:.3f}",
      f"{b:+.3f}" if not name.startswith("repeat") else f"{b:.3f}",
      pm(d, se, 3), f"{verdict}: {reason}") for name, a, b, d, se, verdict, reason in VERDICTS]))
md.append("Step 14 slopes are in xwOBA points (x1000) and percentage points. Not governed, and "
          "why: "
          + " ".join(f"**{name}**: {reason}." for name, reason in sv.NOT_GOVERNED.items()))


def floor_cell(name, wider, verdict):
    value = f"{wider:.3f}" if name.startswith("repeat") else f"{wider:+.3f}"
    if verdict == sv.STAYS:
        return value
    return f"**{value} {'moves' if verdict == sv.MOVES else 'not defined'}**"


md.append("### The same rule read at the other floors")
md.append(md_table(
    ["Governed number", "Survivors"]
    + [sample + (" (the rule)" if sample == REPORTED else "") for sample in RULE_FLOORS]
    + ["Reads \"moves\" at"],
    [(short(name) + (" (r true)" if name.startswith("repeat") else ""),
      f"{RULE[k][1]:.3f}" if name.startswith("repeat") else f"{RULE[k][1]:+.3f}",
      *[floor_cell(name, BY_FLOOR[sample][k][2], BY_FLOOR[sample][k][7])
        for sample in RULE_FLOORS],
      f"{sum(BY_FLOOR[sample][k][7] == sv.MOVES for sample in RULE_FLOORS)} of "
      f"{len(RULE_FLOORS)}")
     for k, (name, _) in enumerate(sv.GOVERNED)]
    + [("Governed numbers that move", "",
        *[f"{len(MOVES_AT[sample])} of {N_GOVERNED}" for sample in RULE_FLOORS], "")]))
clean_floors = [sample for sample in RULE_FLOORS if not MOVES_AT[sample]]
moving = []          # one entry per governed number that moves at some floor
bold = flattering = no_side = 0
flattering_cells = []
for k, (name, _) in enumerate(sv.GOVERNED):
    where = [(sample, BY_FLOOR[sample][k][3]) for sample in RULE_FLOORS
             if BY_FLOOR[sample][k][7] == sv.MOVES]
    if not where:
        continue
    digits = 3 if name.startswith("repeat") else 2
    moving.append(f"{short(name)}, at " + ", ".join(
        f"{sample} ({difference:+.{digits}f})" for sample, difference in where))
    if name not in FLATTERING_SIDE:
        no_side += len(where)
        continue
    bold += len(where)
    for sample, difference in where:
        if flatters(name, difference):
            flattering += 1
            flattering_cells.append(f"{short(name)} at {sample}")
undefined = [(sample, short(name)) for sample in RULE_FLOORS
             for name, *_, verdict, _ in BY_FLOOR[sample] if verdict == "not defined"]
md.append(
    f"The rule is read at {sv.REPORTED_FLOOR_PA} PA and nowhere else; that floor is a "
    "convention, and this table is for information. Each cell is the number with the second "
    "season at that floor, in bold where the rule, read there, would quote it ahead of the "
    "survivor number. "
    + ("No governed number moves at any floor." if not moving else
       ("No floor reads \"stays\" for every governed number. " if not clean_floors else
        f"Only {' and '.join(clean_floors)} "
        f"read{'s' if len(clean_floors) == 1 else ''} \"stays\" for all {N_GOVERNED}. ")
       + "The numbers that move somewhere, with the difference from the survivor value: "
       + "; ".join(moving)
       + ". So \"no governed number moves\" describes the reported floor, not the choice of "
       "floor: the thresholds were set after the numbers were known, and the movements sit "
       "close to them on both sides. Which way a bold cell points matters more than how many "
       "there are. The survivor number is the flattering one only where the wider value is "
       "weaker (a lower correlation, a smaller gain, a larger cost): that is "
       + (f"{flattering} of the {bold} bold cells"
          + (" (" + "; ".join(flattering_cells) + ")" if flattering_cells else "")
          + ". In the other " + f"{bold - flattering} the wider sample repeats more, pays "
          "more or costs less than the survivors do."
          if flattering < bold else f"all {bold} bold cells.")
       + ("" if not no_side else f" ({no_side} more bold cells are nulls, which have no "
          "flattering side.)"))
    + ("" if not undefined else " Not defined (a value or standard error was not finite): "
       + "; ".join(f"{name} at {sample}" for sample, name in undefined) + "."))

md.append("## The frozen prediction files: hitters step 20 does not score")
md.append(
    "Step 20 scores a frozen file on hitters who qualify the next season (its pre-registered "
    "WHO IS SCORED), and that script is not touched. This block reads the same frozen files and "
    "reports, outside any verdict, the level and calibration slope for the frozen hitters who "
    f"did not qualify but saw {FROZEN_MIN_PITCHES}+ pitches in their frozen cells. Where step "
    "20 has scored a file, its level for the qualified hitters is reproduced first.")
frozen_rows = []
for season, status, result in FROZEN:
    if result is None:
        frozen_rows.append((f"{season} on {season + 1}",
                            "next season not in the data" if status == "not yet" else status,
                            "", "", "", ""))
        continue
    q = result["qualified the next season (step 20's sample)"]
    u = result["did not qualify the next season"]
    frozen_rows.append((f"{season} on {season + 1}", status,
                        f"{pm(q['level'] * 100, q['level_se'] * 100, 1)} ({q['n']})",
                        pm(q["slope"], q["slope_se"]),
                        f"{pm(u['level'] * 100, u['level_se'] * 100, 1)} ({u['n']})",
                        pm(u["slope"], u["slope_se"])))
md.append(md_table(
    ["Frozen file", "Check", "Qualified: actual minus predicted, points (hitters)",
     "Qualified: calibration slope", "Did not qualify: actual minus predicted, points (hitters)",
     "Did not qualify: calibration slope"], frozen_rows))
md.append(
    f"The 2022-2025 files are retrospective (not out of sample). **Expectation for the 2026 "
    f"file, written {EXPECTATION_WRITTEN}, before any 2027 pitch:** {EXPECTATION}. It is an "
    "expectation to compare against, not a pass criterion, and it is not part of step 20's "
    "verdict.")

md.append("## A yardstick for a variant definition (worked on the pitch-group baseline)")
md.append(
    "`--label` puts another definition through the repeat table. Repeatability is necessary, "
    "not sufficient: reliability rises mechanically with more pitches, and r true rewards "
    "anything persistent the number loads on, including the pitches a hitter keeps being shown "
    f"(the README, as it read on {README_AS_OF}, reports r = -0.36 between xChase+ and the share "
    "of breaking and offspeed pitches seen). So the variant also gets a cross-prediction block and next-season xwOBA, on "
    "the pairs the headline qualifies. A cleaner measurement of the same habit predicts next "
    "season's headline at least as well as the headline predicts itself; a merely different "
    "number does not. The offense tests (steps 05, 09, 14 and 16) decide adoption. The "
    "pitch-group baseline, already in the pitch file, as the example:")
pg = "pitch-group baseline"
md.append(md_table(
    ["Second season", "headline s1 to headline s2", "variant s1 to headline s2",
     "headline s1 to variant s2", "variant s1 to variant s2", "headline s1 to xwOBA s2",
     "variant s1 to xwOBA s2"],
    [(s, *[f"{Y[(pg, s, 'cross-prediction: ' + name)]:.3f}" for name in
           ("headline s1 to headline s2", "variant s1 to headline s2",
            "headline s1 to variant s2", "variant s1 to variant s2",
            "headline s1 to xwOBA s2", "variant s1 to xwOBA s2")])
     for s in (SURVIVORS, REPORTED)]))
pg_repeat = [Y[(pg + " xChase+", SURVIVORS, statistic)]
             for statistic in ("r", "r true", "first-season reliability")]
headline_repeat = [Y[("headline xChase+", SURVIVORS, statistic)]
                   for statistic in ("r", "r true", "first-season reliability")]
md.append(
    says(all(a < b for a, b in zip(pg_repeat, headline_repeat))
         and Y[(pg, SURVIVORS, "cross-prediction: variant s1 to xwOBA s2")]
         > Y[(pg, SURVIVORS, "cross-prediction: headline s1 to xwOBA s2")],
         "On r, r true and reliability the pitch-group baseline reads slightly worse "
         f"({pg_repeat[0]:.3f} / {pg_repeat[1]:.2f} / {pg_repeat[2]:.2f} against "
         f"{headline_repeat[0]:.3f} / {headline_repeat[1]:.2f} / {headline_repeat[2]:.2f}) while "
         "it predicts next season's xwOBA slightly better, which the repeat table alone would "
         "miss.")
    + " For a "
    "shrinkage rule the score is not a correlation but the squared error and calibration slope "
    "of the shrunk first season against next season's unshrunk value, weighted by next-season "
    "pitches (`--shrunk-file`): today's shrunk xChase+ scores a calibration slope of "
    f"{Y[('headline shrunk xChase+', SURVIVORS, 'shrinkage score: calibration slope')]:.2f} on "
    f"the survivors and "
    f"{Y[('headline shrunk xChase+', REPORTED, 'shrinkage score: calibration slope')]:.2f} at "
    f"the {sv.REPORTED_FLOOR_PA} PA floor. The mark for that slope is the r true of the rate, "
    f"not 1: xChase+ itself repeats at {REPEAT[('xchase_plus', SURVIVORS)]['r_true']:.2f} with "
    "the noise out, so a right rule's estimate still overshoots "
    "next season by that much, and the better of two rules is the one with the smaller squared "
    "error. For a variant that changes which pitches count, pass "
    "its pitch file with `--chase-column` and `--chase-cost-column`, so the chase rate, the "
    "league scale and the part beyond chase rate all follow its definition.")

md.append("## Not covered, and why the survivor numbers stay the headline")
md.append(
    "Not rerun here: step 15's count-check year-to-year correlations (the README's r = 0.07 "
    f"and 0.53, as it read on {README_AS_OF}, are on the same survivor pairs), step 11's "
    "matchup boards (qualified on the same board both seasons), step 20's retrospective scores beyond the level above, and step 16's "
    "half-season pairs (both halves of one qualified season). Not corrected: the "
    f"{outside[sv.REPORTED_FLOOR_PA]:.0%} of first-season qualifiers outside the "
    f"{sv.REPORTED_FLOOR_PA} PA sample ({outside[sv.MIN_PA_ANY]:.0%} at the "
    f"{sv.MIN_PA_ANY} PA floor), and who reaches 300 PA in the first place.")
md.append(
    "The survivor numbers stay the headline for two reasons that do not depend on a threshold. "
    "The frozen 2026 line, the card "
    "footer and step 20's reference payoffs were built on them. And the wider "
    "sample is selected too: a season that ends at "
    f"100-199 PA was mostly cut short after a bad stretch (that group lost {abs(cut_short[8]):.0f} "
    f"points of xwOBA and {abs(cut_short[2]):.1f} of xChase+ from the year before, against "
    f"{abs(stayed[8]):.0f} and {abs(stayed[2]):.1f} for the stayers), so it is stopped on the "
    "outcome, which pushes the payoff slopes the other way from dropping the hitter. The "
    f"{sv.REPORTED_FLOOR_PA} PA numbers are the other side of a bracket, not the unselected "
    f"truth. The rule is a third and weaker reason. {rule_sentence} {floor_sentence} It is a "
    "description of one floor on data the thresholds were chosen on, so it is not offered as "
    "evidence that the choice of sample does not matter.")

if STALE:
    raise SystemExit(
        "survivorship.csv and survivorship_pairs.csv were written, survivorship.md was NOT: "
        "its wording states conclusions these numbers no longer support. Rewrite the sentence "
        "in the REPORT block of this script (and the README text that says the same), then "
        "rerun. No longer true:\n  - " + "\n  - ".join(STALE))
with open(XCHASE / "survivorship.md", "w", encoding="utf-8", newline="\n") as handle:
    handle.write("\n\n".join(md) + "\n")

# --------------------------------------------------
# PRINT
# --------------------------------------------------

print()
print(f"Attrition: {N_FIRST:,} first-season qualifiers, {N_STAY} qualify next, {N_DROP} drop "
      f"({N_DROP / N_FIRST:.1%}); {int(total['no PA'])} with no PA, {int(total['1-99 PA'])} with "
      f"1-99, {int(total['100-199 PA'])} with 100-199, "
      f"{int(total['200+ PA, not qualified'])} with 200+.")
print(f"Leavers minus stayers, first season: unshrunk xChase+ {pm(xgap[3], xgap[4], 1)} ({xgap[5]:+.2f} SD), "
      f"chase rate {pm(cgap[3], cgap[4], 1)} ({cgap[5]:+.2f} SD), xwOBA {pm(wgap[3], wgap[4], 3)} "
      f"({wgap[5]:+.2f} SD), PA {pm(pgap[3], pgap[4], 0)}.")
print(f"In the season of the drop: xChase+ {pm(*change_gap['change_xchase_plus_raw'], 1)} against "
      f"the stayers', xwOBA {pm(*change_gap['change_xwoba'], 0)} points.")
print(f"Logit, xChase+ per SD: alone {pm(*alone)}, given PA and xwOBA {pm(*given)}.")
print()
print(f"{'Repeat (mean over pairs)':28s} {'sample':16s} {'n/pair':>6s} {'r':>7s} {'r wtd':>7s} "
      f"{'r true':>7s} {'rel 1':>6s}")
for name, (_, _, label) in MEASURES.items():
    for sample in (SURVIVORS, sv.floor_label(200), REPORTED, low):
        R = REPEAT[(name, sample)]
        print(f"{label:28s} {sample:16s} {R['n']:6.0f} {R['r']:7.3f} {R['r_weighted']:7.3f} "
              f"{R['r_true']:7.3f} {R['reliability_1']:6.2f}")
print()
for outcome, (label, k) in STEP14.items():
    a, b = D[(outcome, SURVIVORS)], D[(outcome, REPORTED)]
    print(f"Step 14 {label:24s} survivors {pm(a['value'] * k, a['se'] * k)} ({a['n']})   "
          f"{REPORTED} {pm(b['value'] * k, b['se'] * k)} ({b['n']})   difference "
          f"{pm(b['difference'] * k, b['difference_se'] * k)}")
for key, label in ((("offense_runs", PER_CUT), "offense per 10-pt cut"),
                   (("woba_runs", PER_CUT), "wOBA runs per 10-pt cut"),
                   (("offense_runs", PER_RUN), "offense per run recovered"),
                   (("offense_runs", CHASED_MORE), "chased more vs as expected"),
                   (("leak_excess", "carried over (slope)"), "line slope")):
    a, b = E[key + (SURVIVORS,)], E[key + (REPORTED,)]
    print(f"Step 16 {label:26s} survivors {a['value']:+.3f} ({a['n']})   {REPORTED} "
          f"{b['value']:+.3f} ({b['n']})   difference {pm(b['difference'], b['difference_se'], 3)}")
print(f"Step 09 next-season xwOBA per 10 of xChase+: survivors "
      f"{pm(NEXT[SURVIVORS]['value'], NEXT[SURVIVORS]['se'])}, {REPORTED} "
      f"{pm(NEXT[REPORTED]['value'], NEXT[REPORTED]['se'])}.")
print()
print(f"The rule (set on {sv.RULE_SET_ON} data; "
      + ("binding on this run" if RULE_BINDS else
         f"binds from the first run that includes {sv.RULE_BINDS_FROM}, a description until then")
      + "):")
for name, a, b, d, se, verdict, reason in VERDICTS:
    print(f"  {verdict.upper():30s} {name}: {a:+.3f} -> {b:+.3f} ({reason})")
print(f"The same rule read at the other floors, for information (the rule is read at {REPORTED}):")
for sample in RULE_FLOORS:
    names = "; ".join(f"{short(name)} ({reason})" for name, reason in MOVES_AT[sample])
    print(f"  {sample:24s} {len(MOVES_AT[sample])} of {N_GOVERNED} would move"
          + (": " + names if names else ""))
print()
for season, status, result in FROZEN:
    if result is None:
        print(f"Frozen {season} file: " + ("the next season is not in the data yet. Expectation "
              f"written {EXPECTATION_WRITTEN}: {EXPECTATION}." if status == "not yet" else status))
        continue
    u = result["did not qualify the next season"]
    print(f"Frozen {season} file on {season + 1} ({status}): {u['n']} hitters who did not "
          f"qualify, actual minus predicted {pm(u['level'] * 100, u['level_se'] * 100, 1)} "
          f"points, calibration slope {pm(u['slope'], u['slope_se'])}.")
print()
print("\n".join(yardstick_lines))
print(f"\nWrote survivorship.csv ({len(table):,} rows), survivorship_pairs.csv ({len(keep):,} "
      f"rows) and survivorship.md to {XCHASE.relative_to(PROJECT_DIR)}/")
