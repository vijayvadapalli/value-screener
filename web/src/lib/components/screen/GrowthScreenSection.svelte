<!--
  The growth-at-a-value-price screen: the heading with today's count, the rules, the settings panel, how many survive
  each rule, then the shortlist, the near misses on one line and everyone else folded away. html_report.growth_screen_html.
  `after` goes at the end of the section (the answer box, on the India pages).
-->
<script lang="ts">
	import type { Snippet } from 'svelte';
	import { num, pct } from '#lib/format.ts';
	import { FUNNEL_WORDS, leftOut, ruleValues, shortOf, type Judged } from '#lib/screen.ts';
	import type { ScreenState } from '#lib/screen-state.svelte.ts';
	import type { Column } from '#lib/sort.ts';
	import { SIGNAL_ORDER } from '#lib/sort.ts';
	import { shortAction } from '#lib/words.ts';
	import Pct from '../Pct.svelte';
	import RichText from '../RichText.svelte';
	import SignalBadge from '../SignalBadge.svelte';
	import SortableTable from '../SortableTable.svelte';
	import TickerLink from '../TickerLink.svelte';
	import ScreenPanel from './ScreenPanel.svelte';
	import ScreenRules from './ScreenRules.svelte';

	let { screen, after }: { screen: ScreenState; after?: Snippet } = $props();

	const data = $derived(screen.data);
	const word = $derived(data.rules_word);
	const out = $derived(leftOut(data.rows, screen.settings));
	const others = $derived(screen.judged.filter((r) => r.tier !== 'shortlist'));
	const v = $derived(ruleValues(screen.settings));
	const cut = $derived(screen.defaults.haircut === 0.5 ? 'halved' : `× ${screen.defaults.haircut}`);

	const PILLS: Record<string, string> = { cyclical: 'var(--late)', 'state-owned': '#5a6474' };
	const pills = (r: Judged) => (r.tier ? r.flags.filter((f) => f in PILLS) : []);
	const flags = (r: Judged) => r.flags.filter((f) => !(r.tier && f in PILLS));
	const whyNot = (r: Judged) => {
		const names: Record<string, string> = { pe: 'P/E', growth: 'growth', return: '5-yr return' };
		const why = r.tier !== 'shortlist' ? r.missed.map((m) => names[m]) : [];
		return (why.length ? 'misses: ' + why.join(', ') : '') + (why.length && r.guards.length ? ' · ' : '') + r.guards.join(', ');
	};

	const columns: Column<Judged>[] = $derived([
		{ label: 'Company', sort: (r) => r.ticker },
		{ label: 'Screen', sort: (r) => ({ shortlist: 0, 'near miss': 1, '': 2 })[r.tier] },
		{ label: 'P/E', sort: (r) => r.pe },
		{ label: 'Quality' },
		{ label: 'EPS growth 5 / 3 yrs', sort: (r) => r.growth },
		{ label: 'Price needs', sort: (r) => r.growth_needed, title: 'The yearly growth the price needs' },
		{ label: `${screen.settings.years}-yr return a year`, sub: `past growth ${cut}, sold at ${v.exit}`,
			sort: (r) => r.expected_return },
		{ label: data.owners_label, sort: (r) => r.promoters },
		{ label: 'Signal', sort: (r) => SIGNAL_ORDER[r.signal] },
		{ label: 'Why not' }
	]);
</script>

