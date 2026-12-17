"""Check the output contract, record reconciliation, keys and SQL deliverables."""
import json
import pyarrow.parquet as pq
from common import cli,load_config,paths,selected_months,connect,atomic_json

def main(args):
    cfg=load_config(); p=paths(args.demo,args.sample and not args.full); months=selected_months(cfg,args.include_incremental); reports=p['reports']
    q=json.loads((reports/'data_quality/summary.json').read_text()); manifest=json.loads((reports/'profiling/ingestion_manifest.json').read_text()); queries=json.loads((reports/'analytics/query_manifest.json').read_text()); checks=[]
    def check(name,condition,detail=None):
        checks.append(dict(check=name,passed=bool(condition),detail=detail)); print(('PASS: ' if condition else 'FAIL: ')+name,flush=True)
    check('All requested months are covered',q['months']==months,months)
    check('Three raw formats',set(x['format'] for x in manifest)=={'parquet','csv','json'})
    raw_total=sum(x['rows'] for x in manifest if x['format']=='parquet')
    check('Full raw input reconciles',q['input_rows']==raw_total if not args.sample else q['input_rows']<=raw_total,raw_total)
    check('Accepted + rejected + duplicates = input',q['accepted']+q['quarantined']+q['duplicates_removed']==q['input_rows'])
    check('Ten business queries executed',len(queries)==10 and all((reports/'analytics'/f"{x['query']}.csv").exists() for x in queries))
    with connect(cfg,p,p['database'],read_only=True) as con:
        count,unique=con.execute('SELECT count(*),count(DISTINCT trip_key) FROM curated.fact_trips').fetchone()
        check('Fact grain and unique trip keys',count==unique==q['accepted'],count)
        check('Catalog has all 3 data zones',con.execute("SELECT count(DISTINCT table_schema) FROM information_schema.tables WHERE table_schema IN ('raw','clean','curated')").fetchone()[0]==3)
        for table,key in [('dim_date','date_key'),('dim_zone','zone_key'),('dim_weather','weather_key'),('dim_payment','payment_key')]:
            n,k=con.execute(f'SELECT count(*),count(DISTINCT {key}) FROM curated.{table}').fetchone(); check(f'{table}: unique non-null key',n==k,n)
        matched=con.execute('SELECT sum(trips) FROM curated.hourly_demand').fetchone()[0] or 0
        known=con.execute("SELECT count(*) FROM curated.fact_trips WHERE weather_key<>'UNKNOWN'").fetchone()[0]
        check('Hourly demand counts equal weather-matched trips',matched==known,matched)
        check('Valid trip measures',con.execute('SELECT count(*) FROM curated.fact_trips WHERE trip_duration_minutes<=0 OR trip_distance<0 OR fare_amount IS NULL').fetchone()[0]==0)
    atomic_json(reports/'validation/checks.json',checks)
    if not all(c['passed'] for c in checks): raise RuntimeError('Validation failed')
    print(f'ALL {len(checks)} VALIDATION CHECKS PASSED')

if __name__=='__main__': main(cli(__doc__).parse_args())
