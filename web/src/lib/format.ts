// Number and date formatting – the same output as the Python reports (valuescreen/style.py, fmt.py), so a figure reads
// the same wherever it appears. Every function shows "–" for a missing value.

const MINUS = '−'; // the typographic minus, as the reports use
const DASH = '–';

const CURRENCY_SYMBOL: Record<string, string> = {
	USD: '$', CAD: 'C$', AUD: 'A$', EUR: '€', GBP: '£', INR: '₹', TWD: 'NT$', HKD: 'HK$', KZT: '₸'
};

type Maybe = number | null | undefined;

function grouped(x: number, digits: number): string {
	return x.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

/** 0.123 → "+12%"; signed = false → "12%". Below −200% the reports stop counting: "< −200%". */
export function pct(x: Maybe, digits = 0, signed = true): string {
	if (x == null) return DASH;
	if (x < -2) return `< ${MINUS}200%`;
	const v = (x * 100).toFixed(digits);
	const text = signed && x >= 0 ? `+${v}%` : `${v}%`;
	return text.replace('-', MINUS);
}

/** $1,234.56 · C$12.30 · pence for GBP prices below £100 (LSE quotes) · no decimals from 10,000 up. */
export function money(x: Maybe, ccy = 'USD', digits = 2): string {
	if (x == null) return DASH;
	if (ccy === 'GBP' && Math.abs(x) < 100) return `${grouped(x * 100, 0)}p`;
	const symbol = CURRENCY_SYMBOL[ccy] ?? `${ccy} `;
	const sign = x < 0 ? MINUS : '';
	return `${sign}${symbol}${grouped(Math.abs(x), Math.abs(x) < 10000 ? digits : 0)}`;
}

/** A plain number with thousands separators: 1234.5 → "1,234.5". */
export function num(x: Maybe, digits = 1): string {
	if (x == null) return DASH;
	return (x < 0 ? MINUS : '') + grouped(Math.abs(x), digits);
}

/** 15.2 → "15.2x". */
export function times(x: Maybe, digits = 1): string {
	return x == null ? DASH : `${num(x, digits)}x`;
}

/** Market value in US$ billions: "$1,234bn" from 10bn up, "$4.5bn" below; `digits` fixes the decimals ("$19.1bn"). */
export function billions(x: Maybe, digits?: number): string {
	if (x == null) return DASH;
	return `$${grouped(x, digits ?? (x >= 10 ? 0 : 1))}bn`;
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** "2026-12-24" → "24 Dec 2026"; text that is not an ISO date is returned as it is. */
export function day(iso: string | null | undefined): string {
	if (!iso) return DASH;
	const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
	return m ? `${Number(m[3])} ${MONTHS[Number(m[2]) - 1]} ${m[1]}` : iso;
}

/** Reported sales or profit: crore as it is ("₹1,234 cr"), otherwise millions ("$1,941m"), billions from 10bn ("$12.3bn"). */
export function amount(x: Maybe, ccy: string, unit: 'cr' | 'm' | string): string {
	if (x == null) return DASH;
	const cash = (v: number, digits: number) => `${v < 0 ? MINUS : ''}${CURRENCY_SYMBOL[ccy] ?? `${ccy} `}${grouped(Math.abs(v), digits)}`;
	if (unit === 'cr') return `${cash(x, 0)} cr`;
	const millions = x / 1e6;
	return Math.abs(millions) >= 10000 ? `${cash(millions / 1000, 1)}bn` : `${cash(millions, 0)}m`;
}
