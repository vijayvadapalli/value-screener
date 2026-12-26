<!--
  Every company on a list in one table: price, value, margin of safety, buy level, signal, what the price assumes,
  tier and profit-vs-price figures. Filter by signal and grade, search, and sort on any column.
-->
<script lang="ts">
	import ChoiceChips from '#lib/components/ChoiceChips.svelte';
	import FilterBar from '#lib/components/FilterBar.svelte';
	import Grade from '#lib/components/Grade.svelte';
	import RichText from '#lib/components/RichText.svelte';
	import SearchBox from '#lib/components/SearchBox.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import SortableTable from '#lib/components/SortableTable.svelte';
	import { money, pct } from '#lib/format.ts';
	import { GRADE_ORDER, SIGNAL_ORDER, type Column } from '#lib/sort.ts';
	import type { SummaryRow } from '#lib/types.ts';

	let { rows, list }: { rows: SummaryRow[]; list: string } = $props();

	let signal = $state('');
	let grade = $state('');
	let query = $state('');

	const shown = $derived.by(() => {
		const q = query.trim().toLowerCase();
		return rows.filter(
			(r) =>
				(!signal || r.signal === signal) &&
				(!grade || r.grade === grade) &&
				(!q || `${r.ticker} ${r.name} ${r.sector}`.toLowerCase().includes(q))
		);
	});

	const columns: Column<SummaryRow>[] = [
		{ label: 'Ticker', sort: (r) => r.display_ticker, title: "Click a ticker for the company's full page" },
		{ label: 'Price', sort: (r) => r.price, title: 'Last closing share price and its date (orange = more than 7 days old)' },
		{ label: 'Value', sort: (r) => r.value_low, title: 'What a share is worth from the latest results; the line below says how it was valued' },
		{ label: 'Margin of safety', sort: (r) => r.margin_of_safety,
			title: 'How far the price is below the value: 30% = paying 70 for something worth 100. Last run in (brackets)' },
		{ label: 'Buy level', sort: (r) => r.buy_level, title: 'The price at which the signal turns green' },
		{ label: 'Signal', sort: (r) => SIGNAL_ORDER[r.signal],
			title: 'Green = buy, blue = watch / hold, red = expensive or no value. Hover a signal for the reason' },
		{ label: 'Price assumes', sort: (r) => r.assumes_sort,
			title: 'Growth stocks: the yearly profit growth the price needs. Miners: the metal price the share price implies' },
		{ label: 'Tier', sort: (r) => r.tier, align: 'center', title: 'How much the business is trusted, A = best' },
		{ label: 'Grade', sort: (r) => GRADE_ORDER[r.grade], align: 'center',
			title: 'Profits vs share price over about 3 years: A = profits outran the price, D = the price ran ahead' },
		{ label: 'P/E change', sort: (r) => r.pe_change, title: 'How the price-to-earnings ratio moved over the period; drives the grade' },
		{ label: 'Profit /yr', sort: (r) => r.profit_growth, title: 'Yearly profit growth over the period' },
		{ label: 'Price /yr', sort: (r) => r.price_growth, title: 'Yearly share price growth over the period' },
		{ label: 'ROE', sort: (r) => r.roe,
			title: "Return on equity: profit as a % of the shareholders' money in the business. 15–20%+ is good, under 10% weak" },
		{ label: 'Flags', title: 'Things to check yourself: stale data, one-offs, cyclicals and more' }
	];

	/** The hover card: the full action when the pill shortens it, the verdict, any cap and the flags. */
	function detail(r: SummaryRow): string {
		return [
			...(r.action !== r.action_short ? [`**${r.action}**`] : []),
			r.headline,
			...(r.signal_caps.length ? [`Capped at blue: ${r.signal_caps.join(', ')}.`] : []),
			...(r.flags.length ? [`Flags: ${r.flags.join(', ')}`] : [])
		].join('\n');
	}
</script>

<div style:--sticky-top="46px">
	<FilterBar>
		<ChoiceChips label="Signal" bind:value={signal} options={[
			{ value: 'green', label: 'Green' },
			{ value: 'blue', label: 'Blue' },
			{ value: 'red', label: 'Red' }
		]} />
		<ChoiceChips label="Grade" bind:value={grade} options={['A', 'B', 'C', 'D', 'n/m'].map((g) => ({ value: g, label: g }))} />
		<SearchBox bind:value={query} placeholder="Search ticker or name" />
		<span>{shown.length} shown</span>
	</FilterBar>

	<SortableTable rows={shown} {columns} rowKey={(r) => r.ticker} signal={(r) => r.signal}>
		{#snippet row(r: SummaryRow)}
			<td class="company"><a href="/{list}/{r.ticker}"><b>{r.display_ticker}</b></a><br /><small>{r.name}</small></td>
			<td>{money(r.price, r.price_ccy)}<br /><small class={{ late: r.price_late }}>{r.price_date}</small></td>
			<td><span class="nw"><RichText text={r.value} /></span><br /><small><RichText text={r.value_basis} /></small></td>
			<td class={(r.margin_of_safety ?? -1) >= 0 ? 'pos' : 'neg'}>
				{pct(r.margin_of_safety)}{#if r.previous_margin_of_safety != null}<br /><small>({pct(r.previous_margin_of_safety)})</small>{/if}
			</td>
			<td>
				{#if r.buy_level == null}–
				{:else if r.add_level != null}<span class="nw">start ≤ {money(r.buy_level, r.price_ccy)}</span><br /><small>add ≤ {money(r.add_level, r.price_ccy)}</small>
				{:else}<span class="nw">≤ {money(r.buy_level, r.price_ccy)}</span>{/if}
			</td>
			<td><SignalBadge signal={r.signal} label={r.action_short} detail={detail(r)} /></td>
			<td><RichText text={r.assumes} /></td>
			<td class="center">{r.tier || '–'}</td>
			<td class="center"><Grade grade={r.grade} /></td>
			<td>{pct(r.pe_change)}</td>
			<td>{pct(r.profit_growth)}</td>
			<td>{pct(r.price_growth)}</td>
			<td>{pct(r.roe)}</td>
			<td class="flags">{r.flags.map((f) => `[${f}]`).join(' ')}{#if r.npa}<br /><small>{r.npa}</small>{/if}</td>
		{/snippet}
	</SortableTable>
</div>

<style>
	td {
		white-space: nowrap;
	}
	td.company {
		white-space: normal;
		min-width: 170px;
	}
	td.flags {
		white-space: normal;
		font-size: 11px;
		color: var(--muted);
		max-width: 220px;
	}
	.center {
		text-align: center;
	}
	.late {
		color: var(--late);
	}
	.nw {
		white-space: nowrap;
	}
</style>
