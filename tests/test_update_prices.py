"""tools/update_prices.py: only finished trading days are stored as closes."""
import datetime as dt
import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("update_prices", ROOT / "tools" / "update_prices.py")
update_prices = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update_prices)

LONDON = "Europe/London"


def closes(*days):
    return pd.Series([100.0 + i for i in range(len(days))], index=pd.DatetimeIndex(days).tz_localize(LONDON))


def session(end_utc):
    return {"currentTradingPeriod": {"regular": {"end": end_utc.timestamp()}}}


def test_todays_row_is_dropped_while_its_market_is_open():
    c = closes("2026-12-24", "2026-12-28")
    now = dt.datetime(2026, 12, 28, 9, 30, tzinfo=dt.timezone.utc)
    out = update_prices.closed_days(c, session(dt.datetime(2026, 12, 28, 16, 30, tzinfo=dt.timezone.utc)), now)
    assert list(out.index.date) == [dt.date(2026, 12, 24)]


def test_todays_row_is_kept_after_the_close_and_earlier_days_always():
    c = closes("2026-12-24", "2026-12-28")
    after = dt.datetime(2026, 12, 28, 17, 0, tzinfo=dt.timezone.utc)
    assert len(update_prices.closed_days(c, session(dt.datetime(2026, 12, 28, 16, 30, tzinfo=dt.timezone.utc)), after)) == 2
    # a market that has not opened today: the last row is yesterday's close, kept
    morning = dt.datetime(2026, 12, 29, 9, 30, tzinfo=dt.timezone.utc)
    assert len(update_prices.closed_days(c, session(dt.datetime(2026, 12, 29, 21, 0, tzinfo=dt.timezone.utc)), morning)) == 2
    assert len(update_prices.closed_days(c, {}, morning)) == 2
