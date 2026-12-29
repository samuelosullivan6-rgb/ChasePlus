"""
Rewrite the committed card pages with the current words and template,
without the pitch data (results/ only, no data/ and no scipy).

Step 22 is the real build: it needs the raw Statcast files, and it is
what to run when a number changes. When only the wording, the page
template or a rule about how sure a card is has changed, this does the
same job from what the pages already store:

  - every card's sentences are written again by step 17's own functions
    (tests/wording_fixtures.py loads them without running step 17) and
    checked by plan_checks.py
  - each score gets its error, the ranks it is good for and the runs it
    is made of, from the committed leaderboards, and each leak whether it
    stands clear of noise (step 17's is_clear)
  - the pages, the two CSVs per season, the noted write-up, the site's
    front door and the build stamp are written again

No stored number changes: the run stops if one would. pitches.bin is
only read. Usage:

    python scripts/refresh_pages.py           # every season
    python scripts/refresh_pages.py --check   # say what would change, write nothing

A pitch that joins a plan needs its split by the pitcher's hand, which
step 17 takes from the raw pitches. hand_split works it out from the
page's own numbers and pitches.bin, and stops where they don't settle it.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import card_site
import card_surfaces
import coach_notes
import plan_checks

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "tests"))
import wording_fixtures  # noqa: E402

XCHASE = PROJECT_DIR / "results" / "xchase"
CARDS = XCHASE / "player_cards"
TEMPLATES = PROJECT_DIR / "scripts" / "templates"
PAYLOAD = re.compile(r'<script type="application/json" id="card-data">(.*?)</script>', re.S)
# what this script may write on a card; anything else that differs stops the run
WORDS = {"plan_items", "plan", "start_with", "target_text", "target_beat", "target_parts", "chase_note",
         "strike_caution", "sd", "rank_range", "runs_saved", "coach_note", "note_start"}

parser = argparse.ArgumentParser(description="Rewrite the card pages' words from the committed pages.")
parser.add_argument("--check", action="store_true", help="say what would change and write nothing")
args = parser.parse_args()
w = wording_fixtures.step17()


def numbers(card):
    """A card without its words: what a refresh must leave alone."""

    kept = {k: v for k, v in card.items() if k not in WORDS}
    kept["leaks"] = {h: [{k: v for k, v in lk.items() if k not in ("phrase", "clear", "tag")} for lk in view]
                     for h, view in card["leaks"].items()}
    if kept.get("strikes"):
        kept["strikes"] = {k: v for k, v in kept["strikes"].items() if k != "line"}
    return kept


RECORD = np.dtype([("x", "<i2"), ("z", "<i2"), ("flags", "u1"), ("e_all", "u1"),      # step 17's
                   ("e_match", "u1"), ("w_all", "u1"), ("w_match", "u1")])
UNSURE = 0.4                    # an estimated count this far from a whole number is not settled


def hand_split(card, lk, pitches):
    """A leak's pitches from right- and left-handers, as step 17's hand_counts gives them.

    The leak stores what share of its pitches, extra chases and cost came
    from right-handers, which leaves one unknown: how many of its chases did.
    That is on the hand's own leak list, or counted in pitches.bin (whose
    locations are rounded to a hundredth of a foot, so it is used only when
    its totals are the leak's), or the extra chases plus the league's rate on
    those pitches, rounded to a whole chase. Of the 2,486 plan lines step 17 split
    from the raw pitches (2021 to 2026), it gives the same chases on 2,484
    and stops on the other two."""

    n, chases = lk["pitches"], lk["chases"]
    right = round(lk["share_rhp"] * n)
    left = n - right
    extra = lk["extra_rhp"] * lk["extra_chases"]
    cell = (lk["count_group"], lk["pitch_group"], lk["region"])
    listed = {h: next((q["chases"] for q in card["leaks"][h] or [] if w.leak_cell(q) == cell), None) for h in "RL"}
    if right == 0 or left == 0:
        from_right = chases if right else 0
    elif listed["R"] is not None:
        from_right = listed["R"]
    elif listed["L"] is not None:
        from_right = chases - listed["L"]
    else:
        own = pitches[card["off"]:card["off"] + card["n"]]
        flags, (low, high) = own["flags"], card["zone"]
        x = np.where(flags >> 7 & 1, -own["x"], own["x"]) / 100
        here = ((flags >> 3 & 3 == w.COUNT_GROUPS.index(cell[0])) & (flags >> 5 & 3 == w.PITCH_GROUPS.index(cell[1]))
                & (card_surfaces.zone_region(x, own["z"] / 100 - low, high - low) == cell[2]))
        swung, rhp, league = flags & 1 == 1, flags >> 2 & 1 == 1, own["e_match"] / 255
        if ((here & rhp).sum(), (here & ~rhp).sum(), (here & swung).sum()) == (right, left, chases):
            from_right = int((here & rhp & swung).sum())
        else:
            mean = lambda side: league[here & side].mean() if (here & side).any() else league[here].mean()  # noqa: E731
            guess = (extra + right * mean(rhp) if right <= left
                     else chases - (lk["extra_chases"] - extra) - left * mean(~rhp))
            from_right = round(guess)
            if abs(guess - from_right) > UNSURE:
                raise SystemExit(f"{card['name']}: the page doesn't settle how many chases of {lk['phrase']} came "
                                 "against right-handers; run step 22 instead.")

    def side(count, hit, more, cost):
        return {"pitches": count, "chases": hit, "rate": hit / count if count else None,
                "league": min(max((hit - more) / count, 0.0), 1.0) if count else None, "choices": cost}

    cost = lk["cost_rhp"] * lk["choices"]
    return {"R": side(right, from_right, extra, cost),
            "L": side(left, chases - from_right, lk["extra_chases"] - extra, lk["choices"] - cost)}


def refreshed(card, sure, pitches):
    """One card, written again, its keys in step 17's order."""

    if card["noted"]:
        _, note, start = coach_notes.NOTED[card["name"]]
        card = {**card, "coach_note": note, "note_start": list(start)}
    new = wording_fixtures.regenerate(card)
    old = {tuple(it["cell"]) for it in card["plan_items"] if it["kind"] == "pitch"}
    for it in new["plan_items"]:
        if it["kind"] == "pitch" and tuple(it["cell"]) not in old:
            it["by_hand"] = hand_split(card, card["leaks"]["all"][it["n"] - 1], pitches)
    for view in new["leaks"].values():
        for lk in view:
            lk["clear"], lk["tag"] = w.is_clear(lk), w.leak_tag(lk)
    for key in ("sd", "rank_range", "runs_saved"):
        new.pop(key, None)
    out = {}
    for key, value in new.items():
        out[key] = value
        if key == "xchase_plus":
            out.update(sure)
    return w.to_json_safe(out)


