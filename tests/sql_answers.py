"""Build a printable, offline SQL appendix only from verified results."""

from html import escape

QUESTIONS = (
    "Which pickup zones recorded the most trips?",
    "How did hourly demand compare in rainy and dry weather?",
    "When did weekday and weekend demand peak?",
    "Which pickup zones recorded the most base fares?",
    "How did average trip duration vary by weather?",
    "Which pickup and drop-off pair was most frequent?",
    "How did fare per mile vary by pickup borough?",
    "Which payment methods were most frequent?",
    "Which zones had the largest mean recorded card tip?",
    "How did hourly demand vary by temperature?",
)


def summary(index, rows):
    def groups(key, fmt):
        return ". ".join(f"{r[key]} averaged {fmt(r)}" for r in rows) + "."

    def best(key, label, fmt):
        valid = [r for r in rows if r.get(key) is not None]
        if not valid:
            return "The query returned no eligible values."
        high = max(r[key] for r in valid)
        leaders = " / ".join(label(r) for r in valid if r[key] == high)
        return f"{leaders} led with {fmt(high)}."

    def zone(r):
        return f"{r['zone_name']} ({r['borough']})"

    if index == 1:
        return best("trips", zone, lambda n: f"{n:,} trips")
    if index == 2:
        return groups(
            "rain_group",
            lambda r: (
                f"{r['avg_trips_per_hour']:,.2f} trips per hour across {r['observed_hours']:,} hours"
            ),
        )
    if index == 3:
        parts = []
        for kind in ("Weekday", "Weekend"):
            block = [r for r in rows if r["day_type"] == kind]
            if block:
                highest = max(r["avg_trips_per_hour"] for r in block)
                peak = ", ".join(
                    f"{r['pickup_hour']:02d}:00"
                    for r in block
                    if r["avg_trips_per_hour"] == highest
                )
                parts.append(
                    f"{kind} demand peaked at {peak} with {highest:,.2f} trips per observed hour."
                )
        return " ".join(parts)
    if index == 4:
        return best(
            "recorded_fares",
            zone,
            lambda n: f"USD {n:,.2f} in recorded base fares, including adjustments",
        )
    if index == 5:
        return groups(
            "weather_condition",
            lambda r: f"{r['avg_duration_minutes']:,.2f} minutes per trip",
        )
    if index == 6:
        return best(
            "trips",
            lambda r: f"{r['pickup_zone']} to {r['dropoff_zone']}",
            lambda n: f"{n:,} trips",
        )
    if index == 7:
        return groups(
            "borough", lambda r: f"USD {r['fare_per_mile']:.2f} per eligible mile"
        )
    if index == 8:
        return (
            ". ".join(
                f"{r['payment_name']} accounted for {r['share_percent']:.2f}% of trips"
                for r in rows
            )
            + "."
        )
    if index == 9:
        return (
            best(
                "avg_tip",
                lambda r: r["zone_name"],
                lambda n: f"USD {n:.2f} per recorded card tip",
            )
            + " Each zone has at least ten eligible observations."
        )
    return groups(
        "temperature_band",
        lambda r: f"{r['avg_trips_per_hour']:,.2f} trips per observed hour",
    )


def md(value):
    return escape(str(value), quote=False).replace("|", r"\|").replace("\n", " ")


def display(col, value):
    if value is None:
        return "—"
    if col == "pickup_hour":
        return f"{int(value):02d}:00"
    if col in ("trips", "observed_hours", "eligible_trips", "recorded_card_tips"):
        return f"{int(value):,}"
    if isinstance(value, float):
        return f"{value:,.2f}"
    return str(value)


