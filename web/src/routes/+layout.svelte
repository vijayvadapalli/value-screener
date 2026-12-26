<!-- The frame of every page: navigation on top, the page, then the disclaimer. -->
<script lang="ts">
	import '../app.css';
	import favicon from '#lib/assets/favicon.svg';
	import Disclaimer from '#lib/components/Disclaimer.svelte';
	import SiteNav from '#lib/components/SiteNav.svelte';
	import { page } from '$app/state';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<SiteNav />
<!-- A page with a wide table returns `width` (in px) from its load. -->
<main style:max-width={page.data.width ? `${page.data.width}px` : undefined}>
	{@render children()}
</main>
<Disclaimer />
