from pathlib import Path

import streamlit as st

from ingest.header_mapper import (
    IDENTITY, PLAN, STATUS_MAP, detect_platform, normalize, suggest_mapping,
)
from ingest.pipeline import prepare
from ingest.readers import ImportProblem, read_upload

TEMPLATE = Path(__file__).resolve().parents[1] / "data/attendance_template.csv"
LABELS = {
    "visit_datetime": "Visit date or timestamp", "visit_time": "Separate time",
    "class_name": "Class", "client_id": "Client ID", "booking_status": "Booking status",
    "client_name": "Client name", "expected_visits": "Visits in plan",
}


def column_inputs(frame, fields, key):
    suggestions = suggest_mapping(frame, fields)
    columns = st.columns(3)
    mapping = {}
    options = [None, *list(frame)]
    for index, field in enumerate(fields):
        with columns[index % 3]:
            mapping[field] = st.selectbox(
                LABELS.get(field, field.replace("_", " ").capitalize()),
                options, index=options.index(suggestions.get(field)),
                format_func=lambda value: value or "Skip", key=f"{key}_{field}",
            )
    return mapping


def import_page():
    st.title("Import attendance")
    st.subheader("1. Choose your attendance file")
    st.write("Use a CSV or Excel (.xlsx) file with headings in the first row and one row per booking.")
    st.caption("Include a date, class, booking status and client ID or email. "
               "You can also identify clients by name and phone together.")
    st.download_button("Download CSV template", TEMPLATE.read_bytes(), "attendance_template.csv",
                       "text/csv", icon=":material/download:", on_click="ignore")
    st.caption("Leave out health notes and payment details. Files stay in memory for this session.")
    attendance = st.file_uploader("Attendance", type=["csv", "xlsx"], max_upload_size=40)
    with st.expander("Add a membership file (optional)"):
        st.write("Use the same client identifier in both files to see plan usage.")
        extra = st.file_uploader("Memberships (optional)", type=["csv", "xlsx"], max_upload_size=20)
    if attendance is None:
        return
    try:
        raw = read_upload(attendance)
        members = read_upload(extra) if extra else None
        st.subheader("2. Check the column names")
        st.caption(f"{len(raw):,} bookings · Suggested layout — {detect_platform(raw)}. "
                   "We matched the headings we recognized. Correct any that look wrong.")
        key = attendance.file_id
        mapping = column_inputs(raw, ["visit_datetime", "class_name", "booking_status"], key)
        st.write("How do you identify a client?")
        mapping.update(column_inputs(raw, IDENTITY[:2], key))
        with st.expander("Use name and phone instead", expanded=not any(mapping[k] for k in IDENTITY[:2])):
            st.caption("Choose Skip for both ID and email above to use this option.")
            mapping.update(column_inputs(raw, IDENTITY[2:], key))
        with st.expander("Time, instructor, studio and category (optional)"):
            mapping.update(column_inputs(raw, ["visit_time", "instructor", "location", "class_category"], key))
        plan_mapping = None
        if extra:
            st.subheader("Membership columns")
            plan_mapping = column_inputs(members, IDENTITY + PLAN, extra.file_id)
        else:
            with st.expander("Memberships in this file"):
                mapping.update(column_inputs(raw, PLAN, key))

        overrides = {}
        if mapping["booking_status"]:
            statuses = raw[mapping["booking_status"]].astype(str).map(normalize)
            unknown = [value for value in statuses.unique() if value and value not in STATUS_MAP]
            if len(unknown) > 15:
                raise ImportProblem("Too many unknown statuses. Check the booking status column.")
            if unknown:
                st.write("Confirm the meaning of these booking statuses.")
            for index, value in enumerate(unknown):
                overrides[value] = st.selectbox(
                    f"Status “{value[:60]}”", [None, "attended", "early_cancel", "late_cancel", "no_show"],
                    format_func=lambda status: status.replace("_", " ").capitalize() if status else "Choose status",
                    key=f"{key}_status_{index}_{value[:60]}",
                )
        st.subheader("3. Open your dashboard")
        st.caption("We’ll check your file first. If anything is missing, you can fix it here and try again.")
        if st.button("Validate and load", type="primary", icon=":material/check:"):
            with st.spinner("Checking attendance…"):
                return prepare(raw, mapping, members, plan_mapping, overrides)
    except ImportProblem as exc:
        st.error(str(exc))
    except (ValueError, OverflowError, TypeError, AttributeError):
        st.error("Check that the mapped columns use consistent dates, times and values.")
