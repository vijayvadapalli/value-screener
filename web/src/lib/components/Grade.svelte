<!--
  A profit-vs-price grade (A best to D, or n/m), in its colour. A = profits grew faster than the price,
  D = the price ran ahead of profits. <Grade grade={row.grade} />
-->
<script lang="ts">
	let { grade }: { grade: string | null | undefined } = $props();

	const tone = $derived(({ A: 'a', B: 'b', C: 'c', D: 'd' } as Record<string, string>)[grade ?? ''] ?? 'none');
</script>

<span class="grade {tone}">{grade || '–'}</span>

<style>
	.grade {
		font-weight: 700;
		font-size: 16px;
	}

	.a {
		color: var(--grade-a);
	}

	.b {
		color: var(--grade-b);
	}

	.c {
		color: var(--grade-c);
	}

	.d {
		color: var(--grade-d);
	}

	.none {
		color: var(--muted);
	}
</style>
