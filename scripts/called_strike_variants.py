"""
Called-strike model variants, beside the pipeline: what
26_check_called_strike_variants.py is built from.

Step 04 prices a take with a called-strike model that knows how far
outside the zone the pitch was, which side of the zone it missed on and
the count (chase_model.MonotoneCalledStrikeModel, 47 coefficients). It
does not know the pitch. This module holds what is needed to ask what
that costs, without touching chase_model.py, step 04 or step 07:

  VariantCalledStrikeModel   today's model plus free columns. Its design
                             matrix is the parent's 47 columns (built by
                             the parent, so they cannot drift) with the
                             free columns beside them; same ridge, same
                             bounds on the curve weights.
  projected_newton           the solver. Same penalised likelihood and
                             bounds as the parent's L-BFGS-B fit, solved
                             by Bertsekas's projected Newton in about 20
                             iterations where L-BFGS takes about 2,000.
                             With no free columns it reaches the
                             parent's in-sample log loss to six digits in
                             every season, and its strike chance on every
                             pitch to 1e-5 to 6e-5 in five seasons and to
                             0.006 in 2024 (the check writes the largest
                             difference as its "solver" row).
  VARIANTS                   side              today's model
                             side_pitch_group  + a level for breaking,
                                               offspeed and other pitches,
                                               and for breaking and
                                               offspeed above, below and
                                               on the corners (56)
                             everything        + movement, handedness and
                                               where along the edge the
                                               pitch crossed (80). A
                                               reference for how much the
                                               recorded pitch could
                                               explain, not a candidate.
  price_with_rate            college_method.price() with the called-strike
                             chance supplied, so a variant is priced by
                             the same code the round trip checks against
                             step 04 (value if taken, chase cost, the
                             league baseline, runs saved), and
                             college_method.hitter_seasons() then
                             re-estimates every standard error and the
                             DerSimonian-Laird spread under the variant.
  chase_weighted_residual    how far a model is off on takes that look
                             like the pitches hitters chase: the take
                             residual in each swing-propensity bin x
                             distance bucket, weighted by the chases in
                             it. This measures the model's misfit where
                             chases live, on what Statcast records. It
                             cannot see selection on what is not recorded.
  verdict                    the rule a variant is judged by, against
                             today's model.

THE RULE (set on 2021-2026 data, after the sizing; not pre-registered)

A variant is judged against today's model, never against another
variant, season by season. The evidence for changing the price of a take
has to be on the takes, where chases live. xChase+ is mostly chase rate
and the borderline bucket is 12% of chase cost, so no take price can
move a year-to-year or offense correlation by 0.01: the hitter-level
correlations are do-no-harm guards and cannot be the reason to adopt.

  Drop         if in any season its out-of-fold log loss on takes is not
               lower than today's, or its chase-weighted take residual is
               farther from zero than today's by more than its own
               standard error.
  Adopt        only if all of: out-of-fold log loss lower in every season
               and by at least 1% on average; the chase-weighted take
               residual nearer zero than today's in every season and
               within 3 SE of zero in every season; on margins the
               variant was not fit to, no more cells beyond 3 SE than
               today's in any season and fewer in total; and no harm at
               hitter level (year-to-year r of unshrunk xChase+ and of
               the part chase rate does not explain: neither falls by
               more than 2 bootstrap SE and more than 0.005 under both
               baseline cells). A run with no two consecutive seasons
               cannot apply that guard and so cannot adopt.
  Keep beside  otherwise: a check file, not the headline.

tests/test_called_strike_variants.py exercises this file on synthetic
seasons.
"""

import contextlib
import hashlib

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from scipy.special import expit, logit as log_odds
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold

import chase_model as cm
import college_method as method


KEYS = ["game_pk", "at_bat_number", "pitch_number"]

# The two buckets where the called-strike chance is material.
NEAR_BUCKETS = ["borderline", "just off"]


# --------------------------------------------------
# THE VARIANTS
# --------------------------------------------------

GROUP_COLUMNS = ["group_breaking", "group_offspeed", "group_other"]

GROUP_X_SIDE_COLUMNS = [
    f"group_{group}_{side}"
    for group in ("breaking", "offspeed")
    for side in cm.ZONE_SIDES[1:]
]

# Induced vertical break, vertical approach angle and velocity, each
# also above and below the zone, and horizontal movement back toward the
# plate on side misses. All in season standard deviations.
MOVEMENT_COLUMNS = (
    ["pfx_z", "vaa", "release_speed"]
    + [f"{column}_{side}" for column in ("pfx_z", "vaa", "release_speed")
       for side in ("above", "below")]
    + ["toward_side"]
)

