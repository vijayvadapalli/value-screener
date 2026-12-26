<!--
  ETF look-through: how much of each fund our valued companies cover, and what the fund is worth on their values.
-->
<script lang="ts">
	import { num } from '#lib/format.ts';
	import type { EtfLookthrough } from '#lib/types.ts';

	let { items }: { items: EtfLookthrough[] } = $props();

	const whole = (x: number | null) => (x == null ? '–' : `${num(x * 100, 0)}`);
</script>

{#each items as lt (lt.etf)}
	<section id="etf-{lt.etf}">
		<h2>{lt.etf} – look-through</h2>
		<p class="notes">
			{#if lt.ratio_lo != null}
				Valued holdings cover <b>{num(lt.coverage_weight, 1)}%</b> of the fund; look-through value ≈
				<b>{whole(lt.ratio_lo)}–{whole(lt.ratio_hi)}%</b> of the price.
			{:else}No holdings valued.{/if}
		</p>
		<table>
			<thead><tr><th>Holding</th><th>Name</th><th>Weight</th><th>Value ÷ price</th></tr></thead>
			<tbody>
				{#each lt.holdings as h (h.ticker)}
					<tr>
						<td>{h.ticker}</td><td>{h.name}</td><td>{num(h.weight, 2)}%</td>
						<td>{h.valued ? `${whole(h.coverage_lo)}–${whole(h.coverage_hi)}%` : 'not valued'}</td>
					</tr>
				{/each}
			</tbody>
		</table>
	</section>
{/each}

<style>
	table {
		border-collapse: collapse;
		font-size: 13px;
		width: 100%;
		max-width: 800px;
	}
	th,
	td {
		padding: 4px 8px;
		border-bottom: 1px solid var(--line);
		text-align: left;
	}
</style>
