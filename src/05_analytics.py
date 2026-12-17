"""Run all business SQL questions and generate dashboard-ready aggregates."""
from common import ROOT,cli,load_config,paths,connect,atomic_csv,atomic_json

DASHBOARD = {
 'daily': '''SELECT source_month,date_key,count(*) AS trips,sum(fare_amount) AS recorded_fares, sum(trip_duration_minutes) AS duration_sum, sum(trip_distance) AS distance_sum FROM curated.fact_trips GROUP BY 1,2 ORDER BY 2''',
 'borough': '''SELECT f.source_month,z.borough,count(*) AS trips,sum(f.fare_amount) AS recorded_fares FROM curated.fact_trips f JOIN curated.dim_zone z ON f.pickup_zone_key=z.zone_key GROUP BY 1,2 ORDER BY 1,3 DESC''',
 'hour': '''SELECT source_month,pickup_hour,count(*) AS trips FROM curated.fact_trips GROUP BY 1,2 ORDER BY 1,2''',
 'weather': '''SELECT strftime(weather_hour_local,'%Y-%m') AS source_month,weather_condition,count(*) AS observed_hours,sum(trips) AS trips FROM curated.hourly_demand GROUP BY 1,2 ORDER BY 1,2''',
 'payment': '''SELECT source_month,payment_name,count(*) AS trips FROM curated.fact_trips f JOIN curated.dim_payment p USING(payment_key) GROUP BY 1,2 ORDER BY 1,3 DESC''',
 'duration_weather': '''SELECT source_month,weather_condition,count(*) AS trips,sum(trip_duration_minutes) AS duration_sum FROM curated.fact_trips f JOIN curated.dim_weather w USING(weather_key) GROUP BY 1,2 ORDER BY 1,2''',
}

def main(args):
    cfg=load_config(); p=paths(args.demo,args.sample and not args.full); out=p['reports']/'analytics'; results=[]
    with connect(cfg,p,p['database'],read_only=True) as con:
        for query in sorted((ROOT/'sql/queries').glob('*.sql')):
            df=con.execute(query.read_text(encoding='utf-8')).fetchdf()
            atomic_csv(df,out/f'{query.stem}.csv'); results.append(dict(query=query.stem,result_rows=len(df)))
            print(f'PASS: {query.stem} ({len(df)} rows)',flush=True)
        for name,query in DASHBOARD.items(): atomic_csv(con.execute(query).fetchdf(),out/f'dashboard_{name}.csv')
    atomic_json(out/'query_manifest.json',results)
    print('ANALYTICS COMPLETE')

if __name__=='__main__': main(cli(__doc__).parse_args())
