<!--
  The signal as a coloured pill: green = buy, blue = watch / hold, red = expensive, grey = not valued.
  With `detail`, hovering or focusing the pill shows it – the full action and the reasons behind the signal.
  <SignalBadge signal="green" label="Buy" detail={row.headline} />
-->
<script lang="ts">
	import type { Signal } from '#lib/types.ts';
	import RichText from './RichText.svelte';

	let {
		signal,
		label,
		detail = null,
		size = 'normal'
	}: { signal: Signal | null; label: string; detail?: string | null; size?: 'normal' | 'big' } = $props();
</script>

{#if detail}
	<span class="pill has-detail {signal ?? 'grey'} {size}" tabindex="0" role="button" aria-label="{label}: details">
		{label}
		<span class="detail" role="tooltip"><RichText text={detail} /></span>
	</span>
{:else}
	<span class="pill {signal ?? 'grey'} {size}">{label}</span>
{/if}

<style>
	.pill {
		display: inline-block;
		padding: 2px 10px;
		border-radius: 10px;
		color: #fff;
		font-weight: 600;
		font-size: 12px;
		white-space: nowrap;
		position: relative;
	}

	.big {
		font-size: 14px;
		padding: 4px 16px;
		border-radius: 14px;
	}

	.green {
		background: var(--green);
	}

	.blue {
		background: var(--blue);
	}

	.red {
		background: var(--red);
	}

	.grey {
		background: var(--grey);
	}

	.has-detail {
		cursor: help;
		outline: none;
	}

	.has-detail:focus-visible {
		box-shadow: 0 0 0 2px var(--bg), 0 0 0 4px var(--ink2);
	}

	.detail {
		display: none;
		position: absolute;
		z-index: 20;
		left: 0;
		top: calc(100% + 6px);
		width: 340px;
		max-width: 80vw;
		white-space: normal;
		background: var(--card);
		color: var(--ink);
		border: 1px solid var(--line);
		border-radius: 6px;
		padding: 9px 11px;
		font-size: 12.5px;
		font-weight: 400;
		line-height: 1.45;
		box-shadow: 0 4px 16px rgba(0, 0, 0, 0.18);
	}

	.has-detail:hover .detail,
	.has-detail:focus .detail {
		display: block;
	}
</style>
