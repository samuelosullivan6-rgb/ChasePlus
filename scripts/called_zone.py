"""
The called box: a strike zone read off the calls, built beside the
recorded one.

Every chase in this project is a swing at a pitch Statcast flags out of
the zone (zone 11-14), and every distance is measured from the recorded
box: 0.83 ft either side of the middle of the plate, the hitter's own
sz_top and sz_bot above and below. That box is a record, not what was
called. Umpires give an inch or so off the outside edge, the top they call
does not follow the recorded top hitter for hitter, and in 2026 Statcast
began recording the ABS box set from the hitter's height, 2.86 inches
shorter than the stance zones before it.

This module fits, for one season at a time, the rectangle that agrees
with the most calls on that season's takes, and labels every pitch
against it. 25_compare_zone_definitions.py runs it for every season and
writes what it finds to results/xchase/zone_definition/. Nothing else in
the project reads it: the recorded zone stays the definition of a chase.

THE BOX

  Six edges a season, each allowed to sit somewhere other than the
  recorded one:

    top       sz_top + top_offset + top_slope * (zone height - the season's mean)
    bottom    sz_bot - bottom_offset - bottom_slope * (zone height - the season's mean)
    away      plate_x_batter at most away_edge, one for each batter hand
    inside    -plate_x_batter at most inside_edge, one for each batter hand

  Statcast's own flag is the same rectangle with top_offset and
  bottom_offset one ball radius (0.121 ft), no slopes and all four side
  edges at 0.83 ft, so that is where every edge starts and what "the
  recorded edge" means below. The flag differs from that rule on about
  0.13% of pitches, all within 0.04 ft of an edge (why is not known
  here: plate_x and plate_z are at full precision in the files). So the
  called box is Statcast's flag with the pitches between a recorded edge
  and a called edge switched: a pitch no edge moved across keeps the
  flag it has, and a box with every edge on the recorded one is the flag
  exactly.

HOW AN EDGE IS PLACED

  On every take the edge applies to (for the top and bottom, the takes
  between the two side edges; for a side, the takes between the top and
  bottom), not on a middle band: the edge goes where the most calls agree
  with it, a called strike inside and a ball outside. Where the called-
  strike rate falls smoothly across an edge, that is the place where a
  take along the edge is a called strike half the time. Where it drops
  in a step (the recorded bottom before 2026: about 69% of the takes
  just inside the flag's edge are called strikes and about 22% of those
  just outside, step 25's table), the edge sits on the step and the rate
  on it is whatever the step leaves. The edges are placed one at a time,
  round and round until none moves.

  An edge leaves the recorded one only if the calls say so clearly: of
  the takes the move changes, those it gets right must outnumber those it
  gets wrong by CALLED_ZONE_MINIMUM_GAIN_SE standard errors. Otherwise it
  stays where Statcast has it.

WHETHER THE BOX DESCRIBES THE CALLS (check_called_box)

  A box fitted to the calls will always agree with the calls it was
  fitted to. The test is on games it did not see: the box is fitted on
  the odd-numbered games and scored on the even ones, then the other way
  round, and on those held-out takes

    - it must agree with at least as many calls as Statcast's flag does;
    - the takes it moves into the zone must be called strikes at least
      half the time, and the takes it moves out at most half the time, on
      every side of the zone (a side with fewer than
      CALLED_ZONE_MINIMUM_FLIPPED_TAKES such takes is not tested).

  An edge that sits exactly where takes are strikes half the time puts
  the takes just inside it at a shade over 50% and, on a few hundred
  held-out takes, at 47% or 53% by luck. So a test fails only when the
  held-out takes show it: the whole 95% interval on the wrong side
  (under zero calls gained; under or over 50%). On the wrong side with an
  interval that reaches the line is "within noise", reported and not a
  failure.

  That is a softer reading than "at least half" taken as a point test.
  on_the_wrong_side() lists the sides a point test would fail, and
  edges_back_on_flag() gives the box that reading asks for: the edges
  of such a side put back on Statcast's flag for that season.
  25_compare_zone_definitions.py reports both readings.

  fit_called_box raises CalledBoxFailsItsDefinition when a season fails
  (check=True, the default), so nothing can be priced against a box that
  does not pass its own definition.

Text files are not read or written here. tests/test_called_zone.py
exercises everything on a synthetic season.
"""

