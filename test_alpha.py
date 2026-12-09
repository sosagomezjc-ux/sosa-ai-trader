import unittest
from trader import Bar
import alpha

class AlphaTests(unittest.TestCase):
    def bars(self, direction=1):
        return [Bar(str(i),"X",p,p+.2,p-.2,p,100) for i in range(100) for p in [100+direction*i*.3]]
    def test_uptrend(self):
        for method in ("trend","breakout"):
            self.assertIsNotNone(alpha.signal(self.bars(),method))
    def test_downtrend(self):
        for method in ("trend","breakout"):
            self.assertIsNone(alpha.signal(self.bars(-1),method))
    def test_warmup(self):
        self.assertIsNone(alpha.signal(self.bars()[:96]))
    def test_invalid_method(self):
        with self.assertRaises(ValueError):
            alpha.signal(self.bars(),"invalid")
