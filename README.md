# DriftGuard

> **Round 2 (prototype):** read [ROUND2_README.md](ROUND2_README.md) (2-page submission README) and [DEPLOY.md](DEPLOY.md) (live link).

Delta Exchange × Techfest (IIT Bombay) Algo Trading Innovation Challenge.

**DriftGuard senses when a trading strategy stops matching the market, explains why in plain words, and tells the
trader when to cut risk. The trader always decides. It never places orders or moves money.**

## The 8-step flow (first tab: "🧭 8-step flow")
`Build → Dial feedback → Passport → Crash stress test → Live paper run → Drift watch → Explain why → Advice`

| # | Step | What it does |
|---|---|---|
| 1 | Build | Set every dial (EMA signal, direction, exit, stop, size, leverage, timeframe, daily caps, options legs) or load a preset |
| 2 | Dial feedback | Liquidation distance, stop vs daily range, fee drag, risk per trade + 5 pre-flight warnings (never blocking) |
| 3 | Passport | Baseline run on real Delta prices: regime it was built for, trade frequency, win rate, avg win/loss, cost share |
| 4 | Crash stress test | Replays the strategy through the worst 5-day windows found in Delta Trade Data (Apr 2024 – Dec 2026); Strength Score with visible formula |
| 5 | Live paper run | Pretend trades on Delta prices (live polling, or offline replay at 1x-600x); closed-candle signals, next-open fills |
| 6 | Drift watch | HEALTHY / WATCH / ALERT vs the Passport; ignores normal losing streaks (p >= 0.05); names the dial being hurt |
| 7 | Explain why | Each loss split into market / slippage / fees / funding, summing exactly; AI or template sentence |
| 8 | Advice | Size ladder 100% → 70% → 40%, shadow full-size copy for recovery, what-if table, choice log (nothing executed) |

The older tabs (Start here, Learn & practise, Market, Demo account, Fill Check, Strategy health, Regime Matcher,
Loss Explainer, Paper allocation) are still there.

## Honesty labels (every number carries one)
- **REAL**: fetched from Delta (API or Trade Data dumps)
- **PAPER**: pretend trades on real prices; nothing sent to Delta
- **SIMULATED**: generated for the demo (seeded, repeatable), e.g. the step-6 drift scenario and option prices
- **ESTIMATE**: formula-based approximation (liquidation distance, slippage, what-if scaling), formula shown

## Run it
**Windows:** install Python 3.10+ and Git LFS (https://git-lfs.com), then
```
git lfs install
git clone https://github.com/adijayaraj16-pro/driftguard
SETUP.bat                 (once)
START_DEMO.bat            (opens http://127.0.0.1:8501)
START_DEMO_OFFLINE.bat    (no internet: cached data only)
```
**Mac/Linux:** `python3 -m venv .venv && .venv/bin/pip install -r dashboard/requirements.txt && cd dashboard && ../.venv/bin/streamlit run app.py`

**Demo:** sidebar → **🧭 Flow demo (8 steps, offline)** → press **Skip to next ▶** through all 8 steps. No network needed.

## Data
- Prices, product specs (contract value, fees, margins) and funding: Delta India public API (`api.india.delta.exchange`),
  cached in `data/cache/` with a schema version; any failure falls back to the cache with an "offline data" chip.
- Trade Data: raw monthly BTCUSD trade dumps in `data/delta_trades/` (Git LFS, ~1.8 GB) are streamed into hourly candles by
  `scripts/build_hourly_candles.py` (resumable). The app only reads the small cache.
- Coverage: `.venv\Scripts\python.exe scripts\check_data_coverage.py` (writes `data/cache/coverage.json`).
- If the zips are tiny text files, Git LFS was not installed: run `git lfs pull`.

## Optional keys (never committed)
- **Delta read-only key** (testnet): sidebar "🔑 Connect Delta Demo API key" → `dashboard/.streamlit/secrets.toml` (git-ignored).
- **LLM** (optional; works fully without): `LLM_PROVIDER` (anthropic / openai / groq / ollama / none), `LLM_API_KEY`,
  `LLM_MODEL`. The LLM only rephrases a facts object computed by code; JSON schema, number check, action whitelist,
  timeout and template fallback are enforced (`dashboard/dg/llm.py`).

## Tests
`cd dashboard` then `..\.venv\Scripts\python.exe -m pytest -q` → 105 tests, including: attribution sums exactly, no
look-ahead, Strength Score bounds, drift ignores normal streaks, liquidation maths, each pre-flight rule, LLM guardrails,
candle paging, LFS pointer detection, **no order-placement code**, offline imports, full offline flow demo.

## What is real
- **Funding:** Delta's FUNDING:BTCUSD history back to Mar 2024 (REAL), charged every 8 h, in the paper run and every stress window.
- **Options today:** step 2 prices your legs on Delta's live option chain (`/v2/tickers`): real listed contracts,
  mark prices and mark IV (REAL); shock P&L re-priced at each leg's own IV (ESTIMATE).
- **Your own timeframe:** the stress test replays 5m/15m strategies on 5m/15m candles built from Trade Data
  (`scripts/build_hourly_candles.py --res 5m`), 4h on 4h candles; each row says which candles it used.
- **Drift on your own trades:** step 5 can replay up to ~87 days of cached prices instantly (Jump to end); with 20+ PAPER
  trades, step 6 watches those instead of the SIMULATED scenario.

## Known limitations
- Options in the stress test are SIMULATED: Delta does not publish prices of expired options here, so each window uses
  BTC's realised vol before the window × today's implied/realised ratio from Delta's chain (ESTIMATE).
- The funding value is interpreted as percent per 8 h (see DECISIONS.md, unverified).
- The flow demo uses a labelled SIMULATED drift scenario in step 6 so it is the same every time.
- Trade Data has ~958 missing hours (filled from the API where it overlaps); isolated bad prints are cleaned.

See `DECISIONS.md` (assumptions), `REPO_AUDIT.md`, `PROGRESS.md`, `pitch/` (deck, script, briefing).
