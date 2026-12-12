"""
DriftGuard - Regime Matcher training script
===========================================

Trains a 3-state Gaussian Hidden Markov Model (HMM) that labels each day of
BTC market data as CALM, TRENDING or STRESS.

Data sources (tried in this order, everything cached to ./data):
  1. Delta Exchange India public API  (BTCUSD daily candles)
  2. Binance public market-data API    (BTCUSDT daily candles, long history)
  3. Deribit public API                (DVOL = BTC implied-volatility index, optional)

Leakage rule: the model is fitted ONLY on data before --split (default
2025-01-01) and evaluated on data after it. Nothing from the test period is
used to fit the scaler or the HMM.

Run:
    pip install pandas numpy scikit-learn hmmlearn matplotlib joblib requests
    python train_regime.py
    python train_regime.py --offline        # reuse cached data, no internet

Outputs (in ./out):
    regime_model.joblib   fitted HMM + scaler + state labels (load this in the app)
    regimes.csv           date, close, features, regime label, state probabilities
    regimes.png           BTC price coloured by regime
    report.txt            sanity checks: state stats, transition matrix, key dates
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

DATA_DIR = "data"
OUT_DIR = "out"
DAY = 86400


# ----------------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------------

def _get(url, params, tries=3):
    import requests
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=30,
                             headers={"Accept": "application/json"})
            r.raise_for_status()
            return r.json()
        except Exception as e:  # network hiccup: retry a little later
            if i == tries - 1:
                raise
            print(f"  retry after error: {e}")
            time.sleep(2 * (i + 1))


def load_delta(start_ts, end_ts):
    """Daily BTCUSD candles from Delta Exchange India (public, no key)."""
    url = "https://api.india.delta.exchange/v2/history/candles"
    rows, chunk = [], 1000 * DAY
    t = start_ts
    while t < end_ts:
        t2 = min(t + chunk, end_ts)
        js = _get(url, {"resolution": "1d", "symbol": "BTCUSD",
                        "start": t, "end": t2})
        for c in js.get("result", []) or []:
            rows.append((c["time"], c["open"], c["high"], c["low"],
                         c["close"], c.get("volume", np.nan)))
        t = t2
    return _to_frame(rows, "delta")


def load_binance(start_ts, end_ts):
    """Daily BTCUSDT candles from Binance's public market-data mirror."""
    url = "https://data-api.binance.vision/api/v3/klines"
    rows, t = [], start_ts * 1000
    while t < end_ts * 1000:
        js = _get(url, {"symbol": "BTCUSDT", "interval": "1d",
                        "startTime": t, "limit": 1000})
        if not js:
            break
        for k in js:
            rows.append((k[0] // 1000, float(k[1]), float(k[2]), float(k[3]),
                         float(k[4]), float(k[5])))
        t = js[-1][0] + DAY * 1000
        if len(js) < 1000:
            break
    return _to_frame(rows, "binance")


