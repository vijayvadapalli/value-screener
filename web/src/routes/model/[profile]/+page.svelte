<!--
  A model portfolio: key figures, how it is built, the sleeves, every holding, the next names in line and what was
  left out. The Python version is valuescreen/model_portfolio.py (report).
-->
<script lang="ts">
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import SortableTable from '#lib/components/SortableTable.svelte';
	import StatCards, { type StatCard } from '#lib/components/StatCards.svelte';
	import { billions, day, num, pct } from '#lib/format.ts';
	import type { Column } from '#lib/sort.ts';
	import type { Holding } from '#lib/types.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const page = $derived(data.page);

	// Each sleeve's colour, as the bar on the left of its holdings.
	const SLEEVE_COLOUR: Record<string, string> = {
		us: 'var(--blue)',
		mining: 'var(--late)',
		energy: 'var(--red)',
		uranium: 'var(--green)',
		defensive: 'var(--muted)'
	};

	const thirds = $derived(page.holdings.filter((h) => h.entry === 'third').length);

	const cards: StatCard[] = $derived([
		{ label: 'Positions', value: String(page.holdings.length), caption: `${thirds} starting with a third` },
		{ label: 'In stocks now', value: pct(page.in_stocks, 0, false), caption: 'of the portfolio, full positions' },
		{ label: 'Waiting in T-bills', value: pct(page.waiting, 1, false), caption: "for the rest of the 'thirds'" },
		...(page.risk
			? [
					{ label: 'Past-year volatility', value: pct(page.risk.volatility, 0, false),
						caption: "of today's mix, backward-looking" },
					{ label: 'Worst fall in the past year', value: pct(page.risk.max_fall),
						caption: "today's mix, backward-looking" }
				]
			: [])
	]);

	// "us quality value 40% · … · defensive 20% (gold, T-bills)"
	const sleeveMix = $derived(
		page.sleeves
			.map((s) => `${s.label.toLowerCase()} ${pct(s.target, 0, false)}${s.key === 'defensive' ? ' (gold, T-bills)' : ''}`)
			.join(' · ')
	);

	const order = $derived(new Map(page.holdings.map((h, i) => [h.ticker, i + 1])));

	const columns: Column<Holding>[] = [
		{ label: '#', sort: (h) => order.get(h.ticker) },
		{ label: 'Holding', sort: (h) => h.ticker },
		{ label: 'Sleeve', sort: (h) => h.sleeve_label },
		{ label: 'Market value', sort: (h) => h.market_value_bn, align: 'right' },
		{ label: 'Weight', sort: (h) => h.weight, align: 'right' },
		{ label: 'Entry', sort: (h) => h.entry, title: 'Full position now, or start with a third and keep the rest in T-bills' },
		{ label: 'Why (value · quality)' },
		{ label: 'Momentum', title: 'Price against its 200-day average, and the 6-month return' },
		{ label: 'Volatility', sort: (h) => h.volatility, align: 'right', title: "Past year's daily moves, annualised" },
		{ label: 'Worst fall 1 yr', sort: (h) => h.max_fall, align: 'right' },
		{ label: 'Score', sort: (h) => h.score, align: 'right', title: 'Value, quality and momentum combined, 0 to 1' },
		{ label: 'Buy at or below', sort: (h) => h.buy_level, align: 'right' },
		{ label: 'Exit' },
		{ label: 'From', sort: (h) => h.source }
	];
</script>

<svelte:head>
	<title>{page.title}</title>
</svelte:head>

<h1>{page.title}</h1>
<p class="sub">
	{page.holdings.length} positions across {page.sleeves.length} sleeves · built {day(page.as_of)} from that day's reports
	· educational framework, not investment advice
</p>

<StatCards {cards} />

<p class="method"><b>{page.blurb}</b> Sleeves: {sleeveMix}.</p>
<p class="method">
	<b>How it is built.</b> Every holding needs a <b>margin of safety</b> on its own model (producers at least 20% below
	the 12x value or tier A at or below 15x; growth stocks needing at most 5–8% a year), <b>quality</b> (no stale or
	flagged data, AISC ≤ 60% of spot, debt ≤ 3× EBITDA, no heavy dilution, cash conversion ≥ 70%, grade not D; no
	developers, explorers or tier-C juniors) and is scored {pct(page.weights.value, 0, false)} value,
	{pct(page.weights.quality, 0, false)} quality, {pct(page.weights.momentum, 0, false)} momentum. <b>Momentum</b> decides
	how much to buy now: at or above 95% of the 200-day average with a positive 6-month return = full position, otherwise
	<b>start a third</b> and keep the rest in T-bills. Weights within a sleeve follow inverse volatility, at most
	{pct(page.max_weight, 0, false)} per name; a sleeve without enough qualifying names is filled with its ETF. Rebalance
	monthly, or when a holding's signal turns red.
