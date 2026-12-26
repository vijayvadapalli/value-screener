<!--
  A sentence the model wrote: **bold** and line breaks, shown as text (never as HTML).
  <RichText text={company.headline} />
-->
<script lang="ts">
	import { parse } from '#lib/richtext.ts';

	let { text }: { text: string | null | undefined } = $props();

	const lines = $derived(parse(text));
</script>

{#each lines as line, i (i)}
	{#if i > 0}<br />{/if}
	{#each line as piece, j (j)}
		{#if piece.bold}<strong>{piece.text}</strong>{:else}{piece.text}{/if}
	{/each}
{/each}
