"""Daily historical screening: fixed strategy, chronological 60/40 split."""
import argparse,json,csv
from pathlib import Path
import trader
from market import PAIRS,ohlc

def evaluate(groups):
    dates=list(groups); cut=int(len(dates)*.6)
    if cut<60 or len(dates)-cut<30: raise ValueError('not enough data for chronological test')
    train=dict(list(groups.items())[:cut]); start=dates[cut]
    trader.FEE=.004
    a,_,_=trader.run(train); b,t,c=trader.run(groups,trade_start=start)
    # equal-weight gross buy-and-hold from first out-of-sample open, before costs
    benchmark=sum(groups[dates[-1]][s].c/groups[start][s].o-1 for s in groups[start])/len(groups[start])*100
    return dict(training=a,chronological_holdout=b,holdout_start=start,holdout_end=dates[-1],gross_equal_weight_benchmark_pct=benchmark,cash_benchmark_pct=0,fee_per_side=trader.FEE,source='see input provenance',note='Not evidence of forward performance; daily strategy differs from 15-minute paper strategy.'),t,c

def main():
    p=argparse.ArgumentParser(); p.add_argument('--csv',type=Path); p.add_argument('--out',type=Path,default=Path('historical_results')); a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    source=a.csv
    if source is None:
        series={k:ohlc(k,1440) for k in PAIRS}; common=set.intersection(*(set(ts for ts,_ in x) for x in series.values()))
        source=a.out/'kraken_daily.csv'
        with source.open('w',newline='') as f:
            w=csv.writer(f); w.writerow(['date','symbol','open','high','low','close','volume'])
            for k,rows in series.items():
                for ts,b in rows:
                    if ts in common: w.writerow([b.day[:10],k,b.o,b.h,b.l,b.c,b.v])
    m,t,c=evaluate(trader.load(source)); m['source']='USER_CSV_UNVERIFIED' if a.csv else 'KRAKEN_PUBLIC_OHLC_DAILY'
    (a.out/'report.json').write_text(json.dumps(m,indent=2)); trader.write_csv(a.out/'holdout_trades.csv',t,['symbol','entry_date','exit_date','qty','entry','exit','reason','pnl']); print(json.dumps(m,indent=2))
if __name__=='__main__': main()
