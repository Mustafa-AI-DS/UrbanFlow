SELECT CASE WHEN temperature_2m<0 THEN 'Below 0 C' WHEN temperature_2m<10 THEN '0 to <10 C' WHEN temperature_2m<20 THEN '10 to <20 C' ELSE '20+ C' END AS temperature_band,
count(*) AS observed_hours,round(avg(trips),2) AS avg_trips_per_hour
FROM curated.hourly_demand WHERE temperature_2m IS NOT NULL GROUP BY 1 ORDER BY avg_trips_per_hour DESC;
