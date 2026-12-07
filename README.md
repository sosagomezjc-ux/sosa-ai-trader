# SOSA AI TRADER

Experimental autonomous quantitative trading system. **PAPER_ONLY — no real orders, no broker credentials, no proven returns.**

## Status
- V3: independently deployed paper engine; production experiment remains untouched.
- V4: candidate with cost-adjusted reward/risk, aggregate risk cap and telemetry. 19 local unit tests passed on 2026-12-07; this is not financial validation.
- Initial simulated equity EUR 1000, estimated risk per entry 0.5%, daily loss limit 2%, no leverage. Limits are not guaranteed against gaps or outages.

## Development protocol
1. Preserve the running paper account and its history; never publish account state or credentials.
2. Develop and validate candidates independently; no automatic production deploys.
3. Obtain intraday data with documented provenance, run chronological out-of-sample and cost-stress tests against cash and passive benchmarks.
4. Require at least 30 days and 100 closed paper trades, positive net results, controlled drawdown, verified execution costs and failure tests before considering a real-money pilot. These are minimum conditions, not proof of future profitability.
5. Any live integration or new spending requires separate authorization. No automatic transition to live trading.

Daily work: inspect actual logs, document evidence and blockers, implement one priority candidate or reproducible test at a time. Never invent results.
