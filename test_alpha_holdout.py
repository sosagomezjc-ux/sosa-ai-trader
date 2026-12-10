import unittest
from unittest.mock import patch
import alpha_holdout, paper

class HoldoutTests(unittest.TestCase):
    def test_isolation_and_fees(self):
        split=86400*20000
        quotes={split-30*86400: {},split+30*86400-60:{}}
        original=paper.signal
        with patch("alpha_holdout.lab.replay",return_value={}) as replay:
            result=alpha_holdout.evaluate({},quotes,split,"trend")
            self.assertEqual([c.args[2:] for c in replay.call_args_list],
                             [(split,split+30*86400,.008),(split,split+30*86400,.016)])
        self.assertIs(paper.signal,original)
        self.assertFalse(result["selection_independence_verified"])
    def test_short_interval(self):
        with self.assertRaises(ValueError):
            alpha_holdout.evaluate({}, {0:{}},86400,"baseline")
    def test_invalid_strategy(self):
        with self.assertRaises(ValueError):
            alpha_holdout.evaluate({}, {},0,"unknown")