import numpy as np
import pandas as pd

from chase_model import BALL_RADIUS, HALF_PLATE_PLUS_BALL


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

# A take that was called: the umpire (or, from 2026, a challenge) said
# ball or strike. Hit-by-pitches and pitchouts are not calls on the zone.
CALLED_ZONE_TAKE_DESCRIPTIONS = ["called_strike", "ball", "blocked_ball"]

# The top and bottom edges may move with the recorded zone height. Before
# 2026 sz_top is set by an operator pitch by pitch; from 2026 it is a
# fixed share of the hitter's height. Either way the called top does not
# follow it one for one.
CALLED_ZONE_HEIGHT_SLOPE = True

# How far from the recorded edge an edge is looked for (feet), and how
# finely. An edge that lands on the end of the window raises.
CALLED_ZONE_SEARCH_WINDOW = 0.5
CALLED_ZONE_SEARCH_STEP = 0.001

# The height slopes tried: -1.25 to 1.25 in steps of 0.05.
CALLED_ZONE_SLOPE_LIMIT = 1.25
CALLED_ZONE_SLOPE_STEP = 0.05

# An edge leaves the recorded one only if, among the takes that changes,
# the calls it gets right outnumber the calls it gets wrong by this many
# standard errors (the square root of the number of takes changed).
CALLED_ZONE_MINIMUM_GAIN_SE = 2.0

# Fewer takes than this on a season's edge and the fit refuses.
CALLED_ZONE_MINIMUM_TAKES_PER_EDGE = 500

# The edges are placed one at a time until a full round moves none.
CALLED_ZONE_MAXIMUM_ROUNDS = 30

# The held-out test of a side needs at least this many flipped takes.
CALLED_ZONE_MINIMUM_FLIPPED_TAKES = 100

BATTER_HANDS = ["R", "L"]
EDGES = [
    "top", "bottom",
    "away_edge_R", "inside_edge_R", "away_edge_L", "inside_edge_L",
]
BOX_COLUMNS = [
    "top_offset", "top_slope", "bottom_offset", "bottom_slope",
    "mean_zone_height",
    "away_edge_R", "inside_edge_R", "away_edge_L", "inside_edge_L",
]
FLIP_SIDES = ["above", "below", "inside", "away", "corner"]


class CalledBoxFailsItsDefinition(ValueError):
    """The fitted box does not describe the calls on games it did not see."""


# --------------------------------------------------
# THE RECORDED BOX, AS A BOX
# --------------------------------------------------

def recorded_box(seasons, mean_zone_height=None):
    """
    Statcast's flag written as a box, one row per season: a ball radius
    above and below the recorded zone, 0.83 ft to each side, no slopes.
    """

    seasons = [int(season) for season in seasons]

    box = pd.DataFrame({
        "game_year": seasons,
        "top_offset": BALL_RADIUS,
        "top_slope": 0.0,
        "bottom_offset": BALL_RADIUS,
        "bottom_slope": 0.0,
        "mean_zone_height": np.nan,
        "away_edge_R": HALF_PLATE_PLUS_BALL,
        "inside_edge_R": HALF_PLATE_PLUS_BALL,
        "away_edge_L": HALF_PLATE_PLUS_BALL,
        "inside_edge_L": HALF_PLATE_PLUS_BALL,
    })

    if mean_zone_height is not None:
        box["mean_zone_height"] = [
            float(mean_zone_height[season]) for season in seasons
        ]

    return box


def called_takes(pitches):
    """The analyzable pitches the hitter took and that were called."""

    return (
        (pitches["is_analyzable"] == 1)
        & (pitches["is_swing"] == 0)
        & pitches["description"].isin(CALLED_ZONE_TAKE_DESCRIPTIONS)
    )


# --------------------------------------------------
# FITTING ONE SEASON
# --------------------------------------------------

def _gain_by_threshold(values, signs, thresholds):
    """
    For "in the zone when value <= threshold": the called strikes minus
    the balls among the takes at or under each threshold. The threshold
    with the largest gain agrees with the most calls.
    """

    order = np.argsort(values, kind="stable")
    cumulative = np.concatenate([[0.0], np.cumsum(signs[order])])

    return cumulative[np.searchsorted(values[order], thresholds, side="right")]


