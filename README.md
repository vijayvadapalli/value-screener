# Value Screener

Is a share cheap or expensive right now? Value vs price, the Rick Rule way: each company is valued only from its
latest results – no forecasts, no analyst targets – and that value is compared with today's share price. It covers
miners, oil and gas, tech and Indian (Nifty) companies; miners are also re-priced to today's metal prices.

Python reads the company files, values each company and writes every page as data (JSON). The site – a Svelte app in
`web/` – lays those pages out: a sortable table per list, then a page per company with its signal, buy levels,
charts and the full calculation. It runs on this Mac each evening and publishes itself to Cloudflare.

**Contents:** [The site](#the-site) · [How to read a report](#how-to-read-a-report) · [Set up](#set-up) ·
[Daily and weekly jobs](#daily-and-weekly-jobs) · [Running by hand](#running-by-hand) ·
[Keeping the data current](#keeping-the-data-current) · [Lists and screens](#lists-and-screens) ·
[Charts and price history](#charts-and-price-history) · [Buy zone and decision log](#buy-zone-and-decision-log-core) ·
[Private pages](#private-pages-on-this-mac-only) · [Model portfolios](#model-portfolios) ·
[How values are worked out](#how-values-are-worked-out) · [Publishing](#publishing) · [Code map](#code-map)

New to valuing companies? Start with [docs/Valuation_Overview.pdf](docs/Valuation_Overview.pdf) (4 pages, no
formulas), then [docs/Valuation_Guide.pdf](docs/Valuation_Guide.pdf) (25 pages: tech and DCF, Dr. Amit Gupta's growth
screen, miners, technical analysis, with worked examples). [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) shows how
everything fits together, what is built and what is next. The rules follow the Valuation Playbook (Nov 2026);
`PROJECT_INSTRUCTIONS.md` has them in full.

## The site

The home page opens with **What changed** over the last 7 days, across every list:
- **Signals and alerts:** each company's signal against its own previous run, and every buy- or sell-zone alert,
  newest first.
- **At or near the buy level:** green, cheap but held at blue (with the reason), or within 5% above the buy level –
  by list, core first.
- **Results:** out but not yet read into the company file, and due in the next two weeks.

Each list run rewrites it (`web/data/changes.json`, `valuescreen/site/changes.py`). A company in two lists shows once,
linked to the first. Below it, the home page links every report:

| List | Page |
|---|---|
| Core | `/core` |
| Tech | `/tech` |
| Oil & gas | `/oil` |
| Miners – full valuations | `/miners` |
| Miners screen (~270) | `/miners-screen` |
| S&P 500 + Nasdaq-100 screen | `/us-screen` |
| Model portfolios | `/model/balanced`, `/model/resources` |
| Nifty 50 | `/nifty50` |
| Nifty Midcap 150 – growth screen | `/midcap150` |
| This README, and how it is built (ARCHITECTURE.md) | `/readme`, `/architecture` |

Every company has its own page under its list (`/core/AEM`, `/us-screen/ACN`). Each publish replaces the pages, so
the addresses never change; the date is on each page. Old `….html` addresses redirect to the new ones.

## How to read a report

![Core list report](docs/images/core.png)
*The core list: value against price for each company, its buy level, signal, tier and profit-vs-price grade. Click a
ticker for the full working.*

- **Signal colour.** Green = cheap enough to buy or add · blue = watch or hold · red = expensive, or no reliable value.
  The thresholds are under [Signals and zones](#signals-and-zones).
- **Grade A–D.** Has the share price run ahead of profits over about three years? A = profits clearly outran the price,
  D = the price ran well ahead. See [Profit growth vs price growth](#profit-growth-vs-price-growth).
- **STALE.** The results or the price are too old to trust. A stale company never shows as green.
- **[flags]** point at things to check yourself: one-off quarters, cyclicals, high costs, conglomerates.

Every report opens with the answer – who passes the screen, or what is in the buy zone – then the summary table:
click a column to sort, filter by signal or grade, click a ticker for the company's page. The Nifty 50 and Midcap 150
pages have three tabs: Dr. Gupta's screen, Value vs price, and Growth priced in.

On core, watchlist and miners, the **Peers** section compares each miner with its group (gold, silver, copper and
uranium producers, royalties, developers, physical holders): what you pay per ounce of a year's output and of
reserves, price against our value or NAV, margin over cost and debt. A green cell is more than 10% better than the
group's median, a red one more than 10% worse. It is for comparison only and changes no signal.

### Words used in the reports

| Term | In plain words |
|---|---|
| **Price** | What one share costs on the stock market today (the last closing price). |
| **Value** | What one share is worth from the business's own figures: the cash it earns for its owners each year × a multiple, plus the cash it holds after paying off debt. |
| **Margin of safety** | How far the price is below the value. 30% means you pay 70 for something worth 100. |
| **Buy level** | The price at which the signal would turn green. |
| **Price assumes** | For growth stocks: how fast profits must grow each year for today's price to make sense. Low = cheap, 25%+ = the market expects a lot. |
| **EPS** | Earnings per share: the year's profit divided by the number of shares. |
| **P/E** (price ÷ earnings) | How many years of today's profit you pay for. Lower is cheaper, if profits hold up. |
| **ROE** (return on equity) | Profit as a % of the shareholders' money in the business. 15–20%+ is good; under 10% is weak. Banks are valued on it. |
| **Price ÷ book** | Price against net assets per share. Used for banks and insurers. |
| **Owner earnings** | Profit plus depreciation, minus the spending needed just to keep the business running: the cash an owner could take out. |
| **Net cash** | Cash minus debt. Negative means more debt than cash. |
| **Multiple (12x / 15x / 25x)** | How many years of owner earnings a share is worth: 12x = cautious, 15x = fair, 25x = expensive. |
| **Reserve life** | A miner's proven + probable reserves ÷ what it produces in a year. Under 10 years the multiples are cut (5 years: 12x → 7.2x). |
| **Fully diluted shares** | The shares plus the options, warrants, share units and convertible notes that would turn into shares at today's price. Juniors are valued per fully diluted share. |
| **Cash runway** | How many quarters a junior's cash lasts at its rate of spending. Under 4 quarters a share sale is likely soon, so a cheap signal is held at blue. |
| **Cash conversion** | Cash the business really collected ÷ the profit it reported, over 5 years. Under 70% means the profit is not turning into cash. |
| **FCF yield** | Free cash flow (cash left after all spending) as a % of the share price. |
| **NAV** | Net asset value: for a developer, what its mine project is worth; for a physical trust, the metal it holds. |
| **EV** (enterprise value) | What buying the whole company costs: market value plus debt, minus cash. |
| **EV per ounce** | EV ÷ ounces (or pounds) of a year's output or of reserves, in the main metal's equivalent at spot – what you pay for each ounce, so miners of different sizes can be compared. |
| **AISC** | All-in sustaining cost: what a miner spends to produce one ounce or pound, all costs included. |
| **Tier A / B / C** | How much the business is trusted (A = best). Tier A gets a looser buy rule. |
| **Cyclical** | Profits swing with prices (oil, metals, cement, autos), so a cheap-looking year may be a peak. Capped at blue. |

## Set up

```bash
cd value-screener
python3 -m venv .venv                     # first time only
source .venv/bin/activate                 # every new terminal
pip install -r requirements.txt           # first time only
pip install yfinance beautifulsoup4 lxml  # prices, profit-vs-price figures, Screener.in, Yahoo's earnings calendar
python -m valuescreen validate            # checks every company file
cd web && npm install                     # the app (Node 20+), once
```

All `python` commands below assume `.venv` is active. Only for some features:

| Package | Needed for |
|---|---|
| `anthropic` / `google-genai` | the AI drafting new results in `tools/update_results.py` (Claude, or `--provider gemini`) |
| `matplotlib`, `reportlab` | rebuilding the guides and the diagram in `docs/` (`docs/build_*.py`) |

Secrets live in the macOS Keychain (each command asks for the value, so it stays out of your shell history):

```bash
security add-generic-password -U -a "$USER" -s value-screener-sec-user-agent -w        # "Your Name you@example.com" – the SEC requires a contact
security add-generic-password -U -a "$USER" -s value-screener-cloudflare-token -w      # a Cloudflare token that can edit Workers
security add-generic-password -U -a "$USER" -s value-screener-cloudflare-account -w    # the Cloudflare account ID
```

## Daily and weekly jobs

Two launchd jobs on this Mac run `tools/scheduled.sh` and keep the site current with no commit:

| Job | When | What |
|---|---|---|
| `com.valuescreener.daily` | Mon–Fri 09:30 (again hourly to 13:30 if it has not run) | `tools/update.sh core watchlist` (the previous day's closing prices, the price history of these two lists and the research symbols, the two reports with live metal prices and price alerts), then `tools/publish_site.sh` if all of them succeeded |
| `com.valuescreener.weekly` | Saturday 10:00 (again Sat 12:00, 14:00 and 16:00, Sun 12:00 and 14:00) | `tools/weekly.py`: every list, the screens, the model portfolios, the private research page, drafts of new US results, the signal scorecard and the tests, then publishes (if the tests passed) and writes `output/private/weekly-brief.md` |

- **One at a time:** both share a lock (`tools/one_at_a_time.sh`, `output/.run.lock`). A job that finds the other
  running waits, up to 4 hours; a lock left by a run that died is taken over. A run missed while the Mac slept runs
  when it wakes. Each runs under `caffeinate -i` so the Mac does not idle-sleep halfway (closing the lid still sleeps it).
- **Only when it can finish:** each launchd slot first runs `tools/ready_to_run.sh`. It skips (one line in the log)
  if the job already ran today (daily) or this week (weekly) – `output/.done-daily`, `.done-weekly` – if the Mac is
  not fully awake (the lid closed, or a background "dark wake" of a few seconds with no display: a run then crawls for
  hours), or if Yahoo does not answer. A skipped slot waits for the next one, so on a day the Mac is not used by 13:30
  the daily job does not run. A failed daily run is tried again at the next slot; a weekly one
  is not (a failed step is in the brief).
- **When a job fails:** a Mac notification names the job and its log (set `VS_NO_NOTIFY=1` to stop it).
- **Logs:** `output/logs/daily.log`, `output/logs/weekly.log`. Each job ends with `tools/prune_reports.py`, which
  keeps the newest 15 of the dated HTML reports older runs left in `output/` (never the databases or price history)
  and the last 30 runs in each log.
- **Price alerts:** each daily run (`--alerts`, `valuescreen/alerts.py`) sends a Mac notification when a company moves
  into or out of its buy zone (start or add), its sell zone, or is cheap but held at blue – and writes it to
  `output/alerts.log`. It compares with the zones recorded at the last daily run (`output/alerts.json`), so a company
  in two lists alerts once. `tools/update.sh` by hand alerts too; a plain `valuescreen run` (without `--alerts`) never
  uses up an alert.
- **By hand:** `tools/scheduled.sh daily` or `tools/scheduled.sh weekly --quick` (each waits its turn too), or
  `launchctl kickstart gui/$(id -u)/com.valuescreener.daily` (which, like a slot, skips if the job already ran). These publish the site just as the scheduled runs do
  (`tools/weekly.py --no-publish` runs the weekly routine without the upload). Stop a job with
  `launchctl bootout gui/$(id -u)/com.valuescreener.daily`.
- **`/weekly` in Claude Code** (`.claude/skills/weekly/SKILL.md`) does what the script cannot: reads new results into
  the company files, checks the news and captures your weekly research report, then runs the weekly job.

At 09:30 UK time the US, Canadian, Hong Kong and Australian markets are closed, so the daily job stores their previous
day's close. London (YCA, KAP) is open by then: `tools/update_prices.py` stores only finished trading days, so for them
it is the previous day's close too. Metal prices are live (futures).

## Running by hand

```bash
python tools/update_prices.py                       # closing share prices → output/prices.sqlite (--folder nifty50 for the Nifty)
python tools/update_history.py                      # daily price history for the charts
python -m valuescreen run --list core --live-metals # a report: today's gold, silver, copper; share prices from the database
python -m valuescreen run --list nifty50            # first run each day ≈ 4–5 min (Screener.in), then cached
tools/update.sh core tech                           # prices, history, these reports and their price alerts
python tools/weekly.py --quick                      # the weekly routine without Nifty 50 and the two big screens
cd web && npm run dev                               # see the pages at http://localhost:5173
```

Other runs:

```bash
python -m valuescreen run --tickers AEM,NEM,HL --spot gold=4200,silver=55   # a few tickers at chosen metal prices
python -m valuescreen run --all --etf URNM          # every company, with the URNM ETF look-through
python -m valuescreen run --list core --technicals  # adds 200-day average, RSI and MACD
python -m valuescreen run --list core --asof 2026-11-04   # rerun a past day
python -m pytest -q                                 # the tests (they read a frozen copy of the 4 Nov 2026 data)
```

None of these publish the site: after running them, `tools/publish_site.sh` uploads the new pages (see
[Publishing](#publishing)). Only the [daily and weekly jobs](#daily-and-weekly-jobs) publish by themselves.

Each run writes the list's pages to `web/data/lists/` (`<list>.json` and a file per company) and its working files to
`output/` (`output/<folder>/` for lists with their own folder): `ranked.csv`, `signals_log.csv` (every run's signals,
to check later how the signals did) and `runs.json` (each run's key figures, so the next report shows the previous one
in brackets; lists that share a folder – core, watchlist, tech, oil – each add their companies to the day's entry). None of it is in git. `python tools/signal_scorecard.py` (the weekly job runs it, into the brief) scores
every entry into a buy or sell zone in those logs: the return to the latest run against the average of every company
logged in both runs. Signals younger than a week are left out, and below 90 days of history it says it is a first look.

## Keeping the data current

| What | How often | How |
|---|---|---|
| Share prices | daily (the daily job) | `python tools/update_prices.py` |
| Metal prices | every run | gold, silver, copper live with `--live-metals`; uranium, zinc, lead: `spot:` in `config.yaml` |
| Hand-entered metal prices | monthly | `spot:` and `spot_manual:` (date, source) in `config.yaml` – the brief lists any older than 30 days |
| Company results | when a company reports | `python tools/update_results.py --all --check`, then below |
| US results | weekly (the weekly job drafts them) | `python tools/draft_results.py`, then `--apply TICKER` |
| Nifty v2 figures | each quarter, after Indian results | `python tools/fetch_screener.py nifty50` (and `midcap150`) |
| Uranium price history | weekly (the weekly job) | `python -m valuescreen.longterm` |

**Share prices** are stored in the price database (`output/prices.sqlite`, table `latest`), and every run uses the
stored close in place of the company file's `price` when it is newer and in the same currency. So a company file
changes only when new results are read in. A close is skipped if Yahoo has none, quotes another currency, gives an
older date, or the price moved more than 50% – check those by hand. London pence are converted to pounds.

**Metal prices:** `--live-metals` fetches gold, silver and copper for that run only. `--live` fetches share prices
again as well, at that moment, without the checks above – for a run between closes, as portfolio-manager's hourly
pages do. Uranium, zinc and lead have no free feed: they are typed into `spot:` with a date and source in
`spot_manual:`. Every run prints each one's age, and the weekly brief lists those older than `manual_spot_max_days`
(30). Uranium follows Cameco's month-end spot (`data/longterm`, refreshed by the weekly job) whenever that is newer.

**New results.** `python tools/update_results.py --all --check` lists which companies should have new results out (from
`period.next_report`, Yahoo's earnings calendar and the time since the period ended). An AI can draft the update:

```bash
python tools/update_results.py --tickers CDE --dry-run   # searches the company's own release and shows the changes
python tools/update_results.py --tickers CDE             # the same, then y to save (old file to output/backups/)
python tools/update_results.py --provider gemini --tickers CDE --dry-run
```

Claude (`ANTHROPIC_API_KEY`) is the default, Gemini (`GEMINI_API_KEY`, free tier) the alternative. Every changed number
comes with a source URL and a quote. It never changes the price, ticker, name, sector, model or currency, refuses to
drop a field, changes `reserves` only for a newer reserve statement, and flags numbers that moved more than 50%.
Check the key figures against the release before saving.

**US results from SEC filings.** `python tools/draft_results.py` (the weekly job runs it) reads the SEC company facts
of each US-listed company and, where a newer quarter is filed than its file holds, writes a draft to
`output/drafts/<TICKER>.yaml`: period, net income (or GAAP diluted EPS for an `eps_per_period` file), diluted shares,
cash and debt, with a list of what to check. Cash and debt are counted the way the file's own last quarter was (cash
alone, with short-term or also long-term investments; long-term debt, or with its current part), found by working
that quarter out from the same filings; a figure the file counts some other way is flagged. `python
tools/draft_results.py --apply NVDA` writes it into the company file and removes the draft, and refuses while
something needs a hand: hand-made earnings adjustments, a figure more than 30% from the file's, a file that counts
another way, a `metals:`, `dilution:` or `forward:` block. Canadian and other non-US companies stay with the tools above.

**By hand:** open `data/companies/<ticker>.yaml`, update `period` (label, end, reported, next_report), `earnings`,
`shares_m`, `balance`, `metals` (units sold this period, realised price, AISC), `tax_rate` and `sources`, then
`python -m valuescreen validate`. Money is in millions of the file's `currency` for the period; ounces in Moz and
pounds in Mlb per period; metal prices in USD per oz / lb; `per_year` is 4 for a quarter, 2 for a half, 1 for a year.
A metal sold under contracts takes `pass_through:` (the share of a spot move that reaches its realised price, from
the company's own figures), with `realised:` then the period's average spot – Kazatomprom has one.

**Adding a company:** copy the closest file (a producer like `aem.yaml`, a developer like `nxe.yaml`, a physical trust
like `sput.yaml`, a tech stock like `msft.yaml`) and change the numbers. `yahoo:` is the price symbol (`IVN.TO`,
`KAP.L`). For oil and gas, `python tools/add_companies.py oil XOM COP …` drafts `cashflow` files from Yahoo's
statements (marked DRAFT until results replace them).

**Committing:** `tools/commit_run.sh --dry-run` shows the changed company files, `tools/commit_run.sh --push` commits
only those (`data/companies`, `data/<list>/companies`, `data/longterm`, `data/etfs`) as "Run <date>: figures" and
pushes. Commit code, docs and config yourself.

## Lists and screens

A list file in `data/lists/` names its companies. A list with `folder:` (`nifty50`, `midcap150`, `miners`) keeps its
company files in `data/<folder>/companies/` and its output in `output/<folder>/`; commands that take company files
take `--folder` too.

### Nifty 50 and other NSE indexes

```bash
python tools/make_nse_list.py nifty50          # the constituents into data/lists/nifty50.yaml (nifty500, niftynext50, …)
python tools/screen_universe.py nifty50        # rank them all from Yahoo (--promote writes draft files for BUY / WATCH)
python tools/fetch_screener.py nifty50         # Nifty v2 figures from Screener.in (about 4 minutes)
python -m valuescreen run --list nifty50
```

`fetch_screener.py` writes a `v2:` block into each file from Screener.in: the last 8 quarterly EPS, up to 12 yearly
EPS, 5 years of profit and operating cash flow, book value, 5-year ROE and the yearly balance sheet. Screener.in
throttles after about 170 pages; refused pages are listed, so re-run them with `--tickers`. The Nifty v2 valuation
(`valuescreen/v2.py`):

- **Earnings:** the last four quarters, with a one-off quarter replaced by its neighbours' average. Cyclicals (lists
  in `config.yaml`) average that with the 5-year average and are capped at blue. A broken history (a demerger) is
  marked `v2.history_not_comparable: "<why>"`, so only the 12-month EPS is used.
- **Financials:** average of 12-month EPS and book value × 5-year ROE, no net cash. Lenders' book value is first cut by
  bad loans not provided for; weak asset quality (net NPA > 2%, gross NPA > 5%, coverage < 60%) caps at blue.
- Discounted at 12%. Cash conversion below 70% caps at blue. Conglomerates and insurers are flagged.

### Nifty Midcap 150 – the growth screen

Every Midcap 150 company (plus three small caps added by hand with `extra:`) gets the Nifty v2 valuation and **Dr. Amit
Gupta's growth-at-a-value-price screen** (`valuescreen/growth_screen.py`, `growth_screen:` in `config.yaml`):

| Condition | Rule |
|---|---|
| **Mid cap** | a member of the Nifty Midcap 150 |
| **P/E ≤ 15** | price minus net cash ÷ the EPS the valuation uses |
| **EPS growth ≥ 20% a year** | over both 5 and 3 years, EPS positive every year |
| **5-year hold** | ≥ 12% a year if growth runs at half the past rate (at most 15%), sold at 15x |
| **Promoters ≥ 60%** | promoters hold at least 60% |
| **Guards** | cash conversion ≥ 70%, no one-off history, no bad-loan warnings, current results |

**Shortlist** = passes everything; **near miss** = one thing short. The Nifty 50 uses its own *quality growth at a fair
price* rules (P/E ≤ 25, growth ≥ 12%, ROE ≥ 15%, debt ≤ 1× equity; `screen_rules:` in its list file).

```bash
python tools/make_nse_list.py niftymidcap150 --name midcap150   # constituents (keeps the ones you added)
python tools/fetch_screener.py midcap150                       # about 15 minutes, each quarter
python tools/fill_net_cash.py midcap150                        # net cash from Yahoo's balance sheet, marked derived
python -m valuescreen run --list midcap150
```

- **Settings panel:** sliders for every rule; the table, funnel and answer follow at once, and the settings are kept in
  the address (`/midcap150?pe=20&growth=15#screen`). The browser recomputes exactly as `growth_screen.py` does
  (`web/src/lib/screen.ts`; `tests/test_screen_panel.py` checks it against Python).
- **How these rules did:** the rules applied 5, 4, 3 and 2 years ago with only what was known then, and each pick's
  return to today against all screened stocks and the index (`valuescreen/backtest.py`;
  `python -m valuescreen backtest --list midcap150`). It uses today's index members, so compare picks with *all
  screened*, not the index. Past performance only.
- **Flagged:** state-owned companies (`growth_screen.state_owned`) and falling promoter holdings.

### S&P 500 and Nasdaq-100

![S&P 500 and Nasdaq-100 screen](docs/images/us-screen.png)

```bash
python tools/screen_us.py        # first run 10–20 minutes, later a minute or two → /us-screen
```

Run by hand, it waits for a daily or weekly job that is running (the jobs' lock), and its database waits up to a
minute for another program's write, so two runs never fail with "database is locked".

- **Figures:** each company's own SEC filings, from the SEC's bulk file (~1.4 GB, at most once a week, deleted once
  loaded) into `output/us/us_facts.sqlite`, with the date each figure was filed. Foreign filers use Yahoo, flagged.
- **Screen:** reverse DCF at 10% (growth needed for 5 years, 15x exit); financials and lenders as for India, with
  nonaccrual loans; energy and materials averaged and capped at blue; real estate not valued.
- **Growth screen:** Dr. Gupta's rules a little looser for the US (P/E ≤ 18, growth ≥ 15%, return ≥ 10%; insiders
  shown, never a rule), with the backtest against the S&P 500. The tech list uses the same screen.
- **Company pages** for the shortlist, near misses and green signals (about 85), with SEC figures, a 10-year EPS chart
  and 20 years of prices.

### Miners screen (ETF holdings)

![Miners quick screen](docs/images/miners-screen.png)

```bash
python tools/make_etf_list.py miners GDX GDXJ SIL SILJ COPX URNM URNJ   # ~270 companies; re-run to refresh
python tools/screen_miners.py                  # → /miners-screen (~5 minutes the first time each day)
python tools/screen_miners.py --promote BTG,KGC  # draft company files in data/miners/companies
python -m valuescreen run --list miners --live-metals   # full valuations → /miners
```

A first pass from Yahoo's figures: value = net profit × 12 / 15 + net cash, metals **not** re-priced, no sustaining
capex – so the full model can differ a lot. Shortlist = cheap producers with positive free cash flow, grade not D.
The core list is tagged so you can compare. A shortlisted company gets a full company file before any decision.

### Resource screen, peers, price cases and forward estimates (core)

A plain P/E screen on miners mostly measures the metal, so core, oil and miners (`screen: resource`) get it
translated: price ≤ fair value (15x at spot), still ≤ fair value with the metal 20% lower, volume growth ≥ 5% a year,
and ≥ 10% a year over a 5-year hold with earnings flat (`valuescreen/resource_screen.py`).

- **Price cases** (`price_cases: true` in core, watchlist and miners): each company page shows its value with the
  metal at fixed prices (`price_cases:` in `config.yaml`) and at spot −20% / +20% (`price_case_moves`), one metal at a
  time. A company without a `metals:` block (PDN, oil) has no link to the metal price and gets none.
  Cameco sells under contracts, so its file carries its own MD&A table of realised price at each spot price
  (`price_sensitivity:`), updated each quarter.
- **Peers** (`peers: true` in core, watchlist and miners, `valuescreen/peers.py`): a table per group of miners
  (gold, silver, copper, uranium producers, royalties, developers, physical holders) on the list page. Producers:
  EV, a year's output and reserves in main-metal equivalent at spot, EV per unit of each, reserve life, price ÷ value
  at 12x, margin over AISC and net debt ÷ earnings. Developers and physical holders: price ÷ NAV with the implied
  metal price or cash runway. Each cell is shaded against its group's median (needs three figures). It informs only
  and changes no signals. Reserves are blank, marked "not on file", where a company file has no `reserves:`.
- **Forward** (`forward:` in a company file, `valuescreen/forward.py`): owner earnings for coming years from the
  company's own outlook, capital plan and contract table, each line sourced, with consensus as a check only. Shown
  beside the trailing value; the signal stays on reported results. Cameco, Alamos (2026–2028), Agnico Eagle
  (2026–2027) and the royalty companies Wheaton, Franco-Nevada and Royal Gold (2026 and their 2030 outlooks) have
  one. A miner's guided ounces are valued at today's spot less its guided AISC, a stream's at spot less its cash
  cost per ounce, a royalty's at spot (`metal_margin:`), so the years move with metal prices like the headline does.

## Charts and price history

`python tools/update_history.py` keeps 10 years of daily prices (20 for core, tech, oil, miners and watchlist –
`history_years: 20`), splits and dividends from Yahoo in `output/prices.sqlite`, fetching only the new days
(`--lists core`, `--tickers NEM`, `--refresh`). Read it with `valuescreen/pricedb.py`.

Every company page has an interactive price chart (TradingView's [Lightweight
Charts](https://github.com/tradingview/lightweight-charts)): daily, weekly and monthly candles, the 20-, 50- and
200-day averages, RSI, and support, resistance and trend lines found automatically. Buttons add our value lines, all
levels, volume and your watched levels; markers show results, dividends and splits.

**Markets:** a list entry with `market: true` and a Yahoo symbol or a long-term series is shown price-only – change
over a week, month and year, averages, RSI and a chart. Core holds gold, silver, uranium (Cameco's month-end spot from
1988), WTI, DXY, GDX, SILJ and XLE this way.

## Buy zone and decision log (core)

The core report opens with two lists (`buy_zone:` in `config.yaml`, `valuescreen/buy_zone.py`):

| List | When a company is on it |
|---|---|
| **Buy zone** | the valuation is **green**, the price is at most **5% above the nearest support**, and **RSI(14) is below 30** |
| **Review** | two of the three – the missing one is named |

A list is a prompt to look, not a trade. Record what you decided and why in the private decision log
(`data/private/decisions/<list>.yaml`, never committed), for a company in any list:

```bash
python tools/decide.py AEM wait "price already assumes US$4,057 gold" --revisit "a close under $140"
python tools/decide.py FNV buy "first third at support" --price 181.40 --public
python tools/decide.py AG rule "Mexican silver mines replace reserves as they mine" --list miners
```

Decisions: buy, add, hold, wait, skip, trim, sell, review, and rule (a judgement call on how a company is valued).
Each entry keeps what the screener said that day – price (or `--price`, the price you acted at), value and signal, from
the list's last run – and what would change your mind (`--revisit`). The private page `/private/decisions/<list>`
shows every call next to today's price, value and signal, with how far the price has moved since and whether that is
the way the call wanted. The record is the point: your reasoning at the time, which nothing can rebuild later. Only
`--public` entries appear on the published page (lists with a buy zone).

## Private pages (on this Mac only)

Your weekly research report and the decision logs are pages of the app, but only in a private build:

```bash
python tools/research.py     # the latest capture in data/private/research/<date>.yaml → web/data-private/
tools/private_site.sh        # build the site plus the private pages and serve them at http://127.0.0.1:4174
```

- **Capture:** one YAML file per report (`/weekly` does it from the PDF): each asset's support and resistance,
  targets, stance and notes, the chart patterns and trend lines, ratio charts, and the IF / THEN rules.
- **Report** (`/private/research/<week>`): how close each rule is to triggering; each asset's levels against our
  signal, marked **agree** or **conflict**; what changed since last week; charts with the levels on the timeframe they
  were drawn on.
- **Decisions** (`/private/decisions/core`): the whole log beside the buy-zone lists.
- **Kept private:** `data/private/`, `web/data-private/` and `output/` are git-ignored; the published build never reads
  `web/data-private/`, and `tools/publish_site.sh` refuses a build with a private page in it. Only plain support and
  resistance prices reach the public charts, as *watched levels* (`public: false` keeps one off).

## Model portfolios

![Model portfolio – resources, value first](docs/images/model-resources.png)

```bash
python tools/model_portfolio.py                      # both profiles from today's screens → /model/balanced, /model/resources
```

| | Balanced | Resources, value first |
|---|---|---|
| Sleeves | US quality value 40% · miners & royalties 25% · energy 10% · uranium 5% · defensive 20% | miners & royalties 40% · energy 20% · uranium 10% · US quality value 10% · defensive 20% |
| Score | 45% value · 35% quality · 20% momentum | 60% value · 25% quality · 15% momentum |
| Names | at most 15 (11 stocks + ETFs), at most 10% each | the same |

Candidates come from the full company files first, then the US and miners screens. Each must be green on its own
model with clean figures, AISC ≤ 60% of spot, modest debt, positive free cash flow and a grade other than D.
Momentum sets the entry: at or above 95% of the 200-day average with a positive 6-month return = full
position, otherwise a third with the rest in T-bills. Sizing is
inverse volatility within each sleeve. Educational framework, not investment advice.

## How values are worked out

### Models

| `model:` | For | Value |
|---|---|---|
| `producer` | miners, royalty and streaming companies | owner earnings (adj. net income + D&A − sustaining capex) re-priced to today's metals, × 12 / 15 / 25 + net cash. Optional `ltm:` (four quarters) values the last 12 months; optional `reserves:` gives the reserve life (below) |
| `cashflow` | oil & gas | the same at 10x / 13x |
| `developer` | ABRA, NXE | study NPV at today's metal price × ownership + cash − debt, per share |
| `physical` | Yellow Cake, Sprott | holdings × spot + other net assets |
| `growth` | tech, Nifty 50 | reverse DCF: the growth the price needs; Nifty v2 rules with a `v2:` block |
| `leases` | Hut 8 | each lease's cash after project bonds and tax, discounted, + site value at lease end |
| `liquid` | UEC, UUUU | not valued: liquid assets as a share of market value |

**Reserve life:** a producer's `reserves:` block holds its own proven + probable reserves, attributable to it, with
date and source – one figure, one per metal (the life is then weighted by value at spot), or the company's own
`life_years`. Life = reserves ÷ yearly production, less the time since the statement. Below 10 years
(`reserve_life.full_years`) each multiple is cut to what that many years of earnings are worth: 8 years 12x → 10.3x,
5 years → 7.2x, 3 years → 4.7x. A company whose reserves are replaced on a shorter cycle (Freehold, an oil royalty)
can set its own `full_years`. Franco-Nevada, Royal Gold and Metalla publish no reserve life and have none.

**Fully diluted shares** (`dilution:` in a company file, `valuescreen/dilution.py`): the options, warrants, share units
and convertible notes from the latest MD&A's outstanding share data. Those in the money at today's price are counted –
their shares added, and the cash exercising would bring in (or the notes no longer owed) added to net cash – so the
value is per fully diluted share. Those out of the money are shown, not counted. ABRA, NXE and DNN have them.

**Cash runway** (`runway:` in a company file, `valuescreen/runway.py`): cash and short-term investments ÷ the average
quarter's spending this year (operations plus exploration and construction), less the quarters since. Under
`runway.min_quarters` (4) the company is flagged and a cheap signal is held at blue. The source line says what the
company itself says about funding, which can differ: AbraSilver expects its cash to last 12 months by deferring work.

### Signals and zones

| Zone | Producers / royalty | Developers, leases | Physical trusts | Growth (implied growth) |
|---|---|---|---|---|
| BUY | tier A: price ≤ 15x value (start), ≤ 12x (add). Tiers B, C: margin of safety ≥ 20% at 12x. AISC ≤ 60% spot | ≤ 0.8 × NAV | ≤ 0.85 × NAV | ≤ 5%/yr (≤ 10% tier A) |
| WATCH | 0–20% | 0.8–1.0 × | 0.85–1.0 × NAV | 5–10% |
| HOLD | between | 1.0–1.5 × | 1.0–1.1 × NAV | 10–25% |
| SELL / write calls | price ≥ 25x owner earnings | ≥ 1.5 × | ≥ 1.1 × NAV | ≥ 25% |

A cheap cyclical, cash conversion below 70%, or a cash runway under 4 quarters is capped at blue. A STALE company never shows as BUY. Results count
as stale only once newer ones should exist: while `period.next_report` is still ahead the file stays current for up
to 400 days.

**Judgement calls**, all in `config.yaml`: spot prices, FX, the multiples, the reserve life for full multiples, the shortest cash
runway (4 quarters), zone thresholds, DCF settings (10%, 12% for INR, 15x exit, 5 years), tiers, the gold stress-test prices, the Nifty v2
industry lists, and how old results (100 days) and prices (7 days) can be before they are flagged.

### Profit growth vs price growth

Did the share price run ahead of profits over about three years?
`P/E change = ((1 + price growth) ÷ (1 + profit growth)) ^ years − 1`.

| Grade | P/E change | Means |
|---|---|---|
| A | fell 25% or more | profits clearly outran the price |
| B | fell up to 25% | profits a little ahead |
| C | rose up to a third | roughly in line |
| D | rose more than a third | the price ran ahead of profits |
| n/m | – | a loss at either end, missing figures, or valued on assets |

Indian companies use Screener.in's 3-year profit growth (the Midcap 150 compares yearly EPS with the stored prices);
the rest use Yahoo's statements (diluted EPS, so buybacks count), cached per list for a week from Saturday (the
weekly job fetches them; each day's run grades them against that day's stored close). Profits include one-offs:
check big jumps in the filing.

## Publishing

```bash
tools/publish_site.sh             # build web/ and upload it to Cloudflare (the daily and weekly jobs do this)
tools/publish_site.sh --dry-run   # build and check only
```

It refuses to publish when a report has no data or the build fails (a broken link fails it), so a bad run leaves the
previous site live. The published pages can be seen by anyone with the address. **Git holds code and inputs only:**
`web/data/` and the daily prices are rebuilt by every run and never committed.

**The app (`web/`)** is a SvelteKit site prerendered to static pages from `web/data/`. Python writes every figure and
sentence; the app only lays them out. Each page's data is checked against `valuescreen/site/schema.py` as it is
written; after changing the schema, run `python tools/site_types.py` to regenerate the app's TypeScript types.

```sh
cd web
npm run dev       # live preview at http://localhost:5173
npm run build     # static site in web/build/
npm run check     # type check;  npm test  unit tests
```

`web/src/lib/reports.ts` lists the reports for the home page – add a line when a new list gets a page. `web/README.md`
says how a page is put together.

**Company pages for portfolio-manager:** `python -m valuescreen run --pages companies --out <folder> …` writes each
company's page data and `vs-company.js`, a single script built from the app's own company components
(`npm run build:embed` rebuilds it into `valuescreen/embed/`; a test fails when it is out of date). Another page draws a
company with `ValueScreener.mountCompany(element, file)`.

## Code map

The full picture, with diagrams and status: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```
valuescreen/loader.py         read and check company, list and config files; settings.py FX and tiers
valuescreen/models.py         the valuation models (reserve life too); leases.py (Hut 8), v2.py (Nifty v2 rules)
valuescreen/dilution.py, runway.py   fully diluted shares; cash runway for juniors
valuescreen/alerts.py         price alerts: a Mac notification when a company changes zone (the daily job)
valuescreen/prices.py         live metal prices; the hand-entered ones and their age
valuescreen/kinds/            one class per model: its zone, headline, steps, key figures, cards and chart data
valuescreen/rules.py          zones, signals, buy levels, flags, stale checks;  engine.py runs models + rules
valuescreen/screening.py      the rules shared by the full valuation and the screens
valuescreen/growth_screen.py  the growth screen (Midcap 150, Nifty 50, US);  backtest.py  how its rules did
valuescreen/resource_screen.py  the resource screen (core, oil, miners)
valuescreen/price_cases.py, forward.py   value at fixed metal prices; the company's own forward estimates
valuescreen/peers.py          the peer table for miners (EV per ounce, price ÷ value or NAV, against the group median)
valuescreen/buy_zone.py       buy-zone and review lists, the decision log
valuescreen/profit_vs_price.py, growth_data.py   the profit-vs-price grades and their figures
valuescreen/pricedb.py        prices and daily history (output/prices.sqlite);  chart_levels.py, price_chart.py  the charts' data
valuescreen/markets.py, longterm.py   price-only list entries; long-term monthly metal and uranium series
valuescreen/research.py       the private weekly research: levels, rules, agree / conflict
valuescreen/model_portfolio.py  the model portfolios
valuescreen/us_screen.py, sec.py, factsdb.py …   the S&P 500 / Nasdaq-100 screen from SEC filings
valuescreen/miner_screen.py, etf_holdings.py     the miners quick screen
valuescreen/site/             the pages as JSON: schema.py (every shape), lists.py, screens.py, portfolios.py,
                              private.py (→ web/data-private/), out.py (checks and writes)
valuescreen/curve_spec.py     each model's own charts as data
valuescreen/embed/            vs-company.js for portfolio-manager
web/                          the Svelte app: src/routes/ (pages), src/lib/ (formatting, components, generated types)
tools/                        update_prices, update_history, update_results, draft_results (US results from SEC),
                              signal_scorecard, fetch_screener, screen_us, screen_miners, model_portfolio, research,
                              decide, weekly …; update.sh, publish_site.sh, private_site.sh, scheduled.sh,
                              ready_to_run.sh and one_at_a_time.sh (the jobs, their guard and their lock)
```

## Disclaimer

For education and research only – not investment advice, a recommendation, or an offer to buy or sell any security.
Figures come from company filings and public data providers and may be wrong, late or incomplete; values come from a
mechanical model and are not forecasts. Past results, backtests included, do not predict future returns. Do your own
research, and talk to a licensed adviser before you invest. The author may hold positions in companies shown.

© 2026 Vijay Vadapalli. All rights reserved.
