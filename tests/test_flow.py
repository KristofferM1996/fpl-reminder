import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from simulate import ZONES, Flow, StepError

HERE = Path(__file__).parent.parent
DEFINITION = json.loads((HERE / "flow.json").read_text(encoding="utf-8"))
APP = json.loads((HERE / "app" / "flow.json").read_text(encoding="utf-8"))
SETTINGS = {"team_id": 7, "email": "me@example.com", "hours_before_deadline": 14, "hours_before_last_check": 3}
FPL = {
    "events": [{"id": 18, "name": "Gameweek 18", "is_next": False, "deadline_time": "2026-12-29T18:00:00Z"},
               {"id": 19, "name": "Gameweek 19", "is_next": True, "deadline_time": "2027-01-01T18:30:00Z"}],
    "teams": [{"id": 1, "code": 3, "name": "Arsenal"}, {"id": 18, "code": 17, "name": "Nott'm Forest"}],
    "elements": [{"id": 5, "web_name": "Raya", "status": "a", "news": "", "team": 1, "team_code": 3},
                 {"id": 6, "web_name": "Wood", "status": "d", "news": "Knock - 75% chance of playing",
                  "team": 18, "team_code": 17, "chance_of_playing_next_round": 75},
                 {"id": 8, "web_name": "Other", "status": "i", "news": "Not in my team", "team": 1, "team_code": 3}],
}
FIXTURES = [{"team_h": 18, "team_a": 1, "kickoff_time": "2027-01-01T20:00:00Z"},
            {"team_h": 1, "team_a": 18, "kickoff_time": None}]


MORNING = "2027-01-01T07:00:00Z"
DOWN = (False, "The game is being updated.")


def picks(*numbers, chip=None, **special):
    """The first player is the captain, and the second the vice-captain."""
    return True, {"active_chip": chip, "picks": [
        {"element": n, "position": special.get(f"p{n}", i), "is_captain": i == 1, "is_vice_captain": i == 2}
        for i, n in enumerate(numbers, 1)]}


def start(now, fpl=FPL, team=None, definition=DEFINITION, fixtures=(True, FIXTURES), mailbox=()):
    """`team` is FPL's answer, or a dictionary with one answer for each gameweek."""
    calls = []
    team = team or picks(5, 6)

    def get(url, queries):
        calls.append((url.split("/api/")[1], queries))
        if "bootstrap" in url:
            return fpl if isinstance(fpl, tuple) else (True, fpl)
        if "fixtures" in url:
            return fixtures
        return team[int(url.split("/event/")[1].split("/")[0])] if isinstance(team, dict) else team

    flow = Flow(definition, get, now, SETTINGS, mailbox)
    flow.run()
    return flow, calls


def run(now, **options):
    flow, calls = start(now, **options)
    assert flow.succeeded, flow.errors
    return flow.sent, calls


def body(**options):
    return run(MORNING, **options)[0][0]["emailMessage/Body"]


def words(text):
    return re.sub(r"[| ]*\|[| ]*", "|", re.sub("<[^>]+>", "|", text))


def with_player(**changes):
    """The same data, with changes to Wood."""
    return {**FPL, "elements": [FPL["elements"][0], {**FPL["elements"][1], **changes}]}


