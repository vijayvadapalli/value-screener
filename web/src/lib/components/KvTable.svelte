<!--
  A two-column table of labels and figures; a row may be bold (a total or the key figure). Both cells take rich text.
  <KvTable rows={[{ label: 'Net cash per share', value: '$6.76' }, { label: 'Value', value: '$116', bold: true }]} />
-->
<script lang="ts" module>
	export interface KvRow {
		label: string;
		value: string;
		bold?: boolean;
	}
</script>

<script lang="ts">
	import RichText from './RichText.svelte';

	let { rows }: { rows: KvRow[] } = $props();
</script>

<table class="kv">
	<tbody>
		{#each rows as row, i (i)}
			<tr class={{ bold: row.bold }}><td><RichText text={row.label} /></td><td><RichText text={row.value} /></td></tr>
		{/each}
	</tbody>
</table>

<style>
	.kv {
		border-collapse: collapse;
		width: 100%;
		font-size: 13.5px;
	}
	td {
		padding: 5px 8px;
		border-bottom: 1px solid var(--line);
		vertical-align: top;
	}
	td:first-child {
		color: var(--ink2);
		width: 58%;
	}
	tr.bold td {
		font-weight: 600;
		color: var(--ink);
	}
</style>
