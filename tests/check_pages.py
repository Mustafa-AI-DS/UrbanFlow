"""Exercise the seven Streamlit pages against an existing data mode, without network calls."""

import argparse
import os
from pathlib import Path

PAGES = (
    "Executive overview",
    "Mobility explorer",
    "Weather intelligence",
    "Data quality center",
    "Pipeline & performance",
    "SQL explorer",
    "Architecture & catalog",
)
REQUIRED = (
    "Daily mobility demand",
    "Top pickup zones",
    "Temperature and demand",
    "Quality rule results",
    "Workflow execution",
    "Business question",
    "Data catalog",
)


def inspect_pages(root, demo=False, sample=False):
    import pyarrow as pa
    from streamlit.testing.v1 import AppTest

    root = Path(root).resolve()
    os.chdir(root)
    os.environ["URBANFLOW_DEMO"] = "1" if demo else "0"
    at = AppTest.from_file(str(root / "dashboard/app.py"), default_timeout=120).run()
    if sample:
        next(
            x for x in at.sidebar.checkbox if x.label == "Development sample"
        ).check().run()
    for idx, page in enumerate(PAGES):
        try:
            next(x for x in at.sidebar.radio if x.label == "WORKSPACE").set_value(
                page
            ).run(timeout=120)
            problems = [str(x.message) for x in at.exception] + [
                str(x.value) for x in at.error
            ]
            if problems:
                raise ValueError(" | ".join(problems))
            if not any(page in str(x.value) for x in at.markdown):
                raise ValueError("Selected page did not render")
            controls = [x.label for x in at.selectbox] + [x.value for x in at.subheader]
            if REQUIRED[idx] not in controls:
                raise ValueError("Missing " + REQUIRED[idx])
            if idx == 3:
                tables = [x.value for x in at.dataframe]
                if not any(
                    {"month", "input_rows", "accepted"} <= set(x) for x in tables
                ):
                    raise ValueError("Missing monthly table")
                path = root / ("demo_reports" if demo else "reports")
                if sample:
                    path /= "sample"
                if (path / "data_quality/reference_quality.csv").is_file() and not any(
                    {"dataset", "accepted", "quarantined"} <= set(x) for x in tables
                ):
                    raise ValueError("Missing reference quality table")
            if idx == 4:
                t = next(x.value for x in at.dataframe if "detail" in x.value)
                if (
                    len(t) != 13
                    or not t["passed"].all()
                    or not t["detail"].map(lambda v: isinstance(v, str)).all()
                ):
                    raise ValueError("Expected 13 passing rows with textual details")
                pa.Table.from_pandas(t, preserve_index=False)
            if (
                idx == 5
                and len(
                    next(
                        x for x in at.selectbox if x.label == "Business question"
                    ).options
                )
                != 10
            ):
                raise ValueError("Expected 10 SQL reports")
            yield page, True, ""
        except StopIteration:
            yield (
                page,
                False,
                "Missing dashboard control or table. Check the selected mode and report files.",
            )
        except Exception as exc:  # noqa: BLE001 - capture the error for this page
            yield page, False, str(exc) or type(exc).__name__


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--project", default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    results = list(inspect_pages(args.project, args.demo, args.sample))
    for name, ok, detail in results:
        print("PASS" if ok else "FAIL", name, detail)
    raise SystemExit(
        0 if len(results) == len(PAGES) and all(r[1] for r in results) else 1
    )
