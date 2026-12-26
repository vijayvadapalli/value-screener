<!--
  A row of key figures, each a small card: a label, the figure, and a line under it.
  <StatCards cards={[{ label: 'Positions', value: '13', caption: '5 starting with a third' }]} />
  `tone` colours the card's top edge in a signal's colour (blue by default), or the price's orange. The value and
  caption may carry **bold** (rich text).
-->
<script lang="ts" module>
	export interface StatCard {
		label: string;
		value: string;
		caption?: string;
		tone?: 'green' | 'blue' | 'red' | 'grey' | 'price';
	}
</script>

<script lang="ts">
	import RichText from './RichText.svelte';

	let { cards }: { cards: StatCard[] } = $props();
</script>

<div class="cards">
	{#each cards as card (card.label)}
		<div class="card {card.tone ?? 'blue'}">
			<div class="label">{card.label}</div>
			<div class="value"><RichText text={card.value} /></div>
			{#if card.caption}<div class="caption"><RichText text={card.caption} /></div>{/if}
		</div>
	{/each}
</div>

<style>
	.cards {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
		gap: 8px;
		margin: 10px 0 14px;
	}

	.card {
		background: var(--soft);
		border-top: 3px solid var(--edge);
		padding: 9px 11px 11px;
	}

	.green {
		--edge: var(--green);
	}

	.blue {
		--edge: var(--blue);
	}

	.red {
		--edge: var(--red);
	}

	.grey {
		--edge: var(--grey);
	}

	.price {
		--edge: var(--price);
	}

	.label {
		font-size: 11px;
		font-weight: 600;
		color: var(--muted);
		text-transform: uppercase;
		letter-spacing: 0.03em;
	}

	.value {
		font-size: 21px;
		font-weight: 600;
		margin: 2px 0;
	}

	.caption {
		font-size: 11.5px;
		color: var(--ink2);
	}
</style>
