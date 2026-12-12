import unittest
import lab
from market import PAIRS
from trader import Bar

class ReplayUniverseTests(unittest.TestCase):
    def fixture(self):
        start=1800054000
        candles={t:{p:Bar(str(t),p,100,101,99,100,100) for p in PAIRS}
                 for t in range(start-60*900,start,900)}
        quotes={start:{p:(100,100.1) for p in PAIRS}}
        return start,candles,quotes

    def test_missing_candle_symbol(self):
        s,c,q=self.fixture()
        del c[min(c)][PAIRS[0]]
        with self.assertRaisesRegex(ValueError,'candle alignment or universe'):
            lab.replay(c,q,s,s+60,.008)

    def test_missing_quote_symbol(self):
        s,c,q=self.fixture()
        del q[s][PAIRS[0]]
        with self.assertRaisesRegex(ValueError,'quote universe'):
            lab.replay(c,q,s,s+60,.008)

    def test_misaligned_candles(self):
        s,c,q=self.fixture()
        with self.assertRaisesRegex(ValueError,'candle alignment or universe'):
            lab.replay({t+1:v for t,v in c.items()},q,s,s+60,.008)

if __name__=='__main__': unittest.main()
