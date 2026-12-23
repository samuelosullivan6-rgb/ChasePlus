"""
Step 33: xChase+ beside the public measures an analyst already uses.

A diagnostic: nothing downstream reads its outputs, and no leaderboard,
card or frozen prediction is touched.

It answers the two questions an analyst asks first.

  1. Is this Baseball Savant's swing/take run value? Savant prices every
     pitch a hitter swung at or took by what it produced, in runs, and
     sums them by attack region (heart, shadow, chase, waste). Its chase
     and waste regions are the nearest thing to the pitches xChase+
     prices. This step joins Savant's values to every qualified
     hitter-season, and reports how closely the two go together and how
     well each repeats from one season to the next, on the same hitters.
  2. Is the part beyond chase rate just O-Contact%? It reports how much
     of xChase+ chase rate explains on its own, and how much with the
     hitter's misses per chase (one minus O-Contact%) added.

WHAT DIFFERS FROM SAVANT'S NUMBER

  xChase+ prices the pitches in Statcast zones 11-14, the pitches chase
  rate counts. That takes in the outer half of Savant's shadow region as
  well as its chase and waste regions, so the comparison below uses
  chase plus waste and is close, not exact. Beyond the pitches:
    - each decision is compared with the league in the same count at the
      same distance off the zone, so a hitter thrown more pitches nowhere
      near the zone is not credited for taking pitches everyone takes;
    - a take is priced by its chance of being called a strike, not by the
      call the umpire made;
    - xChase+ prices a ball in play by its xwOBA (Chase+ by what
      happened, as Savant does);
    - the score is shrunk toward the league for sample size.

Inputs:  results/xchase/chase_cost_leaderboard_by_season.csv  (step 04 --expected-contact)
         results/chase/chase_cost_leaderboard_by_season.csv   (step 04)
         results/xchase/player_cards/player_cards_<season>.csv (step 17: misses per chase)
         Savant's swing/take leaderboard, one CSV per season, downloaded
             the first time into data/raw/savant_swing_take_<season>.csv
             (--refresh downloads them again). Savant's per-hitter values
             stay in data/, which is not committed.
Outputs: results/xchase/public_measures/
             public_measures_by_season.csv   one row per season
             public_measures_repeat.csv      one row per pair of seasons
             public_measures.md              the answers in plain words
"""

import argparse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
RESULTS = PROJECT_DIR / "results"
RAW = PROJECT_DIR / "data" / "raw"
OUT = RESULTS / "xchase" / "public_measures"

# Savant's swing/take leaderboard for batters, every hitter with at least
# one pitch (min=1, so every qualified hitter here is on it), neutral
# leverage, all regions, as CSV.
SAVANT_URL = ("https://baseballsavant.mlb.com/leaderboard/swing-take?year={season}&team="
              "&leverage=Neutral&group=Batter&type=All&sub_type=null&min=1&csv=true")
SAVANT_COLUMNS = ["player_id", "pa", "runs_all", "runs_heart", "runs_shadow", "runs_chase", "runs_waste"]

PLATE_APPEARANCES_PER_SEASON = 600

# Resamples of hitters for the interval on how much better xChase+
# repeats than Savant's chase-and-waste runs, and the seed that fixes them.
BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_SEED = 33


# --------------------------------------------------
# INPUTS
# --------------------------------------------------

def savant_file(season):
    return RAW / f"savant_swing_take_{season}.csv"


def download_savant(season, refresh=False):
    """Savant's swing/take values for one season, downloaded once."""

    path = savant_file(season)
    if refresh or not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(SAVANT_URL.format(season=season),
                                         headers={"User-Agent": "chaseplus-pipeline"})
        with urllib.request.urlopen(request, timeout=120) as response:
            path.write_bytes(response.read())
    return read_savant(path, season)


def read_savant(path, season):
    table = pd.read_csv(path, encoding="utf-8-sig")
    missing = [c for c in SAVANT_COLUMNS if c not in table.columns]
    if missing:
        raise SystemExit(f"{path.name} has no {', '.join(missing)}: did Savant change its CSV?")
    table = table[SAVANT_COLUMNS].rename(columns={"player_id": "batter"})
    table["game_year"] = season
    return with_savant_rates(table)