def test_the_email():
    sent, calls = run("2027-01-01T07:00:00Z")
    assert ("fixtures/", {"event": "19"}) in calls
    assert [url for url, _ in calls if "entry" in url] == ["entry/7/event/18/picks/"] * 2
    assert len(sent) == 1
    assert sent[0]["emailMessage/To"] == "me@example.com"
    assert sent[0]["emailMessage/Subject"] == "FPL Gameweek 19 deadline Friday 1 January 19:30"
    assert sent[0]["emailMessage/Importance"] == "Normal"
    text = sent[0]["emailMessage/Body"]
    assert "Friday 1 January 19:30" in text, "Norwegian time, one hour after UTC in winter"
    assert "<b>Wood</b>" in text and "Knock - 75% chance of playing" in text and ">75 %<" in text
    assert "Raya" not in text and "Other" not in text
    rows = words(text)
    assert "Based on your gameweek 18 squad" in text
    assert "|Fri 21:00|Nott'm Forest|Arsenal|" in rows and "|Not decided|Arsenal|Nott'm Forest|" in rows
    pictures = re.findall(r"fpl-reminder/(\w+/\d+\.png)", text)
    assert pictures == ["shirts/17.png", "shirts/17.png", "shirts/3.png", "shirts/3.png", "shirts/17.png"]
    assert all((HERE / "site" / picture).exists() for picture in pictures)


def test_summer_time():
    fpl = {**FPL, "events": [{**FPL["events"][1], "deadline_time": "2027-04-10T10:00:00Z"}]}
    subject = run("2027-04-10T06:00:00Z", fpl=fpl)[0][0]["emailMessage/Subject"]
    assert subject == "FPL Gameweek 19 deadline Saturday 10 April 12:00"


