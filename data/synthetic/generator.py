"""Generate reproducible starter or five-studio attendance data for WellnessPulse."""

import argparse
import csv
from bisect import bisect_right
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

import numpy as np
from faker import Faker


START_DATE = date(2025, 1, 1)
END_DATE = date(2025, 6, 30)
CLIENT_COUNT = 300
CHICAGO = ZoneInfo("America/Chicago")
DAY = timedelta(days=1)
DEMO_END = date(2026, 6, 30)
DEPARTURE = date(2025, 10, 1)
STUDIOS = (
    "Logan Square Flow",
    "Hyde Park Balance",
    "Pilsen Movement",
    "Ravenswood Stretch",
    "Andersonville Studio",
)
CLIENTS_PER_STUDIO = 600
STATUSES = ("attended", "late_cancel", "early_cancel", "no_show")


@dataclass(frozen=True)
class Schedule:
    weekdays: range
    class_time: time
    class_name: str
    category: str
    attendance_probability: float
    demo_hours: tuple[int, ...]


SCHEDULES = (
    Schedule(range(5), time(8), "morning flow", "yoga", 0.50, (6, 7, 8)),
    Schedule(range(5, 7), time(10), "weekend reformer", "pilates", 0.50, (9, 10, 11)),
    Schedule(range(5), time(12), "lunchtime barre", "barre", 0.12, (12,)),
)


def eligible_class_dates(
    rng: np.random.Generator, class_dates: list[date]
) -> list[date]:
    """Return the first visit and eligible class dates for a new client."""
    # Spread first visits over four months, leaving room for return visits.
    latest_first_visit = START_DATE + timedelta(days=119)
    enrollment_slots = bisect_right(class_dates, latest_first_visit)
    first_index = int(rng.integers(enrollment_slots))
    first_visit = class_dates[first_index]
    last_possible_visit = END_DATE
    if rng.random() < 0.35:
        earliest_exit = first_visit + timedelta(days=14)
        exit_offset = int(rng.integers((END_DATE - earliest_exit).days + 1))
        last_possible_visit = earliest_exit + timedelta(days=exit_offset) - DAY

    last_index = bisect_right(class_dates, last_possible_visit)
    return class_dates[first_index:last_index]


def churn_labels(
    visit_dates: list[date], observation_dates: list[date], horizons: tuple[int, ...] = (45,)
) -> Iterator[tuple[date, *tuple[int, ...]]]:
    """Label sorted attended dates at month-ends with complete follow-up."""
    for observation in observation_dates:
        next_visit_index = bisect_right(visit_dates, observation)
        if next_visit_index == 0:
            continue

        next_visit = visit_dates[next_visit_index] if next_visit_index < len(visit_dates) else date.max
        gap = (next_visit - observation).days
        yield observation, *(int(gap > horizon) for horizon in horizons)


def seasonal_factor(day: date) -> float:
    if day.month == 1:
        return 1.3
    if day.month in (6, 7, 8):
        return 0.8
    if day.month == 12 and day.day >= 20:
        return 0.45
    return 1.0


def demo_bookings(
    rng: np.random.Generator,
    schedule: Schedule,
    dates: list[date],
    instructor_leaves: bool,
) -> tuple[list[tuple[date, str]], tuple[str, date | None, date | None]]:
    """Simulate one client's bookings and most recent membership."""
    # Start with an existing client base, then add new clients through month 16.
    signup_end = date(2025, 1, 31) if rng.random() < 0.4 else date(2026, 4, 30)
    first_index = int(rng.integers(bisect_right(dates, signup_end)))
    first = dates[first_index]
    bookings = [(first, "attended")]
    plan = str(rng.choice(("drop_in", "class_pack", "unlimited_monthly", "intro_offer")))
    plan_start = first
    if plan == "intro_offer":
        # A two-visit trial either ends or converts to a regular membership.
        trial_end = first + 13 * DAY
        trial_slots = dates[first_index + 1 : bisect_right(dates, trial_end)]
        bookings.append((trial_slots[int(rng.integers(len(trial_slots)))], "attended"))
        if rng.random() < 0.5:
            return bookings, (plan, first, trial_end)
        plan = str(rng.choice(("class_pack", "unlimited_monthly")))
        plan_start = dates[bisect_right(dates, trial_end)]
        bookings.append((plan_start, "attended"))

    # Keep the first visit and any trial/conversion visits intact.
    guaranteed = len(bookings)
    candidates = dates[bisect_right(dates, bookings[-1][0]) :]
    draws = rng.random(len(candidates))
    booked = [
        day for day, draw in zip(candidates, draws)
        if draw < schedule.attendance_probability * seasonal_factor(day)
    ]
    statuses = rng.choice(STATUSES, size=len(booked), p=(0.85, 0.05, 0.06, 0.04))
    bookings.extend(zip(booked, statuses.tolist()))

    stop = DEMO_END + DAY
    if rng.random() < 0.35:
        stop = first + int(rng.integers(30, (DEMO_END - first).days + 1)) * DAY
    if instructor_leaves and stop >= DEPARTURE:
        recent_visits = sum(
            DEPARTURE - 60 * DAY <= day < DEPARTURE and status == "attended"
            for day, status in bookings
        )
        if recent_visits >= 4 and rng.random() < 0.4:
            stop = min(stop, DEPARTURE + int(rng.integers(60)) * DAY)

    bookings = [(day, status) for day, status in bookings if day < stop]
    # Give some leavers a final missed pair and some continuing clients a mid-plan pair.
    leaving = stop <= DEMO_END
    if len(bookings) >= guaranteed + 3 and rng.random() < (0.35 if leaving else 0.1):
        index = len(bookings) - 2 if leaving else int(rng.integers(guaranteed, len(bookings) - 2))
        if bookings[index + 1][0] - bookings[index][0] < 30 * DAY:
            bookings[index] = (bookings[index][0], "late_cancel")
            bookings[index + 1] = (bookings[index + 1][0], "no_show")

    if plan == "drop_in":
        return bookings, (plan, None, None)
    # Consecutive renewals form one period. Include the last booked class.
    period = 30 if plan == "unlimited_monthly" else 90
    periods_used = (bookings[-1][0] - plan_start).days // period + 1
    return bookings, (plan, plan_start, plan_start + (periods_used * period - 1) * DAY)


