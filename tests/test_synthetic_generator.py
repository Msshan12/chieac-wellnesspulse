import csv
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from data.synthetic.generator import churn_labels


@pytest.mark.parametrize("return_after, expected", [(0, 1), (45, 0), (46, 1)])
def test_churn_window_boundaries(return_after, expected):
    observation = date(2025, 1, 31)
    visit_dates = [date(2025, 1, 1), observation + timedelta(days=return_after)]

    assert list(churn_labels(visit_dates, [observation])) == [(observation, expected)]


def test_generator_cli_creates_repeatable_joinable_dataset(tmp_path):
    generator = Path(__file__).resolve().parents[1] / "data/synthetic/generator.py"
    output_dir = tmp_path / "first"
    second_output = tmp_path / "second"
    for destination in (output_dir, second_output):
        subprocess.run(
            [sys.executable, str(generator), "--seed", "42", "--output-dir", str(destination)],
            check=True,
        )

    tables = {}
    for table_name in ("clients", "visits", "labels"):
        filename = f"{table_name}.csv"
        assert (output_dir / filename).read_bytes() == (second_output / filename).read_bytes()
        with (output_dir / filename).open(newline="", encoding="utf-8") as file:
            tables[table_name] = list(csv.DictReader(file))

    clients = {
        row["client_id"]: date.fromisoformat(row["first_visit_date"])
        for row in tables["clients"]
    }
    assert len(clients) == len(tables["clients"]) == 300
    visits = defaultdict(set)
    for row in tables["visits"]:
        timestamp = datetime.fromisoformat(row["visit_datetime"])
        assert timestamp.utcoffset() in (timedelta(hours=-6), timedelta(hours=-5))
        assert row["booking_status"] == "attended"
        visits[row["client_id"]].add(timestamp.date())
    assert clients == {client: min(days) for client, days in visits.items()}

    eligible_month_ends = [
        date(2025, month, day) for month, day in ((1, 31), (2, 28), (3, 31), (4, 30))
    ]
    expected_labels = {
        (client, observation): int(
            not any(observation < day <= observation + timedelta(days=45) for day in days)
        )
        for client, days in visits.items()
        for observation in eligible_month_ends
        if clients[client] <= observation
    }
    labels = {
        (row["client_id"], date.fromisoformat(row["observation_date"])): int(row["churned_next_45d"])
        for row in tables["labels"]
    }
    assert len(labels) == len(tables["labels"])
    assert set(labels.values()) == {0, 1}
    assert labels == expected_labels


@pytest.mark.parametrize(
    "return_after, expected",
    [(30, (0, 0, 0)), (31, (1, 0, 0)), (60, (1, 1, 0)), (61, (1, 1, 1))],
)
def test_demo_follow_up_windows(return_after, expected):
    observation = date(2025, 1, 31)
    attended = [observation, observation + timedelta(days=return_after)]
    labels = churn_labels(attended, [observation], horizons=(30, 45, 60))
    assert list(labels) == [(observation, *expected)]


def test_demo_labels_only_count_attendance_and_cover_complete_windows(tmp_path):
    generator = Path(__file__).resolve().parents[1] / "data/synthetic/generator.py"
    subprocess.run(
        [sys.executable, str(generator), "--demo", "--output-dir", str(tmp_path)],
        check=True,
    )
    with (tmp_path / "clients.csv").open(newline="", encoding="utf-8") as file:
        clients = {row["client_id"]: row for row in csv.DictReader(file)}
    studios = Counter(row["home_location"] for row in clients.values())
    assert len(studios) == 5
    assert set(studios.values()) == {600}
    assert {row["membership_type"] for row in clients.values()} == {
        "intro_offer", "drop_in", "unlimited_monthly", "class_pack",
    }

    chicago = ZoneInfo("America/Chicago")
    attended = defaultdict(list)
    statuses = set()
    instructors = defaultdict(set)
    with (tmp_path / "visits.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            client = row["client_id"]
            assert row["location"] == clients[client]["home_location"]
            timestamp = datetime.fromisoformat(row["visit_datetime"])
            assert timestamp.utcoffset() == timestamp.astimezone(chicago).utcoffset()
            day = timestamp.date()
            assert date(2025, 1, 1) <= day <= date(2026, 6, 30)
            if row["location"] == "Logan Square Flow" and timestamp.hour == 6:
                instructors[day < date(2025, 10, 1)].add(row["instructor"])
            statuses.add(row["booking_status"])
            if row["booking_status"] == "attended":
                attended[client].append(day)

    assert statuses == {"attended", "early_cancel", "late_cancel", "no_show"}
    assert len(instructors[True]) == len(instructors[False]) == 1
    assert instructors[True].isdisjoint(instructors[False])
    for client, row in clients.items():
        assert min(attended[client]).isoformat() == row["first_visit_date"]
        if row["membership_type"] == "intro_offer":
            assert len(attended[client]) == 2

    # Independently count calendar days to the next attended visit.
    expected = {}
    for client, visits in attended.items():
        for month in range(1, 17):
            next_month = date(2025 + month // 12, month % 12 + 1, 1)
            observation = next_month - timedelta(days=1)
            if observation < visits[0]:
                continue
            next_day = min((day for day in visits if day > observation), default=date.max)
            expected[client, observation] = tuple(
                int(next_day > observation + timedelta(days=window)) for window in (30, 45, 60)
            )
    with (tmp_path / "labels.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            key = row["client_id"], date.fromisoformat(row["observation_date"])
            assert tuple(int(row[f"churned_next_{n}d"]) for n in (30, 45, 60)) == expected.pop(key)
    assert not expected
