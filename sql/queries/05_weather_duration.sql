-- Q5: Trip-weighted duration, not the average of hourly averages.
SELECT w.weather_condition,count(*) AS trips,round(avg(f.trip_duration_minutes),2) AS avg_duration_minutes
FROM curated.fact_trips f JOIN curated.dim_weather w USING(weather_key)
GROUP BY 1 ORDER BY trips DESC;
