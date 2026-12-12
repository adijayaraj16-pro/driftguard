"""
Validation: 6 scenarios x 4 control systems x 2 strategies.

Calibration (baseline stats, CUSUM h, drawdown envelope, regime table, risk thresholds) uses only data
before the cut-off (2025-01-01; 2024-07-01 for the Aug-2024 shock). Evaluation is after the cut-off.
Synthetic scenarios are block-bootstrapped from the PRE-cut-off strategy PnL, then modified; each is run
with 5 fixed seeds and the metrics are averaged.

Scenarios
  healthy        bootstrap of baseline days (edge intact)                         -> false alarms
  temp_drawdown  healthy, but days 120-149 lose an extra 0.5%/day (~-15% over 30 days), then healthy again
  decay          healthy until the middle of the test, then edge flips: x - (mu + 0.05*sd) for good
  recovery       broken (decay shift) for the first 90 days, then healthy
  shock_2025_26  the strategy's REAL PnL 2025-01-01 .. 2026-12-11 (includes Dec 2026 crash)
  shock_aug2024  the strategy's REAL PnL 2024-07-01 .. 2024-12-31 (yen-carry unwind, 5 Aug 2024)

Systems: none | trailing15 (15% trailing stop on the live book, re-enter after 30 days) |
         ma50 (trade only when BTC close > 50-day MA) | driftguard
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .audit import AuditLog
from .decision import Calibration, DriftGuard
from .detectors import block_bootstrap, load_regimes
from .strategy_sim import load_market, simulate_straddle, simulate_trend
from .twin import score_cuts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out_engine")
SEEDS = [0, 1, 2, 3, 4]
SYSTEMS = ["none", "trailing15", "ma50", "driftguard"]


# ------------------------------------------------------------------ control systems
def run_system(name, x: pd.Series, mkt, regimes, cal=None, audit=None):
    """Returns allocation decided at each close (applies to the next day's PnL)."""
    alloc = pd.Series(1.0, index=x.index)
    if name == "none":
        return alloc
    if name == "ma50":
        c = mkt["close"]
        ok = (c > c.rolling(50).mean()).reindex(x.index).fillna(True)
        return ok.astype(float)
    if name == "trailing15":
        a, eq, peak, out_until = 1.0, 1.0, 1.0, None
        for i, (t, v) in enumerate(x.items()):
            eq *= 1 + a * v
            peak = max(peak, eq)
            if a > 0 and 1 - eq / peak >= 0.15:
                a, out_until = 0.0, i + 30
            elif a == 0 and i >= out_until:
                a, peak = 1.0, eq
            alloc.iat[i] = a
        return alloc
    if name == "driftguard":
        dg = DriftGuard(cal)
        for i, (t, v) in enumerate(x.items()):
            r = regimes.get(t)
            d = dg.step(t, v, r, stale=False)   # daily data has no gaps after 2021; see live_state for staleness
            alloc.iat[i] = d["allocation"]
            if audit is not None:
                audit.record(**d)
        return alloc
    raise ValueError(name)


# ------------------------------------------------------------------ metrics
def metrics(x, alloc, onset=None, healthy_mask=None, recover_at=None):
    applied = alloc.shift(1).fillna(1.0)
    live = applied * x
    eq = (1 + live).cumprod()
    dd = 1 - eq / eq.cummax()
    sd = live.std()
    down = live[live < 0].std()
    out = {"max_dd": dd.max(), "net_return": eq.iloc[-1] - 1,
           "sharpe": live.mean() / sd * np.sqrt(365) if sd > 0 else np.nan,
           "sortino": live.mean() / down * np.sqrt(365) if down and down > 0 else np.nan,
           "avg_alloc": applied.mean()}
    cut_start = (alloc < 1) & (alloc.shift(1).fillna(1.0) >= 1)
    if healthy_mask is not None:
        out["false_alarms"] = int((cut_start & healthy_mask).sum())
    if onset is not None:
        after = alloc.iloc[onset:]
        hit = np.where(after.values < 1)[0]
        out["detect_delay"] = float(hit[0]) if len(hit) else np.nan
    if recover_at is not None:
        post = slice(recover_at + 1, None)
        out["missed_recovery"] = float(((1 - applied.iloc[post]) * x.iloc[post]).sum())
        back = np.where(alloc.iloc[recover_at:].values >= 1)[0]
        out["days_to_full"] = float(back[0]) if len(back) else np.nan
    return out, eq


def make_scenario(kind, base_x, index, seed):
    rng = np.random.default_rng(seed)
    n = len(index)
    x = block_bootstrap(base_x, n, 10, rng)
    mu, sd = base_x.mean(), base_x.std()
    decay = mu + 0.05 * sd
    info = {"onset": None, "recover_at": None, "healthy": np.ones(n, bool), "window": None}
    if kind == "temp_drawdown":
        a, b = 120, 150
        x[a:b] -= 0.005
        info.update(onset=a, recover_at=b - 1, window=(a, b))
        info["healthy"][a:] = False
    elif kind == "decay":
        a = n // 2
        x[a:] -= decay
        info.update(onset=a, window=(a, n))
        info["healthy"][a:] = False
    elif kind == "recovery":
        b = 90
        x[:b] -= decay
        info.update(onset=0, recover_at=b - 1, window=(0, b))
        info["healthy"][:] = False
    return pd.Series(x, index=index), info


def main():
    os.makedirs(OUT, exist_ok=True)
    mkt = load_market()
    reg_df = load_regimes("daily")
    regimes = reg_df["regime"]
    strategies = {"short_straddle": simulate_straddle(mkt)[0], "trend": simulate_trend(mkt)[0]}
    scen_defs = [("healthy", "2025-01-01"), ("temp_drawdown", "2025-01-01"), ("decay", "2025-01-01"),
                 ("recovery", "2025-01-01"), ("shock_2025_26", "2025-01-01"), ("shock_aug2024", "2024-07-01")]
    cals = {}
    rows, curves = [], {}
    audit_path = os.path.join(OUT, "audit.jsonl")
    open(audit_path, "w").close()
    cut_scores = []

    for strat, pnl in strategies.items():
        for scen, cutoff in scen_defs:
            cut = pd.Timestamp(cutoff, tz="UTC")
            key = (strat, cutoff)
            if key not in cals:
                print(f"calibrating {strat} on data before {cutoff} ...", flush=True)
                cals[key] = Calibration(pnl[pnl.index < cut], regimes[regimes.index < cut])
                print("  thresholds", [round(v, 3) for v in cals[key].thresholds], "cusum h", round(cals[key].cusum_h, 2))
            cal = cals[key]
            real = scen.startswith("shock")
            end = pd.Timestamp("2024-12-31", tz="UTC") if scen == "shock_aug2024" else pnl.index[-1]
            idx = pnl[(pnl.index >= cut) & (pnl.index <= end)].index
            seeds = [0] if real else SEEDS
            for sd in seeds:
                if real:
                    x, info = pnl.loc[idx], {"onset": None, "recover_at": None, "healthy": None, "window": None}
                else:
                    x, info = make_scenario(scen, cal.base.x, idx, sd)
                hm = pd.Series(info["healthy"], index=idx) if info["healthy"] is not None else None
                for sys_ in SYSTEMS:
                    audit = AuditLog() if (sys_ == "driftguard" and real) else None
                    a = run_system(sys_, x, mkt, regimes, cal, audit)
                    m, eq = metrics(x, a, info["onset"], hm, info["recover_at"])
                    if real:
                        w = ("2024-08-01", "2024-08-20") if scen == "shock_aug2024" else ("2026-11-25", "2026-12-11")
                        win = (a.shift(1).fillna(1.0) * x).loc[w[0]:w[1]]
                        m["shock_window_return"] = float(np.prod(1 + win) - 1)
                    if sys_ == "driftguard":
                        sc, hit = score_cuts(a, x)
                        m["cuts"], m["cut_hit_rate"] = len(sc), hit
                        if real:
                            sc.assign(strategy=strat, scenario=scen)
                            cut_scores.append(sc.assign(strategy=strat, scenario=scen))
                    if audit is not None:
                        audit.fill_outcomes(x)
                        for r in audit.rows:
                            r["strategy"], r["scenario"] = strat, scen
                        audit.write(audit_path)
                    rows.append({"strategy": strat, "scenario": scen, "system": sys_, "seed": sd, **m})
                    if sd == 0:
                        curves[(strat, scen, sys_)] = (eq, a, info["window"], idx)
            print(f"  done {strat} / {scen}", flush=True)

    raw = pd.DataFrame(rows)
    raw.to_csv(os.path.join(OUT, "results_by_seed.csv"), index=False)
    agg = raw.drop(columns="seed").groupby(["strategy", "scenario", "system"], sort=False).mean(numeric_only=True)
    agg.to_csv(os.path.join(OUT, "results.csv"))
    if cut_scores:
        pd.concat(cut_scores).to_csv(os.path.join(OUT, "cut_scores_real.csv"), index=False)
    plot(curves, scen_defs)
    write_md(agg, cals)
    print(agg.round(3).to_string())


def plot(curves, scen_defs):
    colors = {"none": "#888888", "trailing15": "#3b82f6", "ma50": "#a855f7", "driftguard": "#fd7d02"}
    for scen, _ in scen_defs:
        fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=False)
        for ax, strat in zip(axes, ["short_straddle", "trend"]):
            for sys_ in SYSTEMS:
                eq, a, win, idx = curves[(strat, scen, sys_)]
                ax.plot(eq.index, eq.values, color=colors[sys_], lw=2 if sys_ == "driftguard" else 1.2, label=sys_)
            eq, a, win, idx = curves[(strat, scen, "driftguard")]
            ax2 = ax.twinx()
            ax2.fill_between(a.index, 0, a.values, step="post", color="#fd7d02", alpha=0.10)
            ax2.set_ylim(0, 3)
            ax2.set_yticks([0, 0.4, 0.7, 1.0])
            ax2.set_ylabel("DriftGuard alloc", fontsize=8)
            if win:
                ax.axvspan(idx[win[0]], idx[min(win[1], len(idx)) - 1], color="red", alpha=0.08, label="injected problem")
            ax.set_title(f"{strat} · {scen}{' (seed 0)' if not scen.startswith('shock') else ' (real data)'}", fontsize=10)
            ax.set_ylabel("equity")
            ax.legend(fontsize=8, loc="upper left")
            ax.grid(alpha=0.2)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, f"scenario_{scen}.png"), dpi=110)
        plt.close(fig)


