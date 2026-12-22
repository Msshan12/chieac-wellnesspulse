import re
import tomllib
from pathlib import Path

from rapidfuzz import fuzz, process

ALIASES = {
    "client_id": ["id", "customer id", "member id", "client number"],
    "email": ["client email", "email address", "e-mail", "customer email"],
    "client_name": ["name", "full name", "client", "member", "customer name"],
    "phone": ["phone number", "mobile", "client phone"],
    "visit_datetime": ["date", "date time", "visit date", "date of visit", "start date", "class date"],
    "visit_time": ["time", "start time", "class time", "appointment time"],
    "class_name": ["class", "service", "activity", "class type"],
    "class_category": ["category"],
    "instructor": ["teacher", "staff", "coach"],
    "location": ["studio", "site", "branch"],
    "booking_status": ["status", "attendance", "check in status"],
    "membership_type": ["membership", "plan", "pass type"],
    "membership_start": ["plan start", "membership start date"],
    "membership_end": ["plan end", "membership end date", "expiration date"],
    "expected_visits": ["plan visits", "visits included"],
}
IDENTITY = ("client_id", "email", "client_name", "phone")
PLAN = ("membership_type", "membership_start", "membership_end", "expected_visits")
STATUS = {
    "attended": ["yes", "true", "1", "attend", "checked in"],
    "no_show": ["no-show", "noshow"],
    "early_cancel": ["early cancellation", "early cancelled", "early canceled"],
    "late_cancel": ["late cancelled", "late canceled"],
}
PROFILES = {}
for path in sorted(Path(__file__).with_name("mappings").glob("*.toml")):
    with path.open("rb") as config:
        PROFILES[path.stem] = tomllib.load(config)
    for field, values in PROFILES[path.stem]["columns"].items():
        ALIASES[field].extend(values)
    for status, values in PROFILES[path.stem]["statuses"].items():
        STATUS[status].extend(values)


def normalize(text: str) -> str:
    return re.sub(r"[\W_]+", " ", text.casefold()).strip()


STATUS_MAP = {
    normalize(alias): status for status, aliases in STATUS.items() for alias in [status, *aliases]
}


def detect_platform(columns) -> str:
    if {"visit_datetime", "booking_status", "class_name"} <= set(columns):
        return "WellnessPulse"
    headings = {normalize(name) for name in columns}
    scores = {
        name: sum(any(normalize(item) in headings for item in aliases)
                  for aliases in profile["columns"].values())
        for name, profile in PROFILES.items()
    }
    best = max(scores.values())
    winners = [key for key in scores if scores[key] == best]
    return winners[0] if best >= 2 and len(winners) == 1 else "custom"


def suggest_mapping(columns, fields=ALIASES) -> dict[str, str]:
    """Match exact headings first, then offer conservative typo corrections."""
    available = {normalize(name): name for name in columns}
    selected = {}
    for field in fields:
        for alias in [field, *ALIASES[field]]:
            match = available.pop(normalize(alias), None)
            if match is not None:
                selected[field] = match
                break
    for field in fields:
        if field in selected or field in IDENTITY:
            continue
        choices = [normalize(alias) for alias in [field, *ALIASES[field]]]
        for alias in choices:
            result = process.extractOne(alias, available.keys(), scorer=fuzz.ratio, score_cutoff=90)
            if result:
                selected[field] = available.pop(result[0])
                break
    return selected
