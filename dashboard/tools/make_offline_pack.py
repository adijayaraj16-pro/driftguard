"""Refresh everything the dashboard needs to run with NO internet, and write data/offline_pack.json.
   Run:  E:\\DRIFTGUARD\\.venv\\Scripts\\python.exe tools\\make_offline_pack.py   (from E:\\DRIFTGUARD\\dashboard)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from dg import demo, market, regime  # noqa: E402
from dg.delta_client import DeltaClient, TESTNET_BASE  # noqa: E402

DATA = os.path.join(HERE, "data")
ROOT = os.path.dirname(HERE)
os.makedirs(os.path.join(DATA, "examples"), exist_ok=True)
report = {}
for name, res, hours in (("cache_candles.json", "5m", 24), ("cache_candles_1h.json", "1h", 24 * 30)):
    md = market.fetch_candles(os.path.join(DATA, name), "BTCUSD", res, hours)
    report[name] = {"origin": md.origin, "rows": len(md.df), "fetched_utc": md.fetched_utc}
cv, note = market.contract_value(os.path.join(DATA, "cache_product.json"), "BTCUSD", DeltaClient(TESTNET_BASE))
report["cache_product.json"] = {"contract_value": cv, "note": note}
ex_path = os.path.join(DATA, "examples", "fill_check_example.json")
if not os.path.exists(ex_path):
    ex, label = demo.load_or_make_example(None, cv or demo.DEFAULT_CV)
    with open(ex_path, "w", encoding="utf-8") as f:
        json.dump(ex, f, indent=2)
with open(ex_path, encoding="utf-8") as f:
    report["examples/fill_check_example.json"] = {"data_origin": json.load(f).get("data_origin")}
report["hmm_regimes"] = {k: v["as_of"] for k, v in regime.hmm_latest(ROOT).items()}
with open(os.path.join(DATA, "offline_pack.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)
ok = all(report[k]["origin"] in ("testnet", "public", "cached") for k in ("cache_candles.json", "cache_candles_1h.json")) and cv
print(json.dumps(report, indent=2))
print("OFFLINE PACK READY" if ok else "OFFLINE PACK INCOMPLETE (see above)")
