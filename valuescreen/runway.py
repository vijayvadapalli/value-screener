"""Cash runway: how many quarters an explorer or developer can keep spending before it must raise money.

A company file can carry, from its latest quarterly statements:

    runway:
      as_of: '2026-09-30'
      cash: 412.0               # cash and short-term investments, millions
      quarterly_burn: 38.5      # cash spent a quarter: operating cash outflow + exploration and development,
                                # the average of the last four quarters where the statements give them
      currency: CAD
      source: NXE Q3-2026 financial statements, 5 Nov 2026

Runway = cash ÷ quarterly burn, less the quarters since the statement. Below config runway.min_quarters (4) the
company is flagged and a cheap signal is held at blue: a share sale is likely soon, and it would dilute the value.
"""
from __future__ import annotations

from .fmt import day, money
from .settings import ValidationError


def check(c: dict) -> None:
    t, rw = c["ticker"], c["runway"]
    for f in ("as_of", "source", "currency"):
        if not rw.get(f):
            raise ValidationError(f"{t}: runway.{f} is required")
    if not isinstance(rw.get("cash"), (int, float)) or rw["cash"] < 0:
        raise ValidationError(f"{t}: runway.cash must be a number, 0 or more")
    if not isinstance(rw.get("quarterly_burn"), (int, float)) or rw["quarterly_burn"] <= 0:
        raise ValidationError(f"{t}: runway.quarterly_burn must be above 0 – a company that is not burning cash needs no runway")


def quarters(c: dict, cfg: dict) -> float | None:
    """Quarters of cash left at cfg["as_of"]; None without a `runway:` block."""
    rw = c.get("runway")
    if not rw:
        return None
    elapsed = max((cfg["as_of"] - rw["as_of"]).days, 0) / (365.25 / 4)
    return max(rw["cash"] / rw["quarterly_burn"] - elapsed, 0.0)


def is_short(r, cfg) -> bool:
    q = r.get("runway_quarters")
    return q is not None and q < min_quarters(cfg)


def min_quarters(cfg) -> float:
    return (cfg.get("runway") or {}).get("min_quarters", 4)


def step(r) -> str | None:
    q = r.get("runway_quarters")
    if q is None:
        return None
    rw, low = r["runway"], r["runway_min"]
    ccy = rw["currency"]
    text = (f"<b>Cash runway</b>: {money(rw['cash'], ccy, 1)}m cash ÷ {money(rw['quarterly_burn'], ccy, 1)}m spent a quarter "
            f"(at {day(rw['as_of'])}) = about <b>{q:.1f} quarters</b> left today")
    if q < low:
        return text + f" – under {low:g}, so a share sale is likely soon; a cheap signal is held at blue."
    return text + f" – {low:g} or more, enough for now."


def figures(r) -> list[tuple]:
    q = r.get("runway_quarters")
    return [] if q is None else [("Cash runway – cash ÷ quarterly spending", f"{q:.1f} quarters", bool(r.get("runway_short")))]
