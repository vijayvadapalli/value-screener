import { describe, expect, it } from 'vitest';
import { parse, plain } from './richtext';

describe('rich text', () => {
	it('splits bold pieces and lines', () => {
		expect(parse('At **$12** a share\nnext')).toEqual([
			[
				{ text: 'At ', bold: false },
				{ text: '$12', bold: true },
				{ text: ' a share', bold: false }
			],
			[{ text: 'next', bold: false }]
		]);
	});
	it('keeps anything that looks like HTML as plain text', () => {
		expect(parse('<b>not bold</b>')).toEqual([[{ text: '<b>not bold</b>', bold: false }]]);
	});
	it('handles empty text', () => {
		expect(parse('')).toEqual([]);
		expect(parse(null)).toEqual([]);
	});
	it('plain drops the marks', () => expect(plain('**Buy** now')).toBe('Buy now'));
});
