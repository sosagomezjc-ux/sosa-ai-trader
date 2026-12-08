"""Offline evidence gate. Never enables live trading or deploys anything."""
import math

def assess(report, paper_days, paper_trades, paper_return_pct, broker_costs_verified=False, rollback_verified=False, source_verified=False):
    def positive(value):
        return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>0
    def bounded(value, low, high):
        return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and low<=value<=high
    holdout=report.get('holdout',{})
    stress=report.get('holdout_double_fee',{})
    checks={
        'historical_source_verified':source_verified is True,
        'holdout_positive':positive(holdout.get('return_pct')),
        'stress_positive':positive(stress.get('return_pct')),
        'holdout_drawdown_below_10_pct':bounded(holdout.get('max_drawdown_pct'),0,9.999999),
        'holdout_not_halted':holdout.get('halted') is False,
        'paper_days_at_least_30':type(paper_days) is int and paper_days>=30,
        'paper_trades_at_least_100':type(paper_trades) is int and paper_trades>=100,
        'paper_positive':positive(paper_return_pct),
        'broker_costs_verified':broker_costs_verified is True,
        'rollback_verified':rollback_verified is True,
    }
    return {'checks':checks,'missing':[k for k,v in checks.items() if not v], 'preliminary_review_eligible':all(checks.values()),'live_authorized':False}
