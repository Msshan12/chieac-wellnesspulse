from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Thresholds:
    intro_days: int = 10
    intro_visits: int = 3
    gap_multiplier: float = 2
    minimum_gap: int = 14
    renewal_days: int = 14
    weekly_minimum: float = 1
    drop_fraction: float = 0.5
    teacher_share: float = 0.6
    missed_classes: int = 2
    seasonal_days: int = 90


def triggers(features, config=Thresholds()):
    f = features
    intro = f.membership_type.eq("intro_offer")
    first_pack = f.membership_type.eq("class_pack") & (f.membership_start == f.first_day)
    gap_limit = (f.median_gap * config.gap_multiplier).clip(lower=config.minimum_gap)
    flags = {
        "Intro cliff": (intro | first_pack) & f.days_to_end.between(0, config.intro_days)
                       & (f.used < config.intro_visits),
        "Gone quiet": f.recency > gap_limit,
        "Membership lapse ahead": f.membership_type.eq("unlimited_monthly")
                                  & f.days_to_end.between(0, config.renewal_days)
                                  & (f.plan_weekly < config.weekly_minimum),
        "Fading": (f.prior > 0) & (f.recent / 4 <= f.prior / 8 * (1 - config.drop_fraction)),
        "Lost their instructor": f.teacher_share >= config.teacher_share,
        "Cancellation streak": f.streak >= config.missed_classes,
        "Seasonal returner": (f.recency >= config.seasonal_days) & f.seasonal,
    }
    return pd.DataFrame(flags, index=f.index).fillna(False).astype(bool)


def rule_score(flags):
    """Rank by number of signals, breaking ties by the brief's priority order."""
    weights = [1 + 2 ** (-position) for position in range(1, len(flags.columns) + 1)]
    return flags.astype(float).dot(weights)


def explain(row, flag):
    if flag == "Intro cliff":
        return (f"First plan ends {row.membership_end:%b %d} after {row.used} visits.",
                "Offer a personal call about their next plan.")
    if flag == "Gone quiet":
        return (f"Last visit {row.recency} days ago, usually every {row.median_gap:g} days.",
                "Ask a familiar instructor to check in.")
    if flag == "Membership lapse ahead":
        return (f"Plan ends {row.membership_end:%b %d} with {row.plan_weekly:.1f} visits per week.",
                "Ask whether a pause or smaller plan would help.")
    if flag == "Fading":
        return (f"Visits fell from {row.prior / 8:.1f} to {row.recent / 4:.1f} per week.",
                "Invite them back to a favorite class.")
    if flag == "Lost their instructor":
        return (f"{row.teacher_share:.0%} of visits with {row.lost_teacher}, missing from recent classes.",
                "Check the schedule and suggest a similar instructor.")
    if flag == "Cancellation streak":
        return (f"{row.streak} missed bookings in 30 days since their last visit.",
                "Ask whether a different time works better.")
    if flag == "Seasonal returner":
        return ("Attended this month last year and has been away for at least 90 days.",
                "Send a seasonal welcome back.")
    return (f"Last visit {row.recency} days ago with {row.recent} visits in the past four weeks.",
            "Review their attendance before a personal check-in.")
