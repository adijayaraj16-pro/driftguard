"""
Digital Twin + Recovery Engine + self-scoring.

DigitalTwin   full-size shadow book: keeps trading the strategy at 100% whatever the live allocation is,
              so DriftGuard always knows what it is missing (or avoiding).
RecoveryEngine  steps allocation back up one level at a time (0 -> 40 -> 70 -> 100) only after
              `confirm` consecutive days on which the twin looks healthy AND the edge probability is
              above a higher re-entry bar (asymmetric: quick to cut, slow to restore).
score_cuts    grades each past cut against the twin: saved loss vs missed gain over the next H days.
"""
import numpy as np
import pandas as pd

LEVELS = [0.0, 0.4, 0.7, 1.0]


class DigitalTwin:
    def __init__(self):
        self.eq, self.peak = 1.0, 1.0

    def update(self, x):
        self.eq *= 1 + x
        self.peak = max(self.peak, self.eq)
        return self.drawdown

    @property
    def drawdown(self):
        return 1 - self.eq / self.peak


class RecoveryEngine:
    def __init__(self, confirm=10, reentry_edge=0.80, cooldown=5):
        self.confirm, self.reentry_edge, self.cooldown = confirm, reentry_edge, cooldown
        self.streak, self.since_change = 0, 10 ** 6

    def step(self, current, target, edge_p):
        """current: live allocation; target: allocation the health state alone would allow."""
        self.since_change += 1
        if target <= current:
            self.streak = 0
            return current, None
        ok = edge_p >= self.reentry_edge
        self.streak = self.streak + 1 if ok else 0
        if self.streak >= self.confirm and self.since_change >= self.cooldown:
            nxt = LEVELS[min(LEVELS.index(current) + 1, len(LEVELS) - 1)]
            nxt = min(nxt, target)
            self.streak, self.since_change = 0, 0
            return nxt, f"recovery: {self.confirm} healthy twin days, edge p={edge_p:.2f} >= {self.reentry_edge}"
        return current, f"recovery pending ({self.streak}/{self.confirm} confirmations)"

    def note_cut(self):
        self.streak, self.since_change = 0, 0


def score_cuts(alloc: pd.Series, twin_pnl: pd.Series, horizon=30):
    """For every day the allocation is reduced, compare the next `horizon` days:
    saved = -(1 - alloc) * twin pnl. Positive = the cut avoided a loss; negative = it missed a gain."""
    a = alloc.reindex(twin_pnl.index).ffill().fillna(1.0)
    cuts = a.index[(a.diff() < 0)]
    rows = []
    for t in cuts:
        w = twin_pnl.loc[t:].iloc[1:horizon + 1]
        aw = a.loc[w.index].shift(1).fillna(a.loc[t])        # allocation applied the day before
        saved = float(-((1 - aw) * w).sum())
        rows.append({"date": t, "new_alloc": float(a.loc[t]), "twin_pnl_next": float(w.sum()),
                     "saved_vs_twin": saved, "good_cut": saved > 0})
    df = pd.DataFrame(rows)
    hit = float(df["good_cut"].mean()) if len(df) else float("nan")
    return df, hit
