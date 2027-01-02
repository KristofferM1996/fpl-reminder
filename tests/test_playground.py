"""The web page runs the real flows. These tests check what a visitor can do."""

import json

import pytest

from demo_site import playground

PLAYERS = {player["web_name"]: str(player["id"]) for player in playground.FPL["elements"]}
NAME, NUMBER = list(PLAYERS.items())[-1]


def run(health=None, moment=2, team_found=True):
    return json.loads(playground.run(json.dumps(health or {}), moment, team_found))


def test_the_emails_come_only_on_the_day_of_the_deadline():
    assert run()["emails"] == [False, False, True, True, False]
    assert run(moment=1)["email"] is None
    assert " last check " in run(moment=3)["email"]["subject"]


@pytest.mark.parametrize("health, chance", [("75", 75), ("50", 50), ("25", 25), ("injured", 0), ("suspended", 0)])
def test_a_player_who_is_hurt_is_in_both_the_email_and_the_app(health, chance):
    result = run({NUMBER: health})
    assert f"<b>{NAME}</b>" in result["email"]["body"] and f">{chance} %<" in result["email"]["body"]
    assert [(p["name"], p["chance"]) for p in result["app"]["players"]] == [(NAME, chance)]


def test_a_fit_team_and_a_missing_team_are_not_the_same():
    assert "Everyone in your team is fit" in run()["email"]["body"]
    missing = run({NUMBER: "injured"}, team_found=False)
    assert "could not be read" in missing["email"]["body"] and not missing["app"]["squad_gameweek"]
    assert next(s for s in missing["steps"]["email"] if s["name"] == "Get last team")["status"] == "Failed"


def test_the_day_after_the_app_shows_the_next_gameweek():
    assert run(moment=4)["app"]["gameweek"] == playground.FPL["events"][1]["name"]


def test_the_saved_data_fits_the_page():
    start = json.loads(playground.start())
    assert len(start["players"]) == 11 and len(start["moments"]) == 5
    assert {team["name"] for team in playground.FPL["teams"]} <= set(start["kits"])


def test_the_page_works_when_the_last_gameweek_is_the_only_one(monkeypatch):
    monkeypatch.setitem(playground.FPL, "events", playground.FPL["events"][:1])
    assert run(moment=4)["app"]["deadline"] is None and run(moment=4)["email"] is None


def test_every_club_has_the_pictures_the_email_uses():
    for team in playground.FPL["teams"]:
        assert (playground.ROOT / "site" / "shirts" / f"{team['code']}.png").exists(), team["name"]
