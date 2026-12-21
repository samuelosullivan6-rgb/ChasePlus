"""Small rules the figure steps (08 and 10) share, kept out of the steps so a
test can load them without drawing anything.

season_is_partial: the leaderboard chart marks the latest season "in
progress" only when it has clearly fewer games than the fullest season.
Step 04 prorates its qualification floors by the same ratio (games over the
longest season's games) and calls a season partial below 98%; this uses the
same 98% line. The 98% line was chosen by the author, not fitted: the six
seasons 2021 to 2026 all sit at 99.9% or more, a real in-progress season
would be well under it, and a season with a few postponed games still
counts as complete.

plain_mean_correlation: the number printed beside each row of the
year-to-year reliability chart. It is the plain mean of the season-pair
correlations, as in steps 06 and 09 and the README, not a Fisher z average
weighted by hitters. The two differ by about 0.01 on these data.
"""

import numpy as np

COMPLETE_SEASON_SHARE = 0.98


def season_games_share(games_by_season):
    """Games in each season over the games in the fullest season, as a
    dict of season -> share."""

    games = {int(season): int(count) for season, count in dict(games_by_season).items()}

    if not games:
        raise ValueError("no seasons to compare")

    longest = max(games.values())

    if longest <= 0:
        raise ValueError("the fullest season has no games")

    return {season: count / longest for season, count in games.items()}


def season_is_partial(season, games_by_season, threshold=COMPLETE_SEASON_SHARE):
    """True when the season has fewer than `threshold` of the fullest
    season's games."""

    shares = season_games_share(games_by_season)

    if int(season) not in shares:
        raise ValueError(f"season {season} is not in the game counts")

    return shares[int(season)] < threshold


def plain_mean_correlation(values):
    """The plain mean of a set of correlations."""

    values = np.asarray(values, dtype=float)

    if values.size == 0 or not np.all(np.isfinite(values)):
        raise ValueError("correlations must be a non-empty list of finite numbers")

    return float(values.mean())
