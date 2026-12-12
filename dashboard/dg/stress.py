"""Crash stress test: RISK stress test on the worst windows in the available real data. Not a backtest, not a prediction."""
import math

import numpy as np
import pandas as pd

from . import config as C
from .paper import max_drawdown, simulate


def find_windows(history: pd.DataFrame, n=C.STRESS_WINDOWS, days=C.STRESS_WINDOW_DAYS, warmup_h=C.STRESS_WARMUP_H):
    """Non-overlapping windows with the largest peak-to-trough drop or rally (abs), scanned daily."""
    h = history.sort_values("time").reset_index(drop=True)
    w = days * 24
    if len(h) < w + warmup_h:
        return []
    close = h["close"].to_numpy(float)
    hi, lo = h["high"].to_numpy(float), h["low"].to_numpy(float)
    cands = []
    for s in range(warmup_h, len(h) - w, 24):
        seg_hi, seg_lo = hi[s:s + w], lo[s:s + w]
        start_px = close[s - 1]
        run_max = np.maximum.accumulate(np.r_[start_px, seg_hi])
        drop = float(((run_max[1:] - seg_lo) / run_max[1:]).max())
        run_min = np.minimum.accumulate(np.r_[start_px, seg_lo])
        rally = float(((seg_hi - run_min[1:]) / run_min[1:]).max())
        move = close[s + w - 1] / start_px - 1
        cands.append((max(drop, rally), s, drop, rally, move))
    cands.sort(reverse=True)
    chosen = []
    for score, s, drop, rally, move in cands:
        if all(abs(s - c["i"]) >= w for c in chosen):
            t0, t1 = h["time"].iloc[s], h["time"].iloc[s + w - 1]
            kind = "drop" if drop >= rally else "rally"
            name = (f"{t0:%d %b %Y} - {t1:%d %b}: BTC fell up to {drop:.0%}, rose up to {rally:.0%} "
                    f"(net {move:+.0%})")
            chosen.append({"i": s, "start": t0, "end": t1, "name": name, "kind": kind, "drop": drop, "rally": rally,
                           "net_move": move})
        if len(chosen) >= n:
            break
    return sorted(chosen, key=lambda c: c["start"])


def _bs(spot, k, t_years, vol, kind):
    if t_years <= 0 or vol <= 0:
        return max(0.0, spot - k) if kind == "call" else max(0.0, k - spot)
    d1 = (math.log(spot / k) + 0.5 * vol * vol * t_years) / (vol * math.sqrt(t_years))
    d2 = d1 - vol * math.sqrt(t_years)
    N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))  # noqa: E731
    return spot * N(d1) - k * N(d2) if kind == "call" else k * N(-d2) - spot * N(-d1)


def options_window(spec, seg: pd.DataFrame, pre: pd.DataFrame, cv=0.001):
    """SIMULATED/ESTIMATE option P&L path: sell at window start, mark with Black-Scholes at realised vol."""
    o = spec.options
    if o.structure == "none" or seg.empty:
        return None
    vol = float(np.log(pre["close"]).diff().std() * np.sqrt(24 * 365)) if len(pre) > 48 else 0.6
    s0 = float(seg["close"].iloc[0])
    legs = []
    if o.structure == "short_strangle":
        legs = [("call", -1, s0 * (1 + o.strike_offset)), ("put", -1, s0 * (1 - o.strike_offset))]
    elif o.structure == "iron_condor":
        hw = o.hedge_offset or 0.05
        legs = [("call", -1, s0 * (1 + o.strike_offset)), ("put", -1, s0 * (1 - o.strike_offset)),
                ("call", 1, s0 * (1 + o.strike_offset + hw)), ("put", 1, s0 * (1 - o.strike_offset - hw))]
    else:
        legs = [(o.kind, -1 if o.side == "sell" else 1, s0 * (1 + (o.strike_offset if o.kind == "call" else -o.strike_offset)))]
    if o.structure == "short_strangle" and o.hedge_offset > 0:
        legs += [("call", 1, s0 * (1 + o.strike_offset + o.hedge_offset)), ("put", 1, s0 * (1 - o.strike_offset - o.hedge_offset))]
    q = o.contracts * cv
    T = o.expiry_days / 365.0
    t0 = seg["time"].iloc[0]
    def value(spot, t):
        tl = max(0.0, T - (t - t0).total_seconds() / (365 * 86400))
        return sum(sgn * _bs(spot, k, tl, vol, kind) for kind, sgn, k in legs)
    v0 = value(s0, t0)
    pnl = np.array([q * (value(float(px), t) - v0) for px, t in zip(seg["close"], seg["time"])])
    if o.max_loss_cap > 0:
        pnl = np.maximum(pnl, -o.max_loss_cap * spec.account)
    return {"pnl": float(pnl[-1]), "worst": float(pnl.min()), "premium": float(-v0 * q), "vol_used": vol}


