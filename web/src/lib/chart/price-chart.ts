// The interactive price chart: candles with 20-, 50- and 200-day averages, RSI(14) in its own pane, volume, automatic
// support / resistance and trend lines, our value lines, watched levels, chart patterns, and results / dividend / split
// markers. Daily, weekly or monthly bars over 6 months to everything. Built on TradingView's Lightweight Charts v5
// (Apache 2.0). The shape of its data is in payload.ts.
//
// Ported feature for feature from the Python reports' old chart script (assets/charts.js, since deleted).

import {
	CandlestickSeries,
	createChart,
	createSeriesMarkers,
	createTextWatermark,
	HistogramSeries,
	LineSeries,
	LineStyle,
	PriceScaleMode,
	type CandlestickData,
	type IChartApi,
	type IPriceLine,
	type ISeriesApi,
	type ISeriesMarkersPluginApi,
	type LineData,
	type MouseEventParams,
	type SeriesMarker,
	type Time,
	type WhitespaceData
} from 'lightweight-charts';
import {
	RANGE_INTERVAL,
	SMA_COLOURS,
	type Bar,
	type ChartLevel,
	type ChartPattern,
	type ChartPayload,
	type ChartTrend,
	type Interval,
	type Range,
	type WatchedLevel
} from './payload.ts';

export type { ChartPayload, Interval, Range } from './payload.ts';

// ------------------------------------------------------------------------------------------------ settings

const SMA_WIDTH: Record<number, 1 | 2 | 3> = { 20: 1, 50: 2, 200: 3 };
const RANGE_YEARS: Record<Range, number> = { '6M': 0.5, '1Y': 1, '3Y': 3, '5Y': 5, '10Y': 10, Max: 100 };
/** Each interval shows the watched levels and patterns drawn on these timeframes. */
const SHOWN_ON: Record<Interval, string[]> = { H: [], D: ['D', 'W'], W: ['D', 'W'], M: ['M'] };
/** RSI sits in a short pane above the price, as on the report pages. */
const RSI_PANE = 0;
const PRICE_PANE = 1;

// ------------------------------------------------------------------------------------------------ indicators

/** The n-bar simple moving average; null until there are n bars. */
export function sma(closes: number[], n: number): (number | null)[] {
	const out: (number | null)[] = [];
	let sum = 0;
	closes.forEach((x, i) => {
		sum += x;
		if (i >= n) sum -= closes[i - n];
		out.push(i >= n - 1 ? sum / n : null);
	});
	return out;
}

/** Wilder's RSI over n bars; null for the first n. */
export function rsi(closes: number[], n = 14): (number | null)[] {
	const out: (number | null)[] = closes.map(() => null);
	if (closes.length <= n) return out;
	let gain = 0;
	let loss = 0;
	for (let i = 1; i <= n; i++) {
		const d = closes[i] - closes[i - 1];
		gain += Math.max(d, 0);
		loss += Math.max(-d, 0);
	}
	gain /= n;
	loss /= n;
	out[n] = loss === 0 ? 100 : 100 - 100 / (1 + gain / loss);
	for (let i = n + 1; i < closes.length; i++) {
		const d = closes[i] - closes[i - 1];
		gain = (gain * (n - 1) + Math.max(d, 0)) / n;
		loss = (loss * (n - 1) + Math.max(-d, 0)) / n;
		out[i] = loss === 0 ? 100 : 100 - 100 / (1 + gain / loss);
	}
	return out;
}

const days = (date: string) => Date.parse(date) / 864e5;

// ------------------------------------------------------------------------------------------------ the chart

/** What the crosshair is on: the bar and its change from the bar before. */
export interface Hover {
	when: string;
	open: number;
	high: number;
	low: number;
	close: number;
	change: number;
	volume: number;
}

interface Colours {
	bg: string;
	ink: string;
	muted: string;
	line: string;
	green: string;
	red: string;
	blue: string;
	price: string;
}

function colours(el: HTMLElement): Colours {
	const cs = getComputedStyle(el);
	const v = (name: string, fallback: string) => cs.getPropertyValue(name).trim() || fallback;
	return {
		bg: v('--bg', '#ffffff'), ink: v('--ink2', '#4b5361'), muted: v('--muted', '#8b93a1'), line: v('--line', '#e3e6eb'),
		green: v('--green', '#17895f'), red: v('--red', '#c8463d'), blue: v('--blue', '#2f64cf'), price: v('--price', '#e2722f')
	};
}

