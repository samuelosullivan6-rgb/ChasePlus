"""
Shrinkage check: is one factor on the season total the right way to
shrink Chase+ / xChase+, and would shrinking its two parts together be
better?

A diagnostic, not a pipeline step: nothing downstream reads its outputs,
and no model, baseline, leaderboard or card number is touched.

    python scripts/27_check_shrinkage.py --expected-contact    xChase+
    python scripts/27_check_shrinkage.py                       Chase+

WHAT IS COMPARED

Step 04 shrinks a hitter's runs saved per 600 PA toward his season's
mean by one factor, SE^2 / (SE^2 + tau^2) (DerSimonian-Laird). The total
is two things: what his swing CHOICES cost against the league, and what
the CONTACT on his chases produced against the league's average chase
(chase_model.split_choices_contact). The choices repeat far better than
the contact, so one factor trusts the choices too little and the contact
too much. Every estimator below is rebuilt from the priced pitch file
and scored on games it did not see:

  raw                          no shrinkage
  total                        today's headline
  total_re_target              today's tau, pulled toward the
                               random-effects mean (weights
                               1 / (SE^2 + tau^2)) instead of the
                               1 / SE^2-weighted mean
  total_plain_target           today's tau, pulled toward the plain mean
                               of the qualified hitters
  independent_count            before two strikes and two strikes, each
                               shrunk on its own, summed (the proposal
                               this item started from)
  independent_parts            choices and contact, each shrunk on its
                               own, summed
  raw_choices_shrunk_contact   choices left raw, contact shrunk
  joint_count                  the two count groups shrunk together
                               under a 2 x 2 prior fit by EM
  two_part                     choices and contact shrunk together under
                               a 2 x 2 prior: the covariance fit by EM,
                               the means the plain means of the two
                               parts (step 04's chase_plus_two_part,
                               chase_model.two_part_prior)
  two_part_fitted_mean         the same prior spread, with the prior
                               means the EM's fitted means: what step 04
                               saved until 2026-12-06. Kept as a
                               diagnostic, to show what the plain means
                               change (see THE LEVEL).
  count_x_mechanism            the four count x mechanism parts under a
                               4 x 4 prior

THE TESTS

  split halves        fit on the odd or the even games of a season
                      (game_pk parity, step 15's split), score the other
                      half's raw value; both directions. No survivorship.
  two thirds, three quarters
                      the same with a larger fit share and a smaller
                      scored share (game_pk modulo 3 and 4)
  halves by date      the season's games up to its median game date
                      against the later ones, both directions. The split
                      is on game_date: game_pk does not follow the
                      calendar (in 2022, 2024 and 2026 it is unrelated
                      to it), so a split on game_pk is one more random
                      split.
  next season         fit on season t, score season t+1's raw value, for
                      hitters qualified in both, and again with the
                      second season open to anyone with 100 PA (and 200
                      off-zone pitches, prorated like step 04's floors),
                      weighted by second-season pitches, so the test is
                      not graded only on hitters who kept their jobs

Errors are in runs per 600 PA. Every confidence interval and standard
error resamples whole hitters (all of a hitter's seasons and folds move
together), 2,000 times with a fixed seed. "Better in" counts seasons,
not folds: the two directions of one season are near mirror images.

THE DECISION RULE

Set on 2021-2026 data, with the results on the page. It is not a
pre-registration and a rerun on the same pitches confirms nothing; it is
written down so the verdict is printed, not argued.

  A1  Split halves: lower mean squared error than today's, the
      hitter-resampled 95% interval excludes zero, and better in at
      least SPLIT_HALF_SEASONS_NEEDED of the seasons.
  A2  Next season: lower mean squared error, and either the 95% interval
      excludes zero or it is better in at least NEXT_SEASON_PAIRS_NEEDED
      of the season pairs; on the hitters qualified in both seasons AND
      on the 100 PA sample weighted by second-season pitches.
  A3  Calibration on split halves, as a comparison with today's number
      (today's own number misses two of the four places by several
      standard errors, so an absolute limit would hold the challenger to
      a standard the incumbent fails). At each of four places (its own
      top 15, its own bottom 15, the most selective tenth and the
      heaviest-chasing tenth by the fit half's chase rate) the size of
      the mean miss is not larger than today's by more than
      CALIBRATION_SE_ALLOWED standard errors of the difference, and the
      sum of the four squared misses is lower.

  ADOPT as the headline: A1, A2 and A3 all hold (and then step 07's
      shrinkage invariant has to be rewritten for it).
  KEEP BESIDE the headline: A1 holds and A2 or A3 fails.
  DROP: A1 fails.

THE LEVEL

None of A1-A3 looks at whether a number is centred. The level is
reported beside every verdict as one statistic at two sample sizes: the
mean of (raw minus the number) over the hitters the number is fit on.
Raw is unbiased for a hitter whatever the sample, so a number whose mean
differs from the plain mean of the same hitters' raw numbers is off in
level by that much. It needs no held-out games.

  full seasons        the full-season fits, which are the columns step
                      04 saves. This is the level of the saved column.
  half a season       the fit halves of the split-half design. The "mean
                      miss" printed with that design, the mean of
                      (held-out raw value minus the number), is the same
                      figure and not a second test: with both directions
                      of a season scored it is identically the mean of
                      (raw minus the number) on the fit halves, which is
                      why the unshrunk number's own mean miss prints
                      +0.00 with a standard error of 0.00.
  two thirds, three quarters
                      the same on those fits, to show how the level
                      moves with the size of the sample

The level is a function of the fit. The fitted-mean two-part number's
is exactly the plain mean minus its fitted prior mean. The saved
two-part number's, shrunk toward the plain means, works part by part:
each part's gap (plain minus fitted mean) times the share of that part
a hitter's shrunk total keeps, averaged over hitters and added up
(chase_model.two_part_prior). The fitted mean of choices sits above its
plain mean and the fitted mean of contact below, so the choices term
cancels most of the contact term on xChase+ and 35-50% of it on Chase+.
Today's moves with its target and tau. So its standard error on full
seasons resamples whole hitters (all their seasons) and refits every
number on each resample (LEVEL_REFIT_RESAMPLES, level_refit below): both
two-part rows refit the prior covariance by EM on the resample; the
saved row shrinks toward the resample's plain means, the fitted-mean row
toward its fitted means. The two-part prior's EM runs fewer steps on a
resample, checked against the full count on the real sample every run.
The designs fit on part of a season, and the two joint models other than
the two-part one, keep a hitter-resampled SE with the fits held fixed,
labelled "fits held fixed (overstates the level's uncertainty)" in the
CSV and the report: it measures how much the pull differs between
hitters, runs several times the refit figure on full seasons (the report
prints the ratio), and no significance is read from it. Every level row
also carries the season-to-season SE (SD of the season means / sqrt of
the seasons) and the seasons with the level's sign.


Today's number sits above the plain mean of raw, because its target
weights hitters by 1 / SE^2 and light chasers have the smaller standard
errors. The fitted-mean two-part number sits below it, because its prior
mean of contact is fit with weights (prior + sampling)^-1 and a hitter's
contact is noisier the better it is. That sampling noise shrinks as
games are added, so it is furthest off when fit on half a season and
closer on a full one. Step 04 saved that version until 2026-12-06 (about
0.12 runs low on xChase+, 0.48 on Chase+). It now saves the two-part
number shrunk toward the plain means, which still sits a little low
(about 0.04 and 0.16). That choice was made after the fitted-mean
version's miss was seen on these six seasons, so the in-sample numbers
here describe it and are not a test of it; the 2027 fold below is the
clean test. A verdict of ADOPT is a verdict on the squared error and the
four calibration places; read the level before acting on it.

The correlation with offense is reported and is not a gate: the unshrunk
number has the highest correlation with offense of anything here, so it
cannot tell a good shrinkage from a bad one. The contact part carries
general hitting ability, and any estimator that discounts its noise
moves toward chase rate. How far xChase+ should be allowed to move
toward chase rate is a choice about what the stat is for.

THE ONE OUT-OF-SAMPLE TEST (written 2026-12-05, before any 2027 pitch)

Everything above is in sample for the rule. The settings under "THE 2027
FOLD" below are literals written before the 2027 season: fit on
OUT_OF_SAMPLE_FIT_SEASON, score OUT_OF_SAMPLE_SCORE_SEASON's raw value;
fit on one half of OUT_OF_SAMPLE_SCORE_SEASON, score the other.

One season pair cannot be read with the pooled rule. A2 above leans on
five pairs; on a single pair the difference in squared error ran from
about -8% to +4% across the 2021-2026 pairs of xChase+ while the pooled
figure was -1%, so the sign of one pair is close to a coin toss. The
fold is therefore read three ways, not two:

  SUPPORTS the two-part number   lower error on the season's split halves
                                 with the interval excluding zero (A1
                                 without the season count), A3 as above,
                                 and next season: the hitter-resampled
                                 95% interval of the difference on the
                                 100 PA pitch-weighted sample lies wholly
                                 below zero, with a lower error on the
                                 hitters qualified in both seasons too.
  AGAINST                        the split-half interval lies wholly
                                 above zero, or the next-season interval
                                 does (with a higher error on the
                                 qualified-in-both sample too).
  INCONCLUSIVE                   anything else. This is the likely
                                 result: one pair rarely settles an
                                 effect of 1%. The fold's table prints
                                 the interval and the share of resamples
                                 in which the two-part number was better.

It is scored on a finished season only: until the pitch file holds at
least OUT_OF_SAMPLE_FULL_SEASON_SHARE of a full season's games for
OUT_OF_SAMPLE_SCORE_SEASON the script prints "waiting for 2027" (with
the share so far once there is any), and no reading, so there is no
looking in June and again in October. Do not edit those settings once
the season has started.

Note, 2026-12-06, before any 2027 pitch: the 'two_part' column the fold
tests was switched to the plain-mean version (the prior means set to the
plain means of the two parts, the EM's covariance kept), which step 04
now saves. The fold reads every method, so the fitted-mean version that
was the subject on 2026-12-05 is still scored, as
'two_part_fitted_mean'. The settings above are unchanged.

Inputs:  data/cleaned/chase_costs_by_pitch.parquet or
             xchase_costs_by_pitch.parquet (step 04's priced pitches)
         data/cleaned/baseline_chase_pitches.parquet (plate appearances
             per hitter per game, counted as step 04 counts them, and
             each game's date)
         results/<run>/chase_cost_leaderboard_by_season.csv (who
             qualified; and a check that this script rebuilds step 04's
             headline and its two-part column)
         results/<run>/hitter_value_leaderboard.csv (step 05's offense)
Outputs: results/<run>/shrinkage_check.csv
             one row per test x season x fold x method, and one row per
             season x method for the full-season fits
         results/<run>/shrinkage_check_summary.csv
             one row per test x method, the chase-rate ends by fit
             share, the level by fit share (tests named level_...,
             level_full_season being the columns step 04 saves), the
             decision rule, and the 2027 fold's reading applied to each
             2021-2026 season pair on its own
         results/<run>/shrinkage_check.md
             the tables and the verdict in plain words
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chase_model as cm  # noqa: E402


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

# The seasons the decision rule was set on. The main tests run on these
# and only these, so a later season cannot leak into "the rule's data".
RULE_SEASONS = [2021, 2022, 2023, 2024, 2025, 2026]

# A1: better than today's in at least this many of the rule's seasons.
SPLIT_HALF_SEASONS_NEEDED = 5

# A2: better in at least this many of the consecutive season pairs.
NEXT_SEASON_PAIRS_NEEDED = 4

# A3: a place may be worse than today's by this many standard errors of
# the difference, no more.
CALIBRATION_SE_ALLOWED = 2.0

# The top and bottom of a method's own ranking, per season and fold.
PLACE_SIZE = 15

# The second-season floor of the wider next-season sample (M3's): plate
# appearances and off-zone pitches, prorated by the season's share of the
# longest season's games as step 04 prorates its own floors.
SECOND_SEASON_MINIMUM_PA = 100
SECOND_SEASON_MINIMUM_OPPORTUNITIES = 200

BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_SEED = 20261205

# THE LEVEL'S STANDARD ERROR on full seasons (level_refit below). The
# level of a shrunk number is a function of its fit (for the fitted-mean
# two-part number it is exactly the plain mean minus the fitted prior
# mean; for the saved one, each part's gap times the share of that part
# kept, added up), so whole hitters are resampled and every number is
# refit on each resample: for both two-part rows, the prior covariance by
# EM (and the resample's plain or fitted means).
# The EM of the two-part prior runs LEVEL_REFIT_EM_ITERATIONS steps on a
# resample instead of chase_model's 400: on the real sample the level at
# that count is checked against the full count every run, and the run
# stops if they differ by more than LEVEL_REFIT_EM_TOLERANCE runs per 600
# PA. The other two joint models (count groups together, count x
# mechanism) are not refit, to keep the step to a few minutes; their SE,
# and the SE of every design fit on part of a season, holds the fits
# fixed, is labelled so, and no significance is read from it.
LEVEL_REFIT_RESAMPLES = 300
LEVEL_REFIT_EM_ITERATIONS = 150
LEVEL_REFIT_EM_TOLERANCE = 1e-4
LEVEL_REFIT_JOINT = ("two_part",)
SE_REFIT = "every number refit on each hitter resample"
SE_FITS_FIXED = "fits held fixed (overstates the level's uncertainty)"

PLATE_APPEARANCES_PER_SEASON = 600

# How closely this script has to rebuild step 04's saved columns, in
# Chase+ points, before it scores anything.
REPRODUCTION_TOLERANCE = 1e-6

# THE 2027 FOLD. Written 2026-12-05, before any 2027 pitch existed. A1
# and A3 are the gates above with the same constants, on the split
# halves of the score season (one season, so no season count). The
# next-season part is NOT gate A2: a single pair has no pair count to
# lean on, so it is read from the hitter-resampled 95% interval on the
# 100 PA pitch-weighted sample (read_next_season below), and the fold's
# result is SUPPORTS, AGAINST or INCONCLUSIVE (decide_fold below).
OUT_OF_SAMPLE_FIT_SEASON = 2026
OUT_OF_SAMPLE_SCORE_SEASON = 2027

# The fold is scored once, on a finished season: the score season needs
# this share of the fullest season's games in the pitch file.
OUT_OF_SAMPLE_FULL_SEASON_SHARE = 0.95

# The methods, in the order the tables print them.
METHODS = {
    "raw": "Unshrunk",
    "total": "Today's: one factor on the total",
    "total_re_target": "Today's tau, random-effects target",
    "total_plain_target": "Today's tau, plain-mean target",
    "independent_count": "Count groups shrunk separately, summed",
    "independent_parts": "Choices and contact shrunk separately, summed",
    "raw_choices_shrunk_contact": "Raw choices plus shrunk contact",
    "joint_count": "Count groups shrunk together",
    "two_part": "Choices and contact shrunk together (two-part)",
    "two_part_fitted_mean": "Two-part, fitted prior means (saved until 2026-12-06)",
    "count_x_mechanism": "Count x mechanism shrunk together (four parts)",
}

TODAY = "total"

# Rows that move today's number by one level shift a season and fold, not
# by a move per hitter.
LEVEL_ONLY = ("total_re_target", "total_plain_target")

# The four parts every decomposition is built from: the two mechanisms
# before two strikes and with two strikes.
PART_NAMES = ["choices_early", "contact_early", "choices_two_strikes", "contact_two_strikes"]

MECHANISM = np.array([[1.0, 0.0, 1.0, 0.0],      # choices
                      [0.0, 1.0, 0.0, 1.0]])     # contact
COUNT = np.array([[1.0, 1.0, 0.0, 0.0],          # before two strikes
                  [0.0, 0.0, 1.0, 1.0]])         # two strikes
FOUR_PARTS = np.eye(4)

PLACES = ["own_top15", "own_bottom15", "selective_decile", "heavy_decile"]

PLACE_LABELS = {
    "own_top15": f"its own top {PLACE_SIZE}",
    "own_bottom15": f"its own bottom {PLACE_SIZE}",
    "selective_decile": "the most selective tenth",
    "heavy_decile": "the heaviest-chasing tenth",
}

TEST_LABELS = {
    "split_half": "Split halves (fit on half the games, score the other half)",
    "two_thirds": "Fit on two thirds of the games, score the remaining third",
    "three_quarters": "Fit on three quarters of the games, score the remaining quarter",
    "halves_by_date": "Halves by date (games up to the season's median game date against the later ones)",
    "split_half_own_scale": "Split halves, each half on its own pitches-per-PA scale",
    "next_season": "Next season, hitters qualified in both",
    "next_season_100_pa": "Next season, second season open to 100 PA, weighted by its pitches",
}

FIT_SHARE = {"split_half": 1 / 2, "two_thirds": 2 / 3, "three_quarters": 3 / 4}

# The samples the level is read on (see THE LEVEL), with the share of a
# season each number is fit on.
LEVEL_FIT_SHARE = {**FIT_SHARE, "halves_by_date": 1 / 2, "full_season": 1.0}

# The designs that split a season's games at random (by game_pk), in the
# order the report quotes them.
RANDOM_SPLITS = ("split_half", "two_thirds", "three_quarters")


# --------------------------------------------------
# THE PRICED PITCHES, ONCE
# --------------------------------------------------

class PricedPitches:
    """
    Step 04's priced pitches with the four parts of runs saved on every
    pitch, grouped by hitter-season, plus plate appearances per hitter per
    game so any set of games can be put on a per-600-PA scale.

    pitches: game_pk, batter, game_year, balls, strikes, distance_bucket,
        is_chase, chase_cost, expected_cost_per_pitch, runs_saved; and
        at_bat_number if the standard error is also to be clustered by
        plate appearance.
    plate_appearances: batter, game_year, game_pk, plate_appearances; and
        game_date (anything pandas reads as a date) if a season is to be
        split by date.
    board: the qualified hitter-seasons (batter, game_year at least).
    """

    def __init__(self, pitches, plate_appearances, board):

        cell = ["game_year", "balls", "strikes", "distance_bucket"]

        # The cell's chase rate, from the pitches themselves: with the
        # cell's expected cost it gives the league cost per chase.
        league_chase_rate = (
            pitches.groupby(cell, observed=True)["is_chase"].transform("mean").to_numpy()
        )

        choices, contact = cm.split_choices_contact(
            pitches["expected_cost_per_pitch"].to_numpy(),
            pitches["is_chase"].to_numpy(),
            pitches["chase_cost"].to_numpy(),
            league_chase_rate,
        )

        if not np.allclose(choices + contact, pitches["runs_saved"].to_numpy()):
            raise SystemExit("choices + contact does not reproduce runs_saved in the pitch file.")

        two_strikes = (pitches["strikes"].to_numpy() == 2)

        self.parts = np.column_stack([
            np.where(two_strikes, 0.0, choices),
            np.where(two_strikes, 0.0, contact),
            np.where(two_strikes, choices, 0.0),
            np.where(two_strikes, contact, 0.0),
        ])

        self.is_chase = pitches["is_chase"].to_numpy().astype(float)
        self.chase_cost = pitches["chase_cost"].to_numpy().astype(float)
        self.game_pk = pitches["game_pk"].to_numpy()
        self.pitch_season = pitches["game_year"].to_numpy()

        key = pitches["batter"].to_numpy() * 10000 + self.pitch_season
        self.group, keys = pd.factorize(key, sort=True)
        self.groups = len(keys)
        self.batter = keys // 10000
        self.season = keys % 10000

        # Plate appearances per hitter-season per game, for the groups
        # that have priced pitches.
        pa_key = (
            plate_appearances["batter"].to_numpy() * 10000
            + plate_appearances["game_year"].to_numpy()
        )
        position = np.searchsorted(keys, pa_key)
        position = np.clip(position, 0, len(keys) - 1)
        known = keys[position] == pa_key

        self.pa_group = position[known]
        self.pa_game = plate_appearances["game_pk"].to_numpy()[known]
        self.pa_count = plate_appearances["plate_appearances"].to_numpy()[known].astype(float)

        self.plate_appearances = np.bincount(
            self.pa_group, weights=self.pa_count, minlength=self.groups
        )
        self.opportunities = np.bincount(self.group, minlength=self.groups).astype(float)

        # The Chase+ scale, as step 04 builds it: every run that season's
        # hitters lost to chasing per 600 PA, over every hitter-season.
        seasons = np.unique(self.season)
        cost_by_season = pd.Series(self.chase_cost).groupby(self.pitch_season).sum()
        pa_by_season = pd.Series(self.plate_appearances).groupby(self.season).sum()
        league = cost_by_season / pa_by_season * PLATE_APPEARANCES_PER_SEASON
        self.league_cost = league.reindex(self.season).to_numpy()
        self.points_per_run = 100.0 / self.league_cost
        self.seasons = [int(season) for season in seasons]

        # Step 04's floors are prorated by the season's share of the
        # longest season's games; the wider next-season sample does the same.
        games = pd.Series(self.game_pk).groupby(self.pitch_season).nunique()
        self.season_share = (games / games.max()).to_dict()

        board_key = board["batter"].to_numpy() * 10000 + board["game_year"].to_numpy()
        self.qualified = np.isin(keys, board_key)

        if self.qualified.sum() != len(board):
            raise SystemExit(
                "Some qualified hitter-seasons on the leaderboard have no priced pitches. "
                "Rerun 04_build_chase_leaderboard.py."
            )

        self.keys = keys

        # Which half of its season a game falls in, by date: False up to
        # the season's median game date, True after it. Every game of
        # one date is on the same side.
        self.after_median_date = None

        if "game_date" in plate_appearances:

            games = plate_appearances[["game_year", "game_pk", "game_date"]].drop_duplicates()

            if games["game_pk"].duplicated().any():
                raise SystemExit("A game has more than one date or season in the plate-appearance table.")

            dates = pd.to_datetime(games["game_date"])
            median_date = dates.groupby(games["game_year"]).transform(
                lambda season_dates: season_dates.sort_values().iloc[(len(season_dates) - 1) // 2]
            )
            self.after_median_date = pd.Series(
                (dates > median_date).to_numpy(), index=games["game_pk"].to_numpy()
            )

        # How much larger a hitter-season's standard error is when pitches
        # are clustered by game (and by plate appearance) than when they
        # are taken as independent, which is what step 04 does.
        self.clustered_error_ratio = {"game": self._clustered_ratio(self.game_pk)}

        if "at_bat_number" in pitches:
            self.clustered_error_ratio["plate_appearance"] = self._clustered_ratio(
                self.game_pk, pitches["at_bat_number"].to_numpy()
            )

    def _clustered_ratio(self, *cluster):
        """Cluster-robust standard error of each hitter-season's mean runs
        saved over the independent-pitches one: the sum over clusters of
        the squared sum of residuals, times G / (G - 1), against the sum
        of squared residuals times n / (n - 1)."""

        total = self.parts.sum(axis=1)
        seen = np.bincount(self.group, minlength=self.groups).astype(float)
        mean = np.bincount(self.group, weights=total, minlength=self.groups) / seen
        residual = total - mean[self.group]

        frame = pd.DataFrame({"group": self.group, "residual": residual})
        names = ["group"]

        for number, values in enumerate(cluster):
            frame[f"cluster_{number}"] = values
            names.append(f"cluster_{number}")

        sums = frame.groupby(names, sort=False)["residual"].sum().reset_index()
        clusters = np.bincount(sums["group"], minlength=self.groups).astype(float)

        with np.errstate(divide="ignore", invalid="ignore"):
            clustered = (
                np.bincount(sums["group"], weights=sums["residual"] ** 2, minlength=self.groups)
                * clusters / (clusters - 1)
            )
            independent = (
                np.bincount(self.group, weights=residual ** 2, minlength=self.groups)
                * seen / (seen - 1)
            )
            ratio = np.sqrt(clustered / independent)

        return np.where(np.isfinite(ratio), ratio, np.nan)

    def group_of(self, batters, season):
        """Group index of each (batter, season); -1 where he has no pitches."""

        wanted = np.asarray(batters) * 10000 + season
        position = np.clip(np.searchsorted(self.keys, wanted), 0, self.groups - 1)
        return np.where(self.keys[position] == wanted, position, -1)

    def statistics(self, rows=None, games=None):
        """
        Per hitter-season, over the pitches in `rows` (a boolean mask;
        all of them if None): pitches seen, chase rate in percent, the four
        parts per 600 PA and their 4 x 4 sampling covariance (pitches
        independent, sample covariance over n - 1, as step 04's standard
        error).

        The per-600-PA scale is the hitter's full-season pitches per PA,
        unless `games` (a boolean mask over the plate-appearance table's
        rows) is given: then it is the pitches in `rows` over the plate
        appearances in `games`.
        """

        if rows is None:
            group, parts, is_chase = self.group, self.parts, self.is_chase
        else:
            group, parts, is_chase = self.group[rows], self.parts[rows], self.is_chase[rows]

        seen = np.bincount(group, minlength=self.groups).astype(float)
        some = np.where(seen > 0, seen, np.nan)
        several = np.where(seen > 1, seen - 1, np.nan)

        mean = np.column_stack([
            np.bincount(group, weights=parts[:, j], minlength=self.groups) for j in range(4)
        ]) / some[:, None]

        covariance = np.empty((self.groups, 4, 4))

        for i in range(4):
            for j in range(i, 4):
                cross = np.bincount(group, weights=parts[:, i] * parts[:, j], minlength=self.groups)
                covariance[:, i, j] = (cross - seen * mean[:, i] * mean[:, j]) / several
                covariance[:, j, i] = covariance[:, i, j]

        if games is None:
            plate_appearances, pitches_for_scale = self.plate_appearances, self.opportunities
        else:
            plate_appearances = np.bincount(
                self.pa_group[games], weights=self.pa_count[games], minlength=self.groups
            )
            pitches_for_scale = seen

        with np.errstate(divide="ignore", invalid="ignore"):
            scale = pitches_for_scale / plate_appearances * PLATE_APPEARANCES_PER_SEASON

        return {
            "pitches": seen,
            "chase_rate": 100 * np.bincount(group, weights=is_chase, minlength=self.groups) / some,
            "parts": mean * scale[:, None],
            "covariance": covariance / some[:, None, None] * (scale ** 2)[:, None, None],
            "scale": scale,
            "plate_appearances": plate_appearances,
        }


def project(parts, covariance, onto):
    """The parts and their sampling covariance under a coarser split
    (`onto` has one row per new part, one column per original part)."""

    return parts @ onto.T, np.einsum("ai,nij,bj->nab", onto, covariance, onto)


# --------------------------------------------------
# EVERY ESTIMATOR, FOR ONE FIT SAMPLE
# --------------------------------------------------

def shrink_one_part(values, variances):
    """A part shrunk on its own: DerSimonian-Laird toward its own mean."""

    errors = np.sqrt(variances)
    tau_squared, target, _ = cm.estimate_between_hitter_variance(values, errors)
    return cm.shrink(values, errors, tau_squared, target)[0]


def shrink_every_way(parts, covariance, iterations=cm.SHRINKAGE_EM_ITERATIONS,
                     joint=("joint_count", "two_part", "count_x_mechanism")):
    """
    Every method's estimate of the total for one set of hitters (one
    season's qualified hitters, over whatever games were fit on).

    Returns a DataFrame with one column per method, in runs per 600 PA,
    and a dict of what the tables need beside it: the targets, tau, the
    two-part prior (the plain means used, the EM's fitted means and its
    covariance), the posterior parts, and each model's own posterior
    variance of the total.

    iterations and joint are for the level's resamples only (level_refit):
    fewer EM steps, and only the joint models named (the columns of the
    others are left out). Everything else uses the defaults.
    """

    total = parts.sum(axis=1)
    variance = covariance.sum(axis=(1, 2))
    error = np.sqrt(variance)

    tau_squared, target, _ = cm.estimate_between_hitter_variance(total, error)
    today, factor = cm.shrink(total, error, tau_squared, target)

    random_effects = 1.0 / (variance + tau_squared)
    random_effects_mean = np.sum(random_effects * total) / np.sum(random_effects)
    plain_mean = float(np.mean(total))

    estimates = {
        "raw": total,
        "total": today,
        "total_re_target": total - factor * (total - random_effects_mean),
        "total_plain_target": total - factor * (total - plain_mean),
    }

    by_count, count_covariance = project(parts, covariance, COUNT)
    by_mechanism, mechanism_covariance = project(parts, covariance, MECHANISM)

    estimates["independent_count"] = (
        shrink_one_part(by_count[:, 0], count_covariance[:, 0, 0])
        + shrink_one_part(by_count[:, 1], count_covariance[:, 1, 1])
    )
    estimates["independent_parts"] = (
        shrink_one_part(by_mechanism[:, 0], mechanism_covariance[:, 0, 0])
        + shrink_one_part(by_mechanism[:, 1], mechanism_covariance[:, 1, 1])
    )
    estimates["raw_choices_shrunk_contact"] = (
        by_mechanism[:, 0] + shrink_one_part(by_mechanism[:, 1], mechanism_covariance[:, 1, 1])
    )

    details = {
        "tau": np.sqrt(tau_squared),
        "target": target,
        "random_effects_mean": random_effects_mean,
        "plain_mean": plain_mean,
        "variance": variance,
        "posterior_variance": {"raw": variance, "total": variance * (1 - factor)},
    }

    for name, (values, sampling) in {
        "joint_count": (by_count, count_covariance),
        "two_part": (by_mechanism, mechanism_covariance),
        "count_x_mechanism": (parts, covariance),
    }.items():

        if name not in joint:
            continue

        if name == "two_part":
            # step 04's prior: the plain means, with the free-mean EM's
            # covariance
            prior_mean, fitted_mean, prior = cm.two_part_prior(
                values, sampling, iterations=iterations
            )
        else:
            prior_mean, prior = cm.fit_component_prior(values, sampling, iterations=iterations)

        posterior, posterior_covariance, _ = cm.shrink_components(
            values, sampling, prior_mean, prior
        )
        estimates[name] = posterior.sum(axis=1)
        details["posterior_variance"][name] = posterior_covariance.sum(axis=(1, 2))

        if name == "two_part":
            details["prior_mean"] = prior_mean
            details["fitted_mean"] = fitted_mean
            details["prior"] = prior
            details["raw_parts"] = values
            details["sampling"] = sampling
            details["posterior_parts"] = posterior

            # The same spread with the prior means at the EM's fitted
            # means: the version step 04 saved until 2026-12-06. Its
            # posterior covariance is the same as the saved number's.
            fitted_posterior, fitted_covariance, _ = cm.shrink_components(
                values, sampling, fitted_mean, prior
            )
            estimates["two_part_fitted_mean"] = fitted_posterior.sum(axis=1)
            details["posterior_variance"]["two_part_fitted_mean"] = fitted_covariance.sum(axis=(1, 2))

    return pd.DataFrame(estimates)[[method for method in METHODS if method in estimates]], details


# --------------------------------------------------
# SCORING ON GAMES THE FIT DID NOT SEE
# --------------------------------------------------

def scored_rows(test, season, fold, batters, estimates, details, target, target_variance,
                chase_rate, weight, points_per_run):
    """One row per hitter: every method's prediction beside the target."""

    rows = estimates.add_prefix("prediction_")
    rows.insert(0, "test", test)
    rows.insert(1, "season", int(season))
    rows.insert(2, "fold", int(fold))
    rows.insert(3, "batter", np.asarray(batters))
    rows["target"] = target
    rows["target_variance"] = target_variance
    rows["chase_rate"] = chase_rate
    rows["weight"] = weight
    rows["points_per_run"] = points_per_run

    for method, variance in details["posterior_variance"].items():
        rows[f"model_variance_{method}"] = variance

    return rows


