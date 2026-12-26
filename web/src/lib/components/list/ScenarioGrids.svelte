<!--
  Scenario heatmaps – every company: each company's value in every metal-price or growth scenario, coloured by how far
  it is above (green) or below (red) today's price (report.scenario_grids).
-->
<script lang="ts">
	import { num, pct } from '#lib/format.ts';
	import { gapColour, strongGap } from '#lib/heat.ts';
	import type { ScenarioCell, ScenarioGrid } from '#lib/types.ts';

	let { grids, list }: { grids: ScenarioGrid[]; list: string } = $props();

	const range = (c: ScenarioCell) => (Math.abs(c.high - c.low) < 1e-9 ? num(c.low, 2) : `${num(c.low, 2)}–${num(c.high, 2)}`);
</script>

<section id="heatmaps">
	<h2>Scenario heatmaps – every company</h2>
	{#each grids as grid (grid.title)}
		<h3>{grid.title}</h3>
		<div class="wrap">
			<table>
				<thead>
					<tr><th></th>{#each grid.cols as c, i (i)}<th>{#each c.split('\n') as line, j (j)}{#if j}<br />{/if}{line}{/each}</th>{/each}</tr>
				</thead>
				<tbody>
					{#each grid.rows as row (row.ticker)}
						<tr>
							<th><a href="/{list}/{row.ticker}">{row.label}</a> <small>· now {num(row.price, 2)}</small></th>
							{#each row.cells as c, i (i)}
								<td style:background={gapColour(c.gap)} class={{ strong: strongGap(c.gap) }}><b>{range(c)}</b><small>{pct(c.gap)}</small></td>
							{/each}
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{/each}
</section>

<style>
	.wrap {
		overflow-x: auto;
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
		padding: 3px 6px;
		white-space: nowrap;
		font-size: 11px;
	}
	tbody th {
		text-align: left;
	}
	td {
		text-align: center;
		padding: 4px;
		color: #14171c;
		border-radius: 3px;
		white-space: nowrap;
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