class _SeasonTakes:
    """One season's takes as arrays, and the box being fitted to them."""

    def __init__(self, takes, height_slope):

        self.x = takes["plate_x_batter"].to_numpy(dtype=float)
        self.z = takes["plate_z"].to_numpy(dtype=float)
        self.top = takes["sz_top"].to_numpy(dtype=float)
        self.bottom = takes["sz_bot"].to_numpy(dtype=float)
        self.hand = takes["stand"].to_numpy()
        self.sign = np.where(
            takes["description"].to_numpy() == "called_strike", 1.0, -1.0
        )

        # A take whose flag is not the rule's keeps its flag wherever the
        # edges go (see apply_called_box), so it cannot help place one.
        self.sign[
            (takes["is_outside_zone"].to_numpy() == 1) != recorded_rule_out(takes)
        ] = 0.0

        self.mean_height = float(np.mean(self.top - self.bottom))
        self.height = (self.top - self.bottom) - self.mean_height
        self.middle = (self.top + self.bottom) / 2

        steps = int(round(CALLED_ZONE_SEARCH_WINDOW / CALLED_ZONE_SEARCH_STEP))
        self.offsets = np.arange(-steps, steps + 1) * CALLED_ZONE_SEARCH_STEP

        if height_slope:
            steps = int(round(CALLED_ZONE_SLOPE_LIMIT / CALLED_ZONE_SLOPE_STEP))
            self.slopes = np.arange(-steps, steps + 1) * CALLED_ZONE_SLOPE_STEP
        else:
            self.slopes = np.array([0.0])

        self.box = {
            "top_offset": BALL_RADIUS, "top_slope": 0.0,
            "bottom_offset": BALL_RADIUS, "bottom_slope": 0.0,
            "away_edge_R": HALF_PLATE_PLUS_BALL,
            "inside_edge_R": HALF_PLATE_PLUS_BALL,
            "away_edge_L": HALF_PLATE_PLUS_BALL,
            "inside_edge_L": HALF_PLATE_PLUS_BALL,
        }
        self.detail = {}

    # ---- which takes are inside each pair of edges, as the box stands

    def inside_the_sides(self):

        away = np.where(
            self.hand == "R", self.box["away_edge_R"], self.box["away_edge_L"]
        )
        inside = np.where(
            self.hand == "R", self.box["inside_edge_R"], self.box["inside_edge_L"]
        )

        return (self.x <= away) & (-self.x <= inside)

    def under_the_top(self):

        return (
            (self.z - self.top) - self.box["top_slope"] * self.height
            <= self.box["top_offset"]
        )

    def over_the_bottom(self):

        return (
            (self.bottom - self.z) - self.box["bottom_slope"] * self.height
            <= self.box["bottom_offset"]
        )

    def in_the_box(self):

        return self.inside_the_sides() & self.under_the_top() & self.over_the_bottom()

    # ---- placing one edge

    def place(self, edge):
        """
        Put one edge where it agrees with the most calls, the other
        edges held where they are. Returns True if it moved.
        """

        if edge == "top":
            takes = self.inside_the_sides() & (self.z > self.middle)
            distance = (self.z - self.top)[takes]
            names = ("top_offset", "top_slope")
            recorded = BALL_RADIUS
        elif edge == "bottom":
            takes = self.inside_the_sides() & (self.z <= self.middle)
            distance = (self.bottom - self.z)[takes]
            names = ("bottom_offset", "bottom_slope")
            recorded = BALL_RADIUS
        else:
            side, _, hand = edge.partition("_edge_")
            takes = (
                (self.hand == hand)
                & self.under_the_top()
                & self.over_the_bottom()
                & ((self.x > 0) if side == "away" else (self.x < 0))
            )
            distance = (self.x if side == "away" else -self.x)[takes]
            names = (edge, None)
            recorded = HALF_PLATE_PLUS_BALL

        if takes.sum() < CALLED_ZONE_MINIMUM_TAKES_PER_EDGE:
            raise ValueError(
                f"Only {int(takes.sum())} takes to place the {edge} edge on "
                f"(needs {CALLED_ZONE_MINIMUM_TAKES_PER_EDGE})."
            )

        signs = self.sign[takes]
        thresholds = recorded + self.offsets
        slopes = self.slopes if names[1] else np.array([0.0])
        height = self.height[takes]

        gains = np.vstack([
            _gain_by_threshold(distance - slope * height, signs, thresholds)
            for slope in slopes
        ])

        # The most calls agreed with; among equals, the smallest move
        # from the recorded edge.
        move = (
            np.abs(slopes)[:, None] / CALLED_ZONE_SLOPE_STEP
            + np.abs(self.offsets)[None, :] / CALLED_ZONE_SEARCH_STEP
        )
        best = gains.max()
        candidates = np.argwhere(gains == best)
        slope_at, offset_at = candidates[
            np.argmin(move[candidates[:, 0], candidates[:, 1]])
        ]

        if offset_at in (0, len(thresholds) - 1):
            raise ValueError(
                f"The {edge} edge ran to the end of its search window "
                f"({CALLED_ZONE_SEARCH_WINDOW} ft from the recorded edge)."
            )
        if names[1] and len(slopes) > 1 and slope_at in (0, len(slopes) - 1):
            raise ValueError(
                f"The {edge} edge's height slope ran to the end of its range "
                f"({CALLED_ZONE_SLOPE_LIMIT})."
            )

        new_threshold = float(thresholds[offset_at])
        new_slope = float(slopes[slope_at])

        # Does the move beat the recorded edge clearly enough?
        in_recorded = distance <= recorded
        in_new = distance - new_slope * height <= new_threshold
        changed = int(((in_recorded != in_new) & (signs != 0)).sum())
        gain = float(best - signs[in_recorded].sum())

        clear = (
            changed > 0
            and gain >= CALLED_ZONE_MINIMUM_GAIN_SE * np.sqrt(changed)
        )

        if not clear:
            new_threshold, new_slope = recorded, 0.0

        self.detail[edge] = {
            "takes": int(takes.sum()),
            "takes_changed": changed if clear else 0,
            "calls_gained": gain if clear else 0.0,
            "moved": bool(clear),
        }

        before = (self.box[names[0]], self.box[names[1]] if names[1] else 0.0)
        self.box[names[0]] = new_threshold
        if names[1]:
            self.box[names[1]] = new_slope

        return before != (new_threshold, new_slope)

    def fit(self):

        for _ in range(CALLED_ZONE_MAXIMUM_ROUNDS):

            moved = [self.place(edge) for edge in EDGES]

            if not any(moved):
                return self

        raise ValueError(
            "The edges were still moving after "
            f"{CALLED_ZONE_MAXIMUM_ROUNDS} rounds."
        )


