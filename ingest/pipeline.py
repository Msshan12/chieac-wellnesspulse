from dataclasses import dataclass
from hashlib import sha256
import secrets

import pandas as pd
import pandera.pandas as pa

from .header_mapper import PLAN, STATUS_MAP, normalize
from .readers import ImportProblem

ZONE = "America/Chicago"
VISIT_SCHEMA = pa.DataFrameSchema({
    "client_id": pa.Column(str, pa.Check.str_length(64, 64)),
    "class_name": pa.Column(str, pa.Check.str_length(min_value=1)),
    "booking_status": pa.Column(str, pa.Check.isin(set(STATUS_MAP.values()))),
    "visit_datetime": pa.Column(pd.DatetimeTZDtype(tz=ZONE)),
})


@dataclass
class Dataset:
    visits: pd.DataFrame
    clients: pd.DataFrame
    contacts: pd.DataFrame
    notes: list[str]


def require_valid(mask: pd.Series, message: str):
    if mask.any():
        rows = ", ".join(map(str, mask.index[mask][:5]))
        raise ImportProblem(f"{message} Affected rows — {int(mask.sum()):,}. Check rows {rows}.")


def select_fields(frame, mapping):
    chosen = {source: field for field, source in mapping.items() if source}
    if len(chosen) != sum(bool(source) for source in mapping.values()):
        raise ImportProblem("Use each source column once. Check the selected headings.")
    return pd.DataFrame({
        field: frame[source].astype("string").fillna("").str.strip().astype(str)
        for source, field in chosen.items()
    }, index=frame.index)


def identity_field(frame):
    if "client_id" in frame:
        return "client_id"
    if "email" in frame:
        return "email"
    if {"client_name", "phone"} <= set(frame):
        return "name and phone"
    raise ImportProblem("Map a client ID, an email address, or both a name and a phone number.")


def identify(frame, salt):
    field = identity_field(frame)
    if field == "name and phone":
        phone = frame.phone.str.replace(r"\D", "", regex=True)
        require_valid(phone.eq("") | frame.client_name.eq(""), "Missing name or phone.")
        values = frame.client_name.str.casefold() + "|" + phone
    else:
        values = frame[field]
        if field == "email":
            values = values.str.casefold()
        require_valid(values.eq(""), "Missing client identifier.")
    lookup = {value: sha256(salt + value.encode()).hexdigest() for value in values.unique()}
    return values.map(lookup)


def local_times(frame):
    text = frame.visit_datetime
    if "visit_time" in frame:
        text = (text.str.replace(r" 00:00:00$", "", regex=True) + " " + frame.visit_time).str.strip()
    aware = text.str.contains(r"(?:Z|[+-]\d\d:?\d\d)$", case=False)
    local = pd.to_datetime(text[~aware], format="mixed", errors="coerce")
    local = local.dt.tz_localize(ZONE, ambiguous="NaT", nonexistent="NaT")
    absolute = pd.to_datetime(text[aware], format="mixed", errors="coerce", utc=True)
    result = pd.concat([local, absolute.dt.tz_convert(ZONE)]).reindex(frame.index)
    require_valid(result.isna(), "Missing or invalid visit date. Use a date and Chicago time.")
    return result


def memberships(frame, keys):
    if not any(field in frame for field in PLAN):
        raise ImportProblem("Select at least one membership column, or remove the second file.")
    plans = pd.DataFrame({"client_id": keys})
    aliases = {
        "drop in": "drop_in", "class pack": "class_pack", "unlimited": "unlimited_monthly",
        "monthly": "unlimited_monthly", "unlimited monthly": "unlimited_monthly",
        "intro": "intro_offer", "intro offer": "intro_offer", "": "",
    }
    if "membership_type" in frame:
        plans["membership_type"] = frame.membership_type.map(normalize).map(aliases).fillna("other")
    for field in ("membership_start", "membership_end"):
        if field in frame:
            plans[field] = pd.to_datetime(frame[field], format="mixed", errors="coerce").dt.normalize()
            require_valid(frame[field].ne("") & plans[field].isna(), "Check membership dates.")
        else:
            plans[field] = pd.NaT
    require_valid(plans.membership_start > plans.membership_end, "Plan ends before its start.")
    if "expected_visits" in frame:
        count = pd.to_numeric(frame.expected_visits, errors="coerce")
        require_valid(frame.expected_visits.ne("") & ~count.gt(0), "Expected visits must be positive.")
        plans["expected_visits"] = count
    return plans.sort_values("membership_start", na_position="first", kind="stable").drop_duplicates(
        "client_id", keep="last"
    )


