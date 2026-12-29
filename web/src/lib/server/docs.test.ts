import { describe, expect, it } from 'vitest';
import { slug, target } from './docs.ts';

describe('the repo documents on the site', () => {
	it('gives headings the same anchors as GitHub', () => {
		expect(slug('Buy zone and decision log (core)')).toBe('buy-zone-and-decision-log-core');
		expect(slug('Private pages (on this Mac only)')).toBe('private-pages-on-this-mac-only');
		expect(slug('6. The weekly routine (`tools/weekly.py`, `/weekly`)')).toBe('6-the-weekly-routine-toolsweeklypy-weekly');
	});

	it('keeps links between the two documents on the site and sends other files to GitHub', () => {
		expect(target('docs/ARCHITECTURE.md', 'README.md')).toBe('/architecture');
		expect(target('../README.md#set-up', 'docs/ARCHITECTURE.md')).toBe('/readme#set-up');
		expect(target('Valuation_Guide.pdf', 'docs/ARCHITECTURE.md')).toBe(
			'https://github.com/vijayvadapalli/value-screener/blob/main/docs/Valuation_Guide.pdf'
		);
		expect(target('#signals-and-zones', 'README.md')).toBe('#signals-and-zones');
		expect(target('https://example.com', 'README.md')).toBe('https://example.com');
	});
});
