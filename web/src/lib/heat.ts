// The heatmaps' colour scale, as the reports draw it (plot.GAP_CMAP): a value against today's price, red when below
// it, white near it, green above, full colour at ±60%.

const STOPS = ['#d9604f', '#f7e6e2', '#f7f7f5', '#dceee5', '#17895f'];
const hex = (h: string) => [1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16));

/** The cell colour for a gap (value ÷ price − 1); transparent when there is none. */
export function gapColour(gap: number | null | undefined): string {
	if (gap == null) return 'transparent';
	const t = (Math.max(-0.6, Math.min(0.6, gap)) + 0.6) / 1.2;
	const i = Math.min(Math.floor(t * 4), 3);
	const f = t * 4 - i;
	const [a, b] = [hex(STOPS[i]), hex(STOPS[i + 1])];
	return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * f)).join(',')})`;
}

/** Strong colours get white text. */
export const strongGap = (gap: number | null | undefined) => gap != null && Math.abs(gap) > 0.42;
