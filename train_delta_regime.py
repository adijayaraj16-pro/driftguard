"""
DriftGuard - second Regime Matcher built on Delta Exchange tick data
====================================================================

Uses the daily microstructure features from aggregate_delta_trades.py
(data/delta_features_daily.csv) to fit a 3-state Gaussian HMM.

  train: --train-start (2024-01-01) .. day before --split (2025-07-01)
  test : --split onwards
Scaler and HMM are fitted on TRAIN only; every day is labelled with a causal
forward filter (only past data), same as the live app would.

States are named by volatility (rv5_7d): CALM < ELEVATED < STRESS.

Outputs in ./out_delta: regime_model.joblib, regimes.csv, regimes.png, report.txt
"""
import argparse
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from train_regime import fit_hmm, forward_filter

SRC = os.path.join("data", "delta_features_daily.csv")
OUT_DIR = "out_delta"
NAMES = ["CALM", "ELEVATED", "STRESS"]


def build_features(d):
    d = d.asfreq("D")                        # gaps (missing files) become NaN rows
    f = pd.DataFrame(index=d.index)
    f["close"] = d["close"]
    r = np.log(d["close"]).diff()
    f["ret_7d"] = r.rolling(7, min_periods=6).sum()                        # trend
    f["rv5_7d"] = d["rv_5m"].rolling(7, min_periods=6).mean()              # intraday vol level
    f["rv5_ratio"] = d["rv_5m"] / d["rv_5m"].rolling(30, min_periods=20).mean()   # vol shock vs last month
    f["range"] = np.log(d["high"] / d["low"])                              # intraday range
    lt = np.log(d["trades"])
    f["activity_z"] = lt - lt.rolling(30, min_periods=20).mean()           # trading activity vs last month
    # Kept in regimes.csv for analysis but NOT fed to the HMM, because they are not stationary
    # in Delta's files: taker_buy_ratio sits near 0.25 for most of 2024-Q4 (buyer_role coding
    # changed), and the big-trade share rises steadily from ~3% to ~18% over 2024-2026.
    f["flow_7d"] = d["taker_buy_ratio"].rolling(7, min_periods=6).mean() - 0.5
    f["big_share"] = d["big_trade_share"]
    feats = ["ret_7d", "rv5_7d", "rv5_ratio", "range", "activity_z"]
    return f.dropna(subset=feats), feats


def make_report(f, model, labels, feats, scaler, ll, train, test):
    L = ["DriftGuard Regime Matcher (Delta tick features) - training report", "=" * 66,
         f"Train: {len(train)} days ({train.index[0].date()} to {train.index[-1].date()})",
         f"Test:  {len(test)} days" + (f" ({test.index[0].date()} to {test.index[-1].date()})" if len(test) else ""),
         f"Train log-likelihood: {ll:.1f}", f"Features: {', '.join(feats)}", ""]
    means = pd.DataFrame(scaler.inverse_transform(model.means_), columns=feats)
    means.index = [labels[i] for i in range(len(means))]
    order = [n for n in NAMES if n in means.index]
    L += ["State means (real units):", means.loc[order].round(3).to_string(), ""]
    tm = pd.DataFrame(model.transmat_, index=means.index, columns=means.index).loc[order, order]
    L += ["Transition matrix (row = today, column = tomorrow):", tm.round(3).to_string(), ""]
    L += ["Expected days per regime spell: " + ", ".join(
        f"{n} {1 / max(1e-9, 1 - tm.loc[n, n]):.1f}" for n in order), ""]
    for part in ("train", "test"):
        sub = f[f["split"] == part]
        if len(sub):
            share = sub["regime"].value_counts(normalize=True).mul(100).round(1)
            L.append(f"Share of days by regime ({part}): " + ", ".join(f"{k} {v}%" for k, v in share.items()))
    L += ["", "Sanity checks:"]
    checks = [("2024-08-05", "Aug 2024 yen carry unwind (expect STRESS)"),
              ("2026-12-03", "Dec 2026 crash day 1 (expect STRESS)"),
              ("2026-12-04", "Dec 2026 crash day 2 (expect STRESS)"),
              ("2026-12-05", "Dec 2026 crash day 3 (expect STRESS)")]
    for d, what in checks:
        ts = pd.Timestamp(d, tz=f.index.tz)
        if ts in f.index:
            row = f.loc[ts]
            L.append(f"  {d} {what:<44} -> {row['regime']}  (p_stress {row['p_stress']:.2f})")
        else:
            L.append(f"  {d} {what:<44} -> no data")
    # quietest month in the data, as a CALM check
    m = f["rv5_7d"].resample("MS").mean().dropna()
    if len(m):
        q = m.idxmin()
        sub = f[(f.index >= q) & (f.index < q + pd.offsets.MonthBegin(1))]
        L.append(f"  quietest month {q:%Y-%m} (expect mostly CALM): " +
                 ", ".join(f"{k} {v}%" for k, v in sub["regime"].value_counts(normalize=True).mul(100).round(0).items()))
    gaps = f.index.to_series().diff().dt.days
    big = gaps[gaps > 3]
    if len(big):
        L += ["", "Data gaps longer than 3 days (missing in Delta's files):"]
        L += [f"  {(i - pd.Timedelta(days=int(g))).date()} -> {i.date()} ({int(g)} days)" for i, g in big.items()]
    L.append("")
    return "\n".join(L)


