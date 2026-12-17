"""Monthly ETL, reference data normalization, quarantine and 16 quality checks."""
import json
import time
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
from common import cli,load_config,paths,selected_months,month_bounds,connect,ident,lit,export,atomic_json,atomic_csv,fingerprint

RULES = [
 ('DQ01','Missing pickup timestamp','Quarantine','tpep_pickup_datetime IS NULL'),
 ('DQ02','Missing drop-off timestamp','Quarantine','tpep_dropoff_datetime IS NULL'),
 ('DQ03','Non-positive local duration','Quarantine','tpep_dropoff_datetime <= tpep_pickup_datetime'),
 ('DQ04','Pickup outside source month','Quarantine',None),
 ('DQ05','Missing/non-finite/negative distance','Quarantine','trip_distance IS NULL OR NOT isfinite(trip_distance) OR trip_distance < 0'),
 ('DQ06','Exact duplicate within source month','Deduplicate','duplicate_rank > 1'),
 ('DQ07','Unmapped pickup zone','Map to unknown','PULocationID IS NULL OR PULocationID NOT IN (SELECT location_id FROM zones)'),
 ('DQ08','Unmapped drop-off zone','Map to unknown','DOLocationID IS NULL OR DOLocationID NOT IN (SELECT location_id FROM zones)'),
 ('DQ09','Negative passenger count','Set to NULL','passenger_count < 0'),
 ('DQ10','Missing/unrecognized payment code','Map to unknown','payment_type IS NULL OR payment_type NOT IN (0,1,2,3,4,5,6)'),
 ('DQ11','Missing/non-finite fare','Quarantine','fare_amount IS NULL OR NOT isfinite(fare_amount)'),
 ('DQ12','Negative fare or total','Flag only','fare_amount < 0 OR total_amount < 0'),
]
REJECT=['DQ01','DQ02','DQ03','DQ04','DQ05','DQ11']


def report(dataset,rule,description,action,count):
    return dict(dataset=dataset,rule=rule,description=description,action=action,violations=int(count))


def frame_export(con,frame,path):
    con.register('frame_to_export',frame)
    try: export(con,'SELECT * FROM frame_to_export',path)
    finally: con.unregister('frame_to_export')


def references(cfg,p,months,con):
    rr=[]; ref=[]
    z=pd.read_csv(p['raw']/'zones/taxi_zone_lookup.csv')
    z['LocationID']=pd.to_numeric(z['LocationID'],errors='coerce').astype('Int64')
    missing=z.LocationID.isna() | (z.LocationID<=0).fillna(False)
    dup=z.LocationID.duplicated(keep=False) & ~missing
    bad=z[missing|dup].copy(); bad['rejection_reason']=['DQ14' if x else 'DQ13' for x in missing[missing|dup]]
    good=z[~(missing|dup)].copy().rename(columns={'LocationID':'location_id','Borough':'borough','Zone':'zone_name'})
    for c in ['borough','zone_name','service_zone']: good[c]=good[c].fillna('Unknown').astype(str)
    frame_export(con,good,p['clean']/'zones/zones.parquet'); frame_export(con,bad,p['quarantine']/'zones/rejected.parquet')
    rr.extend([report('zones','DQ13','Conflicting duplicate zone IDs','Quarantine all duplicates',dup.sum()),report('zones','DQ14','Missing or non-positive zone ID','Quarantine',missing.sum())])
    ref.append(dict(dataset='zones',input_rows=len(z),accepted=len(good),quarantined=len(bad),duplicates_removed=0))
    assert len(z)==len(good)+len(bad)
    frames=[]
    for m in months:
        j=json.loads((p['raw']/'weather'/f'weather_{m}.json').read_text(encoding='utf-8'))
        if j['utc_offset_seconds']!=0: raise ValueError('Weather source must be UTC')
        w=pd.DataFrame(j['hourly']); w['source_month']=m; frames.append(w)
    w=pd.concat(frames,ignore_index=True)
    w['weather_hour_utc']=pd.to_datetime(w['time'],errors='coerce',utc=True)
    invalid_time=w.weather_hour_utc.isna()
    invalid_precip=w.precipitation.isna() | (w.precipitation<0)
    bad=w[invalid_time|invalid_precip].copy(); bad['rejection_reason']='DQ15/DQ16'
    valid=w[~(invalid_time|invalid_precip)].copy()
    dup=valid.weather_hour_utc.duplicated(keep='first')
    duplicates=valid[dup].copy(); duplicates['rejection_reason']='DQ15: repeated UTC hour'
    weather=valid[~dup].copy()
    weather['weather_hour_local']=weather.weather_hour_utc.dt.tz_convert(cfg['weather']['timezone']).dt.tz_localize(None)
    weather['weather_key']=weather.weather_hour_utc.dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    weather['weather_condition']='Dry'
    weather.loc[weather.precipitation>0,'weather_condition']='Other precipitation'
    weather.loc[weather.rain>0,'weather_condition']='Rain'
    weather.loc[weather.snowfall>0,'weather_condition']='Snow'
    frame_export(con,weather,p['clean']/'weather/weather.parquet'); frame_export(con,bad,p['quarantine']/'weather/rejected.parquet'); frame_export(con,duplicates,p['quarantine']/'weather/duplicates.parquet')
    rr.extend([report('weather','DQ15','Invalid/repeated UTC timestamp','Reject invalid, deduplicate overlap',invalid_time.sum()+dup.sum()),report('weather','DQ16','Missing or negative precipitation','Quarantine',invalid_precip.sum())])
    ref.append(dict(dataset='weather',input_rows=len(w),accepted=len(weather),quarantined=len(bad),duplicates_removed=len(duplicates)))
    assert len(w)==len(weather)+len(bad)+len(duplicates)
    print(f'Zones: {len(good)} accepted; Weather: {len(weather)} accepted, {len(duplicates)} duplicates',flush=True)
    return rr,ref


