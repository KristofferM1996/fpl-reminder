"""Connects the web page to the real flows. It runs in the visitor's browser with Pyodide.

The data from FPL is a saved copy, and the injuries are made up by the visitor.
"""

import json
import re
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from simulate import Flow

ROOT = Path(__file__).resolve().parents[1]
FPL = json.loads((ROOT / "demo_site" / "fpl.json").read_text(encoding="utf-8"))
FLOWS = {"email": ROOT / "flow.json", "app": ROOT / "app" / "flow.json"}
DEFINITIONS = {name: json.loads(path.read_text(encoding="utf-8")) for name, path in FLOWS.items()}
SETTINGS = {**DEFINITIONS["email"]["actions"]["Settings"]["inputs"], "team_id": 1}
OSLO = ZoneInfo("Europe/Oslo")
LAST_DEADLINE = datetime.fromisoformat(FPL["events"][-1]["deadline_time"])
# What FPL answers about a player. FPL uses only these chances, and both an injury and a ban are 0.
HEALTH = {
    name: {"status": status, "news": news, "chance_of_playing_next_round": chance}
    for name, status, chance, news in (
        ("fit", "a", None, ""),
        ("75", "d", 75, "Knock - 75% chance of playing"),
        ("50", "d", 50, "Ankle injury - 50% chance of playing"),
        ("25", "d", 25, "Thigh injury - 25% chance of playing"),
        ("injured", "i", 0, "Hamstring injury - Unknown return date"),
        ("suspended", "s", 0, f"Suspended until {LAST_DEADLINE + timedelta(days=7):%d %b}"),
    )
}


def moments():
    """Five of the times when the flow runs: at 8 from two days before to the day after, and the last check."""
    deadline = datetime.fromisoformat(FPL["events"][0]["deadline_time"]).astimezone(OSLO)
    hours = next(iter(DEFINITIONS["email"]["triggers"].values()))["recurrence"]["schedule"]["hours"]
    last = max(int(hour) for hour in hours if deadline.replace(hour=int(hour), minute=0, second=0) < deadline)
    runs = ((-2, 8), (-1, 8), (0, 8), (0, last), (1, 8))
    return [(deadline + timedelta(days=day)).replace(hour=hour, minute=0, second=0) for day, hour in runs]


def kits():
    """The colours of every club, from the real app's file."""
    screen = (ROOT / "app" / "screen.yaml").read_text(encoding="utf-8")
    found = re.findall(r'{Club: "([^"]+)", Body: "([^"]+)", Sleeves: "([^"]+)", Stripes: "([^"]+)"}', screen)
    return {club: colours for club, *colours in found}


def answer(health, now, team_found):
    """Answers like FPL's API."""
    events = [{**event, "is_next": False} for event in FPL["events"]]
    for event in [event for event in events if datetime.fromisoformat(event["deadline_time"]) > now][:1]:
        event["is_next"] = True  # after the last gameweek there is none
    players = [{**player, **HEALTH[health.get(str(player["id"]), "fit")]} for player in FPL["elements"]]

    def get(url, queries):
        if "bootstrap-static" in url:
            return True, {"events": events, "teams": FPL["teams"], "elements": players}
        if "fixtures" in url:
            return True, FPL["fixtures"][queries["event"]]
        if not team_found:
            return False, {"detail": "Not found."}
        captain, vice = players[-2]["id"], players[-3]["id"]
        return True, {
            "active_chip": None,
            "picks": [
                {"element": p["id"], "position": place, "is_captain": p["id"] == captain,
                 "is_vice_captain": p["id"] == vice}
                for place, p in enumerate(players, 1)
            ],
        }

    return get


def all_steps(actions, level=0):
    for name, action in actions.items():
        yield name, level
        yield from all_steps(action.get("actions", {}), level + 1)


def run_flow(name, health, now, team_found):
    definition = DEFINITIONS[name]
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


@lru_cache
def emails():
    """When the flow writes. Only the time decides that, not the players."""
    return [bool(run_flow("email", {}, day, True)[0]) for day in moments()]


def run(health, moment, team_found=True):
    """Runs both flows at one of the moments."""
    health = json.loads(health)
    days = moments()
    email, email_steps = run_flow("email", health, days[moment], team_found)
    app, app_steps = run_flow("app", health, days[moment], team_found)
    return json.dumps(
        {
            "now": days[moment].isoformat(),
            "emails": emails(),
            "email": email and {"subject": email["emailMessage/Subject"], "body": email["emailMessage/Body"]},
            "app": json.loads(app["data"]),
            "steps": {"email": email_steps, "app": app_steps},
        }
    )


def start():
    """What the page needs before the first run."""
    clubs = {team["id"]: team["name"] for team in FPL["teams"]}
    return json.dumps(
        {
            "kits": kits(),
            "players": [{**player, "club": clubs[player["team"]]} for player in FPL["elements"]],
            "moments": [[f"{day:%a} {day.day}", f"{day:%H:%M}", f"{day:%A} {day.day} {day:%B}"] for day in moments()],
        }
    )