def _fit_without_check(pitches, height_slope):

    takes = pitches[called_takes(pitches)]
    rows = []

    for season, season_takes in takes.groupby("game_year"):

        fitted = _SeasonTakes(season_takes, height_slope).fit()

        row = {
            "game_year": int(season),
            **fitted.box,
            "mean_zone_height": fitted.mean_height,
            "takes": len(season_takes),
        }

        for edge in EDGES:
            name = edge.replace("_edge", "")
            for key, value in fitted.detail[edge].items():
                row[f"{key}_{name}"] = value

        rows.append(row)

    if not rows:
        raise ValueError("No called takes to fit a box on.")

    leading = ["game_year"] + BOX_COLUMNS
    box = pd.DataFrame(rows)
    box = box[leading + [c for c in box.columns if c not in leading]]

    # Agreement with the calls it was fitted to, beside the flag's.
    strike = takes["description"].to_numpy() == "called_strike"
    labels = apply_called_box(takes, box)
    in_sample = pd.DataFrame({
        "game_year": takes["game_year"].astype(int).to_numpy(),
        "agreement_in_sample": 100.0 * (
            (labels["is_outside_called_zone"].to_numpy() == 0) == strike
        ),
        "agreement_in_sample_recorded": 100.0 * (
            (takes["is_outside_zone"].to_numpy() == 0) == strike
        ),
    }).groupby("game_year").mean().reset_index()

    box = box.merge(in_sample, on="game_year", how="left")

    worse = box[box["agreement_in_sample"] < box["agreement_in_sample_recorded"]]
    if len(worse):
        raise ValueError(
            f"{worse['game_year'].tolist()}: the fitted box agrees with fewer of "
            "its own takes than Statcast's flag. Every edge starts on the recorded "
            "one and moves only to agree with more calls, so check the fit."
        )

    return box


