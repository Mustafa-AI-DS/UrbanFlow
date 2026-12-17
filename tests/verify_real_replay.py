"""Optional full integration verification on real data (may take time/download April)."""
import json
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(*flags):
    subprocess.run([sys.executable,str(ROOT/'run_pipeline.py'),*flags],cwd=ROOT,check=True)
    return json.loads((ROOT/'reports/data_quality/summary.json').read_text())

def main():
    import pandas as pd
    baseline=run(); replay=run()
    counts=['input_rows','accepted','quarantined','duplicates_removed']
    assert all(baseline[k]==replay[k] for k in counts)
    status=ROOT/'reports/data_quality/trips_quality.csv'; assert set(pd.read_csv(status).status)=={'CACHED'}
    extended=run('--include-incremental','--benchmark','--streaming')
    assert len(extended['months'])==4 and extended['accepted']>baseline['accepted']
    df=pd.read_csv(status).set_index('month'); assert all(df.loc[m,'status']=='CACHED' for m in baseline['months'])
    result={'baseline':baseline,'replay':replay,'incremental':extended,'idempotency_passed':True,'incremental_passed':True}
    (ROOT/'reports/validation/replay.json').write_text(json.dumps(result,indent=2))
    print('PASS: real full replay and incremental loading')
if __name__=='__main__': main()
