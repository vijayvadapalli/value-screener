<!--
  The bar of filters above a long table. It stays at the top of the screen as you scroll, and the table's headings
  stick just below it.
  <FilterBar>
    <ChoiceChips label="Signal" options={…} bind:value={signal} />
    <SearchBox bind:value={query} placeholder="Search ticker, name" />
    <span>{shown} shown</span>
  </FilterBar>
-->
<script lang="ts">
	import type { Snippet } from 'svelte';

	let { children }: { children: Snippet } = $props();
</script>

<div class="bar">
	{@render children()}
</div>

<style>
	.bar {
		position: sticky;
		top: 0;
		z-index: 5;
		background: var(--bg);
		padding: 8px 0;
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		align-items: center;
		border-bottom: 1px solid var(--line);
		font-size: 12.5px;
		color: var(--muted);
	}
</style>
