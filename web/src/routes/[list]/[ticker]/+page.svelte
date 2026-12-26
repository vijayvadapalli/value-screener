<!-- One company on a list (CompanyView), with the links back to the list and on to its neighbours. -->
<script lang="ts">
	import CompanyView from '#lib/components/company/CompanyView.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const page = $derived(data.page);
</script>

<svelte:head>
	<title>{page.display_ticker} – {page.name} · {page.list_title}</title>
</svelte:head>

<nav class="crumbs">
	<a href="/{page.list}#summary">↑ {page.list_title}</a>
	{#if page.neighbours.previous} · <a href="/{page.list}/{page.neighbours.previous}">← {page.neighbours.previous}</a>{/if}
	{#if page.neighbours.next} · <a href="/{page.list}/{page.neighbours.next}">{page.neighbours.next} →</a>{/if}
</nav>

<CompanyView {page} />

<style>
	.crumbs {
		font-size: 13px;
		margin-bottom: 6px;
	}
</style>