def fold_rows(data, test, seasons, fold_of_game, folds, score_one_fold, own_scale=False):
    """
    Fit on some games and score others, one season at a time over the
    qualified hitters.

    fold_of_game maps game_pk (an array) to a fold number. With
    score_one_fold True the fit is every other fold and the target is
    fold f (two thirds, three quarters); otherwise the fit is fold f and
    the target every other fold (which, with two folds, is the same thing).
    """

    pitch_fold = fold_of_game(data.game_pk, data.pitch_season)
    game_fold = fold_of_game(data.pa_game, data.season[data.pa_group])
    out = []

    for fold in range(folds):

        in_fold = pitch_fold == fold
        fit_rows = ~in_fold if score_one_fold else in_fold
        fit_games = None
        target_games = None

        if own_scale:
            games_in_fold = game_fold == fold
            fit_games = ~games_in_fold if score_one_fold else games_in_fold
            target_games = ~fit_games

        fit = data.statistics(fit_rows, fit_games)
        target = data.statistics(~fit_rows, target_games)

        for season in seasons:

            keep = (
                (data.season == season) & data.qualified
                & (fit["pitches"] > 1) & (target["pitches"] > 1)
            )

            if keep.sum() < 3 * PLACE_SIZE:
                continue

            estimates, details = shrink_every_way(fit["parts"][keep], fit["covariance"][keep])

            out.append(scored_rows(
                test, season, fold, data.batter[keep], estimates, details,
                target["parts"][keep].sum(axis=1),
                target["covariance"][keep].sum(axis=(1, 2)),
                fit["chase_rate"][keep],
                np.ones(int(keep.sum())),
                data.points_per_run[keep],
            ))

    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def parity(divisor):
    return lambda game_pk, season: game_pk % divisor


def by_date(data):
    """0 for a game played on or before its season's median game date, 1
    for a later one. The split is on the date and not on game_pk, which
    does not follow the calendar."""

    if data.after_median_date is None:
        raise SystemExit("The plate-appearance table carries no game_date, so there is no split by date.")

    def fold_of_game(game_pk, season):

        later = data.after_median_date.reindex(game_pk)

        if later.isna().any():
            raise SystemExit("Some games have priced pitches and no date.")

        return later.to_numpy().astype(int)

    return fold_of_game


def full_season_fits(data, seasons):
    """Every method on the full season, one season at a time. Returns
    {season: (table indexed by batter, details)}."""

    full = data.statistics()
    fits = {}

    for season in seasons:

        keep = (data.season == season) & data.qualified
        estimates, details = shrink_every_way(full["parts"][keep], full["covariance"][keep])
        estimates.index = pd.Index(data.batter[keep], name="batter")
        details["chase_rate"] = full["chase_rate"][keep]
        details["points_per_run"] = data.points_per_run[keep]
        details["pitches"] = full["pitches"][keep]
        fits[season] = (estimates, details)

    return fits, full


def next_season_rows(data, fits, full, pairs):
    """
    Season t's estimates against season t+1's raw value: once for the
    hitters qualified in both seasons, once with the second season open
    to SECOND_SEASON_MINIMUM_PA plate appearances, weighted by its pitches.
    """

    out = []

    for first, second in pairs:

        estimates, details = fits[first]
        batters = estimates.index.to_numpy()
        later = data.group_of(batters, second)
        there = later >= 0
        at = np.where(there, later, 0)

        target = np.where(there, full["parts"][at].sum(axis=1), np.nan)
        target_variance = np.where(there, full["covariance"][at].sum(axis=(1, 2)), np.nan)
        pitches = np.where(there, data.opportunities[at], 0.0)
        plate_appearances = np.where(there, data.plate_appearances[at], 0.0)
        share = data.season_share[second]

        samples = {
            "next_season": there & data.qualified[at],
            "next_season_100_pa": (
                there
                & (plate_appearances >= np.round(SECOND_SEASON_MINIMUM_PA * share))
                & (pitches >= np.round(SECOND_SEASON_MINIMUM_OPPORTUNITIES * share))
                & np.isfinite(target_variance)
            ),
        }

        for test, keep in samples.items():

            if keep.sum() < 3 * PLACE_SIZE:
                continue

            kept_details = {
                "posterior_variance": {
                    method: variance[keep]
                    for method, variance in details["posterior_variance"].items()
                }
            }

            out.append(scored_rows(
                test, first, 0, batters[keep], estimates[keep].reset_index(drop=True),
                kept_details, target[keep], target_variance[keep], details["chase_rate"][keep],
                pitches[keep] if test == "next_season_100_pa" else np.ones(int(keep.sum())),
                details["points_per_run"][keep],
            ))

    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


# --------------------------------------------------
# SUMMARIES
# --------------------------------------------------

def weighted_slope(x, y, weight):
    """Slope of y on x, weighted."""

    x_mean = np.average(x, weights=weight)
    y_mean = np.average(y, weights=weight)
    spread = np.sum(weight * (x - x_mean) ** 2)

    return np.sum(weight * (x - x_mean) * (y - y_mean)) / spread if spread > 0 else np.nan


def chase_rate_tenth(rows):
    """0 (most selective) to 9 (heaviest chasers), by the fit sample's
    chase rate within each season and fold."""

    return (
        rows.groupby(["season", "fold"], sort=False)["chase_rate"]
        .transform(lambda rate: pd.qcut(rate.rank(method="first"), 10, labels=False))
        .to_numpy()
    )


