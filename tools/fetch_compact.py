"""Rebuild presigned S3 URLs from a compact listing (stdin) and download them in parallel.
Format:  TOK <id> <credential> <security-token>   then   <file> <amz-date> <tok-id> <signature>"""
import os, sys
from urllib.parse import urlencode, quote
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BASE = "https://s3.ap-northeast-1.amazonaws.com/prod-ind-trade-history-new/"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tok_cache.txt")  # short-lived S3 session tokens
toks, items = {}, []
lines = sys.stdin.read().splitlines()
if os.path.exists(CACHE):
    lines = open(CACHE).read().splitlines() + lines
with open(CACHE, "a") as fh:
    fh.writelines(l + "\n" for l in lines if l.startswith("TOK ") and l not in open(CACHE).read())
for line in lines:
    p = line.split()
    if not p:
        continue
    if p[0] == "TOK":
        toks[p[1]] = (p[2], p[3])
    elif len(p) == 4:
        items.append(p)

urls = []
for name, date, tid, sig in items:
    cred, tok = toks[tid]
    q = [("X-Amz-Algorithm", "AWS4-HMAC-SHA256"), ("X-Amz-Credential", cred), ("X-Amz-Date", date),
         ("X-Amz-Expires", "300"), ("X-Amz-Security-Token", tok), ("X-Amz-SignedHeaders", "host"),
         ("X-Amz-Signature", sig)]
    urls.append(BASE + name + "?" + urlencode(q, quote_via=quote, safe=""))

import requests  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "delta_trades")
os.makedirs(OUT, exist_ok=True)


def get(url):
    name = url.split("?")[0].rsplit("/", 1)[-1]
    path = os.path.join(OUT, name)
    if os.path.exists(path):
        print("skip", name, flush=True); return
    part = path + ".part"
    for attempt in range(6):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        try:
            # presigned URL is checked when each request starts; a resume after expiry fails with 403
            r = requests.get(url, timeout=(20, 120), stream=True,
                             headers={"Range": f"bytes={have}-"} if have else {})
            if r.status_code == 416:            # already complete
                break
            if r.status_code not in (200, 206):
                print("FAIL", name, r.status_code, flush=True); return
            with open(part, "ab" if r.status_code == 206 else "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
            break
        except Exception as e:
            print(f"retry {name} after {type(e).__name__} ({have} bytes so far)", flush=True)
    else:
        print("GAVE UP", name, flush=True); return
    os.replace(part, path)
    print("saved", name, os.path.getsize(path), "bytes", flush=True)


with ThreadPoolExecutor(max(1, len(urls))) as ex:
    list(ex.map(get, urls))
