<!--
  Pick one of a few values – a row of buttons with "All" first. `value` is '' for All.
  <ChoiceChips label="Signal" options={[{ value: 'green', label: 'Cheap' }]} bind:value={signal} />
-->
<script lang="ts">
	let {
		label,
		options,
		value = $bindable('')
	}: { label: string; options: { value: string; label: string }[]; value?: string } = $props();

	const all = $derived([{ value: '', label: 'All' }, ...options]);
</script>

<span class="group" role="group" aria-label={label}>
	<span class="label">{label}</span>
	{#each all as option (option.value)}
		<button type="button" class={{ on: value === option.value }} aria-pressed={value === option.value}
			onclick={() => (value = option.value)}>{option.label}</button>
	{/each}
</span>

<style>
	.group {
		display: inline-flex;
		flex-wrap: wrap;
		gap: 4px;
		align-items: center;
	}

	.label {
		color: var(--muted);
		font-size: 12px;
		margin: 0 2px 0 6px;
	}

	button {
		border: 1px solid var(--line);
		background: var(--card);
		color: var(--ink);
		border-radius: 14px;
		padding: 3px 11px;
		cursor: pointer;
		font: inherit;
		font-size: 12.5px;
	}

	button.on {
		background: var(--ink);
		color: var(--bg);
		border-color: var(--ink);
	}

	button:focus-visible {
		outline: 2px solid var(--blue);
		outline-offset: 1px;
	}
</style>
