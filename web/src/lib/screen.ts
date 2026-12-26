// The growth screen's settings panel: the screen judged again in the browser for the rules you set with the sliders –
// exactly as valuescreen/growth_screen.py does (expected_return, judge) – plus the backtest re-picked on every past
// date (valuescreen/backtest.py). Pure functions only; the page draws the results.
//
// tests/test_screen_panel.py runs these against Python for hundreds of random companies and settings.
//
// Wording such as "ROE 12% (< 15%)" is built here with toFixed, character for character as Python writes it.

import type {
	BacktestPanel,
	BacktestPanelRow,
	FunnelStep,
	PanelRules,
	ScreenRow,
	Tier
} from './types.ts';

/** The panel's current rules: the page's starting rules with the sliders and switches applied. */
export type Settings = PanelRules;

/** The three checks a stock is scored on; a near miss falls short on one. */
export type Check = 'pe' | 'growth' | 'return';

/** What judge() needs of a stock – a screen row today, or a backtest row on a past date. */
export interface Judgeable {
	price: number;
	eps: number | null;
	nc: number | null; // net cash per share
	pe: number | null;
	eps_cagr_5y: number | null;
	eps_cagr_3y: number | null;
	every_year_positive: boolean;
	guards: string[]; // reasons it is out before the rules (weak cash conversion, one-offs, …)
	promoters: number | null;
	state_owned: boolean;
	financial: boolean;
	roe: number | null;
	de: number | null;
}

export interface Verdict {
	tier: Tier;
	missed: Check[];
	guards: string[];
	expected_return: number | null;
	assumed_growth: number | null;
	growth: number | null; // the lower of 5- and 3-year EPS growth
	checks: Record<Check, boolean>;
}

/** A screen row with the verdict for the current settings in place of the server's. */
export type Judged = ScreenRow & Verdict;

// ------------------------------------------------------------------------------------------------ judging one stock

/** Is the quality check on? (growth_screen.quality_on) */
export function qualityOn(s: Settings): boolean {
	return (s.roe || 0) > 0 || (s.roe_fin || 0) > 0 || s.de != null;
}

/** The quality check's guards: ROE (financials their own bar when treated separately) and debt to equity. */
export function qualityGuards(r: Judgeable, s: Settings): string[] {
	if (!qualityOn(s)) return [];
	const fin = s.fin && r.financial;
	const need = fin ? s.roe_fin || 0 : s.roe || 0;
	const out: string[] = [];
	if (need > 0 && (r.roe == null || r.roe < need))
		out.push(r.roe == null ? 'no ROE figures' : `ROE ${(r.roe * 100).toFixed(0)}% (< ${(need * 100).toFixed(0)}%)`);
	if (s.de != null && !fin) {
		if (r.de == null) out.push('no debt figures');
		else if (r.de > s.de) out.push(`debt/equity ${r.de.toFixed(1)} (> ${s.de.toFixed(1)})`);
	}
	return out;
}

const NO_QUALITY = { roe: 0, roe_fin: 0, de: null };

/**
 * The return a year from buying at `price` and selling after `years` at the exit P/E, with past growth halved (at most
 * the cap): [return, the growth assumed]. growth_screen.expected_return.
 */
export function expectedReturn(
	eps: number | null,
	nc: number | null,
	price: number,
	growth: number | null,
	s: Pick<Settings, 'haircut' | 'cap' | 'years' | 'exit'>
): [number | null, number | null] {
	if (eps == null || eps <= 0 || growth == null || !price) return [null, null];
	const assumed = Math.min(Math.max(growth, 0) * s.haircut, s.cap);
	const future = eps * Math.pow(1 + assumed, s.years) * s.exit + (nc || 0);
	return [future > 0 ? Math.pow(future / price, 1 / s.years) - 1 : null, assumed];
}

/** The near-miss bounds: as configured at the default rules, moved with the rules otherwise. */
export function nearBounds(s: Settings): { pe: number; growth: number } {
	return {
		pe: s.pe === s.pe0 ? s.near_pe : s.pe + (s.near_pe - s.pe0),
		growth: s.growth === s.growth0 ? s.near_growth : s.growth - (s.growth0 - s.near_growth)
	};
}

