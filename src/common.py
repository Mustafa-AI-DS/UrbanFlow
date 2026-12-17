"""Configuration, paths, atomic outputs and DuckDB connections."""
import calendar
import hashlib
import json
import os
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_config():
    import yaml
    return yaml.safe_load((ROOT / 'config.yaml').read_text(encoding='utf-8-sig'))


def month_bounds(month):
    y, m = map(int, month.split('-'))
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1]) + timedelta(days=1)


def selected_months(cfg, incremental=False):
    return list(dict.fromkeys(cfg['initial_months'] + ([cfg['incremental_month']] if incremental else [])))


def paths(demo=False, sample=False):
    base = ROOT / ('demo_data' if demo else 'data')
    reports = ROOT / ('demo_reports' if demo else 'reports')
    work = base / 'sample' if sample else base
    if sample:
        reports = reports / 'sample'
    result = dict(raw=base/'raw', clean=work/'clean', curated=work/'curated',
                  quarantine=work/'quarantine', temp=work/'temp', reports=reports,
                  database=work/'urbanflow.duckdb', state=work/'state')
    for name, p in result.items():
        (p.parent if name=='database' else p).mkdir(parents=True, exist_ok=True)
    return result


def connect(cfg, p, database=':memory:', threads=None, read_only=False):
    import duckdb
    con = duckdb.connect(str(database), read_only=read_only)
    con.execute('SET threads = ?', [threads or int(cfg['processing']['threads'])])
    con.execute('SET memory_limit = ?', [cfg['processing']['memory_limit']])
    con.execute('SET temp_directory = ?', [str(p['temp'])])
    con.execute('SET preserve_insertion_order = false')
    return con


def lit(value):
    return "'" + str(value).replace("'", "''") + "'"


def ident(value):
    return '"' + str(value).replace('"', '""') + '"'


def read_parquet(files):
    if isinstance(files, (str, Path)):
        files = [files]
    return 'read_parquet([' + ','.join(lit(str(f)) for f in files) + '], union_by_name=true)'


def atomic_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.part')
    tmp.write_text(json.dumps(obj, indent=2, default=str), encoding='utf-8')
    tmp.replace(path)


def atomic_csv(frame, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.part')
    frame.to_csv(tmp, index=False)
    tmp.replace(path)


def export(con, query, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.part')
    tmp.unlink(missing_ok=True)
    try:
        con.execute(f'COPY ({query}) TO {lit(tmp)} (FORMAT PARQUET, COMPRESSION ZSTD)')
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def fingerprint(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def cli(description):
    import argparse
    p = argparse.ArgumentParser(description=description)
    p.add_argument('--include-incremental', action='store_true')
    p.add_argument('--demo', action='store_true', help='Isolated synthetic dataset, no network')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--sample', action='store_true', help='Isolated 1%% taxi sample')
    mode.add_argument('--full', action='store_true', help='Compatibility flag; full is the default')
    p.add_argument('--force', action='store_true', help='Recompute cached clean partitions')
    return p
