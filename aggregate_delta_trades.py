"""
Turn Delta Exchange tick-trade files (data/delta_trades/*.csv.zip) into daily
microstructure features: data/delta_features_daily.csv

Reads each zip directly in chunks (nothing is extracted to disk).
Raw columns: product_symbol, price, size, timestamp, buyer_role
(buyer_role = taker means the buyer crossed the spread, i.e. an aggressive buy).

Daily features:
  open/high/low/close, trades, contracts      basic activity
  taker_buy_ratio                             share of contracts bought aggressively (order-flow imbalance)
  rv_5m                                       annualised realised vol from 5-minute closes
  avg_trade_size                              contracts per trade
  big_trade_share                             share of contracts in trades >= BIG contracts (whale activity)

Usage:  python aggregate_delta_trades.py          (skips months already in the output)
        python aggregate_delta_trades.py --redo   (rebuild everything)
"""
import argparse
import glob
import os
import zipfile

import numpy as np
import pandas as pd

SRC = os.path.join("data", "delta_trades")
OUT = os.path.join("data", "delta_features_daily.csv")
CACHE = os.path.join("data", "delta_trades_monthly_cache")
BIG = 1000          # contracts (BTCUSD contract = 0.001 BTC, so 1000 = 1 BTC)
CHUNK = 2_000_000


def month_from_zip(path):
    sums, firsts, lasts, highs, lows, c5 = [], [], [], [], [], []
    with zipfile.ZipFile(path) as z:
        with z.open(z.namelist()[0]) as fh:
            for df in pd.read_csv(fh, usecols=["price", "size", "timestamp", "buyer_role"],
                                  chunksize=CHUNK):
                ts = pd.to_datetime(df["timestamp"], format="ISO8601", utc=True)
                df = pd.DataFrame({"price": df["price"].astype(float).values,
                                   "size": df["size"].astype(float).values,
                                   "taker_buy": np.where(df["buyer_role"].values == "taker",
                                                         df["size"].values, 0.0),
                                   "big": np.where(df["size"].values >= BIG, df["size"].values, 0.0)},
                                  index=ts).sort_index()
                day = df.index.floor("D")
                g = df.groupby(day)
                sums.append(g[["size", "taker_buy", "big"]].sum().assign(trades=g.size()))
                firsts.append(g["price"].first()); lasts.append(g["price"].last())
                highs.append(g["price"].max()); lows.append(g["price"].min())
                c5.append(df["price"].groupby(df.index.floor("5min")).last())
    s = pd.concat(sums).groupby(level=0).sum()
    d = pd.DataFrame({
        "open": pd.concat(firsts).groupby(level=0).first(),
        "high": pd.concat(highs).groupby(level=0).max(),
        "low": pd.concat(lows).groupby(level=0).min(),
        "close": pd.concat(lasts).groupby(level=0).last(),
        "trades": s["trades"], "contracts": s["size"],
    })
    p5 = pd.concat(c5).groupby(level=0).last().sort_index()
    p5 = p5.reindex(pd.date_range(p5.index[0], p5.index[-1], freq="5min")).ffill()
    r5 = np.log(p5).diff()
    d["rv_5m"] = (r5 ** 2).groupby(r5.index.floor("D")).sum().pow(0.5) * np.sqrt(365)
    d["taker_buy_ratio"] = s["taker_buy"] / s["size"]
    d["avg_trade_size"] = s["size"] / s["trades"]
    d["big_trade_share"] = s["big"] / s["size"]
    return d.dropna(subset=["close"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()
    os.makedirs(CACHE, exist_ok=True)
    files = sorted(glob.glob(os.path.join(SRC, "futures-trades-*BTCUSD*.csv.zip")))
    if not files:
        raise SystemExit(f"No files in {SRC}")
    parts = []
    for f in files:
        cache = os.path.join(CACHE, os.path.basename(f).replace(".csv.zip", ".csv"))
        if os.path.exists(cache) and not args.redo:
            parts.append(pd.read_csv(cache, index_col=0, parse_dates=True))
            continue
        print("reading", os.path.basename(f), "...", flush=True)
        try:
            d = month_from_zip(f)
        except Exception as e:
            print(f"  FAILED: {e}")
            continue
        d.to_csv(cache)
        print(f"  {len(d)} days, {d.index[0].date()} to {d.index[-1].date()}, {int(d['trades'].sum()):,} trades")
        parts.append(d)
    out = pd.concat(parts).sort_index()
    out = out[~out.index.duplicated(keep="last")]
    out.to_csv(OUT)
    print(f"Saved {len(out)} days ({out.index[0].date()} to {out.index[-1].date()}) to {OUT}")


if __name__ == "__main__":
    main()