def clean_month(cfg,p,con,m,sample,force):
    t=time.perf_counter(); raw=p['raw']/'trips'/f'yellow_tripdata_{m}.parquet'; meta=pq.ParquetFile(raw)
    clean=p['clean']/'trips'/f'trips_{m}.parquet'; bad=p['quarantine']/'trips'/f'rejected_{m}.parquet'; dup=p['quarantine']/'trips'/f'duplicates_{m}.parquet'
    state=p['state']/f'clean_{m}.json'
    signature=dict(raw=fingerprint(raw),zones=fingerprint(p['raw']/'zones/taxi_zone_lookup.csv'),code=fingerprint(Path(__file__)),config=cfg['processing'],sample=sample)
    if not force and state.exists() and all(f.exists() for f in (clean,bad,dup)):
        old=json.loads(state.read_text()); stats=old['stats']
        if old['signature']==signature and all(pq.ParquetFile(f).metadata.num_rows==stats[k] for f,k in [(clean,'accepted'),(bad,'quarantined'),(dup,'duplicates_removed')]):
            print(f'CACHED: clean {m} ({stats["accepted"]:,} accepted)',flush=True)
            return dict(stats,status='CACHED',seconds=0),old['rules']
    begin,end=month_bounds(m); bounds=f'tpep_pickup_datetime < DATE {lit(begin)} OR tpep_pickup_datetime >= DATE {lit(end)}'
    cols=meta.schema_arrow.names; partition=', '.join(ident(c) for c in cols)
    sample_filter=''
    if sample:
        fraction=float(cfg['processing']['sample_fraction']); seed=int(cfg['processing']['seed'])
        if not 0<fraction<=1: raise ValueError('Invalid sample fraction')
        sample_filter=f'WHERE hash(file_row_number,{seed}) % 1000000 < {round(fraction*1000000)}'
    flags=', '.join(f'coalesce(({bounds if r=="DQ04" else expr}),false) AS {r}' for r,_,_,expr in RULES)
    reject=' OR '.join(REJECT); reasons=', '.join(f'CASE WHEN {r} THEN {lit(r)} END' for r in REJECT)
    print('Cleaning',m,flush=True)
    con.execute(f'''CREATE OR REPLACE TEMP TABLE checked AS
      WITH ranked AS (SELECT *, row_number() OVER (PARTITION BY {partition} ORDER BY file_row_number) AS duplicate_rank
         FROM read_parquet(?,file_row_number=true) {sample_filter}),
      flagged AS (SELECT *, {flags} FROM ranked)
      SELECT *, CASE WHEN {reject} THEN 'rejected' WHEN DQ06 THEN 'duplicate' ELSE 'accepted' END AS dq_status,
      CASE WHEN {reject} THEN concat_ws(';',{reasons}) WHEN DQ06 THEN 'DQ06' ELSE NULL END AS rejection_reason FROM flagged''',[str(raw)])
    counts=con.execute("SELECT count(*), count(*) FILTER(WHERE dq_status='accepted'),count(*) FILTER(WHERE dq_status='rejected'),count(*) FILTER(WHERE dq_status='duplicate') FROM checked").fetchone()
    total,accepted,rejected,duplicates=map(int,counts); assert total==accepted+rejected+duplicates
    rc=con.execute('SELECT '+', '.join(f'count(*) FILTER(WHERE {r})' for r,*_ in RULES)+' FROM checked').fetchone()
    rules=[report(m,r,d,a,n) for (r,d,a,_),n in zip(RULES,rc)]
    # Explicit columns give a stable clean schema across months; raw columns survive in quarantine.
    query=f'''SELECT {lit(m)} || ':' || CAST(file_row_number AS VARCHAR) AS trip_key,
        {lit(raw.name)} AS source_file,{lit(m)} AS source_month,
        CAST(tpep_pickup_datetime AS TIMESTAMP) AS pickup_ts,CAST(tpep_dropoff_datetime AS TIMESTAMP) AS dropoff_ts,
        CASE WHEN DQ07 THEN 0 ELSE CAST(PULocationID AS INTEGER) END AS pickup_zone_id,
        CASE WHEN DQ08 THEN 0 ELSE CAST(DOLocationID AS INTEGER) END AS dropoff_zone_id,
        CASE WHEN DQ09 THEN NULL ELSE passenger_count END AS passenger_count,
        (passenger_count IS NULL OR DQ09) AS passenger_count_missing,
        CASE WHEN DQ10 THEN -1 ELSE CAST(payment_type AS INTEGER) END AS payment_type,
        CAST(trip_distance AS DOUBLE) AS trip_distance,CAST(fare_amount AS DOUBLE) AS fare_amount,
        CAST(tip_amount AS DOUBLE) AS tip_amount, CAST(total_amount AS DOUBLE) AS total_amount,
        CAST(tpep_pickup_datetime AS DATE) AS pickup_date,
        date_trunc('hour',CAST(tpep_pickup_datetime AS TIMESTAMP)) AS pickup_hour_local,
        extract(hour FROM tpep_pickup_datetime)::INTEGER AS pickup_hour,
        extract(isodow FROM tpep_pickup_datetime)::INTEGER AS day_of_week,
        extract(isodow FROM tpep_pickup_datetime)>=6 AS is_weekend,
        epoch(tpep_dropoff_datetime-tpep_pickup_datetime)/60.0 AS trip_duration_minutes,
        fare_amount/nullif(trip_distance,0) AS fare_per_mile,
        extract(year FROM tpep_pickup_datetime)::INTEGER AS year,
        extract(month FROM tpep_pickup_datetime)::INTEGER AS month,
        DQ07,DQ08,DQ09,DQ10,DQ12
        FROM checked WHERE dq_status='accepted' '''
    export(con,query,clean); export(con,"SELECT * FROM checked WHERE dq_status='rejected'",bad); export(con,"SELECT * FROM checked WHERE dq_status='duplicate'",dup)
    for f,n in [(clean,accepted),(bad,rejected),(dup,duplicates)]: assert pq.ParquetFile(f).metadata.num_rows==n
    con.execute('DROP TABLE checked')
    stats=dict(month=m,raw_file_rows=meta.metadata.num_rows,input_rows=total,accepted=accepted,quarantined=rejected,duplicates_removed=duplicates,acceptance_rate=round(100*accepted/total,4) if total else 0,seconds=round(time.perf_counter()-t,3),status='PROCESSED')
    atomic_json(state,dict(signature=signature,stats=stats,rules=rules))
    print(f'{m}: {total:,} input | {accepted:,} accepted | {rejected:,} rejected | {duplicates:,} duplicates',flush=True)
    return stats,rules


