import { describe, expect, it } from 'vitest';
import { gap, level, levels, trigger } from './research.ts';
import type { ResearchRule } from './types.ts';

describe('research levels, written as the capture writes them', () => {
	it('writes prices, big numbers, ratios and zones', () => {
		expect(level(48.41)).toBe('48.41');
		expect(level(2400)).toBe('2,400');
		expect(level(0.021345)).toBe('0.0213');
		expect(level(48, 50)).toBe('48.00–50.00');
	});

	it('writes a gap, or "in zone" inside one', () => {
		expect(gap(0)).toBe('in zone');
		expect(gap(0.0123)).toBe('+1.2%');
		expect(gap(-0.05)).toBe('−5.0%');
		expect(gap(null)).toBe('–');
	});

	it('lists levels daily first, then weekly and monthly', () => {
		const text = levels([
			{ lo: 60, hi: 70, tf: 'M' },
			{ lo: 100, hi: 100, tf: 'D' },
			{ lo: 95, hi: 95, tf: 'D' }
		]);
		expect(text).toBe('daily: 100.00, 95.00 · monthly: 60.00–70.00');
		expect(levels([])).toBe('–');
	});

	it("writes a rule's trigger", () => {
		const rule = { when: 'below', lo: 2400, hi: 2450 } as ResearchRule;
		expect(trigger(rule)).toBe('below 2,400–2,450');
	});
});
