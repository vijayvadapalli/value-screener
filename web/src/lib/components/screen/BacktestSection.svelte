<!--
  "How these rules did": the growth screen applied on past dates with only what was known then, the picks' returns
  against everything screened and the index, a chart of the earliest start, and each date's picks. With the panel's own
  settings the picks are redone in the browser (screen.ts backtestAll). html_report.backtest_html.
  India: returns with dividends; US: price only.
-->
<script lang="ts">
	import { day, num } from '#lib/format.ts';
	import type { BacktestPick as PanelPick } from '#lib/screen.ts';
	import type { ScreenState } from '#lib/screen-state.svelte.ts';
	import type { Backtest, BacktestPick } from '#lib/types.ts';
	import LineChart from '../LineChart.svelte';
	import Pct from '../Pct.svelte';
	import RichText from '../RichText.svelte';
	import TickerLink from '../TickerLink.svelte';

	let { screen, backtest }: { screen: ScreenState; backtest: Backtest } = $props();

	const us = $derived(!backtest.dividends);
	const what = $derived(us ? 'price only' : 'with dividends');
	const word = $derived(screen.data.rules_word);
	const r = $derived(backtest.rules as { max_pe: number; min_eps_cagr: number; min_return: number; years: number });
	const rules = $derived(
		`P/E ≤ ${r.max_pe}, EPS growth ≥ ${(r.min_eps_cagr * 100).toFixed(0)}% over 5 and 3 years, every year profitable, ` +
			`≥ ${(r.min_return * 100).toFixed(0)}% expected over the hold`
	);

	// One shape for a start date and its picks, whether from the page's data (the defaults) or redone in the browser.
	interface Pick {
		ticker: string;
		name: string;
		link: string | null;
		pe: number;
		last_fy: string;
		eps_cagr_5y: number | null;
		eps_cagr_3y: number | null;
		growth_years: number;
		expected_return: number | null;
		total_return: number | null; // with dividends (India) or price only (US)
		price_return: number | null; // India: price only
	}
	interface Start {
		start: string;
		years: number;
		screened: number;
		picks: Pick[];
		picks_return: number | null;
		all_return: number | null;
		all_median: number | null;
		index_return: number | null;
		best: { ticker: string; ret: number | null } | null;
		worst: { ticker: string; ret: number | null } | null;
		without: { n: number; ret: number | null } | null;
		note: string;
	}

	const fromPage = (p: BacktestPick): Pick => ({ ...p, total_return: us ? p.price_return : p.total_return });
	const fromPanel = (p: PanelPick): Pick => ({
		...p,
		name: backtest.panel?.names[p.ticker] ?? '',
		link: backtest.panel?.links[p.ticker] ?? null,
		growth_years: p.short_history ? (backtest.panel?.years ?? 5) - 1 : (backtest.panel?.years ?? 5)
	});

	const starts: Start[] = $derived(
		screen.same || !screen.backtestResults
			? backtest.starts.map((b) => ({
					...b,
					picks: b.picks.map(fromPage),
					without: b.without_quality_picks == null ? null : { n: b.without_quality_picks, ret: b.without_quality_return }
				}))
			: screen.backtestResults.map((b) => ({
					...b,
					picks: b.picks.map(fromPanel),
					best: b.best && { ticker: b.best.ticker, ret: b.best.total_return },
					worst: b.worst && { ticker: b.worst.ticker, ret: b.worst.total_return },
					without: b.without_quality && { n: b.without_quality.picks.length, ret: b.without_quality.picks_return }
				}))
	);

	const aYear = (x: number | null, years: number) =>
		x == null || years <= 0 || x <= -1 ? null : Math.pow(1 + x, 1 / years) - 1;

	const curve = $derived(backtest.curve);
</script>

