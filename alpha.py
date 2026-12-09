"""Offline candidate signals; never imported by the deployed engine."""
import statistics
import math

def signal(history, method="trend"):
    if method not in ("trend", "breakout"):
        raise ValueError("unknown strategy")
    if len(history)<97:
        return None
    c=[b.c for b in history]
    if any(not math.isfinite(x) or x<=0 for x in c):
        return None
    atr=statistics.mean(max(history[i].h-history[i].l,abs(history[i].h-c[i-1]),abs(history[i].l-c[i-1])) for i in range(len(c)-14,len(c)))
    if not math.isfinite(atr) or not .002<=atr/c[-1]<=.08:
        return None
    slow=statistics.mean(c[-96:])
    fast=statistics.mean(c[-16:])
    momentum=c[-1]/c[-17]-1
    if not c[-1]>fast>slow or momentum<=0:
        return None
    if method=="breakout" and c[-1]<=max(b.h for b in history[-81:-1]):
        return None
    return (min(100,75+250*momentum),atr)
