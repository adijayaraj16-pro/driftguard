# DriftGuard: summary, flow and next ideas (for the team)

## What it is (one line)
A **crypto risk coach for Delta Exchange algo traders**. It tells you when your strategy has stopped working,
why you're losing, and how much to trade until it recovers. **It advises; you decide. It never trades or moves money.**

## The problem
A strategy works for a while, then slowly stops working (market changes, worse fills, fees).
One loss looks like bad luck, so traders notice too late. Stop-losses protect one trade, not the strategy.

## What is built today (working, in the repo)
| Part | What it does | Data |
|---|---|---|
| Start here + "What just happened?" | Plain-English summary: market mood, today's headlines, strategy status, suggested size | Real prices + live news; strategy = simulated example |
| Market | Live BTCUSD chart, market mood (CALM / ELEVATED / STRESS) from volatility | Real (Delta API) |
| Demo account | Positions and fills from the user's Delta Demo account (read-only key) | Real when key works |
| Signals & Fill Check | Record a signal, place the trade manually, match fills → slippage cost | Real fills |
| Strategy health | Drift check (win rate vs its own normal, with confirmation) + replay with 100% → 70% → 40% sizing and recovery; spiral turns teal/amber/red | Simulated replays + paper strategy on real prices |
| Regime Matcher | Which market mood the strategy works / fails in | |
| Loss Explainer | Splits a loss into market move, slippage, fees, funding | |
| Paper allocation | Full-size paper copy vs DriftGuard-sized copy, audit log | |
| Learn & practise | Paper EMA strategy on 80 days of real Delta prices; position-size + leverage helper; crypto news; 22 terms | Real prices, live news |
| Phone alerts | Telegram message when health changes | |
| Demo mode / offline | 8-step guided story; works without internet | |

## Current user flow
1. **Connect** Delta Demo (read-only key) or use the labelled example.
2. **See the market**: price, market mood, headlines → "What just happened?"
3. **Trade** (manually, in Delta): record the signal first → DriftGuard matches the fill → slippage.
4. **After each closed trade**: health check (OK / WATCH), loss explanation, suggested next size.
5. **Bad stretch**: size steps 100% → 70% → 40%, phone alert; paper copy keeps running at full size.
6. **Recovery**: when the paper copy proves it works again → back to 100%.
7. **Learn** anytime: Beginner mode notes, terms, size helper, paper practice.

## Proposed next flow (from team discussion): "Test → Watch → Size"
Delta already has a Strategy Builder, AlgoHub (marketplace/copy trading) and demo trading.
**We don't rebuild them; we add the safety layer they don't have.**
1. **Choose a strategy**: built in Delta's builder or picked from AlgoHub (in our demo: a list of example strategies).
2. **Crash test (Stress Replay)**: replay it through real past crypto crashes (e.g. Aug 2024) → loss in each, survival score.
3. **Health score before copying**: backtest promise vs recent live results → OK / WATCH → suggested copy size.
4. **Practice**: paper trades on live prices with the coach.
5. **Go live + watch**: existing DriftGuard drift check, loss explainer, size steps, phone alerts.

## Suggestions to make it stronger
1. **Stress Replay + Strategy Health Score** (above): biggest originality win, ~1 day.
2. **One real trade** in Delta Demo before the event, so Fill Check shows real data.
3. **"Trust score" card per strategy**: one number combining crash survival, live-vs-backtest gap and costs. Easy for judges to grasp.
4. **Weekly one-page report**: what went well, what cost money, size advice.
5. **Optional auto-protect (future, opt-in)**: with the user's permission, reduce position size via Delta's API. Keep it as a roadmap item; we stay advice-only for the demo.

## Things to avoid
- Rebuilding Delta's builder or marketplace (replication).
- Price prediction or "buy now" tips (crowded, unreliable).
- Auto-trading without permission (risky, hard to trust).
- Claiming results we haven't measured.