def main(args):
    cfg=load_config(); sample=args.sample and not args.full; p=paths(args.demo,sample); months=selected_months(cfg,args.include_incremental); start=time.perf_counter(); monthly=[]
    with connect(cfg,p) as con:
        rules,reference=references(cfg,p,months,con)
        con.execute(f"CREATE TEMP VIEW zones AS SELECT * FROM read_parquet({lit(p['clean']/'zones/zones.parquet')})")
        for m in months:
            stats,rs=clean_month(cfg,p,con,m,sample,args.force); monthly.append(stats); rules.extend(rs)
    report_dir=p['reports']/'data_quality'
    for name,records in [('rule_results',rules),('trips_quality',monthly),('reference_quality',reference)]: atomic_csv(pd.DataFrame(records),report_dir/f'{name}.csv')
    totals={k:sum(r[k] for r in monthly) for k in ['input_rows','accepted','quarantined','duplicates_removed']}
    totals.update(mode='sample' if sample else 'full',synthetic=args.demo,months=months,acceptance_rate=round(100*totals['accepted']/totals['input_rows'],4) if totals['input_rows'] else 0,seconds=round(time.perf_counter()-start,3))
    assert totals['input_rows']==totals['accepted']+totals['quarantined']+totals['duplicates_removed']
    atomic_json(report_dir/'summary.json',totals); print(json.dumps(totals,indent=2)); print('CLEANING COMPLETED SUCCESSFULLY!')

if __name__=='__main__': main(cli(__doc__).parse_args())