def place_masks(rows, method, tenth=None):
    """Which rows sit at each of the four places, for one method. The top
    and bottom are the method's own ranking within each season and fold;
    the tenths are by the fit sample's chase rate, the same for every
    method."""

    groups = rows.groupby(["season", "fold"], sort=False)

    from_top = groups[f"prediction_{method}"].rank(ascending=False, method="first")
    from_bottom = groups[f"prediction_{method}"].rank(ascending=True, method="first")

    if tenth is None:
        tenth = chase_rate_tenth(rows)

    return {
        "own_top15": (from_top <= PLACE_SIZE).to_numpy(),
        "own_bottom15": (from_bottom <= PLACE_SIZE).to_numpy(),
        "selective_decile": tenth == 0,
        "heavy_decile": tenth == 9,
    }


class HitterBootstrap:
    """Resamples whole hitters: every row of a hitter (all his seasons
    and folds) is drawn together. One set of draws per test, shared by
    every statistic, so differences between methods are paired."""

    def __init__(self, batters, seed):
        self.code, hitters = pd.factorize(np.asarray(batters))
        self.hitters = len(hitters)
        rng = np.random.default_rng(seed)
        self.draws = rng.integers(0, self.hitters, size=(BOOTSTRAP_RESAMPLES, self.hitters))

    def ratio(self, numerator, denominator):
        """Resampled sum(numerator) / sum(denominator), rows summed by hitter."""

        top = np.bincount(self.code, weights=numerator, minlength=self.hitters)
        bottom = np.bincount(self.code, weights=denominator, minlength=self.hitters)

        with np.errstate(divide="ignore", invalid="ignore"):
            return top[self.draws].sum(axis=1) / bottom[self.draws].sum(axis=1)


def summarise_test(rows, test, seed=BOOTSTRAP_SEED):
    """
    One row per method for one test (pooled over its seasons and folds),
    and one row per season x fold x method.
    """

    weight = rows["weight"].to_numpy()
    target = rows["target"].to_numpy()
    points = rows["points_per_run"].to_numpy()
    bootstrap = HitterBootstrap(rows["batter"], seed)

    today_error = target - rows[f"prediction_{TODAY}"].to_numpy()
    today_squared = today_error ** 2
    today_mse = np.average(today_squared, weights=weight)
    target_noise = np.average(rows["target_variance"].to_numpy(), weights=weight)

    tenth = chase_rate_tenth(rows)
    today_places = place_masks(rows, TODAY, tenth)
    season_fold = rows.groupby(["season", "fold"], sort=False).ngroup().to_numpy()
    season_code = rows["season"].to_numpy()

    def by(codes, values):
        frame = pd.DataFrame({"code": codes, "top": weight * values, "bottom": weight})
        sums = frame.groupby("code").sum()
        return sums["top"] / sums["bottom"]

    today_by_season = by(season_code, today_squared)
    today_by_fold = by(season_fold, today_squared)

    summary, detail = [], []

    for method in METHODS:

        prediction = rows[f"prediction_{method}"].to_numpy()
        error = target - prediction
        squared = error ** 2
        difference = squared - today_squared
        mse = np.average(squared, weights=weight)

        resampled = bootstrap.ratio(weight * difference, weight)
        by_season = by(season_code, squared)
        by_fold = by(season_fold, squared)

        slopes = [
            weighted_slope(prediction[season_fold == code], target[season_fold == code],
                           weight[season_fold == code])
            for code in np.unique(season_fold)
        ]

        move = prediction - rows[f"prediction_{TODAY}"].to_numpy()

        row = {
            "test": test,
            "method": method,
            "label": METHODS[method],
            "rows": len(rows),
            "hitters": bootstrap.hitters,
            "seasons": int(len(today_by_season)),
            "folds": int(len(today_by_fold)),
            "weighted": bool(np.ptp(weight) > 0),
            "mse": mse,
            "mse_today": today_mse,
            "difference": mse - today_mse,
            "difference_pct": 100 * (mse / today_mse - 1),
            "ci_low": np.percentile(resampled, 2.5) if method != TODAY else 0.0,
            "ci_high": np.percentile(resampled, 97.5) if method != TODAY else 0.0,
            "share_of_resamples_better": float((resampled < 0).mean()) if method != TODAY else np.nan,
            "seasons_better": int((by_season < today_by_season).sum()),
            "folds_better": int((by_fold < today_by_fold).sum()),
            # the error with the target's own sampling noise taken out
            "excess": mse - target_noise,
            "excess_vs_today_pct": 100 * ((mse - target_noise) / (today_mse - target_noise) - 1),
            "slope": float(np.mean(slopes)),
            # how much of the move away from today's number the held-out
            # games side with: 1 = all of it, 0 = the move is noise
            # (left blank for today's own row and for the re-targeted ones,
            # whose move is one level shift a fold, not a move per hitter)
            "slope_of_miss_on_move": (
                weighted_slope(move, today_error, weight)
                if method != TODAY and method not in LEVEL_ONLY else np.nan
            ),
            # the level: positive means the held-out games came out above
            # the number on average, so the number sits too low
            "mean_miss": np.average(error, weights=weight),
            "mean_miss_se": bootstrap.ratio(weight * error, weight).std(),
            "folds_with_positive_mean_miss": int((by(season_fold, error) > 0).sum()),
        }

        model_column = f"model_variance_{method}"
        row["model_error_variance"] = (
            np.average(rows[model_column].to_numpy(), weights=weight)
            if model_column in rows else np.nan
        )

        places = place_masks(rows, method, tenth)
        squared_misses, today_squared_misses = 0.0, 0.0

        for place in PLACES:

            here = places[place].astype(float) * weight
            there = today_places[place].astype(float) * weight

            miss = np.sum(here * error) / np.sum(here)
            today_miss = np.sum(there * today_error) / np.sum(there)

            resampled_miss = bootstrap.ratio(here * error, here)
            resampled_today = bootstrap.ratio(there * today_error, there)

            row[place] = miss
            row[f"{place}_se"] = np.nanstd(resampled_miss)
            row[f"{place}_points"] = np.sum(here * error * points) / np.sum(here)
            # how much larger the miss is than today's at the same place,
            # with the standard error of that difference
            row[f"{place}_worse_than_today"] = abs(miss) - abs(today_miss)
            row[f"{place}_worse_than_today_se"] = np.nanstd(
                np.abs(resampled_miss) - np.abs(resampled_today)
            )

            squared_misses += miss ** 2
            today_squared_misses += today_miss ** 2

        row["sum_of_squared_misses"] = squared_misses
        row["sum_of_squared_misses_today"] = today_squared_misses
        summary.append(row)

        for (season, fold), part in rows.groupby(["season", "fold"], sort=False):

            index = part.index.to_numpy()
            part_weight = weight[index]
            part_error = error[index]
            part_row = {
                "test": test,
                "season": int(season),
                "fold": int(fold),
                "method": method,
                "hitters": len(part),
                "mse": np.average(part_error ** 2, weights=part_weight),
                "mse_today": np.average(today_squared[index], weights=part_weight),
                "excess": (
                    np.average(part_error ** 2, weights=part_weight)
                    - np.average(part["target_variance"].to_numpy(), weights=part_weight)
                ),
                "slope": weighted_slope(prediction[index], target[index], part_weight),
                "mean_miss": np.average(part_error, weights=part_weight),
            }

            for place in PLACES:
                here = places[place][index]
                part_row[place] = (
                    np.average(part_error[here], weights=part_weight[here]) if here.any() else np.nan
                )

            detail.append(part_row)

    return pd.DataFrame(summary), pd.DataFrame(detail)


def chase_rate_ends(rows, test):
    """
    The limitation in one table: at the two ends of the fit sample's
    chase rate, how far today's number was pulled (applied), how far the
    held-out games say it should have been (warranted), and the miss that
    leaves, for today's number and the two-part one. Runs per 600 PA and
    Chase+ points.
    """

    places = place_masks(rows, TODAY)
    bootstrap = HitterBootstrap(rows["batter"], BOOTSTRAP_SEED)
    target = rows["target"].to_numpy()
    raw = rows["prediction_raw"].to_numpy()
    today = rows[f"prediction_{TODAY}"].to_numpy()
    two_part = rows["prediction_two_part"].to_numpy()
    points = rows["points_per_run"].to_numpy()
    out = []

    for place, end in (("heavy_decile", "heaviest-chasing tenth"),
                       ("selective_decile", "most selective tenth")):

        here = places[place].astype(float)

        def mean(values):
            return np.sum(here * values) / np.sum(here)

        applied = mean(today - raw)
        miss = mean(target - today)

        out.append({
            "test": test,
            "fit_share": FIT_SHARE.get(test, np.nan),
            "end": end,
            "rows": int(here.sum()),
            "applied_shrink_runs": applied,
            "applied_shrink_points": mean((today - raw) * points),
            "warranted_shrink_runs": mean(target - raw),
            "miss_today_runs": miss,
            "miss_today_runs_se": np.nanstd(bootstrap.ratio(here * (target - today), here)),
            "miss_today_points": mean((target - today) * points),
            "miss_today_points_se": np.nanstd(
                bootstrap.ratio(here * (target - today) * points, here)
            ),
            # the share of the pull the held-out games do not back
            "unwarranted_share": miss / -applied if applied != 0 else np.nan,
            "miss_two_part_runs": mean(target - two_part),
            "miss_two_part_runs_se": np.nanstd(bootstrap.ratio(here * (target - two_part), here)),
            "miss_two_part_points": mean((target - two_part) * points),
            "share_of_miss_removed": (
                1 - abs(mean(target - two_part)) / abs(miss) if miss != 0 else np.nan
            ),
        })

    return out


# --------------------------------------------------
# THE LEVEL, ON THE SAMPLE A NUMBER IS FIT ON
# --------------------------------------------------

def full_season_rows(fits):
    """The full-season fits as one row per hitter-season, in the layout
    of the scored rows (prediction_<method>, season, batter,
    points_per_run). These are the numbers step 04 saves."""

    out = []

    for season, (estimates, details) in fits.items():
        rows = estimates.add_prefix("prediction_").reset_index(drop=True)
        rows.insert(0, "season", int(season))
        rows.insert(1, "batter", estimates.index.to_numpy())
        rows["points_per_run"] = details["points_per_run"]
        out.append(rows)

    return pd.concat(out, ignore_index=True)


def season_inputs(data, full, seasons):
    """The full-season parts of every qualified hitter-season, stacked
    over seasons, for level_refit."""

    keep = np.isin(data.season, seasons) & data.qualified
    return {
        "parts": full["parts"][keep],
        "covariance": full["covariance"][keep],
        "season": data.season[keep],
        "batter": np.asarray(data.batter[keep]),
        "points_per_run": data.points_per_run[keep],
    }


def refit_levels(inputs, rows, iterations):
    """The level of every refit method on the hitter-season rows given
    (indices into inputs, repeats allowed): each season refit on its own
    rows, the gaps pooled over every row as level_against_raw pools them.
    Returns {method: (runs, points)}."""

    gap_sum, points_sum = {}, {}
    count = 0

    for season in np.unique(inputs["season"][rows]):

        mine = rows[inputs["season"][rows] == season]
        estimates, _ = shrink_every_way(
            inputs["parts"][mine], inputs["covariance"][mine],
            iterations=iterations, joint=LEVEL_REFIT_JOINT,
        )
        raw = estimates["raw"].to_numpy()
        points = inputs["points_per_run"][mine]

        for method in estimates.columns:
            gap = raw - estimates[method].to_numpy()
            gap_sum[method] = gap_sum.get(method, 0.0) + gap.sum()
            points_sum[method] = points_sum.get(method, 0.0) + (gap * points).sum()

        count += len(mine)

    return {method: (gap_sum[method] / count, points_sum[method] / count) for method in gap_sum}


def level_refit(inputs, resamples=LEVEL_REFIT_RESAMPLES, iterations=LEVEL_REFIT_EM_ITERATIONS,
                seed=BOOTSTRAP_SEED):
    """
    The full-season level's sampling error with the fit inside it. Whole
    hitters are resampled (every season of a drawn hitter comes along, as
    often as he is drawn) and every number in LEVEL_REFIT_JOINT and every
    one-factor number is refit, season by season, on each resample: the
    target, tau and the two-part prior move with the hitters drawn, as
    they would with another set of hitters.

    Returns a DataFrame indexed by method: the SE in runs and in points,
    the 95% percentile interval, the share of resamples whose level has
    the sign of the real sample's, and the check of the reduced EM count
    against the full one on the real sample (largest absolute difference
    of a level, runs per 600 PA).
    """

    every_row = np.arange(len(inputs["season"]))
    full_count = refit_levels(inputs, every_row, cm.SHRINKAGE_EM_ITERATIONS)
    reduced = refit_levels(inputs, every_row, iterations)
    em_check = max(abs(full_count[method][0] - reduced[method][0]) for method in full_count)

    if em_check > LEVEL_REFIT_EM_TOLERANCE:
        raise SystemExit(
            f"The level at {iterations} EM steps differs from {cm.SHRINKAGE_EM_ITERATIONS} by "
            f"{em_check:.2g} runs on the real sample; raise LEVEL_REFIT_EM_ITERATIONS."
        )

    code, hitters = pd.factorize(inputs["batter"])
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(hitters), size=(resamples, len(hitters)))
    levels = {method: [] for method in full_count}

    for draw in draws:
        times_drawn = np.bincount(draw, minlength=len(hitters))
        rows = np.repeat(every_row, times_drawn[code])
        for method, value in refit_levels(inputs, rows, iterations).items():
            levels[method].append(value)

    out = {}

    for method, values in levels.items():
        values = np.asarray(values)
        sign = np.sign(full_count[method][0])
        out[method] = {
            "se": float(values[:, 0].std()),
            "points_se": float(values[:, 1].std()),
            "ci_low": float(np.percentile(values[:, 0], 2.5)),
            "ci_high": float(np.percentile(values[:, 0], 97.5)),
            "resamples_same_sign": float(np.mean(np.sign(values[:, 0]) == sign)) if sign else np.nan,
            "resamples": int(resamples),
            "em_iterations": int(iterations),
            "em_check": float(em_check),
        }

    return pd.DataFrame(out).T


def level_against_raw(rows, design, seed=BOOTSTRAP_SEED, refit=None):
    """
    Where each number's mean sits against the plain mean of the same
    hitters' raw numbers: the mean of (raw minus the number) over the
    rows, in runs per 600 PA and in points. Positive means the number
    sits below raw (too low), negative above it (too high).

    Every prediction_<method> column in rows is fit on the same sample
    as prediction_raw, and raw is unbiased for a hitter whatever the
    sample, so this is the level error of a number fit on that much of a
    season. It uses no held-out games. On a design that scores both
    directions of a season it equals that design's mean miss exactly.

    Its standard error: for a method in refit (level_refit's frame, the
    full seasons), whole hitters resampled with every number refit
    (se_basis SE_REFIT). Otherwise whole hitters resampled with the fits
    held fixed (SE_FITS_FIXED): that measures how much the pull differs
    between hitters, not how uncertain the level is, and runs several
    times the refit figure on full seasons, so no significance is read
    from it. Either way the fits-held-fixed figure is kept in its own
    column, and beside it the season-to-season SE (SD of the season
    means / sqrt of the seasons) and the seasons with the level's sign.
    """

    bootstrap = HitterBootstrap(rows["batter"], seed)
    raw = rows["prediction_raw"].to_numpy()
    points = rows["points_per_run"].to_numpy()
    season = rows["season"].to_numpy()
    ones = np.ones(len(rows))
    out = []

    for method in METHODS:

        gap = raw - rows[f"prediction_{method}"].to_numpy()
        by_season = pd.Series(gap).groupby(season).mean()
        by_season_points = pd.Series(gap * points).groupby(season).mean()
        level = float(gap.mean())
        fixed_se = float(bootstrap.ratio(gap, ones).std())
        fixed_points_se = float(bootstrap.ratio(gap * points, ones).std())
        refit_row = refit.loc[method] if refit is not None and method in refit.index else None
        # an exact zero that floating point left at -1e-17 has no sign
        sign = 0.0 if abs(level) < 1e-12 else np.sign(level)
        season_sign = np.where(by_season.abs() < 1e-12, 0.0, np.sign(by_season))

        out.append({
            "test": f"level_{design}",
            "method": method,
            "label": METHODS[method],
            "rows": len(rows),
            "hitters": bootstrap.hitters,
            "seasons": int(len(by_season)),
            "fit_share": LEVEL_FIT_SHARE.get(design, np.nan),
            "raw_minus_number": level,
            "raw_minus_number_se": fixed_se if refit_row is None else float(refit_row["se"]),
            "raw_minus_number_points": float((gap * points).mean()),
            "raw_minus_number_points_se": (
                fixed_points_se if refit_row is None else float(refit_row["points_se"])
            ),
            "se_basis": SE_FITS_FIXED if refit_row is None else SE_REFIT,
            "raw_minus_number_ci_low": np.nan if refit_row is None else float(refit_row["ci_low"]),
            "raw_minus_number_ci_high": np.nan if refit_row is None else float(refit_row["ci_high"]),
            "resamples_same_sign": (
                np.nan if refit_row is None else float(refit_row["resamples_same_sign"])
            ),
            "refit_resamples": np.nan if refit_row is None else int(refit_row["resamples"]),
            "refit_em_iterations": np.nan if refit_row is None else int(refit_row["em_iterations"]),
            "refit_em_check_runs": np.nan if refit_row is None else float(refit_row["em_check"]),
            "raw_minus_number_se_fits_fixed": fixed_se,
            "raw_minus_number_points_se_fits_fixed": fixed_points_se,
            "raw_minus_number_season_se": (
                float(by_season.std(ddof=1) / np.sqrt(len(by_season))) if len(by_season) > 1 else np.nan
            ),
            "raw_minus_number_points_season_se": (
                float(by_season_points.std(ddof=1) / np.sqrt(len(by_season)))
                if len(by_season) > 1 else np.nan
            ),
            "seasons_with_number_below_raw": int((by_season > 0).sum()),
            "seasons_same_sign": int((season_sign == sign).sum()),
        })

    return pd.DataFrame(out)


# --------------------------------------------------
# THE DECISION RULE
# --------------------------------------------------

def gate_a1(row, seasons_needed):
    """Split halves: lower error, interval excluding zero, enough seasons.
    seasons_needed None skips the season count (a single-season fold)."""

    holds = bool(row["difference"] < 0 and row["ci_high"] < 0)

    if seasons_needed is not None:
        holds = holds and bool(row["seasons_better"] >= seasons_needed)

    return holds


def gate_a2(row, pairs_needed):
    """Next season, one sample: lower error, and the interval excludes
    zero or enough season pairs agree. It needs several pairs: a single
    pair is read by read_next_season, not by this gate."""

    if not row["difference"] < 0:
        return False

    return bool(row["ci_high"] < 0 or row["seasons_better"] >= pairs_needed)


