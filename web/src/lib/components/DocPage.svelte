<!-- One of the repo's Markdown documents (README, ARCHITECTURE.md), rendered at build time by lib/server/docs.ts. -->
<script lang="ts">
	let { title, html }: { title: string; html: string } = $props();

	// Mermaid diagrams (ARCHITECTURE.md has five) are drawn here, in the browser; the library loads only on a page
	// that has one.
	$effect(() => {
		void html;
		if (!document.querySelector('pre.mermaid')) return;
		const dark = matchMedia('(prefers-color-scheme: dark)').matches;
		import('mermaid').then(async ({ default: mermaid }) => {
			mermaid.initialize({ startOnLoad: false, theme: dark ? 'dark' : 'default', securityLevel: 'strict' });
			await mermaid.run({ querySelector: 'pre.mermaid' });
		});
	});
</script>

<svelte:head>
	<title>Value Screener – {title}</title>
</svelte:head>

<p class="from">
	From the project's repository on
	<a href="https://github.com/vijayvadapalli/value-screener" target="_blank" rel="noopener">GitHub ↗</a>
</p>
<!-- The repo's own document, so trusted: no user content reaches it. -->
<article class="doc">{@html html}</article>

<style>
	.from {
		color: var(--muted);
		font-size: 12.5px;
		margin: 0 0 4px;
	}

	.doc {
		max-width: 900px;
		line-height: 1.55;
	}

	.doc :global(h1) {
		font-size: 28px;
		margin: 6px 0 12px;
	}

	.doc :global(h2) {
		font-size: 21px;
		margin: 36px 0 10px;
		padding-top: 8px;
		border-top: 1px solid var(--line);
	}

	.doc :global(h3) {
		font-size: 16px;
		margin: 24px 0 8px;
	}

	.doc :global(:is(h1, h2, h3, h4)) {
		scroll-margin-top: 12px;
	}

	.doc :global(table) {
		border-collapse: collapse;
		margin: 10px 0 16px;
		font-size: 13.5px;
		display: block;
		overflow-x: auto;
	}

	.doc :global(:is(th, td)) {
		border: 1px solid var(--line);
		padding: 5px 9px;
		vertical-align: top;
		text-align: left;
	}

	.doc :global(th) {
		background: var(--soft);
	}

	.doc :global(code) {
		font-size: 0.9em;
		background: var(--soft);
		padding: 1px 4px;
		border-radius: 4px;
	}

	.doc :global(pre) {
		background: var(--soft);
		padding: 10px 12px;
		border-radius: var(--radius);
		overflow-x: auto;
		font-size: 12.5px;
		line-height: 1.45;
	}

	.doc :global(pre code) {
		background: none;
		padding: 0;
	}

	.doc :global(pre.mermaid) {
		background: none;
		text-align: center;
	}

	.doc :global(img) {
		max-width: 100%;
		border: 1px solid var(--line);
		border-radius: var(--radius);
	}
</style>
