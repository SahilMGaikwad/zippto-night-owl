"""Regression checks against independently reconciled official dataset v1.1."""
import unittest
import numpy as np
import pandas as pd
from analyze import load
from prepare import timestamp_ist, OUT
import json

class TestAnalysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.o,cls.s,cls.u,cls.a=load()
    def test_utc_boundary(self):
        t=timestamp_ist(pd.DataFrame({'created_at':['2026-09-27T18:30:00Z','2026-09-28 04:00:00'],'source_system':['legacy_pos','app']}))
        self.assertEqual(str(t.iloc[0]),'2026-09-28 00:00:00')
        self.assertEqual(t.dt.hour.lt(4).tolist(),[True,False])
    def test_waterfall(self):
        a=self.a
        self.assertEqual(a['raw_rows']-a['duplicate_rows_removed']-a['test_removed']-a['refund_rows']-a['cancelled_removed'],len(self.o))
        self.assertEqual(len(self.o),316981);self.assertEqual(a['raw_utc'],102224)
        self.assertTrue(self.o.order_id.is_unique);self.assertEqual(self.o.isna().sum().sum(),0)
    def test_costs(self):
        o,s=self.o,self.s
        self.assertEqual(len(s),16*56)
        self.assertAlmostEqual(s.cost.sum(),2060800.0,places=2)
        self.assertAlmostEqual(o.store_cost.sum()+s.zero_order_cost.sum(),s.cost.sum(),places=2)
        self.assertTrue(np.allclose(o.net_revenue,.22*(o.gmv-o.discount)+o.delivery_fee))
        self.assertTrue(np.allclose(o.margin,o.net_revenue-o.rider_cost-o.packaging_cost-o.store_cost))
        self.assertTrue(np.allclose(o.net_gmv,o.gmv-o.refund))
    def test_answers(self):
        p=self.o[self.o.since_launch]; n=p[p.band.eq('Night')]; d=p[p.band.eq('Day')]
        a=pd.read_csv(OUT/'answers.csv').set_index('question_number')
        def ans(q): return json.loads(a.loc[q,'answer'])
        self.assertEqual(len(n),29343);self.assertEqual(len(p),173726)
        self.assertAlmostEqual(ans(3)[0]['night_pct'],100*len(n)/len(p),places=8)
        self.assertAlmostEqual(ans(4)[0]['aov'],n.gmv.mean(),places=8)
        self.assertAlmostEqual(ans(5)[0]['on_time_pct'],100*n.on_time.mean(),places=8)
        self.assertAlmostEqual(ans(6)[0]['margin_per_order'],(n.margin.sum()-self.s.zero_order_cost.sum())/len(n),places=8)
        self.assertAlmostEqual(ans(8)[0]['repeat_pct'],100*(n.groupby('customer_id').size()>=2).mean(),places=8)
        self.assertAlmostEqual(ans(9)[0]['refund_pct'],100*n.refund.sum()/n.gmv.sum(),places=8)
        self.assertEqual(self.u.night_orders.sum(),len(n));self.assertEqual(len(self.u),42000)
        fq=self.u.groupby('experiment_group').night_orders.mean()
        self.assertAlmostEqual(ans(12)[0]['lift_pct'],100*(fq.free_delivery/fq.control-1),places=8)
        self.assertEqual(ans(7)[0]['city'],'Hyderabad')
if __name__=='__main__':unittest.main()
