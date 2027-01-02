import json

import pytest

import build
from scripts.check_clubs import missing


@pytest.mark.parametrize("text", ["0", "-5", "abc", "1.5", ""])
def test_a_wrong_team_number_stops_the_build(text, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["build.py", f"--team={text}"])
    with pytest.raises(SystemExit):
        build.main()
    assert "whole number above 0" in capsys.readouterr().err


@pytest.mark.parametrize("source, details", [(source, details) for source, *details in build.FLOWS.values()])
def test_the_package_fits_together(source, details):
    definition = json.loads((build.HERE / source).read_text(encoding="utf-8"))
    files = build.package(definition, *details)
    (flow,) = files["Microsoft.Flow/flows/manifest.json"]["flowAssets"]["assetPaths"]
    resources = files["manifest.json"]["resources"]
    content = files[f"Microsoft.Flow/flows/{flow}/definition.json"]
    assert content["name"] == flow and content["properties"]["definition"] == definition
    assert content["properties"]["flowFailureAlertSubscribed"] is True
    assert set(resources[flow]["dependsOn"]) == set(resources) - {flow}
    connections = {"shared_outlook"} if details[-1] else set()
    assert set(content["properties"]["connectionReferences"]) == connections
    assert ("shared_outlook" in json.dumps(definition)) is bool(connections)


def test_a_promoted_club_is_found():
    teams = [{"name": "Arsenal", "code": 3}, {"name": "Newtown", "code": 999}]
    todo = missing(teams, {"Arsenal": []}, {3})
    assert len(todo) == 2 and 'Club: "Newtown"' in todo[0] and "999.png" in todo[1]
