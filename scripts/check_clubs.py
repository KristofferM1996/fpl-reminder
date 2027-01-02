"""Checks that every club in FPL has colours in the app and a picture for the email.

It runs every week in GitHub Actions, and fails when a promoted club is missing.
"""

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from demo_site.playground import kits  # noqa: E402


def missing(teams, colours, pictures):
    """Returns what to do for each club that is not complete."""
    todo = []
    for team in teams:
        if team["name"] not in colours:
            line = f'{{Club: "{team["name"]}", Body: "#8a8f8b", Sleeves: "#8a8f8b", Stripes: "none"}},'
            todo.append(f"Add to Kits in app/screen.yaml, with the right colours: {line}")
        if team["code"] not in pictures:
            todo.append(f"Run scripts/save_fpl.py and scripts/make_pictures.py for {team['name']} ({team['code']}.png)")
    return todo


def main():
    url = "https://fantasy.premierleague.com/api/bootstrap-static/"
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as answer:
            teams = json.load(answer)["teams"]
    except (OSError, ValueError) as error:
        print(f"::warning::FPL did not answer, so the clubs were not checked: {error}")
        return
    pictures = {int(path.stem) for path in (ROOT / "site" / "shirts").glob("*.png")}
    if todo := missing(teams, kits(), pictures):
        raise SystemExit("\n".join(todo))
    print(f"All {len(teams)} clubs have colours and a picture")


if __name__ == "__main__":
    main()
