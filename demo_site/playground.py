"""Connects the web page to the real flows. It runs in the visitor's browser with Pyodide.

The data from FPL is a saved copy, and the injuries are made up by the visitor.
"""

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from simulate import Flow

ROOT = Path(__file__).resolve().parents[1]
FPL = json.loads((ROOT / "demo_site" / "fpl.json").read_text(encoding="utf-8"))
FLOWS = {"email": ROOT / "flow.json", "app": ROOT / "app" / "flow.json"}
SETTINGS = {"team_id": 1, "email": "you@example.com", "hours_before_deadline": 24}
OSLO = ZoneInfo("Europe/Oslo")
# What FPL answers about a player. FPL uses only these chances, and both an injury and a ban are 0.
HEALTH = {
    name: {"status": status, "news": news, "chance_of_playing_next_round": chance}
    for name, status, chance, news in (
        ("fit", "a", None, ""),
        ("75", "d", 75, "Knock - 75% chance of playing"),
        ("50", "d", 50, "Ankle injury - 50% chance of playing"),
        ("25", "d", 25, "Thigh injury - 25% chance of playing"),
        ("injured", "i", 0, "Hamstring injury - Unknown return date"),
        ("suspended", "s", 0, "Suspended until 23 Jan"),
    )
}


def mornings():
    """Two days before the deadline until the day after, at 8 in Norway, when the flow runs."""
    deadline = datetime.fromisoformat(FPL["events"][0]["deadline_time"]).astimezone(OSLO)
    return [(deadline + timedelta(days=day)).replace(hour=8, minute=0, second=0) for day in (-2, -1, 0, 1)]


def answer(health, now, team_found):
    """Answers like FPL's API."""
    events = [{**event, "is_next": False} for event in FPL["events"]]
    upcoming = next(event for event in events if datetime.fromisoformat(event["deadline_time"]) > now)
    upcoming["is_next"] = True
    players = [{**player, **HEALTH[health.get(str(player["id"]), "fit")]} for player in FPL["elements"]]

    def get(url, queries):
        if "bootstrap-static" in url:
            return True, {"events": events, "teams": FPL["teams"], "elements": players}
        if "fixtures" in url:
            return True, FPL["fixtures"][queries["event"]]
        if not team_found:
            return False, {"detail": "Not found."}
        return True, {"picks": [{"element": player["id"]} for player in players]}

    return get


def all_steps(actions, level=0):
    for name, action in actions.items():
        yield name, level
        yield from all_steps(action.get("actions", {}), level + 1)


def run_flow(name, health, now, team_found):
    definition = json.loads(FLOWS[name].read_text(encoding="utf-8"))
    utc = now.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    flow = Flow(definition, answer(health, now, team_found), utc, SETTINGS)
    sent = flow.run()
    steps = [
        {
            "name": step.replace("_", " "),
            "level": level,
            "status": flow.status.get(step, "Skipped"),
            "output": json.dumps(flow.results.get(step), ensure_ascii=False, indent=1)[:1500],
        }
        for step, level in all_steps(definition["actions"])
    ]
    return sent[0] if sent else None, steps


def run(health, morning, team_found=True):
    """Runs both flows on one morning, and the email flow on the others to see when it writes."""
    health = json.loads(health)
    days = mornings()
    email, email_steps = run_flow("email", health, days[morning], team_found)
    app, app_steps = run_flow("app", health, days[morning], team_found)
    return json.dumps(
        {
            "now": days[morning].isoformat(),
            "emails": [bool(run_flow("email", health, day, team_found)[0]) for day in days],
            "email": email and {"subject": email["emailMessage/Subject"], "body": email["emailMessage/Body"]},
            "app": json.loads(app["data"]),
            "steps": {"email": email_steps, "app": app_steps},
        }
    )


def start():
    """What the page needs before the first run. The shirts are read from the real app's file."""
    screen = (ROOT / "app" / "screen.yaml").read_text(encoding="utf-8")
    kits = re.findall(r'{Club: "([^"]+)", Body: "([^"]+)", Sleeves: "([^"]+)", Stripes: "([^"]+)"}', screen)
    clubs = {team["id"]: team["name"] for team in FPL["teams"]}
    return json.dumps(
        {
            "kits": {club: colours for club, *colours in kits},
            "players": [{**player, "club": clubs[player["team"]]} for player in FPL["elements"]],
            "mornings": [f"{day:%A} {day.day} {day:%B}" for day in mornings()],
        }
    )
