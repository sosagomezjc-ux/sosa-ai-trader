"""Persistent paper-only trading, observed quotes, no real orders."""
import argparse, json, math, os, time, tempfile, fcntl
from datetime import datetime, timezone
from pathlib import Path
from trader import signal, size, CAPITAL, RISK, DAILY, MAX_POS, FEE, SLIP
from market import PAIRS, ohlc, quotes as batch_quotes
FEE=.004 # conservative hypothetical per-side fee; not a verified account fee
MAX_SPREAD=.003; MAX_DRAWDOWN=.10; MAX_GAP=120
MAX_PORTFOLIO_RISK=.015; NET_REWARD_RISK=2.0

def exit_value(qty,bid):
    return qty*bid*(1-SLIP)*(1-FEE)

def net_target(entry,stop):
    cost=entry*(1+FEE); risk=cost-exit_value(1,stop)
    return (cost+NET_REWARD_RISK*risk)/((1-SLIP)*(1-FEE))

def telemetry(s):
    trades=s['trades']; wins=[t for t in trades if t['pnl']>0]; losses=[t for t in trades if t['pnl']<0]
    paid_fees=sum(t['qty']*(t['entry']+t['exit'])*FEE for t in trades)+sum(p['qty']*p['entry']*FEE for p in s['positions'].values())
    gross_loss=-sum(t['pnl'] for t in losses)
    return {**{k:s[k] for k in ('mode','equity','cash','locked','halted','last_tick','baseline','day','peak')},
        'version':'4.0-candidate', 'positions':len(s['positions']), 'symbols':list(s['positions']), 'closed_trades':len(trades),
        'realized_pnl':sum(t['pnl'] for t in trades), 'fees_estimated':paid_fees,
        'win_rate':len(wins)/len(trades) if trades else None, 'profit_factor':sum(t['pnl'] for t in wins)/gross_loss if gross_loss>0 else None,
        'daily_pnl':s['equity']-s['baseline'], 'drawdown':1-s['equity']/s['peak'],
        'open_risk_at_stops':sum(max(0,p['cost']-exit_value(p['qty'],p['stop'])) for p in s['positions'].values()),
        'latest_closed':trades[-1] if trades else None}

def fresh():
    return dict(mode='PAPER_ONLY',cash=CAPITAL,positions={},trades=[],day=None,baseline=CAPITAL,locked=False,halted=False,peak=CAPITAL,equity=CAPITAL,last_signal={},last_tick=None,errors=0)

def save(path,s):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
        json.dump(s,f,indent=2,allow_nan=False); f.flush(); os.fsync(f.fileno()); tmp=f.name
    os.replace(tmp,path)

def load(path):
    if not path.exists(): return fresh()
    s=json.loads(path.read_text()); 
    if s.get('mode')!='PAPER_ONLY': raise ValueError('not a paper-only state')
    if not all(math.isfinite(s[k]) and s[k]>=0 for k in ('cash','equity','baseline','peak')) or s['peak']<=0: raise ValueError('invalid persisted equity')
    if not set(s['positions'])<=set(PAIRS): raise ValueError('unknown persisted symbol')
    return s

