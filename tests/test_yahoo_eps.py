"""Yahoo's statements: EPS and revenue still come through when Yahoo leaves out its own EPS and "Total Revenue" rows,
as it has since December 2026."""
import pandas as pd

from valuescreen import growth_data as g


def frame(rows: dict, dates: list[str]) -> pd.DataFrame:
    return pd.DataFrame(rows, index=pd.to_datetime(dates)).T


def test_eps_uses_yahoos_own_row_when_there_is_one():
    income = frame({"Diluted EPS": [2.0, 1.0], "Net Income Common Stockholders": [999.0, 999.0]}, ["2025-12-31", "2024-12-31"])
    balance = frame({"Ordinary Shares Number": [10.0, 10.0]}, ["2025-12-31", "2024-12-31"])
    assert list(g._eps(income, balance).values()) == [2.0, 1.0]


def test_eps_is_profit_over_shares_when_yahoo_sends_none():
    income = frame({"Net Income Common Stockholders": [200.0, 90.0, 50.0]}, ["2025-12-31", "2024-12-31", "2023-12-31"])
    balance = frame({"Ordinary Shares Number": [100.0, 90.0]}, ["2025-12-31", "2024-12-31"])
    eps = g._eps(income, balance)
    assert eps == {pd.Timestamp("2025-12-31").date(): 2.0, pd.Timestamp("2024-12-31").date(): 1.0}  # 2023: no share count


def test_eps_is_empty_without_figures():
    assert g._eps(pd.DataFrame(), pd.DataFrame()) == {}
