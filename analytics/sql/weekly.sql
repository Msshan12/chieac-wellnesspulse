WITH weeks AS (
    SELECT unnest(generate_series(date_trunc('week', min(day)), date_trunc('week', max(cutoff)),
                                  INTERVAL '1 week'))::DATE AS week_start
    FROM bookings
)
SELECT week_start, count(DISTINCT client_id) AS active, count(client_id) AS visits,
       count(client_id) / nullif(count(DISTINCT client_id), 0) AS visits_per_client
FROM weeks LEFT JOIN attended ON date_trunc('week', day) = week_start
GROUP BY week_start ORDER BY week_start
