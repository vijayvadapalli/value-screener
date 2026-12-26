<!-- A search field for a filter bar. <SearchBox bind:value={query} placeholder="Search ticker, name" /> -->
<script lang="ts">
	let { value = $bindable(''), placeholder = 'Search' }: { value?: string; placeholder?: string } = $props();
</script>

<input type="search" bind:value {placeholder} aria-label={placeholder} />

<style>
	input {
		border: 1px solid var(--line);
		background: var(--card);
		color: var(--ink);
		border-radius: 14px;
		padding: 4px 11px;
		font: inherit;
		font-size: 13px;
		min-width: 200px;
	}
</style>
