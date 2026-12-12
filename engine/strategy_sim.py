"""
Event-driven daily simulators for two BTC strategies.

All PnL is expressed as a fraction of account equity at FULL allocation
("unit book"). A control system later scales each NEW trade by its allocation,
which works because sizing is linear.

1) Short straddle (short premium), 1-day expiry
   - Each day at the daily close (00:00 UTC) sell an ATM straddle (strike rounded to $500)
     expiring at the next daily close.
   - Implied vol = Deribit DVOL (30-day BTC IV index) on that day. Priced with Black-Scholes, r = 0.
   - Fill = model premium x (1 - slippage); slippage = 3% of premium, scaled up when IV > 60%.
   - Fee = taker 0.05% of underlying notional per leg, capped at 10% of that leg's premium
     (exchange-style option fee cap).
   - Size: notional = 0.5 x equity (contracts = 0.5 / S per unit of equity).
   - Settles at intrinsic value on the next close.

2) Trend-following futures (BTCUSD perpetual)
   - Signal at close t: long if MA(20) > MA(100), short otherwise.
   - Position held from close t to close t+1, notional = 1.0 x equity.
   - Fee: taker 0.05% on traded notional + 0.02% slippage per side. Funding ignored (stated limitation).

Output per strategy: daily PnL series (unit book) and a trade log with
entry/exit, PnL, greeks at entry (straddle), signal vs fill price.
"""
import math
import os

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

TAKER_FEE = 0.0005
FEE_CAP = 0.10
STRADDLE_NOTIONAL = 0.5
TREND_NOTIONAL = 1.0
TREND_SLIP = 0.0002


def load_market():
    px = pd.read_csv(os.path.join(DATA, "btc_daily.csv"), index_col=0, parse_dates=True)
    dv = pd.read_csv(os.path.join(DATA, "btc_dvol.csv"), index_col=0, parse_dates=True)["dvol"] / 100.0
    df = px.join(dv.rename("iv"), how="left")
    df.index = df.index.tz_convert("UTC") if df.index.tz is not None else df.index.tz_localize("UTC")
    return df


def bs(S, K, T, sigma, kind):
    d1 = (math.log(S / K) + 0.5 * sigma * sigma * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if kind == "C":
        price, delta = S * norm.cdf(d1) - K * norm.cdf(d2), norm.cdf(d1)
    else:
        price, delta = K * norm.cdf(-d2) - S * norm.cdf(-d1), norm.cdf(d1) - 1
    gamma = norm.pdf(d1) / (S * sigma * math.sqrt(T))
    vega = S * norm.pdf(d1) * math.sqrt(T) / 100          # per 1 vol point
    theta = -S * norm.pdf(d1) * sigma / (2 * math.sqrt(T)) / 365   # per day
    return price, delta, gamma, vega, theta


def simulate_straddle(df=None, start="2021-04-01"):
    df = load_market() if df is None else df
    d = df[df.index >= pd.Timestamp(start, tz="UTC")].dropna(subset=["close", "iv"])
    T = 1 / 365
    rows, pnl = [], {}
    idx = d.index
    for i in range(len(idx) - 1):
        t, t1 = idx[i], idx[i + 1]
        if (t1 - t).days != 1:
            continue
        S, iv, S1 = d["close"].iat[i], d["iv"].iat[i], d["close"].iat[i + 1]
        K = round(S / 500) * 500
        c, dc, gc, vc, tc = bs(S, K, T, iv, "C")
        p, dp, gp, vp, tp = bs(S, K, T, iv, "P")
        model = c + p
        slip = 0.03 * max(1.0, iv / 0.60)
        fill = model * (1 - slip)
        fee = min(TAKER_FEE * S, FEE_CAP * c) + min(TAKER_FEE * S, FEE_CAP * p)
        payoff = abs(S1 - K)
        n = STRADDLE_NOTIONAL / S                            # contracts per unit equity
        r = n * (fill - fee - payoff)
        pnl[t1] = r
        rows.append({"entry": t, "exit": t1, "strategy": "short_straddle", "S_entry": S, "S_exit": S1,
                     "strike": K, "iv": iv, "signal_price": model, "fill_price": fill,
                     "slippage_pct": slip, "fees": fee, "payoff": payoff, "pnl_frac": r,
                     "delta": -(dc + dp), "gamma": -(gc + gp), "vega": -(vc + vp), "theta": -(tc + tp)})
    return pd.Series(pnl, name="pnl").sort_index(), pd.DataFrame(rows)


def simulate_trend(df=None, start="2021-04-01", fast=20, slow=100):
    df = load_market() if df is None else df
    c = df["close"]
    sig = np.sign(c.rolling(fast).mean() - c.rolling(slow).mean())
    d = pd.DataFrame({"c": c, "sig": sig}).dropna()
    d = d[d.index >= pd.Timestamp(start, tz="UTC") - pd.Timedelta(days=1)]
    pnl, rows = {}, []
    pos, entry_t, entry_px, trade_pnl = 0.0, None, None, 0.0
    idx = d.index
    for i in range(len(idx) - 1):
        t, t1 = idx[i], idx[i + 1]
        target = d["sig"].iat[i] * TREND_NOTIONAL
        cost = abs(target - pos) * (TAKER_FEE + TREND_SLIP)
        if target != pos:
            if pos != 0:
                rows.append({"entry": entry_t, "exit": t, "strategy": "trend", "side": "long" if pos > 0 else "short",
                             "signal_price": entry_px, "fill_price": entry_px * (1 + np.sign(pos) * TREND_SLIP),
                             "exit_price": d["c"].iat[i], "pnl_frac": trade_pnl})
            entry_t, entry_px, trade_pnl = t, d["c"].iat[i], 0.0
        pos = target
        r = pos * (d["c"].iat[i + 1] / d["c"].iat[i] - 1) - cost
        trade_pnl += r
        pnl[t1] = r
    return pd.Series(pnl, name="pnl").sort_index(), pd.DataFrame(rows)


if __name__ == "__main__":
    out = os.path.join(ROOT, "out_engine")
    os.makedirs(out, exist_ok=True)
    for name, fn in (("short_straddle", simulate_straddle), ("trend", simulate_trend)):
        s, log = fn()
        log.to_csv(os.path.join(out, f"trades_{name}.csv"), index=False)
        yr = s.groupby(s.index.year).agg(["sum", "mean", "std", "count"])
        print(f"\n{name}: {len(s)} days, {len(log)} trades")
        print(yr.round(4).to_string())