HANDEDNESS_COLUMNS = [
    "stand_L", "p_L", "same_hand",
    "inside_side", "inside_corner", "inside_side_L", "outside_side_L",
]

# Where along the edge the pitch crossed: height within the zone on side
# misses, position across the plate above and below, inside or outside,
# high or low corner.
LOCATION_COLUMNS = [
    "height_side", "height_squared_side",
    "across_above", "across_squared_above",
    "across_below", "across_squared_below",
    "inside_side", "inside_corner", "high_corner",
]

COLUMN_GROUPS = {
    "group": GROUP_COLUMNS,
    "group_x_side": GROUP_X_SIDE_COLUMNS,
    "movement": MOVEMENT_COLUMNS,
    "handedness": HANDEDNESS_COLUMNS,
    "location": LOCATION_COLUMNS,
}

# name: the free column groups added to today's model
VARIANTS = {
    "side": [],
    "side_pitch_group": ["group", "group_x_side"],
    "everything": ["group", "group_x_side", "movement", "handedness", "location"],
}

VARIANT_LABELS = {
    "side": "today's model (side of zone + distance + count)",
    "side_pitch_group": "+ pitch group x side of zone",
    "everything": "+ pitch group, movement, handedness, edge location",
}

SCALED_COLUMNS = ["pfx_z", "vaa", "release_speed", "toward"]


def free_columns(variant):
    """The free columns a variant adds to today's 47, in order, no repeats."""

    columns = []

    for group in VARIANTS[variant]:
        for column in COLUMN_GROUPS[group]:
            if column not in columns:
                columns.append(column)

    return columns


def known_pitch_group(pitch_group):
    """fastball / breaking / offspeed, anything else (or missing) other."""

    pitch_group = pd.Series(pitch_group)

    return pitch_group.where(pitch_group.isin(cm.PITCH_GROUPS), "other")


def edge_position(frame, height_column="plate_z_normalized",
                  across_column="plate_x_batter"):
    """
    Where along the edge a pitch crossed, both from -1 to 1:

      edge_height  -1 at the bottom of the zone, +1 at the top
      edge_across  -1 at the inside edge, +1 at the outside edge

    height_column is the pitch's height as a share of the zone (0 bottom,
    1 top) and across_column its position across the plate toward the
    outside edge, in feet with the edge at chase_model's 0.83. A pitch
    table measured against a different box names its own columns here,
    so the edge position follows the box the distance was measured from.
    """

    height = (2 * frame[height_column].astype(float) - 1).clip(-1, 1)
    across = (frame[across_column].astype(float) / cm.HALF_PLATE_PLUS_BALL).clip(-1, 1)

    return height, across


def toward_plate(frame):
    """Horizontal movement back toward the plate, in feet."""

    return -np.sign(frame["plate_x"].astype(float)) * frame["pfx_x"].astype(float)


def season_statistics(frame):
    """
    Mean and SD of the continuous columns over a season's out-of-zone
    pitches, so each is in season standard deviations and the ridge
    penalty means the same thing for all of them.
    """

    statistics = {}

    for column in SCALED_COLUMNS:
        values = toward_plate(frame) if column == "toward" else frame[column].astype(float)
        statistics[column] = (float(values.mean()), float(values.std()))

    return statistics


