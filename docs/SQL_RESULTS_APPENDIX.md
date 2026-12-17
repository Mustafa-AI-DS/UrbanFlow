# UrbanFlow SQL results

NYC yellow taxis · January–April 2024

13,065,111 accepted records. All ten SQL results matched the saved CSV files. Times use New York local time. Amounts are in USD.

Hourly demand includes observed hours with zero trips. Weather describes one city reference point. Associations do not demonstrate causation. Fare per mile uses total fare divided by distance for eligible trips. The data omit most cash tips. Rows with the same reported value can tie.

## 1. Which pickup zones recorded the most trips?

Midtown Center (Manhattan) led with 617,184 trips.

~~~sql
-- Q1: Which pickup zones have the highest trip demand?
SELECT z.borough, z.zone_name, count(*) AS trips
FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
WHERE z.zone_key<>0 GROUP BY 1,2 ORDER BY trips DESC LIMIT 15;
~~~

| borough | zone_name | trips |
|---|---|---|
| Manhattan | Midtown Center | 617184 |
| Manhattan | Upper East Side South | 603960 |
| Queens | JFK Airport | 587533 |
| Manhattan | Upper East Side North | 568236 |
| Manhattan | Midtown East | 455699 |
| Manhattan | Times Sq/Theatre District | 448710 |
| Manhattan | Lincoln Square East | 433085 |
| Manhattan | Penn Station/Madison Sq West | 431172 |
| Queens | LaGuardia Airport | 395410 |
| Manhattan | Upper West Side South | 382583 |
| Manhattan | Midtown North | 376625 |
| Manhattan | Murray Hill | 372245 |
| Manhattan | Union Sq | 350611 |
| Manhattan | East Chelsea | 345689 |
| Manhattan | Clinton East | 336166 |

## 2. How did hourly demand compare in rainy and dry weather?

Rain averaged 4,949.80 trips per hour across 461 hours. Dry averaged 4,439.20 trips per hour across 2,382 hours. Other precipitation averaged 3,484.63 trips per hour across 60 hours.

~~~sql
-- Q2: Compare demand per observed weather hour, including zero-trip hours.
SELECT CASE WHEN rain>0 THEN 'Rain' WHEN precipitation=0 THEN 'Dry' ELSE 'Other precipitation' END AS rain_group,
       count(*) AS observed_hours, sum(trips) AS trips, round(avg(trips),2) AS avg_trips_per_hour
FROM curated.hourly_demand GROUP BY 1 ORDER BY avg_trips_per_hour DESC;
~~~

| rain_group | observed_hours | trips | avg_trips_per_hour |
|---|---|---|---|
| Rain | 461 | 2281857.0 | 4949.8 |
| Dry | 2382 | 10574176.0 | 4439.2 |
| Other precipitation | 60 | 209078.0 | 3484.63 |

## 3. When did weekday and weekend demand peak?

Weekday demand peaked at 18:00 with 8,179.71 trips per observed hour. Weekend demand peaked at 17:00 with 6,682.65 trips per observed hour.

~~~sql
-- Q3: Normalize by the number of observed local hours of each day type.
SELECT CASE WHEN extract(isodow FROM weather_hour_local)>=6 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       extract(hour FROM weather_hour_local)::INTEGER AS pickup_hour, count(*) AS observed_hours,
       sum(trips) AS trips, round(avg(trips),2) AS avg_trips_per_hour
FROM curated.hourly_demand GROUP BY 1,2 ORDER BY 1,2;
~~~

