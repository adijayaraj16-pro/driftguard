# DriftGuard — 3-minute pitch script + judge Q&A

Speakers: **S1 Problem**, **S2 Idea**, **S3 Live demo**, **S4 How it works + close**. About 45 seconds each.
Speak slowly. Don't read: know the key sentence of your part by heart (in **bold**).

---

## S1 — The problem (0:00–0:45) · slide 2
"Every algo trader on Delta Exchange has the same story. You backtest a strategy, it looks great, you go live.
For a few weeks it works. Then, slowly, it stops working: the market changes, fills get worse, fees add up.
**The problem is nobody tells you when your strategy has quietly stopped working.**
A single losing trade looks like bad luck. Ten in a row still looks like bad luck. By the time you notice,
you've given back weeks of profit. Stop-losses don't help: they protect one trade, not the strategy."

## S2 — Our idea (0:45–1:30) · slides 3–4
"So we built **DriftGuard: a crypto risk coach for Delta algo traders. It advises, you decide.**
It answers three questions after every closed trade:
One: **Is the strategy still healthy?** It compares the strategy to its own normal, not to a fixed rule,
and it waits for confirmation, so a normal losing streak doesn't trigger a false alarm.
Two: **Why am I losing?** It splits each loss into the market move, slippage, fees and funding, using real Delta orders.
Three: **How big should my next trade be?** Instead of on/off it steps the size 100, 70, 40 percent, and a full-size
paper copy keeps running, so we know when it's safe to go back to 100.
And because many traders are beginners, it explains everything in plain English as you go.
It is read-only: **it never places a trade and never moves a rupee.**"

## S3 — Live demo (1:30–2:15) · switch to the dashboard
Turn on **🎬 Demo mode** before you start. Click through:
1. **Start here → "What just happened?"**: "Live Delta price, market mood is CALM, today's real headlines, and the coach's suggestion in plain English."
2. **🩺 Strategy health → ▶ Play replay**: "Watch the win rate fall from 70 to 30 percent. At trade 35 it goes to WATCH, the spiral turns amber; at 38 we cut to 70 percent; at 42, red, 40 percent. Then it recovers back to 100."
3. **🔍 Loss Explainer**: "This loss: here's how much was the market, how much was slippage, how much was fees."
4. **🎓 Learn & practise → size helper**: "A beginner sets how much they're willing to lose; DriftGuard gives the size and warns about leverage."
(If Wi-Fi fails: START_DEMO_OFFLINE.bat, or play demo_video/driftguard_full_walkthrough.mp4.)

## S4 — Why it matters + close (2:15–3:00) · slides 6–8
"What makes this new: tools like TrendSpider or LuxAlgo help you **build** strategies. Nobody watches a strategy
**after** it's live and tells you how much to trust it. Big funds do this internally; we bring it to every Delta trader,
tied to their real fills, explained simply.
Everything is honest: prices, market mood and news are real Delta and public data; the example trade streams are
simulated and labelled on screen.
Next steps: Telegram alerts, multiple strategies, and running it on Delta's live accounts.
**DriftGuard: other tools help you build a strategy. We tell you when it's stopped working, why, and how much to trade until it recovers.** Thank you."

---

## Judge Q&A — practise these out loud

**1. Isn't this just a trading bot?**
No. It never places orders. The Delta key it uses is read-only, so it physically can't trade. It recommends a size; the trader decides.

**2. How is this different from a stop-loss?**
A stop-loss protects one trade based on price. DriftGuard watches the strategy's results over many trades and changes the size of future trades. They work together.

**3. How do you know it's real drift and not bad luck?**
We compare the recent win rate (last 10 trades) with the strategy's own baseline (previous 20). It must drop by a set amount and stay down for several trades (confirmation) before we cut size. We show a short losing streak replay where it correctly does *not* cut.

**4. Why cut to 70/40% instead of stopping completely?**
Stopping means you miss the recovery. Smaller size limits damage while we keep collecting evidence. The full-size paper copy tells us when to go back up.

**5. What data is real?**
Live BTCUSD prices and contract size from Delta's API, market mood computed from those prices, and live headlines from CoinDesk, Cointelegraph and Decrypt. The strategy health replays use simulated trades (labelled), because a fresh demo account doesn't have 30+ trades. There's also a paper strategy running on 80 days of real Delta prices.

**6. What is slippage?**
The difference between the price you meant to trade at and the price you actually got. Small per trade, big over hundreds of trades.

**7. What's market regime / mood?**
We compare BTC's last-24h volatility with its 30-day normal: 1.5× or more is STRESS, 1.15× is ELEVATED, else CALM. Strategies often behave differently in each.

**8. What's a perpetual future? Funding rate?**
A crypto contract that tracks the price and never expires. Funding is a small periodic payment between longs and shorts that keeps the contract price near the real price.

**9. Can news predict prices?**
We don't claim that. Headlines are shown as context, "possible context, not proof of cause". Prediction is crowded and unreliable; explanation is what traders lack.

**10. Why would Delta Exchange want this?**
Traders who blow up leave the platform. A coach that keeps them trading sensibly helps retention and trust, and it uses Delta's own APIs.

**11. Who is the user?**
Retail and semi-pro algo traders on Delta, including beginners learning to trade crypto derivatives.

**12. What would you build next?**
Telegram/phone alerts (already prototyped), several strategies on one screen, a weekly report, and testing on more real accounts.

**13. What's the tech stack?**
Python, Streamlit dashboard, Delta Exchange REST API (read-only, HMAC-signed), pandas, Plotly, WebGL effects; 70+ automated tests.

**14. What if the API goes down?**
It detects the outage, shows the last saved data clearly labelled, and there's a fully offline demo mode.

**Golden rule for answers:** if you don't know, say "Good question. We haven't tested that yet; here's how we'd approach it." Never invent numbers.
