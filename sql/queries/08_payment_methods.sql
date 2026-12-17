SELECT p.payment_name,count(*) AS trips,round(100.0*count(*)/sum(count(*)) OVER (),2) AS share_percent
FROM curated.fact_trips f JOIN curated.dim_payment p USING(payment_key) GROUP BY 1 ORDER BY trips DESC;
