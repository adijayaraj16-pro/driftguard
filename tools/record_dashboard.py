"""Record a ~20 s tour of the DriftGuard dashboard (headless Edge, no windows on screen) -> MP4."""
import glob
import os
import shutil
import subprocess
import time

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

OUT = r"E:\DRIFTGUARD\demo_video"
URL = "http://127.0.0.1:8501"
os.makedirs(OUT, exist_ok=True)
tmp = os.path.join(OUT, "_raw")
shutil.rmtree(tmp, ignore_errors=True)

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 810}, record_video_dir=tmp,
                        record_video_size={"width": 1440, "height": 810}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.goto(URL)
    pg.get_by_text("Last close").wait_for(timeout=60000)      # market tab loaded
    pg.locator(".js-plotly-plot .main-svg").first.wait_for(timeout=60000)   # chart drawn
    pg.wait_for_timeout(1500)
    t0 = time.time()
    pg.wait_for_timeout(3500)
    pg.mouse.move(700, 450)
    pg.mouse.wheel(0, 350); pg.wait_for_timeout(1500)
    pg.mouse.wheel(0, -350); pg.wait_for_timeout(800)
    for tab, wait in (("Demo account", 3500), ("Signals & Fill Check", 4000), ("Strategy health", 4500)):
        pg.get_by_role("tab", name=tab).click()
        pg.wait_for_timeout(1200)
        pg.mouse.wheel(0, 300); pg.wait_for_timeout(wait - 1200)
        pg.mouse.wheel(0, -300)
    pg.wait_for_timeout(500)
    print("tour seconds", round(time.time() - t0, 1))
    ctx.close(); b.close()

raw = glob.glob(os.path.join(tmp, "*.webm"))[0]
ff = imageio_ffmpeg.get_ffmpeg_exe()
# drop the loading part at the start, keep the last ~20 s
dur = float(subprocess.run([ff, "-i", raw], capture_output=True, text=True).stderr.split("Duration: ")[1].split(",")[0]
            .split(":")[-1]) + 60 * int(subprocess.run([ff, "-i", raw], capture_output=True, text=True).stderr
                                          .split("Duration: ")[1].split(",")[0].split(":")[1])
start = max(0.0, dur - 20.2)
mp4 = os.path.join(OUT, "driftguard_dashboard_demo.mp4")
subprocess.run([ff, "-y", "-ss", f"{start:.2f}", "-i", raw, "-t", "20", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-preset", "medium", "-crf", "23", "-movflags", "+faststart", "-an", mp4], check=True, capture_output=True)
shutil.rmtree(tmp, ignore_errors=True)
print("saved", mp4, round(os.path.getsize(mp4) / 1e6, 2), "MB", "raw duration", round(dur, 1))
