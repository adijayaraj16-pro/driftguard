"""Builds pitch/DriftGuard_Pitch.pptx (16:9, dark theme) from screenshots in demo_screens."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = lambda f: os.path.join(R, "demo_screens", f)
BG, FG, MUTED, ORANGE, TEAL = RGBColor(0x0b, 0x12, 0x20), RGBColor(0xf2, 0xf4, 0xf8), RGBColor(0x9a, 0xa6, 0xbf), RGBColor(0xfd, 0x7d, 0x02), RGBColor(0x2d, 0xd4, 0xbf)
p = Presentation(); p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)


def slide(title, kicker=None):
    s = p.slides.add_slide(p.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    if kicker:
        text(s, kicker, 0.6, 0.35, 12, 0.4, 14, ORANGE, bold=True)
    text(s, title, 0.6, 0.7, 12.2, 1.0, 34, FG, bold=True)
    return s


def text(s, t, x, y, w, h, size, color, bold=False, align=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    for i, line in enumerate(t if isinstance(t, list) else [t]):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.text = line; para.font.size = Pt(size); para.font.color.rgb = color; para.font.bold = bold
        para.space_after = Pt(10)
        if align: para.alignment = align
    return tb


def img(s, f, x, y, w=None, h=None):
    s.shapes.add_picture(S(f), Inches(x), Inches(y), width=Inches(w) if w else None, height=Inches(h) if h else None)


s = slide("DriftGuard", "IIT BOMBAY HACKATHON · DELTA EXCHANGE")
text(s, "A crypto risk coach for Delta Exchange algo traders", 0.6, 1.8, 12, 0.8, 26, TEAL, bold=True)
text(s, ["It tells you when your strategy has stopped working, why you're losing,",
         "and how much to trade until it recovers.", "", "It advises. You decide. It never trades or moves money."],
     0.6, 2.8, 12, 3, 22, FG)

s = slide("Strategies quietly stop working, and nobody tells you", "THE PROBLEM")
text(s, ["• A backtest says it worked in the past. Live markets change.",
         "• One loss looks like bad luck. Ten losses still look like bad luck.",
         "• Hidden costs pile up: slippage, fees, funding.",
         "• Stop-losses protect one trade, not the strategy.",
         "• By the time you notice, weeks of profit are gone."], 0.6, 1.9, 12, 4.5, 24, FG)

s = slide("Three questions after every closed trade", "OUR IDEA")
for i, (q, a) in enumerate([("1 · Is it still healthy?", "Compares the strategy with its OWN normal. Waits for confirmation, so a normal losing streak is not a false alarm."),
                            ("2 · Why am I losing?", "Splits each loss into market move, slippage, fees and funding, from real Delta orders."),
                            ("3 · How big next?", "Steps size 100% → 70% → 40%. A full-size paper copy shows when to go back to 100%.")]):
    text(s, q, 0.6 + i * 4.15, 2.0, 3.9, 0.7, 24, ORANGE, bold=True)
    text(s, a, 0.6 + i * 4.15, 2.8, 3.9, 3.5, 19, FG)
text(s, "+ a beginner coach: plain-English explanations, live crypto news as context, size & leverage helper, 22 crypto terms.",
     0.6, 6.2, 12.2, 0.8, 18, TEAL)

s = slide("What just happened? In plain English", "THE COACH")
img(s, "coach_what_happened.png", 0.6, 1.6, w=8.2)
text(s, ["Real Delta price & market mood", "Today's real headlines, labelled 'context, not proof'", "Strategy health + suggested size",
         "Never 'buy now' tips"], 9.1, 2.0, 3.9, 4.5, 18, FG)

s = slide("Strategy health replay: teal → amber → red → recovery", "LIVE DEMO")
img(s, "fx_normal_health.png", 0.6, 1.6, w=8.2)
text(s, ["Win rate falls 70% → 30%", "Trade 35: WATCH (amber)", "Trade 38: size cut to 70%", "Trade 42: CRITICAL, 40%",
         "Then evidence returns → back to 100%"], 9.1, 2.0, 3.9, 4.5, 18, FG)

s = slide("Why did I lose? And how big should I trade?", "LOSS EXPLAINER · SIZE HELPER")
img(s, "tab_7_Loss_Explainer.png", 0.6, 1.6, w=6.0)
img(s, "coach_sizing.png", 6.8, 1.6, w=6.0)

s = slide("Others help you build a strategy. We watch it after it's live.", "WHAT'S NEW")
text(s, ["• TrendSpider, LuxAlgo, TakeProfit: build & backtest strategies, automate trades.",
         "• Kavout, Xynth, Public: research and signals.",
         "• DriftGuard: the missing 'after you deploy' layer: health, loss reasons, position size.",
         "• Tied to real Delta fills, explained for beginners, read-only by design.",
         "• Big funds monitor strategies in-house; we bring it to every Delta trader."], 0.6, 1.9, 12.2, 4.5, 22, FG)

s = slide("Honest by design", "TRUST")
text(s, ["REAL: live BTCUSD prices & contract size (Delta API), market mood, live headlines (CoinDesk, Cointelegraph, Decrypt)",
         "PAPER: an EMA strategy on 80 days of real Delta prices (pretend trades, nothing sent)",
         "SIMULATED: example trade streams to show drift, labelled on every screen",
         "SAFE: read-only key, no order code, works offline, 70+ automated tests"], 0.6, 1.9, 12.2, 4.5, 22, FG)

s = slide("Next steps", "ROADMAP")
text(s, ["• Telegram alerts on your phone (prototype done)", "• Several strategies on one screen",
         "• Weekly one-page report", "• Pilot on real Delta accounts"], 0.6, 1.9, 12, 3.5, 24, FG)
text(s, "DriftGuard: it tells you when your strategy has stopped working, why, and how much to trade until it recovers.",
     0.6, 5.6, 12.2, 1.2, 22, ORANGE, bold=True)

out = os.path.join(R, "pitch", "DriftGuard_Pitch.pptx"); p.save(out); print(out)
