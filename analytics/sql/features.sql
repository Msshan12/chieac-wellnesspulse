WITH frequency AS (
    SELECT client_id, cutoff, min(day) AS first_day, max(day) AS last_visit,
           cutoff - min(day) AS tenure, cutoff - max(day) AS recency,
           median(gap) AS median_gap, count(*) AS total_visits,
           count(*) FILTER (day > cutoff - 28) AS recent,
           count(*) FILTER (day > cutoff - 84 AND day <= cutoff - 28) AS prior,
           count(*) FILTER (date_trunc('month', day) =
               date_trunc('month', cutoff) - INTERVAL '1 year') > 0 AS seasonal,
           max(visit_datetime) AS last_time
    FROM attended GROUP BY client_id, cutoff
), teachers AS (
    SELECT instructor, max(day) AS last_seen FROM attended
    WHERE instructor IS NOT NULL GROUP BY instructor
), exposure AS (
    SELECT a.client_id, a.instructor AS lost_teacher, count(*) / f.total_visits AS teacher_share
    FROM attended a JOIN teachers USING (instructor) JOIN frequency f USING (client_id)
    WHERE a.cutoff - last_seen BETWEEN 14 AND 60
    GROUP BY a.client_id, a.instructor, f.total_visits
    QUALIFY row_number() OVER (PARTITION BY a.client_id ORDER BY count(*) DESC, a.instructor) = 1
), behavior AS (
    SELECT b.client_id,
           count(*) FILTER (b.day > b.cutoff - 30 AND b.visit_datetime > f.last_time
                             AND booking_status IN ('late_cancel','no_show')) AS streak,
           count(*) FILTER (booking_status = 'no_show') /
              nullif(count(*) FILTER (booking_status <> 'early_cancel'), 0) AS no_show_rate,
           count(*) FILTER (booking_status = 'attended' AND b.day >= membership_start
                             AND (membership_end IS NULL OR b.day <= membership_end)) AS used
    FROM bookings b JOIN frequency f USING (client_id)
    LEFT JOIN clients c ON b.client_id = c.client_id AND c.membership_start <= b.cutoff
    GROUP BY b.client_id
), plans AS (
    SELECT f.*, b.streak, b.no_show_rate, b.used, e.lost_teacher,
           coalesce(e.teacher_share, 0) AS teacher_share,
           c.membership_type::VARCHAR AS membership_type, c.membership_start, c.membership_end, c.expected_visits,
           c.membership_end::DATE - f.cutoff AS days_to_end,
           b.used * 7.0 / (f.cutoff - c.membership_start::DATE + 1) AS plan_weekly
    FROM frequency f JOIN behavior b USING (client_id) LEFT JOIN exposure e USING (client_id)
    LEFT JOIN clients c ON c.client_id = f.client_id AND c.membership_start <= f.cutoff
)
SELECT *, used / nullif(CASE WHEN membership_type = 'unlimited_monthly'
                            THEN median(used) FILTER (membership_type = 'unlimited_monthly') OVER ()
                            ELSE expected_visits END, 0) AS utilization
FROM plans ORDER BY client_id
