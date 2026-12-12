"""Offline replay of V4 using timestamped bid/ask snapshots and closed OHLCV."""
import argparse, csv, hashlib, json, math
from bisect import bisect_right
from pathlib import Path
from unittest.mock import patch
import paper
from market import PAIRS
from trader import Bar


def load_csv(path, candle=False):
    groups = {}
    step = 900 if candle else 60
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            ts, pair = int(row['timestamp']), row['symbol']
            if ts < 0 or ts % step or pair not in PAIRS or pair in groups.get(ts, {}):
                raise ValueError('invalid or duplicate timestamp/symbol')
            keys = ('open','high','low','close','volume') if candle else ('bid','ask')
            vals = tuple(float(row[k]) for k in keys)
            if not all(math.isfinite(x) for x in vals):
                raise ValueError('nonfinite market data')
            if candle:
                o,h,l,c,v = vals
                if min(o,h,l,c)<=0 or v<0 or h<max(o,l,c) or l>min(o,h,c):
                    raise ValueError('invalid OHLCV')
                value = Bar(str(ts),pair,o,h,l,c,v)
            else:
                if not 0 < vals[0] <= vals[1]:
                    raise ValueError('invalid bid/ask')
                value = vals
            groups.setdefault(ts,{})[pair] = value
    times = sorted(groups)
    if not times or any(set(g)!=set(PAIRS) for g in groups.values()) or any(b-a!=step for a,b in zip(times,times[1:])):
        raise ValueError('incomplete market calendar')
    return {t:groups[t] for t in times}


def replay(candles, quotes, start, end, fee):
    if not 0 <= fee < .1 or end <= start:
        raise ValueError('invalid test range or fee')
    if start % 60 or end % 60:
        raise ValueError('replay boundaries must align to minutes')
    selected = sorted(t for t in quotes if start <= t < end)
    if len(selected) != (end-start)//60 or any(t != start+i*60 for i,t in enumerate(selected)):
        raise ValueError('incomplete replay quote interval')
    times = sorted(candles)
    if any(b-a != 900 for a,b in zip(times,times[1:])):
        raise ValueError('incomplete candle calendar')
    if any(t % 900 or set(candles[t]) != set(PAIRS) for t in times):
        raise ValueError('invalid candle alignment or universe')
    if any(set(quotes[t]) != set(PAIRS) for t in selected):
        raise ValueError('incomplete quote universe')
    state = paper.fresh()
    count, max_dd, worst_day = 0, 0., 0.
    first = last = None
    with patch.object(paper, 'FEE', fee):
        for ts in selected:
            snapshot = quotes[ts]
            n = bisect_right(times,ts-900)
            if n < 51 or times[n-1] != ts//900*900-900:
                raise ValueError('missing closed-candle warmup')
            # Never include the candle currently forming, or any future candle.
            hist = {p:[(t,candles[t][p]) for t in times[max(0,n-720):n]] for p in PAIRS}
            state = paper.tick(state,snapshot,hist,ts)
            count += 1
            first = snapshot if first is None else first
            last = snapshot
            max_dd = max(max_dd,1-state['equity']/state['peak'])
            worst_day = min(worst_day,state['equity']/state['baseline']-1)
        if count == 0:
            raise ValueError('empty replay interval')
        t = paper.telemetry(state)
        # Equal initial allocation, same round-trip friction as simulated fills.
        passive = sum(last[p][0]*(1-paper.SLIP)*(1-fee)/(first[p][1]*(1+paper.SLIP)*(1+fee)) for p in PAIRS)/len(PAIRS)
        return {'ticks':count,'return_pct':100*(state['equity']/paper.CAPITAL-1),'max_drawdown_pct':100*max_dd,
                'worst_daily_mark_pct':100*worst_day,'closed_trades':t['closed_trades'],'open_positions':t['positions'],
                'profit_factor':t['profit_factor'],'realized_pnl':t['realized_pnl'],'fees_estimated':t['fees_estimated'],
                'halted':state['halted'],'cash_benchmark_pct':0.,'passive_net_pct':100*(passive-1),'fee_per_side':fee}


def evaluate(candles, quotes, holdout_start):
    times = list(quotes)
    # Holdout date supplied before testing; do not select it from results.
    if holdout_start%86400 or holdout_start-times[0]<30*86400 or times[-1]+60-holdout_start<30*86400:
        raise ValueError('require >=30 days on each side and UTC midnight split')
    return {'development':replay(candles,quotes,times[0],holdout_start,paper.FEE),
            'holdout':replay(candles,quotes,holdout_start,times[-1]+60,paper.FEE),
            'holdout_double_fee':replay(candles,quotes,holdout_start,times[-1]+60,2*paper.FEE),
            'holdout_start_utc':holdout_start,'model':'V4 fixed, sampled bid/ask, no order-book depth or intraminute execution'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candles',type=Path,required=True); p.add_argument('--quotes',type=Path,required=True)
    p.add_argument('--holdout-start',type=int,required=True,help='UTC Unix seconds, fixed before running')
    p.add_argument('--provenance',required=True,help='source and acquisition description; not automatically verified')
    a=p.parse_args()
    report=evaluate(load_csv(a.candles,True),load_csv(a.quotes),a.holdout_start)
    report.update(provenance=a.provenance,source_verified=False,sha256={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in [('candles',a.candles),('quotes',a.quotes)]})
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=='__main__': main()
