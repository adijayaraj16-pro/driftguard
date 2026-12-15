# DriftGuard: a risk guard for Delta Exchange algo traders

**Live app:** _paste the Streamlit Cloud link here (see DEPLOY.md)_ · **Code:** https://github.com/adijayaraj16-pro/driftguard

## The problem
Retail algo traders build a strategy, see a good backtest, and run it with leverage. Then the market changes. The
strategy keeps trading as if nothing happened, one bad week wipes the account, and the trader leaves the exchange.

## The user journey (works end to end on Delta's real APIs)
Tab **🧭 8-step flow**. Every input can be changed by the judge; every number is recomputed.

| Step | What the trader does | What DriftGuard detects / decides | Delta API used |
|---|---|---|---|
| 1 Build | Sets the dials: signal, leverage, stop, size, timeframe, daily caps, options legs | Validates the dials | `GET /v2/products/BTCUSD` (fees, margins, max leverage) |
| 2 Dial feedback | Reads the warnings | Liquidation-before-stop, risk per trade, fee drag; options priced on the live chain | `GET /v2/tickers` (option chain, mark IV) |
| 3 Passport | Creates a baseline | What "normal" looks like: regime, win rate, trade rate, cost share | `GET /v2/history/candles` (90 d, paged) |
| 4 Crash test | Runs the stress test | Replays the 4 worst real weeks (Apr 2024 – Dec 2026), Strength Score | Trade Data dumps + candles + `FUNDING:BTCUSD` |
| 5 Paper run | Starts / replays | Pretend trades on live prices: closed-candle signals, next-open fills, fees, funding | candles (polled) |
| 6 Drift watch | Watches | HEALTHY / WATCH / ALERT: streak probability, CUSUM, persistence; names the dial being hurt | — |
| 7 Explain why | Reads the reason | Loss = market + slippage + fees + funding, exact to the cent | — |
| 8 Action | Chooses | **Resize / hedge / block**: order tickets for `POST /v2/orders`; pre-trade gate ALLOW / RESIZE / BLOCK | `GET /v2/positions/margined` (signed, own key) |

**Step 8 is the "action" the guidelines ask for.** The position guard estimates the 99% loss over the next N hours
from live volatility, compares it with the trader's limit and the drift state, and prepares:
- a **resize** order (reduce-only, exact contracts),
- a **hedge** alternative (a real put/call from Delta's option chain, with its live mark price and IV),
- a **block** decision for a new order that would break the limit (or any new risk while drift is ALERT).

Tickets are the exact request body for Delta's place-order endpoint, ready to send. The trader sends them: DriftGuard
holds a read-only key, so a leaked key can never trade. Change the position, the risk limit, the horizon or the drift
state and the decision changes live.

## The AI / logic (real, not scripted)
- Simulator: one engine for passport, stress and paper run; no look-ahead (tested); intrabar stop and liquidation.
- Drift: exact losing-streak probability, CUSUM on standardised P&L, hysteresis (2 to enter, 3 clean to leave).
- Risk: realised-volatility move × z-score × √horizon; liquidation distance = 1/leverage − maintenance margin.
- Optional LLM only rephrases numbers computed by code; made-up numbers are rejected (template fallback). Works with no LLM key.

## Value for Delta (tab **💰 Value for Delta**)
The same trader is replayed through Delta's real crash weeks **without** and **with** the guard. Example with the
"Aggressive high-leverage" preset, 1,000 traders, 300,000 USD monthly volume each, 70% quit after a blow-up:
- Without DriftGuard 1 in 4 crash weeks ends the account (liquidation or drawdown ≥ 50%); with it, none.
- About **25% of these traders would quit each year without it, 0% with it**: 247 traders kept.
- Delta's fee revenue from this group (0.05% taker, REAL): 1.58 M → 1.75 M USD/yr, **+173,000 USD (+11%)**, after
  counting the smaller size the guard imposes in crash weeks. For strategies that never blow up, the guard costs
  0.5–2% of volume: the value is concentrated in exactly the traders Delta loses today.
Plus: every resize/hedge is an order on Delta, hedges add options volume, and the Learn tab brings in beginners.

## Could Delta ship it?
Python + Streamlit, public endpoints plus one signed GET. No database, no new infrastructure. 105 automated tests
(tab **🧪 Judge tests** runs them live). Works offline from cached Delta data if the venue Wi-Fi fails.

## Run it
```
git lfs install && git clone https://github.com/adijayaraj16-pro/driftguard && cd driftguard
SETUP.bat          (Windows, once)     START_DEMO.bat     → http://127.0.0.1:8501
```
Mac/Linux: `python3 -m venv .venv && .venv/bin/pip install -r dashboard/requirements.txt && cd dashboard && ../.venv/bin/streamlit run app.py`
Optional key (testnet, read-only): `dashboard/.streamlit/secrets.toml` → `DELTA_API_KEY`, `DELTA_API_SECRET`.

## Honest limits
Options inside past crash weeks are priced with Black-Scholes (Delta does not publish expired option prices).
Funding is read as percent per 8 h. Retention inputs (quit share, volume) are assumptions the judge can change.
