-- Distance-weighted ratio for positive-distance, nonnegative-fare trips.
SELECT z.borough,count(*) AS eligible_trips,round(sum(f.fare_amount)/nullif(sum(f.trip_distance),0),2) AS fare_per_mile
FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
WHERE f.trip_distance>0 AND f.fare_amount>=0 GROUP BY 1 ORDER BY fare_per_mile DESC;