def with_savant_rates(table):
    """Savant's runs per 600 PA: all pitches, and the chase and waste
    regions together (the nearest to the pitches xChase+ prices)."""

    table = table.copy()
    per = PLATE_APPEARANCES_PER_SEASON / table["pa"]
    table["savant_runs_per_600_pa"] = table["runs_all"] * per
    table["savant_chase_waste_per_600_pa"] = (table["runs_chase"] + table["runs_waste"]) * per
    return table


def load_boards(seasons):
    """One row per qualified hitter-season: xChase+, Chase+, chase rate,
    xChase+'s unshrunk runs saved per 600 PA, and misses per chase."""

    xchase = pd.read_csv(RESULTS / "xchase" / "chase_cost_leaderboard_by_season.csv")
    chase = pd.read_csv(RESULTS / "chase" / "chase_cost_leaderboard_by_season.csv")
    board = xchase[["batter", "player", "game_year", "chase_rate", "xchase_plus", "runs_saved_per_600_pa"]].merge(
        chase[["batter", "game_year", "chase_plus"]], on=["batter", "game_year"], how="left", validate="one_to_one")
    cards = []
    for season in seasons:
        path = RESULTS / "xchase" / "player_cards" / f"player_cards_{season}.csv"
        if path.exists():
            card = pd.read_csv(path, usecols=["batter", "whiff_per_chase"])
            card["game_year"] = season
            cards.append(card)
    if cards:
        board = board.merge(pd.concat(cards), on=["batter", "game_year"], how="left", validate="one_to_one")
    else:
        board["whiff_per_chase"] = np.nan
    return board[board["game_year"].isin(seasons)].reset_index(drop=True)


# --------------------------------------------------
# THE NUMBERS
# --------------------------------------------------

def r_squared(y, columns):
    """Share of y's variance a straight-line fit on the columns explains."""

    X = np.column_stack([np.ones(len(y))] + [np.asarray(c, dtype=float) for c in columns])
    y = np.asarray(y, dtype=float)
    coefficients = np.linalg.lstsq(X, y, rcond=None)[0]
    residual = y - X @ coefficients
    return float(1 - residual @ residual / ((y - y.mean()) @ (y - y.mean())))


def season_rows(joined):
    """One row per season, on the qualified hitters Savant also lists."""

    rows = []
    for season, group in joined.groupby("game_year"):
        whiff = group.dropna(subset=["whiff_per_chase"])
        rows.append({
            "game_year": season,
            "hitters": len(group),
            "r_xchase_plus_savant_chase_waste": group["xchase_plus"].corr(group["savant_chase_waste_per_600_pa"]),
            "r_chase_plus_savant_chase_waste": group["chase_plus"].corr(group["savant_chase_waste_per_600_pa"]),
            "r_chase_rate_savant_chase_waste": group["chase_rate"].corr(group["savant_chase_waste_per_600_pa"]),
            "r_xchase_plus_savant_all": group["xchase_plus"].corr(group["savant_runs_per_600_pa"]),
            "r_squared_chase_rate": r_squared(group["xchase_plus"], [group["chase_rate"]]),
            "r_squared_chase_rate_and_misses": (r_squared(whiff["xchase_plus"], [whiff["chase_rate"], whiff["whiff_per_chase"]])
                                                if len(whiff) > 3 else np.nan),
            "hitters_with_misses": len(whiff),
        })
    return pd.DataFrame(rows)


MEASURES = {
    "xchase_plus": "xChase+",
    "chase_plus": "Chase+",
    "savant_chase_waste_per_600_pa": "Savant chase and waste runs",
    "chase_rate": "chase rate",
}


def season_pairs(joined):
    """Each hitter qualified in two seasons in a row, one row per pair."""

    following = joined.assign(game_year=joined["game_year"] - 1)
    pairs = joined.merge(following, on=["batter", "game_year"], suffixes=("", "_next"))
    return pairs.rename(columns={"game_year": "first_season"})


def repeat_rows(pairs):
    rows = []
    for first, group in pairs.groupby("first_season"):
        row = {"first_season": first, "second_season": first + 1, "hitters": len(group)}
        for column in MEASURES:
            row[f"r_{column}"] = group[column].corr(group[f"{column}_next"])
        rows.append(row)
    return pd.DataFrame(rows)


