WITH firsts AS (
    SELECT client_id, min(day) AS first_day FROM attended GROUP BY client_id
), eligible AS (
    SELECT f.client_id, first_day, days FROM firsts f
    CROSS JOIN (VALUES (30), (60), (90)) AS periods(days) CROSS JOIN params
    WHERE first_day + days <= cutoff
)
SELECT days, count(DISTINCT e.client_id) AS eligible,
       count(DISTINCT a.client_id) / count(DISTINCT e.client_id) AS retention
FROM eligible e LEFT JOIN attended a
    ON a.client_id = e.client_id AND a.day BETWEEN first_day + days - 29 AND first_day + days
GROUP BY days ORDER BY days
