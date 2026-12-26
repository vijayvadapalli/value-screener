<!--
  The S&P 500 / Nasdaq-100 quick screen: the answer, how the values are worked out, the growth screen with its panel,
  the cheapest on value alone, the sectors, every company in one table, then the backtest.
  The Python version is valuescreen/us_screen.py (build).
-->
<script lang="ts">
	import ChoiceChips from '#lib/components/ChoiceChips.svelte';
	import FilterBar from '#lib/components/FilterBar.svelte';
	import Grade from '#lib/components/Grade.svelte';
	import BacktestSection from '#lib/components/screen/BacktestSection.svelte';
	import GrowthScreenSection from '#lib/components/screen/GrowthScreenSection.svelte';
	import ScreenAddress from '#lib/components/screen/ScreenAddress.svelte';
	import ScreenAnswer from '#lib/components/screen/ScreenAnswer.svelte';
	import SearchBox from '#lib/components/SearchBox.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import SortableTable from '#lib/components/SortableTable.svelte';
	import { billions, day, money, num, pct, times } from '#lib/format.ts';
	import { ScreenState } from '#lib/screen-state.svelte.ts';
	import { GRADE_ORDER, SIGNAL_ORDER, type Column } from '#lib/sort.ts';
	import type { UsRow } from '#lib/types.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const page = $derived(data.page);
	const rows = $derived(page.rows);

	// svelte-ignore state_referenced_locally
	const screen = page.screen ? new ScreenState(page.screen, page.backtest) : null;

	const byTicker = $derived(new Map(rows.map((r) => [r.ticker, r])));
	const cheapest = $derived(page.cheapest.map((t) => byTicker.get(t)).filter((r) => r !== undefined));
	const sectorNames = $derived([...new Set(rows.map((r) => r.sector).filter(Boolean))].sort());

	// the filters
	let signal = $state('');
	let index = $state('');
	let sector = $state('');
	let query = $state('');

	const shown = $derived.by(() => {
		const q = query.trim().toLowerCase();
		return rows.filter(
			(r) =>
				(!signal || r.signal === signal) &&
				(!index || r.indexes.includes(index)) &&
				(!sector || r.sector === sector) &&
				(!q || `${r.ticker} ${r.name} ${r.sector} ${r.industry}`.toLowerCase().includes(q))
		);
	});

	const columns: Column<UsRow>[] = [
		{ label: 'Ticker', sort: (r) => r.ticker },
		{ label: 'Signal', sort: (r) => SIGNAL_ORDER[r.signal] },
		{ label: 'Growth needed', sort: (r) => r.implied_growth, title: 'The yearly growth for 5 years that makes the value equal the price' },
		{ label: 'Sector / index', sort: (r) => r.sector },
		{ label: 'Price', sort: (r) => r.price },
		{ label: 'Mkt value', sort: (r) => r.market_value_bn },
		{ label: 'No-growth value', sort: (r) => r.v0, title: 'EPS × the no-growth multiple + net cash; MoS = margin of safety' },
		{ label: 'P/E', sort: (r) => r.pe },
		{ label: 'FCF yield', sort: (r) => r.fcf_yield },
		{ label: 'ROE', sort: (r) => r.roe },
		{ label: 'Quality', sort: (r) => (r.pb == null ? r.cash_conversion : r.pb),
			title: 'Cash conversion (operating cash ÷ net profit); financials: price to book against the fair multiple' },
		{ label: 'Shares 3 yrs', sort: (r) => r.share_change_3y },
		{ label: 'Debt / EBITDA', sort: (r) => r.debt_ebitda },
		{ label: 'Grade', sort: (r) => GRADE_ORDER[r.grade], align: 'center' },
		{ label: '1 yr', sort: (r) => r.price_change_1y }
	];

	const loans = (r: UsRow) =>
		[
			r.nonaccrual != null ? `nonaccrual ${pct(r.nonaccrual, 2, false)}` : '',
			r.nco_rate != null ? `NCO ${pct(r.nco_rate, 2, false)}` : ''
		]
			.filter(Boolean)
			.join(' · ');
</script>

<svelte:head>
	<title>{page.title}</title>
</svelte:head>

