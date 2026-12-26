<!--
  One company: the verdict and key figures, the price chart, the valuation band, the model's own chart, the key
  figures and price cases, forward estimates, the sensitivity grid, how the value is calculated, profit vs price, and
  the notes and sources. Used by the site's company page and by the built company-page file (src/embed/), which
  portfolio-manager puts on its holding pages.

  The optional snippets are places another page can add its own parts: under the heading (`afterHead`), just above
  and just under the price chart (`beforeChart`, `afterChart`) and at the end (`end`). `chart` is the chart file itself, for a page with no site to
  fetch it from; without it the chart is fetched from the page's `chart` path.
-->
<script lang="ts">
	import BandChart from '#lib/components/BandChart.svelte';
	import CurveChart from '#lib/components/CurveChart.svelte';
	import EpsChart from '#lib/components/EpsChart.svelte';
	import HeatMap from '#lib/components/HeatMap.svelte';
	import KvTable from '#lib/components/KvTable.svelte';
	import PriceChart from '#lib/components/PriceChart.svelte';
	import RichText from '#lib/components/RichText.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import StatCards from '#lib/components/StatCards.svelte';
	import ForwardTable from '#lib/components/company/ForwardTable.svelte';
	import PriceCasesTable from '#lib/components/company/PriceCasesTable.svelte';
	import ProfitVsPriceBlock from '#lib/components/company/ProfitVsPriceBlock.svelte';
	import { day } from '#lib/format.ts';
	import type { CompanyPage, PriceChart as ChartFile } from '#lib/types.ts';
	import type { Snippet } from 'svelte';

	let {
		page,
		chart = null,
		afterHead,
		beforeChart,
		afterChart,
		end
	}: {
		page: CompanyPage;
		chart?: ChartFile | null;
		afterHead?: Snippet;
		beforeChart?: Snippet;
		afterChart?: Snippet;
		end?: Snippet;
	} = $props();
	const m = $derived(page.meta);

	const meta = $derived(
		[
			page.model_label,
			...(page.tier ? [`tier ${page.tier}`] : []),
			`results ${m.period} (to ${day(m.period_end)}${m.period_reported ? `, reported ${day(m.period_reported)}` : ''})`,
			`price ${m.price_date} · ${m.price_source}`
		].join(' · ')
	);

	/** A source line with its links made clickable. */
	function pieces(text: string): { text: string; href?: string }[] {
		return text.split(/(https?:\/\/[^\s,;)]+)/).map((part, i) => (i % 2 ? { text: part, href: part.replace(/\.$/, '') } : { text: part }));
	}
</script><div class="head">
	<h1>{page.display_ticker} <span>{page.name}</span></h1>
	<SignalBadge signal={page.signal} label={page.action} size="big" />
</div>
<p class="meta">
	{meta}
	{#if page.screener_url} · <a href={page.screener_url} target="_blank" rel="noopener">Screener.in page – full financials ↗</a>{/if}
	{#if page.flags.length}<span class="late">{page.flags.map((f) => `[${f}]`).join(' ')}</span>{/if}
</p>

{@render afterHead?.()}

<StatCards cards={page.cards} />
<div class="callout {page.signal}"><RichText text={page.headline} /></div>

{@render beforeChart?.()}
{#if chart}<PriceChart file={chart} />{:else if page.chart}<PriceChart src={page.chart} />{/if}
{@render afterChart?.()}
{#if page.band.length}<BandChart points={page.band} price={page.price} currency={page.price_ccy} />{/if}

<div class="grid2">
	<div>{#if page.curve}<CurveChart curve={page.curve} />{/if}</div>
	<div>
		<h3>Key figures</h3>
		<KvTable rows={page.figures} />
		{#if page.price_cases.length}<PriceCasesTable tables={page.price_cases} price={page.price} currency={page.price_ccy} />{/if}
	</div>
</div>

{#if page.forward}<ForwardTable forward={page.forward} price={page.price} currency={page.price_ccy} />{/if}

<div class="grid2">
	<div>
		{#if page.heat}<HeatMap grid={page.heat} price={page.price} />{/if}
		{#if page.eps_history}<EpsChart history={page.eps_history} currency={page.price_ccy} />{/if}
		{#if page.extra}<CurveChart curve={page.extra} />{/if}
	</div>
	<div>
		<h3>How the value is calculated</h3>
		<ol>{#each page.steps as step, i (i)}<li><RichText text={step} /></li>{/each}</ol>
		{#if page.example}<div class="callout blue"><RichText text={page.example} /></div>{/if}
		{#if page.before_buying}<p class="small"><b>Before buying</b> (200-day average, RSI, MACD): {page.before_buying}</p>{/if}
	</div>
</div>

<ProfitVsPriceBlock pvp={page.profit_vs_price} />

<div class="grid2">
	<div>
		<h3>Assumptions and data notes</h3>
		<ul class="small">
			{#each page.notes as note, i (i)}<li>{note}</li>{:else}<li>none</li>{/each}
		</ul>
	</div>
	<div>
		<h3>Sources</h3>
		<ul class="small">
			{#each page.sources as source, i (i)}
				<li>{#each pieces(source) as p, j (j)}{#if p.href}<a href={p.href} target="_blank" rel="noopener">{p.text}</a>{:else}{p.text}{/if}{/each}</li>
			{/each}
		</ul>
	</div>
</div>

{@render end?.()}

<style>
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
		margin: 4px 0 6px;
	}
	.late {
		color: var(--late);
	}
	.callout {
		border-left: 4px solid var(--blue);
		background: var(--soft);
		padding: 10px 14px;
		margin: 10px 0;
		font-size: 14px;
	}
	.callout.green {
		border-left-color: var(--green);
	}
	.callout.red {
		border-left-color: var(--red);
	}
	.callout.grey {
		border-left-color: var(--grey);
	}
	.grid2 {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
		gap: 28px;
		align-items: start;
	}
	ol {
		padding-left: 20px;
		font-size: 13.5px;
	}
	ol li {
		margin-bottom: 4px;
	}
	@media (max-width: 900px) {
		.grid2 {
			grid-template-columns: 1fr;
		}
	}
</style>
