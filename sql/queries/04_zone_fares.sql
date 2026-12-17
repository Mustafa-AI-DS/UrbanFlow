-- Q4: Recorded base fares including negative adjustments; not profit.
SELECT z.borough,z.zone_name,count(*) AS trips,round(sum(f.fare_amount),2) AS recorded_fares
FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
WHERE z.zone_key<>0 GROUP BY 1,2 ORDER BY recorded_fares DESC LIMIT 15;
