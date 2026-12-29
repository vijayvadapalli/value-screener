<!--
  A list report: the buy zone, the screen, every company in one table, the backtest, profit vs price, the growth
  companies, markets, ETF look-throughs and the scenario heatmaps. Each company has a page of its own. The Indian
  lists open on their screen, with the value table and the growth table on tabs of their own.
  The Python version is html_report.build.
-->
<script lang="ts">
	import { page as here } from '$app/state';
	import RichText from '#lib/components/RichText.svelte';
	import TickerList from '#lib/components/TickerList.svelte';
	import BuyZoneSection from '#lib/components/list/BuyZoneSection.svelte';
	import EtfLookthroughs from '#lib/components/list/EtfLookthroughs.svelte';
	import GrowthTable from '#lib/components/list/GrowthTable.svelte';
	import MarketsSection from '#lib/components/list/MarketsSection.svelte';
	import ResourceScreenSection from '#lib/components/list/ResourceScreenSection.svelte';
	import PeersSection from '#lib/components/list/PeersSection.svelte';
	import ScenarioGrids from '#lib/components/list/ScenarioGrids.svelte';
	import SummaryTable from '#lib/components/list/SummaryTable.svelte';
	import BacktestSection from '#lib/components/screen/BacktestSection.svelte';
	import GrowthScreenSection from '#lib/components/screen/GrowthScreenSection.svelte';
	import ScreenAddress from '#lib/components/screen/ScreenAddress.svelte';
	import ScreenAnswer from '#lib/components/screen/ScreenAnswer.svelte';
	import { day, money, num } from '#lib/format.ts';
	import { ScreenState } from '#lib/screen-state.svelte.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const page = $derived(data.page);
	const rows = $derived(page.companies);

	// svelte-ignore state_referenced_locally
	const screen = page.screen ? new ScreenState(page.screen, page.backtest) : null;

	const growthRows = $derived(rows.filter((r) => r.model === 'growth'));
	const grades = $derived(Object.entries(page.grades).filter(([, n]) => n));
	const spot = $derived(
		page.spot
			? `spot gold ${money(page.spot.gold, 'USD', 0)}, silver ${money(page.spot.silver)}, copper ${money(page.spot.copper)}, uranium ${money(page.spot.uranium)}`
			: ''
	);

	// the buy zone's one line at the top
	const buyNow = $derived(page.buy_zone?.rows.filter((r) => r.met === 3) ?? []);
	const toReview = $derived(page.buy_zone?.rows.filter((r) => r.met === 2) ?? []);

	// profit vs price at a glance
	const cheap = $derived(rows.filter((r) => ['A', 'B'].includes(r.grade) && r.signal === 'green').map((r) => r.ticker));
	const dear = $derived(rows.filter((r) => r.grade === 'D' && r.signal === 'red').map((r) => r.ticker));
	const hasProfit = $derived(rows.some((r) => r.grade !== 'n/m' || r.profit_growth != null));

	const sections = $derived(
		[
			['buyzone', 'Buy zone', !!page.buy_zone],
			['screen', 'Screen', !!(page.screen || page.resource_screen)],
			['peers', 'Peers', !!page.peers],
			['backtest', 'Backtest', !!page.backtest],
			['markets', 'Markets', page.markets.length > 0],
			['heatmaps', 'Heatmaps', page.scenario_grids.length > 0]
		].filter(([, , on]) => on) as [string, string, boolean][]
	);

	// the Indian lists' tabs, kept in the address (#values, #growth)
	type Tab = 'picks' | 'values' | 'growth';
	let tab = $state<Tab>('picks');
	$effect(() => {
		const hash = here.url.hash.slice(1);
		if (hash === 'values' || hash === 'growth' || hash === 'picks') tab = hash;
	});
	const shortlisted = $derived(screen ? screen.shortlist.length : 0);
</script>

<svelte:head>
	<title>{page.title} – {page.tabbed ? 'value screen' : 'value vs price'}</title>
