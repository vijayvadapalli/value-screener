"""Live prices with offline fallback. yfinance is optional; any failure falls back to the price stored in the file."""
from __future__ import annotations

import datetime as dt
import warnings

SPOT_SYMBOLS = {"gold": "GC=F", "silver": "SI=F", "copper": "HG=F"}  # the rest are hand-entered (config.yaml spot_manual)


def _yf():
    try:
        import yfinance as yf  # noqa: PLC0415
        return yf
    except ImportError:
        return None


MINOR_UNITS = {"GBp": ("GBP", 100), "GBX": ("GBP", 100)}  # London shares are often quoted in pence


def _last_close(yf, symbol):
    """(close, date, currency), with pence converted to pounds; None if Yahoo has no price."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ticker = yf.Ticker(symbol)
        h = ticker.history(period="10d", auto_adjust=False)
    if h is None or h.empty:
        return None
    closes = h["Close"].dropna()   # Yahoo sometimes adds today's row before the close is in (NaN)
    if closes.empty:
        return None
    currency, divisor = MINOR_UNITS.get(ticker.history_metadata.get("currency"), (ticker.history_metadata.get("currency"), 1))
    return float(closes.iloc[-1]) / divisor, closes.index[-1].date(), currency


def refresh_prices(companies: dict, tickers: list[str]) -> list[str]:
    """Updates company['price'] in place where a live close is available. Returns log lines."""
    yf = _yf()
    if yf is None:
        return ["yfinance not installed - using prices stored in the company files (pip install yfinance for live prices)"]
    log = []
    for t in tickers:
        c = companies[t]
        try:
            got = _last_close(yf, c["yahoo"])
        except Exception as e:  # noqa: BLE001
            got = None
            log.append(f"{t}: live price failed ({e.__class__.__name__}) - using {c['price']['value']} from {c['price']['date']}")
        if not got:
            continue
        px, d, ccy = got
        if ccy and ccy != c["price"]["currency"]:
            log.append(f"{t}: Yahoo quotes {ccy}, the file uses {c['price']['currency']} - using the stored price")
            continue
        c["price"].update(value=px, date=d, source=f"yfinance {c['yahoo']}")
    return log


def refresh_spot(cfg: dict) -> list[str]:
    yf = _yf()
    if yf is None:
        return []
    log = []
    for metal, sym in SPOT_SYMBOLS.items():
        try:
            got = _last_close(yf, sym)
        except Exception:  # noqa: BLE001
            got = None
        if got:
            cfg["spot"][metal] = got[0]
            log.append(f"spot {metal} = {got[0]:,.2f} ({sym}, {got[1]})")
        else:
            log.append(f"spot {metal}: live price unavailable - using {cfg['spot'][metal]} from config.yaml")
    follow_uranium_series(cfg)
    for m in manual_spot(cfg):
        log.append(f"spot {m['metal']} = {m['price']} (hand-entered, {m['source']}, {m['as_of']}, {m['age']} days old)"
                   + (f" – OLDER THAN {m['max_days']} DAYS: update config.yaml" if m["stale"] else ""))
    return log


def _month_end(month_first: str) -> dt.date:
    d = dt.date.fromisoformat(month_first)
    return (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)


def follow_uranium_series(cfg: dict, points=None) -> bool:
    """Uranium takes Cameco's latest month-end spot (data/longterm/uranium_spot_monthly.csv) when that month ended after
    the hand-entered price's date. Returns True if it changed."""
    if points is None:
        from . import longterm  # noqa: PLC0415 - longterm imports loader
        points = longterm.series("uranium_spot")
    if not points:
        return False
    month, price = points[-1]
    end = _month_end(month)
    info = cfg.setdefault("spot_manual", {}).setdefault("uranium", {})
    if info.get("as_of") and _as_date(info["as_of"]) >= end:
        return False
    cfg["spot"]["uranium"] = price
    info.update(as_of=end, source="Cameco month-end spot (data/longterm)")
    return True


def _as_date(x) -> dt.date:
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x))


def manual_spot(cfg: dict, on: dt.date | None = None) -> list[dict]:
    """The hand-entered metal prices (config.yaml spot_manual): [{metal, price, as_of, source, age, max_days, stale}].
    A metal with no date counts as stale."""
    on = on or today()
    most = cfg.get("manual_spot_max_days", 30)
    out = []
    for metal, price in cfg["spot"].items():
        if metal in SPOT_SYMBOLS:
            continue
        info = (cfg.get("spot_manual") or {}).get(metal) or {}
        as_of = _as_date(info["as_of"]) if info.get("as_of") else None
        age = (on - as_of).days if as_of else None
        out.append(dict(metal=metal, price=price, as_of=as_of, source=info.get("source", "config.yaml"), age=age,
                        max_days=most, stale=age is None or age > most))
    return out


def today():
    return dt.date.today()
