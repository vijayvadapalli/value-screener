// The app must print figures exactly as the Python reports do (valuescreen/style.py, fmt.py).
import { describe, expect, it } from 'vitest';
import { amount, billions, day, money, num, pct, times } from './format';

describe('pct', () => {
	it('signs and rounds like the reports', () => {
		expect(pct(0.123)).toBe('+12%');
		expect(pct(-0.123)).toBe('−12%');
		expect(pct(0.1234, 1)).toBe('+12.3%');
		expect(pct(0.5, 0, false)).toBe('50%');
	});
	it('stops counting below −200%', () => expect(pct(-2.5)).toBe('< −200%'));
	it('shows a dash for a missing figure', () => expect(pct(null)).toBe('–'));
});

describe('money', () => {
	it('uses the currency symbol and thousands separators', () => {
		expect(money(1234.5)).toBe('$1,234.50');
		expect(money(12.3, 'CAD')).toBe('C$12.30');
		expect(money(-5, 'USD')).toBe('−$5.00');
		expect(money(7, 'XYZ')).toBe('XYZ 7.00');
	});
	it('drops the decimals from 10,000 up', () => expect(money(25000.4, 'INR')).toBe('₹25,000'));
	it('shows LSE quotes below £100 in pence', () => expect(money(5.34, 'GBP')).toBe('534p'));
	it('shows a dash for a missing figure', () => expect(money(undefined)).toBe('–'));
});

describe('the other formats', () => {
	it('num, times and billions', () => {
		expect(num(1234.56)).toBe('1,234.6');
		expect(num(-3, 0)).toBe('−3');
		expect(times(15.25)).toBe('15.3x');
		expect(billions(1234.4)).toBe('$1,234bn');
		expect(billions(4.56)).toBe('$4.6bn');
	});
	it('day turns ISO dates into the reports’ form', () => {
		expect(day('2026-12-04')).toBe('4 Dec 2026');
		expect(day('24 Dec')).toBe('24 Dec');
		expect(day(null)).toBe('–');
	});
});

describe('amount', () => {
	it('shows crore as it is and the rest in millions, billions from 10bn', () => {
		expect(amount(1234, 'INR', 'cr')).toBe('₹1,234 cr');
		expect(amount(1_941_000_000, 'USD', 'm')).toBe('$1,941m');
		expect(amount(12_300_000_000, 'USD', 'm')).toBe('$12.3bn');
		expect(amount(-50_000_000, 'GBP', 'm')).toBe('−£50m');
		expect(amount(null, 'USD', 'm')).toBe('–');
	});
});
