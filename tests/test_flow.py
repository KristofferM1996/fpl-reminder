import json
import re
from pathlib import Path

import pytest

from simulate import Flow

HERE = Path(__file__).parent.parent
DEFINITION = json.loads((HERE / "flow.json").read_text(encoding="utf-8"))
APP = json.loads((HERE / "app" / "flow.json").read_text(encoding="utf-8"))
SETTINGS = {"team_id": 7, "email": "me@example.com", "hours_before_deadline": 24}
FPL = {
    "events": [{"id": 18, "name": "Gameweek 18", "is_next": False, "deadline_time": "2026-12-29T18:00:00Z"},
               {"id": 19, "name": "Gameweek 19", "is_next": True, "deadline_time": "2027-01-01T18:30:00Z"}],
    "teams": [{"id": 1, "code": 3, "name": "Arsenal"}, {"id": 18, "code": 17, "name": "Nott'm Forest"}],
    "elements": [{"id": 5, "web_name": "Raya", "status": "a", "news": ""},
                 {"id": 6, "web_name": "Wood", "status": "d", "news": "Knock - 75% chance of playing",
                  "team": 18, "team_code": 17, "chance_of_playing_next_round": 75},
                 {"id": 8, "web_name": "Other", "status": "i", "news": "Not in my team"}],
}
FIXTURES = [{"team_h": 18, "team_a": 1, "kickoff_time": "2027-01-01T20:00:00Z"},
            {"team_h": 1, "team_a": 18, "kickoff_time": None}]


def run(now, fpl=FPL, team=(5, 6), definition=DEFINITION):
    calls = []

    def get(url, queries):
        calls.append((url.split("/api/")[1], queries))
        if "bootstrap" in url:
            return True, fpl
        if "fixtures" in url:
            return True, FIXTURES
        if not team:
            return False, {"detail": "Not found."}
        return True, {"picks": [{"element": number} for number in team]}

    return Flow(definition, get, now, SETTINGS).run(), calls


def test_the_email():
    sent, calls = run("2027-01-01T07:00:00Z")
    assert calls[1:] == [("fixtures/", {"event": "19"}), ("entry/7/event/18/picks/", {})]
    assert len(sent) == 1
    assert sent[0]["emailMessage/To"] == "me@example.com"
    assert sent[0]["emailMessage/Subject"] == "FPL deadline Friday 19:30"
    assert sent[0]["emailMessage/Importance"] == "Normal"
    text = sent[0]["emailMessage/Body"]
    assert "Friday 1 January 19:30" in text, "Norwegian time, one hour after UTC in winter"
    assert "<b>Wood</b>" in text and "Knock - 75% chance of playing" in text and ">75 %<" in text
    assert "Raya" not in text and "Other" not in text
    rows = re.sub("<[^>]+>", "|", text)
    rows = re.sub(r"[| ]*\|[| ]*", "|", rows)
    assert "|Fri 21:00|Nott'm Forest|Arsenal|" in rows and "|Not decided|Arsenal|Nott'm Forest|" in rows
    pictures = re.findall(r"fpl-reminder/(\w+/\d+\.png)", text)
    assert pictures == ["shirts/17.png", "shirts/17.png", "shirts/3.png", "shirts/3.png", "shirts/17.png"]
    assert all((HERE / "site" / picture).exists() for picture in pictures)


def test_summer_time():
    fpl = {**FPL, "events": [{**FPL["events"][1], "deadline_time": "2027-04-10T10:00:00Z"}]}
    assert run("2027-04-10T06:00:00Z", fpl)[0][0]["emailMessage/Subject"] == "FPL deadline Saturday 12:00"


def test_one_email_for_each_deadline():
    mornings = [f"2026-12-{day}T07:00:00Z" for day in (29, 30, 31)] + ["2027-01-01T07:00:00Z", "2027-01-02T07:00:00Z"]
    assert [len(run(morning)[0]) for morning in mornings] == [0, 0, 0, 1, 0]


def test_nothing_happens_after_the_last_gameweek():
    fpl = {**FPL, "events": [{**event, "is_next": False} for event in FPL["events"]]}
    sent, calls = run("2027-06-01T07:00:00Z", fpl)
    assert sent == [] and len(calls) == 1


def test_a_fit_team():
    assert "Everyone in your team is fit" in run("2027-01-01T07:00:00Z", team=(5,))[0][0]["emailMessage/Body"]


def test_a_team_that_cannot_be_read_is_not_called_fit():
    text = run("2027-01-01T07:00:00Z", team=None)[0][0]["emailMessage/Body"]
    assert "Your team could not be read" in text and "Everyone" not in text


def test_the_file_has_no_private_settings():
    assert DEFINITION["actions"]["Settings"]["inputs"] == {
        "team_id": 0, "email": "you@example.com", "hours_before_deadline": 24}
    assert APP["actions"]["Settings"]["inputs"] == {"team_id": 0}


def app_data(**options):
    return json.loads(run("2026-12-31T07:00:00Z", definition=APP, **options)[0][0]["data"])


def test_the_app_gets_everything_it_shows():
    assert app_data() == {
        "gameweek": "Gameweek 19", "deadline": "2027-01-01T18:30:00Z", "team_found": True,
        "players": [{"name": "Wood", "club": "Nott'm Forest", "news": "Knock - 75% chance of playing", "chance": 75}],
        "fixtures": [{"kickoff": "2027-01-01T20:00:00Z", "home": "Nott'm Forest", "away": "Arsenal"},
                     {"kickoff": "", "home": "Arsenal", "away": "Nott'm Forest"}]}


def test_the_app_can_tell_a_fit_team_from_a_missing_one():
    assert app_data(team=(5,))["team_found"] is True and app_data(team=(5,))["players"] == []
    assert app_data(team=None)["team_found"] is False


def test_every_club_in_the_app_has_a_shirt():
    screen = (HERE / "app" / "screen.yaml").read_text(encoding="utf-8")
    assert len(set(re.findall(r'{Club: "([^"]+)", Body', screen)) - {"Other"}) == 20


def test_unknown_functions_are_not_ignored():
    with pytest.raises(KeyError):
        Flow({}, None, "").expression("toUpper('a')")