def fit_called_box(pitches, height_slope=CALLED_ZONE_HEIGHT_SLOPE, check=True):
    """
    The called box, one row per season of `pitches` (step 02's columns:
    game_pk, game_year, stand, description, is_analyzable, is_swing,
    is_outside_zone, plate_x_batter, plate_z, sz_top, sz_bot).

    check=True also runs check_called_box on the same pitches and raises
    CalledBoxFailsItsDefinition if a season fails. check=False returns
    the box untested; 25_compare_zone_definitions.py uses it to report a
    failing box rather than stop.
    """

    box = _fit_without_check(pitches, height_slope)

    if check:
        seasons, sides = check_called_box(pitches, height_slope=height_slope)
        require_passing(seasons, sides)

    return box


# --------------------------------------------------
# LABELLING PITCHES AGAINST A BOX
# --------------------------------------------------

def recorded_rule_out(pitches):
    """
    Statcast's flag as a rule on the files' coordinates: out of the zone
    when more than 0.83 ft from the middle of the plate, or more than a
    ball radius above sz_top or below sz_bot. A boolean array.
    """

    x = pitches["plate_x_batter"].to_numpy(dtype=float)
    z = pitches["plate_z"].to_numpy(dtype=float)

    with np.errstate(invalid="ignore"):
        return (
            (np.abs(x) > HALF_PLATE_PLUS_BALL)
            | (z > pitches["sz_top"].to_numpy(dtype=float) + BALL_RADIUS)
            | (z < pitches["sz_bot"].to_numpy(dtype=float) - BALL_RADIUS)
        )


def apply_called_box(pitches, box):
    """
    Every pitch against the box of its season. Needs plate_x_batter,
    plate_z, sz_top, sz_bot, stand, game_year and Statcast's is_in_zone /
    is_outside_zone. Returns a frame on the pitches' index:

      called_top, called_bot              the edges for this pitch, feet
      called_edge_away, called_edge_inside
      distance_outside_called_zone        0 inside; as script 02's, from the called edges
      is_outside_called_zone, is_in_called_zone
      called_miss_direction               in the zone / above / below / away /
                                          inside / corner / on the edge / unknown
      called_zone_side                    chase_model's sides: side / above /
                                          below / corner, missing in the zone

    A pitch is switched only when the called box and the recorded rule
    put it on different sides; every other pitch keeps Statcast's flag.
    A pitch with no location is neither in nor out, as today. An
    out-of-zone pitch at distance 0 is one Statcast flags out while the
    files' coordinates put it on or just inside the edge: "on the edge",
    priced with the side curve, as chase_model.label_zone_side does. Above and
    below need no ball-radius rule: the called top and bottom are the
    edges the distance is measured from.
    """

    box = box.set_index("game_year")
    seasons = pitches["game_year"].astype(int)

    missing = sorted(set(seasons.unique()) - set(box.index))
    if missing:
        raise ValueError(f"No called box for {missing}.")

    def per_pitch(column):
        return seasons.map(box[column]).to_numpy(dtype=float)

    def by_hand(side):
        return np.where(
            pitches["stand"].to_numpy() == "R",
            per_pitch(f"{side}_edge_R"),
            per_pitch(f"{side}_edge_L"),
        )

    x = pitches["plate_x_batter"].to_numpy(dtype=float)
    z = pitches["plate_z"].to_numpy(dtype=float)
    top = pitches["sz_top"].to_numpy(dtype=float)
    bottom = pitches["sz_bot"].to_numpy(dtype=float)

    slope_top = per_pitch("top_slope")
    slope_bottom = per_pitch("bottom_slope")
    mean_height = np.where(
        (slope_top == 0) & (slope_bottom == 0), 0.0, per_pitch("mean_zone_height")
    )
    height = (top - bottom) - mean_height

    called_top = top + per_pitch("top_offset") + slope_top * height
    called_bot = bottom - per_pitch("bottom_offset") - slope_bottom * height
    away = by_hand("away")
    inside = by_hand("inside")

    located = ~(
        np.isnan(x) | np.isnan(z) | np.isnan(called_top) | np.isnan(called_bot)
    )

    with np.errstate(invalid="ignore"):
        away_miss = np.clip(x - away, 0, None)
        inside_miss = np.clip(-x - inside, 0, None)
        above_miss = np.clip(z - called_top, 0, None)
        below_miss = np.clip(called_bot - z, 0, None)

    sideways = away_miss + inside_miss
    vertical = above_miss + below_miss
    distance = np.where(located, np.hypot(sideways, vertical), np.nan)

    with np.errstate(invalid="ignore"):
        box_out = located & (distance > 0)

    same_side = located & (box_out == recorded_rule_out(pitches))
    is_out = np.where(
        same_side, pitches["is_outside_zone"].to_numpy() == 1, box_out
    )
    is_in = np.where(
        same_side, pitches["is_in_zone"].to_numpy() == 1, located & ~box_out
    )

    direction = np.select(
        [
            ~located,
            ~is_out,
            (sideways > 0) & (vertical > 0),
            away_miss > 0,
            inside_miss > 0,
            above_miss > 0,
            below_miss > 0,
        ],
        ["unknown", "in the zone", "corner", "away", "inside", "above", "below"],
        default="on the edge",
    )

    out = pd.DataFrame(
        {
            "called_top": called_top,
            "called_bot": called_bot,
            "called_edge_away": away,
            "called_edge_inside": inside,
            "distance_outside_called_zone": distance,
            "is_outside_called_zone": is_out.astype(int),
            "is_in_called_zone": is_in.astype(int),
            "called_miss_direction": direction,
        },
        index=pitches.index,
    )

    out["called_zone_side"] = out["called_miss_direction"].replace({
        "away": "side",
        "inside": "side",
        "on the edge": "side",
        "in the zone": np.nan,
        "unknown": np.nan,
    })

    return out