def variant_features(frame, season_stats=None, groups=("group", "group_x_side")):
    """
    chase_model.called_strike_features(frame) plus the free columns of the
    named groups. distance_outside_zone and zone_side are taken from the
    frame as they are, never rebuilt from the recorded zone.

    frame needs distance_outside_zone, zone_side, balls, strikes and
    pitch_group; for "movement" also pfx_x, pfx_z, release_speed, vaa and
    plate_x; for "handedness" stand, p_throws and plate_x_batter; for
    "location" edge_height and edge_across (edge_position) and
    plate_x_batter. season_stats is season_statistics() of the season's
    out-of-zone pitches; missing continuous values sit at the mean.
    """

    features = cm.called_strike_features(frame)
    side = frame["zone_side"].to_numpy()
    new = {}

    if "group" in groups or "group_x_side" in groups:

        group = known_pitch_group(frame["pitch_group"]).to_numpy()

        if "group" in groups:
            for name in ("breaking", "offspeed", "other"):
                new[f"group_{name}"] = (group == name).astype(float)

        if "group_x_side" in groups:
            for name in ("breaking", "offspeed"):
                for zone_side in cm.ZONE_SIDES[1:]:
                    new[f"group_{name}_{zone_side}"] = (
                        (group == name) & (side == zone_side)
                    ).astype(float)

    wants_inside = "handedness" in groups or "location" in groups

    if wants_inside:
        inside = (frame["plate_x_batter"].to_numpy(dtype=float) < 0).astype(float)
        new["inside_side"] = inside * (side == "side")
        new["inside_corner"] = inside * (side == "corner")

    if "movement" in groups:

        if season_stats is None:
            season_stats = season_statistics(frame)

        def scaled(values, column):
            mean, spread = season_stats[column]
            return ((values.astype(float) - mean) / spread).fillna(0.0).to_numpy()

        for column in ("pfx_z", "vaa", "release_speed"):
            new[column] = scaled(frame[column], column)
            for zone_side in ("above", "below"):
                new[f"{column}_{zone_side}"] = new[column] * (side == zone_side)

        new["toward_side"] = scaled(toward_plate(frame), "toward") * (side == "side")

    if "handedness" in groups:

        stand_left = (frame["stand"].to_numpy() == "L").astype(float)
        new["stand_L"] = stand_left
        new["p_L"] = (frame["p_throws"].to_numpy() == "L").astype(float)
        new["same_hand"] = (
            frame["stand"].to_numpy() == frame["p_throws"].to_numpy()
        ).astype(float)
        new["inside_side_L"] = new["inside_side"] * stand_left
        new["outside_side_L"] = (1 - inside) * (side == "side") * stand_left

    if "location" in groups:

        height = frame["edge_height"].fillna(0.0).to_numpy(dtype=float)
        across = frame["edge_across"].fillna(0.0).to_numpy(dtype=float)

        new["height_side"] = np.where(side == "side", height, 0.0)
        new["height_squared_side"] = new["height_side"] ** 2

        for zone_side in ("above", "below"):
            new[f"across_{zone_side}"] = np.where(side == zone_side, across, 0.0)
            new[f"across_squared_{zone_side}"] = new[f"across_{zone_side}"] ** 2

        new["high_corner"] = (height > 0).astype(float) * (side == "corner")

    wanted = [column for group in groups for column in COLUMN_GROUPS[group]]
    wanted = list(dict.fromkeys(wanted))

    return pd.concat(
        [features, pd.DataFrame({column: new[column] for column in wanted}, index=frame.index)],
        axis=1
    )


# --------------------------------------------------
# THE SOLVER
# --------------------------------------------------

def projected_newton(design, outcomes, is_curve, penalty, max_iter=400, tol=1e-7):
    """
    Minimise the penalised logistic loss of MonotoneCalledStrikeModel.fit
    (ridge on everything but the intercept, the curve weights held at or
    above zero) by Bertsekas's projected Newton: a Newton step on the free
    coordinates, a scaled gradient step on the curve weights sitting at
    (or within epsilon of) their bound with the gradient pushing them
    out, and an Armijo search along the projection arc. The epsilon-active
    set is what keeps it from stalling; with only the weights exactly at
    zero counted as active the line search can shrink forever.

    Returns (coefficients, iterations, largest projected gradient).
    """

    is_curve = np.asarray(is_curve, dtype=bool)
    outcomes = np.asarray(outcomes, dtype=float)
    width = design.shape[1]
    design_transposed = design.T.tocsr()

    theta = np.zeros(width)
    theta[0] = log_odds(np.clip(outcomes.mean(), 1e-6, 1 - 1e-6))

    ridge = np.full(width, float(penalty))
    ridge[0] = 0.0

    def value(coefficients):
        linear = design @ coefficients
        loss = np.sum(np.logaddexp(0, linear) - outcomes * linear)
        return loss + 0.5 * np.sum(ridge * coefficients * coefficients), linear

    def project(coefficients):
        coefficients = coefficients.copy()
        coefficients[is_curve] = np.maximum(coefficients[is_curve], 0.0)
        return coefficients

    loss, linear = value(theta)
    largest = np.inf
    iteration = 0

    for iteration in range(max_iter):

        chance = expit(linear)
        gradient = design_transposed @ (chance - outcomes) + ridge * theta

        held = is_curve & (theta <= 0) & (gradient > 0)
        largest = float(np.max(np.abs(np.where(held, 0.0, gradient))))

        if largest < tol:
            break

        epsilon = min(1e-3, float(np.linalg.norm(theta - project(theta - gradient))))
        active = is_curve & (theta <= epsilon) & (gradient > 0)
        free = ~active

        weights = chance * (1 - chance)
        hessian = (
            (design_transposed.multiply(weights) @ design).toarray()
            + np.diag(ridge)
            + 1e-9 * np.eye(width)
        )

        step = np.zeros(width)
        step[free] = np.linalg.solve(hessian[np.ix_(free, free)], -gradient[free])
        step[active] = -gradient[active] / np.diag(hessian)[active]

        size = 1.0

        while True:

            candidate = project(theta + size * step)
            candidate_loss, candidate_linear = value(candidate)

            needed = 1e-4 * (
                size * np.sum(-gradient[free] * step[free])
                + np.sum(gradient[active] * (theta[active] - candidate[active]))
            )

            if loss - candidate_loss >= needed or size < 1e-12:
                break

            size *= 0.5

        if size < 1e-12:
            break

        theta, loss, linear = candidate, candidate_loss, candidate_linear

    return theta, iteration, largest


