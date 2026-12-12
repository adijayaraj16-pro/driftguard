"""Headless checks of the effects layer: normal, reduced motion, no WebGL, phone width, keyboard. Screens -> demo_screens/fx_*.png"""
import os
from playwright.sync_api import sync_playwright

OUT = r"E:\DRIFTGUARD\demo_screens"
URL = "http://127.0.0.1:8501"


def open_health(pg):
    pg.goto(URL)
    pg.get_by_text("Three questions DriftGuard answers").wait_for(timeout=90000)
    pg.wait_for_timeout(2500)


def frames_info(pg):
    out = []
    for f in pg.frames[1:]:
        try:
            out.append(f.evaluate("""() => ({kind: document.getElementById('stage')?.className,
              canvas: document.querySelectorAll('canvas').length, stat: document.querySelectorAll('.static').length})"""))
        except Exception as e:
            out.append(str(e)[:60])
    return out


with sync_playwright() as p:
    for name, args, ctx_kw in (
            ("normal", [], {}),
            ("reduced_motion", [], {"reduced_motion": "reduce"}),
            ("no_webgl", ["--disable-webgl", "--disable-3d-apis"], {}),
            ("phone", [], {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True})):
        b = p.chromium.launch(channel="msedge", headless=True, args=args)
        ctx = b.new_context(viewport=ctx_kw.pop("viewport", {"width": 1440, "height": 900}), **ctx_kw)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
        open_health(pg)
        pg.screenshot(path=os.path.join(OUT, f"fx_{name}_overview.png"))
        pg.get_by_role("tab", name="Strategy health").click()
        pg.wait_for_timeout(3000)
        pg.locator(".st-key-dg_health_card").scroll_into_view_if_needed()
        pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(OUT, f"fx_{name}_health.png"), full_page=False)
        info = frames_info(pg)
        exc = pg.locator("[data-testid=stException]").count()
        print(name, "| exceptions:", exc, "| page errors:", errs, "| frames:", info)
        if name == "normal":       # keyboard: Tab to the Play button and press Enter
            btn = pg.get_by_role("button", name="▶ Play replay")
            btn.focus()
            focused = pg.evaluate("document.activeElement.innerText")
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(4000)
            h = pg.locator("h4", has_text="closed trade").inner_text()
            print("keyboard: focused", repr(focused), "-> after Enter:", h)
            pg.get_by_role("button", name="⏸ Pause replay").press("Enter")
        b.close()
