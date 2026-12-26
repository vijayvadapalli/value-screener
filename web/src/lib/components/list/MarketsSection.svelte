<!--
  Markets – price only, not valued: commodities, an index and ETFs, one table of price facts, then a chart for each.
-->
<script lang="ts">
	import PriceChart from '#lib/components/PriceChart.svelte';
	import { num, pct } from '#lib/format.ts';
	import type { MarketRow } from '#lib/types.ts';

	let { rows }: { rows: MarketRow[] } = $props();
</script>

<section id="markets">
	<h2>Markets – price only, not valued</h2>
	<p class="notes">
		Price only – commodities, an index and ETFs have no earnings, so they are not valued. Daily prices from Yahoo
		(futures for gold, silver and oil); uranium is Cameco's month-end spot price, so it has no daily figures. vs 50-day /
		200-day = price against that moving average.
	</p>
	<div class="wrap">
		<table>
			<thead>
				<tr>
					<th>Market</th><th>Name</th><th>Price</th><th>Date</th><th>1 week</th><th>1 month</th><th>1 year</th>
					<th>vs 50-day</th><th>vs 200-day</th><th>RSI</th><th>52-week range</th>
				</tr>
			</thead>
			<tbody>
				{#each rows as r (r.ticker)}
					<tr>
						<td><a href="#m-{r.ticker}"><b>{r.ticker}</b></a></td>
						<td>{r.name}</td>
						<td>{num(r.price, 2)} <small>{r.unit}</small></td>
						<td>{r.date}</td>
						{#each [r.chg_1w, r.chg_1m, r.chg_1y, r.vs50, r.vs200] as x, i (i)}
							<td>{#if x == null}–{:else}<span class={x >= 0 ? 'pos' : 'neg'}>{pct(x, 1)}</span>{/if}</td>
						{/each}
						<td>{num(r.rsi, 0)}</td>
						<td>{num(r.low52, 2)}–{num(r.high52, 2)}</td>
					</tr>
				{/each}
			</tbody>
		</table>
	</div>
	{#each rows as r (r.ticker)}
		<h3 id="m-{r.ticker}">{r.ticker} – {r.name}</h3>
		{#if r.note}<p class="small">{r.note}</p>{/if}
		{#if r.chart}<PriceChart src={r.chart} />{/if}
	{/each}
</section>

<style>
	table {
		border-collapse: collapse;
		width: 100%;
		font-size: 13px;
	}
	th,
	td {
		padding: 5px 8px;
		border-bottom: 1px solid var(--line);
		text-align: left;
		white-space: nowrap;
	}
	th {
		background: var(--soft);
		color: var(--ink2);
		font-size: 12px;
	}
</style>
