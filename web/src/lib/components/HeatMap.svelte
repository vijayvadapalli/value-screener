<!--
  The sensitivity grid: the value under each pair of assumptions, coloured by how far it is above (green) or below
  (red) today's price. The report pages' version is charts.heatmap (an image).
  <HeatMap grid={page.heat} />
-->
<script lang="ts">
	import { pct } from '#lib/format.ts';
	import { gapColour, strongGap } from '#lib/heat.ts';
	import type { HeatGrid } from '#lib/types.ts';

	let { grid, price }: { grid: HeatGrid; price: number } = $props();

	const value = (v: number | null) =>
		v == null ? '–' : v.toLocaleString('en-US', { maximumFractionDigits: price >= 100 ? 0 : 2, minimumFractionDigits: price >= 100 ? 0 : 2 });
</script>

<figure>
	<figcaption>{grid.title}</figcaption>
	<table>
		<thead>
			<tr><th></th>{#each grid.cols as c (c)}<th>{c}</th>{/each}</tr>
		</thead>
		<tbody>
			{#each grid.rows as row, i (row)}
				<tr>
					<th>{row}</th>
					{#each grid.values[i] as v, j (j)}
						<td style:background={gapColour(grid.gaps[i][j])} class={{ strong: strongGap(grid.gaps[i][j]) }}>
							<b>{value(v)}</b><small>{pct(grid.gaps[i][j])}</small>
						</td>
					{/each}
				</tr>
			{/each}
		</tbody>
	</table>
</figure>

<style>
	figure {
		margin: 12px 0;
		overflow-x: auto;
	}
	figcaption {
		font-size: 12.5px;
		font-weight: 600;
		margin-bottom: 6px;
	}
	table {
		border-collapse: separate;
		border-spacing: 2px;
		font-size: 11.5px;
		width: 100%;
	}
	th {
		font-weight: 500;
		color: var(--ink2);
		padding: 2px 6px;
		white-space: nowrap;
	}
	tbody th {
		text-align: right;
	}
	td {
		text-align: center;
		padding: 5px 4px;
		color: #14171c;
		border-radius: 3px;
	}
	td b,
	td small {
		display: block;
	}
	td small {
		color: #4b5361;
		font-size: 10px;
	}
	td.strong,
	td.strong small {
		color: #fff;
	}
</style>
