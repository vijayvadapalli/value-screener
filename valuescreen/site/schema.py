"""The shape of every page's data. One TypedDict per object; out.check() holds each written file to it (exact keys,
no extras), and tools/site_types.py turns this module into web/src/lib/types.ts, so Python and the app agree.

Conventions:
  - Every key is always present; a figure that is unknown or does not apply is null (Optional), never left out.
  - Fractions stay fractions (0.12 = 12%); money is in the currency named beside it; dates are ISO text.
  - RichText is a sentence the model wrote: **bold** and line breaks only. The app shows it as text, never as HTML.
  - Formatting (%, currency, thousands) is the app's job; Python only formats where the model's own wording does.

Written with typing.List / Optional rather than list[...] / X | None: the checker reads these at run time (Python 3.9).
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, NewType, Optional, TypedDict

RichText = NewType("RichText", str)
Signal = Literal["green", "blue", "red", "grey"]
Tone = Literal["green", "blue", "red", "price", "grey"]   # a card's accent colour
Tier = Literal["shortlist", "near miss", ""]               # a screen's verdict; "" = neither


# ================================================================================================= shared pieces
class Spot(TypedDict):
    gold: float
    silver: float
    copper: float
    uranium: float


class SignalCounts(TypedDict):
    green: int
    blue: int
    red: int
    grey: int


class Card(TypedDict):
    """One of the 'how to read' cards at the top of a company page."""
    label: str
    value: RichText
    caption: RichText
    tone: Tone


class Figure(TypedDict):
    """A key-figures row, worded by the model."""
    label: RichText
    value: RichText
    bold: bool


# ================================================================================================= list report
class GrowthFigures(TypedDict):
    """Growth companies only: the reverse-DCF columns."""
    v0: Optional[float]                     # value with no growth
    v10: Optional[float]                    # ... at 10% a year
    v20: Optional[float]                    # ... at 20% a year
    implied_growth: Optional[float]         # the yearly growth the price needs
    previous_implied_growth: Optional[float]
    pe: Optional[float]
    quality: RichText                       # cash conversion, FCF yield, or P/B against fair for lenders
    market_value_usd_bn: Optional[float]


class SummaryRow(TypedDict):
    ticker: str
    display_ticker: str
    name: str
    sector: str
    model: str                              # developer, producer, growth, ... (kinds/)
    model_label: str
    price: float
    price_ccy: str
    price_date: str                         # as the report prints it, e.g. "23 Dec"
    price_late: bool                        # more than 7 days old, or undated
    value: RichText                         # the model's value cell, e.g. "$12.40–15.50"
    value_basis: RichText                   # how it was valued
    value_low: Optional[float]              # to sort on
    margin_of_safety: Optional[float]
    previous_margin_of_safety: Optional[float]
    buy_level: Optional[float]
    add_level: Optional[float]              # tier A: add at or below this (12x)
    signal: Signal
    action: str                             # "Buy – start (≤ 15x)"
    action_short: str                       # "Buy"
    headline: RichText                      # the one-paragraph verdict
    signal_caps: List[str]                  # why the signal was capped at blue
    assumes: RichText                       # what the price assumes
    assumes_sort: Optional[float]
    tier: Optional[str]                     # A / B / C
    grade: str                              # profit vs price: A–D or n/m
    pe_change: Optional[float]
    profit_growth: Optional[float]
    price_growth: Optional[float]
    roe: Optional[float]
    flags: List[str]
    npa: str                                # lenders: "NPA 1.20% gross · 0.30% net"; "" otherwise
    growth: Optional[GrowthFigures]


class ScreenRow(TypedDict):
    """A growth-screen row (growth_screen.py) – everything the table and the settings panel need."""
    ticker: str
    name: str
    link: Optional[str]                     # the company's page, relative to the list's page; null = no page
    tier: Tier
    missed: List[str]                       # pe | growth | return
    guards: List[str]
    flags: List[str]
    shown: bool                             # passes the panel's default switches (growth_screen.apply_filters)
    price: float
    eps: Optional[float]
    nc: Optional[float]                     # net cash per share
    pe: Optional[float]
    pe_trailing: Optional[float]
    eps_cagr_5y: Optional[float]
    eps_cagr_3y: Optional[float]
    every_year_positive: bool
    growth_needed: Optional[float]
    expected_return: Optional[float]
    assumed_growth: Optional[float]
    promoters: Optional[float]              # India: promoter holding; US: insiders
    pledged: Optional[float]
    state_owned: bool
    cyclical: bool
    financial: bool
    extra: Any                              # list-specific extras (Midcap 150 only, ...)
    roe: Optional[float]
    de: Optional[float]
    quality: RichText
    signal: Signal
    action: str


class FunnelStep(TypedDict):
    label: str
    n: int


class PanelRules(TypedDict):
    """The settings panel's starting rules (parts.panel_rules): the thresholds, the switches and the sliders'
    ranges. The panel changes a copy of these; `pe0` and `growth0` keep the defaults the near-miss bounds move from."""
    pe: float                               # the highest P/E
    growth: float                           # the lowest EPS growth a year, over 5 and 3 years
    ret: float                              # the lowest expected return a year
    years: int                              # the holding period
    exit: float                             # sold at this P/E
    haircut: float                          # past growth assumed to slow to this share of itself ...
    cap: float                              # ... and to at most this
    promoters: float                        # India: the lowest promoter holding
    pe0: float
    growth0: float
    near_pe: float                          # a near miss: a P/E up to this with growth met ...
    near_growth: float                      # ... or growth down to this with the P/E met
    prule: bool                             # switches: promoter rule on
    psu: bool                               # ... government-owned left out
    mid: bool                               # ... the stocks added by hand left out
    cyc: bool                               # ... cyclicals left out
    all: bool                               # ... show every row in one table
    rules_word: str
    roe: float                              # the quality check (0 = off): the lowest ROE ...
    roe_fin: float                          # ... for financials, when treated separately
    de: Optional[float]                     # ... the highest debt to equity (null = no limit)
    fin: bool                               # financials treated separately
    bounds: Dict[str, List[float]]          # each slider's [lowest, highest]
    market: Literal["india", "us"]
    no_promoters: bool                      # India list with no promoter holding in its files: no promoter rule


class GrowthScreen(TypedDict):
    market: Literal["india", "us"]
    title: Optional[str]                    # a list's own name for its rules (list setting screen_title)
    list_name: str
    owners_label: str                       # Promoters | Insiders
    rules_word: str                         # "five", "six" – how many rules the answer counts
    tail: RichText                          # closes the rules' explanation
    min_cash_conversion: Optional[float]    # the clean-books guard: at least this much of profit as cash
    has_panel: bool
    rows: List[ScreenRow]
    funnel: List[FunnelStep]
    panel_rules: PanelRules


class ResourceRow(TypedDict):
    ticker: str
    name: str
    model: str
    tier: Tier
    missed: List[str]                       # value | stress | growth | return
    guards: List[str]
    flags: List[str]
    price: float
    price_ccy: str
    fair: Optional[float]                   # fair value at today's spot
    stress_value: Optional[float]           # ... with the metal lower
    pnav: Optional[float]                   # developers, physical, leases: price ÷ NAV
    volume_growth: Optional[float]
    sales_growth: Optional[float]
    metal: Optional[str]
    metal_growth: Optional[float]
    expected_return: Optional[float]
    signal: Signal
    action: str


class ResourceScreen(TypedDict):
    metal_drop: float
    min_volume_growth: float
    min_return: float
    years: int
    max_cost_ratio: float
    rows: List[ResourceRow]


class PeerRow(TypedDict):
    """One miner against its peers (peers.py). Money in US$ millions; production and reserves in the group's main
    metal (Moz, Mlb) at today's spot."""
    ticker: str
    name: str
    model: str
    price: float
    price_ccy: str
    market_cap_usd_m: Optional[float]
    ev_usd_m: Optional[float]               # market value less net cash
    production: Optional[float]             # a year's output, metal-equivalent
    reserves: Optional[float]               # proven + probable, metal-equivalent
    reserves_note: str                      # "" | how it was derived | "not on file"
    ev_per_production: Optional[float]      # US$ per oz / lb of a year's output
    ev_per_reserve: Optional[float]         # US$ per oz / lb of reserves
    price_to_value: Optional[float]         # producers: price ÷ the 12x value; developers, physical: price ÷ NAV
    aisc_margin: Optional[float]            # 1 − AISC ÷ spot
    net_debt_years: Optional[float]         # net debt ÷ a year's owner earnings; below 0 = net cash
    reserve_life: Optional[float]           # years
    implied_metal: Optional[float]          # physical holders: the metal price today's share price implies
    runway_quarters: Optional[float]        # developers: quarters of spending the cash covers
    signal: Signal
    action: str