def refresh_csv(path, players, order):
    """The words and the new columns of a season's CSV, every other cell as it was."""

    table = pd.read_csv(path, dtype=str, keep_default_na=False).set_index("batter", drop=False)
    new = pd.DataFrame([{
        "batter": str(p["id"]), "xchase_plus_sd": f"{round(p['sd'], 1)}",
        "rank_low": str(p["rank_range"][0]), "rank_high": str(p["rank_range"][1]),
        "leaks_clear_of_noise": str(sum(lk["clear"] for lk in p["leaks"]["all"])),
        "target_text": p["target_text"] or "", "start_with": p["start_with"], "plan": " ".join(p["plan"]),
    } for p in players]).set_index("batter")
    if set(new.index) != set(table["batter"]):
        raise SystemExit(f"{path.name} and its page do not list the same hitters.")
    for column in new:
        table[column] = new[column]
    columns = [c for c in table if c not in ("xchase_plus_sd", "rank_low", "rank_high", "leaks_clear_of_noise")]
    columns.insert(columns.index("xchase_plus") + 1, "xchase_plus_sd")
    at = columns.index("xchase_plus_rank") if order else columns.index("xchase_plus_sd")
    columns[at + 1:at + 1] = ["rank_low", "rank_high"]
    columns.insert(columns.index("top_leak_runs") + 1, "leaks_clear_of_noise")
    table = table[columns]
    if order:
        table = table.sort_values("xchase_plus_rank", key=lambda c: c.astype(int), kind="stable")
    return table.to_csv(index=False)