def repeat_gap_interval(pairs, resamples=BOOTSTRAP_RESAMPLES, seed=BOOTSTRAP_SEED):
    """How much better xChase+ repeats than Savant's chase-and-waste runs,
    averaged over the season pairs, with a 95% interval from resampling
    hitters (a hitter keeps all his pairs together)."""

    def gap(frame):
        per_pair = [g["xchase_plus"].corr(g["xchase_plus_next"])
                    - g["savant_chase_waste_per_600_pa"].corr(g["savant_chase_waste_per_600_pa_next"])
                    for _, g in frame.groupby("first_season")]
        return float(np.mean(per_pair))

    observed = gap(pairs)
    rng = np.random.default_rng(seed)
    hitters = pairs["batter"].unique()
    by_hitter = {b: idx for b, idx in pairs.groupby("batter").indices.items()}
    draws = []
    for _ in range(resamples):
        chosen = rng.choice(hitters, size=len(hitters), replace=True)
        rows = np.concatenate([by_hitter[b] for b in chosen])
        draws.append(gap(pairs.iloc[rows]))
    low, high = np.percentile(draws, [2.5, 97.5])
    return observed, float(low), float(high)


# --------------------------------------------------
# THE REPORT
# --------------------------------------------------

def table(frame, columns):
    """A markdown table of the named columns, under readable headings
    (pandas' to_markdown needs a package this project does not pin)."""

    lines = ["| " + " | ".join(columns.values()) + " |",
             "|" + "|".join("---:" for _ in columns) + "|"]
    for row in frame[list(columns)].itertuples(index=False):
        cells = [f"{value:.2f}" if isinstance(value, float) else f"{value}" for value in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


SEASON_TABLE = {
    "game_year": "Season", "hitters": "Hitters",
    "r_xchase_plus_savant_chase_waste": "r, xChase+ and Savant chase + waste",
    "r_chase_plus_savant_chase_waste": "r, Chase+ and Savant chase + waste",
    "r_chase_rate_savant_chase_waste": "r, chase rate and Savant chase + waste",
    "r_squared_chase_rate": "R², xChase+ on chase rate",
    "r_squared_chase_rate_and_misses": "R², on chase rate and misses per chase",
}
REPEAT_TABLE = {
    "first_season": "First season", "hitters": "Hitters", "r_xchase_plus": "xChase+",
    "r_savant_chase_waste_per_600_pa": "Savant chase + waste", "r_chase_plus": "Chase+", "r_chase_rate": "Chase rate",
}


def span(values, digits=2):
    """The range of a column, low to high: "0.77 to 0.83"."""

    values = pd.Series(values).dropna()
    low, high = round(values.min(), digits), round(values.max(), digits)
    return f"{low:.{digits}f}" if low == high else f"{low:.{digits}f} to {high:.{digits}f}"


def percent_span(values):
    """The range of a share, in whole percents: "57-71%"."""

    values = pd.Series(values).dropna() * 100
    low, high = round(values.min()), round(values.max())
    return f"{low}%" if low == high else f"{low}-{high}%"


def report(seasons, repeat, gap):
    observed, low, high = gap
    better = int((repeat["r_xchase_plus"] > repeat["r_savant_chase_waste_per_600_pa"]).sum())
    means = repeat[[f"r_{c}" for c in MEASURES]].mean()
    first, last = int(seasons["game_year"].min()), int(seasons["game_year"].max())
    return f"""# xChase+ beside the public measures

Written by `scripts/33_compare_public_measures.py`: every qualified
hitter-season {first}-{last} ({int(seasons['hitters'].sum()):,} in all),
joined to Baseball Savant's swing/take run values. A diagnostic: nothing
else reads it.

## Savant's swing/take run values

Savant prices every pitch a hitter swung at or took by what it produced,
and sums the runs by region. Its chase and waste regions are the nearest
to the pitches xChase+ prices (Statcast zones 11-14, which also take in
the outer part of Savant's shadow region), so the comparison uses chase
plus waste, per 600 PA. Savant's values are by what happened and are not
shrunk; xChase+ is shrunk, which does not change a correlation much
(within a season the shrunk and unshrunk scores rank hitters almost
alike).

- **They go together closely.** Within a season xChase+ correlates
  r = {span(seasons['r_xchase_plus_savant_chase_waste'])} with Savant's chase-and-waste runs per 600 PA,
  and Chase+ r = {span(seasons['r_chase_plus_savant_chase_waste'])}. Chase rate alone correlates
  r = {span(seasons['r_chase_rate_savant_chase_waste'])} with Savant's number, so both are mostly
  chase rate. Against Savant's runs on every pitch, xChase+ correlates only
  r = {span(seasons['r_xchase_plus_savant_all'])}: decisions outside the zone are a small part of a
  hitter's swing and take value.
- **xChase+ repeats a little better.** On the same hitters, qualified in
  two seasons in a row, xChase+ repeats at r = {means['r_xchase_plus']:.2f} averaged over
  {len(repeat)} pairs of seasons, Savant's chase-and-waste runs at
  {means['r_savant_chase_waste_per_600_pa']:.2f}, Chase+ at {means['r_chase_plus']:.2f} and chase rate at
  {means['r_chase_rate']:.2f}. xChase+ is higher in {better} of {len(repeat)} pairs; the average gap is
  {observed:+.3f} (95% interval {low:+.3f} to {high:+.3f}, resampling hitters).
- **The gain is the xwOBA.** Chase+ has everything xChase+ has except
  that it prices a ball in play by what happened, as Savant does, and it
  repeats a little less than Savant's number. So comparing each decision
  with the league in the same count and distance, and pricing a take by
  its chance of a called strike, do not by themselves make the number
  repeat better. What they buy is a fairer comparison (a hitter thrown
  more pitches nowhere near the zone is not credited for taking pitches
  everyone takes) and the cards, which say where in the zone and count
  the runs go.

## Chase rate and O-Contact%

Chase rate alone explains {percent_span(seasons['r_squared_chase_rate'])} of xChase+'s variance within a
season (R²). With the hitter's misses per chase added (one minus
O-Contact%), the two explain {percent_span(seasons['r_squared_chase_rate_and_misses'])}. So most of what pricing adds
beyond chase rate is how often a hitter misses when he chases; the rest is
which counts and distances he chases in and what his contact produced.

## By season

{table(seasons, SEASON_TABLE)}

## By pair of seasons

Year-to-year r on the hitters qualified in both seasons.

{table(repeat, REPEAT_TABLE)}
"""


def main():
    parser = argparse.ArgumentParser(description="xChase+ beside Savant's swing/take run values and O-Contact%.")
    parser.add_argument("--refresh", action="store_true", help="download Savant's files again")
    args = parser.parse_args()

    board = load_boards(sorted(pd.read_csv(RESULTS / "xchase" / "chase_cost_leaderboard_by_season.csv",
                                           usecols=["game_year"])["game_year"].unique()))
    seasons_present = sorted(board["game_year"].unique())
    savant = pd.concat([download_savant(int(s), args.refresh) for s in seasons_present], ignore_index=True)
    joined = board.merge(savant, on=["batter", "game_year"], how="inner", validate="one_to_one")
    left_out = len(board) - len(joined)
    print(f"{len(joined):,} of {len(board):,} qualified hitter-seasons are on Savant's leaderboard"
          + (f" ({left_out} are not)" if left_out else ""))

    seasons = season_rows(joined)
    pairs = season_pairs(joined)
    repeat = repeat_rows(pairs)
    gap = repeat_gap_interval(pairs)

    OUT.mkdir(parents=True, exist_ok=True)
    seasons.to_csv(OUT / "public_measures_by_season.csv", index=False)
    repeat.to_csv(OUT / "public_measures_repeat.csv", index=False)
    (OUT / "public_measures.md").write_text(report(seasons, repeat, gap), encoding="utf-8")
    print(seasons.round(2).to_string(index=False))
    print(repeat.round(2).to_string(index=False))
    print(f"xChase+ minus Savant's repeat r, averaged over pairs: {gap[0]:+.3f} ({gap[1]:+.3f} to {gap[2]:+.3f})")
    print(f"wrote {OUT.relative_to(PROJECT_DIR)}/public_measures.md and two CSVs")


if __name__ == "__main__":
    main()