STYLE = """body{margin:0 auto;max-width:1060px;padding:32px 5%;font:16px/1.5 system-ui,Arial;color:#122936;background:#f9fbfc}
header{border-top:5px solid #007c78}h1,h2{letter-spacing:-.035em;line-height:1.2}
h1{font-size:clamp(1.8rem,4vw,3rem)}h2{font-size:1.45rem}a,summary{color:#086966;text-decoration-thickness:1px}
nav{columns:2;column-gap:2rem;margin:2rem 0}nav a{display:block;font-size:.92rem;margin-bottom:.55rem;break-inside:avoid}
section{padding:1.3rem 0 2rem;border-top:1px solid #b9cdd3}b{color:#087772}pre{font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere;background:#102739;color:#f4f9fb;padding:16px;border-radius:5px}
table{border-collapse:collapse;width:100%;font-size:.89rem}td,th{padding:6px 10px;text-align:left}th{background:#112c40;color:white;text-transform:capitalize}td.num{text-align:right;font-variant-numeric:tabular-nums}tr:nth-child(even){background:#e8f1f2}
div{overflow-x:auto}details{margin:14px 0}summary{cursor:pointer}small{color:#436274}a.top{font-size:.84rem}
@media(max-width:650px){nav{columns:1}body{padding:20px 4%}}
@media print{body{font-size:10pt;background:white;padding:0}nav,.top{display:none}section{break-inside:avoid}tr{break-inside:avoid}td,th{padding:3px;font-size:9pt}th{color:#153344;border-bottom:solid 1px}h2,p{break-after:avoid}div{overflow:visible}}"""


def export(root, out, evidence, demo=False):
    scope = (
        "Synthetic fixture · January–March 2024"
        if demo
        else "NYC yellow taxis · January–April 2024"
    )
    count = evidence["demo_metrics" if demo else "real_metrics"]["accepted"]
    desc = f"{count:,} accepted records. All ten SQL results matched the saved CSV files. Times use New York local time. Amounts are in USD."
    notes = (
        "Hourly demand includes observed hours with zero trips. Weather describes one city reference point. "
        "Associations do not demonstrate causation. Fare per mile uses total fare divided by distance for eligible trips. "
        "The data omit most cash tips. Rows with the same reported value can tie."
    )
    title = "UrbanFlow SQL results"
    lines = [f"# {title}", "", scope, "", desc, "", notes, ""]
    rows_md = ["| Business question | Result |", "|---|---|"]
    parts = []
    links = []
    results = sorted(evidence["query_results"].items())
    if len(results) != len(QUESTIONS):
        raise ValueError("All 10 outputs are required")
    for i, (stem, rows) in enumerate(results, 1):
        if not rows or not stem.startswith(f"{i:02d}_"):
            raise ValueError("Missing or invalid SQL result " + stem)
        q = QUESTIONS[i - 1]
        a = summary(i, rows)
        source = (
            (root / "sql" / "queries" / (stem + ".sql"))
            .read_text(encoding="utf-8-sig")
            .strip()
        )
        cols = list(rows[0])
        rows_md.append(f"| {i}. {q} | {md(a)} |")
        lines += [
            f"## {i}. {q}",
            "",
            md(a),
            "",
            "~~~sql",
            source,
            "~~~",
            "",
            "| " + " | ".join(cols) + " |",
            "|" + "---|" * len(cols),
        ]
        links.append(f'<a href="#q{i}">{i:02d}. {escape(q)}</a>')
        parts += [
            f'<section id="q{i}"><b>QUERY {i:02d}</b><h2>{escape(q)}</h2><p>{escape(a)}</p>',
            "<div><table><thead><tr>"
            + "".join("<th>" + escape(c.replace("_", " ")) + "</th>" for c in cols)
            + "</tr></thead><tbody>",
        ]
        for row in rows:
            lines.append("| " + " | ".join(md(row[c]) for c in cols) + " |")
            cells = []
            for c in cols:
                cls = ' class="num"' if isinstance(row[c], (float, int)) else ""
                cells.append(f"<td{cls}>{escape(display(c, row[c]))}</td>")
            parts.append("<tr>" + "".join(cells) + "</tr>")
        lines.append("")
        parts += [
            "</tbody></table></div>",
            f"<details><summary>View SQL</summary><pre>{escape(source)}</pre></details>",
            '<a class="top" href="#start">Back to all questions</a></section>',
        ]
    (out / "SQL_RESULTS_APPENDIX.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "SQL_ANSWERS.md").write_text(
        "\n".join(
            [
                f"# {title}",
                "",
                scope,
                "",
                desc,
                "",
                *rows_md,
                "",
                notes,
                "",
                "[Queries and full result tables](SQL_RESULTS_APPENDIX.md)",
                "",
            ]
        ),
        encoding="utf-8",
    )
    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{title}</title><style>{STYLE}</style></head><body><header id="start"><h1>{title}</h1><b>{scope}</b>'
        f"<p>{desc}</p><small>{notes}</small><nav>{''.join(links)}</nav></header>{''.join(parts)}</body></html>"
    )
    (out / "SQL_RESULTS.html").write_text(html, encoding="utf-8")