def gate_a3(row):
    """Calibration against today's: no place worse by more than the
    allowed standard errors, and the squared misses add up to less."""

    no_place_worse = all(
        row[f"{place}_worse_than_today"]
        <= CALIBRATION_SE_ALLOWED * row[f"{place}_worse_than_today_se"]
        for place in PLACES
    )

    return bool(no_place_worse and row["sum_of_squared_misses"] < row["sum_of_squared_misses_today"])


def decide(a1, a2, a3):
    """The verdict and the gate that decided it."""

    if not a1:
        return "DROP", "A1 (split halves) fails"

    if a1 and a2 and a3:
        return "ADOPT", "A1, A2 and A3 all hold"

    failed = [name for name, holds in (("A2 (next season)", a2), ("A3 (calibration)", a3)) if not holds]

    return "KEEP BESIDE", "A1 holds, " + " and ".join(failed) + (" fails" if len(failed) == 1 else " fail")


def apply_rule(summary, split_test, next_tests, seasons_needed, pairs_needed, name):
    """The rule for every challenger, from the summary rows."""

    rows = []
    indexed = summary.set_index(["test", "method"])

    for method in METHODS:

        if method == TODAY:
            continue

        split = indexed.loc[(split_test, method)]
        a1 = gate_a1(split, seasons_needed)
        a2_each = {test: gate_a2(indexed.loc[(test, method)], pairs_needed) for test in next_tests}
        a2 = all(a2_each.values())
        a3 = gate_a3(split)
        verdict, decided_by = decide(a1, a2, a3)

        row = {
            "test": name,
            "method": method,
            "label": METHODS[method],
            "gate_a1": a1,
            "gate_a2": a2,
            "gate_a3": a3,
            "verdict": verdict,
            "decided_by": decided_by,
            # not a gate: the level on split halves, beside the verdict
            "mean_miss": split["mean_miss"],
            "mean_miss_se": split["mean_miss_se"],
        }

        for test, holds in a2_each.items():
            row[f"gate_a2_{test}"] = holds

        rows.append(row)

    return pd.DataFrame(rows)


# --------------------------------------------------
# THE 2027 FOLD
# --------------------------------------------------

def read_next_season(wide, qualified):
    """
    One season pair, read from its interval and not from its sign. `wide`
    is the summary row of the 100 PA pitch-weighted sample, `qualified`
    the row of the hitters qualified in both seasons.

      "for"           the 95% interval of the difference on the wide
                      sample lies below zero, and the error is lower on
                      the qualified sample too
      "against"       the interval lies above zero, and the error is
                      higher on the qualified sample too
      "inconclusive"  anything else
    """

    if wide["ci_high"] < 0 and qualified["difference"] < 0:
        return "for"

    if wide["ci_low"] > 0 and qualified["difference"] > 0:
        return "against"

    return "inconclusive"


def decide_fold(split, a3, next_season):
    """The fold's reading and what decided it. `split` is the summary row
    of the score season's split halves."""

    a1 = gate_a1(split, None)

    if split["ci_low"] > 0:
        return "AGAINST", "worse on the season's split halves, interval excluding zero"

    if next_season == "against":
        return "AGAINST", "worse next season, interval excluding zero"

    if a1 and a3 and next_season == "for":
        return "SUPPORTS", "A1 and A3 hold and next season is better, interval excluding zero"

    open_questions = [
        words for words, settled in (
            ("the split-half interval spans zero", a1),
            ("A3 (calibration) fails", a3),
            ("the next-season interval spans zero", next_season == "for"),
        ) if not settled
    ]

    return "INCONCLUSIVE", " and ".join(open_questions)


def apply_fold_reading(summary, split_test, wide_test, qualified_test, name):
    """The fold's three-way reading for every challenger."""

    rows = []
    indexed = summary.set_index(["test", "method"])

    for method in METHODS:

        if method == TODAY:
            continue

        split = indexed.loc[(split_test, method)]
        wide = indexed.loc[(wide_test, method)]
        a3 = gate_a3(split)
        next_season = read_next_season(wide, indexed.loc[(qualified_test, method)])
        verdict, decided_by = decide_fold(split, a3, next_season)

        rows.append({
            "test": name,
            "method": method,
            "label": METHODS[method],
            "gate_a1": gate_a1(split, None),
            "gate_a3": a3,
            "next_season_reading": next_season,
            "verdict": verdict,
            "decided_by": decided_by,
            "mean_miss": split["mean_miss"],
            "mean_miss_se": split["mean_miss_se"],
        })

    return pd.DataFrame(rows)


def one_pair_at_a_time(tests):
    """
    The fold's next-season reading applied to each season pair the rule
    was set on, one pair at a time: what a single pair has been able to
    say. One row per pair x challenger.
    """

    wide, qualified = tests.get("next_season_100_pa"), tests.get("next_season")
    rows = []

    if wide is None or qualified is None or wide.empty or qualified.empty:
        return pd.DataFrame()

    for season in sorted(set(wide["season"]) & set(qualified["season"])):

        wide_summary = summarise_test(
            wide[wide["season"] == season].reset_index(drop=True), "next_season_100_pa"
        )[0].set_index("method")
        qualified_summary = summarise_test(
            qualified[qualified["season"] == season].reset_index(drop=True), "next_season"
        )[0].set_index("method")

        for method in METHODS:

            if method == TODAY:
                continue

            rows.append({
                "test": "next_season_one_pair",
                "season": int(season),
                "method": method,
                "label": METHODS[method],
                "rows": int(wide_summary.loc[method, "rows"]),
                "difference_pct": wide_summary.loc[method, "difference_pct"],
                "ci_low": wide_summary.loc[method, "ci_low"],
                "ci_high": wide_summary.loc[method, "ci_high"],
                "share_of_resamples_better": wide_summary.loc[method, "share_of_resamples_better"],
                "difference_pct_qualified_both": qualified_summary.loc[method, "difference_pct"],
                "next_season_reading": read_next_season(
                    wide_summary.loc[method], qualified_summary.loc[method]
                ),
            })

    return pd.DataFrame(rows)


def out_of_sample_fold(data, fit_season=OUT_OF_SAMPLE_FIT_SEASON,
                       score_season=OUT_OF_SAMPLE_SCORE_SEASON,
                       full_season_share=OUT_OF_SAMPLE_FULL_SEASON_SHARE):
    """
    The one test the rule's data cannot have shaped. Returns (status,
    summary, reading): status starts "waiting for <season>", with empty
    tables, until the pitch file and the leaderboard hold a finished
    score season.
    """

    waiting = f"waiting for {score_season}"
    empty = pd.DataFrame()

    if score_season not in data.seasons:
        return waiting, empty, empty

    share = data.season_share[score_season]

    if share < full_season_share:
        return (
            f"{waiting} to finish ({share:.0%} of a full season's games are in the pitch file; "
            f"the fold is scored once, at {full_season_share:.0%} or more)",
            empty, empty,
        )

    there = (data.season == score_season) & data.qualified

    if fit_season not in data.seasons or there.sum() < 3 * PLACE_SIZE:
        return waiting, empty, empty

    halves = fold_rows(data, "split_half", [score_season], parity(2), 2, score_one_fold=False)
    fits, full = full_season_fits(data, [fit_season])
    following = next_season_rows(data, fits, full, [(fit_season, score_season)])

    if halves.empty or following.empty or set(following["test"]) != {"next_season", "next_season_100_pa"}:
        return waiting, empty, empty

    summaries = [summarise_test(halves, "split_half")[0]]

    for test in ("next_season", "next_season_100_pa"):
        summaries.append(summarise_test(following[following["test"] == test].reset_index(drop=True), test)[0])

    summary = pd.concat(summaries, ignore_index=True)
    summary["test"] = summary["test"].map(lambda test: f"{score_season}_{test}")

    reading = apply_fold_reading(
        summary,
        f"{score_season}_split_half",
        f"{score_season}_next_season_100_pa",
        f"{score_season}_next_season",
        name=f"reading_of_the_{score_season}_fold",
    )

    status = f"scored on {score_season} ({share:.0%} of the fullest season's games)"

    return status, summary, reading


# --------------------------------------------------
# FULL-SEASON DESCRIPTION: MOVEMENT, TARGETS, SHAPE, REPEATABILITY, OFFENSE
# --------------------------------------------------

def beyond_chase_rate(values, chase_rate):
    """What is left of a number after a straight-line fit on chase rate."""

    slope, intercept = np.polyfit(chase_rate, values, 1)
    return values - (intercept + slope * chase_rate)


def describe_full_seasons(data, fits, offense):
    """One row per season x method for the full-season fits."""

    rows = []
    seasons = sorted(fits)

    for season in seasons:

        estimates, details = fits[season]
        points = details["points_per_run"]
        chase_rate = details["chase_rate"]
        today = estimates[TODAY].to_numpy()
        today_rank = pd.Series(today).rank(ascending=False).to_numpy()
        tenth = pd.qcut(pd.Series(chase_rate).rank(method="first"), 10, labels=False).to_numpy()
        hitters = len(estimates)
        raw_mean_points = float(np.mean(100 + estimates["raw"].to_numpy() * points))
        group = data.group_of(estimates.index.to_numpy(), season)

        variance = details["variance"]
        standardized = (
            (estimates["raw"].to_numpy() - details["random_effects_mean"])
            / np.sqrt(variance + details["tau"] ** 2)
        )

        same = offense[offense["game_year"] == season].set_index("batter") if offense is not None else None
        following = (
            offense[offense["game_year"] == season + 1].set_index("batter") if offense is not None else None
        )

        later = fits.get(season + 1)

        for method in METHODS:

            value = estimates[method].to_numpy()
            move = (value - today) * points
            rank = pd.Series(value).rank(ascending=False).to_numpy()

            row = {
                "test": "full_season",
                "season": int(season),
                "fold": np.nan,
                "method": method,
                "hitters": hitters,
                "mean_points": float(np.mean(100 + value * points)),
                # the level against the plain mean of the same hitters' raw numbers
                "mean_minus_raw_mean_points": float(np.mean(100 + value * points)) - raw_mean_points,
                # the same in runs per 600 PA and with the sign of a mean
                # miss: positive means the number sits below raw
                "mean_raw_minus_number_runs": float(np.mean(estimates["raw"].to_numpy() - value)),
                "move_mean_points": float(move.mean()),
                "move_sd_points": float(move.std(ddof=1)),
                "move_max_abs_points": float(np.abs(move).max()),
                "spearman_with_today": float(stats.spearmanr(value, today)[0]),
                "moved_5_points_or_more": int((np.abs(move) >= 5).sum()),
                "rank_moves_10_or_more": int((np.abs(rank - today_rank) >= 10).sum()),
                "top15_of_today_move_points": float(move[today_rank <= PLACE_SIZE].mean()),
                "bottom15_of_today_move_points": float(move[today_rank > hitters - PLACE_SIZE].mean()),
                "heavy_decile_move_points": float(move[tenth == 9].mean()),
                "selective_decile_move_points": float(move[tenth == 0].mean()),
                "heavy_decile_applied_shrink_points": float(
                    ((value - estimates["raw"].to_numpy()) * points)[tenth == 9].mean()
                ),
                "selective_decile_applied_shrink_points": float(
                    ((value - estimates["raw"].to_numpy()) * points)[tenth == 0].mean()
                ),
                "heavy_decile_applied_shrink_runs": float(
                    (value - estimates["raw"].to_numpy())[tenth == 9].mean()
                ),
                "selective_decile_applied_shrink_runs": float(
                    (value - estimates["raw"].to_numpy())[tenth == 0].mean()
                ),
                "r_squared_with_chase_rate": float(np.corrcoef(value, chase_rate)[0, 1] ** 2),
            }

            if method in details["posterior_variance"]:
                row["median_posterior_sd_points"] = float(
                    np.median(np.sqrt(details["posterior_variance"][method]) * points)
                )
                row["mean_posterior_variance_runs"] = float(
                    np.mean(details["posterior_variance"][method])
                )

            if method == "raw":
                # the shape of the spread between hitters, noise included
                row["skewness_standardized"] = float(stats.skew(standardized))
                row["excess_kurtosis_standardized"] = float(stats.kurtosis(standardized))
                row["r_standard_error_with_raw"] = float(
                    np.corrcoef(np.sqrt(variance), estimates["raw"].to_numpy())[0, 1]
                )
                row["target_points"] = float(100 + np.mean(estimates["raw"].to_numpy() * points))
                # step 04's standard error takes pitches as independent
                for clustered_by, ratio in data.clustered_error_ratio.items():
                    row[f"median_se_ratio_clustered_by_{clustered_by}"] = float(np.nanmedian(ratio[group]))
            elif method == TODAY:
                row["target_points"] = float(100 + details["target"] * points[0])
                row["tau_runs"] = float(details["tau"])
            elif method == "total_re_target":
                row["target_points"] = float(100 + details["random_effects_mean"] * points[0])
            elif method == "total_plain_target":
                row["target_points"] = float(100 + details["plain_mean"] * points[0])
            elif method == "two_part_fitted_mean":
                row["target_points"] = float(100 + details["fitted_mean"].sum() * points[0])
            elif method == "two_part":
                prior_mean, prior = details["prior_mean"], details["prior"]
                row["target_points"] = float(100 + prior_mean.sum() * points[0])
                # the prior means used (the plain means of the two parts)
                # beside the EM's fitted means, and how each part's noise
                # goes with its value
                for k, part in enumerate(("choices", "contact")):
                    row[f"prior_mean_{part}"] = float(prior_mean[k])
                    row[f"fitted_mean_{part}"] = float(details["fitted_mean"][k])
                    row[f"r_sampling_variance_with_value_{part}"] = float(
                        np.corrcoef(details["sampling"][:, k, k], details["raw_parts"][:, k])[0, 1]
                    )
                row["prior_sd_choices"] = float(np.sqrt(prior[0, 0]))
                row["prior_sd_contact"] = float(np.sqrt(prior[1, 1]))
                row["prior_correlation"] = float(prior[0, 1] / np.sqrt(prior[0, 0] * prior[1, 1]))
                sampling = details["sampling"]
                raw_parts = details["raw_parts"]
                row["median_sampling_sd_choices"] = float(np.sqrt(np.median(sampling[:, 0, 0])))
                row["median_sampling_sd_contact"] = float(np.sqrt(np.median(sampling[:, 1, 1])))
                row["reliability_choices"] = float(
                    prior[0, 0] / (prior[0, 0] + np.median(sampling[:, 0, 0]))
                )
                row["reliability_contact"] = float(
                    prior[1, 1] / (prior[1, 1] + np.median(sampling[:, 1, 1]))
                )
                row["reliability_total"] = float(
                    details["tau"] ** 2 / (details["tau"] ** 2 + np.median(variance))
                )
                # each part about its fitted (GLS) mean, as the total is
                # about the random-effects mean
                fitted_mean = details["fitted_mean"]
                for k, part in enumerate(("choices", "contact")):
                    scaled = (raw_parts[:, k] - fitted_mean[k]) / np.sqrt(prior[k, k] + sampling[:, k, k])
                    row[f"skewness_{part}"] = float(stats.skew(scaled))
                # the level of the saved number, part by part: each part's
                # gap (plain minus fitted mean) times the share of that
                # part a hitter's shrunk total keeps (column sums of W_i),
                # averaged over hitters; the two terms add up to the
                # season's mean of (raw minus the saved number)
                _, _, weights = cm.shrink_components(raw_parts, sampling, prior_mean, prior)
                kept = weights.sum(axis=1).mean(axis=0)
                for k, part in enumerate(("choices", "contact")):
                    row[f"weight_kept_{part}"] = float(kept[k])
                    row[f"level_term_{part}"] = float(kept[k] * (prior_mean[k] - fitted_mean[k]))
                # the spread between hitters, fit separately on the
                # heavier- and the lighter-chasing half
                heavier = chase_rate > np.median(chase_rate)
                raw_total = estimates["raw"].to_numpy()
                for label, half in (("heavier", heavier), ("lighter", ~heavier)):
                    tau_squared, _, _ = cm.estimate_between_hitter_variance(
                        raw_total[half], np.sqrt(variance[half])
                    )
                    row[f"tau_runs_{label}_chasing_half"] = float(np.sqrt(tau_squared))

            if same is not None:
                joined = pd.DataFrame({"value": value}, index=estimates.index).join(
                    same["runs_per_600_pa_without_chased_in_play"], how="inner"
                ).dropna()
                if len(joined) > 2:
                    row["r_same_season_offense"] = float(
                        joined["value"].corr(joined["runs_per_600_pa_without_chased_in_play"])
                    )
                joined = pd.DataFrame({"value": value}, index=estimates.index).join(
                    following["runs_per_600_pa"], how="inner"
                ).dropna()
                if len(joined) > 2:
                    row["r_next_season_offense"] = float(joined["value"].corr(joined["runs_per_600_pa"]))

            if later is not None:
                later_estimates, later_details = later
                both = estimates.index.intersection(later_estimates.index)
                first = estimates.loc[both, method].to_numpy()
                second = later_estimates.loc[both, method].to_numpy()
                row["pairs_with_next_season"] = len(both)
                row["year_to_year_r"] = float(np.corrcoef(first, second)[0, 1])
                row["r_with_next_season_raw"] = float(
                    np.corrcoef(first, later_estimates.loc[both, "raw"].to_numpy())[0, 1]
                )
                here = pd.Series(beyond_chase_rate(value, chase_rate), index=estimates.index)
                there = pd.Series(
                    beyond_chase_rate(later_estimates[method].to_numpy(), later_details["chase_rate"]),
                    index=later_estimates.index
                )
                row["year_to_year_r_beyond_chase_rate"] = float(
                    np.corrcoef(here.loc[both], there.loc[both])[0, 1]
                )

            rows.append(row)

    return pd.DataFrame(rows)


# --------------------------------------------------
# READING THE INPUTS
# --------------------------------------------------

