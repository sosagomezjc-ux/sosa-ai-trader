import unittest
import lab

class ReplayCoverageTests(unittest.TestCase):
    def test_missing_first_middle_last(self):
        for quotes in ({60:{},120:{}},{0:{},120:{}},{0:{},60:{}}):
            with self.subTest(quotes=quotes):
                with self.assertRaisesRegex(ValueError,'incomplete replay quote interval'):
                    lab.replay({},quotes,0,180,.008)

    def test_unaligned_boundary(self):
        with self.assertRaisesRegex(ValueError,'align to minutes'):
            lab.replay({}, {},1,181,.008)

    def test_missing_candle(self):
        with self.assertRaisesRegex(ValueError,'incomplete candle calendar'):
            lab.replay({0:{},1800:{}},{1800:{}},1800,1860,.008)
