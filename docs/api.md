# API guide

The API prefix is `/api/v1`. OpenAPI is at `/api/openapi.json`; interactive forms are at `/api/docs`. All state belongs to the local workspace. Send JSON for POST bodies. Validation errors return HTTP 422, missing records 404 and an invalid assessment transition 409. Unknown read endpoints do not resolve to the React application.

| Method and path | Inputs and response |
| --- | --- |
| GET /status | Mode, credential presence, authenticated session status, public-chain setting and poll interval. |
| GET /market/live | `symbol`. Returns spot, OHLC, volume, available depth, offset-aware quote time and source. Poll every 15 seconds. |
| GET /market/history | `symbol`, `interval`. Returns ordered OHLCV candles and their provider. Optional paired `start` and `end` dates (YYYY-MM-DD, inclusive IST dates) retrieve an explicit historical window. Up to seven calendar days per intraday request or 365 days for daily history. Use consecutive windows for longer studies. Uncovered dates return 404. |
| GET /market/chain | `symbol`. Returns sampled nearest-expiry CE and PE contracts with timestamps, strike, premium, lot size, IV, cumulative volume, OI, bid/ask and broker depth when supplied. |
| GET /surveillance | `symbol`, `interval`, optional positive `strike` and `kind=CE\|PE`. Returns quote, contract modelling quote, chart bars, options, sources and radar evidence. Unfiltered queries record a replay capture. |
| GET /surveillance/replays | `symbol`, `interval`. Lists up to 96 stored observations, newest capture first. |
| GET /surveillance/replays/{id} | The original full snapshot as captured. |
| POST /risk/evaluate | Validated Trade body. `?save=false` evaluates a preview without writing to history. Returns net limits, break-even, costs, curve, scenarios, risk rules, sensitivities and scoped radar. |
| GET /dashboard | All-time aggregate counts and classes, last 30 analyses, diagnostic flags and simulated P&L histogram. A workspace without positions gets a labelled example histogram. |
| GET /methodology | Ten rule IDs, labels and weights. |
| GET /behaviour | Eight prompts and the last response vector, or null. |
| POST /behaviour | `{"answers":[true,false,false,false,false,false,false,false]}`. Saves the current diagnostic and returns feedback for selected flags. |
| POST /learn/start | `{}` for independent practice or `{"participant":"<anonymous-id>"}` for a study assignment. Resumes the existing participant session on retry. |
| GET /learn/{id} | Current stage, visible questions or lesson, and available scores. |
| POST /learn/{id}/submit | `{"stage":"pre","answers":[0,1,2,0,1,2,0]}`. Use `post` for the second assessment. Choice indices are zero-based and aligned with the returned question order. |
| POST /learn/{id}/continue | Finishes the assigned lesson and releases post-test questions. |
| POST /research/enrol | Creates an anonymous local participant with an independent 50/50 random assignment. |
| POST /research/seed | Idempotently inserts 24 identified synthetic records. |
| GET /research | `demo=false\|true`. Returns participants, completed counts, group mean gains and complete-case ATE in percentage points. |
| GET /research/export.csv | Same cohort selector. Returns research IDs, group, demo indicator, pre, post and score change. |

Supported symbols are NIFTY, BANKNIFTY and SENSEX. Use Custom only for trade evaluation. Intervals are 1m, 5m, 15m, 1h and 1d. Times are ISO 8601 in Asia/Kolkata. CE and PE mean call and put. Prices and premium are rupees per unit. Volume and OI preserve provider units. A provider may report them in units or contracts. Interpret deltas within one contract and source.

## Example evaluation

```json
{
  "symbol": "NIFTY", "side": "Long", "kind": "CE",
  "spot": 24500, "strike": 24500, "premium": 115,
  "lot_size": 65, "lots": 1, "days": 7, "iv": 0.20,
  "rate": 0.065, "dividend": 0, "capital": 100000, "loss_limit": 5000,
  "behaviour": [0, 3], "origin": "Manual"
}
```

This example is an assumption set. Obtain the listed contract’s actual lot size when using a feed. `behaviour` holds zero-based indices of selected flags in GET /behaviour. `origin` describes model input provenance (Manual, Angel, Public, Demo). The browser supplies the saved diagnostic. If making your own requests, pass the applicable decisions explicitly.

The `charges` object accepts brokerage in rupees, slippage in points, and sell_stt, exercise_stt, exchange, sebi, gst and stamp as decimal fractions. See the methodology for defaults. Capital or loss_limit may be null. `max_loss=null` represents unbounded short-call loss, `max_gain=null` represents unbounded long-call upside, and `breakeven=null` represents an unreachable break-even. Greeks are per long option unit. A custom symbol has `radar=null`.

## Provider behaviour

- Angel authenticates on the server with the official Python SDK and a TOTP. FULL quotes supply the regular-session spot and available five-level book. The instrument master resolves live expiry, tokens, strike and lot size. Up to 48 contracts are requested per batch. Broker calls are paced at approximately one per second. Broker history uses getCandleData and the documented interval constants.
- Yahoo retrieves delayed spot from 1-minute history and historical bars via the index tickers ^NSEI, ^NSEBANK and ^BSESN. Provider retention limits apply. Use returned quote times to spot gaps and closed sessions.
- The NSE adapter requests the nearest expiry from option-chain-contract-info followed by option-chain-v3. The BSE adapter reads a recent public UDiFF derivatives ZIP. A holiday, access refusal or changed file can trigger fallback. The public adapters do not log in to or bypass exchange access controls.
- Broker quote/chain cache is 15 seconds. Yahoo spot is cached for 60 seconds, exchange chains for 180 seconds and unavailable resources for 120 seconds. Repeated polls of one observation do not add artificial volume samples.
- A rejected/stale live broker quote falls through to Yahoo, then the deterministic demo. The chain has independent provenance. If only the chain is synthetic, the Trade Lab uses the demo contract’s own spot and time. The radar suppresses incompatible chain evidence. BSE end-of-day data is explicitly delayed.
- Observed spot, source timestamps, OHLCV and sampled options are returned for audit. Raw broker responses, keys, PIN, TOTP seeds and authentication tokens are never returned. Market data is requested when a client polls. No background collector runs while the workspace is closed.
