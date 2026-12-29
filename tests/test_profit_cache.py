"""Profit vs price: the statement figures are fetched once a week (the Saturday the weekly job runs) and each day's run
grades them against the latest stored close (valuescreen/cli.py week_start, with_stored_closes)."""
import datetime as dt

from valuescreen import cli, pricedb


def test_the_week_runs_from_saturday():
    sat = dt.date(2026, 12, 26)
    assert [cli.week_start(sat + dt.timedelta(days=n)) for n in range(7)] == [sat] * 7
    assert cli.week_start(dt.date(2027, 1, 2)) == dt.date(2027, 1, 2)


def store(tmp_path):
    con = pricedb.connect(tmp_path / "prices.sqlite")
    for sym, ccy, close in (("AEM", "USD", 170.0), ("YCA.L", "GBp", 540.0), ("ABRA.TO", "CAD", 9.0)):
        pricedb.save_bars(con, sym, [("2026-12-28", close, close, close, close, close, 100)])
        pricedb.save_symbol(con, sym, ccy, "test")
    return con


def test_a_cached_record_takes_the_newer_stored_close(tmp_path):
    con = store(tmp_path)
    raw = {"AEM": {"source": "yahoo", "symbol": "AEM", "currency": "USD", "price": 160.0, "price_date": "2026-12-24"},
           "YCA": {"source": "yahoo", "symbol": "YCA.L", "currency": "GBP", "price": 5.2, "price_date": "2026-12-24"},
           "ABRA": {"source": "yahoo", "symbol": "ABRA.TO", "currency": "USD", "price": 7.0, "price_date": "2026-12-24"},
           "NEW": {"source": "yahoo", "symbol": "AEM", "currency": "USD", "price": 171.0, "price_date": "2026-12-29"},
           "INFY": {"source": "screener", "symbol": "INFY", "price_date": "2026-12-26"},
           "GONE": None}
    out = cli.with_stored_closes(raw, con)
    assert (out["AEM"]["price"], out["AEM"]["price_date"]) == (170.0, "2026-12-28")
    assert out["YCA"]["price"] == 5.4                                   # pence to pounds
    assert out["ABRA"]["price"] == 7.0                                  # another currency: left alone
    assert out["NEW"]["price"] == 171.0                                 # the cached price is newer
    assert out["INFY"] == raw["INFY"] and out["GONE"] is None
    assert raw["AEM"]["price"] == 160.0                                 # the cache itself is not changed