def write_md(agg, cals):
    f = lambda v, p=False: "—" if pd.isna(v) else (f"{v*100:.1f}%" if p else f"{v:.2f}")
    L = ["# DriftGuard validation results", "",
         "Calibration only uses data before the cut-off (2025-01-01; 2024-07-01 for shock_aug2024). "
         "Synthetic scenarios: mean over 5 seeds (0-4). Real scenarios: one run on actual strategy PnL. "
         "Allocation decided at close t applies to the trade opened at t.", "",
         "Columns: max drawdown, net return, Sharpe, Sortino (annualised, 365 d), average allocation, "
         "detection delay (days after the injected problem starts until the system first cuts), false alarms "
         "(cuts started while the strategy was healthy), missed recovery (PnL forgone after the problem ended, "
         "+ = forgone gain), days back to 100%, shock-window return (real scenarios), DriftGuard cut hit rate "
         "(share of cuts that saved money vs the twin over the next 30 days).", ""]
    for strat in ["short_straddle", "trend"]:
        L += [f"## {strat}", "",
              "| scenario | system | maxDD | net ret | Sharpe | Sortino | avg alloc | detect delay | false alarms | missed recov. | days to 100% | shock window | cut hit rate |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        sub = agg.xs(strat, level="strategy")
        for (scen, sys_), r in sub.iterrows():
            L.append(f"| {scen} | {'**driftguard**' if sys_=='driftguard' else sys_} | {f(r.max_dd,1)} | {f(r.net_return,1)} | {f(r.sharpe)} | "
                     f"{f(r.sortino)} | {f(r.avg_alloc,1)} | {f(r.get('detect_delay'))} | {f(r.get('false_alarms'))} | "
                     f"{f(r.get('missed_recovery'),1)} | {f(r.get('days_to_full'))} | {f(r.get('shock_window_return'),1)} | {f(r.get('cut_hit_rate'),1)} |")
        L.append("")
    L += ["## Calibration", ""]
    for (strat, cutoff), c in cals.items():
        L.append(f"- {strat}, before {cutoff}: baseline {c.base.n} days, mean {c.base.mu*100:.3f}%/day, sd {c.base.sd*100:.2f}%; "
                 f"CUSUM h={c.cusum_h:.2f}; edge ref p={c.p_ref:.2f}, re-entry bar={c.reentry_edge:.2f}; risk thresholds WATCH/HIGH/CRIT = {', '.join(f'{t:.3f}' for t in c.thresholds)}; "
                 f"regime edge p = " + ", ".join(f"{k}: {v['p_edge']:.2f}" for k, v in c.regime_fit.table.items()))
    L.append("")
    with open(os.path.join(OUT, "results.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))


if __name__ == "__main__":
    main()