# --------------------------------------------------
# THE MODEL
# --------------------------------------------------

class VariantCalledStrikeModel(cm.MonotoneCalledStrikeModel):
    """
    chase_model.MonotoneCalledStrikeModel with free columns added to its
    design, fit by projected_newton. Takes variant_features' columns; with
    no free columns it is today's model solved to a tighter optimum.
    """

    def __init__(self, free_columns=(), knots=None, penalty=cm.CALLED_STRIKE_PENALTY):
        super().__init__(knots=knots, penalty=penalty)
        self.free_columns = list(free_columns)

    def _design(self, X):
        """The parent's columns, built by the parent, then the free ones."""

        design, names, is_curve = super()._design(X)

        if not self.free_columns:
            return design, names, is_curve

        extra = csr_matrix(X[self.free_columns].to_numpy(dtype=float))

        return (
            hstack([design, extra], format="csr"),
            names + list(self.free_columns),
            is_curve + [False] * len(self.free_columns),
        )

    def fit(self, X, y):

        design, names, is_curve = self._design(X)

        coefficients, iterations, largest = projected_newton(
            design, np.asarray(y, dtype=float), is_curve, self.penalty
        )

        self.coef_ = coefficients
        self.feature_names_ = names
        self.is_curve_ = list(is_curve)
        self.n_iter_ = int(iterations)
        self.projected_gradient_ = float(largest)
        self.converged_ = bool(largest < 1e-5)

        return self


def new_variant_model(variant, knots=None, penalty=cm.CALLED_STRIKE_PENALTY):
    """The model for one of VARIANTS."""

    return VariantCalledStrikeModel(free_columns(variant), knots=knots, penalty=penalty)


def variant_curve_never_rises(model, zone_side, pitch_group="fastball",
                              distances=None, balls=0, strikes=0):
    """
    True if a fitted variant's called-strike chance never rises with
    distance on one side of the zone for one pitch group (grid 0 to 10 ft,
    every other free column at zero, which is the season mean for the
    continuous ones).
    """

    if distances is None:
        distances = np.linspace(0, 10, 4001)

    grid = pd.DataFrame({
        "distance_outside_zone": np.asarray(distances, dtype=float),
        "zone_side": zone_side,
        "balls": balls,
        "strikes": strikes,
        "pitch_group": pitch_group,
    })

    features = variant_features(grid, groups=("group", "group_x_side"))

    for column in model.free_columns:
        if column not in features.columns:
            features[column] = 0.0

    curve = model.predict_proba(features)[:, 1]

    return not (np.diff(curve) > 1e-12).any()


# --------------------------------------------------
# OUT OF FOLD, AND THE BOOSTED MODELS
# --------------------------------------------------

def out_of_fold(fit_and_predict, rows, outcomes, groups, splits, seed):
    """
    Predictions for every row from a model that never saw the row's game:
    step 04's folds (GroupKFold by game, shuffled with its seed).
    fit_and_predict(train_rows, test_rows) returns the test rows' chances.
    """

    predictions = np.full(rows, np.nan)
    folds = GroupKFold(n_splits=splits, shuffle=True, random_state=seed)

    for train_rows, test_rows in folds.split(np.zeros(rows), outcomes, groups=groups):

        if set(np.asarray(groups)[train_rows]) & set(np.asarray(groups)[test_rows]):
            raise RuntimeError("A game landed in a training fold and its test fold.")

        predictions[test_rows] = fit_and_predict(train_rows, test_rows)

    return predictions


