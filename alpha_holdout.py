"""Offline final holdout. Select strategy on development data before invoking."""
import argparse, hashlib, json
from pathlib import Path
from functools import partial
from unittest.mock import patch
import alpha, lab, paper

def evaluate(candles, quotes, split, strategy, fee=.008):
    if strategy not in ("baseline","trend","breakout"):
        raise ValueError("unknown strategy")
    times=sorted(quotes)
    if not times or split%86400 or split-times[0]<30*86400 or times[-1]+60-split<30*86400:
        raise ValueError("require 30 days each side of UTC midnight split")
    if not 0<fee<.05:
        raise ValueError("invalid fee")
    fn=paper.signal if strategy=="baseline" else partial(alpha.signal,method=strategy)
    with patch.object(paper,"signal",fn):
        normal=lab.replay(candles,quotes,split,times[-1]+60,fee)
        stress=lab.replay(candles,quotes,split,times[-1]+60,2*fee)
    return {"strategy":strategy,"holdout_start_utc":split,"holdout":normal,
            "holdout_double_fee":stress,"source_verified":False,
            "selection_independence_verified":False,"fees_assumed":True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candles",type=Path,required=True)
    p.add_argument("--quotes",type=Path,required=True)
    p.add_argument("--split",type=int,required=True)
    p.add_argument("--strategy",choices=["baseline","trend","breakout"],required=True)
    p.add_argument("--fee",type=float,default=.008)
    p.add_argument("--selection-record",type=Path,required=True,help="Previously frozen selection record")
    a=p.parse_args()
    record=json.loads(a.selection_record.read_text())
    if record.get("strategy")!=a.strategy or record.get("split")!=a.split or record.get("fee")!=a.fee:
        raise ValueError("selection record mismatch")
    report=evaluate(lab.load_csv(a.candles,True),lab.load_csv(a.quotes),a.split,a.strategy,a.fee)
    report["sha256"]={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in
                      [("candles",a.candles),("quotes",a.quotes),("selection_record",a.selection_record)]}
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