{#snippet table(rows: Judged[])}
	<SortableTable {rows} {columns} rowKey={(r) => r.ticker}>
		{#snippet row(r: Judged)}
			<td class="company">
				<TickerLink ticker={r.ticker} link={r.link} /><br /><small>{r.name}</small>
				{#each pills(r) as f (f)}<br /><span class="flag-pill" style:background={PILLS[f]}>{f}</span>{/each}
				{#if flags(r).length}<br /><small class="late">{flags(r).map((f) => `[${f}]`).join(' ')}</small>{/if}
			</td>
			<td>
				{#if r.tier === 'shortlist'}<SignalBadge signal="green" label="Shortlist" />
				{:else if r.tier === 'near miss'}<SignalBadge signal="blue" label="Near miss" />{/if}
			</td>
			<td>{num(r.pe, 1)}{#if r.pe_trailing != null}<br /><small>trailing {num(r.pe_trailing, 1)}</small>{/if}</td>
			<td><RichText text={r.quality} /></td>
			<td>
				<Pct value={r.eps_cagr_5y} /> / <Pct value={r.eps_cagr_3y} />
				{#if !r.every_year_positive}<br /><small class="neg">a loss year</small>{/if}
			</td>
			<td><Pct value={r.growth_needed} digits={1} /></td>
			<td>
				<Pct value={r.expected_return} digits={1} />
				{#if r.assumed_growth != null}<br /><small>at {(r.assumed_growth * 100).toFixed(0)}%/yr growth</small>{/if}
			</td>
			<td>{pct(r.promoters, 0, false)}</td>
			<td><SignalBadge signal={r.signal} label={shortAction(r.action)} /></td>
			<td><small>{whyNot(r)}</small></td>
		{/snippet}
	</SortableTable>
{/snippet}

<section id="screen">
	<h2>
		Screen – {screen.shortlist.length} shortlisted, {screen.near.length} near miss{screen.near.length === 1 ? '' : 'es'} of
		{screen.judged.length}{#if out}&nbsp;<span>· {out} left out</span>{/if}
	</h2>
	<ScreenRules {screen} />
	{#if data.has_panel}<ScreenPanel {screen} open={!screen.same} />{/if}

	<p class="funnel">
		Of <b>{screen.funnel[0].n}</b> companies,
		{#each screen.funnel.slice(1) as step, i (step.label)}{i === 0 ? '' : i === screen.funnel.length - 2 ? ', and ' : ', '}<b
				>{step.n}</b
			>
			{i ? 'of those ' : ''}{FUNNEL_WORDS[step.label]}{/each} – the shortlist.
	</p>
	<p class="notes">
		Before the rules apply, stocks are dropped for weak cash conversion, one-off or demerger profits, or bad-loan warnings.
	</p>

	{#if screen.settings.all}
		{@render table(screen.judged)}
	{:else}
		{#if screen.shortlist.length}
			{@render table(screen.shortlist)}
		{:else}
			<p class="nopass">No company passes all {word} rules {screen.same ? 'today' : 'with these settings'}.</p>
		{/if}
		<p class="near">
			<b>Near misses:</b>
			{#each screen.near as r, i (r.ticker)}{i ? ' · ' : ''}<TickerLink ticker={r.ticker} link={r.link} />
				<small>({shortOf(r)})</small>{:else}none.{/each}
		</p>
		{#if others.length}
			<details>
				<summary>Near misses and the other {others.length - screen.near.length}, in full</summary>
				{@render table(others)}
			</details>
		{/if}
	{/if}
	{@render after?.()}
</section>

<style>
	h2 span {
		color: var(--ink2);
		font-weight: 500;
	}

	.funnel,
	.near {
		font-size: 13.5px;
		color: var(--ink2);
		margin: 10px 0;
		max-width: 1100px;
	}

	.near {
		color: var(--ink);
	}

	.nopass {
		background: #fff4df;
		border: 1px solid #f0d9a8;
		color: #6b5320;
		padding: 8px 12px;
		border-radius: 6px;
		max-width: 1100px;
	}

	@media (prefers-color-scheme: dark) {
		.nopass {
			color: #ffd58a;
			background: #3a2c10;
			border-color: #6b5320;
		}
	}

	td.company {
		min-width: 170px;
	}

	.flag-pill {
		display: inline-block;
		border-radius: 10px;
		color: #fff;
		font-weight: 600;
		font-size: 11px;
		padding: 1px 8px;
	}

	.late {
		color: var(--late);
	}

	details > summary {
		cursor: pointer;
		margin: 8px 0;
	}
</style>
