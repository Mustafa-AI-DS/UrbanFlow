"""Offline integration test; needs installed project dependencies. Three synthetic runs."""
import json
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(*flags):
    subprocess.run([sys.executable,str(ROOT/'run_pipeline.py'),'--demo',*flags],cwd=ROOT,check=True)
    p=ROOT/'demo_reports'; summary=json.loads((p/'data_quality/summary.json').read_text()); validation=json.loads((p/'validation/checks.json').read_text()); assert all(x['passed'] for x in validation)
    return summary

def main():
    import pandas as pd
    first=run('--force','--benchmark','--streaming'); second=run()
    keys=['input_rows','accepted','quarantined','duplicates_removed']
    assert all(first[k]==second[k] for k in keys)
    p=ROOT/'demo_reports/data_quality/trips_quality.csv'; assert set(pd.read_csv(p).status)=={'CACHED'}
    third=run('--include-incremental')
    assert len(third['months'])==4 and third['accepted']>second['accepted']
    states=pd.read_csv(p).set_index('month').status.to_dict(); assert all(states[m]=='CACHED' for m in first['months']); assert states[third['months'][-1]] in {'PROCESSED','CACHED'}
    print('PASS: offline full pipeline, idempotent replay, incremental addition, benchmark and streaming')

if __name__=='__main__': main()
