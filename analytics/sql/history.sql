CREATE TEMP TABLE bookings AS
SELECT *, visit_datetime::DATE AS day,
       date_trunc('month', visit_datetime)::DATE AS month_start
FROM raw_visits CROSS JOIN params
WHERE visit_datetime::DATE <= cutoff;

CREATE TEMP TABLE attended AS
SELECT *, day - lag(day) OVER (PARTITION BY client_id ORDER BY visit_datetime) AS gap
FROM bookings WHERE booking_status = 'attended';

CREATE TEMP TABLE active AS
SELECT DISTINCT client_id, month_start FROM attended;
