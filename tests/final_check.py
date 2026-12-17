"""Read-only final evidence verification for the existing UrbanFlow installation."""

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

EXPECTED = {
    (False, False): (13069067, 13065111, 3955, 1, 4, 0),
    (False, True): (130907, 130868, 39, 0, 4, 0),
    (True, False): (7227, 7206, 18, 3, 3, 5),
    (True, True): (51, 51, 0, 0, 3, 0),
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", default=".")
    p.add_argument(
        "--browser-tests",
        action="store_true",
        help="Optional Streamlit AppTest for all seven real-data pages; no external map request",
    )
    p.add_argument("--output", help="Separate directory for the results of this run")
    p.add_argument(
        "--demo-only",
        action="store_true",
        help="Test both three-month fixture modes only",
    )
    args = p.parse_args()
    root = Path(args.project).resolve()
    if args.output:
        args.output = Path(args.output).resolve()
    checks = []
    evidence = {}
    if not (root / "run_pipeline.py").is_file():
        p.error("Select the existing UrbanFlow project root")

    def check(label, ok, detail=""):
        checks.append({"check": label, "passed": bool(ok), "detail": str(detail)})
        print(
            ("PASS" if ok else "FAIL")
            + ": "
            + label
            + (" | " + str(detail) if detail else ""),
            flush=True,
        )

    def load(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    import duckdb
    import pandas as pd

    for (demo, sample), expected in EXPECTED.items():
        if args.demo_only and not demo:
            continue
        mode = (
            ("synthetic" if demo else "real") + "_" + ("sample" if sample else "full")
        )
        data = root / ("demo_data" if demo else "data")
        reports = root / ("demo_reports" if demo else "reports")
        if sample:
            data = data / "sample"
            reports = reports / "sample"
        try:
            q = load(reports / "data_quality/summary.json")
            w = load(reports / "warehouse/validation.json")
            status = load(reports / "pipeline_status.json")
            v = load(reports / "validation/checks.json")
            keys = ("input_rows", "accepted", "quarantined", "duplicates_removed")
            actual = tuple(q[k] for k in keys) + (
                len(q["months"]),
                w["weather_unmatched"],
            )
            check(
                mode + " observed baseline matches",
                actual == expected
                and q["months"] == [f"2024-{i:02d}" for i in range(1, expected[4] + 1)]
                and w["months"] == q["months"],
                actual,
            )
            check(
                mode + " reconciliation", q["input_rows"] == sum(q[k] for k in keys[1:])
            )
            check(
                mode + " isolation",
                q["synthetic"] == w["synthetic"] == status["synthetic"] == demo
                and q["mode"] == status["mode"] == ("sample" if sample else "full")
                and status["status"] == "SUCCESS",
            )
            check(
                mode + " previous validation",
                len(v) == 13 and all(x["passed"] for x in v),
            )
            with duckdb.connect(str(data / "urbanflow.duckdb"), read_only=True) as con:
                con.execute("SET threads=2")
                con.execute("SET memory_limit='2GB'")
                n, unique, fares, duration, distance = con.execute(
                    "SELECT count(*),count(DISTINCT trip_key),sum(fare_amount),avg(trip_duration_minutes),avg(trip_distance) FROM curated.fact_trips"
                ).fetchone()
                check(
                    mode + " fact count and unique keys",
                    n == unique == q["accepted"] == w["fact_rows"],
                    n,
                )
                for k, t, pk in [
                    ("date_key", "dim_date", "date_key"),
                    ("pickup_zone_key", "dim_zone", "zone_key"),
                    ("dropoff_zone_key", "dim_zone", "zone_key"),
                    ("weather_key", "dim_weather", "weather_key"),
                    ("payment_key", "dim_payment", "payment_key"),
                ]:
                    missing = con.execute(
                        f"SELECT count(*) FROM curated.fact_trips f WHERE NOT EXISTS (SELECT 1 FROM curated.{t} d WHERE d.{pk}=f.{k})"
                    ).fetchone()[0]
                    check(mode + " FK " + k, missing == 0, missing)
                if demo == args.demo_only and not sample:
                    evidence["demo_metrics" if demo else "real_metrics"] = {
                        "accepted": n,
                        "base_fares": float(fares),
                        "mean_duration_minutes": float(duration),
                        "mean_distance_miles": float(distance),
                    }
                    # Execute each original SELECT, compare result sizes to the exported manifest.
                    manifest = {
                        x["query"]: x["result_rows"]
                        for x in load(reports / "analytics/query_manifest.json")
                    }
                    evidence["query_results"] = {}
                    files = sorted((root / "sql/queries").glob("*.sql"))
                    if len(files) != 10 or set(manifest) != {f.stem for f in files}:
                        raise ValueError(
                            "Expected ten unique queries and a matching manifest"
                        )
                    for sql in files:
                        frame = con.execute(
                            sql.read_text(encoding="utf-8-sig")
                        ).fetchdf()
                        exported = pd.read_csv(
                            reports / "analytics" / f"{sql.stem}.csv"
                        )
                        # Normalize order for tied rankings; compare numbers within floating tolerance.
                        equal = True
                        try:
                            # Compare all values as rows, allowing a different order for ties.
                            cols = list(frame.columns)
                            pd.testing.assert_frame_equal(
                                frame.sort_values(cols).reset_index(drop=True),
                                exported.sort_values(cols).reset_index(drop=True),
                                check_dtype=False,
                                rtol=1e-7,
                                atol=1e-6,
                            )
                        except (AssertionError, ValueError, KeyError, TypeError):
                            equal = False
                        check(
                            "SQL " + sql.stem,
                            0 < len(frame) == manifest.get(sql.stem) and equal,
                            f"{len(frame)} rows; CSV match={equal}",
                        )
                        evidence["query_results"][sql.stem] = json.loads(
                            frame.to_json(orient="records", date_format="iso")
                        )
                    outliers = con.execute(
                        "SELECT count(*) FILTER (WHERE trip_distance>100), max(trip_distance), count(*) FILTER (WHERE trip_duration_minutes>240),max(trip_duration_minutes),count(*) FILTER (WHERE fare_amount<0) FROM curated.fact_trips"
                    ).fetchone()
                    evidence["diagnostics_only"] = dict(
                        zip(
                            [
                                "distance_over_100mi",
                                "max_distance_mi",
                                "duration_over_240min",
                                "max_duration_min",
                                "negative_fares",
                            ],
                            outliers,
                        )
                    )
            evidence[mode] = {"quality": q, "warehouse": w}
        except Exception as exc:  # noqa: BLE001 - record the failing group and continue
            check(mode + " verification", False, exc)
    for name in ("test_unit.py", "test_dashboard_v2.py"):
        proc = subprocess.run(
            [sys.executable, str(root / "tests" / name)], cwd=root, check=False
        )
        check(name, proc.returncode == 0)
    if args.browser_tests:
        try:
            from check_pages import inspect_pages

            for page, ok, detail in inspect_pages(root, demo=args.demo_only):
                check("V2 page " + page, ok, detail)
            print("Streamlit AppTest excludes external map loading and visual review.")
        except Exception as exc:  # noqa: BLE001 - record the failing group and continue
            check("Streamlit AppTest", False, exc)
    goal = (32 if args.demo_only else 52) + (7 if args.browser_tests else 0)
    evidence.update(
        checks=checks,
        generated_utc=datetime.now(UTC).isoformat(),
        all_passed=len(checks) == goal and all(x["passed"] for x in checks),
    )
    out = (
        Path(args.output).resolve()
        if args.output
        else root / ("demo_reports" if args.demo_only else "reports") / "final_review"
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / "final_check.json").write_text(
        json.dumps(evidence, indent=2, default=str), encoding="utf-8"
    )
    if evidence["all_passed"]:
        from sql_answers import export

        export(root, out, evidence, demo=args.demo_only)
    print(
        f"\n{sum(x['passed'] for x in checks)}/{len(checks)} checks passed. Evidence: {out / 'final_check.json'}"
    )
    return 0 if evidence["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
