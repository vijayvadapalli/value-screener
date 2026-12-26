<!--
  EPS by year as bars (blue, red for a loss), with cash conversion as a line on its own scale and the 70% floor dotted
  when the data has it. The report pages' version is charts.eps_history (an image).
  <EpsChart history={page.eps_history} currency="USD" />
-->
<script lang="ts">
	import { money } from '#lib/format.ts';
	import type { EpsHistory } from '#lib/types.ts';

	let { history, currency = 'USD' }: { history: EpsHistory; currency?: string } = $props();

	const W = 560;
	const H = 300;
	const PAD = { left: 52, right: 44, top: 30, bottom: 26 };
	const FLOOR = 70; // the screen's cash-conversion floor, in %

	const conversion = $derived(history.cash_conversion.map((c) => (c == null ? null : c * 100)));
	const hasConversion = $derived(conversion.some((c) => c != null));

	// the EPS scale always includes zero, so a bar's length means something
	const range = $derived.by(() => {
		const lo = Math.min(0, ...history.eps);
		const hi = Math.max(0, ...history.eps);
		const pad = (hi - lo) * 0.08 || 1;
		return [lo < 0 ? lo - pad : 0, hi + pad] as const;
	});
	const top = $derived(Math.max(150, ...conversion.filter((c): c is number => c != null).map((c) => c * 1.1)));

	const slot = $derived((W - PAD.left - PAD.right) / history.eps.length);
	const x = (i: number) => PAD.left + slot * (i + 0.5);
	const y = (v: number) => PAD.top + (1 - (v - range[0]) / (range[1] - range[0])) * (H - PAD.top - PAD.bottom);
	const yc = (v: number) => PAD.top + (1 - v / top) * (H - PAD.top - PAD.bottom);

	/** About five round values up the side. */
	function ticks(lo: number, hi: number): number[] {
		const raw = (hi - lo) / 5;
		const mag = 10 ** Math.floor(Math.log10(raw));
		const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
		const out: number[] = [];
		for (let t = Math.ceil(lo / step) * step; t <= hi; t += step) out.push(+t.toFixed(6));
		return out;
	}
	const epsTicks = $derived(ticks(range[0], range[1]));
	const tickDigits = $derived(epsTicks.every((t) => Number.isInteger(t)) ? 0 : 2);
	const convTicks = $derived(ticks(0, top));

	const line = $derived(
		conversion.reduce((d, c, i) => (c == null ? d : `${d}${d ? 'L' : 'M'}${x(i).toFixed(1)},${yc(c).toFixed(1)}`), '')
	);
</script>

<figure>
	<figcaption>EPS by year (bars){hasConversion ? ' and cash conversion (line, 70% floor dotted)' : ''}</figcaption>
	<svg viewBox="0 0 {W} {H}" role="img" aria-label="EPS by year">
		{#each epsTicks as t (t)}
			<line class="grid" x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} />
			<text class="axis" x={PAD.left - 6} y={y(t) + 4} text-anchor="end">{money(t, currency, tickDigits)}</text>
		{/each}
		{#each history.eps as e, i (i)}
			<rect
				class={e >= 0 ? 'up' : 'down'}
				x={x(i) - slot * 0.31}
				width={slot * 0.62}
				y={Math.min(y(e), y(0))}
				height={Math.abs(y(e) - y(0))}
			><title>{history.years[i]}: {money(e, currency)}</title></rect>
			<text class="axis" x={x(i)} y={H - 8} text-anchor="middle">{history.years[i].slice(-4)}</text>
		{/each}
		<line class="zero" x1={PAD.left} x2={W - PAD.right} y1={y(0)} y2={y(0)} />
		{#if hasConversion}
			<line class="floor" x1={PAD.left} x2={W - PAD.right} y1={yc(FLOOR)} y2={yc(FLOOR)} />
			{#each convTicks as t (t)}
				<text class="axis conv" x={W - PAD.right + 6} y={yc(t) + 4}>{t}%</text>
			{/each}
			<path class="conv" d={line} />
			{#each conversion as c, i (i)}
				{#if c != null}<circle class="conv" cx={x(i)} cy={yc(c)} r="3"><title>{history.years[i]}: {c.toFixed(0)}%</title></circle>{/if}
			{/each}
		{/if}
	</svg>
</figure>

<style>
	figure {
		margin: 12px 0;
	}
	figcaption {
		font-size: 12.5px;
		font-weight: 600;
		color: var(--ink2);
		margin-bottom: 4px;
	}
	svg {
		width: 100%;
		height: auto;
	}
	.grid {
		stroke: var(--line);
	}
	.zero {
		stroke: var(--ink2);
		stroke-width: 1;
	}
	.axis {
		font-size: 11px;
		fill: var(--muted);
	}
	.up {
		fill: var(--blue);
	}
	.down {
		fill: var(--red);
	}
	.conv {
		stroke: var(--price);
		fill: none;
		stroke-width: 1.5;
	}
	circle.conv {
		fill: var(--price);
	}
	text.conv {
		fill: var(--price);
		stroke: none;
	}
	.floor {
		stroke: var(--price);
		stroke-dasharray: 2 3;
	}
</style>
