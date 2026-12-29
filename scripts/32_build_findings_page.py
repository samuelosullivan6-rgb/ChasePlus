"""
The findings page: what the project found, for a reader with two minutes.

    python scripts/32_build_findings_page.py           write the page
    python scripts/32_build_findings_page.py --check   say whether the committed page
                                                       is what a rebuild would write (exit 1 if not)

Writes results/xchase/findings/index.html, which the hosted site serves.
Four findings, each a headline, one chart, a few sentences and a limit:
how much of the score is chase rate, what repeats from year to year, how
chasing in a leak goes with offense, and what a chase costs in each count.
Then what the stat does not do, and links to the roster and the README.

WHERE THE NUMBERS COME FROM
  Only committed files under results/, never data/, so the page can be
  rebuilt and checked on a clean checkout:

  xchase/chase_cost_by_count.csv                  step 08  cost by count
  xchase/chase_plus_league_scale.csv              step 04  ties the costs to this run
  xchase/chase_cost_leaderboard_by_season.csv     step 04  chase rate against xChase+
  xchase/xchase_reliability.csv                   step 09  xChase+, Chase+ and luck, year to year
  xchase/chase_value_reliability.csv              step 06  chase rate, year to year
  xchase/survivorship.csv                         step 24  who does not qualify again
  xchase/coaching/leak_backtest_summary.csv       step 16  the payoff
  xchase/coaching/leak_backtest_pairs.csv         step 16  the groups' cutoff
  xchase/what_it_adds/what_it_adds.csv            step 34  Choices and chase rate, the leaks alone, the ranks
  xchase/offense_next_season.csv                  step 09  next season's offense
  xchase/coaching/leak_predictions_<season>.csv   step 19  the frozen targets
  xchase/coaching/leak_scores_summary_<season>.csv  step 20  the same rule on earlier seasons

  The newest season is the newest one with a card page
  (player_cards/<season>/index.html), and the page must have that
  season's numbers. Run this step after those (last, after step 22).

HOW THE WORDS ARE KEPT TRUE
  The sentences are in templates/findings.html with a {{slot}} for every
  number, name and date. The template holds no figure of its own, which
  tests/test_findings_page.py checks, and a slot with no value or a
  value with no slot stops the build. A sentence can still outlive its
  numbers in its words ("about halve", "most of the effect"), so each
  such claim is a claim() below. When one stops being true the build
  stops and names it, and the sentence is rewritten by hand.

THE CHARTS
  Inline SVG drawn here, twice each: a wide drawing and a narrow one for
  phones, so the type stays readable. The style sheet shows one of them.
  Colors are style-sheet variables, so light and dark are the same
  drawing. A script on the page shows a mark's values on hover, touch
  and arrow keys; the page says the same without it, in labels and in
  the table under each chart.
"""

import argparse
import datetime
import html
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_site  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_DIR / "results"
SCRIPTS_DIR = PROJECT_DIR / "scripts"
TEMPLATE_FILE = SCRIPTS_DIR / "templates" / "findings.html"
OUTPUT_FILE = RESULTS_DIR / "xchase" / "findings" / "index.html"

REPO = card_site.REPO_URL
README_HREF = f"{REPO}/blob/main/METHODS.md"
SLOT = re.compile(r"\{\{(\w+)\}\}")

PER_PA = 600            # the unit of every run value here
PER_POINTS = 10         # step 16 reports the payoff per 10-point cut
SAME_RATE = 1.0         # two hitters "with the same chase rate": within this many points
NAMED = 2               # hitters named on each side of the line

MINUS = "\u2212"


# --------------------------------------------------
# READING, AND HOLDING THE SENTENCES TO THE NUMBERS
# --------------------------------------------------

def stop(message):
    raise SystemExit(f"32_build_findings_page.py: {message}")


def claim(holds, sentence, found):
    """A sentence in the template says this in words. It must still be so."""

    if not holds:
        stop(f"the page says {sentence!r}, and the numbers no longer do ({found}). "
             "Rewrite that sentence in templates/findings.html and its claim() here.")


def table(results, name, columns):
    """A committed CSV with every column this page reads, none of them blank."""

    path = results / name
    if not path.exists():
        stop(f"{path} is missing (this script's docstring names the step that writes it)")
    data = pd.read_csv(path)
    missing = [c for c in columns if c not in data.columns]
    if missing:
        stop(f"{name} has no column {', '.join(missing)}")
    if data.empty:
        stop(f"{name} is empty")
    return data


def one(data, column, name, **where):
    """The single value in the row these columns pick out."""

    rows = data
    for key, value in where.items():
        rows = rows[rows[key] == value]
    if len(rows) != 1 or pd.isna(rows[column].iloc[0]):
        stop(f"{name}: expected one row with a {column} for {where}, found {len(rows)}")
    return rows[column].iloc[0]


def signed(value, digits=1):
    """+1.4, −3.0, and 0.0 without a sign."""

    text = f"{abs(value):.{digits}f}"
    if float(text) == 0:
        return text
    return ("+" if value > 0 else MINUS) + text


def minus(value, digits=2):
    text = f"{abs(value):.{digits}f}"
    return MINUS + text if value < 0 and float(text) != 0 else text


def percent(share, digits=0):
    return f"{100 * share:.{digits}f}%"


def slug(name):
    """The card page's address for a hitter: step 17's slug()."""

    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "".join(c if c.isalnum() else "_" for c in plain.lower()).strip("_")


def long_date(iso):
    day = datetime.date.fromisoformat(iso)
    return f"{day:%B} {day.day}, {day.year}"


# --------------------------------------------------
# THE FOUR FINDINGS' NUMBERS
# --------------------------------------------------