def every_run(first, days):
    """All the times when the flow starts, in UTC. The hours are Norwegian, also when the clocks change."""
    schedule = DEFINITION["triggers"]["Five_times_a_day"]["recurrence"]
    for day in range(days):
        for hour in schedule["schedule"]["hours"]:
            local = datetime.fromisoformat(first).replace(hour=int(hour), tzinfo=ZONES[schedule["timeZone"]])
            yield (local + timedelta(days=day)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def send_all(deadline, broken=()):
    """Runs the flow for four days, and remembers the sent emails like Outlook does."""
    fpl, mailbox, times = {**FPL, "events": [{**FPL["events"][1], "deadline_time": deadline}]}, [], []
    runs = every_run((datetime.fromisoformat(deadline) - timedelta(days=2)).strftime("%Y-%m-%d"), 4)
    for now in runs:
        flow, _ = start(now, fpl=DOWN if now in broken else fpl, mailbox=tuple(mailbox))
        assert flow.succeeded is (now not in broken)
        mailbox += [email["emailMessage/Subject"] for email in flow.sent]
        times += [now] * len(flow.sent)
    return mailbox, times


@pytest.mark.parametrize("deadline, times", [
    ("2027-01-05T18:00:00Z", ["2027-01-05T07:00:00Z", "2027-01-05T16:00:00Z"]),
    ("2027-01-16T11:00:00Z", ["2027-01-16T07:00:00Z", "2027-01-16T10:00:00Z"]),
    ("2027-03-28T12:30:00Z", ["2027-03-28T06:00:00Z", "2027-03-28T12:00:00Z"]),  # the night to summer time
    ("2026-10-25T14:00:00Z", ["2026-10-25T07:00:00Z", "2026-10-25T13:00:00Z"]),  # the night to winter time
    ("2027-04-16T18:30:00Z", ["2027-04-16T06:00:00Z", "2027-04-16T18:00:00Z"]),
])
def test_one_email_in_the_morning_and_one_last_check(deadline, times):
    mailbox, sent = send_all(deadline)
    assert sent == times
    assert " deadline " in mailbox[0] and " last check " in mailbox[1]


def test_a_morning_that_fails_is_tried_again_three_hours_later():
    assert send_all("2027-01-05T18:00:00Z", broken=["2027-01-05T07:00:00Z"])[1] == [
        "2027-01-05T10:00:00Z", "2027-01-05T16:00:00Z"]


def test_no_copy_of_an_email_that_is_sent():
    subject = run(MORNING)[0][0]["emailMessage/Subject"]
    assert run(MORNING, mailbox=(subject,))[0] == []
    assert len(run(MORNING, mailbox=("FPL Gameweek 18 deadline Tuesday 29 December 19:00",))[0]) == 1
    assert len(run(MORNING, mailbox=None)[0]) == 1, "two emails are better than none"


def test_nothing_happens_after_the_last_gameweek():
    fpl = {**FPL, "events": [{**event, "is_next": False} for event in FPL["events"]]}
    sent, calls = run("2027-06-01T07:00:00Z", fpl=fpl)
    assert sent == [] and len(calls) == 1


def test_a_fit_team():
    assert "Everyone in your team is fit" in body(team=picks(5))


@pytest.mark.parametrize("answer", [(False, {"detail": "Not found."}), DOWN, (False, None), (False, "")])
def test_a_team_that_cannot_be_read_is_not_called_fit(answer):
    text = body(team=answer)
    assert "Your team could not be read" in text and "Everyone" not in text and "Based on" not in text
    assert "Nott'm Forest" in text, "the fixtures are still there"


def test_players_that_fpl_does_not_list_are_not_called_fit():
    text = body(team=picks(5, 404, 405))
    assert "2 of your players could not be checked" in text and "Everyone" not in text


@pytest.mark.parametrize("answer", [DOWN, (False, None)])
def test_the_injuries_are_sent_without_the_fixtures(answer):
    text = body(fixtures=answer)
    assert "<b>Wood</b>" in text and "The fixtures could not be read" in text and "No match" not in text


def test_after_a_free_hit_the_team_before_it_is_back():
    teams = {18: picks(5, chip="freehit"), 17: picks(6)}
    text = body(team=teams)
    assert "<b>Wood</b>" in text and "Based on your gameweek 17 squad" in text
    assert app_data(team=teams)["squad_gameweek"] == 17
    assert "could not be read" in body(team={**teams, 17: DOWN}), "the Free Hit team is not used instead"


def test_before_the_first_deadline_there_is_no_team_to_read():
    fpl = {**FPL, "events": [{**FPL["events"][1], "id": 1, "name": "Gameweek 1"}]}
    sent, calls = run(MORNING, fpl=fpl, team=(False, {"detail": "Not found."}))
    assert "FPL does not show teams before the first deadline" in sent[0]["emailMessage/Body"]
    assert not any("/event/0/" in url for url, _ in calls)


def test_an_unknown_chance_is_not_zero():
    fpl = with_player(chance_of_playing_next_round=None)
    assert ">Unknown<" in body(fpl=fpl) and ">0 %<" not in body(fpl=fpl)
    assert app_data(fpl=fpl)["players"][0]["chance"] is None


def test_a_fit_player_without_a_match_is_in_the_email():
    other_clubs = (True, [{"team_h": 1, "team_a": 3, "kickoff_time": None}])
    fpl = with_player(status="a", news="", chance_of_playing_next_round=None)
    assert "|Wood|Vice-captain|No match in this gameweek.|0 %|" in words(body(fpl=fpl, fixtures=other_clubs))


def test_the_worst_news_comes_first_and_the_bench_last():
    chances = {5: 50, 6: 25, 8: 0}
    fpl = {**FPL, "elements": [{**p, "status": "d", "chance_of_playing_next_round": chances[p["id"]]}
                               for p in FPL["elements"]]}
    data = app_data(fpl=fpl, team=picks(5, 6, 8, p8=12))["players"]
    assert [(p["name"], p["role"]) for p in data] == [
        ("Wood", "Vice-captain"), ("Raya", "Captain"), ("Other", "Bench")]


def test_signs_in_the_news_do_not_break_the_email():
    fpl = with_player(web_name='<b>"W"', news="Knee & <ankle>")
    fpl["teams"] = [{**FPL["teams"][0], "name": 'A "quoted" \\ club & more'}, FPL["teams"][1]]
    text = body(fpl=fpl)
    assert "&lt;b&gt;" in text and "Knee &amp; &lt;ankle&gt;" in text and 'A "quoted" \\ club &amp; more' in text


def test_the_file_has_no_private_settings():
    assert DEFINITION["actions"]["Settings"]["inputs"] == {
        "team_id": 0, "email": "you@example.com", "hours_before_deadline": 14, "hours_before_last_check": 3}
    assert APP["actions"]["Settings"]["inputs"] == {"team_id": 0}


def app_data(**options):
    return json.loads(run("2026-12-31T07:00:00Z", definition=APP, **options)[0][0]["data"])


def test_the_app_gets_everything_it_shows():
    assert app_data() == {
        "gameweek": "Gameweek 19", "deadline": "2027-01-01T18:30:00Z", "squad_gameweek": 18, "message": "",
        "players": [{"name": "Wood", "club": "Nott'm Forest", "picture": 17, "role": "Vice-captain",
                     "news": "Knock - 75% chance of playing", "chance": 75, "order": 75}],
        "fixtures": [{"kickoff": "2027-01-01T20:00:00Z", "home": "Nott'm Forest", "away": "Arsenal"},
                     {"kickoff": "", "home": "Arsenal", "away": "Nott'm Forest"}]}


def test_the_app_can_tell_a_fit_team_from_a_missing_one():
    fit, missing = app_data(team=picks(5)), app_data(team=DOWN)
    assert "Everyone" in fit["message"] and fit["squad_gameweek"] == 18
    assert "could not be read" in missing["message"] and missing["squad_gameweek"] is None
    assert fit["players"] == missing["players"] == []


def test_the_app_gets_the_injuries_without_the_fixtures():
    data = app_data(fixtures=DOWN)
    assert data["fixtures"] == [] and data["players"][0]["name"] == "Wood"


def test_the_app_gets_an_answer_after_the_season():
    data = app_data(fpl={**FPL, "events": [{**event, "is_next": False} for event in FPL["events"]]})
    assert data == {"gameweek": None, "deadline": None, "squad_gameweek": None, "players": [], "fixtures": [],
                    "message": "The season is over. There is no next deadline."}


def test_a_run_without_data_from_fpl_has_failed():
    for definition in (DEFINITION, APP):
        flow, _ = start(MORNING, fpl=DOWN, definition=definition)
        assert flow.succeeded is False and flow.sent == []


def test_both_flows_find_the_players_in_the_same_way():
    email = DEFINITION["actions"]["Is_the_deadline_soon"]["actions"]["Is_it_not_sent"]["actions"]
    app = APP["actions"]["Is_there_a_next_gameweek"]["actions"]
    assert set(app) - set(email) == {"Fixtures"}
    assert {name: email[name] for name in app if name != "Fixtures"} == {
        name: step for name, step in app.items() if name != "Fixtures"}


def test_every_club_in_the_app_has_a_shirt():
    screen = (HERE / "app" / "screen.yaml").read_text(encoding="utf-8")
    assert len(set(re.findall(r'{Club: "([^"]+)", Body', screen)) - {"Other"}) == 20


def test_the_formulas_in_the_app_are_complete():
    """Power Apps checks the formulas. This only finds a text or a bracket that is not closed."""
    screen = (HERE / "app" / "screen.yaml").read_text(encoding="utf-8")
    formulas = re.findall(r"^ +\w+: (?:\|-\n((?: {8,}.*\n)+)|(=.*)\n)", screen, re.M)
    assert len(formulas) > 200
    for formula in ("".join(parts) for parts in formulas):
        rest = re.sub(r'"(?:[^"]|"")*"', "", formula)
        assert '"' not in rest, formula
        while (shorter := re.sub(r"\([^()]*\)|\{[^{}]*\}", "", rest)) != rest:
            rest = shorter
        assert not set("(){}") & set(rest), formula


def test_if_calculates_both_answers():
    """I am not sure that Power Automate skips the other one, so the flows must work without that."""
    with pytest.raises(StepError):
        Flow({}, None, "").expression("if(true, 1, length(null))")


def test_unknown_functions_are_not_ignored():
    with pytest.raises(KeyError):
        Flow({}, None, "").expression("toUpper('a')")
