# DriftGuard — a crypto risk coach for Delta Exchange algo traders

IIT Bombay hackathon (17–18 Dec), Delta Exchange problem statement.

**DriftGuard advises, you decide.** It watches a BTCUSD strategy on Delta Exchange and answers three questions:
1. **Is the strategy still healthy?** Compares it to its own normal and flags WATCH when it decays (and ignores normal losing streaks).
2. **Why am I losing?** Splits each loss into market move, slippage (bad fills), fees and funding.
3. **How big should my next trade be?** 100% → 70% → 40%, and back up when a full-size paper copy proves recovery.

Plus a **beginner coach**: plain-English explanations, a "What just happened?" summary with live crypto headlines,
a position-size / leverage helper, 22 crypto terms, and a paper strategy running on real Delta prices.

It is **read-only**: it never places orders and never moves money.

## Run it (Windows)
1. Install Python 3.10+ (tick "Add to PATH").
2. Double-click **SETUP.bat** once.
3. Double-click **START_DEMO.bat** → opens http://127.0.0.1:8501.
   No internet at the venue? Use **START_DEMO_OFFLINE.bat** (uses saved prices and headlines).

Tip: switch on **🎬 Demo mode** in the sidebar for the guided 8-step story.

## Optional: connect a Delta Demo account
Create a **read-only** API key at Delta Exchange Demo, then use "🔑 Connect Delta Demo API key" in the sidebar
(or run `dashboard\set_api_key.bat`). The key is stored only in `dashboard/.streamlit/secrets.toml`,
which is git-ignored. **Never commit keys.** Without a key the dashboard shows clearly labelled SIMULATED examples.

## What's in the repo
| Folder | What |
|---|---|
| `dashboard/` | Streamlit app (`app.py`), logic in `dashboard/dg/`, tests in `dashboard/tests/` (run `pytest` there) |
| `dashboard/effects_config.json` | Optional Unicorn Studio scene IDs for the visual effects |
| `pitch/DriftGuard_Briefing.html` | Full briefing: the competition, our idea, concepts to learn, judge Q&A |
| `demo_video/` | 1:42 walkthrough video + contact sheet |
| `demo_screens/` | Screenshots of every screen |
| `train_*.py`, `engine/`, `out_*` | Regime-model training and the strategy-health engine experiments |
| `live/` | Live data scripts |

Raw Delta monthly trade dumps (~1.8 GB) are stored with Git LFS (install Git LFS before cloning); aggregate them with
(`aggregate_delta_trades.py`).

## Honest labels
- **REAL:** BTCUSD prices, market mood, contract size (Delta API), live headlines (CoinDesk, Cointelegraph, Decrypt RSS).
- **PAPER:** the EMA strategy on real prices (pretend trades, nothing sent to Delta).
- **SIMULATED:** the example trade streams used to demonstrate drift and the size cuts, labelled on screen.