class PeerMedians(TypedDict):
    """Each measure's median in the group – null with fewer than three figures."""
    ev_per_production: Optional[float]
    ev_per_reserve: Optional[float]
    price_to_value: Optional[float]
    aisc_margin: Optional[float]
    net_debt_years: Optional[float]
    reserve_life: Optional[float]


class PeerGroup(TypedDict):
    key: str                                # gold, silver, copper, uranium, royalty, developer, physical
    title: str
    kind: Literal["producer", "nav"]        # nav: developers and physical holders, compared on price ÷ NAV
    unit: str                               # oz | lb | "" – what one unit of production and reserves is
    equivalent: str                         # "gold-equivalent ounces", ...
    rows: List[PeerRow]
    medians: PeerMedians


class Peers(TypedDict):
    groups: List[PeerGroup]
    spot: Dict[str, float]                  # the metal prices the equivalents and EVs were worked out at


class BacktestPick(TypedDict):
    ticker: str
    name: str
    link: Optional[str]
    pe: float
    last_fy: str
    eps_cagr_5y: Optional[float]
    eps_cagr_3y: Optional[float]
    growth_years: int
    expected_return: Optional[float]
    total_return: Optional[float]           # with dividends (India)
    price_return: Optional[float]


class BacktestEnd(TypedDict):
    ticker: str
    ret: Optional[float]


