"""
Decision layer: fuse detector evidence into one risk score -> health state -> allocation.

  risk = 0.30*CUSUM + 0.25*edge + 0.25*drawdown + 0.10*ADWIN + 0.10*regime      (each in [0,1])

  States (thresholds = quantiles of `risk` on block-bootstrapped BASELINE paths, i.e. pre-cut-off data):
    HEALTHY   risk <  q90            -> 100%
    WATCH     q90  <= risk < q97.5   ->  70%
    HIGH_RISK q97.5<= risk < q99.5   ->  40%
    CRITICAL  risk >= q99.5          ->   0%

  Hysteresis: cuts take effect at once; increases only through the RecoveryEngine (one level at a time,
  N confirmation days + higher edge bar, cooldown after any change).
  Guardrails: user floor; the trader's hard stop (live drawdown) is always kept; allocations below 40%
  are flagged 'needs trader approval' (auto-approved in backtests, but logged); if inputs are stale
  DriftGuard falls back to a plain 15% trailing stop.
  The decision at close t sizes the trade opened at t (PnL realised at t+1): new trades only.
"""
import numpy as np
import pandas as pd

from .detectors import (ADWINDetector, Baseline, CUSUM, DrawdownEnvelope, EdgeProbability,
                        RegimeFit, block_bootstrap)
from .twin import DigitalTwin, LEVELS, RecoveryEngine

STATES = [("HEALTHY", 1.0), ("WATCH", 0.7), ("HIGH_RISK", 0.4), ("CRITICAL", 0.0)]
W = {"cusum": 0.30, "edge": 0.25, "drawdown": 0.25, "adwin": 0.10, "regime": 0.10}


class Calibration:
    """Everything frozen from pre-cut-off data for one strategy."""

    def __init__(self, base_pnl: pd.Series, regimes: pd.Series, seed=0, n_paths=20, horizon=365):
        self.base = Baseline(base_pnl)
        self.cusum_h = CUSUM(self.base).h
        self.envelope = DrawdownEnvelope(self.base)
        self.regime_fit = RegimeFit(base_pnl, regimes)
        # edge probability a still-healthy strategy shows with a full window (scale-free reference, so
        # low-Sharpe strategies are judged against their own normal, not an absolute bar)
        from scipy.stats import norm
        n_eff = 30 + 60
        self.p_ref = float(norm.cdf(self.base.mu / self.base.sd * np.sqrt(n_eff)))
        self.reentry_edge = max(0.5, self.p_ref - 0.10)
        # thresholds: risk distribution of a strategy that is still healthy (bootstrapped baseline)
        rng = np.random.default_rng(seed)
        risks = []
        reg_vals = regimes.reindex(base_pnl.index).dropna()
        for _ in range(n_paths):
            path = block_bootstrap(self.base.x, horizon, 10, rng)
            regs = reg_vals.sample(horizon, replace=True, random_state=int(rng.integers(1e9))).values
            eng = HealthEngine(self, thresholds=None)
            for x, r in zip(path, regs):
                risks.append(eng.update(x, r)["risk"])
        self.thresholds = [float(np.quantile(risks, q)) for q in (0.90, 0.975, 0.995)]


