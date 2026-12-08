import csv, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import lab, paper
from market import PAIRS
from trader import Bar

class LabTests(unittest.TestCase):
    def data(self):
        start=1800054000
        candles={t:{p:Bar(str(t),p,100,101,99,100,100) for p in PAIRS} for t in range(start-60*900,start+900,900)}
        quotes={t:{p:(100,100.1) for p in PAIRS} for t in range(start,start+180,60)}
        return start,candles,quotes

    def test_only_closed_candles_and_no_future(self):
        start,c,q=self.data()
        original=paper.tick
        def tick(s,qs,h,ts):
            self.assertTrue(all(b[0]+900<=ts for history in h.values() for b in history))
            return original(s,qs,h,ts)
        with patch.object(paper,'tick',side_effect=tick):
            result=lab.replay(c,q,start,start+180,.004)
        c[start]={p:Bar(str(start),p,200,201,199,200,100) for p in PAIRS}
        self.assertEqual(result,lab.replay(c,q,start,start+180,.004))
        self.assertEqual(result['ticks'],3)

    def test_cost_stress_and_no_cash_trades(self):
        start,c,q=self.data()
        with patch.object(paper,'signal',return_value=(90,1)):
            base=lab.replay(c,q,start,start+180,.004)
            stress=lab.replay(c,q,start,start+180,.008)
        self.assertGreater(base['open_positions'],0)
        self.assertLess(stress['return_pct'],base['return_pct'])
        self.assertEqual(paper.FEE,.004)
        self.assertEqual(base['closed_trades'],0)

    def test_reject_short_holdout(self):
        start,c,q=self.data()
        with self.assertRaises(ValueError): lab.evaluate(c,q,start+60)

    def test_missing_symbol_or_minute(self):
        start,_,_=self.data()
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'q.csv'
            with path.open('w') as f:
                w=csv.writer(f); w.writerow(['timestamp','symbol','bid','ask'])
                for t in (start,start+120):
                    for p in PAIRS: w.writerow([t,p,100,100.1])
            with self.assertRaises(ValueError): lab.load_csv(path)
            path.write_text('timestamp,symbol,bid,ask\n1800054000,XBTEUR,100,100.1\n')
            with self.assertRaises(ValueError): lab.load_csv(path)

if __name__=='__main__': unittest.main()