class BacktestStart(TypedDict):
    start: str
    years: float
    screened: int
    picks: List[BacktestPick]
    picks_return: Optional[float]
    all_return: Optional[float]
    all_median: Optional[float]
    index_return: Optional[float]           # price only
    best: Optional[BacktestEnd]
    worst: Optional[BacktestEnd]
    without_quality_picks: Optional[int]    # the same rules without the quality check
    without_quality_return: Optional[float]
    note: RichText                          # who was left out, and why
    no_statements: List[str]


class BacktestCurve(TypedDict):
    start: str
    days: List[str]
    picks: List[Optional[float]]            # growth of 1
    all: List[Optional[float]]
    index: List[Optional[float]]
    n_picks: int
    n_all: int


class BacktestPanelRow(TypedDict):
    """A stock that could pass on a start date under some setting of the panel, with its figures then."""
    ticker: str
    price: float
    eps: float
    pe: float
    eps_cagr_5y: float
    eps_cagr_3y: float
    nc: float                               # net cash per share
    promoters: Optional[float]              # null: the holding then is not known (the rule then does not apply)
    state_owned: bool
    cyclical: bool
    financial: bool
    roe: Optional[float]                    # the quality check, from that year's statements
    de: Optional[float]
    short_history: bool                     # one year short of 5-year growth: held a year less
    total_return: Optional[float]           # since the start: with dividends (India) or price only (US)
    price_return: Optional[float]           # India: price only
    last_fy: str                            # the last results used


class BacktestPanelStart(TypedDict):
    start: str
    years: float
    screened: int                           # every stock screened ...
    all_return: Optional[float]             # ... their average return
    all_median: Optional[float]
    screened_no_cyclicals: int              # ... the same without the cyclicals
    all_return_no_cyclicals: Optional[float]
    all_median_no_cyclicals: Optional[float]
    index_return: Optional[float]           # price only
    note: str                               # who was left out, and why
    rows: List[BacktestPanelRow]


class BacktestPanel(TypedDict):
    """What the panel needs to re-pick every start date with its own settings (parts.backtest_data)."""
    years: int                              # the default holding period
    names: Dict[str, str]
    links: Dict[str, Optional[str]]         # ticker → its page's route
    starts: List[BacktestPanelStart]


class Backtest(TypedDict):
    index_name: str
    dividends: bool                         # India: returns with dividends; US: price only
    notes: List[RichText]                   # under the summary: what the data could not cover
    default_notes: List[RichText]           # ... about the default picks only (hidden with the panel's own settings)
    rules: Dict[str, Any]                   # the thresholds the default picks used
    starts: List[BacktestStart]
    curve: Optional[BacktestCurve]
    panel: Optional[BacktestPanel]


