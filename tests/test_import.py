from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

from ingest.header_mapper import detect_platform, suggest_mapping
from ingest.pipeline import prepare
from ingest.readers import ImportProblem, read_upload

FIXTURES = Path(__file__).with_name("fixtures")


def upload(name, content=None):
    source = BytesIO((FIXTURES / name).read_bytes() if content is None else content)
    source.name = name
    return read_upload(source)


@pytest.mark.parametrize("filename", ["mindbody_sample.csv", "momence_sample.xlsx", "vagaro_sample.csv"])
def test_synthetic_layouts(filename):
    raw = upload(filename)
    assert detect_platform(raw) == filename.split("_")[0]
    mapping = suggest_mapping(raw)
    data = prepare(raw, mapping)
    assert data.visits.booking_status.tolist() == ["attended", "late_cancel", "no_show"]
    assert data.visits.visit_datetime.dt.hour.tolist() == [6, 6, 6]
    assert data.visits.client_id.nunique() == 2
    assert data.clients.client_id.tolist() == [data.visits.client_id.iloc[0]]
    assert len(data.contacts) == 2


def test_friendly_row_numbers_and_missing_headings():
    raw = upload("broken.csv")
    mapping = suggest_mapping(raw)
    with pytest.raises(ImportProblem, match="rows 2, 3"):
        prepare(raw, mapping)
    raw["Date"] = "2025-04-01"
    with pytest.raises(ImportProblem, match="rows 3"):
        prepare(raw, mapping)
    with pytest.raises(ImportProblem, match="heading"):
        upload("bad.csv", b"Date,,Date\n1,2,3")
    with pytest.raises(ImportProblem, match="read"):
        upload("bad.xlsx", b"broken")


def test_contact_isolation_membership_and_legacy_csv():
    raw = upload("demo.csv", (
        "Client Name\tClient Email\tDate\tTime\tClass\tStatus\tNotes\tZIP\n"
        "Test André\tA@example.com\t2026-03-01\t09:30\tFlow\tattended\tprivate\t60601\n"
        "Test André\ta@example.com\t2026-04-02\t09:30\tFlow\tattended\tprivate\t60601\n"
    ).encode("cp1252"))
    members = pd.DataFrame({"Email": ["a@example.com"], "Membership": ["monthly"],
                            "Plan Start": ["2026-03-01"], "Plan End": ["2026-05-01"]})
    data = prepare(raw, suggest_mapping(raw), members, suggest_mapping(members))
    assert data.clients.membership_type.tolist() == ["unlimited_monthly"]
    assert data.contacts.client.tolist() == ["Test André"]
    assert data.visits.visit_datetime.dt.strftime("%H:%M %z").tolist() == ["09:30 -0600", "09:30 -0500"]
    assert data.visits.client_id.nunique() == 1
    assert data.visits.client_id.str.fullmatch("[0-9a-f]{64}").all()
    assert data.visits.client_id.iloc[0] != prepare(raw, suggest_mapping(raw)).visits.client_id.iloc[0]
    for table in (data.visits, data.clients):
        for value in ("André", "@example.com", "60601", "private"):
            assert value not in table.to_csv()


def test_status_override_and_ambiguous_wall_time():
    raw = pd.DataFrame({"Client ID": ["42"], "Class": ["Flow"], "Status": ["Booked"],
                        "Date": ["2026-11-01 01:15"]})
    with pytest.raises(ImportProblem, match="Chicago time"):
        prepare(raw, suggest_mapping(raw))
    raw["Date"] = "2026-11-01T01:15:00-05:00"
    result = prepare(raw, suggest_mapping(raw), status_overrides={"booked": "attended"})
    assert result.visits.booking_status.iloc[0] == "attended"
