-- Cash tips are not observed reliably, so only card payments are used.
SELECT z.zone_name,count(f.tip_amount) AS recorded_card_tips,round(avg(f.tip_amount),2) AS avg_tip
FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
WHERE f.payment_key=1 AND z.zone_key<>0 AND f.tip_amount>=0 GROUP BY 1
HAVING count(f.tip_amount)>=10 ORDER BY avg_tip DESC LIMIT 15;