{#snippet yearly(x: number | null, years: number)}
	{#if aYear(x, years) != null}<br /><small><Pct value={aYear(x, years)} digits={1} /> a year</small>{/if}
{/snippet}

<section id="backtest">
	<h2>How these rules did</h2>
	{#if screen.same}
		<p class="notes">
			<b>The {word} rules above, at their defaults,</b> applied on each past date{#if backtest.panel}&nbsp;– change them
				under <i>Change the rules</i> and every date is re-picked{/if}.
		</p>
	{:else}
		<p class="notes">
			<b>With your settings from the panel above:</b> the picks, their averages, best and worst are redone; all screened
			and the index stay as they are.{#if !us}&nbsp;The promoter rule applies only where the holding then is in the data
				(the files keep the last 8 quarters).{/if} The chart shows the default rules.
		</p>
	{/if}

	<div class="wrap">
		<table>
			<thead>
				<tr>
					<th>Since</th><th>Picks</th><th>Picks, {what}</th><th>All screened, {what} (mean · median)</th>
					<th>{backtest.index_name} (price only)</th><th>Best</th><th>Worst</th>
				</tr>
			</thead>
			<tbody>
				{#each starts as b (b.start)}
					<tr>
						<td><b>{day(b.start)}</b><br /><small>{b.years.toFixed(0)} years</small></td>
						<td>{b.picks.length} of {b.screened}</td>
						<td><Pct value={b.picks_return} />{@render yearly(b.picks_return, b.years)}</td>
						<td><Pct value={b.all_return} /> · median <Pct value={b.all_median} /></td>
						<td><Pct value={b.index_return} /></td>
						<td>{#if b.best}{b.best.ticker} <Pct value={b.best.ret} />{:else}–{/if}</td>
						<td>{#if b.worst && b.picks.length > 1}{b.worst.ticker} <Pct value={b.worst.ret} />{:else}–{/if}</td>
					</tr>
					{#if b.without}
						<tr class="without">
							<td><small>without the quality check</small></td>
							<td><small>{b.without.n} of {b.screened}</small></td>
							<td><small><Pct value={b.without.ret} /></small></td>
							<td colspan="4"></td>
						</tr>
					{/if}
				{/each}
			</tbody>
		</table>
	</div>

	{#each backtest.notes as note, i (i)}<p class="notes"><RichText text={note} /></p>{/each}
	{#if screen.same}
		{#each backtest.default_notes as note, i (i)}<p class="notes"><RichText text={note} /></p>{/each}
	{/if}

	{#if curve}
		<LineChart
			days={curve.days}
			baseline={1}
			label="Growth of 1 since {day(curve.start)}: {curve.n_picks ? 'picks, ' : ''}all screened and the {backtest.index_name}"
			series={[
				...(curve.n_picks ? [{ label: `Picks (${curve.n_picks})`, values: curve.picks, colour: 'var(--green)', width: 2.5 }] : []),
				{ label: `All screened (${curve.n_all})`, values: curve.all, colour: 'var(--blue)' },
				{ label: backtest.index_name, values: curve.index, colour: 'var(--muted)' }
			]}
		/>
	{/if}

	<p class="notes">
		<b>Survivorship bias:</b> today's members are the ones that did well enough to be in the index now, so every average
		here – picks and all screened alike – flatters; compare the picks with all screened rather than with the index. Past
		performance only, and a handful of picks is a small sample.
	</p>
	<details class="how">
		<summary>How the backtest was done</summary>
		{#if us}
			<p class="notes">
				<b>How it was done.</b> On each date: today's members (the index then is not in the data), each rebuilt exactly as
				filed by that day – only the SEC figures filed on or before it (later restatements ignored), the share count then,
				and the price then on the share basis of then (splits both ways) – and the same rules as the screen above: {rules}.
				Foreign filers are left out (their figures are today's). Returns to today: the picks equal-weighted, price only on
				both sides – the stored US prices carry no dividends (about 1.5% a year for the {backtest.index_name}).
			</p>
		{:else}
			<p class="notes">
				<b>How it was done.</b> On each date: today's members of the list (the index then is not in the data), the yearly
				EPS of the years whose results were out (60 days after March), the price that day, and the same rules as the screen
				above – {rules}. The latest yearly EPS stands in for the last twelve months, there is no net cash, and cash
				conversion and bad loans are not checked (not in the data then). Returns to today: the picks equal-weighted with
				dividends reinvested; the index is its price only (Yahoo has no total-return index; dividends add about 1–1.5% a
				year). Demergers are not adjusted in the prices (e.g. Tata Motors).
			</p>
		{/if}
	</details>

	{#each starts as b (b.start)}
		<details>
			<summary>
				Since {day(b.start)}:
				{#if b.picks.length}{b.picks.length} pick{b.picks.length > 1 ? 's' : ''}, <Pct value={b.picks_return} />
					{what}{:else}no picks{/if}
			</summary>
			<p class="small"><RichText text={b.note} /></p>
			{#if b.picks.length}
				<div class="wrap">
					<table>
						<thead>
							<tr>
								{#if us}
									<th>Pick</th><th>P/E then</th><th>EPS growth then (5 / 3 years)</th><th>Expected then</th>
									<th>Return, price only</th>
								{:else}
									<th>Pick</th><th>P/E then</th><th>EPS growth then</th><th>Expected then</th>
									<th>Return, with dividends</th><th>Price only</th>
								{/if}
							</tr>
						</thead>
						<tbody>
							{#each b.picks as p (p.ticker)}
								<tr>
									<td><TickerLink ticker={p.ticker} link={p.link} /><br /><small>{p.name}</small></td>
									<td>{num(p.pe, 1)}<br /><small>{us ? 'figures to' : 'FY to'} {p.last_fy}</small></td>
									<td>
										<Pct value={p.eps_cagr_5y} /> / <Pct value={p.eps_cagr_3y} />
										{#if !us}<br /><small>{p.growth_years} and 3 years</small>{/if}
									</td>
									<td><Pct value={p.expected_return} digits={1} /></td>
									<td><Pct value={p.total_return} />{@render yearly(p.total_return, b.years)}</td>
									{#if !us}<td><Pct value={p.price_return} /></td>{/if}
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			{:else}
				<p class="notes">No stock passed {screen.same ? 'the rules' : 'these settings'} on this date.</p>
			{/if}
		</details>
	{/each}
</section>

<style>
	.wrap {
		overflow-x: auto;
	}

	table {
		border-collapse: collapse;
		font-size: 13px;
		margin: 6px 0;
	}

	th {
		text-align: left;
		background: var(--soft);
		color: var(--ink2);
		font-size: 12px;
		font-weight: 600;
		padding: 7px 8px;
		border-bottom: 1px solid var(--ink2);
	}

	td {
		padding: 6px 8px;
		border-bottom: 1px solid var(--line);
		vertical-align: middle;
	}

	tr.without td {
		border-bottom-style: dashed;
	}

	details > summary {
		cursor: pointer;
		margin: 8px 0;
	}
</style>
