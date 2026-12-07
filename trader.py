"""SOSA AI TRADER V1: offline, long-only, daily OHLCV paper backtest. No broker/API."""
import argparse, csv, json, math, random, statistics
from dataclasses import dataclass
from pathlib import Path
from datetime import date, timedelta

CAPITAL=1000.0; RISK=.005; DAILY=.02; MAX_POS=3; FEE=.001; SLIP=.0005; THRESHOLD=75
@dataclass(frozen=True)
class Bar:
    day:str; symbol:str; o:float; h:float; l:float; c:float; v:float
@dataclass
class Position:
    qty:float; entry:float; stop:float; target:float; cost:float; day:str

def load(path):
    groups={}; seen=set()
    with open(path,newline='',encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            b=Bar(r['date'],r['symbol'],*(float(r[k]) for k in ('open','high','low','close','volume')))
            date.fromisoformat(b.day)
            if not b.symbol or not all(math.isfinite(x) for x in (b.o,b.h,b.l,b.c,b.v)) or min(b.o,b.h,b.l,b.c)<=0 or b.v<=0 or b.h<max(b.o,b.c,b.l) or b.l>min(b.o,b.c): raise ValueError(f'OHLCV inválido: {b}')
            if (b.day,b.symbol) in seen: raise ValueError('Fila duplicada')
            seen.add((b.day,b.symbol)); groups.setdefault(b.day,{})[b.symbol]=b
    if not groups: raise ValueError('CSV vacío')
    universe=set(next(iter(groups.values())))
    if any(set(g)!=universe for g in groups.values()): raise ValueError('Se requiere calendario común completo para todos los activos')
    return dict(sorted(groups.items()))

def signal(hist):
    if len(hist)<50: return None
    c=[b.c for b in hist]; last=c[-1]; ma20=statistics.mean(c[-20:]); ma50=statistics.mean(c[-50:])
    atr=statistics.mean(max(hist[i].h-hist[i].l,abs(hist[i].h-c[i-1]),abs(hist[i].l-c[i-1])) for i in range(len(hist)-14,len(hist)))
    vol=atr/last; impulse=last/c[-11]-1; avg_volume=statistics.mean(b.v for b in hist[-21:-1]); vr=hist[-1].v/avg_volume if avg_volume>0 else 0
    if not(last>ma20>ma50 and impulse>0 and .005<=vol<=.08 and vr>=.8): return None
    score=35+25*min(1,impulse/.06)+20*(1-min(1,abs(vol-.025)/.055))+20*min(1,vr/1.5)
    return (score,atr) if score>=THRESHOLD else None

def size(cash,equity,entry,stop):
    # Estimated round-trip loss including fees and exit slippage; no borrowing.
    per_unit=entry*(1+FEE)-stop*(1-SLIP)*(1-FEE)
    if per_unit<=0 or cash<=0 or equity<=0: return 0
    return math.floor(min(equity*RISK/per_unit,cash/(entry*(1+FEE)))*1e6)/1e6

def run(groups, trade_start=None):
    cash=CAPITAL; positions={}; hist={}; trades=[]; curve=[]; previous=CAPITAL; peak=CAPITAL; dd=0; lock_days=0; orders=0; total_fees=0; max_positions=0
    def equity(prices): return cash+sum(p.qty*prices[s] for s,p in positions.items())
    def exit_trade(s,raw,day,reason):
        nonlocal cash,total_fees
        p=positions.pop(s); px=raw*(1-SLIP); fee=p.qty*px*FEE; proceeds=p.qty*px-fee; cash+=proceeds; total_fees+=fee
        trades.append(dict(symbol=s,entry_date=p.day,exit_date=day,qty=p.qty,entry=p.entry,exit=px,reason=reason,pnl=proceeds-p.cost))
    for day,bars in groups.items():
        opens={s:b.o for s,b in bars.items()}; closes={s:b.c for s,b in bars.items()}; threshold=previous*(1-DAILY); locked=equity(opens)<=threshold
        # Gap exits precede new positions; adverse gaps can exceed stop risk.
        for s,p in list(positions.items()):
            b=bars[s]
            if b.o<=p.stop: exit_trade(s,b.o,day,'gap_stop')
            elif b.o>=p.target: exit_trade(s,p.target,day,'gap_target_conservative')
        locked=locked or equity(opens)<=threshold
        candidates=[]
        for s in bars:
            if s not in positions:
                sig=signal(hist.get(s,[]))
                if sig: candidates.append((sig[0],s,sig[1]))
        for score,s,atr in sorted(candidates,key=lambda x:(-x[0],x[1])):
            if trade_start is not None and day<trade_start: break
            if locked or len(positions)>=MAX_POS: break
            e=equity(opens); entry=bars[s].o*(1+SLIP); distance=max(2*atr,entry*.01); stop=entry-distance
            if stop<=0: continue
            qty=size(cash,e,entry,stop)
            if qty<=0: continue
            # Reserve at most the remaining daily budget for new and existing stops.
            open_risk=sum(max(0,p.qty*(opens[k]-p.stop*(1-SLIP)*(1-FEE))) for k,p in positions.items())
            new_risk=qty*(entry*(1+FEE)-stop*(1-SLIP)*(1-FEE))
            if open_risk+new_risk>max(0,e-threshold)+1e-8: continue
            cost=qty*entry*(1+FEE); cash-=cost; total_fees+=qty*entry*FEE
            positions[s]=Position(qty,entry,stop,entry+2*distance,cost,day); orders+=1; max_positions=max(max_positions,len(positions))
            locked=locked or equity(opens)<=threshold
        # Daily bars do not show event order: if both exits touched, stop first.
        for s,p in list(positions.items()):
            b=bars[s]
            if b.l<=p.stop: exit_trade(s,p.stop,day,'stop')
            elif b.h>=p.target: exit_trade(s,p.target,day,'target')
        e=equity(closes); locked=locked or e<=threshold
        if locked: lock_days+=1
        peak=max(peak,e); dd=max(dd,1-e/peak); curve.append(dict(date=day,equity=e,cash=cash,positions=len(positions),daily_lock=locked)); previous=e
        for s,b in bars.items(): hist.setdefault(s,[]).append(b)
    wins=sum(t['pnl']>0 for t in trades)
    metrics=dict(initial=CAPITAL,final=previous,return_pct=(previous/CAPITAL-1)*100,max_drawdown_pct=dd*100,entries=orders,closed_trades=len(trades),win_rate_pct=100*wins/len(trades) if trades else None,fees=total_fees,locked_days=lock_days,open_positions=len(positions),max_positions=max_positions)
    return metrics,trades,curve

def demo(path):
    rng=random.Random(42); symbols=['DEMO_A','DEMO_B','DEMO_C','DEMO_D','DEMO_E']; prices=dict(zip(symbols,[25,55,100,150,80])); start=date(2024,1,1)
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['date','symbol','open','high','low','close','volume']); i=0
        for d in range(520):
            dt=start+timedelta(days=d)
            if dt.weekday()>4: continue
            for j,s in enumerate(symbols):
                prev=prices[s]; o=prev*math.exp(rng.gauss(0,.003)); drift=.002+.003*math.sin(i/23+j); c=o*math.exp(rng.gauss(drift,.014)); h=max(o,c)*(1+rng.uniform(.002,.012)); l=min(o,c)*(1-rng.uniform(.002,.012)); v=rng.randint(80000,220000); prices[s]=c
                w.writerow([dt.isoformat(),s,*[round(x,6) for x in (o,h,l,c)],v])
            i+=1

def write_csv(path,rows,fields):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__); g=p.add_mutually_exclusive_group(required=True); g.add_argument('--demo',action='store_true'); g.add_argument('--csv',type=Path); p.add_argument('--out',type=Path,default=Path('resultados')); a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    path=a.csv
    if a.demo: path=a.out/'datos_sinteticos.csv'; demo(path)
    m,t,c=run(load(path)); m['source']='SYNTHETIC_NOT_MARKET' if a.demo else 'USER_CSV_UNVERIFIED'; (a.out/'metricas.json').write_text(json.dumps(m,indent=2),encoding='utf-8'); write_csv(a.out/'operaciones.csv',t,['symbol','entry_date','exit_date','qty','entry','exit','reason','pnl']); write_csv(a.out/'patrimonio.csv',c,['date','equity','cash','positions','daily_lock']); print(json.dumps(m,indent=2))
if __name__=='__main__': main()