{#if screen}<ScreenAddress {screen} />{/if}

<h1>S&amp;P 500 and Nasdaq-100 – quick screen</h1>
<p class="sub">
	{rows.length} companies · run {day(page.as_of)} · <span class="pos">{page.counts.green} cheap</span>,
	{page.counts.blue} watch / hold, <span class="neg">{page.counts.red} expensive or loss-making</span>,
	{page.counts.grey} not valued
</p>

{#if screen}<ScreenAnswer {screen} />{/if}

<details class="method">
	<summary>How the values are worked out</summary>
	<p class="method">
		<b>How it works.</b> Official figures from each company's SEC filings (Yahoo for the few foreign filers): the last
		twelve months' net income ÷ shares, plus net cash. Value with no growth = EPS × {num(page.dcf_factor, 1)} + net cash;
		<b>growth needed</b> = the yearly growth for 5 years (15x exit, 10% return) that makes the value equal the price.
		Green ≤ 5% a year, blue 5–25%, red ≥ 25% or no earnings. Financials use book value × 5-year ROE (no net cash),
		energy and materials average the 12-month and 5-year EPS and are capped at blue, real estate is not valued, and cash
		conversion below 70% caps at blue. Lenders: book value less nonaccrual loans the allowance doesn't cover; nonaccrual
		loans above 2% of loans, an allowance below them, or net charge-offs (NCO) up by half on a year earlier cap at blue.
		Grade = profit growth vs price growth over about 3 years (A = P/E fell 25%+ … D = rose a third+). A filter, not a
		verdict.
	</p>
</details>

{#if screen}
	<nav class="toc">
		Contents: <a href="#screen">Screen</a> · <a href="#companies">All companies</a>{#if page.backtest}&nbsp;·
			<a href="#backtest">Backtest</a>{/if}
	</nav>
	<GrowthScreenSection {screen} />
{/if}

<div class="shortlist">
	<b>Cheapest on value alone</b> (green, grade A or B, cash conversion ≥ 70%, no debt, dilution, one-off or bad-loan
	flags):
	{#each cheapest as r, i (r.ticker)}{i ? ', ' : ''}<b>{r.ticker}</b> ({pct(r.implied_growth, 1)}, {r.grade}){:else}none{/each}
</div>

<h3>By sector</h3>
<table class="sectors">
	<thead><tr><th>Sector</th><th>Companies</th><th>Median growth needed</th><th>Cheap (green)</th></tr></thead>
	<tbody>
		{#each page.sectors as s (s.sector)}
			<tr><td>{s.sector}</td><td>{s.n}</td><td>{pct(s.median_growth, 1)}</td><td>{s.green}</td></tr>
		{/each}
	</tbody>
</table>

<div id="companies" style:--sticky-top="46px">
	<FilterBar>
		<ChoiceChips label="Signal" bind:value={signal} options={[
			{ value: 'green', label: 'Cheap' },
			{ value: 'blue', label: 'Watch / hold' },
			{ value: 'red', label: 'Expensive' },
			{ value: 'grey', label: 'Not valued' }
		]} />
		<ChoiceChips label="Index" bind:value={index} options={[
			{ value: 'S&P 500', label: 'S&P 500' },
			{ value: 'Nasdaq-100', label: 'Nasdaq-100' }
		]} />
		<ChoiceChips label="Sector" bind:value={sector} options={sectorNames.map((s) => ({ value: s, label: s }))} />
		<SearchBox bind:value={query} placeholder="Search ticker, name, industry" />
		<span>{shown.length} shown</span>
	</FilterBar>

	<SortableTable rows={shown} {columns} rowKey={(r) => r.ticker} signal={(r) => r.signal}>
		{#snippet row(r: UsRow)}
			<td class="company">
				<a href="https://finance.yahoo.com/quote/{r.yahoo}" target="_blank" rel="noopener"><b>{r.ticker}</b></a>
				{#if r.in_files}<span class="tag">in your files</span>{/if}
				{#if r.cik}
					· <a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={r.cik}&type=10-Q" target="_blank"
						rel="noopener">filings</a>
				{/if}
				{#if r.page}· <a href="/{r.page}"><b>page</b></a>{/if}
				<br /><small>{r.name}</small>
				{#if r.flags.length}<br /><span class="flags">{r.flags.map((f) => `[${f}]`).join(' ')}</span>{/if}
			</td>
			<td><SignalBadge signal={r.signal} label={r.action} /></td>
			<td><b>{r.implied_growth == null ? '–' : `${pct(r.implied_growth, 1)}/yr`}</b></td>
			<td>{r.sector}<br /><small>{r.indexes.map((i) => i.replace('Nasdaq-100', 'NDX')).join(' · ')}</small></td>
			<td>{money(r.price)}<br /><small>{r.price_date}</small></td>
			<td>{billions(r.market_value_bn, 0)}</td>
			<td>{money(r.v0)}<br /><small>MoS {pct(r.mos)}</small></td>
			<td>{r.pe ? num(r.pe, 1) : '–'}</td>
			<td>{pct(r.fcf_yield, 1)}</td>
			<td>{pct(r.roe)}</td>
			<td>
				{#if r.pb != null && r.fair_pb != null}P/B {num(r.pb, 1)} · fair {num(r.fair_pb, 1)}
				{:else if r.cash_conversion != null}cash {pct(r.cash_conversion, 0, false)}
				{:else}–{/if}
				{#if loans(r)}<br /><small>{loans(r)}</small>{/if}
			</td>
			<td>{pct(r.share_change_3y)}</td>
			<td>{times(r.debt_ebitda)}</td>
			<td class="center"><Grade grade={r.grade} /></td>
			<td>{pct(r.price_change_1y)}</td>
		{/snippet}
	</SortableTable>
</div>

<ul class="small">
	{#each page.notes as note (note)}<li>{note}</li>{/each}
</ul>

{#if screen && page.backtest}<BacktestSection {screen} backtest={page.backtest} />{/if}

<p class="small">Prices in US$ from Yahoo; fundamentals from SEC EDGAR company facts.</p>

<style>
	details.method > summary {
		cursor: pointer;
		color: var(--blue);
		font-weight: 600;
		margin: 8px 0;
	}

	.toc {
		display: flex;
		flex-wrap: wrap;
		gap: 6px 12px;
		margin: 10px 0;
		font-size: 13px;
	}

	.shortlist {
		background: var(--soft);
		border-left: 3px solid var(--green);
		padding: 9px 13px;
		margin: 10px 0;
		font-size: 13.5px;
	}

	.sectors {
		border-collapse: collapse;
		font-size: 13px;
		margin: 6px 0 14px;
	}

	.sectors td,
	.sectors th {
		padding: 4px 12px;
		text-align: right;
		border-bottom: 1px solid var(--line);
	}

	.sectors td:first-child,
	.sectors th:first-child {
		text-align: left;
	}

	td {
		white-space: nowrap;
	}

	td.company {
		white-space: normal;
		min-width: 200px;
	}

	.center {
		text-align: center;
	}

	.flags {
		font-size: 11px;
		color: var(--muted);
	}

	.tag {
		font-size: 10.5px;
		background: var(--soft);
		border: 1px solid var(--line);
		border-radius: 8px;
		padding: 0 6px;
		color: var(--ink2);
	}
</style>
