# WellnessPulse 45-day risk estimate

Use this ranking to choose personal check-ins. A higher score estimates a higher chance of no attended visit in the next 45 days. Only synthetic data has been evaluated. A studio should check the schedule, membership status and the client's communication preferences before acting.

## Data and fit

Seed 42 simulates 3,000 client histories in five fictional Chicago studios. Historical features use attendance through the observation date. Inputs include recency, recency relative to typical gaps, recent and prior frequency, tenure, no-show rate, a missed-booking streak, instructor exposure and lifetime attendance. The final membership snapshot can reveal later renewals, so both benchmark methods exclude plan history. Live rules can use owner-provided plans.

Standardized logistic regression uses a separate time window for sigmoid calibration. The portable [coefficients](model.json) fold scaling and calibration into one equation. The training script checks equivalence with the scikit-learn fit. Gradient boosting was more precise for recently active clients, while logistic regression had higher ROC AUC on those clients and needs only a small JSON file for inference. The app uses logistic regression and a provisional 50% threshold. The threshold needs pilot calibration.

## Evaluation and limits

At 45 days the logistic model reached 100% precision among the top tenth of all synthetic clients, including many who had already stopped attending. It recovered only 28.74% of all churn labels. Among clients seen in the preceding 45 days, top-decile precision was 41.87% for logistic regression, 41.38% for rules and 45.48% for boosting. This narrower comparison is more relevant to early intervention. See [all windows and splits](../docs/evaluation_report.md).

The model and simulator share the same attendance assumptions. Client histories recur across time splits. The data cannot establish effectiveness for other studios or whether contacting anyone changes retention. Short histories, seasonal schedules, missing bookings and class changes can create false positives. Attendance patterns may reflect access constraints. Review outcomes by studio, schedule and plan before relying on rankings. Avoid using scores for eligibility or fees.

## Explanations

[Rules](rules.py) prioritize expiring trials or first packs, unusually long gaps, upcoming low-use renewals, fading attendance, an instructor missing from recent records, missed-booking streaks and seasonal returns. The first two reasons and highest-priority action appear with a list of all signals. An instructor missing for 14–60 days is a proxy for schedule change. A model-only flag shows observed recency and recent visits. Reasons describe behavior and do not establish causes.
