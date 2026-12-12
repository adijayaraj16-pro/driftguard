"""
Delta Trade Data dumps (data/delta_trades/*.csv.zip, Git LFS) -> hourly OHLCV candles.

Streams each zip in chunks (never loads a whole month), writes one small CSV per month to
data/cache/hourly_months/, then concatenates to data/cache/candles_1h_trade_data.csv.
Idempotent and resumable: months already built are skipped (use --redo to rebuild).
Git LFS pointer files (not downloaded) are reported and skipped.
"""
import argparse
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "delta_trades"
MONTHS = ROOT / "data" / "cache" / "hourly_months"
OUT = ROOT / "data" / "cache" / "candles_1h_trade_data.csv"
CHUNK = 2_000_000
SCHEMA_VERSION = 1


def is_lfs_pointer(p: Path) -> bool:
    try:
        if p.stat().st_size > 1024:
            return False
        return p.read_bytes()[:40].startswith(b"version https://git-lfs")
    except OSError:
        return False


def month_candles(path: Path) -> pd.DataFrame:
    parts = []
    with zipfile.ZipFile(path) as z, z.open(z.namelist()[0]) as fh:
        for df in pd.read_csv(fh, usecols=["price", "size", "timestamp"], chunksize=CHUNK):
            ts = pd.to_datetime(df["timestamp"], format="ISO8601", utc=True)
            df = df.assign(t=ts.dt.floor("h"), ts=ts).sort_values("ts")
            g = df.groupby("t")
            parts.append(pd.DataFrame({"open": g["price"].first(), "high": g["price"].max(), "low": g["price"].min(),
                                       "close": g["price"].last(), "volume": g["size"].sum(),
                                       "first_ts": g["ts"].min(), "last_ts": g["ts"].max()}))
    d = pd.concat(parts).reset_index().sort_values(["t", "first_ts"])
    g = d.groupby("t")   # merge hours split across chunks
    out = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                        "close": g["close"].last(), "volume": g["volume"].sum()}).reset_index()
    return out.rename(columns={"t": "time"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    MONTHS.mkdir(parents=True, exist_ok=True)
    zips = sorted(SRC.glob("*.csv.zip"))
    pointers = [z.name for z in zips if is_lfs_pointer(z)]
    if pointers:
        print(f"{len(pointers)} file(s) are Git LFS pointers (not downloaded). Run: git lfs pull")
    for z in zips:
        if z.name in pointers:
            continue
        out = MONTHS / z.name.replace(".csv.zip", ".1h.csv")
        if out.exists() and not a.redo:
            continue
        print("building", z.name, flush=True)
        month_candles(z).to_csv(out, index=False)
    frames = [pd.read_csv(f) for f in sorted(MONTHS.glob("*.1h.csv"))]
    if not frames:
        print("no candles built"); return 1
    allc = pd.concat(frames).drop_duplicates("time").sort_values("time")
    allc.to_csv(OUT, index=False)
    print(f"wrote {OUT} rows={len(allc)} first={allc.time.iloc[0]} last={allc.time.iloc[-1]} schema={SCHEMA_VERSION}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
