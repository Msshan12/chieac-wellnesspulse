from contextlib import contextmanager
from pathlib import Path

import duckdb
import pandas as pd

SQL = Path(__file__).with_name("sql")


def query(conn, name):
    return conn.execute((SQL / f"{name}.sql").read_text()).df()


@contextmanager
def warehouse(visits, clients, as_of=None):
    """Use Chicago wall time for all calendar metrics. Keep temporary tables in RAM."""
    local = visits.copy()
    local["visit_datetime"] = local.visit_datetime.dt.tz_localize(None)
    cutoff = pd.Timestamp(as_of or local.visit_datetime.max()).date()
    # A single worker avoids a DuckDB 1.5 window-finalization race on small groups.
    with duckdb.connect(config={"threads": 1, "temp_directory": ""}) as conn:
        conn.execute("SET enable_external_access = false")
        conn.register("raw_visits", local)
        conn.register("clients", clients)
        conn.execute("CREATE TEMP TABLE params AS SELECT ?::DATE AS cutoff", [cutoff])
        conn.execute((SQL / "history.sql").read_text())
        yield conn


def analyze(visits, clients, as_of=None):
    with warehouse(visits, clients, as_of) as conn:
        return {
            name: query(conn, name)
            for name in ("weekly", "monthly", "cohorts", "early_retention", "gaps",
                         "breakdowns", "locations", "features")
        }
