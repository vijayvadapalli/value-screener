<!--
  How close a research rule is to triggering, as a coloured tag: triggered (red), near (amber), waiting or no price (grey).
  <RuleStatus {rule} withGap />   (withGap adds the distance: "near +1.2%")
-->
<script lang="ts">
	import { gap } from '#lib/research.ts';
	import type { ResearchRule } from '#lib/types.ts';

	let { rule, withGap = false }: { rule: ResearchRule; withGap?: boolean } = $props();
</script>

<span class="status {rule.status.replace(' ', '-')}">{rule.status}{#if withGap} {gap(rule.gap)}{/if}</span>

<style>
	.status {
		display: inline-block;
		font-size: 11.5px;
		font-weight: 600;
		padding: 1px 7px;
		border-radius: 9px;
		white-space: nowrap;
		background: var(--soft);
		color: var(--ink2);
	}
	.triggered {
		background: color-mix(in srgb, var(--red) 15%, transparent);
		color: var(--red);
	}
	.near {
		background: color-mix(in srgb, #b7791f 18%, transparent);
		color: #b7791f;
	}
</style>
