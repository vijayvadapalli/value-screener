<!-- A ticker in bold, linked to its page when it has one (`link` is the page's route, e.g. "us-screen/AAPL"). -->
<script lang="ts">
	let { ticker, link = null }: { ticker: string; link?: string | null } = $props();
</script>

{#if link}<a href="/{link}"><b>{ticker}</b></a>{:else}<b>{ticker}</b>{/if}
