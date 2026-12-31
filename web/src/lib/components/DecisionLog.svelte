<!--
  The decision log on the private decisions page: each call with what the screener said then (price, value, signal),
  what it says today, how the price has moved since, and whether that is the way the call wanted (buy_zone.review).
-->
<script lang="ts">
	import RichText from '#lib/components/RichText.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import { day, money, pct } from '#lib/format.ts';
	import type { DecisionReview } from '#lib/types.ts';

	let { log }: { log: DecisionReview[] } = $props();

	const right = $derived(log.filter((d) => d.verdict === 'right').length);
	const wrong = $derived(log.filter((d) => d.verdict === 'wrong').length);
</script>

{#if log.length}
	<p class="notes">
		{log.length} decisions · the price has since moved the way the call wanted in <b class="pos">{right}</b>, against it in
		<b class="neg">{wrong}</b> (a move of 2% or more; a buy wants the price up, a sell, trim, skip or wait wants it down).
		A short move says little: read the reason and what would change your mind.
	</p>
	<div class="wrap">
		<table>
			<thead>
				<tr>
					<th>Date</th><th>Company</th><th>Decision</th><th>Why · what would change it</th>
					<th>Then</th><th>Now</th><th class="num">Price since</th>
				</tr>
			</thead>
			<tbody>
				{#each log as d, i (i)}
					<tr class={d.verdict}>
						<td class="nowrap">{day(d.date)}</td>
						<td><a href="#{d.ticker}" id={d.ticker}><b>{d.ticker}</b></a></td>
						<td><span class="dec">{d.decision}</span></td>
						<td class="why">
							{#if d.note}{d.note}{/if}
							{#if d.revisit}<br /><small>Would change: {d.revisit}</small>{/if}
						</td>
						<td>{@render figures(d.price, d.currency, d.value, d.signal, d.action)}</td>
						<td>{@render figures(d.now_price, d.now_currency, d.now_value, d.now_signal, d.now_action)}</td>
						<td class="num {d.verdict === 'right' ? 'pos' : d.verdict === 'wrong' ? 'neg' : ''}">{pct(d.change)}</td>
					</tr>
				{/each}
			</tbody>
		</table>
	</div>
{:else}
	<p class="notes">
		No decisions recorded yet. Add one with <code>python tools/decide.py TICKER buy "why" --revisit "what would change it"</code>.
	</p>
{/if}

{#snippet figures(price: number | null, ccy: string, value: string, signal: DecisionReview['signal'], action: string)}
	{#if price == null && !value}
		<small class="muted">–</small>
	{:else}
		{money(price, ccy || 'USD')}{#if value}{' · '}<small>value <RichText text={value} /></small>{/if}
		{#if signal}<br /><SignalBadge {signal} label={action || signal} />{/if}
	{/if}
{/snippet}

<style>
	.wrap {
		overflow-x: auto;
	}

	table {
		border-collapse: collapse;
		width: 100%;
		font-size: 13.5px;
	}

	th,
	td {
		text-align: left;
		vertical-align: top;
		padding: 7px 9px;
		border-bottom: 1px solid var(--line);
	}

	th {
		font-weight: 600;
		color: var(--muted);
		font-size: 12px;
	}

	.num {
		text-align: right;
		white-space: nowrap;
	}

	.nowrap {
		white-space: nowrap;
	}

	.why {
		max-width: 380px;
	}

	.dec {
		text-transform: capitalize;
		font-weight: 600;
	}

	tr.right {
		background: var(--tint-green);
	}

	tr.wrong {
		background: var(--tint-red);
	}

	.muted {
		color: var(--muted);
	}
</style>