BOOSTED_TODAY_INPUTS = ["distance", "side", "balls", "strikes"]

BOOSTED_ALL_INPUTS = BOOSTED_TODAY_INPUTS + [
    "group", "pfx_x_arm", "pfx_z", "vaa", "haa", "release_speed",
    "stand_L", "p_L", "edge_height", "edge_across",
]


def boosted_inputs(frame):
    """
    The boosted models' columns: today's four inputs, then every pitch
    feature as it is recorded (no scaling; the trees take missing values).
    """

    return pd.DataFrame({
        "distance": frame["distance_outside_zone"].to_numpy(dtype=float),
        "side": pd.Categorical(frame["zone_side"], cm.ZONE_SIDES).codes.astype(float),
        "balls": frame["balls"].to_numpy(dtype=float),
        "strikes": frame["strikes"].to_numpy(dtype=float),
        "group": pd.Categorical(
            known_pitch_group(frame["pitch_group"]), cm.PITCH_GROUPS + ["other"]
        ).codes.astype(float),
        "pfx_x_arm": frame["pfx_x_arm"].to_numpy(dtype=float),
        "pfx_z": frame["pfx_z"].to_numpy(dtype=float),
        "vaa": frame["vaa"].to_numpy(dtype=float),
        "haa": frame["haa"].to_numpy(dtype=float),
        "release_speed": frame["release_speed"].to_numpy(dtype=float),
        "stand_L": (frame["stand"].to_numpy() == "L").astype(float),
        "p_L": (frame["p_throws"].to_numpy() == "L").astype(float),
        "edge_height": frame["edge_height"].to_numpy(dtype=float),
        "edge_across": frame["edge_across"].to_numpy(dtype=float),
    }, index=frame.index)


def columns_with_values(frame, columns):
    """
    The named columns that have at least one value in the frame, in the
    order given. The boosted trees take missing values, but not a column
    that is missing on every row (the approach angles when the raw
    trajectory files are not there).
    """

    return [column for column in columns if frame[column].notna().any()]


def boosted_model(columns, monotone_in_distance):
    """
    Boosted trees on the named columns. For the called-strike ceiling the
    chance cannot rise with distance; the swing-propensity model is free.
    No hitter, pitcher, catcher or umpire is ever a column.
    """

    return HistGradientBoostingClassifier(
        max_iter=300,
        learning_rate=0.06,
        max_leaf_nodes=31,
        min_samples_leaf=200,
        l2_regularization=1.0,
        monotonic_cst=[
            -1 if (column == "distance" and monotone_in_distance) else 0
            for column in columns
        ],
        categorical_features=[column in ("side", "group") for column in columns],
        early_stopping=False,
        random_state=0,
    )


# --------------------------------------------------
# SCORES AND CALIBRATION
# --------------------------------------------------

def scores(outcomes, chance):
    """Log loss, Brier score, and the actual and predicted rates."""

    outcomes = np.asarray(outcomes, dtype=float)
    chance = np.clip(np.asarray(chance, dtype=float), 1e-15, 1 - 1e-15)

    return {
        "n": int(len(outcomes)),
        "log_loss": float(-np.mean(outcomes * np.log(chance)
                                   + (1 - outcomes) * np.log(1 - chance))),
        "brier": float(np.mean((chance - outcomes) ** 2)),
        "actual": float(outcomes.mean()),
        "predicted": float(chance.mean()),
    }


def logistic_fit(outcomes, columns, offset=None, iterations=50):
    """Unpenalised logistic regression by Newton: coefficients and SEs."""

    outcomes = np.asarray(outcomes, dtype=float)
    columns = np.asarray(columns, dtype=float)
    offset = np.zeros(len(outcomes)) if offset is None else np.asarray(offset, dtype=float)
    beta = np.zeros(columns.shape[1])

    for _ in range(iterations):

        chance = expit(offset + columns @ beta)
        weights = chance * (1 - chance)
        hessian = columns.T @ (columns * weights[:, None])
        step = np.linalg.solve(hessian, columns.T @ (outcomes - chance))
        beta = beta + step

        if np.max(np.abs(step)) < 1e-10:
            break

    return beta, np.sqrt(np.diag(np.linalg.inv(hessian)))


def calibration_line(outcomes, chance):
    """Intercept and slope of the outcome on the model's log-odds."""

    odds = log_odds(np.clip(np.asarray(chance, dtype=float), 1e-9, 1 - 1e-9))
    beta, _ = logistic_fit(outcomes, np.column_stack([np.ones(len(odds)), odds]))

    return float(beta[0]), float(beta[1])


