"""The page shell of the private pages (research, the decision logs), and the CSS / JavaScript kept as files in
valuescreen/assets/. The public pages are the app in web/; these move there in Stage 5.

    document(title, css, body, scripts="", head="", main_attrs="")  → a whole HTML page
    asset(name)        → the text of valuescreen/assets/<name>
    report_css()       → assets/report.css with the palette filled in (the base style of every page)
    chart_scripts()    → Lightweight Charts, the average colours and assets/charts.js, for pages with price charts
    chart_block(key, chart)  → the interactive price chart with its data (price_chart.payload), drawn by charts.js

assets/report.css uses $NAME placeholders for the colours in style.py (CSS itself never uses $).
"""
from __future__ import annotations

import datetime as dt
import html
import json
from functools import lru_cache
from pathlib import Path
from string import Template

from . import style as S

ASSETS = Path(__file__).parent / "assets"
VENDOR = Path(__file__).parent / "vendor" / "lightweight-charts.standalone.production.js"
HEAD = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n')


@lru_cache(maxsize=None)
def asset(name: str) -> str:
    return (ASSETS / name).read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def report_css() -> str:
    from .profit_vs_price import GRADE_COLOUR  # noqa: PLC0415 - the grade colours live with the grades
    return Template(asset("report.css")).substitute(
        INK=S.INK, INK2=S.INK2, LINE=S.LINE, MUTED=S.MUTED, PRICE=S.PRICE, SOFT=S.SOFT,
        BLUE=S.SIGNAL["blue"], GREEN=S.SIGNAL["green"], RED=S.SIGNAL["red"],
        TINT_BLUE=S.TINT["blue"][2], TINT_GREEN=S.TINT["green"][2], TINT_RED=S.TINT["red"][2],
        GRADE_A=GRADE_COLOUR["A"], GRADE_B=GRADE_COLOUR["B"], GRADE_C=GRADE_COLOUR["C"], GRADE_D=GRADE_COLOUR["D"])


def chart_scripts() -> str:
    """The scripts the interactive price charts need, or "" when the charting library is missing."""
    if not VENDOR.exists():
        return ""
    from .price_chart import SMA_COLOURS  # noqa: PLC0415
    return (f"<script>{VENDOR.read_text(encoding='utf-8')}</script>"
            f"<script>window.PC_SMA_COLOURS = {json.dumps({str(k): v for k, v in SMA_COLOURS.items()})};</script>"
            f"<script>{asset('charts.js')}</script>")


def e(x) -> str:
    return html.escape(str(x), quote=True)


def chart_block(t: str, p: dict | None) -> str:
    """The interactive price chart (Lightweight Charts) with its data, or nothing when there is no price history."""
    from . import price_chart as PC  # noqa: PLC0415
    if not p:
        return ""
    data = json.dumps(p, separators=(",", ":")).replace("</", "<\\/")
    values_tip = " · ".join(f"{v['label']} {v['price']:,.2f}" for v in p["values"]) or "no value lines"
    note = "" if p["same_currency"] else f" · chart in {e(p['currency'])}, valuation in another currency – value lines left off"
    key = (f'<i style="border-color:{PC.SMA_COLOURS[20]}"></i>SMA 20 <i style="border-color:{PC.SMA_COLOURS[50]};border-top-width:3px"></i>SMA 50 '
           f'<i style="border-color:{PC.SMA_COLOURS[200]};border-top-width:4px"></i>SMA 200</span><span>buttons: '
           f'<i style="border-color:{PC.LIGHT_GREEN};border-top-width:3px"></i>15x value / buy · <i style="border-color:{PC.DARK_GREEN};border-top-width:3px"></i>12x value / NAV · '
           '<i style="border-color:var(--red);border-top-width:3px"></i>25x sell zone · <i style="border-color:var(--green)"></i>support · '
           '<i style="border-color:var(--red)"></i>resistance (auto)</span><span><i style="border-color:#4299E1"></i><i style="border-color:#B794F4">'
           '</i>trend lines (auto) · E results · D dividend · S split')
    return f"""<div class="pc" id="pc-{e(t)}" data-pc="pcd-{e(t)}">
<div class="pc-bar"><button data-iv="H" style="display:none" title="One candle an hour – shown when the page brings hourly prices (portfolio-manager's holdings)">H</button><button data-iv="D">D</button><button data-iv="W">W</button><button data-iv="M">M</button><span class="sep"></span>
{''.join(f'<button data-rg="{x}">{x}</button>' for x in ('6M', '1Y', '3Y', '5Y', '10Y') + (('Max',) if p.get('mode') == 'research' or p.get('max_range') else ()))}<span class="sep"></span>
<button data-ma title="20-, 50- and 200-day averages and the automatic trend lines">Averages &amp; trends</button>
<button data-pat title="Chart patterns drawn in the report (shown on the monthly view)">Patterns</button>
<button data-val title="{e(values_tip)}">Value lines</button>
<button data-sr title="The nearest support below and resistance above the price (found automatically)">Support / resistance</button>
<button data-lv title="Every support and resistance level found, not just the nearest">All levels</button>
<button data-wl title="Support (teal) and resistance (orange) levels being watched">{e(p.get("watched_label", "Watched levels"))}</button>
<button data-vol title="Show daily volume under the price">Volume</button><span class="pc-legend"></span></div>
<div class="pc-rsi"></div><div class="pc-main"></div>
<div class="pc-key"><span>{key}</span></div>
<p class="pc-cap"><b>Price</b> ({e(p['symbol'])}, {e(p['currency'] or '')}): {e(PC.caption(p))}{note}</p>
{f'<p class="pc-cap"><b>Value lines</b>: {e(values_tip)}</p>' if p["values"] else ""}
<script type="application/json" id="pcd-{e(t)}">{data}</script></div>"""


COPYRIGHT_HOLDER = "Vijay Vadapalli"
DISCLAIMER = ("<b>Disclaimer.</b> For education and research only – not investment advice, a recommendation, or an offer to buy "
              "or sell any security. Figures come from company filings and public data providers and may be wrong, late or "
              "incomplete; values come from a mechanical model and are not forecasts. Past results, backtests included, do not "
              "predict future returns. Do your own research, and talk to a licensed adviser before you invest. The author may "
              "hold positions in companies shown.")


def legal_footer() -> str:
    """The disclaimer and copyright line that closes every page (the README carries the same text)."""
    return (f'<footer class="legal"><p>{DISCLAIMER}</p>'
            f'<p>© {dt.date.today().year} {COPYRIGHT_HOLDER}. All rights reserved.</p></footer>')


def document(title: str, css: str, body: str, scripts: str = "", head: str = "", main_attrs: str = "") -> str:
    """A whole page: `title` is already escaped HTML, `head` goes before the title (e.g. a robots tag). Every page
    ends with the disclaimer and copyright line (legal_footer)."""
    return (f"{HEAD}{head}<title>{title}</title><style>{css}</style></head><body><main{main_attrs}>{body}"
            f"{legal_footer()}</main>{scripts}</body></html>")
