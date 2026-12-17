# January–April 2024 results

The results below come from the team's December 2026 Windows runs. Every accepted trip maps to one fact row. The warehouse contains 121 dates, 266 zones, 8 payment codes and 2,904 weather members including the unknown record. No accepted trip in this four-month run lacked a weather match.

| Source file | Input | Accepted | Quarantined | Duplicates removed |
|---|---:|---:|---:|---:|
| January | 2,964,624 | 2,963,736 | 888 | 0 |
| February | 3,007,526 | 3,006,707 | 818 | 1 |
| March | 3,582,628 | 3,581,477 | 1,151 | 0 |
| April | 3,514,289 | 3,513,191 | 1,098 | 0 |
| **Total** | **13,069,067** | **13,065,111** | **3,955** | **1** |

The rules accepted 99.9697% of input records. The overview shows approximately $241.66 million in recorded base fares. Mean trip duration was 16.4 minutes and mean distance was 4.38 miles. Negative financial adjustments stay in the dataset with flags. Base fares measure a charge component. They do not measure profit.

## Reproducibility

| Run | Input to cleaning | Accepted | Quarantined | Duplicates | Unmatched weather |
|---|---:|---:|---:|---:|---:|
| Four real months | 13,069,067 | 13,065,111 | 3,955 | 1 | 0 |
| Real sample | 130,907 | 130,868 | 39 | 0 | 0 |
| Three synthetic months | 7,227 | 7,206 | 18 | 3 | 5 |
| Synthetic sample | 51 | 51 | 0 | 0 | 0 |

All four runs passed the 13 pipeline checks. The real SQL results matched all ten saved CSV tables. For the synthetic data, the weather dimension uses an unknown key for five full-mode trips. They remain in trip totals and are excluded from weather-matched hourly demand. The two samples test code paths and cannot establish population totals.

## What the performance numbers mean

The initial January–March cleaning took 12.935 s. Adding April reused the first three clean partitions and took 6.264 s. Repeating the full run reused all four clean partitions and took 0.503 s. The warehouse rebuilt the facts on each run.

The final replay compared the same aggregation by pickup zone and hour with one warm-up and three timed trials per setting. Median time decreased from 142.778 ms with two threads to 108.121 ms with four, a reduction of 24.27%. The comparison covers this aggregation alone. Windows, hardware and cache state influence timings.

Three file batches raised the event count to 100, 200 and 300. Replaying the first batch left the count at 300. The demonstration starts a new checkpoint database on each invocation.

## Interpretation

The city weather series represents one location. Local timestamps can distort durations near daylight saving changes. The rules leave long positive trips in place. Duplicates are exact within each monthly file. These choices limit causal and geographic interpretations.

## Final verification

The final audit passed all 59 checks across four modes, including seven Streamlit page tests. External map loading and visual layout are outside the automated test. The warehouse contains 13,065,111 accepted trips. Recorded base fares total USD 241,655,329.60. Mean trip duration is 16.38 minutes and mean distance is 4.38 miles.

[Ten answers](SQL_ANSWERS.md) · [SQL and results](SQL_RESULTS_APPENDIX.md) · [Full audit](final_check.json)