@dataclass
class ClientHistory:
    schedule: Schedule
    studio: str
    class_time: time
    bookings: list[tuple[date, str]]
    membership: tuple[str, date | None, date | None] | tuple[()] = ()
    instructor: str | None = None
    replacement: str | None = None


def client_histories(seed: int, days: list[date], demo: bool) -> Iterator[ClientHistory]:
    rng = np.random.default_rng(seed)
    class_dates = [
        [day for day in days if day.weekday() in schedule.weekdays]
        for schedule in SCHEDULES
    ]
    count = CLIENTS_PER_STUDIO * len(STUDIOS) if demo else CLIENT_COUNT
    if demo:
        fake = Faker("en_US")
        fake.seed_instance(seed)
        instructors = {
            (studio, hour): fake.unique.name()
            for studio in STUDIOS
            for schedule in SCHEDULES
            for hour in schedule.demo_hours
        }
        replacement = fake.unique.name()

    for index in range(count):
        schedule_index = int(rng.choice(len(SCHEDULES), p=(0.45, 0.30, 0.25)))
        schedule = SCHEDULES[schedule_index]
        dates = class_dates[schedule_index]
        if demo:
            studio = STUDIOS[index // CLIENTS_PER_STUDIO]
            hour = int(rng.choice(schedule.demo_hours))
            leaves = studio == STUDIOS[0] and hour == 6
            bookings, membership = demo_bookings(rng, schedule, dates, leaves)
            yield ClientHistory(
                schedule, studio, time(hour), bookings, membership,
                instructor=instructors[studio, hour],
                replacement=replacement if leaves else None,
            )
        else:
            first, *returns = eligible_class_dates(rng, dates)
            bookings = [(first, "attended")]
            bookings.extend(
                (day, "attended") for day in returns
                if rng.random() < schedule.attendance_probability
            )
            yield ClientHistory(schedule, "Main", schedule.class_time, bookings)


def write_tables(directory: Path, seed: int, demo: bool) -> None:
    end = DEMO_END if demo else END_DATE
    horizons = (45, 30, 60) if demo else (45,)
    days = [START_DATE + i * DAY for i in range((end - START_DATE).days + 1)]
    latest_observation = end - max(horizons) * DAY
    observations = [day for day in days if (day + DAY).day == 1 and day <= latest_observation]

    client_columns = ["client_id", "first_visit_date", "home_location"]
    visit_columns = [
        "client_id", "visit_datetime", "class_name", "class_category", "location", "booking_status",
    ]
    if demo:
        client_columns.extend(["membership_type", "membership_start", "membership_end"])
        visit_columns.append("instructor")
    label_columns = [f"churned_next_{horizon}d" for horizon in horizons]

    with (
        (directory / "clients.csv").open("w", newline="", encoding="utf-8") as clients,
        (directory / "visits.csv").open("w", newline="", encoding="utf-8") as visits,
        (directory / "labels.csv").open("w", newline="", encoding="utf-8") as labels,
    ):
        client_writer = csv.writer(clients)
        visit_writer = csv.writer(visits)
        label_writer = csv.writer(labels)
        client_writer.writerow(client_columns)
        visit_writer.writerow(visit_columns)
        label_writer.writerow(["client_id", "observation_date", *label_columns])

        for number, history in enumerate(client_histories(seed, days, demo), start=1):
            client_id = f"synthetic-{number:04d}"
            attended = [day for day, status in history.bookings if status == "attended"]
            client_writer.writerow((client_id, attended[0], history.studio, *history.membership))
            for day, status in history.bookings:
                visit_time = datetime.combine(day, history.class_time, CHICAGO)
                row = [
                    client_id, visit_time.isoformat(), history.schedule.class_name,
                    history.schedule.category, history.studio, status,
                ]
                if history.instructor:
                    instructor = history.instructor
                    if history.replacement and day >= DEPARTURE:
                        instructor = history.replacement
                    row.append(instructor)
                visit_writer.writerow(row)

            for label in churn_labels(attended, observations, horizons):
                label_writer.writerow((client_id, *label))


def generate(output_dir: Path, seed: int, *, demo: bool = False) -> None:
    """Finish generating all three tables before replacing any existing files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir) as staging:
        stage = Path(staging)
        write_tables(stage, seed, demo)
        for path in stage.iterdir():
            path.replace(output_dir / path.name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--demo", action="store_true", help="Generate five studios over 18 months."
    )
    parser.add_argument("--seed", type=int, default=42, help="Non-negative random seed (default: 42)")
    parser.add_argument(
        "--output-dir", type=Path,
        help="Directory for the three CSVs. Existing files with those names are replaced.",
    )
    args = parser.parse_args()
    if args.seed < 0:
        parser.error("--seed must be non-negative")
    default_dir = Path(__file__).resolve().parent / "generated"
    output_dir = args.output_dir or (default_dir / "demo" if args.demo else default_dir)
    generate(output_dir, args.seed, demo=args.demo)
    print(f"Wrote clients.csv, visits.csv, and labels.csv to {output_dir}")


if __name__ == "__main__":
    main()
