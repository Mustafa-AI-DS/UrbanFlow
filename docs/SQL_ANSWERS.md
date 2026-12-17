# UrbanFlow SQL results

NYC yellow taxis · January–April 2024

13,065,111 accepted records. All ten SQL results matched the saved CSV files. Times use New York local time. Amounts are in USD.

| Business question | Result |
|---|---|
| 1. Which pickup zones recorded the most trips? | Midtown Center (Manhattan) led with 617,184 trips. |
| 2. How did hourly demand compare in rainy and dry weather? | Rain averaged 4,949.80 trips per hour across 461 hours. Dry averaged 4,439.20 trips per hour across 2,382 hours. Other precipitation averaged 3,484.63 trips per hour across 60 hours. |
| 3. When did weekday and weekend demand peak? | Weekday demand peaked at 18:00 with 8,179.71 trips per observed hour. Weekend demand peaked at 17:00 with 6,682.65 trips per observed hour. |
| 4. Which pickup zones recorded the most base fares? | JFK Airport (Queens) led with USD 35,031,268.20 in recorded base fares, including adjustments. |
| 5. How did average trip duration vary by weather? | Dry averaged 16.32 minutes per trip. Rain averaged 16.77 minutes per trip. Snow averaged 15.48 minutes per trip. |
| 6. Which pickup and drop-off pair was most frequent? | Upper East Side South to Upper East Side North led with 89,057 trips. |
| 7. How did fare per mile vary by pickup borough? | EWR averaged USD 14.48 per eligible mile. Unknown averaged USD 5.34 per eligible mile. Manhattan averaged USD 4.65 per eligible mile. Queens averaged USD 3.94 per eligible mile. Staten Island averaged USD 3.50 per eligible mile. Brooklyn averaged USD 1.37 per eligible mile. Bronx averaged USD 1.35 per eligible mile. |
| 8. Which payment methods were most frequent? | Credit card accounted for 75.11% of trips. Cash accounted for 13.76% of trips. Flex fare accounted for 8.88% of trips. Dispute accounted for 1.60% of trips. No charge accounted for 0.65% of trips. |
| 9. Which zones had the largest mean recorded card tip? | Outside of NYC led with USD 13.29 per recorded card tip. Each zone has at least ten eligible observations. |
| 10. How did hourly demand vary by temperature? | 20+ C averaged 6,482.45 trips per observed hour. 10 to &lt;20 C averaged 5,743.23 trips per observed hour. 0 to &lt;10 C averaged 4,539.58 trips per observed hour. Below 0 C averaged 3,139.76 trips per observed hour. |

Hourly demand includes observed hours with zero trips. Weather describes one city reference point. Associations do not demonstrate causation. Fare per mile uses total fare divided by distance for eligible trips. The data omit most cash tips. Rows with the same reported value can tie.

[Queries and full result tables](SQL_RESULTS_APPENDIX.md)
