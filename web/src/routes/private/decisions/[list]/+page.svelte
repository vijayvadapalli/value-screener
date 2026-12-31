<!-- A list's whole decision log, each call against today's figures, then its buy zone and review lists where it has
  them – the private side of the list page's section. -->
<script lang="ts">
	import DecisionLog from '#lib/components/DecisionLog.svelte';
	import BuyZoneSection from '#lib/components/list/BuyZoneSection.svelte';
	import { day } from '#lib/format.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const page = $derived(data.page);
</script>

<svelte:head>
	<title>{page.title} – decisions (private)</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<p class="private">PRIVATE – your decision log. Not committed, not published.</p>
<h1>{page.title} – decisions</h1>
<p class="sub">
	Run {day(page.as_of)} · {page.log.length} decisions in <code>{page.file}</code> · add one with
	<code>python tools/decide.py</code> · <a href="/{page.list}">the list</a>
</p>

<DecisionLog log={page.log} />
{#if page.buy_zone}<BuyZoneSection zone={page.buy_zone} list={page.list} everything log={false} />{/if}
