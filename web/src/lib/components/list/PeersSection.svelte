<!--
  Miners against their peers (valuescreen/peers.py): EV per unit of output and of reserves, price ÷ value, margin over
  AISC, net debt and reserve life, each group with its median. Informs only – no signal changes with it.
-->
<script lang="ts">
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import { billions, money, num, pct } from '#lib/format.ts';
	import type { PeerGroup, PeerMedians, PeerRow, Peers } from '#lib/types.ts';
	import { shortAction } from '#lib/words.ts';

	let { peers, list }: { peers: Peers; list: string } = $props();

	type Measure = keyof PeerMedians;
	const LOWER_IS_BETTER: Record<Measure, boolean> = {
		ev_per_production: true, ev_per_reserve: true, price_to_value: true, net_debt_years: true,
		aisc_margin: false, reserve_life: false
	};
	const NEAR = 0.1; // within 10% of the median counts as in line

	/** better | worse | '' against the group's median. */
	function against(g: PeerGroup, r: PeerRow, k: Measure): string {
		const x = r[k], m = g.medians[k];
		if (x == null || m == null || m === 0) return '';
		const gap = (x - m) / Math.abs(m);
		if (Math.abs(gap) < NEAR) return '';
		return gap < 0 === LOWER_IS_BETTER[k] ? 'better' : 'worse';
	}

	const spot = $derived(
		Object.entries(peers.spot)
			.map(([m, p]) => `${m} ${money(p, 'USD', p < 100 ? 2 : 0)}`)
			.join(' · ')
	);
	const amountOf = (x: number | null, unit: string) =>
		x == null ? '–' : unit === 'oz' ? `${num(x, x < 10 ? 2 : 1)} Moz` : `${num(x, x < 100 ? 1 : 0)} Mlb`;
	const perUnit = (x: number | null, unit: string) => (x == null ? '–' : `${money(x, 'USD', x < 100 ? 2 : 0)}/${unit}`);
	const ev = (x: number | null) => (x == null ? '–' : billions(x / 1000));
	const debt = (x: number | null) => (x == null ? '–' : x <= 0 ? 'net cash' : `${num(x, 1)} yrs`);
	const ratio = (x: number | null) => (x == null ? '–' : `${num(x, 2)}×`);
	const years = (x: number | null) => (x == null ? '–' : `${num(x, 0)} yrs`);
</script>

