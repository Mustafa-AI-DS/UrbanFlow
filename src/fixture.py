"""Deterministic synthetic data for offline tests. Never used in real mode."""
from datetime import datetime, timedelta
import json
from common import month_bounds


def generate(raw, months):
    import pandas as pd
    for sub in ('trips','zones','weather'): (raw/sub).mkdir(parents=True,exist_ok=True)
    zones=pd.DataFrame([(1,'Manhattan','Central','Yellow'),(2,'Queens','Airport','Boro'),(3,'Brooklyn','Park','Boro'),(4,None,None,None)],columns=['LocationID','Borough','Zone','service_zone'])
    zones.to_csv(raw/'zones/taxi_zone_lookup.csv',index=False)
    for m in months:
        begin,end=month_bounds(m); start=datetime.combine(begin,datetime.min.time())
        rows=[]
        for i in range(2400):
            pickup=start+timedelta(minutes=13*i+600)
            rows.append(dict(VendorID=1,tpep_pickup_datetime=pickup,tpep_dropoff_datetime=pickup+timedelta(minutes=10+i%30),passenger_count=None if i%23==0 else 1+i%3,RatecodeID=1,store_and_fwd_flag='N',PULocationID=999 if i%31==0 else 1+i%3,DOLocationID=2,trip_distance=1.0+i%15,payment_type=i%3+1,fare_amount=-12.0 if i%47==0 else 12.0+i%30,tip_amount=2.0,total_amount=20.0+i%30))
        for k, value in [('trip_distance',-2),('fare_amount',None),('tpep_pickup_datetime',None),('tpep_dropoff_datetime',None),('tpep_pickup_datetime',start-timedelta(days=1)),('tpep_dropoff_datetime',start-timedelta(minutes=1)),('passenger_count',-1),('payment_type',99)]:
            bad=rows[0].copy(); bad[k]=value; rows.append(bad)
        rows.append(rows[1].copy())
        pd.DataFrame(rows).to_parquet(raw/'trips'/f'yellow_tripdata_{m}.parquet',index=False)
        hours=int((end-begin).days+1)*24
        hourly={'time':[(start+timedelta(hours=i)).isoformat(timespec='minutes') for i in range(hours)],'temperature_2m':[float(4+i%16) for i in range(hours)],'relative_humidity_2m':[65]*hours,'precipitation':[1.0 if i%7==0 else 0.0 for i in range(hours)],'rain':[1.0 if i%7==0 else 0.0 for i in range(hours)],'snowfall':[0.0]*hours,'wind_speed_10m':[8.0]*hours,'weather_code':[61 if i%7==0 else 0 for i in range(hours)]}
        (raw/'weather'/f'weather_{m}.json').write_text(json.dumps({'utc_offset_seconds':0,'hourly':hourly}),encoding='utf-8')
