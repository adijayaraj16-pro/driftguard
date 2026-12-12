"""
Drift detectors. Each works causally on the strategy's daily unit-book PnL x_t,
compared against a FROZEN baseline (trades before the calibration cut-off).

  CUSUM              one-sided lower CUSUM on standardised, winsorised PnL (detects a drop in mean)
  ADWIN              adaptive-window change detector (river); flags drift + whether recent mean fell
  EdgeProbability    Bayesian P(mean daily PnL after fees > 0) over the last W days,
                     normal-normal model with prior centred on the baseline mean
  DrawdownEnvelope   block-bootstrap of baseline days -> distribution of drawdown depths;
                     reports the percentile of the current drawdown of the full-size (twin) book
  RegimeFit          today's HMM regime (causal forward filter) -> strategy's baseline edge in that regime
"""
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Baseline:
    """Frozen statistics of the strategy before the calibration cut-off."""

    def __init__(self, pnl: pd.Series):
        x = pnl.dropna().values
        self.n = len(x)
        self.mu = float(np.mean(x))
        self.sd = float(np.std(x, ddof=1))
        self.x = x


class CUSUM:
    def __init__(self, base: Baseline, k=0.25, h=None, clip=4.0):
        self.b, self.k, self.clip, self.s = base, k, clip, 0.0
        self.h = h if h is not None else self.calibrate()

    def _z(self, x):
        return float(np.clip((x - self.b.mu) / self.b.sd, -self.clip, self.clip))

    def calibrate(self, horizon=250, n_paths=500, alarm_rate=0.05, seed=7):
        """h so that a baseline-like strategy alarms in < alarm_rate of 250-day paths (block bootstrap)."""
        rng = np.random.default_rng(seed)
        peaks = []
        for _ in range(n_paths):
            path = block_bootstrap(self.b.x, horizon, 10, rng)
            s, m = 0.0, 0.0
            for v in path:
                s = max(0.0, s - self._z(v) - self.k)
                m = max(m, s)
            peaks.append(m)
        return float(np.quantile(peaks, 1 - alarm_rate))

    def update(self, x):
        self.s = max(0.0, self.s - self._z(x) - self.k)
        return self.s

    def reset(self):
        self.s = 0.0


class ADWINDetector:
    def __init__(self, base: Baseline, delta=0.002):
        from river.drift import ADWIN
        self.adwin, self.b = ADWIN(delta=delta), base
        self.last_drift = None

    def update(self, x, t):
        self.adwin.update(float(x))
        if self.adwin.drift_detected and self.adwin.estimation < self.b.mu:
            self.last_drift = t
        return self.adwin.estimation


class EdgeProbability:
    def __init__(self, base: Baseline, window=60, prior_n=30):
        self.b, self.w, self.n0 = base, window, prior_n
        self.buf = []

    def update(self, x):
        from scipy.stats import norm
        self.buf.append(float(x))
        self.buf = self.buf[-self.w:]
        n = len(self.buf)
        var = self.b.sd ** 2
        post_prec = self.n0 / var + n / var
        post_mu = (self.n0 * self.b.mu + np.sum(self.buf)) / (self.n0 + n)
        return float(1 - norm.cdf(0, loc=post_mu, scale=np.sqrt(1 / post_prec)))


def block_bootstrap(x, length, block, rng):
    out = []
    while len(out) < length:
        i = rng.integers(0, len(x) - block)
        out.extend(x[i:i + block])
    return np.array(out[:length])


class DrawdownEnvelope:
    def __init__(self, base: Baseline, horizon=500, n_paths=400, block=10, seed=11):
        rng = np.random.default_rng(seed)
        dds = []
        for _ in range(n_paths):
            eq = np.cumprod(1 + block_bootstrap(base.x, horizon, block, rng))
            dd = 1 - eq / np.maximum.accumulate(eq)
            dds.append(dd)
        self.dist = np.sort(np.concatenate(dds))

    def percentile(self, current_dd):
        return float(np.searchsorted(self.dist, current_dd, side="right") / len(self.dist))


class RegimeFit:
    """Edge of the strategy per HMM regime, measured on the baseline only."""

    def __init__(self, base_pnl: pd.Series, regimes: pd.Series, prior_n=20):
        from scipy.stats import norm
        j = pd.concat([base_pnl.rename("x"), regimes.rename("r")], axis=1, join="inner").dropna()
        mu, sd = j["x"].mean(), j["x"].std()
        self.table = {}
        for r, g in j.groupby("r"):
            m = (prior_n * mu + g["x"].sum()) / (prior_n + len(g))   # shrink to overall mean
            se = sd / np.sqrt(prior_n + len(g))
            self.table[r] = {"days": len(g), "mean": float(g["x"].mean()),
                             "p_edge": float(1 - norm.cdf(0, m, se))}
        self.regimes = regimes

    def score(self, t):
        r = self.regimes.get(t)
        if r is None or r not in self.table:
            return None, None
        return r, self.table[r]["p_edge"]


def load_regimes(which="daily"):
    """Causal regime labels already computed by train_regime.py / train_delta_regime.py."""
    path = os.path.join(ROOT, "out" if which == "daily" else "out_delta", "regimes.csv")
    r = pd.read_csv(path, index_col=0, parse_dates=True)
    r.index = r.index.tz_convert("UTC") if r.index.tz is not None else r.index.tz_localize("UTC")
    return r
