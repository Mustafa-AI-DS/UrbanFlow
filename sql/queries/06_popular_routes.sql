SELECT p.zone_name AS pickup_zone,d.zone_name AS dropoff_zone,count(*) AS trips
FROM curated.fact_trips f JOIN curated.dim_zone p ON f.pickup_zone_key=p.zone_key JOIN curated.dim_zone d ON f.dropoff_zone_key=d.zone_key
WHERE p.zone_key<>0 AND d.zone_key<>0 GROUP BY 1,2 ORDER BY trips DESC LIMIT 15;
