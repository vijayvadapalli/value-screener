<!--
  The resource screen (resource_screen.py): value at spot, value with the metal lower, volume growth and the return
  of a 5-year hold for producers; developers and physical holders on their NAV rules.
-->
<script lang="ts">
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import { money, num, pct } from '#lib/format.ts';
	import type { ResourceRow, ResourceScreen } from '#lib/types.ts';
	import { shortAction } from '#lib/words.ts';

	let { screen, list }: { screen: ResourceScreen; list: string } = $props();

	const whole = (x: number) => pct(x, 0, false);
	const top = $derived(screen.rows.filter((r) => r.tier));
	const rest = $derived(screen.rows.filter((r) => !r.tier));
	const shortlisted = $derived(top.filter((r) => r.tier === 'shortlist').length);
	const MISSED = $derived<Record<string, string>>({
		value: 'value', stress: `metal −${whole(screen.metal_drop)}`, growth: 'volume growth', return: '5-yr return'
	});
	const navModel = (r: ResourceRow) => ['developer', 'physical', 'leases'].includes(r.model);

	function whyNot(r: ResourceRow): string {
		const why = r.tier === 'shortlist' ? [] : r.missed.map((m) => MISSED[m] ?? m);
		return [why.length ? `misses: ${why.join(', ')}` : '', r.guards.join(', ')].filter(Boolean).join(' · ');
	}
</script>

<section id="screen">
	<h2>Screen – {shortlisted} shortlisted, {top.length - shortlisted} near misses of {screen.rows.length}</h2>
	<p class="notes">
		<b>Value that survives a lower metal price.</b> A miner's profit follows its metal, so the P/E and growth screen is
		translated: shortlist = price at or below <b>fair value</b> (15x owner earnings at today's spot; 13x cash flow for
		oil), still at or below it with the metal <b>{whole(screen.metal_drop)} lower</b>, <b>volume growth</b> of at least
		{whole(screen.min_volume_growth)} a year (revenue growth over about 3 years with the metal-price change taken out –
		approximate: revenue is in the company's currency and acquisitions count as growth), and at least
		{whole(screen.min_return)} a year over a {screen.years}-year hold with earnings flat at today's spot, sold at fair value.
		Guards: positive owner earnings, AISC ≤ {whole(screen.max_cost_ratio)} of spot where known, current results. Near
		miss: fair value met and one other check short. Developers and physical holders: their NAV rules (shortlist at the
		buy level, near miss up to 1.0× NAV). Share dilution is not checked yet.
	</p>
	{#if top.length}{@render table(top)}{:else}<p class="notes">No company passes, or nearly passes, today.</p>{/if}
	{#if rest.length}
		<details><summary>All {rest.length} others</summary>{@render table(rest)}</details>
	{/if}
</section>

{#snippet signed(x: number | null, digits: number)}
	{#if x == null}–{:else}<span class={x >= 0 ? 'pos' : 'neg'}>{pct(x, digits)}</span>{/if}
{/snippet}

{#snippet table(rows: ResourceRow[])}
	<div class="wrap">
		<table>
			<thead>
				<tr>
					<th>Company</th><th>Screen</th><th>Price</th><th>Fair value</th><th>Fair value, metal −{whole(screen.metal_drop)}</th>
					<th>Volume growth a year</th><th>5-yr return a year</th><th>Signal</th><th>Why not</th>
				</tr>
			</thead>
			<tbody>
				{#each rows as r (r.ticker)}
					<tr data-signal={r.signal}>
						<td>
							<a href="/{list}/{r.ticker}"><b>{r.ticker}</b></a><br /><small>{r.name}</small>
							{#if r.flags.length}<br /><small class="late">{r.flags.map((f) => `[${f}]`).join(' ')}</small>{/if}
						</td>
						<td>
							{#if r.tier === 'shortlist'}<SignalBadge signal="green" label="Shortlist" />
							{:else if r.tier === 'near miss'}<SignalBadge signal="blue" label="Near miss" />{/if}
						</td>
						<td>{money(r.price, r.price_ccy)}</td>
						{#if navModel(r)}
							<td>{r.pnav == null ? '–' : `${num(r.pnav, 2)}× NAV`}</td><td>–</td><td>–</td><td>–</td>
						{:else}
							<td>{money(r.fair, r.price_ccy)}</td>
							<td>{money(r.stress_value, r.price_ccy)}</td>
							<td>
								{#if r.volume_growth != null}
									{@render signed(r.volume_growth, 0)}<br /><small>sales {@render signed(r.sales_growth, 0)} · {r.metal ?? ''} {@render signed(r.metal_growth, 0)}</small>
								{:else}–<br /><small>sales {@render signed(r.sales_growth, 0)}</small>{/if}
							</td>
							<td>{@render signed(r.expected_return, 1)}</td>
						{/if}
						<td><SignalBadge signal={r.signal} label={shortAction(r.action)} /></td>
						<td><small>{whyNot(r)}</small></td>
					</tr>
				{/each}
			</tbody>
		</table>
	</div>
{/snippet}

<style>
	table {
		border-collapse: separate;
		border-spacing: 0 2px;
		width: 100%;
		font-size: 13px;
	}
	th {
		background: var(--soft);
		color: var(--ink2);
		font-size: 12px;
		text-align: left;
		padding: 7px 8px;
	}
	td {
		padding: 6px 8px;
		vertical-align: top;
	}
	tr[data-signal='green'] td {
		background: var(--tint-green);
	}
	tr[data-signal='blue'] td {
		background: var(--tint-blue);
	}
	tr[data-signal='red'] td {
		background: var(--tint-red);
	}
	.late {
		color: var(--late);
	}
</style>
