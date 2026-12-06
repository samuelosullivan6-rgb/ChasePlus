"""
The pieces of the chase method that more than one script needs, in one
place so they cannot drift apart:

  - the plate geometry (HALF_PLATE_PLUS_BALL, BALL_RADIUS) that scripts
    02, 04, 12, 13, the card surfaces and the TrackMan adapter all draw
    the zone edge with;
  - the pitch groups (fastball / breaking / offspeed) the coaching
    scripts and the pitch-group baseline in step 04 share;
  - the called-strike model of step 04: which side of the zone a take
    missed on, the feature columns, and the monotone logistic model with
    one distance curve per side, plus the two comparison models;
  - the DerSimonian-Laird estimator the headline shrinkage uses, and the
    two-part shrinkage step 04 carries beside it (choices and contact
    shrunk together under a 2 x 2 prior: the covariance fit by EM, the
    means the plain means of the two parts; two_part_prior below).

Step 04 imports from here and the college path (college_method.py) does
too, so the college build prices a take exactly as the MLB build does.
07_check_chase_invariants.py reads the literal settings below with the
ast module; keep them as plain top-level NAME = <literal> assignments.

tests/test_chase_model.py exercises everything here on a synthetic
season.
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logit as log_odds
from scipy.sparse import csr_matrix
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler


# --------------------------------------------------
# GEOMETRY
# --------------------------------------------------

# Horizontally the zone edge is 0.83 ft from the middle of the plate:
# half the plate (8.5 in) plus a ball radius (1.45 in). Vertically the
# zone is the hitter's own sz_top / sz_bot, with no ball radius added.
HALF_PLATE_PLUS_BALL = 0.83

# A baseball's radius in feet. Statcast's out-of-zone flag counts a
# ball's width above and below the zone.
BALL_RADIUS = 0.121


# --------------------------------------------------
# PITCH GROUPS
# --------------------------------------------------

FASTBALLS = ["FF", "SI", "FC", "FA"]
BREAKING = ["SL", "ST", "CU", "KC", "SV", "CS"]
OFFSPEED = ["CH", "FS", "FO", "EP", "KN"]

PITCH_GROUPS = ["fastball", "breaking", "offspeed"]


def pitch_group(pitch_type):
    """fastball / breaking / offspeed, or other (unknown or rare types)."""

    pitch_type = pd.Series(pitch_type)

    return pd.Series(
        np.select(
            [
                pitch_type.isin(FASTBALLS),
                pitch_type.isin(BREAKING),
                pitch_type.isin(OFFSPEED),
            ],
            PITCH_GROUPS,
            "other",
        ),
        index=pitch_type.index,
    )


# --------------------------------------------------
# CALLED-STRIKE MODEL SETTINGS
# --------------------------------------------------

# Knots of the called-strike distance spline, in feet outside the zone.
# Past the last knot the curve is linear in log-odds. Knots beyond 0.7 ft
# let the thin tail bend back up past about 1.15 ft (a pitch four feet off
# more likely to be a called strike than one a foot off), so they stop
# at 0.7.
CALLED_STRIKE_DISTANCE_KNOTS = [0.0, 0.10, 0.20, 0.30, 0.45, 0.70]

# Ridge penalty on every coefficient of the called-strike model but the
# intercept. Enough to keep the fit unique where a side of the zone has no
# called strikes far out; at scikit-learn's default (1.0) it held the
# tails up, so takes nowhere near the zone came out a little over-called
# (by 0.1 to 0.4 per 1,000) above and below.
CALLED_STRIKE_PENALTY = 0.01

COUNTS_IN_ORDER = [
    (balls, strikes)
    for balls in range(4)
    for strikes in range(3)
]

# The sides of the zone in the model, the first one the reference.
ZONE_SIDES = ["side", "above", "below", "corner"]


# --------------------------------------------------
# WHICH SIDE OF THE ZONE A PITCH MISSED ON
# --------------------------------------------------

def label_zone_side(frame):
    """
    Two columns for a frame of out-of-zone pitches with plate_x, plate_z,
    sz_top, sz_bot and distance_outside_zone:

      miss_direction  side / above / below / corner / on the edge /
                      unknown, from the raw geometry
      zone_side       the model's version: on the edge joins side, a take
                      above or below but within a ball's radius of the
                      recorded edge joins corner (it was flagged out by
                      the side edge), unknown is missing

    Same geometry as distance_outside_zone in script 02.
    """

    sideways_miss = (
        frame["plate_x"].abs() - HALF_PLATE_PLUS_BALL
    ).clip(lower=0)

    above_miss = (frame["plate_z"] - frame["sz_top"]).clip(lower=0)
    below_miss = (frame["sz_bot"] - frame["plate_z"]).clip(lower=0)

    miss_direction = pd.Series(
        np.select(
            [
                frame[["plate_x", "plate_z", "sz_top", "sz_bot"]]
                .isna()
                .any(axis=1),
                (sideways_miss > 0) & ((above_miss > 0) | (below_miss > 0)),
                sideways_miss > 0,
                above_miss > 0,
                below_miss > 0,
            ],
            ["unknown", "corner", "side", "above", "below"],
            default="on the edge",
        ),
        index=frame.index,
    )

    zone_side = miss_direction.replace({"on the edge": "side", "unknown": np.nan})

    zone_side = zone_side.mask(
        zone_side.isin(["above", "below"])
        & (frame["distance_outside_zone"] < BALL_RADIUS),
        "corner",
    )

    return miss_direction, zone_side


# --------------------------------------------------
# FEATURE COLUMNS
# --------------------------------------------------

def distance_only_features(frame):
    """Distance alone. Only used as the comparison model in the check."""

    return pd.DataFrame(
        {
            "distance_outside_zone": (
                frame["distance_outside_zone"].astype(float)
            )
        },
        index=frame.index
    )


def no_side_features(frame):
    """
    Distance and the count indicators, without the side of the zone. The
    model before October 2026; kept as the comparison in the check.
    """

    features = distance_only_features(frame)

    balls = frame["balls"].to_numpy()
    strikes = frame["strikes"].to_numpy()

    for count_balls, count_strikes in COUNTS_IN_ORDER[1:]:

        features[f"count_{count_balls}_{count_strikes}"] = (
            (balls == count_balls)
            & (strikes == count_strikes)
        ).astype(float)

    return features


def called_strike_features(frame):
    """
    Raw distance (the splines are built inside the model), one 0/1 column
    per side of the zone, and one 0/1 column for every count except 0-0.
    The columns are the same for any slice of pitches, so a model fit on
    one set can score another.
    """

    features = no_side_features(frame)

    zone_side = frame["zone_side"].to_numpy()

    for position, side in enumerate(ZONE_SIDES):
        features.insert(
            1 + position,
            f"side_{side}",
            (zone_side == side).astype(float)
        )

    return features


def distance_spline(knots=None):
    """The cubic spline of distance, with fixed knots."""

    if knots is None:
        knots = CALLED_STRIKE_DISTANCE_KNOTS

    return SplineTransformer(
        knots=np.array(knots).reshape(-1, 1),
        degree=3,
        extrapolation="linear",
        include_bias=False
    )


# --------------------------------------------------
# THE MODEL
# --------------------------------------------------

class MonotoneCalledStrikeModel(BaseEstimator, ClassifierMixin):
    """
    Logistic regression with one distance curve per side of the zone, each
    unable to rise with distance, plus the count indicators.

    Each side's curve is a weighted sum of the cubic spline's tail sums
    (the basis functions from the k-th on, added up), which never fall
    with distance and stay flat past the last knot, plus the distance
    past the last knot, which keeps the curve falling in the tail. Every
    weight is held at or above zero and enters with a minus sign, so no
    side's curve can rise with distance, in any count. The side and count
    terms are free. Fit by maximum likelihood with a light ridge penalty
    (penalty) on every term but the intercept.

    Takes called_strike_features' columns.
    """

    def __init__(self, knots=None, penalty=CALLED_STRIKE_PENALTY):
        self.knots = list(CALLED_STRIKE_DISTANCE_KNOTS if knots is None else knots)
        self.penalty = penalty

    def fit(self, X, y):

        design, names, is_curve = self._design(X)
        design_transposed = design.T.tocsr()
        outcomes = np.asarray(y, dtype=float)
        penalty = self.penalty

        def loss_and_gradient(theta):

            linear = design @ theta
            loss = np.sum(np.logaddexp(0, linear) - outcomes * linear)
            gradient = design_transposed @ (expit(linear) - outcomes)

            penalized = theta.copy()
            penalized[0] = 0.0

            loss += 0.5 * penalty * penalized @ penalized
            gradient += penalty * penalized

            return loss, gradient

        start = np.zeros(design.shape[1])
        start[0] = log_odds(np.clip(outcomes.mean(), 1e-6, 1 - 1e-6))

        result = minimize(
            loss_and_gradient,
            start,
            jac=True,
            method="L-BFGS-B",
            bounds=[
                (0.0, None) if curve else (None, None)
                for curve in is_curve
            ],
            options={"maxiter": 20000, "ftol": 1e-13, "gtol": 1e-7},
        )

        self.coef_ = result.x
        self.feature_names_ = names
        self.converged_ = bool(result.success)
        self.n_iter_ = int(result.nit)

        return self

    def coefficient(self, name):

        return float(self.coef_[self.feature_names_.index(name)])

    def decision_function(self, X):

        design, _, _ = self._design(X)

        return design @ self.coef_

    def predict_proba(self, X):

        chance = expit(self.decision_function(X))

        return np.column_stack([1 - chance, chance])

    def _design(self, X):
        """
        The model's columns: intercept, one 0/1 column per side but the
        reference, the count indicators, then each side's curve columns
        (negative tail sums and negative distance past the last knot,
        zero off that side). Also returns the names and which columns
        are curve weights.
        """

        knots = self.knots
        distance = X["distance_outside_zone"].to_numpy(dtype=float)
        last_knot = knots[-1]

        basis = SplineTransformer(
            knots=np.array(knots).reshape(-1, 1),
            degree=3,
            extrapolation="constant",
            include_bias=True
        ).fit([[0.0], [last_knot]]).transform(
            np.clip(distance, 0, last_knot).reshape(-1, 1)
        )

        # The first tail sum is the whole basis, 1 everywhere, so it is
        # left out.
        tail_sums = np.cumsum(basis[:, ::-1], axis=1)[:, ::-1][:, 1:]
        past_last_knot = np.clip(distance - last_knot, 0, None)

        curve = np.column_stack([tail_sums, past_last_knot])

        sides = {
            side: X[f"side_{side}"].to_numpy(dtype=float)
            for side in ZONE_SIDES
        }

        count_columns = [
            column for column in X.columns if column.startswith("count_")
        ]

        columns = [np.ones(len(X))]
        names = ["intercept"]
        is_curve = [False]

        for side in ZONE_SIDES[1:]:
            columns.append(sides[side])
            names.append(f"side_{side}")
            is_curve.append(False)

        for column in count_columns:
            columns.append(X[column].to_numpy(dtype=float))
            names.append(column)
            is_curve.append(False)

        for side in ZONE_SIDES:
            for position in range(curve.shape[1]):
                columns.append(-curve[:, position] * sides[side])
                names.append(
                    f"{side}_past_last_knot"
                    if position == curve.shape[1] - 1
                    else f"{side}_tail_sum_{position + 1}"
                )
                is_curve.append(True)

        # Each row is non-zero in about 11 of the 47 columns.
        return csr_matrix(np.column_stack(columns)), names, is_curve


def new_called_strike_model(knots=None, penalty=CALLED_STRIKE_PENALTY):
    """
    The model used for pricing: a distance curve per side of the zone
    that cannot rise with distance, plus count. Each season fits its own.
    """

    return MonotoneCalledStrikeModel(knots=knots, penalty=penalty)


def new_no_side_model(knots=None):
    """
    The model without the side of the zone: one distance spline for every
    take, any other columns (the count indicators) passed straight
    through. Only used as a comparison in the check.
    """

    distance_curve = Pipeline([
        ("spline", distance_spline(knots)),
        ("scale", StandardScaler()),
    ])

    features = ColumnTransformer(
        [("distance", distance_curve, ["distance_outside_zone"])],
        remainder="passthrough",
        verbose_feature_names_out=False
    )

    return Pipeline([
        ("features", features),
        ("logit", LogisticRegression(max_iter=1000)),
    ])


def curve_never_rises(model, zone_side, distances=None, balls=0, strikes=0):
    """
    True if the fitted called-strike chance never rises with distance on
    one side of the zone, checked on a grid (0 to 10 ft by default).
    """

    if distances is None:
        distances = np.linspace(0, 10, 4001)

    grid = pd.DataFrame({
        "distance_outside_zone": np.asarray(distances, dtype=float),
        "zone_side": zone_side,
        "balls": balls,
        "strikes": strikes,
    })

    curve = model.predict_proba(called_strike_features(grid))[:, 1]

    return not (np.diff(curve) > 1e-12).any()


# --------------------------------------------------
# SHRINKAGE
# --------------------------------------------------

def estimate_between_hitter_variance(effects, standard_errors):
    """
    DerSimonian-Laird. Returns tau squared (the real spread between
    hitters, with measurement noise removed, floored at zero), the
    inverse-variance-weighted mean, and Cochran's Q.
    """

    effects = np.asarray(effects, dtype=float)
    standard_errors = np.asarray(standard_errors, dtype=float)

    weights = 1.0 / (standard_errors ** 2)

    weighted_mean = (
        np.sum(weights * effects)
        / np.sum(weights)
    )

    q_statistic = np.sum(
        weights * (effects - weighted_mean) ** 2
    )

    k = len(effects)

    scaling = (
        np.sum(weights)
        - np.sum(weights ** 2) / np.sum(weights)
    )

    tau_squared = (q_statistic - (k - 1)) / scaling

    return max(tau_squared, 0.0), weighted_mean, q_statistic


def shrink(effects, standard_errors, tau_squared, toward):
    """
    Pull each effect toward `toward` by SE^2 / (SE^2 + tau^2). Returns the
    shrunk effects and the factors. With tau^2 = 0 everything collapses
    to `toward`.
    """

    effects = np.asarray(effects, dtype=float)
    variance = np.asarray(standard_errors, dtype=float) ** 2

    if tau_squared > 0:
        factor = variance / (variance + tau_squared)
    else:
        factor = np.ones_like(variance)

    return effects - factor * (effects - toward), factor


# Which shrinkage makes the headline number. This is a record, not a
# switch: "total" is DerSimonian-Laird on the season total above (every
# result through 2026, and the cards the frozen 2026 predictions were
# printed beside), and it is the only value step 04 knows.
# 07_check_chase_invariants.py asserts it. The two-part shrinkage below is
# always computed beside the headline (chase_plus_two_part) and never
# replaces it; scripts/27_check_shrinkage.py says why.
SHRINKAGE_METHOD = "total"

# What the two-part number shrinks toward. This is a record, not a
# switch: "plain" means the prior means are the plain means of the two
# parts over the season's qualified hitters (every hitter-season counted
# once), with the 2 x 2 covariance from the free-mean EM fit below
# (two_part_prior). Step 04 refuses any other value and step 07 asserts
# it; step 27 calls two_part_prior and does not read it. Until 2026-12-06 the saved number shrank toward the
# fitted means instead (fit_component_prior's mean). That version sat
# about 0.12 runs per 600 PA low on xChase+ and 0.48 on Chase+; the plain
# means leave about 0.04 and 0.16 (27_check_shrinkage.py, which still
# carries the fitted-mean version as a diagnostic row). The choice was
# made after that miss was seen on 2021-2026, so those seasons describe
# it and do not test it; the 2027 fold in step 27 is the test.
TWO_PART_PRIOR_MEAN = "plain"

# The EM that fits the two-part prior runs a fixed number of steps, so a
# rerun is identical to the last digit. 400 is far past convergence: one
# more step moves the prior by less than 1e-12 on every season, half
# season and both runs (step 07 checks the saved covariance is a fixed
# point of the free-mean EM).
SHRINKAGE_EM_ITERATIONS = 400


def split_choices_contact(expected_cost, is_chase, chase_cost, league_chase_rate):
    """
    Split a pitch's runs saved into two parts that add back up to it:

        choices = expected_cost - is_chase * league cost per chase
        contact = is_chase * (league cost per chase - chase_cost)

    choices is what the swing decision cost against the league in the same
    cell (a take earns the cell's expected cost, a chase gives back the
    cell's average chase). contact is what the swing produced against the
    league's average chase there. The league cost per chase is the cell's
    expected cost over its chase rate, which is the mean cost of the
    cell's chases (leak_rules.add_choices_contact computes it that way; the
    two agree to 1e-16).

    `expected_cost` and `league_chase_rate` must come from the same cell
    as the baseline runs saved is measured against. A pitch with no cell
    (a missing rate) or a cell nobody chased in gets a league cost per
    chase of 0, as in leak_rules.
    """

    expected_cost = np.asarray(expected_cost, dtype=float)
    is_chase = np.asarray(is_chase, dtype=float)
    chase_cost = np.asarray(chase_cost, dtype=float)
    league_chase_rate = np.asarray(league_chase_rate, dtype=float)

    has_rate = league_chase_rate > 0

    league_cost_per_chase = np.where(
        has_rate,
        expected_cost / np.where(has_rate, league_chase_rate, 1.0),
        0.0
    )

    choices = expected_cost - is_chase * league_cost_per_chase
    contact = is_chase * (league_cost_per_chase - chase_cost)

    return choices, contact


def _nearest_positive_definite(matrix, floor=1e-8):
    """Symmetrise, and lift any eigenvalue below `floor` up to it."""

    matrix = (matrix + matrix.T) / 2
    values, vectors = np.linalg.eigh(matrix)

    return (vectors * np.clip(values, floor, None)) @ vectors.T


def _prior_mean(parts, precisions):
    """The mean that maximises the likelihood for a given prior
    covariance: each hitter weighted by (prior + his sampling)^-1."""

    return np.linalg.solve(
        precisions.sum(axis=0),
        np.einsum("nij,nj->i", precisions, parts)
    )


def component_prior_step(parts, sampling_covariances, prior_covariance):
    """
    One EM step for the prior covariance. Returns the mean that goes with
    the covariance passed in, and the next covariance. At the fitted prior
    the covariance comes back unchanged.
    """

    parts = np.asarray(parts, dtype=float)
    sampling = np.asarray(sampling_covariances, dtype=float)

    precisions = np.linalg.inv(prior_covariance[None] + sampling)
    mean = _prior_mean(parts, precisions)

    weights = np.einsum("ij,njk->nik", prior_covariance, precisions)
    posterior = mean + np.einsum("nij,nj->ni", weights, parts - mean)
    posterior_covariance = (
        prior_covariance[None]
        - np.einsum("nij,jk->nik", weights, prior_covariance)
    )

    away = posterior - mean

    next_covariance = _nearest_positive_definite(
        (posterior_covariance + np.einsum("ni,nj->nij", away, away)).mean(axis=0)
    )

    return mean, next_covariance


def fit_component_prior(parts, sampling_covariances,
                        iterations=SHRINKAGE_EM_ITERATIONS):
    """
    The prior for a hitter's parts (for the two-part shrinkage: choices
    and contact, runs per 600 PA).

    parts: (hitters, k) raw values. sampling_covariances: (hitters, k, k),
    each hitter's own sampling covariance of his parts.

    Returns the prior mean (k,) and covariance (k, k) that maximise the
    marginal likelihood parts_i ~ N(mean, prior + sampling_i). EM from the
    moment estimate, a fixed number of steps. The mean is the
    random-effects mean: hitters are weighted by (prior + sampling_i)^-1,
    not by 1 / sampling_i as the DerSimonian-Laird target above is.

    It is not the plain mean of the parts either. A part whose sampling
    variance rises with its value (contact does: a hitter's best contact
    on chases is also his noisiest) gets a fitted mean below its plain
    mean, and numbers shrunk toward it sit lower with it. So the saved
    two-part number keeps this covariance and shrinks toward the plain
    means instead (two_part_prior below); the fitted mean is kept for
    step 07's check and step 27's diagnostic row.
    """

    parts = np.asarray(parts, dtype=float)
    sampling = np.asarray(sampling_covariances, dtype=float)

    k = parts.shape[1]

    prior_covariance = _nearest_positive_definite(
        np.cov(parts.T).reshape(k, k) - sampling.mean(axis=0)
    )

    for _ in range(iterations):
        _, prior_covariance = component_prior_step(parts, sampling, prior_covariance)

    mean = _prior_mean(parts, np.linalg.inv(prior_covariance[None] + sampling))

    return mean, prior_covariance


def two_part_prior(parts, sampling_covariances,
                   iterations=SHRINKAGE_EM_ITERATIONS):
    """
    The prior the two-part number is shrunk under (TWO_PART_PRIOR_MEAN).
    Steps 04 and 27 both call this, so the saved column and the check of
    it cannot drift apart.

    Returns three things:

      - the prior mean used (k,): the plain mean of each part over the
        hitters passed in, every hitter counted once, not weighted by
        plate appearances or by precision;
      - the fitted mean (k,): fit_component_prior's mean, the
        maximum-likelihood mean for the covariance below. Not used to
        shrink. It is returned so the old version can be rebuilt;
      - the covariance (k, k): fit_component_prior's, with the mean left
        free in the EM. It is not refit with the mean fixed at the plain
        means.

    The weights W_i and the posterior covariance depend on the
    covariance only, so they are the same under either mean. What the
    mean changes is the level. Shrunk toward the fitted mean, the
    hitters' average posterior is exactly the fitted mean. Shrunk toward
    the plain mean, the average of (raw minus posterior) is
    mean_i(W_i) (plain mean - fitted mean). For the total this works
    part by part: each part's gap (plain minus fitted mean) times the
    share of that part a hitter's shrunk total keeps (the column sums of
    W_i, step 04's choices_weight_kept and contact_weight_kept), averaged
    over hitters and added up. The two gaps have opposite signs. The
    fitted mean of contact sits below the plain mean and the fitted mean
    of choices above it, and choices keep more of themselves (0.78 to
    0.87 against 0.40 to 0.63). On 2021-2026 the choices term is -0.09
    to -0.14 runs per 600 PA. It cancels most of the contact term on
    xChase+ (+0.12 to +0.18) and 35-50% of it on Chase+ (+0.22 to
    +0.31).
    """

    parts = np.asarray(parts, dtype=float)
    fitted_mean, covariance = fit_component_prior(
        parts, sampling_covariances, iterations=iterations
    )

    return parts.mean(axis=0), fitted_mean, covariance


def shrink_components(parts, sampling_covariances, prior_mean, prior_covariance):
    """
    Shrink every hitter's parts together. Returns

      - the posterior mean (hitters, k):
            prior_mean + W_i (parts_i - prior_mean)
      - the posterior covariance (hitters, k, k): prior - W_i prior
      - the weights W_i = prior (prior + sampling_i)^-1 (hitters, k, k).

    The shrunk total is the sum of a hitter's posterior parts, and its
    variance the sum of every entry of his posterior covariance. Column j
    of W_i summed over rows is what one more raw run in part j adds to
    his shrunk total. With one part this is chase_model.shrink.
    """

    parts = np.asarray(parts, dtype=float)
    sampling = np.asarray(sampling_covariances, dtype=float)
    prior_mean = np.asarray(prior_mean, dtype=float)
    prior_covariance = np.asarray(prior_covariance, dtype=float)

    weights = np.einsum(
        "ij,njk->nik",
        prior_covariance,
        np.linalg.inv(prior_covariance[None] + sampling)
    )

    posterior = prior_mean + np.einsum("nij,nj->ni", weights, parts - prior_mean)

    posterior_covariance = (
        prior_covariance[None]
        - np.einsum("nij,jk->nik", weights, prior_covariance)
    )

    return posterior, posterior_covariance, weights
