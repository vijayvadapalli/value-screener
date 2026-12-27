"""Quick screen of the S&P 500 and Nasdaq-100 from official SEC figures, with a database of figures and prices.

    security add-generic-password -U -a "$USER" -s value-screener-sec-user-agent -w   # once: the SEC requires a contact
    python tools/screen_us.py              # first run: ~1–1.5 GB SEC download + 6 years of prices (10–20 minutes)
    python tools/screen_us.py              # later runs: SEC figures refreshed weekly, prices daily (a minute or two)
    python tools/screen_us.py --refresh    # download the SEC file again now

The SEC file is only an input: once our companies' figures are in the database it is deleted (it is ~1.4 GB). The
database records when the figures were downloaded, and the file is fetched again after a week, with --refresh, or
when new SEC fields are wanted.

Writes the page data to web/data/us-screen.json and web/data/us-screen/ (the app in web/ shows it). The database is output/us/us_facts.sqlite
(rebuildable, not committed). Method: valuescreen/us_screen.py; figures: valuescreen/us_fundamentals.py.
"""
from __future__ import annotations

import argparse
import datetime as dt
import logging
import os
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from valuescreen import backtest, factsdb, growth_screen, loader, pricedb, sec, us_universe  # noqa: E402
from valuescreen import miner_screen  # noqa: E402
from valuescreen.site import out as site_out, screens as site_screens  # noqa: E402
from valuescreen import us_screen as us  # noqa: E402
from valuescreen.us_fundamentals import wanted_tags  # noqa: E402

OUT = loader.output_folder("us")
DB = OUT / "us_facts.sqlite"
BULK = OUT / "companyfacts.zip"
CHUNK = 100   # tickers per Yahoo price download


def _tag_set(tags) -> str:
    return str(sum(len(t) for ns in tags.values() for t in ns))   # changes when tags are added, e.g. lenders' loan figures


def facts_due(con, refresh: bool, now: float | None = None) -> bool:
    """True when the SEC figures in the database should be downloaded again: asked to, new tags wanted, never loaded,
    or the last download is more than a week old. Older databases recorded the file's date as facts_from."""
    if refresh or factsdb.get_meta(con, "facts_tags") != _tag_set(wanted_tags()):
        return True
    got = factsdb.get_meta(con, "facts_downloaded") or factsdb.get_meta(con, "facts_from")
    try:
        return (now or time.time()) - float(got) > sec.MAX_AGE_DAYS * 86400
    except (TypeError, ValueError):
        return True


def load_facts(con, entries, refresh: bool):
    """Copies our companies' figures from the SEC bulk file into the database when they are due, then deletes the file.
    A file left by an interrupted run that is still under a week old is used instead of downloading again."""
    if not facts_due(con, refresh):
        return 0
    sec.download_bulk(BULK, refresh)
    tags = wanted_tags()
    ciks = [e["cik"] for e in entries if not e["foreign"]]
    n = 0
    for cik, facts in sec.iter_companyfacts(BULK, ciks):
        factsdb.save_facts(con, cik, facts, tags)
        n += 1
    factsdb.set_meta(con, "facts_downloaded", str(int(BULK.stat().st_mtime)))
    factsdb.set_meta(con, "facts_tags", _tag_set(tags))
    con.commit()
    BULK.unlink()
    return n


def load_prices(con, entries, log=print):
    """Six years of daily closes and splits for every ticker, once a day."""
    today = dt.date.today().isoformat()
    if factsdb.get_meta(con, "prices_on") == today:
        return
    import yfinance as yf  # noqa: PLC0415
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    symbols = [e["yahoo"] for e in entries]
    for i in range(0, len(symbols), CHUNK):
        part = symbols[i:i + CHUNK]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            data = yf.download(part, period="6y", actions=True, auto_adjust=False, progress=False, threads=True, group_by="column")
        for sym in part:
            try:
                close = data["Close"][sym].dropna()
                splits = data["Stock Splits"][sym].fillna(0)
            except KeyError:
                continue
            factsdb.save_prices(con, sym, [(d.date().isoformat(), float(v)) for d, v in close.items()],
                                [(d.date().isoformat(), float(v)) for d, v in splits.items() if v and v > 0])
        log(f"prices: {min(i + CHUNK, len(symbols))} of {len(symbols)}")
        time.sleep(2)
    factsdb.set_meta(con, "prices_on", today)
    con.commit()


