SELECT gap AS days, count(*) AS intervals
FROM attended WHERE gap IS NOT NULL GROUP BY gap ORDER BY gap
