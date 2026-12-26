// Levels and gaps in the private research report, written as the capture writes them (valuescreen/research.py fmt):
// a ratio to 3 significant figures (0.0213), a price to 2 decimals, from 1,000 up in whole numbers; a zone as lo–hi.

import { pct } from './format.ts';
import type { ResearchLevel, ResearchRule } from './types.ts';

const DASH = '–';

function one(v: number): string {
	if (Math.abs(v) < 1) return String(Number(v.toPrecision(3)));
	const digits = v < 1000 ? 2 : 0;
	return v.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

/** 2400 → "2,400"; (48, 50) → "48.00–50.00"; 0.02134 → "0.0213". */
export function level(lo: number, hi: number = lo): string {
	return Math.abs(hi - lo) < 1e-9 ? one(lo) : `${one(lo)}–${one(hi)}`;
}

/** How far the price is from a level: "in zone" inside it, otherwise a signed percentage. */
export function gap(g: number | null): string {
	if (g == null) return DASH;
	return g === 0 ? 'in zone' : pct(g, 1);
}

const TIMEFRAME: Record<string, string> = { D: 'daily', W: 'weekly', M: 'monthly' };

/** "daily: 100.00, 95.00 · monthly: 60.00–70.00", in the order daily, weekly, monthly; "–" when there are none. */
export function levels(list: ResearchLevel[]): string {
	const parts = ['D', 'W', 'M']
		.map((tf) => [tf, list.filter((x) => x.tf === tf)] as const)
		.filter(([, here]) => here.length)
		.map(([tf, here]) => `${TIMEFRAME[tf]}: ${here.map((x) => level(x.lo, x.hi)).join(', ')}`);
	return parts.join(' · ') || DASH;
}

/** "below 2,400–2,450" – a rule's trigger. */
export function trigger(rule: ResearchRule): string {
	return `${rule.when} ${level(rule.lo, rule.hi)}`;
}
