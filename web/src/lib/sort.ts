// Sorting table rows on one column. Missing values always go last, whichever way the column is sorted, so the
// figures you are comparing stay at the top.

export type SortValue = number | string | boolean | null | undefined;
export type Direction = 'asc' | 'desc';

/** A column of a SortableTable. */
export interface Column<Row> {
	label: string;
	sub?: string; // a second, smaller line under the label
	title?: string; // the heading's tooltip: what the column means
	sort?: (row: Row) => SortValue; // leave out for a column you cannot sort on
	align?: 'left' | 'right' | 'center';
}

export function compare(a: SortValue, b: SortValue, direction: Direction): number {
	const missingA = a == null || a === '';
	const missingB = b == null || b === '';
	if (missingA || missingB) return missingA === missingB ? 0 : missingA ? 1 : -1;
	const order =
		typeof a === 'string' && typeof b === 'string'
			? a.localeCompare(b, 'en', { numeric: true, sensitivity: 'base' })
			: Number(a) - Number(b);
	return direction === 'asc' ? order : -order;
}

/** A sorted copy of `rows`; equal values keep their original order. */
export function sortRows<T>(rows: T[], value: (row: T) => SortValue, direction: Direction): T[] {
	return rows
		.map((row, i) => ({ row, i }))
		.sort((x, y) => compare(value(x.row), value(y.row), direction) || x.i - y.i)
		.map((x) => x.row);
}

/** Signals and grades sort in their own order, not alphabetically. */
export const SIGNAL_ORDER: Record<string, number> = { green: 0, blue: 1, red: 2, grey: 3 };
export const GRADE_ORDER: Record<string, number> = { A: 0, B: 1, C: 2, D: 3, 'n/m': 4 };