changed = []


def write(path, text):
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old == text:
        return
    changed.append(path.relative_to(PROJECT_DIR).as_posix())
    if not args.check:
        path.write_text(text, encoding="utf-8")


template = (TEMPLATES / "player_cards.html").read_text(encoding="utf-8").replace(
    "/*__CARD_MATH__*/", (TEMPLATES / "card_surfaces.js").read_text(encoding="utf-8"))
seasons = card_site.built_seasons("index.html")
noted = None
for season in seasons:
    page = CARDS / str(season) / "index.html"
    data = json.loads(PAYLOAD.search(page.read_text(encoding="utf-8")).group(1).replace("<\\/", "</"))
    board = pd.read_csv(XCHASE / f"xchase_leaderboard_{season}.csv")
    saved = pd.read_csv(XCHASE / f"chase_cost_leaderboard_{season}.csv").set_index("batter")["runs_saved_shrunk"]
    scores, sds = list(board["xchase_plus"]), list(board["xchase_plus_posterior_sd"])
    place = {int(b): i for i, b in enumerate(board["batter"])}
    pitches = np.fromfile(page.parent / data["pitchFile"], dtype=RECORD)
    players = []
    for card in data["players"]:
        i = place[card["id"]]
        if abs(scores[i] - card["xchase_plus"]) > 6e-5:
            raise SystemExit(f"{card['name']}, {season}: the page and the leaderboard have different scores.")
        new = refreshed(card, {"sd": sds[i], "rank_range": w.rank_range(scores, sds, i),
                               "runs_saved": float(saved[card["id"]])}, pitches)
        if numbers(new) != numbers(card):
            raise SystemExit(f"{card['name']}, {season}: a stored number would change; run step 22 instead.")
        players.append(new)
    plan_checks.check(players)
    data["players"] = players
    data.update(w.page_words(season, len(players), bool(data["strikeNote"])))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    write(page, template.replace("/*__DATA__*/", payload))
    write(CARDS / f"player_cards_{season}.csv", refresh_csv(CARDS / f"player_cards_{season}.csv", players, False))
    write(CARDS / f"team_view_{season}.csv", refresh_csv(CARDS / f"team_view_{season}.csv", players, True))
    if season == w.NOTED_SEASON:
        noted = players
    print(f"  {season}: {len(players)} cards")

if noted:
    finding = w.backtest_finding(pd.read_csv(XCHASE / "coaching" / "leak_backtest_summary.csv"))
    folder = XCHASE / "noted_players"
    before = (folder / "README.md").read_text(encoding="utf-8")
    w.__dict__.update(card_site=card_site, EVIDENCE_DETAIL=w.evidence_detail(finding), SEASON=w.NOTED_SEASON,
                      NOTED_DIR=folder, players=noted)
    w.write_noted_report()
    after = (folder / "README.md").read_text(encoding="utf-8")
    (folder / "README.md").write_text(before, encoding="utf-8")
    write(folder / "README.md", after)

if not args.check:
    card_site.write_root_redirect(max(seasons))
    # the pages are step 17's, so the stamp lists step 17's source
    step_17 = wording_fixtures.STEP_17
    old = card_site.read_build_js().get("seasons", {})
    paths = [p for p in card_site.source_files(step_17) if not p.endswith("refresh_pages.py")]
    for season in seasons:
        entry = card_site.write_build_js(season, model_run=old.get(str(season), {}).get("model_run"), paths=paths)
    print(f"  stamp: {card_site.describe_build(entry)}")
print(f"{'Would change' if args.check else 'Changed'} {len(changed)} files" + (": " + ", ".join(changed) if changed else ""))
