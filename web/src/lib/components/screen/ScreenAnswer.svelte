<!--
  The answer first: how many stocks pass the screen today and which, the near misses, and what the same rules returned
  since the earliest past date with picks. Follows the panel's settings.
  `below`: it sits under the screen's results, where an empty shortlist is already said – then only the backtest line.
-->
<script lang="ts">
	import { day, pct } from '#lib/format.ts';
	import type { ScreenState } from '#lib/screen-state.svelte.ts';
	import TickerList from '../TickerList.svelte';

	let { screen, below = false }: { screen: ScreenState; below?: boolean } = $props();

	const word = $derived(screen.data.rules_word);
	const lead = $derived(screen.same ? 'Today' : 'With your settings,');

	// The backtest line: the earliest start date that picked anything – the page's own figures at the defaults.
	const starts = $derived(
		screen.same || !screen.backtestResults
			? (screen.backtest?.starts ?? []).map((b) => ({ ...b, n: b.picks.length }))
			: screen.backtestResults.map((b) => ({ ...b, n: b.picks.length }))
	);
	const first = $derived(starts.find((b) => b.n > 0));
	const what = $derived(screen.backtest?.dividends ? 'with dividends' : 'price only');
	const aYear = (x: number | null, years: number) =>
		x == null || years <= 0 || x <= -1 ? '' : ` (${pct(Math.pow(1 + x, 1 / years) - 1, 1)} a year)`;
</script>

{#if !(below && !screen.shortlist.length && !screen.backtest)}
	<div class="answer">
		{#if !(below && !screen.shortlist.length)}
			<p>
				{#if screen.shortlist.length}
					<b>{lead} {screen.shortlist.length} {screen.shortlist.length === 1 ? 'stock passes' : 'stocks pass'} all {word} rules:</b>
					<TickerList items={screen.shortlist} />.
				{:else}
					<b>{lead} no stock passes all {word} rules.</b>
				{/if}
				{#if screen.near.length}
					{screen.near.length} more {screen.near.length === 1 ? 'misses' : 'miss'} by one rule: <TickerList items={screen.near} />.
				{/if}
			</p>
		{/if}
		{#if screen.backtest}
			<p>
				<b>Backtest:</b>
				{#if first}
					the {first.n} pick{first.n > 1 ? 's' : ''} of {day(first.start)} {first.n > 1 ? 'are' : 'is'} up
					{pct(first.picks_return)}{aYear(first.picks_return, first.years)} {what}, against {pct(first.all_return)} for every
					stock screened and {pct(first.index_return)} for the {screen.backtest.index_name} (price only).
					<a href="#backtest">Details below</a>.
				{:else}
					no stock passed these {screen.same ? 'rules' : 'settings'} on any of the past dates tested.
				{/if}
			</p>
		{/if}
	</div>
{/if}

<style>
	.answer {
		background: var(--soft);
		border-left: 4px solid var(--green);
		padding: 8px 14px;
		margin: 12px 0;
		font-size: 15px;
		max-width: 1100px;
	}

	.answer p {
		margin: 5px 0;
	}
</style>
