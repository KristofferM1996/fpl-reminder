"""Saves the small part of FPL's data that the web page needs: clubs, two gameweeks and eleven popular players.

The eleven are the most selected players in a 4-4-2 with at most three from one club. It is not my own team.
"""

import json
import urllib.request
from collections import Counter
from pathlib import Path

API = "https://fantasy.premierleague.com/api/"
OUT = Path(__file__).parents[1] / "demo_site" / "fpl.json"


def get(path):
    request = urllib.request.Request(API + path, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def main():
    fpl = get("bootstrap-static/")
    first = next((event["id"] for event in fpl["events"] if event["is_next"]), None)
    if first is None:
        raise SystemExit("FPL has no next gameweek now. The saved copy is not changed.")
    places, clubs, players = Counter({1: 1, 2: 4, 3: 4, 4: 2}), Counter(), []
    for player in sorted(fpl["elements"], key=lambda p: -float(p["selected_by_percent"])):
        if places[player["element_type"]] and clubs[player["team"]] < 3:
            places[player["element_type"]] -= 1
            clubs[player["team"]] += 1
            players.append({key: player[key] for key in ("id", "web_name", "team", "team_code", "element_type")})
    # Only one in the last gameweek.
    gameweeks = [event["id"] for event in fpl["events"] if event["id"] in (first, first + 1)]
    data = {
        "events": [{key: event[key] for key in ("id", "name", "deadline_time")}
                   for event in fpl["events"] if event["id"] in gameweeks],
        "teams": [{key: team[key] for key in ("id", "code", "name")} for team in fpl["teams"]],
        "elements": sorted(players, key=lambda player: player["element_type"]),
        "fixtures": {str(week): [{key: game[key] for key in ("team_h", "team_a", "kickoff_time")}
                                 for game in get(f"fixtures/?event={week}")] for week in gameweeks},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
