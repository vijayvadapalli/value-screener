<!-- The home page: what the site is, what changed lately, then every report as a card with its last run and signal
  split (and, in the private build, the private pages). -->
<script lang="ts">
	import { SECTIONS } from '#lib/reports.ts';
	import { day } from '#lib/format.ts';
	import WhatChanged from '#lib/components/WhatChanged.svelte';
	import type { PageProps } from './$types';
	import type { ReportSummary } from './+page.server.ts';

	let { data }: PageProps = $props();
</script>

<svelte:head>
	<title>Value Screener – reports</title>
	<meta
		name="description"
		content="Value vs price for miners, oil and gas, tech, US large caps and Indian companies – from each company's latest results, no forecasts."
	/>
</svelte:head>

<h1>Value Screener</h1>
<p class="lede">
	Is a share cheap or expensive right now? Each company is valued only from its latest results – no forecasts, no
	analyst targets – and that value is compared with today's share price. Miners are also re-priced to today's metal
	prices.
</p>

{#if data.changes}
	<WhatChanged page={data.changes} />
{/if}

{#each SECTIONS as section (section.title)}
	<h2>{section.title}</h2>
	<div class="grid">
		{#each section.reports as report (report.href)}
			<a class="card" href={report.href}>
				<strong>{report.title}</strong>
				<span class="about">{report.about}</span>
				{#if data.summaries[report.href]}
					{@render facts(data.summaries[report.href])}
				{:else}
					<span class="facts">Not run yet</span>
				{/if}
			</a>
		{/each}
	</div>
{/each}

{#snippet facts(summary: ReportSummary)}
	<span class="facts">
		{summary.size}
		{summary.unit} · {day(summary.asOf)}
		{#if summary.counts}
			<span class="split" aria-label="signals">
				<span class="dot green"></span>{summary.counts.green}
				<span class="dot blue"></span>{summary.counts.blue}
				<span class="dot red"></span>{summary.counts.red}
			</span>
		{/if}
	</span>
{/snippet}

{#if data.privatePages}
	<h2>Private – this Mac only</h2>
	<p class="private">Built from web/data-private/ by tools/private_site.sh. Never committed, never published.</p>
	<div class="grid">
		{#each data.privatePages.research.slice(0, 1) as week (week)}
			<a class="card" href="/private/research/{week}">
				<strong>Research</strong>
				<span class="about">Your weekly capture next to our valuation: rules near or triggered, their levels on the charts.</span>
				<span class="facts">week of {day(week)}{#if data.privatePages.research.length > 1} · {data.privatePages.research.length} weeks{/if}</span>
			</a>
		{/each}
		{#each data.privatePages.decisions as list (list)}
			<a class="card" href="/private/decisions/{list}">
				<strong>Decisions – {list}</strong>
				<span class="about">Every decision you recorded, each against today's price, value and signal.</span>
			</a>
		{/each}
	</div>
{/if}

<p class="how">
	<strong>Reading a report:</strong> green means the price is below our buy level, blue is watch / hold, red is expensive
	or has no valid value. Figures from the previous run are shown in (brackets), and a flag marks any company whose data
	is out of date. Prices update after each market closes.
	<a href="/readme#how-to-read-a-report">How to read a report</a> ·
	<a href="/readme">README</a> ·
	<a href="/architecture">How it is built</a>
</p>

<style>
	.lede {
		color: var(--ink2);
		max-width: 720px;
		margin: 6px 0 8px;
		font-size: 15px;
	}

	h2 {
		font-size: 13px;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		color: var(--muted);
		margin: 30px 0 10px;
	}

	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
		gap: 12px;
	}

	.card {
		display: flex;
		flex-direction: column;
		gap: 4px;
		background: var(--card);
		border: 1px solid var(--line);
		border-radius: var(--radius);
		padding: 14px 16px;
		color: var(--ink);
		transition:
			border-color 0.15s,
			background 0.15s;
	}

	.card:hover,
	.card:focus-visible {
		border-color: var(--blue);
		background: var(--soft);
		text-decoration: none;
		outline: none;
	}

	.card strong {
		font-size: 16px;
	}

	.about {
		color: var(--ink2);
		font-size: 13.5px;
		flex: 1;
	}

	.facts {
		color: var(--muted);
		font-size: 12.5px;
		display: flex;
		flex-wrap: wrap;
		gap: 4px 12px;
		margin-top: 6px;
	}

	.split {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		color: var(--ink2);
	}

	.dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		display: inline-block;
		margin-left: 6px;
	}

	.dot.green {
		background: var(--green);
	}

	.dot.blue {
		background: var(--blue);
	}

	.dot.red {
		background: var(--red);
	}

	.how {
		margin-top: 34px;
		padding: 16px 18px;
		background: var(--soft);
		border-radius: var(--radius);
		color: var(--ink2);
		max-width: 900px;
	}

	.how strong {
		color: var(--ink);
	}
</style>
