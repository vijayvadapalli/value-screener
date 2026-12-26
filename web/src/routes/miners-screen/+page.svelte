<!--
  The miners quick screen: how it works, the shortlist, then every miner in one table you can filter and sort.
  The Python version is valuescreen/miner_screen.py (build).
-->
<script lang="ts">
	import ChoiceChips from '#lib/components/ChoiceChips.svelte';
	import FilterBar from '#lib/components/FilterBar.svelte';
	import Grade from '#lib/components/Grade.svelte';
	import SearchBox from '#lib/components/SearchBox.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import SortableTable from '#lib/components/SortableTable.svelte';
	import { billions, day, money, num, pct, times } from '#lib/format.ts';
	import { GRADE_ORDER, SIGNAL_ORDER, type Column } from '#lib/sort.ts';
	import type { MinerRow } from '#lib/types.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const page = $derived(data.page);
	const rows = $derived(page.rows);

	// Companies added from one of our lists rather than an ETF carry "<name> list" among their ETFs.
	const fromList = $derived(rows.filter((r) => r.etfs.some((e) => e.endsWith(' list'))));
	const listName = $derived(fromList[0]?.etfs.find((e) => e.endsWith(' list')));
	const heldLabel = $derived.by(() => {
		const held = rows.find((r) => r.in_list)?.in_list;
		return held ? `${held[0].toUpperCase()}${held.slice(1)} list` : 'Your list';
	});

	const byTicker = $derived(new Map(rows.map((r) => [r.ticker, r])));
	const shortlist = $derived(page.shortlist.map((t) => byTicker.get(t)).filter((r) => r !== undefined));

	const metals = $derived([...new Set(rows.flatMap((r) => r.metals))].sort());
	const titleCase = (s: string) => s.replace(/\b\w/g, (c) => c.toUpperCase());

	// the filters
	let signal = $state('');
	let metal = $state('');
	let stage = $state('');
	let held = $state('');
	let query = $state('');

	const shown = $derived.by(() => {
		const q = query.trim().toLowerCase();
		return rows.filter(
			(r) =>
				(!signal || r.signal === signal) &&
				(!metal || r.metals.includes(metal)) &&
				(!stage || r.stage === stage) &&
				(!held || !!r.in_list) &&
				(!q || [r.ticker, r.name, ...r.metals, ...r.etfs].join(' ').toLowerCase().includes(q))
		);
	});

	const columns: Column<MinerRow>[] = [
		{ label: 'Ticker', sort: (r) => r.ticker },
		{ label: 'Signal', sort: (r) => SIGNAL_ORDER[r.signal] },
		{ label: 'Margin of safety', sort: (r) => r.mos, title: 'How far the price is below the 12x value' },
		{ label: 'Metal / ETFs', sort: (r) => r.metals.join(' ') },
		{ label: 'Stage', sort: (r) => r.stage },
		{ label: 'Price', sort: (r) => r.price },
		{ label: 'Mkt value', sort: (r) => r.market_value_usd, title: 'Market value in US$' },
		{ label: 'Value 12x–15x', sort: (r) => r.v12 },
		{ label: 'Price ÷ op. cash', sort: (r) => r.p_ocf },
		{ label: 'FCF yield', sort: (r) => r.fcf_yield },
		{ label: 'EV / EBITDA', sort: (r) => r.ev_ebitda },
		{ label: 'P/B', sort: (r) => r.pb },
		{ label: 'Net cash ÷ price', sort: (r) => r.net_cash_share },
		{ label: 'Grade', sort: (r) => GRADE_ORDER[r.grade], align: 'center',
			title: 'Profit vs price: A = profits grew faster than the price, D = the price ran ahead' },
		{ label: '1 yr', sort: (r) => r.price_change_1y }
	];
</script>

<svelte:head>
	<title>{page.title}</title>
</svelte:head>

