import pandas as pd
import pytest

from risk.model import at_risk
from risk.rules import triggers


def feature_row(**changes):
    row = dict(client_id="a", first_day=pd.Timestamp("2025-01-04"), last_visit=pd.Timestamp("2026-05-01"),
               membership_start=pd.NaT, membership_end=pd.Timestamp("2026-05-08"), membership_type="",
               used=1, days_to_end=7, plan_weekly=0.5, median_gap=7, recency=5, prior=4, recent=2,
               teacher_share=0.0, lost_teacher="Sam", seasonal=False, streak=0, total_visits=12,
               tenure=85, no_show_rate=0.0)
    row.update(changes)
    return row


@pytest.mark.parametrize("signal, change", [
    ("Intro cliff", {"membership_type": "intro_offer"}),
    ("Gone quiet", {"recency": 15}),
    ("Membership lapse ahead", {"membership_type": "unlimited_monthly"}),
    ("Fading", {"recent": 1}),
    ("Lost their instructor", {"teacher_share": .60}),
    ("Cancellation streak", {"streak": 2}),
    ("Seasonal returner", {"recency": 90, "seasonal": True, "median_gap": 60}),
])
def test_each_rule(signal, change):
    features = pd.DataFrame([feature_row(**change)])
    result, count = at_risk(features, False)
    assert count == 1
    assert result.Signals.tolist() == [signal]
    assert result.Reason.item() and result["Suggested action"].item()


def test_free_and_pro_priority_and_threshold():
    features = pd.DataFrame([feature_row(client_id=str(i), streak=2, recency=21, recent=1)
                             for i in range(12)])
    free, count = at_risk(features, False)
    pro, _ = at_risk(features, True)
    assert count == len(pro) == 12
    assert len(free) == 10 and "Risk (%)" not in free
    assert pro["Risk (%)"].between(0, 100).all()
    assert free.Signals.iloc[0] == "Gone quiet, Fading, Cancellation streak"
    assert "Last visit" in free.Reason.iloc[0] and "Visits fell" in free.Reason.iloc[0]
    assert not triggers(pd.DataFrame([feature_row(recency=14)])).any().any()
