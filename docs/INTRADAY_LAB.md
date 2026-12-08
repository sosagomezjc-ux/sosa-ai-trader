# Intraday lab candidate — 2026-12-08

Scope: offline research only. Main and Railway deployment unchanged. No account data, credentials or service configuration included.

## Reproduce

Python 3.10+ on Linux:

`python -m unittest discover -v`

23 local tests passed: 19 original tests plus four new tests for closed candles, cost stress, invalid calendars and minimum holdout length. Tests use synthetic data, not evidence of market profitability.

`python lab.py --candles candles.csv --quotes quotes.csv --holdout-start UNIX_UTC_SECONDS --provenance "documented data source"`

- Candle columns: timestamp,symbol,open,high,low,close,volume. Timestamp is UTC Unix seconds at the 15-minute candle open.
- Quote columns: timestamp,symbol,bid,ask. UTC Unix seconds aligned to the minute. Values must be actual as-of quotes, not reconstructed spreads.
- Both calendars must contain all five supported EUR pairs at each timestamp; no missing intervals or duplicate rows. At least 51 closed candles before the first replay tick.
- Set UTC midnight holdout boundary before testing. Minimum 30 days on each side. Each period starts with a fresh simulated account; holdout also replays at double assumed fees. Results include cost-adjusted equal-weight passive benchmark and cash benchmark, drawdown and closed trades.
- Local reports include input SHA256 hashes and explicitly unverified source provenance. Do not commit market datasets or account state.

## Migration check

The archived V3 source generated an artificial state with both closed trades and open positions. V4 loaded it without alteration, produced telemetry, saved/reloaded the state to an isolated temporary file, and processed the next synthetic tick while preserving existing positions and trade history. This local cross-version test passed. It is not a test of the actual Railway account or a migration authorization. A real migration still requires backup/rollback validation and handling the existing restart safety rule.

## Limitations and next action

No long, verified intraday bid/ask dataset is available in this run; no real-market replay was performed. Minute sampling cannot capture intraminute stop crossings, actual fills, order-book depth, outages or fees applicable to a broker account. The lab runs the fixed V4 strategy, not an optimizer; alternative strategies and additional stress scenarios are future candidates. Obtain authorized historical quote and candle data, freeze the test split and execute the holdout before considering deployment. Real-money trading remains disabled.
