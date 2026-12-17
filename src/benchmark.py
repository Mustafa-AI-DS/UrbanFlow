"""Controlled comparison of 2 vs 4 DuckDB threads on identical clean data."""
import time
import pandas as pd
from common import cli,load_config,paths,selected_months,connect,read_parquet,atomic_csv,atomic_json

def main(args):
    cfg=load_config(); p=paths(args.demo,args.sample and not args.full); months=selected_months(cfg,args.include_incremental)
    files=[p['clean']/'trips'/f'trips_{m}.parquet' for m in months]
    sql=f'SELECT pickup_zone_id,pickup_hour,count(*) AS trips,sum(fare_amount) AS fare FROM {read_parquet(files)} GROUP BY 1,2 ORDER BY 1,2'
    records=[]; baseline=None
    # Warm each configuration once, then alternate order to reduce cache/order bias.
    for threads in (2,4):
        with connect(cfg,p,threads=threads) as con: con.execute(sql).fetchall()
    for trial in range(1,4):
        for threads in ((2,4) if trial%2 else (4,2)):
            with connect(cfg,p,threads=threads) as con:
                t=time.perf_counter(); rows=con.execute(sql).fetchall(); elapsed=time.perf_counter()-t
            signature=[(a,b,n,round(f,4)) for a,b,n,f in rows]
            if baseline is None: baseline=signature
            else:
                assert len(signature)==len(baseline)
                assert all(x[:3]==y[:3] and abs(x[3]-y[3])<0.01 for x,y in zip(signature,baseline))
            records.append(dict(trial=trial,threads=threads,seconds=elapsed,result_groups=len(rows),input_bytes=sum(f.stat().st_size for f in files)))
            print(f'threads={threads} trial={trial} elapsed={elapsed:.3f}s',flush=True)
    df=pd.DataFrame(records); summary=df.groupby('threads',as_index=False).seconds.median().rename(columns={'seconds':'median_seconds'})
    atomic_csv(df,p['reports']/'benchmarks/trials.csv'); atomic_csv(summary,p['reports']/'benchmarks/summary.csv')
    med=dict(zip(summary.threads,summary.median_seconds)); atomic_json(p['reports']/'benchmarks/details.json',dict(query=sql,synthetic=args.demo,months=months,warmup='one per configuration',speedup_2_over_4=med[2]/med[4] if med[4] else None,results_equal=True))
    print(summary.to_string(index=False))

if __name__=='__main__': main(cli(__doc__).parse_args())