def plot(f, path, split):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"CALM": "#2e7d32", "ELEVATED": "#f9a825", "STRESS": "#c62828"}
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(13, 7), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    ax.plot(f.index, f["close"], color="#999", lw=0.8, zorder=1)
    for name, c in colors.items():
        m = f["regime"] == name
        ax.scatter(f.index[m], f["close"][m], s=6, color=c, label=name, zorder=2)
    for a in (ax, ax2):
        a.axvline(split, color="black", ls="--", lw=1)
    ax.text(split, ax.get_ylim()[1], "  train | test", va="top")
    ax.set_title("BTCUSD (Delta) coloured by regime from tick-level features (causal, no look-ahead)")
    ax.legend(markerscale=3)
    ax2.fill_between(f.index, f["p_stress"], color="#c62828", alpha=0.5, step="mid")
    ax2.set_ylabel("P(STRESS)")
    ax2.set_ylim(0, 1)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    print(f"Chart saved to {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-start", default="2024-01-01")
    ap.add_argument("--split", default="2025-07-01")
    ap.add_argument("--states", type=int, default=3)
    args = ap.parse_args()

    from sklearn.preprocessing import StandardScaler
    import joblib

    d = pd.read_csv(SRC, index_col=0, parse_dates=True).sort_index()
    if d.index.tz is None:
        d.index = d.index.tz_localize("UTC")
    print(f"Loaded {len(d)} days of Delta features ({d.index[0].date()} to {d.index[-1].date()})")
    f, feats = build_features(d)
    print(f"Features used: {feats}")

    start = pd.Timestamp(args.train_start, tz="UTC")
    split = pd.Timestamp(args.split, tz="UTC")
    f = f[f.index >= start].copy()
    train, test = f[f.index < split], f[f.index >= split]
    print(f"Train: {len(train)} days, Test: {len(test)} days")
    if len(train) < 150:
        raise SystemExit("Too little training data (<150 days).")

    scaler = StandardScaler().fit(train[feats].values)
    model, ll = fit_hmm(scaler.transform(train[feats].values), args.states, range(20))
    # Rank states by a volatility score: sum of the standardised means of the three vol features
    # (level, shock vs last month, intraday range). rv5_7d alone can tie between a slow
    # high-vol state and a sharp shock state.
    vol = sum(model.means_[:, feats.index(c)] for c in ("rv5_7d", "rv5_ratio", "range"))
    order = np.argsort(vol)
    names = NAMES if args.states == 3 else [f"STATE_{i}" for i in range(args.states)]
    labels = {int(order[i]): names[i] for i in range(len(order))}

    filt = forward_filter(model, scaler.transform(f[feats].values))
    f["state"] = filt.argmax(1)
    f["regime"] = f["state"].map(labels)
    for k, name in labels.items():
        f[f"p_{name.lower()}"] = filt[:, k]
    f["split"] = np.where(f.index < split, "train", "test")

    os.makedirs(OUT_DIR, exist_ok=True)
    joblib.dump({"model": model, "scaler": scaler, "features": feats, "labels": labels,
                 "split": args.split, "source": "delta tick trades",
                 "trained_at": datetime.now(timezone.utc).isoformat()},
                os.path.join(OUT_DIR, "regime_model.joblib"))
    f.to_csv(os.path.join(OUT_DIR, "regimes.csv"))
    report = make_report(f, model, labels, feats, scaler, ll, train, test)
    with open(os.path.join(OUT_DIR, "report.txt"), "w") as fh:
        fh.write(report)
    print(report)
    plot(f, os.path.join(OUT_DIR, "regimes.png"), split)
    print(f"Saved model and outputs to ./{OUT_DIR}")


if __name__ == "__main__":
    main()
