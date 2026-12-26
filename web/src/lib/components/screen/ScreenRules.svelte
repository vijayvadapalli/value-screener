<!--
  The growth screen's rules in plain words, folded under a one-line summary; the numbers follow the panel's settings.
  US: cheap, growing, profitable, worth holding, clean books. India: Dr. Gupta's – in the index (mid cap), cheap,
  growing, promoters, worth holding – plus the quality check where the list sets it.
-->
<script lang="ts">
	import RichText from '../RichText.svelte';
	import { qualityOn, ruleValues } from '#lib/screen.ts';
	import type { ScreenState } from '#lib/screen-state.svelte.ts';

	let { screen }: { screen: ScreenState } = $props();

	const data = $derived(screen.data);
	const s = $derived(screen.settings);
	const v = $derived(ruleValues(s));
	const d = $derived(screen.defaults);
	const india = $derived(data.market === 'india');
	const halved = $derived(d.haircut === 0.5 ? 'half its past rate' : `${d.haircut} of its past rate`);
	const cap = $derived(`${(d.cap * 100).toFixed(0)}%`);

	// India only
	const noPromoterData = $derived(d.no_promoters);
	const quality = $derived(qualityOn(d));
	const debtLimit = $derived(d.de != null);
	const addedByHand = $derived(data.rows.some((r) => r.extra));
	const member = $derived(data.list_name.toLowerCase().replace(/ /g, '').includes('midcap') ? 'Mid cap' : 'In the index');
</script>

{#snippet n(key: string)}<b>{v[key]}</b>{/snippet}
{#snippet off(on: boolean)}{#if !on}&nbsp;– switched off below{/if}{/snippet}

<details class="rules">
	{#if india}
		<summary>
			The {data.rules_word} rules
			<small>
				· {data.list_name} · P/E ≤ {@render n('pe')} · EPS growth ≥ {@render n('growth')}
				{#if !noPromoterData}· promoters ≥ {@render n('promoters')}{/if}
				{#if quality}
					· ROE ≥ {@render n('roe')}{#if s.fin}&nbsp;(financials {@render n('roe_fin')}){/if}
					{#if debtLimit}· debt/equity ≤ {@render n('de')}{/if}
				{/if}
				· ≥ {@render n('ret')} a year over a {@render n('years')}-year hold
			</small>
		</summary>
		<ol>
			<li>
				<b>{member}.</b> A member of the {data.list_name}{#if addedByHand}&nbsp;– not one of the stocks added by hand{@render off(s.mid)}{/if}.
			</li>
			<li>
				<b>Cheap.</b> The P/E is {@render n('pe')} or less (the price less net cash, divided by the earnings per share the
				valuation uses).
			</li>
			<li>
				<b>Growing.</b> Earnings per share grew at least {@render n('growth')} a year over both the last 5 years and the
				last 3, with a profit in every one of those years.
			</li>
			{#if !noPromoterData}
				<li><b>Promoters.</b> Promoters hold at least {@render n('promoters')} of the shares{@render off(s.prule)}.</li>
			{/if}
			{#if quality}
				<li>
					<b>Quality.</b> Return on equity at least {@render n('roe')}{#if s.fin}&nbsp;– banks, NBFCs and insurers at
						least {@render n('roe_fin')}{/if}{#if debtLimit}, and borrowings no more than {@render n('de')} times
						equity{#if s.fin}&nbsp;(not for financials: lending is their business){/if}{/if} – from the latest yearly
					statements; ROE is the year's net profit over the average equity.
				</li>
			{/if}
			<li>
				<b>Worth holding.</b> At least {@render n('ret')} a year expected over a {@render n('years')}-year hold, if growth
				slows to {halved} (at most {cap}) and the shares are sold at {@render n('exit')} earnings. Dividends are not counted.
			</li>
		</ol>
	{:else}
		<summary>
			The five rules
			<small>
				· P/E ≤ {@render n('pe')} · EPS growth ≥ {@render n('growth')} · a profit every year · ≥ {@render n('ret')} a year
				over {@render n('years')} years · clean books
			</small>
		</summary>
		<ol>
			<li>
				<b>Cheap.</b> The P/E is {@render n('pe')} or less (the price less net cash, divided by the earnings per share the
				valuation uses).
			</li>
			<li>
				<b>Growing.</b> Earnings per share grew at least {@render n('growth')} a year over both the last 5 years and the
				last 3.
			</li>
			<li><b>Profitable every year.</b> No loss year in that window.</li>
			<li>
				<b>Worth holding.</b> At least {@render n('ret')} a year expected over a {@render n('years')}-year hold, if growth
				slows to {halved} (at most {cap}) and the shares are sold at {@render n('exit')} earnings. Dividends are not counted.
			</li>
			<li>
				<b>Clean books.</b> At least {((data.min_cash_conversion ?? 0) * 100).toFixed(0)}% of profit arrives as cash, no
				demerger or one-off history, no bad-loan warning, and up-to-date results.
			</li>
		</ol>
	{/if}
	<p class="notes">
		<b>Near miss</b> = one rule short: a P/E up to {@render n('near_pe')} with growth met, growth down to
		{@render n('near_growth')} with the P/E met, or only the return short. <RichText text={data.tail} />
	</p>
</details>

<style>
	details {
		margin: 8px 0;
	}

	summary {
		cursor: pointer;
		font-size: 14px;
		font-weight: 700;
		color: var(--blue);
	}

	summary small {
		font-weight: 400;
		color: var(--ink2);
		font-size: 12.5px;
	}

	ol {
		margin: 4px 0 8px;
		padding-left: 22px;
		max-width: 1000px;
	}

	li {
		margin: 3px 0;
	}
</style>
