# WellnessPulse Chicago

Weekly retention analytics for independent yoga, Pilates and wellness studios. Built by **Shadabuddin Mohammed**, ChiEAC Data Science Fellow. The local app turns CSV and Excel attendance exports into attendance trends, retention curves and a prioritized list of clients to check in with.

![WellnessPulse overview with synthetic Chicago studios](docs/screens/overview.png)

## Run locally

Use Python 3.12. From the project root on macOS or Linux, run the following commands.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock.txt
python -m streamlit run app/home.py --server.address=127.0.0.1
```

On Windows PowerShell, create the environment with `py -3.12 -m venv .venv`, then run `.venv\Scripts\Activate.ps1` before the two `python -m` commands. Open the local address printed by Streamlit. The bundled synthetic demo starts automatically.

**Try the workflow.** Select a studio, open Returning clients to compare groups by the month they started, then choose Follow-ups and download the CSV. Use Preview Pro to compare plans. To test an upload, extract [demo.zip](data/synthetic/demo.zip) and choose visits.csv and clients.csv in Import data. The owner can also use the [CSV template](data/attendance_template.csv). See the [studio guide](docs/user_guide.md).

**Access.** Uploads use Free by default. Set a private `WELLNESS_PRO_CODE` environment variable or Streamlit secret before starting the app to enable Pro uploads. Enter it in Plans & access. A code is only needed to unlock Pro for uploaded files.

## Privacy and scope

Analysis stays in session memory. The importer uses a fresh salt to hash identifiers, keeps contact details separate for the owner's list and selects only mapped fields. Clear the session when finished. Protect downloaded files. Use synthetic examples for demos and keep health records, payments and private notes out of imports. [Pilot data-use note](docs/pilot_feedback_log.md)

The predictive model was trained on synthetic records. Review each recommendation with studio context. The three vendor-style layouts are fictional examples. Official report headers, real-studio performance and price sensitivity need pilot verification.

## Reproduce the work

```bash
python -m pytest -q
python data/synthetic/generator.py --demo
python -m risk.train
```

The [five-studio archive](data/synthetic/demo.zip) contains 3,000 fictional clients and 194,967 bookings from January 2025 through June 2026, including 165,738 attended visits. It includes 34,585 observations with 30-, 45-, and 60-day churn labels.

The generator uses seed 42 and writes three CSVs under `data/synthetic/generated/demo/`. Omit `--demo` for the six-month starter under `data/synthetic/generated/`. Use `--seed` to vary the simulation or `--output-dir` to choose a directory. Re-running replaces those three files. Training uses the bundled archive and refreshes the evaluation and model JSON. The [analysis notebook](notebooks/attendance_and_retention.ipynb) runs in a Python kernel with the project dependencies.

## Fellowship deliverables

| Stage | Local material |
| --- | --- |
| 1 · Discovery | [Schema](docs/schema.md), [wireframe](docs/wireframe.png), [market note](docs/market_note.md), [synthetic generator](data/synthetic/generator.py) |
| 2 · Ingestion | [Column mapping](docs/mappings.md), [sample exports](tests/fixtures), [validation](ingest/pipeline.py) |
| 3 · Analytics | [Metric definitions](analytics/metrics.md), [SQL](analytics/sql), [tests](tests/test_analytics.py) |
| 4 · Risk | [Rules](risk/rules.py), [model card](risk/model_card.md), [evaluation](docs/evaluation_report.md) |
| 5 · Dashboard | [App](app/home.py), [usability checks](docs/usability_notes.md) |
| 6 · Pilot | [Consent, interview protocol and feedback log](docs/pilot_feedback_log.md) |
| 7 · Delivery | [Local report](docs/final_report.md), [provisional pricing](docs/pricing_recommendation.md) |
| 8 · Handoff | [Maintainer guide](docs/handoff.md), [case study and post drafts](docs/portfolio.md) |

The [original project plan](docs/PROJECT_PLAN.md) records the fellowship goals. The local report describes completed checks and outstanding fieldwork.