def read_costs(results, seasons):
    """Runs lost per chase in each count, all seasons and each one."""

    name = "xchase/chase_cost_by_count.csv"
    costs = table(results, name, ["season", "count_state", "balls", "strikes", "chases", "cost_per_chase",
                                  "standard_error_by_hitter"])
    costs["season"] = costs["season"].astype(str)
    scale = table(results, "xchase/chase_plus_league_scale.csv", ["game_year", "league_cost_per_chase"])
    if sorted(scale["game_year"]) != seasons or set(costs["season"]) != {"all", *map(str, seasons)}:
        stop(f"{name} and chase_plus_league_scale.csv should both cover {seasons}. Run step 08 --expected-contact.")
    for season, group in costs.groupby("season"):
        if len(group) != 12:
            stop(f"{name}: {len(group)} counts for {season}, expected 12")
        if season != "all":
            here = np.average(group["cost_per_chase"], weights=group["chases"])
            there = one(scale, "league_cost_per_chase", "chase_plus_league_scale.csv", game_year=int(season))
            if abs(here - there) > 1e-9:
                stop(f"{name} is from another run than the leaderboards ({season}: {here:.6f} a chase against "
                     f"{there:.6f}). Run step 08 --expected-contact.")

    pooled = costs[costs["season"] == "all"].sort_values(["balls", "strikes"]).reset_index(drop=True)
    dear = pooled.loc[pooled["cost_per_chase"].idxmax()]
    cheap = pooled.loc[pooled["cost_per_chase"].idxmin()]
    by_season = costs[costs["season"] != "all"].pivot(index="season", columns="count_state", values="cost_per_chase")
    ratios = by_season[dear["count_state"]] / by_season[cheap["count_state"]]
    three = pooled.loc[pooled["balls"] == 3, "cost_per_chase"].min()
    fewer = pooled.loc[pooled["balls"] < 3, "cost_per_chase"].max()
    claim(dear["balls"] == 3 and cheap["balls"] == 0 and three > fewer,
          "Outside the zone with three balls, a take is usually a walk. Early in the count it is only a ball.",
          f"dearest {dear['count_state']}, cheapest {cheap['count_state']}")
    claim(ratios.min() > 2, "The gap holds in every season", f"smallest ratio {ratios.min():.2f}")
    return {"pooled": pooled, "dear": dear, "cheap": cheap, "ratios": ratios}


def read_misses(results, seasons):
    """xChase+ against chase rate: the season's line and who is farthest from it."""

    name = "xchase/chase_cost_leaderboard_by_season.csv"
    board = table(results, name, ["game_year", "batter", "player", "chase_rate", "xchase_plus",
                                  "xchase_plus_posterior_sd", "choices_per_600_pa", "contact_per_600_pa"])
    if sorted(board["game_year"].unique()) != seasons:
        stop(f"{name} covers {sorted(board['game_year'].unique())}, not {seasons}")
    shares = {int(y): g["chase_rate"].corr(g["xchase_plus"]) ** 2 for y, g in board.groupby("game_year")}
    claim(min(shares.values()) > 0.5, "Most of it is chase rate", f"smallest share {min(shares.values()):.2f}")

    now = board[board["game_year"] == seasons[-1]].reset_index(drop=True)
    now["label"] = now["player"].fillna(now["batter"].astype(str))
    slope, intercept = np.polyfit(now["chase_rate"], now["xchase_plus"], 1)
    now["off_line"] = now["xchase_plus"] - intercept - slope * now["chase_rate"]
    # Ties go by the hitter's id here and below: numpy's default sort picks
    # its code by CPU (AVX-512, AVX2 or neither), and those codes can put
    # equal values in either order, so the page would depend on the machine.
    order = now.sort_values(["off_line", "batter"], kind="stable")
    below, above = order.head(NAMED), order.tail(NAMED).iloc[::-1]

    # The pair in the headline: the widest gap in xChase+ between two hitters
    # whose chase rates are within a point.
    rate, score = now["chase_rate"].to_numpy(), now["xchase_plus"].to_numpy()
    gaps = np.where(np.abs(rate[:, None] - rate) <= SAME_RATE, score[:, None] - score, 0)
    high, low = np.unravel_index(gaps.argmax(), gaps.shape)
    high, low = now.iloc[high], now.iloc[low]
    gap = high["xchase_plus"] - low["xchase_plus"]
    contact = high["contact_per_600_pa"] - low["contact_per_600_pa"]
    choices = high["choices_per_600_pa"] - low["choices_per_600_pa"]
    claim(contact / (contact + choices) >= 0.9, "Nearly all of that gap is what came of the swings",
          f"contact {contact:.1f} runs, choices {choices:.1f}")
    # Of what is left of xChase+ once chase rate is out, the share that goes
    # with the contact part (step 04's own split), in every season.
    from_contact = {}
    for season, group in board.groupby("game_year"):
        a, b = np.polyfit(group["chase_rate"], group["xchase_plus"], 1)
        left = group["xchase_plus"] - b - a * group["chase_rate"]
        from_contact[int(season)] = float(np.corrcoef(left, group["contact_per_600_pa"])[0, 1] ** 2)
    claim(min(from_contact.values()) > 0.6, "The rest is mostly what the chases produced", from_contact)
    named = set(above["batter"]) | set(below["batter"])
    claim({high["batter"], low["batter"]} <= named, "In color: the two farthest above it and the two farthest below",
          f"the headline's pair, {high['label']} and {low['label']}, should be among them")
    sd = now["off_line"].std()
    claim((now["off_line"].abs() < gap / 4).mean() > 0.5, "Most hitters sit much closer to the line", f"SD {sd:.1f}")
    return {"now": now, "shares": shares, "slope": slope, "intercept": intercept, "above": above, "below": below,
            "high": high, "low": low, "gap": gap, "sd": now["xchase_plus_posterior_sd"].median()}