</svelte:head>

{#if screen}<ScreenAddress {screen} />{/if}

{#if page.tabbed && screen}
	<h1 id="summary">{page.title}</h1>
	<p class="sub">{rows.length} companies · run {day(page.as_of)}{spot ? ` · ${spot}` : ''}</p>
	<nav class="tabs">
		<a href="#picks" class={{ on: tab === 'picks' }} onclick={() => (tab = 'picks')}>{screen.data.title ?? "Dr. Gupta's screen"} · {shortlisted}</a>
		<a href="#values" class={{ on: tab === 'values' }} onclick={() => (tab = 'values')}>Value vs price</a>
		{#if growthRows.length}<a href="#growth" class={{ on: tab === 'growth' }} onclick={() => (tab = 'growth')}>Growth priced in</a>{/if}
	</nav>
	<div id="picks" hidden={tab !== 'picks'}>
		{#if page.buy_zone}<BuyZoneSection zone={page.buy_zone} list={page.list} />{/if}
		<GrowthScreenSection {screen}>
			{#snippet after()}<ScreenAnswer {screen} below />{/snippet}
		</GrowthScreenSection>
		{#if page.backtest}<BacktestSection {screen} backtest={page.backtest} />{/if}
	</div>
	<div id="values" hidden={tab !== 'values'}>
		<p class="sub">{@render counts()}</p>
		{@render method()}
		<SummaryTable {rows} list={page.list} />
		<p class="notes"><RichText text={page.rules_note} /></p>
		{@render profit()}
	</div>
	{#if growthRows.length}
		<div id="growth" hidden={tab !== 'growth'}>
			<p class="sub">
				<b>How much growth today's price already assumes</b> (a reverse DCF): the value with no growth and at 10% and 20% a
				year, and the yearly growth the price needs – the lower it is, the less has to go right.
			</p>
			<GrowthTable rows={growthRows} list={page.list} note={page.growth_note} />
		</div>
	{/if}
{:else}
	<h1 id="summary">{page.title} – value vs price</h1>
	<p class="sub">{rows.length} companies · run {day(page.as_of)}{spot ? ` · ${spot}` : ''} · {@render counts()}</p>
	{#if page.buy_zone}
		<div class="answer">
			<p>
				{#if buyNow.length}<b>Buy zone today:</b> {@render names(buyNow.map((r) => r.ticker))}.{:else}<b>Nothing is in the buy zone today.</b>{/if}
				{#if toReview.length}To review (two of three): {@render names(toReview.map((r) => r.ticker))}.{/if}
				<a href="#buyzone">The lists and the decision log</a>.
			</p>
		</div>
	{/if}
	{#if screen}<ScreenAnswer {screen} />{/if}
	{@render method()}

	{#if page.buy_zone}<BuyZoneSection zone={page.buy_zone} list={page.list} />{/if}
	{#if screen}<GrowthScreenSection {screen} />{/if}
	{#if page.resource_screen}<ResourceScreenSection screen={page.resource_screen} list={page.list} />{/if}
	{#if page.peers}<PeersSection peers={page.peers} list={page.list} />{/if}

	{#if sections.length}
		<nav class="toc">{#each sections as [id, label], i (id)}{i ? ' · ' : ''}<a href="#{id}">{label}</a>{/each}</nav>
	{/if}
	<SummaryTable {rows} list={page.list} />
	<p class="notes"><RichText text={page.rules_note} /></p>

	{#if screen && page.backtest}<BacktestSection {screen} backtest={page.backtest} />{/if}
	{@render profit()}
	{#if growthRows.length}<GrowthTable rows={growthRows} list={page.list} note={page.growth_note} />{/if}
{/if}

{#if page.markets.length}<MarketsSection rows={page.markets} />{/if}
{#if page.etf_lookthroughs.length}<EtfLookthroughs items={page.etf_lookthroughs} />{/if}
{#if page.scenario_grids.length}<ScenarioGrids grids={page.scenario_grids} list={page.list} />{/if}

<section>
	<h2>Run log</h2>
	<ul class="small">{#each page.log as line, i (i)}<li>{line}</li>{:else}<li>stored prices</li>{/each}</ul>
</section>
<p class="small">
	{#if page.previous_run}Previous run's figures ({day(page.previous_run)}) in (brackets).{/if} Prices in each exchange's
	currency; sales and profits as the company reports them.
</p>

{#snippet names(tickers: string[])}<TickerList items={tickers.map((t) => ({ ticker: t, link: `${page.list}/${t}` }))} />{/snippet}

{#snippet counts()}
	<span class="pos">{page.counts.green} green</span>, {page.counts.blue} blue, <span class="neg">{page.counts.red} red</span>
	· grades {grades.map(([g, n]) => `${g} ${num(n, 0)}`).join(' · ')}
{/snippet}

{#snippet method()}
	<details class="method">
		<summary>How the values are worked out</summary>
		<p>
			<b>Value vs price.</b> Value comes from the latest reported numbers only (no targets, no forecasts) and is compared
			with today's price: owner earnings at today's metal prices × 12 / 15 / 25 + net cash for producers and royalties,
			NAV for developers and physical holders, and for growth companies the yearly growth the price needs (5 years, 15x
			exit, 10% US / 12% India). <b>Profit vs price.</b> Growth in profit and in the share price over about three years;
			the grade says whether the P/E fell (A ≤ −25%, B ≤ 0) or rose (C ≤ +33%, D above). Click a ticker for the full
			working; click a column to sort.
		</p>
	</details>
{/snippet}

{#snippet profit()}
	{#if hasProfit}
		<h3 id="pvp">Profit growth vs price growth</h3>
		<p class="notes">
			<b>At a glance:</b> {grades.map(([g, n]) => `${g} ${n}`).join(' · ')}{#if cheap.length}. <b>Profits outran the price and cheap on value (A/B + green):</b> {cheap.join(', ')}{/if}{#if dear.length}. <b>Price outran profits and expensive (D + red):</b> {dear.join(', ')}{/if}.
		</p>
		<p class="notes">
			<b>How to read it.</b> Growth is a yearly rate over about three years: for Indian companies Screener.in's compounded
			figures (net profit, latest three financial years; share price over three years); for the rest, Yahoo Finance
			statements from the financial year about three years back to the latest twelve months (diluted EPS, so buybacks
			and new shares count). P/E change = ((1 + price growth) ÷ (1 + profit growth)) ^ years − 1: negative means the
			share is cheaper relative to profits than at the start. <b>Grade:</b> A = P/E fell 25% or more · B = fell up to
			25% · C = rose up to a third · D = rose more than a third · n/m = not comparable. Prices are in the exchange's
			currency; sales and profits as reported (m = millions, cr = crore). Profits include one-offs – check large jumps
			in the filing. A rising metal price lifts miners' profits faster than their prices (most gold miners grade A now);
			if the metal falls, profits fall faster too.
		</p>
	{/if}
{/snippet}

<style>
	.answer {
		background: var(--soft);
		border-left: 3px solid var(--blue);
		padding: 8px 13px;
		margin: 10px 0;
		font-size: 14px;
	}
	.answer p {
		margin: 0;
	}
	.toc {
		font-size: 13px;
		margin: 14px 0 4px;
	}
	.tabs {
		display: flex;
		gap: 4px;
		border-bottom: 1px solid var(--line);
		margin: 12px 0 14px;
	}
	.tabs a {
		padding: 7px 14px;
		border: 1px solid transparent;
		border-bottom: 0;
		border-radius: 6px 6px 0 0;
		color: var(--ink2);
		text-decoration: none;
		font-weight: 600;
		font-size: 14px;
	}
	.tabs a.on {
		border-color: var(--line);
		background: var(--bg);
		color: var(--ink);
		margin-bottom: -1px;
	}
</style>