def load(project_dir, expected_contact):
    """The priced pitches, plate appearances per game, the leaderboard and
    step 05's offense, for one run."""

    clean = project_dir / "data" / "cleaned"
    run = "xchase" if expected_contact else "chase"
    results = project_dir / "results" / run
    pitch_file = clean / ("xchase_costs_by_pitch.parquet" if expected_contact else "chase_costs_by_pitch.parquet")
    baseline_file = clean / "baseline_chase_pitches.parquet"
    board_file = results / "chase_cost_leaderboard_by_season.csv"
    offense_file = results / "hitter_value_leaderboard.csv"

    for needed in (pitch_file, baseline_file, board_file):
        if not needed.exists():
            raise SystemExit(f"{needed.relative_to(project_dir)} is missing.")

    pitches = pd.read_parquet(pitch_file, columns=[
        "game_pk", "at_bat_number", "batter", "game_year", "balls", "strikes", "distance_bucket",
        "is_chase", "chase_cost", "expected_cost_per_pitch", "runs_saved",
    ])

    appearances = pd.read_parquet(
        baseline_file,
        columns=["batter", "game_year", "game_pk", "game_date", "at_bat_number", "is_analyzable"]
    )
    game_dates = appearances[["game_pk", "game_date"]].drop_duplicates()

    if game_dates["game_pk"].duplicated().any():
        raise SystemExit("A game has more than one date in baseline_chase_pitches.parquet.")

    appearances = (
        appearances[appearances["is_analyzable"] == 1]
        [["batter", "game_year", "game_pk", "at_bat_number"]]
        .drop_duplicates()
        .groupby(["batter", "game_year", "game_pk"])
        .size()
        .rename("plate_appearances")
        .reset_index()
        .merge(game_dates, on="game_pk", how="left", validate="many_to_one")
    )

    board = pd.read_csv(board_file, encoding="utf-8")
    board = board.rename(columns=lambda name: name.replace("xchase_plus", "chase_plus"))

    offense = None
    if offense_file.exists():
        offense = pd.read_csv(offense_file, encoding="utf-8")[
            ["batter", "game_year", "runs_per_600_pa", "runs_per_600_pa_without_chased_in_play"]
        ]

    return pitches, appearances, board, offense, results


def check_reproduction(data, fits, board):
    """This script has to be testing step 04's numbers. Returns the
    largest differences, in Chase+ points; stops if the headline differs."""

    worst = {"chase_plus": 0.0, "chase_plus_two_part": np.nan, "scale_to_600_pa": 0.0}
    full_scale = data.opportunities / data.plate_appearances * PLATE_APPEARANCES_PER_SEASON

    for season, (estimates, details) in fits.items():

        saved = board[board["game_year"] == season].set_index("batter").loc[estimates.index]
        points = details["points_per_run"]
        worst["chase_plus"] = max(
            worst["chase_plus"],
            float(np.abs(100 + estimates[TODAY].to_numpy() * points - saved["chase_plus"]).max())
        )
        group = data.group_of(estimates.index.to_numpy(), season)
        worst["scale_to_600_pa"] = max(
            worst["scale_to_600_pa"],
            float(np.abs(full_scale[group] - saved["scale_to_600_pa"]).max())
        )

        if "chase_plus_two_part" in saved:
            gap = float(
                np.abs(100 + estimates["two_part"].to_numpy() * points - saved["chase_plus_two_part"]).max()
            )
            worst["chase_plus_two_part"] = gap if np.isnan(worst["chase_plus_two_part"]) else max(
                worst["chase_plus_two_part"], gap
            )

    if worst["chase_plus"] > REPRODUCTION_TOLERANCE or worst["scale_to_600_pa"] > 1e-6:
        raise SystemExit(
            "This script does not rebuild step 04's headline from the pitch file "
            f"(largest difference {worst['chase_plus']:.2g} points), so it would not be testing "
            "the same thing. Rerun 04_build_chase_leaderboard.py."
        )

    if worst["chase_plus_two_part"] > REPRODUCTION_TOLERANCE:
        raise SystemExit(
            "This script's two-part number differs from step 04's chase_plus_two_part "
            f"by {worst['chase_plus_two_part']:.2g} points. Rerun 04_build_chase_leaderboard.py."
        )

    return worst


# --------------------------------------------------
# THE REPORT
# --------------------------------------------------

def signed(value, digits=2):
    return "" if pd.isna(value) else f"{value:+.{digits}f}"


def plain(value, digits=2):
    return "" if pd.isna(value) else f"{value:.{digits}f}"


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return lines


def with_error(value, error, digits=2):
    # an exact zero that floating point left at -1e-17 prints as +0.00
    value = 0.0 if abs(value) < 1e-9 else value
    return f"{value:+.{digits}f} ({error:.{digits}f})"


def level_words(row):
    """Where a number sits against the held-out games, from its summary
    row: "0.42 runs above" for a mean miss of -0.42."""

    return f"{abs(row['mean_miss']):.2f} runs {'below' if row['mean_miss'] > 0 else 'above'}"


def is_refit(row):
    """Whether a level row's SE refits the numbers on each resample."""

    return row.get("se_basis", SE_FITS_FIXED) == SE_REFIT


def level_errors(row):
    """How many standard errors a level row (level_against_raw) is from
    zero, on the refit SE. NaN for a row whose SE holds the fits fixed:
    no significance is read from that one."""

    if not is_refit(row):
        return np.nan

    if not row["raw_minus_number_se"] > 0:
        return np.inf if row["raw_minus_number"] != 0 else 0.0

    return abs(row["raw_minus_number"]) / row["raw_minus_number_se"]


def same_sign_words(row):
    """"the same sign in 6 of 6 seasons" for a level row."""

    return f"the same sign in {int(row['seasons_same_sign'])} of {int(row['seasons'])} seasons"


def level_error_words(row):
    """The SE of a level row in words: "SE 0.03 with every number refit
    on each hitter resample, 10.4 standard errors from zero" for a refit
    row, "SE 0.12 with the fits held fixed, which overstates ..." (and no
    count of standard errors) for the others."""

    if is_refit(row):
        return (
            f"SE {row['raw_minus_number_se']:.2f} with every number refit on each hitter resample, "
            f"{level_errors(row):.1f} standard errors from zero"
        )

    return (
        f"SE {row['raw_minus_number_se']:.2f} with the fits held fixed, which overstates the "
        "level's uncertainty"
    )


def level_cell(row, points=False, than="it"):
    """A level row as "0.30 runs (0.8 points) above it (SE 0.03 with every
    number refit on each hitter resample, 10.4 standard errors from zero;
    the same sign in 6 of 6 seasons)": above for a number that sits over
    the plain mean of raw, which is what `than` names."""

    where = "below" if row["raw_minus_number"] > 0 else "above"
    size = f"{abs(row['raw_minus_number']):.2f} runs"

    if points:
        size += f" ({abs(row['raw_minus_number_points']):.1f} points)"

    return f"{size} {where} {than} ({level_error_words(row)}; {same_sign_words(row)})"


def level_sentence(level):
    """The level of today's number and of the two-part one, on the full
    seasons step 04 saves and fit on half a season. Not a gate."""

    by = level.set_index(["test", "method"])

    sentence = (
        "The level (not a gate), as the mean of (raw minus the number) per 600 PA over the hitters "
        "a number is fit on: on full seasons, which are the columns step 04 saves, today's number "
        "sits "
        + level_cell(by.loc[("level_full_season", TODAY)], points=True,
                     than="the plain mean of the same hitters' raw numbers")
        + " and the two-part number "
        f"{level_cell(by.loc[('level_full_season', 'two_part')], points=True)}."
    )

    if ("level_split_half", TODAY) in by.index:
        sentence += (
            " Fit on half a season (the mean miss on split halves, which is the same statistic) "
            f"today's sits {level_cell(by.loc[('level_split_half', TODAY)])} and the two-part "
            f"number {level_cell(by.loc[('level_split_half', 'two_part')])}, and no significance "
            "is read from those SEs."
        )

    return sentence


def level_grows_on_fewer_games(level):
    """Whether the two-part number fit on half a season sits further off
    than on full seasons by more than the half-season figure's own SE
    (fits held fixed). Anything less is read as about the same level at
    every sample size: the half-season SE is several times the
    full-season one, so a bare comparison of the two points says
    nothing."""

    by = level.set_index(["test", "method"])

    if ("level_split_half", "two_part") not in by.index:
        return False

    half = by.loc[("level_split_half", "two_part")]
    full = by.loc[("level_full_season", "two_part")]

    return (
        abs(half["raw_minus_number"]) - abs(full["raw_minus_number"])
        > half["raw_minus_number_se"]
    )


def saved_column_sentence(level, column):
    """What the full-season level says about the two-part column step 04
    saves, beside today's number. The half-season figure is not used:
    it is the level of a number fit on half as many games."""

    by = level.set_index(["test", "method"])
    today = by.loc[("level_full_season", TODAY)]
    two_part = by.loc[("level_full_season", "two_part")]
    low = "low" if two_part["raw_minus_number"] > 0 else "high"
    size = (
        f"{abs(two_part['raw_minus_number']):.2f} runs "
        f"({abs(two_part['raw_minus_number_points']):.1f} points)"
    )
    seasons = f"{low} in {int(two_part['seasons_same_sign'])} of {int(two_part['seasons'])} seasons"
    error = (
        f"SE {two_part['raw_minus_number_se']:.2f} with every number refit on each hitter resample"
    )

    if not is_refit(two_part):
        sentence = (
            f"So `{column}` as step 04 saves it sits {size} {low}; its SE holds the fits fixed, so "
            "nothing is said here on whether that is a detectable bias"
        )
    elif level_errors(two_part) > 2:
        closer = abs(two_part["raw_minus_number"]) < abs(today["raw_minus_number"])
        sentence = (
            f"So `{column}` as step 04 saves it is biased {low} by about {size}, "
            + ("small but detectable" if closer else "a detectable bias")
            + f" ({error}, 95% interval {two_part['raw_minus_number_ci_low']:+.2f} to "
            f"{two_part['raw_minus_number_ci_high']:+.2f} runs; {seasons})"
        )
    else:
        sentence = (
            f"So `{column}` as step 04 saves it sits {size} {low}, within 2 standard errors of "
            f"zero ({error}; {seasons}), so not a detectable bias"
        )

    other_way = np.sign(today["raw_minus_number"]) != np.sign(two_part["raw_minus_number"])
    ratio = (
        abs(today["raw_minus_number"]) / abs(two_part["raw_minus_number"])
        if two_part["raw_minus_number"] != 0 else np.inf
    )

    if ratio >= 1.5:
        sentence += (
            f"; today's number is off by about {ratio:.1f} times as much"
            + (", the other way." if other_way else ".")
        )
    elif ratio <= 1 / 1.5:
        sentence += (
            f", about {1 / ratio:.1f} times as far off as today's number"
            + (" is the other way." if other_way else ".")
        )

    else:
        sentence += (
            ", about as far off as today's number" + (" is the other way." if other_way else ".")
        )

    shares = [
        (words, by.loc[(f"level_{design}", "two_part"), "raw_minus_number"])
        for design, words in (("split_half", "half a season"), ("two_thirds", "two thirds"),
                              ("three_quarters", "three quarters"))
        if (f"level_{design}", "two_part") in by.index
    ]

    if shares and level_grows_on_fewer_games(level):
        sentence += (
            " Fit on less of a season it is further off ("
            + ", ".join(f"{value:+.2f} on {words}" for words, value in shares)
            + f", {two_part['raw_minus_number']:+.2f} on a full season), so the half-season figure "
            "is not the level of the saved column."
        )
    elif shares:
        half_error = by.loc[("level_split_half", "two_part"), "raw_minus_number_se"]
        sentence += (
            " Fit on less of a season its level is about the same ("
            + ", ".join(f"{value:+.2f} on {words}" for words, value in shares)
            + f", {two_part['raw_minus_number']:+.2f} on a full season; the half-season figure is "
            f"within its own SE of {half_error:.2f}, fits held fixed, of the full-season one)."
        )

    return sentence


