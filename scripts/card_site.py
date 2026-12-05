"""
The card site's season folders. Step 17 writes one page per season into
results/xchase/player_cards/<season>/ and uses three small things:

  built_seasons(page)        the seasons that already have that page
  write_seasons_js()         player_cards/seasons.js, the list every
                             season's page reads for its season switcher
  write_redirect(page)       player_cards/<page>, which sends the old
                             address to the newest season's page, keeping
                             the hitter in the URL hash and any query
  write_roster_redirect()    the roster's old page, teams.html, sent into
                             the page's roster view with its ?team= kept
  write_root_redirect()      the project's index.html, the site's front
                             door, sent to the newest season's page, which
                             opens on the roster
"""

import re
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
CARDS_DIR = PROJECT_DIR / "results" / "xchase" / "player_cards"
SEASON_RE = re.compile(r"^\d{4}$")


def built_seasons(page):
    """Seasons with player_cards/<season>/<page> on disk, oldest first."""
    return sorted(int(d.name) for d in CARDS_DIR.iterdir()
                  if d.is_dir() and SEASON_RE.match(d.name) and (d / page).exists())


def write_seasons_js(*extra):
    """Every season with a cards page, plus any given (the one being
    built, whose page may not be written yet)."""
    seasons = sorted(set(built_seasons("index.html")) | set(extra))
    (CARDS_DIR / "seasons.js").write_text(
        "// Written by step 17: the seasons with a page in this folder.\n"
        f"window.CHASE_SEASONS = {seasons};\n", encoding="utf-8")
    return seasons


def write_redirect(page, season, title):
    """player_cards/<page> -> <season>/<page>, hash and query kept."""
    target = f"{season}/{page}"
    (CARDS_DIR / page).write_text(encoding="utf-8", data=f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<title>{title}</title>
<script>location.replace("{target}" + location.search + location.hash);</script>
<meta http-equiv="refresh" content="0; url={target}">
<p style="font-family: system-ui, sans-serif; padding: 24px">One page per season now.
The newest is <a href="{target}">{target}</a>; the season switcher is on the page.</p>
</html>
""")


def write_root_redirect(season):
    """The project root's index.html (GitHub Pages serves it at the site's
    address) -> the newest season's page, hash and query kept; the page
    opens on the roster, the front page, so a reader lands on every
    hitter without a click. Without JavaScript, the links."""
    target = f"results/xchase/player_cards/{season}/index.html"
    (PROJECT_DIR / "index.html").write_text(encoding="utf-8", data=f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Chase Value: xChase+ and the decision cards</title>
<script>location.replace("{target}" + location.search + location.hash);</script>
<meta http-equiv="refresh" content="0; url={target}">
<style>
body {{ margin: 0; padding: 40px 16px; font-family: "Avenir Next", "Nunito Sans", system-ui, -apple-system, "Segoe UI", sans-serif; line-height: 1.5; }}
main {{ max-width: 720px; margin: 0 auto; display: grid; gap: 14px; }}
h1 {{ margin: 0; font-size: 26px; }}
p {{ margin: 0; }}
</style>
<main>
  <h1>Chase Value: xChase+ and the decision cards</h1>
  <p>By Samuel Sullivan · <a href="https://www.linkedin.com/in/SamuelOttoSullivan">LinkedIn</a></p>
  <p>Chase rate counts how often a hitter swings at pitches outside the zone and treats every one as the same mistake. This project prices every chase in runs with Statcast data, ranks every qualified hitter, and turns the number into a one-pitch plan a coach can hand to a player.</p>
  <p>Opening <a href="{target}">the roster and the decision cards, {season}</a> (every season since 2021 is on the page's season switcher). Also: <a href="https://github.com/samuelosullivan6-rgb/ChasePlus#readme">the method and the evidence</a> and <a href="https://github.com/samuelosullivan6-rgb/ChasePlus/blob/main/results/xchase/noted_players/README.md">the noted hitters' printable cards</a>.</p>
</main>
</html>
""")


def write_roster_redirect(path, target):
    """<path> -> <target>#roster, or #roster/<TEAM> when the old address
    carried ?team=<team>. The roster was its own page, teams.html, until
    October 2026; it is a view of the cards page now."""
    path.write_text(encoding="utf-8", data=f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<title>Chase Decision Cards</title>
<script>
var team = new URLSearchParams(location.search).get("team");
location.replace("{target}#roster" + (team ? "/" + encodeURIComponent(team.trim().toUpperCase()) : ""));
</script>
<meta http-equiv="refresh" content="0; url={target}#roster">
<p style="font-family: system-ui, sans-serif; padding: 24px">The roster is a view of the cards page now:
<a href="{target}#roster">{target}#roster</a>. The team filter and the season switcher are on the page.</p>
</html>
""")