def read_repeats(results, seasons):
    """The five year-to-year correlations: each pair of seasons and the plain mean."""

    pair = ["first_season", "second_season"]
    ours = table(results, "xchase/xchase_reliability.csv",
                 pair + ["paired_hitters", "chase_plus_r", "xchase_plus_r", "luck_r", "xchase_plus_beyond_chase_rate_r"])
    rate = table(results, "xchase/chase_value_reliability.csv",
                 pair + ["hitters", "value_correlation", "chase_rate_correlation"])
    both = ours.merge(rate, on=pair, how="outer", validate="one_to_one")
    if both.isna().any().any() or len(both) != len(seasons) - 1 or both["second_season"].max() != seasons[-1]:
        stop("xchase_reliability.csv (step 09) and chase_value_reliability.csv (step 06) do not cover the same pairs "
             f"of seasons up to {seasons[-1]}")
    if (both["xchase_plus_r"] - both["value_correlation"]).abs().max() > 1e-9:
        stop("xchase_reliability.csv and chase_value_reliability.csv disagree on xChase+: rerun steps 06 and 09")
    measures = [("Chase rate", "chase_rate_correlation"), ("xChase+", "xchase_plus_r"), ("Chase+", "chase_plus_r"),
                ("What pricing adds", "xchase_plus_beyond_chase_rate_r"), ("Luck", "luck_r")]
    means = {label: both[column].mean() for label, column in measures}
    claim(means["Chase rate"] > 0.5 and means["xChase+"] > 0.5 and abs(means["Luck"]) < 0.15,
          "Chase rate and xChase+ repeat from year to year. Luck does not", means)
    claim(means["What pricing adds"] > 0.3 and both["xchase_plus_beyond_chase_rate_r"].min() > 0.2,
          "what is left repeats", means)

    leaving = table(results, "xchase/survivorship.csv", ["section", "measure", "sample", "statistic", "value", "first_season"])
    leaving = leaving[(leaving["section"] == "B attrition") & (leaving["sample"] == "all")
                      & (leaving["statistic"] == "count") & leaving["first_season"].notna()]
    first = leaving[leaving["measure"] == "first-season qualifiers"].set_index("first_season")["value"]
    again = leaving[leaving["measure"] == "fate: qualified"].set_index("first_season")["value"]
    if sorted(first.index) != seasons[:-1] or sorted(again.index) != seasons[:-1]:
        stop("survivorship.csv does not count the qualifiers of every season but the newest: rerun step 24")
    if list(again.sort_index()) != list(both.sort_values("first_season")["paired_hitters"]):
        stop("survivorship.csv and xchase_reliability.csv count different hitters: rerun step 24")
    return {"pairs": both, "measures": measures, "means": means, "dropped": 1 - again.sum() / first.sum()}


def read_payoff(results):
    """Step 16: the payoff of cutting a leak, and the two groups off the prediction."""

    name = "xchase/coaching/leak_backtest_summary.csv"
    summary = table(results, name, ["pair_kind", "measure", "test", "value", "se", "n_pairs", "n_hitters"])
    slope, cut, more = ("per 10-pt cut beyond expected", "group vs as expected: cut more than expected",
                        "group vs as expected: chased more than expected")
    found = {}
    for kind in ("season", "half"):
        def get(measure, test, column="value"):
            return float(one(summary, column, name, pair_kind=kind, measure=measure, test=test))
        found[kind] = {
            "pairs": int(get("offense_runs", slope, "n_pairs")),
            "payoff": (get("offense_runs", slope), get("offense_runs", slope, "se")),
            "woba": (get("woba_runs", slope), get("woba_runs", slope, "se")),
            "cut": (get("offense_runs", cut), get("offense_runs", cut, "se"), int(get("offense_runs", cut, "n_pairs"))),
            "more": (get("offense_runs", more), get("offense_runs", more, "se"), int(get("offense_runs", more, "n_pairs"))),
            "cut_woba": (get("woba_runs", cut), get("woba_runs", cut, "se")),
            "more_woba": (get("woba_runs", more), get("woba_runs", more, "se")),
            "leak": (get("leak_excess", "first period mean"), get("leak_excess", "second period mean")),
        }
        first, second = found[kind]["leak"]
        claim(0.4 <= second / first <= 0.6, "Leaks about halve on their own", f"{kind}: {first:.3f} to {second:.3f}")
    year, half = found["season"], found["half"]
    claim(all(f["more"][0] < -2 * f["more"][1] for f in (year, half)),
          "Hitters who chased more than predicted hit worse",
          f"chased more: season {year['more']}, half {half['more']}")
    claim(half["cut"][0] > 2 * half["cut"][1], "Cutting more went with better offense within a season", half["cut"])
    claim(abs(year["cut"][0]) < year["cut"][1], "but not from one season to the next", year["cut"])
    claim(all(2 * f["payoff"][1] < f["payoff"][0] < 5 for f in (year, half)), "runs of offense from one season to the next",
          f"season {year['payoff']}, half {half['payoff']}")
    claim(-year["more"][0] > 2 * year["cut"][0],      # a cut-more group that did worse only adds to it
          "season to season, it is mostly runs not lost",
          f"chased more {year['more']}, cut more {year['cut']}")
    claim(year["woba"][0] < year["payoff"][0], "By actual results (wOBA) it is weaker",
          f"wOBA {year['woba']}, xwOBA {year['payoff']}")
    clears = [(k, g) for k, f in found.items() for g in ("cut_woba", "more_woba") if abs(f[g][0]) > 2 * f[g][1]]
    claim(clears == [("half", "more_woba")] and half["more_woba"][0] < 0,
          "only the half-to-half loss for chasing more clears two standard errors", f"beyond 2 SE: {clears}")

    # The groups' cutoff, read off the pairs: the whole number of points that
    # separates "as expected" from the two other groups.
    pairs = table(results, "xchase/coaching/leak_backtest_pairs.csv", ["fix", "group"])
    inside = pairs["group"] == "as expected"
    low, high = 100 * pairs.loc[inside, "fix"].abs().max(), 100 * pairs.loc[~inside, "fix"].abs().min()
    whole = [c for c in range(1, 50) if low <= c <= high]
    if len(whole) != 1:
        stop(f"leak_backtest_pairs.csv: no single cutoff between the groups ({low:.2f} to {high:.2f} points)")
    found["cutoff"] = whole[0]
    return found


