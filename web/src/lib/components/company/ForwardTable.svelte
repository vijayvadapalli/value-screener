<!--
  Owner earnings for coming years from the company's own estimates (forward.py): the trailing row, each year with its
  values at the model's multiples, analyst consensus as a reference, each year's lines, and the checks.
-->
<script lang="ts">
	import { money, num, times } from '#lib/format.ts';
	import type { Forward } from '#lib/types.ts';

	let { forward, price, currency }: { forward: Forward; price: number; currency: string } = $props();

	const [lo, hi, sell] = $derived(forward.multiples);
	const m = (x: number) => num(x, 0);
</script>

<h3>Forward – the company's own estimates <small>– assumption, not reported</small></h3>
<div class="wrap">
	<table class="fwd">
		<thead>
			<tr><th>Year</th><th>Owner earnings / share</th><th>{lo}x</th><th>{hi}x</th><th>{sell}x sell</th><th>Price ÷ earnings</th></tr>
		</thead>
		<tbody>
			<tr class="bold">
				<td>Trailing (reported)</td><td>{money(forward.trailing_oe, currency)}</td>
				{#each forward.trailing_values as v, i (i)}<td>{money(v, currency)}</td>{/each}
				<td>{times(forward.trailing_pe)}</td>
			</tr>
			{#each forward.years as y (y.year)}
				<tr>
					<td>{y.year} <small>company estimates</small></td><td>{money(y.oe_ps, currency)}</td>
					{#each y.values as v, i (i)}<td class={{ pos: v >= price }}>{money(v, currency)}</td>{/each}
					<td>{times(y.pe)}</td>
				</tr>
			{/each}
			{#each forward.consensus as c (c.year)}
				<tr>
					<td>{c.year} <small>analyst consensus EPS</small></td><td>{money(c.eps_pc, currency)}</td>
					<td colspan="3" class="ref">
						<small>
							{c.currency} {num(c.eps, 2)} a share, {c.analysts ?? '?'} analysts{#if c.low != null && c.high != null}, range {num(c.low, 2)}–{num(c.high, 2)}{/if}
							– {c.source}, {c.date}. Adjusted EPS, not owner earnings: reference only
						</small>
					</td>
					<td>{times(c.pe)}</td>
				</tr>
			{/each}
		</tbody>
	</table>
</div>
{#each forward.years as y (y.year)}
	<details>
		<summary>{y.year}: owner earnings {m(y.oe_m)}m ({forward.currency}) – {y.basis}</summary>
		<table class="lines">
			<tbody>
				{#each y.lines as line (line.name)}
					<tr><td>{line.name}{#if !line.taxed} <small>(after tax)</small>{/if}</td><td>{m(line.amount)}</td></tr>
				{/each}
				<tr class="bold"><td>Pre-tax total</td><td>{m(y.pre_tax)}</td></tr>
				<tr><td>Tax on the pre-tax total</td><td>{m(y.tax)}</td></tr>
				<tr class="bold"><td>Owner earnings</td><td>{m(y.oe_m)}</td></tr>
			</tbody>
		</table>
	</details>
{/each}
{#if forward.checks.length}
	<p class="small"><b>Checks</b></p>
	<ul class="small">{#each forward.checks as c (c)}<li>{c}</li>{/each}</ul>
{/if}
<p class="small">
	Built line by line from the company's outlook, capital plan and contract table (sources in the assumptions below).
	The headline value stays on reported results. Green: at or above today's price.
</p>

<style>
	h3 small,
	td small {
		font-weight: 400;
		color: var(--muted);
	}
	.wrap {
		overflow-x: auto;
	}
	table {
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
	td:first-child,
	td.ref {
		text-align: left;
	}
	th {
		color: var(--ink2);
		font-weight: 600;
	}
	tr.bold td {
		font-weight: 600;
	}
	.pos {
		color: var(--green);
	}
	.lines {
		max-width: 560px;
	}
	summary {
		cursor: pointer;
		font-size: 13px;
		margin: 4px 0;
	}
</style>
