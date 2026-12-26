<!--
  Lines over time, drawn as SVG: one per series, a year mark along the bottom, a legend on top.
  <LineChart days={['2021-11-16', …]} series={[{ label: 'Picks', values: [1, 1.02, …], colour: 'var(--green)' }]} />
  `baseline` draws a dashed line at that value (1 for "growth of 1").
-->
<script lang="ts">
	interface Series {
		label: string;
		values: (number | null)[];
		colour: string;
		width?: number;
	}

	let {
		days,
		series,
		baseline = null,
		format = (y: number) => y.toFixed(1),
		label = ''
	}: {
		days: string[];
		series: Series[];
		baseline?: number | null;
		format?: (y: number) => string;
		label?: string;
	} = $props();

	const W = 900;
	const H = 300;
	const PAD = { left: 44, right: 12, top: 12, bottom: 26 };

	const all = $derived(series.flatMap((s) => s.values).filter((v): v is number => v != null));
	const range = $derived.by(() => {
		const lo = Math.min(...all, baseline ?? Infinity);
		const hi = Math.max(...all, baseline ?? -Infinity);
		const pad = (hi - lo) * 0.06 || 0.1;
		return [lo - pad, hi + pad] as const;
	});
	const x = (i: number) => PAD.left + (i / Math.max(days.length - 1, 1)) * (W - PAD.left - PAD.right);
	const y = (v: number) => PAD.top + (1 - (v - range[0]) / (range[1] - range[0])) * (H - PAD.top - PAD.bottom);

	/** The path of one series; a missing value breaks the line. */
	function path(values: (number | null)[]): string {
		let d = '';
		let pen = false;
		values.forEach((v, i) => {
			if (v == null) {
				pen = false;
				return;
			}
			d += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
			pen = true;
		});
		return d;
	}

	/** About five round values up the side. */
	const ticks = $derived.by(() => {
		const [lo, hi] = range;
		const raw = (hi - lo) / 5;
		const step = [0.1, 0.2, 0.25, 0.5, 1, 2, 2.5, 5, 10].find((s) => s >= raw) ?? raw;
		const out: number[] = [];
		for (let t = Math.ceil(lo / step) * step; t <= hi; t += step) out.push(+t.toFixed(6));
		return out;
	});

	/** The first day of each year along the bottom. */
	const years = $derived(
		days.flatMap((d, i) => (i > 0 && d.slice(0, 4) !== days[i - 1].slice(0, 4) ? [{ i, year: d.slice(0, 4) }] : []))
	);
</script>

<figure>
	<div class="legend">
		{#each series as s (s.label)}<span><i style:background={s.colour}></i>{s.label}</span>{/each}
	</div>
	<svg viewBox="0 0 {W} {H}" role="img" aria-label={label}>
		{#each ticks as t (t)}
			<line class="grid" x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} />
			<text class="axis" x={PAD.left - 6} y={y(t) + 4} text-anchor="end">{format(t)}</text>
		{/each}
		{#each years as m (m.i)}
			<text class="axis" x={x(m.i)} y={H - 8} text-anchor="middle">{m.year}</text>
		{/each}
		{#if baseline != null}
			<line class="base" x1={PAD.left} x2={W - PAD.right} y1={y(baseline)} y2={y(baseline)} />
		{/if}
		{#each series as s (s.label)}
			<path d={path(s.values)} fill="none" stroke={s.colour} stroke-width={s.width ?? 2} />
		{/each}
	</svg>
	{#if label}<figcaption>{label}</figcaption>{/if}
</figure>

<style>
	figure {
		margin: 12px 0;
		max-width: 900px;
	}

	svg {
		width: 100%;
		height: auto;
		display: block;
	}

	.grid {
		stroke: var(--line);
	}

	.base {
		stroke: var(--muted);
		stroke-dasharray: 4 4;
	}

	.axis {
		fill: var(--muted);
		font-size: 11px;
	}

	.legend {
		display: flex;
		flex-wrap: wrap;
		gap: 4px 16px;
		font-size: 12px;
		color: var(--ink2);
	}

	.legend i {
		display: inline-block;
		width: 14px;
		height: 3px;
		margin-right: 5px;
		vertical-align: middle;
	}

	figcaption {
		font-size: 12px;
		color: var(--muted);
		margin-top: 2px;
	}
</style>
