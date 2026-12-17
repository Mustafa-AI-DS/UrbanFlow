"""Local file micro-batch streaming simulation with transactional checkpointing."""
import json
import pandas as pd
from common import cli,load_config,paths,connect,lit,atomic_csv,atomic_json

def main(args):
    cfg=load_config(); p=paths(args.demo,args.sample and not args.full); inbox=p['state']/'stream_inbox'; inbox.mkdir(exist_ok=True)
    # Extract accepted trips from the warehouse, then simulate three arrivals.
    with connect(cfg,p,p['database'],read_only=True) as source:
        rows=source.execute('SELECT trip_key,pickup_hour,pickup_zone_key,fare_amount FROM curated.fact_trips ORDER BY trip_key LIMIT 300').fetchdf()
    if len(rows)==0: raise ValueError('No accepted trips for stream demo')
    db=p['state']/'stream.duckdb'; db.unlink(missing_ok=True)  # isolated repeatable demo, not production data
    with connect(cfg,p,db) as con:
        con.execute('CREATE TABLE events(trip_key VARCHAR PRIMARY KEY,pickup_hour INTEGER,pickup_zone_key INTEGER,fare_amount DOUBLE)')
        con.execute('CREATE TABLE checkpoint(batch VARCHAR PRIMARY KEY, processed_at TIMESTAMP DEFAULT current_timestamp)')
        history=[]
        def consume(f):
            if con.execute('SELECT count(*) FROM checkpoint WHERE batch=?',[f.name]).fetchone()[0]:
                history.append(dict(batch=f.name,status='SKIPPED',total_events=con.execute('SELECT count(*) FROM events').fetchone()[0])); return
            con.execute('BEGIN TRANSACTION')
            try:
                con.execute(f'INSERT OR IGNORE INTO events SELECT * FROM read_parquet({lit(f)})')
                con.execute('INSERT INTO checkpoint(batch) VALUES (?)',[f.name]); con.execute('COMMIT')
            except Exception:
                con.execute('ROLLBACK'); raise
            history.append(dict(batch=f.name,status='PROCESSED',total_events=con.execute('SELECT count(*) FROM events').fetchone()[0]))
        files=[]
        for i in range(3):
            f=inbox/f'batch_{i+1}.parquet'; rows.iloc[i::3].to_parquet(f,index=False); files.append(f); consume(f)
        consume(files[0])
        n=con.execute('SELECT count(*) FROM events').fetchone()[0]; assert n==len(rows)
        atomic_csv(con.execute('SELECT pickup_hour,count(*) AS trips,sum(fare_amount) AS fares FROM events GROUP BY 1 ORDER BY 1').fetchdf(),p['reports']/'streaming/hourly_events.csv')
        atomic_csv(pd.DataFrame(history),p['reports']/'streaming/batch_history.csv')
        atomic_json(p['reports']/'streaming/summary.json',dict(mode='file micro-batch simulation',events=n,batches=3,replayed_batch='SKIPPED',synthetic=args.demo))
        print(pd.DataFrame(history).to_string(index=False))

if __name__=='__main__': main(cli(__doc__).parse_args())
