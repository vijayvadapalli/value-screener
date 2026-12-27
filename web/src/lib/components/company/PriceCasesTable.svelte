<!--
  The value at a few metal prices (config price_cases), one table per metal: the company's own model re-run with that
  one metal moved. Green = at or above today's price.
-->
<script lang="ts">
	import { money, pct, times } from '#lib/format.ts';
	import type { PriceCases } from '#lib/types.ts';

	let { tables, price, currency }: { tables: PriceCases[]; price: number; currency: string } = $props();

	const metalPrice = (x: number) => x.toLocaleString('en-US', { minimumFractionDigits: x >= 100 ? 0 : 2, maximumFractionDigits: x >= 100 ? 0 : 2 });
	const title = (metal: string) => metal.charAt(0).toUpperCase() + metal.slice(1);
</script>

<h3>Price cases <small>– assumption, not reported</small></h3>
{#each tables as t (t.metal)}
	<table class="cases">
		<thead>
			<tr><th>{title(t.metal)} (US$/{t.unit})</th>{#each t.headers as h (h)}<th>{h}</th>{/each}</tr>
		</thead>
		<tbody>
			{#each t.rows as row (row.price)}
				<tr class={{ bold: row.spot }}>
					<td>{metalPrice(row.price)}{' '}<small>{row.spot ? "today's spot" : `${pct(row.change, 0, true)} vs spot`}</small></td>
					{#each row.values as v, i (i)}<td class={{ pos: v >= price }}>{money(v, currency)}</td>{/each}
					{#if t.kind === 'nav'}<td>{times(row.price_to_nav, 2)}</td>{/if}
				</tr>
			{/each}
		</tbody>
	</table>
	{#if t.note}<p class="small">{t.note}</p>{/if}
{/each}
<p class="small">
	Value per share if the metal price held at each case, the company's own model re-run with that one metal moved and
	everything else at spot. Green: at or above today's price ({money(price, currency)}). Not a forecast: it shows what
	you would have to believe about the metal price.
</p>

<style>
	h3 small {
		font-weight: 400;
		color: var(--muted);
	}
	.cases {
		border-collapse: collapse;
		width: 100%;
		font-size: 13px;
		margin: 6px 0;
	}
	th,
	td {
		padding: 4px 8px;
		border-bottom: 1px solid var(--line);
		text-align: right;
	}
	th:first-child,
	td:first-child {
		text-align: left;
	}
	th {
		color: var(--ink2);
		font-weight: 600;
	}
	tr.bold td {
		font-weight: 600;
	}
	td small {
		color: var(--muted);
		font-weight: 400;
	}
	.pos {
		color: var(--green);
	}
</style>