def read_limits(results):
    """Next season's offense, the targets waiting to be scored, and the check on strikes taken."""

    name = "xchase/offense_next_season.csv"
    ahead = table(results, name, ["seasons", "stat", "r_squared_without", "r_squared_with", "t_value"])
    without, with_it, t = (float(one(ahead, c, name, seasons="all pairs", stat="xChase+"))
                           for c in ("r_squared_without", "r_squared_with", "t_value"))
    claim(abs(t) < 2 and with_it - without < 0.01, "It does not improve a forecast of next season's offense", f"t = {t:.2f}")

    coaching = results / "xchase" / "coaching"
    seasons = sorted(int(p.stem[-4:]) for p in coaching.glob("leak_predictions_[0-9][0-9][0-9][0-9].csv"))
    waiting = [s for s in seasons if not (coaching / f"leak_scores_{s + 1}.csv").exists()]
    tested = [p.name for p in sorted(coaching.glob("leak_scores_summary_[0-9][0-9][0-9][0-9].csv"))
              if (pd.read_csv(p)["out_of_sample"] == "yes").any()]
    claim(len(waiting) == 1 and waiting[0] == seasons[-1] and not tested,
          "Its forecasts have not been tested on a new season yet",
          f"frozen seasons not scored: {waiting}; scored out of sample: {tested}")
    frozen_name = f"xchase/coaching/leak_predictions_{waiting[0]}.csv"
    frozen = table(results, frozen_name, ["row", "batter", "freeze_date"])
    if frozen["freeze_date"].nunique() != 1:
        stop(f"{frozen_name} carries more than one freeze date")
    # A hitter without a leak has a row in the file and no prediction.
    hitters = frozen.loc[frozen["row"].str.startswith("leak"), "batter"].nunique()

    # Step 20's verdict on the seasons that were frozen after the fact.
    verdicts = []
    for path in sorted(coaching.glob("leak_scores_summary_[0-9][0-9][0-9][0-9].csv")):
        scored_name = f"xchase/coaching/{path.name}"
        scores = table(results, scored_name, ["out_of_sample", "test", "value"])
        verdicts.append(float(one(scores, "value", scored_name, out_of_sample="no", test="pre-registered: verdict")))
    if len(verdicts) != len(seasons) - 1:
        stop(f"{len(seasons) - 1} earlier seasons have a frozen file and {len(verdicts)} have a verdict: rerun step 20")

    # Step 28 measures strikes taken. The page points to it once it is there.
    report = "xchase/strike_decisions/strike_decisions.md"
    return {"without": without, "with": with_it, "season": waiting[0], "hitters": hitters,
            "retro": (len(verdicts), int(sum(verdicts))),
            "date": str(frozen["freeze_date"].iloc[0]), "file": f"results/{frozen_name}",
            "strikes": report if (results / report).exists() else None}


# --------------------------------------------------
# DRAWING
# --------------------------------------------------

def n(value):
    """A coordinate: at most one decimal, so the file does not depend on the
    last digits of a float."""

    words = f"{value:.1f}".removesuffix(".0")
    return "0" if words == "-0" else words


def text(x, y, words, cls="", anchor="start"):
    return (f'<text x="{n(x)}" y="{n(y)}"' + (f' class="{cls}"' if cls else "")
            + (f' text-anchor="{anchor}"' if anchor != "start" else "") + f">{html.escape(words)}</text>")


def line(x1, y1, x2, y2, cls):
    return f'<line x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}" class="{cls}"/>'


def dot(x, y, r, cls, tip=None):
    return (f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" class="{cls}"'
            + (f' data-tip="{html.escape(tip)}"' if tip else "") + "/>")


def svg(size, width, height, label, parts):
    return (f'<svg class="{size}" viewBox="0 0 {n(width)} {n(height)}" role="img" aria-label="{html.escape(label)}">'
            + "".join(parts) + "</svg>")


def both_sizes(name, label, draw):
    """Both drawings of one chart. The one the style sheet hides is hidden
    from a screen reader too (display: none)."""

    drawings = []
    for size in ("wide", "narrow"):
        width, height, parts = draw(size == "wide")
        drawings.append(svg(size, width, height, label, parts))
    return (f'<div class="plot" data-name="{html.escape(name)}">\n' + "\n".join(drawings) + "\n</div>")


def bar(x, y, length, thick, cls, tip):
    """Square at the baseline, rounded at the data end."""

    r = min(4, length / 2)
    return (f'<path d="M{n(x)} {n(y)}h{n(length - r)}q{r:g} 0 {r:g} {r:g}v{n(thick - 2 * r)}q0 {r:g} -{r:g} {r:g}'
            f'h-{n(length - r)}z" class="{cls}" data-tip="{html.escape(tip)}"/>')


def data_table(summary, head, rows):
    cells = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in head)
    body = "\n".join('<tr><th scope="row">' + row[0] + "</th>" + "".join(f"<td>{html.escape(c)}</td>" for c in row[1:])
                     + "</tr>" for row in rows)
    return (f"<details><summary>{html.escape(summary)}</summary><div class=\"tablewrap\" tabindex=\"0\" role=\"region\" "
            f'aria-label="{html.escape(summary)}"><table>\n'
            f"<thead><tr>{cells}</tr></thead>\n<tbody>\n{body}\n</tbody></table></div></details>")


