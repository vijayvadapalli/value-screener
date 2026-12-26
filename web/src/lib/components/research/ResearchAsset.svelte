<!--
  One asset in the private research report: their view and levels, the rules and notes, our own valuation beside them,
  what changed since the last capture, the chart with both sets of levels, and the asset's history across captures.
  <ResearchAsset asset={page.assets[0]} />
-->
<script lang="ts">
	import PriceChart from '#lib/components/PriceChart.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import RuleStatus from '#lib/components/research/RuleStatus.svelte';
	import { day } from '#lib/format.ts';
	import { level, levels, trigger } from '#lib/research.ts';
	import type { ResearchAsset } from '#lib/types.ts';

	let { asset }: { asset: ResearchAsset } = $props();
</script>

<section id="a-{asset.key}">
	<nav class="crumbs"><a href="#top">↑ This week</a></nav>
	<div class="head">
		<h2>{asset.key} <span>{asset.name}</span></h2>
		{#if asset.ours}<SignalBadge signal={asset.ours.signal} label={asset.ours.action} size="big" />{/if}
	</div>
	<p class="meta">
		{asset.kind}{#if asset.symbol} · {asset.symbol}{/if} · price {asset.price == null ? '–' : level(asset.price)}
	</p>
	<div class="callout"><b>Their view:</b> {asset.stance || '–'}</div>

	<div class="grid">
		<div>
			<table class="kv">
				<tbody>
					<tr><td>Support</td><td>{levels(asset.support)}</td></tr>
					<tr><td>Resistance</td><td>{levels(asset.resistance)}</td></tr>
					<tr><td>Targets</td><td>{asset.targets.map((t) => level(t.lo, t.hi)).join(', ') || '–'}</td></tr>
				</tbody>
			</table>
			{#if asset.rules.length}
				<h4>Rules</h4>
				<ul>
					{#each asset.rules as rule, i (i)}
						<li>{trigger(rule)} → {rule.then} <RuleStatus {rule} withGap /></li>
					{/each}
				</ul>
			{/if}
			{#if asset.notes.length}
				<h4>Notes</h4>
				<ul class="small">{#each asset.notes as note, i (i)}<li>{note}</li>{/each}</ul>
			{/if}
		</div>
		<div>
			{#if asset.ours}
				<p>
					<b>Our valuation:</b> {[asset.ours.action, asset.ours.summary].filter(Boolean).join(' · ')}
					{#if asset.ours.link} · <a href={asset.ours.link}>full working</a>{/if}
				</p>
			{/if}
			{#if asset.compare.length}<p><b>Comparison:</b> {asset.compare.join('; ')}</p>{/if}
			{#if asset.changes.length}
				<h4>Changed since last week</h4>
				<ul class="small">{#each asset.changes as change, i (i)}<li>{change}</li>{/each}</ul>
			{/if}
		</div>
	</div>

	{#if asset.chart}
		<PriceChart src="/private/charts/{asset.chart}" />
	{:else}
		<p class="small">No price history for a chart.</p>
	{/if}

	{#if asset.history.length}
		<h4>History</h4>
		<table class="kv history">
			<thead><tr><th>Week</th><th>Support</th><th>Resistance</th><th>Stance</th></tr></thead>
			<tbody>
				{#each asset.history as week (week.date)}
					<tr><td>{day(week.date)}</td><td>{levels(week.support)}</td><td>{levels(week.resistance)}</td><td>{week.stance}</td></tr>
				{/each}
			</tbody>
		</table>
	{/if}
</section>

<style>
	section {
		border-top: 1px solid var(--line);
		margin-top: 28px;
		padding-top: 6px;
		scroll-margin-top: 12px;
	}
	.crumbs {
		font-size: 12px;
	}
	.head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
	}
	h2 {
		margin: 6px 0 2px;
	}
	h2 span {
		color: var(--ink2);
		font-weight: 400;
		font-size: 15px;
	}
	h4 {
		margin: 14px 0 4px;
		font-size: 13px;
	}
	.meta {
		color: var(--muted);
		font-size: 12.5px;
		margin: 0 0 8px;
	}
	.callout {
		border-left: 3px solid var(--blue);
		background: var(--soft);
		padding: 8px 12px;
		margin: 8px 0 12px;
		font-size: 13.5px;
	}
	.grid {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
		gap: 24px;
		align-items: start;
		margin-bottom: 12px;
	}
	@media (max-width: 900px) {
		.grid {
			grid-template-columns: 1fr;
		}
	}
	ul {
		margin: 4px 0;
		padding-left: 18px;
		font-size: 13px;
	}
	.kv {
		border-collapse: collapse;
		font-size: 13px;
		width: 100%;
	}
	.kv td,
	.kv th {
		padding: 4px 8px;
		border-bottom: 1px solid var(--line);
		text-align: left;
		vertical-align: top;
	}
	.kv td:first-child {
		color: var(--ink2);
		white-space: nowrap;
	}
	.kv th {
		background: var(--soft);
		color: var(--ink2);
		font-size: 12px;
	}
	.history {
		margin-top: 4px;
	}
</style>
