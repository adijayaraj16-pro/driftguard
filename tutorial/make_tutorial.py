"""
Builds tutorial/DriftGuard_Tutorial.mp4: a narrated, captioned screen recording of the dashboard.
Needs the dashboard running at http://127.0.0.1:8501 (START_DEMO.bat). Windows only (voice = Windows SAPI).
Usage: .venv\\Scripts\\python.exe tutorial\\make_tutorial.py
"""
import json
import subprocess
import sys
import time
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
AUD = HERE / "audio"
VID = HERE / "raw"
URL = "http://127.0.0.1:8501/"
W, H = 1600, 900
RATE = 22050

SCENES = [
    ("intro", "DriftGuard tutorial",
     "Welcome to the DriftGuard tutorial. DriftGuard is a risk coach for algo traders on Delta Exchange. "
     "It checks a strategy before you trade it, stress tests it on real crashes, watches it while it runs, "
     "and tells you when to cut risk. It never places orders. You always decide."),
    ("layout", "The screen",
     "On the left is the sidebar with settings. The orange banner at the top is on every screen: advice only, "
     "DriftGuard never places orders. The first tab, the 8-step flow, is what we present. Every number carries a badge: "
     "real, paper, simulated or estimate, so judges always know where a number comes from."),
    ("step1", "Step 1 · Build",
     "Step one: build the strategy. Pick a preset and press Load preset. We load a risky one on purpose: "
     "an EMA trend strategy at ten times leverage with no stop loss. Every dial here can be changed by hand."),
    ("step2", "Step 2 · Dial feedback",
     "Step two: dial feedback. DriftGuard explains each dial in plain words, with the formula behind it. "
     "Below that is the pre-flight check. Here it warns that liquidation comes before the stop, and how much of the "
     "account one trade can lose. Warnings never block you. They inform you."),
    ("step3", "Step 3 · Passport",
     "Step three: the Strategy Passport. Press Create Passport. DriftGuard runs the strategy on ninety days of real "
     "Delta prices and records what normal looks like: the market type it was built for, trades per day, win rate, "
     "average win and loss, and how much fees eat. Drift is measured against this."),
    ("step4", "Step 4 · Crash stress test",
     "Step four: the crash stress test. Press Run. DriftGuard scans Delta's own trade data from April 2024 to December "
     "2026, finds the four most violent weeks, and replays the strategy through each one, checking liquidation candle "
     "by candle. You get a Strength Score out of one hundred, with the formula shown. Remember to say: stress test, "
     "not a prediction."),
    ("step5", "Step 5 · Live paper run",
     "Step five: the live paper run. These are pretend trades on real Delta prices. Nothing is sent to Delta. "
     "Choose how many days to replay, then press Start, or Jump to end to finish instantly. You see the equity curve "
     "and every trade with its fees and funding."),
    ("step6", "Step 6 · Drift watch",
     "Step six: drift watch. With twenty or more paper trades, DriftGuard compares them to the Passport. "
     "Normal losing streaks are ignored. To show a strategy breaking, switch on the simulated drift scenario. "
     "The state moves from healthy to watch to alert, and DriftGuard names which dial is being hurt."),
    ("step7", "Step 7 · Explain why",
     "Step seven: explain why. Every loss is split into market move, slippage, fees and funding. "
     "The parts add up exactly to the loss. The sentence is written from code-computed numbers, "
     "and Show the numbers proves it."),
    ("step8", "Step 8 · Advice",
     "Step eight: advice. DriftGuard suggests a size: one hundred, seventy or forty percent, and a rule for "
     "returning to full size. The trader chooses. Type a reason and press a button. The choice is only logged. "
     "Nothing is executed."),
    ("options", "Bonus · Options on Delta's live chain",
     "Bonus: options. Load the short strangle preset and open step two. DriftGuard finds the real contracts on "
     "Delta's live option chain, with real prices and implied volatility, and shows what a ten or twenty percent "
     "move would cost compared with the premium collected."),
    ("judge", "Judge tests tab",
     "Now the Judge tests tab. Part A lists ten live scenarios, each with a button that loads the right setup. "
     "Part B runs all one hundred and one automated tests live, in about twenty seconds. "
     "Read the headline checks out loud: no order code exists, secrets never leak, the maths is exact."),
    ("offline", "No internet? Flow demo",
     "If the internet fails on stage, switch on Flow demo in the sidebar. All eight steps run from cached Delta data, "
     "the same way every time. Just press Skip to next."),
    ("outro", "How to present",
     "Suggested order for the judges: run the automated tests first. Then show the danger warning, the crash stress "
     "test, the faster timeframe scenario, options, and the offline demo. About three minutes. Good luck, team."),
]


