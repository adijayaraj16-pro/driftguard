"""
Drift detector on closed-trade net PnL.

  recent window   = last `recent_n` closed trades
  baseline window = the `baseline_n` closed trades immediately BEFORE the recent window (no overlap)
  WATCH           if recent win rate <= baseline win rate x (1 - drop), drop = 20% relative
                  (60% baseline -> WATCH at 48% or below)
  INSUFFICIENT    if fewer than recent_n + baseline_n closed trades
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

EPS = 1e-9


def win_rate(x):
    x = np.asarray(x, float)
    return float((x > 0).mean()) if len(x) else float("nan")


def payoff_ratio(x):
    """average win / |average loss|; None when there are no wins or no losses."""
    x = np.asarray(x, float)
    w, l = x[x > 0], x[x < 0]
    if not len(w) or not len(l):
        return None
    return float(w.mean() / abs(l.mean()))


@dataclass
class DriftResult:
    status: str                 # OK | WATCH | INSUFFICIENT
    message: str
    n_trades: int
    baseline_win_rate: float = None
    recent_win_rate: float = None
    threshold: float = None
    baseline_payoff: float = None
    recent_payoff: float = None


def evaluate(net_pnl, recent_n=10, baseline_n=20, drop=0.20):
    x = list(net_pnl)
    need = recent_n + baseline_n
    if len(x) < need:
        return DriftResult("INSUFFICIENT", f"Insufficient history: {len(x)} closed trades, need {need} "
                           f"({baseline_n} baseline + {recent_n} recent)", len(x))
    recent, base = x[-recent_n:], x[-need:-recent_n]
    wb, wr = win_rate(base), win_rate(recent)
    thr = wb * (1 - drop)
    watch = wb > 0 and wr <= thr + EPS
    msg = (f"Recent win rate {wr:.0%} vs baseline {wb:.0%} (WATCH at {thr:.0%} or below)"
           + (" -> WATCH: performance has deteriorated" if watch else " -> OK"))
    return DriftResult("WATCH" if watch else "OK", msg, len(x), wb, wr, thr, payoff_ratio(base), payoff_ratio(recent))


def rolling_metrics(net_pnl, window=10):
    s = pd.Series(list(net_pnl), dtype=float)
    return pd.DataFrame({"trade": np.arange(1, len(s) + 1),
                         "rolling_win_rate": (s > 0).astype(float).rolling(window).mean(),
                         "rolling_payoff": s.rolling(window).apply(lambda w: payoff_ratio(w) or np.nan, raw=True),
                         "cum_net_pnl": s.cumsum()})
