"""Fetch the latest closing share prices from Yahoo Finance into the price database (output/prices.sqlite, table
latest). The company files are not touched: loader.load_companies uses the stored close when it is newer than the
file's own price, so a company file changes only when new results are read in.

    python tools/update_prices.py --dry-run           # show the changes, store nothing
    python tools/update_prices.py                     # every company in data/companies
    python tools/update_prices.py --tickers CCJ,AEM   # only these
    python tools/update_prices.py --folder nifty50     # a separate company folder, data/nifty50/companies

A company is skipped, and its stored price left alone, if Yahoo has no price, quotes a different currency from its
file, gives a date older than the price already known, or the price moved more than MAX_MOVE from it.
Metal spot prices stay in config.yaml; this script does not touch them.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
import warnings
from pathlib import Path

import yaml
import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from valuescreen import loader, pricedb  # noqa: E402
MAX_MOVE = 0.5  # a bigger move is more likely a bad quote than a real one, so it needs a look by hand
MINOR_UNITS = {"GBp": ("GBP", 100), "GBX": ("GBP", 100)}  # London shares are often quoted in pence


def closed_days(closes, meta: dict, now: dt.datetime | None = None):
    """The closes without today's row while its market is still trading: during the session Yahoo's last row is the
    latest trade, not a close (the daily job runs at 09:30 UK time, with London open)."""
    if closes.empty:
        return closes
    end = ((meta.get("currentTradingPeriod") or {}).get("regular") or {}).get("end")
    last = closes.index[-1]
    now = now or dt.datetime.now(dt.timezone.utc)
    if end and now.timestamp() < end and last.date() == now.astimezone(last.tzinfo).date():
        return closes.iloc[:-1]
    return closes


def fetch(symbol):
    """Returns (close, date, currency), with minor units such as pence converted, or None if there is no price."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="10d", auto_adjust=False)
    if hist is None or hist.empty:
        return None
    closes = closed_days(hist["Close"].dropna(), ticker.history_metadata or {})   # NaN: a day before its close
    if closes.empty:
        return None
    currency = ticker.history_metadata.get("currency")
    currency, divisor = MINOR_UNITS.get(currency, (currency, 1))
    return float(closes.iloc[-1]) / divisor, str(closes.index[-1].date()), currency


def known_price(company: dict, stored: dict) -> dict:
    """The newest price we have for a company file: its stored latest close or the file's own price."""
    return loader.latest_price(company, stored.get(company["yahoo"]))


def update_company(company: dict, stored: dict, con, dry_run: bool):
    """Fetches and stores one company's close. Returns (ticker, status, message)."""
    ticker, symbol = company["ticker"], company["yahoo"]
    old = known_price(company, stored)
    try:
        got = fetch(symbol)
    except Exception as e:  # noqa: BLE001 - one bad symbol must not stop the rest
        return ticker, "skipped", f"{symbol}: fetch failed ({e.__class__.__name__})"
    if got is None:
        return ticker, "skipped", f"{symbol}: no price from Yahoo"
    close, date, currency = got
    if currency != old["currency"]:
        return ticker, "skipped", f"{symbol}: Yahoo quotes {currency}, the file uses {old['currency']}"
    if date < str(old["date"]):
        return ticker, "skipped", f"{symbol}: Yahoo's {date} is older than the known {old['date']}"
    move = close / old["value"] - 1
    if abs(move) > MAX_MOVE:
        return ticker, "skipped", f"{symbol}: {old['value']} -> {close:.4f} ({move:+.0%}) looks wrong; check by hand"
    value = round(close, 4)
    if not dry_run:
        pricedb.save_latest(con, symbol, value, currency, date, f"yfinance {symbol}")
    return ticker, "updated", f"{old['value']} -> {value} {currency} ({move:+.1%}), {old['date']} -> {date}"


def read_files(folder: Path, wanted: set | None) -> list[dict]:
    """The ticker, Yahoo symbol and price of each company file (read as they are: a draft file need not be complete)."""
    out = []
    for path in sorted(folder.glob("*.yaml")):
        c = yaml.safe_load(path.read_text(encoding="utf-8"))
        if wanted and c["ticker"] not in wanted:
            continue
        price = dict(c["price"], date=dt.date.fromisoformat(str(c["price"]["date"])))
        out.append({"ticker": c["ticker"], "yahoo": c.get("yahoo") or c["ticker"], "price": price})
    return out


def main():
    ap = argparse.ArgumentParser(description="Store the latest share prices in the price database")
    ap.add_argument("--tickers", help="comma-separated tickers, e.g. CCJ,AEM (default: every company file)")
    ap.add_argument("--folder", help="company folder, e.g. nifty50 for data/nifty50/companies (default: data/companies)")
    ap.add_argument("--dry-run", action="store_true", help="show the changes without storing them")
    args = ap.parse_args()
    try:
        companies = loader.companies_folder(args.folder)
    except loader.ValidationError as e:
        ap.error(str(e))
    wanted = {t.strip().upper() for t in args.tickers.split(",")} if args.tickers else None

    con = pricedb.connect()
    stored = pricedb.latest(con)
    results = [update_company(c, stored, con, args.dry_run) for c in read_files(companies, wanted)]
    con.commit()
    con.close()
    for ticker, status, message in results:
        print(f"{status:8} {ticker:6} {message}")
    for ticker in sorted((wanted or set()) - {r[0] for r in results}):
        print(f"skipped  {ticker:6} no company file with this ticker")
    updated = sum(r[1] == "updated" for r in results)
    print(f"\n{updated} of {len(results)} {'would be updated (dry run)' if args.dry_run else 'updated'}")
    return 0 if updated else 1


if __name__ == "__main__":
    sys.exit(main())