/** growth_screen.judge, plus the panel's own rules (promoters, government-owned). */
export function judge(r: Judgeable, s: Settings): Verdict {
	const growth = r.eps_cagr_5y != null && r.eps_cagr_3y != null ? Math.min(r.eps_cagr_5y, r.eps_cagr_3y) : null;
	const [ret, assumed] = expectedReturn(r.eps, r.nc, r.price, growth, s);
	const guards = [...r.guards, ...qualityGuards(r, s)];
	if (s.prule && (r.promoters == null || r.promoters < s.promoters))
		guards.push(
			r.promoters == null
				? 'no promoter holding'
				: `promoters ${(r.promoters * 100).toFixed(0)}% (< ${(s.promoters * 100).toFixed(0)}%)`
		);
	if (s.psu && r.state_owned) guards.push('government-owned');
	const checks: Record<Check, boolean> = {
		pe: r.pe != null && r.pe <= s.pe,
		growth: r.every_year_positive && growth != null && growth >= s.growth,
		return: ret != null && ret >= s.ret
	};
	const missed = (Object.keys(checks) as Check[]).filter((k) => !checks[k]);
	const near = nearBounds(s);
	const nearPe = r.pe != null && r.pe <= near.pe;
	const nearGrowth = r.every_year_positive && growth != null && growth >= near.growth;
	let tier: Tier = '';
	if (guards.length) tier = '';
	else if (!missed.length) tier = 'shortlist';
	else if ((checks.pe && checks.growth) || (checks.growth && nearPe) || (checks.pe && nearGrowth)) tier = 'near miss';
	return { tier, missed, guards, expected_return: ret, assumed_growth: assumed, growth, checks };
}

// ------------------------------------------------------------------------------------------------ the whole screen

/** The switches that leave stocks out of the screen altogether: the ones added by hand, and cyclicals. */
export function inUniverse(r: Pick<ScreenRow, 'extra' | 'cyclical'>, s: Settings): boolean {
	return !(s.mid && r.extra) && !(s.cyc && r.cyclical);
}

const TIER_ORDER: Record<Tier, number> = { shortlist: 0, 'near miss': 1, '': 2 };

/** Every row judged, best first: shortlist, near misses, then by expected return (growth_screen.sort_key). */
export function screenAll(rows: ScreenRow[], s: Settings): Judged[] {
	return rows
		.filter((r) => inUniverse(r, s))
		.map((r) => ({ ...r, ...judge(r, s) }))
		.sort(
			(a, b) =>
				TIER_ORDER[a.tier] - TIER_ORDER[b.tier] ||
				(b.expected_return ?? -9) - (a.expected_return ?? -9)
		);
}

/** How many survive each rule in turn: start → clean books → growth → P/E → return (→ quality, promoters, …). */
export function funnel(rows: ScreenRow[], s: Settings): FunnelStep[] {
	let left = rows.filter((r) => inUniverse(r, s));
	const steps: FunnelStep[] = [{ label: 'Start', n: left.length }];
	const plain = { ...s, prule: false, psu: false, ...NO_QUALITY };
	const verdicts = new Map(left.map((r) => [r.ticker, judge(r, plain)]));
	const keep = (label: string, test: (r: ScreenRow) => boolean) => {
		left = left.filter(test);
		steps.push({ label, n: left.length });
	};
	keep('after guards', (r) => !verdicts.get(r.ticker)!.guards.length);
	keep('+ growth', (r) => verdicts.get(r.ticker)!.checks.growth);
	keep('+ P/E', (r) => verdicts.get(r.ticker)!.checks.pe);
	keep('+ 5-yr return', (r) => verdicts.get(r.ticker)!.checks.return);
	if (qualityOn(s)) keep('+ quality', (r) => !qualityGuards(r, s).length);
	// India only, and only when switched on: US companies have no promoter group or government-owned rule
	if (s.market !== 'us' && s.prule) keep('+ promoters', (r) => r.promoters != null && r.promoters >= s.promoters);
	if (s.market !== 'us' && s.psu) keep('+ government-owned rule', (r) => !r.state_owned);
	return steps;
}