def write_report(path, stat, summary, rule, ends, described, level, reproduction, fold_status,
                 fold_summary, fold_rule, seasons, one_pair=None):
    """shrinkage_check.md: the tables and the verdict, from the same
    frames the two CSVs are written from."""

    by = summary.set_index(["test", "method"])
    level_by = level.set_index(["test", "method"])
    full_level_today = level_by.loc[("level_full_season", TODAY)]
    full_level_two = level_by.loc[("level_full_season", "two_part")]
    full_level_fitted = level_by.loc[("level_full_season", "two_part_fitted_mean")]
    column_name = f"{'x' if stat == 'xChase+' else ''}chase_plus_two_part"
    verdicts = rule.set_index("method")
    two = verdicts.loc["two_part"]
    half_today = by.loc[("split_half", TODAY)]
    half_two = by.loc[("split_half", "two_part")]
    full = described[described["method"].isin(METHODS)]
    mean_by_method = full.groupby("method", sort=False).mean(numeric_only=True)
    two_part_seasons = full[full["method"] == "two_part"].set_index("season")
    fitted_seasons = full[full["method"] == "two_part_fitted_mean"].set_index("season")
    today_seasons = full[full["method"] == TODAY].set_index("season")
    raw_seasons = full[full["method"] == "raw"].set_index("season")
    re_seasons = full[full["method"] == "total_re_target"].set_index("season")
    ends_by = ends.set_index(["test", "end"])
    half_fitted = by.loc[("split_half", "two_part_fitted_mean")]

    # How much larger the fits-held-fixed SE of the full-season level is
    # than the refit one, for today's number and the two-part number.
    fixed_over_refit = [
        level_by.loc[("level_full_season", method), "raw_minus_number_se_fits_fixed"]
        / level_by.loc[("level_full_season", method), "raw_minus_number_se"]
        for method in (TODAY, "two_part")
        if level_by.loc[("level_full_season", method), "raw_minus_number_se"] > 0
    ]
    fixed_over_refit_words = (
        f"{min(fixed_over_refit):.1f} to {max(fixed_over_refit):.1f} times" if fixed_over_refit
        else "more than"
    )

    # The level, beside the verdict. None of the gates looks at it. What is
    # said about the saved column comes from the full-season fits; the
    # half-season figure is the level of a number fit on half as many games.
    level_lines = [
        level_sentence(level),
        saved_column_sentence(level, column_name),
        "Since 2026-12-06 step 04 saves the two-part number shrunk toward the plain means of the "
        "two parts. Until then it shrank toward the EM's fitted means, and that version sits "
        f"{full_level_fitted['raw_minus_number']:+.2f} ({level_error_words(full_level_fitted)}) on "
        f"full seasons and {half_fitted['mean_miss']:+.2f} (SE {half_fitted['mean_miss_se']:.2f}, "
        f"fits held fixed) on half a season, with a squared error "
        f"{half_fitted['difference_pct']:+.1f}% against today's on split halves, against "
        f"{half_two['difference_pct']:+.1f}% as saved (see The shrink target and the level). The "
        "plain means were chosen after the fitted-mean version's level miss was seen on these "
        "seasons, so these figures describe the saved column and are not a test of it; the "
        f"{OUT_OF_SAMPLE_SCORE_SEASON} fold is the clean test.",
    ]

    if two["verdict"] == "ADOPT" and level_errors(full_level_two) > 2:
        level_lines.append(
            "Read ADOPT as: this way of shrinking beats today's by the rule. It does not say the "
            "saved column is ready to be the headline, since the rule never tested its level."
        )

    lines = [
        f"# Is one shrinkage factor on the total right for {stat}?",
        "",
        f"Qualified hitter-seasons, {seasons[0]}-{seasons[-1]}, from `scripts/27_check_shrinkage.py`. "
        f"Step 04 pulls a hitter's whole {stat} toward the season mean by one factor. This rebuilds "
        f"that number and {len(METHODS) - 1} other estimators from the priced pitch file and scores each on games "
        "it was not fit on. Errors are in runs per 600 PA; standard errors and intervals resample "
        "whole hitters. The level's standard error on full seasons refits every number on each "
        f"resample ({LEVEL_REFIT_RESAMPLES} resamples; the count groups shrunk together and the "
        "four-part model are not refit); every other level standard error holds the fits fixed, "
        "which overstates the level's uncertainty, and is labelled so.",
        "",
        f"This script's rebuild of step 04's headline differs from the saved column by at most "
        f"{reproduction['chase_plus']:.1g} points"
        + ("" if pd.isna(reproduction["chase_plus_two_part"]) else
           f", and of `{'x' if stat == 'xChase+' else ''}chase_plus_two_part` by at most "
           f"{reproduction['chase_plus_two_part']:.1g}")
        + ".",
        "",
        "## The verdict",
        "",
        f"**{two['verdict']}** for the two-part shrinkage (choices and contact shrunk together): "
        f"{two['decided_by']}.",
        "",
        "The rule was set on these same seasons with the results in view. It is a decision rule, "
        "not a pre-registration, and rerunning it on the same pitches confirms nothing. The one "
        "test it could not have shaped is the 2027 fold at the end of this file.",
        "",
        "The verdict is for this run alone: Chase+ and xChase+ are checked separately and need not "
        "agree. Step 04's headline is the one factor on the total in both runs whatever is printed "
        "here (`SHRINKAGE_METHOD` in `scripts/chase_model.py`), and the two-part number is saved "
        "beside it.",
        "",
        " ".join(level_lines),
        "",
    ]

    lines += table(
        ["Method", "A1 split halves", "A2 next season (qualified both / 100 PA)", "A3 calibration vs today's",
         "Verdict", "Decided by",
         "Level fit on half a season: mean miss on split halves (SE, fits held fixed), not a gate",
         "Level of the full-season number: raw minus the number (SE, every number refit), not a gate"],
        [
            [
                METHODS[method],
                "holds" if row["gate_a1"] else "fails",
                ("holds" if row["gate_a2"] else "fails")
                + f" ({'holds' if row['gate_a2_next_season'] else 'fails'} / "
                + f"{'holds' if row['gate_a2_next_season_100_pa'] else 'fails'})",
                "holds" if row["gate_a3"] else "fails",
                row["verdict"],
                row["decided_by"],
                with_error(row["mean_miss"], row["mean_miss_se"]),
                with_error(level_by.loc[("level_full_season", method), "raw_minus_number"],
                           level_by.loc[("level_full_season", method), "raw_minus_number_se"])
                + ("" if is_refit(level_by.loc[("level_full_season", method)]) else
                   ", fits held fixed"),
            ]
            for method, row in verdicts.iterrows()
        ]
    )

    lines += [
        "",
        f"A1: lower mean squared error on split halves, the 95% interval excludes zero, better in at "
        f"least {SPLIT_HALF_SEASONS_NEEDED} of {len(seasons)} seasons. A2: lower mean squared error "
        f"next season, and the interval excludes zero or it is better in at least "
        f"{NEXT_SEASON_PAIRS_NEEDED} of {len(seasons) - 1} season pairs, on both samples. A3: at "
        f"none of four places is the miss larger than today's by more than "
        f"{CALIBRATION_SE_ALLOWED:g} standard errors of the difference, and the four squared misses "
        "add up to less than today's. ADOPT needs all three, KEEP BESIDE needs A1, DROP is A1 "
        "failing. Offense is reported below and is not a gate. The mean miss is the average of "
        "(held-out raw value minus the number): positive means the number sits too low. On split "
        "halves it is not an out-of-sample test of the level: with both directions of a season "
        "scored it is identically the mean of (raw minus the number) on the fit halves, which is "
        "why the unshrunk row reads +0.00 (0.00). So it is the level of a number fit on half a "
        "season, and the last column is the same statistic on full seasons, the columns step 04 "
        "saves. The level is a function of the fit (the fitted-mean two-part number's is exactly "
        "the plain mean minus its fitted prior mean; the saved one's is each part's gap between "
        "the plain and the fitted mean times the share of that part a hitter's number keeps, "
        "added up), so only the last column's SE, which refits every "
        "number on each hitter resample, measures how uncertain the level is; the half-season SE "
        "holds the fits fixed and measures how much the pull differs between hitters (on full "
        f"seasons that figure is {fixed_over_refit_words} the refit one for today's number and "
        "the two-part number). The two rows that only move today's target were added to describe "
        "the level. The two-part row with the fitted prior means is the version step 04 saved "
        "until 2026-12-06; the plain means of the saved row were chosen after its level miss was "
        "seen.",
        "",
        "## This season's level: games the fit did not see",
        "",
    ]

    for test in (*RANDOM_SPLITS, "halves_by_date"):

        if (test, TODAY) not in by.index:
            continue

        today = by.loc[(test, TODAY)]
        lines += [
            f"### {TEST_LABELS[test]}",
            "",
            f"{int(today['rows'])} hitter-folds, {int(today['hitters'])} hitters. Today's mean "
            f"squared error {today['mse']:.2f}, of which {today['mse'] - today['excess']:.2f} is the "
            "scored games' own sampling noise.",
            "",
        ]
        lines += table(
            ["Method", "MSE", "vs today's", "95% interval of the difference", "Seasons better",
             "Error with target noise out, vs today's", "Slope", "Mean miss",
             "Held-out games side with this much of the move"],
            [
                [
                    METHODS[method],
                    plain(by.loc[(test, method), "mse"]),
                    "" if method == TODAY else f"{by.loc[(test, method), 'difference_pct']:+.1f}%",
                    "" if method == TODAY else
                    f"{by.loc[(test, method), 'ci_low']:+.2f} to {by.loc[(test, method), 'ci_high']:+.2f}",
                    "" if method == TODAY else
                    f"{int(by.loc[(test, method), 'seasons_better'])} of {int(today['seasons'])}",
                    "" if method == TODAY else f"{by.loc[(test, method), 'excess_vs_today_pct']:+.1f}%",
                    plain(by.loc[(test, method), "slope"]),
                    signed(by.loc[(test, method), "mean_miss"]),
                    plain(by.loc[(test, method), "slope_of_miss_on_move"]),
                ]
                for method in METHODS
            ]
        )
        lines.append("")

    lines += [
        "Slope is the scored games' raw value regressed on the prediction: 1 is calibrated, above "
        "1 over-shrunk, below 1 under-shrunk. The percentage against today's depends on how noisy "
        "the scored sample is (a half, a third, a quarter of a season); the error with the target's "
        "own noise taken out does not, and is the figure to quote.",
        "",
    ]

    excess = [
        by.loc[(test, "two_part"), "excess_vs_today_pct"] for test in RANDOM_SPLITS
        if (test, "two_part") in by.index
    ]
    model_ratio = 100 * (
        mean_by_method.loc["two_part", "mean_posterior_variance_runs"]
        / mean_by_method.loc[TODAY, "mean_posterior_variance_runs"] - 1
    )

    lines += [
        "The first three designs split a season's games at random (by game_pk, which does not "
        "follow the calendar). The fourth predicts the later part of a season from the earlier "
        "part and the reverse, so it also carries whatever changed in a hitter between the two"
        + (
            f": today's error with target noise out is {by.loc[('halves_by_date', TODAY), 'excess']:.2f} "
            f"there against {by.loc[('split_half', TODAY), 'excess']:.2f} on split halves."
            if ("halves_by_date", TODAY) in by.index else "."
        ),
        "",
        f"**Error variance of the two-part number against today's, target noise out:** "
        + ", ".join(f"{value:+.0f}%" for value in excess)
        + " on the three random splits"
        + (
            f" and {by.loc[('halves_by_date', 'two_part'), 'excess_vs_today_pct']:+.0f}% on halves "
            "by date"
            if ("halves_by_date", "two_part") in by.index else ""
        )
        + ". The fitted model's own figure for a full season is "
        f"{model_ratio:+.0f}% (posterior variance), and the median plus-or-minus goes from "
        f"{mean_by_method.loc[TODAY, 'median_posterior_sd_points']:.1f} to "
        f"{mean_by_method.loc['two_part', 'median_posterior_sd_points']:.1f} points.",
        "",
        "Split halves again with each half on its own pitches-per-PA scale instead of the "
        "full season's: "
        + (
            f"two-part against today's {by.loc[('split_half_own_scale', 'two_part'), 'difference_pct']:+.1f}% "
            f"(interval {by.loc[('split_half_own_scale', 'two_part'), 'ci_low']:+.2f} to "
            f"{by.loc[('split_half_own_scale', 'two_part'), 'ci_high']:+.2f})."
            if ("split_half_own_scale", "two_part") in by.index else "not run."
        ),
        "",
        "## Calibration: where each number misses",
        "",
        "Mean of (held-out raw value minus prediction), runs per 600 PA, standard error in "
        "brackets. Positive means the hitters there did better than the number said.",
        "",
    ]

    for test in ("split_half", "halves_by_date"):
        if (test, TODAY) not in by.index:
            continue
        lines += [f"### {TEST_LABELS[test]}", ""]
        lines += table(
            ["Method"] + [PLACE_LABELS[place].capitalize() for place in PLACES]
            + ["Sum of squared misses"],
            [
                [METHODS[method]]
                + [with_error(by.loc[(test, method), place], by.loc[(test, method), f"{place}_se"])
                   for place in PLACES]
                + [plain(by.loc[(test, method), "sum_of_squared_misses"])]
                for method in METHODS
            ]
        )
        lines.append("")

    bottom_today, bottom_two = half_today["own_bottom15"], half_two["own_bottom15"]
    if bottom_today > 0 and bottom_two > 0:
        bottom_heading = (
            f"**Both numbers overstate how bad their own bottom {PLACE_SIZE} are, "
            + ("and the two-part number more" if bottom_two > bottom_today else "and today's more")
            + " on split halves.**"
        )
    else:
        bottom_heading = f"**Each number's own bottom {PLACE_SIZE}.**"

    lines += [
        bottom_heading
        + f" On split halves today's bottom {PLACE_SIZE} did "
        f"{half_today['own_bottom15']:+.2f} runs ({half_today['own_bottom15_points']:+.1f} points, "
        f"SE {half_today['own_bottom15_se']:.2f} runs) better than it said, the two-part number's "
        f"{half_two['own_bottom15']:+.2f} ({half_two['own_bottom15_points']:+.1f} points, SE "
        f"{half_two['own_bottom15_se']:.2f})."
        + (
            f" On halves by date: {by.loc[('halves_by_date', TODAY), 'own_bottom15']:+.2f} "
            f"(SE {by.loc[('halves_by_date', TODAY), 'own_bottom15_se']:.2f}) and "
            f"{by.loc[('halves_by_date', 'two_part'), 'own_bottom15']:+.2f} "
            f"(SE {by.loc[('halves_by_date', 'two_part'), 'own_bottom15_se']:.2f})."
            if ("halves_by_date", TODAY) in by.index else ""
        )
        + " The bottom of the board is where the coaching profiles and the biggest-losses list "
        "pick hitters.",
        "",
        "## The limitation: one factor does not know chase rate",
        "",
        "Hitters sorted by the fit sample's chase rate. Applied is how far today's shrinkage "
        "moved the tenth toward the mean; the miss is what the held-out games say was too much "
        "(heaviest chasers, negative: they did worse than the number said) or too little.",
        "",
    ]

    end_rows = []
    for test in ("split_half", "two_thirds", "three_quarters"):
        for end in ("heaviest-chasing tenth", "most selective tenth"):
            if (test, end) not in ends_by.index:
                continue
            row = ends_by.loc[(test, end)]
            end_rows.append([
                {"split_half": "half a season", "two_thirds": "two thirds",
                 "three_quarters": "three quarters"}[test],
                end,
                signed(row["applied_shrink_runs"]),
                f"{row['miss_today_runs']:+.2f} ({row['miss_today_runs_se']:.2f})",
                f"{row['miss_today_points']:+.1f} ({row['miss_today_points_se']:.1f})",
                plain(row["unwarranted_share"]),
                f"{row['miss_two_part_runs']:+.2f} ({row['miss_two_part_runs_se']:.2f})",
                f"{100 * row['share_of_miss_removed']:.0f}%",
            ])
    lines += table(
        ["Fit on", "End", "Applied, runs", "Today's miss, runs (SE)", "Today's miss, points (SE)",
         "Share of the pull not backed", "Two-part miss, runs (SE)", "Share of today's miss removed"],
        end_rows
    )

    full_ends = ends[ends["test"] == "full_season"].set_index("end")
    if len(full_ends):
        heavy, selective = full_ends.loc["heaviest-chasing tenth"], full_ends.loc["most selective tenth"]
        lines += [
            "",
            "A full season cannot be scored against itself. Three readings of it, none a direct "
            "measurement: (a) the miss at half and three quarters of a season continued in a "
            "straight line to a whole one; (b) the full-season pull at each end times the share of "
            "the pull not backed at three quarters; (c) how far the saved two-part number moves that "
            "tenth on full seasons, with the two-part number's own level error "
            f"({heavy['two_part_own_level_points']:+.1f} points: its mean minus the plain mean of "
            "the same hitters' raw numbers, see The shrink target and the level) taken out. All "
            "three are readings of today's miss as the tables above measure it, which includes "
            "today's own level error, so (c) leaves that part in; the last column is the whole "
            "two-part move, with the two-part number's level error in as well.",
            "",
        ]
        lines += table(
            ["End", "Full-season pull, points", "(a) trend, points", "(b) share, points",
             "(c) two-part move less its own level, points", "Two-part minus headline, points"],
            [
                [
                    end,
                    signed(row["applied_shrink_points"], 1),
                    signed(row["projected_miss_points_trend"], 1),
                    signed(row["projected_miss_points_share"], 1),
                    signed(row["two_part_move_less_own_level_points"], 1),
                    signed(row["two_part_move_points"], 1),
                ]
                for end, row in (("heaviest-chasing tenth", heavy), ("most selective tenth", selective))
            ]
        )

        share_sentences = []
        for end in ("heaviest-chasing tenth", "most selective tenth"):
            shares = [
                ends_by.loc[(test, end), "unwarranted_share"]
                for test in ("split_half", "two_thirds", "three_quarters")
                if (test, end) in ends_by.index
            ]
            if len(shares) < 3:
                continue
            if shares[-1] - shares[0] > 0.05:
                reading = (
                    "it was higher at three quarters than at half a season, so (b) is more likely "
                    "too small than too large there"
                )
            elif shares[0] - shares[-1] > 0.05:
                reading = (
                    "it was lower at three quarters than at half a season, so (b) is more likely "
                    "too large than too small there"
                )
            else:
                reading = "it barely moved with the fit share"
            share_sentences.append(
                f"at the {end} it was {shares[0]:.2f} at half a season, {shares[1]:.2f} at two "
                f"thirds and {shares[2]:.2f} at three quarters: {reading}"
            )

        if share_sentences:
            together = "; ".join(share_sentences)
            lines += [
                "",
                "Reading (b) carries the share of the pull not backed at three quarters over to a "
                "full season unchanged. " + together[0].upper() + together[1:] + ".",
            ]

    top_errors = abs(half_today["own_top15"]) / half_today["own_top15_se"]
    bottom_errors = abs(half_today["own_bottom15"]) / half_today["own_bottom15_se"]
    if top_errors <= 2 and bottom_errors <= 2:
        own_extremes = (
            "Both are within 2 standard errors of zero, so at its own extremes the one factor is "
            "about right, and the miss is by chase rate, not by the number."
        )
    else:
        beyond = [name for name, errors in ((f"top {PLACE_SIZE}", top_errors),
                                            (f"bottom {PLACE_SIZE}", bottom_errors)) if errors > 2]
        own_extremes = (
            f"The {' and the '.join(beyond)} miss is more than 2 standard errors from zero "
            f"({top_errors:.1f} at the top, {bottom_errors:.1f} at the bottom), so the one factor is "
            "not right at its own extremes either, though the miss by chase rate is larger."
        )

    lines += [
        "",
        "Sorted by the number itself: on split halves today's own "
        f"top {PLACE_SIZE} miss by {half_today['own_top15']:+.2f} runs (SE "
        f"{half_today['own_top15_se']:.2f}) and its own bottom {PLACE_SIZE} by "
        f"{half_today['own_bottom15']:+.2f} (SE {half_today['own_bottom15_se']:.2f}). "
        + own_extremes,
        "",
        "## Next season",
        "",
    ]

    for test in ("next_season", "next_season_100_pa"):
        if (test, TODAY) not in by.index:
            continue
        today = by.loc[(test, TODAY)]
        lines += [
            f"### {TEST_LABELS[test]}",
            "",
            f"{int(today['rows'])} pairs, {int(today['hitters'])} hitters, {int(today['seasons'])} "
            f"season pairs. Today's mean squared error {today['mse']:.2f}.",
            "",
        ]
        lines += table(
            ["Method", "MSE", "vs today's", "95% interval of the difference", "Pairs better", "Slope",
             "Next season sides with this much of the move"],
            [
                [
                    METHODS[method],
                    plain(by.loc[(test, method), "mse"]),
                    "" if method == TODAY else f"{by.loc[(test, method), 'difference_pct']:+.1f}%",
                    "" if method == TODAY else
                    f"{by.loc[(test, method), 'ci_low']:+.2f} to {by.loc[(test, method), 'ci_high']:+.2f}",
                    "" if method == TODAY else
                    f"{int(by.loc[(test, method), 'seasons_better'])} of {int(today['seasons'])}",
                    plain(by.loc[(test, method), "slope"]),
                    plain(by.loc[(test, method), "slope_of_miss_on_move"]),
                ]
                for method in METHODS
            ]
        )
        lines.append("")

    next_two = by.loc[("next_season", "two_part")]

    def next_season_figures(row):
        return (
            f"{row['difference_pct']:+.1f}% in mean squared error, interval of the difference "
            f"{row['ci_low']:+.2f} to {row['ci_high']:+.2f}, better in "
            f"{int(row['seasons_better'])} of {int(row['seasons'])} season pairs"
        )

    next_figures = "hitters qualified in both: " + next_season_figures(next_two)
    if ("next_season_100_pa", "two_part") in by.index:
        next_figures += "; the 100 PA sample: " + next_season_figures(
            by.loc[("next_season_100_pa", "two_part")]
        )
    if next_two["slope_of_miss_on_move"] <= 0.5:
        next_reading = (
            "That is at or below break-even: the contact discount is right for this season's level "
            f"and too strong for a forecast ({next_figures})."
        )
    elif bool(two["gate_a2"]):
        next_reading = (
            "Less of the move carries into next season than holds within one, but it stays past "
            f"break-even and gate A2 holds ({next_figures})."
        )
    else:
        next_reading = (
            "Less of the move carries into next season than holds within one, and gate A2 fails "
            f"({next_figures}): the contact discount is right for this season's level and no clear "
            "help to a forecast."
        )

    lines += [
        "A move away from today's number pays for itself next season only if next season sides "
        "with more than half of it (break-even 0.5). Within a season the held-out games side with "
        f"{half_two['slope_of_miss_on_move']:.2f} of the two-part move; next season with "
        f"{next_two['slope_of_miss_on_move']:.2f}. " + next_reading,
        "",
        "## The shrink target and the level",
        "",
        "A shrunk number is only as well centred as what it shrinks toward, and none of the gates "
        "looks at that. Today's target is the 1/SE^2-weighted mean of the qualified hitters. Heavy "
        "chasers have larger standard errors, so they count for less and the target sits above "
        "the plain mean of the same hitters. The two-part number as saved shrinks toward the plain "
        "means of its two parts, so its target is the plain mean of raw. Its covariance is fit by "
        "maximum likelihood with the mean left free, and the mean that fit gives, each hitter "
        "weighted by the inverse of (prior + his sampling covariance) over the two parts, is not "
        "the plain mean and not the random-effects mean of the total either: it comes out below "
        "both, because a hitter's contact part is noisier the better it is (one long hit on a "
        "chase raises his mean and his variance together), so the hitters with the best contact "
        "count for less and the fitted mean of contact sits under the plain mean of contact. Step "
        "04 shrank toward those fitted means until 2026-12-06 (the fitted-mean row). Shrunk toward "
        "the plain means the number still sits a little under them. The mean of (raw minus the "
        "number) then works part by part: each part's gap (plain minus fitted mean) times the "
        "share of that part a hitter's number keeps, averaged over hitters, and the two terms "
        "added up (the last rows of the parts table below). The fitted mean of choices sits "
        "above its plain mean, the other way from contact, and choices keep more of themselves, "
        "so the choices term takes back part of the contact term.",
        "",
        f"{stat} points, full seasons:",
        "",
    ]
    lines += table(
        ["", *[str(season) for season in seasons]],
        [
            ["Qualified hitters, plain mean of raw"]
            + [plain(raw_seasons.loc[season, "target_points"], 1) for season in seasons],
            ["Random-effects mean, today's tau"]
            + [plain(re_seasons.loc[season, "target_points"], 1) for season in seasons],
            ["Today's target (1/SE^2 weights)"]
            + [plain(today_seasons.loc[season, "target_points"], 1) for season in seasons],
            ["Two-part target (sum of the plain means of the parts)"]
            + [plain(two_part_seasons.loc[season, "target_points"], 1) for season in seasons],
            ["Fitted-mean target (sum of the fitted prior means, saved until 2026-12-06)"]
            + [plain(fitted_seasons.loc[season, "target_points"], 1) for season in seasons],
            ["Mean of the headline"]
            + [plain(today_seasons.loc[season, "mean_points"], 1) for season in seasons],
            ["Mean of the two-part number"]
            + [plain(two_part_seasons.loc[season, "mean_points"], 1) for season in seasons],
            ["Headline minus the plain mean of raw"]
            + [signed(today_seasons.loc[season, "mean_minus_raw_mean_points"], 2) for season in seasons],
            ["Two-part minus the plain mean of raw"]
            + [signed(two_part_seasons.loc[season, "mean_minus_raw_mean_points"], 2) for season in seasons],
            ["Mean of (two-part minus headline)"]
            + [signed(two_part_seasons.loc[season, "move_mean_points"], 2) for season in seasons],
            ["r(standard error, raw value)"]
            + [signed(raw_seasons.loc[season, "r_standard_error_with_raw"], 2) for season in seasons],
        ]
    )
    lines += [
        "",
        "The two parts, runs per 600 PA, full seasons:",
        "",
    ]
    lines += table(
        ["", *[str(season) for season in seasons]],
        [
            ["Choices, plain mean (the prior mean used)"]
            + [signed(two_part_seasons.loc[season, "prior_mean_choices"]) for season in seasons],
            ["Choices, fitted prior mean"]
            + [signed(two_part_seasons.loc[season, "fitted_mean_choices"]) for season in seasons],
            ["Contact, plain mean (the prior mean used)"]
            + [signed(two_part_seasons.loc[season, "prior_mean_contact"]) for season in seasons],
            ["Contact, fitted prior mean"]
            + [signed(two_part_seasons.loc[season, "fitted_mean_contact"]) for season in seasons],
            ["r(sampling variance, value), choices"]
            + [signed(two_part_seasons.loc[season, "r_sampling_variance_with_value_choices"])
               for season in seasons],
            ["r(sampling variance, value), contact"]
            + [signed(two_part_seasons.loc[season, "r_sampling_variance_with_value_contact"])
               for season in seasons],
            ["Share kept, choices (mean over hitters)"]
            + [plain(two_part_seasons.loc[season, "weight_kept_choices"], 2) for season in seasons],
            ["Share kept, contact (mean over hitters)"]
            + [plain(two_part_seasons.loc[season, "weight_kept_contact"], 2) for season in seasons],
            ["Level term, choices (plain minus fitted mean, times the share kept)"]
            + [signed(two_part_seasons.loc[season, "level_term_choices"]) for season in seasons],
            ["Level term, contact"]
            + [signed(two_part_seasons.loc[season, "level_term_contact"]) for season in seasons],
            ["Level of the saved number (the two terms added)"]
            + [signed(two_part_seasons.loc[season, "level_term_choices"]
                      + two_part_seasons.loc[season, "level_term_contact"]) for season in seasons],
        ]
    )

    level_methods = [TODAY, "total_re_target", "total_plain_target", "two_part", "two_part_fitted_mean"]

    def miss_cell(test, method):
        if (test, method) not in by.index:
            return ""
        return with_error(by.loc[(test, method), "mean_miss"], by.loc[(test, method), "mean_miss_se"])

    def versus_cell(test, method):
        if method == TODAY or (test, method) not in by.index:
            return ""
        return f"{by.loc[(test, method), 'difference_pct']:+.1f}%"

    level_designs = [
        (design, words) for design, words in (
            ("split_half", "Half a season"), ("two_thirds", "Two thirds"),
            ("three_quarters", "Three quarters"), ("full_season", "Full season (as saved)"),
        ) if (f"level_{design}", TODAY) in level_by.index
    ]

    def level_table_cell(design, method, points=False, digits=1):
        row = level_by.loc[(f"level_{design}", method)]
        if points:
            return with_error(row["raw_minus_number_points"], row["raw_minus_number_points_se"], digits)
        return with_error(row["raw_minus_number"], row["raw_minus_number_se"])

    def season_cell(design, method):
        row = level_by.loc[(f"level_{design}", method)]
        return (
            f"{plain(row['raw_minus_number_season_se'])}; {int(row['seasons_same_sign'])} of "
            f"{int(row['seasons'])}"
        )

    def interval_cell(method):
        row = level_by.loc[("level_full_season", method)]
        if not is_refit(row):
            return ""
        return f"{row['raw_minus_number_ci_low']:+.2f} to {row['raw_minus_number_ci_high']:+.2f}"

    em_check = level_by.loc[("level_full_season", "two_part"), "refit_em_check_runs"]

    lines += [
        "",
        "The level by how much of a season a number is fit on. Each cell is the mean of (raw minus "
        "the number) over the hitters the number is fit on, runs per 600 PA, hitter-resampled "
        "standard error in brackets: negative means the number sits above the plain mean of the "
        "same hitters' raw numbers (too high), positive below it (too low). Raw is unbiased for a "
        "hitter whatever the sample, so this needs no held-out games. The full-season columns are "
        "the level of the numbers step 04 saves.",
        "",
        "The level is a function of the fit, so its standard error has to move the fit with the "
        "hitters drawn. On full seasons it does: whole hitters (all their seasons) are resampled "
        f"{LEVEL_REFIT_RESAMPLES} times and every number is refit, season by season, on each "
        "resample (the target and tau of the one-factor numbers by DerSimonian-Laird, the two-part "
        f"prior by its EM at {LEVEL_REFIT_EM_ITERATIONS} steps instead of "
        f"{cm.SHRINKAGE_EM_ITERATIONS}, which on the real sample moves no level by more than "
        f"{em_check:.0e} runs). On half a season, two thirds and three quarters the fits are held "
        "fixed: that SE measures how much the pull differs between hitters, overstates the level's "
        f"uncertainty (on full seasons it runs {fixed_over_refit_words} the refit figure for "
        "today's number and the two-part number), and no significance is read from it.",

        "",
    ]
    lines += table(
        ["Method", *[words for _, words in level_designs], "Full season, 95% interval (refit)",
         "Full season, points"],
        [
            [METHODS[method]]
            + [level_table_cell(design, method) for design, _ in level_designs]
            + [interval_cell(method), level_table_cell("full_season", method, points=True, digits=2)]
            for method in level_methods
        ]
    )
    lines += [
        "",
        f"Season to season: the SD of the {len(seasons)} season means over the square root of "
        f"{len(seasons)}, and the seasons whose mean has the sign of the pooled level. Seasons "
        "share a method and a "
        "league, so this is a check on the resampled SE, not a replacement for it.",
        "",
    ]
    lines += table(
        ["Method", *[f"{words}: season SE; seasons with the same sign" for _, words in level_designs]],
        [
            [METHODS[method]] + [season_cell(design, method) for design, _ in level_designs]
            for method in level_methods
        ]
    )
    lines += [
        "",
        "The same on games the fit did not see. Mean miss is the average of (held-out raw value "
        "minus the number), runs per 600 PA, standard error in brackets with the fits held fixed: "
        "negative means the number "
        "sits too high, positive too low. On split halves this is the half-season column above "
        "and not a second test: with both directions of a season scored, the mean miss is "
        "identically the mean of (raw minus the number) on the fit halves (the unshrunk number's "
        "own mean miss is +0.00 with a standard error of 0.00). Next season is a separate sample.",
        "",
    ]
    lines += table(
        ["Method", "Split halves, mean miss (SE)", "Folds with the number too low",
         "Split halves, MSE vs today's", "Sum of squared calibration misses",
         "Next season, mean miss (SE)", "Next season 100 PA, mean miss (SE)",
         "Next season, MSE vs today's (qualified both / 100 PA)"],
        [
            [
                METHODS[method],
                miss_cell("split_half", method),
                f"{int(by.loc[('split_half', method), 'folds_with_positive_mean_miss'])} of "
                f"{int(by.loc[('split_half', method), 'folds'])}",
                versus_cell("split_half", method),
                plain(by.loc[("split_half", method), "sum_of_squared_misses"]),
                miss_cell("next_season", method),
                miss_cell("next_season_100_pa", method),
                "" if method == TODAY else
                f"{versus_cell('next_season', method)} / {versus_cell('next_season_100_pa', method)}",
            ]
            for method in level_methods
        ]
    )

    re_half = by.loc[("split_half", "total_re_target")]
    plain_target_half = by.loc[("split_half", "total_plain_target")]
    contact_r = two_part_seasons["r_sampling_variance_with_value_contact"]

    if half_two["mse"] <= half_fitted["mse"]:
        what_the_level_buys = (
            "So the fitted prior means buy nothing over the plain ones: the gain is the two "
            "spreads, and the lower level that comes with the fitted means has no return."
        )
    else:
        what_the_level_buys = (
            "So the fitted means buy "
            f"{half_two['difference_pct'] - half_fitted['difference_pct']:.1f} points of squared "
            "error over the plain means, at the price of the level."
        )
    further_on_fewer_games = level_grows_on_fewer_games(level)
    gap_choices = two_part_seasons["prior_mean_choices"] - two_part_seasons["fitted_mean_choices"]
    gap_contact = two_part_seasons["prior_mean_contact"] - two_part_seasons["fitted_mean_contact"]

    def span(values, digits=2, sign=True):
        form = f"{{:{'+' if sign else ''}.{digits}f}}"
        return f"{form.format(values.min())} to {form.format(values.max())}"

    contact_side = "above" if gap_contact.mean() > 0 else "below"
    opposite = np.sign(gap_choices.mean()) != np.sign(gap_contact.mean())

    full_level_re = level_by.loc[("level_full_season", "total_re_target")]
    full_level_plain_target = level_by.loc[("level_full_season", "total_plain_target")]

    between = [
        f"{level_by.loc[(f'level_{design}', 'two_part'), 'raw_minus_number']:+.2f} at {words}"
        for design, words in (("two_thirds", "two thirds"), ("three_quarters", "three quarters"))
        if (f"level_{design}", "two_part") in level_by.index
    ]

    lines += [
        "",
        "On full seasons today's number sits "
        + level_cell(full_level_today, points=True, than="the plain mean of raw")
        + f"; fit on half a season, {level_words(half_today)} it (SE "
        f"{half_today['mean_miss_se']:.2f}, fits held fixed). Moving only its target to the "
        "random-effects mean "
        f"brings the full-season level to {full_level_re['raw_minus_number']:+.2f} and the "
        f"half-season one to {re_half['mean_miss']:+.2f}; moving it to the plain mean, to "
        f"{full_level_plain_target['raw_minus_number']:+.2f} and "
        f"{plain_target_half['mean_miss']:+.2f}. On split halves that changes the mean squared "
        f"error by {re_half['difference_pct']:+.1f}% and {plain_target_half['difference_pct']:+.1f}% "
        f"(the random-effects target is better in {int(re_half['seasons_better'])} of "
        f"{int(re_half['seasons'])} seasons).",
        "",
        "The two-part number as step 04 saves it, shrunk toward the plain means, sits "
        + level_cell(full_level_two, points=True, than="the plain mean of raw")
        + ". Fit "
        f"on half a season it sits {level_words(half_two)} it (SE {half_two['mean_miss_se']:.2f} "
        "with the fits held fixed, so no significance is read from it; too low in "
        f"{int(half_two['folds_with_positive_mean_miss'])} of {int(half_two['folds'])} folds)"
        + (", " + " and ".join(between) if between else "")
        + ". What is left of its level works part by part (the last rows of the parts table): "
        "each part's gap between the plain and the fitted mean, times the share of that part a "
        f"hitter's number keeps, added up. The plain mean of contact sits {contact_side} its "
        f"fitted mean ({span(gap_contact)} runs a season). That gap comes from sampling noise: "
        "the correlation between a hitter's contact sampling variance and his contact value is "
        f"{contact_r.min():+.2f} to {contact_r.max():+.2f} a season, and that variance is larger "
        "the fewer games the fit sees. The gap in choices goes "
        + ("the other way" if opposite else "the same way")
        + f" ({span(gap_choices)}), and choices keep "
        f"{span(two_part_seasons['weight_kept_choices'], sign=False)} of themselves against "
        f"{span(two_part_seasons['weight_kept_contact'], sign=False)} for contact, so the choices "
        f"term ({span(two_part_seasons['level_term_choices'])}) "
        + ("offsets" if opposite else "adds to")
        + f" the contact term ({span(two_part_seasons['level_term_contact'])})"
        + (
            ". So the half-season figure overstates how far the saved column is off. "
            if further_on_fewer_games else
            ". On fewer games the level is about the same: the half-season figure is within its "
            "own SE of the full-season one. "
        )
        + "With the prior means at the fitted means, as step 04 saved it until 2026-12-06, "
        f"the level is {full_level_fitted['raw_minus_number']:+.2f} (SE "
        f"{full_level_fitted['raw_minus_number_se']:.2f}, every number refit) on full seasons and "
        f"{half_fitted['mean_miss']:+.2f} (SE {half_fitted['mean_miss_se']:.2f}, fits held fixed) on "
        "half a season, "
        f"the mean squared error on split halves {half_fitted['difference_pct']:+.1f}% against "
        f"today's ({half_two['difference_pct']:+.1f}% "
        f"as saved) and the four squared calibration misses add up to "
        f"{half_fitted['sum_of_squared_misses']:.2f} ({half_two['sum_of_squared_misses']:.2f} as "
        f"saved, {half_today['sum_of_squared_misses']:.2f} today's). " + what_the_level_buys
        + " The plain means were chosen on 2026-12-06, after the fitted-mean version's level miss "
        "was seen on these six seasons, so these in-sample numbers describe the saved column and "
        f"are not a test of it; the {OUT_OF_SAMPLE_SCORE_SEASON} fold is the clean test.",
        "",
        "The mean of (two-part minus headline) above is both levels at once: on average over the "
        f"seasons, {today_seasons['mean_minus_raw_mean_points'].mean():+.1f} points of the headline "
        f"against the plain mean of raw and {two_part_seasons['mean_minus_raw_mean_points'].mean():+.1f} "
        "of the two-part number against it. Next season's raw value is a weaker "
        "test of a level, since the hitters who come back are not a random draw of those who "
        "qualified; it is shown for completeness.",
        "",
        "## Shape of the spread between hitters",
        "",
        "A normal prior is symmetric. Skewness and excess kurtosis of (raw minus the "
        "random-effects mean) / sqrt(SE^2 + tau^2), and of the two parts the same way (each "
        "about its fitted prior mean, over sqrt(sampling + prior variance)); "
        f"with about {int(raw_seasons['hitters'].mean())} hitters a season the standard error of "
        f"a skewness is about {np.sqrt(6 / raw_seasons['hitters'].mean()):.2f}.",
        "",
    ]
    lines += table(
        ["", *[str(season) for season in seasons], "Mean"],
        [
            ["Skewness, total"]
            + [signed(raw_seasons.loc[season, "skewness_standardized"]) for season in seasons]
            + [signed(raw_seasons["skewness_standardized"].mean())],
            ["Skewness, choices"]
            + [signed(two_part_seasons.loc[season, "skewness_choices"]) for season in seasons]
            + [signed(two_part_seasons["skewness_choices"].mean())],
            ["Skewness, contact"]
            + [signed(two_part_seasons.loc[season, "skewness_contact"]) for season in seasons]
            + [signed(two_part_seasons["skewness_contact"].mean())],
            ["Excess kurtosis, total"]
            + [signed(raw_seasons.loc[season, "excess_kurtosis_standardized"]) for season in seasons]
            + [signed(raw_seasons["excess_kurtosis_standardized"].mean())],
            ["tau, heavier-chasing half (runs)"]
            + [plain(two_part_seasons.loc[season, "tau_runs_heavier_chasing_half"]) for season in seasons]
            + [plain(two_part_seasons["tau_runs_heavier_chasing_half"].mean())],
            ["tau, lighter-chasing half (runs)"]
            + [plain(two_part_seasons.loc[season, "tau_runs_lighter_chasing_half"]) for season in seasons]
            + [plain(two_part_seasons["tau_runs_lighter_chasing_half"].mean())],
        ]
    )

    every_skew = pd.concat([
        raw_seasons["skewness_standardized"],
        two_part_seasons["skewness_choices"],
        two_part_seasons["skewness_contact"],
    ])
    largest_skew = float(every_skew.iloc[int(np.argmax(every_skew.abs().to_numpy()))])

    lines += [
        "",
        "A positive skew is a shorter tail below the mean than above it. A normal prior would "
        "then believe a very low raw number too readily and the lowest hitters would come out too "
        f"low, which is the direction of the bottom-{PLACE_SIZE} miss; a negative skew works the "
        "other way. The total's skewness averages "
        f"{raw_seasons['skewness_standardized'].mean():+.2f} over the seasons, the choices part "
        f"{two_part_seasons['skewness_choices'].mean():+.2f} and the contact part "
        f"{two_part_seasons['skewness_contact'].mean():+.2f}. The largest single-season value of "
        f"the three is {largest_skew:+.2f}, against a standard error of about 0.15, and no skewed "
        "prior was fitted here. The two tau rows fit the "
        "spread between hitters separately on the heavier- and the lighter-chasing half of each "
        "season (each is smaller than the whole season's, since the split removes the difference "
        "between the halves).",
        "",
        "## Step 04's standard error",
        "",
        "Step 04's standard error takes a hitter's pitches as independent. The same standard "
        "error with pitches clustered by game, and by plate appearance, over the independent one, "
        "for the median qualified hitter:",
        "",
        *table(
            ["", *[str(season) for season in seasons]],
            [
                [f"Clustered by {name.replace('_', ' ')}"]
                + [plain(raw_seasons.loc[season, f"median_se_ratio_clustered_by_{name}"], 3)
                   for season in seasons]
                for name in ("game", "plate_appearance")
                if f"median_se_ratio_clustered_by_{name}" in raw_seasons
            ]
        ),
        "",
        "A ratio of 1.010 is a standard error 1% too small. Nothing here is corrected for it.",
        "",
        "## The two-part prior",
        "",
        "Runs per 600 PA. The spreads and the correlation are the EM's fit; the means are in The "
        "shrink target and the level. Reliability is the prior variance over itself plus the "
        "median hitter's sampling variance.",
        "",
    ]
    lines += table(
        ["", *[str(season) for season in seasons]],
        [
            ["Spread between hitters, choices"]
            + [plain(two_part_seasons.loc[season, "prior_sd_choices"]) for season in seasons],
            ["Spread between hitters, contact"]
            + [plain(two_part_seasons.loc[season, "prior_sd_contact"]) for season in seasons],
            ["Correlation of the two"]
            + [signed(two_part_seasons.loc[season, "prior_correlation"]) for season in seasons],
            ["Median sampling SD, choices"]
            + [plain(two_part_seasons.loc[season, "median_sampling_sd_choices"]) for season in seasons],
            ["Median sampling SD, contact"]
            + [plain(two_part_seasons.loc[season, "median_sampling_sd_contact"]) for season in seasons],
            ["Reliability, choices"]
            + [plain(two_part_seasons.loc[season, "reliability_choices"]) for season in seasons],
            ["Reliability, contact"]
            + [plain(two_part_seasons.loc[season, "reliability_contact"]) for season in seasons],
            ["Reliability, total (today's tau)"]
            + [plain(two_part_seasons.loc[season, "reliability_total"]) for season in seasons],
        ]
    )

    lines += [
        "",
        "## How far each number sits from today's (full seasons)",
        "",
        f"{stat} points, mean of the seasons unless marked.",
        "",
    ]
    largest = full.groupby("method", sort=False)["move_max_abs_points"].max()
    lowest = full.groupby("method", sort=False)["spearman_with_today"].min()
    lines += table(
        ["Method", "Mean move", "SD of the move", "Largest move (any season)", "Lowest Spearman",
         "Moved 5+ points (a season)", "Rank moved 10+ places", "Heaviest-chasing tenth",
         "Most selective tenth", "Median plus-or-minus"],
        [
            [
                METHODS[method],
                signed(mean_by_method.loc[method, "move_mean_points"]),
                plain(mean_by_method.loc[method, "move_sd_points"]),
                plain(largest[method], 1),
                plain(lowest[method], 3),
                plain(mean_by_method.loc[method, "moved_5_points_or_more"], 0),
                plain(mean_by_method.loc[method, "rank_moves_10_or_more"], 0),
                signed(mean_by_method.loc[method, "heavy_decile_move_points"], 1),
                signed(mean_by_method.loc[method, "selective_decile_move_points"], 1),
                plain(mean_by_method.loc[method].get("median_posterior_sd_points", np.nan), 1),
            ]
            for method in METHODS if method != TODAY
        ]
    )

    chase_range = full.groupby("method", sort=False)["r_squared_with_chase_rate"].agg(["min", "max"])
    lines += [
        "",
        "## Repeatability, chase rate and offense (reported, not a gate)",
        "",
        "Mean of the seasons. Offense is step 05's runs per 600 PA: the same season without "
        "plate appearances ending on a chased ball in play, and the next season's.",
        "",
    ]
    lines += table(
        ["Method", "Year-to-year r", "The part beyond chase rate, r", "r with next season's raw",
         "R squared with chase rate (range)", "r with same-season offense", "r with next season's offense"],
        [
            [
                METHODS[method],
                plain(mean_by_method.loc[method].get("year_to_year_r", np.nan), 3),
                plain(mean_by_method.loc[method].get("year_to_year_r_beyond_chase_rate", np.nan), 3),
                plain(mean_by_method.loc[method].get("r_with_next_season_raw", np.nan), 3),
                f"{chase_range.loc[method, 'min']:.2f}-{chase_range.loc[method, 'max']:.2f}",
                plain(mean_by_method.loc[method].get("r_same_season_offense", np.nan), 3),
                plain(mean_by_method.loc[method].get("r_next_season_offense", np.nan), 3),
            ]
            for method in METHODS
        ]
    )
    offense_by_method = (
        mean_by_method["r_same_season_offense"].dropna()
        if "r_same_season_offense" in mean_by_method else pd.Series(dtype=float)
    )
    if len(offense_by_method) and offense_by_method.idxmax() == "raw":
        offense_opening = (
            "The unshrunk number has the highest correlation with offense in the table, so this "
            "column cannot tell a good shrinkage from a bad one."
        )
    else:
        offense_opening = (
            "Offense is not a test of shrinkage: an estimator can track it better by carrying more "
            "of the contact part's noise."
        )

    lines += [
        "",
        offense_opening + " The contact part carries general "
        "hitting ability; an estimator that discounts its noise moves toward chase rate and away "
        f"from offense. How far {stat} should be allowed to move toward chase rate is a choice "
        "about what the stat is for, not something this check can settle.",
        "",
        f"## The {OUT_OF_SAMPLE_SCORE_SEASON} fold (written 2026-12-05, before any "
        f"{OUT_OF_SAMPLE_SCORE_SEASON} pitch)",
        "",
        f"Changed 2026-12-06, before any {OUT_OF_SAMPLE_SCORE_SEASON} pitch: the two-part column "
        "the fold tests became the plain-mean version step 04 now saves. The fitted-mean version, "
        "the subject when the fold was written, is still scored as its own row "
        f"({METHODS['two_part_fitted_mean']}). The settings are unchanged.",
        "",
        f"Fit on {OUT_OF_SAMPLE_FIT_SEASON}, score {OUT_OF_SAMPLE_SCORE_SEASON}'s raw value "
        "(hitters qualified in both, and the 100 PA sample weighted by second-season pitches); fit "
        f"on one half of {OUT_OF_SAMPLE_SCORE_SEASON}'s games, score the other, both directions. "
        "Scored once, on the finished season (at least "
        f"{OUT_OF_SAMPLE_FULL_SEASON_SHARE:.0%} of a full season's games in the pitch file).",
        "",
        "This is not the pooled rule again. Gate A2 leans on five season pairs, and one pair "
        "cannot carry it: the sign of a single pair's difference is close to a coin toss for an "
        "effect of 1%. So the fold has three readings. **SUPPORTS**: lower error on the season's "
        "split halves with the interval excluding zero, A3 as above, and next season the "
        "hitter-resampled 95% interval of the difference on the 100 PA pitch-weighted sample lies "
        "wholly below zero, with a lower error on the hitters qualified in both seasons too. "
        "**AGAINST**: the split-half interval lies wholly above zero, or the next-season one does "
        "(with a higher error on the qualified-in-both sample too). **INCONCLUSIVE**: anything "
        "else, which is the likely result.",
        "",
    ]

    if one_pair is not None and len(one_pair):
        pairs = one_pair[one_pair["method"] == "two_part"]
        counts = pairs["next_season_reading"].value_counts()
        lines += [
            "What one pair has been able to say: the same next-season reading applied to each "
            f"{seasons[0]}-{seasons[-1]} pair on its own, for the two-part number (100 PA "
            "pitch-weighted sample; these pairs are in sample, so this shows the power of the "
            "reading, not a result).",
            "",
        ]
        lines += table(
            ["Fit season", "Pairs of hitter-seasons", "MSE vs today's", "95% interval of the difference",
             "Share of resamples with two-part better", "Qualified in both, MSE vs today's", "Reads"],
            [
                [
                    int(row["season"]),
                    int(row["rows"]),
                    f"{row['difference_pct']:+.1f}%",
                    f"{row['ci_low']:+.2f} to {row['ci_high']:+.2f}",
                    f"{row['share_of_resamples_better']:.2f}",
                    f"{row['difference_pct_qualified_both']:+.1f}%",
                    row["next_season_reading"],
                ]
                for _, row in pairs.iterrows()
            ]
        )
        lines += [
            "",
            f"For {int(counts.get('for', 0))}, against {int(counts.get('against', 0))}, "
            f"inconclusive {int(counts.get('inconclusive', 0))} of {len(pairs)}.",
            "",
        ]

    lines += [
        f"**Status: {fold_status}.**",
        "",
    ]

    if len(fold_rule):
        fold_by = fold_summary.set_index(["test", "method"])
        split_test = f"{OUT_OF_SAMPLE_SCORE_SEASON}_split_half"
        wide_test = f"{OUT_OF_SAMPLE_SCORE_SEASON}_next_season_100_pa"
        qualified_test = f"{OUT_OF_SAMPLE_SCORE_SEASON}_next_season"
        lines += table(
            ["Method", "Split halves vs today's", "95% interval", "Mean miss (SE)",
             "Next season, 100 PA, vs today's", "95% interval", "Share of resamples better",
             "Next season, qualified both, vs today's", "A1", "A3", "Next season reads", "Reading",
             "Decided by"],
            [
                [
                    METHODS[row["method"]],
                    f"{fold_by.loc[(split_test, row['method']), 'difference_pct']:+.1f}%",
                    f"{fold_by.loc[(split_test, row['method']), 'ci_low']:+.2f} to "
                    f"{fold_by.loc[(split_test, row['method']), 'ci_high']:+.2f}",
                    with_error(row["mean_miss"], row["mean_miss_se"]),
                    f"{fold_by.loc[(wide_test, row['method']), 'difference_pct']:+.1f}%",
                    f"{fold_by.loc[(wide_test, row['method']), 'ci_low']:+.2f} to "
                    f"{fold_by.loc[(wide_test, row['method']), 'ci_high']:+.2f}",
                    f"{fold_by.loc[(wide_test, row['method']), 'share_of_resamples_better']:.2f}",
                    f"{fold_by.loc[(qualified_test, row['method']), 'difference_pct']:+.1f}%",
                    "holds" if row["gate_a1"] else "fails",
                    "holds" if row["gate_a3"] else "fails",
                    row["next_season_reading"],
                    row["verdict"],
                    row["decided_by"],
                ]
                for _, row in fold_rule.iterrows()
            ]
        )
        lines.append("")

    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def full_season_ends(described, ends):
    """The chase-rate ends on a full season: the pull applied, and the
    readings of how much of it is too much (see the report)."""

    full = described[described["test"] == "full_season"]
    today = full[full["method"] == TODAY].mean(numeric_only=True)
    two_part = full[full["method"] == "two_part"].mean(numeric_only=True)
    by = pd.DataFrame(ends).set_index(["test", "end"])
    out = []

    for end, column in (("heaviest-chasing tenth", "heavy_decile"),
                        ("most selective tenth", "selective_decile")):

        row = {
            "test": "full_season",
            "fit_share": 1.0,
            "end": end,
            "applied_shrink_runs": today[f"{column}_applied_shrink_runs"],
            "applied_shrink_points": today[f"{column}_applied_shrink_points"],
            "two_part_move_points": two_part[f"{column}_move_points"],
            "two_part_move_mean_points": two_part["move_mean_points"],
            # the two-part number's own level error: its mean minus the
            # plain mean of the same hitters' raw numbers
            "two_part_own_level_points": two_part["mean_minus_raw_mean_points"],
            # (c) the same move with only that taken out. Today's own
            # level error stays in, as it does in the measured miss that
            # readings (a) and (b) are built from.
            "two_part_move_less_own_level_points": (
                two_part[f"{column}_move_points"] - two_part["mean_minus_raw_mean_points"]
            ),
        }

        if ("split_half", end) in by.index and ("three_quarters", end) in by.index:
            half, three = by.loc[("split_half", end)], by.loc[("three_quarters", end)]
            points_per_run = today[f"{column}_applied_shrink_points"] / today[f"{column}_applied_shrink_runs"]
            # (a) the miss, continued in a straight line in the fit share
            per_share = (
                (three["miss_today_runs"] - half["miss_today_runs"])
                / (three["fit_share"] - half["fit_share"])
            )
            trend = three["miss_today_runs"] + per_share * (1.0 - three["fit_share"])
            row["projected_miss_runs_trend"] = trend
            row["projected_miss_points_trend"] = trend * points_per_run
            # (b) the full-season pull times the share not backed at three
            # quarters. It takes that share as constant in the fit share,
            # which the report checks against the shares it measured.
            share = -today[f"{column}_applied_shrink_runs"] * three["unwarranted_share"]
            row["projected_miss_runs_share"] = share
            row["projected_miss_points_share"] = share * points_per_run

        out.append(row)

    return out


