import { describe, expect, it } from 'vitest';
import { gapColour, strongGap } from './heat.ts';

describe('the heatmap scale', () => {
	it('is white at the price, red below and green above, full colour at ±60%', () => {
		expect(gapColour(0)).toBe('rgb(247,247,245)');
		expect(gapColour(-0.6)).toBe('rgb(217,96,79)');
		expect(gapColour(0.6)).toBe('rgb(23,137,95)');
		expect(gapColour(2)).toBe(gapColour(0.6));
		expect(gapColour(null)).toBe('transparent');
	});
	it('puts white text on strong colours only', () => {
		expect(strongGap(0.5)).toBe(true);
		expect(strongGap(-0.43)).toBe(true);
		expect(strongGap(0.3)).toBe(false);
		expect(strongGap(null)).toBe(false);
	});
});
