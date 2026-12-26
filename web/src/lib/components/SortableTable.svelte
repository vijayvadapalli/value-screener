<!--
  A table you sort by clicking a column heading (again to reverse it). Missing values always sort last.

  The page describes its columns and renders each row's cells, in the same order:

    <SortableTable rows={companies} columns={[
        { label: 'Ticker', sort: (r) => r.ticker },
        { label: 'Margin of safety', sort: (r) => r.margin_of_safety, align: 'right', title: 'How far the price is below the value' },
      ]} rowKey={(r) => r.ticker} signal={(r) => r.signal}>
      {#snippet row(r)}<td>{r.ticker}</td><td>{pct(r.margin_of_safety)}</td>{/snippet}
    </SortableTable>

  `signal` tints each row in its signal's colour, as the reports do. `edge` instead marks each row with a coloured
  bar on its left – any CSS colour, e.g. 'var(--blue)' – for rows grouped by something other than a signal.
-->
<script lang="ts" generics="T">
	import type { Snippet } from 'svelte';
	import type { Signal } from '#lib/types.ts';
	import { sortRows, type Column, type Direction } from '#lib/sort.ts';

	let {
		rows,
		columns,
		rowKey,
		row,
		signal = undefined,
		edge = undefined,
		initialSort = undefined,
		initialDirection = 'asc',
		empty = 'Nothing to show.'
	}: {
		rows: T[];
		columns: Column<T>[];
		rowKey: (row: T) => string;
		row: Snippet<[T]>;
		signal?: (row: T) => Signal | null;
		edge?: (row: T) => string | null;
		initialSort?: number;
		initialDirection?: Direction;
		empty?: string;
	} = $props();

	// The starting sort is read once; after that the headings change it.
	// svelte-ignore state_referenced_locally
	let sortBy: number | undefined = $state(initialSort);
	// svelte-ignore state_referenced_locally
	let direction: Direction = $state(initialDirection);

	const sorted = $derived.by(() => {
		const sort = sortBy === undefined ? undefined : columns[sortBy]?.sort;
		return sort ? sortRows(rows, sort, direction) : rows;
	});

	function sortOn(i: number) {
		if (!columns[i].sort) return;
		direction = sortBy === i && direction === 'asc' ? 'desc' : 'asc';
		sortBy = i;
	}

	function ariaSort(i: number): 'ascending' | 'descending' | 'none' {
		return sortBy === i ? (direction === 'asc' ? 'ascending' : 'descending') : 'none';
	}
</script>

<div class="wrap">
	<table>
		<thead>
			<tr>
				{#each columns as column, i (column.label)}
					<th title={column.title} class={column.align} aria-sort={column.sort ? ariaSort(i) : undefined}>
						{#if column.sort}
							<button type="button" onclick={() => sortOn(i)}>
								{column.label}<span class="arrow" aria-hidden="true"
									>{sortBy === i ? (direction === 'asc' ? '↑' : '↓') : '↕'}</span
								>
							</button>
						{:else}
							{column.label}
						{/if}
						{#if column.sub}<br /><small>{column.sub}</small>{/if}
					</th>
				{/each}
			</tr>
		</thead>
		<tbody>
			{#each sorted as item (rowKey(item))}
				<tr data-signal={signal?.(item) ?? undefined} class={{ edged: !!edge }} style:--edge={edge?.(item)}>{@render row(item)}</tr>
			{:else}
				<tr><td class="empty" colspan={columns.length}>{empty}</td></tr>
			{/each}
		</tbody>
	</table>
</div>

<style>
	/* Wide screens: the headings stay in view as you scroll the page (below a sticky filter bar, if the page sets
	   --sticky-top). Narrow screens: the table scrolls sideways instead, which sticky headings cannot work with. */
	@media (max-width: 1000px) {
		.wrap {
			overflow-x: auto;
		}

		th {
			position: static;
		}
	}

	table {
		border-collapse: separate;
		border-spacing: 0 2px;
		width: 100%;
		font-size: 13px;
		margin-top: 6px;
	}

	th {
		position: sticky;
		top: var(--sticky-top, 0);
		z-index: 1;
		background: var(--soft);
		color: var(--ink2);
		font-weight: 600;
		font-size: 12px;
		text-align: left;
		padding: 7px 8px;
		white-space: nowrap;
		border-bottom: 1px solid var(--ink2);
	}

	th button {
		all: unset;
		cursor: pointer;
	}

	th button:focus-visible {
		outline: 2px solid var(--blue);
		outline-offset: 2px;
	}

	.arrow {
		color: var(--muted);
		font-weight: 400;
		margin-left: 4px;
	}

	.right {
		text-align: right;
	}

	.center {
		text-align: center;
	}

	tbody :global(td) {
		padding: 6px 7px;
		vertical-align: middle;
	}

	tr[data-signal='green'] :global(td) {
		background: var(--tint-green);
	}

	tr[data-signal='blue'] :global(td) {
		background: var(--tint-blue);
	}

	tr[data-signal='red'] :global(td) {
		background: var(--tint-red);
	}

	tr[data-signal='green'] :global(td:first-child) {
		box-shadow: inset 3px 0 var(--green);
	}

	tr[data-signal='blue'] :global(td:first-child) {
		box-shadow: inset 3px 0 var(--blue);
	}

	tr[data-signal='red'] :global(td:first-child) {
		box-shadow: inset 3px 0 var(--red);
	}

	tr.edged :global(td:first-child) {
		box-shadow: inset 3px 0 var(--edge, transparent);
	}

	.empty {
		color: var(--muted);
		text-align: center;
		padding: 16px;
	}
</style>