# ------------------------------------------------------------------ voice
def make_voice():
    AUD.mkdir(exist_ok=True)
    jobs = [{"text": t, "out": str(AUD / f"{i:02d}_{sid}.wav")} for i, (sid, _, t) in enumerate(SCENES)]
    (AUD / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
    ps = (AUD / "tts.ps1")
    ps.write_text(
        "Add-Type -AssemblyName System.Speech\n"
        f"$jobs = Get-Content -Raw -Encoding UTF8 '{AUD / 'jobs.json'}' | ConvertFrom-Json\n"
        "foreach ($j in $jobs) {\n"
        "  $s = New-Object System.Speech.Synthesis.SpeechSynthesizer\n"
        "  try { $s.SelectVoice('Microsoft Zira Desktop') } catch {}\n"
        "  $s.Rate = 1\n"
        f"  $fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo({RATE}, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)\n"
        "  $s.SetOutputToWaveFile($j.out, $fmt)\n"
        "  $s.Speak($j.text)\n"
        "  $s.Dispose()\n"
        "}\n", encoding="utf-8")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps)], check=True)
    durs = []
    for j in jobs:
        with wave.open(j["out"]) as w:
            durs.append(w.getnframes() / w.getframerate())
    return [j["out"] for j in jobs], durs


# ------------------------------------------------------------------ overlay
OVERLAY_JS = """
(() => {
  if (document.getElementById('tut-cap')) return;
  const cap = document.createElement('div'); cap.id = 'tut-cap';
  cap.style.cssText = 'position:fixed;left:50%;bottom:22px;transform:translateX(-50%);width:78%;z-index:999999;' +
    'background:rgba(8,12,24,.92);border:1px solid #fd7d02;border-radius:14px;padding:12px 20px;color:#f1f5f9;' +
    'font:500 19px/1.4 Segoe UI,sans-serif;box-shadow:0 8px 30px rgba(0,0,0,.5);pointer-events:none';
  cap.innerHTML = '<div id="tut-title" style="color:#fd7d02;font-weight:800;font-size:15px;letter-spacing:.05em;' +
    'text-transform:uppercase;margin-bottom:4px"></div><div id="tut-text"></div>';
  document.body.appendChild(cap);
  const cur = document.createElement('div'); cur.id = 'tut-cur';
  cur.style.cssText = 'position:fixed;width:22px;height:22px;border-radius:50%;background:rgba(253,125,2,.55);' +
    'border:2px solid #fff;z-index:1000000;pointer-events:none;transform:translate(-50%,-50%);left:-50px;top:-50px;' +
    'transition:left .25s,top .25s';
  document.body.appendChild(cur);
  document.addEventListener('mousemove', e => { cur.style.left = e.clientX + 'px'; cur.style.top = e.clientY + 'px'; }, true);
  document.addEventListener('mousedown', () => { cur.style.background = 'rgba(253,125,2,.95)'; }, true);
  document.addEventListener('mouseup', () => { cur.style.background = 'rgba(253,125,2,.55)'; }, true);
  const card = document.createElement('div'); card.id = 'tut-card';
  card.style.cssText = 'position:fixed;inset:0;z-index:999998;display:none;align-items:center;justify-content:center;' +
    'flex-direction:column;background:radial-gradient(circle at 30% 20%,#1e293b,#020617);color:#f8fafc;' +
    'font-family:Segoe UI,sans-serif;text-align:center';
  document.body.appendChild(card);
})();
"""


def caption(pg, title, text):
    pg.evaluate(OVERLAY_JS)
    pg.evaluate("([t, x]) => { document.getElementById('tut-title').textContent = t;"
                " document.getElementById('tut-text').textContent = x; }", [title, text])


def card(pg, html):
    pg.evaluate(OVERLAY_JS)
    if html is None:
        pg.evaluate("document.getElementById('tut-card').style.display='none'")
    else:
        pg.evaluate("h => { const c = document.getElementById('tut-card'); c.innerHTML = h; c.style.display='flex'; }", html)


# ------------------------------------------------------------------ streamlit helpers
def settle(pg, t=1.2):
    pg.wait_for_timeout(int(t * 1000))
    for _ in range(60):
        if pg.locator("[data-testid=stStatusWidget]").count() == 0:
            break
        pg.wait_for_timeout(250)
    pg.wait_for_timeout(300)