class BuyZoneRow(TypedDict):
    ticker: str
    display_ticker: str
    name: str
    signal: Optional[Signal]
    price: Optional[float]
    currency: str
    support: Optional[float]
    support_source: str                     # auto | watched | ""
    distance: Optional[float]               # price above the support
    rsi: Optional[float]
    value_ok: bool
    support_ok: bool
    rsi_ok: bool
    met: int
    missing: List[str]


class Decision(TypedDict):
    date: str
    ticker: str
    decision: str
    note: str
    price: Optional[float]


class BuyZone(TypedDict):
    near_support: float
    max_rsi: float
    rows: List[BuyZoneRow]                  # met 3 = buy zone, 2 = review
    decisions: List[Decision]               # public pages: only the entries marked public


class MarketRow(TypedDict):
    ticker: str
    name: str
    price: Optional[float]
    unit: str
    date: str
    chg_1w: Optional[float]
    chg_1m: Optional[float]
    chg_1y: Optional[float]
    vs50: Optional[float]
    vs200: Optional[float]
    rsi: Optional[float]
    low52: Optional[float]
    high52: Optional[float]
    note: str
    chart: Optional[str]                    # path of its chart file, relative to web/data/


class EtfHolding(TypedDict):
    ticker: str
    name: str
    weight: float                           # percent of the fund
    valued: bool
    coverage_lo: Optional[float]
    coverage_hi: Optional[float]


class EtfLookthrough(TypedDict):
    etf: str
    coverage_weight: Optional[float]
    ratio_lo: Optional[float]               # look-through value ÷ price
    ratio_hi: Optional[float]
    holdings: List[EtfHolding]


class ScenarioCell(TypedDict):
    low: float
    high: float                             # the same as low when the value is one figure
    gap: Optional[float]                    # the midpoint against today's price: midpoint ÷ price − 1


class ScenarioRow(TypedDict):
    ticker: str
    label: str                              # "3. AEM": its rank and ticker
    price: float
    cells: List[ScenarioCell]


class ScenarioGrid(TypedDict):
    """A cross-company heatmap (report.scenario_grids): every company's value in each metal or growth scenario."""
    title: str
    cols: List[str]                         # may hold line breaks
    rows: List[ScenarioRow]


class ListPage(TypedDict):
    schema: int
    kind: Literal["list"]
    list: str                               # core, nifty50, ...
    title: str
    as_of: str
    spot: Optional[Spot]                    # null when the list hides the metal prices
    previous_run: Optional[str]             # the run the (bracketed) figures come from
    counts: SignalCounts
    grades: Dict[str, int]
    tabbed: bool                            # India growth screen: screen | value vs price | growth priced in
    company_pages: bool                     # every company also has a page of its own
    companies: List[SummaryRow]
    screen: Optional[GrowthScreen]
    resource_screen: Optional[ResourceScreen]
    peers: Optional[Peers]                  # miners against their peers (list setting `peers: true`)
    backtest: Optional[Backtest]
    buy_zone: Optional[BuyZone]
    markets: List[MarketRow]
    etf_lookthroughs: List[EtfLookthrough]
    scenario_grids: List[ScenarioGrid]
    rules_note: RichText
    growth_note: RichText
    log: List[str]


# ================================================================================================= company page
class BandPoint(TypedDict):
    label: str
    value: float
    kind: Literal["buy", "value", "sell"]


class HeatGrid(TypedDict):
    title: str
    rows: List[str]
    cols: List[str]
    values: List[List[Optional[float]]]
    gaps: List[List[Optional[float]]]       # each value against today's price: value ÷ price − 1


class CurveSeries(TypedDict):
    label: str
    points: List[List[float]]               # [[x, y], ...]
    tone: str                               # blue, red, green, price, muted, ink, or a CSS colour
    dashed: bool


class CurveRule(TypedDict):
    """A reference line across the chart: at y in hlines, at x in vlines."""
    at: float
    label: str
    tone: str
    dotted: bool


class CurveMark(TypedDict):
    x: float
    y: float
    label: str
    tone: str
    square: bool


class CurveZone(TypedDict):
    """An x range shaded as a zone (buy / sell)."""
    start: float
    end: float
    tone: str


