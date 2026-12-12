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

## Candidate update — 2026-12-09
- Added alpha.py: fixed trend and breakout signals, closed 15-minute bars, 96-bar slow average and 16-bar fast average. These are experimental choices, not optimized parameters.
- Added alpha_compare.py: compares baseline and two candidates on development interval only, assumed per-side fees 0.4%, 0.8%, 1.6%; no holdout selection or production changes.
- Added four synthetic unit tests in test_alpha.py. Not executed in this run; Python execution of the published files has not been verified. Run python -m unittest discover -v before use.
- Real historical bid/ask data still missing. No market performance claims. Freeze selection and run untouched holdout only after development comparison; candidate-specific holdout runner remains to be implemented.
- No deployment or account-state changes. PAPER_ONLY remains mandatory.

## Candidate update — 2026-12-10
- Added alpha_holdout.py: explicit single-strategy final holdout, selection-record consistency check, SHA256 input fingerprints, assumed 0.8% per-side base fee and doubled stress fee. Selection record does not prove independence or source authenticity; both remain unverified.
- Added three regression tests in test_alpha_holdout.py. New tests not executed in this run; no new test-pass claim.
- No real-market replay: verified long bid/ask history still unavailable. No deployment, no account changes. Next: execute complete suite and obtain documented historical data before freezing selection.

## Candidate update — 2026-12-11
- Hardened replay: reject missing first, middle or last quote minutes, non-minute boundaries and discontinuous candle calendars; sort timestamps before replay. Prevents partial windows from masquerading as complete validation.
- Added three regression test methods in test_replay_coverage.py. Python suite not executed in this run; no new pass claim. Run python -m unittest discover -v before use.
- Verified long historical bid/ask data still missing; no real-market replay or deployment. Next: execute suite and acquire documented quote history.

## Candidate update — 2026-12-12
- Replay now rejects misaligned candle timestamps and incomplete candle or quote symbol universes even when called directly rather than via CSV loader.
- Added three regression tests in test_replay_universe.py. Local checkout failed because GitHub DNS resolution was unavailable; tests not executed. No new test-pass claim.
- Real historical bid/ask data and full suite execution remain outstanding. No deployment or account-state changes.