def tick(s,quotes,hist,now):
    """All quotes collected before mutation; never fills at unseen historical prices."""
    if set(quotes)!=set(PAIRS) or set(hist)!=set(PAIRS): raise ValueError('incomplete market snapshot')
    if any(not (math.isfinite(b) and math.isfinite(a) and 0<b<=a) for b,a in quotes.values()): raise ValueError('invalid market snapshot')
    if s['last_tick'] is not None and now<=s['last_tick']: raise ValueError('non-monotonic clock')
    day=datetime.fromtimestamp(now,timezone.utc).date().isoformat()
    def eq(): return s['cash']+sum(p['qty']*quotes[k][0]*(1-SLIP)*(1-FEE) for k,p in s['positions'].items())
    def sell(k,reason):
        p=s['positions'].pop(k); px=quotes[k][0]*(1-SLIP); value=p['qty']*px*(1-FEE); s['cash']+=value
        s['trades'].append(dict(symbol=k,entry=p['entry'],exit=px,qty=p['qty'],pnl=value-p['cost'],reason=reason,entry_time=p['time'],exit_time=now))
    if day!=s['day']:
        # If offline at midnight, the last marked equity is a conservative proxy, not a midnight quote.
        s['baseline']=s['equity']; s['day']=day; s['locked']=False
    floor=s['baseline']*(1-DAILY)
    s['peak']=max(s['peak'],eq())
    if eq()<=s['peak']*(1-MAX_DRAWDOWN): s['halted']=True
    if eq()<=floor: s['locked']=True
    # Gap or missed polls are not backfilled with invented fills. Halt until operator reviews.
    if s['last_tick'] is not None and now-s['last_tick']>MAX_GAP and s['positions']: s['halted']=True
    for k,p in list(s['positions'].items()):
        bid=quotes[k][0]
        if s['halted'] or s['locked']: sell(k,'safety_liquidation')
        elif bid<=p['stop']: sell(k,'stop')
        elif bid>=p['target']: sell(k,'target')
    if eq()<=floor: s['locked']=True
    if eq()<=s['peak']*(1-MAX_DRAWDOWN): s['halted']=True
    if s['locked'] or s['halted']:
        for k in list(s['positions']): sell(k,'safety_liquidation')
    candidates=[]
    for k,history in hist.items():
        ts=history[-1][0]
        if ts<=s['last_signal'].get(k,-1): continue
        s['last_signal'][k]=ts
        if k in s['positions']: continue
        sig=signal([bar for _,bar in history])
        if sig: candidates.append((sig[0],k,sig[1]))
    for score,k,atr in sorted(candidates,key=lambda x:(-x[0],x[1])):
        if s['locked'] or s['halted'] or len(s['positions'])>=MAX_POS: break
        bid,ask=quotes[k]
        if (ask-bid)/ask>MAX_SPREAD: continue
        entry=ask*(1+SLIP); distance=max(2*atr,entry*.01); stop=entry-distance
        if stop<=0: continue
        per=entry*(1+FEE)-stop*(1-SLIP)*(1-FEE)
        open_risk=sum(max(0,p['qty']*(quotes[j][0]-p['stop'])*(1-SLIP)*(1-FEE)) for j,p in s['positions'].items())
        e=eq(); entry_risk=sum(max(0,p['cost']-exit_value(p['qty'],p['stop'])) for p in s['positions'].values())
        budget=min(e*RISK,max(0,e-floor-open_risk),max(0,e*MAX_PORTFOLIO_RISK-entry_risk))
        qty=math.floor(min(budget/per,s['cash']/(entry*(1+FEE)))*1e6)/1e6
        if qty<=0 or qty*entry<10: continue
        # Include immediate spread/fees in mark-to-market risk and daily budget.
        cost=qty*entry*(1+FEE); mark=qty*bid*(1-SLIP)*(1-FEE)
        if e-cost+mark<floor: continue
        s['cash']-=cost; s['positions'][k]=dict(qty=qty,entry=entry,stop=stop,target=net_target(entry,stop),cost=cost,time=now,score=score)
    s['equity']=eq(); s['last_tick']=now; s['errors']=0
    if s['equity']<=floor: s['locked']=True
    return s

def main():
    p=argparse.ArgumentParser(); p.add_argument('--state',type=Path,default=Path('data/state.json')); p.add_argument('--once',action='store_true'); a=p.parse_args()
    a.state.parent.mkdir(parents=True,exist_ok=True)
    with open(str(a.state)+'.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        s=load(a.state); histories={}; refreshed=0
        while True:
            start=time.time()
            try:
                if not histories or int(start//900)!=int(refreshed//900):
                    histories={k:ohlc(k) for k in PAIRS}; refreshed=time.time()
                quotes=batch_quotes()
                now=time.time()
                if now-start>45 or any(h[-1][0]!=int(now//900)*900-900 for h in histories.values()): raise RuntimeError('market snapshot too old')
                # copy state before processing: failure cannot partially commit a cycle.
                candidate=tick(json.loads(json.dumps(s)),quotes,histories,now); save(a.state,candidate); s=candidate
                print(json.dumps(telemetry(s),allow_nan=False),flush=True)
            except Exception as e:
                s['errors']+=1
                if s['positions']: s['halted']=True
                save(a.state,s); print('DATA/ENGINE ERROR; no new fills:',str(e),flush=True)
                if a.once: raise SystemExit(1)
            if a.once: break
            time.sleep(max(1,60-(time.time()-start)))
if __name__=='__main__': main()