def click(pg, loc, t=1.2):
    loc.scroll_into_view_if_needed()
    box = loc.bounding_box()
    if box:
        pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=12)
        pg.wait_for_timeout(250)
    loc.click()
    settle(pg, t)


def btn(pg, name, exact=False):
    return pg.get_by_role("button", name=name, exact=exact).first


def select(pg, label, option):
    click(pg, pg.locator("[data-testid=stSelectbox]").filter(has_text=label).first, 0.6)
    click(pg, pg.get_by_role("option", name=option, exact=True).first, 1.5)


def show(pg, text, block="center"):
    loc = pg.get_by_text(text, exact=False).first
    loc.evaluate(f"e => e.scrollIntoView({{behavior: 'smooth', block: '{block}'}})")
    pg.wait_for_timeout(900)
    box = loc.bounding_box()
    if box:
        pg.mouse.move(box["x"] + min(box["width"], 300) / 2, box["y"] + box["height"] / 2, steps=15)


def scroll(pg, dy, pause=900):
    pg.evaluate(f"document.querySelector('[data-testid=stMain]').scrollBy({{top: {dy}, behavior: 'smooth'}})")
    pg.wait_for_timeout(pause)


def top(pg):
    pg.evaluate("document.querySelector('[data-testid=stMain]').scrollTo({top: 0, behavior: 'smooth'})")
    pg.wait_for_timeout(700)


def nav(pg, n):
    top(pg)
    click(pg, pg.locator("[data-testid=stTab]").first, 0.5) if pg.locator("[data-testid=stTab]").count() else None
    import re
    click(pg, pg.locator("[data-testid=stMain] button").filter(has_text=re.compile(rf"^\W*{n} [A-Z]")).first, 1.5)


# ------------------------------------------------------------------ scenes
def act(pg, sid):
    if sid == "intro":
        card(pg, "<div style='font-size:72px;font-weight:900'>Drift<span style='color:#fd7d02'>Guard</span></div>"
                 "<div style='font-size:28px;margin-top:10px;color:#cbd5e1'>How to use and present our bot</div>"
                 "<div style='font-size:18px;margin-top:28px;color:#94a3b8'>Delta Exchange × Techfest IIT Bombay · "
                 "Algo Trading Innovation Challenge</div>")
    elif sid == "layout":
        card(pg, None)
        pg.mouse.move(150, 400, steps=10); pg.wait_for_timeout(1500)
        show(pg, "Advice only. DriftGuard never places orders"); pg.wait_for_timeout(1500)
        pg.mouse.move(560, 205, steps=12)
    elif sid == "step1":
        select(pg, "Preset", "Demo: EMA trend, 10x, no stop")
        click(pg, btn(pg, "Load preset"), 2)
        show(pg, "Leverage (1-")
        pg.wait_for_timeout(800)
        show(pg, "Stop-loss %")
    elif sid == "step2":
        click(pg, btn(pg, "Next ▶"), 2)
        top(pg); pg.wait_for_timeout(1500)
        show(pg, "Pre-flight check", "start")
    elif sid == "step3":
        click(pg, btn(pg, "Next ▶"), 1.5)
        click(pg, btn(pg, "Create Passport"), 4)
        show(pg, "Built for")
    elif sid == "step4":
        click(pg, btn(pg, "Next ▶"), 1.5)
        click(pg, btn(pg, "Run crash stress test"), 4)
        show(pg, "Strength Score", "start"); pg.wait_for_timeout(3500)
        scroll(pg, 420, 3500); scroll(pg, 450, 3000)
    elif sid == "step5":
        click(pg, btn(pg, "Next ▶"), 1.5)
        top(pg)
        box = pg.locator("[data-testid=stSlider]").filter(has_text="Replay the last").first
        bb = box.bounding_box()
        if bb:
            pg.mouse.move(bb["x"] + bb["width"] * 0.9, bb["y"] + bb["height"] * 0.7, steps=12)
        box.get_by_role("slider").first.focus()
        pg.keyboard.press("End"); settle(pg, 1.5)
        click(pg, btn(pg, "Jump to end"), 4)
        scroll(pg, 300, 2500)
    elif sid == "step6":
        click(pg, btn(pg, "Next ▶"), 2.5)
        top(pg); pg.wait_for_timeout(2500)
        click(pg, pg.get_by_text("Use the SIMULATED drift scenario").first, 3)
        show(pg, "Which dial is being hurt"); pg.wait_for_timeout(2500)
        scroll(pg, 450, 2000)
    elif sid == "step7":
        click(pg, btn(pg, "Next ▶"), 2.5)
        top(pg); pg.wait_for_timeout(1500)
        scroll(pg, 350, 1500)
        click(pg, pg.get_by_text("Show the numbers").first, 1.5)
    elif sid == "step8":
        click(pg, btn(pg, "Next ▶"), 2.5)
        top(pg); pg.wait_for_timeout(2500)
        inp = pg.get_by_placeholder("e.g. market too wild this week").first
        click(pg, inp, 0.3)
        inp.type("market too wild this week", delay=60)
        pg.keyboard.press("Enter"); settle(pg, 1)
        click(pg, btn(pg, "Reduce size"), 2)
        show(pg, "Choice log")
    elif sid == "options":
        nav(pg, 1)
        select(pg, "Preset", "Short strangle (unhedged)")
        click(pg, btn(pg, "Load preset"), 2)
        click(pg, btn(pg, "Next ▶"), 3)
        show(pg, "Your options legs on Delta", "start"); pg.wait_for_timeout(3000)
        scroll(pg, 300, 2000)
    elif sid == "judge":
        top(pg)
        click(pg, pg.get_by_role("tab", name="🧪 Judge tests"), 2)
        scroll(pg, 500, 1800); scroll(pg, 600, 1500)
        click(pg, btn(pg, "Run all automated tests now"), 1)
        pg.wait_for_selector("text=Headline checks", timeout=240000)
        settle(pg, 1)
        show(pg, "Headline checks", "start")
    elif sid == "offline":
        top(pg)
        click(pg, pg.get_by_text("Backup: Flow demo (8 steps, offline)").first, 6)
        top(pg)
        for _ in range(3):
            click(pg, btn(pg, "Skip to next"), 3)
            top(pg)
    elif sid == "outro":
        card(pg, "<div style='font-size:44px;font-weight:900;margin-bottom:24px'>How to present</div>"
                 "<div style='font-size:26px;line-height:1.8;color:#e2e8f0;text-align:left'>"
                 "1. 🧪 Judge tests → Run all automated tests (20 s)<br>2. Danger warning (step 2)<br>"
                 "3. Crash stress test (step 4)<br>4. Faster timeframe = riskier (15m)<br>"
                 "5. Options on Delta's live chain<br>6. Offline Flow demo</div>"
                 "<div style='font-size:20px;margin-top:30px;color:#fd7d02'>Advice only · never places orders · "
                 "every number labelled</div>")


