# Value Screener – architecture

What the system does, how the parts fit together, what is built and what is next. Updated 26 Dec 2026.
The rules are in [PROJECT_INSTRUCTIONS.md](../PROJECT_INSTRUCTIONS.md); how to run everything is in the
[README](../README.md); how companies are valued, in plain English, is in
[Valuation_Overview.pdf](Valuation_Overview.pdf) (short) and [Valuation_Guide.pdf](Valuation_Guide.pdf) (detailed).

![Architecture overview](architecture.png)

**Legend:** solid boxes are built and in use · dashed boxes are agreed and next · the red area is private and never
leaves your machine (git ignores it, and the site is built only from the public page data).

## 1. The idea in one line

Value from the latest **reported** numbers (no forecasts, no targets), compared with today's **price** – the Rick Rule
way – with a margin of safety before buying, and the same rules applied every time.

## 2. The whole system

```mermaid
flowchart LR
  classDef done fill:#F5F4F1,stroke:#2B6CB0,stroke-width:2px,color:#111
  classDef next fill:#FFFFFF,stroke:#2B6CB0,stroke-width:2px,stroke-dasharray:6 4,color:#111
  classDef priv fill:#FDECEC,stroke:#C53030,stroke-width:2px,stroke-dasharray:6 4,color:#111
  classDef pub fill:#EAF7EF,stroke:#2F855A,stroke-width:2px,color:#111

  subgraph SRC["Sources"]
    REL["Company results releases<br/>(read by you or Claude)"]:::done
    YF["Yahoo Finance<br/>prices · statements · dividends"]:::done
    SEC["SEC EDGAR bulk facts<br/>(weekly, ~1.4 GB)"]:::done
    SIN["Screener.in<br/>(Indian companies · lenders' NPA)"]:::done
    IDX["Index & ETF lists<br/>Wikipedia · NSE · VanEck · Global X · Amplify · Sprott"]:::done
    LT["Long-term monthly series<br/>Cameco uranium spot · World Bank · IMF"]:::done
    WR["Your weekly research report"]:::priv
  end

  subgraph STORE["Stores"]
    CF["Company files (YAML, in git)<br/>data/companies · data/miners · data/nifty50"]:::done
    CFG["config.yaml + lists<br/>spot · FX · tiers · zones"]:::done
    FDB["output/us/us_facts.sqlite<br/>SEC facts · 6y closes · runs"]:::done
    CACHE["Screen caches · runs.json · signals_log.csv"]:::done
    PDB["output/prices.sqlite<br/>10–20y daily OHLCV · splits · dividends"]:::done
    RES["data/private/research/*.yaml<br/>levels · stance · notes"]:::priv
    DEC["data/private/decisions/*.yaml<br/>decision log"]:::priv
  end

  subgraph ENG["Engine (pure Python)"]
    MOD["Valuation models<br/>producer (reserve-life cut) · cash-flow · developer NAV · physical NAV<br/>growth reverse DCF · leases · liquid"]:::done
    RUL["Rules<br/>zones · signals · tiers · caps · flags · Nifty v2 · bad loans"]:::done
    PVP["Profit vs price<br/>grades A–D"]:::done
    QS["Quick screens<br/>miners (~270) · S&P 500 + Nasdaq-100 · NSE<br/>Midcap 150 growth screen"]:::done
    MP["Model portfolios<br/>balanced · resources value-first"]:::done
    TA["Chart analytics<br/>SMA 20/50/200 · RSI · swing levels · auto trend lines<br/>markets: commodities, DXY, ETFs (price only)"]:::done
    MRG["Research merge<br/>their levels vs our value"]:::priv
  end

  subgraph OUT["Page data (web/data/, JSON, rebuilt by every run)"]
    FULL["Each list: summary + a page per company<br/>value · profit vs price · markets"]:::done
    SCR["Screens<br/>miners · US · Nifty"]:::done
    MPR["Model portfolios"]:::done
    CH["Price-chart data<br/>per company"]:::done
    PRIV["web/data-private/ → private site<br/>research · decisions (+ weekly brief)"]:::priv
  end

  subgraph PUB["Published"]
    REP["Svelte app (web/) → static site<br/>uploaded to Cloudflare after every run"]:::pub
  end

  REL --> CF
  YF --> CF & CACHE & FDB & PDB
  SEC --> FDB
  SIN --> CF
  IDX --> QS
  WR --> RES
  CF & CFG --> MOD --> RUL --> FULL
  CF --> PVP --> FULL
  FDB & CACHE --> QS --> SCR
  QS & RUL --> MP --> MPR
  PDB & LT --> TA --> CH
  RUL --> CH
  RES -- "public levels only" --> CH
  RES & RUL --> MRG --> PRIV
  FULL & SCR & MPR & CH --> REP
```

## 3. Layers