def gap_and_z(outcomes, chance):
    """
    Actual minus predicted called strikes per take, and that gap in
    standard errors (the binomial SE under the model's own chances).
    """

    outcomes = np.asarray(outcomes, dtype=float)
    chance = np.asarray(chance, dtype=float)
    spread = np.sqrt(np.sum(chance * (1 - chance)))

    return (
        float(outcomes.mean() - chance.mean()),
        float((outcomes.sum() - chance.sum()) / spread) if spread > 0 else np.nan,
    )


def cell_gaps(takes, by, rate_columns, minimum=1):
    """
    One row per cell of `by` with at least `minimum` takes: takes, and
    for each model's out-of-fold rate column the gap per 1,000 takes and
    its z.
    """

    rows = []

    for key, cell in takes.groupby(by, observed=True, dropna=True):

        if len(cell) < minimum:
            continue

        key = key if isinstance(key, tuple) else (key,)
        row = {"cell": " / ".join(str(part) for part in key), "takes": len(cell)}

        for name, column in rate_columns.items():
            gap, z = gap_and_z(cell["was_called_strike"], cell[column])
            row[f"{name}_gap"] = 1000 * gap
            row[f"{name}_z"] = z

        rows.append(row)

    return pd.DataFrame(rows)


def chase_weighted_residual(near, rate_column, bins=5,
                            propensity_column="swing_propensity"):
    """
    How far a called-strike model is off on takes that look like chases.

    near holds one season's pitches in the near buckets, takes and chases,
    with is_chase, was_called_strike, distance_bucket, a swing propensity
    for every pitch and the model's out-of-fold rate on the takes. The
    propensity is cut at the quantiles of the chases', so each bin holds
    the same number of chases. In every bin x bucket the take residual
    (called minus predicted) is taken with its binomial variance, and the
    cells are weighted by the chases in them.

    Returns {"borderline", "just off", "near"}: (residual, SE, takes), in
    strike chance; positive means the model is too low where chases live.
    Cells with chases and no takes are left out and the weights rescaled;
    the share of chases they hold comes back as "uncovered".
    """

    chases = near[near["is_chase"] == 1]
    takes = near[near["is_chase"] == 0]

    cuts = chases[propensity_column].quantile(np.arange(1, bins) / bins).to_numpy()

    chase_bin = np.digitize(chases[propensity_column], cuts)
    take_bin = np.digitize(takes[propensity_column], cuts)

    rate = takes[rate_column].to_numpy(dtype=float)
    called = takes["was_called_strike"].to_numpy(dtype=float)

    cells = pd.DataFrame({
        "bin": take_bin,
        "bucket": takes["distance_bucket"].to_numpy(),
        "called": called,
        "rate": rate,
        "variance": rate * (1 - rate),
    }).groupby(["bin", "bucket"]).agg(
        takes=("called", "size"),
        called=("called", "mean"),
        rate=("rate", "mean"),
        variance=("variance", "sum"),
    )

    cells["gap"] = cells["called"] - cells["rate"]
    cells["gap_variance"] = cells["variance"] / cells["takes"] ** 2

    weights = (
        pd.DataFrame({"bin": chase_bin, "bucket": chases["distance_bucket"].to_numpy()})
        .groupby(["bin", "bucket"]).size().rename("chases")
    )

    table = pd.concat([cells, weights], axis=1)
    table["chases"] = table["chases"].fillna(0.0)

    out = {}

    for label in NEAR_BUCKETS + ["near"]:

        part = table if label == "near" else table[
            table.index.get_level_values("bucket") == label
        ]
        covered = part[part["takes"].notna()]

        if covered.empty or covered["chases"].sum() == 0:
            out[label] = (np.nan, np.nan, 0)
            continue

        share = covered["chases"] / covered["chases"].sum()

        out[label] = (
            float((share * covered["gap"]).sum()),
            float(np.sqrt((share ** 2 * covered["gap_variance"]).sum())),
            int(covered["takes"].sum()),
        )

    total_chases = table["chases"].sum()
    out["uncovered"] = float(
        table.loc[table["takes"].isna(), "chases"].sum() / total_chases
    ) if total_chases else np.nan

    return out


