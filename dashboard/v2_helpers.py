"""Read-only dashboard helpers. No ETL or data modifications."""
from pathlib import Path
import json
import math
import pandas as pd

GEO_URL = 'https://data.cityofnewyork.us/resource/8meu-9t5y.geojson'
GEO_SOURCE = 'https://data.cityofnewyork.us/d/8meu-9t5y'

# Only fixed SELECT statements are exposed; all filter values are bound parameters.
QUERIES = {
    'zones': '''SELECT z.zone_key, z.zone_name, z.borough, count(*) AS trips,
    sum(f.fare_amount) AS fares, avg(f.trip_duration_minutes) AS avg_duration
    FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
    WHERE f.source_month IN ({months}) {borough} GROUP BY 1,2,3 ORDER BY trips DESC''',
    'heatmap': '''SELECT d.day_of_week, d.day_name, f.pickup_hour, count(*) AS trips
    FROM curated.fact_trips f JOIN curated.dim_date d USING(date_key)
    JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key
    WHERE f.source_month IN ({months}) {borough} GROUP BY 1,2,3 ORDER BY 1,3''',
    'routes': '''SELECT p.zone_name AS pickup, d.zone_name AS dropoff, count(*) AS trips,
    avg(f.trip_duration_minutes) AS avg_duration FROM curated.fact_trips f
    JOIN curated.dim_zone p ON f.pickup_zone_key=p.zone_key
    JOIN curated.dim_zone d ON f.dropoff_zone_key=d.zone_key
    WHERE f.source_month IN ({months}) {borough} GROUP BY 1,2 ORDER BY trips DESC LIMIT 20''',
    'temperature': '''SELECT CASE WHEN temperature_2m < 0 THEN '< 0' WHEN temperature_2m < 10 THEN '0–<10'
    WHEN temperature_2m < 20 THEN '10–<20' ELSE '20+' END AS temperature_band,
    count(*) AS observed_hours, sum(trips) AS trips, avg(trips) AS avg_trips
    FROM curated.hourly_demand WHERE strftime(weather_hour_local,'%Y-%m') IN ({months})
    AND temperature_2m IS NOT NULL GROUP BY 1 ORDER BY min(temperature_2m)''',
}

def dataset_paths(root, synthetic, sample):
    root=Path(root)
    data=root/('demo_data' if synthetic else 'data')
    reports=root/('demo_reports' if synthetic else 'reports')
    if sample: data=data/'sample'; reports=reports/'sample'
    return reports, data/'urbanflow.duckdb'

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def read_csv(path):
    return pd.read_csv(path, encoding='utf-8-sig')

def safe_ratio(n,d):
    return float(n)/float(d) if d else None

def compact(n, currency=False):
    if n is None or not math.isfinite(float(n)): return '—'
    sign='-' if n<0 else ''; prefix='$' if currency else ''; n=abs(n)
    for divisor,suffix in [(1e9,'B'),(1e6,'M'),(1e3,'K')]:
        if n>=divisor: return f'{sign}{prefix}{n/divisor:,.2f}{suffix}'
    return f'{sign}{prefix}{n:,.2f}' if currency else f'{sign}{n:,.0f}'

def select_months(df, months, field='source_month'):
    return df[df[field].astype(str).isin(months)].copy()

def summarize(daily, quality, months):
    d=select_months(daily,months); q=select_months(quality,months,'month')
    n=int(d.trips.sum()); raw=int(q.input_rows.sum()); accepted=int(q.accepted.sum())
    return dict(trips=n,fares=float(d.recorded_fares.sum()),duration=safe_ratio(d.duration_sum.sum(),n),
                distance=safe_ratio(d.distance_sum.sum(),n),input=raw,accepted=accepted,
                rejected=int(q.quarantined.sum()),duplicates=int(q.duplicates_removed.sum()),rate=safe_ratio(100*accepted,raw),
                reconciled=raw==accepted+int(q.quarantined.sum())+int(q.duplicates_removed.sum()) and n==accepted)

def query_spec(name, months, borough='All boroughs'):
    if name not in QUERIES or not months: raise ValueError('Unknown query or empty months')
    params=list(months); condition=''
    if borough!='All boroughs' and name!='temperature':
        condition='AND '+('p' if name=='routes' else 'z')+'.borough = ?'; params.append(borough)
    return QUERIES[name].format(months=','.join('?' for _ in months),borough=condition),params

def normalize_geojson(obj):
    if not isinstance(obj,dict) or obj.get('type')!='FeatureCollection': raise ValueError('Expected a GeoJSON FeatureCollection')
    features=[]; ids=set()
    for f in obj.get('features',[]):
        props={str(k).lower():v for k,v in (f.get('properties') or {}).items()}
        value=props.get('locationid',props.get('location_id'))
        geom=f.get('geometry') or {}
        if value is None or geom.get('type') not in ('Polygon','MultiPolygon'): continue
        try: key=str(int(value))
        except (ValueError,TypeError): continue
        # Plotly matches the canonical location ID, not a neighborhood name.
        features.append({'type':'Feature','id':key,'properties':{'locationid':key},'geometry':geom}); ids.add(key)
    if not features: raise ValueError('No taxi-zone polygons with LocationID found')
    return {'type':'FeatureCollection','features':features},ids

def benchmark_metrics(summary):
    med={int(row.threads):float(row.median_seconds) for row in summary.itertuples()}
    if not (med.get(2,0)>0 and med.get(4,0)>0): return None
    return {'two':med[2], 'four':med[4], 'speedup':med[2]/med[4], 'reduction':100*(med[2]-med[4])/med[2]}