# --------------------------------------------------
# RUN
# --------------------------------------------------

def run(pitches, appearances, board, offense, seasons=None, level_resamples=LEVEL_REFIT_RESAMPLES):
    """Everything, from the loaded tables. Returns the frames the files
    are written from. level_resamples: the refit resamples of the
    full-season level (fewer only in the unit tests)."""

    data = PricedPitches(pitches, appearances, board)
    seasons = [season for season in (seasons or RULE_SEASONS)]
    missing = [season for season in seasons if season not in data.seasons]

    if missing:
        raise SystemExit(f"The pitch file has no {missing} pitches; the rule was set on {seasons}.")

    fits, full = full_season_fits(data, seasons)
    reproduction = check_reproduction(data, fits, board) if "chase_plus" in board else {
        "chase_plus": np.nan, "chase_plus_two_part": np.nan, "scale_to_600_pa": np.nan,
    }

    tests = {
        "split_half": fold_rows(data, "split_half", seasons, parity(2), 2, score_one_fold=False),
        "two_thirds": fold_rows(data, "two_thirds", seasons, parity(3), 3, score_one_fold=True),
        "three_quarters": fold_rows(data, "three_quarters", seasons, parity(4), 4, score_one_fold=True),
        "split_half_own_scale": fold_rows(
            data, "split_half_own_scale", seasons, parity(2), 2, score_one_fold=False, own_scale=True
        ),
    }

    if data.after_median_date is not None:
        tests["halves_by_date"] = fold_rows(
            data, "halves_by_date", seasons, by_date(data), 2, score_one_fold=False
        )

    following = next_season_rows(data, fits, full, list(zip(seasons, seasons[1:])))

    for test in ("next_season", "next_season_100_pa"):
        tests[test] = following[following["test"] == test].reset_index(drop=True)

    summaries, details, ends = [], [], []

    for test, rows in tests.items():
        if rows.empty:
            continue
        summary, detail = summarise_test(rows, test)
        summaries.append(summary)
        details.append(detail)
        if test in FIT_SHARE:
            ends += chase_rate_ends(rows, test)

    summary = pd.concat(summaries, ignore_index=True)
    rule = apply_rule(
        summary, "split_half", ["next_season", "next_season_100_pa"],
        SPLIT_HALF_SEASONS_NEEDED, NEXT_SEASON_PAIRS_NEEDED, "decision_rule_set_on_2021_2026",
    )

    described = describe_full_seasons(data, fits, offense)
    ends += full_season_ends(described, ends)
    ends = pd.DataFrame(ends)

    level = pd.concat(
        [level_against_raw(tests[design], design) for design in LEVEL_FIT_SHARE
         if design in tests and not tests[design].empty]
        + [level_against_raw(
            full_season_rows(fits), "full_season",
            refit=level_refit(season_inputs(data, full, seasons), resamples=level_resamples),
        )],

        ignore_index=True
    )

    fold_status, fold_summary, fold_rule = out_of_sample_fold(data)

    return {
        "data": data,
        "seasons": seasons,
        "one_pair": one_pair_at_a_time(tests),
        "summary": summary,
        "detail": pd.concat(details + [described], ignore_index=True),
        "described": described,
        "level": level,
        "rule": rule,
        "ends": ends,
        "reproduction": reproduction,
        "fold_status": fold_status,
        "fold_summary": fold_summary,
        "fold_rule": fold_rule,
    }