</p>

<h3>Sleeves</h3>
<table class="sleeves">
	<thead><tr><th>Sleeve</th><th class="right">Target</th><th class="right">Now</th><th class="right">Names</th></tr></thead>
	<tbody>
		{#each page.sleeves as sleeve (sleeve.key)}
			<tr style:--edge={SLEEVE_COLOUR[sleeve.key]}>
				<td>{sleeve.label}</td>
				<td class="right">{pct(sleeve.target, 0, false)}</td>
				<td class="right">{pct(sleeve.now, 1, false)}</td>
				<td class="right">{sleeve.names}</td>
			</tr>
		{/each}
	</tbody>
</table>

<h3>Holdings</h3>
<SortableTable
	rows={page.holdings}
	{columns}
	rowKey={(h) => h.ticker}
	edge={(h) => SLEEVE_COLOUR[h.sleeve] ?? null}
>
	{#snippet row(h: Holding)}
		<td>{order.get(h.ticker)}</td>
		<td>
			<a href="https://finance.yahoo.com/quote/{h.yahoo}" target="_blank" rel="noopener"><b>{h.ticker}</b></a><br />
			<small>{h.name}</small>
			{#if h.flags.length}<br /><span class="flags">{h.flags.map((f) => `[${f}]`).join(' ')}</span>{/if}
		</td>
		<td>{h.sleeve_label}</td>
		<td class="right">{billions(h.market_value_bn)}</td>
		<td class="right">
			<b>{pct(h.weight, 1, false)}</b>
			{#if Math.abs(h.target_weight - h.weight) > 1e-6}<br /><small>target {pct(h.target_weight, 1, false)}</small>{/if}
		</td>
		<td>
			{#if h.entry === 'full'}
				<SignalBadge signal="green" label="Full" />
			{:else}
				<SignalBadge signal="blue" label="Start a third" />
			{/if}
		</td>
		<td>{h.why}</td>
		<td>{h.momentum || '–'}</td>
		<td class="right">{pct(h.volatility, 0, false)}</td>
		<td class="right">{pct(h.max_fall)}</td>
		<td class="right">{num(h.score, 2)}</td>
		<td class="right nowrap">{h.buy_level == null ? '–' : `≤ ${num(h.buy_level, 2)}`}</td>
		<td>{h.exit_rule}</td>
		<td>{#if h.source_page}<a href="/{h.source_page}">{h.source}</a>{:else}{h.source}{/if}</td>
	{/snippet}
</SortableTable>

<h3>Next in line</h3>
<ul class="small">
	{#each page.next as n (n.ticker)}
		<li><b>{n.ticker}</b> ({n.sleeve_label}, score {num(n.score, 2)}) – {n.why}</li>
	{:else}
		<li>none</li>
	{/each}
</ul>

<h3>Left out</h3>
<p class="small">
	{Object.entries(page.excluded)
		.map(([reason, count]) => `${reason}: ${count}`)
		.join(' · ')}
</p>
{#if page.notes.length}
	<ul class="small">
		{#each page.notes as note (note)}<li>{note}</li>{/each}
	</ul>
{/if}

<p class="small footnote">
	Volatility and worst fall use the past year's daily closes and describe what today's mix would have done – not a
	forecast. Prices in each listing's currency.
</p>

<style>
	.method {
		color: var(--ink2);
		font-size: 13px;
		max-width: 1000px;
	}

	.small {
		font-size: 12.5px;
		color: var(--ink2);
	}

	.footnote {
		margin-top: 24px;
	}

	.flags {
		font-size: 11px;
		color: var(--muted);
	}

	.right {
		text-align: right;
	}

	.nowrap {
		white-space: nowrap;
	}

	.sleeves {
		border-collapse: collapse;
		font-size: 13px;
		margin: 6px 0 14px;
	}

	.sleeves th,
	.sleeves td {
		padding: 4px 12px;
		border-bottom: 1px solid var(--line);
	}

	.sleeves th {
		text-align: left;
		color: var(--ink2);
		font-size: 12px;
	}

	.sleeves td:first-child {
		box-shadow: inset 3px 0 var(--edge);
	}
</style>
