# WellnessPulse Chicago — Day-by-Day Build Plan

Personal working plan derived from the ChiEAC Fellow Project Brief (issued Sept 22, 2026).
Budget: **15–20 focused hours/week ≈ 3–4 hours per weekday**. Every Friday: gate package + update email to benjamin@chieac.org by **5:00 p.m. Central**.

**Key dates**
| | |
|---|---|
| Prep (optional, now) | Wed Sep 23 – Sun Sep 27 |
| Week 1 starts | Mon Sep 28 |
| Real studio export processed (hard requirement) | by Fri Nov 6 |
| Core build closes, no new features after | Fri Nov 13 |
| Hard stop | Fri Nov 20 |

**If behind, cut in this order:** PDF summary → location comparison charts → SHAP → survival curves.
**Never cut:** ingestion + validation, core SQL metrics, rule-based at-risk list, dashboard, real-studio pilot.

---

## How to read this plan

Each week has:
- **Learn first** — concepts you need, explained plainly, with what to read/watch. Do this before building.
- **Day-by-day** — concrete tasks with a rough hour budget and a "done when" check.
- **Gate checklist** — what Dr. Drury will check on Friday.

Every Friday's email uses the template in the brief (Appendix C): Done / Gate status / Next week / Blockers / LinkedIn link.

