from datetime import UTC, datetime

import pytest

from planner import calendar_event, find_slots, report, schedules


@pytest.fixture
def team():
    return {
        "title": "Созвон",
        "days": ["2027-02-01"],
        "people": [
            {"name": "А", "zone": "UTC+3", "work": ["10:00", "13:00"], "busy": []},
            {"name": "Б", "zone": "UTC+1", "work": ["09:00", "12:00"], "busy": []},
        ],
    }


def at(hour, minute=0):
    return datetime(2027, 2, 1, hour, minute, tzinfo=UTC)


def test_intersection_and_fair_ranking(team):
    starts = find_slots(schedules(team), 60)
    assert starts[0] == at(8, 30)
    assert sorted(starts) == [at(8), at(8, 15), at(8, 30), at(8, 45), at(9)]


def test_busy_boundaries(team):
    team["people"][0]["busy"] = [["2027-02-01", "11:30", "12:30"]]
    assert sorted(find_slots(schedules(team), 30)) == [at(8), at(9, 30)]


def test_no_overlap(team):
    assert find_slots(schedules(team), 121) == []
    assert "<article>" not in report(team, 121)


def test_partial_quarter(team):
    team["people"][1]["work"][0] = "09:01"
    assert min(find_slots(schedules(team), 30)) == at(8, 15)


@pytest.mark.parametrize("minutes", [0, -1, 1441])
def test_invalid_duration(team, minutes):
    with pytest.raises(ValueError):
        report(team, minutes)


@pytest.mark.parametrize(
    "key,value", [("zone", "UTC+15"), ("work", ["12:00", "09:00"]), ("name", "Б")]
)
def test_bad_person(team, key, value):
    team["people"][0][key] = value
    with pytest.raises(ValueError):
        schedules(team)


def test_html_escape_and_export(team):
    team["title"] = "<img>"
    html = report(team, 60)
    assert "<img>" not in html
    assert "&lt;img&gt;" in html
    assert "DTSTART:20270201T083000Z" in html


def test_calendar_format():
    event = calendar_event("Кофе, чай;" * 20, at(9), at(10))
    assert "DTEND:20270201T100000Z" in event
    assert r"Кофе\, чай\;" in event
    assert all(len(line.encode()) <= 75 for line in event.split("\r\n"))