class CurveBar(TypedDict):
    label: str
    base: float                             # where the bar starts (a waterfall's running total)
    value: float
    tone: str
    text: str                               # written on or above the bar


class Curve(TypedDict):
    """A model's own chart as data (valuescreen/curve_spec.py): value against the metal price, NAV curve, value by
    growth, return by price paid (xy); the lease value bridge (bars); what the price buys (stack)."""
    kind: Literal["xy", "bars", "stack"]
    title: str
    x_label: str
    y_label: str
    x_suffix: str                           # "%" when x is a percentage
    series: List[CurveSeries]
    fill: Optional[List[int]]               # [lower, upper] series index to shade between
    hlines: List[CurveRule]
    vlines: List[CurveRule]
    marks: List[CurveMark]
    zones: List[CurveZone]
    bars: List[CurveBar]
    note: str


class PriceCaseRow(TypedDict):
    price: float
    spot: bool                              # today's spot price
    change: float                           # the case price against today's spot: -0.2 = 20% below
    values: List[float]
    price_to_nav: Optional[float]           # NAV tables: today's share price ÷ the NAV in this case; null otherwise


class PriceCases(TypedDict):
    metal: str
    unit: str                               # oz | lb
    kind: Literal["multiples", "nav"]
    headers: List[str]
    rows: List[PriceCaseRow]
    note: str


class ForwardLine(TypedDict):
    name: str
    amount: float
    taxed: bool


class ForwardYear(TypedDict):
    year: str
    oe_ps: float                            # owner earnings per share
    values: List[float]                     # at the low, high and sell multiples
    pe: Optional[float]
    basis: str
    oe_m: float
    pre_tax: float
    tax: float
    lines: List[ForwardLine]


class Consensus(TypedDict):
    year: str
    eps_pc: float                           # in the price currency
    eps: float
    currency: str
    analysts: Optional[int]
    low: Optional[float]
    high: Optional[float]
    source: str
    date: str
    pe: Optional[float]


class Forward(TypedDict):
    multiples: List[float]                  # low, high, sell
    trailing_oe: Optional[float]
    trailing_values: List[Optional[float]]
    trailing_pe: Optional[float]
    years: List[ForwardYear]
    consensus: List[Consensus]
    checks: List[str]
    currency: str                           # the company's reporting currency (the lines' amounts, in millions)


class ProfitVsPrice(TypedDict):
    grade: str
    comment: RichText
    source: Optional[str]                   # yahoo | screener | v2
    source_label: str
    page: Optional[str]                     # the Screener.in page
    report_ccy: str
    unit: str                               # m | cr
    sales_growth: Optional[float]
    profit_growth: Optional[float]
    eps_then: Optional[float]
    eps_now: Optional[float]
    profit_then: Optional[float]
    profit_now: Optional[float]
    price_growth: Optional[float]
    price_change_1y: Optional[float]
    pe_change: Optional[float]
    pe_now: Optional[float]
    roe: Optional[float]
    base_label: Optional[str]
    latest_label: Optional[str]
    years: Optional[float]


class EpsHistory(TypedDict):
    years: List[str]
    eps: List[float]
    cash_conversion: List[Optional[float]]  # cash from operations ÷ profit, same years; null where unknown


class Neighbours(TypedDict):
    previous: Optional[str]
    next: Optional[str]


class CompanyMeta(TypedDict):
    period: str
    period_end: str
    period_reported: Optional[str]
    price_date: str
    price_source: str


class CompanyPage(TypedDict):
    schema: int
    kind: Literal["company"]
    list: str
    list_title: str
    as_of: str
    ticker: str
    display_ticker: str
    name: str
    model: str
    model_label: str
    tier: Optional[str]
    signal: Signal
    action: str
    meta: CompanyMeta
    screener_url: Optional[str]
    flags: List[str]
    cards: List[Card]
    headline: RichText
    band: List[BandPoint]
    price: float
    price_ccy: str
    heat: Optional[HeatGrid]
    curve: Optional[Curve]                  # the model's main chart
    extra: Optional[Curve]                  # a second chart some models add (the lease value bridge)
    eps_history: Optional[EpsHistory]
    figures: List[Figure]
    price_cases: List[PriceCases]
    forward: Optional[Forward]
    steps: List[RichText]                   # how the value is calculated
    example: Optional[RichText]
    before_buying: Optional[str]            # 200-day average, RSI, MACD
    profit_vs_price: Optional[ProfitVsPrice]
    notes: List[str]                        # stale reason, assumptions and data notes
    sources: List[str]
    neighbours: Neighbours
    chart: Optional[str]                    # path of its price-chart file, relative to web/data/