def prepare(raw, mapping, member_raw=None, member_mapping=None, status_overrides=None) -> Dataset:
    """Keep owner contact details outside both analytical tables."""
    salt = secrets.token_bytes(32)
    frame = select_fields(raw, mapping)
    required = {"visit_datetime", "class_name", "booking_status"}
    if not required <= set(frame):
        raise ImportProblem("Map visit date, class and booking status before continuing.")
    if frame.empty:
        raise ImportProblem("Choose a file with bookings.")
    keys = identify(frame, salt)
    contacts = pd.DataFrame({"client_id": keys})
    contacts["client"] = frame.get("client_name", frame.get("client_id", frame.get("email")))
    contacts["email"] = frame.get("email", "")
    contacts["phone"] = frame.get("phone", "")
    contacts["client"] = contacts.client.mask(contacts.client.eq(""), keys.str[:10])
    contacts = contacts.drop_duplicates("client_id", keep="last").set_index("client_id")

    visits = pd.DataFrame({"client_id": keys, "visit_datetime": local_times(frame)})
    visits["class_name"] = frame.class_name.str.casefold().str.replace(r"\s+", " ", regex=True)
    require_valid(visits.class_name.eq(""), "Missing class name.")
    lookup = {**STATUS_MAP, **(status_overrides or {})}
    visits["booking_status"] = frame.booking_status.map(normalize).map(lookup)
    require_valid(visits.booking_status.isna(), "Unknown booking status. Confirm the status mapping.")
    visits["location"] = frame.location.replace("", "Main") if "location" in frame else "Main"
    visits["instructor"] = frame.instructor.replace("", None) if "instructor" in frame else None
    categories = visits.class_name.str.extract(
        r"(yoga|flow|pilates|reformer|barre|meditation)", expand=False
    ).replace({"flow": "yoga", "reformer": "pilates"}).fillna("other")
    if "class_category" in frame:
        categories = frame.class_category.str.lower().replace("", None).fillna(categories)
    visits["class_category"] = categories
    try:
        VISIT_SCHEMA.validate(visits)
    except pa.errors.SchemaError:
        raise ImportProblem("Check the date, class and booking status mappings.") from None

    notes = []
    duplicates = visits.duplicated().sum()
    if duplicates:
        notes.append(f"Removed {duplicates:,} repeated bookings with identical mapped fields.")
        visits = visits.drop_duplicates()
    attended = visits.loc[visits.booking_status == "attended"]
    if attended.empty:
        raise ImportProblem("No attended bookings found. Check the attendance status column.")
    clients = attended.groupby("client_id", as_index=False).visit_datetime.min()
    clients["first_visit_date"] = clients.pop("visit_datetime").dt.tz_localize(None).dt.normalize()
    if member_raw is not None:
        extra = select_fields(member_raw, member_mapping)
        if identity_field(extra) != identity_field(frame):
            raise ImportProblem("Choose the same kind of client identifier in both files.")
        plans = memberships(extra, identify(extra, salt))
        matched = clients.client_id.isin(plans.client_id).sum()
        if not matched:
            raise ImportProblem("No memberships matched. Check the client identifiers in both files.")
        notes.append(f"Matched membership records for {matched:,} of {len(clients):,} attendees.")
    elif any(field in frame for field in PLAN):
        plans = memberships(frame, keys)
    else:
        plans = pd.DataFrame(columns=["client_id"])
    clients = clients.merge(plans, how="left", on="client_id", validate="one_to_one")
    for field in PLAN:
        if field not in clients:
            clients[field] = pd.NaT if field in ("membership_start", "membership_end") else None
    clients["expected_visits"] = pd.to_numeric(clients.expected_visits, errors="coerce")
    return Dataset(visits.reset_index(drop=True), clients, contacts, notes)
