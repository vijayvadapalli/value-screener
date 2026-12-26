// Short wording shared by several pages.

/** The signal pill's word: 'Buy – start (≤ 15x)' → 'Buy', 'Watch / hold' → 'Watch'. parts.short_action. */
export function shortAction(action: string): string {
	const word = action.split(' – ')[0];
	return ({ 'Watch / hold': 'Watch', 'No valid value': 'No value' } as Record<string, string>)[word] ?? word;
}