class HealthEngine:
    """Runs the detectors on the twin (full-size) PnL and returns risk + evidence."""

    def __init__(self, cal: Calibration, thresholds):
        self.cal, self.thr = cal, thresholds
        self.cusum = CUSUM(cal.base, h=cal.cusum_h)
        self.adwin = ADWINDetector(cal.base)
        self.edge = EdgeProbability(cal.base)
        self.twin = DigitalTwin()
        self.n, self.last_adwin = 0, -10 ** 6

    def update(self, x, regime):
        self.n += 1
        s = self.cusum.update(x)
        est = self.adwin.update(x, self.n)
        if self.adwin.last_drift == self.n:
            self.last_adwin = self.n
        p = self.edge.update(x)
        dd = self.twin.update(x)
        ddp = self.cal.envelope.percentile(dd)
        rp = self.cal.regime_fit.table.get(regime, {}).get("p_edge", 0.5) if regime is not None else 0.5
        comp = {"cusum": min(1.0, s / self.cal.cusum_h),
                "edge": float(np.clip((self.cal.p_ref - p) / 0.4, 0, 1)),
                "drawdown": float(np.clip((ddp - 0.80) / 0.19, 0, 1)),
                "adwin": 1.0 if self.n - self.last_adwin <= 20 else 0.0,
                "regime": float(np.clip((0.8 - rp) / 0.3, 0, 1))}
        risk = sum(W[k] * v for k, v in comp.items())
        ev = {"risk": risk, "components": comp, "cusum_stat": s, "edge_prob": p, "twin_drawdown": dd,
              "dd_percentile": ddp, "adwin_mean": est, "regime": regime, "regime_edge_prob": rp}
        if self.cusum.s >= 3 * self.cal.cusum_h:      # keep the statistic bounded so recovery is possible
            self.cusum.s = 3 * self.cal.cusum_h
        return ev

    def state(self, risk):
        t1, t2, t3 = self.thr
        if risk >= t3:
            return STATES[3]
        if risk >= t2:
            return STATES[2]
        if risk >= t1:
            return STATES[1]
        return STATES[0]


class DriftGuard:
    def __init__(self, cal: Calibration, user_floor=0.0, hard_stop=0.30, stale_trailing=0.15,
                 confirm=10, reentry_edge=None, cooldown=5):
        self.h = HealthEngine(cal, cal.thresholds)
        self.rec = RecoveryEngine(confirm, reentry_edge if reentry_edge is not None else cal.reentry_edge, cooldown)
        self.floor, self.hard_stop, self.stale_trailing = user_floor, hard_stop, stale_trailing
        self.alloc, self.live_eq, self.live_peak = 1.0, 1.0, 1.0
        self.hard_stopped = False

    def step(self, t, x, regime, stale=False):
        """x = today's full-size (twin) PnL; the live book earned alloc_yesterday * x."""
        self.live_eq *= 1 + self.alloc * x
        self.live_peak = max(self.live_peak, self.live_eq)
        live_dd = 1 - self.live_eq / self.live_peak
        ev = self.h.update(x, regime)
        name, target = self.h.state(ev["risk"])
        reason, prev = None, self.alloc

        if stale:
            new = 0.0 if live_dd >= self.stale_trailing else self.alloc
            name, reason = "FALLBACK", f"inputs stale -> plain {self.stale_trailing:.0%} trailing stop"
        elif self.hard_stopped or live_dd >= self.hard_stop:
            if not self.hard_stopped:
                self.hard_stopped, self.rec.since_change = True, 0
            new = 0.0
            reason = f"trader hard stop: live drawdown {live_dd:.1%} >= {self.hard_stop:.0%}"
            if ev["edge_prob"] >= self.rec.reentry_edge and target > 0:
                self.hard_stopped, self.live_peak = False, self.live_eq
                reason = "hard stop released: edge restored"
                new = LEVELS[1]
        elif target < self.alloc:
            new = target
            self.rec.note_cut()
            top = max(ev["components"], key=ev["components"].get)
            reason = f"{name}: risk {ev['risk']:.2f} (main driver: {top})"
        else:
            new, reason = self.rec.step(self.alloc, target, ev["edge_prob"])
            top = max(ev["components"], key=ev["components"].get)
            reason = reason or (f"{name}: risk {ev['risk']:.2f}, edge p {ev['edge_prob']:.2f} "
                                f"(main driver: {top}); hold at {self.alloc:.0%}")

        new = max(new, self.floor)
        self.alloc = new
        return {"date": t, "state": name, "allocation": new, "prev_allocation": prev, "reason": reason,
                "needs_trader_approval": new < 0.4 and new < prev, "auto_approved": new < 0.4 and new < prev,
                "confidence": float(abs(ev["risk"] - self.h.thr[0]) / max(self.h.thr[2], 1e-9)),
                "inputs": {"twin_pnl": x, "regime": regime, "stale": stale, "live_drawdown": live_dd},
                "evidence": {k: v for k, v in ev.items() if k != "regime"}}