type Line = ISeriesApi<'Line'>;
type Point = LineData<Time> | WhitespaceData<Time>;

export class PriceChart {
	readonly data: ChartPayload;
	readonly precision: number;
	interval: Interval = 'D';
	range: Range = '1Y';

	private chart: IChartApi;
	private col: Colours;
	private candles: ISeriesApi<'Candlestick'>;
	private markers: ISeriesMarkersPluginApi<Time>;
	private averageLine: Line;
	private smas: Record<number, Line> = {};
	private trendLines: [ChartTrend, Line][];
	private patternLines: [ChartPattern, Line][];
	private rsiLine!: Line;
	private volume: ISeriesApi<'Histogram'> | null = null;
	private rows: Bar[] = [];
	private levelLines: IPriceLine[] = [];
	private valueLines: IPriceLine[] = [];
	private watchedLines: IPriceLine[] = [];
	private showValues = false;
	private showWatched = false;
	private showPatterns = true;
	private onHover: (h: Hover | null) => void;

	constructor(el: HTMLElement, data: ChartPayload, onHover: (h: Hover | null) => void) {
		this.data = data;
		this.onHover = onHover;
		this.col = colours(el);
		const col = this.col;
		const first = data.D.length ? data.D : data.M;
		const last = first[first.length - 1][4];
		this.precision = last < 1 ? 4 : last < 10 ? 3 : 2;

		this.chart = createChart(el, {
			autoSize: true,
			layout: {
				background: { color: col.bg }, textColor: col.ink, fontSize: 11,
				fontFamily: 'Inter, -apple-system, system-ui, sans-serif',
				panes: { separatorColor: col.line }
			},
			grid: { vertLines: { color: col.line }, horzLines: { color: col.line } },
			rightPriceScale: { borderColor: col.line, minimumWidth: 74 },
			timeScale: { borderColor: col.line },
			crosshair: { mode: 0 }
		});

		// RSI first, so its pane is the top one
		this.rsiLine = this.chart.addSeries(
			LineSeries,
			{ color: col.blue, lineWidth: 1, priceLineVisible: false, autoscaleInfoProvider: () => ({ priceRange: { minValue: 0, maxValue: 100 } }) },
			RSI_PANE
		);
		this.rsiLine.createPriceLine({ price: 70, color: col.red, lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: false, title: '70' });
		this.rsiLine.createPriceLine({ price: 30, color: col.green, lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: false, title: '30' });

		const quiet = { priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false };
		const noScale = { autoscaleInfoProvider: () => null }; // averages and trend lines never stretch the price scale

		this.candles = this.chart.addSeries(
			CandlestickSeries,
			{
				upColor: col.green, downColor: col.red, borderVisible: false, wickUpColor: col.green, wickDownColor: col.red,
				priceLineColor: col.price,
				priceFormat: { type: 'price', precision: this.precision, minMove: 1 / 10 ** this.precision }
			},
			PRICE_PANE
		);
		this.candles.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.06 } });
		this.markers = createSeriesMarkers(this.candles, []);
		this.averageLine = this.chart.addSeries(LineSeries, { color: col.ink, lineWidth: 1, ...quiet }, PRICE_PANE);
		for (const n of [20, 50, 200]) {
			this.smas[n] = this.chart.addSeries(LineSeries, { color: SMA_COLOURS[n], lineWidth: SMA_WIDTH[n], ...quiet, ...noScale }, PRICE_PANE);
		}
		this.trendLines = data.trends.map((t) => [
			t,
			this.chart.addSeries(LineSeries, { color: t.kind === 'resistance' ? '#b794f4' : '#4299e1', lineWidth: 2, ...quiet, ...noScale }, PRICE_PANE)
		]);
		const patternColour = (p: ChartPattern) =>
			p.kind === 'line'
				? p.side === 'resistance' ? '#9b2c2c' : '#1e6b3a'
				: ({ cup: '#2f855a', handle: '#38a169', rim: '#22543d' } as Record<string, string>)[p.kind] ?? '#2f855a';
		this.patternLines = data.patterns.map((p) => [
			p,
			this.chart.addSeries(LineSeries, {
				color: patternColour(p), lineWidth: p.kind === 'rim' || p.kind === 'line' ? 2 : 3,
				lineStyle: p.kind === 'rim' ? LineStyle.Dashed : LineStyle.Solid, ...quiet, ...noScale
			}, PRICE_PANE)
		]);

		// the value lines and watched levels stretch the price scale while they are shown, so every one is in view
		this.candles.applyOptions({
			autoscaleInfoProvider: (original: () => { priceRange: { minValue: number; maxValue: number } } | null) => {
				const r = original();
				const extra = [
					...(this.showValues ? data.values.map((v) => v.price) : []),
					...(this.showWatched ? this.watchedHere().flatMap((w) => [w.lo, w.hi]) : [])
				];
				if (!r || !extra.length) return r;
				return {
					...r,
					priceRange: {
						minValue: Math.min(r.priceRange.minValue, ...extra) * 0.97,
						maxValue: Math.max(r.priceRange.maxValue, ...extra) * 1.03
					}
				};
			}
		});

		// the RSI pane about a fifth of the height (90 of 470 pixels on the report pages)
		const [rsiPane, pricePane] = this.chart.panes();
		rsiPane.setStretchFactor(90);
		pricePane.setStretchFactor(380);
		createTextWatermark(rsiPane, { horzAlign: 'left', vertAlign: 'top', lines: [{ text: 'RSI(14)', color: col.muted, fontSize: 11 }] });

		this.chart.subscribeCrosshairMove((p: MouseEventParams<Time>) => {
			const bar = p.time ? this.rows.find((r) => r[0] === p.time) : undefined;
			this.hover(bar ?? this.rows[this.rows.length - 1]);
		});

		if (!data.D.length) {
			this.setInterval('M');
			this.setRange('Max');
		} else if (data.open) {
			this.setInterval(data.open[0]);
			this.setRange(data.open[1]);
		} else {
			this.setInterval('D');
			this.setRange('1Y');
		}
	}

	destroy() {
		this.chart.remove();
	}

	// ---- what the buttons can offer
	get hasHourly() {
		return (this.data.H?.length ?? 0) > 1;
	}
	get hasDaily() {
		return this.data.D.length > 0;
	}
	get hasVolume() {
		return [...this.data.D, ...this.data.M].some((r) => r[5] > 0);
	}
	get nearest(): ChartLevel[] {
		return (['support', 'resistance'] as const)
			.map((k) => this.data.levels.find((l) => l.kind === k))
			.filter((l): l is ChartLevel => !!l);
	}

	// ---- bars and ranges
	setInterval(next: Interval) {
		this.interval = next;
		this.rows = (next === 'H' ? this.data.H : this.data[next]) ?? [];
		const rows = this.rows;
		const closes = rows.map((r) => r[4]);
		// a monthly average from a long-term series (no high or low): drawn as a line, kept as an invisible bar
		const isAverage = (r: Bar) => next === 'M' && r[5] === 0 && r[1] === r[2] && r[2] === r[3];
		const clear = { color: 'rgba(0,0,0,0)', borderColor: 'rgba(0,0,0,0)', wickColor: 'rgba(0,0,0,0)' };
		this.candles.setData(
			rows.map((r) =>
				isAverage(r)
					? ({ time: r[0] as Time, open: r[4], high: r[4], low: r[4], close: r[4], ...clear } as CandlestickData<Time>)
					: { time: r[0] as Time, open: r[1], high: r[2], low: r[3], close: r[4] }
			)
		);
		this.averageLine.setData(
			rows.map((r, i): Point => (isAverage(r) || (i > 0 && isAverage(rows[i - 1])) ? { time: r[0] as Time, value: r[4] } : { time: r[0] as Time }))
		);
		for (const n of [20, 50, 200]) {
			const s = sma(closes, n);
			this.smas[n].setData(rows.map((r, i): Point => (s[i] == null ? { time: r[0] as Time } : { time: r[0] as Time, value: s[i]! })));
		}
		const r14 = rsi(closes);
		this.rsiLine.setData(rows.map((r, i): Point => (r14[i] == null ? { time: r[0] as Time } : { time: r[0] as Time, value: r14[i]! })));
		if (this.volume) this.volume.setData(this.volumeData());
		this.drawTrends();
		this.drawMarkers();
		this.candles.priceScale().applyOptions({ mode: next === 'M' ? PriceScaleMode.Logarithmic : PriceScaleMode.Normal });
		this.chart.applyOptions({ timeScale: { timeVisible: next === 'H', secondsVisible: false } });
		if (this.showWatched) this.drawWatched();
		this.drawPatterns();
		this.hover(rows[rows.length - 1]);
	}

	setRange(next: Range) {
		if (this.interval === 'H') {
			this.chart.timeScale().fitContent();
			return;
		}
		this.range = next;
		const end = this.rows[this.rows.length - 1][0] as string;
		const from = new Date(Date.parse(end) - RANGE_YEARS[next] * 365.25 * 864e5).toISOString().slice(0, 10);
		if (from <= (this.rows[0][0] as string)) this.chart.timeScale().fitContent();
		else this.chart.timeScale().setVisibleRange({ from: from as Time, to: end as Time });
	}

	/** A range, switching to the bar size it opens with. */
	pickRange(next: Range) {
		if (RANGE_INTERVAL[next] !== this.interval) this.setInterval(RANGE_INTERVAL[next]);
		this.setRange(next);
	}

	pickInterval(next: Interval) {
		this.setInterval(next);
		this.setRange(this.range);
	}

	// ---- the overlays the buttons switch
	setAverages(on: boolean) {
		for (const n in this.smas) this.smas[n].applyOptions({ visible: on });
		this.trendLines.forEach(([, s]) => s.applyOptions({ visible: on }));
	}

	setLevels(mode: '' | 'near' | 'all') {
		this.levelLines.forEach((x) => this.candles.removePriceLine(x));
		const levels = mode === 'all' ? this.data.levels : mode === 'near' ? this.nearest : [];
		this.levelLines = levels.map((l) =>
			this.candles.createPriceLine({
				price: l.price, color: l.kind === 'support' ? this.col.green : this.col.red, lineWidth: 2,
				lineStyle: LineStyle.Solid, axisLabelVisible: true, title: l.kind === 'support' ? 'Support' : 'Resistance'
			})
		);
	}

	setValues(on: boolean) {
		this.showValues = on;
		this.valueLines.forEach((x) => this.candles.removePriceLine(x));
		this.valueLines = on
			? this.data.values.map((v) =>
					this.candles.createPriceLine({
						price: v.price, color: v.color, lineWidth: 3, lineStyle: v.solid ? LineStyle.Solid : LineStyle.Dashed,
						axisLabelVisible: true, title: v.label
					})
				)
			: [];
		this.candles.applyOptions({}); // rescale
	}

	setWatched(on: boolean) {
		this.showWatched = on;
		this.drawWatched();
	}

	setPatterns(on: boolean) {
		this.showPatterns = on;
		this.drawPatterns();
	}

	setVolume(on: boolean) {
		if (!on && this.volume) {
			this.chart.removeSeries(this.volume);
			this.volume = null;
			this.candles.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.06 } });
		} else if (on && !this.volume) {
			this.volume = this.chart.addSeries(
				HistogramSeries,
				{ priceScaleId: 'vol', priceFormat: { type: 'volume' }, lastValueVisible: false, priceLineVisible: false },
				PRICE_PANE
			);
			this.chart.priceScale('vol', PRICE_PANE).applyOptions({ scaleMargins: { top: 0.84, bottom: 0 } });
			this.volume.setData(this.volumeData());
			this.candles.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.2 } });
		}
	}

	// ---- drawing
	private volumeData() {
		return this.rows.map((r) => ({ time: r[0] as Time, value: r[5], color: r[4] >= r[1] ? `${this.col.green}66` : `${this.col.red}66` }));
	}

	/** The first bar on or after `date`, or -1. */
	private snap(date: string): number {
		return this.rows.findIndex((r) => (r[0] as string) >= date);
	}

	private drawTrends() {
		const last = this.rows.length - 1;
		for (const [t, s] of this.trendLines) {
			const i0 = this.snap(t.from[0]);
			if (i0 < 0 || i0 >= last) {
				s.setData([]);
				continue;
			}
			const slope = (t.to[1] - t.from[1]) / Math.max(days(t.to[0]) - days(t.from[0]), 1);
			const at = (date: string) => t.from[1] + slope * (days(date) - days(t.from[0]));
			const a = this.rows[i0][0] as string;
			const b = this.rows[last][0] as string;
			s.setData([{ time: a as Time, value: at(a) }, { time: b as Time, value: at(b) }]);
		}
	}

	private drawMarkers() {
		const seen = new Set<string>();
		const marks: SeriesMarker<Time>[] = [];
		for (const m of this.data.markers) {
			const i = this.snap(m.date);
			if (i < 0) continue;
			const key = `${this.rows[i][0]}${m.kind}`;
			if (seen.has(key)) continue;
			seen.add(key);
			marks.push({
				time: this.rows[i][0] as Time,
				position: m.position ?? (m.kind === 'E' ? 'aboveBar' : 'belowBar'),
				shape: m.shape ?? (m.kind === 'E' ? 'square' : 'circle'),
				color: m.color ?? (m.kind === 'E' ? this.col.blue : m.kind === 'S' ? this.col.red : this.col.muted),
				text: m.label ?? m.kind
			});
		}
		this.markers.setMarkers(marks.sort((a, b) => (a.time < b.time ? -1 : 1)));
	}

	private watchedHere(): WatchedLevel[] {
		return this.data.watched.filter((w) => SHOWN_ON[this.interval].includes(w.tf ?? 'D'));
	}

	private drawWatched() {
		this.watchedLines.forEach((x) => this.candles.removePriceLine(x));
		const research = this.data.mode === 'research';
		this.watchedLines = this.showWatched
			? this.watchedHere().flatMap((w) => {
					const colour = research
						? w.kind === 'support' ? '#1e6b3a' : '#9b2c2c'
						: w.kind === 'support' ? '#2c9c94' : '#dd6b20';
					return (w.hi - w.lo > 1e-9 ? [w.lo, w.hi] : [w.lo]).map((price) =>
						this.candles.createPriceLine({
							price, color: colour, lineWidth: 2, lineStyle: research ? LineStyle.Solid : LineStyle.LargeDashed,
							axisLabelVisible: true, title: research ? '' : w.kind
						})
					);
				})
			: [];
		this.candles.applyOptions({});
	}

	private drawPatterns() {
		for (const [p, s] of this.patternLines) {
			if (!this.showPatterns || !SHOWN_ON[this.interval].includes(p.tf)) {
				s.setData([]);
				continue;
			}
			if (p.kind === 'line') {
				// a straight trend line through its two points, drawn on to the latest bar (straight on a log chart, monthly)
				const [[d0, v0], [d1, v1]] = p.points;
				const i0 = this.snap(d0);
				const end = this.rows[this.rows.length - 1][0] as string;
				if (i0 < 0 || (this.rows[i0][0] as string) >= end) {
					s.setData([]);
					continue;
				}
				const f = (t: string) => (days(t) - days(d0)) / Math.max(days(d1) - days(d0), 1);
				const at = (t: string) => (p.tf === 'M' ? Math.exp(Math.log(v0) + (Math.log(v1) - Math.log(v0)) * f(t)) : v0 + (v1 - v0) * f(t));
				const start = this.rows[i0][0] as string;
				s.setData([{ time: start as Time, value: at(start) }, { time: end as Time, value: at(end) }]);
				continue;
			}
			const seen = new Set<number>();
			const points: LineData<Time>[] = [];
			for (const [date, v] of p.points) {
				const i = this.snap(date);
				if (i < 0 || seen.has(i)) continue;
				seen.add(i);
				points.push({ time: this.rows[i][0] as Time, value: v });
			}
			s.setData(points);
		}
	}

	private hover(bar: Bar | undefined) {
		if (!bar) return this.onHover(null);
		const i = this.rows.indexOf(bar);
		const prev = i > 0 ? this.rows[i - 1][4] : bar[1];
		const when = typeof bar[0] === 'number' ? new Date(bar[0] * 1000).toISOString().slice(0, 16).replace('T', ' ') : bar[0];
		this.onHover({ when, open: bar[1], high: bar[2], low: bar[3], close: bar[4], change: bar[4] / prev - 1, volume: bar[5] });
	}
}
