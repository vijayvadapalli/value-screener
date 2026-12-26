<!--
  The private research report: one week's capture next to our own valuation – how close each rule is to triggering,
  every asset's levels against our signal, the themes and macro notes, then a section per asset with its chart.
-->
<script lang="ts">
	import ResearchAsset from '#lib/components/research/ResearchAsset.svelte';
	import RuleStatus from '#lib/components/research/RuleStatus.svelte';
	import SignalBadge from '#lib/components/SignalBadge.svelte';
	import StatCards from '#lib/components/StatCards.svelte';
	import { day } from '#lib/format.ts';
	import { gap, level, trigger } from '#lib/research.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const page = $derived(data.page);
	const nearPct = $derived(Math.round(page.near * 100));
	const others = $derived(data.run.filter((w) => w !== page.date));
	const about = $derived(
		[page.title, `${page.assets.length} assets`, 'prices as of the latest close'].filter(Boolean).join(' · ')
	);
</script>

<svelte:head>
	<title>Research – {day(page.date)} (private)</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<div id="top"></div>
<p class="private">PRIVATE – your own research notes. Not committed, not published.</p>
<h1>Research – week of {day(page.date)}</h1>
<p class="sub">
	{about}
	{#if others.length}
		· other weeks: {#each others as week, i (week)}{#if i}, {/if}<a href="/private/research/{week}">{day(week)}</a>{/each}
	{/if}
</p>

<StatCards
	cards={[
		{ label: 'Rules triggered', value: String(page.counts.triggered), caption: 'price already through the level', tone: 'red' },
		{ label: 'Rules near', value: String(page.counts.near), caption: `within ${nearPct}% of triggering`, tone: 'price' },
		{ label: 'Agree with our valuation', value: String(page.counts.agree), caption: 'their support ≈ our buy level / value', tone: 'green' },
		{ label: 'Conflict', value: String(page.counts.conflict), caption: 'they are keen, we say expensive (or the reverse)', tone: 'red' }
	]}
/>

<h3>Rules – how close each one is to triggering</h3>
<div class="wrap">
	<table>
		<thead><tr><th>Asset</th><th>If price is</th><th>Then</th><th>Price</th><th>Gap</th><th>Status</th></tr></thead>
		<tbody>
			{#each page.rules as rule, i (i)}
				<tr>
					<td><a href="#a-{rule.asset}"><b>{rule.asset}</b></a></td>
					<td>{trigger(rule)}</td>
					<td>{rule.then}</td>
					<td class="nw">{rule.price == null ? '–' : level(rule.price)}</td>
					<td class="nw">{gap(rule.gap)}</td>
					<td><RuleStatus {rule} /></td>
				</tr>
			{/each}
		</tbody>
	</table>
</div>

<h3>Every asset – their levels next to our valuation</h3>
<div class="wrap">
	<table>
		<thead>
			<tr><th>Asset</th><th>Price</th><th>Their stance</th><th>Nearest support</th><th>Nearest resistance</th><th>Our signal</th><th>Agree / conflict</th></tr>
		</thead>
		<tbody>
			{#each page.assets as a (a.key)}
				<tr>
					<td><a href="#a-{a.key}"><b>{a.key}</b></a><br /><small>{a.name}</small></td>
					<td class="nw">{a.price == null ? '–' : level(a.price)}</td>
					<td>{a.stance || '–'}</td>
					<td class="nw">
						{a.nearest_support ? level(a.nearest_support.lo, a.nearest_support.hi) : '–'}<br /><small>{gap(a.support_gap)}</small>
					</td>
					<td class="nw">
						{a.nearest_resistance ? level(a.nearest_resistance.lo, a.nearest_resistance.hi) : '–'}<br /><small>{gap(a.resistance_gap)}</small>
					</td>
					<td>{#if a.ours}<SignalBadge signal={a.ours.signal} label={a.ours.action} />{:else}–{/if}</td>
					<td class="small">{#each a.compare as c, i (i)}{#if i}<br />{/if}{c}{:else}–{/each}</td>
				</tr>
			{/each}
		</tbody>
	</table>
</div>

<div class="grid">
	<div>
		<h3>Themes</h3>
		<ul class="small">{#each page.themes as theme, i (i)}<li>{theme}</li>{/each}</ul>
	</div>
	<div>
		<h3>Macro</h3>
		<ul class="small">{#each page.macro as m (m.name)}<li><b>{m.name}:</b> {m.text}</li>{/each}</ul>
	</div>
</div>

<nav class="toc"><span>Assets:</span>{#each page.assets as a (a.key)}<a href="#a-{a.key}">{a.key}</a>{/each}</nav>

{#each page.assets as asset (asset.key)}
	<ResearchAsset {asset} />
{/each}

<p class="notes">Private research notes next to our own valuation.</p>

<style>
	.wrap {
		overflow-x: auto;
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
	.nw {
		white-space: nowrap;
	}
	.grid {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
		gap: 24px;
	}
	@media (max-width: 900px) {
		.grid {
			grid-template-columns: 1fr;
		}
	}
	.toc {
		display: flex;
		flex-wrap: wrap;
		gap: 2px 10px;
		margin: 18px 0 0;
		font-size: 13px;
	}
</style>
