import unittest
from unittest.mock import patch
import market,paper,trader
class MarketV3Tests(unittest.TestCase):
    @patch('market.request')
    def test_batch_observed_schema(self,m):
        m.return_value={k:{'b':['100'],'a':['100.1']} for k in market.TICKER_KEYS.values()}
        self.assertEqual(market.quotes(),{k:(100,100.1) for k in market.PAIRS})
        m.assert_called_once_with('Ticker',pair=','.join(market.PAIRS))
        del m.return_value['SOLEUR']
        with self.assertRaises(ValueError): market.quotes()
    @patch('market.request')
    def test_missing_latest(self,m):
        base=1800000000; step=900
        m.return_value={'pair':[[base+i*step,100,101,99,100,100,100,10] for i in range(60)],'last':123}
        with self.assertRaises(ValueError): market.ohlc('XBTEUR',15,base+61*step+10)
    @patch('market.request')
    def test_future_candle(self,m):
        base=1800000000; step=900
        m.return_value={'pair':[[base+i*step,100,101,99,100,100,100,10] for i in range(62)],'last':123}
        with self.assertRaises(ValueError): market.ohlc('XBTEUR',15,base+60*step+10)
    def test_zero_volume(self):
        self.assertIsNone(trader.signal([trader.Bar('x','x',100,101,99,100,0)]*55))
    def test_paper_only_state(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as d:
            p=Path(d)/'state.json'; p.write_text('{"mode":"LIVE"}')
            with self.assertRaises(ValueError): paper.load(p)
if __name__=='__main__': unittest.main()
