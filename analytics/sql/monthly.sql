WITH months AS (
    SELECT unnest(generate_series(min(month_start), date_trunc('month', max(cutoff)),
                                  INTERVAL '1 month'))::DATE AS month_start
    FROM bookings
), returns AS (
    SELECT p.month_start + INTERVAL '1 month' AS month_start,
           count(c.client_id) AS retained, count(*) AS previous_active
    FROM active p LEFT JOIN active c
      ON p.client_id = c.client_id AND c.month_start = p.month_start + INTERVAL '1 month'
    GROUP BY p.month_start
), totals AS (
    SELECT m.month_start,
           count(DISTINCT client_id) FILTER (booking_status = 'attended') AS active,
           count(*) FILTER (booking_status = 'attended') AS visits,
           count(*) FILTER (booking_status = 'late_cancel') AS late,
           count(*) FILTER (booking_status = 'early_cancel') AS early,
           count(*) FILTER (booking_status = 'no_show') AS missed
    FROM months m LEFT JOIN bookings USING (month_start)
    GROUP BY m.month_start
)
SELECT totals.*, previous_active, retained, retained / previous_active AS retention,
       visits / nullif(active, 0) AS visits_per_client,
       missed / nullif(visits + missed + late, 0) AS no_show_rate,
       late / nullif(visits + missed + late, 0) AS late_cancel_rate,
       (early + late) / nullif(visits + missed + late + early, 0) AS cancellation_rate
FROM totals LEFT JOIN returns USING (month_start)
ORDER BY month_start
