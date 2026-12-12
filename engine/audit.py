"""JSONL audit trail: one line per DriftGuard decision, outcome filled in later."""
import json

import numpy as np
import pandas as pd


def _clean(v):
    if isinstance(v, (np.floating, float)):
        return None if not np.isfinite(v) else round(float(v), 6)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, pd.Timestamp):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    return v


class AuditLog:
    def __init__(self):
        self.rows = []

    def record(self, **kw):
        self.rows.append(_clean(kw))

    def fill_outcomes(self, twin_pnl: pd.Series, horizon=30):
        """later_outcome = what the full-size twin did over the next `horizon` days after each decision."""
        idx = {t.strftime("%Y-%m-%d"): i for i, t in enumerate(twin_pnl.index)}
        vals = twin_pnl.values
        for r in self.rows:
            i = idx.get(r["date"])
            if i is None:
                continue
            w = vals[i + 1:i + 1 + horizon]
            r["later_outcome"] = {"horizon_days": len(w), "twin_return": round(float(np.prod(1 + w) - 1), 6),
                                  "alloc_effect": round(float(-(1 - r["allocation"]) * np.sum(w)), 6)}

    def write(self, path, mode="a"):
        with open(path, mode, encoding="utf-8") as f:
            for r in self.rows:
                f.write(json.dumps(r) + "\n")
