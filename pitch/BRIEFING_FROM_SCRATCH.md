# DriftGuard: everything you need to know, from scratch

## 1. The one-line pitch
**DriftGuard notices when a trading bot stops behaving like its backtest, and cuts or hedges the position before
one bad week wipes the trader out, so the trader keeps trading on Delta.**

## 2. The problem (say this first)
- Many retail traders on Delta run a strategy (a "bot"): rules like "buy when the fast average crosses the slow one".
- They test it on past data (a backtest), it looks great, and they run it with leverage (borrowed size, e.g. 10x or 25x).
- Markets change. The bot keeps trading as if nothing happened. This change is called **drift**.
- With leverage, one bad week can **liquidate** the account (the exchange closes the position because the margin
  is gone) or lose 50%+. Most of these traders then **quit**. Delta loses their trading and their fees.

## 3. What DriftGuard does: the 8 steps (tab "🟢 Live journey")
| Step | In plain words |
|---|---|
| 1 Build | The trader sets their strategy dials: direction, leverage, stop-loss, size, timeframe. |
| 2 Feedback | DriftGuard warns about bad settings, e.g. "you'd be liquidated before your stop-loss is hit". |
| 3 Passport | It saves what "normal" looks like for this strategy: win rate, trades per day, costs. |
| 4 Crash test | It replays the strategy through the worst real weeks on Delta (2024–2026) and gives a Strength Score. |
| 5 Paper run | It runs the strategy on live Delta prices with pretend money. |
| 6 Drift watch | It compares live results to the Passport: HEALTHY, WATCH or ALERT. |
| 7 Explain why | It splits every loss into market move + slippage + fees + funding, so the trader sees the real cause. |
| 8 Action | It decides: **resize** (cut the position), **hedge** (buy an option as insurance) or **block** (stop a new risky order), and shows why. The trader clicks **Send** to send that order to Delta's Demo (test) account. |

Key words:
- **Funding**: a small fee perpetual-futures traders pay each other every 8 hours.
- **Hedge with an option**: a put gains when the price falls, so it offsets losses on a long position.
- **Demo testnet**: Delta's practice exchange with test money. We never touch real money.

## 4. Why it is "real AI", not a script (judges score this: 15 points)
- Every number is computed live from Delta's data. Change any input and the decision changes.
- Drift detection uses statistics: the probability of a losing streak, CUSUM (spots a slow shift in results), and a
  rule that needs several bad signs before raising an alarm, so it doesn't panic.
- Risk = how far BTC could move in the next N hours (from its recent volatility) × position size, compared with the
  trader's limit and with how close liquidation is.
- Explanations are written from those numbers. An optional AI model can reword them, but if it invents a number,
  we reject it.

## 5. Why Delta should care (25 points: the biggest one with "working demo")
From the "💰 Value for Delta" tab, aggressive trader, 1,000 traders, 300k USD volume each per month:
- Without DriftGuard, 1 in 4 crash weeks ends the account. With it: none.
- About **369 accounts saved per year**, **247 traders kept** instead of quitting.
- **+347M USD trading volume** and **+173,000 USD fees per year for Delta (+11%)**.
- Honest point: for safe strategies the guard costs 0.5–2% of volume. The value comes from saving the risky traders
  Delta loses today.
- Plus: every resize/hedge is an order on Delta; hedges bring options volume; Beginner mode helps new traders.

## 6. Could Delta ship it? (10 points)
Python + Streamlit. Uses only Delta's normal APIs: products, candles, tickers (option chain), positions, orders.
No database, no new servers. 107 automated tests, runnable live in the "🧪 Judge tests" tab.

## 7. What we built and when
- Round 1: the idea and the 8-step flow, drift detection, crash test, loss explainer, Learn tab, Telegram alerts.
- Before Round 2: real funding history, live option chain, crash test on real candles, tutorial video.
- Round 2 (this week), from the guidelines:
  - Position guard: resize / hedge / block, with the exact order ready.
  - Send button: Demo testnet only, only on the trader's click.
  - Value for Delta tab.
  - Live journey as the main path; offline demo kept only as "🛟 Backup".
  - Public link; 2-page README.

## 8. What the judges need (submission)
1. **Live link** they can open straight away. Now: Cloudflare link from your laptop (laptop must stay on).
   Planned: a permanent Streamlit Cloud link.
2. **Code repo**: github.com/adijayaraj16-pro/driftguard (private now; make it public or invite them).
3. **2-page README**: README.md in the repo.

Scoring: Working demo 25 · Value for Delta 25 · AI 15 · Trader experience 15 · Could Delta ship it 10 · Pitch & Q&A 10.

## 9. The 7-minute demo (top 10 on 18 Dec)
1. (0:30) Problem: bots drift, leverage turns drift into wipe-outs, traders quit.
2. (1:00) Steps 1–2: pick the "Aggressive high-leverage" preset; show the liquidation warning.
3. (1:00) Steps 3–4: Passport, then the crash test on real crash weeks.
4. (1:00) Steps 6–7: drift ALERT, and the loss split into its causes.
5. (1:30) Step 8: raise the contracts; the decision flips to RESIZE. Show the hedge put. Try a new order and get
   BLOCK. Click Send and show it on Delta Demo.
6. (1:00) Value tab: 369 accounts saved, +11% fees. Change an input live.
7. (0:30) Close: "No new infrastructure, Delta's own APIs, ready to plug in."

## 10. Likely judge questions
- *Is it scripted?* No: change any input and everything recalculates. The tests prove there is no look-ahead.
- *Does it trade by itself?* Never. It prepares the order; the trader clicks Send; Send goes to the Demo testnet only.
- *Where do the value numbers come from?* Our own replay of real crash weeks; the user-base inputs are editable assumptions.
- *What if the AI model makes up a number?* The text is checked against the computed numbers and replaced if it does not match.
