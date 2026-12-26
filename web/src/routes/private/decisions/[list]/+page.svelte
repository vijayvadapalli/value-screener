<!-- A list's buy zone and review lists next to every decision in its log – the private side of the list page's section. -->
<script lang="ts">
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
<h1>{page.title} – buy zone and decisions</h1>
<p class="sub">
	Run {day(page.as_of)} · {page.buy_zone.decisions.length} decisions in <code>{page.file}</code> · add one with
	<code>python tools/decide.py</code> · <a href="/{page.list}">the list</a>
</p>

<BuyZoneSection zone={page.buy_zone} list={page.list} everything />