| day_type | pickup_hour | observed_hours | trips | avg_trips_per_hour |
|---|---|---|---|---|
| Weekday | 0 | 87 | 159960.0 | 1838.62 |
| Weekday | 1 | 87 | 77228.0 | 887.68 |
| Weekday | 2 | 87 | 44508.0 | 511.59 |
| Weekday | 3 | 87 | 30947.0 | 355.71 |
| Weekday | 4 | 87 | 33739.0 | 387.8 |
| Weekday | 5 | 87 | 63115.0 | 725.46 |
| Weekday | 6 | 87 | 154832.0 | 1779.68 |
| Weekday | 7 | 87 | 323044.0 | 3713.15 |
| Weekday | 8 | 87 | 437594.0 | 5029.82 |
| Weekday | 9 | 87 | 442091.0 | 5081.51 |
| Weekday | 10 | 87 | 437540.0 | 5029.2 |
| Weekday | 11 | 87 | 456610.0 | 5248.39 |
| Weekday | 12 | 87 | 492963.0 | 5666.24 |
| Weekday | 13 | 87 | 505426.0 | 5809.49 |
| Weekday | 14 | 87 | 553115.0 | 6357.64 |
| Weekday | 15 | 87 | 576498.0 | 6626.41 |
| Weekday | 16 | 87 | 581461.0 | 6683.46 |
| Weekday | 17 | 87 | 662713.0 | 7617.39 |
| Weekday | 18 | 87 | 711635.0 | 8179.71 |
| Weekday | 19 | 87 | 621350.0 | 7141.95 |
| Weekday | 20 | 87 | 573765.0 | 6595.0 |
| Weekday | 21 | 87 | 584568.0 | 6719.17 |
| Weekday | 22 | 87 | 524344.0 | 6026.94 |
| Weekday | 23 | 87 | 367812.0 | 4227.72 |
| Weekend | 0 | 34 | 210453.0 | 6189.79 |
| Weekend | 1 | 34 | 168521.0 | 4956.5 |
| Weekend | 2 | 33 | 117495.0 | 3560.45 |
| Weekend | 3 | 34 | 78496.0 | 2308.71 |
| Weekend | 4 | 34 | 44781.0 | 1317.09 |
| Weekend | 5 | 34 | 19324.0 | 568.35 |
| Weekend | 6 | 34 | 29276.0 | 861.06 |
| Weekend | 7 | 34 | 43490.0 | 1279.12 |
| Weekend | 8 | 34 | 68745.0 | 2021.91 |
| Weekend | 9 | 34 | 108136.0 | 3180.47 |
| Weekend | 10 | 34 | 145422.0 | 4277.12 |
| Weekend | 11 | 34 | 173803.0 | 5111.85 |
| Weekend | 12 | 34 | 200531.0 | 5897.97 |
| Weekend | 13 | 34 | 210874.0 | 6202.18 |
| Weekend | 14 | 34 | 211474.0 | 6219.82 |
| Weekend | 15 | 34 | 211340.0 | 6215.88 |
| Weekend | 16 | 34 | 223278.0 | 6567.0 |
| Weekend | 17 | 34 | 227210.0 | 6682.65 |
| Weekend | 18 | 34 | 227132.0 | 6680.35 |
| Weekend | 19 | 34 | 210972.0 | 6205.06 |
| Weekend | 20 | 34 | 186330.0 | 5480.29 |
| Weekend | 21 | 34 | 180915.0 | 5321.03 |
| Weekend | 22 | 34 | 179670.0 | 5284.41 |
| Weekend | 23 | 34 | 170585.0 | 5017.21 |

## 4. Which pickup zones recorded the most base fares?

JFK Airport (Queens) led with USD 35,031,268.20 in recorded base fares, including adjustments.

~~~sql
-- Q4: Recorded base fares including negative adjustments; not profit.
SELECT z.borough,z.zone_name,count(*) AS trips,round(sum(f.fare_amount),2) AS recorded_fares
FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
WHERE z.zone_key<>0 GROUP BY 1,2 ORDER BY recorded_fares DESC LIMIT 15;
~~~