<section id="peers">
	<h2>Peers</h2>
	<p class="notes">
		<b>Each miner against its own kind</b> – producers by metal, royalty companies, developers and physical holders. <b>EV</b>
		is market value less net cash. Output and reserves are <b>metal-equivalent at today's spot</b> ({spot}): a gold
		producer's silver and copper count as gold ounces at their value. <b>Price ÷ value</b> is against the 12x value
		(producers) or NAV (developers, physical holders). Shading is against the group's median (shown with three companies
		or more): <span class="better">cheaper or stronger</span>, <span class="worse">dearer or weaker</span>, by more than
		10%. Reserves are proven + probable from each company's reserve statement; blank where none is on file yet. The table
		informs only – the signals come from the valuation.
	</p>
	{#each peers.groups as g (g.key)}
		<h3>{g.title} <small>· {g.rows.length}</small></h3>
		<div class="wrap">
			{#if g.kind === 'producer'}{@render producers(g)}{:else}{@render navs(g)}{/if}
		</div>
	{/each}
</section>

{#snippet company(r: PeerRow)}
	<td><a href="/{list}/{r.ticker}"><b>{r.ticker}</b></a><br /><small>{r.name}</small></td>
{/snippet}

{#snippet cell(g: PeerGroup, r: PeerRow, k: Measure, text: string)}
	<td class={against(g, r, k)}>{text}</td>
{/snippet}

{#snippet producers(g: PeerGroup)}
	<table>
		<thead>
			<tr>
				<th>Company</th><th>EV</th><th>Output a year<br /><small>{g.equivalent}</small></th><th>EV per {g.unit} of output</th>
				<th>Reserves</th><th>EV per {g.unit} of reserves</th><th>Reserve life</th><th>Price ÷ value at 12x</th>
				<th>Margin over AISC</th><th>Net debt ÷ earnings</th><th>Signal</th>
			</tr>
		</thead>
		<tbody>
			{#each g.rows as r (r.ticker)}
				<tr>
					{@render company(r)}
					<td>{ev(r.ev_usd_m)}</td>
					<td>{amountOf(r.production, g.unit)}</td>
					{@render cell(g, r, 'ev_per_production', perUnit(r.ev_per_production, g.unit))}
					<td>{amountOf(r.reserves, g.unit)}{#if r.reserves_note}<br /><small>{r.reserves_note}</small>{/if}</td>
					{@render cell(g, r, 'ev_per_reserve', perUnit(r.ev_per_reserve, g.unit))}
					{@render cell(g, r, 'reserve_life', years(r.reserve_life))}
					{@render cell(g, r, 'price_to_value', ratio(r.price_to_value))}
					{@render cell(g, r, 'aisc_margin', r.aisc_margin == null ? '–' : pct(r.aisc_margin, 0, false))}
					{@render cell(g, r, 'net_debt_years', debt(r.net_debt_years))}
					<td><SignalBadge signal={r.signal} label={shortAction(r.action)} /></td>
				</tr>
			{/each}
		</tbody>
		{#if Object.values(g.medians).some((m) => m != null)}
			<tfoot>
				<tr>
					<td>Median</td><td></td><td></td>
					<td>{perUnit(g.medians.ev_per_production, g.unit)}</td><td></td>
					<td>{perUnit(g.medians.ev_per_reserve, g.unit)}</td>
					<td>{years(g.medians.reserve_life)}</td>
					<td>{ratio(g.medians.price_to_value)}</td>
					<td>{g.medians.aisc_margin == null ? '–' : pct(g.medians.aisc_margin, 0, false)}</td>
					<td>{debt(g.medians.net_debt_years)}</td><td></td>
				</tr>
			</tfoot>
		{/if}
	</table>
{/snippet}

{#snippet navs(g: PeerGroup)}
	<table>
		<thead>
			<tr>
				<th>Company</th><th>Market value</th><th>Price ÷ NAV</th>
				<th>{g.key === 'physical' ? 'Metal price the share price implies' : 'Cash runway'}</th><th>Signal</th>
			</tr>
		</thead>
		<tbody>
			{#each g.rows as r (r.ticker)}
				<tr>
					{@render company(r)}
					<td>{ev(r.market_cap_usd_m)}</td>
					{@render cell(g, r, 'price_to_value', ratio(r.price_to_value))}
					<td>
						{#if g.key === 'physical'}{r.implied_metal == null ? '–' : money(r.implied_metal, 'USD', 2)}
						{:else}{r.runway_quarters == null ? '–' : `${num(r.runway_quarters, 0)} quarters`}{/if}
					</td>
					<td><SignalBadge signal={r.signal} label={shortAction(r.action)} /></td>
				</tr>
			{/each}
		</tbody>
		{#if g.medians.price_to_value != null}
			<tfoot><tr><td>Median</td><td></td><td>{ratio(g.medians.price_to_value)}</td><td></td><td></td></tr></tfoot>
		{/if}
	</table>
{/snippet}

<style>
	h3 {
		margin: 18px 0 6px;
		font-size: 15px;
	}
	h3 small {
		color: var(--ink2);
		font-weight: normal;
	}
	.wrap {
		overflow-x: auto;
	}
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
		vertical-align: bottom;
	}
	td {
		padding: 6px 8px;
		vertical-align: top;
		white-space: nowrap;
	}
	td:first-child {
		white-space: normal;
	}
	tfoot td {
		border-top: 1px solid var(--line);
		color: var(--ink2);
		font-weight: 600;
	}
	.better {
		background: var(--tint-green);
	}
	.worse {
		background: var(--tint-red);
	}
	small {
		color: var(--ink2);
	}
</style>
