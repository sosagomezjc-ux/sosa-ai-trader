import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import paper
from trader import Bar
class CandidateTests(unittest.TestCase):
    now=1767225600
    def data(self): return {k:[(100,Bar('x',k,100,101,99,100,100))] for k in paper.PAIRS}
    def quotes(self): return {k:(100,100.1) for k in paper.PAIRS}
    def test_net_target(self):
        entry,stop=100,98
        cost=entry*(1+paper.FEE)
        self.assertAlmostEqual((paper.exit_value(1,paper.net_target(entry,stop))-cost)/(cost-paper.exit_value(1,stop)),2)
    @patch('paper.signal',return_value=(90,1))
    def test_aggregate_risk_and_telemetry(self,m):
        s=paper.tick(paper.fresh(),self.quotes(),self.data(),self.now)
        t=paper.telemetry(s)
        self.assertLessEqual(t['open_risk_at_stops'],15+1e-8)
        self.assertEqual(t['closed_trades'],0)
        self.assertGreater(t['fees_estimated'],0)
        self.assertEqual(t['positions'],len(t['symbols']))
        self.assertIsNone(t['profit_factor'])
    @patch('paper.signal',return_value=(90,1))
    def test_close_report(self,m):
        s=paper.tick(paper.fresh(),self.quotes(),self.data(),self.now)
        s=paper.tick(s,{k:(110,110.1) for k in paper.PAIRS},self.data(),self.now+60)
        t=paper.telemetry(s)
        self.assertGreater(t['closed_trades'],0); self.assertEqual(t['win_rate'],1)
        self.assertGreater(t['realized_pnl'],0); self.assertEqual(t['positions'],0)
    def test_corrupt_state(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json'; s=paper.fresh(); s['cash']=-1; paper.save(p,s)
            with self.assertRaises(ValueError): paper.load(p)
if __name__=='__main__': unittest.main()
