// The home page: what changed lately (changes.json), every report with the date of its last run and how its
// companies split by signal – and, in the private build only, the private pages.

import { PRIVATE_DIR, hasPage, listPrivate, readPage } from '#lib/server/data.ts';
import { SECTIONS } from '#lib/reports.ts';
import type { ChangesPage, SignalCounts } from '#lib/types.ts';
import type { PageServerLoad } from './$types';

export interface ReportSummary {
	asOf: string;
	size: number; // companies screened, or holdings
	unit: string; // "companies" | "holdings"
	counts: SignalCounts | null; // null for the model portfolios
}

// What the home page needs from any report's file: the fields every page type shares.
interface AnyPage {
	as_of: string;
	counts?: SignalCounts;
	companies?: unknown[];
	rows?: unknown[];
	holdings?: unknown[];
}

function summarise(page: AnyPage): ReportSummary {
	const holdings = page.holdings?.length;
	return {
		asOf: page.as_of,
		size: holdings ?? page.companies?.length ?? page.rows?.length ?? 0,
		unit: holdings === undefined ? 'companies' : 'holdings',
		counts: page.counts ?? null
	};
}

export const load: PageServerLoad = () => {
	const summaries: Record<string, ReportSummary> = {};
	for (const report of SECTIONS.flatMap((s) => s.reports)) {
		if (hasPage(report.data)) summaries[report.href] = summarise(readPage<AnyPage>(report.data));
	}
	// the private build adds its pages (web/data-private/); the published one has none
	const privatePages = PRIVATE_DIR
		? { research: listPrivate('research').reverse(), decisions: listPrivate('decisions') }
		: null;
	const changes = hasPage('changes.json') ? readPage<ChangesPage>('changes.json') : null;
	return { summaries, changes, privatePages };
};
