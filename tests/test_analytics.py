from time import perf_counter

import pandas as pd
import pytest

from analytics.run import analyze
from ingest.demo import load_demo
from ingest.header_mapper import suggest_mapping
from ingest.pipeline import prepare


@pytest.fixture
def example():
    raw = pd.DataFrame([
        ("A", "2025-01-01", "Yoga", "attended"),
        ("A", "2025-01-08", "Yoga", "attended"),
        ("B", "2025-01-31", "Barre", "attended"),
        ("A", "2025-02-10", "Yoga", "attended"),
        ("A", "2025-02-12", "Yoga", "no_show"),
        ("A", "2025-02-18", "Yoga", "late_cancel"),
        ("B", "2025-02-22", "Barre", "early_cancel"),
        ("A", "2025-04-30", "Yoga", "attended"),
    ], columns=["Client ID", "Date", "Class", "Status"])
    raw["Instructor"] = raw.Class.map({"Yoga": "Sam", "Barre": "Jules"})
    raw["Membership"] = "class_pack"
    raw["Plan Start"] = "2025-01-01"
    raw["Expected visits"] = "8"
    return prepare(raw, suggest_mapping(raw))


def test_metrics_and_missing_month(example):
    result = analyze(example.visits, example.clients)
    monthly = result["monthly"]
    assert monthly.active.tolist() == [2, 1, 0, 1]
    assert monthly.visits.tolist() == [3, 1, 0, 1]
    assert monthly.visits_per_client.iloc[0] == 1.5
    assert monthly.retention.iloc[1] == 0.5
    assert monthly.retention.iloc[2] == 0
    assert pd.isna(monthly.retention.iloc[3])
    assert monthly.no_show_rate.iloc[1] == monthly.late_cancel_rate.iloc[1] == 1 / 3
    assert monthly.cancellation_rate.iloc[1] == 0.5
    assert result["weekly"].active.sum() == 5
    assert result["weekly"].visits.sum() == 5
    assert result["cohorts"].retention.tolist() == [0.5, 0, 0.5]
    assert result["early_retention"].retention.tolist() == [0.5, 0.5, 0]
    assert result["gaps"].days.tolist() == [7, 33, 79]
    assert result["locations"].active.tolist() == [1]
    first = result["features"].sort_values("first_day").iloc[0]
    assert (first.recency, first.tenure, first.median_gap, first.total_visits) == (0, 119, 33, 4)
    assert first.utilization == 0.5
    segments = result["breakdowns"]
    groups = segments[segments.month_start == pd.Timestamp("2025-02-01")]
    for name in ["Sam", "yoga"]:
        assert groups.loc[groups.segment == name, "retention"].item() == 1
    assert groups.loc[groups.segment == "Jules", "retention"].item() == 0
    assert groups.loc[groups.segment == "00:00", "retention"].item() == 0.5


def test_features_cannot_see_later_bookings(example):
    day = "2025-02-28"
    short = example.visits[example.visits.visit_datetime < "2025-03-01"]
    a = analyze(example.visits, example.clients, day)["features"]
    b = analyze(short, example.clients, day)["features"]
    pd.testing.assert_frame_equal(a, b)
    assert a.streak.max() == 2


def test_optional_instructor_and_one_month(example):
    sample = example.visits.head(2).assign(instructor=None)
    result = analyze(sample, example.clients)
    assert result["breakdowns"].empty
    assert result["cohorts"].empty
    assert pd.isna(result["monthly"].retention.iloc[0])


def test_full_demo_and_100k_performance():
    data = load_demo()
    assert len(data.visits) == 194967 and len(data.clients) == 3000
    sample = data.visits.sample(100000, random_state=42)
    start = perf_counter()
    results = analyze(sample, data.clients)
    elapsed = perf_counter() - start
    assert results["monthly"].visits.sum() == (sample.booking_status == "attended").sum()
    assert elapsed < 5