/** What each funnel step means, for the sentence under the panel (site/parts.py FUNNEL_WORDS). */
export const FUNNEL_WORDS: Record<string, string> = {
	'after guards': 'have clean books and a profit every year',
	'+ growth': 'grew fast enough',
	'+ P/E': 'are cheap enough',
	'+ 5-yr return': 'promise enough return',
	'+ quality': 'pass the quality check',
	'+ promoters': 'have enough promoter holding',
	'+ government-owned rule': 'are not government-owned'
};

/** What a near miss falls short on, with its figure: "P/E 17.2", "growth 18%", "return 9% a year". */
export function shortOf(r: Pick<Verdict, 'missed' | 'growth' | 'expected_return'> & { pe: number | null }): string {
	return r.missed
		.map((m) =>
			m === 'pe'
				? r.pe == null ? 'no P/E' : `P/E ${r.pe.toFixed(1)}`
				: m === 'growth'
					? r.growth == null ? 'growth unknown' : `growth ${(r.growth * 100).toFixed(0)}%`
					: r.expected_return == null ? 'no return' : `return ${(r.expected_return * 100).toFixed(0)}% a year`
		)
		.join(', ');
}

/** Who the switches leave out, for the screen's heading: "2 added by hand and 5 cyclicals", or "". */
export function leftOut(rows: ScreenRow[], s: Settings): string {
	const extra = rows.filter((r) => s.mid && r.extra).length;
	const cyc = rows.filter((r) => !(s.mid && r.extra) && s.cyc && r.cyclical).length;
	const parts = [...(extra ? [`${extra} added by hand`] : []), ...(cyc ? [`${cyc} cyclical${cyc > 1 ? 's' : ''}`] : [])];
	return parts.join(' and ');
}

// ------------------------------------------------------------------------------------------------ the backtest

export interface BacktestPick extends BacktestPanelRow {
	expected_return: number | null; // expected then, with these settings
}

export interface BacktestResult {
	start: string;
	years: number;
	picks: BacktestPick[];
	picks_return: number | null;
	without_quality: { picks: BacktestPick[]; picks_return: number | null } | null; // with the quality check on
	screened: number;
	all_return: number | null;
	all_median: number | null;
	index_return: number | null;
	best: BacktestPick | null;
	worst: BacktestPick | null;
	note: string;
}

function mean(xs: (number | null)[]): number | null {
	const v = xs.filter((x): x is number => x != null);
	return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
}

/**
 * The backtest with the panel's settings (backtest.py): on each start date the stocks that could pass are judged again –
 * stocks one year short of 5-year history hold a year less – and the picks' average, best and worst redone. All screened
 * (less the cyclicals if excluded) and the index do not depend on the rules. The promoter rule applies only where the
 * holding then is known: an unknown holding is no reason to leave a stock out years ago. With the quality check on, the
 * picks without it come too, so the page can show what it changes.
 */
export function backtestAll(bt: BacktestPanel, s: Settings): BacktestResult[] {
	const pick = (rows: BacktestPanelRow[], st: Settings): BacktestPick[] =>
		rows
			.filter((r) => !(st.cyc && r.cyclical))
			.map((r) => {
				const verdict = judge(
					{ ...r, every_year_positive: true, guards: [] },
					{ ...st, prule: st.prule && r.promoters != null, ...(r.short_history ? { years: st.years - 1 } : {}) }
				);
				return { ...r, tier: verdict.tier, expected_return: verdict.expected_return };
			})
			.filter((r) => r.tier === 'shortlist')
			.sort((a, b) => (b.total_return ?? -9) - (a.total_return ?? -9))
			.map(({ tier: _tier, ...r }) => r);
	return bt.starts.map((b) => {
		const picks = pick(b.rows, s);
		const noQuality = qualityOn(s) ? pick(b.rows, { ...s, ...NO_QUALITY }) : null;
		return {
			start: b.start,
			years: b.years,
			picks,
			picks_return: mean(picks.map((r) => r.total_return)),
			without_quality: noQuality ? { picks: noQuality, picks_return: mean(noQuality.map((r) => r.total_return)) } : null,
			screened: s.cyc ? b.screened_no_cyclicals : b.screened,
			all_return: s.cyc ? b.all_return_no_cyclicals : b.all_return,
			all_median: s.cyc ? b.all_median_no_cyclicals : b.all_median,
			index_return: b.index_return,
			best: picks[0] ?? null,
			worst: picks.length > 1 ? picks[picks.length - 1] : null,
			note: b.note
		};
	});
}

