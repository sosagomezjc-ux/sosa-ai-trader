import unittest, tempfile
from pathlib import Path
from trader import *
class Tests(unittest.TestCase):
    def test_risk(self):
        q=size(1000,1000,100,98)
        self.assertLessEqual(q*(100*(1+FEE)-98*(1-SLIP)*(1-FEE)),5)
        self.assertLessEqual(q*100*(1+FEE),1000)
    def test_cash(self):
        self.assertLessEqual(size(20,1000,100,98)*100*(1+FEE),20)
        self.assertEqual(size(0,1000,100,98),0)
    def test_demo_and_no_lookahead(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'data.csv'; demo(path); data=load(path); metrics,trades,curve=run(data)
            self.assertGreater(metrics['closed_trades'],0)
            self.assertTrue(all(x['cash']>=-1e-8 and x['positions']<=MAX_POS for x in curve))
            self.assertTrue(all(x['positions']==0 for x in curve[:50]))
            prefix=dict(list(data.items())[:150]); _,_,c2=run(prefix)
            self.assertEqual(curve[:150],c2)
            self.assertEqual(metrics['entries'],metrics['closed_trades']+metrics['open_positions'])
    def test_gap_lock(self):
        groups={}; start=date(2024,1,1)
        for i in range(50):
            p=100+i; day=(start+timedelta(days=i)).isoformat(); groups[day]={'A':Bar(day,'A',p,p+2,p-2,p+1,100 if i<49 else 200)}
        day=(start+timedelta(days=50)).isoformat(); groups[day]={'A':Bar(day,'A',150,151,149,150,200)}
        day=(start+timedelta(days=51)).isoformat(); groups[day]={'A':Bar(day,'A',40,41,39,40,200)}
        m,t,c=run(groups); self.assertEqual(m['entries'],1); self.assertEqual(t[0]['reason'],'gap_stop'); self.assertTrue(c[-1]['daily_lock']); self.assertGreater(-t[0]['pnl'],5)
if __name__=='__main__': unittest.main()
