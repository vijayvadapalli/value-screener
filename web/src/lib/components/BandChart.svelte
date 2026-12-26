<!--
  The valuation band on one line: buy zone (green) → watch (blue) → sell zone (red), each level marked and the price
  as an orange diamond. The report pages' version is charts.band (an image).
  <BandChart points={page.band} price={page.price} currency={page.price_ccy} />
-->
<script lang="ts">
	import { money } from '#lib/format.ts';
	import type { BandPoint } from '#lib/types.ts';

	let { points, price, currency }: { points: BandPoint[]; price: number; currency: string } = $props();

	const W = 1300; // wide, so its labels stay small on a wide page
	const H = 92;
	const MID = 46;
	const PAD = 24;

	const sorted = $derived([...points].sort((a, b) => a.value - b.value));
	const buy = $derived(Math.max(0, ...points.filter((p) => p.kind === 'buy').map((p) => p.value)));
	const sells = $derived(points.filter((p) => p.kind === 'sell').map((p) => p.value));
	const low = $derived(Math.min(0, ...points.map((p) => p.value)));
	const top = $derived(Math.max(...points.map((p) => p.value), price) * 1.1);
	const sell = $derived(sells.length ? Math.min(...sells) : Math.max(...points.map((p) => p.value)));
	const x = (v: number) => PAD + ((v - low) / (top - low)) * (W - 2 * PAD);

	/** Each label above or below the line, whichever side's last label is further away. */
	const placed = $derived.by(() => {
		let up = -Infinity;
		let down = -Infinity;
		return sorted.map((p) => {
			const above = x(p.value) - up >= x(p.value) - down;
			if (above) up = x(p.value);
			else down = x(p.value);
			return { ...p, above };
		});
	});
	const TONE = { buy: 'var(--green)', value: 'var(--blue)', sell: 'var(--red)' };
	const priceOnRight = $derived(price < (low + top) * 0.6);
	const fmt = (v: number) => money(v, currency, Math.abs(v) >= 1000 ? 0 : 2);
</script>

<svg viewBox="0 0 {W} {H}" role="img" aria-label="Valuation band">
	<rect x={x(low)} width={x(buy) - x(low)} y={MID - 9} height="18" fill="var(--tint-green)" />
	<rect x={x(buy)} width={Math.max(x(sell) - x(buy), 0)} y={MID - 9} height="18" fill="var(--tint-blue)" />
	<rect x={x(sell)} width={x(top) - x(sell)} y={MID - 9} height="18" fill="var(--tint-red)" />
	{#each placed as p (p.label)}
		<line x1={x(p.value)} x2={x(p.value)} y1={MID - 9} y2={MID + 9} stroke={TONE[p.kind]} stroke-width="2" />
		{#if p.above}
			<text x={x(p.value)} y={MID - 26} text-anchor="middle">{p.label}</text>
			<text x={x(p.value)} y={MID - 14} text-anchor="middle">{fmt(p.value)}</text>
		{:else}
			<text x={x(p.value)} y={MID + 22} text-anchor="middle">{fmt(p.value)}</text>
			<text x={x(p.value)} y={MID + 34} text-anchor="middle">{p.label}</text>
		{/if}
	{/each}
	<line x1={x(price)} x2={x(price)} y1={MID - 11} y2={MID + 11} stroke="var(--price)" stroke-width="3" />
	<rect x={x(price) - 6} y={MID - 6} width="12" height="12" transform="rotate(45 {x(price)} {MID})" fill="var(--price)" stroke="white" stroke-width="1.5" />
	<text class="price" x={x(price) + (priceOnRight ? 12 : -12)} y={MID + 4} text-anchor={priceOnRight ? 'start' : 'end'}>Price {fmt(price)}</text>
</svg>

<style>
	svg {
		width: 100%;
		height: auto;
		display: block;
		margin: 6px 0 10px;
	}
	text {
		font-size: 11px;
		fill: var(--ink2);
	}
	text.price {
		font-size: 12px;
		font-weight: 600;
		fill: var(--ink);
		paint-order: stroke;
		stroke: var(--bg);
		stroke-width: 4px;
	}
</style>
