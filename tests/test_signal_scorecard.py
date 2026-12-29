"""tools/signal_scorecard.py: how the buy and sell signals logged by the runs have done since."""
import csv
import datetime as dt
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("signal_scorecard", ROOT / "tools" / "signal_scorecard.py")
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)


@pytest.mark.parametrize("zone, group", [("BUY", "buy"), ("BUY – strong", "buy"), ("SELL", "sell"), ("WATCH", "hold"),
                                          ("HOLD", "hold"), ("STALE", None), ("NOT VALUED", None), ("BUY (stale)", None)])
def test_zone_groups(zone, group):
    assert sc.zone_group(zone) == group


def write_log(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_date", "ticker", "price", "zone"])
        w.writerows(rows)
    return path


def test_entries_into_a_zone_are_scored_against_all_companies(tmp_path):
    log = write_log(tmp_path / "output" / "signals_log.csv", [
        ("2026-11-01", "AAA", 10, "WATCH"), ("2026-11-01", "BBB", 20, "HOLD"), ("2026-11-01", "CCC", 0, "BUY"),
        ("2026-11-08", "AAA", 10, "BUY"), ("2026-11-08", "BBB", 20, "SELL"),
        ("2026-11-15", "AAA", 9, "BUY"),                        # still buy: not a new signal
        ("2026-12-01", "AAA", 12, "BUY"), ("2026-12-01", "BBB", 22, "SELL"),
        ("2026-11-28", "BBB", 21, "SELL"),
    ])
    runs = sc.read([log])
    assert list(runs) == sorted(runs)                           # by date, whatever the file order
    assert all(k != "output/CCC" for r in runs.values() for k in r)   # no price: left out
    sig = {s["ticker"]: s for s in sc.signals(runs)}
    assert set(sig) == {"AAA", "BBB"}
    assert sig["AAA"]["date"] == "2026-11-08" and sig["AAA"]["ret"] == pytest.approx(0.2)
    assert sig["AAA"]["market"] == pytest.approx((0.2 + 0.1) / 2)
    assert sig["BBB"]["group"] == "sell" and sig["BBB"]["ret"] == pytest.approx(0.1)


def test_a_signal_younger_than_a_week_is_not_scored(tmp_path):
    log = write_log(tmp_path / "signals_log.csv", [("2026-12-01", "AAA", 10, "HOLD"), ("2026-12-26", "AAA", 9, "BUY"),
                                                    ("2026-12-27", "AAA", 9.5, "BUY")])
    assert sc.signals(sc.read([log])) == []


def test_the_card_says_when_the_history_is_short(tmp_path):
    log = write_log(tmp_path / "signals_log.csv", [("2026-11-01", "AAA", 10, "BUY"), ("2026-12-01", "AAA", 11, "BUY")])
    text = sc.card(sc.read([log]), dt.date(2026, 12, 2))
    assert "a first look" in text and "| buy | 1 | +10.0% |" in text and "| sell | 0 |" in text
    assert "not enough runs" in sc.card({}, dt.date(2026, 12, 2))
