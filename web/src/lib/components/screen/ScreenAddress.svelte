<!--
  Keeps the panel's settings in the page's address (…?pe=20&growth=15#screen), so a link opens with them, and reads
  them from it when the page opens. No markup of its own.
-->
<script lang="ts">
	import { onMount } from 'svelte';
	import { replaceState } from '$app/navigation';
	import type { ScreenState } from '#lib/screen-state.svelte.ts';

	let { screen }: { screen: ScreenState } = $props();

	let ready = $state(false);

	onMount(() => {
		screen.readAddress(location.search);
		ready = true;
	});

	$effect(() => {
		const q = screen.address();
		if (!ready) return;
		const url = q ? `?${q}${location.hash || '#screen'}` : `${location.pathname}${location.hash}`;
		if (url !== `${location.search}${location.hash}` && url !== `${location.pathname}${location.hash}` || q)
			replaceState(url, {});
	});
</script>