// ------------------------------------------------------------------------------------------------ the address

/** The settings a link can carry: ?pe=20&growth=15#screen. Percentages are written as percent. */
export const SETTING_KEYS = [
	'pe', 'growth', 'ret', 'years', 'exit', 'promoters', 'roe', 'roe_fin', 'de',
	'prule', 'fin', 'psu', 'mid', 'cyc', 'all'
] as const;
export type SettingKey = (typeof SETTING_KEYS)[number];
export const PERCENT_KEYS = new Set<SettingKey>(['growth', 'ret', 'promoters', 'roe', 'roe_fin']);
export const SWITCH_KEYS = new Set<SettingKey>(['prule', 'fin', 'psu', 'mid', 'cyc', 'all']);

type Values = Record<SettingKey, number | boolean | null>;

/** The settings in a page's address, over the defaults; numbers are kept within the sliders' range. */
export function readSettings(search: string, defaults: Settings): Settings {
	const s = { ...defaults } as Settings & Values;
	const q = new URLSearchParams(search);
	for (const k of SETTING_KEYS) {
		const v = q.get(k);
		if (v === null) continue;
		if (SWITCH_KEYS.has(k)) (s as Values)[k] = v === '1';
		else if (v !== '' && !isNaN(+v)) {
			const x = PERCENT_KEYS.has(k) ? +v / 100 : +v;
			const bounds = defaults.bounds[k];
			(s as Values)[k] = bounds ? Math.min(Math.max(x, bounds[0]), bounds[1]) : x;
		}
	}
	return s;
}

/** The address for `s`: only what differs from the defaults, so the defaults leave it clean. */
export function writeSettings(s: Settings, defaults: Settings): string {
	const q = new URLSearchParams();
	const now = s as Settings & Values;
	const was = defaults as Settings & Values;
	for (const k of SETTING_KEYS) {
		if (now[k] === was[k]) continue;
		const v = now[k];
		q.set(k, SWITCH_KEYS.has(k) ? (v ? '1' : '0') : String(PERCENT_KEYS.has(k) ? +((v as number) * 100).toFixed(4) : v));
	}
	return q.toString();
}

/** Are these the page's own rules? Then it shows what the server worked out, unchanged. */
export function sameAsDefaults(s: Settings, defaults: Settings): boolean {
	const now = s as Settings & Values;
	const was = defaults as Settings & Values;
	return SETTING_KEYS.every((k) => now[k] === was[k]);
}

// ------------------------------------------------------------------------------------------------ the rules, as words

/** The current settings as the rules write them: P/E "18", growth "15%", exit "15x" … */
export function ruleValues(s: Settings): Record<string, string> {
	const near = nearBounds(s);
	const percent = (x: number) => `${+(x * 100).toFixed(1)}%`;
	return {
		pe: `${+s.pe.toFixed(2)}`,
		growth: percent(s.growth),
		ret: percent(s.ret),
		years: `${s.years}`,
		exit: `${s.exit}x`,
		promoters: percent(s.promoters),
		roe: percent(s.roe || 0),
		roe_fin: percent(s.roe_fin || 0),
		de: (s.de || 0).toFixed(1),
		near_pe: `${+near.pe.toFixed(2)}`,
		near_growth: percent(near.growth)
	};
}

/** The panel's sliders: setting, label, step (in the units shown – percentages in %). */
export const SLIDERS: { key: SettingKey; label: string; step: number }[] = [
	{ key: 'pe', label: 'Max P/E', step: 0.5 },
	{ key: 'growth', label: 'Min EPS growth', step: 1 },
	{ key: 'ret', label: 'Min 5-yr return', step: 0.5 },
	{ key: 'years', label: 'Holding years', step: 1 },
	{ key: 'exit', label: 'Exit multiple', step: 1 },
	{ key: 'promoters', label: 'Min promoters', step: 1 },
	{ key: 'roe', label: 'Min ROE', step: 1 },
	{ key: 'roe_fin', label: 'Min ROE, financials', step: 1 },
	{ key: 'de', label: 'Max debt-to-equity', step: 0.1 }
];
export const QUALITY_SLIDERS = new Set<SettingKey>(['roe', 'roe_fin', 'de']);
