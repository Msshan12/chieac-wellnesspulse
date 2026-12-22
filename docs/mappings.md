# Attendance export mapping

These are synthetic fixtures for development. None of the three vendor layouts has been checked against an authenticated export. The support sites returned HTTP 403 through this workspace's network policy. Confirm real headings and status semantics with the owner before treating a vendor as supported.

| Target | Mindbody-style CSV | Momence-style XLSX | Vagaro-style CSV |
| --- | --- | --- | --- |
| Client ID | Client ID | Member ID | Customer No |
| Client name | Client Name | Member Name | Customer |
| Chicago start | Visit Date | Session Start | Appointment Date |
| Date representation | MM/DD/YYYY h:mm AM | Excel datetime | DD-Mon-YYYY HH:mm |
| Class | Class Name | Session Name | Service/Class |
| Instructor | Staff | Teacher Name | Service Provider |
| Status | Visit Status | Attendance Status | Appointment Status |
| Location | Location | Unknown | Unknown |
| Optional plan columns | Unknown | Unknown | Unknown |

The three examples live in [fixtures](../tests/fixtures). Owners can also start with the [CSV template](../data/attendance_template.csv) in Google Sheets or Excel. Use an export with actual attendance. A booking alone does not establish that a client came.

The [profiles](../ingest/mappings) supply aliases and status values. First try exact matches after normalizing case, punctuation and whitespace. Then suggest non-identity headings at 90% similarity or higher. A profile name is a hint based on two or more matches. Confirm every column and interpret unknown statuses manually. Use unique IDs across locations. IDs are compared as text. Choose the same identifier type on both sheets. If an ID column is missing from one sheet, skip ID and map email on both.

For vendor verification, record the platform, report name, date format, anonymized header row, and exact attended, canceled and missed values. Update the profile, the fictitious fixture and its test together. Support portals for follow-up are [Mindbody](https://support.mindbodyonline.com/), [Momence](https://help.momence.com/) and [Vagaro](https://support.vagaro.com/).
