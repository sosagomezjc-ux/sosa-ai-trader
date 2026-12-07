"""Read-only Kraken public data. No private endpoint or credentials."""
import json, math, time, urllib.request, urllib.parse
from datetime import datetime, timezone
from trader import Bar
PAIRS=('XBTEUR','ETHEUR','SOLEUR','XRPEUR','LINKEUR')
INTERVAL=15
TICKER_KEYS={'XBTEUR':'XXBTZEUR','ETHEUR':'XETHZEUR','SOLEUR':'SOLEUR','XRPEUR':'XXRPZEUR','LINKEUR':'LINKEUR'}

def request(endpoint, **params):
    if endpoint not in ('OHLC','Ticker'): raise ValueError('Public read-only endpoints only')
    url='https://api.kraken.com/0/public/'+endpoint+'?'+urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'SosaPaper/2.0'}),timeout=12) as response:
        data=json.load(response)
    if data['error']: raise RuntimeError(str(data['error']))
    return data['result']

def ohlc(pair, interval=INTERVAL, now=None):
    result=request('OHLC',pair=pair,interval=interval)
    now=time.time() if now is None else now
    keys=[k for k in result if k!='last']
    if len(keys)!=1: raise ValueError('unexpected OHLC result')
    bars=[]; step=interval*60
    for r in result[keys[0]]:
        ts=int(r[0]); o,h,l,c,v=map(float,[r[1],r[2],r[3],r[4],r[6]])
        if ts>now or ts%step: raise ValueError('future or misaligned candle')
        if ts+step>now: continue # uncommitted candle excluded
        if not all(math.isfinite(x) for x in (o,h,l,c,v)) or min(o,h,l,c)<=0 or v<0 or h<max(o,l,c) or l>min(o,h,c): raise ValueError('invalid OHLC')
        bars.append((ts,Bar(datetime.fromtimestamp(ts,timezone.utc).isoformat(),pair,o,h,l,c,v)))
    bars.sort(key=lambda x:x[0]); times=[x[0] for x in bars]
    if len(bars)<51 or len(set(times))!=len(times) or any(b-a!=step for a,b in zip(times,times[1:])): raise ValueError('insufficient or missing candles')
    if times[-1] != int(now//step)*step-step: raise ValueError('missing latest closed candle')
    return bars

def quote(pair):
    result=request('Ticker',pair=pair)
    if len(result)!=1: raise ValueError('unexpected ticker')
    r=next(iter(result.values())); bid=float(r['b'][0]); ask=float(r['a'][0])
    if not (math.isfinite(bid) and math.isfinite(ask) and 0<bid<=ask): raise ValueError('invalid quote')
    return bid,ask


def quotes():
    result=request('Ticker',pair=','.join(PAIRS))
    if set(result)!=set(TICKER_KEYS.values()): raise ValueError('unexpected batch ticker keys')
    out={}
    for pair,key in TICKER_KEYS.items():
        r=result[key]; bid=float(r['b'][0]); ask=float(r['a'][0])
        if not (math.isfinite(bid) and math.isfinite(ask) and 0<bid<=ask): raise ValueError('invalid quote')
        out[pair]=(bid,ask)
    return out
