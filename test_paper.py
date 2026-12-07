import unittest,tempfile
from unittest.mock import patch
from pathlib import Path
from datetime import datetime,timezone
import paper,market
from trader import Bar
class PaperTests(unittest.TestCase):
    now=1767225600
    def data(self,ts=100):
        return {k:[(ts,Bar('x',k,100,101,99,100,100))] for k in paper.PAIRS}
    def quotes(self,bid=100,ask=100.1): return {k:(bid,ask) for k in paper.PAIRS}
    @patch('paper.signal',return_value=(90,1))
    def test_entries_risk_dedup(self,m):
        s=paper.tick(paper.fresh(),self.quotes(),self.data(),self.now)
        self.assertEqual(len(s['positions']),3); self.assertGreaterEqual(s['cash'],0)
        for p in s['positions'].values(): self.assertLessEqual(p['qty']*(p['entry']*(1+paper.FEE)-p['stop']*(1-paper.SLIP)*(1-paper.FEE)),5+1e-8)
        n=len(s['positions']); paper.tick(s,self.quotes(),self.data(),self.now+60); self.assertEqual(len(s['positions']),n)
    @patch('paper.signal',return_value=(90,1))
    def test_loss_lock_and_persist(self,m):
        s=paper.tick(paper.fresh(),self.quotes(),self.data(),self.now)
        paper.tick(s,self.quotes(65,65.1),self.data(200),self.now+60)
        self.assertTrue(s['locked']); self.assertFalse(s['positions']); self.assertTrue(s['halted'])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json'; paper.save(p,s); self.assertEqual(paper.load(p),s)
        paper.tick(s,self.quotes(),self.data(300),self.now+86400); self.assertTrue(s['halted']); self.assertFalse(s['positions'])
    @patch('paper.signal',return_value=(90,1))
    def test_gap_halt(self,m):
        s=paper.tick(paper.fresh(),self.quotes(),self.data(),self.now)
        paper.tick(s,self.quotes(),self.data(200),self.now+300); self.assertTrue(s['halted']); self.assertFalse(s['positions'])
    @patch('paper.signal',return_value=(90,1))
    def test_wide_spread(self,m):
        s=paper.tick(paper.fresh(),self.quotes(99,101),self.data(),self.now); self.assertFalse(s['positions'])
    def test_incomplete(self):
        with self.assertRaises(ValueError): paper.tick(paper.fresh(),{},self.data(),self.now)
    @patch('market.request')
    def test_exclude_unclosed(self,m):
        base=1800000000; step=900; now=base+60*step+10
        m.return_value={'pair':[[base+i*step,100,101,99,100,100,100,10] for i in range(61)],'last':123}
        r=market.ohlc('XBTEUR',15,now); self.assertEqual(len(r),60); self.assertEqual(r[-1][0],base+59*step)
if __name__=='__main__': unittest.main()