def draw_costs(found):
    pooled, dear, cheap = found["pooled"], found["dear"], found["cheap"]
    top = pooled["cost_per_chase"].max()

    def draw(wide):
        width, left, right, row, thick = (620, 44, 60, 25, 16) if wide else (340, 40, 52, 25, 15)
        parts, y = [], 4
        balls = None
        for r in pooled.itertuples():
            if balls is not None and r.balls != balls:
                y += 10                                  # a little air between 0, 1, 2 and 3 balls
            balls = r.balls
            loud = r.count_state in (dear["count_state"], cheap["count_state"])
            length = (width - left - right) * r.cost_per_chase / top
            middle = y + thick / 2 + 4.5
            parts.append(text(left - 12, middle, r.count_state, "num strong" if loud else "num", "end"))
            parts.append(bar(left, y, length, thick, "blue" if loud else "plain",
                             f"{r.cost_per_chase:.3f} runs|per chase on {r.count_state}|{r.chases:,} chases"))
            parts.append(text(left + length + 8, middle, f"{r.cost_per_chase:.3f}", "num strong" if loud else "num"))
            y += row
        height = y - row + thick + 4
        parts.append(line(left, 0, left, height, "base"))
        return width, height, parts

    label = (f"Bar chart of runs lost per chase in each of the {len(pooled)} counts. Lowest on {cheap['count_state']} at "
             f"{cheap['cost_per_chase']:.3f}, highest on {dear['count_state']} at {dear['cost_per_chase']:.3f}.")
    rows = [[r.count_state, f"{r.cost_per_chase:.3f}", f"\u00b1 {r.standard_error_by_hitter:.4f}", f"{r.chases:,}"]
            for r in pooled.itertuples()]
    return both_sizes("Runs lost per chase by count", label, draw), data_table(
        "The numbers in a table", ["Count", "Runs lost per chase", "Standard error", "Chases"], rows)


def place_labels(wanted, dots, width, height, size):
    """Where each name goes: beside, above or below its dot, wherever it
    covers the fewest dots and no other name. wanted: (x, y, words)."""

    placed = []
    for x, y, words in wanted:
        w, best = 0.68 * size * len(words), None
        for dx, dy, anchor in ((10, 4.5, "start"), (-10, 4.5, "end"), (0, -11, "middle"), (0, 21, "middle")):
            left = x + dx - {"start": 0, "end": w, "middle": w / 2}[anchor]
            box = (left, y + dy - size, left + w, y + dy + 3)
            over = sum(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for *_, b in placed)
            out = box[0] < 0 or box[2] > width or box[1] < 0 or box[3] > height
            covered = sum(box[0] - 3 < a < box[2] + 3 and box[1] - 3 < b < box[3] + 3 for a, b in dots)
            score = 1000 * (over + out) + covered
            if best is None or score < best[0]:
                best = (score, x + dx, y + dy, words, anchor, box)
        placed.append(best[1:])
    return placed


def draw_misses(found, season, average):
    now, slope, intercept = found["now"], found["slope"], found["intercept"]
    xs = (5 * np.floor(now["chase_rate"].min() / 5), 5 * np.ceil(now["chase_rate"].max() / 5))
    ys = (20 * np.floor(now["xchase_plus"].min() / 20), 20 * np.ceil(now["xchase_plus"].max() / 20))
    colored = {**{b: "blue" for b in found["above"]["batter"]}, **{b: "red" for b in found["below"]["batter"]}}
    best, worst = now.loc[now["xchase_plus"].idxmax()], now.loc[now["xchase_plus"].idxmin()]
    named = list(dict.fromkeys(list(found["above"].index) + list(found["below"].index) + [best.name, worst.name]))

    def draw(wide):
        width, height, left, right, top, foot = (620, 430, 36, 16, 24, 40) if wide else (340, 330, 32, 14, 24, 38)
        size = 13 if wide else 12

        def px(v):
            return left + (width - left - right) * (v - xs[0]) / (xs[1] - xs[0])

        def py(v):
            return top + (height - top - foot) * (ys[1] - v) / (ys[1] - ys[0])

        parts = [text(0, 11, f"xChase+ ({average} = league average)", "small")]
        for v in np.arange(ys[0], ys[1] + 1, 20):
            parts.append(line(left, py(v), width - right, py(v), "base" if v in (average, ys[0]) else "grid"))
            parts.append(text(left - 8, py(v) + 4, f"{v:.0f}", "small num", "end"))
        for v in np.arange(10 * np.ceil(xs[0] / 10), xs[1] + 1, 10):
            parts.append(text(px(v), height - foot + 17, f"{v:.0f}%", "small num", "middle"))
        parts.append(text(width - right, height - 5, "Chase rate", "small", "end"))
        ends = [np.clip(v, *xs) for v in sorted(((ys[1] - intercept) / slope, (ys[0] - intercept) / slope))]
        parts.append(line(px(ends[0]), py(intercept + slope * ends[0]), px(ends[1]), py(intercept + slope * ends[1]), "ref"))
        order = list(now.sort_values(["chase_rate", "batter"], kind="stable").index)
        for i in [i for i in order if i not in named] + [i for i in order if i in named]:
            r = now.loc[i]
            cls = colored.get(r["batter"], "plain")
            big = i in named
            parts.append(dot(px(r["chase_rate"]), py(r["xchase_plus"]), (5.5 if big else 4) if wide else (5 if big else 3),
                             cls + " ring" if big else cls,
                             f"{r['label']}|xChase+ {r['xchase_plus']:.0f} \u00b1 {r['xchase_plus_posterior_sd']:.0f}|"
                             f"chase rate {r['chase_rate']:.1f}%"))
        dots = [(px(a), py(b)) for a, b in zip(now["chase_rate"], now["xchase_plus"])]
        wanted = [(px(now.loc[i, "chase_rate"]), py(now.loc[i, "xchase_plus"]),
                   now.loc[i, "label"] if wide else now.loc[i, "label"].split(" ", 1)[-1]) for i in named]
        for x, y, words, anchor, _ in place_labels(wanted, dots, width, height - foot, size):
            parts.append(text(x, y, words, "strong halo", anchor))
        return width, height, parts

    label = (f"Scatter plot of xChase+ against chase rate for {len(now)} hitters in {season}. xChase+ falls as chase rate "
             f"rises. {found['high']['label']} and {found['low']['label']} chase at nearly the same rate and score "
             f"{found['high']['xchase_plus']:.0f} and {found['low']['xchase_plus']:.0f}.")
    rows = []
    for i in named:
        r = now.loc[i]
        rows.append([hitter_link(r["label"], season), f"{r['chase_rate']:.1f}%",
                     f"{r['xchase_plus']:.0f} \u00b1 {r['xchase_plus_posterior_sd']:.0f}",
                     f"{intercept + slope * r['chase_rate']:.0f}"])
    return both_sizes("xChase+ against chase rate", label, draw), data_table(
        "The named hitters in a table", ["Hitter", "Chase rate", "xChase+", "Predicted by chase rate"], rows)