class PriceChart(TypedDict):
    """The interactive price chart's data (price_chart.payload): bars, levels, trends and our value lines. Typed loosely
    for now: the chart component was ported as it was (the old assets/charts.js)."""
    schema: int
    kind: Literal["chart"]
    caption: str                            # under the chart: vs the 50- and 200-day averages, RSI, 52-week range, levels
    values_line: Optional[str]              # our value lines, "15x value 120.00 · …"; null = none
    data: Dict[str, Any]


# ================================================================================================= US screen
class UsRow(TypedDict):
    ticker: str
    name: str
    yahoo: str
    cik: Optional[int]
    sector: str
    industry: str
    indexes: List[str]
    signal: Signal
    action: str
    implied_growth: Optional[float]         # the yearly growth the price needs
    price: Optional[float]
    price_date: str
    price_change_1y: Optional[float]
    market_value_bn: Optional[float]
    eps: Optional[float]
    basis: str                              # which EPS was used
    nc: Optional[float]                     # net cash per share
    v0: Optional[float]                     # value with no growth
    mos: Optional[float]
    pe: Optional[float]
    roe: Optional[float]
    cash_conversion: Optional[float]
    pb: Optional[float]                     # financials: price to book ...
    fair_pb: Optional[float]                # ... against the fair multiple
    nonaccrual: Optional[float]             # lenders: nonaccrual loans ÷ loans
    nco_rate: Optional[float]               # lenders: net charge-offs ÷ loans
    fcf_yield: Optional[float]
    debt_ebitda: Optional[float]
    share_change_3y: Optional[float]
    grade: str
    flags: List[str]
    source: str                             # SEC | Yahoo
    in_files: bool                          # we hold a full company file for it
    page: Optional[str]                     # its page's route, e.g. "us-screen/AAPL"; null = no page


class SectorRow(TypedDict):
    sector: str
    n: int
    green: int
    median_growth: Optional[float]


class UsScreenPage(TypedDict):
    schema: int
    kind: Literal["us-screen"]
    title: str
    as_of: str
    counts: SignalCounts
    dcf_factor: float                       # value with no growth = EPS × this + net cash
    cheapest: List[str]                     # tickers: green, grade A or B, no flags
    sectors: List[SectorRow]
    rows: List[UsRow]
    screen: Optional[GrowthScreen]
    backtest: Optional[Backtest]
    notes: List[str]


class UsCompanyPage(TypedDict):
    schema: int
    kind: Literal["us-company"]
    as_of: str
    row: UsRow
    screen: ScreenRow
    screen_rules: Dict[str, Any]            # the thresholds named in the screen table
    eps_history: Optional[EpsHistory]
    green_growth: float                     # the buy line's growth rate
    sec_url: Optional[str]
    yahoo_url: str
    chart: Optional[str]


# ================================================================================================= miners screen
class MinerRow(TypedDict):
    ticker: str
    name: str
    yahoo: str
    signal: Signal
    action: str
    mos: Optional[float]                    # margin of safety at 12x
    metals: List[str]
    etfs: List[str]
    stage: str                              # producer | developer / explorer | physical holder
    period: str
    price: Optional[float]
    price_date: str
    price_change_1y: Optional[float]
    currency: str
    market_value_usd: Optional[float]       # US$ bn
    v12: Optional[float]                    # value at 12x
    v15: Optional[float]                    # ... and 15x
    p_ocf: Optional[float]                  # price ÷ operating cash flow
    fcf_yield: Optional[float]
    ev_ebitda: Optional[float]
    pb: Optional[float]
    net_cash_share: Optional[float]         # net cash ÷ price
    grade: str
    flags: List[str]
    in_list: Optional[str]                  # one of our lists holds it
    in_files: bool


class MinersScreenPage(TypedDict):
    schema: int
    kind: Literal["miners-screen"]
    title: str
    as_of: str
    etfs: List[str]
    counts: SignalCounts
    shortlist: List[str]
    rows: List[MinerRow]
    missing: List[str]                      # no figures from Yahoo