def recorded_miss_side(pitches):
    """
    Which side of Statcast's flag a pitch is off, by the flag's own rule
    (0.83 ft to the side, a ball radius above and below): above / below /
    away / inside / corner, or "in the zone".
    """

    x = pitches["plate_x_batter"].to_numpy(dtype=float)
    z = pitches["plate_z"].to_numpy(dtype=float)

    away = x > HALF_PLATE_PLUS_BALL
    inside = -x > HALF_PLATE_PLUS_BALL
    above = z > pitches["sz_top"].to_numpy(dtype=float) + BALL_RADIUS
    below = z < pitches["sz_bot"].to_numpy(dtype=float) - BALL_RADIUS

    return pd.Series(
        np.select(
            [
                (away | inside) & (above | below),
                away, inside, above, below,
            ],
            ["corner", "away", "inside", "above", "below"],
            default="in the zone",
        ),
        index=pitches.index,
    )


def as_headline_columns(pitches, called):
    """
    A copy of the pitches in which the columns the pricing reads carry
    the called box: is_in_zone, is_outside_zone, is_chase,
    distance_outside_zone, and the two side-of-zone columns
    college_method.price() takes from the caller when its settings say
    zone_definition "called". Statcast's values are kept as
    <name>_recorded. Locations and the recorded sz_top / sz_bot are not
    touched, and nothing here is meant to be saved: it is the frame one
    pricing run reads.
    """

    out = pitches.copy()

    for column in ["is_in_zone", "is_outside_zone", "is_chase", "distance_outside_zone"]:
        out[f"{column}_recorded"] = out[column]

    out["is_in_zone"] = called["is_in_called_zone"].to_numpy()
    out["is_outside_zone"] = called["is_outside_called_zone"].to_numpy()
    out["is_chase"] = (
        (out["is_outside_zone"] == 1) & (out["is_swing"] == 1)
    ).astype(int)
    out["distance_outside_zone"] = called["distance_outside_called_zone"].to_numpy()
    out["miss_direction"] = called["called_miss_direction"].to_numpy()
    out["zone_side"] = called["called_zone_side"].to_numpy()

    return out


# --------------------------------------------------
# DOES THE BOX DESCRIBE THE CALLS IT DID NOT SEE?
# --------------------------------------------------