### Sources
| Source | What it gives | Used by | How often |
|---|---|---|---|
| Company results releases | production, realised prices, AISC, earnings, D&A, sustaining capex, cash, debt | full company files | each quarter, via `update_results.py` or in chat |
| Yahoo Finance (yfinance) | prices, statements, dividends, FX | prices, quick screens, profit vs price, model portfolios, price history (next) | daily |
| SEC EDGAR bulk "company facts" | official US filings, incl. lenders' loans, allowance, nonaccrual loans, charge-offs | S&P 500 / Nasdaq-100 screen | weekly |
| Screener.in | Indian consolidated figures (Nifty v2), 5-year growth, the shareholding pattern (promoters, FIIs, DIIs); for lenders, quarterly gross / net NPA % (standalone page for banks) and loans | Nifty 50 and Midcap 150 company files | quarterly |
| Wikipedia, NSE, ETF providers | index and ETF membership | universes for the quick screens | when refreshed |
| Cameco uranium price page; World Bank, IMF (`data/longterm`) | month-end uranium spot from 1988; monthly gold, silver from 1960 | Markets charts (uranium), long-term charts in the research report | weekly (uranium, in `/weekly`) |
| Your weekly research report | support / resistance, targets, stance, notes | private research report; plain levels on public charts | weekly, **private** |

### Stores
| Store | Contents | In git? |
|---|---|---|
| `data/companies/*.yaml`, `data/miners/companies`, `data/nifty50/companies` | one file per company: the reported quarter, shares, balance, metals, sources, assumptions; the price on the day it was last updated | yes |
| `data/lists/*.yaml`, `data/etfs/*.yaml`, `config.yaml` | lists (incl. price-only markets), ETF look-throughs, spot, FX, tiers, zones, multiples | yes |
| `data/longterm/*.csv` | monthly gold and silver (World Bank), uranium (IMF), uranium spot (Cameco) | yes |
| `output/us/us_facts.sqlite` | SEC facts with filing dates (point-in-time), 6 years of closes, splits, each run's verdicts | no (rebuildable) |
| `output/*/screen_cache`, `runs.json`, `signals_log.csv` | cached Yahoo figures, previous-run figures, signal history | no |
| `output/prices.sqlite` | 10 years of daily open/high/low/close/volume, splits, dividends, currency – core, tech, oil, promoted miners; and the latest close of every company (`latest`), which runs use over the company file's price | no (rebuildable, ~12 MB) |
| `data/private/research/<date>.yaml` | each weekly report captured per stock and metal | **no – private** |

