import { describe, expect, it } from 'vitest';
import { sortRows } from './sort';

const rows = [
	{ t: 'B', mos: 0.1 },
	{ t: 'A', mos: null },
	{ t: 'C', mos: -0.2 },
	{ t: 'D', mos: 0.3 }
];
const tickers = (rs: typeof rows) => rs.map((r) => r.t).join('');

describe('sortRows', () => {
	it('sorts numbers both ways with missing values last', () => {
		expect(tickers(sortRows(rows, (r) => r.mos, 'asc'))).toBe('CBDA');
		expect(tickers(sortRows(rows, (r) => r.mos, 'desc'))).toBe('DBCA');
	});
	it('sorts text naturally', () => {
		const names = [{ t: 'item10' }, { t: 'item2' }, { t: 'Item1' }];
		expect(sortRows(names, (r) => r.t, 'asc').map((r) => r.t)).toEqual(['Item1', 'item2', 'item10']);
	});
	it('keeps the original order for equal values', () => {
		const same = [{ t: 'x', v: 1 }, { t: 'y', v: 1 }, { t: 'z', v: 0 }];
		expect(sortRows(same, (r) => r.v, 'asc').map((r) => r.t)).toEqual(['z', 'x', 'y']);
	});
	it('does not change the rows it was given', () => {
		const copy = [...rows];
		sortRows(rows, (r) => r.mos, 'asc');
		expect(rows).toEqual(copy);
	});
});
