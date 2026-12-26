<!--
  Profit growth against share-price growth over about three years, with the grade it earns (profit_vs_price.py).
-->
<script lang="ts">
	import Grade from '#lib/components/Grade.svelte';
	import KvTable, { type KvRow } from '#lib/components/KvTable.svelte';
	import RichText from '#lib/components/RichText.svelte';
	import { amount, money, num, pct } from '#lib/format.ts';
	import type { ProfitVsPrice } from '#lib/types.ts';

	let { pvp }: { pvp: ProfitVsPrice | null } = $props();

	const rows = $derived.by((): KvRow[] => {
		if (!pvp) return [];
		const local = pvp.source === 'v2'; // Nifty: EPS and 5-year ROE from the company file
		const ccy = pvp.report_ccy;
		return [
			...(local ? [] : [{ label: 'Sales growth a year', value: pct(pvp.sales_growth) }]),
			{ label: `Profit growth a year${pvp.source === 'yahoo' || local ? ' (EPS)' : ''}`, value: pct(pvp.profit_growth) },
			local
				? { label: 'EPS then → now', value: `${money(pvp.eps_then, ccy)} → ${money(pvp.eps_now, ccy)}` }
				: { label: 'Net profit then → now', value: `${amount(pvp.profit_then, ccy, pvp.unit)} → ${amount(pvp.profit_now, ccy, pvp.unit)}` },
			{ label: 'Share price growth a year', value: pct(pvp.price_growth) },
			{ label: 'Share price, last year', value: pct(pvp.price_change_1y) },
			{ label: 'P/E change over the period', value: pct(pvp.pe_change) },
			{ label: 'P/E now', value: pvp.pe_now ? num(pvp.pe_now) : '–' },
			{ label: `Return on equity${local ? ' (5-year average)' : ''}`, value: pct(pvp.roe, 0, false) },
			{ label: 'Period', value: `${pvp.base_label ?? '?'} → ${pvp.latest_label ?? '?'} (${num(pvp.years)} years)` }
		];
	});
	const bare = $derived(!!pvp && pvp.grade === 'n/m' && pvp.profit_growth == null && pvp.sales_growth == null);
</script>

<h3>Profit growth vs price growth</h3>
{#if !pvp}
	<p class="small">No profit-vs-price figures for this company (none fetched, or the list was run with --no-profit).</p>
{:else}
	<div class="pvp">
		<div class="big"><Grade grade={pvp.grade} /></div>
		<div>
			<p><RichText text={pvp.comment} /></p>
			{#if !bare}
				<KvTable {rows} />
				<p class="small">
					Source: {pvp.source_label}{#if pvp.page} · <a href={pvp.page} target="_blank" rel="noopener">Screener page</a>{/if}
				</p>
			{/if}
		</div>
	</div>
{/if}

<style>
	.pvp {
		display: grid;
		grid-template-columns: 64px minmax(0, 640px);
		gap: 16px;
		align-items: start;
	}
	.big :global(.grade) {
		font-size: 40px;
		line-height: 1;
	}
</style>
