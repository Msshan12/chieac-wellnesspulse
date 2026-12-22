# Attendance data schema

WellnessPulse maps attendance exports to two tables. The required fields support basic retention metrics. Optional fields enable more detailed analyses when an export provides them.

## `visits`

Each row represents one booking or check-in for a client.

| Column | Type | Required | Meaning |
| --- | --- | --- | --- |
| `client_id` | String | Yes | Join key derived from the platform ID, normalized email or name plus phone using SHA-256 and a fresh random salt for each import. |
| `visit_datetime` | Timestamp | Yes | Visit date and time in `America/Chicago`, expressed as ISO 8601 with the local offset in CSV. |
| `class_name` | String | Yes | Class name with whitespace and case normalized. |
| `class_category` | String | No | `yoga`, `pilates`, `barre`, `meditation`, or `other`. May be derived from the class name. |
| `instructor` | String | No | Instructor name or identifier. |
| `location` | String | No | Studio location. Defaults to `Main`. |
| `booking_status` | Enum | Yes | `attended`, `late_cancel`, `early_cancel`, or `no_show`. |
| `booking_channel` | String | No | `app`, `web`, `front desk`, or `walk-in`. |

## `clients`

Each row represents one client with at least one attended visit. `client_id` is unique within this table. Clients with cancellations only still count toward booking rates.

| Column | Type | Required | Meaning |
| --- | --- | --- | --- |
| `client_id` | String | Yes | The same identifier used in `visits`. |
| `first_visit_date` | Date | Yes | ISO 8601 date of the first attended visit. Derive it from attendance history when missing. |
| `membership_type` | String | No | `drop_in`, `class_pack`, `unlimited_monthly`, `intro_offer`, or `other`. |
| `membership_start` | Date | No | Start date of the current or most recent plan. |
| `membership_end` | Date | No | End date of the current or most recent plan. |
| `expected_visits` | Number | No | Positive number of included visits during the plan. |
| `home_location` | String | No | Client's primary studio location. |
| `zip3` | String | No | Exactly the first three digits of the ZIP code, preserving leading zeros. |

## Synthetic dataset and labels

The starter dataset contains six months of attended visits at one studio. The [full demo](../data/synthetic/demo.zip) covers January 2025 through June 2026. Each of five fictional Chicago studios has 600 clients. Each client has one home studio and a weekday morning, weekend, or weekday lunchtime schedule. IDs are unique within each dataset. Use each dataset separately.

The following assumptions apply to the full demo.

- Booking probability rises 30% in January, falls 20% in June through August, and falls 55% from December 20 through 31. These are simulation choices.
- Some clients start with a two-visit trial. Those who stop keep `intro_offer`. For those who convert, `membership_start` falls after `first_visit_date`. Successive renewals appear as one period. Drop-ins have empty plan dates.
- The 6 a.m. instructor at Logan Square Flow changes on October 1, 2025. Active regulars with at least four attended visits in the preceding 60 days have a 40% chance of leaving within the next 60 days. Some clients miss consecutive bookings and return. Others stop attending after a missed pair.

### Reading the labels

`labels.csv` has one row per client and eligible local month-end. `client_id` links to the client. A client becomes eligible on their first attended date. A label of `1` means zero attended visits in the specified number of calendar days after `observation_date`. A label of `0` means at least one attended visit. Only `attended` counts.

For example, for January 31, 2025, an attended visit on March 17 counts as a return on day 45. A return on March 18 falls outside that window. The starter uses `churned_next_45d`. The full demo also includes `churned_next_30d` and `churned_next_60d`. Each row requires complete follow-up for every included window, so the last demo observation is April 30, 2026.

When evaluating predictions, use only information available on the observation date. The membership fields describe the latest plan in the dataset and can reveal later events.

The [mapping notes](mappings.md) document the synthetic layouts and what still needs verification. Optional home locations, ZIP prefixes and booking channels are reserved schema fields. The current importer discards them.
