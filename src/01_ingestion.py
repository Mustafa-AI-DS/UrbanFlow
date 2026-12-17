"""Download original TLC and Open-Meteo files with validation and retry."""
import csv
import json
import time
from datetime import timedelta
from pathlib import Path

from common import cli, load_config, paths, selected_months, month_bounds, atomic_json, fingerprint

BASE = 'https://d37ci6vzurychx.cloudfront.net'
WEATHER = 'https://archive-api.open-meteo.com/v1/archive'
FIELDS = ['temperature_2m','relative_humidity_2m','precipitation','rain','snowfall','wind_speed_10m','weather_code']


def inspect(path, kind):
    if kind == 'parquet':
        import pyarrow.parquet as pq
        f = pq.ParquetFile(path)
        required = {'tpep_pickup_datetime','tpep_dropoff_datetime','trip_distance','fare_amount','PULocationID','DOLocationID','payment_type','passenger_count','total_amount','tip_amount'}
        if not required.issubset(f.schema_arrow.names):
            raise ValueError('Missing required taxi columns')
        rows = f.metadata.num_rows
    elif kind == 'csv':
        with open(path, encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            if not {'LocationID','Borough','Zone','service_zone'}.issubset(reader.fieldnames or []):
                raise ValueError('Invalid zone schema')
            rows = sum(1 for _ in reader)
    else:
        j = json.loads(path.read_text(encoding='utf-8'))
        h = j['hourly']; rows = len(h['time'])
        if j.get('utc_offset_seconds') != 0 or any(len(h[x]) != rows for x in FIELDS):
            raise ValueError('Invalid UTC weather response')
    if rows <= 0:
        raise ValueError('Empty file')
    return rows


def download(url, path, kind, params=None):
    import requests
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            return inspect(path,kind), 'CACHED'
        except Exception:
            print('Invalid cached file; replacing:', path.name, flush=True)
    tmp = path.with_name(path.name + '.part')
    for attempt in range(1, 4):
        try:
            with requests.get(url, params=params, stream=True, timeout=(20,90)) as r:
                r.raise_for_status()
                with tmp.open('wb') as f:
                    for block in r.iter_content(1024*1024):
                        if block: f.write(block)
            rows = inspect(tmp,kind)
            tmp.replace(path)
            return rows,'DOWNLOADED'
        except (requests.RequestException, OSError, ValueError, KeyError) as exc:
            print(f'{path.name}: attempt {attempt}/3 failed: {exc}',flush=True)
            if attempt == 3: raise
            time.sleep(attempt*2)
        finally:
            tmp.unlink(missing_ok=True)


def main(args):
    cfg=load_config(); p=paths(args.demo,args.sample); months=selected_months(cfg,args.include_incremental)
    if args.demo:
        from fixture import generate
        generate(p['raw'], months)
    manifest=[]
    def item(path, kind, url, params=None):
        rows,status=(inspect(path,kind),'SYNTHETIC') if args.demo else download(url,path,kind,params)
        manifest.append(dict(file=path.relative_to(p['raw']).as_posix(),format=kind,rows=rows,bytes=path.stat().st_size,sha256=fingerprint(path),source='synthetic fixture' if args.demo else url,parameters=params,status=status))
        print(f'{status}: {path.name} | {rows:,} rows',flush=True)
    for m in months:
        name=f'yellow_tripdata_{m}.parquet'
        item(p['raw']/'trips'/name,'parquet',f'{BASE}/trip-data/{name}')
    item(p['raw']/'zones/taxi_zone_lookup.csv','csv',f'{BASE}/misc/taxi_zone_lookup.csv')
    for m in months:
        begin,end=month_bounds(m)
        params=dict(latitude=cfg['weather']['latitude'],longitude=cfg['weather']['longitude'],start_date=begin.isoformat(),end_date=end.isoformat(),hourly=','.join(FIELDS),timezone='GMT')
        item(p['raw']/'weather'/f'weather_{m}.json','json',WEATHER,params)
    atomic_json(p['reports']/'profiling/ingestion_manifest.json',manifest)
    print('INGESTION COMPLETE:',sum(x['rows'] for x in manifest if x['format']=='parquet'),'taxi rows')

if __name__=='__main__': main(cli(__doc__).parse_args())