### Engine (`valuescreen/`)
| Module | Job |
|---|---|
| `loader.py`, `settings.py` | read and validate company files, lists, config (each model checks its own fields); last-12-month earnings. `settings.py`: FX and tiers – the lookups the models need, kept apart from file reading |
| `types.py` | the shape of a valuation result as typed dicts – for editors and type checkers; a test fails if the engine produces an undeclared key |
| `alerts.py` | price alerts: each `--alerts` run (the daily job) compares every company's zone with the last one recorded (`output/alerts.json`) and sends a Mac notification for each change, logged in `output/alerts.log` |
| `dilution.py`, `runway.py` | fully diluted shares (options, warrants, units, convertibles in the money; applied in `models.value_company`) and cash runway (flag and blue cap) |
| `models.py`, `leases.py` | the valuation models (producer / streamer / royalty, with the reserve-life cut, oil cash-flow, developer NAV, physical NAV, growth reverse DCF at 10% US / 12% India, contracted leases, liquid assets) |
| `rules.py`, `v2.py` | zones (a band plus details; the text is written from them), signals (green / blue / red), buy and add levels, flags, stale-data check; Nifty v2 earnings data |
| `growth_screen.py` | the growth screen – Dr. Amit Gupta's filter and rules – one set of rules (`judge`) with an adapter per market: India (Midcap 150, Nifty 50 – P/E ≤ 15, EPS growth ≥ 20% over 5 and 3 years, 5-year return ≥ 12%, promoter flags) and the US (a little more liberal – P/E ≤ 18, growth ≥ 15%, return ≥ 10%, insiders shown); shortlist and near misses at the top of the report. `apply_filters` adds the settings panel's default switches (`growth_screen.default_filters`: promoter rule, no government-owned, the list only, no cyclicals) so the page, its answer and the backtest read as the panel does at its defaults. `quality_figures` / `quality_guards`: the quality check (ROE and debt to equity from `v2.balance_annual`, financials apart) – off by default, on for the Nifty 50 via its `screen_rules` |
| `buy_zone.py` | core's buy-zone and review lists: valuation green, price ≤ 5% above the nearest support (auto or watched), 14-day RSI < 30 – all three = buy zone, two = review – from the chart data; the private decision log (`data/private/decisions/<list>.yaml`, public entries only on the report) |
| `resource_screen.py` | the resource screen for core, oil and miners: price ≤ fair value (15x owner earnings at spot), still ≤ it with the metal 20% lower, volume growth ≥ 5% (revenue growth less the metal-price change), ≥ 10% a year over a 5-year hold; NAV models on their NAV rules |
| `price_cases.py` | price cases for lists with `price_cases: true` (core, watchlist, miners): the value at the fixed metal prices in `config.yaml` `price_cases:` and at spot ± `price_case_moves` (−20% / +20%) – the company's own model re-run with one metal moved, the others at spot. 12x / 15x / 25x for producers and royalties (each metal ≥ 15% of metal revenue), NAV for developers and physical holders. A company whose realised price lags spot (Cameco) carries a `price_sensitivity:` block – its own MD&A table of realised price at each spot price, pounds sold and bought, royalty, tax – used by `models.curve_delta_ps`, which is zero at today's spot. Nothing for companies without a sensitivity in their file (Ivanhoe, oil). Shown on the company page as "assumption, not reported"; the trailing value stays the headline |
| `peers.py` | the peer table for lists with `peers: true` (core, watchlist, miners): miners grouped by the file's `sector` (gold, silver, copper, uranium producers; royalties; developers; physical holders – liquid, oil and tech left out). EV = market value − net cash in US$; a year's output and reserves converted to the main metal at spot (`metals:` units × `per_year`, or `reserves.yearly_production`; reserves per metal, one figure, or `life_years` × output, noted). Producers: EV per unit of output and of reserves, reserve life, price ÷ value at 12x, margin over AISC, net debt ÷ earnings; nav kinds: price ÷ NAV, implied metal price, runway. Group medians from three or more figures. Informs only – no signal uses it |
| `forward.py` | forward estimates for companies whose file has a `forward:` block (Cameco, Alamos, Agnico Eagle, Wheaton, Franco-Nevada, Royal Gold): owner earnings for coming years built line by line from the company's own outlook, capital plan and contract table (pre-tax lines, tax, after-tax lines; uranium gross profit from its contract table at today's spot; a miner's guided output × (spot − guided AISC), with sustaining capital added back and D&A taken off before tax; a stream's ounces × (spot − cash cost), a royalty's × spot, with depletion kept as a cost as in its trailing figure), value at 12x / 15x / 25x, the `checks:` against reported figures and consensus, and analyst consensus EPS as a reference row. Run in `engine.run`; shown on the company page (`site/lists._forward`); never changes the headline value, signal or screen |
| `backtest.py` | how the growth screen's rules did: picks 5, 4, 3 and 2 years ago with only the data known then, returns since against all screened and the index, and the growth-of-1 curve for the chart. India (`run`): the company files, returns with dividends, Nifty 50 / Midcap 150. US (`run_us`): each company rebuilt from the SEC figures filed by the start date, the price on the share basis of then, price-only returns against the S&P 500 (US screen page) or the Nasdaq-100 (tech). `python -m valuescreen backtest --list X` and a section after the screen (`site/lists.backtest`, the curve drawn by the app) |
| `screening.py` | the screening rules, one copy for the full valuation and the US / miners screens: earnings basis (cyclical, financial, history break), growth and multiple bands, blue caps, colours |
| `asset_quality.py` | bad loans at banks and other lenders: adjusted book value, warning signs that cap at blue (India and US) |
| `profit_vs_price.py`, `growth_data.py`, `screener.py` | profit growth vs price growth and its A–D grade; Yahoo and Screener.in fetching, or (`profit: local`, Midcap 150) the company files' EPS and the stored prices with no downloads |
| `miner_screen.py`, `etf_holdings.py` | miners quick screen from ETF holdings |
| `us_screen.py`, `us_fundamentals.py`, `us_universe.py`, `sec.py`, `factsdb.py` | S&P 500 / Nasdaq-100 screen from SEC figures, with its database (facts keep their `filed` date for the backtest; every split since listing, loaded once per ticker by `tools/screen_us.py`); the companies that get a page (shortlist, near misses, green signals), their insiders and their 20-year price-chart data with our value lines |
| `model_portfolio.py` | candidates from every screen, value / quality / momentum scores, sleeves, sizing, risk |
| `technicals.py`, `prices.py`, `history.py` | 200-day average, RSI, MACD; live prices, and the hand-entered ones (uranium, zinc, lead: `spot_manual:` date and source; `manual_spot` lists their age, uranium follows Cameco's month-end series when newer); previous-run figures |
| `pricedb.py` | the price-history database: bars, splits and dividends, weekly / monthly resampling |
| `chart_levels.py`, `price_chart.py` | SMA 20/50/200, RSI(14), swing highs and lows, support / resistance, automatic trend lines (incl. channel edges and two-touch lines); the price-chart data every page draws |
| `markets.py`, `longterm.py` | price-only list entries (gold, silver, uranium, WTI, DXY, ETFs): price facts and charts for the Markets section; the long-term monthly series and the Cameco uranium refresh |
| `research.py` | private: the weekly capture's levels, rules and stance against today's price and our valuation; trend lines and chart patterns; the private report |

### Outputs (`valuescreen/` and `web/`)
| Module | Output |
|---|---|
| `site/` | every public page as data for the Svelte app: one JSON file per page and per company in `web/data/` (lists, US screen and its company pages, miners screen, model portfolios), price-chart data in separate `.chart.json` files. `schema.py` holds every shape as TypedDicts – each file is checked against it as it is written (exact keys) and `tools/site_types.py` generates `web/src/lib/types.ts` from it. `lists.py`, `screens.py`, `portfolios.py` build the pages; `changes.py` the home page's "what changed" (signal changes, zone alerts, names near buy levels, results out or due – rewritten after every list run); `parts.py` the pieces several share (screen quality cell, the panel's rules and funnel, the backtest panel data, `ReportExtras` – what a list run hands the page writers); `out.py` checks and writes. Python writes every figure and sentence; sentences travel as RichText (`**bold**` and line breaks only), numbers stay raw. Written by `cli.py`, `screen_us.py`, `screen_miners.py` and `model_portfolio.py` |
| `web/` | the site: a SvelteKit app prerendered to static pages from `web/data/` – the home page, each list with a page per company (`/core/AEM`), the Indian lists in three tabs (*Dr. Gupta's screen · N*, *Value vs price*, *Growth priced in*, the tab in the address), the US screen and its company pages, the miners screen, the model portfolios. Charts are drawn in the browser from the data: the price chart (Lightweight Charts v5: RSI, candles D / W / M, SMA 20/50/200, support / resistance, trend lines, value / buy / add / sell lines, E / D / S markers) and each model's own charts (`curve_spec.py`). `web/src/lib/screen.ts` is the growth screen's settings panel: it recomputes the screen exactly as `growth_screen.py` does, keeps the settings in the address and re-picks the backtest – tested against Python in Node (`tests/test_screen_panel.py`). Every page ends with the disclaimer and copyright line |
| `embed/vs-company.js` | the company page as one classic script, built from the app's own components (`npm run build:embed`): `run --pages <name> --out <folder>` writes `<folder>/<name>/<ticker>.json` beside it, and portfolio-manager's holding pages draw them with `ValueScreener.mountCompany` |
| `kinds/` | one class per valuation model – producer (and cash-flow), developer, physical, growth, leases, liquid – owning its zone, headline, calculation steps, worked example, key figures, cards, main chart as data (`curve_data`, `extra_data`, built with `curve_spec.py`), heatmap grid, band and price-chart lines; the pages ask the model instead of checking which one it is |
| `fmt.py`, `style.py`, `wording.py` | text formatting; the palette; the shared words and notes |
| `report.py` | ranked CSV, signal log, the cross-company scenario grids |

### Commands (`tools/` and `python -m valuescreen`)
| Command | Does |
|---|---|
| `python -m valuescreen run --list <core/tech/oil/miners/nifty50> --live-metals` | full valuations → the list's page data in `web/data/lists/`; `--live-metals` fetches today's metal prices (share prices from the price database), `--live` share prices too |
| `update_prices.py` | the latest close of every company into `output/prices.sqlite` (table `latest`) – finished trading days only, so a market still open gives its previous close; runs use it over the file's price, so company files change only with new results |
| `update_results.py`, `fetch_screener.py`, `add_companies.py` | keep company files current |
| `draft_results.py` | US companies: drafts the latest quarter filed with the SEC (company facts API: period, net income or diluted EPS, diluted shares, cash, debt) into `output/drafts/`, with what to check – cash and debt counted the way the file's own last quarter was, worked out from the same filings; `--apply TICKER` writes it, refused while something needs a hand. The weekly job runs it |
| `signal_scorecard.py` | every entry into a buy or sell zone in the signal logs, its return to the latest run against all companies logged in both runs → `output/signal-scorecard.md` and the weekly brief |
| `screen_miners.py [--promote]`, `screen_us.py`, `screen_universe.py`, `make_etf_list.py`, `make_nse_list.py` | quick screens and their universes |
| `model_portfolio.py` | the two model portfolios |
| `update_history.py` | load and update the price history |
| `research.py` | build the private research report's data (`web/data-private/research/<date>.json` and its charts) |
| `private_site.sh` | the private pages (research, decision logs) in a local build of the whole site – `output/private/site/`, served on 127.0.0.1:4174; never published |
| `decide.py` | add an entry to the private decision log of the list that has the company: the decision, why, what would change your mind (`--revisit`), and what the screener said that day (price, value, signal from the list's last run); `--public` to show it in the report |
| `weekly.py` · `/weekly` | the whole routine and the weekly brief; the Claude Code skill adds results updates, the news check and the research capture |
| `update.sh` · `prune_reports.py` | prices, the history of the lists it runs (and the research symbols) and those lists' reports in one go – the other lists' history is the weekly job's; delete the dated HTML copies older runs left in `output/` (newest 15 of each kept) and keep the last 30 runs in each job log |
| `scheduled.sh` · `one_at_a_time.sh` | the two launchd jobs: daily (`update.sh core watchlist`, then `publish_site.sh`) Mon–Fri 09:30 with hourly retry slots to 13:30, weekly (`weekly.py`) Sat 10:00 with slots to Sunday 14:00, each then `prune_reports.py`. A slot runs only if `ready_to_run.sh` agrees: not yet done today / this week (`output/.done-*`), the Mac fully awake (`pmset -g systemstate` has graphics: a closed lid or a background dark wake means seconds-long wakes and a crawl), Yahoo answering. They run one at a time under a lock (`output/.run.lock`): a job that finds the other running waits for it (up to 4 hours), and a lock whose process has gone is taken over. `screen_us.py` run by hand takes the same lock. A failed job sends a Mac notification naming its log (`VS_NO_NOTIFY=1` stops it) |
| `publish_site.sh` | build the app from `web/data/` and upload it to Cloudflare (`wrangler.jsonc`); refuses when a report has no data or the build fails. The daily job runs it after a good run, `weekly.py` as its last step when the tests pass; the token and account ID come from the Keychain |
| `commit_run.sh` | commit only a run's changed inputs (company files, long-term series, ETF holdings) as its own commit; code left out and listed. Not needed to publish |

## 4. Banks and other lenders

A lender's book value and earnings are only as good as its loans, so financials get one more step after the v2 rule
(average of 12-month EPS and book value × 5-year ROE, no net cash):

```mermaid
flowchart LR
  classDef done fill:#F5F4F1,stroke:#2B6CB0,stroke-width:2px,color:#111
  SI["Screener.in<br/>gross / net NPA % by quarter<br/>loans (latest balance sheet)"]:::done --> FS["fetch_screener.py<br/>→ v2.asset_quality in the company file"]:::done
  SE["SEC facts<br/>loans · allowance · nonaccrual<br/>net charge-offs · provisions"]:::done --> UF["us_fundamentals.credit()"]:::done
  FS & UF --> AQ["asset_quality.py<br/>bad loans not provided for, per share<br/>warning signs"]:::done
  AQ --> V["Value<br/>adjusted book × 5-yr ROE<br/>P/ABV vs fair P/B"]:::done
  AQ --> C["Signal<br/>capped at blue · flags<br/>off the US shortlist"]:::done
```

| | India (Nifty 50) | US (S&P 500 / Nasdaq-100 screen) |
|---|---|---|
| Bad loans taken off book | net NPA % × loans | nonaccrual loans − allowance, if positive (CECL already reserves lifetime losses) |
| Warning signs (cap at blue) | net NPA > 2%, gross NPA > 5%, coverage < 60%, gross NPA up > 0.5 pts in 4 quarters | nonaccrual > 2% of loans, allowance < nonaccrual, net charge-off rate up > 50% on a year earlier |
| Data quirks | banks fill NPA rows only on the standalone page; Screener's "Loans n Advances" is used only when ≥ 40% of assets, else Other Assets − cash (an upper bound) | not every bank tags nonaccrual loans or charge-offs (e.g. WFC, AXP); missing figures mean no check, not a pass |
| Thresholds | `asset_quality` in `config.yaml` | same block |

Capital ratios (CAR / CET1) are in neither source, so they are still checked by hand.

## 5. Public and private

```mermaid
flowchart LR
  classDef priv fill:#FDECEC,stroke:#C53030,color:#111
  classDef pub fill:#EAF7EF,stroke:#2F855A,color:#111
  W["Weekly report"]:::priv --> R["data/private/research/*.yaml"]:::priv
  R --> P["private site: /private/research/&lt;week&gt;<br/>levels · targets · stance · trade ideas · notes · their view vs ours"]:::priv
  R -- "support / resistance prices only,<br/>no source name, no notes" --> C["Public charts<br/>'watched levels'"]:::pub
  C --> G["web/data/ → the site (uploaded from the Mac)"]:::pub
```

- `data/private/` and `output/private/` are in `.gitignore`, and the site is built only from `web/data/`.
- On public charts only plain support and resistance prices appear, as dashed "watched levels" with no source named.
  Targets, stops, stance, trade ideas, thesis and the source stay private. A level can be forced either way with
  `public: true / false` in the weekly file.
- The decision log (`data/private/decisions/`) is private; only entries marked `public: true` appear on the core
  page. The full log is on the private site's `/private/decisions/<list>`.
- Holdings quantities and cost basis, if ever added, are private too.
- The app's data follows the same line: public pages in `web/data/`, private ones in `web/data-private/` (in
  `.gitignore`, never deployed). The public list data carries only the decisions marked `public: true`.
- The private pages are a separate, local build of the app (`tools/private_site.sh`, `VS_PRIVATE_DIR`): the published
  build has no private pages (their routes get their pages only from `web/data-private/`), the private build goes to
  `output/private/site/` and never to `web/build/`, and `publish_site.sh` refuses a build with a private page in it.

## 6. The weekly routine (`tools/weekly.py`, `/weekly`)

```mermaid
flowchart TD
  A["1 Prices & spot<br/>update_prices · update_history · uranium spot"] --> B["2 Results<br/>companies that reported → company files"]
  B --> C["3 News & risk check<br/>guidance · dilution · M&A · royalties · jurisdictions"]
  C --> D["4 Screens<br/>miners · US · promote 2–3 new names"]
  D --> E["5 Capture your report<br/>→ data/private/research"]
  E --> F["6 Reports<br/>core · tech · oil · miners · model portfolios · private research"]
  F --> G["7 Weekly brief<br/>signal changes · levels crossed · next week's results"]
  G --> H["8 Tests · you review · you commit"]
```

## 7. Status

| Area | Status |
|---|---|
| Valuation models, rules, tiers, signals, flags (Valuation Playbook) | built |
| Bad loans for lenders – adjusted book, NPA / nonaccrual / charge-off warning signs (Nifty 50 and US screen) | built |
| Full report per list with a page per company (PDFs dropped Nov 2026; HTML replaced by the app Dec 2026) | built |
| Lists: core, tech, oil, miners (promoted: BTG, KGC, OGC), Nifty 50 | built |
| Miners quick screen from seven ETFs (~270) | built |
| S&P 500 / Nasdaq-100 screen from SEC figures, with database | built |
| Model portfolios: balanced, resources value-first (≤ 15 names, market value) | built |
| Growth screen – Dr. Amit Gupta's filter and rules: Nifty Midcap 150 and Nifty 50 (India), S&P 500 / Nasdaq-100 and tech (US, more liberal); settings panel, backtest 5–2 years back, profit vs price from stored data | built |
| Screen pages answer first: who passes, near misses on one line, five rules and the funnel in plain words, backtest below the results, sliders and method folded; disclaimer and copyright on every page | built |
| Nifty 50 / Midcap 150 in three tabs (Dr. Gupta's screen · value vs price · growth priced in); the panel open with every switch on by default, the backtest and its chart at the same defaults; rules folded under a live summary line | built |
| Core buy-zone and review lists (green + near support + RSI < 30) with a private decision log | built |
| Decision log v2 (Dec 2026): any list; each entry keeps the price, value and signal of the day and what would change your mind; the private page holds every call against today's figures (`buy_zone.review`) | built |
| Home page opens with "What changed" (Dec 2026): the week's signal changes and zone alerts, names at or near their buy levels by list, results out or due | built |
| Publishing: the app on Cloudflare, uploaded from the Mac after each run; the old `….html` addresses redirect | built |
| **Stage 1** – price history for core, tech, oil and promoted miners (49 symbols, 10 years daily) | built |
| **Stage 2** – charts in the public reports: candles, SMA 20/50/200, RSI, volume, auto trend lines and levels, value / buy / add / sell lines, E / D / S markers (watched levels follow with stage 3) | built |
| **Stage 3** – private research: weekly capture, private report (rules near / triggered, agree / conflict with our valuation, charts with their levels), plain watched levels on public charts; every chart in the report redrawn – their levels and trend lines on the timeframe they were drawn on, ratio charts (gold ÷ silver, SILJ ÷ GDX, uranium ÷ gold …) and past stretches (silver 1971–80) | built |
| **Stage 4** – weekly routine: `tools/weekly.py` (all steps + brief) and the `/weekly` skill (results, news, capture) | built |
| Site data for the Svelte app: every public page as JSON in `web/data/`, checked against a typed schema (`valuescreen/site/`), TypeScript types generated for the app | built |
| Svelte app in `web/` (SvelteKit, static): every public report ported – lists with a page per company, the Indian lists' tabbed screen, US screen and company pages, miners screen, model portfolios – with the price chart (Lightweight Charts v5) and each model's charts drawn from data (`curve_spec.py`); checked side by side against the Python pages | built |
| Switch-over: Cloudflare builds and serves the app, `reports/` is gone, the Python page code is deleted (matplotlib now only draws the docs); portfolio-manager's holding pages draw the screener's company page from `vs-company.js` | built |
| Publish every run from the Mac without a commit (`publish_site.sh` at the end of the daily and weekly jobs; page data out of git) | built |
| Daily prices out of the company files: closes in `output/prices.sqlite`, so a company file changes only with new results | built |
| One run at a time: the daily and weekly jobs share a lock (`tools/one_at_a_time.sh`), so a late wake runs them one after the other; `screen_us.py` run by hand takes it too, and the US database waits a minute for another write | built |
| **Stage 5** – private pages in the app: the research report (each week's capture) and the decision logs, as a local-only build from `web/data-private/` (`private_site.sh`); the last Python HTML (`page.py`, `assets/`, `vendor/`) deleted, so Python writes only data. The portfolio pages are portfolio-manager's own app | built |
| Reserve life for producers: `reserves:` in the company file (core producers and royalties that publish one), multiples cut below 10 years (`models.reserve_life`, `cut_multiples`); the daily and weekly jobs fetch only metal prices live (`--live-metals`), share prices come from the stored closes | built |
| Peer comparison for miners, step 1 (`peers.py`): a table per group on core, watchlist and miners – EV per ounce of output and reserves, price ÷ value or NAV, margin over AISC, against the group median; the README and this document as site pages (`/readme`, `/architecture`) | built |
| Metal-price sensitivity (price cases at spot ± 20% on core, watchlist and miners) and price alerts (a Mac notification from the daily job when a company changes zone) | built |
| `metals:` blocks for Ivanhoe (copper, zinc), Kazatomprom (uranium, with `pass_through:` for its contract book), Zijin and Chifeng (gold, copper; from secondary sources, labelled); hand-entered metal prices dated and flagged when old; US results drafted from SEC filings; the signal scorecard; a notification when a scheduled job fails | built |
| Juniors: fully diluted shares (`dilution:`, options, warrants, units and convertibles in the money) and cash runway (`runway:`, cash ÷ quarterly spending; under 4 quarters flagged and held at blue) – ABRA, NXE, DNN | built |
| Price cases on core (gold, silver, uranium; Cameco on its own contract table) and forward estimates from the company's own guidance (Cameco, Alamos, Agnico Eagle, Wheaton, Franco-Nevada, Royal Gold; IAMGOLD, the other producers, Metalla and Freehold when 2027 guidance comes out in Jan–Feb 2027, Ivanhoe after its March 2027 mine plan) | built |
| Later – capital ratios for lenders (CAR / CET1: not in Screener.in or the SEC bulk facts), US tangible book (less goodwill) | ideas |
| To do – gaps against paid services: insiders, portfolio tracking (see [section 10](#10-to-do--gaps-against-paid-services)) | to do |
| Later – Markets page (ratios such as SILJ/GDXJ, URNM/GLD, gold/silver; weekly and YTD change), "after a sell-off" forward returns, thesis tracker, price history for Nifty 50 and the S&P 500 | ideas |

## 8. Principles

- **Reported numbers only.** Every figure in a company file has a source; anything not in the source is marked ASSUMED.
- **Forecasts sit beside, never in, the headline.** Price cases and forward years use only the company's own published
  estimates (outlook, capital plan, contract table), each line sourced; they are labelled "assumption, not reported",
  must reproduce the company's reported figures first, and are compared with analyst consensus – which is shown for
  reference and never used in a value.
- **Quick screens filter, full files decide.** A quick-screen green means "make a full company file", never "buy".
- **The same rules every time.** Thresholds live in `config.yaml`, not in judgement on the day.
- **Rebuildable data stays out of git.** Databases, caches and the page data can be rebuilt; only code and inputs
  (company files, lists, config, long-term series) are committed.
- **Private stays private.** Paid research and personal holdings never reach the public repo or the site.
- **Educational framework, not investment advice.**

## 9. Technical analysis – what exists and what is being built

**Valuation decides *what* to buy and at what price; technical analysis only helps decide *when* and *how much*.**
A chart never turns an expensive company into a buy, and a cheap company is not sold because its chart looks weak.
Technical analysis studies the price itself: its trend, its momentum, and the levels where buyers and sellers have
turned it before.

### Built today
| Where | What it does |
|---|---|
| `valuescreen/technicals.py` (`run --technicals`) | "Before buying" line on each company page: price against its 200-day average, RSI(14), MACD. Below the 200-day average → "buy in thirds" |
| `model_portfolio.py` | Momentum sets the entry: at or above 95% of the 200-day average with a positive 6-month return = full position; otherwise start with a third. Also 1-year volatility and worst fall for sizing and risk |

### Built in stages 1–2, and next (stage 3)
```mermaid
flowchart LR
  classDef next fill:#FFFFFF,stroke:#2B6CB0,stroke-width:2px,stroke-dasharray:6 4,color:#111
  classDef priv fill:#FDECEC,stroke:#C53030,stroke-width:2px,stroke-dasharray:6 4,color:#111
  Y["Yahoo daily prices"] --> DB["output/prices.sqlite<br/>10y open/high/low/close/volume,<br/>splits, dividends"]
  DB --> TA["Chart analytics<br/>SMA 20/50/200 · RSI(14) · swing highs/lows<br/>support & resistance · auto trend lines"]
  V["Valuation<br/>value band · buy / add / sell levels · signal"] --> CH
  TA --> CH["Chart on every company page<br/>interactive (the app)"]
  W["Your weekly report"]:::priv -- "plain levels only" --> CH
```

| Piece | Detail |
|---|---|
| **Price history** (stage 1 – built) | `valuescreen/pricedb.py`, `tools/update_history.py`: 10 years of daily open, high, low, close, volume, splits and dividends for core, tech, oil and the promoted miners (~55 tickers, ~10 MB, not in git); later Nifty 50 and the S&P 500 |
| **Indicators** | Simple moving averages 20 / 50 / 200 days; RSI(14) with 70 / 30 lines; volume; MACD kept in the "before buying" line |
| **Levels and trend lines** | Swing highs and lows found by code; horizontal support and resistance where price turned several times, labelled with the price; a falling line through lower highs and a rising line through higher lows – drawn only when the fit is clean, marked "auto" |
| **Our valuation on the chart** | Shaded 12x–15x value band, buy and add lines, start of the sell zone, today's signal badge, results (E) and dividend (D) markers |
| **Watched levels** (stage 3) | Plain support / resistance prices from your private weekly report, dashed and unnamed; everything else from that report stays private |
| **The chart** (stage 2 – built) | Daily / weekly / monthly, 1–10 years, crosshair with open, high, low, close and volume; TradingView's open-source Lightweight Charts, drawn by the app from each company's chart data |
| **Later** | Markets page (ratios such as SILJ/GDXJ, URNM/GLD, gold/silver; weekly and YTD change); "after a sell-off" forward returns; a scorecard of whether signals and levels worked |

### The terms
| Term | Meaning | How it is used here |
|---|---|---|
| Moving average (SMA 20 / 50 / 200) | Average closing price of the last 20, 50 or 200 days | Above a rising 200-day = long-term uptrend. Below it = buy in thirds, not all at once |
| RSI(14) | 0–100 gauge of how strong recent gains were against losses | Under 30 = oversold (often a better entry for a cheap company); over 70 = overbought (wait for a pullback) |
| MACD | Gap between a fast and a slow average, and its own trend | Rising = momentum improving |
| Support / resistance | Prices where the share has repeatedly stopped falling / rising | Places to start or add (support), or where a rally may stall (resistance) |
| Trend line | A line through rising lows or falling highs | Shows whether the trend is still intact |
| Volume | Shares traded each day | Moves on high volume matter more than on thin trading |

## 10. To do – gaps against paid services

Compared with paid services (Morningstar, Simply Wall St, Seeking Alpha, GuruFocus, Koyfin, TIKR, Stock Rover) and
specialist mining data (S&P Capital IQ Pro, Mining Intelligence), Nov 2026. The paid tools win on clean data and
coverage; this tool wins on miners at today's metal prices, developers and physical holders, and a full calculation
behind every signal. The list is in order: the gaps most likely to make a company look green when it should not come
first.

### Build
| Gap | Who has it | Here today | What to build |
|---|---|---|---|
| **Mine life and reserves** – built Dec 2026 | Capital IQ, Mining Intelligence | `reserves:` in producer files; multiples cut below 10 years. Not yet: Franco-Nevada, Royal Gold, Metalla (no P&P life published) and the miners folder | Reserves for the rest when they publish one |
| **Fully diluted shares** – built Dec 2026 | Capital IQ, company filings | `dilution:` in ABRA, NXE, DNN; value per fully diluted share | The liquid-model juniors (UEC, UUUU, CanAlaska, Myriad) and the miners folder |
| **Cash runway** – built Dec 2026 | Specialist mining data | `runway:` in ABRA, NXE, DNN; flag and blue cap under 4 quarters | The liquid-model juniors |
| **Metal-price sensitivity** – built Dec 2026 | Broker models | Price cases with spot −20% / +20% on core, watchlist and miners; `metals:` in IVN, KAP, Zijin, Chifeng | `metals:` for Paladin |
| **Signal scorecard** – built Dec 2026 | Seeking Alpha Quant, Stock Rover (vendor backtests) | `tools/signal_scorecard.py` in the weekly brief: each buy or sell entry against all companies over the same window | Read it once there are a few months of history (from about February 2027); by tier and list |
| **Price alerts** – built Dec 2026 | All | A Mac notification from the daily job when a core or watchlist company changes zone (buy start / add, held at blue, sell); `output/alerts.log` | Alerts by email or phone, if wanted |
| **Insider buying and selling** | GuruFocus, Seeking Alpha, OpenInsider | None | US Form 4 filings through `sec.py`; Canada (SEDI) later |
| **Portfolio tracking** | Stock Rover, Morningstar, Sharesight | Share quantity only | Cost basis, profit and loss, dividends received, against a benchmark (private) |
| **Peer comparison for miners** – step 1 built Dec 2026 | Capital IQ, broker research | `peers.py`: a table per group on core, watchlist and miners – EV per ounce of output and reserves, price ÷ value or NAV, margin over AISC, shaded against the group median | Reserves for the miners folder (Zijin, Kinross, B2Gold, Ero, OceanaGold, Peñoles, Chifeng) and the royalties' attributable reserves; HL, AG, KAP and PDN added Dec 2026 |
| Jurisdiction risk | Fraser Institute survey, specialist data | Manual flags | A jurisdiction field that feeds the tier |
| Debt maturities | Capital IQ, Koyfin | Net debt only | Maturity schedule for indebted producers |
| Historical valuation range | GuruFocus, Koyfin | None | Each company's own 10-year P/E or EV/EBITDA band (needs long history) |

### Buy, not build
| Gap | Why |
|---|---|
| Clean, standardised fundamentals with 10–20 years of history | yfinance is unofficial and sometimes wrong; a low-cost plan (Koyfin, TIKR) is enough to check the core list each quarter |
| Small-cap listings in Canada and Australia (TSX-V, ASX juniors) | Patchy in yfinance |
| Earnings call transcripts and full-text filing search | Paid sources only |
| Institutional holders (13F), short interest | Low priority |
| Fundamentals as they stood on past dates | Expensive; the dated reports in `output/` build this up over time |

### Not wanted
Analyst price targets, forward DCFs with forecast growth, and ratings driven by estimate revisions or momentum – they
go against the method (reported numbers only, no forecasts).
