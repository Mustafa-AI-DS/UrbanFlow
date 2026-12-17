-- Q2: Compare demand per observed weather hour, including zero-trip hours.
SELECT CASE WHEN rain>0 THEN 'Rain' WHEN precipitation=0 THEN 'Dry' ELSE 'Other precipitation' END AS rain_group,
       count(*) AS observed_hours, sum(trips) AS trips, round(avg(trips),2) AS avg_trips_per_hour
FROM curated.hourly_demand GROUP BY 1 ORDER BY avg_trips_per_hour DESC;