# ================================================================================================= model portfolios
class Holding(TypedDict):
    ticker: str
    name: str
    yahoo: str
    sleeve: str
    sleeve_label: str
    etf: bool
    market_value_bn: Optional[float]
    weight: float
    target_weight: float
    entry: Literal["full", "third"]
    why: str
    momentum: str
    volatility: Optional[float]
    max_fall: Optional[float]
    score: float
    buy_level: Optional[float]
    exit_rule: str
    flags: List[str]
    source: str
    source_page: Optional[str]              # the page it came from, e.g. "core/FNV" or "us-screen"


class Sleeve(TypedDict):
    key: str
    label: str
    target: float
    now: float
    names: int


class NextInLine(TypedDict):
    ticker: str
    sleeve_label: str
    score: float
    why: str


class PortfolioRisk(TypedDict):
    volatility: float
    max_fall: float
    return_1y: float
    covered: float


class ModelPortfolioPage(TypedDict):
    schema: int
    kind: Literal["model-portfolio"]
    profile: str
    title: str
    blurb: str
    as_of: str
    weights: Dict[str, float]               # value / quality / momentum
    max_weight: float
    sleeves: List[Sleeve]
    holdings: List[Holding]
    in_stocks: float                        # weight in full stock positions (ETFs and thirds' waiting cash excluded)
    waiting: float                          # in T-bills for the rest of the 'thirds'
    risk: Optional[PortfolioRisk]
    next: List[NextInLine]
    excluded: Dict[str, int]                # reason → how many
    notes: List[str]


# ------------------------------------------------------------------------------------------------- for other projects
class EmbeddedCompany(TypedDict):
    """One company page with its price chart in the same file, for a page outside the site that draws it with the
    built company-page file (web/src/embed/, built into valuescreen/embed/vs-company.js). Written by
    `valuescreen run --tickers … --pages <name> --out <folder>` as <folder>/<name>/<TICKER>.json; portfolio-manager
    puts it on its holding pages."""
    schema: int
    kind: Literal["embedded-company"]
    page: CompanyPage                       # its `chart` path is None: the chart is the field below
    chart: Optional[PriceChart]


# ================================================================================================= private pages
# Written to web/data-private/ and shown only by the private, local build (tools/private_site.sh); never published.
class DecisionReview(TypedDict):
    """One decision with what the screener said then and says today (buy_zone.review)."""
    date: str
    ticker: str
    decision: str                           # buy, add, hold, wait, skip, trim, sell, review, rule
    note: str                               # why
    revisit: str                            # what would change your mind
    price: Optional[float]                  # then: the price acted at, or the last close
    currency: str
    value: RichText                         # then: the value as the list showed it ("" in older entries)
    value_low: Optional[float]
    signal: Optional[Signal]
    action: str
    now_price: Optional[float]              # today, from this run
    now_currency: str
    now_value: RichText
    now_value_low: Optional[float]
    now_signal: Optional[Signal]
    now_action: str
    change: Optional[float]                 # the price since, as a fraction
    verdict: Literal["right", "wrong", ""]  # the price moved the way the call wanted (2% or more), or not


class DecisionsPage(TypedDict):
    """A list's whole decision log (buy_zone.py), not only the entries marked public, each against today's figures;
    with the buy zone and review lists where the list has them."""
    schema: int
    kind: Literal["decisions"]
    list: str
    title: str                              # the list's title
    as_of: str
    file: str                               # the log it reads: data/private/decisions/<list>.yaml
    log: List[DecisionReview]               # newest first
    buy_zone: Optional[BuyZone]             # lists with buy_zone: true (core)


class ResearchLevel(TypedDict):
    """A support or resistance level from a capture: one price (lo = hi) or a zone."""
    lo: float
    hi: float
    tf: str                                 # the chart it was drawn on: D daily, W weekly, M monthly


class ResearchRule(TypedDict):
    """An IF / THEN rule from the capture, and how close the price is to triggering it."""
    asset: str
    when: str                               # below | above
    lo: float                               # the trigger level (a zone when lo < hi)
    hi: float
    then: str
    price: Optional[float]
    gap: Optional[float]                    # how far the price still has to move (- fall, + rise); null = no price
    status: Literal["triggered", "near", "waiting", "no price"]


