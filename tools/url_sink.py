"""Tiny local helper: receives presigned Delta trade-history URLs from the browser
and downloads them into data/delta_trades. Runs on 127.0.0.1 only."""
import os, sys, threading, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "delta_trades")
os.makedirs(OUT, exist_ok=True)


def fetch(url):
    name = url.split("?")[0].rsplit("/", 1)[-1]
    path = os.path.join(OUT, name)
    try:
        urllib.request.urlretrieve(url, path)
        print(f"ok {name} {os.path.getsize(path)} bytes", flush=True)
    except Exception as e:
        print(f"fail {name}: {e}", flush=True)


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        urls = [u.strip() for u in body.splitlines() if u.strip().startswith("https://s3.")]
        self.send_response(200); self._cors(); self.end_headers()
        self.wfile.write(f"got {len(urls)}".encode())
        for u in urls:
            threading.Thread(target=fetch, args=(u,)).start()


HTTPServer(("127.0.0.1", 8765), H).serve_forever()
