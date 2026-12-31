<!--
  The top of the home page: what changed in the last week across every list (signal changes and zone alerts), the
  names at or near their buy levels today, and results that are out or due. Data: web/data/changes.json
  (valuescreen/site/changes.py), rewritten after every list run.
  <WhatChanged page={data.changes} />
-->
<script lang="ts">
	import { day, money, pct } from '#lib/format.ts';
	import type { ChangesPage, NearBuy, Signal } from '#lib/types.ts';

	let { page }: { page: ChangesPage } = $props();

	const WORD: Record<Signal, string> = { green: 'buy', blue: 'watch', red: 'expensive', grey: 'no value' };
	const SHOWN = 4; // names per list before "and N more" – core and the watchlist show all

	// near_buy comes ordered by list (core first); group it, keeping that order
	let groups = $derived.by(() => {
		const out: { title: string; href: string; all: boolean; rows: NearBuy[] }[] = [];
		for (const n of page.near_buy) {
			let g = out.at(-1);
			if (!g || g.title !== n.list_title) {
				const all = n.list_title === 'Core' || n.list_title === 'Watchlist';
				g = { title: n.list_title, href: '/' + n.link.split('/')[1], all, rows: [] };
				out.push(g);
			}
			g.rows.push(n);
		}
		return out;
	});

	function where(n: NearBuy): string {
		if (n.status === 'held') return `held at watch – ${n.caps.join(', ') || 'capped'}`;
		if (n.gap === null) return n.action;
		return n.gap <= 0 ? `${pct(-n.gap, 0, false)} below the buy level` : `${pct(n.gap, 0, false)} above the buy level`;
	}
</script>

<section class="changes" aria-labelledby="changes-title">
	<h2 id="changes-title">What changed <span>· {day(page.since)} to {day(page.as_of)}</span></h2>
	<div class="cols">
		<div>
			<h3>Signals and alerts</h3>
			{#if page.events.length}
				<ul>
					{#each page.events as e (e.date + e.ticker)}
						<li>
							<span class="when">{day(e.date)}</span>
							<a href={e.link} title={e.name}><b>{e.display_ticker}</b></a>
							{#if e.before && e.after}
								<span class="sig {e.before}">{WORD[e.before]}</span> →
								<span class="sig {e.after}">{WORD[e.after]}</span>
							{/if}
							{#if e.text}<span class="text tone-{e.tone}">{e.text}</span>{/if}
						</li>
					{/each}
				</ul>
			{:else}
				<p class="none">No signal changed in the last {page.window_days} days.</p>
			{/if}
		</div>

		<div>
			<h3>At or near the buy level</h3>
			{#each groups as g (g.title)}
				<h4><a href={g.href}>{g.title}</a></h4>
				<ul>
					{#each g.all ? g.rows : g.rows.slice(0, SHOWN) as n (n.ticker)}
						<li>
							<span class="sig {n.status === 'green' ? 'green' : 'blue'}">{n.status === 'green' ? 'buy' : n.status}</span>
							<a href={n.link} title={n.name}><b>{n.display_ticker}</b></a>
							<span class="price">{money(n.price, n.price_ccy)}</span>
							<span class="text">{where(n)}</span>
						</li>
					{/each}
				</ul>
				{#if !g.all && g.rows.length > SHOWN}
					<a class="more" href={g.href}>and {g.rows.length - SHOWN} more in {g.title}</a>
				{/if}
			{:else}
				<p class="none">Nothing within 5% of its buy level.</p>
			{/each}
		</div>

		<div>
			<h3>Results</h3>
			{#if page.results.length}
				<ul>
					{#each page.results as r (r.ticker)}
						<li class={{ overdue: r.overdue }}>
							<span class="when">{day(r.date)}</span>
							<a href={r.link} title={r.name}><b>{r.display_ticker}</b></a>
							<span class="text">{r.overdue ? 'out or due – not read into the file yet' : 'due'}</span>
						</li>
					{/each}
				</ul>
			{:else}
				<p class="none">None due in the next two weeks.</p>
			{/if}
		</div>
	</div>
</section>

<style>
	.changes {
		margin: 22px 0 8px;
		padding: 16px 18px 18px;
		border: 1px solid var(--line);
		border-radius: var(--radius);
		background: var(--card);
	}

	h2 {
		font-size: 13px;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		color: var(--muted);
		margin: 0 0 12px;
	}

	h2 span {
		text-transform: none;
		letter-spacing: 0;
	}

	.cols {
		display: grid;
		grid-template-columns: 1.25fr 1.25fr 0.9fr;
		gap: 12px 28px;
	}

	@media (max-width: 960px) {
		.cols {
			grid-template-columns: 1fr;
		}
	}

	h3 {
		font-size: 14px;
		margin: 0 0 8px;
	}

	h4 {
		font-size: 12px;
		font-weight: 600;
		color: var(--ink2);
		margin: 10px 0 4px;
	}

	h4:first-of-type {
		margin-top: 0;
	}

	ul {
		list-style: none;
		margin: 0;
		padding: 0;
	}

	li {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 2px 8px;
		padding: 3px 0;
		font-size: 13.5px;
		border-bottom: 1px solid var(--soft);
	}

	.when {
		color: var(--muted);
		font-size: 12.5px;
		min-width: 46px;
	}

	.price {
		color: var(--price);
		font-variant-numeric: tabular-nums;
	}

	.text {
		color: var(--ink2);
		font-size: 13px;
	}

	.sig {
		font-size: 11.5px;
		font-weight: 600;
		padding: 0 6px;
		border-radius: 9px;
	}

	.sig.green {
		color: var(--green);
		background: var(--tint-green);
	}

	.sig.blue {
		color: var(--blue);
		background: var(--tint-blue);
	}

	.sig.red {
		color: var(--red);
		background: var(--tint-red);
	}

	.sig.grey {
		color: var(--grey);
		background: var(--soft);
	}

	.tone-green {
		color: var(--green);
	}

	.tone-red {
		color: var(--red);
	}

	.overdue .text {
		color: var(--late);
	}

	.more {
		display: inline-block;
		font-size: 12.5px;
		margin-top: 4px;
	}

	.none {
		color: var(--muted);
		font-size: 13px;
		margin: 0;
	}
</style>
