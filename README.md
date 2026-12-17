# DriftGuard: a risk guard for Delta Exchange algo traders

**Live app:** https://gauge-shall-alloy-push.trycloudflare.com (Cloudflare tunnel to the team laptop; see "Run it")
**Code:** https://github.com/adijayaraj16-pro/driftguard · Delta Exchange × Techfest IIT Bombay, Round 2 prototype

## 1 · The problem
Retail algo traders build a strategy, see a good backtest and run it with leverage. Then the market changes. The bot
keeps trading as if nothing happened, one bad week wipes the account, and the trader leaves the exchange. Nobody told
them the strategy had stopped behaving like its backtest, and nothing cut the size before the damage.

## 2 · The journey (tab **🟢 Live journey**, on Delta's real APIs)
| Step | What the trader does | What DriftGuard detects / decides | Delta API |
|---|---|---|---|
| 1 Build | Sets the dials: signal, leverage, stop, size, timeframe, caps, options legs | Validates the dials | `GET /v2/products/BTCUSD` |
| 2 Feedback | Reads the warnings | Liquidation before stop, risk per trade, fee drag; options priced on the live chain | `GET /v2/tickers` (options, mark IV) |
| 3 Passport | Saves a baseline | What "normal" is: regime, win rate, trade rate, cost share | `GET /v2/history/candles` |
| 4 Crash test | Runs the stress test | Replays the worst real weeks (2024 – 2026), Strength Score | Trade Data + candles + funding |
| 5 Paper run | Starts it | Pretend trades on live prices: next-open fills, fees, funding | candles (polled) |
| 6 Drift watch | Watches | HEALTHY / WATCH / ALERT; names the dial being hurt | — |
| 7 Explain why | Reads the reason | Loss = market + slippage + fees + funding, exact to the cent | — |
| 8 Action | Decides, clicks **Send** | **Resize / hedge / block** + pre-trade gate ALLOW / RESIZE / BLOCK | `GET /v2/positions/margined`, `POST /v2/orders` |

**Step 8, the action.** The position guard takes a position (typed in, from the paper run, or read from the trader's
Delta Demo account), estimates the 99% loss over the next N hours from live volatility, and compares it with the
trader's risk limit, liquidation distance and the drift state. It then prepares, with the reason for each:
- a **resize** order (reduce-only, exact contracts that bring the loss back under the limit);
- a **hedge** alternative: a real put or call from Delta's live option chain, with its mark price and IV;
- a **block** for a new order that would break the limit, or any new risk while drift is ALERT.

Each ticket is the exact `POST /v2/orders` body. It is sent **only when the trader clicks Send**, **only to the Delta
Demo testnet** (the host is fixed in code), capped at 5,000 contracts. Nothing is ever sent automatically or to the
live exchange; one file, `dg/order_send.py`, holds the only send path and a test fails if any other file gains one.
The decision box is the trader's brief: what happened, what DriftGuard decided, and why.
Judges can change size, leverage, risk limit, horizon, confidence or drift state: risk and decision change live.

## 3 · The AI (real logic, nothing scripted)
- **Simulator**: one engine for passport, stress and paper run; no look-ahead (tested); intrabar stop and liquidation.
- **Drift detector**: exact losing-streak probability, CUSUM on standardised P&L, hysteresis (2 to enter, 3 to leave).
- **Risk model**: realised volatility × z-score × √horizon; liquidation distance = 1/leverage − maintenance margin.
- **Explanations**: built from the computed numbers. An optional LLM only rephrases them; any number it invents is
  rejected and the template is used. Works with no LLM key.

## 4 · Value for Delta (tab **💰 Value for Delta**, every number computed in the app)
The same trader is replayed through Delta's real crash weeks **without** and **with** the guard, then scaled to a
user base. Example: "Aggressive high-leverage" preset, 1,000 traders, 300,000 USD monthly volume each, 70% of traders
quit after a blow-up (all inputs editable):

| | Without DriftGuard | With DriftGuard |
|---|---|---|
| Crash weeks that end the account (liquidation or ≥ 50% drawdown) | 25% | 0% |
| **Accounts saved per year** | | **≈ 369** |
| Traders who quit per year | 247 | 0 |
| Trading volume per year | 3.16 B USD | 3.50 B USD (**+347 M kept**) |
| Delta fee revenue (REAL 0.05% taker) | 1.58 M USD | 1.75 M USD (**+173,000 USD, +11%**) |

This is after counting the smaller size the guard imposes in crash weeks. For strategies that never blow up, the guard
costs 0.5–2% of volume, so the value is concentrated in exactly the traders Delta loses today. Plus: every resize or
hedge is an order on Delta, hedges add options volume, and the Learn tab and Beginner mode help new traders start.

## 5 · Architecture, could Delta ship it, limits
`dashboard/app.py` (Streamlit UI) → `dg/` engine: `data` (Delta REST + Trade Data dumps), `paper` (simulator),
`stress`, `drift`, `attribution`, `orders` (risk, guard, gate: pure maths, no network), `order_send` (the one
Demo-testnet send path), `value` (economics). Public endpoints, one signed GET, one signed POST. No database, no new
infrastructure. 107 automated tests; tab **🧪 Judge tests** runs them live.
**Limits:** options inside past crash weeks are priced with Black-Scholes (Delta does not publish expired option
prices); the risk model assumes normal moves on realised volatility; funding is read as % per 8 h; retention inputs
(quit share, volume) are assumptions the judge can change. The offline **🛟 Backup** demo (sidebar) is only for a
venue without internet and is labelled SIMULATED.

## 6 · Run it
```
git lfs install && git clone https://github.com/adijayaraj16-pro/driftguard && cd driftguard
SETUP.bat   (Windows, once)    START_DEMO.bat → http://127.0.0.1:8501    START_PUBLIC.bat → public https link
```
Mac/Linux: `python3 -m venv .venv && .venv/bin/pip install -r dashboard/requirements.txt && cd dashboard && ../.venv/bin/streamlit run app.py`
Delta **Demo** key (testnet): paste it in the sidebar, or `dashboard/.streamlit/secrets.toml` → `DELTA_API_KEY`,
`DELTA_API_SECRET` (git-ignored). Permanent hosting: Streamlit Community Cloud, see `DEPLOY.md`.
Older full documentation: `docs/README_v1.md`.
