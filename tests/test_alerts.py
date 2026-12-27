"""Price alerts (valuescreen/alerts.py): a notification when a company moves into or out of its buy or sell zone."""
import datetime as dt
import json

from valuescreen import alerts

DAY = dt.date(2026, 12, 28)


def result(ticker, band, signal="blue", step=None, caps=(), price=10.0):
    return {"ticker": ticker, "band": band, "signal": signal, "buy_step": step, "signal_caps": list(caps),
            "price": price, "price_ccy": "USD", "buy_level": 9.0, "add_level": 7.0, "call_level": 20.0}


def test_each_zone():
    assert alerts.zone_of(result("A", "BUY", "green", "add")) == "add"
    assert alerts.zone_of(result("A", "BUY", "green", "start")) == "start"
    assert alerts.zone_of(result("A", "BUY", "green")) == "start"
    assert alerts.zone_of(result("A", "BUY", "blue", caps=["cash runway"])) == "held"
    assert alerts.zone_of(result("A", "SELL", "red")) == "sell"
    assert alerts.zone_of(result("A", "HOLD")) == "–"


def test_only_changes_alert_and_a_first_sighting_is_only_recorded():
    state = {"AEM": "–", "FNV": "start", "WPM": "–"}
    results = {"AEM": result("AEM", "BUY", "green", "start", price=8.5), "FNV": result("FNV", "BUY", "green", "start"),
               "WPM": result("WPM", "SELL", "red", price=21), "NEW": result("NEW", "BUY", "green", "add")}
    lines, new = alerts.changes(results, state)
    assert lines == ["AEM: buy – start, $8.50 at or below the buy level $9.00", "WPM: sell zone, $21.00 at or above $20.00"]
    assert new == {"AEM": "start", "FNV": "start", "WPM": "sell", "NEW": "add"}


def test_leaving_a_zone_and_being_held_at_blue_say_so():
    lines, _ = alerts.changes({"A": result("A", "HOLD", price=12), "B": result("B", "HOLD"),
                               "C": result("C", "BUY", "blue", caps=["cyclical"])}, {"A": "start", "B": "sell", "C": "–"})
    assert lines == ["A: left the buy zone, $12.00 (buy level $9.00)", "B: left the sell zone, $10.00",
                     "C: cheap at $10.00 but held at blue (cyclical)"]


def test_check_records_logs_and_notifies(tmp_path):
    state, log, sent = tmp_path / "alerts.json", tmp_path / "alerts.log", []
    state.write_text(json.dumps({"AEM": "–"}))
    out = alerts.check({"AEM": result("AEM", "BUY", "green", "add", price=6.9)}, "Core", DAY,
                       notify=lambda *a: sent.append(a), state_file=state, log_file=log)
    assert sent == [("Core", "AEM: buy – add, $6.90 at or below the add level $7.00")]
    assert out == ["alert: AEM: buy – add, $6.90 at or below the add level $7.00"]
    assert log.read_text() == "2026-12-28 Core: AEM: buy – add, $6.90 at or below the add level $7.00\n"
    assert json.loads(state.read_text()) == {"AEM": "add"}
    # the same zone the next day: nothing
    assert alerts.check({"AEM": result("AEM", "BUY", "green", "add", price=6.8)}, "Core", DAY, notify=lambda *a: sent.append(a),
                        state_file=state, log_file=log) == ["alerts: no zone changes in Core"]
    assert len(sent) == 1


def test_many_changes_are_one_notification(tmp_path):
    sent = []
    results = {t: result(t, "BUY", "green", "start") for t in "ABCDEF"}
    alerts.check(results, "Core", DAY, notify=lambda *a: sent.append(a), state_file=tmp_path / "s.json",
                 log_file=tmp_path / "l.log")
    assert sent == []                                            # first sighting: recorded only
    alerts.check({t: result(t, "HOLD") for t in "ABCDEF"}, "Core", DAY, notify=lambda *a: sent.append(a),
                 state_file=tmp_path / "s.json", log_file=tmp_path / "l.log")
    assert len(sent) == 1 and sent[0][0] == "6 zone changes in Core"
