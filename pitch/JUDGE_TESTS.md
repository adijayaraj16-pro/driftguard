# Tests to show the judges

Dashboard: run `START_DEMO.bat`, open the **🧪 Judge tests** tab. Each scenario has a *Load this setup* button; then open the **🧭 8-step flow** tab.

## A. Live scenarios

### 1. The danger warning before any trade
- **Proves:** DriftGuard catches a dangerous setup before money is at risk.
- **How:** 8-step flow → step 2 (already opened by the button).
- **Judges should see:** Pre-flight: 'Liquidation comes before your stop' and 'each trade risks ~X% of the account'. Every number has a formula.

### 2. Strategy Passport (what 'normal' looks like)
- **Proves:** We measure normal behaviour first, so drift is judged against it.
- **How:** Step 3 → Create Passport.
- **Judges should see:** Built-for market type, trades/day, win rate, avg win/loss, fee share. Badges: PAPER trades on REAL prices.

### 3. Crash stress test on real Delta history
- **Proves:** How the dials behave in the worst real weeks (Aug 2024, Feb 2026, Aug 2026, Dec 2026).
- **How:** Create Passport in step 3 first, then step 4 → Run crash stress test.
- **Judges should see:** 4 windows found automatically, P&L bars, drawdown curves, Strength Score with its formula. 'Stress test, not a prediction.'

### 4. Same strategy, faster timeframe = much riskier
- **Proves:** Replays on the strategy's own 15-minute candles from Delta Trade Data.
- **How:** Step 3 → Create Passport, then step 4 → Run crash stress test.
- **Judges should see:** Strength Score about 27 (vs 59 on 1h candles): drawdowns 64-88%, ~13,000 USD in fees. 'Candles' column says 15m.

### 5. Options on Delta's live option chain
- **Proves:** Real contracts, real mark prices and implied vol from Delta; what a ±20% move does.
- **How:** Step 2, scroll to 'Your options legs on Delta's live option chain'.
- **Judges should see:** Real symbols (e.g. C-BTC-51000-...), premium collected ~50 USD vs ~-285 USD on a 20% move: '5.7x the premium'.

### 6. Live paper run (pretend trades, zero risk)
- **Proves:** Paper trading on Delta prices, no look-ahead, nothing sent to Delta.
- **How:** Create Passport (step 3), then step 5 → pick the longest replay → ⏭ Jump to end (or ▶ Start at 600x).
- **Judges should see:** Equity curve, trade list with fees and funding per trade, open position with estimated liquidation price.

### 7. Drift watch on our own paper trades
- **Proves:** Detects when the strategy stops behaving like its Passport, and ignores normal losing streaks.
- **How:** After scenario 6 (20+ trades), open step 6.
- **Judges should see:** HEALTHY / WATCH / ALERT chip, which dial is hurt, state timeline, 'ignored as normal' note. Badge PAPER.

### 8. Explain why: the loss split adds up exactly
- **Proves:** Every loss = market + slippage + fees + funding, to the cent.
- **How:** After step 6, open step 7 → 'Show the numbers'.
- **Judges should see:** Stacked bars, totals, rounding residual ~0. Text is a template or 'AI-written, numbers computed by code'.

### 9. Advice only: you decide, nothing is executed
- **Proves:** DriftGuard never places orders.
- **How:** Step 8 → type a reason → press Pause.
- **Judges should see:** Size ladder 100/70/40, what-if table, choice log saying 'executed: nothing (advice only)'.

### 10. Works with no internet
- **Proves:** Full 8-step walkthrough from cached Delta data, same result every time.
- **How:** Sidebar → turn on '🧭 Flow demo (8 steps, offline)' → press 'Skip to next ▶' 7 times.
- **Judges should see:** All 8 steps play without network. Banner 'Advice only…' on every screen.

## B. Automated checks (press ▶ Run all automated tests now: 101 tests, about 20 s)

| Area | What it proves |
|---|---|
| Correct maths | Liquidation distance formula at 2x, 10x, 50x |
| Correct maths | Losing-streak probability matches exact maths |
| Correct maths | Loss split (market+slippage+fees+funding) equals the loss exactly |
| Correct maths | Simulator never peeks at future prices; same input = same output |
| Correct maths | Strength Score stays between 0 and 100 and punishes liquidation |
| Delta API | Request signature matches Delta's documented example |
| Drift detection | Needs 20 trades; no flip-flopping between states |
| Drift detection | Normal losing streak ignored; real shift flagged |
| Real data | Bad single prints cleaned; real moves kept |
| Real data | Crash windows found in real Delta history |
| Real data | Delta option chain parsed; nearest listed contract chosen |
| Real data | Long histories fetched in pages of 2000 candles |
| Real data | Missing Git LFS data detected with a clear message |
| Real data | Options premium and shock losses computed correctly |
| Real data | Out-of-order, duplicate and unfinished candles handled |
| Real data | Stress test uses the strategy's own timeframe |
| Reliability | Everything loads with no internet |
| Reliability | Full 8-step demo runs end to end offline |
| Reliability | Offline mode never touches the network |
| Reliability | Real paper trades flow into the drift watch |
| Risk checks | A wiped account stops trading |
| Risk checks | Each pre-flight warning fires exactly when it should |
| Risk checks | Impossible dial values are rejected |
| Safety | AI text with made-up numbers is rejected; falls back to the template |
| Safety | API secret never appears in logs, errors or printouts |
| Safety | Account ids, keys and emails are stripped before anything goes to the AI |
| Safety | The code base contains no order-placing or money-moving calls |

Command line: `cd dashboard` then `..\.venv\Scripts\python.exe -m pytest -q`
