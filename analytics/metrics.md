# How to read WellnessPulse

Every period uses America/Chicago. The latest booking date in the selected data sets the cutoff. A partial final month compares the month so far with the whole preceding month. The first month can also be incomplete. Gaps in an export can resemble churn.

| Measure | Calculation |
| --- | --- |
| Active clients | Distinct clients with an attended visit in a Monday–Sunday week or calendar month. |
| Visits per client | Attended visits divided by active clients in the same period. |
| Monthly retention | Of those active in the previous month, the fraction active in the current month. A missing denominator produces a blank. A month with no returns from an eligible group gives zero. |
| No-show and late-cancel rates | Divide each count by attended plus late cancels plus no-shows. |
| Cancellation rate | All early and late cancellations divided by all bookings. |
| Recency and tenure | Calendar days since the last and first recorded attended visits. |
| Frequency | Visits in the last 28 days divided by four, compared with the preceding 56 days divided by eight. |
| Visit gaps | Days between consecutive attended visits per client, including same-day gaps. The chart counts intervals across clients. Risk scoring also uses each client's median. |
| Plan utilization | Attended visits between the recorded plan dates divided by expected visits. Unlimited plans use the median attended count across unlimited clients in the selection. Missing or zero denominators produce blanks. The overview summarizes usable ratios by their median. |
| Cohort retention | Fraction of a first-attendance month group that attends in each subsequent calendar month through month 12. Return after an absence counts. Display only completed follow-up months. |
| First 90 days | Fraction returning on days 1–30, 31–60, and 61–90 after first attendance. Each denominator includes only clients observed through that window. |
| Class, instructor, hour and location retention | Assign each prior-month attendee to the group they attended most, breaking ties alphabetically. A return is any attended class in the next month within the selection. For example, a client who switches teachers still counts as retained. |
| Location totals | Current-month clients, visits and no-show rate per studio. A client can attend more than one studio. The combined view counts each active ID once. |
| At risk | Distinct attendees with at least one rule signal or, for Pro, a 45-day estimate of at least 50%. Includes previously active clients across the whole history. The recent filter uses recency of at most 45 days. |
| Churn outcome | No attendance on days 1 through 45 after the observation, with 30 and 60 days for sensitivity. Cancellations never count as returns. |

The [queries](sql/) operate on session-local tables. The [test cases](../tests/test_analytics.py) check denominators, date boundaries, missing data, grouping, and a 100,000-row runtime target of five seconds.
