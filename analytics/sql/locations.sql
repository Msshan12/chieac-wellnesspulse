SELECT location, count(DISTINCT client_id) FILTER (booking_status = 'attended') AS active,
       count(*) FILTER (booking_status = 'attended') AS visits,
       count(*) FILTER (booking_status = 'no_show') /
           nullif(count(*) FILTER (booking_status <> 'early_cancel'), 0) AS no_show_rate
FROM bookings WHERE month_start = date_trunc('month', cutoff)
GROUP BY location ORDER BY active DESC, location