def replay(history: pd.DataFrame, spec, product, funding_df=None, windows=None, progress=None):
    h = history.sort_values("time").reset_index(drop=True)
    windows = windows if windows is not None else find_windows(h)
    rows = []
    for k, wdw in enumerate(windows):
        lo = max(0, wdw["i"] - C.STRESS_WARMUP_H)
        hi = min(len(h), wdw["i"] + C.STRESS_WINDOW_DAYS * 24)
        seg = h.iloc[lo:hi]
        r = simulate(seg, spec, product, funding_df, start=wdw["start"], end=wdw["end"])
        t = r.trades
        eq = r.equity["equity"] if len(r.equity) else pd.Series([spec.account])
        row = {"event": wdw["name"], "start": wdw["start"], "end": wdw["end"], "pnl": float(t["net"].sum()) if len(t) else 0.0,
               "max_drawdown": max_drawdown(pd.concat([pd.Series([spec.account]), eq])), "trades": len(t),
               "fees": float(t["fees"].sum()) if len(t) else 0.0, "funding": float(t["funding"].sum()) if len(t) else 0.0,
               "liquidated": bool(r.liquidated), "worst_trade": float(t["net"].min()) if len(t) else 0.0,
               "equity": r.equity, "funding_estimate": r.funding_estimate}
        opt = options_window(spec, h.iloc[wdw["i"]:hi], h.iloc[lo:wdw["i"]], product["contract_value"])
        if opt:
            row["options_pnl"], row["options_worst"] = opt["pnl"], opt["worst"]
            row["pnl"] += opt["pnl"]
            row["max_drawdown"] = max(row["max_drawdown"], -opt["worst"] / spec.account)
        rows.append(row)
        if progress:
            progress((k + 1) / max(1, len(windows)))
    return rows


def strength_score(rows, account):
    """100 - (40*dd_term + 30*loss_event_share + 30*fee_loss_term), terms in [0,1], clamped to [0,100].
    dd_term = min(worst drawdown / 30%, 1) (1 if any liquidation); loss_event_share = losing events / events;
    fee_loss_term = min(fees+funding paid / (|total P&L| + fees+funding paid), 1). Heuristic thresholds."""
    if not rows:
        return {"score": None, "dd_term": None, "loss_event_share": None, "fee_loss_term": None, "events": 0}
    worst_dd = max(r["max_drawdown"] for r in rows)
    dd_term = 1.0 if any(r["liquidated"] for r in rows) else min(worst_dd / C.SCORE_DD_CAP, 1.0)
    loss_share = sum(1 for r in rows if r["pnl"] < 0) / len(rows)
    cost = sum(r["fees"] + max(r["funding"], 0.0) for r in rows)
    total = abs(sum(r["pnl"] for r in rows))
    fee_term = min(cost / (total + cost), C.SCORE_COST_CAP) if (total + cost) > 0 else 0.0
    score = max(0.0, min(100.0, 100 - (40 * dd_term + 30 * loss_share + 30 * fee_term)))
    return {"score": round(score, 1), "dd_term": dd_term, "loss_event_share": loss_share, "fee_loss_term": fee_term,
            "worst_drawdown": worst_dd, "events": len(rows), "costs": cost, "abs_total_pnl": total}


def one_liner(r):
    if r["liquidated"]:
        return f"{r['event']}: LIQUIDATED. The position was force-closed."
    verdict = "made" if r["pnl"] >= 0 else "lost"
    return (f"{r["event"]}: strategy {verdict} {abs(r['pnl']):,.0f} USD over {r['trades']} trades, "
            f"worst drawdown {r['max_drawdown']:.1%}, fees {r['fees']:,.0f} USD.")