| borough | zone_name | trips | recorded_fares |
|---|---|---|---|
| Queens | JFK Airport | 587533 | 35031268.2 |
| Queens | LaGuardia Airport | 395410 | 16620641.71 |
| Manhattan | Midtown Center | 617184 | 9675427.34 |
| Manhattan | Times Sq/Theatre District | 448710 | 8127783.96 |
| Manhattan | Upper East Side South | 603960 | 7599778.57 |
| Manhattan | Upper East Side North | 568236 | 7469460.56 |
| Manhattan | Penn Station/Madison Sq West | 431172 | 7063982.47 |
| Manhattan | Midtown East | 455699 | 6951899.31 |
| Manhattan | Lincoln Square East | 433085 | 5951666.43 |
| Manhattan | Midtown North | 376625 | 5858191.14 |
| Manhattan | East Chelsea | 345689 | 5801971.16 |
| Manhattan | Murray Hill | 372245 | 5708284.15 |
| Manhattan | Upper West Side South | 382583 | 5297108.97 |
| Manhattan | Clinton East | 336166 | 5121209.24 |
| Manhattan | Union Sq | 350611 | 5005486.09 |

## 5. How did average trip duration vary by weather?

Dry averaged 16.32 minutes per trip. Rain averaged 16.77 minutes per trip. Snow averaged 15.48 minutes per trip.

~~~sql
-- Q5: Trip-weighted duration, not the average of hourly averages.
SELECT w.weather_condition,count(*) AS trips,round(avg(f.trip_duration_minutes),2) AS avg_duration_minutes
FROM curated.fact_trips f JOIN curated.dim_weather w USING(weather_key)
GROUP BY 1 ORDER BY trips DESC;
~~~

| weather_condition | trips | avg_duration_minutes |
|---|---|---|
| Dry | 10568335 | 16.32 |
| Rain | 2185247 | 16.77 |
| Snow | 311529 | 15.48 |

## 6. Which pickup and drop-off pair was most frequent?

Upper East Side South to Upper East Side North led with 89,057 trips.

~~~sql
SELECT p.zone_name AS pickup_zone,d.zone_name AS dropoff_zone,count(*) AS trips
FROM curated.fact_trips f JOIN curated.dim_zone p ON f.pickup_zone_key=p.zone_key JOIN curated.dim_zone d ON f.dropoff_zone_key=d.zone_key
WHERE p.zone_key<>0 AND d.zone_key<>0 GROUP BY 1,2 ORDER BY trips DESC LIMIT 15;
~~~

| pickup_zone | dropoff_zone | trips |
|---|---|---|
| Upper East Side South | Upper East Side North | 89057 |
| Upper East Side North | Upper East Side South | 78415 |
| Upper East Side North | Upper East Side North | 64377 |
| Upper East Side South | Upper East Side South | 60626 |
| Midtown Center | Upper East Side South | 42369 |
| Upper East Side South | Midtown Center | 36582 |
| Midtown Center | Upper East Side North | 36136 |
| Lincoln Square East | Upper West Side South | 36061 |
| Upper West Side South | Lincoln Square East | 35866 |
| Upper West Side South | Upper West Side North | 34504 |
| Upper East Side South | Midtown East | 32566 |
| Lenox Hill West | Upper East Side North | 31287 |
| Upper East Side North | Midtown Center | 29507 |
| JFK Airport | JFK Airport | 29407 |
| Upper West Side North | Upper West Side South | 28715 |

## 7. How did fare per mile vary by pickup borough?

EWR averaged USD 14.48 per eligible mile. Unknown averaged USD 5.34 per eligible mile. Manhattan averaged USD 4.65 per eligible mile. Queens averaged USD 3.94 per eligible mile. Staten Island averaged USD 3.50 per eligible mile. Brooklyn averaged USD 1.37 per eligible mile. Bronx averaged USD 1.35 per eligible mile.

~~~sql
-- Distance-weighted ratio for positive-distance, nonnegative-fare trips.
SELECT z.borough,count(*) AS eligible_trips,round(sum(f.fare_amount)/nullif(sum(f.trip_distance),0),2) AS fare_per_mile
FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
WHERE f.trip_distance>0 AND f.fare_amount>=0 GROUP BY 1 ORDER BY fare_per_mile DESC;
~~~