**Daily habit (15 min, every day):** `git pull` → work → commit small with clear messages (`feat: add header mapper`, `test: no-show rate`, `docs: metrics.md`) → `git push` → write 2–3 lines in `docs/devlog.md` (what you did, what broke, what's next). The devlog makes Friday emails and LinkedIn posts 5-minute jobs.

**Blocker rule:** stuck for more than ~2 hours on one thing → ask (mentor, forum, AI). Stuck for 48 hours → tell Dr. Drury. This is in the brief.

---

## Prep Week (Wed Sep 23 – Sun Sep 27) — fix the foundation

You already started the repo. A few things to fix before Week 1 so they don't bite you later:

| Issue found in the current repo | Why it matters | Fix |
|---|---|---|
| `venv/` is committed to git (~3,700 files) | Repos should never contain environments; it bloats the repo and breaks on other machines | Add `venv/` to `.gitignore`, then `git rm -r --cached venv` and commit |
| `requirement.txt` | Tools (Streamlit Cloud, pip) look for `requirements.txt` | Rename to `requirements.txt`; pin versions later with a lockfile |
| `readme.md` is a folder, not a file | GitHub won't show it | Delete the folder, create `README.md` file |
| `data/synthrtic` | Typo | Rename to `data/synthetic` |
| No GitHub remote | Nothing is backed up; Dr. Drury needs access day 1 | Create private repo `chieac-wellnesspulse` on GitHub and push |

Also this week (≈4–6 hrs total, only if you have time):
- Read the brief twice (the brief itself tells you to). Highlight every noun that becomes code: *visits, clients, client_id, booking_status, churn label, reason code*.
- Install: Python 3.11+, VS Code (+ Python, Jupyter, and "SQLTools"/DuckDB extensions), Git, a GitHub account.
- Skim tutorials (1 hr each max): **pandas "10 minutes to pandas"**, **Streamlit "Get started"**, **DuckDB "Python API" page**.
- Read your offer letter's ownership section (brief §12) so you can ask about it in check-in #1.

---

## Week 1 — Discovery, schema, synthetic data (Mon Sep 28 – Fri Oct 2)

**Gate 1:** schema documented; synthetic dataset generated (5 studios, 18 months) with ground-truth churn labels; README states the plan.
**Deliver:** repo link, `schema.md`, demo dataset, market note, wireframe, LinkedIn post 1.

### Learn first
- **Churn / retention:** a client "churns" when they stop coming. Retention = share who keep coming. Studios don't have a "cancel" button for drop-ins, so we *define* churn: **no attended visit in the next 45 days**.
- **Canonical schema:** every booking platform names columns differently ("Client Name", "Customer", "Member"). We pick *one* standard set of column names (brief §4.2) and translate everything into it.
- **Synthetic data:** fake-but-realistic data you generate with code. Because you wrote the rules, you *know* who churned — that's "ground truth", which lets you test your metrics and model.
- **Hashing (SHA-256 + salt):** turns "jane@x.com" into a random-looking string that can't be reversed. A salt is a random value added so the same email gives a different hash in each session.

### Day 1 — Mon Sep 28 (≈3.5 h)
1. Re-read the brief with a notebook. Write **5 questions** for ChiEAC. Good candidates:
   - Can I get a Mindbody/Momence/Vagaro sandbox or a sample export from a partner studio?
   - Which ChiEAC-network studios are likely pilot candidates for week 6, and when can outreach start?
   - Should the repo live in the ChiEAC GitHub org?
   - Is the 15–20 hr/week scope right for my availability? (be honest)
   - Ownership question from the offer letter, if any.
2. Confirm GitHub repo is private, add **benjamin@chieac.org** as admin collaborator.
3. Environment: recreate a clean venv (`python -m venv .venv`), `pip install -r requirements.txt`, then `pip freeze > requirements.lock.txt` (or use `uv` + commit `uv.lock`). Commit it.
4. Run `streamlit run app/home.py` — confirm hello-world works.
5. GitHub → Projects → new board. Milestones **Gate 1 … Gate 8** with the Friday dates (Oct 2, 9, 16, 23, 30, Nov 6, 13, 20).
6. Email Dr. Drury the questions and propose a recurring 30-min weekly check-in slot.
7. Add the project to LinkedIn → Profile → Projects (brief §10.3 says week 1).

✅ Done when: repo pushed, Streamlit runs, board has 8 milestones, questions sent.

### Day 2 — Tue Sep 29 (≈4 h)
1. Create a Google Sheet "Platform export columns", one tab each: **Mindbody, Momence, Vagaro** (bonus: Square Appointments, Punchpass).
2. For each platform, search its help center for "attendance report export", "visit history export", "client list export". Record **every column name** exactly as written, plus date format, and which report it comes from. Screenshot help pages if you can.
3. Write `docs/schema.md`: copy the two tables from brief §4.2 (`visits`, `clients`), then add a mapping table per platform: *platform column → canonical column*. Mark unknowns with `?`.
4. Start `ingest/mappings/mindbody.yaml`, `momence.yaml`, `vagaro.yaml`, e.g.:
   ```yaml
   platform: mindbody
   columns:
     visit_datetime: ["Visit Date", "Class Date"]
     class_name: ["Class Name", "Service"]
     instructor: ["Staff", "Teacher"]
     booking_status: ["Status"]
   status_values:
     attended: ["Signed In", "Completed"]
     late_cancel: ["Late Cancel"]
     no_show: ["No Show", "Missed"]
   ```

✅ Done when: sheet has 3+ platforms, `schema.md` committed, 3 YAML files exist (even if partial).

### Day 3 — Wed Sep 30 (≈4 h)
1. `data/synthetic/generator.py` **v0**: 1 studio, 300 clients, 6 months, attended visits only.
   - Each client gets a type: *morning regular* (visits every ~3 days), *weekend-only* (~7 days), *lunchtime drop-in* (~12 days). Draw gaps from NumPy (`rng.exponential` or `rng.gamma`).
   - Each client gets a "churn date" drawn at random (some never churn). No visits after it. Save that date — that's ground truth.
   - Use `Faker` for names/emails. Use a fixed seed (`np.random.default_rng(42)`) so results are reproducible.
2. In a notebook (`notebooks/01_generator_check.ipynb`), plot **visits per week** and a **visit-gap histogram** with Plotly.
3. Sanity check: does it look like a studio? (Weekly visits roughly stable, gaps mostly 2–14 days with a long tail.) If not, adjust before moving on.

✅ Done when: generator runs in one command and produces `visits.csv` + `clients.csv`, two plots look plausible.

### Day 4 — Thu Oct 1 (≈4.5 h)
1. Scale to **5 fictional Chicago studios, ~3,000 clients, 18 months**. Add:
   - Statuses: attended / late_cancel / early_cancel / no_show (e.g. 85/5/6/4%).
   - Memberships: drop_in, class_pack, unlimited_monthly, intro_offer. Intro-offer clients: some convert, some vanish after 2 visits.
   - Seasonality: January surge (multiply visit probability ×1.3), summer dip (×0.8), holiday lull late Dec.
   - **Instructor departure at month 10** at one studio: ~40% of their regulars churn within 60 days.
   - Late-cancel/no-show streaks before churn for *some* churners, random for some non-churners (so it's a signal, not a giveaway).
   - Instructors, class names, time slots, locations.
2. Write `data/synthetic/labels.csv`: for every client × month-end, `churned_next_45d` = 1 if no attended visit in the next 45 days. Also add 30 and 60-day columns (you'll need them in week 4).
3. Start `docs/market_note.md` — find 3–5 cited stats (Health & Fitness Association/IHRSA, Mindbody or ClassPass benchmark reports, peer-reviewed papers on gym attrition). Note: source, year, exact number, URL. Chicago market size: City of Chicago Data Portal → "Business Licenses" → filter for yoga/Pilates/fitness.

✅ Done when: full dataset generated (check row counts), labels file exists, market note has 3 cited stats.

### Day 5 — Fri Oct 2 (≈3.5 h)
1. **Wireframe** (1 hour, no more): paper or Figma. Pages: Upload & Map → Overview (4 headline numbers + trend chart) → At-Risk list → Classes & Instructors. Photograph/export to `docs/wireframe.png`.
2. **README.md**: what it is, who it's for, privacy posture (in-memory only, hashed IDs, synthetic data for demos), how to run, the 8-week plan table.
3. Finish market note (one page).
4. **LinkedIn post 1** (see template at bottom): the problem + wireframe. Tag @Chicago Education Advocacy Cooperative and @Benjamin Drury.
5. **Gate 1 email** by 5 p.m.

### Gate 1 checklist
- [ ] Repo link (Dr. Drury has admin)  - [ ] `docs/schema.md`  - [ ] generator + generated dataset + labels
- [ ] `docs/market_note.md` (3–5 cited stats)  - [ ] wireframe  - [ ] README  - [ ] LinkedIn post 1

---

## Week 2 — Ingestion and validation (Mon Oct 5 – Fri Oct 9)

**Gate 2:** 3 sample export formats + the synthetic set load cleanly into the canonical schema with a validation report. A deliberately broken file produces readable guidance, not a stack trace.
**Deliver:** ingest module with tests, mapping configs, Google Sheet template, LinkedIn post 2.

### Learn first
- **Ingestion pipeline:** read file → rename columns → clean values → validate → hash PII → hand clean table to analytics. Each step is its own function in its own file so you can test it alone.
- **Fuzzy matching (RapidFuzz):** scores how similar two strings are ("Client Name" vs "client_name" ≈ 90/100). Used to *suggest* a mapping; the user confirms.
- **pandera:** you declare rules ("visit_datetime must be a date, booking_status must be one of these 4 values") and it tells you which rows break them.
- **pytest:** files named `test_*.py` with functions `test_*` that `assert` something. Run `pytest` and it tells you what passes.
- **DuckDB:** a SQL database that runs inside Python with no server. `con.register("visits", df)` and then `con.sql("SELECT ...")`.

### Mon Oct 5 (≈4 h) — Readers
- `ingest/readers.py`: `read_upload(file) -> DataFrame`. Handle CSV and XLSX; try encodings `utf-8`, `utf-8-sig`, `cp1252`, `latin-1`; detect delimiter (`,` `;` `\t`).
- Make **3 fake platform exports** from your synthetic data using the column names you recorded (`tests/fixtures/mindbody_sample.csv`, `momence_sample.xlsx`, `vagaro_sample.csv`), each with a different date format (`09/28/2026 6:00 AM`, `2026-09-28T06:00`, `28-Sep-2026`).
- Tests: each fixture loads with the right row count.

### Tue Oct 6 (≈4 h) — Header mapper
- `ingest/header_mapper.py`: `suggest_mapping(columns, platform=None) -> {canonical: (source_col, score)}`. First check the YAML aliases (exact), then RapidFuzz (`process.extractOne`) with a cutoff (~80).
- Auto-detect platform by which YAML matches the most columns.
- Streamlit: after upload, show one `st.selectbox` per canonical column pre-filled with the suggestion so the owner can override.
- Tests: all 3 fixtures map correctly with no manual override.

### Wed Oct 7 (≈4 h) — Cleaning + validation
- Normalize: parse dates (`pd.to_datetime(..., format="mixed")`) → localize to `America/Chicago`; trim/lowercase class names; map status values to the 4 canonical ones; derive `class_category` from class name keywords ("flow"→yoga, "reformer"→pilates).
- `ingest/validators.py` with pandera schemas for `visits` and `clients`.
- **Turn errors into plain English**: catch `SchemaErrors`, group by problem, return messages like *"We found 212 rows with no date; here are the first five."* Never show the stack trace.
- Make `tests/fixtures/broken.csv` (missing dates, unknown statuses, a blank column) and test that you get friendly messages.

### Thu Oct 8 (≈4 h) — Privacy + DuckDB
- `ingest/hashing.py`: generate a random salt per session (`secrets.token_hex(16)`); `client_id = sha256(salt + normalized(email or name+phone))`. Keep `{client_id: name, email}` **only in `st.session_state`** for the final download.
- Drop at ingest: addresses, full ZIP (keep first 3 → `zip3`), birthdates, card fields, notes.
- Load clean frames into an in-memory DuckDB connection (`duckdb.connect(":memory:")`).
- Tests: no column named like email/phone/name survives; same input + same salt → same hash; different salt → different hash.
- Grep your code for `print(`/`logging` of rows — **never log row contents** (brief §4.5).

### Fri Oct 9 (≈3 h)
- Publish a **Google Sheets attendance template** (columns: Date, Time, Class, Instructor, Client Name, Client Email, Status). Share as view-only "make a copy" link; add a matching YAML.
- Wire it all in Streamlit: Upload → Map → Validation report → "Data loaded: N visits, M clients".
- **LinkedIn post 2:** the column-name chaos across platforms (screenshot your sheet) + mapper demo.
- **Gate 2 email.**

### Gate 2 checklist
- [ ] 3 platform fixtures + synthetic set load into canonical schema  - [ ] broken file → friendly report
- [ ] hashing + PII drop tested  - [ ] mapping YAMLs  - [ ] sheet template  - [ ] LinkedIn post 2

---

## Week 3 — SQL analytics core (Mon Oct 12 – Fri Oct 16)

**Gate 3:** every metric has a definition in `metrics.md` and a pytest check against synthetic ground truth; full metric set runs in **< 5 seconds on 100,000 rows**.
**Deliver:** `analytics/sql/`, `metrics.md`, results notebook, LinkedIn post 3.

### Learn first
- SQL you'll use constantly: `GROUP BY`, `COUNT(DISTINCT ...)`, `DATE_TRUNC('month', ...)`, `CASE WHEN`, `JOIN`, CTEs (`WITH x AS (...)`), and **window functions** (`LAG(visit_datetime) OVER (PARTITION BY client_id ORDER BY visit_datetime)` — this gives the visit gap).
- **Cohort:** a group of clients who started in the same month. Cohort retention = of January's new clients, what % still came in Feb, Mar, …
- Practice: DuckDB's docs + any "SQL window functions" tutorial (Mode Analytics' SQL tutorial is good). 2 hours.

### Mon Oct 12 (≈4 h)
- `analytics/run.py`: loads each `.sql` file and executes it via DuckDB, returns DataFrames.
- `weekly_active_clients.sql`, `monthly_active_clients.sql`, `visits_per_client.sql`.
- Seed `analytics/metrics.md` from brief Appendix B.
- Tests: compute the same metric directly in pandas on the synthetic data and assert equal.

### Tue Oct 13 (≈4 h)
- `recency.sql`, `frequency.sql`, `tenure.sql`, `visit_gaps.sql` (per-client median + studio distribution).
- `cancel_rates.sql`: no-show and late-cancel rates exactly as defined in Appendix B (denominator = attended + late_cancel + no_show).
- Tests for each.

### Wed Oct 14 (≈4 h)
- `class_retention.sql`, `timeslot_retention.sql`, `instructor_retention.sql` (client assigned to their **plurality** instructor).
- Test: the instructor who leaves at month 10 in your synthetic data should show a visible retention drop. If it doesn't, your SQL or generator is wrong — great, the test caught it.

### Thu Oct 15 (≈4 h)
- `cohort_retention.sql` (month c → c+1…c+12), `first_30_60_90.sql`, `membership_utilization.sql`.
- Month-over-month retention.
- **Performance test:** generate a 100k-row dataset; `pytest` asserts all metrics run in < 5 s.

### Fri Oct 16 (≈3 h)
- `notebooks/03_metrics_results.ipynb`: run every metric on synthetic data, one chart each, one sentence of interpretation each.
- Finish `metrics.md` — every metric in plain English an owner could read.
- **LinkedIn post 3:** one surprising chart (cohort curve or gap histogram) and what it means for an owner.
- **Gate 3 email.**

### Gate 3 checklist
- [ ] ~15 `.sql` files  - [ ] every metric in `metrics.md`  - [ ] every metric has a passing test
- [ ] < 5 s on 100k rows  - [ ] results notebook  - [ ] LinkedIn post 3

---

## Week 4 — At-risk scoring and reason codes (Mon Oct 19 – Fri Oct 23)

**Gate 4:** the model beats the rule baseline on **precision in the top 10%** of the synthetic holdout; every flagged client has readable reasons; model card states assumptions and limits.
**Deliver:** risk module, evaluation report, model card, LinkedIn post 4.

### Learn first
- **Baseline:** a simple method (the 7 rules in Appendix A) that the ML model must beat to justify existing.
- **Features:** numbers describing each client *as of an observation date* (days since last visit, visits last 4 weeks vs prior 8, no-show rate, days until membership ends, tenure, % visits with a departed instructor).
- **Data leakage (the #1 beginner mistake):** features must only use data *before* the observation date; the label uses data *after*. Never let the future leak into features.
- **Train/test split by time:** train on earlier months, test on later months (not random rows).
- **Precision@top 10%:** of the 10% of clients the model ranks riskiest, what % really churned. This matters because an owner will only call ~10% of clients.
- **Logistic regression** (simple, explainable) vs **gradient boosting** (usually more accurate). **Calibration** makes a score of 0.7 actually mean ~70%.
- Watch/read: scikit-learn "Getting started", any tutorial on the Telco churn dataset (Kaggle) — do one practice run on Telco on Sunday Oct 18 (2 hrs).

### Mon Oct 19 (≈4 h) — Rules
- `risk/rules.py`: implement all 7 rules from Appendix A with thresholds in a config dict. Each rule returns `(client_id, rule_name, reason_text, suggested_action)`.
- When several fire, keep the top 2 by priority rank.
- Tests: build tiny hand-made datasets where you know exactly which rule should fire.

### Tue Oct 20 (≈4 h) — Labels + features
- `risk/features.py`: `build_features(visits, clients, as_of_date)`. Use monthly observation dates across the 18 months.
- Label: churned in next 45 days (plus 30 and 60 for sensitivity).
- Write a **leakage test**: features for date D must be identical whether or not you delete all data after D.

### Wed Oct 21 (≈4 h) — Models
- `risk/model.py`: time-based split (e.g. train months 1–12, test 13–16; last 45 days can't be labeled).
- Train `LogisticRegression` (with `StandardScaler`) and `HistGradientBoostingClassifier`. Calibrate with `CalibratedClassifierCV`.
- Evaluate: precision@10%, recall@10%, ROC-AUC. Compare to rules. Repeat for 30/45/60-day labels.

### Thu Oct 22 (≈4 h) — Reasons
- `risk/reasons.py`: for each flagged client, produce 1–3 plain-language reasons + one action. Easiest path: reuse the rule texts, plus map the model's top-contributing features to sentences (logistic-regression coefficients × feature value; SHAP only if time allows).
- Merge rules + model into **one at-risk table**: client, risk score, reasons, suggested action, last visit.

### Fri Oct 23 (≈3 h)
- `docs/evaluation_report.md`: table of rules vs LR vs GBM at 30/45/60 days; which you chose and why.
- `risk/model_card.md`: intended use, data (synthetic only so far), label definition, metrics, limits ("trained on synthetic data; real studios may behave differently"), fairness/privacy notes.
- **LinkedIn post 4:** rules vs model precision chart + why every flag has a reason.
- **Gate 4 email.**

### Gate 4 checklist
- [ ] 7 rules implemented & tested  - [ ] model beats rules on precision@10%  - [ ] leakage test passes
- [ ] reasons for every flagged client  - [ ] evaluation report + model card  - [ ] LinkedIn post 4

---

## Week 5 — Dashboard v1, end to end (Mon Oct 26 – Fri Oct 30)

**Gate 5:** upload → download on synthetic set takes < 3 minutes, and **two people outside the project complete it without your help**.
**Deliver:** preview URL, 2-min Loom, usability notes from 2 testers, LinkedIn post 5.

### Learn first
- Streamlit multipage apps (`pages/` folder), `st.session_state`, `@st.cache_data` (safe here because it's in-memory; don't use disk caches), `st.download_button`.
- Plotly Express: `px.line`, `px.bar`, `px.histogram`, `px.imshow` (cohort heatmap).
- **Usability testing:** give someone a task, stay silent, watch, write down where they hesitate.

### Mon Oct 26 (≈4 h)
- Restructure `app/`: `Home.py` (Upload & Map) + `pages/1_Overview.py`, `2_Retention_Trends.py`, `3_At_Risk.py`, `4_Classes_and_Instructors.py`.
- Privacy notice on upload screen (2 sentences, e.g. *"Your file is processed in memory and never saved. Names and emails are replaced with anonymous codes before any analysis, and everything is deleted when you close this tab."*).
- Add a "Try with demo data" button that loads the synthetic set.

### Tue Oct 27 (≈4 h)
- Overview: 4 headline numbers (active clients this month, MoM retention, no-show rate, # at-risk) + trend chart.
- Retention Trends: WAU/MAU line, cohort heatmap, first-30/60/90 bars.
- **Empty states:** if a column (e.g. instructor) is missing, show "Add an Instructor column to unlock this view" instead of crashing.

### Wed Oct 28 (≈4 h)
- At-Risk page: sortable table (name re-attached from session map, risk, reasons, action, last visit); **CSV download** of the re-engagement list.
- Classes & Instructors page.
- **Free vs Pro gating:** `st.text_input("Pro access code")` → `is_pro` flag in session; Free sees top 10 at-risk, rule-based only, summary breakdowns; Pro sees everything (table in brief §3.2). Keep codes in `st.secrets`, not in code.

### Thu Oct 29 (≈4 h)
- Deploy a **preview** to Streamlit Community Cloud (connect GitHub, point at `app/Home.py`, add secrets).
- Draft the **pilot data use note** (one paragraph: what you receive, that it's processed in memory and not stored, synthetic-only for public material, they can withdraw anytime, contact). Send to Dr. Drury for review.
- Recruit 2 testers (friends/classmates not on the project) for Friday or earlier.

### Fri Oct 30 (≈3.5 h)
- Run both usability tests (15 min each). Time them. Record notes in `docs/usability_notes.md`. Fix the top 2 issues.
- Record **2-min Loom** walkthrough.
- **LinkedIn post 5:** 60-second screen recording upload → at-risk list.
- **Gate 5 email.** Include: *pilot outreach draft for approval* (so week 6 starts fast).

### Gate 5 checklist
- [ ] 5 pages working on synthetic data  - [ ] CSV export  - [ ] Free/Pro gating  - [ ] privacy notice
- [ ] preview URL  - [ ] 2 testers < 3 min unaided  - [ ] Loom  - [ ] data use note drafted  - [ ] LinkedIn post 5

---

## Week 6 — Pilot with real Chicago studios (Mon Nov 2 – Fri Nov 6)

**Gate 6:** ≥1 real studio export processed end to end; prioritized feedback log; willingness-to-pay notes from ≥2 owners.
**Deliver:** pilot feedback log, merged fixes, multi-location prototype, LinkedIn post 6.

> ⚠️ This is the riskiest week because it depends on other people. **Start outreach in week 5 (or earlier)** — ideally ask Dr. Drury in week 1–2 for studio introductions. Any message mentioning ChiEAC must be approved by him first.

### Learn first
- **Customer interviews:** ask about past behavior, not hypotheticals. Good questions:
  - "How do you know today when a regular stops coming?"
  - "Last time you lost a regular, what happened?"
  - "Looking at this list, who would you actually contact this week?"
  - "What would make this worth paying for? At $19/month? $49?"
  - "What's missing or confusing?"
- Never screenshot or post anything from real files.

### Mon Nov 2 (≈4 h)
- Follow up with all studio contacts; collect **signed data use notes** before any file arrives.
- Book 20-min interviews (in person or Zoom).
- Prep an interview script and `docs/pilot_feedback_log.md` (columns: studio, issue, severity, fix, status).

### Tue Nov 3 (≈4 h)
- Run first real export **with the owner present or on call** (best: they upload it themselves on your app). Log every mapping/validation failure.
- Fix blocking failures same day (new column aliases, weird date formats, new status labels).

### Wed Nov 4 (≈4 h)
- Second studio export + interview. Keep fixing.
- Start multi-location roll-up prototype (group metrics by `location`; compare side-by-side).

### Thu Nov 5 (≈4 h)
- Third studio if available. Interviews: willingness to pay.
- Prioritize the feedback log (must-fix / should-fix / later). Merge must-fixes.

### Fri Nov 6 (≈3 h)
- Write pricing notes: what each owner said they'd pay and for what.
- **LinkedIn post 6:** 2–3 anonymized quotes + the fix you shipped because of them (name a studio only with written permission).
- **Gate 6 email.**

### Gate 6 checklist
- [ ] ≥1 real export end-to-end  - [ ] signed data use notes  - [ ] prioritized feedback log
- [ ] WTP notes from ≥2 owners  - [ ] multi-location prototype  - [ ] LinkedIn post 6

---

## Week 7 — Polish, tiering, launch — CORE BUILD CLOSES (Mon Nov 9 – Fri Nov 13)

**Gate 7:** public URL live; README + user guide complete; final report, demo video, pitch one-pager delivered; ChiEAC presentation done.

### Mon Nov 9 (≈4 h)
- Fix remaining pilot issues. Finalize Free vs Pro split based on interviews.
- Written **pricing recommendation** (`docs/pricing_recommendation.md`).
- Ask ChiEAC: public or private repo at launch?

### Tue Nov 10 (≈4 h)
- Deploy **public** version. Final README (screenshots from synthetic data, how to run, privacy, credits, your name in app footer).
- `docs/user_guide.md`: one page, for studio owners, with screenshots.

### Wed Nov 11 (≈4 h)
- **Pitch one-pager** (Canva): problem, solution, pilot results, pricing. Plus a simple pricing page mock (can be a Streamlit page).
- Record **3–5 min final demo video**.

### Thu Nov 12 (≈4 h)
- `docs/final_report.md`: what was built, results (numbers!), pilot learnings, what's next.
- Prepare ChiEAC presentation (open with the market-note stats from week 1).

### Fri Nov 13 (≈3 h)
- **Present to ChiEAC.**
- **LinkedIn post 7:** launch — URL, demo video, thank pilots + ChiEAC. Pin demo video in LinkedIn Featured.
- **Gate 7 email.** 🔒 Feature freeze after today.

---

## Week 8 — Buffer and wrap-up only (Mon Nov 16 – Fri Nov 20)

**No new features.** Carry-over fixes only.

| Day | Tasks |
|---|---|
| Mon Nov 16 | Any carry-over fixes from Gate 7 |
| Tue Nov 17 | Case-study write-up (problem → approach → results → lessons) with synthetic screenshots |
| Wed Nov 18 | Fill resume bullets (brief §11.2) with real numbers; update LinkedIn Projects + experience with your chosen title |
| Thu Nov 19 | `docs/handoff.md`: how to run, how to add a new platform mapping, known issues, future work |
| Fri Nov 20 | **LinkedIn post 8** (retrospective); final Gate 8 email. Project closed regardless of state. |

---

## Reusable templates

**LinkedIn post (every week)**
> [1–2 sentences: what I built this week, in plain language]
> [One thing I learned or got wrong]
> [Visual — synthetic data only]
> Next week: [one sentence]
> @Chicago Education Advocacy Cooperative @Benjamin Drury #DataScience #CustomerRetention #Chicago #SmallBusiness

**Friday email** — Subject: `WellnessPulse Week [n] update, Gate [n] [met / partially met / not met]`
- Done this week (3 bullets with links)
- Gate status (met / not met / carry-forward proposal)
- Next week (3 bullets)
- Blockers and decisions needed (with deadline)
- LinkedIn: [link]

---

## Glossary for newcomers

| Term | Plain meaning |
|---|---|
| Churn | A client stopping; here, no attended visit for 45 days |
| Cohort | Clients grouped by the month of their first visit |
| Ground truth | The known correct answer (you know it because you generated the data) |
| Feature | A number describing a client, used as model input |
| Label | The answer the model tries to predict (churned: yes/no) |
| Leakage | Accidentally using future information in features — makes models look great in testing and fail in reality |
| Precision@10% | Of the top-10% riskiest clients flagged, the share who actually churned |
| Calibration | Adjusting scores so 0.7 really means ~70% chance |
| Baseline | Simple method the fancy one must beat |
| PII | Personally identifiable information (name, email, phone) |
| Salted hash | One-way scrambling of an ID with a random ingredient so it can't be reversed or matched across sessions |
| Gate | Friday checkpoint with defined deliverables |
