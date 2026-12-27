"""Fully diluted shares: the options, warrants, share units and convertible notes that would turn into shares.

A company file can list them, from the "outstanding share data" in its latest MD&A or notes:

    dilution:
      as_of: '2026-09-30'
      source: NXE Q3-2026 MD&A, outstanding share data, 5 Nov 2026
      items:
      - {kind: options, count_m: 31.2, strike: 6.85, currency: CAD}   # a tranche, or all at the weighted-average price
      - {kind: warrants, count_m: 12.0, strike: 15.0, currency: CAD, expires: '2028-03-01'}
      - {kind: units, count_m: 2.1}                                    # RSUs, PSUs, DSUs: no exercise price
      - {kind: convertible, count_m: 40.0, strike: 7.5, currency: USD, principal: 300}   # principal: the notes, $m

An item counts when it is in the money at today's price (its strike, in the price currency, below the price): its
shares are added, and so is the cash the company would receive – the strike × the shares, or for a convertible the
notes it would no longer owe. Items out of the money are shown but not counted. So every value is per fully diluted
share, and the net cash includes what exercising would bring in. `apply` is called once per valuation
(models.value_company), and by the pages that draw a model's curve from the company file.
"""
from __future__ import annotations

from .fmt import day, money
from .settings import ValidationError, fx

KINDS = ("options", "warrants", "units", "convertible")
WORDS = {"options": "options", "warrants": "warrants", "units": "share units", "convertible": "convertible notes"}
MODELS = ("producer", "cashflow", "developer", "liquid")   # valued per share from shares_m


def check(c: dict) -> None:
    """Raises ValidationError when the `dilution:` block is incomplete (loader.validate_company)."""
    t, d = c["ticker"], c["dilution"]
    if c["model"] not in MODELS:
        raise ValidationError(f"{t}: dilution: is for models {', '.join(MODELS)}, not {c['model']}")
    for f in ("as_of", "source", "items"):
        if not d.get(f):
            raise ValidationError(f"{t}: dilution.{f} is required")
    for i, it in enumerate(d["items"]):
        where = f"{t}: dilution.items[{i}]"
        if it.get("kind") not in KINDS:
            raise ValidationError(f"{where}: kind must be one of {', '.join(KINDS)}")
        if not isinstance(it.get("count_m"), (int, float)) or it["count_m"] <= 0:
            raise ValidationError(f"{where}: count_m (millions of shares) must be above 0")
        if it["kind"] != "units" and not isinstance(it.get("strike"), (int, float)):
            raise ValidationError(f"{where}: {it['kind']} need a strike (the exercise or conversion price)")
        if it["kind"] == "convertible" and not isinstance(it.get("principal"), (int, float)):
            raise ValidationError(f"{where}: a convertible needs principal (the notes, in millions)")


def apply(c: dict, cfg: dict) -> tuple[dict, dict | None]:
    """(the company with fully diluted shares, what was counted) – the company unchanged and None without a block."""
    d = c.get("dilution")
    if not d:
        return c, None
    price, pc = c["price"]["value"], c["price"]["currency"]
    items, added, cash = [], 0.0, []
    for it in d["items"]:
        ccy, strike = it.get("currency", pc), it.get("strike", 0.0)
        strike_pc = strike * fx(cfg, ccy, pc)
        counted = strike_pc < price
        items.append(dict(kind=it["kind"], count_m=it["count_m"], strike=strike, currency=ccy, strike_pc=strike_pc,
                          counted=counted, expires=it.get("expires")))
        if not counted:
            continue
        added += it["count_m"]
        if it["kind"] == "convertible":
            cash.append({"label": "convertible notes turned into shares", "amount": it["principal"], "currency": ccy})
        elif strike:
            cash.append({"label": f"cash from exercising {it['kind']} in the money", "amount": it["count_m"] * strike,
                         "currency": ccy})
    basic = c["shares_m"]
    out = dict(c, shares_m=basic + added, dilution_cash=cash)
    if "shares_m_balance" in c:
        out["shares_m_balance"] = c["shares_m_balance"] + added
    for block in ("earnings", "earnings_normalised"):   # a block with its own share count
        if isinstance(c.get(block), dict) and "shares_m" in c[block]:
            out[block] = dict(c[block], shares_m=c[block]["shares_m"] + added)
    cash_pc = sum(x["amount"] * fx(cfg, x["currency"], pc) for x in cash)
    return out, dict(basic_m=basic, diluted_m=basic + added, added_m=added, cash=cash_pc, items=items,
                     as_of=d["as_of"], source=d["source"])


def step(r) -> str | None:
    """The calculation step in words."""
    d = r.get("dilution")
    if not d:
        return None
    ccy = r["price_ccy"]
    out = [x for x in d["items"] if not x["counted"]]
    counted = list(dict.fromkeys(WORDS[x["kind"]] for x in d["items"] if x["counted"]))
    source = " and ".join(counted) if counted else "nothing"
    text = (f"<b>Fully diluted shares</b>: {d['basic_m']:,.1f}m basic + {d['added_m']:,.1f}m from {source} in the money at "
            f"{money(r['price'], ccy)} = <b>{d['diluted_m']:,.1f}m</b>; every value is per fully diluted share")
    text += f", and the net cash includes the {money(d['cash'], ccy, 1)}m they would bring in" if d["cash"] else ""
    if out:
        text += ("; not counted, out of the money: "
                 + ", ".join(f"{x['count_m']:,.1f}m shares from {WORDS[x['kind']]} at {money(x['strike'], x['currency'])}" for x in out))
    return text + f" (share data at {day(d['as_of'])})."


def figures(r) -> list[tuple]:
    d = r.get("dilution")
    if not d:
        return []
    rows = [("Shares – basic / fully diluted (in the money)", f"{d['basic_m']:,.1f}m / {d['diluted_m']:,.1f}m", d["added_m"] > 0)]
    out = sum(x["count_m"] for x in d["items"] if not x["counted"])
    if out:
        rows.append(("Out of the money, not counted", f"{out:,.1f}m shares", False))
    return rows
