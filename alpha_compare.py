"""Offline comparison; holdout must remain untouched until selection is frozen."""
import argparse,json
from functools import partial
from unittest.mock import patch
import alpha,lab,paper

def compare(candles,quotes,split):
    times=sorted(quotes)
    if split%86400 or split-times[0]<30*86400 or times[-1]+60-split<30*86400:
        raise ValueError("require 30 days each side of UTC midnight split")
    results={}
    for name in ("baseline","trend","breakout"):
        fn=paper.signal if name=="baseline" else partial(alpha.signal,method=name)
        with patch.object(paper,"signal",fn):
            results[name]={str(fee):lab.replay(candles,quotes,times[0],split,fee) for fee in (.004,.008,.016)}
    return {"development_only":True,"split":split,"results":results,"fees_assumed":True}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--candles",required=True)
    p.add_argument("--quotes",required=True)
    p.add_argument("--split",required=True,type=int)
    a=p.parse_args()
    print(json.dumps(compare(lab.load_csv(a.candles,True),lab.load_csv(a.quotes),a.split),indent=2,allow_nan=False))

if __name__=="__main__":
    main()
