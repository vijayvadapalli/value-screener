<!-- The bar at the top of every page: the site's name and every report, grouped as on the home page. -->
<script lang="ts">
	import { page } from '$app/state';
	import { SECTIONS } from '#lib/reports.ts';

	const here = $derived(page.url.pathname);
	const isHere = (href: string) => here === href || here.startsWith(href + '/');
</script>

<nav aria-label="Reports">
	<a class="home" href="/" aria-current={here === '/' ? 'page' : undefined}>Value Screener</a>
	{#each SECTIONS as section (section.title)}
		<span class="group">
			<span class="group-title">{section.short}</span>
			{#each section.reports as report (report.href)}
				<a href={report.href} aria-current={isHere(report.href) ? 'page' : undefined}>{report.short}</a>
			{/each}
		</span>
	{/each}
	<span class="group">
		<span class="group-title">About</span>
		<a href="/readme#how-to-read-a-report">How to read</a>
		<a href="/readme" aria-current={here === '/readme' ? 'page' : undefined}>README</a>
		<a href="/architecture" aria-current={here === '/architecture' ? 'page' : undefined}>Architecture</a>
	</span>
</nav>

<style>
	nav {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 6px 20px;
		max-width: var(--page-width);
		margin: 0 auto;
		padding: 12px 16px;
		border-bottom: 1px solid var(--line);
		font-size: 13px;
	}

	.home {
		font-weight: 700;
		font-size: 15px;
		color: var(--ink);
		margin-right: 8px;
	}

	.group {
		display: inline-flex;
		flex-wrap: wrap;
		gap: 4px 10px;
		align-items: baseline;
	}

	.group-title {
		color: var(--muted);
		font-size: 11px;
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	a[aria-current='page'] {
		color: var(--ink);
		font-weight: 600;
	}
</style>