def wilson_interval(successes, trials, z=1.96):
    """The 95% Wilson interval of a share, as two fractions."""

    if trials == 0:
        return np.nan, np.nan

    share = successes / trials
    centre = (share + z ** 2 / (2 * trials)) / (1 + z ** 2 / trials)
    half = (
        z * np.sqrt(share * (1 - share) / trials + z ** 2 / (4 * trials ** 2))
        / (1 + z ** 2 / trials)
    )

    return centre - half, centre + half


def held_out_labels(pitches, height_slope=CALLED_ZONE_HEIGHT_SLOPE):
    """
    apply_called_box for every pitch from a box that never saw its game:
    fitted on the odd-numbered games and applied to the even ones, and
    the other way round. Returns (labels on the pitches' index, the two
    boxes keyed by the parity of the games they were fitted on).
    """

    parity = pitches["game_pk"].to_numpy() % 2
    parts = []
    boxes = {}

    for fitted_on in (0, 1):
        boxes[fitted_on] = _fit_without_check(pitches[parity == fitted_on], height_slope)
        scored = pitches[parity != fitted_on]
        seasons = set(scored["game_year"].astype(int)) - set(boxes[fitted_on]["game_year"])
        if seasons:
            raise ValueError(f"No games of the other parity to fit {sorted(seasons)} on.")
        parts.append(apply_called_box(scored, boxes[fitted_on]))

    return pd.concat(parts).reindex(pitches.index), boxes


def flipped_takes(pitches, labels):
    """
    The called takes the box moves across Statcast's flag, one row each:
    game_year, direction ("out to in" or "in to out"), side (of the
    recorded flag for a take moved in, of the called box for one moved
    out), balls, strikes, called_strike.
    """

    takes = called_takes(pitches)
    recorded_out = pitches["is_outside_zone"].to_numpy() == 1
    called_out = labels["is_outside_called_zone"].to_numpy() == 1
    flipped = takes.to_numpy() & (recorded_out != called_out)

    frame = pitches.loc[flipped, ["game_year", "balls", "strikes"]].copy()
    frame["direction"] = np.where(recorded_out[flipped], "out to in", "in to out")
    frame["side"] = np.where(
        recorded_out[flipped],
        recorded_miss_side(pitches.loc[flipped]).to_numpy(),
        labels.loc[flipped, "called_miss_direction"].to_numpy(),
    )
    frame["called_strike"] = (
        pitches.loc[flipped, "description"].to_numpy() == "called_strike"
    ).astype(int)

    return frame


def flip_test_rows(flips, by):
    """
    Called-strike rate of flipped takes by season, direction and one more
    column, with its 95% Wilson interval and the test: moved into the
    zone, at least half are called strikes; moved out, at most half.
    "pass" on the right side of 50%, "within noise" on the wrong side
    with an interval that reaches 50%, "fail" with the whole interval on
    the wrong side. Under CALLED_ZONE_MINIMUM_FLIPPED_TAKES takes the row
    is "too few".
    """

    rows = []

    for (season, direction, group), part in flips.groupby(["game_year", "direction", by]):

        takes = len(part)
        strikes = int(part["called_strike"].sum())
        low, high = wilson_interval(strikes, takes)
        rate = strikes / takes

        if takes < CALLED_ZONE_MINIMUM_FLIPPED_TAKES:
            test = "too few"
        elif direction == "out to in":
            test = "pass" if rate >= 0.5 else ("fail" if high < 0.5 else "within noise")
        else:
            test = "pass" if rate <= 0.5 else ("fail" if low > 0.5 else "within noise")

        rows.append({
            "game_year": int(season),
            "direction": direction,
            by: group,
            "held_out_takes": takes,
            "held_out_called_strike_rate": 100 * rate,
            "held_out_rate_low": 100 * low,
            "held_out_rate_high": 100 * high,
            "test": test,
        })

    return pd.DataFrame(rows, columns=[
        "game_year", "direction", by, "held_out_takes",
        "held_out_called_strike_rate", "held_out_rate_low",
        "held_out_rate_high", "test",
    ])


