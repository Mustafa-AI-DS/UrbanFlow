-- Q1: Which pickup zones have the highest trip demand?
SELECT z.borough, z.zone_name, count(*) AS trips
FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
WHERE z.zone_key<>0 GROUP BY 1,2 ORDER BY trips DESC LIMIT 15;
