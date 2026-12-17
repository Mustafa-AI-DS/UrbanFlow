# Data quality policy

| Rule | Dataset | Condition | Action |
|---|---|---|---|
| DQ01 | trips | Null pickup timestamp | Quarantine |
| DQ02 | trips | Null drop-off timestamp | Quarantine |
| DQ03 | trips | Drop-off not later than pickup | Quarantine |
| DQ04 | trips | Pickup outside source month | Quarantine |
| DQ05 | trips | Null, negative or non-finite trip distance | Quarantine |
| DQ06 | trips | Exact duplicate original row within month | Keep first valid row, archive duplicates |
| DQ07 | trips | Pickup zone ID absent from valid reference | Map to zone key 0; flag |
| DQ08 | trips | Drop-off zone ID absent from valid reference | Map to zone key 0; flag |
| DQ09 | trips | Negative passenger count | Set NULL; flag |
| DQ10 | trips | Missing/unrecognized payment code | Map to payment key -1; flag |
| DQ11 | trips | Missing or non-finite base fare | Quarantine |
| DQ12 | trips | Negative base fare or total | Retain; flag (may be correction) |
| DQ13 | zones | Repeated valid LocationID | Quarantine all conflicting rows |
| DQ14 | zones | Missing/non-positive LocationID | Quarantine |
| DQ15 | weather | Invalid or repeated UTC hour | Reject invalid timestamps; keep first valid overlap |
| DQ16 | weather | Missing or negative precipitation | Quarantine |

Rejection takes priority over duplicate classification, so a repeated invalid row is counted as rejected, not counted twice. Per-rule violation metrics may overlap and are not a partition of input. The disposition totals reconcile exactly. Zone text nulls map to `Unknown`; passenger nulls are preserved. Weather JSON contains a deliberate UTC buffer for each month; overlaps are deduplicated by UTC timestamp. Duplicate weather rows can differ across API requests; the earlier requested month takes precedence. Real raw records are not modified.

## Field dictionary (curated layer)

| Field | Type/concept | Meaning |
|---|---|---|
| trip_key | VARCHAR | Source month + original row number |
| source_month / source_file | VARCHAR | Data lineage |
| date_key | DATE | Local pickup date |
| pickup_zone_key / dropoff_zone_key | INTEGER | Role-playing zone FK; 0 unknown |
| payment_key | INTEGER | TLC payment code; -1 unmapped |
| weather_key | VARCHAR | UTC-hour identifier; UNKNOWN fallback |
| pickup_ts / dropoff_ts | TIMESTAMP | Local source wall-clock time |
| pickup_hour / pickup_hour_local | INTEGER / TIMESTAMP | Hour of day / truncated local timestamp |
| trip_distance | DOUBLE | Miles |
| trip_duration_minutes | DOUBLE | Local timestamp difference in minutes |
| fare_amount / tip_amount / total_amount | DOUBLE | Recorded USD; base fare, card tip observation, total |
| fare_per_mile | DOUBLE | Base fare / miles; NULL for zero distance |
| passenger_count | numeric nullable | Source count (unknown remains NULL) |
| passenger_count_missing | BOOLEAN | Missing or invalid passenger count |
| DQ07, DQ08, DQ09, DQ10, DQ12 | BOOLEAN | Nonfatal warning flags |

Date dimension is daily; zone dimension is one row per validated zone plus unknown; weather dimension is one row per observed UTC hour within selected local date range plus unknown; payment dimension is one row per mapped code. Fact and dimension keys are checked after loading.
