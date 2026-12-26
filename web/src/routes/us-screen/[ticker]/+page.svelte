<!--
  One US company: its verdict on the growth screen, the screen's figures, the price chart, EPS by year and key
  figures. The Python version is valuescreen/us_pages.py (company_page).
-->
<script lang="ts">
	import EpsChart from '#lib/components/EpsChart.svelte';
	import PriceChart from '#lib/components/PriceChart.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import { billions, day, money, num, pct } from '#lib/format.ts';
	import type { Tier } from '#lib/types.ts';
	import { shortAction } from '#lib/words.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const page = $derived(data.page);
	const r = $derived(page.row);
	const s = $derived(page.screen);
	const rules = $derived(page.screen_rules as { min_eps_cagr: number; min_return: number; years: number });

	const TIER: Partial<Record<Tier, { label: string; signal: 'green' | 'blue' }>> = {
		shortlist: { label: 'Shortlist', signal: 'green' },
		'near miss': { label: 'Near miss', signal: 'blue' }
	};
	const MISSED: Record<string, string> = { pe: 'P/E', growth: 'growth', return: '5-yr return' };
	const tier = $derived(TIER[s.tier]);
	const missed = $derived(s.tier === 'shortlist' ? [] : s.missed.map((m) => MISSED[m] ?? m));

	const unsigned = (x: number | null, digits = 0) => pct(x, digits, false);
	const usd = (x: number | null) => money(x, 'USD');

	const screenRows = $derived<[string, string][]>([
		['P/E (price minus net cash ÷ EPS used) · trailing', `${num(s.pe)} · ${num(s.pe_trailing)}`],
		[
			`EPS growth a year, 5 / 3 years (rule ≥ ${unsigned(rules.min_eps_cagr)})`,
			`${pct(s.eps_cagr_5y)} / ${pct(s.eps_cagr_3y)}${s.every_year_positive ? '' : ' · a loss year'}`
		],
		['Growth the price needs (5 years, 15x exit, 10%)', pct(s.growth_needed, 1)],
		[
			`Expected return a year over ${rules.years} years (rule ≥ ${unsigned(rules.min_return)})`,
			pct(s.expected_return, 1) + (s.assumed_growth == null ? '' : ` at ${unsigned(s.assumed_growth)}/yr growth`)
		],
		['Insider ownership', unsigned(s.promoters, 1)],
		['Misses', missed.join(', ') || '–'],
		['Guards', s.guards.join(', ') || 'all pass'],
		['Flags', s.flags.join(', ') || '–']
	]);

	const figures = $derived<[string, string][]>([
		['Price', `${usd(r.price)} (${r.price_date})`],
		['EPS used', r.eps == null ? '–' : `${usd(r.eps)} – ${r.basis}`],
		['Net cash per share', usd(r.nc)],
		['Value with no growth', usd(r.v0)],
		['Return on equity · cash conversion (5 yrs)', `${pct(r.roe)} · ${pct(r.cash_conversion)}`],
		['Free-cash-flow yield · debt ÷ EBITDA', `${pct(r.fcf_yield, 1)} · ${r.debt_ebitda == null ? '–' : `${num(r.debt_ebitda)}×`}`],
		['Shares over 3 years · profit-vs-price grade', `${pct(r.share_change_3y)} · ${r.grade || 'n/m'}`],
		['Market value', billions(r.market_value_bn, 1)]
	]);
</script>

<svelte:head>
	<title>{r.ticker} – {r.name} · US screen</title>
</svelte:head>

<nav class="crumbs"><a href="/us-screen#screen">↑ Screen</a></nav>

<div class="head">
	<h1>{r.ticker} <span>{r.name}</span></h1>
	<SignalBadge signal={r.signal} label={shortAction(r.action)} size="big" />
</div>
<p class="meta">
	{r.sector} · {r.industry} · {r.indexes.join(', ')} · figures from {r.source || 'SEC'} filings
	{#if r.flags.length}<span class="late">{r.flags.map((f) => `[${f}]`).join(' ')}</span>{/if}
</p>

<h2>
	Growth at a value price –
	{#if tier}<SignalBadge signal={tier.signal} label={tier.label} />{:else}<SignalBadge signal="grey" label="Not in the screen" />{/if}
</h2>
{@render table(screenRows)}

{#if page.chart}<PriceChart src={page.chart} />{/if}

<div class="grid2">
	<div>
		{#if page.eps_history}<EpsChart history={page.eps_history} currency="USD" />{/if}
	</div>
	<div>
		<h3>Key figures</h3>
		{@render table(figures)}
	</div>
</div>

<p class="small">
	EPS by year: diluted, from the SEC filings, each year put on today's share basis (splits). The price chart shows our
	value lines: the value with no growth, the buy level (the price at {unsigned(page.green_growth)} growth a year) and the
	sell zone (25%). Sources:
	{#if page.sec_url}<a href={page.sec_url} target="_blank" rel="noopener">SEC filings</a> ·{/if}
	<a href={page.yahoo_url} target="_blank" rel="noopener">Yahoo</a>.
</p>

<p class="small">Prices in US dollars, as of {day(page.as_of)}.</p>

{#snippet table(rows: [string, string][])}
	<table class="kv">
		<tbody>
			{#each rows as [label, value] (label)}
				<tr><td>{label}</td><td>{value}</td></tr>
			{/each}
		</tbody>
	</table>
{/snippet}

<style>
	.crumbs {
		font-size: 13px;
		margin-bottom: 6px;
	}
	.head {
		display: flex;
		align-items: center;
		gap: 14px;
		flex-wrap: wrap;
	}
	.head h1 span {
		font-weight: 400;
		color: var(--ink2);
		font-size: 20px;
	}
	.meta {
		color: var(--ink2);
		font-size: 13px;
		margin: 4px 0 14px;
	}
	.late {
		color: var(--late);
	}
	h2 {
		font-size: 18px;
		display: flex;
		align-items: center;
		gap: 8px;
	}
	.kv {
		border-collapse: collapse;
		width: 100%;
		max-width: 760px;
		font-size: 13.5px;
	}
	.kv td {
		padding: 5px 8px;
		border-bottom: 1px solid var(--line);
		vertical-align: top;
	}
	.kv td:first-child {
		color: var(--ink2);
		width: 55%;
	}
	.grid2 {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 24px;
		align-items: start;
	}
	@media (max-width: 900px) {
		.grid2 {
			grid-template-columns: 1fr;
		}
	}
</style>