def recalibration_slope(takes, rate_column, propensity_column="swing_propensity"):
    """
    The logit-linear version of the same question, kept beside the binned
    one: called = model's log-odds + a + b x log-odds of swing propensity,
    on near-zone takes. b > 0 says takes that look like swings are called
    strikes more than the model says. It is fit mostly on takes in the
    lowest propensity bin and extrapolated to the chases, so its sign can
    disagree with the binned residual; the binned number is the one to
    read. Returns (a, b, SE of b).
    """

    offset = log_odds(np.clip(takes[rate_column].to_numpy(dtype=float), 1e-9, 1 - 1e-9))
    propensity = log_odds(
        np.clip(takes[propensity_column].to_numpy(dtype=float), 1e-6, 1 - 1e-6)
    )

    beta, errors = logistic_fit(
        takes["was_called_strike"].to_numpy(dtype=float),
        np.column_stack([np.ones(len(propensity)), propensity]),
        offset=offset,
    )

    return float(beta[0]), float(beta[1]), float(errors[1])


# --------------------------------------------------
# PRICING A VARIANT WITH THE PIPELINE'S OWN CODE
# --------------------------------------------------

class SuppliedRate:
    """
    Stands in for the called-strike model inside college_method.price()
    when the chance is supplied. price() fits its own model (30 s a season
    by L-BFGS) and then replaces every chance with the supplied one, so
    the fit would be thrown away; this fits nothing and scores nothing.
    price_with_rate checks afterwards that no pitch was left without a
    supplied chance.
    """

    def fit(self, X, y):
        return self

    def predict_proba(self, X):
        return np.full((len(X), 2), np.nan)


@contextlib.contextmanager
def no_called_strike_fit():
    """college_method's model factory pointed at SuppliedRate for a while."""

    original = method.new_called_strike_model
    method.new_called_strike_model = lambda *args, **kwargs: SuppliedRate()

    try:
        yield
    finally:
        method.new_called_strike_model = original


def price_with_rate(pitches, run_values, rate, settings=None, expected_contact=True):
    """
    college_method.price() with the called-strike chance of every
    out-of-zone pitch supplied (a Series on the pitch key): value if
    taken, chase cost, the league baseline in the same cell and runs
    saved come from the code the round trip holds to step 04. Returns the
    priced pitches.
    """

    settings = method.MLB_SETTINGS if settings is None else settings

    with no_called_strike_fit():
        priced, _ = method.price(
            pitches, run_values, settings,
            expected_contact=expected_contact,
            swap={"called_strike_rate": rate},
        )

    supplied = priced.set_index(KEYS).index.map(rate)
    supplied = np.asarray(supplied, dtype=float)

    if np.isnan(supplied).any():
        raise RuntimeError(
            f"{int(np.isnan(supplied).sum())} priced pitches have no supplied "
            "called-strike chance."
        )

    if np.abs(priced["called_strike_rate"].to_numpy(dtype=float) - supplied).max() > 0:
        raise RuntimeError("price() did not use the supplied called-strike chance.")

    return priced


def with_pitch_group_baseline(priced, minimum):
    """
    The same priced pitches against step 04's pitch-group baseline: the
    league's average cost in the same season, count, distance bucket and
    pitch group, for cells of known pitch groups with at least `minimum`
    pitches, the main baseline elsewhere. Needs pitch_group.
    """

    cell = ["game_year", "balls", "strikes", "distance_bucket", "pitch_group"]

    by_cell = (
        priced[priced["pitch_group"].isin(cm.PITCH_GROUPS)]
        .groupby(cell)
        .agg(expected_cost_pitch_group=("chase_cost", "mean"),
             pitch_cell_pitches=("is_chase", "size"))
        .reset_index()
    )
    by_cell = by_cell[by_cell["pitch_cell_pitches"] >= minimum]

    out = priced.drop(columns="expected_cost_pitch_group", errors="ignore").merge(
        by_cell[cell + ["expected_cost_pitch_group"]], on=cell, how="left"
    )

    out["expected_cost_per_pitch"] = (
        out["expected_cost_pitch_group"].fillna(out["expected_cost_per_pitch"])
    )
    out["runs_saved"] = out["expected_cost_per_pitch"] - out["chase_cost"]

    return out.drop(columns="expected_cost_pitch_group")


# --------------------------------------------------
# THE RULE
# --------------------------------------------------

RULE_LOG_LOSS_GAIN = 0.01          # adopt: mean out-of-fold gain, as a share
RULE_RESIDUAL_ZERO_SE = 3.0        # adopt: residual within this many SE of zero
RULE_HARM_SE = 2.0                 # harm: a fall in r beyond this many SE ...
RULE_HARM_R = 0.005                # ... and beyond this much


