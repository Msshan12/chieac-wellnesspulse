WITH entrants AS (
    SELECT client_id, min(month_start) AS cohort FROM active GROUP BY client_id
)
SELECT cohort, k, count(*) AS clients, count(a.client_id) / count(*) AS retention
FROM entrants e CROSS JOIN range(1, 13) AS periods(k) CROSS JOIN params
LEFT JOIN active a ON a.client_id = e.client_id AND a.month_start = cohort + k * INTERVAL '1 month'
WHERE last_day(cohort + k * INTERVAL '1 month') <= cutoff
GROUP BY cohort, k ORDER BY cohort, k