def load_dvol(start_ts, end_ts):
    """Deribit BTC DVOL (30-day implied volatility index), daily closes."""
    url = "https://www.deribit.com/api/v2/public/get_volatility_index_data"
    rows, end = [], end_ts * 1000
    while True:
        js = _get(url, {"currency": "BTC", "resolution": "1D",
                        "start_timestamp": start_ts * 1000,
                        "end_timestamp": end})
        res = js.get("result", {})
        data = res.get("data", [])
        rows += [(d[0] // 1000, d[4]) for d in data]
        cont = res.get("continuation")
        if not data or not cont or cont >= end:
            break
        end = cont
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=["ts", "dvol"]).drop_duplicates("ts")
    df["date"] = pd.to_datetime(df["ts"], unit="s", utc=True).dt.normalize()
    return df.groupby("date")["dvol"].last().sort_index()


def _to_frame(rows, source):
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    df = df.drop_duplicates("ts").sort_values("ts")
    df["date"] = pd.to_datetime(df["ts"], unit="s", utc=True).dt.normalize()
    df = df.set_index("date")[["open", "high", "low", "close", "volume"]].astype(float)
    df.attrs["source"] = source
    return df


def get_prices(start, offline):
    os.makedirs(DATA_DIR, exist_ok=True)
    cache = os.path.join(DATA_DIR, "btc_daily.csv")
    if offline:
        df = pd.read_csv(cache, index_col=0, parse_dates=True)
        print(f"Loaded {len(df)} cached days from {cache}")
        return df
    start_ts = int(pd.Timestamp(start, tz="UTC").timestamp())
    end_ts = int(time.time())
    frames = {}
    for name, fn in (("delta", load_delta), ("binance", load_binance)):
        try:
            print(f"Downloading BTC daily candles from {name} ...")
            df = fn(start_ts, end_ts)
            if df is not None:
                frames[name] = df
                print(f"  {name}: {len(df)} days, {df.index[0].date()} to {df.index[-1].date()}")
        except Exception as e:
            print(f"  {name} failed: {e}")
    if not frames:
        sys.exit("No price data downloaded. Check your internet, or use --offline with a cached file.")
    # Long history from Binance; Delta's own candles take priority where they exist.
    base = frames.get("binance")
    if base is None:
        base = frames["delta"]
    elif "delta" in frames:
        base = frames["delta"].combine_first(base)
    base.to_csv(cache)
    print(f"Saved {len(base)} days to {cache}")
    return base


def get_dvol(start, offline):
    cache = os.path.join(DATA_DIR, "btc_dvol.csv")
    if offline:
        if os.path.exists(cache):
            return pd.read_csv(cache, index_col=0, parse_dates=True)["dvol"]
        return None
    try:
        print("Downloading Deribit DVOL (implied volatility) ...")
        s = load_dvol(int(pd.Timestamp(start, tz="UTC").timestamp()), int(time.time()))
        if s is not None:
            s.to_frame().to_csv(cache)
            print(f"  DVOL: {len(s)} days, {s.index[0].date()} to {s.index[-1].date()}")
        return s
    except Exception as e:
        print(f"  DVOL failed ({e}); continuing with price features only")
        return None


# ----------------------------------------------------------------------------
# Features
# ----------------------------------------------------------------------------

def build_features(px, dvol):
    f = pd.DataFrame(index=px.index)
    f["close"] = px["close"]
    r = np.log(px["close"]).diff()
    f["ret_1d"] = r
    f["ret_7d"] = r.rolling(7).sum()                       # trend strength
    f["rv_7d"] = r.rolling(7).std() * np.sqrt(365)          # short-term realised vol
    f["rv_30d"] = r.rolling(30).std() * np.sqrt(365)        # longer realised vol
    f["vol_ratio"] = f["rv_7d"] / f["rv_30d"]               # vol expanding (>1) or calming
    f["range"] = np.log(px["high"] / px["low"])             # intraday range
    feats = ["ret_7d", "rv_7d", "vol_ratio", "range"]
    if dvol is not None and len(dvol) > 200:
        f["dvol"] = dvol.reindex(f.index) / 100.0
        f["iv_rv_gap"] = f["dvol"] - f["rv_30d"]            # implied minus realised vol
        feats += ["dvol", "iv_rv_gap"]
    return f.dropna(subset=feats), feats


# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------

def fit_hmm(X, n_states, seeds):
    from hmmlearn.hmm import GaussianHMM
    best, best_ll = None, -np.inf
    for s in seeds:
        m = GaussianHMM(n_components=n_states, covariance_type="full",
                        n_iter=500, tol=1e-4, random_state=s)
        try:
            m.fit(X)
            ll = m.score(X)
        except Exception:
            continue
        if m.monitor_.converged and ll > best_ll:
            best, best_ll = m, ll
    if best is None:
        sys.exit("HMM did not converge for any seed; try fewer features or more data.")
    return best, best_ll


def name_states(model, scaler, feats):
    """Order states by realised volatility: lowest = CALM, highest = STRESS."""
    means = scaler.inverse_transform(model.means_)
    vol = means[:, feats.index("rv_7d")]
    order = np.argsort(vol)
    names = ["CALM", "TRENDING", "STRESS"] if len(order) == 3 else [f"STATE_{i}" for i in range(len(order))]
    return {int(order[i]): names[i] for i in range(len(order))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2019-01-01", help="first date to download")
    ap.add_argument("--split", default="2025-01-01", help="train before, test from this date")
    ap.add_argument("--states", type=int, default=3)
    ap.add_argument("--no-dvol", action="store_true", help="skip implied-vol features")
    ap.add_argument("--offline", action="store_true", help="use cached data only")
    args = ap.parse_args()

    from sklearn.preprocessing import StandardScaler
    import joblib

    px = get_prices(args.start, args.offline)
    dvol = None if args.no_dvol else get_dvol(args.start, args.offline)
    f, feats = build_features(px, dvol)
    print(f"Features used: {feats}")

    split = pd.Timestamp(args.split, tz="UTC")
    if f.index.tz is None:
        split = split.tz_localize(None)
    train, test = f[f.index < split], f[f.index >= split]
    print(f"Train: {len(train)} days ({train.index[0].date()} to {train.index[-1].date()})")
    print(f"Test:  {len(test)} days" + (f" ({test.index[0].date()} to {test.index[-1].date()})" if len(test) else ""))
    if len(train) < 300:
        sys.exit("Too little training data (<300 days).")

    scaler = StandardScaler().fit(train[feats].values)          # fitted on TRAIN only
    model, ll = fit_hmm(scaler.transform(train[feats].values), args.states, range(10))
    labels = name_states(model, scaler, feats)

    # Label every day. predict_proba uses the forward-backward pass over the
    # whole sequence, so for honest out-of-sample labels we filter day by day
    # (each day only sees the past). This is what the live app must do too.
    Xall = scaler.transform(f[feats].values)
    filt = forward_filter(model, Xall)
    f["state"] = filt.argmax(1)
    f["regime"] = f["state"].map(labels)
    for k, name in labels.items():
        f[f"p_{name.lower()}"] = filt[:, k]
    f["split"] = np.where(f.index < split, "train", "test")

    os.makedirs(OUT_DIR, exist_ok=True)
    joblib.dump({"model": model, "scaler": scaler, "features": feats,
                 "labels": labels, "split": args.split,
                 "trained_at": datetime.now(timezone.utc).isoformat()},
                os.path.join(OUT_DIR, "regime_model.joblib"))
    f.to_csv(os.path.join(OUT_DIR, "regimes.csv"))
    report = make_report(f, model, labels, feats, scaler, ll)
    with open(os.path.join(OUT_DIR, "report.txt"), "w") as fh:
        fh.write(report)
    print(report)
    plot(f, os.path.join(OUT_DIR, "regimes.png"), split)
    print(f"Saved model and outputs to ./{OUT_DIR}")


def forward_filter(model, X):
    """P(state_t | x_1..x_t): causal state probabilities, no look-ahead."""
    from scipy.stats import multivariate_normal
    K = model.n_components
    emis = np.column_stack([
        multivariate_normal(model.means_[k], model.covars_[k], allow_singular=True).logpdf(X)
        for k in range(K)])
    out = np.zeros((len(X), K))
    alpha = model.startprob_ * np.exp(emis[0] - emis[0].max())
    out[0] = alpha / alpha.sum()
    for t in range(1, len(X)):
        prior = out[t - 1] @ model.transmat_
        a = prior * np.exp(emis[t] - emis[t].max())
        out[t] = a / a.sum()
    return out


def make_report(f, model, labels, feats, scaler, ll):
    lines = ["DriftGuard Regime Matcher - training report", "=" * 44,
             f"Train log-likelihood: {ll:.1f}", f"Features: {', '.join(feats)}", ""]
    means = pd.DataFrame(scaler.inverse_transform(model.means_), columns=feats)
    means.index = [labels[i] for i in range(len(means))]
    lines += ["State means (real units):", means.round(3).to_string(), ""]
    tm = pd.DataFrame(model.transmat_, index=means.index, columns=means.index)
    lines += ["Transition matrix (row = today, column = tomorrow):", tm.round(3).to_string(), ""]
    exp_len = {labels[i]: 1 / max(1e-9, 1 - model.transmat_[i, i]) for i in range(len(means))}
    lines += ["Expected days per regime spell: " +
              ", ".join(f"{k} {v:.1f}" for k, v in exp_len.items()), ""]
    for part in ("train", "test"):
        sub = f[f["split"] == part]
        if len(sub):
            share = sub["regime"].value_counts(normalize=True).mul(100).round(1)
            lines += [f"Share of days by regime ({part}): " +
                      ", ".join(f"{k} {v}%" for k, v in share.items())]
    lines += ["", "Sanity check on known events (expect STRESS on crash days):"]
    for d, what in [("2020-03-12", "COVID crash"), ("2021-05-19", "May 2021 crash"),
                    ("2022-06-13", "Celsius/3AC"), ("2022-11-09", "FTX collapse"),
                    ("2023-07-15", "quiet summer 2023 (expect CALM)"),
                    ("2024-08-05", "Aug 2024 yen carry unwind")]:
        ts = pd.Timestamp(d, tz="UTC") if f.index.tz is not None else pd.Timestamp(d)
        if ts in f.index:
            row = f.loc[ts]
            lines.append(f"  {d} {what:<32} -> {row['regime']}")
    lines.append("")
    return "\n".join(lines)


def plot(f, path, split):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"CALM": "#2e7d32", "TRENDING": "#1565c0", "STRESS": "#c62828"}
    fig, ax = plt.subplots(figsize=(13, 5))
    ax.plot(f.index, f["close"], color="#999", lw=0.8, zorder=1)
    for name, c in colors.items():
        m = f["regime"] == name
        ax.scatter(f.index[m], f["close"][m], s=4, color=c, label=name, zorder=2)
    ax.axvline(split, color="black", ls="--", lw=1)
    ax.text(split, ax.get_ylim()[1], "  train | test", va="top")
    ax.set_yscale("log")
    ax.set_title("BTC daily close coloured by DriftGuard regime (causal, no look-ahead)")
    ax.legend(markerscale=4)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    print(f"Chart saved to {path}")


if __name__ == "__main__":
    main()
