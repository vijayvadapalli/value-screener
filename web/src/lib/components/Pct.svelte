<!-- A change or return as a signed percentage, green when up and red when down: <Pct value={0.123} digits={1} /> -->
<script lang="ts">
	import { pct } from '#lib/format.ts';

	let { value, digits = 0 }: { value: number | null | undefined; digits?: number } = $props();
</script>

{#if value == null}–{:else}<span class={value >= 0 ? 'pos' : 'neg'}>{pct(value, digits)}</span>{/if}
