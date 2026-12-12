"""Download presigned Delta trade-history URLs (one per line on stdin) into data/delta_trades."""
import os, sys, requests
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "delta_trades")
os.makedirs(out, exist_ok=True)
from concurrent.futures import ThreadPoolExecutor


def get(url):
    name = url.split("?")[0].rsplit("/", 1)[-1]
    path = os.path.join(out, name)
    if os.path.exists(path):
        print("skip", name, flush=True); return
    r = requests.get(url, timeout=900, stream=True)  # presigned URL: checked only when the request starts
    if r.status_code != 200:
        print("FAIL", name, r.status_code, flush=True); return
    with open(path + ".part", "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
    os.replace(path + ".part", path)
    print("saved", name, os.path.getsize(path), "bytes", flush=True)


urls = [u.strip() for u in sys.stdin.read().split() if u.strip().startswith("https://")]
with ThreadPoolExecutor(max(1, len(urls))) as ex:
    list(ex.map(get, urls))
