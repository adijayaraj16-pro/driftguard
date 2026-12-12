"""Headless screenshots of every Demo-mode step and every tab -> E:\\DRIFTGUARD\\demo_screens (no windows on screen)."""
import os
import time

from playwright.sync_api import sync_playwright

OUT = r"E:\DRIFTGUARD\demo_screens"
URL = "http://127.0.0.1:8501"
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    for _ in range(60):
        try:
            pg.goto(URL, timeout=5000)
            break
        except Exception:
            time.sleep(1)
    pg.get_by_text("Three questions DriftGuard answers").wait_for(timeout=90000)
    pg.wait_for_timeout(2500)
    tabs = pg.get_by_role("tab")
    for k in range(tabs.count()):
        name = tabs.nth(k).inner_text().strip()
        tabs.nth(k).click()
        pg.wait_for_timeout(2500)
        pg.screenshot(path=os.path.join(OUT, f"tab_{k + 1}_{''.join(c for c in name if c.isalnum() or c == ' ').strip().replace(' ', '_')}.png"),
                      full_page=True)
    pg.get_by_text("Demo mode (guided story").click()
    for step in range(8):
        pg.locator(".dg-say").wait_for(timeout=60000)
        pg.wait_for_timeout(3000)
        pg.screenshot(path=os.path.join(OUT, f"demo_step_{step + 1}.png"), full_page=True)
        if step < 7:
            pg.get_by_role("button", name="Next step ▶").click()
            pg.wait_for_timeout(1500)
    errs = pg.locator("[data-testid=stException]").count()
    print("exceptions on page:", errs)
    b.close()
print(sorted(os.listdir(OUT)))
