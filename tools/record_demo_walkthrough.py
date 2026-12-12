"""Headless screen recording of the full DriftGuard walkthrough -> demo_video/driftguard_walkthrough.mp4 (no windows on screen)."""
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
tmp = os.path.join(OUT, "_raw_walk")
shutil.rmtree(tmp, ignore_errors=True)

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    ctx = b.new_context(viewport={"width": 1600, "height": 900}, record_video_dir=tmp,
                        record_video_size={"width": 1600, "height": 900})
    pg = ctx.new_page()
    t_load = time.time()
    pg.goto(URL)
    pg.get_by_text("Three questions DriftGuard answers").wait_for(timeout=90000)
    pg.wait_for_timeout(2500)
    t_start = time.time() - t_load              # trim the loading part later
    pg.mouse.move(900, 500)
    pg.wait_for_timeout(4000)
    pg.mouse.wheel(0, 400); pg.wait_for_timeout(2500); pg.mouse.wheel(0, -400); pg.wait_for_timeout(800)
    for tab in ("Market", "Signals & Fill Check", "Strategy health", "Regime Matcher", "Loss Explainer", "Paper allocation"):
        pg.get_by_role("tab", name=tab).click()
        pg.wait_for_timeout(1800)
        pg.mouse.wheel(0, 450); pg.wait_for_timeout(1800); pg.mouse.wheel(0, -450); pg.wait_for_timeout(500)
    pg.get_by_text("Demo mode (guided story").click()
    for step in range(8):
        pg.locator(".dg-say").wait_for(timeout=60000)
        pg.wait_for_timeout(4500)
        pg.mouse.wheel(0, 350); pg.wait_for_timeout(2000); pg.mouse.wheel(0, -350); pg.wait_for_timeout(700)
        if step < 7:
            pg.get_by_role("button", name="Next step ▶").click()
            pg.wait_for_timeout(1200)
    pg.wait_for_timeout(1500)
    ctx.close(); b.close()

raw = glob.glob(os.path.join(tmp, "*.webm"))[0]
ff = imageio_ffmpeg.get_ffmpeg_exe()
mp4 = os.path.join(OUT, "driftguard_walkthrough.mp4")
subprocess.run([ff, "-y", "-ss", f"{max(0.0, t_start - 0.5):.2f}", "-i", raw, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-preset", "medium", "-crf", "24", "-movflags", "+faststart", "-an", mp4], check=True, capture_output=True)
shutil.rmtree(tmp, ignore_errors=True)
info = subprocess.run([ff, "-i", mp4], capture_output=True, text=True).stderr.split("Duration: ")[1].split(",")[0]
print("saved", mp4, round(os.path.getsize(mp4) / 1e6, 1), "MB, duration", info)
