# Maintainer handoff

Use Python 3.12 and the [locked dependencies](../requirements.lock.txt). Run commands from the repository root. The app entry point is [app/home.py](../app/home.py). The demo needs the bundled archive and model file. No external database, accounts, vendor connections or telemetry are needed.

## Start and verify

1. Follow the [README](../README.md). Open the local address printed by Streamlit and confirm the synthetic label. The first demo load reads the synthetic ZIP and subsequent sessions share that public demo only.
2. For Pro uploads set `WELLNESS_PRO_CODE` privately in the process environment or a local ignored `.streamlit/secrets.toml` file before starting. Use **Plans & access** to unlock. Only synthetic data gets the preview switch. The code is a feature gate. Run the app on a trusted local device.
3. Extract the demo ZIP. Select Import data, map visits.csv and clients.csv, and validate. Expect 194,967 bookings and 3,000 attendees. Use the Follow-ups view to download the CSV. Clear the session. Try [broken.csv](../tests/fixtures/broken.csv) to confirm the error shows row numbers.
4. Run `python -m pytest -q`. For a model refresh, run `python -m risk.train` and review both the generated evaluation and the coefficient file. The analytic SQL expects the canonical column names and Chicago wall dates.

## Maintenance

- **New reports** — Verify vendor column names and status definitions. Add a TOML profile under `ingest/mappings` and a tiny fictional fixture, then test automated suggestions and manual corrections. The profiles share a status vocabulary. Avoid assigning a conflicting meaning to an existing alias.
- **Demo refresh** — Run `python data/synthetic/generator.py --demo`. Inspect output under `data/synthetic/generated/demo`. Bundle exactly clients.csv, visits.csv and labels.csv at the root of demo.zip, retrain and update counts, tests and screenshots together.
- **Rules** — Edit the thresholds in `risk/rules.py`. Time windows for missed bookings, visit frequency and instructor exposure are in `analytics/sql/features.sql`. Update the metric guide and rerun tests after any change.
- **Privacy** — Files stay in Streamlit session memory. DuckDB uses an in-memory connection with spill disabled. Clear session discards application state. Streamlit expires disconnected sessions after five seconds. A saved CSV remains under the owner's control. Keep uploads, codes, signed notes, pilot screenshots and contact lists outside the repo. Use synthetic data for every public artifact.
- **Limits** — One attendance file and one optional membership file per import. First worksheet only. Identifiers must be stable and unique across combined studios. Attendance uses Chicago time and US month-first interpretation for ambiguous dates. Repeated identical mapped bookings collapse into one. The latest dated plan per client is used. A person without an attended visit contributes to booking rates only. Instructor absence is inferred. The demo uses a single class pattern per client.

The release target is local. Future public hosting requires a separate decision, host configuration, consent review and validation on that host.
