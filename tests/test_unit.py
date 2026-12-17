"""Dependency-light tests that run without DuckDB, PyArrow or network access."""
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from common import month_bounds,selected_months,lit,ident,read_parquet,atomic_json,fingerprint,cli

class Helpers(unittest.TestCase):
    def test_leap_year(self): self.assertEqual(month_bounds('2024-02'),(date(2024,2,1),date(2024,3,1)))
    def test_year_rollover(self): self.assertEqual(month_bounds('2024-12')[1],date(2025,1,1))
    def test_incremental_selection(self):
        cfg={'initial_months':['2024-01','2024-02'],'incremental_month':'2024-03'}
        self.assertEqual(selected_months(cfg),['2024-01','2024-02']); self.assertEqual(selected_months(cfg,True),['2024-01','2024-02','2024-03'])
    def test_no_duplicate_months(self):
        self.assertEqual(selected_months({'initial_months':['2024-01'],'incremental_month':'2024-01'},True),['2024-01'])
    def test_escaping(self):
        self.assertEqual(lit("a'b"),"'a''b'"); self.assertEqual(ident('a"b'),'"a""b"')
    def test_parquet_list(self): self.assertEqual(read_parquet(['a.parquet','b.parquet']),"read_parquet(['a.parquet','b.parquet'], union_by_name=true)")
    def test_atomic_json_and_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'nested/report.json'; atomic_json(p,{'n':2}); a=fingerprint(p)
            self.assertEqual(json.loads(p.read_text()),{'n':2}); self.assertFalse(p.with_name(p.name+'.part').exists())
            atomic_json(p,{'n':3}); self.assertNotEqual(a,fingerprint(p))
    def test_default_full(self): self.assertFalse(cli('test').parse_args([]).sample)

if __name__=='__main__': unittest.main()