def check_called_box(pitches, height_slope=CALLED_ZONE_HEIGHT_SLOPE, labels=None):
    """
    The two held-out tests. Returns (seasons, sides):

      seasons   one row per season: held-out agreement with the call of
                Statcast's flag and of the box, the difference in takes
                and its 95% interval, and agreement_test (pass when the
                box agrees with at least as many calls as the flag, fail
                when the whole interval of the calls gained is under
                zero, within noise between the two)
      sides     flip_test_rows by side of the zone

    labels: held_out_labels()'s result, when the caller already has it.
    """

    if labels is None:
        labels, _ = held_out_labels(pitches, height_slope)

    takes = called_takes(pitches)
    strike = pitches.loc[takes, "description"].to_numpy() == "called_strike"
    recorded_right = (pitches.loc[takes, "is_outside_zone"].to_numpy() == 0) == strike
    called_right = (labels.loc[takes, "is_outside_called_zone"].to_numpy() == 0) == strike
    season_of = pitches.loc[takes, "game_year"].to_numpy()

    rows = []

    for season in np.unique(season_of):

        here = season_of == season
        total = int(here.sum())
        changed = int((recorded_right[here] != called_right[here]).sum())
        net = int(called_right[here].sum()) - int(recorded_right[here].sum())

        # Each changed take is one call gained or one lost.
        spread = np.sqrt(max(changed - net ** 2 / changed, 0.0)) if changed else 0.0

        rows.append({
            "game_year": int(season),
            "held_out_takes": total,
            "held_out_agreement_recorded": 100 * recorded_right[here].mean(),
            "held_out_agreement_called_box": 100 * called_right[here].mean(),
            "held_out_takes_changed": changed,
            "held_out_calls_gained": net,
            "held_out_calls_gained_low": net - 1.96 * spread,
            "held_out_calls_gained_high": net + 1.96 * spread,
            "agreement_test": (
                "pass" if net >= 0
                else ("fail" if net + 1.96 * spread < 0 else "within noise")
            ),
        })

    sides = flip_test_rows(flipped_takes(pitches, labels), "side")

    return pd.DataFrame(rows), sides


def failures(seasons, sides):
    """The failed tests as sentences, an empty list when the box passes."""

    found = []

    for row in seasons.itertuples():
        if row.agreement_test == "fail":
            found.append(
                f"{row.game_year}: on held-out games the box agrees with "
                f"{row.held_out_agreement_called_box:.2f}% of calls, Statcast's flag with "
                f"{row.held_out_agreement_recorded:.2f}% ({-row.held_out_calls_gained} more "
                "takes wrong)"
            )

    for row in sides[sides["test"] == "fail"].itertuples():
        wanted = "at least" if row.direction == "out to in" else "at most"
        found.append(
            f"{row.game_year}: takes moved {row.direction}, {row.side}, are called strikes "
            f"{row.held_out_called_strike_rate:.1f}% of the time on held-out games "
            f"({row.held_out_takes} takes; needs {wanted} 50%)"
        )

    return found


def on_the_wrong_side(sides):
    """
    The side tests a point reading would fail: enough flipped takes to
    be tested and a called-strike rate on the wrong side of 50%, whether
    or not the interval reaches it ("within noise" and "fail").
    """

    return sides[sides["test"].isin(["within noise", "fail"])]


def edges_back_on_flag(box, sides):
    """
    The box with the edges of the given sides put back on Statcast's
    flag, season by season: `sides` has game_year and side (above, below,
    away, inside), as on_the_wrong_side() returns them. Both batter hands
    go back for a side edge, the offset and the slope for the top or the
    bottom. A corner belongs to no single edge and is left alone.
    """

    back = {
        "above": {"top_offset": BALL_RADIUS, "top_slope": 0.0},
        "below": {"bottom_offset": BALL_RADIUS, "bottom_slope": 0.0},
        "away": {"away_edge_R": HALF_PLATE_PLUS_BALL, "away_edge_L": HALF_PLATE_PLUS_BALL},
        "inside": {"inside_edge_R": HALF_PLATE_PLUS_BALL, "inside_edge_L": HALF_PLATE_PLUS_BALL},
    }

    out = box.copy()

    for row in sides.itertuples():
        season = out["game_year"] == int(row.game_year)
        for column, value in back.get(row.side, {}).items():
            out.loc[season, column] = value

    return out


def require_passing(seasons, sides):
    """Raise CalledBoxFailsItsDefinition if any season fails either test."""

    found = failures(seasons, sides)

    if found:
        raise CalledBoxFailsItsDefinition(
            "The called box does not pass its own definition:\n  " + "\n  ".join(found)
        )
