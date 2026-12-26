<!-- Tickers as a sentence: "A, B and C", each linked to its page. <TickerList items={[{ ticker, link }]} /> -->
<script lang="ts">
	import TickerLink from './TickerLink.svelte';

	let { items }: { items: { ticker: string; link: string | null }[] } = $props();

	const separator = (i: number) => (i === 0 ? '' : i === items.length - 1 ? ' and ' : ', ');
</script>

{#each items as item, i (item.ticker)}{separator(i)}<TickerLink ticker={item.ticker} link={item.link} />{/each}