def record(durs):
    VID.mkdir(exist_ok=True)
    for f in VID.glob("*.webm"):
        f.unlink()
    starts = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        ctx = b.new_context(viewport={"width": W, "height": H}, record_video_dir=str(VID),
                            record_video_size={"width": W, "height": H})
        pg = ctx.new_page()
        t0 = time.monotonic()
        pg.goto(URL, wait_until="networkidle")
        pg.wait_for_timeout(9000)
        pg.evaluate(OVERLAY_JS)
        card(pg, "<div style='font-size:60px;font-weight:900'>Drift<span style='color:#fd7d02'>Guard</span></div>")
        for (sid, title, text), d in zip(SCENES, durs):
            s = time.monotonic() - t0
            starts.append(s)
            caption(pg, title, text)
            act(pg, sid)
            caption(pg, title, text)
            left = d + 0.8 - (time.monotonic() - t0 - s)
            if left > 0:
                pg.wait_for_timeout(int(left * 1000))
            print(f"{sid:8s} start {s:6.1f}s  voice {d:5.1f}s  took {time.monotonic() - t0 - s:5.1f}s", flush=True)
        total = time.monotonic() - t0
        ctx.close()
        b.close()
    return starts, total, next(VID.glob("*.webm"))


def mix(wavs, starts, total):
    n = int((total + 1) * RATE)
    track = np.zeros(n, dtype=np.float32)
    for f, s in zip(wavs, starts):
        with wave.open(f) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
        i = int((s + 0.3) * RATE)
        track[i:i + len(a)] += a[: max(0, n - i)]
    out = AUD / "voice.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(np.clip(track, -32768, 32767).astype(np.int16).tobytes())
    return out


def main():
    wavs, durs = make_voice()
    print("voice total", round(sum(durs)), "s", flush=True)
    starts, total, webm = record(durs)
    voice = mix(wavs, starts, total)
    out = HERE / "DriftGuard_Tutorial.mp4"
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-i", str(webm), "-i", str(voice),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", "-r", "25",
                    "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("wrote", out, round(out.stat().st_size / 1e6, 1), "MB", flush=True)


if __name__ == "__main__":
    sys.exit(main())