def draw_repeats(found):
    pairs, means = found["pairs"], found["means"]
    measures = sorted(found["measures"], key=lambda m: -means[m[0]])
    low = min(0, np.floor(10 * min(pairs[c].min() for _, c in measures)) / 10)

    def draw(wide):
        width, left, right, row, top = (620, 150, 50, 46, 8) if wide else (340, 8, 44, 52, 22)

        def px(v):
            return left + (width - left - right) * (v - low) / (1 - low)

        height = top + row * len(measures) + 22
        floor = top + row * len(measures) - 6
        parts = [line(px(v), 0 if wide else 8, px(v), floor, "base" if v == 0 else "grid") for v in (0, 0.5, 1)]
        parts += [text(px(v), floor + 17, f"{v:g}", "small num", "middle") for v in (0, 0.5, 1)]
        for k, (label, column) in enumerate(measures):
            y = top + row * k + (row / 2 - 4 if wide else 14)
            mean = means[label]
            parts.append(text(0, y + 4.5, label, "strong") if wide else text(px(low), y - 13, label, "strong halo"))
            parts.append(line(px(0), y, px(mean), y, "stem"))
            for r in pairs.itertuples():
                value = getattr(r, column)
                parts.append(dot(px(value), y, 4, "blue band", f"{minus(value)}|{label}, {r.first_season} to "
                                 f"{r.second_season}|{r.paired_hitters} hitters"))
            parts.append(dot(px(mean), y, 6.5, "blue ring", f"{minus(mean)}|{label}, mean of {len(pairs)} pairs"))
            parts.append(text(width, y + 4.5, minus(mean), "strong num", "end"))
        return width, height, parts

    label = "Dot plot of year-to-year correlations. " + ", ".join(f"{m} {minus(means[m])}" for m, _ in measures) + "."
    head = ["Measure"] + [f"{r.first_season} to {r.second_season}" for r in pairs.itertuples()] + ["Mean"]
    rows = [[m] + [minus(v) for v in pairs[c]] + [minus(means[m])] for m, c in measures]
    return both_sizes("Year-to-year correlations", label, draw), data_table("Each pair of seasons in a table", head, rows)


PERIODS = (("season", "One season to the next"), ("half", "First half to second half"))
GROUPS = (("cut", "Cut more", "blue"), ("more", "Chased more", "red"))


def plus_minus(pair):
    return f"{signed(pair[0])} \u00b1 {pair[1]:.1f}"


def draw_payoff(found):
    reach = max(abs(found[k][g][0]) + found[k][g][1] for k, _ in PERIODS for g, *_ in GROUPS)
    end = float(np.ceil(reach + 0.3))

    def draw(wide):
        width, left, right, row, top = (620, 120, 92, 30, 2) if wide else (340, 92, 78, 30, 2)

        def px(v):
            return left + (width - left - right) * (v + end) / (2 * end)

        parts, y, body = [], top, []
        for kind, title in PERIODS:
            body.append(text(0, y + 13, f"{title} ({found[kind]['pairs']:,} pairs)", "strong halo"))
            y += 24
            for group, name, cls in GROUPS:
                value, se, count = found[kind][group]
                m = y + row / 2
                body.append(text(0, m + 4.5, name))
                body.append(f'<rect x="{n(px(value - se))}" y="{n(m - 6)}" width="{n(px(value + se) - px(value - se))}" '
                            f'height="12" rx="4" class="{cls} band"/>')
                body.append(dot(px(value), m, 6, f"{cls} ring", f"{plus_minus((value, se))} runs|{name} than predicted, "
                                f"{title.lower()}|{count} pairs"))
                body.append(text(width, m + 4.5, plus_minus((value, se)), "strong num", "end"))
                y += row
            y += 10
        floor = y - 4
        ticks = [v for v in range(-int(end), int(end) + 1) if v % 2 == 0 and abs(v) < end]
        parts += [line(px(v), 24, px(v), floor, "base" if v == 0 else "grid") for v in ticks]
        parts += body
        parts += [text(px(v), floor + 16, signed(v, 0), "small num", "middle") for v in ticks]
        parts.append(text(px(0), floor + 33, f"runs per {PER_PA} plate appearances", "small", "middle"))
        return width, floor + 38, parts

    label = "Offense against hitters who chased as predicted. " + " ".join(
        f"{title}: {name.lower()} than predicted {plus_minus(found[kind][group])} runs."
        for kind, title in PERIODS for group, name, _ in GROUPS)
    rows = []
    for kind, title in PERIODS:
        rows.append([f"{title}: each {PER_POINTS}-point cut", plus_minus(found[kind]["payoff"]),
                     plus_minus(found[kind]["woba"]), f"{found[kind]['pairs']:,}"])
        for group, name, _ in GROUPS:
            rows.append([f"{title}: {name.lower()} than predicted", plus_minus(found[kind][group]),
                         plus_minus(found[kind][f"{group}_woba"]),
                         f"{found[kind][group][2]:,}"])
    return both_sizes("Offense by group", label, draw), data_table(
        "The numbers in a table", ["Change", "Runs (xwOBA)", "Runs (wOBA)", "Pairs"], rows)


