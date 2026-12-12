# Decisions and assumptions

## Naming (existing names win)
| Brief | Repo |
|---|---|
| `dg/paper.py` live/offline engine | `dg/paper.py: simulate()` (old `ema_cross_trades` kept for the Learn tab) |
| `dg/drift.py` | v2 `DriftWatch` appended; old `evaluate()` kept for existing tabs |
| stepper in `app.py` | `dashboard/flow_ui.py`, shown as the first tab "8-step flow"; `app.py` keeps the older tabs |
| Demo mode | new sidebar toggle "Flow demo (8 steps, offline)"; the older "Demo mode" story is kept |
| pydantic | dataclasses + explicit validation (one fewer dependency) |
| `st.fragment(run_every)` vs autorefresh | `st.fragment(run_every=1s)`, no new dependency |

## Delta API (verified on docs.delta.exchange, 12 Dec 2026)
- India production `https://api.india.delta.exchange`, testnet `https://cdn-ind.testnet.deltaex.org` (config: `dg/config.py`).
- `GET /v2/history/candles` (symbol, resolution, start, end in unix seconds; max 2000 candles/response; returned **descending**).
- Funding history: `symbol=FUNDING:BTCUSD` on the candles endpoint. **Assumption (unverified):** the value is the funding rate in
  **percent** per funding interval; interval = `product_specs.rate_exchange_interval` (28800 s = 8 h). Mean seen ≈ 0.005.
- `/v2/products/BTCUSD`: contract_value 0.001, taker 0.05%, maker 0.02%, initial_margin "0.5", maintenance_margin "0.25".
  **Assumption:** margins are in percent, so max leverage = 1/0.5% = 200x (matches default_leverage 200).
- Option chain: `/v2/tickers?contract_types=call_options,put_options&underlying_asset_symbols=BTC` (public, verified live:
  740 contracts, 8 expiries, `quotes.mark_iv` as a fraction, symbols `C-BTC-<strike>-<DDMMYY>`). **Assumption:** expiry
  time 12:00 UTC. Legs are matched to the listed contract nearest the wanted expiry, then strike.
- Stress-test options: no history for expired contracts, so vol = realised vol before the window × (today's ATM IV /
  14-day realised vol), clipped to 0.5-3.
- Funding history: FUNDING:BTCUSD candles go back to 18 Mar 2024 (23,928 hourly points, median 0.01 = 0.01% per 8 h).

## Modelling
- Signals on closed candles; fill at the next candle's open ± 0.02%/side slippage (ESTIMATE). Taker fee on both sides.
- Stops/TP/liquidation checked intrabar on high/low; if stop and liquidation are both touched, the level nearer entry wins
  (conservative). After a stop/TP the strategy waits for the signal to change before re-entering.
- Liquidation distance (ESTIMATE) = 1/leverage − maintenance margin (isolated, ignores fees/funding).
- Position size = current realised equity × margin % × leverage; trading stops when equity ≤ 0 or after a liquidation.
- Trade Data dumps contain isolated bad prints (e.g. one 76,839 close on 24 Apr 2025 when BTC was ~93k). Delta liquidates on
  mark price, so `data.clean_spikes` repairs isolated prints (> 5% from both neighbours); real moves are kept (tested).
- Stress windows: 5-day non-overlapping windows with the biggest intrawindow drop or rally, scanned daily, after 10 days of
  warm-up. No named events are hard-coded. Windows are found on 1h candles; each
  window is replayed on the strategy's own timeframe when those candles cover it (5m Trade Data candles; 15m and 4h resampled),
  else on 1h (the table says which).
- Strength Score weights (40/30/30) and caps (30% drawdown) are heuristic.
- Drift: min 20 trades; window 10; streak counts if P(≥L losses in a row) < 0.05 (exact DP); CUSUM k=0.5, h=4;
  WATCH after 2 evaluations with evidence; ALERT at evidence strength ≥ 3; HEALTHY after 3 clean evaluations.
- Return to 100%: shadow full-size copy's last 10 trades have mean P&L > 0 and win rate ≥ Passport − 10 pp.
- Demo step 6 uses a SIMULATED drift scenario (seeded) because a fresh paper run does not reach 20 trades in a demo.
