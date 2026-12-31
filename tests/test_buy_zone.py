"""Buy-zone and review lists (valuescreen/buy_zone.py) and the private decision log."""
import datetime as dt

import json

import pytest

from valuescreen import buy_zone as B
from valuescreen.site import lists, private

CFG = {"buy_zone": {"near_support": 0.05, "max_rsi": 30}}


def chart(last, rsi, supports=(), watched=()):
    return {"currency": "USD", "summary": {"last": last, "rsi": rsi, "date": "2026-11-17"},
            "levels": [{"price": p, "kind": "support", "touches": 2} for p in supports] + [{"price": last * 1.2, "kind": "resistance", "touches": 3}],
            "watched": [{"lo": lo, "hi": hi, "kind": "support", "tf": "D"} for lo, hi in watched]}


def result(t, signal):
    return {"ticker": t, "display_ticker": t, "name": t.title(), "signal": signal, "action": "x"}


def test_all_three_is_buy_zone_two_is_review():
    results = {"AAA": result("AAA", "green"), "BBB": result("BBB", "green"), "CCC": result("CCC", "blue"),
               "DDD": result("DDD", "red"), "EEE": result("EEE", "green")}
    charts = {"AAA": chart(100, 25, supports=[97]),          # all three
              "BBB": chart(100, 45, supports=[98]),          # RSI too high → review
              "CCC": chart(100, 22, supports=[99]),          # not green → review
              "DDD": chart(100, 50, supports=[80]),          # one of three
              # EEE: no price history → left out
              }
    rows = B.rows(results, charts, CFG)
    assert [r["ticker"] for r in rows][:3] == ["AAA", "CCC", "BBB"] and "EEE" not in {r["ticker"] for r in rows}
    buy, review = B.split(rows)
    assert [r["ticker"] for r in buy] == ["AAA"]
    assert {r["ticker"] for r in review} == {"BBB", "CCC"}
    assert next(r for r in review if r["ticker"] == "BBB")["missing"] == ["RSI below 30"]
    assert next(r for r in review if r["ticker"] == "CCC")["missing"] == ["valuation green"]


def test_nearest_support_uses_watched_zones_and_ignores_broken_levels():
    assert B.nearest_support(chart(100, 40, supports=[90, 96])) == (96, "auto")
    assert B.nearest_support(chart(100, 40, supports=[90], watched=[(97, 99)])) == (99, "watched")
    assert B.nearest_support(chart(100, 40, watched=[(98, 103)])) == (100, "watched")   # inside the zone: distance 0
    assert B.nearest_support(chart(100, 40)) == (None, "")                              # below every support
    r = B.evaluate(result("X", "green"), chart(100, 20, supports=[94]), B.settings(CFG))
    assert not r["conditions"]["support"] and abs(r["distance"] - (100 / 94 - 1)) < 1e-12   # 6.4% above: not near


def test_decision_log_round_trip_and_only_public_entries_are_published(tmp_path):
    B.append_decision("core", {"date": dt.date(2026, 11, 10), "ticker": "AAA", "decision": "wait", "note": "RSI 34"}, tmp_path)
    B.append_decision("core", {"date": dt.date(2026, 11, 17), "ticker": "AAA", "decision": "buy", "price": 97.5,
                               "note": "at support: a third", "public": True}, tmp_path)
    text = (tmp_path / "core.yaml").read_text()
    assert text.startswith("# Decision log for the core list") and "PRIVATE" in text
    log = B.load_decisions("core", tmp_path)
    assert [(d["date"], d["decision"], d["public"]) for d in log] == [(dt.date(2026, 11, 17), "buy", True),
                                                                      (dt.date(2026, 11, 10), "wait", False)]
    rows = B.rows({"AAA": result("AAA", "green")}, {"AAA": chart(100, 25, supports=[97])}, CFG)
    public = lists.buy_zone(rows, log, CFG)
    assert [d["note"] for d in public["decisions"]] == ["at support: a third"]      # the list page: public entries only
    page = json.loads(private.decisions("core", "Core", rows, log, dict(CFG, as_of=dt.date(2026, 11, 18)),
                                        root=tmp_path / "data-private").read_text())
    assert [d["note"] for d in page["buy_zone"]["decisions"]] == ["at support: a third", "RSI 34"]   # private: all
    assert [d["note"] for d in page["log"]] == ["at support: a third", "RSI 34"]
    assert page["kind"] == "decisions" and page["file"] == "data/private/decisions/core.yaml"
    assert B.load_decisions("tech", tmp_path) == []


def test_each_decision_is_held_against_todays_figures():
    entries = [{"date": dt.date(2026, 12, 1), "ticker": "AAA", "decision": "buy", "price": 100.0, "currency": "USD"},
               {"date": dt.date(2026, 12, 2), "ticker": "BBB", "decision": "skip", "price": 10.0, "currency": "USD"},
               {"date": dt.date(2026, 12, 3), "ticker": "CCC", "decision": "sell", "price": 50.0, "currency": "CAD"},
               {"date": dt.date(2026, 12, 4), "ticker": "DDD", "decision": "rule", "price": 5.0, "currency": "USD"},
               {"date": dt.date(2026, 12, 5), "ticker": "EEE", "decision": "hold", "price": 20.0, "currency": "USD"}]
    now = {"AAA": {"price": 110.0, "price_ccy": "USD", "value": "$120–150", "signal": "blue", "action": "Watch"},
           "BBB": {"price": 12.0, "price_ccy": "USD"}, "CCC": {"price": 40.0, "price_ccy": "USD"},
           "DDD": {"price": 9.0, "price_ccy": "USD"}, "EEE": {"price": 20.2, "price_ccy": "USD"}}
    got = {r["ticker"]: r for r in B.review(entries, now)}
    assert got["AAA"]["change"] == pytest.approx(0.10) and got["AAA"]["verdict"] == "right"   # a buy, price up
    assert got["AAA"]["now_value"] == "$120–150" and got["AAA"]["now_signal"] == "blue"
    assert got["BBB"]["verdict"] == "wrong"                     # skipped, and it rose
    assert got["CCC"]["change"] is None and got["CCC"]["verdict"] == ""     # quoted in another currency now
    assert got["DDD"]["verdict"] == ""                          # a rule is not a call on the price
    assert got["EEE"]["verdict"] == ""                          # under 2%: too small to say


def test_older_entries_without_figures_still_load(tmp_path):
    (tmp_path / "core.yaml").write_text("- date: 2026-11-10\n  ticker: aaa\n  decision: wait\n")
    (entry,) = B.load_decisions("core", tmp_path)
    assert entry["ticker"] == "AAA" and entry["value"] == "" and entry["signal"] is None and entry["revisit"] == ""
