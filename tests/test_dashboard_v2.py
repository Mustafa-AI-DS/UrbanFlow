"""Tests for the read-only dashboard helpers (standard library unittest + pandas)."""
import sys
from pathlib import Path
import unittest
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dashboard'))
from v2_helpers import *

class DashboardTests(unittest.TestCase):
    def test_four_modes(self):
        for synthetic in (False,True):
            for sample in (False,True):
                r,d=dataset_paths('/root',synthetic,sample)
                self.assertEqual(r.name,'sample' if sample else ('demo_reports' if synthetic else 'reports'))
                self.assertEqual(d.parent.name,'sample' if sample else ('demo_data' if synthetic else 'data'))
    def test_exact_and_compact(self):
        self.assertEqual(compact(241660000,True),'$241.66M')
        self.assertEqual(compact(13_065_111),'13.07M')
        self.assertEqual(compact(-1000,True),'-$1.00K')
        self.assertEqual(compact(None),'—')
    def test_reconciliation_and_weighted_averages(self):
        daily=pd.DataFrame(dict(source_month=['a','b'],trips=[10,20],recorded_fares=[100,300],duration_sum=[100,600],distance_sum=[20,40]))
        quality=pd.DataFrame(dict(month=['a','b'],input_rows=[12,21],accepted=[10,20],quarantined=[1,1],duplicates_removed=[1,0]))
        m=summarize(daily,quality,['a','b']); self.assertTrue(m['reconciled']); self.assertEqual(m['trips'],30); self.assertAlmostEqual(m['duration'],700/30); self.assertEqual(m['input'],33)
        self.assertEqual(summarize(daily,quality,['b'])['fares'],300)
        quality.loc[0,'accepted']=11; self.assertFalse(summarize(daily,quality,['a','b'])['reconciled'])
    def test_zero_denominators(self): self.assertIsNone(safe_ratio(2,0))
    def test_queries_bind_values_and_use_correct_alias(self):
        for name in QUERIES:
            sql,p=query_spec(name,['2024-01','2024-04'],"O'Neil")
            self.assertNotIn("O'Neil",sql); self.assertEqual(sql.count('?'),len(p)); self.assertTrue(sql.strip().startswith('SELECT'))
            if name=='routes': self.assertIn('p.borough = ?',sql)
            elif name!='temperature': self.assertIn('z.borough = ?',sql)
        with self.assertRaises(ValueError): query_spec('DROP TABLE', ['2024-01'])
    def test_geo_ids(self):
        g={'type':'FeatureCollection','features':[{'properties':{'LocationID':'161'},'geometry':{'type':'Polygon','coordinates':[[[0,0],[1,0],[0,1],[0,0]]]}},{'properties':{'locationid':2},'geometry':{'type':'Point','coordinates':[0,0]}}]}
        geo,ids=normalize_geojson(g); self.assertEqual(ids,{'161'}); self.assertEqual(geo['features'][0]['id'],'161')
        with self.assertRaises(ValueError): normalize_geojson({'type':'FeatureCollection','features':[]})
    def test_benchmark(self):
        x=benchmark_metrics(pd.DataFrame({'threads':[2,4],'median_seconds':[.2,.15]})); self.assertAlmostEqual(x['reduction'],25); self.assertAlmostEqual(x['speedup'],4/3)
        self.assertIsNone(benchmark_metrics(pd.DataFrame({'threads':[2,4],'median_seconds':[.2,0]})))
    def test_empty_scope(self):
        with self.assertRaises(ValueError): query_spec('zones',[])

if __name__=='__main__': unittest.main(verbosity=2)
