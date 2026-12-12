# Repo audit (before v2, 12 Dec 2026)

**Baseline:** 73 tests passed; app ran with 0 exceptions (AppTest). No Git LFS pointer files (all 33 Trade Data zips present).

**Existed and reused**
- `dashboard/app.py` (Streamlit, 9 tabs), `dg/delta_client.py` (HMAC-signed read-only client, outage memo, offline flag)
- `dg/market.py` candles fallback chain, `dg/regime.py` CALM/ELEVATED/STRESS, `dg/drift.py` win-rate drift, `dg/allocation.py` 100/70/40 ladder,
  `dg/explain.py` per-trade loss split from real fills, `dg/paper.py` EMA paper strategy, `dg/coach.py`, `dg/news.py`, `dg/alerts.py` (Telegram),
  `dg/effects.py` + `fx_component` (WebGL effects), Demo mode (`demo.py`, `demo_view.py`), offline pack.
- `aggregate_delta_trades.py` (Trade Data -> daily features), `engine/` (earlier strategy-health research).

**Missing vs the v2 brief (now added)**
- StrategySpec with every dial + validation + presets (`dg/spec.py`)
- Dial feedback + 5 pre-flight rules (`dg/feedback.py`)
- Strategy Passport with regime stats (`dg/passport.py`, saved to `passports/`)
- Crash stress test on auto-detected worst windows + Strength Score (`dg/stress.py`)
- One simulator with closed-candle signals, next-open fills, stop/TP/liquidation, funding, daily caps (`dg/paper.py: simulate`)
- Drift watch with streak probability, CUSUM, persistence, hysteresis and dial mapping (`dg/drift.py: DriftWatch`)
- Exact loss attribution (`dg/attribution.py`), advice + shadow copy + choice log (`dg/advice.py`)
- Provider-agnostic LLM with guardrails (`dg/llm.py`), source badges (`dg/labels.py`), config (`dg/config.py`)
- Paged candles, product specs, funding history, Trade Data hourly candles, coverage, LFS detection (`dg/data.py`,
  `scripts/build_hourly_candles.py`, `scripts/check_data_coverage.py`)
- 8-step stepper UI (`dashboard/flow_ui.py`) + offline flow demo; persistent banner on every screen

**After v2:** 96 tests pass (23 new in `test_v2.py`, 1 end-to-end offline flow test).
