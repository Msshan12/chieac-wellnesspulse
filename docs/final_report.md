# WellnessPulse Chicago · Local project report

Shadabuddin Mohammed · ChiEAC Data Science Fellow

## What the build does

The app converts a booking export into retention metrics and an owner-controlled follow-up list. The local workflow includes CSV and Excel ingestion, editable mappings, data checks, session-specific identifiers, in-memory SQL, seven rules, predictive scoring, studio comparisons, cohort analysis and CSV and PDF downloads. Free and Pro access are available in the synthetic demo. Uploads start in Free until the host configures an access code.

![Synthetic Overview](screens/overview.png)

## Results

- The bundled synthetic dataset has 3,000 clients across five studios, 194,967 bookings, 165,738 attended visits and 34,585 labeled client-months over 18 months.
- In June 2026, 1,652 of 1,862 previously active clients returned. That gives 88.7% retention. The combined list flagged 1,849 people across the entire history. Of these, 666 visited within the past 45 days.
- A 100,000-booking sample took under one second for the in-memory SQL metrics on this Cloud machine. The runtime check excludes upload parsing, UI rendering and model training.
- Chromium completed a local demo upload through Pro CSV download in 10.8 seconds. Re-locking Pro removed export. A separate run imported the Excel fixture and caught invalid CSV dates.
- The holdout covers 8,650 observations. Long-absent clients account for much of the apparent success on the full sample. For recently seen clients, 45-day top-decile precision was 41.38% for rules, 41.87% for logistic regression and 45.48% for boosting. [Evaluation](evaluation_report.md) · [Model card](../risk/model_card.md)

## Decision and remaining fieldwork

The agreed release is local. Use the demo to recruit two unaided testers, obtain ChiEAC review of the pilot materials and run a signed pilot with at least one Chicago studio. Document owner feedback and retest agreed fixes. Validate the mapping profiles against actual vendor headings. Collect two owner interviews before choosing a price. The proposed $29 per location is provisional.

The supplied slides, video and post drafts support future review. Real-studio validation, publication, presentation, communications and external submissions remain outstanding. The [pilot protocol](pilot_feedback_log.md), [usability plan](usability_notes.md) and [maintainer handoff](handoff.md) identify what to collect.