# --------------------------------------------------
# THE PAGE
# --------------------------------------------------

def hitter_link(name, season):
    return f'<a href="../player_cards/{season}/index.html#{slug(name)}">{html.escape(name)}</a>'


def fill(template, values):
    """Every slot a value and every value a slot."""

    slots = set(SLOT.findall(template))
    if slots != set(values):
        stop(f"slots with no value: {sorted(slots - set(values))}; values with no slot: {sorted(set(values) - slots)}")
    page = SLOT.sub(lambda m: str(values[m.group(1)]), template)
    if "nan" in re.findall(r"[a-z]+", re.sub(r"<[^>]+>", " ", page)):
        stop("a number on the page is not a number")
    return page


def newest_card_season(results):
    seasons = sorted(int(p.parent.name) for p in (results / "xchase" / "player_cards").glob("[0-9][0-9][0-9][0-9]/index.html"))
    if not seasons:
        stop("no season has a card page (player_cards/<season>/index.html): run step 22")
    return seasons[-1]


def read_adds(results, newest):
    """Step 34's numbers: how much of the score is chase rate, what is left,
    the leaks with overall chasing held fixed, and how loose the ranks are."""

    name = "xchase/what_it_adds/what_it_adds.csv"
    data = table(results, name, ["measure", "season", "value"])
    data["season"] = data["season"].astype(str)
    everywhere = lambda measure, column="value": one(data, column, name, measure=measure, season="all")  # noqa: E731
    alike = data[data["measure"] == "share of Choices chase rate explains (R2)"]["value"]
    if alike.empty:
        stop(f"{name} does not say how much of Choices chase rate explains: run step 34")
    claim(alike.min() > 0.8, "Most of it is chase rate", f"{alike.min():.2f} at the lowest")
    behind = everywhere("Choices less chase rate, 95% low"), everywhere("Choices less chase rate, 95% high")
    claim(behind[1] < 0.02, "Choices does not go with offense any better than chase rate does", f"up to {behind[1]:+.3f}")
    pair = lambda measure: (everywhere(measure), everywhere(measure, "se"))  # noqa: E731
    plain = pair("season to season: runs per 10-point leak cut, as step 16 measures it")
    alone, half = (pair(f"{kind}: runs per 10-point leak cut, far-off chasing overall held fixed")
                   for kind in ("season to season", "first half to second"))
    overall = pair("season to season: runs per 3-point cut in far-off chase rate overall")
    claim(plain[0] > 2 * plain[1] and abs(alone[0]) < 2 * alone[1] and abs(half[0]) < 2 * half[1],
          "What the test shows is about chasing overall, not one exact spot", f"{plain}, {alone}, {half}")
    claim(overall[0] > 2 * overall[1], "cut in far-off chasing overall, about what", f"{overall}")
    # every way step 34 splits it by direction: as measured, against the league's own change, steady seasons, half to half
    ways = lambda way: data[data["measure"].str.contains(f"runs per 3-point {way}", regex=False)]  # noqa: E731
    rise, less = ways("rise, hitters who chased more"), ways("cut, hitters who chased less")
    claim(len(rise) == len(less) == 5 and (rise["value"] < -2 * rise["se"]).all() and rise["value"].between(-4.6, -3.5).all(),
          "rise went with about \u22124 runs of expected offense in all five versions", f"{list(rise['value'])}")
    claim(less["value"].min() > 0.5 and less["value"].max() < 3.5 and less["value"].max() - less["value"].min() > 1,
          "so the size of that gain is not settled", f"{list(less['value'])}")
    claim((less["value"] < 2 * less["se"]).sum() == 2, "The smallest of those are not clearly above zero", f"{list(less['se'])}")
    by_season = less[less["measure"].str.startswith("season")]["value"]
    by_half = less[less["measure"].str.startswith("first half")]["value"]
    claim((by_half.round() == by_half.round().iloc[0]).all(), "from the first half to the second", f"{list(by_half)}")
    results = {way: data[data["measure"].str.contains(f"by results (wOBA), a 3-point {way}", regex=False)]["value"]
               for way in ("rise", "cut")}
    claim(len(results["rise"]) == len(results["cut"]) == 5 and results["rise"].abs().max() < rise["value"].abs().max()
          and results["cut"].max() < less["value"].max(), "By actual results both are smaller", f"{results}")
    moves = everywhere("year-to-year change in far-off chase rate (SD, points)")
    claim(2.5 <= moves < 3.5, "about what a hitter's rate changes by from year to year", f"{moves:.1f}")
    words = lambda p: f"{signed(p[0])} \u00b1 {p[1]:.1f}"  # noqa: E731
    return {
        "choices_low": percent(alike.min()), "choices_high": percent(alike.max()),
        "r_left": minus(everywhere("what is left after chase rate and misses per chase, one season to the next (r)")),
        "season_plain": words(plain), "alone_season": words(alone), "alone_half": words(half),
        "overall_season": words(overall), "cut_points": 3,
        "rise_about": f"\u2212{abs(round(rise['value'].mean())):.0f}", "gain_low": f"+{less['value'].min():.1f}",
        "gain_season_high": f"+{by_season.max():.1f}", "gain_half": f"+{by_half.mean():.0f}",
        "rise_results": f"{signed(results['rise'].max())} to {signed(results['rise'].min())}",
        "cut_results": f"{signed(results['cut'].min())} to {signed(results['cut'].max())}", "alone_season_big": big(alone), "alone_half_big": big(half),
        "interval": "95%",
        "rank_places": f"{one(data, 'value', name, measure='places in a hitter\'s 95% range of ranks (median)', season=str(newest)):.0f}",
    }


