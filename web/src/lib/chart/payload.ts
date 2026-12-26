// The price chart's data (valuescreen/price_chart.payload, one file per company: <ticker>.chart.json) and the
// colours its key names. Kept apart from the drawing (price-chart.ts) so a page can use these without loading the
// charting library; that loads only when a chart scrolls into view.

/** One bar: [date, open, high, low, close, volume]; hourly bars carry seconds since 1970 instead of a date. */
export type Bar = [string | number, number, number, number, number, number];
export type Interval = 'H' | 'D' | 'W' | 'M';
export type Range = '6M' | '1Y' | '3Y' | '5Y' | '10Y' | 'Max';

export interface ChartLevel {
	price: number;
	kind: 'support' | 'resistance';
	touches: number;
}
export interface ChartTrend {
	kind: 'support' | 'resistance';
	from: [string, number];
	to: [string, number];
	touches: number;
	tentative: boolean;
}
export interface ValueLine {
	price: number;
	label: string;
	kind: string;
	color: string;
	solid: boolean;
}
export interface ChartMarker {
	date: string;
	kind: 'E' | 'D' | 'S' | string; // results, dividend, split
	text: string;
	position?: 'aboveBar' | 'belowBar';
	shape?: 'circle' | 'square' | 'arrowUp' | 'arrowDown';
	color?: string;
	label?: string;
}
export interface WatchedLevel {
	lo: number;
	hi: number;
	kind: 'support' | 'resistance';
	tf?: string;
}
export interface ChartPattern {
	kind: 'cup' | 'handle' | 'rim' | 'line' | string;
	side?: 'support' | 'resistance';
	tf: string;
	points: [string, number][];
}
export interface ChartSummary {
	last: number;
	date: string;
	sma20?: number | null;
	vs20?: number | null;
	sma50?: number | null;
	vs50?: number | null;
	sma200?: number | null;
	vs200?: number | null;
	rsi?: number | null;
	high52: number;
	low52: number;
}

/** valuescreen/price_chart.payload (and payload_monthly). */
export interface ChartPayload {
	symbol: string;
	currency: string;
	same_currency: boolean;
	D: Bar[];
	W: Bar[];
	M: Bar[];
	H?: Bar[];
	show_from: string;
	levels: ChartLevel[];
	trends: ChartTrend[];
	values: ValueLine[];
	markers: ChartMarker[];
	summary: ChartSummary;
	signal: string | null;
	action: string | null;
	watched: WatchedLevel[];
	watched_label: string;
	mode: 'public' | 'research';
	patterns: ChartPattern[];
	max_range?: boolean;
	monthly_only?: boolean;
	note?: string;
	open?: [Interval, Range];
}

export const SMA_COLOURS: Record<number, string> = { 20: '#a0aec0', 50: '#17895f', 200: '#9b2c2c' };
export const VALUE_LIGHT = '#2fa36b';
export const VALUE_DARK = '#0b5d3f';
/** The bar size each range opens with. */
export const RANGE_INTERVAL: Record<Range, Interval> = { '6M': 'D', '1Y': 'D', '3Y': 'W', '5Y': 'W', '10Y': 'M', Max: 'M' };
