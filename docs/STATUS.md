# Development status — 2026-12-07

- V3: deployed paper-only engine, no change in this commit.
- V4: locally tested candidate; not deployed. Local tests: 19 passed.
- Reproduce: python -m unittest discover -v (Python 3.10+ on Linux).
- Start locally with public read-only market data: python paper.py --once --state data/test_state.json
- The daily historical screening is NOT a valid backtest of the intraday engine.
- Estimated fee per side in paper.py: 0.4%, slippage 0.05%, not an account-specific quote.
- Remaining priority: prove compatibility of synthetic V3 state with V4, backup and rollback before any deployment; beware restart gap >120 seconds with open positions. Obtain long intraday history, compare fixed strategies on untouched chronological data, stress costs, report results including failures.
- Never put real or paper account snapshots, operation history or credentials into this public repository.
- No live execution, no generative AI, no dashboard yet.
- Do not use local synthetic tests as evidence of market profitability.
