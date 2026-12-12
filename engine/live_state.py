"""
Precompute today's DriftGuard state for the live page.

Writes live/driftguard_state.json and live/driftguard_state.js (the .js sets window.DG_STATE so the page
also works when opened by double-click, where browsers block fetch() of local files).

  regime          daily HMM (out/) as of the latest day + P(STRESS tomorrow) = p_today @ transition matrix
  regime_delta    Delta-tick HMM (out_delta/) as of its latest day
  strategies      DriftGuard run on each strategy's real PnL since 2025-01-01 (calibrated before 2025):
                  health state, allocation, one-line reason, key evidence
Re-run daily:  .venv\\Scripts\\python.exe -m engine.live_state
"""
import json
import os
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd

from .decision import Calibration, DriftGuard
from .detectors import load_regimes
from .strategy_sim import load_market, simulate_straddle, simulate_trend

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def regime_now(which):
    sub = "out" if which == "daily" else "out_delta"
    r = load_regimes(which)
    m = joblib.load(os.path.join(ROOT, sub, "regime_model.joblib"))
    model, labels = m["model"], m["labels"]
    names = [labels[i] if isinstance(labels, (list, tuple)) else labels.get(i, labels.get(str(i))) for i in range(model.n_components)]
    last = r.iloc[-1]
    pcols = [c for c in r.columns if c.startswith("p_")]
    p_by_name = {c[2:].upper(): float(last[c]) for c in pcols}
    p_vec = np.array([p_by_name.get(str(n).upper(), 0.0) for n in names])
    nxt = p_vec @ model.transmat_
    stress_i = [str(n).upper() for n in names].index("STRESS")
    stay = float(model.transmat_[stress_i, stress_i])
    return {"as_of": r.index[-1].strftime("%Y-%m-%d"), "regime": str(last["regime"]),
            "probs_today": {k: round(v, 3) for k, v in p_by_name.items()},
            "p_stress_tomorrow": round(float(nxt[stress_i]), 3),
            "expected_stress_spell_days": round(1 / max(1 - stay, 1e-6), 1)}


def main():
    mkt = load_market()
    regimes = load_regimes("daily")["regime"]
    cut = pd.Timestamp("2025-01-01", tz="UTC")
    out = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
           "regime": regime_now("daily"), "regime_delta": regime_now("delta"), "strategies": {}}
    for name, fn in (("short_straddle", simulate_straddle), ("trend", simulate_trend)):
        pnl = fn(mkt)[0]
        cal = Calibration(pnl[pnl.index < cut], regimes[regimes.index < cut])
        dg = DriftGuard(cal)
        d = None
        hist = []
        for t, v in pnl[pnl.index >= cut].items():
            d = dg.step(t, v, regimes.get(t))
            hist.append(d["allocation"])
        last_t = pnl.index[-1]
        stale_days = (pd.Timestamp.now(tz="UTC").normalize() - last_t).days
        out["strategies"][name] = {
            "as_of": last_t.strftime("%Y-%m-%d"), "stale": stale_days > 2,
            "state": d["state"], "allocation": d["allocation"], "reason": d["reason"],
            "needs_trader_approval": d["needs_trader_approval"],
            "edge_prob": round(d["evidence"]["edge_prob"], 3), "risk": round(d["evidence"]["risk"], 3),
            "thresholds": [round(x, 3) for x in cal.thresholds],
            "twin_drawdown": round(d["evidence"]["twin_drawdown"], 4),
            "last_30d_twin_return": round(float(np.prod(1 + pnl.iloc[-30:].values) - 1), 4),
            "alloc_last_30d": hist[-30:]}
    live = os.path.join(ROOT, "live")
    with open(os.path.join(live, "driftguard_state.json"), "w") as f:
        json.dump(out, f, indent=2)
    with open(os.path.join(live, "driftguard_state.js"), "w") as f:
        f.write("window.DG_STATE = " + json.dumps(out) + ";\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
