"""Data profiling: schemas, null rates and basic quality indicators."""
import json
import pandas as pd
import pyarrow.parquet as pq
from common import cli,load_config,paths,selected_months,connect,ident,atomic_csv


def main(args):
    cfg=load_config(); p=paths(args.demo,args.sample); months=selected_months(cfg,args.include_incremental)
    output=p['reports']/'profiling'; summaries=[]; nulls=[]; schemas=[]
    def profile_frame(name,df):
        for c in df:
            schemas.append(dict(file=name,column=c,data_type=str(df[c].dtype)))
            n=int(df[c].isna().sum()); nulls.append(dict(file=name,column=c,null_count=n,null_percentage=100*n/len(df) if len(df) else 0))
    with connect(cfg,p) as con:
        for m in months:
            f=p['raw']/'trips'/f'yellow_tripdata_{m}.parquet'
            cols=pq.ParquetFile(f).schema_arrow
            for c in cols: schemas.append(dict(file=f.name,column=c.name,data_type=str(c.type)))
            counts=', '.join(f'count(*)-count({ident(c.name)})' for c in cols)
            r=con.execute(f'''SELECT count(*),min(tpep_pickup_datetime),max(tpep_pickup_datetime),count(*) FILTER(WHERE trip_distance<0),count(*) FILTER(WHERE fare_amount<0),count(*) FILTER(WHERE tpep_dropoff_datetime<=tpep_pickup_datetime),{counts} FROM read_parquet(?)''',[str(f)]).fetchone()
            n=r[0]; summaries.append(dict(file=f.name,rows=n,columns=len(cols),first_pickup=r[1],last_pickup=r[2],negative_distance=r[3],negative_fare=r[4],invalid_duration=r[5]))
            for c,k in zip(cols,r[6:]): nulls.append(dict(file=f.name,column=c.name,null_count=k,null_percentage=100*k/n if n else 0))
            print(f'{f.name}: {n:,} rows; negative fares {r[4]:,}; invalid durations {r[5]:,}',flush=True)
    z=pd.read_csv(p['raw']/'zones/taxi_zone_lookup.csv'); profile_frame('taxi_zone_lookup.csv',z)
    for m in months:
        f=p['raw']/'weather'/f'weather_{m}.json'; profile_frame(f.name,pd.DataFrame(json.loads(f.read_text())['hourly']))
    for name,rows in [('trips_summary',summaries),('missing_values',nulls),('data_schema',schemas)]: atomic_csv(pd.DataFrame(rows),output/f'{name}.csv')
    print('PROFILING COMPLETE')

if __name__=='__main__': main(cli(__doc__).parse_args())
