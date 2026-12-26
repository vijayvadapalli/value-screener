"""Daily prices live in the price database, not in the company files: tools/update_prices.py stores each close, and
loader.load_companies uses it when it is newer than the file's own price and in the file's currency."""
import datetime as dt
import importlib.util
import shutil
from pathlib import Path

import pytest

from valuescreen import loader, pricedb

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "nov2026" / "companies"


def _folder(tmp_path, *tickers):
    folder = tmp_path / "companies"
    folder.mkdir()
    for t in tickers:
        shutil.copy(FIXTURE / f"{t.lower()}.yaml", folder)
    return folder


def _store(*rows):
    con = pricedb.connect()
    for row in rows:
        pricedb.save_latest(con, *row)
    con.commit()
    con.close()


def test_a_newer_stored_close_replaces_the_files_price(tmp_path):
    folder = _folder(tmp_path, "AEM")
    file_price = loader.load_companies(folder)["AEM"]["price"]
    _store(("AEM", 199.5, file_price["currency"], "2026-12-24", "yfinance AEM"))
    price = loader.load_companies(folder)["AEM"]["price"]
    assert price == {**file_price, "value": 199.5, "date": dt.date(2026, 12, 24), "source": "yfinance AEM"}
    assert (folder / "aem.yaml").read_text() == (FIXTURE / "aem.yaml").read_text()   # the file is not touched


def test_an_older_close_or_another_currency_is_ignored(tmp_path):
    folder = _folder(tmp_path, "AEM")
    file_price = loader.load_companies(folder)["AEM"]["price"]
    older = (file_price["date"] - dt.timedelta(days=3)).isoformat()
    _store(("AEM", 150.0, file_price["currency"], older, "yfinance AEM"))
    assert loader.load_companies(folder)["AEM"]["price"] == file_price
    _store(("AEM", 150.0, "XXX", "2026-12-24", "yfinance AEM"))
    assert loader.load_companies(folder)["AEM"]["price"] == file_price


def test_without_a_price_database_the_files_price_stands(tmp_path):
    folder = _folder(tmp_path, "AEM")
    assert not pricedb.DB.exists()
    assert loader.load_companies(folder)["AEM"]["price"]["source"]


@pytest.fixture
def update_prices():
    spec = importlib.util.spec_from_file_location("update_prices", ROOT / "tools" / "update_prices.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_update_prices_stores_the_close_and_leaves_the_file_alone(tmp_path, monkeypatch, update_prices):
    folder = _folder(tmp_path, "AEM")
    before = (folder / "aem.yaml").read_text()
    old = loader.load_companies(folder)["AEM"]["price"]
    monkeypatch.setattr(update_prices, "fetch", lambda symbol: (old["value"] * 1.05, "2026-12-24", old["currency"]))
    con = pricedb.connect()
    [company] = update_prices.read_files(folder, None)
    ticker, status, _ = update_prices.update_company(company, pricedb.latest(con), con, dry_run=False)
    con.commit()
    assert (ticker, status) == ("AEM", "updated")
    assert pricedb.latest(con)[company["yahoo"]]["value"] == pytest.approx(round(old["value"] * 1.05, 4))
    assert (folder / "aem.yaml").read_text() == before
    # a wild move against the stored close is held back for a look by hand
    monkeypatch.setattr(update_prices, "fetch", lambda symbol: (old["value"] * 3, "2026-12-25", old["currency"]))
    assert update_prices.update_company(company, pricedb.latest(con), con, dry_run=False)[1] == "skipped"
