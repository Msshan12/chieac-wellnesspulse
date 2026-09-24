# WellnessPulse Chicago

Client retention predictor for independent yoga, Pilates, and wellness studios. Built as a ChiEAC Data Science Fellowship project (Sept–Nov 2026).

Upload your studio's attendance export and see who is about to stop coming, why, and what to do about it this week.

## Privacy

Uploaded files are processed in memory only and never saved. Names, emails, and phone numbers are replaced with salted hashes before analysis. All public demos use synthetic data.

## Run locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/home.py
```

## Plan

See [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md).