def main():

    parser = argparse.ArgumentParser(
        description="Check the shrinkage of Chase+ / xChase+ on games the fit did not see."
    )
    parser.add_argument(
        "--expected-contact", action="store_true",
        help="check the xChase+ run (results/xchase/) instead of the Chase+ run",
    )
    arguments = parser.parse_args()

    project_dir = Path(__file__).resolve().parent
    if not (project_dir / "data").exists():
        project_dir = project_dir.parent

    stat = "xChase+" if arguments.expected_contact else "Chase+"
    pitches, appearances, board, offense, results = load(project_dir, arguments.expected_contact)
    out = run(pitches, appearances, board, offense)

    summary = pd.concat(
        [out["summary"], out["ends"].assign(method="chase_rate_ends"), out["level"], out["rule"],
         out["one_pair"], out["fold_summary"], out["fold_rule"]],
        ignore_index=True
    )

    output_detail = results / "shrinkage_check.csv"
    output_summary = results / "shrinkage_check_summary.csv"
    output_report = results / "shrinkage_check.md"

    out["detail"].to_csv(output_detail, index=False, encoding="utf-8")
    summary.to_csv(output_summary, index=False, encoding="utf-8")
    write_report(
        output_report, stat, out["summary"], out["rule"], out["ends"], out["described"],
        out["level"], out["reproduction"], out["fold_status"], out["fold_summary"], out["fold_rule"],
        out["seasons"],
        out["one_pair"],
    )

    by = out["summary"].set_index(["test", "method"])
    print(f"Shrinkage check, {stat} ({out['seasons'][0]}-{out['seasons'][-1]})")
    print()
    print(
        f"Rebuilds step 04's headline to {out['reproduction']['chase_plus']:.1g} points"
        + ("" if pd.isna(out["reproduction"]["chase_plus_two_part"]) else
           f" and its two-part column to {out['reproduction']['chase_plus_two_part']:.1g}")
        + "."
    )
    print()
    print("Mean squared error against today's shrinkage (runs per 600 PA, squared):")
    print()

    shown = out["summary"][out["summary"]["test"].isin(["split_half", "next_season", "next_season_100_pa"])]
    print(
        shown.assign(
            interval=lambda frame: frame["ci_low"].map("{:+.2f}".format) + " to "
            + frame["ci_high"].map("{:+.2f}".format),
            better=lambda frame: frame["seasons_better"].astype(str) + " of " + frame["seasons"].astype(str),
        )[["test", "method", "mse", "difference_pct", "interval", "better", "slope"]]
        .round(2)
        .to_string(index=False)
    )

    print()
    print("The decision rule (set on these seasons; not a pre-registration):")
    print()
    full_level = out["level"][out["level"]["test"] == "level_full_season"].set_index("method")
    print(
        out["rule"].assign(
            level=lambda frame: frame["mean_miss"].map("{:+.2f}".format) + " ("
            + frame["mean_miss_se"].map("{:.2f}".format) + ", fixed)",
            full=lambda frame: frame["method"].map(
                lambda method: "{:+.2f} ({:.2f}{})".format(
                    full_level.loc[method, "raw_minus_number"],
                    full_level.loc[method, "raw_minus_number_se"],
                    "" if is_refit(full_level.loc[method]) else ", fixed",
                )
            ),
        )[["method", "gate_a1", "gate_a2", "gate_a3", "verdict", "decided_by", "level", "full"]]
        .rename(columns={
            "level": "level on half a season (SE, fits held fixed)",
            "full": "level on full seasons (SE, refit), neither a gate",
        })

        .to_string(index=False)
    )
    print()
    print(
        f"Two-part, split halves: {by.loc[('split_half', 'two_part'), 'difference_pct']:+.1f}% "
        f"against today's; next season {by.loc[('next_season', 'two_part'), 'difference_pct']:+.1f}%."
    )
    print(level_sentence(out["level"]))
    print(saved_column_sentence(
        out["level"], "xchase_plus_two_part" if arguments.expected_contact else "chase_plus_two_part"
    ))
    print()
    print(
        f"The {OUT_OF_SAMPLE_SCORE_SEASON} fold (fit on {OUT_OF_SAMPLE_FIT_SEASON}, score "
        f"{OUT_OF_SAMPLE_SCORE_SEASON}; split halves of {OUT_OF_SAMPLE_SCORE_SEASON}): "
        f"{out['fold_status']}."
    )

    if len(out["one_pair"]):
        pairs = out["one_pair"][out["one_pair"]["method"] == "two_part"]
        print(
            "Its next-season reading on each 2021-2026 pair alone (two-part): "
            + ", ".join(f"{int(row['season'])} {row['next_season_reading']}" for _, row in pairs.iterrows())
            + "."
        )

    if len(out["fold_rule"]):
        print()
        print(out["fold_rule"][["method", "gate_a1", "gate_a3", "next_season_reading", "verdict",
                                "decided_by"]].to_string(index=False))

    print()
    print("Saved:")
    for path in (output_detail, output_summary, output_report):
        print(f"  {path.relative_to(project_dir)}")


if __name__ == "__main__":
    main()
