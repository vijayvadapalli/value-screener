"""A model's own charts as data, for the app to draw (web/src/lib/components/CurveChart.svelte): no pixels here, only
what to draw – lines, a shaded area, reference lines, marked points, zones and bars – and the words on it.

Three shapes:
    xy(...)     lines against an x axis (value against the metal price, NAV curve, value by growth, return by price paid)
    bars(...)   a waterfall: each part stacked on the last, the total at the end (the lease value bridge)
    stack(...)  one horizontal bar split into parts (what the price buys: liquid assets, then the rest)

Colours are tones the app knows: blue, red, green, price, muted, ink, buy (zone), sell (zone), rest, and a CSS colour
for anything else. Each kind's curve_data() builds one of these with the helpers below; site/schema.py types them.
"""
from __future__ import annotations

from . import style as S


def xy(title: str, x_label: str, y_label: str, *, series: list, x_suffix: str = "", fill: tuple | None = None,
       hlines: list | None = None, vlines: list | None = None, marks: list | None = None, zones: list | None = None,
       note: str = "") -> dict:
    """Lines against x. `fill` = (lower series index, upper series index) to shade between; `zones` shade x ranges."""
    return {"kind": "xy", "title": title, "x_label": x_label, "y_label": y_label, "x_suffix": x_suffix,
            "series": series, "fill": list(fill) if fill else None, "hlines": hlines or [], "vlines": vlines or [],
            "marks": marks or [], "zones": zones or [], "bars": [], "note": note}


def bars(title: str, y_label: str, parts: list, *, hlines: list | None = None, note: str = "") -> dict:
    """A waterfall: `parts` from bar(...), drawn left to right."""
    return {"kind": "bars", "title": title, "x_label": "", "y_label": y_label, "x_suffix": "", "series": [],
            "fill": None, "hlines": hlines or [], "vlines": [], "marks": [], "zones": [], "bars": parts, "note": note}


def stack(title: str, x_label: str, parts: list, *, note: str = "") -> dict:
    """One horizontal bar: `parts` from bar(...) with base = where each starts."""
    return {"kind": "stack", "title": title, "x_label": x_label, "y_label": "", "x_suffix": "", "series": [],
            "fill": None, "hlines": [], "vlines": [], "marks": [], "zones": [], "bars": parts, "note": note}


def line(label: str, xs, ys, tone: str = "blue", dashed: bool = False) -> dict:
    return {"label": label, "points": [[float(x), float(y)] for x, y in zip(xs, ys)], "tone": tone, "dashed": dashed}


def rule(at: float, label: str, tone: str = "muted", dotted: bool = False) -> dict:
    """A reference line across the chart, at y (hlines) or x (vlines)."""
    return {"at": float(at), "label": label, "tone": tone, "dotted": dotted}


def price_rule(price: float, ccy: str) -> dict:
    return rule(price, f"price {fmt_money(price, ccy)}", "price")


def spot_rule(spot: float) -> dict:
    return rule(spot, f"spot {spot:,.0f}" if spot >= 100 else f"spot {spot:.2f}", "muted", dotted=True)


def mark(x: float, y: float, label: str, tone: str = "ink", square: bool = False) -> dict:
    return {"x": float(x), "y": float(y), "label": label, "tone": tone, "square": square}


def zone(start: float, end: float, tone: str) -> dict:
    return {"start": float(start), "end": float(end), "tone": tone}


def bar(label: str, base: float, value: float, tone: str, text: str = "") -> dict:
    return {"label": label, "base": float(base), "value": float(value), "tone": tone, "text": text}


def per_share(ccy: str) -> str:
    from .style import CURRENCY_SYMBOL  # noqa: PLC0415
    return f"Per share ({CURRENCY_SYMBOL.get(ccy, ccy)})"


def fmt_money(x, ccy) -> str:
    """$1,234 (whole units from 1,000), $12.34 below; – when there is no figure."""
    if x is None:
        return "–"
    nd = 0 if abs(x) >= 1000 else 2
    return f"{'−' if x < 0 else ''}{S.CURRENCY_SYMBOL.get(ccy, '')}{abs(x):,.{nd}f}"