<h1>{page.title}</h1>
<p class="sub">
	{rows.length} companies from {page.etfs.join(', ')}
	{#if listName}plus {fromList.length} from your {listName} not in them{/if}
	· run {day(page.as_of)} · <span class="pos">{page.counts.green} cheap</span>, {page.counts.blue} fair or watch,
	<span class="neg">{page.counts.red} expensive or loss-making</span>, {page.counts.grey} not valued (developers, explorers,
	physical holders, no data)
</p>

<p class="method">
	<b>Signals:</b> Cheap = at least 20% below the 12x value · Fair = at or below the 15x value · Watch = between 15x and
	25x · Expensive = at or above 25x, or no positive earnings · Not valued = developers, explorers, physical holders.<br />
	<b>How it works.</b> Yahoo's latest twelve months (or latest year). Value = net profit per share × 12 / 15 + net cash
	per share – owner earnings taken as net profit (sustaining capex assumed equal to depreciation) and metals
	<b>not</b> re-priced to today's spot. Margin of safety at 12x; green = at least 20% below the 12x value. Companies with
	revenue under 2% of their market value are developers or explorers and are not valued (net cash ÷ price instead). This
	is a filter, not a verdict: a shortlisted company gets a full company file (metal sold, realised prices, AISC) before
	any decision. Click a ticker for its Yahoo page; click a column to sort.
</p>

<div class="shortlist">
	<b>Shortlist</b> (producers at least 20% below their 12x value, positive free cash flow, grade not D):
	{#each shortlist as r, i (r.ticker)}{i ? ', ' : ''}<b>{r.ticker}</b> ({pct(r.mos)}, {r.grade}){:else}none{/each}<br />
	<small>
		Next: <code>python tools/screen_miners.py --promote</code> writes draft company files for these to
		data/miners/companies, then <code>python tools/update_results.py --folder miners --tickers … --force</code> fills
		in the reported quarter, and <code>python -m valuescreen run --list miners</code> values them properly.
	</small>
</div>

<div style:--sticky-top="46px">
	<FilterBar>
		<ChoiceChips label="Signal" bind:value={signal} options={[
			{ value: 'green', label: 'Cheap' },
			{ value: 'blue', label: 'Fair / watch' },
			{ value: 'red', label: 'Expensive' },
			{ value: 'grey', label: 'Not valued' }
		]} />
		<ChoiceChips label="Metal" bind:value={metal} options={metals.map((m) => ({ value: m, label: titleCase(m) }))} />
		<ChoiceChips label="Stage" bind:value={stage} options={[
			{ value: 'producer', label: 'Producers' },
			{ value: 'developer / explorer', label: 'Developers' },
			{ value: 'physical holder', label: 'Physical' }
		]} />
		<ChoiceChips label="List" bind:value={held} options={[{ value: 'yes', label: heldLabel }]} />
		<SearchBox bind:value={query} placeholder="Search ticker, name, ETF" />
		<span>{shown.length} shown</span>
	</FilterBar>

	<SortableTable rows={shown} {columns} rowKey={(r) => r.ticker} signal={(r) => r.signal}>
		{#snippet row(r: MinerRow)}
			<td class="company">
				<a href="https://finance.yahoo.com/quote/{r.yahoo}" target="_blank" rel="noopener"><b>{r.ticker}</b></a>
				{#if r.in_list}<span class="tag held">{r.in_list}</span>{:else if r.in_files}<span class="tag">in your files</span>{/if}
				<br /><small>{r.name}</small>
				{#if r.flags.length}<br /><span class="flags">{r.flags.map((f) => `[${f}]`).join(' ')}</span>{/if}
			</td>
			<td><SignalBadge signal={r.signal} label={r.action} /></td>
			<td class={(r.mos ?? -1) >= 0 ? 'pos' : 'neg'}>{pct(r.mos)}</td>
			<td>{r.metals.join(', ')}<br /><small>{r.etfs.join(' ')}</small></td>
			<td>{r.stage}<br /><small>{r.period}</small></td>
			<td>{money(r.price, r.currency)}<br /><small>{r.price_date}</small></td>
			<td>{billions(r.market_value_usd, 1)}</td>
			<td>{r.v12 == null ? '–' : `${money(r.v12, r.currency)}–${money(r.v15, r.currency)}`}</td>
			<td>{times(r.p_ocf)}</td>
			<td>{pct(r.fcf_yield, 1)}</td>
			<td>{times(r.ev_ebitda)}</td>
			<td>{num(r.pb, 1)}</td>
			<td>{pct(r.net_cash_share)}</td>
			<td class="center"><Grade grade={r.grade} /></td>
			<td>{pct(r.price_change_1y)}</td>
		{/snippet}
	</SortableTable>
</div>

<p class="small">No figures from Yahoo for: {page.missing.join(', ') || 'none'}.</p>
<p class="small">
	Prices in each exchange's currency; values converted from the statements' currency where it differs (flagged). Market
	value in US$.
</p>

<style>
	.method {
		color: var(--ink2);
		font-size: 13px;
		max-width: 1000px;
	}

	.shortlist {
		background: var(--soft);
		border-left: 3px solid var(--green);
		padding: 9px 13px;
		margin: 10px 0;
		font-size: 13.5px;
	}

	.small {
		font-size: 12.5px;
		color: var(--ink2);
	}

	td {
		white-space: nowrap;
	}

	td.company {
		white-space: normal;
		min-width: 190px;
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

	.tag.held {
		background: var(--ink);
		color: var(--bg);
		border-color: var(--ink);
	}
</style>
