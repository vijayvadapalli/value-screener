# The Value Screener site

A SvelteKit app that turns the JSON Python writes (`web/data/`) into a static site. Python does every calculation;
this app only lays the figures out. Nothing here fetches data in the browser: each page is built once, at build time,
into plain HTML.

```sh
npm install        # once
npm run dev        # live preview at http://localhost:5173, reloads as you edit
npm run build      # the static site in build/  (npm run preview serves it)
npm run check      # type check
npm test           # unit tests
npm run types      # regenerate src/lib/types.ts after changing valuescreen/site/schema.py
npm run build:embed  # rebuild ../valuescreen/embed/vs-company.js after changing a company-page component
```

`../tools/publish_site.sh` builds this app and uploads `build/` to Cloudflare (`../wrangler.jsonc`) – the daily and
weekly jobs run it after each run. `static/_redirects`
sends the old model-portfolio addresses to the new ones; Cloudflare redirects every other old `….html` address itself.

## How a page is put together

A page's URL is its folder under `src/routes/`. Each page has two files:

| File | What it does | Runs |
|---|---|---|
| `+page.server.ts` | `load()` reads the page's JSON with `readPage()` and returns it | at build time only |
| `+page.svelte` | shows what `load()` returned, as `data` | at build time, then in the browser |

For example, `/model/balanced`:

```
src/routes/model/[profile]/+page.server.ts   load({ params }) → readPage('model/balanced.json')
src/routes/model/[profile]/+page.svelte      the page: cards, sleeves, holdings
```

`[profile]` in a folder name is a part of the URL that varies. `entries()` in the `+page.server.ts` lists every value
it takes (here, every file in `data/model/`), so the build knows which pages to make.

Files that start with `+` are SvelteKit's; everything else is ours:

- `+layout.svelte`: the frame around every page (navigation, disclaimer).
- `+layout.ts`: `prerender = true`, meaning every page is built ahead of time.

## Where things live

| Path | What |
|---|---|
| `data/` | the JSON from Python – one file per page, written by every run (not in git) |
| `src/lib/types.ts` | the shape of every JSON file, **generated** from `valuescreen/site/schema.py` – do not edit |
| `src/lib/server/data.ts` | `readPage`, `listPages`, `hasPage` – the only code that reads `data/` |
| `src/lib/format.ts` | numbers and dates, written exactly as Python's text writes them (`pct`, `money`, `billions`, `day` …) |
| `src/lib/sort.ts`, `richtext.ts` | table sorting; the model's sentences (`**bold**` and line breaks) |
| `src/lib/reports.ts` | every report, in the order the home page and navigation show them – add a line for a new one |
| `src/lib/components/` | the shared pieces: `SortableTable`, `SignalBadge`, `StatCards`, `KvTable`, `RichText`, `SiteNav`, `Disclaimer` |
| `src/lib/components/list/`, `company/`, `screen/` | the sections of a list report, of a company page, and of a screen with its settings panel |
| `PriceChart.svelte`, `src/lib/chart/` | the interactive price chart (TradingView Lightweight Charts); its data loads from `/charts/…` when it scrolls into view |
| `CurveChart`, `BandChart`, `HeatMap`, `EpsChart` | a model's own charts, drawn as SVG from the data Python sends (`valuescreen/curve_spec.py`) |
| `src/lib/screen.ts` | the settings panel's screen and backtest, re-run in the browser (the tests check it against Python's) |
| `src/embed/`, `vite.embed.config.ts` | the company page as one classic script, `vs-company.js`, for other projects' pages (portfolio-manager): `ValueScreener.mountCompany(element, file)` |
| `src/app.css` | the palette (light and dark) and base styles; each component keeps its own styles |

## Rules of thumb

- **No calculations in the app.** Every figure comes from the JSON; a page may count rows or pick some out, but any
  sum, ratio or rule belongs in Python. If a page needs a figure the JSON lacks, add it to the schema and to
  `valuescreen/site/`, run `npm run types`, then use it. Wording that is fixed text belongs here.
  Two exceptions, both drawing rather than valuing: the price chart works out its moving averages and RSI from the
  bars, and the settings panel re-runs the screen with your thresholds (`screen.ts`, tested against Python).
- **Format with `format.ts`**, never with `toFixed` in a page, so a figure reads the same everywhere.
- **Links between pages are routes** (`/core/FNV`, `/us-screen/AAPL`), as the JSON gives them in `link` and `page`
  fields. The build follows every link and fails on a broken one.
- **`VS_DATA_DIR`** points the build at another data folder (web/data/ by default).
- **Private pages** (`src/routes/private/`: research, decisions) exist only in the private build, which
  `tools/private_site.sh` runs with `VS_PRIVATE_DIR=data-private`. Their routes get their pages only from that folder,
  so the published build has none; the private build goes to `../output/private/site/` (working files in
  `.svelte-kit-private/`), never to `build/`. Read private data only with `readPrivate` / `listPrivate`.
