<!--
  The buy zone (all three: valuation green, price near support, RSI low) and the review list (two of the three), with
  the decision log beside them (buy_zone.py): on the published list page only the entries marked public, on the private
  decisions page (`everything`) the whole log – or none (`log={false}`), where the page shows it in full elsewhere.
-->
<script lang="ts">
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import { day, num, pct } from '#lib/format.ts';
	import type { BuyZone, BuyZoneRow } from '#lib/types.ts';

	let {
		zone,
		list,
		everything = false,
		log = true
	}: { zone: BuyZone; list: string; everything?: boolean; log?: boolean } = $props();

	const buy = $derived(zone.rows.filter((r) => r.met === 3));
	const review = $derived(zone.rows.filter((r) => r.met === 2));
	const near = $derived(+(zone.near_support * 100).toPrecision(6));
	const latest = $derived(new Map([...zone.decisions].reverse().map((d) => [d.ticker, d])));
	const LIMIT = 12;

	const price = (x: number | null) => (x == null ? '' : String(+x.toPrecision(6)));
</script>

<section id="buyzone">
	<h2>Buy zone – {buy.length} now, {review.length} to review</h2>
	<p class="notes">
		<b>Buy zone</b> = all three: valuation green, the price at most {near}% above the nearest support (auto or watched),
		and the 14-day RSI below {zone.max_rsi}. <b>Review</b> = two of the three. A prompt to look, not a trade: check the
		news and the latest results first.
	</p>
	<div class={log ? 'grid' : ''}>
		<div>
			<h3>Buy zone</h3>
			{@render table(buy, 'No company meets all three today.')}
			<h3>Review</h3>
			{@render table(review, 'No company meets two of the three today.')}
		</div>
		{#if log}<div>
			<h3>Decision log</h3>
			{#if zone.decisions.length}
				<ul class="log">{#each zone.decisions.slice(0, LIMIT) as d, i (i)}{@render entry(d)}{/each}</ul>
				{#if zone.decisions.length > LIMIT}
					<details><summary>{zone.decisions.length - LIMIT} older</summary>
						<ul class="log">{#each zone.decisions.slice(LIMIT) as d, i (i)}{@render entry(d)}{/each}</ul>
					</details>
				{/if}
				{#if !everything}<p class="notes">Entries chosen for publishing. The full log is kept privately.</p>{/if}
			{:else}
				<p class="notes">{everything ? 'No decisions recorded yet.' : 'No decisions published yet.'}</p>
			{/if}
		</div>{/if}
	</div>
</section>

{#snippet entry(d: BuyZone['decisions'][number])}
	<li>
		<small>{day(d.date)}</small> <b>{d.ticker}</b> <span class="dec">{d.decision}</span>{#if d.price != null} at {price(d.price)}{/if}{#if d.note} – {d.note}{/if}
	</li>
{/snippet}

{#snippet tick(ok: boolean)}<span class={ok ? 'pos' : 'neg'}>{ok ? '✓' : '✗'}</span>{/snippet}

{#snippet table(rows: BuyZoneRow[], none: string)}
	{#if rows.length}
		<div class="wrap">
			<table>
				<thead>
					<tr><th>Company</th><th>Price</th><th>Valuation</th><th>Nearest support (≤ {near}% above)</th><th>RSI (&lt; {zone.max_rsi})</th></tr>
				</thead>
				<tbody>
					{#each rows as r (r.ticker)}
						<tr>
							<td>
								<a href="/{list}/{r.ticker}"><b>{r.display_ticker}</b></a><br /><small>{r.name}</small>
								{#if r.missing.length}<br /><small>missing: {r.missing.join(', ')}</small>{/if}
								{#if latest.get(r.ticker)}<br /><small>last decision {day(latest.get(r.ticker)!.date)}: {latest.get(r.ticker)!.decision}</small>{/if}
							</td>
							<td>{price(r.price)} <small>{r.currency}</small></td>
							<td>{@render tick(r.value_ok)} <SignalBadge signal={r.signal} label={r.signal ?? '–'} /></td>
							<td>
								{@render tick(r.support_ok)} {price(r.support)}{#if r.support_source === 'watched'} <small>(watched)</small>{/if}
								<br /><small>price {pct(r.distance, 1)} above it</small>
							</td>
							<td>{@render tick(r.rsi_ok)} {r.rsi == null ? '–' : num(r.rsi, 0)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{:else}
		<p class="notes">{none}</p>
	{/if}
{/snippet}

<style>
	.grid {
		display: grid;
		grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr);
		gap: 24px;
		align-items: start;
	}
	@media (max-width: 900px) {
		.grid {
			grid-template-columns: 1fr;
		}
	}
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
		vertical-align: top;
	}
	th {
		background: var(--soft);
		color: var(--ink2);
		font-size: 12px;
	}
	.log {
		list-style: none;
		padding: 0;
		margin: 6px 0;
		font-size: 13px;
	}
	.log li {
		padding: 5px 0;
		border-bottom: 1px solid var(--line);
	}
	.dec {
		font-weight: 600;
		text-transform: uppercase;
		font-size: 11.5px;
		letter-spacing: 0.03em;
		color: var(--blue);
	}
</style>