def values(results=RESULTS_DIR):
    """{slot: what goes in it}."""

    scale = table(results, "xchase/chase_plus_league_scale.csv", ["game_year", "league_average_xchase_plus"])
    average = scale["league_average_xchase_plus"].iloc[0]
    if (scale["league_average_xchase_plus"] - average).abs().max() > 1e-6:
        stop("chase_plus_league_scale.csv: the league average is not the same in every season")
    seasons = sorted(int(y) for y in scale["game_year"])
    newest = newest_card_season(results)
    if seasons[-1] != newest:
        stop(f"the newest card page is {newest} and the newest leaderboard is {seasons[-1]}: run step 22")

    costs, misses = read_costs(results, seasons), read_misses(results, seasons)
    repeats, payoff, limits = read_repeats(results, seasons), read_payoff(results), read_limits(results)
    adds = read_adds(results, newest)
    chart_cost, table_cost = draw_costs(costs)
    chart_misses, table_misses = draw_misses(misses, newest, round(average))
    chart_repeats, table_repeats = draw_repeats(repeats)
    chart_payoff, table_payoff = draw_payoff(payoff)

    dear, cheap, high, low = costs["dear"], costs["cheap"], misses["high"], misses["low"]
    means, paired = repeats["means"], repeats["pairs"]["paired_hitters"]
    year, half = payoff["season"], payoff["half"]
    strikes = ""
    if limits["strikes"]:
        strikes = (f' <a href="{REPO}/blob/main/results/{limits["strikes"]}">A separate report</a> '
                   "prices those.")
    return {
        "first_season": seasons[0], "newest_season": newest, "average": round(average),
        "roster_href": f"../player_cards/{newest}/index.html", "readme_href": README_HREF,
        # what a chase costs
        "dear_count": dear["count_state"], "cheap_count": cheap["count_state"],
        "dear_cost": f"{dear['cost_per_chase']:.3f}", "cheap_cost": f"{cheap['cost_per_chase']:.3f}",
        "cost_ratio": f"{dear['cost_per_chase'] / cheap['cost_per_chase']:.1f}",
        "ratio_low": f"{costs['ratios'].min():.1f}", "ratio_high": f"{costs['ratios'].max():.1f}",
        "all_chases": f"{costs['pooled']['chases'].sum():,}",
        "chart_cost": chart_cost, "table_cost": table_cost,
        # what chase rate misses
        "pair_gap": f"{misses['gap']:.0f}",
        "pair_high": hitter_link(high["label"], newest), "pair_low": hitter_link(low["label"], newest),
        "pair_high_rate": f"{high['chase_rate']:.1f}%", "pair_low_rate": f"{low['chase_rate']:.1f}%",
        "pair_high_x": f"{high['xchase_plus']:.0f}", "pair_low_x": f"{low['xchase_plus']:.0f}",
        "share_low": percent(min(misses["shares"].values())), "share_high": percent(max(misses["shares"].values())),
        "share_newest": percent(misses["shares"][newest]), "typical_sd": f"{misses['sd']:.0f}",
        "qualified": len(misses["now"]), "chart_misses": chart_misses, "table_misses": table_misses,
        # what repeats
        "r_chase_rate": minus(means["Chase rate"]), "r_xchase": minus(means["xChase+"]),
        "r_beyond": minus(means["What pricing adds"]), "r_chase_plus": minus(means["Chase+"]),
        "r_luck": minus(means["Luck"]), "drop_share": percent(repeats["dropped"]), "pair_count": len(paired),
        "pair_hitters_low": int(paired.min()), "pair_hitters_high": int(paired.max()),
        "chart_repeats": chart_repeats, "table_repeats": table_repeats,
        # does cutting a leak pay
        "per_pa": PER_PA, "per_points": PER_POINTS, "cutoff": payoff["cutoff"],
        "leak_first": f"{100 * year['leak'][0]:.0f}", "leak_second": f"{100 * year['leak'][1]:.0f}",
        "season_more": plus_minus(year["more"]), "season_cut": plus_minus(year["cut"]),
        "season_woba": plus_minus(year["woba"]),
        "half_more": plus_minus(half["more"]), "half_cut": plus_minus(half["cut"]),
        "half_more_woba": plus_minus(half["more_woba"]),
        **adds, "related_href": f"{REPO}#what-others-have-done",
        "split_href": f"{REPO}/blob/main/results/xchase/what_it_adds/what_it_adds.md",
        "season_payoff": big(year["payoff"]), "half_payoff": big(half["payoff"]),
        "chart_payoff": chart_payoff, "table_payoff": table_payoff,
        # what it does not do
        "strikes_taken": strikes,
        "next_without": percent(limits["without"], 1), "next_with": percent(limits["with"], 1),
        "frozen_season": limits["season"], "scored_season": limits["season"] + 1, "frozen_hitters": limits["hitters"],
        "retro_seasons": limits["retro"][0], "retro_passed": limits["retro"][1],
        "frozen_date": long_date(limits["date"]), "frozen_href": f"{REPO}/blob/main/{limits['file']}",
    }


def big(pair):
    return f"{signed(pair[0])} <small>\u00b1 {pair[1]:.1f}</small>"


def build(results=RESULTS_DIR, template=TEMPLATE_FILE):
    return fill(template.read_text(encoding="utf-8"), values(results))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the findings page from the committed results.")
    parser.add_argument("--check", action="store_true",
                        help="write nothing; exit 1 when the page on disk is not what a rebuild gives")
    args = parser.parse_args(argv)
    page = build()
    name = OUTPUT_FILE.relative_to(PROJECT_DIR)
    same = OUTPUT_FILE.exists() and OUTPUT_FILE.read_text(encoding="utf-8") == page
    if args.check:
        print(f"{name} is " + ("what a rebuild gives" if same else "STALE: run scripts/32_build_findings_page.py"))
        return 0 if same else 1
    if not same:
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(OUTPUT_FILE, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(page)
    print(f"{name}: {len(page.encode('utf-8')) / 1024:.0f} KB, " + ("unchanged" if same else "written"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
