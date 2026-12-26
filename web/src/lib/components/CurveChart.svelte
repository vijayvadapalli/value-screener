<!--
  A model's own chart, drawn from the data Python sends (valuescreen/curve_spec.py):
    xy     lines against x, with a shaded area, zones, reference lines and marked points
    bars   a waterfall (the lease value bridge)
    stack  one bar split into parts (what the price buys)
  <CurveChart curve={page.curve} />
-->
<script lang="ts">
	import type { Curve } from '#lib/types.ts';

	let { curve }: { curve: Curve } = $props();

	const W = 600;
	const H = $derived(curve.kind === 'stack' ? 170 : 310);
	const PAD = $derived({ left: 56, right: 16, top: 16, bottom: curve.kind === 'bars' ? 58 : 40 });

	// the tones Python names, as the site's colours; anything else is a CSS colour already
	const TONE: Record<string, string> = {
		blue: 'var(--blue)', red: 'var(--red)', green: 'var(--green)', price: 'var(--price)', muted: 'var(--muted)',
		ink: 'var(--ink)', buy: 'var(--tint-green)', sell: 'var(--tint-red)', rest: 'var(--soft)'
	};
	const colour = (tone: string) => TONE[tone] ?? tone;

	// ---- scales: every point, line, bar and mark stays in view
	const xs = $derived([
		...curve.series.flatMap((s) => s.points.map((p) => p[0])),
		...curve.vlines.map((l) => l.at),
		...curve.marks.map((m) => m.x)
	]);
	const ys = $derived([
		...curve.series.flatMap((s) => s.points.map((p) => p[1])),
		...curve.hlines.map((l) => l.at),
		...curve.marks.map((m) => m.y),
		...curve.bars.flatMap((b) => [b.base, b.base + b.value]),
		...(curve.kind === 'bars' ? [0] : [])
	]);
	const xRange = $derived.by(() => {
		if (curve.kind === 'bars') return [-0.6, curve.bars.length - 0.4] as const;
		if (curve.kind === 'stack') return [0, Math.max(...curve.bars.map((b) => b.base + b.value))] as const;
		return [Math.min(...xs), Math.max(...xs)] as const; // zones are clipped to the lines' range
	});
	const yRange = $derived.by(() => {
		const lo = Math.min(...ys);
		const hi = Math.max(...ys);
		const pad = (hi - lo) * 0.08 || Math.abs(hi) * 0.1 || 1;
		return [curve.kind === 'bars' && lo >= 0 ? 0 : lo - pad, hi + pad] as const;
	});
	const x = (v: number) => PAD.left + ((v - xRange[0]) / (xRange[1] - xRange[0] || 1)) * (W - PAD.left - PAD.right);
	const y = (v: number) => PAD.top + (1 - (v - yRange[0]) / (yRange[1] - yRange[0] || 1)) * (H - PAD.top - PAD.bottom);

	/** About five round values between lo and hi. */
	function ticks(lo: number, hi: number, n = 5): number[] {
		const raw = (hi - lo) / n;
		if (!(raw > 0)) return [lo];
		const mag = 10 ** Math.floor(Math.log10(raw));
		const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
		const out: number[] = [];
		for (let t = Math.ceil(lo / step) * step; t <= hi + step * 1e-9; t += step) out.push(+t.toFixed(10));
		return out;
	}
	const yTicks = $derived(curve.kind === 'stack' ? [] : ticks(yRange[0], yRange[1]));
	const xTicks = $derived(curve.kind === 'bars' ? [] : ticks(xRange[0], xRange[1], 6));

	/** Axis numbers as the report pages print them: no decimals from 10 up. */
	const axis = (v: number) => v.toLocaleString('en-US', { maximumFractionDigits: Math.abs(v) >= 10 || v === 0 ? 0 : 1 });

	const path = (points: number[][]) => points.map((p, i) => `${i ? 'L' : 'M'}${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join('');

	/** The area between two series (same x points). */
	const area = $derived.by(() => {
		if (!curve.fill) return '';
		const [lo, hi] = curve.fill.map((i) => curve.series[i].points);
		return `${path(hi)}${[...lo].reverse().map((p) => `L${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join('')}Z`;
	});

	const slot = $derived((W - PAD.left - PAD.right) / Math.max(curve.bars.length, 1));
	const barTop = (b: { base: number; value: number }) => Math.max(b.base, b.base + b.value);

	/** A bar's label on at most three short lines under it. */
	function wrap(label: string): string[] {
		const lines: string[] = [];
		for (const word of label.split(' ')) {
			const last = lines.at(-1);
			if (last !== undefined && `${last} ${word}`.length <= 9) lines[lines.length - 1] = `${last} ${word}`;
			else lines.push(word);
		}
		return lines.slice(0, 3);
	}
</script>

<figure>
	<figcaption>{curve.title}</figcaption>
	{#if curve.kind === 'xy' && curve.series.length > 1}
		<div class="legend">
			{#each curve.series as s (s.label)}
				<span><i class={{ dashed: s.dashed }} style:border-color={colour(s.tone)}></i>{s.label}</span>
			{/each}
		</div>
	{/if}
	{#if curve.kind === 'stack'}
		<div class="legend column">
			{#each curve.bars as b (b.label)}<span><i class="block" style:background={colour(b.tone)}></i>{b.label}</span>{/each}
		</div>
	{/if}
	<svg viewBox="0 0 {W} {H}" role="img" aria-label={curve.title}>
		{#each curve.zones as z (z.start)}
			<rect x={x(Math.max(z.start, xRange[0]))} width={Math.max(x(Math.min(z.end, xRange[1])) - x(Math.max(z.start, xRange[0])), 0)}
				y={PAD.top} height={H - PAD.top - PAD.bottom} fill={colour(z.tone)} />
		{/each}
		{#each yTicks as t (t)}
			<line class="grid" x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} />
			<text class="axis" x={PAD.left - 6} y={y(t) + 4} text-anchor="end">{axis(t)}</text>
		{/each}
		{#each xTicks as t (t)}
			<text class="axis" x={x(t)} y={H - PAD.bottom + 15} text-anchor="middle">{axis(t)}{curve.x_suffix}</text>
		{/each}

		{#if area}<path d={area} fill="var(--blue)" opacity="0.1" />{/if}
		{#each curve.series as s (s.label)}
			<path d={path(s.points)} fill="none" stroke={colour(s.tone)} stroke-width={s.dashed ? 1.4 : 1.8}
				stroke-dasharray={s.dashed ? '6 3' : undefined} />
		{/each}

		{#if curve.kind === 'bars'}
			{#each curve.bars as b, i (i)}
				<rect x={x(i) - slot * 0.31} width={slot * 0.62} y={y(barTop(b))} height={Math.abs(y(b.base) - y(b.base + b.value))}
					fill={colour(b.tone)} />
				<text class="label" x={x(i)} y={y(barTop(b)) - 4} text-anchor="middle">{b.text}</text>
				{#each wrap(b.label) as part, j (j)}
					<text class="axis small" x={x(i)} y={H - PAD.bottom + 14 + j * 11} text-anchor="middle">{part}</text>
				{/each}
			{/each}
		{/if}

		{#if curve.kind === 'stack'}
			{#each curve.bars as b (b.label)}
				<rect x={x(b.base)} width={Math.max(x(b.base + b.value) - x(b.base), 0)} y={PAD.top + 30} height="60" fill={colour(b.tone)} />
				{#if b.text}<text class="label" x={x(b.base + b.value / 2)} y={PAD.top + 64} text-anchor="middle">{b.text}</text>{/if}
			{/each}
		{/if}

		{#each curve.hlines as l (l.label)}
			<line x1={PAD.left} x2={W - PAD.right} y1={y(l.at)} y2={y(l.at)} stroke={colour(l.tone)}
				stroke-width={l.tone === 'price' ? 1.6 : 1} stroke-dasharray={l.dotted ? '2 3' : undefined} />
			<text class="rule" x={PAD.left + 4} y={y(l.at) - 4} fill={colour(l.tone)}>{l.label}</text>
		{/each}
		{#each curve.vlines as l (l.label)}
			<line x1={x(l.at)} x2={x(l.at)} y1={PAD.top} y2={H - PAD.bottom} stroke={colour(l.tone)}
				stroke-width={l.tone === 'price' ? 1.6 : 1} stroke-dasharray={l.dotted ? '2 3' : undefined} />
			<text class="rule" x={x(l.at) + 4} y={PAD.top + 10} fill={colour(l.tone)}>{l.label}</text>
		{/each}
		{#each curve.marks as m (m.label)}
			{#if m.square}
				<rect x={x(m.x) - 3.5} y={y(m.y) - 3.5} width="7" height="7" fill={colour(m.tone)}><title>{m.label}</title></rect>
			{:else}
				<circle cx={x(m.x)} cy={y(m.y)} r="4" fill={colour(m.tone)} />
				<text class="label" x={x(m.x)} y={y(m.y) + 16} text-anchor="middle">{m.label}</text>
			{/if}
		{/each}

		<line class="frame" x1={PAD.left} x2={PAD.left} y1={PAD.top} y2={H - PAD.bottom} />
		<line class="frame" x1={PAD.left} x2={W - PAD.right} y1={H - PAD.bottom} y2={H - PAD.bottom} />
		{#if curve.y_label}
			<text class="axis title" transform="translate(12 {(PAD.top + H - PAD.bottom) / 2}) rotate(-90)" text-anchor="middle">{curve.y_label}</text>
		{/if}
		{#if curve.x_label}
			<text class="axis title" x={(PAD.left + W - PAD.right) / 2} y={H - 4} text-anchor="middle">{curve.x_label}</text>
		{/if}
	</svg>
	{#if curve.note}<p class="note">{curve.note}</p>{/if}
</figure>

<style>
	figure {
		margin: 12px 0;
	}
	figcaption {
		font-size: 12.5px;
		font-weight: 600;
		color: var(--ink);
		margin-bottom: 4px;
	}
	svg {
		width: 100%;
		height: auto;
		display: block;
	}
	.legend {
		display: flex;
		flex-wrap: wrap;
		gap: 4px 14px;
		font-size: 11.5px;
		color: var(--ink2);
	}
	.legend.column {
		flex-direction: column;
	}
	.legend i {
		display: inline-block;
		width: 18px;
		border-top: 2px solid;
		vertical-align: middle;
		margin-right: 5px;
	}
	.legend i.dashed {
		border-top-style: dashed;
	}
	.legend i.block {
		width: 12px;
		height: 10px;
		border: 0;
	}
	.grid {
		stroke: var(--line);
		stroke-width: 0.7;
	}
	.frame {
		stroke: var(--line);
	}
	.axis {
		font-size: 11px;
		fill: var(--ink2);
	}
	.axis.small {
		font-size: 9.5px;
	}
	.axis.title {
		font-size: 11px;
	}
	.label {
		font-size: 11px;
		fill: var(--ink);
	}
	.rule {
		font-size: 10.5px;
	}
	.note {
		font-size: 11.5px;
		color: var(--muted);
		margin: 4px 0 0;
	}
</style>
