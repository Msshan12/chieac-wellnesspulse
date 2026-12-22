-- Attribute each client to their most visited group in the preceding month.
WITH segments AS (
    UNPIVOT (
        SELECT client_id, month_start, class_name, instructor::VARCHAR AS instructor, location,
               strftime(visit_datetime, '%H:00') AS time_slot
        FROM attended
    ) ON class_name, instructor, time_slot, location INTO NAME dimension VALUE segment
), favorites AS (
    SELECT dimension, segment, client_id, month_start, count(*) AS visits
    FROM segments GROUP BY dimension, segment, client_id, month_start
    QUALIFY row_number() OVER (
        PARTITION BY dimension, client_id, month_start ORDER BY count(*) DESC, segment
    ) = 1
)
SELECT f.dimension, f.segment, (f.month_start + INTERVAL '1 month')::DATE AS month_start,
       count(*) AS clients, count(c.client_id) AS returned, count(c.client_id) / count(*) AS retention
FROM favorites f CROSS JOIN params LEFT JOIN active c
    ON f.client_id = c.client_id AND c.month_start = f.month_start + INTERVAL '1 month'
WHERE f.month_start + INTERVAL '1 month' <= cutoff
GROUP BY f.dimension, f.segment, f.month_start
ORDER BY month_start, dimension, clients DESC, segment
