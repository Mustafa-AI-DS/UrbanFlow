-- Q3: Normalize by the number of observed local hours of each day type.
SELECT CASE WHEN extract(isodow FROM weather_hour_local)>=6 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       extract(hour FROM weather_hour_local)::INTEGER AS pickup_hour, count(*) AS observed_hours,
       sum(trips) AS trips, round(avg(trips),2) AS avg_trips_per_hour
FROM curated.hourly_demand GROUP BY 1,2 ORDER BY 1,2;
