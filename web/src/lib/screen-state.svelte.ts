// The growth screen's live state, shared by the pieces of a page that show it: the answer box, the screen (rules,
// panel, tables) and the backtest. The panel changes `settings`; everything else follows.
//
//   const screen = new ScreenState(page.screen, page.backtest);
//   <ScreenAnswer {screen} />  <GrowthScreenSection {screen} />  <BacktestSection {screen} … />

import {
	backtestAll,
	funnel,
	readSettings,
	sameAsDefaults,
	screenAll,
	writeSettings,
	type BacktestResult,
	type Judged,
	type Settings
} from './screen.ts';
import type { Backtest, FunnelStep, GrowthScreen } from './types.ts';

export class ScreenState {
	/** The screen as Python wrote it: every row, the default rules. */
	readonly data: GrowthScreen;
	readonly backtest: Backtest | null;
	readonly defaults: Settings;
	/** The panel's current rules. */
	settings: Settings;

	/** Still the page's own rules? */
	readonly same: boolean;
	/** Every stock in the screen's universe, judged with the current settings, best first. */
	readonly judged: Judged[];
	readonly shortlist: Judged[];
	readonly near: Judged[];
	readonly funnel: FunnelStep[];
	/** The backtest re-picked with the current settings (null without the panel's data). */
	readonly backtestResults: BacktestResult[] | null;

	constructor(data: GrowthScreen, backtest: Backtest | null) {
		this.data = data;
		this.backtest = backtest;
		this.defaults = data.panel_rules;
		this.settings = $state({ ...data.panel_rules });
		this.same = $derived(sameAsDefaults(this.settings, this.defaults));
		this.judged = $derived(screenAll(this.data.rows, this.settings));
		this.shortlist = $derived(this.judged.filter((r) => r.tier === 'shortlist'));
		this.near = $derived(this.judged.filter((r) => r.tier === 'near miss'));
		this.funnel = $derived(funnel(this.data.rows, this.settings));
		this.backtestResults = $derived(this.backtest?.panel ? backtestAll(this.backtest.panel, this.settings) : null);
	}

	reset() {
		this.settings = { ...this.defaults };
	}

	/** Settings from a shared link (?pe=20&growth=15). A list with no promoter data never turns that rule on. */
	readAddress(search: string) {
		const s = readSettings(search, this.defaults);
		this.settings = this.defaults.no_promoters ? { ...s, prule: false } : s;
	}

	/** The address for the current settings: '' at the defaults. */
	address(): string {
		return writeSettings(this.settings, this.defaults);
	}
}
