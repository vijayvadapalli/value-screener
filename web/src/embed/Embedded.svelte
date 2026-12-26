<!--
  What the built company-page file draws: a company page (CompanyView) or, without one, a price chart on its own.
  Each `data-slot` element is an empty place the outside page fills with its own parts (see main.ts).
-->
<script lang="ts">
	import CompanyView from '#lib/components/company/CompanyView.svelte';
	import PriceChart from '#lib/components/PriceChart.svelte';
	import type { CompanyPage, PriceChart as ChartFile } from '#lib/types.ts';

	let { page = null, chart = null }: { page?: CompanyPage | null; chart?: ChartFile | null } = $props();
</script>

<div class="vs">
	{#if page}
		<CompanyView {page} {chart}>
			{#snippet afterHead()}<div data-slot="after-head"></div>{/snippet}
			{#snippet beforeChart()}<div data-slot="before-chart"></div>{/snippet}
			{#snippet afterChart()}<div data-slot="after-chart"></div>{/snippet}
			{#snippet end()}<div data-slot="end"></div>{/snippet}
		</CompanyView>
	{:else if chart}
		<div data-slot="before-chart"></div>
		<PriceChart file={chart} />
		<div data-slot="after-chart"></div>
	{/if}
</div>
