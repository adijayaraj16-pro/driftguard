"""
Paper strategy on REAL Delta BTCUSD hourly prices. Pretend trades only: nothing is ever sent to Delta.

Strategy (simple, public, explainable): EMA(fast) vs EMA(slow) on hourly closes.
  fast above slow -> long, below -> short, always in the market; a trade closes when the signal flips.
  Signal on a closed candle; the trade fills at the NEXT candle's open (no look-ahead),
  minus an assumed slippage per side, minus taker fee per side.
P&L in USD for a fixed size (default 0.01 BTC = 10 contracts).
"""
import pandas as pd

TAKER_FEE = 0.0005      # 0.05% of notional per side (assumed taker fee)
SLIPPAGE = 0.0002       # 0.02% per side (assumed)


def ema_cross_trades(candles: pd.DataFrame, fast=12, slow=48, btc=0.01, fee=TAKER_FEE, slip=SLIPPAGE):
    d = candles[["time", "open", "close"]].sort_values("time").reset_index(drop=True).copy()
    d["ef"] = d["close"].ewm(span=fast, adjust=False).mean()
    d["es"] = d["close"].ewm(span=slow, adjust=False).mean()
    d["sig"] = (d["ef"] > d["es"]).map({True: 1, False: -1})
    trades, pos, entry, t_in = [], 0, None, None
    for i in range(slow, len(d) - 1):              # warm-up, and the last candle has no next open
        want = int(d.at[i, "sig"])
        if want == pos:
            continue
        px = float(d.at[i + 1, "open"])
        t = d.at[i + 1, "time"]
        if pos != 0:
            exit_px = px * (1 - slip * pos)            # selling a long fills a bit lower, buying back a short a bit higher
            gross = pos * (exit_px - entry) * btc
            fees = fee * btc * (entry + exit_px)
            trades.append({"open_utc": t_in, "close_utc": t, "side": "long" if pos > 0 else "short",
                           "entry": round(entry, 2), "exit": round(exit_px, 2), "btc": btc,
                           "gross_pnl": gross, "fees": fees, "net_pnl": gross - fees})
        pos = want
        entry = px * (1 + slip * pos)
        t_in = t
    open_pos = None
    if pos != 0:
        last = float(d["close"].iloc[-1])
        open_pos = {"side": "long" if pos > 0 else "short", "entry": round(entry, 2), "since_utc": t_in,
                    "unrealised": pos * (last - entry) * btc, "last": last}
    return pd.DataFrame(trades), open_pos
