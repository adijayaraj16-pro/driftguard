"""End to end on the live journey (no simulated data): Passport -> paper trades on real prices -> drift watch ->
in-trade guard -> pre-trade gate -> journey log has every stage."""
import sys
from pathlib import Path

APP = str(Path(__file__).resolve().parents[1] / "app.py")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_journey_log_pre_trade_order_in_trade(monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest
    import flow_ui
    from dg import journal, order_send
    monkeypatch.setenv("DG_OFFLINE", "1")                       # cached REAL Delta prices, no network in the test
    monkeypatch.setattr(flow_ui, "JPATH", str(tmp_path / "journal.jsonl"))
    at = AppTest.from_file(APP, default_timeout=600)
    at.session_state["flow_step"] = 3
    at.run()
    [b for b in at.button if (b.key or "") == "flow_mkpp"][0].click().run()
    at.session_state["flow_step"] = 6
    at.run()
    d = at.session_state["flow_drift"]
    assert d is not None and d["badge"] == "PAPER" and len(d["trades"]) >= 20     # real-price paper trades, not SIMULATED
    at.session_state["flow_step"] = 8
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    big = [n for n in at.number_input if (n.key or "").startswith("guard_n_")][0]
    big.set_value(50000).run()
    assert at.session_state["guard_last"]["action"] == "RESIZE"
    assert at.session_state["guard_last"]["gate"] in ("BLOCK", "RESIZE")
    ev = journal.read(flow_ui.JPATH)
    stages = {e["stage"] for e in ev}
    assert {"SETUP", "DRIFT", "IN-TRADE", "PRE-TRADE"} <= stages, stages
    for e in ev:
        assert all(e[k] for k in journal.FIELDS), e                 # every event answers all five questions
    gi = [e for e in ev if e["stage"] == "IN-TRADE"][-1]
    assert gi["decision"].startswith("RESIZE") and "keep" in gi["decision"]


def test_journal_order_event_shape(tmp_path):
    from dg import journal
    p = str(tmp_path / "j.jsonl")
    journal.add(p, "ORDER", "Clicked Send", "sell 3 BTCUSD (reduce-only)", "SENT", "resize", "Delta Demo order 7", now=0)
    e = journal.read(p)[-1]
    assert e["stage"] == "ORDER" and e["time"].startswith("1970-01-01") and e["action"] == "Delta Demo order 7"


def test_send_click_is_logged_as_order(monkeypatch, tmp_path):
    """Trader clicks Send on the gate ticket: the (faked) Delta Demo reply lands in the journey log as ORDER."""
    from streamlit.testing.v1 import AppTest
    import flow_ui
    from dg import journal, order_send
    monkeypatch.setenv("DG_OFFLINE", "1")
    monkeypatch.setattr(flow_ui, "JPATH", str(tmp_path / "journal.jsonl"))
    monkeypatch.setattr(flow_ui, "_demo_creds", lambda: ("k", "s"))
    sent = []
    monkeypatch.setattr(order_send, "send_to_demo",
                        lambda t, k, s, confirmed=False, **kw: sent.append((t, confirmed)) or
                        {"ok": True, "status": 200, "id": 99, "state": "closed", "size": t["body"]["size"], "side": t["body"]["side"]})
    real_off = flow_ui._off
    at = AppTest.from_file(APP, default_timeout=600)
    at.session_state["flow_step"] = 3
    at.run()
    [b for b in at.button if (b.key or "") == "flow_mkpp"][0].click().run()
    at.session_state["flow_step"] = 6
    at.run()
    at.session_state["flow_step"] = 8
    at.session_state["guard_state"] = "HEALTHY"
    at.run()
    [n for n in at.number_input if (n.key or "").startswith("guard_n_")][0].set_value(1).run()
    at.number_input(key="gate_n").set_value(1).run()
    monkeypatch.setattr(flow_ui, "_off", lambda: False)               # enable the button; data stays cached (env offline)
    at.run()
    btn = [b for b in at.button if (b.key or "").startswith("send_orderasdriftguard")]
    assert btn and not btn[0].disabled, [(b.key, b.disabled) for b in at.button if (b.key or "").startswith("send_")]
    btn[0].click().run()
    monkeypatch.setattr(flow_ui, "_off", real_off)
    assert sent and sent[-1][1] is True                               # only the click sends, with confirmed=True
    o = [e for e in journal.read(flow_ui.JPATH) if e["stage"] == "ORDER"][-1]
    assert o["decision"] == "SENT" and "99" in o["action"] and "buy 1 BTCUSD" in o["detected"]


def test_fmt_missing_values_show_a_dash():
    from dg.labels import fmt
    assert fmt(None, ".0%") == "—" and fmt(float("nan"), ",.2f") == "—" and fmt("x", ".1f") == "—"
    assert fmt(0.5, ".0%") == "50%" and fmt(1234.5, ",.1f") == "1,234.5"


def test_passport_with_zero_trades_does_not_crash(monkeypatch, tmp_path):
    """Step 3 on a strategy that never trades: win rate etc. are None, the page shows dashes, no exception."""
    from streamlit.testing.v1 import AppTest
    import flow_ui
    from dg import passport
    monkeypatch.setenv("DG_OFFLINE", "1")
    monkeypatch.setattr(flow_ui, "JPATH", str(tmp_path / "journal.jsonl"))
    real = passport.build
    def no_trades(*a, **k):
        pp, extra = real(*a, **k)
        pp["baseline"].update(trades=0, trades_per_day=0.0, win_rate=None, avg_win=None, avg_loss=None,
                              expectancy=None, fee_share=None)
        return pp, extra
    monkeypatch.setattr(passport, "build", no_trades)
    at = AppTest.from_file(APP, default_timeout=600)
    at.session_state["flow_step"] = 3
    at.run()
    [b for b in at.button if (b.key or "") == "flow_mkpp"][0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    for step in (4, 5, 6, 7, 8):
        at.session_state["flow_step"] = step
        at.run()
        assert not at.exception, (step, [e.value for e in at.exception])


def test_fast_timeframe_still_gets_20_real_paper_trades(monkeypatch, tmp_path):
    """5m loads only 7 days for the chart; the automatic paper run must reach the 20 trades drift watch needs by
    using a longer window of REAL Delta 5m candles (never simulated data)."""
    from streamlit.testing.v1 import AppTest
    import flow_ui
    monkeypatch.setenv("DG_OFFLINE", "1")
    monkeypatch.setattr(flow_ui, "JPATH", str(tmp_path / "journal.jsonl"))
    at = AppTest.from_file(APP, default_timeout=600)
    at.session_state["flow_step"] = 1
    at.run()
    at.selectbox(key="dial_tf").set_value("5m").run()
    at.session_state["flow_step"] = 3
    at.run()
    [b for b in at.button if (b.key or "") == "flow_mkpp"][0].click().run()
    at.session_state["flow_step"] = 6
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    d = at.session_state["flow_drift"]
    assert d is not None and d["badge"] == "PAPER" and len(d["trades"]) >= 20, len(at.session_state["flow_live_trades"])
    for step in (7, 8):
        at.session_state["flow_step"] = step
        at.run()
        assert not at.exception, (step, [e.value for e in at.exception])
