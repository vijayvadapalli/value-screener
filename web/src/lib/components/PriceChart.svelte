<!--
  The interactive price chart, loaded when it scrolls into view: bar size, range and overlay buttons, the bar under the
  pointer, a key, and the lines under it in words. The drawing is #lib/chart/price-chart.ts.
  <PriceChart src="us-screen/AAPL.chart.json" />   (a path under data/, as the page's `chart` field gives it)
  <PriceChart src="/private/charts/research/…/GOLD.chart.json" />   (a full path: the private build's charts)
  <PriceChart file={chart} />                       (the chart file itself, as the built company-page file gets it)
-->
<script lang="ts">
	import { onMount } from 'svelte';
	import type { ChartPayload, Hover, Interval, PriceChart as Chart, Range } from '#lib/chart/price-chart.ts';
	import { SMA_COLOURS, VALUE_DARK, VALUE_LIGHT } from '#lib/chart/payload.ts';
	import type { PriceChart as ChartFile } from '#lib/types.ts';

	let { src = null, file: given = null }: { src?: string | null; file?: ChartFile | null } = $props();

	let box: HTMLDivElement;
	let canvas: HTMLDivElement;
	let file = $state.raw<ChartFile | null>(null); // raw: thousands of bars, never changed in place
	let failed = $state(false);
	let chart = $state<Chart | null>(null);
	let hover = $state<Hover | null>(null);

	// what the buttons show; the chart itself is told on each click
	let interval = $state<Interval>('D');
	let range = $state<Range>('1Y');
	let averages = $state(true);
	let levels = $state<'' | 'near' | 'all'>('');
	let values = $state(false);
	let watched = $state(false);
	let patterns = $state(true);
	let volume = $state(false);

	const data = $derived(file?.data as unknown as ChartPayload | undefined);
	const research = $derived(data?.mode === 'research');
	const ranges = $derived<Range[]>([
		...(data?.D.length ? (['6M', '1Y', '3Y'] as Range[]) : []),
		'5Y',
		'10Y',
		...(research || data?.max_range ? (['Max'] as Range[]) : [])
	]);

	async function load() {
		try {
			if (given) file = given;
			else {
				const res = await fetch(src!.startsWith('/') ? src! : `/charts/${src}`);
				if (!res.ok) throw new Error(String(res.status));
				file = await res.json();
			}
		} catch {
			failed = true;
			return;
		}
		const { PriceChart } = await import('#lib/chart/price-chart.ts');
		chart = new PriceChart(canvas, data!, (h) => (hover = h));
		interval = chart.interval;
		range = chart.range;
		if (research) {
			// the private report's charts open clean: their levels on, averages and trend lines behind a button
			setAverages(false);
			if (data!.watched.length) toggleWatched();
		}
	}

	onMount(() => {
		const io = new IntersectionObserver(
			(seen) => {
				if (seen.some((x) => x.isIntersecting)) {
					io.disconnect();
					load();
				}
			},
			{ rootMargin: '300px' }
		);
		io.observe(box);
		return () => {
			io.disconnect();
			chart?.destroy();
		};
	});

	function pickInterval(next: Interval) {
		chart!.pickInterval(next);
		interval = next;
	}
	function pickRange(next: Range) {
		chart!.pickRange(next);
		interval = chart!.interval;
		range = chart!.range;
	}
	function setAverages(on: boolean) {
		averages = on;
		chart!.setAverages(on);
	}
	function pickLevels(mode: 'near' | 'all') {
		levels = levels === mode ? '' : mode;
		chart!.setLevels(levels);
	}
	function toggleValues() {
		values = !values;
		chart!.setValues(values);
	}
	function toggleWatched() {
		watched = !watched;
		chart!.setWatched(watched);
	}
	function togglePatterns() {
		patterns = !patterns;
		chart!.setPatterns(patterns);
	}
	function toggleVolume() {
		volume = !volume;
		chart!.setVolume(volume);
	}

	/** Prices as the chart's own scale shows them: more decimals for low prices. */
	const price = (x: number) => x.toLocaleString('en-US', { maximumFractionDigits: chart?.precision ?? 2 });
	const shares = (x: number) =>
		x >= 1e9 ? `${(x / 1e9).toFixed(2)}B` : x >= 1e6 ? `${(x / 1e6).toFixed(2)}M` : x >= 1e3 ? `${(x / 1e3).toFixed(0)}K` : String(x);
</script>

<div class="pc" bind:this={box}>
	{#if failed}
		<p class="small">The price chart could not be loaded.</p>
	{/if}
	{#if chart && data}
		<div class="bar">
			{#if chart.hasHourly}
				<button class={{ on: interval === 'H' }} onclick={() => pickInterval('H')} title="One candle an hour">H</button>
			{/if}
			{#if chart.hasDaily}
				<button class={{ on: interval === 'D' }} onclick={() => pickInterval('D')}>D</button>
				<button class={{ on: interval === 'W' }} onclick={() => pickInterval('W')}>W</button>
			{/if}
			<button class={{ on: interval === 'M' }} onclick={() => pickInterval('M')}>M</button>
			<span class="sep"></span>
			{#each ranges as r (r)}
				<button class={{ on: interval !== 'H' && range === r }} onclick={() => pickRange(r)}>{r}</button>
			{/each}
			<span class="sep"></span>
			<button class={{ on: averages }} onclick={() => setAverages(!averages)} title="20-, 50- and 200-day averages and the automatic trend lines">
				Averages &amp; trends
			</button>
			{#if data.patterns.length}
				<button class={{ on: patterns }} onclick={togglePatterns} title="Chart patterns drawn in the report (shown on the monthly view)">Patterns</button>
			{/if}
			{#if data.values.length}
				<button class={{ on: values }} onclick={toggleValues} title={file?.values_line ?? ''}>Value lines</button>
			{/if}
			{#if data.levels.length}
				<button class={{ on: levels === 'near' }} onclick={() => pickLevels('near')} title="The nearest support below and resistance above the price (found automatically)">
					Support / resistance
				</button>
				{#if data.levels.length > chart.nearest.length}
					<button class={{ on: levels === 'all' }} onclick={() => pickLevels('all')} title="Every support and resistance level found, not just the nearest">
						All levels
					</button>
				{/if}
			{/if}
			{#if data.watched.length}
				<button class={{ on: watched }} onclick={toggleWatched} title="Support (teal) and resistance (orange) levels being watched">
					{data.watched_label || 'Watched levels'}
				</button>
			{/if}
			{#if chart.hasVolume}
				<button class={{ on: volume }} onclick={toggleVolume} title="Show daily volume under the price">Volume</button>
			{/if}
			{#if hover}
				<span class="legend">
					<b>{hover.when}</b> O <b>{price(hover.open)}</b> H <b>{price(hover.high)}</b> L <b>{price(hover.low)}</b>
					C <b>{price(hover.close)}</b>
					<span class={hover.change >= 0 ? 'pos' : 'neg'}>{hover.change >= 0 ? '+' : ''}{(hover.change * 100).toFixed(2)}%</span>
					Vol <b>{shares(hover.volume)}</b>
				</span>
			{/if}
		</div>
	{/if}
	<div class="canvas" bind:this={canvas}></div>
	{#if file && data}
		{#if !research}
			<div class="key">
				<span>
					<i style:border-color={SMA_COLOURS[20]}></i>SMA 20
					<i style:border-color={SMA_COLOURS[50]} style:border-top-width="3px"></i>SMA 50
					<i style:border-color={SMA_COLOURS[200]} style:border-top-width="4px"></i>SMA 200
				</span>
				<span>
					buttons: <i style:border-color={VALUE_LIGHT} style:border-top-width="3px"></i>15x value / buy ·
					<i style:border-color={VALUE_DARK} style:border-top-width="3px"></i>12x value / NAV ·
					<i style="border-color:var(--red);border-top-width:3px"></i>25x sell zone ·
					<i style="border-color:var(--green)"></i>support · <i style="border-color:var(--red)"></i>resistance (auto)
				</span>
				<span><i style="border-color:#4299e1"></i><i style="border-color:#b794f4"></i>trend lines (auto) · E results · D dividend · S split</span>
			</div>
		{/if}
		<p class="cap"><b>Price</b> ({data.symbol}, {data.currency}): {file.caption}</p>
		{#if file.values_line}<p class="cap"><b>Value lines</b>: {file.values_line}</p>{/if}
	{/if}
</div>

<style>
	.pc {
		margin: 12px 0 4px;
		border: 1px solid var(--line);
		border-radius: 6px;
		padding: 8px 8px 4px;
		min-height: 120px;
	}
	.bar {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		align-items: center;
		font-size: 12px;
		margin-bottom: 4px;
	}
	.bar button {
		border: 1px solid var(--line);
		background: var(--card);
		color: var(--ink);
		border-radius: 12px;
		padding: 2px 9px;
		cursor: pointer;
		font: inherit;
	}
	.bar button.on {
		background: var(--ink);
		color: var(--bg);
		border-color: var(--ink);
	}
	.sep {
		width: 8px;
	}
	.legend {
		color: var(--ink2);
		margin-left: auto;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.pos {
		color: var(--green);
	}
	.neg {
		color: var(--red);
	}
	.canvas {
		height: 472px;
	}
	.key {
		font-size: 11.5px;
		color: var(--muted);
		margin: 4px 2px 2px;
		display: flex;
		flex-wrap: wrap;
		gap: 4px 14px;
	}
	.key i {
		display: inline-block;
		width: 16px;
		height: 0;
		border-top: 2px solid;
		vertical-align: middle;
		margin-right: 4px;
	}
	.cap {
		font-size: 12.5px;
		color: var(--ink2);
		margin: 2px 2px 4px;
	}
	@media (max-width: 640px) {
		.canvas {
			height: 392px;
		}
		.legend {
			margin-left: 0;
			width: 100%;
		}
	}
</style>
