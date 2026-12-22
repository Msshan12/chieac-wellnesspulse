import csv
from io import StringIO
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from app.views import csv_download


def test_csv_escapes_spreadsheet_commands():
    report = pd.DataFrame({"Client": ["=1+1", "  @name", "Alex"], "Risk (%)": [22, 32, 35]})
    rows = list(csv.DictReader(StringIO(csv_download(report).decode("utf-8-sig"))))
    assert [row["Client"] for row in rows] == ["'=1+1", "'  @name", "Alex"]
    assert rows[0]["Risk (%)"] == "22"


def test_demo_navigation_and_free_access():
    root = Path(__file__).resolve().parents[1]
    app = AppTest.from_file(str(root / "app/home.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "Overview"
    assert len(app.get("download_button")) == 1

    def navigate(label):
        next(button for button in app.button if button.label == label).click().run()
        assert not app.exception

    navigate("See return trends")
    assert app.title[0].value == "Returning clients"
    assert any("8 of 10" in m.value for m in app.markdown)
    navigate("Back to overview")
    navigate("Use my own data")
    assert len(app.get("file_uploader")) == 2
    navigate("Back to overview")
    navigate("Review follow-ups")
    assert app.title[0].value == "Follow-ups"
    assert len(app.dataframe[0].value) > 10
    assert "Risk (%)" in app.dataframe[0].value
    next(toggle for toggle in app.toggle if toggle.label == "Preview Pro").set_value(False).run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 10
    assert "Risk (%)" not in app.dataframe[0].value
    assert not app.get("download_button")
    navigate("Import data")
    assert len(app.get("file_uploader")) == 2
