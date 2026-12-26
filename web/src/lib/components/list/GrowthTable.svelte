<!--
  Growth companies – reverse DCF: value with no growth, at 10% and 20% a year, the growth the price needs (last run in
  brackets), margin of safety, P/E, quality and market value.
-->
<script lang="ts">
	import RichText from '#lib/components/RichText.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import SortableTable from '#lib/components/SortableTable.svelte';
	import { billions, money, num, pct } from '#lib/format.ts';
	import { SIGNAL_ORDER, type Column } from '#lib/sort.ts';
	import type { SummaryRow } from '#lib/types.ts';

	let { rows, list, note }: { rows: SummaryRow[]; list: string; note: string } = $props();

	const columns: Column<SummaryRow>[] = [
		{ label: 'Ticker', sort: (r) => r.display_ticker },
		{ label: 'Price', sort: (r) => r.price },
		{ label: 'No growth', sort: (r) => r.growth?.v0 },
		{ label: '@ 10%/yr', sort: (r) => r.growth?.v10 },
		{ label: '@ 20%/yr', sort: (r) => r.growth?.v20 },
		{ label: 'Growth needed', sort: (r) => r.growth?.implied_growth },
		{ label: 'MoS', sort: (r) => r.margin_of_safety },
		{ label: 'P/E', sort: (r) => r.growth?.pe },
		{ label: 'Quality' },
		{ label: 'Mkt value', sort: (r) => r.growth?.market_value_usd_bn },
		{ label: 'Signal', sort: (r) => SIGNAL_ORDER[r.signal] },
		{ label: 'Buy price', sort: (r) => r.buy_level }
	];
</script>

<h3 id="growth">Growth companies – reverse DCF</h3>
<SortableTable {rows} {columns} rowKey={(r) => r.ticker} signal={(r) => r.signal}>
	{#snippet row(r: SummaryRow)}
		<td><a href="/{list}/{r.ticker}"><b>{r.display_ticker}</b></a><br /><small>{r.name}</small></td>
		<td>{money(r.price, r.price_ccy)}</td>
		<td>{money(r.growth?.v0, r.price_ccy)}</td>
		<td>{money(r.growth?.v10, r.price_ccy)}</td>
		<td>{money(r.growth?.v20, r.price_ccy)}</td>
		<td><b>{pct(r.growth?.implied_growth, 1)}</b>{#if r.growth?.previous_implied_growth != null}<br /><small>({pct(r.growth?.previous_implied_growth, 1)})</small>{/if}</td>
		<td class={(r.margin_of_safety ?? -1) > 0 ? 'pos' : 'neg'}>{pct(r.margin_of_safety)}</td>
		<td>{r.growth?.pe ? num(r.growth.pe) : '–'}</td>
		<td><RichText text={r.growth?.quality} /></td>
		<td>{billions(r.growth?.market_value_usd_bn)}</td>
		<td><SignalBadge signal={r.signal} label={r.action_short} /></td>
		<td>{r.buy_level ? money(r.buy_level, r.price_ccy) : '–'}</td>
	{/snippet}
</SortableTable>
<p class="small"><RichText text={note} /></p>

<style>
	td {
		white-space: nowrap;
	}
</style>