| borough | eligible_trips | fare_per_mile |
|---|---|---|
| EWR | 283 | 14.48 |
| Unknown | 42417 | 5.34 |
| Manhattan | 11333489 | 4.65 |
| Queens | 1089926 | 3.94 |
| Staten Island | 266 | 3.5 |
| Brooklyn | 129958 | 1.37 |
| Bronx | 31125 | 1.35 |

## 8. Which payment methods were most frequent?

Credit card accounted for 75.11% of trips. Cash accounted for 13.76% of trips. Flex fare accounted for 8.88% of trips. Dispute accounted for 1.60% of trips. No charge accounted for 0.65% of trips.

~~~sql
SELECT p.payment_name,count(*) AS trips,round(100.0*count(*)/sum(count(*)) OVER (),2) AS share_percent
FROM curated.fact_trips f JOIN curated.dim_payment p USING(payment_key) GROUP BY 1 ORDER BY trips DESC;
~~~

| payment_name | trips | share_percent |
|---|---|---|
| Credit card | 9813154 | 75.11 |
| Cash | 1798012 | 13.76 |
| Flex fare | 1159904 | 8.88 |
| Dispute | 209621 | 1.6 |
| No charge | 84420 | 0.65 |

## 9. Which zones had the largest mean recorded card tip?

Outside of NYC led with USD 13.29 per recorded card tip. Each zone has at least ten eligible observations.

~~~sql
-- Cash tips are not observed reliably, so only card payments are used.
SELECT z.zone_name,count(f.tip_amount) AS recorded_card_tips,round(avg(f.tip_amount),2) AS avg_tip
FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
WHERE f.payment_key=1 AND z.zone_key<>0 AND f.tip_amount>=0 GROUP BY 1
HAVING count(f.tip_amount)>=10 ORDER BY avg_tip DESC LIMIT 15;
~~~

| zone_name | recorded_card_tips | avg_tip |
|---|---|---|
| Outside of NYC | 4181 | 13.29 |
| Marine Park/Floyd Bennett Field | 74 | 13.11 |
| Newark Airport | 1224 | 13.08 |
| Bloomfield/Emerson Hill | 11 | 13.07 |
| Flushing Meadows-Corona Park | 1274 | 12.78 |
| JFK Airport | 416416 | 12.64 |
| Jamaica Bay | 10 | 12.13 |
| Astoria Park | 22 | 11.82 |
| Randalls Island | 331 | 11.75 |
| Saint Michaels Cemetery/Woodside | 108 | 10.46 |
| Forest Park/Highland Park | 17 | 10.41 |
| LaGuardia Airport | 336137 | 10.39 |
| East Elmhurst | 43028 | 10.1 |
| Baisley Park | 3213 | 9.4 |
| Long Island City/Hunters Point | 3445 | 8.69 |

## 10. How did hourly demand vary by temperature?

20+ C averaged 6,482.45 trips per observed hour. 10 to &lt;20 C averaged 5,743.23 trips per observed hour. 0 to &lt;10 C averaged 4,539.58 trips per observed hour. Below 0 C averaged 3,139.76 trips per observed hour.

~~~sql
SELECT CASE WHEN temperature_2m<0 THEN 'Below 0 C' WHEN temperature_2m<10 THEN '0 to <10 C' WHEN temperature_2m<20 THEN '10 to <20 C' ELSE '20+ C' END AS temperature_band,
count(*) AS observed_hours,round(avg(trips),2) AS avg_trips_per_hour
FROM curated.hourly_demand WHERE temperature_2m IS NOT NULL GROUP BY 1 ORDER BY avg_trips_per_hour DESC;
~~~

| temperature_band | observed_hours | avg_trips_per_hour |
|---|---|---|
| 20+ C | 55 | 6482.45 |
| 10 to &lt;20 C | 530 | 5743.23 |
| 0 to &lt;10 C | 1705 | 4539.58 |
| Below 0 C | 613 | 3139.76 |