class ResearchOurs(TypedDict):
    """Our own valuation of the asset, when it is one of our companies."""
    signal: Optional[Signal]
    action: str
    summary: str                            # margin of safety, the growth the price needs, buy / add / value / sell
    link: Optional[str]                     # its company page in the site, e.g. /core/AEM


class ResearchWeek(TypedDict):
    """The asset in one capture: its levels and stance that week."""
    date: str
    support: List[ResearchLevel]
    resistance: List[ResearchLevel]
    stance: str


class ResearchAsset(TypedDict):
    key: str                                # the capture's name for it: a ticker, GOLD, a ratio
    name: str
    kind: str
    symbol: Optional[str]                   # its Yahoo symbol
    price: Optional[float]                  # the latest close (a ratio for ratio charts)
    stance: str                             # their view
    support: List[ResearchLevel]
    resistance: List[ResearchLevel]
    targets: List[ResearchLevel]            # tf is "" – targets have no chart
    nearest_support: Optional[ResearchLevel]
    support_gap: Optional[float]            # from the price to it (0 = inside the zone)
    nearest_resistance: Optional[ResearchLevel]
    resistance_gap: Optional[float]
    rules: List[ResearchRule]
    notes: List[str]
    ours: Optional[ResearchOurs]
    compare: List[str]                      # "agree: …" / "conflict: …"
    changes: List[str]                      # since the previous capture
    history: List[ResearchWeek]             # every capture with the asset, oldest first; empty with one capture
    chart: Optional[str]                    # its price-chart file, relative to web/data-private/


class ResearchCounts(TypedDict):
    triggered: int
    near: int
    agree: int
    conflict: int


class MacroNote(TypedDict):
    name: str
    text: str


class ResearchPage(TypedDict):
    """One week's research capture next to our own valuation (research.py): web/data-private/research/<date>.json."""
    schema: int
    kind: Literal["research"]
    date: str                               # the capture's date
    title: str
    weeks: List[str]                        # every capture's date, oldest first (a week has a page once it is run)
    near: float                             # within this of a level or trigger counts as near (0.03)
    counts: ResearchCounts
    rules: List[ResearchRule]               # every rule, the closest to triggering first
    assets: List[ResearchAsset]
    themes: List[str]
    macro: List[MacroNote]


# ================================================================================================= what changed
class ChangeEvent(TypedDict):
    date: str
    ticker: str
    display_ticker: str
    name: str
    link: str                               # its company page, or its list's page
    kind: Literal["signal", "zone"]         # a signal change between runs | a buy- or sell-zone alert alone
    before: Optional[Signal]                # signal changes only
    after: Optional[Signal]
    text: str                               # the zone alert, if any: "buy – start, $17.30 at or below the buy level $18.30"
    tone: Literal["green", "blue", "red", ""]


class NearBuy(TypedDict):
    ticker: str
    display_ticker: str
    name: str
    link: str
    list_title: str                         # the first list that has it (core first)
    status: Literal["green", "held", "near"]   # green | at or below the buy level but held at blue | within 5% above it
    price: float
    price_ccy: str
    buy_level: Optional[float]
    gap: Optional[float]                    # price ÷ buy level − 1
    signal: Signal
    action: str
    caps: List[str]                         # why it is held at blue


class ResultDue(TypedDict):
    ticker: str
    display_ticker: str
    name: str
    link: str
    date: str                               # the next results date in the company file
    overdue: bool                           # out (or due) but not yet read into the file
    label: str                              # the period the file holds now


class ChangesPage(TypedDict):
    """The top of the home page (changes.py): web/data/changes.json, rewritten after every list run."""
    schema: int
    kind: Literal["changes"]
    as_of: str
    since: str                              # events from this date on
    window_days: int
    events: List[ChangeEvent]               # newest first
    near_buy: List[NearBuy]                 # by list (core first), then green, held, near; cheapest first
    results: List[ResultDue]                # overdue first, then by date


# Every page type, for tools/site_types.py and the tests.
PAGES = (ListPage, CompanyPage, PriceChart, UsScreenPage, UsCompanyPage, MinersScreenPage, ModelPortfolioPage,
         EmbeddedCompany, DecisionsPage, ResearchPage, ChangesPage)
