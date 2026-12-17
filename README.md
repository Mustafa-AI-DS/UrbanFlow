# UrbanFlow

**New York City yellow taxis and weather, January–April 2024**

Al al-Bayt University · Data Engineering 908402 · Dr. Mohammad Aloun · First semester 2026/2027

UrbanFlow combines monthly trip records, taxi zone names and hourly weather. The local pipeline processed **13,069,067 records**. It accepted **13,065,111**, quarantined **3,955** and removed **one duplicate**. All ten SQL queries reproduced their saved CSV results.

[10 SQL answers](docs/SQL_ANSWERS.md) · [All tables](docs/SQL_RESULTS_APPENDIX.md) · [59 audit results](docs/final_check.json)

[Run results](docs/RESULTS.md) · [Quality rules](docs/data_quality.md) · [SQL queries](sql/queries) · [Team](docs/CONTRIBUTIONS.md)

![Full dataset shown in the UrbanFlow overview](docs/dashboard_evidence.png)

## Run the four-month pipeline

Open PowerShell in the folder containing `run_pipeline.py`. Use 64-bit Python 3.11. The first real run downloads public source files and needs several GB of free disk space. The default configuration allows 3 GB of DuckDB memory and four threads.

```powershell
py -3.11 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python run_pipeline.py --include-incremental --benchmark --streaming
& $python -m streamlit run dashboard/app.py
```

Choose **Real data**, leave **Development sample** unchecked and select all four months. Stop the dashboard with Ctrl+C before another write to the warehouse. A moved installation needs a new catalog because the views point to local Parquet paths.

## Try a small example without downloading taxi data

After installing dependencies, use the same PowerShell session.

```powershell
& $python run_pipeline.py --demo --benchmark --streaming
& $python tests/check_pages.py --demo
& $python -m streamlit run dashboard/app.py
```

Select **Synthetic demo** in the sidebar. This example uses generated data in separate folders. The optional NYC map only loads in real mode on request. If the map service is unavailable, the local zone rankings still work.

## Workflow and storage

![Six stages and their outputs](docs/architecture.png)

The instructor permitted local tools. Local raw, clean and curated folders serve as the three storage zones. DuckDB schemas and the metadata CSV serve as the catalog. Python runs the jobs in order and records exit codes, durations and logs. The process needs no paid cloud services or API credentials.

| Stage | Code | Output |
|---|---|---|
| 1. Ingest | [01_ingestion.py](src/01_ingestion.py) | Original files, parameters and checksums |
| 2. Profile | [02_profile_data.py](src/02_profile_data.py) | Source types and missing values |
| 3. Clean | [03_clean_data.py](src/03_clean_data.py) | Monthly Parquet, quarantine and 16 rule checks |
| 4. Model | [04_build_warehouse.py](src/04_build_warehouse.py) | Fact, dimensions, hourly demand and catalog |
| 5. Analyze | [05_analytics.py](src/05_analytics.py) | Ten SQL tables and interactive aggregates |
| 6. Validate | [06_validate.py](src/06_validate.py) | Reconciliation and 13 checks |

The initial run without `--include-incremental` covers January through March. Adding the flag includes April. Unchanged clean partitions are reused. The warehouse rebuilds facts to refresh joins. The optional [benchmark](src/benchmark.py) compares the same query at two and four threads. The [micro-batch simulation](src/streaming_demo.py) tests the replay of a file.

![Fact table and dimensions](docs/star_schema.png)

Each accepted source row has one fact key built from source month and file row. Pickup and drop-off both link to the zone dimension. Date, payment and weather complete the model. Local pickup hour links trips to city weather. The hourly demand table retains zero-trip hours so comparisons across weather conditions use all observed hours.

## Questions and analysis

The [SQL files](sql/queries) measure pickup demand, rain and dry hours, weekday and weekend peaks, zone base fares, duration by weather, frequent routes, fares per mile, payment shares, card tips and temperature bands. **SQL explorer** shows all ten saved results for the latest run. The month selector changes interactive charts. The borough selector affects mobility queries only.

## Verify the installation

Use these commands after the four-month real run, with Streamlit stopped. Demo and sample outputs have separate paths. The final audit compares this course dataset to its recorded baseline. A new source revision or changed months can change that baseline.

```powershell
& $python run_pipeline.py --sample --include-incremental
& $python run_pipeline.py --demo
& $python run_pipeline.py --demo --sample
& $python tests/final_check.py --project . --browser-tests
```

The audit reads all four warehouses, compares query results with exported files, tests dimension references, runs 16 unit tests in two groups and exercises all seven pages using Streamlit AppTest. It excludes the external map and visual layout. Reports appear in `reports/final_review`. For a synthetic-only audit of both three-month demo modes use `--demo-only --browser-tests`. The separate `tests/smoke_pipeline.py` adds a fourth demo month, so rerun the three-month demo before using the recorded baseline again.

## Data sources and handling

- [NYC TLC yellow taxi records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) in Parquet and [taxi zones](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv) in CSV.
- [Open-Meteo historical weather](https://open-meteo.com/en/docs/historical-weather-api) as hourly JSON for one city reference point. [Usage terms](https://open-meteo.com/en/terms).
- [NYC Open Data taxi zones](https://data.cityofnewyork.us/d/8meu-9t5y) for optional map polygons. Current boundaries can differ from the 2024 geography.

The ingestion manifest records the actual URLs, parameters, file sizes, row counts and SHA-256 values. Keep raw trips, databases, private documents, credentials, logs and local environments outside Git.

## Team contributions

The table records the work reported for each team member.

| Student | Project contribution | Evidence to explain |
|---|---|---|
| Bassam Azar | Source ingestion, profiling and quality rules | Follow a pickup outside its source month through DQ04, then reconcile the monthly counts in Data quality center. |
| Yousef kifaya | Star schema, warehouse joins and SQL analytics | Trace the two zone keys to the same dimension. Use query 02 to show how zero-trip hours affect hourly demand. |
| Mustafa Abughareebeh | Workflow execution, dashboard integration and testing | Show the April addition, replay, two-thread and four-thread medians, and the repeated batch that leaves 300 events. |

AI assistance supported code development, debugging, tests and documentation. The pipeline produces the measurements from the selected data files.
