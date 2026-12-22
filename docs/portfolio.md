# Case study and communication drafts

**Shadabuddin Mohammed · ChiEAC Data Science Fellow**

## Case study

Independent studios can export check-ins, but a busy owner still has to decide whom to contact. WellnessPulse turns those bookings into a short list of changes in attendance. The owner corrects mismatched columns, checks return rates and decides whether the suggested action fits the relationship.

A simulation across five fictional studios generated 194,967 bookings. A first pass at prediction highlighted an evaluation problem. The model easily ranked people who had already been absent for months. Restricting evaluation to clients seen within 45 days lowered top-decile precision from 100% to 41.87%. That is why the app offers a recent-client filter and pairs each estimate with observed behavior.

An automated run exported the complete list in under a minute. The next evidence needs to come from independent testers and a Chicago studio. [Results](final_report.md) · [Dashboard](screens/overview.png)

## Résumé draft for contribution review

- Built a local Python and Streamlit retention dashboard with CSV and Excel imports, editable column mappings and in-memory DuckDB analytics.
- Generated 18 months of synthetic bookings for 3,000 clients at five fictional studios and derived time-bounded 30-, 45- and 60-day outcomes.
- Implemented cohort analysis, class and instructor comparisons and explainable outreach recommendations using seven configurable rules.
- Evaluated logistic regression and gradient boosting with time-separated calibration and testing across 8,650 holdout client-months.

## Eight draft updates

Review the timing and personal contribution before publishing. Use synthetic visuals throughout. These drafts describe local progress.

1. **Discovery.** A regular can stop coming long before a membership expires. I’m building WellnessPulse Chicago to help independent studios spot that change. My first challenge was turning different booking records into one consistent definition of a visit. Next comes the importer. @Chicago Education Advocacy Cooperative @Benjamin Drury
2. **Imports.** Three fictional export layouts now load into the same attendance table. A canceled booking can look like a visit until you inspect the status. Next I’ll compare the results with known synthetic outcomes. @Chicago Education Advocacy Cooperative @Benjamin Drury
3. **Retention.** Of 1,862 simulated May attendees, 1,652 returned in June. The most important part of that chart was deciding who belongs in the denominator. Next comes a closer look at changes in each regular’s routine. @Chicago Education Advocacy Cooperative @Benjamin Drury
4. **Prediction.** Ranking long-absent clients turned out to be much easier than spotting early change. For clients seen recently, logistic regression reached 41.9% precision in the top tenth versus 41.4% for rules in our synthetic evaluation. Next I’ll put the reasons beside the scores. @Chicago Education Advocacy Cooperative @Benjamin Drury
5. **Walkthrough.** The local app now goes from an attendance export to a re-engagement list. Each row suggests a personal next step. A timed browser check passed, and two unaided user sessions are still needed. @Chicago Education Advocacy Cooperative @Benjamin Drury
6. **Pilot preparation.** The question I want to ask a studio owner is simple. Which of these clients would you actually contact? The next step is a supervised session with consent and an owner-controlled file. @Chicago Education Advocacy Cooperative @Benjamin Drury
7. **Local release.** The demo now includes five fictional studios, class comparisons and a downloadable report. Pricing remains a question for owners. I’ll use the walkthrough to test which features are worth paying for. @Chicago Education Advocacy Cooperative @Benjamin Drury
8. **Reflection.** The most useful change was checking predictions on clients who visited recently. It made the gap between a promising simulation and evidence from real studios clear. The local handoff records what to test next. @Chicago Education Advocacy Cooperative @Benjamin Drury

Use the wireframe, column mapper, cohort chart, evaluation table, walkthrough, pilot protocol, overview and case study respectively as accompanying visuals.

## Check-in questions

Which studio can supply a blank header sample? Who reviews the data-use note? Which pilot relationships can support a supervised import? Who decides future repository visibility? What credit and ownership terms apply under the fellowship agreement?
