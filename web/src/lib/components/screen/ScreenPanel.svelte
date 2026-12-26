<!--
  "Change the rules": sliders for the thresholds and boxes for the switches. Moving one re-judges the screen, the answer
  and the backtest in the browser (screen.ts). Without JavaScript the page shows the default rules, as Python wrote it.
-->
<script lang="ts">
	import { PERCENT_KEYS, qualityOn, QUALITY_SLIDERS, SLIDERS, type SettingKey } from '#lib/screen.ts';
	import type { ScreenState } from '#lib/screen-state.svelte.ts';

	let { screen, open = false }: { screen: ScreenState; open?: boolean } = $props();

	const d = $derived(screen.defaults);
	const india = $derived(screen.data.market === 'india');
	const promoterControls = $derived(india && !d.no_promoters);
	const qualityControls = $derived(india && qualityOn(d));
	const sliders = $derived(
		SLIDERS.filter(
			(x) => (promoterControls || x.key !== 'promoters') && (qualityControls || !QUALITY_SLIDERS.has(x.key))
		)
	);
	const boxes = $derived([
		...(india
			? [
					...(promoterControls ? [{ key: 'prule', label: 'Promoter rule' }] : []),
					...(qualityControls ? [{ key: 'fin', label: 'Treat financials separately' }] : []),
					{ key: 'psu', label: 'Exclude government-owned' },
					...(screen.data.rows.some((r) => r.extra) ? [{ key: 'mid', label: `${screen.data.list_name} only` }] : [])
				]
			: []),
		{ key: 'cyc', label: 'Exclude cyclicals' },
		{ key: 'all', label: 'Show all' }
	] as { key: 'prule' | 'fin' | 'psu' | 'mid' | 'cyc' | 'all'; label: string }[]);
	const resetLabel = $derived(india && !screen.data.title ? "Reset to Dr. Gupta's rules" : 'Reset to the default rules');

	const bounds = (key: SettingKey) => d.bounds[key] ?? [0, 1];

	// A slider shows percentages in %; the settings keep fractions.
	const scale = (key: SettingKey) => (PERCENT_KEYS.has(key) ? 100 : 1);
	const value = (key: SettingKey) => Number((screen.settings as unknown as Record<string, unknown>)[key] ?? 0) * scale(key);
	function set(key: SettingKey, shown: number) {
		screen.settings = { ...screen.settings, [key]: shown / scale(key) };
	}
	const shown = (key: SettingKey) => {
		const x = (screen.settings as unknown as Record<string, unknown>)[key] as number;
		return PERCENT_KEYS.has(key) ? `${+(x * 100).toFixed(2)}%` : key === 'exit' ? `${x}x` : key === 'de' ? (+x).toFixed(1) : `${x}`;
	};
</script>

<details class="tweak" {open}>
	<summary>Change the rules</summary>
	<div class="panel">
		{#each sliders as slider (slider.key)}
			<label>
				<span>{slider.label} <b>{shown(slider.key)}</b></span>
				<input
					type="range"
					step={slider.step}
					min={bounds(slider.key)[0] * scale(slider.key)}
					max={bounds(slider.key)[1] * scale(slider.key)}
					value={value(slider.key)}
					oninput={(e) => set(slider.key, +e.currentTarget.value)}
				/>
			</label>
		{/each}
		{#each boxes as box (box.key)}
			<label class="box">
				<input
					type="checkbox"
					checked={screen.settings[box.key]}
					onchange={(e) => (screen.settings = { ...screen.settings, [box.key]: e.currentTarget.checked })}
				/>
				{box.label}
			</label>
		{/each}
		<button type="button" onclick={() => screen.reset()}>{resetLabel}</button>
		{#if india}<small>Pledged shares: not in the data yet.</small>{/if}
	</div>
</details>

<style>
	summary {
		cursor: pointer;
		font-weight: 600;
	}

	.panel {
		display: flex;
		flex-wrap: wrap;
		gap: 10px 18px;
		align-items: end;
		background: var(--soft);
		border: 1px solid var(--line);
		border-radius: var(--radius);
		padding: 10px 12px;
		margin: 8px 0;
	}

	label {
		display: flex;
		flex-direction: column;
		font-size: 12px;
		color: var(--ink2);
	}

	label b {
		color: var(--ink);
	}

	input[type='range'] {
		width: 130px;
		margin: 4px 0 0;
		accent-color: var(--blue);
	}

	label.box {
		flex-direction: row;
		align-items: center;
		gap: 5px;
	}

	button {
		font: inherit;
		padding: 5px 10px;
		border-radius: 6px;
		border: 1px solid var(--line);
		background: var(--card);
		color: var(--ink);
		cursor: pointer;
	}
</style>
