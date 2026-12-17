"""One command orchestrates the complete UrbanFlow workflow."""
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from common import paths,atomic_json

JOBS=[('ingestion','01_ingestion.py'),('profiling','02_profile_data.py'),('cleaning','03_clean_data.py'),('warehouse','04_build_warehouse.py'),('analytics','05_analytics.py'),('validation','06_validate.py')]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--include-incremental',action='store_true')
    parser.add_argument('--demo',action='store_true')
    parser.add_argument('--sample',action='store_true')
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--force',action='store_true')
    parser.add_argument('--benchmark',action='store_true')
    parser.add_argument('--streaming',action='store_true')
    args=parser.parse_args()
    if args.sample and args.full: parser.error('Choose either --sample or --full')
    p=paths(args.demo,args.sample); logdir=p['reports']/'logs'; logdir.mkdir(exist_ok=True)
    run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    flags=[flag for flag,enabled in [('--demo',args.demo),('--sample',args.sample),('--include-incremental',args.include_incremental),('--force',args.force)] if enabled]
    jobs=JOBS+([('benchmark','benchmark.py')] if args.benchmark else [])+([('streaming','streaming_demo.py')] if args.streaming else [])
    status=dict(run_id=run_id,mode='sample' if args.sample else 'full',synthetic=args.demo,incremental=args.include_incremental,status='RUNNING',jobs=[dict(name=n,status='PENDING') for n,_ in jobs])
    state=p['reports']/'pipeline_status.json'; atomic_json(state,status)
    start=time.perf_counter()
    try:
        for (name,script),job in zip(jobs,status['jobs']):
            job.update(status='RUNNING'); atomic_json(state,status); t=time.perf_counter()
            print(f'\n=== {name.upper()} ===',flush=True)
            with (logdir/f'{run_id}_{name}.log').open('w',encoding='utf-8') as log:
                proc=subprocess.Popen([sys.executable,'-u',str(ROOT/'src'/script),*flags],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env={**__import__('os').environ,'PYTHONIOENCODING':'utf-8'})
                for line in proc.stdout:
                    print(line,end='',flush=True); log.write(line); log.flush()
                code=proc.wait()
            job.update(status='SUCCESS' if code==0 else 'FAILED',seconds=round(time.perf_counter()-t,3),exit_code=code)
            atomic_json(state,status)
            if code: raise RuntimeError(f'{name} failed; see {logdir}')
        status['status']='SUCCESS'
        print('\nURBANFLOW PIPELINE COMPLETED SUCCESSFULLY!')
    except BaseException as exc:
        status.update(status='FAILED',error=str(exc)); raise
    finally:
        status['seconds']=round(time.perf_counter()-start,3)
        atomic_json(state,status); atomic_json(logdir/f'{run_id}_summary.json',status)

if __name__=='__main__': main()