def load_splits(con, entries, log=print):
    """Every split since listing, once per ticker (the daily download covers six years only): the 10-year EPS history and
    the backtest (backtest.run_us) put old per-share figures on today's share basis with them."""
    import yfinance as yf  # noqa: PLC0415
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    done = set((factsdb.get_meta(con, "splits_full") or "").split(","))
    todo = [e["yahoo"] for e in entries if e["yahoo"] not in done]
    for i, sym in enumerate(todo, 1):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                s = yf.Ticker(sym).splits
        except Exception:  # noqa: BLE001 - one missing history must not stop the run
            continue
        factsdb.save_prices(con, sym, [], [(d.date().isoformat(), float(v)) for d, v in s.items() if v and v > 0])
        done.add(sym)
        if i % 100 == 0 or i == len(todo):
            log(f"split history: {i} of {len(todo)}")
            factsdb.set_meta(con, "splits_full", ",".join(sorted(done - {""})))
            con.commit()
        time.sleep(0.2)


def pages_for(rows: list[dict], screen_rows: list[dict], cfg: dict) -> tuple[list[str], dict]:
    """The companies that get a page, with insider ownership and up to 20 years of prices (output/prices.sqlite):
    (tickers, {ticker: price-chart data})."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import update_history  # noqa: PLC0415
    tickers = us.interesting(screen_rows)
    by_t = {r["ticker"]: r for r in rows}
    held = us.insiders([by_t[t]["yahoo"] for t in tickers])
    for sr in screen_rows:
        if sr["ticker"] in by_t and by_t[sr["ticker"]]["yahoo"] in held:
            sr["promoters"] = held[by_t[sr["ticker"]]["yahoo"]]   # the owners column: insiders for US companies
    years = cfg["us_growth_screen"]["page_years"]
    pcon = pricedb.connect()
    update_history.update(pcon, {by_t[t]["yahoo"]: ["us-screen"] for t in tickers}, years, True, log=lambda *_: None)
    pcon.commit()
    return tickers, us.page_charts(rows, tickers, pcon, cfg, years)


def take_run_lock(argv=None, execv=os.execv):
    """Run by hand, the screen waits its turn behind the daily or weekly job: it runs itself again under the jobs' lock
    (tools/one_at_a_time.sh), so two programs never write the database at once. Inside a job, which holds the lock
    already, it just goes on."""
    if os.environ.get("VS_RUN_LOCK_HELD"):
        return
    argv = sys.argv if argv is None else argv
    execv("/bin/sh", ["/bin/sh", str(ROOT / "tools" / "one_at_a_time.sh"), "us-screen", sys.executable, *argv])


def main():
    ap = argparse.ArgumentParser(description="Quick screen of the S&P 500 and Nasdaq-100 from SEC figures")
    ap.add_argument("--refresh", action="store_true", help="download the SEC bulk file again now")
    args = ap.parse_args()
    take_run_lock()
    cfg = loader.load_config()
    today = dt.date.today()
    con = factsdb.connect(DB)
    entries = us_universe.universe(sec.company_tickers(OUT / "company_tickers.json"))
    factsdb.save_companies(con, entries)
    print(f"{len(entries)} companies in the S&P 500 and Nasdaq-100")
    loaded = load_facts(con, entries, args.refresh)
    print(f"SEC figures: {'loaded for ' + str(loaded) + ' companies' if loaded else 'up to date'}")
    load_prices(con, entries)
    load_splits(con, entries)

    rows, notes = us.rows_from_db(con, entries, cfg, today, OUT / "screen_cache")
    factsdb.save_run(con, today.isoformat(), rows)
    con.commit()

    in_files = miner_screen.tickers_in_files(loader.company_folders().values())
    screen_rows = growth_screen.rows_us(rows, cfg)
    tickers, charts = pages_for(rows, screen_rows, cfg)
    print(f"Growth screen: {sum(r['tier'] == 'shortlist' for r in screen_rows)} shortlisted, "
          f"{sum(r['tier'] == 'near miss' for r in screen_rows)} near misses · {len(tickers)} company pages")
    years = cfg["us_growth_screen"].get("backtest", [5, 4, 3, 2])
    bt = backtest.run_us(entries, con, cfg, backtest.INDEX_SYMBOL["us"], years=tuple(years)) if pricedb.DB.exists() else []
    print("Backtest: " + " · ".join(f"since {b['start']:%b %Y} {len(b['picks'])} picks" for b in bt))
    data = site_out.pages("US screen", site_screens.write_us, rows, today, in_files, notes, cfg, screen_rows, set(tickers), bt,
                           charts)
    print(f"Site data: {len(data)} files in web/data/")
    short = us.shortlist(rows)
    print(f"\n{len(rows)} screened. Shortlist ({len(short)}):")
    for r in short:
        print(f"  {r['ticker']:6} {r['name'][:32]:32} {r['sector'][:22]:22} needs {r['implied_growth']*100:+5.1f}%/yr  grade {r['grade']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