def verdict(seasons, hitter_level):
    """
    The rule in this file's docstring, applied to one variant.

    seasons       one dict per season: game_year, log_loss, log_loss_today,
                  residual, residual_se, residual_today (the chase-weighted
                  take residual over both near buckets), outside_cells,
                  outside_cells_today (cells beyond 3 SE on margins the
                  variant was not fit to)
    hitter_level  one dict per yardstick and baseline cell: yardstick,
                  baseline, difference (variant minus today's), se

    Returns (verdict, reasons): "drop", "adopt" or "keep beside", and the
    sentences that decided it.
    """

    reasons = []

    worse_fit = [
        s["game_year"] for s in seasons if not s["log_loss"] < s["log_loss_today"]
    ]
    worse_residual = [
        s["game_year"] for s in seasons
        if abs(s["residual"]) - abs(s["residual_today"]) > s["residual_se"]
    ]

    if worse_fit:
        reasons.append(
            "out-of-fold log loss on takes is not lower than today's in "
            + ", ".join(str(year) for year in worse_fit)
        )

    if worse_residual:
        reasons.append(
            "on takes that look like chases it is farther off than today's "
            "model by more than its standard error in "
            + ", ".join(str(year) for year in worse_residual)
        )

    if reasons:
        return "drop", reasons

    gains = [1 - s["log_loss"] / s["log_loss_today"] for s in seasons]
    mean_gain = float(np.mean(gains))

    short = []

    if mean_gain < RULE_LOG_LOSS_GAIN:
        short.append(
            f"out-of-fold log loss is {100 * mean_gain:.2f}% lower on average, "
            f"under the {100 * RULE_LOG_LOSS_GAIN:.0f}% bar"
        )

    not_nearer = [
        s["game_year"] for s in seasons
        if not abs(s["residual"]) < abs(s["residual_today"])
    ]
    off_zero = [
        s["game_year"] for s in seasons
        if abs(s["residual"]) > RULE_RESIDUAL_ZERO_SE * s["residual_se"]
    ]

    if not_nearer:
        short.append(
            "on takes that look like chases it is not nearer zero than "
            "today's model in " + ", ".join(str(year) for year in not_nearer)
        )

    if off_zero:
        short.append(
            f"on takes that look like chases it is beyond "
            f"{RULE_RESIDUAL_ZERO_SE:.0f} SE of zero in "
            + ", ".join(str(year) for year in off_zero)
        )

    more_cells = [
        s["game_year"] for s in seasons
        if s["outside_cells"] > s["outside_cells_today"]
    ]
    total = sum(s["outside_cells"] for s in seasons)
    total_today = sum(s["outside_cells_today"] for s in seasons)

    if more_cells or not total < total_today:
        short.append(
            f"on margins it was not fit to it has {total} cells beyond 3 SE "
            f"against today's {total_today}"
            + (", and more than today's in "
               + ", ".join(str(year) for year in more_cells) if more_cells else "")
        )

    if not hitter_level:
        # A run with no season pair cannot apply the do-no-harm guard, and
        # a variant is not adopted on a rule it was not held to.
        short.append(
            "there is no season pair, so the hitter-level guard could not be applied"
        )

    harmed = {}

    for row in hitter_level:
        fell = (
            row["difference"] < -RULE_HARM_R
            and row["difference"] < -RULE_HARM_SE * row["se"]
        )
        harmed.setdefault(row["yardstick"], []).append(fell)

    for yardstick, fell in harmed.items():
        if all(fell):
            short.append(
                f"{yardstick} falls by more than {RULE_HARM_SE:.0f} SE and "
                f"{RULE_HARM_R} under both baseline cells"
            )

    if short:
        return "keep beside", short

    return "adopt", [
        f"out-of-fold log loss {100 * mean_gain:.2f}% lower on average and "
        "lower in every season; nearer zero than today's on takes that look "
        "like chases in every season; fewer cells beyond 3 SE on margins it "
        "was not fit to; no harm at hitter level"
    ]


# --------------------------------------------------
# THE STAMP
# --------------------------------------------------

def hash_of(paths):
    """
    First 16 hex digits of the SHA-256 of the files' bytes, in order, with
    Windows line endings read as Unix ones so the same script hashes the
    same on both machines.
    """

    digest = hashlib.sha256()

    for path in paths:
        with open(path, "rb") as handle:
            digest.update(handle.read().replace(b"\r\n", b"\n"))

    return digest.hexdigest()[:16]
